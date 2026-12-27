"""Multi-file tests: do not concatenate sources before checking imports."""
from pathlib import Path
import subprocess
import tempfile


def suite(exe, root):
    count = 0

    def check(title, files, expected, error=False, args=("main.delta",)):
        nonlocal count
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for path, text in files.items():
                target = base / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf8")
            paths = [str(base / name) for name in args]
            result = subprocess.run([exe, *paths], capture_output=True, text=True,
                                    timeout=10, cwd=root)
            output = result.stdout + result.stderr
            if result.returncode != int(error) or expected not in output:
                raise RuntimeError(title + "\n" + output)
            print("ok", title)
            count += 1

    lessons = root / "textbook/lessons"
    names = ["modules/left.delta", "modules/right.delta"]
    libs = {f: (lessons / f).read_text() for f in names}
    main = (lessons / "19.delta").read_text()
    left = 'import "modules/left.delta";\n'
    right = 'import "modules/right.delta";\n'

    def example(title, body, expected, error=False, **extra):
        check(title, {**libs, **extra, "main.delta": body}, expected, error)

    example("same names in two systems", main, "PASS Right.S.Check = Right.L.Q")
    example("wrong module proof", main.replace("Right.S.Result", "Left.S.Result"),
            "this system or an ancestor", True)
    example("private proof", left + "print Left.S.First;", "private or unimported", True)
    example("qualified public proof", left + "print Left.S.Result;", "Left.L.P")
    example("qualified class with foreign object", left + right +
            "expr $a : Left.L.F = Right.L.P;", "foreign constructor", True)
    example("no implicit open", left + "print S.Result;", "expected expression", True)
    example("public parent proof", left + """
        system Child extends Left.S {}
        proof Test in Child : P { 1. P by proof Left.S.Result; }
    """, "PASS Child.Test")
    example("qualified ancestor across module boundary", left + """
        system Middle extends Left.S {}
        system Leaf extends Middle {}
        proof Test in Leaf : P := proof Left.S.Result;
    """, "PASS Leaf.Test")
    example("module cannot re-export by accident", 'import "middle.delta"; print Left.S.Result;',
            "private or unimported", True, **{"middle.delta": "module Middle; " + left})
    check("same file by two paths", {**libs, "main.delta": left + left + "print Left.S.Result;"},
          "Left.L.P", args=(names[0], "main.delta"))
    check("diamond and relative path", {**libs,
          "a/branch.delta": 'import "../modules/left.delta";',
          "b/branch.delta": 'import "../modules/./left.delta";',
          "main.delta": 'import "a/branch.delta"; import "b/branch.delta";' + left +
                        "print Left.S.Result;"}, "Left.L.P")
    check("self import", {"main.delta": 'import "./main.delta";'}, "cyclic import", True)
    check("mutual import", {"main.delta": 'import "b.delta";', "b.delta": 'import "main.delta";'},
          "cyclic import", True)
    check("missing dependency", {"main.delta": 'import "absent.delta";'}, "absent.delta", True)
    check("duplicate module", {"main.delta": 'module M; import "b.delta";',
          "b.delta": "module M;"}, "duplicate module", True)
    check("module diagnostic location", {"main.delta": 'import "b.delta";',
          "b.delta": "module B;\nsystem S using Missing {}"}, "b.delta:2", True)

    data = """module Data;
        language L { T ::= A | B; }
        system S using L { derive L.T; axiom Start: A; }
        expr $x : L.T = B;
        private translation Secret: S -> S { identity pass: L.T; }
        translation Public: S -> S {
            fold swap: L.T -> L.T { A => B; B => A; }
        }
        private system Aux using L {}
    """
    def use(title, code, expected, error=False):
        check(title, {"lib.delta": data, "main.delta": 'import "lib.delta";' + code},
              expected, error)

    use("implicit translation skips private group",
        "expr $x : Data.L.T = Data.S[[B]]; print $x;", "Data.L.A")
    use("no private translation call", "expr $x : Data.L.T = Data.Secret.pass(A);",
        "private or unimported", True)
    use("no private system quotation", "print system_code(Data.Aux);",
        "private or unimported", True)
    use("module expr stays local", "print $x;", "expected expression", True)
    use("program retains qualified names", "print program(Data.Public.swap);",
        "Function(Data.Public.swap")
    use("qualified translation call", "expr $x : Data.L.T = Data.Public.swap(A); print $x;", "Data.L.B")
    use("cross-module rule import", """
        language More extends Data.L { T += C; }
        system Wide using More { import Data.S Start as Base; }
        proof Example in Wide : A { 1. A by Base; }
    """, "PASS Wide.Example")
    use("proof in anonymous client", "proof Check in Data.S : A { 1. A by Start; }",
        "PASS Data.S.Check")
    check("deferred calls cannot access a later private translation",
          {"early.delta": """module Early;
             language L { T ::= A; }
             system S using L {}
             translation Leak: S -> S { map f($x:L.T)->L.T { Data.Secret.pass($x) } }
          """, "lib.delta": data}, "private or unimported", True, ("early.delta","lib.delta"))
    check("late import", {"main.delta": 'language L { T ::= A; } import "x.delta";'},
          "must precede", True)
    check("library-local translation remains usable", {
        "lib.delta": data + "expr $y : L.T = Secret.pass(A); print $y;",
        "main.delta": 'import "lib.delta";'}, "Data.L.A")
    check("named client owns its new proof", {
        "lib.delta": data,
        "middle.delta": 'module Client; import "lib.delta"; proof Check in Data.S : A { 1. A by Start; }',
        "main.delta": 'import "middle.delta"; print Client.Data.S.Check;'}, "Data.L.A")
    check("namespace cannot be shadowed", {"lib.delta": data,
        "main.delta": 'module User; import "lib.delta"; language Data { T ::= A; }'},
        "shadows imported module", True)
    check("local reflection qualifies the system", {
        "main.delta": data + "print system_code(S);"}, "System(Data.S, Language(Data.L")
    check("local reflection qualifies the translation", {
        "main.delta": data + "print endpoints(Public);"}, "Endpoints(Data.S, Data.S)")
    check("private language cannot be referenced", {
        "lib.delta": "module M; private language L { F ::= P; }",
        "main.delta": 'import "lib.delta"; system S using M.L {}'}, "private or unimported", True)
    check("operator tables are module-local", {
        "left.delta": 'module A; language L { F ::= P | F "+" F as Sum left 50; }',
        "right.delta": 'module B; language L { F ::= P | F "+" F as Sum right 50; }',
        "main.delta": """import "left.delta"; import "right.delta";
            expr $x:A.L.F = P + P + P;
            expr $y:B.L.F = P + P + P;
            print $x; print $y;"""}, "A.L.Sum(A.L.Sum(A.L.P, A.L.P), A.L.P)\nB.L.Sum(B.L.P, B.L.Sum(B.L.P, B.L.P))")
    check("named theory imports private condition implementation", {
        "lib.delta": """module Test;
            language L { F ::= P | Q; }
            system S using L {
                condition ok($x:L.F);
                rule Accept($x:L.F) { where ok($x); conclude $x; }
            }
            implement S.ok { match $x { P => true, Q => false } }
        """,
        "main.delta": 'import "lib.delta"; proof Bad in Test.S : Q { 1. Q by Accept; }'},
        "condition rejected #Test.S.ok", True)
    return count
