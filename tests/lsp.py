"""End-to-end tests. Run with python -B tests/lsp.py ./delta."""
import json
from pathlib import Path
from queue import Queue
from subprocess import PIPE, Popen
import sys
import tempfile
from threading import Thread


def test(root, exe):
    server = Path(__file__).resolve().parents[1] / "src" / "lsp.py"
    proc = Popen([sys.executable, "-B", server, "--delta", exe], stdin=PIPE, stdout=PIPE)
    messages = Queue()

    def read():
        while header := proc.stdout.readline():
            assert header.startswith(b"Content-Length:")
            assert proc.stdout.readline() == b"\r\n"
            messages.put(json.loads(proc.stdout.read(int(header.split(b":")[1]))))

    def send(method, params=None, **extra):
        raw = json.dumps(dict(jsonrpc="2.0", method=method, params=params, **extra),
                         ensure_ascii=False).encode()
        proc.stdin.write(f"Content-Length: {len(raw)}\r\n\r\n".encode() + raw)
        proc.stdin.flush()

    def receive():
        return messages.get(timeout=10)

    def update(path, version, source):
        doc = dict(uri=path.as_uri(), version=version)
        if version == 1:
            send("textDocument/didOpen", dict(textDocument=dict(**doc, languageId="delta", text=source)))
        else:
            send("textDocument/didChange", dict(textDocument=doc, contentChanges=[dict(text=source)]))

    def result(path, version):
        message = receive()
        assert message["method"] == "textDocument/publishDiagnostics", message
        params = message["params"]
        assert params["uri"] == path.as_uri() and params.get("version") == version, message
        return params["diagnostics"]

    Thread(target=read, daemon=True).start()
    try:
        send("initialize", dict(rootUri=root.as_uri(), capabilities={}), id=1)
        assert receive()["result"]["capabilities"]["textDocumentSync"]["change"] == 1
        send("initialized", {})
        lib = root / "lib.delta"
        entry = root / "未保存 proof.delta"
        original = "language L { F ::= A | B; } system S using L { axiom Given: A; }"
        lib.write_text(original, encoding="utf-8")
        text = 'import "lib.delta";\nproof Test in S : A := Given; // 😀'
        update(entry, 1, text)
        assert not result(entry, 1)
        update(entry, 2, text.replace(": A", ": B"))
        problem, = result(entry, 2)
        assert problem["severity"] == 1 and "mismatch" in problem["message"], problem
        end = problem["range"]["end"]
        assert end == dict(line=1, character=len(text.splitlines()[1])+1), end
        update(entry, 3, "bad")
        update(entry, 4, text)
        update(entry, 2, "stale")
        assert not result(entry, 4)
        update(lib, 1, original.replace(": A", ": B"))
        assert not result(lib, 1)
        assert result(entry, 4)
        send("textDocument/didClose", dict(textDocument=dict(uri=lib.as_uri())))
        assert not result(lib, None)
        assert not result(entry, 4)
        assert not entry.exists() and lib.read_text(encoding="utf-8") == original
        update(entry, 5, 'import "../outside.delta";')
        assert "workspace" in result(entry, 5)[0]["message"]
        send("shutdown", id=2)
        assert receive()["id"] == 2
        send("exit")
        assert proc.wait(timeout=5) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp).resolve(), Path(sys.argv[1]).resolve())
    print("LSP integration passed")
