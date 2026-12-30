"""End-to-end tests. Run with python -B tests/lsp.py ./delta."""
import json
from pathlib import Path
from queue import Queue
from subprocess import PIPE, Popen, run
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
        hover = dict(textDocument=dict(uri=entry.as_uri()), position=dict(line=1, character=1))
        send("textDocument/hover", hover, id=3)
        assert receive()["result"]["contents"]["value"] == "S.Test : A"
        update(entry, 2, text.replace(": A", ": B"))
        problem, = result(entry, 2)
        assert problem["severity"] == 1 and "mismatch" in problem["message"], problem
        end = problem["range"]["end"]
        assert end == dict(line=1, character=len(text.splitlines()[1])+1), end
        send("textDocument/hover", hover, id=4)
        assert receive()["result"] is None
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
        source = (Path(__file__).resolve().parents[1] / "examples/proofs/goals.delta").read_text(encoding="utf-8")

        def inspect(version, draft, marker, expected):
            update(entry, version, draft)
            issue, = result(entry, version)
            assert issue["severity"] == 2 and expected in issue["message"], issue
            row = next(i for i, line in enumerate(draft.split("\n")) if marker in line)
            assert issue["range"]["start"]["line"] == row, issue
            hover["position"]["line"] = row
            send("textDocument/hover", hover, id=version)
            value = receive()["result"]["contents"]["value"]
            assert expected in value, value
            return value

        prefix = source.split("    3. Q")[0].rstrip()
        assert "2. P" in inspect(6, prefix, "2. P by Given", "Goal 1 |- Q")
        draft = source.replace("(MP 1 2)", "(MP 1 ?)")
        assert "1. P → Q" in inspect(7, draft, "MP 1 ?", "Goal 1 |- P")
        transfer = source.replace(" solving {\n    1. NewFact;\n}", "")
        assert "transfer step 1" in inspect(8, transfer, "via After", "|- New")
        update(entry, 9, source)
        assert not result(entry, 9)
        send("textDocument/hover", hover, id=10)
        assert receive()["result"]["contents"]["value"] == "Target.Changed : Both(New, Old)"
        send("shutdown", id=2)
        assert receive()["id"] == 2
        send("exit")
        assert proc.wait(timeout=5) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def incremental(root, exe):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    # Avoid importing this test module, which has the same basename.
    from lsp import Worker, word_sources
    entry, dep = root/"editor.delta", root/"other.delta"
    overlay = {entry: ("", 1, 'import "other.delta";'), dep: ("", 2, 'axiom Overlay: Q;')}
    assert word_sources(root, entry, overlay) == [dict(file="other.delta", text="axiom Overlay: Q;")]

    worker = Worker(exe, root)
    path = root / "session.delta"
    lib = root / "library.delta"

    def check(source, valid, reuse=None, checked=None, overlay=None):
        def buffer(file, text):
            raw = text.encode()
            return f"{file}\n{len(raw)}\n".encode() + raw

        packet = f"{path}\n".encode() + buffer(path, source)
        if overlay is not None:
            packet += buffer(lib, overlay)
        status, message, lines, restored, ran = worker.request(packet)
        cold = run([exe, "--editor"], input=packet, cwd=root, capture_output=True, timeout=10)
        assert (status, message) == (cold.returncode, cold.stderr.decode().replace("\r\n", "\n").rstrip()), (message, cold.stderr)
        assert status == (2 if valid is None else 0 if valid else 1), message
        if reuse is not None:
            assert restored == reuse, (restored, reuse)
        if checked is not None:
            assert ran == checked, (ran, checked)
        return lines

    try:
        prefix = "language L { F ::= A | B; }\nsystem S using L { axiom X: A; }\n"
        earlier = prefix + "proof One in S : A := X;\n"
        full = earlier + "proof Two in S : A := proof S.One;"
        check(full, True, 0, 4)
        check(full, True, 4, 0)
        seq = prefix + "proof Steps in S : A := A by X;"
        check(seq, True)
        check(seq+"\nB by X;",False)
        check(seq+"\nA by X;",True)
        check(full,True)
        bad = full.replace("Two in S : A", "Two in S : B")
        assert check(bad, False, 3, 0) == {2: "S.One : A"}
        check(full, True, 3, 1)
        # The first declaration has fallen out of the three recent checkpoints.
        check(full.replace("axiom X: A", "axiom X: B"), False, 0, 2)
        check(full, True, 1, 3)
        check(earlier, True, 3, 0)
        check(earlier + "proof Three in S : A := proof S.Two;", False, 3, 0)
        check(earlier + "system Bad using L { axiom Y: A; ", False, 3, 0)
        check(earlier + "system Bad using L { axiom Y: B; }", True, 3, 1)
        check('print 123;\n' + prefix, True, 0, 3)
        lib.write_text(prefix, encoding="utf-8")
        imported = 'import "library.delta";\nproof One in S : A := X;'
        check(imported, True, 0, 1)
        check(imported, False, 0, 0, prefix.replace("X: A", "X: B"))
        check(imported, True, 0, 1)
        lib.write_text(prefix.replace("X: A", "X: B"), encoding="utf-8")
        check(imported, False, 0, 0)
        scoped = """module Test;
language Base { F ::= A; }
language Child extends Base { F += B; }
system T using Child { axiom X: A; }
proof Here in T : A := X;
"""
        check(scoped, True, 0, 4)
        check(scoped.replace("Here", "Again"), True, 3, 1)
        check(scoped.replace("axiom X: A", "axiom X: B"), False, 2, 1)
        notation = """language Logic { F ::= A | F "+" F as Add left 10; }
system T using Logic { axiom X: A + A; }
proof Here in T : A + A := X;"""
        check(notation, True, 0, 3)
        check(notation.replace('"+"', '"*"'), False, 0, 1)
        check(notation, True, 0, 3)
        # User output must stay separate from session frames.
        check(notation + "\nprint T.Here;", True, 3, 1)
        numbered = prefix + """proof Again in S : A {
    1. A by X;
}
"""
        assert check(numbered, True, 0, 3)[3] == "S.Again #1 by X : A"
        draft = numbered.replace("by X;", "by ?;")
        check(draft, None, 2, 0)
        check(prefix + "proof Fake in S : A := proof S.Again;", False, 2, 0)
        assert not check(numbered.replace("A by X", "B by X"), False, 2, 0)
        assert check(numbered, True, 2, 1)[2] == "S.Again : A"
        # A failed declaration must not contribute its implicit names or rules.
        check(prefix + "system Aborted using L { axiom Partial: A; ", False, 2, 0)
        check(prefix + "proof Fake in Aborted : A := Partial;", False, 2, 0)
        check(prefix + "system Aborted using L { axiom Fixed: B; }", True, 2, 1)
        short = """language L { F ::= A | B | Imp(F,F); }
abbr Twin($p:F):F = Imp($p,$p);
system S using L { axiom X: Imp(A,A); }
theorem One in S: Twin(A) := X
theorem Two in S: Imp(A,A) := X"""
        shown = check(short, True)
        assert shown[3] == "S.One : Twin(A)", shown
        assert shown[4] == "S.Two : Imp(A, A)", shown
        pending = check(short + "\ntheorem Next in S : Twin(B) := ?", None)
        assert "Goal 1 |- Twin(B)" in pending[5], pending
        assert check(short.replace("Twin", "Both"), True)[3] == "S.One : Both(A)"
        wrapped = """language L { F ::= A | B | Imp(F,F); }
abbr Twin($p:F):F = Imp($p,$p);
system S using L { axiom X: Imp(A,A); rule Join($p:F){ premise $p; conclude Imp($p,$p); } }
system T extends S {}
translation Embed: S -> T { map keep($p:F)->F { $p } }
theorem Inspect in T : Imp(S[[Twin(A)]],S[[Twin(A)]]) :=
"""
        def goal(commands):
            return next(v for v in check(wrapped+commands, None).values() if 'Goal 1 |-' in v)
        assert 'Goal 1 |- Imp(S[[Twin(A)]], S[[Twin(A)]])' in goal('')
        assert 'Goal 1 |- Imp(Twin(A), Twin(A))' in goal('unfold S.')
        assert 'Goal 1 |- Imp(Imp(A, A), Twin(A))' in goal('unfold S.\nunfold Twin at 1.')
        assert 'Goal 1 |- Imp(S[[Twin(A)]], S[[Twin(A)]])' in goal('')
        check(wrapped+'unfold S.\nJoin X',True)
        digits = ("language Numbers { T ::= Z | S(T); F ::= At(nat,T); }\n"
                  "system N using Numbers { abbr nat = Z | S; axiom X: At(20,2); }\n"
                  "proof Two in N: At(20,S(S(Z))) := X;")
        assert check(digits, True)[2] == "N.Two : At(20, 2)"
        check(digits.replace("abbr nat = Z | S;", ""), False)
        assert check(digits, True)[2] == "N.Two : At(20, 2)"
        guarded = digits + """
system More extends N {
    condition isTwenty($i:nat) { eq($i,20) }
    rule Guard() { where isTwenty(20); conclude At(30,3); }
}
proof Three in More: At(30,S(S(S(Z)))) := Guard;"""
        assert check(guarded, True)[guarded.count("\n")] == "More.Three : At(30, 3)"
        check(guarded.replace("where isTwenty(20)", "where isTwenty(30)"), False)
        # Changing an imported file in another directory with the same
        # filename must invalidate previous proof results.
        lib.write_text(prefix, encoding="utf-8")
        check(imported, True, 0, 1)
        other = root / "other"
        other.mkdir()
        (other / lib.name).write_text(prefix.replace("X: A", "X: B"), encoding="utf-8")
        check(imported.replace("library.delta", "other/library.delta"), False, 0, 0)
    finally:
        worker.stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp).resolve(), Path(sys.argv[1]).resolve())
        incremental(Path(tmp).resolve(), Path(sys.argv[1]).resolve())
    print("LSP integration passed")
