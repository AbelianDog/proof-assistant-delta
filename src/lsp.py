"""Delta LSP over stdio. Requires Python 3.10+ and a trusted Delta binary."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.parse import urlsplit
from urllib.request import url2pathname


def path_of(uri):
    url = urlsplit(uri)
    if url.scheme != "file" or url.netloc not in ("", "localhost"):
        raise ValueError("expected a local file URI")
    path = Path(url2pathname(url.path))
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


def diagnostic(path, text, message, severity):
    match = re.search(re.escape(str(path)) + r":(\d+)(?: near |:)", message)
    lines = text.split("\n")
    line = min(len(lines)-1, max(0, int(match[1])-1)) if match else 0
    width = len(lines[line].rstrip("\r").encode("utf-16-le")) // 2
    return dict(source="Delta", severity=severity, message=message,
                range=dict(start=dict(line=line, character=0),
                           end=dict(line=line, character=width)))


class Server:
    def __init__(self, executable):
        self.exe = executable
        self.root = None
        self.docs = {}
        self.generation = 0
        self.lock = threading.Lock()
        self.timer = self.process = None
        self.shutdown = False

    def publish(self, uri, version, diagnostics):
        params = dict(uri=uri, diagnostics=diagnostics)
        if version is not None:
            params["version"] = version
        send(method="textDocument/publishDiagnostics", params=params)

    def invalidate(self):
        self.generation += 1
        if self.timer:
            self.timer.cancel()
        if self.process and self.process.poll() is None:
            self.process.kill()
        if self.docs and not self.shutdown:
            self.timer = threading.Timer(0.2, self.check, (self.generation, self.docs.copy()))
            self.timer.daemon = True
            self.timer.start()

    def check(self, generation, docs):
        # One request contains all editor buffers. Imports use the very same
        # versions as the entry, even when the disk copy does not exist yet.
        data = bytearray()
        for path, (_, _, text) in docs.items():
            raw = text.encode()
            data.extend(f"{path}\n{len(raw)}\n".encode())
            data.extend(raw)
        for path, (uri, version, text) in reversed(docs.items()):
            problems = []
            try:
                with self.lock:
                    if generation != self.generation:
                        return
                    proc = self.process = subprocess.Popen(
                        [self.exe, "--editor"], cwd=self.root, stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                try:
                    _, err = proc.communicate(f"{path}\n".encode() + data, timeout=120)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate()
                    problems.append(diagnostic(path, text, "Incomplete: timeout", 2))
                if proc.returncode and not problems:
                    message = err.decode(errors="replace").strip() or f"Delta exited {proc.returncode}"
                    problems.append(diagnostic(path, text, message, 2 if proc.returncode == 2 else 1))
            except OSError as exc:
                problems.append(diagnostic(path, text, str(exc), 1))
            with self.lock:
                if generation != self.generation:
                    return
                self.process = None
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
            send(id=msg["id"], result=dict(
                capabilities=dict(textDocumentSync=dict(openClose=True, change=1,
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
