"""Expand finite signatures and logical abbreviations. Output is plain DML."""
from pathlib import Path
import re
here = Path(__file__).parent

def fol(ops, membership=False):
    text=(here/'fol.delta.in').read_text()
    terms=[]; absent=[]; subst=[]
    for op,n in ops.items():
        assert re.fullmatch('[A-Z][A-Za-z0-9_]*',op) and n>=0
        args=['u'+str(i) for i in range(n)]
        def call(xs): return op+'('+','.join(xs)+')'
        terms.append('ctor '+call(['Term']*n)+': Term;')
        test='true'
        for a in args: test=f'both(absent(x,{a}),{test})'
        absent.append(', '+call(args)+'=>'+test)
        subst.append(', '+call(args)+'=>'+call(['substT(x,t,'+a+')' for a in args]))
    slots=dict(terms='\n '.join(terms),absent=''.join(absent),subst=''.join(subst),
        relation='ctor In(Term,Term): Fm;',fresh='In(a,b)=>both(absent(x,a),absent(x,b)),',
        atom='In(a,b)=>In(substT(x,t,a),substT(x,t,b)),')
    for k,v in slots.items():
        text=text.replace('@'+k,v if membership or k in ('terms','absent','subst') else '')
    return text

def algebra(ops,equations):
    # Equations with free variables are universally generalizable.
    text=fol(ops)+'system Algebra extends FOL {\n'
    for label,(lhs,rhs) in equations.items():
        text+=f' rule {label}() {{ conclude Th(Eq({lhs},{rhs})); }}\n'
    return text+'}\n'

if __name__=='__main__':
    (here/'sets.delta').write_text(fol({},True))
    (here/'algebra.delta').write_text(algebra(dict(E=0,Inv=1,Mul=2),{}))
