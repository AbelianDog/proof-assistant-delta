"""Focused namespace and template checks."""
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
example = (Path(__file__).resolve().parents[1] / 'examples/proofs/namespaces.delta').read_text()

def check(code, error=''):
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / 'test.delta'
        file.write_text(code)
        r = subprocess.run([exe, '--brief', file], text=True, capture_output=True, timeout=5)
        output = r.stdout + r.stderr
        assert r.returncode == int(bool(error)) and error in output, (code, output)
        return output


assert 'PASS L.Again' in check(example)
check(example.replace('Right.Formula;', 'Formula;'), 'ambiguous name Formula')
check(example.replace('open Left;','open Right; open Left;'), 'ambiguous name Formula')
check(example.replace('R.Id','L.Id'), 'unknown qualified proof')
check(example.replace('theorem Second in R : A','theorem Second in R : Left.A'), 'unknown object')
check(example + 'namespace Left { Formula += Bad(); }', 'closed grammar')
check(example + 'open Unknown;', 'unknown namespace')
check(example + 'namespace Local { open Right; }')
check(example.replace('open Right;', 'namespace Local { open Right; }') + 'symbol B : Formula;')
check(example + 'namespace Left { system Copy using Left { axiom X : A; } } theorem One in Left.Copy : A := X')
check(example + 'language More extends Left { Formula += Extra(); } system M using More { axiom X : A -> Extra; }')
check(example + 'theorem schema Identity($p:Formula) in R : $p -> $p := Id')
check(example + 'expr $x : Right.Formula := Right.Imp(A,A);')
check(example + 'expr $x : Left.Formula := Left.Imp(A,A);')
check(example + 'expr $x : Left.Formula := Right.Imp(A,A);', 'foreign constructor')
check(example + 'namespace Left { abbr Twice($p:Formula) : Formula = $p; }', 'invalid abbreviation')
check('namespace N { language A { F ::= P(); } system S using A { axiom X: P; } } open N; theorem One in S : P := X')
check('namespace N { language A { F ::= P(); } } namespace Temp { open N; } system S using A {}','invalid system')
check('namespace N { language A { F ::= P(); } } namespace M { language A { F ::= Q(); } } open N; open M; system S using A {}','ambiguous name A')
check(example + 'namespace Notes { theorem Copy in L : A -> A := First } open Notes; theorem Use in L : A -> A := Copy')
check(example + 'namespace Notes { theorem Copy in L : A -> A := First } theorem Use in L : A -> A := Copy','unknown rule')
check(example + 'namespace Notes { theorem Copy in L : A -> A := First } theorem Use in L : A -> A := Notes.L.Copy')
check('language A { F ::= X; } language B { F ::= X; } system One using A {} system Two using B {} translation AB: One -> Two { map f($x:A.F) -> B.F { match $x { A.X => B.X } } } expr $x:B.F = One[[X]];')
mixed=(Path(__file__).resolve().parents[1]/'examples/proofs/mix-display.delta').read_text()
check(mixed)
check(mixed.replace('Triple($p,$c,$q)', 'Triple($p,$c)'), 'display arity mismatch')
print('Namespace and display checks passed')
