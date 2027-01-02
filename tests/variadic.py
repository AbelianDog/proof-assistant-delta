"""Run with python -X utf8 tests/variadic.py ./delta.exe."""
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
example = (Path(__file__).resolve().parents[1] / 'examples/proofs/variadic.delta').read_text()

def check(code, error=''):
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / 'test.delta'
        file.write_text(code)
        r = subprocess.run([exe, '--brief', file], text=True, capture_output=True, timeout=5)
        output = r.stdout + r.stderr
        assert r.returncode == int(bool(error)) and error in output, (code, output)
        return output


assert 'PASS Equality.Nested' in check(example)
check(example+'expr $x : Term = Frame(x);','arity')
check(example+'expr $x : Term = Frame(x,Tuple());','sort mismatch')
check(example+'expr $x : Term = Frame(Tuple(),x,y);','sort mismatch')
rows=(Path(__file__).resolve().parents[1]/'examples/proofs/segments.delta').read_text()
assert 'PASS RowsLogic.Row' in check(rows)
check(rows.replace('x: Var, y: Var, t: Term','x,y,t'),'ambiguous parameter')
check(rows.replace('x: Var','Zero: Var'),'no matching')
check(rows.replace('x: Var, y: Var, t: Term','x,y: Var,t: Term'))
check(rows.replace('x: Var, y: Var, t: Term','Zero,x'))
check(rows.replace('x: Var, y: Var, t: Term',''))
check(rows.replace('Var*, Term*','Term*, Term*'),'ambiguous parameter')
check(rows+'expr $a : Term = $row[t := Zero];')
check(rows+'expr $a : Term = $row[x := Zero];','incompatible position')
check(example.replace('Term*, Var','Term*, Var, Term*').split('system')[0]+
      'expr $a : Term = Frame(x, y: Term, z: Var, x: Term);')
check(example.replace('Tuple(Term*)','Tuple(Unknown*)'),'unknown sort')
check(example+"""
expr $p : Term = Frame(x,x,x,y);
expr $t : Term = Tuple(z);
expr $q : Term = $p[y := $t];
""",'incompatible position')
check(example+"""
expr $p : Term = Frame(x,z,z,y);
expr $t : Term = Tuple(x);
expr $q : Term = $p[z := $t];
theorem Expanded in Equality : Tuple($q,Frame(x,Tuple(x),Tuple(x),y)) := Refl
""")
check(rows+'''
abbr RowOf($x:Var,$t:Term):Term = Frame($x:Var,$t:Term);
expr $b : Term = RowOf(x,y);
theorem Same in RowsLogic : Frame($b:Term) := Id with $p := Frame(x:Var,y:Term)
''')
check(rows+'''
system Copy extends RowsLogic {}
translation Keep: RowsLogic -> Copy { map keep($p:Term)->Term { $p } }
theorem Quoted in Copy : Frame(RowsLogic[[Frame(x:Var,y:Term)]]:Term) := Id
''')
check(rows+'''
theorem Different in RowsLogic : Frame(Frame(x:Var):Term) := Id with $p := Frame(x:Term)
''', 'mismatch')
print('Variadic constructors passed')
