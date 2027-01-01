"""Run with python -X utf8 tests/subscripts.py ./delta.exe."""
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
example = (Path(__file__).resolve().parents[1] / 'examples/proofs/subscripts.delta').read_text()

def check(code, error=''):
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / 'test.delta'
        file.write_text(code)
        r = subprocess.run([exe, '--brief', file], text=True, capture_output=True, timeout=5)
        output = r.stdout + r.stderr
        assert r.returncode == int(bool(error)) and error in output, (code, output)
        return output

assert 'PASS Logic.Example' in check(example)
for bad in ('x0','x_','x_i','x_1_2'):
    check(example.replace('x_0', bad), 'does not match')
check(example.replace('Function(1)', 'Function(2)'), 'arity')
check(example.replace('binds $x in $phi','binds $phi in $x'), 'expected binding name')
check(example.replace('R(x_0,x_1)', 'forall x_1, R(x_0,x_1)')
      .replace('R(f_0(c),x_1)', '(forall x_1, R(x_1,x_1))').replace(':= f_0(c)', ':= x_1'),
      'condition rejected')
check(example + '''
theorem Shadow in Logic :
    (forall x, forall x, R(x,c)) -> (forall x, R(x,c)) :=
    Inst with $t := c
''')
check('language L { N ::= #num; }', 'unknown identifier class')
for family, name in [('lower_#any','x_i'),('upper','P'),('lowerword','abc'),('upperword','ABC'),
                     ('capital','Abc'),('greek_#num','phi_0'),('any','AbC')]:
    check(f'language L {{ V ::= #{family}; }} expr $v : V = {name};')
check('language L { V ::= #any; } symbol abc1 : V;', 'does not match')
check('language L { V ::= #lower_#num; T ::= #any_#num; } expr $v : V = x_0;', 'ambiguous identifier')
check('''language L { T ::= Z() | S(T) | T "!" as Fact postfix 80
    | T "+" T as Add infixl 60 | Pack(T*2,T); }
system N using L { abbr #nat = Z | S; axiom A: 1 + 0! + 0; }
theorem Check in N : Add(Add(S(Z), Fact(Z)),Z) := A
expr $packed : T = Pack(Z,Z,Z);
''')
print('Subscript and notation checks passed')
