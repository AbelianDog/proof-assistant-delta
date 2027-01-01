"""Focused grammar and first-order checks. Run with the Delta executable."""
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
demo = (Path(__file__).resolve().parents[1] / 'use-experience/trans.delta').read_text(encoding='utf8')

def check(source, error=None):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'demo.delta'
        path.write_text(source, encoding='utf8')
        result = subprocess.run([exe, '--brief', path], capture_output=True, text=True, timeout=5)
        output = result.stdout + result.stderr
        assert result.returncode == int(error is not None), output
        if error:
            assert error in output, output
        return output

assert 'PASS FOL.Symmetry' in check(demo)
check(demo.replace('ident::Greek', 'ident::SmallLetter'), 'invalid representative phi')
check(demo.replace('phi, psi', 'phi, phi'), 'duplicate representative')
check(demo + '''
theorem Capture in FOL : (forall x, forall y, Edge(x,y)) -> (forall y, Edge(y,y)) :=
    Inst with $t := y
''', 'condition rejected')
for family in ['SmallLetter', 'Any', 'SmallWord']:
    check('language L { Formula p ::= ident::' + family + '; }')
check('language L { Formula p ::= Bot; }', 'invalid representative p')
check('language L { Formula p ::= ident::BigLetter; }', 'invalid representative p')
check('language L { Formula p ::= p | Bot; }')
print('Representative checks passed')
