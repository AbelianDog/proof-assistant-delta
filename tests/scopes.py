"""Focused scope checks. Run with python -B -X utf8 tests/scopes.py ./delta.exe."""
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
demo = (Path(__file__).resolve().parents[1]/'examples/proofs/scopes.delta').read_text()
grammar = demo.split('// Only')[0]

def check(text, error=''):
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp)/'scopes.delta'
        file.write_text(text)
        result = subprocess.run([exe,'--brief',file],text=True,capture_output=True,timeout=8)
        log = result.stdout + result.stderr
        assert result.returncode == int(bool(error)) and error in log, log
        return log.splitlines()

assert len(check(demo)) == 4
check(demo.replace('Let(x,z,x)','Let(x,z,z)'), 'condition rejected')
check(demo.replace('in $a, $b','in $a, $c'), 'invalid binding parameter')
check(demo.replace('in $a, $b','in $x'), 'own scope')
check(demo.replace('($y:Var)','($y:Term)'), 'compound binder category')
check(grammar+'''
theorem Capture in ScopeChecks :
    Pair(Split(x,y,z,z),Split(x,y,z,y)) := Substitute with $v := z
''', 'condition rejected')
assert check(grammar+'''
expr $x : Var = x;
expr $y : Var = y;
expr $z : Var = z;
expr $local : Term = Let(x,x,x);
expr $rec : Term = LetRec(x,x,x);
expr $split : Term = Split(x,y,z,Pair(y,x));
expr $renamed : Term = Split(w,x,z,Pair(x,w));
expr $different : Term = Split(w,x,w,Pair(x,w));
expr $nested : Term = Let(x,z,LetRec(x,x,Pair(x,z)));
print Syntax.free($x,$local);
print Syntax.fresh($x,$rec);
print Syntax.occurs($x,$rec);
print Syntax.fresh($y,$split);
print Syntax.alpha($split,$renamed);
print Syntax.alpha($split,$different);
print Syntax.freeFor($y,$z,$split);
print Syntax.fresh($x,$nested);
''') == ['true']*5+['false','true','true']

def quote(text):
    return check(text+'print Syntax.system(ScopeChecks);')

assert quote(grammar) != quote(grammar.replace('in $a, $b','in $b'))
wrapper = '''
abbr Wrap($p:Term):Term = Split(x,y,$p,Pair(x,$p));
expr $wrapped : Term = Wrap(x);
'''
assert check(grammar+wrapper+'''
expr $wanted : Term = Split(w,y,x,Pair(w,x));
print Syntax.alpha($wrapped,$wanted);
''') == ['true']
check(grammar.replace('x, y, z, w : Var','x, y : Var')+wrapper, 'no fresh identifier')
check(grammar+'''
expr $source : Term = Split(x,y,w,Pair(z,x));
expr $unsafe : Term = $source[z := y];
''', 'capture')
print('Scope checks passed')
