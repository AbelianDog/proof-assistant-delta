"""Check the grammar cutover independently of unmigrated projects."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from lsp import Worker, diagnostic

worker = Worker(Path(sys.argv[1]).resolve(), root)
path = root / "examples/grammar.delta"

def check(source, status=0):
    data = source.encode()
    result = worker.request(f"{path}\n{path}\n{len(data)}\n".encode() + data)
    assert result[0] == status, (source, result[:2])
    return worker.grammars

try:
    model = check("language L { F ::= bot | Bot | Zero() | S(F); }")["L"]
    arms = model["rows"][0]["choices"]
    assert [arm["kind"] for arm in arms] == ["Identifier", "Identifier", "Ctor", "Ctor"]
    check("language L { V ::= #lower_#num; } symbol x_1 : V; language M extends L {}")
    check("language L { Fun ::= #lower; T ::= X | Fun(T*); } symbol f : Fun(2);")
    check('language L { V ::= x; F ::= Bot() | "all" ($x:V) ($p:F) as All prefix 10 binds $x in $p; }')
    arithmetic = "language L { T ::= Z() | S(T); } system A using L { abbr #nat = Z | S; }"
    check(arithmetic)
    check(arithmetic.replace("#nat","nat"), 1)
    check("language L scoped {}", 1)
    check("language L { V ::= #lower_#num; } symbol x1 : V;", 1)
    for arm in ("identifier", "identifier(x)", "indexed(x)", "ident::Greek",
                "ident::SmallLetter[nat]", "x1", "nat", "X; symbol Fun(F*) : F",
                'x | "all" F F as All binder',
                *('X | F "+" F as Add '+fix+' 10' for fix in ("left","right","non"))):
        check("language L { F ::= "+arm+"; }", 1)
    source = 'language L { Var ::= #lower_#num; }\nsymbol x, x_0, xyz_1 : Var;\nsymbol y : Var;'
    data = source.encode()
    status, message = worker.request(f"{path}\n{path}\n{len(data)}\n".encode() + data)[:2]
    assert status == 1 and "near xyz_1:" in message, message
    issue = diagnostic(path, source, message, 1)
    assert issue["data"]["rejectPreview"]
    assert issue["range"] == {"start": {"line": 1, "character": 15},
                              "end": {"line": 1, "character": 20}}, issue
    assert not diagnostic(path, source, message, 2)["data"]["rejectPreview"]
    check(source.replace("xyz_1", "z_1"))
    print("Grammar cutover checks passed")
finally:
    worker.stop()
