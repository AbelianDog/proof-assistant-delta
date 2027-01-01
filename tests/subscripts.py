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
check(example+'''
expr "R(x,c)" : Formula := R(x,c);
expr $copy : Formula = "R(x,c)"[x := x_1];
theorem Named in Logic : (forall x, "R(x,c)") -> $copy := Inst
''')
check(example+'expr "" : Formula := Bot;', 'empty expression name')
check(example+'expr $copy : Formula = "missing";', 'unknown metavariable')
check(example+'theorem "Bad" in Logic : Bot := Inst', 'expected identifier')
for bad in ('x0','x_','x_i','x_1_2'):
    check(example.replace('x_0', bad), 'does not match')
check(example.replace('Function(1)', 'Function(2)'), 'arity')
check(example.replace('binds $x in $phi','binds $phi in $x'), 'expected binding name')
check(example.replace('R(x_0,x_1)', 'forall x_1, R(x_0,x_1)')
      .replace('R(f_0(c),x_1)', '(forall x_1, R(x_1,x_1))'),
      'condition rejected')
check(example.replace('R(x_0,x_1)', 'R(x_0,x_0)'), 'condition rejected')
check(example.replace('Imp($p,$q)', 'Imp($p)'), 'display arity mismatch')
check(example.replace('Imp($p,$q)', 'Missing($p,$q)'), 'unknown display target')
check(example+'''
expr $original : Formula = R(x_0,x_1);
expr $result : Formula = $original[x_0 := f_0(c)];
theorem Concrete in Logic : (forall x_0, R(x_0,x_1)) -> $result := Inst
''')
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
