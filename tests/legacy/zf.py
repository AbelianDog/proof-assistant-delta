"""Abbreviations for closed set axioms. Inspect generated zf.delta for kernel input."""
from pathlib import Path
here=Path(__file__).parent
def name(x): return 'N('*x+'O'+')'*x if isinstance(x,int) else x
def v(x): return f'V({name(x)})'
def mem(x,y): return f'In({v(x)},{v(y)})'
def eq(x,y): return f'Eq({v(x)},{v(y)})'
def neg(a): return f'Neg({a})'
def imp(a,b): return f'Imp({a},{b})'
def conj(a,b,*rest):
    if rest: b=conj(b,*rest)
    return neg(imp(a,neg(b)))
def dis(a,b): return imp(neg(a),b)
def iff(a,b): return conj(imp(a,b),imp(b,a))
def all_(x,p): return f'All({name(x)},{p})'
def ex(x,p): return neg(all_(x,neg(p)))
def every(x,y,p): return all_(x,imp(mem(x,y),p))
def some(x,y,p): return ex(x,conj(mem(x,y),p))
def empty(x): return all_(12,neg(mem(12,x)))
def sub(x,y): return every(12,x,mem(12,y))
def pair(p,a,b): return all_(13,iff(mem(13,p),dis(eq(13,a),eq(13,b))))
def edge(r,x,y):
    # {{x},{x,y}} belongs to r
    return ex(9,ex(10,some(11,r,conj(pair(9,x,x),pair(10,x,y),pair(11,9,10)))))
def trans(x): return every(8,x,sub(8,x))
def ordinal(x): return conj(trans(x),every(7,x,trans(7)))
def limit(x): return conj(neg(empty(x)),every(7,x,some(8,x,mem(7,8))))
def inaccessible():
    k,a,r,i,j,u,w=range(7)
    # Every total single-valued relation a -> k has bounded range.
    total=every(i,a,some(u,k,edge(r,i,u)))
    unique=every(i,a,every(u,k,every(w,k,imp(conj(edge(r,i,u),edge(r,i,w)),eq(u,w)))))
    bounded=some(j,k,every(i,a,every(u,k,imp(edge(r,i,u),mem(u,j)))))
    regular=every(a,k,all_(r,imp(conj(total,unique),bounded)))
    # Any family of k subsets of a has two equal rows.
    same=every(u,a,iff(edge(r,i,u),edge(r,j,u)))
    strong=every(a,k,all_(r,some(i,k,some(j,k,conj(neg(eq(i,j)),same)))))
    return ex(k,conj(ordinal(k),limit(k),some(a,k,limit(a)),regular,strong))

a,b,x,y,z=range(5)
zf=dict(
 Ext=all_(a,all_(b,imp(all_(x,iff(mem(x,a),mem(x,b))),eq(a,b)))),
 EmptySet=ex(a,empty(a)),
 Pair=all_(a,all_(b,ex(z,pair(z,a,b)))),
 Union=all_(a,ex(b,all_(x,iff(mem(x,b),some(y,a,mem(x,y)))))),
 Power=all_(a,ex(b,all_(x,iff(mem(x,b),sub(x,a))))),
 Infinity=ex(a,conj(some(x,a,empty(x)),every(x,a,some(y,a,
    all_(z,iff(mem(z,y),dis(mem(z,x),eq(z,x)))))))),
 Foundation=all_(a,imp(neg(empty(a)),some(x,a,every(y,x,neg(mem(y,a)))))))
choice=all_(a,imp(every(x,a,neg(empty(x))),
    ex(b,every(x,a,some(y,x,conj(edge(b,x,y),every(z,x,imp(edge(b,x,z),eq(y,z)))))))))
# Restricted graph b selects a unique member of every x in a.
def ax(label,p): return f' rule {label}() {{ conclude Th({p}); }}\n'

x,y,a,b,u='xyabu'
sep=all_(a,ex(b,all_(x,iff(mem(x,b),conj(mem(x,a),'p')))))
functional=every(x,a,ex(y,conj('p',all_(u,imp('q',eq(y,u))))))
rep=all_(a,imp(functional,ex(b,all_(y,iff(mem(y,b),some(x,a,'p'))))))
def schema(label,vs,p):
    params=','.join(i+':Name' for i in vs)+',p:Fm'
    checks=[f'different({i},{j})' for n,i in enumerate(vs) for j in vs[:n]]
    checks+=['fresh(a,p)','fresh(b,p)']
    if label=='Replacement':
        params+=',q:Fm'
        checks+=['fresh(u,p)','instance(y,V(u),p,q)']
    return (' rule '+label+'('+params+'){\n'+''.join('  where '+s+';\n' for s in checks)
            +'  conclude Th('+p+');\n }\n')
def render():
    return ('fn different(i:Name,j:Name)->Bool { no(eq(i,j)) }\nsystem ZF extends FOL {\n'
       +''.join(ax(n,f) for n,f in zf.items())+schema('Separation','xab',sep)
       +schema('Replacement','xyabu',rep)+'}\nsystem ZFC extends ZF {\n'+ax('Choice',choice)
       +'}\nsystem ZFCI extends ZFC {\n'+ax('Inaccessible',inaccessible())+'}\n')
if __name__=='__main__': (here/'zf.delta').write_text(render())
