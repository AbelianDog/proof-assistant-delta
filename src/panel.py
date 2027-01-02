"""Local, single-file playground. Source edits live only in the browser/session."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import json
from pathlib import Path
import secrets
import threading

from lsp import Server, word_sources

WEB = Path(__file__).resolve().parents[1] / "editors/vscode/web"


class Preview(Server):
    def __init__(self, exe, root, path):
        super().__init__(exe)
        self.root, self.path = root, path
        self.index_words = True
        self.ready = threading.Event()

    def publish(self, uri, version, diagnostics):
        self.result = dict(grammars=self.grammars, imports=self.word_imports, diagnostics=diagnostics, lines=self.hovers[uri], proofs=self.proofs[uri])
        self.ready.set()

    def progress(self, uri, version, state):
        self.stream(state)

    def preview(self, text, stream=None):
        with self.lock:
            self.stream = stream
            self.proof_states = bool(stream)
            self.ready.clear()
            self.docs[self.path] = (self.path.as_uri(), self.generation + 1, text)
            self.invalidate()
        if not self.ready.wait(125):
            raise TimeoutError("Delta session timed out")
        return self.result

    def close(self):
        with self.lock:
            self.shutdown = True
            self.invalidate()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not log the private URL.

    def reply(self, data, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionError, TimeoutError):
            pass

    def valid(self, suffix):
        return (self.headers.get("Host") == self.server.host
                and self.path == self.server.prefix + suffix)

    def do_GET(self):
        if self.valid(""):
            page = (WEB / "index.html").read_text(encoding="utf-8")
            page = page.replace("</body>", '<script nonce="NONCE" src="design.js"></script></body>')
            page = page.replace("NONCE", secrets.token_hex(16)).replace("ASSET/", "")
            self.reply(page.encode(), "text/html")
        elif self.valid("manual.js"):
            self.reply((WEB / "manual.js").read_bytes(), "text/javascript")
        elif self.valid("panel.js"):
            self.reply((WEB / "panel.js").read_bytes(), "text/javascript")
        elif self.valid("design.js"):
            self.reply((WEB / "design.js").read_bytes(), "text/javascript")
        elif self.valid("words.js"):
            self.reply((WEB / "words.js").read_bytes(), "text/javascript")
        elif self.valid("katex.min.js"):
            self.reply((WEB / "katex.min.js").read_bytes(), "text/javascript")
        else:
            self.send_error(404)

    def do_POST(self):
        if (not self.valid("check") or self.headers.get("Origin") != "http://" + self.server.host
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        session = self.server.session
        try:
            length = int(self.headers.get("Content-Length", -1))
            if not 0 < length <= 64 * 1024 * 1024:
                return self.send_error(413)
            item = json.loads(self.rfile.read(length))
            if not isinstance(item, dict) or not isinstance(item.get("text", ""), str):
                return self.send_error(400)
            result = dict(name=session.path.name)
            if "text" not in item:
                result["text"] = session.path.read_text(encoding="utf-8")
                if item.get("loadOnly") is True:
                    result["imports"] = word_sources(session.root, session.path, {session.path: ("", 0, result["text"])})
                    return self.reply(json.dumps(result).encode(), "application/json")
                item["text"] = result["text"]
            item["text"].encode("utf-8")
            with self.server.serial:
                if item.get("stream") is True:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/x-ndjson")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    if "text" in result:
                        self.wfile.write(json.dumps(result).encode()+b"\n")

                    def emit(state):
                        try:
                            self.wfile.write(json.dumps(dict(name=result["name"], state=state)).encode()+b"\n")
                        except OSError:
                            pass

                    try:
                        emit(session.preview(item["text"], emit))
                    except TimeoutError as exc:
                        self.wfile.write(json.dumps(dict(failure=str(exc))).encode()+b"\n")
                    return
                result["state"] = session.preview(item["text"])
        except (ValueError, OSError) as exc:
            result = dict(failure=str(exc))
        self.reply(json.dumps(result).encode(), "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--delta", type=Path, default=Path("delta.exe" if os.name == "nt" else "delta"))
    args = parser.parse_args()
    path = args.file.resolve(strict=True)
    if path.suffix != ".delta" or not path.is_relative_to(Path.cwd().resolve()):
        parser.error("Choose a .delta file within the current workspace")
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        http.serial = threading.Lock()
        http.host = "127.0.0.1:" + str(http.server_port)
        http.prefix = "/" + secrets.token_urlsafe(24) + "/"
        http.session = Preview(args.delta.resolve(strict=True), Path.cwd().resolve(), path)
        print("http://" + http.host + http.prefix, flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            http.session.close()


if __name__ == "__main__":
    main()
