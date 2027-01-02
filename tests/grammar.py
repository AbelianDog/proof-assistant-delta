"""Check the editor grammar protocol with real source overlays."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from lsp import Worker

worker = Worker(Path(sys.argv[1]).resolve(), root)
path = root / "examples/proofs/scopes.delta"

def check(text, status=0):
    raw = text.encode()
    result = worker.request(f"{path}\n{path}\n{len(raw)}\n".encode() + raw)
    assert result[0] == status, result[:2]
    return worker.grammars

try:
    check("language Old { sort F; ctor A(): F; }", 1)
    check("language Old { F ::= X; ctor Op(F): F; }", 1)
    inherited = ("language L { V ::= x; T ::= V | F(T); } "
                 "system S using L { axiom A: F(x); } "
                 "language M extends L { T += Z; } "
                 "system U using M { import S A as Original; } ")
    check(inherited + "theorem Test in U : F(x) := Original")
    check(inherited + "theorem Bad in U : F(Z) := Original", 1)
    base = 'language Base { V $x ::= #lower; T $t, $u ::= V | Zero() | T "+" T as Add infixl 30; }'
    child = 'language More extends Base { T += Seq(T*) | Let(($x:V),($a:T),($b:T)) binds $x in $b; }'
    source = base + '\n' + child
    model = check(source)["More"]
    assert model["base"] == "Base"
    row = model["rows"][1]
    assert row["names"] == ["t", "u"]
    assert row["choices"][2]["operator"] == dict(symbol="+",fix="left",power=30,after=[])
    assert row["choices"][3]["fields"] == [dict(sort="T",repeat=True)]
    assert row["choices"][4]["binds"] == [[0,2]]
    layout = 'display More { Add($x,$y) := "$y$ plus $x$"; }'
    assert check(source+layout)["More"]["displays"]["Add"]["params"] == ["$x","$y"]
    assert not check(source+layout[:-1],1)["More"]["displays"]
    assert "More" not in check(base+child[:-1],1)
    assert check(source.replace("30","40"))["More"]["rows"][1]["choices"][2]["operator"]["power"] == 40
    for file in ["examples/hover.delta","examples/proofs/mix-display.delta","examples/proofs/scopes.delta"]:
        check((root / file).read_text(encoding="utf8"))
    guard = check((root / "examples/guards.delta").read_text(encoding="utf8"))["GuardLanguage"]
    quantifier = guard["rows"][-1]["choices"][-1]
    assert quantifier["alias"] == r"$\forall$" and quantifier["binds"] == [[0,1]]
    dependency = root / "examples/proofs/virtual-grammar.delta"
    child = b'import "virtual-grammar.delta"; language Derived extends Library.Base {}'
    for power in (20, 35):
        parent = ("module Library; " + base.replace("30",str(power))).encode()
        packet = (f"{path}\n{path}\n{len(child)}\n".encode()+child+
                  f"{dependency}\n{len(parent)}\n".encode()+parent)
        assert worker.request(packet)[0] == 0
        derived = worker.grammars["Derived"]
        assert derived["base"] == "Library.Base"
        assert derived["rows"][1]["choices"][-1]["operator"]["power"] == power
    print("Grammar session checks passed")
finally:
    worker.stop()
