"""Delta LSP over stdio. Requires Python 3.10+ and a trusted Delta binary."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit
from urllib.request import url2pathname


def grammar_models(trees):
    models = {}
    for name, *items in trees:
        def local(text):
            return text.removeprefix(name + ".")
        rows, constructors, displays = {}, {}, {}
        model = dict(rows=[], displays=displays)
        for tag, *args in items:
            values = [a[0] for a in args]
            key = local(values[0])
            if tag == "Extends":
                model["base"] = values[0]
            elif tag == "Sort":
                rows[key] = dict(sort=key, names=[], choices=[])
            elif tag == "Names":
                rows[key]["names"] = values[1:]
            elif tag in ("Ctor", "Family"):
                fields = [dict(sort=local(a[1][0] if len(a)>1 else a[0]),
                               repeat=tag=="Family" or len(a)>1) for a in args[2:]]
                arm = dict(kind=tag, name=key, fields=fields, binds=[])
                constructors[key] = arm
                rows[local(values[1])]["choices"].append(arm)
            elif tag == "Operator":
                constructors[key]["operator"] = dict(symbol=values[1], fix=values[2],
                                                      power=int(values[3]), after=values[4:])
            elif tag == "Binds":
                constructors[key]["binds"].append([int(values[1]),int(values[2])])
            elif tag == "Alias":
                constructors[key]["alias"] = values[1][1:-1]
            elif tag == "Display":
                displays[key] = dict(params=values[1:-1], text=values[-1][1:-1])
            else:
                rows[key]["choices"].append(dict(kind=tag, value=local(values[1]) if len(values)>1 else ""))
        model["rows"] = list(rows.values())
        models[name] = model
    return models


def path_of(uri):
    url = urlsplit(uri)
    if url.scheme != "file" or url.netloc not in ("", "localhost"):
        raise ValueError("expected a local file URI")
    # VS Code encodes the drive colon. Some Windows Python versions
    # identify the drive before decoding percent escapes.
    raw = url.path
    if sys.platform == "win32":
        raw = re.sub(r"^/([a-zA-Z])%3[aA]/", r"/\1:/", raw)
    path = Path(url2pathname(raw))
    if not path.is_absolute() or any(c in str(path) for c in "\r\n\0"):
        raise ValueError("invalid local path")
    return path.resolve()


def receive():
    length = None
    while True:
        line = sys.stdin.buffer.readline(8192)
        if not line:
            return None
        if line == b"\r\n":
            break
        key, _, value = line.partition(b":")
        if key.lower() == b"content-length":
            length = int(value)
    if length is None or not 0 < length <= 64 * 1024 * 1024:
        raise ValueError("invalid Content-Length")
    return json.loads(sys.stdin.buffer.read(length))


def send(**fields):
    body = json.dumps(dict(jsonrpc="2.0", **fields), ensure_ascii=False).encode()
    sys.stdout.buffer.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    sys.stdout.buffer.flush()


def word_sources(root, entry, docs):
    """Display-only index of workspace imports, including unsaved overlays."""
    pending = [(entry, docs[entry][2])]
    seen = {entry}
    result = []
    remaining = 4 * 1024 * 1024
    header = re.compile(r'\s*(?://[^\n]*|module\s+\w+\s*;|import\s+"([^"\r\n]+)"\s*;)')
    while pending and len(seen) < 256:
        path, source = pending.pop()
        pos = 0
        while len(seen) < 256 and (match := header.match(source, pos)):
            pos = match.end()
            name = match[1]
            if not name or ':' in name or name.startswith(('/', chr(92))):
                continue
            try:
                dep = (path.parent / name).resolve()
                if dep in seen or dep.suffix != ".delta" or not dep.is_relative_to(root):
                    continue
                seen.add(dep)
                if dep in docs:
                    text = docs[dep][2]
                elif dep.is_file() and dep.stat().st_size <= remaining:
                    text = dep.read_text(encoding="utf-8")
                else:
                    continue
                size = len(text.encode())
                if size > remaining:
                    continue
                remaining -= size
                pending.append((dep, text))
                if path == entry or not re.match(r'\s*(?://[^\n]*\s*)*module\s+', text):
                    result.append(dict(file=dep.relative_to(root).as_posix(), text=text))
            except (OSError, ValueError, RuntimeError):
                continue
    return result


def diagnostic(path, text, message, severity):
    matches = re.findall(re.escape(str(path)) + r":(\d+)(?= |:)", message)
    lines = text.split("\n")
    line = min(len(lines)-1, max(0, int(matches[-1])-1)) if matches else 0
    content = lines[line].rstrip("\r")
    start, end = 0, len(content)
    # Only local checker failures invalidate a source preview. A missing
    # location (e.g. a worker error) must not invalidate the first line.
    local = bool(matches and severity == 1 and message.startswith("Failed: "))
    if local:
        near = re.search(re.escape(str(path)) + rf":{line+1} near ([A-Za-z_]\w*): ", message)
        if near:
            code = re.sub(r'"[^"]*"|//.*', lambda m: " " * len(m[0]), content)
            hits = list(re.finditer(r"\b" + re.escape(near[1]) + r"\b", code))
            if len(hits) == 1:
                start, end = hits[0].span()

    def position(index):
        return dict(line=line, character=len(content[:index].encode("utf-16-le")) // 2)

    return dict(source="Delta", severity=severity, message=message,
                data=dict(rejectPreview=local),
                range=dict(start=position(start), end=position(end)))



class Worker:
    """One serial checker session. Only the scheduling thread starts requests."""
    def __init__(self, executable, root):
        self.process = subprocess.Popen(
            [executable, "--session"], cwd=root, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()

    def request(self, packet, progress=None):
        if len(packet) > 72 * 1024 * 1024:
            raise ValueError("editor request too large")
        proc = self.process
        proc.stdin.write(f"g{'+' if progress else ''}{len(packet)}\n".encode())
        proc.stdin.write(packet)
        proc.stdin.flush()

        def read(n):
            data = proc.stdout.read(n)
            if len(data) != n:
                raise EOFError("truncated checker response")
            return data.decode(errors="replace")

        header = proc.stdout.readline()
        partial = {}
        titles = {}
        last = 0
        while header.startswith(b"step "):
            start, row, index, a, b = map(int, header.split()[1:])
            start -= 1
            titles[start] = read(a)
            if not index:
                partial[start] = dict(steps=[], rows=[])
            proof = partial[start]
            proof["end"] = row - 1
            proof["rows"].append(row - 1)
            proof["steps"].append(read(b))
            now = time.monotonic()
            if progress and (not last or now-last >= 0.04):
                progress(dict(lines=titles, proofs=partial, diagnostics=[], checking=row))
                last = now
            header = proc.stdout.readline()
        if not header:
            raise EOFError("checker exited")
        status, reused, checked, length, count = map(int, header.split())
        message = read(length)
        lines = {}
        self.proofs = {}
        self.grammars = {}
        for _ in range(count):
            row, size = map(int, proc.stdout.readline().split())
            if row == 0:
                self.grammars = grammar_models(json.loads(read(size)))
                continue
            line, marker, data = read(size).partition("\n#steps ")
            lines[row-1] = line
            if marker:
                end, *steps = data.split("\n")
                proof = dict(end=int(end)-1, steps=steps)
                if steps and steps[0].startswith("#cursor "):
                    _, reused_steps, *rows = steps.pop(0).split()
                    proof.update(rows=[int(n)-1 for n in rows], reused=int(reused_steps))
                self.proofs[row-1] = proof
        return status, message, lines, reused, checked


class Server:
    def __init__(self, executable):
        self.exe = executable
        self.root = None
        self.docs = {}
        self.limits = {}
        self.generation = 0
        self.lock = threading.Lock()
        self.timer = self.active = None
        self.workers = {}
        self.hovers = {}
        self.proofs = {}
        self.grammars = {}
        self.word_imports = []
        self.index_words = False
        self.proof_states = False
        self.shutdown = False

    def publish(self, uri, version, diagnostics):
        params = dict(uri=uri, diagnostics=diagnostics)
        if version is not None:
            params["version"] = version
        send(method="textDocument/publishDiagnostics", params=params)
        if self.proof_states and version is not None:
            send(method="delta/proofState", params=dict(
                **params, grammars=self.grammars, imports=self.word_imports, lines=self.hovers.get(uri, {}), proofs=self.proofs.get(uri, {})))

    def progress(self, uri, version, state):
        send(method="delta/proofState", params=dict(uri=uri, version=version, **state))

    def invalidate(self):
        self.generation += 1
        self.hovers.clear()
        self.proofs.clear()
        if self.timer:
            self.timer.cancel()
        # Only an in-flight worker must be discarded. Idle environments are
        # revalidated against the complete import graph on their next request.
        for path, worker in list(self.workers.items()):
            if self.shutdown or path not in self.docs or worker is self.active:
                self.workers.pop(path).stop()
        self.active = None
        if self.docs and not self.shutdown:
            self.timer = threading.Timer(0.08, self.check, (self.generation, self.docs.copy(), self.limits.copy()))
            self.timer.daemon = True
            self.timer.start()

    def check(self, generation, docs, limits):
        # Only the entry is truncated. Imports always see the full overlay.
        buffers = {}
        for path, (_, _, text) in docs.items():
            raw = text.encode()
            buffers[path] = f"{path}\n{len(raw)}\n".encode()+raw
        for index, (path, (uri, version, text)) in enumerate(reversed(docs.items())):
            if path in limits:
                text = "\n".join(text.split("\n")[:limits[path]])
                raw = text.encode()
                entry = f"{path}\n{len(raw)}\n".encode()+raw
                data = b"".join(entry if k==path else buf for k,buf in buffers.items())
            else:
                data = b"".join(buffers.values())
            problems, lines = [], {}
            proofs, grammars = {}, {}
            worker = None
            try:
                with self.lock:
                    if generation != self.generation:
                        return
                    worker = self.workers.pop(path, None)
                    if worker is None:
                        worker = Worker(self.exe, self.root)
                    self.workers[path] = self.active = worker
                expired = threading.Event()

                def timeout(target=worker, event=expired):
                    event.set()
                    target.stop()

                watchdog = threading.Timer(120, timeout)
                watchdog.daemon = True
                watchdog.start()
                try:
                    def report(state):
                        with self.lock:
                            if generation == self.generation:
                                self.progress(uri, version, state)
                    status, message, lines, _, _ = worker.request(
                        f"{path}\n".encode() + data, report if self.proof_states else None)
                    proofs, grammars = worker.proofs, worker.grammars
                finally:
                    watchdog.cancel()
                    watchdog.join()
                if status:
                    problems.append(diagnostic(path, text, message, 2 if status == 2 else 1))
            except (OSError, EOFError, ValueError) as exc:
                if worker:
                    worker.stop()
                if worker and expired.is_set():
                    problems.append(diagnostic(path, text, "Incomplete: timeout", 2))
                else:
                    problems.append(diagnostic(path, text, str(exc), 1))
            imports = word_sources(self.root, path, docs) if self.proof_states or self.index_words else []
            with self.lock:
                if generation != self.generation:
                    return
                self.active = None
                # Keep only the two most recently edited entries warm.
                if worker and (index >= 2 or worker.process.poll() is not None):
                    self.workers.pop(path).stop()
                # The parser's EOF sentinel can be one row past a file
                # without a final newline. Keep its goal under the cursor.
                last = text.count("\n")
                if last + 1 in lines:
                    lines[last] = lines.pop(last + 1)
                self.grammars = grammars
                self.word_imports = imports
                self.hovers[uri] = lines
                self.proofs[uri] = proofs
                self.publish(uri, version, problems)

    def update(self, method, params):
        item = params["textDocument"]
        uri = item["uri"]
        path = path_of(uri)
        if path.suffix != ".delta" or not path.is_relative_to(self.root):
            self.publish(uri, None, [diagnostic(path, "", "Expected .delta within workspace", 1)])
            return
        if method == "textDocument/didClose":
            self.docs.pop(path, None)
            self.publish(uri, None, [])
        elif method == "textDocument/didOpen":
            self.docs[path] = (uri, item["version"], item["text"])
        elif method == "textDocument/didChange":
            if path not in self.docs or item["version"] <= self.docs[path][1]:
                return
            changes = params["contentChanges"]
            if not changes or any("range" in change for change in changes):
                raise ValueError("full document synchronization required")
            self.docs.pop(path)
            self.docs[path] = (uri, item["version"], changes[-1]["text"])
        if method != "textDocument/didSave":
            self.limits.pop(path, None)
            limit = item.get("deltaLines")
            if path in self.docs and type(limit) is int and limit >= 0:
                self.limits[path] = limit
        self.invalidate()

    def handle(self, msg):
        method = msg.get("method")
        params = msg.get("params") or {}
        if method == "initialize" and self.root is None:
            folders = params.get("workspaceFolders") or []
            uri = params.get("rootUri") or (folders[0]["uri"] if folders else None)
            if not uri:
                raise ValueError("open a local workspace folder")
            self.root = path_of(uri)
            options = params.get("initializationOptions")
            self.proof_states = isinstance(options, dict) and options.get("proofStates") is True
            send(id=msg["id"], result=dict(
                capabilities=dict(hoverProvider=True, textDocumentSync=dict(openClose=True, change=1,
                                                        save=dict(includeText=False))),
                serverInfo=dict(name="Delta")))
        elif method == "shutdown":
            self.shutdown = True
            self.invalidate()
            send(id=msg["id"], result=None)
        elif self.root is None or self.shutdown:
            if "id" in msg:
                send(id=msg["id"], error=dict(code=-32002, message="server not active"))
        elif method in ("textDocument/didOpen", "textDocument/didChange",
                        "textDocument/didSave", "textDocument/didClose"):
            self.update(method, params)
        elif method == "textDocument/hover":
            uri = params["textDocument"]["uri"]
            value = self.hovers.get(uri, {}).get(params["position"]["line"])
            result = dict(contents=dict(kind="plaintext", value=value)) if value else None
            send(id=msg["id"], result=result)
        elif method == "workspace/didChangeWatchedFiles":
            self.invalidate()
        elif method and "id" in msg:
            send(id=msg["id"], error=dict(code=-32601, message="unsupported method"))

    def serve(self):
        try:
            while (msg := receive()) is not None:
                if msg.get("method") == "exit":
                    return 0 if self.shutdown else 1
                with self.lock:
                    try:
                        self.handle(msg)
                    except (ValueError, KeyError, OSError) as exc:
                        if "id" in msg:
                            send(id=msg["id"], error=dict(code=-32602, message=str(exc)))
                        else:
                            send(method="window/logMessage", params=dict(type=1, message=str(exc)))
        finally:
            with self.lock:
                self.shutdown = True
                self.invalidate()
            if self.timer:
                self.timer.join(timeout=2)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delta", required=True, type=Path, help="path to the Delta executable")
    options = parser.parse_args()
    sys.exit(Server(options.delta.resolve(strict=True)).serve())
