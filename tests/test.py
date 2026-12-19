from pathlib import Path
import sys, tempfile, subprocess
root=Path(__file__).resolve().parents[1]
exe=Path(sys.argv[1]).resolve()
def source(p):return (root/p).read_text()
tt=source('examples/tt.dml')
h=source('std/hoare.dml')
fold=source('examples/fold.dml')
count=0
def run(title,src,status=0,contains='',fuel=100000):
    global count
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'test.dml'
        p.write_text(src)
        r=subprocess.run([exe,'--fuel='+str(fuel),p],capture_output=True,text=True,timeout=5)
        if r.returncode!=status or contains not in r.stdout+r.stderr:
            raise RuntimeError(title+'\n'+r.stdout+r.stderr)
        print('ok',title)
        count+=1
run('TT to FOL',tt,0,'AllX(Imp')
run('Hoare library',h+fold,0,'Fold(Put(Put(Keep)))')
run('rename translation',h+fold.replace('Double','Twice'))
run('rule removed',h.replace('rule Identity() { conclude PreservesEven(Keep); }','')+fold,1,'unknown rule')
run('program changed',h+fold.replace('Bar(Bar(Double.word(t)))','Bar(Double.word(t))').replace('assert eq(output,Bar(Bar(Bar(Bar(Nil)))));',''),1,'goal mismatch')
prefix=fold.split('let input')[0]
run('wrong recursive argument',h+prefix.replace('Double.word(t)','Double.word(x)')+'print DMLToH.compile(reify(Double.word));',1,'no matching case')
run('wrong scrutinee',h+prefix.replace('match x','match Empty')+'print DMLToH.compile(reify(Double.word));',1,'no matching case')
run('unbound template',tt.replace('conclude Typing(g,App(f,t),b)','conclude Typing(g,App(f,t),u)'),1,'unknown constructor or parameter')
run('wrong sort',tt.replace('App(f,t),b','App(f,t),g'),1,'sort mismatch')
run('swapped proofs',tt.replace('From(w,z)','From(z,w)'),1,'premise mismatch')
run('wrong system',tt+'assert check(FOL,src,Seq(Nil,goal));',1,'bad system')
run('bad side condition',tt.replace('Nil => true','Nil => false'),1,'condition rejected')
run('incomplete',tt,2,'Incomplete',5)
run('divergent condition',tt.replace('match d { Nil => true, _ => false }','emptyContext(d)'),2,'Incomplete')
run('dependent code',tt+'print reify(Erase.go);',0,'Dependencies(Function(Erase.C')
run('system quotation',tt+'print system_code(FOL);',0,'Dependencies(Function(emptyContext')
run('no privileged H',fold,1,'unknown endpoint')

sys.path.insert(0,str(root/'tests/legacy'))
import build,zf
def file(name): return source(('tests/legacy/' if name in ('sets','zf','algebra','group') else 'theories/')+name+'.dml')
def example(name): return source('tests/legacy/'+name+'_test.dml' if name in ('group','zf') else 'tests/'+name+'.dml')
sets=file('sets')+file('zf')
alg=file('algebra')+file('group')
if (file('sets')!=build.fol({},True) or file('zf')!=zf.render()
    or file('algebra')!=build.algebra(dict(E=0,Inv=1,Mul=2),{})):
    raise RuntimeError('stale generated DML')
run('group and algebra',alg+example('group'))
run('group axiom unavailable in Algebra',alg+'print infer(Algebra,Step(Algebra,LeftUnit,Args(E),From));',1,'unknown rule')
run('no downward lift',alg+example('group')+'print lift(Group,Algebra,h);',1,'not an extension')
run('no inherited override',alg+'system Bad extends Group { rule MP(){} }',1,'duplicate rule')
run('arbitrary finite signature',build.algebra({'Join':2,'Mix':3},{'Idem':('Join(V(O),V(O))','V(O)')})+'''
let t=Mix(V(O),V(O),V(O));
let p=Eq(Join(V(O),V(O)),V(O));
let q=Eq(Join(t,t),t);
let d=Step(Algebra,Gen,Args(O,p),From(Step(Algebra,Idem,Args,From)));
let i=Step(Algebra,Inst,Args(O,t,p,q),From);
assert check(Algebra,Step(Algebra,MP,Args(All(O,p),q),From(i,d)),Th(q));''')
run('reject capture',sets+'''
let p=All(N(O),Eq(V(O),V(N(O))));
let q=All(N(O),Eq(V(N(O)),V(N(O))));
print infer(ZF,Step(ZF,Inst,Args(O,V(N(O)),p,q),From));''',1,'condition rejected')
run('shadowing',sets+'''
let p=All(O,Eq(V(O),V(O)));
assert check(FOL,Step(FOL,Inst,Args(O,V(N(O)),p,p),From),Th(Imp(All(O,p),p)));''')
run('Dist freshness',sets+'''
let p=Eq(V(O),V(O));
print infer(FOL,Step(FOL,Dist,Args(O,p,p),From));''',1,'condition rejected')
run('ZF schemas and inclusion',sets+example('zf'))
for system,axioms in [('ZF',zf.zf),('ZFC',{'Choice':zf.choice}),('ZFCI',{'Inaccessible':zf.inaccessible()})]:
    for label,formula in axioms.items():
        run(system+' '+label,sets+f'assert check({system},Step({system},{label},Args,From),Th({formula}));')
for s,r in [('ZF','Choice'),('ZFC','Inaccessible'),('FOL','Ext'),('ZF','Inaccessible')]:
    run(s+' excludes '+r,sets+f'print infer({s},Step({s},{r},Args,From));',1,'unknown rule')
for title,old,new in [('fresh result','V(param)','V(b)'),('wrong copy','Eq(V(u),V(x))','Eq(V(u),V(y))'),
                      ('distinct indices','Args(x,a,b,p)','Args(x,a,a,p)')]:
    run(title,sets+example('zf').replace(old,new),1,'condition rejected')
for name in ('k','ipc','post'):run(name,file(name)+example(name))
run('no modal T',file('k')+'print infer(K,Step(K,T,Args(P(Z)),From));',1,'unknown rule')
run('no classical rule',file('ipc')+'print infer(IPC,Step(IPC,Classical,Args,From));',1,'unknown rule')
run('necessitation requires theorem',file('k')+'print infer(K,Step(K,Necessitate,Args(P(Z)),From));',1,'rule arity')
run('Post mismatched word',file('post')+example('post').replace('fill(right(),Bind(Z,w,Empty))','End'),1,'condition rejected fits')
run('Post unknown production',file('post')+example('post').replace('Done,Nil,Empty,End','Done,Hole(Z,Nil),Empty,End'),1,'condition rejected member')
run('Post shared binding',file('post')+example('post').replace('Bind(S(Z),b,Empty)','Bind(S(Z),a,Empty)'),1,'condition rejected fits')

# Independent binding walk over actual expanded DML (no calls to the generator).
import re
def free_names(tokens,bound):
    head=next(tokens)
    if head=='All':
        index=next(tokens)
        return free_names(tokens,bound | {index})
    if head=='V': return {next(tokens)}-bound
    if head=='Neg': return free_names(tokens,bound)
    if head not in ('In','Eq','Imp'): raise ValueError(head)
    return free_names(tokens,bound) | free_names(tokens,bound)
for line in file('zf').splitlines():
    if '() { conclude Th(' not in line: continue
    tokens=iter(re.findall('[A-Za-z]+',line.split('Th(')[1].replace('N(','n').replace('O','o')))
    if free_names(tokens,set()) or next(tokens,None)!=None: raise ValueError(line)
    count+=1
    print('ok closed',line.split('(')[0])

def current(*names):
    return ''.join(source('theories/'+name+'.dml') for name in names)
sets=current('sets','fol','zf')
alg=current('algebra','fol','group')
run('named group',alg+source('tests/group.dml'))
run('named sets',sets+source('tests/zf.dml'))
for title,expr in [('constant binder','Forall(e,Eq(x,e))'),
                   ('function binder','Exists(Inv(x),Eq(x,e))'),
                   ('relation as term','Eq(Eq(x,y),x)'),
                   ('constant with index','Eq(e1,x)'),
                   ('undeclared letter','Eq(q,x)'),
                   ('wrong arity','Eq(x)')]:
    run(title,alg+'system Bad extends Group { rule Bad(){ conclude Th('+expr+'); } }',1)
run('constant passed as variable',alg+'print infer(Group,Step(Group,Gen,Args(e,Eq(x,x)),From(Step(Group,Refl,Args(x),From))));',1,'expected Name')
run('exists capture',sets+'print infer(ZF,Step(ZF,Inst,Args(x,y,Exists(y,In(x,y)),Exists(y,In(y,y))),From));',1,'condition rejected')
run('compound substitution',sets+'''
assert instance(x,y,And(Iff(In(x,z),Not(Eq(x,z))),Or(Exists(x,In(x,z)),Forall(w,Eq(w,x)))),
                    And(Iff(In(y,z),Not(Eq(y,z))),Or(Exists(x,In(x,z)),Forall(w,Eq(w,y)))));
''')
run('disjoint name sets','language L { Var ::= indexed(x); Const ::= identifier(x7); }',1,'overlapping')
run('reverse overlap','language L { Const ::= identifier(x7); Var ::= indexed(x); }',1,'overlapping')
run('inclusion cycle','language L { A ::= identifier(a); B ::= A; A += B; }',1,'invalid inclusion')
run('literal escape',alg+'''
system More extends Group { rule Fixed(x:Name){ conclude Th(Eq(x,@x)); } }
let x=y;
assert check(More,Step(More,Fixed,Args(x),From),Th(Eq(y,@x)));
''')
run('identifier class quoted',alg+'print system_code(Group);',0,'Indexed(Name, x)')
run('named signature',source('examples/names.dml'))
run('relation name as variable',source('examples/names.dml')+'print infer(Sample,Step(Sample,Example,Args(r2),From));',1,'expected Variable')
for label in ('Ext','EmptySet','Pair','Union','Power','Infinity','Foundation','Choice','Inaccessible'):
    # Check closedness independently from the DML freshness program.
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'closed.dml'
        f.write_text(sets+f'print infer(ZFCI,Step(ZFCI,{label},Args,From));')
        output=subprocess.check_output([exe,f],text=True,timeout=5)
    stream=iter(re.findall(r'@?[a-zA-Z0-9_]+',output))
    def walk(bound):
        head=next(stream)
        if head.startswith('@'):
            if head not in bound: raise RuntimeError('free name '+head+' in '+label)
        elif head in ('Forall','Exists'): walk(bound|{next(stream)})
        elif head in ('Th','Not'): walk(bound)
        elif head in ('And','Or','Iff','Imp','In','Eq'): walk(bound); walk(bound)
        else: raise RuntimeError(head)
    walk(set())
    if next(stream,None)!=None: raise RuntimeError(label)
    count+=1
    print('ok named closed',label)
run('nullary conflict','language L { A ::= indexed(x); } fn x3()->A { x }',1,'ambiguous nullary')
run('nullary reverse','fn x3()->A { x } language L { A ::= indexed(x); }',1,'ambiguous nullary')
run('unknown explicit name',alg+'print @q;',1,'undeclared identifier')
run('notation and hygiene',sets+source('tests/syntax.dml'))
run('custom nonlogical grammar','''
language L {
  Id ::= indexed(i,j);
  T ::= Id | T "+" T as Plus left 10 | T "*" T as Times left 20
           | "bind" Id T as Bind binder;
}
abbr With(t:T):T = bind i, i + t;
assert eq(j + i * j,Plus(j,Times(i,j)));
assert eq(With(i),Bind(i0,Plus(i0,i)));
''')
for title,body,msg in [
 ('nonassociativity','print x ∈ y = z;','non-associative'),
 ('cyclic shorthand','abbr Loop(p:Fm):Fm = Loop(p);','unknown constructor'),
 ('forward shorthand','abbr Test(p:Fm):Fm = Later(p); abbr Later(p:Fm):Fm=p;','unknown constructor'),
 ('program in template','abbr Call(p:Fm):Fm = subst(x,y,p);','program or splice'),
 ('splice in template','let t=x = y; abbr Copy(p:Fm):Fm = $t;','program or splice'),
 ('wrong result','abbr Bad(x:Name):Fm=x;','result mismatch'),
 ('wrong argument','print Edge(r,x,x = y);','abbreviation argument'),
 ('free literal','abbr Free(p:Fm):Fm= x = x → p;','free template name'),
 ('parameter binder','abbr Bound(x:Name):Fm=∀x, x = x;','literal object name'),
 ('unresolved schema','system D extends ZF {rule R(i:Name){conclude Th(Edge(i,x,y));}}','concrete rule'),
 ('binder loses comma','print ∃x x ∈ y;','expected identifier'),
 ('unregistered operator','print x ≡ y;','expected ;')]:
    run(title,sets+body,1,msg)
run('finite names exhausted','''
language L { N ::= identifier(x); T ::= N | "bind" N T as B binder; }
abbr Hold(t:T):T = bind x, t;
print Hold(x);
''',1,'no fresh identifier')
run('no side condition in grammar','language L { T ::= A where accept(A); }',1,'expected ;')
run('duplicate notation','language L { T ::= A | T "+" T as Add left 10 | T "+" T as Sum left 10; }',1,'duplicate')
run('conflicting associativity','language L { T ::= A | T "+" T as Add left 10 | T "*" T as Prod right 10; }',1,'mixed associativity')
# Compare the actual exported rules against the pre-notation, hand-written fixture.
def quoted_system(path):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'quote.dml'
        f.write_text('print system_code(ZFCI);')
        return subprocess.check_output([exe,root/'theories/sets.dml',root/'theories/fol.dml',root/path,f],timeout=5)
if quoted_system('theories/zf.dml')!=quoted_system('tests/legacy/zf03.dml'):
    raise RuntimeError('ZFCI expansion changed')
count+=1
print('ok ZFCI expansion')
run('invalid binding category','language L { N ::= identifier(i) | C; T ::= N | "bind" N T as B binder; }',1,'compound binder')
run('abbreviation and rule share a label',sets+'''
system C extends ZF { rule Edge(){ conclude Th(Edge(x,y,z)); } }
assert check(C,Step(C,Edge,Args,From),Th(Edge(x,y,z)));
''')
run('parser chain limit',sets+'print '+' ∧ '.join(['x = x']*300)+';',2,'Incomplete')
stable = '''
language L { T ::= A | B; }
fn allowed(x:T)->Bool { match x { A => true, _ => false } }
system S using L {
    judgment J(T);
    rule R() { where allowed(A); conclude J(A); }
}
let d=Step(S,R,Args,From);
assert check(S,d,J(A));
'''
conflict='function conflicts with constructor or judgment'
run('constructor used in condition',stable+'fn A()->T { B }',1,conflict)
run('function before constructor','fn A()->T { B } '+stable,1,conflict)
run('judgment before function',stable+'fn J(x:T)->T { x }',1,conflict)
run('function before judgment','fn J(x:T)->T { x } '+stable,1,conflict)
run('qualified function preserves condition',stable+'''
translation Copy: S -> S { fn A()->T { B } }
assert eq(Copy.A(),B);
assert check(S,d,J(A));
''')
print(count,'tests passed')
