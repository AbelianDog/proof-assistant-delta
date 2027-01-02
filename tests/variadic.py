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
check(example.replace('Term*, Var','Term*, Var, Term*'),'multiple variable')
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
print('Variadic constructors passed')
