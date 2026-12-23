from pathlib import Path
import sys, tempfile, subprocess
root=Path(__file__).resolve().parents[1]
exe=Path(sys.argv[1]).resolve()
def source(p):return (root/p).read_text()
tt=source('examples/tt.delta')
h=source('std/hoare.delta')
fold=source('examples/fold.delta')
count=0
mode=['--legacy']
def run(title,src,status=0,contains='',fuel=100000,timeout=5):
    global count
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'test.delta'
        p.write_text(src)
        r=subprocess.run([exe,*mode,'--fuel='+str(fuel),p],capture_output=True,text=True,timeout=timeout)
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
def file(name): return source(('tests/legacy/' if name in ('sets','zf','algebra','group') else 'tests/legacy/v05/')+name+'.delta')
def example(name): return source('tests/legacy/'+name+'_test.delta' if name in ('group','zf') else 'tests/'+name+'.delta')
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

def legacy05(*names):
    return ''.join(source('tests/legacy/v05/'+name+'.delta') for name in names)
sets=legacy05('sets','fol','zf')
alg=legacy05('algebra','fol','group')
run('named group',alg+source('tests/group.delta'))
run('named sets',sets+source('tests/zf.delta'))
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
run('named signature',source('examples/language/names.delta'))
run('relation name as variable',source('examples/language/names.delta')+'print infer(Sample,Step(Sample,Example,Args(r2),From));',1,'expected Variable')
for label in ('Ext','EmptySet','Pair','Union','Power','Infinity','Foundation','Choice','Inaccessible'):
    # Check closedness independently from the DML freshness program.
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'closed.delta'
        f.write_text(sets+f'print infer(ZFCI,Step(ZFCI,{label},Args,From));')
        output=subprocess.check_output([exe,*mode,f],text=True,timeout=5)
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
run('notation and hygiene',sets+source('tests/syntax.delta'))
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
        f=Path(d)/'quote.delta'
        f.write_text('print system_code(ZFCI);')
        return subprocess.check_output([exe,*mode,root/'tests/legacy/v05/sets.delta',root/'tests/legacy/v05/fol.delta',root/path,f],timeout=5)
if quoted_system('tests/legacy/v05/zf.delta')!=quoted_system('tests/legacy/zf03.delta'):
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
scoped=source('examples/language/scoped.delta')
run('scoped translation',scoped,0,'T.Th(Right.Eq(@Right.x, @Right.x))')
run('scoped export',scoped+'print system_code(S);',0,'Ctor(Left.Eq, Left.Fm, Left.Term, Left.Term)')
run('scoped name export',scoped+'print system_code(T);',0,'Identifier(Right.Term, Right.x)')
run('foreign proof argument',scoped+'print infer(T,Step(T,Refl,Args(Left.x),From));',1,'expected Right.Term')
run('foreign formula',scoped+'print Rename.formula(Right.Eq(Right.x,Right.x));',1,'expected Left.Fm')
run('mixed arguments',scoped+'print Rename.formula(Left.Eq(Left.x,Right.x));',1,'sort mismatch')
run('foreign rule constructor',scoped.replace('S.Th(t = t)','S.Th(Right.Eq(t,t))'),1,'foreign constructor')
run('foreign rule identifier',scoped.replace('S.Th(t = t)','S.Th(t = Right.x)'),1,'foreign identifier')
run('no bare scoped identifier',scoped+'print x;',1,'unknown function or variable')
run('scoped local declarations','language L scoped { T ::= Other.C; }',1,'expected local name')
run('scoped constructor case','language L scoped { T ::= bad; }',1,'invalid constructor')
run('scoped indexed hygiene and notation restoration',source('examples/surface.delta')+'''
language Local scoped {
    Name ::= indexed(x);
    Term ::= Name;
    Fm ::= Term "∈" Term as In non 60 | "∀" Name Fm as All binder;
}
abbr Hold(t:Local.Term):Local.Fm = Local.All(Local.x,Local.In(Local.x,t));
assert eq(Hold(Local.x),Local.All(Local.x0,Local.In(Local.x0,Local.x)));
assert eq(x ∈ y,In(x,y));
''')
ext=source('examples/language/extension.delta')
run('definition elimination',ext,0,'Th(Base.Imp(Base.In(@Base.x, @Base.x), Base.In(@Base.x, @Base.x)))')
run('old schema rejects nested predicate',ext+'''
print infer(Plain,Step(Plain,OldId,Args(Plus.Imp(atom,pred)),From));
''',1,'unknown constructor or parameter Base.P')
run('original rejects new formula',ext+'print infer(Original,Step(Original,Id,Args(pred),From));',1,'expected Base.Fm')
run('no implicit language lift',ext+'print lift(Original,Plain,result);',1,'not an extension')
run('no implicit definition',ext+'print infer(Plain,Step(Plain,Intro,Args(Plus.x),From));',1,'unknown rule')
run('preserve metadata',ext+'print system_code(Defined);',0,'Preserve(Base, Plus, Original, Id)')
run('wide metadata',ext+'print system_code(Plain);',0,'Reinstantiate(Base, Plus, Original, MP)')
run('wrong translation goal',ext.replace('Th(Base.Imp(old,old))','Th(old)'),1,'goal mismatch')
run('missing mapping',ext.replace('map Th to Prov','',1),1,'missing judgment mapping')
run('bad mapping',ext.replace('judgment Prov(Plus.Fm)','judgment Prov(Plus.Term)'),1,'judgment signature mismatch')
run('unrelated language',ext.replace('language Plus extends Base {','language Plus scoped { Term ::= identifier(x); Fm ::= A;'),1,'expected language extension')
run('duplicate inherited symbol',ext.replace('P(Term);','In(Term);'),1,'duplicate or invalid constructor')
run('extension binder check','''
language B scoped { N ::= indexed(i); T ::= N | "bind" N T as Bind binder; }
language E extends B { N += Bad; }
''',1,'compound binder category')
guarded='''
language B scoped { T ::= indexed(x); }
fn ok(t:B.T)->Bool { eq(t,B.x1) }
system A using B {
    judgment J(B.T);
    rule R(t:B.T){ where ok(t); conclude J(t); }
}
language E extends B { T += New; }
language F extends E { U ::= Pair(T,T); }
fn accept(t:F.T)->Bool { eq(t,F.New) }
system C using F {
    judgment K(F.T);
    import A R as Old map J to K;
    import A R as Wide map J to K reinstantiate with(accept);
}
assert check(C,Step(C,Old,Args(F.x1),From),K(F.x1));
assert check(C,Step(C,Wide,Args(F.New),From),K(F.New));
'''
run('multilevel condition mapping',guarded)
run('original condition retained',guarded+'print infer(C,Step(C,Old,Args(F.x2),From));',1,'condition rejected ok')
run('replacement condition checked',guarded+'print infer(C,Step(C,Wide,Args(F.x1),From));',1,'condition rejected accept')
run('missing replacement',guarded.replace('with(accept)',''),1,'expected with')
run('wrong replacement sort',guarded.replace('with(accept)','with(ok)'),1,'condition argument')
run('inherited restriction',guarded+'system D extends C {} print infer(D,Step(D,Old,Args(F.New),From));',1,'unknown constructor or parameter B.New')
run('elimination preserves old conclusion',ext.replace('Remove.go(chain),Th(Base.Imp(old,old))','Remove.go(chain),Th(old)'),1,'goal mismatch')
run('preserve checks original inclusion graph','''
language L scoped { A ::= One; B ::= Two; }
system S using L { judgment J(L.A); rule R(x:L.A){ conclude J(x); } }
language M extends L { A += B; }
system T using M {
    judgment K(M.A);
    import S R as Narrow map J to K;
    import S R as Wide map J to K reinstantiate;
}
assert check(T,Step(T,Wide,Args(M.Two),From),K(M.Two));
print infer(T,Step(T,Narrow,Args(M.Two),From));
''',1,'outside original sort L.A')
lessons=[source(f'tests/legacy/lessons/{i:02}.delta') for i in range(1,8)]
course='\n'.join(lessons)
run('textbook complete course',course,0,'All(@x0, Imp(In(@x0, @z), In(@x0, @y)))')
run('textbook wrong premise',course.replace('Args(two), From(p)','Args(two), From(z)'),1,'premise mismatch')
run('textbook wrong goal',course.replace('q, Even(Dot(Dot(two)))','q, Even(two)'),1,'goal mismatch')
run('textbook false condition',course.replace('Test, Args(two)','Test, Args(one)'),1,'condition rejected')
run('textbook wrong image',course.replace('Test, Args(w)','Test, Args(End)'),1,'goal mismatch')
run('textbook shadowed name',course.replace('print Sub(@z,y)','print Sub(z,y)'),1,'unknown constructor or parameter Step')
manual=source('tests/legacy/lessons/manual.delta')
run('two judgment heads',manual)
run('ordered evidence',manual.replace('From(a,b)','From(b,a)'),1,'premise mismatch')
core='\n'.join(lessons[i] for i in (0,1,2,4))
inspect=source('tests/legacy/lessons/inspect.delta')
migrate=source('tests/legacy/lessons/migrate.delta')
run('manual without functions',core+inspect+migrate,0,'Step(More, AddTwo, Args(End), From(Step(More, Zero, Args, From)))')
run('candidate is unchecked',core+inspect+'\nprint infer(Pairs,bad);',1,'premise mismatch')
run('lift must retag leaf',core+'\nprint infer(More,Step(More,AddTwo,Args(End),From(z)));',1,'bad system')
run('lift cannot run backwards',core+'\nprint lift(More,Pairs,old);',1,'not an extension')
# Archived 0.6 syntax. The preceding 162 compatibility checks use --legacy.
mode=['--v06']
first,names,hilbert,even,inherit,extension,encode=[
    source(f'tests/legacy/v06/lessons/{i:02}.delta') for i in range(1,8)]
for i,(src,result) in enumerate(zip([first,names,hilbert,even,inherit,extension,encode],
        ['PASS S.Result = Q','All(@x, In(@x, @y))','PASS H.Instance','PASS Pairs.Two',
         'PASS More.Second','PASS B.Broad','Is(@x, Zero)']),1):
    run(f'0.6 lesson {i}',src,0,result)
def mutation(title,src,old,new,error):
    assert old in src
    run(title,src.replace(old,new,1),1,error)
mutation('ordered MP',first,'from 1,2','from 2,1','premise mismatch')
mutation('no forward line',first,'from 1,2','from 1,3','earlier line')
mutation('proof target',first,'in S : [[Q]]','in S : [[P]]','final goal mismatch')
mutation('wrong conclusion',first,'[[Q]] by MP','[[P]] by MP','premise mismatch')
mutation('no missing line',first,'2. [[P]]','4. [[P]]','consecutive')
mutation('axiom excludes where',first,'Given:','Given where ok();','expected :')
mutation('axiom excludes premise',first,'Given:','Given { premise [[P]]; }','expected :')
mutation('judgment removed',first,'axiom Given','judgment Th(Fm); axiom Given','judgment removed')
run('no top level function','fn f()->Bool { true }',1,'top-level fn removed')
run('no meta step','print Step(S,R,Args,From);',1,'expected expression')
run('derive optional',names+'system Free using Sets { axiom X: [[x]]; } proof V in Free : [[x]] { 1. [[x]] by X; }')
run('derive restricts axiom',names+'system R using Sets { derive Fm; axiom X: [[x]]; }',1,'outside derive')
run('derive restricts rules',names+'system R using Sets { derive Fm; rule X(t:Name){ conclude t; } }',1,'outside derive')
run('derive permits other premises',names+'system R using Sets { derive Fm; rule X(t:Name){ premise t; conclude t ∈ t; } }')
mutation('expr category',names,'p : Fm','p : Name','expected Name')
mutation('literal does not read expr',names,'[[∀x, x ∈ y]]','[[∀x, p]]','unknown object')
run('0.6 operator parsing compatibility',names.replace('All([[x]], p)','∀[[x]], p'),0,'All(@x, In(@x, @y))\nAll(@x, In(@x, @y))')
run('same formula by construction and quotation',names,0,'All(@x, In(@x, @y))\nAll(@x, In(@x, @y))')
mutation('schema argument type',names,'proof Test','proof schema Id(t:Name) in Demo : t ∈ t { 1. t ∈ t by Self; } proof Bad in Demo : p { 1. p by proof Demo.Id(p); } proof Test','expected Name')
mutation('schema checked on use',hilbert,'from 3,1','from 1,3','premise mismatch')
mutation('schema needs argument',hilbert,'H.Id([[P → Q]])','H.Id','proof arity')
mutation('proof name qualified',inherit,'Base.First','First','unknown qualified proof')
mutation('unrelated proof',inherit,'More extends Base','More using L','not a direct parent')
run('no automatic grandparent',inherit+'system Third extends More {} proof T in Third : [[P]] { 1. [[P]] by proof Base.First; }',1,'not a direct parent')
mutation('proof citation result',inherit,'[[P]] by proof','[[Q]] by proof','line goal mismatch')
mutation('condition rejects odd',even,'Dot(Dot(End))]] by','Dot(End)]] by','condition rejected')
run('no private access',even+'print Pairs.even.tail();',1,'expected expression')
mutation('unlinked helper',even,'tail(rest)','foreign(w)','invalid condition expression')
mutation('no undeclared condition',even,'where even','where other','undeclared condition')
mutation('condition implementation once',even,'proof Two','implement Pairs.even { true } proof Two','implemented condition')
run('missing implementation',even.split('implement')[0]+'proof T in Pairs : [[End]] { 1. [[End]] by Accept; }',1,'missing condition implementation')
run('recursive condition incomplete',even.split('implement')[0]+'''
implement Pairs.even { even(w) }
proof T in Pairs : [[End]] { 1. [[End]] by Accept; }''',2,'Incomplete',80)
explicit='''
language L { T ::= A | B; }
system S using L {
    condition ok(x:T) { eq(x,A) }
    rule Pick(x:T) { where ok(x); conclude [[B]]; }
}
proof T in S : [[B]] { 1. [[B]] by Pick with x := [[A]]; }
'''
run('explicit argument and inline condition',explicit)
mutation('unbound rule argument',explicit,' with x := [[A]]','','missing parameter')
mutation('explicit condition argument',explicit,'with x := [[A]]','with x := [[B]]','condition rejected')
mutation('preserved domain',extension,'by Wide','by Old','unknown constructor')
mutation('translation needs evidence',encode,'number(S.Example)','number(Step(S,First,Args,From))','qualified proof')
run('legacy syntax alone never enables legacy mode',tt,1,'judgment removed')
conditions=source('tests/legacy/v06/conditions.delta')
run('new import scoped conditions',conditions,0,'PASS T.Added')
mutation('reinstantiation checks new guard',conditions,'[[New]] by NewCase','[[x]] by NewCase','condition rejected')
mutation('preserved original guard',conditions,'[[x]] by Original','[[y]] by Original','condition rejected')
mutation('wrong source system',encode,'Encode: S','Encode: T','wrong translation source')
run('declared zero argument condition','''
language L { T ::= A; }
system S using L { condition ok() { true } rule Yes(){ where ok(); conclude [[A]]; } }
proof One in S : [[A]] { 1. [[A]] by Yes; }
''')
ipc06=source('tests/legacy/v06/ipc.delta')+'\n'+source('tests/legacy/v06/proof.delta')
run('0.6 IPC proof',ipc06,0,'PASS IPC.Result = Or(Imp(P(Z), P(Z)), Bot)')
mutation('IPC still excludes classical',ipc06,'by InL','by Classical','unknown rule')
mutation('IPC disjunction introduction direction',ipc06,'by InL','by InR','conclusion mismatch')
run('schema condition checked on instance',explicit.split('proof T')[0]+'''
proof schema Choose(v:T) in S : [[B]] { 1. [[B]] by Pick with x := v; }
proof Good in S : [[B]] { 1. [[B]] by proof S.Choose([[A]]); }
proof Bad in S : [[B]] { 1. [[B]] by proof S.Choose([[B]]); }
''',1,'condition rejected')
run('tutorial solution 1',first.replace('[[P → Q]] by Link;\n    2. [[P]] by Given;',
    '[[P]] by Given;\n    2. [[P → Q]] by Link;').replace('from 1,2','from 2,1'),0,'PASS S.Result = Q')
run('tutorial solution 2',names+'\nproof Other in Demo : [[x ∈ x]] { 1. [[x ∈ x]] by Self; }',0,'PASS Demo.Other = In(@x, @x)')
run('tutorial solution 3',inherit.replace('system More extends Base {',
    'system More extends Base { rule Back() { premise [[Q]]; conclude [[P]]; }')+'''
proof Return in More : [[P]] {
    1. [[Q]] by proof More.Second;
    2. [[P]] by Back from 1;
}''',0,'PASS More.Return = P')
mode=[]
lessons=[source(f'textbook/lessons/{i:02}.delta') for i in range(1,8)]
for i,(src,out) in enumerate(zip(lessons,[
    'PASS S.Result = Q','All(@x, In(@x, @y))\nAll(@x, In(@x, @y))',
    'PASS H.Instance = Imp(Imp(P, Q), Imp(P, Q))','PASS Pairs.Two',
    'PASS More.Second','PASS B.Broad','Is(@x, Zero)']),1):
    run(f'0.7 lesson {i}',src,0,out)
first,names,hilbert,even,inherit,extension,encode=lessons
run('0.7 IPC',source('theories/ipc.delta')+'\n'+source('examples/ipc.delta'),0,'PASS IPC.Result')
run('0.7 scoped conditions',source('examples/conditions.delta'),0,'PASS T.Added')
mutation('explicit expr sigil',names,'expr $x','expr x','expected $')
mutation('explicit parameter sigil',first,'$a:Fm','a:Fm','expected $')
mutation('unknown meta',names,'∀x, $p','∀x, $z','unknown metavariable')
mutation('bare name is never meta',names,'∀x, $p','∀x, p','unknown object')
mutation('wrong goal despite same spelling',names,'$x ∈ $x','x ∈ x','final goal mismatch')
mutation('repeated parameter mismatch',names,'$x ∈ $x','x ∈ $x','conclusion mismatch')
mutation('old literal requires compatibility',first,'Given: P','Given: [[P]]','--v06')
mutation('binder requires name',names,'∀x, $p','∀$p, $p','sort mismatch')
run('binder uses meta',names+'\nexpr $r:Fm = ∀$x, $p; print $r;',0,'All(@y, In(@x, @y))')
run('nested binder keeps raw names',names+'\nexpr $r:Fm = ∀x x, $p; print $r;',0,'All(@x, All(@x, In(@x, @y)))')
run('same spelled object and meta',names+'\nexpr $r:Fm = x ∈ $x; print $r;',0,'In(@x, @y)')
run('abbreviation names',names+'\nabbr Hold($t:Name):Fm = ∀x, x ∈ $t; expr $r:Fm = Hold(x); print $r;',0,'All(@x0, In(@x0, @x))')
mutation('ordered proof lines',first,'from 1,2','from 2,1','premise mismatch')
mutation('schema reuse',hilbert,'from 3,1','from 1,3','premise mismatch')
mutation('condition local pattern',even,'Dot($u)','Dot(u)','unknown object in pattern')
mutation('no private access',even,'tail($rest)','other($rest)','invalid condition expression')
mutation('narrow imported rule',extension,'by Wide','by Old','unknown constructor')
fixed='''
language L { T ::= identifier(x,y); }
system S using L {
    condition same($x:T) { match $x { x => true, _ => false } }
    rule Pick($x:T) { where same($x); conclude y; }
}
proof One in S : y { 1. y by Pick with $x := x; }
'''
run('explicit meta and fixed pattern',fixed)
mutation('object pattern cannot bind',fixed,'$x := x','$x := y','condition rejected')
mutation('explicit binding sigil',fixed,'with $x','with x','expected $')
run('solution 1',first.replace('P → Q by Link;\n    2. P by Given;', 'P by Given;\n    2. P → Q by Link;').replace('from 1,2','from 2,1'),0,'PASS S.Result = Q')
run('solution 2',names+'\nproof Other in Demo : x ∈ x { 1. x ∈ x by Self; }',0,'PASS Demo.Other = In(@x, @x)')
run('solution 3',inherit.replace('system More extends Base {',
    'system More extends Base { rule Back() { premise Q; conclude P; }')+'''
proof Return in More : P {
    1. Q by proof More.Second;
    2. P by Back from 1;
}''',0,'PASS More.Return = P')
def classical(name):
    return source('theories/classical/'+name+'.delta')+'\n'
cpl=classical('hilbert')
pure=classical('first_order')+classical('quantifiers')
bridge=cpl+pure+classical('translation')
instance=classical('instance')
sample=bridge+instance.split('proof Instance')[0]
mutation('wrong split letter',sample,'$i := Z','$i := Succ(Z)','condition rejected')
mutation('reverse Hilbert MP',sample,'from 2,1','from 1,2','premise mismatch')
typed_sample=sample.split('translate Quote')[0]+'expr $code : Term = translate Quote.formula($identity);'
mutation('foreign translation target',typed_sample,'$code : Term','$code : Prop','translation target language mismatch')
mutation('translation result sort',typed_sample,'$code : Term','$code : Formula','expected Formula')
run('readable formula translation',sample,0,'Atom(Z) → Atom(Z) ↦ Letter(Zero) ↝ Letter(Zero)')
run('readable proof translation',sample,0,'CPL.Identity : Atom(Z) → Atom(Z) ↦ Theorems ∋ (Letter(Zero) ↝ Letter(Zero))')
run('readable validity translation',sample,0,'∀v, v ⊨ (Letter(Zero) ↝ Letter(Zero))')
mode=['--brief']
run('brief keeps translation and hides expanded goal',sample,0,'PASS CPL.Identity\nQuote : CPL -> Pure')
mode=[]
mutation('block checks map name',sample,'$code = formula','$code = absent','unknown map')
mutation('block checks duplicate results',sample,'$valid = valid','$code = valid','duplicate expr')
run('block rejects wrong result language',bridge+'''
translation Bad: CPL -> Pure { map keep($p:Prop)->Prop { $p } }
expr $p : Prop = F;
translate Bad { $x = keep($p); }
''',1,'translation target language mismatch')
run('recursive letter encoding',bridge+'''
expr $letter : Prop = Atom(Succ(Z));
expr $result : Term = translate Quote.formula($letter);
print $result;
''',0,'Letter(Next(Zero))')
run('no generalization over free assumption',pure+'''
proof Bad in Pure : E(v,a) ⇒ (∀v, E(v,a)) {
    1. E(v,a) ⇒ E(v,a) by Id;
    2. E(v,a) ⇒ (∀v, E(v,a)) by Gen from 1;
}''',1,'condition rejected')
run('no capture in instantiation',pure+'''
expr $all : Formula = ∀x v, E(v,x);
proof Bad in Pure : $all ⇒ (∀v, E(v,v)) {
    1. $all ⇒ $all by Id;
    2. $all ⇒ (∀v, E(v,v)) by Inst from 1 with $t := v;
}''',1,'condition rejected')
specialize=sample+classical('hypotheses')+'''
proof Specialize in Pure : $equivalence ⇒ Iff($provable,$valid) {
    1. $equivalence ⇒ $equivalence by Id;
    2. $equivalence ⇒ Iff($provable,$valid) by Inst from 1 with $t := $code;
}'''
run('specialize at translated term',specialize)
mutation('alter translated satisfaction',specialize,'∀v, v ⊨ Quote.formula($p)',
         '∀v, v ⊨ FalseCode','condition rejected')
collision=bridge+classical('hypotheses')+classical('collision')
run('conditional separation of substitution codes',collision,0,'PASS Pure.Separate',fuel=1000000)
run('a replaced letter cannot stay unchanged',
    collision.replace('$zero : Index = Z;', '$zero : Index = Succ(Z);'),
    1,'condition rejected',fuel=1000000)
run('symbolic substitution must use the translated index',
    collision.replace('Hi(Quote.formula($p),Quote.index($i))','Hi(Quote.formula($p),Next(Quote.index($i)))'),
    1,'condition rejected',fuel=1000000)
replay=bridge+classical('hypotheses')+classical('replay')
run('replay Hilbert MP from closure alone',replay,0,'PASS Pure.Replay',fuel=1000000)
run('replay rejects a different checked conclusion',
    replay.replace('proved(CPL.Result)','proved(CPL.Base)'),
    1,'condition rejected',fuel=1000000)
run('replay rejects exchanged MP inputs',replay.replace('from Apply(7,5),3','from Apply(7,5),5'),
    1,'premise mismatch',fuel=1000000)
meta=classical('metatheorems')
inline='''
language L { Fm ::= P | Q; }
system S using L {
    axiom Start: P;
    condition ok($x:Fm) { eq($x,P) }
    rule Keep($x:Fm) { premise $x; where ok($x); conclude $x; }
    rule Choose($x:Fm) { premise P; conclude $x; }
}
proof schema Twice($a:Fm) in S : $a {
    1. P by Start;
    2. $a by Choose from 1;
    3. $a by Keep from Keep(2);
    4. $a by Keep from 3;
}
proof Example in S : P { 1. P by proof S.Twice(P); }
'''
run('inline references and visible numbering',inline)
mutation('inline rule checks condition',inline.replace('by Keep from','by Choose from'),
         'eq($x,P)','eq($x,Q)','condition rejected')
mutation('inline rule needs determined parameters',inline,'Keep(2)','Choose(1)','cannot infer')
mutation('inline rule checks premise count',inline,'Keep(2)','Keep(1,2)','wrong premise count')
mutation('hidden steps cannot be cited',inline,'from 3;','from 4;','expected earlier line')
run('truth closure without minimality',pure+classical('hypotheses')+
    meta.split('proof Soundness in')[0],0,'PASS Pure.TruthClosed',fuel=50000000,timeout=120)
run('conditional Hilbert soundness completeness and instance',
    bridge+classical('hypotheses')+meta+instance,
    0,'PASS Pure.Instance',fuel=50000000,timeout=120)
graph=source('textbook/lessons/08.delta')+'\n'
run('late symbols and abbreviation',graph,0,'PASS Demo.Identity = Imp(Edge(Home, @y), Edge(Home, @y))')
run('late symbols included in quotation',graph+'print system_code(Demo);',0,'Ctor(Edge, Fm, Term, Term)')
run('another symbol in same family',graph+'''
symbol Visit : Relation(1);
expr $visit : Fm = Visit(Home);
print $visit;''',0,'Visit(Home)')
mutation('open names require declaration',graph,'symbol x, y','symbol y','unknown object')
mutation('late symbol checks arity',graph,'Relation(2)','Relation(1)','arity Edge')
mutation('family checks argument sort',graph,'Relation(Term*)','Relation(Var*)','sort mismatch')
mutation('closed identifier class',graph,'identifier;','identifier(z);','unknown or closed symbol class')
mutation('new identifier conflicts with indexed',graph,'identifier;','identifier | indexed(x);','overlapping identifier')
mutation('reject family producing binder names',graph,'Node : Term','Node : Var','compound binder category')
mutation('reject negative arity',graph,'Relation(2)','Relation(-1)','expected symbol arity')
run('symbol cannot overwrite abbreviation',graph+'symbol FromHome : Relation(1);',1,'duplicate or invalid constructor')
run('duplicate identifier',graph+'symbol y : Var;',1,'overlapping identifier')
run('symbol name conflicts with notation',graph.replace('⇒','Edge'),1,'invalid symbol Edge')
run('scoped symbol families', '''
language A scoped { V ::= identifier; T ::= V; symbol Op(T*) : T; }
language B extends A {}
symbol x : A.V;
symbol x : B.V;
symbol F : A.Op(1);
symbol F : B.Op(2);
expr $a : A.T = F(x);
expr $b : B.T = F(x,x);
print $b;''',0,'B.F(@B.x, @B.x)')
run('open identifiers avoid capture', '''
language L {
    V ::= identifier;
    Fm ::= R(V,V) | "∀" V Fm as All binder;
}
symbol x, y : V;
abbr Bind($p:Fm):Fm = ∀x, $p;
expr $q:Fm = Bind(R(x,x));
print $q;''',0,'All(@y, R(@x, @x))')
def arithmetic(*names):
    return ''.join(classical('pa/'+name) for name in names)
fol=arithmetic('logic','substitution')
pa=fol+arithmetic('pa')
addition=pa+arithmetic('addition')
project=arithmetic('hilbert')+addition+arithmetic('encoding','example')
run('PA proves left zero by induction',addition,0,'PASS PA.ZeroPlus')
run('PA distinguishes actual letter codes',project,0,'PASS PA.Distinct')
run('PA distinguishes implication and first letter',project,0,'PASS PA.IdentityNotFirst')
mutation('PA rejects collapsed letter index',project,'S(S($j))','$j','condition rejected')
mutation('PA rejects erased implication',project,'ArrowCode(PairCode($a,$b))',
         '$a','condition rejected')
separation=arithmetic('separation')
separated=project+separation
run('PA separates arbitrary arrow payloads and letters',separated,0,'PASS PA.ArrowNotLetter',fuel=500000)
run('PA specializes separation to actual translated terms',separated,0,'PASS PA.IdentityNotSecond',fuel=500000)
run('PA rejects changed arrow payload despite correct parity',
    separated.replace('ArrowCode(PairCode($a,$b))','ArrowCode(S(PairCode($a,$b)))').replace('$t := S(S(Zero)) × $pair','$t := S(S(Zero)) × S($pair)'),
    1,'condition rejected',fuel=500000)
run('PA rejects identifying arrow and letter tags',separated.replace('= S(S(Twice($n)));','= S(Twice($n));'),
    1,'condition rejected',fuel=500000)
run('PA rejects an extra successor in the letter equation',
    project+separation.replace('S(S(LetterCode(x)))','S(S(S(LetterCode(x))))'),
    1,'unexplained context difference',fuel=500000)
induction=addition.split('proof ZeroPlus')[0]+'''
proof Instance in PA : Zero + Zero = Zero ⇒ ((∀x, $left ⇒ $next) ⇒ (∀x, $left)) {
    1. Zero + Zero = Zero ⇒ ((∀x, $left ⇒ $next) ⇒ (∀x, $left)) by Induction;
}'''
run('PA raw induction instance',induction)
mutation('PA rejects wrong induction base',induction,'1. Zero + Zero = Zero','1. x + Zero = x','condition rejected')
mutation('PA rejects mismatched induction step',induction,'1. Zero + Zero = Zero ⇒ ((∀x, $left ⇒ $next)',
         '1. Zero + Zero = Zero ⇒ ((∀x, $left ⇒ $left)','condition rejected')
explicit=addition.split('proof ZeroPlus')[0]+'''
proof Explicit in PA : $left ⇒ (Zero + S(x) = S(Zero + x) ⇒ $next) {
    1. $left ⇒ (Zero + S(x) = S(Zero + x) ⇒ $next)
       by Replace with $x := y, $p := Zero + S(x) = S(y);
}'''
run('PA explicit replacement',explicit)
mutation('PA rejects false equality replacement',explicit,'$p := Zero + S(x) = S(y)',
         '$p := Zero + S(x) = y','condition rejected')
names='symbol x, y, z : Var;\n'
run('arithmetic quantifier shadowing',fol+names+'''
proof Shadow in FOL : (∀x x, x = Zero) ⇒ (∀x, x = Zero) {
    1. (∀x x, x = Zero) ⇒ (∀x, x = Zero) by Universal with $t := y;
}''')
run('arithmetic quantifier rejects capture',fol+names+'''
proof Capture in FOL : (∀x y, x = y) ⇒ (∀y, y = y) {
    1. (∀x y, x = y) ⇒ (∀y, y = y) by Universal with $t := y;
}''',1,'condition rejected')
run('arithmetic distribution rejects free parameter',fol+names+'''
proof Bad in FOL : (∀x, x = Zero ⇒ x = Zero) ⇒ (x = Zero ⇒ (∀x, x = Zero)) {
    1. (∀x, x = Zero ⇒ x = Zero) ⇒ (x = Zero ⇒ (∀x, x = Zero)) by Distribute;
}''',1,'condition rejected')
run('PA induction allows free parameters',pa+names+'''
proof Parameter in PA :
    Zero × y = z ⇒ ((∀x, x × y = z ⇒ S(x) × y = z) ⇒ (∀x, x × y = z)) {
    1. Zero × y = z ⇒ ((∀x, x × y = z ⇒ S(x) × y = z) ⇒ (∀x, x × y = z)) by Induction;
}''')
derived=source('textbook/lessons/09.delta')
run('derived rule with inferred parameters',derived,0,'PASS S.Result = C')
run('explicit derived arguments',derived.replace('S.Twice from','S.Twice(A,B,C) from'))
mutation('missing derived premise',derived,'from 1,2,3','from 1,2','wrong schema premise count')
mutation('ordered derived premises',derived,'from 1,2,3','from 1,3,2','schema premise mismatch')
mutation('derived result mismatch',derived,'4. C by','4. B by','schema premise mismatch')
mutation('conflicting named binding',derived,'from 1,2,3','from 1,2,3 with $q := A','schema premise mismatch')
mutation('cannot use later evidence',derived,'from 1,2,3','from 1,2,4','expected earlier line')
mutation('no late schema premises',derived,'5. $r by MP from 3,4','5. premise $r','premises must come first')
mutation('derived proof cannot bypass MP',derived,'from 2,1','from 1,2','premise mismatch')
mutation('specialization needs missing term',project,'Specialize from 1 with $t := $p',
         'Specialize from 1','cannot infer schema parameter')
mutation('specialization checks substitution',project,'Specialize from 1 with $t := $p',
         'Specialize from 1 with $t := Zero','condition rejected')
run('child supplies its own proofs to parent template',derived.split('proof Result')[0]+'''
system Child extends S { axiom Last: B → C; }
proof Example in Child : C {
    1. C by proof S.Twice from Start(),First(),Last();
}''')
run('PA successor addition with nested rewrites',addition,0,'PASS PA.SuccPlus')
run('addition commutes within default budget',addition,0,'PASS PA.AddComm')
run('nested rewrite checks predicate',pa+names+'''
proof Bad in PA : S(x) + Zero = S(x + Zero) {
    1. x + Zero = x by AddZero;
    2. x = x + Zero by proof FOL.Symmetry from 1 with $x := z;
    3. S(x) + Zero = S(x) by AddZero;
    4. S(x) + Zero = S(x + Zero) by proof FOL.Rewrite from 2,3
       with $x := z, $p := S(x) + Zero = z;
}''',1,'condition rejected')
rewrite=pa+names+'''
proof Change in PA : x + Zero = x {
    1. x + Zero = x by AddZero;
    2. x + Zero = x + Zero by Refl;
    3. x + Zero = x by proof FOL.Forward from 1,2;
}'''
run('rewrite only changed occurrence',rewrite)
run('rewrite both occurrences',rewrite.replace('3. x + Zero = x','3. x = x').replace('in PA : x + Zero','in PA : x'))
mutation('reject unrelated edit',rewrite,'3. x + Zero = x','3. y = x','unexplained context difference')
mutation('reject context arity',rewrite,'context($u,$v,$a,$b,slot);','context($u,$v,$a,$b);','context expects five')
run('context cannot capture a variable',pa+names+'''
proof Capture in PA : ∀x, x = x {
    1. x + Zero = x by AddZero;
    2. x + Zero = x + Zero by Refl;
    3. ∀x, x + Zero = x + Zero by Gen from 2;
    4. ∀x, x = x by proof FOL.Forward from 1,3;
}''',1,'condition rejected')
run('unused invalid proof line still checked',pa+names+'''
proof Bad in PA : x = x {
    1. x = Zero by Refl;
    2. x = x by Refl;
}''',1,'conclusion mismatch')
run('translation sees original MP after expansion',derived+'''
translation Inspect: S -> S {
    map result($d:Proof)->Fm { match lastRule($d) { MP => C } }
}
print Inspect.result(S.Result);
''',0,'\nC\n')
run('unused expanded branch is budgeted','''
language Copies { Fm ::= A; }
system S using Copies {
    axiom Start: A;
    rule Join($p:Fm) { premise $p; premise $p; conclude $p; }
}
proof Result in S : A {
    1. A by Start;
'''+''.join(f'    {i}. A by Join from {i-1},{i-1};\n' for i in range(2,16))+
'    16. A by Start; }',2,'Incomplete',fuel=500)
letters=source('textbook/lessons/10.delta')
run('mixed literal and open identifiers',letters,0,'PASS Logic.Example = Imp(@P, Imp(@q, @P))')
for kind,good,bad in [
    ('SmallLetter','x','xx'),('BigLetter','X','x'),('SmallWord','alpha','aB'),
    ('BigWord','PA','Pa'),('Capitalized','Group','GRoup'),('Any','X_12','_')]:
    grammar=f'language L {{ T ::= ident::{kind}; }}'
    run('accept '+kind,grammar+f'symbol {good} : T; expr $a:T = {good}; print $a;',0,'@'+good)
    run('reject '+kind,grammar+f'symbol {bad} : T;',1,'does not match')
run('quoted name constraint',letters+'print system_code(Logic);',0,'IdentifierClass(Atom, BigLetter)')
run('quoted actual identifier',letters+'print system_code(Logic);',0,'Identifier(Atom, P)')
mutation('no implicit declaration',letters,'symbol P, Q','symbol Q','unknown object')
run('same class distinct sorts',letters+'symbol P : Name;',1,'overlapping identifier')
run('different overlapping classes','language L { V ::= ident::SmallWord; C ::= ident::SmallLetter; } symbol a : V; symbol a : C;',1,'overlapping identifier')
run('literal claimed before open name','language L { V ::= x; C ::= ident::SmallLetter; } symbol x : C;',1,'overlapping identifier')
run('constructor claimed before name','language L { V ::= A | ident::BigLetter; } symbol A : V;',1,'overlapping identifier')
run('name claimed before constructor','language L { V ::= ident::BigLetter; symbol Op : V; } symbol A : V; symbol A : Op;',1,'invalid constructor')
run('unknown class','language L { V ::= ident::Unknown; }',1,'unknown identifier class')
run('duplicate class','language L { V ::= ident::Any | ident::Any; }',1,'duplicate identifier class')
run('protected boolean','language L { V ::= ident::Any; } symbol true : V;',1,'invalid symbol')
scopedNames='''
language A scoped { V ::= ident::BigWord; W ::= ident::Any; }
symbol P : A.V;
language B extends A {}
language C scoped { V ::= ident::BigLetter; }
symbol P : C.V;
symbol Q : A.V;
symbol Q : B.W;
expr $p : B.V = P;
print $p;
'''
run('scoped name snapshot and reuse',scopedNames,0,'@B.P')
run('inherited name occupied',scopedNames+'symbol P : B.W;',1,'overlapping identifier')
run('uppercase binder names','''
language L { V ::= ident::BigLetter; F ::= R(V,V) | "∀" V F as All binder; }
symbol X, Y : V;
abbr Bind($p:F):F = ∀X, $p;
expr $q:F = Bind(R(X,X));
print $q;''',0,'All(@Y, R(@X, @X))')
run('translation matches uppercase identifier',letters+'''
expr $letter:Atom = P;
translation Rename: Logic -> Logic {
    map rename($a:Atom)->Atom { match $a { P => Q, _ => p } }
}
print Rename.rename($letter);''',0,'@Q')
run('rule and identifier have independent names',letters+'''
symbol K : Atom;
translation Inspect: Logic -> Logic {
    map last($d:Proof)->Atom { match lastRule($d) { K => P, _ => q } }
}
print Inspect.last(Logic.Example);''',0,'\n@P\n')
run('uppercase explicit identifier','language L { T ::= identifier(P); } expr $x:T = P; print $x;',0,'@P')
run('uppercase identifier blocks abbreviation',letters+'abbr P($a:Atom):Atom = $a;',1,'invalid abbreviation')
run('capitalized needs suffix','language L { T ::= ident::Capitalized; } symbol P : T;',1,'does not match')
run('class union via extension','language L { V ::= ident::SmallLetter; V += ident::BigLetter; } symbol x, X : V;')
exercise=letters.replace('P, Q : Atom','P, Q, PA : Atom')
run('lesson ten rejects long letter',exercise,1,'does not match Atom')
run('lesson ten accepts capital words',exercise.replace('BigLetter','BigWord',1)
    .replace('P → (q → P)','PA → (q → PA)'),0,'Imp(@PA, Imp(@q, @PA))')
glivenko='\n'.join(source(f) for f in ('theories/ipc.delta',
    'theories/glivenko/lemmas.delta','theories/glivenko/example.delta'))
run('Glivenko three images, MP and recovery',glivenko,0,'PASS CPL.Recover')
mutation('Glivenko rejects identity map',glivenko,'{ NN($a) }','{ $a }','line goal mismatch')
mutation('Glivenko rejects wrong source theorem',glivenko,'formula(CPL.PeirceLaw)',
         'formula(CPL.Excluded)','line goal mismatch')
mutation('Glivenko translated premises need NNMP',glivenko,'by proof IPC.NNMP from 1,3',
         'by MP from 1,3','premise mismatch MP')
mutation('Glivenko translated premises ordered',glivenko,'by proof IPC.NNMP from 1,3',
         'by proof IPC.NNMP from 3,1','schema premise mismatch')
mutation('Glivenko cannot import classical elimination into IPC',glivenko,
         '$dne by proof IPC.NNElimination($p)','$dne by Eliminate','unknown rule Eliminate')
# Compare every migrated rule, including parameter order and side-condition calls.
def theory(*files):
    return '\n'.join(source('theories/'+name+'.delta') for name in files)+'\n'

def exported_rules(text,system,legacy=False):
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'rules.delta'
        f.write_text(text+f'\nprint system_code({system});')
        result=subprocess.check_output([exe,*(('--legacy',) if legacy else ()),f],text=True,timeout=5)
    pending=re.findall(r'[^(),\s]+|[()]',result)[::-1]
    def advance(): return pending.pop()
    def read(head):
        children=[]
        if pending and pending[-1]=='(':
            advance()
            while pending[-1]!=')':
                children.append(read(advance()))
            advance()
        if legacy and head=='Th':
            assert len(children)==1
            return children[0]
        return (re.sub(r'^(?:#(?:ZF|FOL|Post)\.|\$)','',head),tuple(children))
    rules={}
    while pending:
        head=advance()
        if head=='Rule':
            rule=read(head)
            rules[rule[1][0][0]]=rule
    return rules

for system,files in [('IPC',['ipc']),('K',['k']),('Post',['post']),
                     ('Group',['algebra','fol','group']),('ZFCI',['sets','fol','zf'])]:
    old=exported_rules(legacy05(*files),system,True)
    new=exported_rules(theory(*files),system)
    if not old or old!=new:
        raise RuntimeError('changed rules '+system+' '+str([k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)]))
    count+=1
    print('ok migrated rules',system,len(new))

run('large IPC index',theory('ipc')+'expr $a:Prop=P(123456789012345678901234567890); print $a;',0,'P(123456789012345678901234567890)')
run('current IPC',theory('ipc')+source('examples/ipc.delta'),0,'PASS IPC.Result')
modal=theory('k')+source('examples/k.delta')
run('current K distribution',modal,0,'PASS K.BoxWeakening')
mutation('K requires a theorem',modal,'Necessitate from 1','Necessitate','wrong premise count')
group=theory('algebra','fol','checks/algebra','group')
run('current group and equality',group+source('examples/group.delta'),0,'PASS Algebra.Substitute')
run('group law is not logical',group+'symbol x : Name; proof Bad in Algebra : x · e = x { 1. x · e = x by RightUnit; }',1,'unknown rule')
run('algebra rejects capture inside inverse',group+'''
symbol x, y : Name;
proof Bad in FOL : (∀x y, x = y) → (∀y, Inv(y) = y) {
    1. (∀x y, x = y) → (∀y, Inv(y) = y) by Inst with $t := Inv(y);
}''',1,'condition rejected')
sets=theory('sets','fol','checks/sets','zf')
zfExample=sets+source('examples/zf.delta')
run('current separation replacement choice and inaccessible',zfExample,0,'PASS ZFCI.Large')
mutation('separation rejects free result',zfExample,'x ∈ a ∧ x ∈ z by Separation','x ∈ a ∧ x ∈ b by Separation','condition rejected')
mutation('replacement checks renamed copy',zfExample,'∀u, u = x','∀u, u = y','condition rejected')
run('set substitution under shadowing',sets+'''
proof Shadow in FOL : (∀x, ∃x, x ∈ y) → (∃x, x ∈ y) {
    1. (∀x, ∃x, x ∈ y) → (∃x, x ∈ y) by Inst with $t := y;
}''')
run('sets reject capture',sets+'''
proof Capture in FOL : (∀x, ∃y, x ∈ y) → (∃y, y ∈ y) {
    1. (∀x, ∃y, x ∈ y) → (∃y, y ∈ y) by Inst with $t := y;
}''',1,'condition rejected')
post=theory('post')+source('examples/post.delta')
run('current Post with two grammars',post,0,'PASS Post.Join')
mutation('current Post shares environment',post,'Bind(S(Z),$right,Empty)','Bind(S(Z),$left,Empty)','condition rejected')
mutation('current Post validates production',post,'with $p := Nil','with $p := $hole','condition rejected')
hoare=theory('hoare')+source('examples/hoare.delta')
run('Hoare sequence branch and loop',hoare,0,'PASS Hoare.Countdown')
mutation('Hoare substitutes every occurrence',hoare,'Triple(S(x) = S(x),x ←','Triple(S(x) = x,x ←','condition rejected')
mutation('Hoare sequence intermediate state',hoare,'Sequence from 1,2','Sequence from 2,1','premise mismatch')
mutation('Hoare needs both branches',hoare,'Branch from 4,7','Branch from 4,4','premise mismatch')
mutation('Hoare loop checks invariant',hoare,'Loop from 4','Loop from 2','premise mismatch')
mutation('Hoare checks exit guard',hoare,'$inv ∧ ¬¬$done','$inv ∧ ¬$done','conclusion mismatch')
mutation('Hoare rejects clobbered invariant',hoare,'x ← Pred(x)','y ← Pred(x)','condition rejected')
run('Hoare substitution inside nested assertions',hoare+'''
proof Nested in Hoare : Triple(¬(S(x) + y = y) ∧ S(x) = y,x ← S(x),¬(x + y = y) ∧ x = y) {
    1. Triple(¬(S(x) + y = y) ∧ S(x) = y,x ← S(x),¬(x + y = y) ∧ x = y) by Assignment;
}''')
indices=source('examples/language/indices.delta')
run('natural index round trip',indices,0,'1729 ↦ Atom(1729)')
mutation('reject leading zero',indices,'Atom(1729)','Atom(01729)','leading zero')
mutation('reject wrong index type',indices,'Atom(1729)','Atom(x1)','sort mismatch')
mutation('nat side condition',indices,'Atom(0) by Start','Atom(1) by Start','condition rejected')
mutation('suffix still checks base',indices,'x, x1','x, xy1','does not match')
run('suffix still needs declaration',indices+'expr $bad:Name=x2;',1,'unknown object')
run('suffix conflicts with indexed','language L { V ::= indexed(x); W ::= ident::SmallLetter [nat]; } symbol x2 : W;',1,'overlapping identifier')
run('scoped nat and literal matching','''
language L scoped { Id ::= nat; Term ::= Num(Id); }
system S using L {}
translation T: S -> S {
    map change($n:nat)->nat { match $n { 0 => 42, _ => $n } }
}
expr $n:nat = translate T.change(0);
expr $t:L.Term = Num($n);
print $t;''',0,'L.Num(42)')
run('numeric shape cannot bind','language L { V ::= nat | ident::SmallLetter; T ::= V | "∀" V T as All binder; }',1,'binder needs')
run('nat id is not a formula',theory('ipc')+'expr $bad:Prop = 1;',1,'expected Prop')
auto=glivenko+source('theories/glivenko/automatic.delta')
run('automatic Glivenko proof trees',auto,0,'PASS IPC.CheckImage',fuel=30000000,timeout=60)
run('automatic proof budget',auto,2,'Incomplete')
run('quoted proof plan includes used scripts',glivenko+'print reify(Glivenko.lift);',0,'Script(IPC.NNMP')
mutation('missing MP case',glivenko,'MP => IPC.NNMP;','','missing proof case MP')
mutation('duplicate MP case',glivenko,'MP => IPC.NNMP;','MP => IPC.NNMP; MP => IPC.NNMP;','duplicate case')
mutation('missing shared cases',glivenko,'shared axioms => IPC.Intro;','','missing proof case')
mutation('wrong target template',glivenko,'IPC.NNMP;','CPL.X;','expected target proof')
simple=source('textbook/lessons/11.delta')
run('proof map quotes abbreviation body',glivenko+'print reify(Glivenko.lift);',0,'Abbreviation(NN,')
run('proof map reflects changed template',simple.replace('=> End.Output','=> End.Wrong').split('translate Send')[0]+
    'print reify(Send.move);',0,'Case(First, End.Wrong)')
run('independent proof map',simple,0,'PASS End.Again')
mutation('valid proof of wrong conclusion',simple,'=> End.Output','=> End.Wrong','translated conclusion mismatch')
mutation('wrong proof endpoint',simple,'move(Start.Input)','move(End.Output)','expected concrete source proof')
mutation('fold missing constructor',simple,'B => D;','','missing fold case B')
mutation('fold repeats constructor',simple,'B => D;','A => D;','duplicate fold case')
mutation('fold foreign target',simple,'A => C;','A => B;','foreign constructor')
run('reject open fold',simple.replace('X ::= A','X ::= ident::SmallLetter | A'),1,'open fold sort')
run('fold compiled recursive call',project+'print reify(Code.formula);',0,'Code.letter($i)')
oldEncoding=source('tests/legacy/encoding015.delta').replace('Code','Previous')
run('old and new PA encoding agree on nested formula',project+oldEncoding+"""
expr $nested : Prop = ($identity → F) → ($second → $first);
expr $old : Term = translate Previous.formula($nested);
expr $new : Term = translate Code.formula($nested);
proof Compare in PA : $old = $new { 1. $old = $new by Refl; }
""",0,'PASS PA.Compare',fuel=1000000)
witness=source('examples/translation/witness.delta')
run('proof map binds a hidden witness',witness,0,'PASS Marks.Check')
mutation('missing witness cannot be inferred',witness,' with $w := $index','','cannot infer proof map parameter')
mutation('unknown source field',witness,'$w := $index','$w := $absent','unknown source parameter')
mutation('unknown target field',witness,'$w := $index','$bad := $index','unknown template parameter')
mutation('duplicate witness',witness,'$w := $index','$w := $index, $w := $index','duplicate template parameter')
mutation('unknown argument map',witness,'$w := $index','$w := missing($index)','expected earlier unary map')
mapped=witness.replace('    proofmap','    map number($i:nat)->nat { match $i { 7 => 8 } }\n    proofmap').replace('$w := $index','$w := number($index)')
mapped=mapped.replace('    axiom Make($n:nat): Mark($n);','''    condition eight($i:nat) { eq($i,8) }
    rule Make($n:nat) { where eight($n); conclude Mark($n); }''')
run('mapped witness matches checked condition',mapped,0,'PASS Marks.Check')
mutation('mapped witness tamper',mapped,'7 => 8','7 => 9','condition rejected')
mutation('mapped witness type',mapped,'$w := number($index)','$w := formula($index)','expected Fact')
run('plan includes witness program',mapped+'print reify(Hide.send);',0,'Function(Hide.number,')
run('plan includes witness binding',mapped+'print reify(Hide.send);',0,'Bind($w, Hide.number($index))')
projection="""
language L { T ::= A | B; }
system S using L {
    derive T;
    axiom First: A;
    rule Keep($a:T,$b:T) { premise $a; conclude $a; }
}
proof Base in S : A { 1. A by First; }
proof Source in S : A { 1. A by First; 2. A by Keep from 1 with $b := B; }
proof schema Return($x:T) in S : $x { 1. premise $x; }
translation Test: S -> S {
    map id($a:T)->T { $a }
    proofmap move via id { First => S.Base; Keep => S.Return with $x := $a; }
}
translate Test { proof Copy = move(S.Source); }
"""
run('translated projection returns supplied proof',projection,0,'PASS S.Copy')
mutation('binding cannot override goal',projection,'$x := $a','$x := $b','translated conclusion mismatch')
run('Glivenko replay with reduced budget',auto,0,'PASS IPC.CheckImage',fuel=2000000,timeout=60)
numbering=source('examples/reflection/rule-number.delta')
for theory,name,tag,rank in [('classical/pa/hilbert','cpl','Classical',5),('ipc','ipc','Intuitionist',3),('k','k','ModalLogic',4)]:
    code=source('theories/'+theory+'.delta')+'\n'+numbering+source('examples/reflection/'+name+'.delta')
    run('reflect '+name+' rule order',code,0,'At('+tag+', '+'After('*(rank-1)+'First'+')'*rank)
tiny='language L { T ::= A; } system IPC using L { axiom MP: A; axiom Other: A; }'
driver=source('examples/reflection/ipc.delta')
run('MP first',tiny+numbering+driver,0,'At(Intuitionist, First)')
run('MP moved',tiny.replace('MP: A; axiom Other','Other: A; axiom MP')+numbering+driver,0,'At(Intuitionist, After(First))')
run('missing MP',tiny.replace('MP','Missing')+numbering+driver,1,'no matching case')
run('wrong quotation kind',tiny+numbering+driver.replace('system_code(IPC)','reify(Number.mp)'),1,'expects system_code')
run('snapshot is separate from object syntax',tiny+numbering+driver+'expr $bad:T = $source;',1,'unknown metavariable')
run('snapshot cannot shadow expression',tiny+'expr $source:T = A;'+numbering+driver,1,'duplicate snapshot')
run('expression cannot shadow snapshot',tiny+numbering+driver+'expr $source:T = A;',1,'duplicate expr')
run('program snapshot',tiny+numbering+'snapshot $f = reify(Number.mp); verify $f;',0,'CURRENT $f')
opened='language L { T ::= ident::SmallLetter; } system S using L {} snapshot $old = system_code(S); symbol x:T;'
run('symbol invalidates snapshot',opened+'verify $old;',1,'stale snapshot')
run('fresh snapshot after symbol',opened+'snapshot $new = system_code(S); verify $new;',0,'CURRENT $new')
run('implementation changes dependencies',tiny.replace('axiom MP','condition test(); axiom MP')+
    'snapshot $old = system_code(IPC); implement IPC.test { true } verify $old;',1,'stale snapshot')
views='translation View: DML.Syntax -> S { map grammar($s:Code)->Ast { declarationsOf($s) } }'
run('fresh declarations visible',opened+views+'print View.grammar(system_code(S));',0,'Identifier(T, x)')
run('snapshot preserves prior declarations',opened+views+'print View.grammar($old);',0,'IdentifierClass(T, SmallLetter), End')
run('reflect rule bodies',tiny+views.replace('-> S','-> IPC').replace('declarationsOf','rulesOf')+'print View.grammar(system_code(IPC));',0,'Rule(MP, Params, Premises, Conditions, A)')
parity=source('examples/translation/parity.delta')
run('private branching in second map',parity,0,'Ticket(1729) ↦ Blue')
for number in ['0','8','12345678901234567890123456789012']:
    run('decimal branch '+number,parity.replace('1729',number),0,'Ticket('+number+') ↦ Red')
run('private helper included transitively',parity+'print reify(Direct.color);',0,'Function(#map.Paint.color.even,')
run('private helper cannot be called externally',parity+'print Paint.color.even(2);',1,'expected expression')
mutation('digit needs numeral',parity,'lastDigit($i)','lastDigit(true)','expects one nat')
mutation('private return checked',parity,'_ => false','_ => Red','expected Bool')
mutation('duplicate private name',parity,'private choose','private even','duplicate private map helper')
mutation('missing branch still fails through composition',parity,', 8 => true,\n                _ => false',', 8 => true','no matching case')
recursive=parity.replace('match lastDigit($i)', 'match $i').replace('_ => false','_ => even(dropDigit($i))')
run('recursive decimal traversal reaches zero',recursive,0,'Ticket(1729) ↦ Red')
run('divergent branch remains incomplete',recursive.replace('dropDigit($i)','$i'),2,'Incomplete',fuel=200)
compose=source('examples/translation/compose.delta')
run('composed expression and proof agree with sequential path',compose,0,'PASS End.Compare = Red')
run('composition retains unused constructor image',compose+"""
expr $other : Letter = B;
expr $blue : Color = translate Direct.same($other);
print $blue;
""",0,'Blue')
run('right identity on expression and proof',compose+"""
translation Remain: End -> End {
    identity color: Color;
    identity keep: Proof;
}
translation Right: Start -> End {
    compose color = Direct.color then Remain.color;
    compose send = Direct.send then Remain.keep;
}
translate Right {
    $right = color(Start.Input);
    proof RightImage = send(Start.Input);
}
proof CheckRight in End : $direct {
    1. $right by proof End.RightImage;
}
""",0,'PASS End.CheckRight = Red')
run('reify nested proof composition',compose+'print reify(Direct.keep);',0,'ComposeProof(Direct.send, Start, End, Count.send, Paint.send)')
run('expression composition includes earlier functions',compose+'print reify(Direct.same);',0,'Function(Paint.color,')
mutation('identity must stay in one system',compose,'Stay: Start -> Start','Stay: Start -> End','identity requires')
mutation('identity rejects foreign sort',compose,'identity letter: Letter','identity letter: Color','foreign identity sort')
mutation('cannot compose backward',compose,'Count.number then Paint.color','Paint.color then Count.number','composition endpoint mismatch')
mutation('cannot mix map and proofmap',compose,'Count.number then Paint.color','Count.number then Paint.send','cannot mix')
mutation('no recursive composition',compose,'Count.number then Paint.color','Direct.color then Paint.color','expected earlier qualified map')
run('reject different systems sharing one language',compose.replace('translation Paint: Middle','system Another using Numbers {}\ntranslation Paint: Another').replace('proofmap send via color { Unit => End.Output; }',''),1,'composition endpoint mismatch')
mutation('composition checks intermediate sort',compose,'fold color: Number -> Color { One => Red; Two => Blue; }','map color($n:nat)->Color { Red }','composition sort mismatch')
mutation('composition checks arity',compose.replace('proofmap send via color { Unit => End.Output; }',''),'fold color: Number -> Color { One => Red; Two => Blue; }','map color($n:Number,$m:Number)->Color { Red }','requires unary')
directOnly=compose.split('// The intermediate')[0]+'translate Direct { proof Alone = send(Start.Input); }'
mutation('cannot discard invalid intermediate evidence',directOnly.replace('system Middle using Numbers { derive Number;', 'system Middle using Numbers { derive Number; axiom Bad: Two;').replace('Unit => End.Output;', 'Unit => End.Output; Bad => End.Output;'),'Single in Middle : One { 1. One by Unit;', 'Single in Middle : Two { 1. Two by Bad;', 'translated conclusion mismatch First')
roundtrip=glivenko+source('theories/glivenko/roundtrip.delta')
run('Glivenko then inclusion requires classical recovery',roundtrip,0,'PASS CPL.RecoverElimination',fuel=2000000)
run('round trip is not identity',roundtrip.replace('1. $returned by proof CPL.Returned','1. DNE($p) by proof CPL.Returned'),1,'line goal mismatch',fuel=2000000)
switch=source('textbook/lessons/12.delta')
run('lesson twelve double flip',switch,0,'twice  On ↦ On')
run('lesson twelve other state',switch.replace('State = On','State = Off'),0,'twice  Off ↦ Off')
run('lesson twelve identity',switch,0,'keep  On ↦ On')
lesson13=source('textbook/lessons/13.delta')
run('count inherited rules',lesson13,0,'1\n2\nCURRENT $before')
run('partial counting is explicit',lesson13.replace('axiom Stop: Off;', 'axiom Stop: Off; axiom Again: On;'),1,'no matching case')
import internalization
pa_program=arithmetic('hilbert','logic','substitution','pa','encoding','program')
internalization.check_pa(exe,pa_program)
count+=1
print('ok independent PA decoding reproduces ProgramV1 and earlier quotations')
lesson14=source('textbook/lessons/14.delta')
internalization.check_flip(exe,lesson14)
count+=1
print('ok fixed ProgramV1 tree for composed map')
run('program as an ordinary target word',lesson14,0,'VERIFIED $saved = Bits(Flip.twice)')
run('reject wrong entry',lesson14.replace('verify $saved = Bits(Flip.twice)','verify $saved = Bits(Flip.once)'),1,'program')
run('round trip charged to budget',lesson14,2,'Incomplete',fuel=300)
mutation('ambiguous bits',lesson14,'one = I','one = O','ambiguous representation')
mutation('leaf overlaps join',lesson14,'one = I','one = Join(O,O)','ambiguous representation')
mutation('representation must save both blocks',lesson14,'Join($a,$b)','$a','unused representation')
mutation('representation cannot duplicate a block',lesson14,'Join($a,$b)','Join($b,$b)','repeated representation')
mutation('representation cannot call maps',lesson14,'one = I','one = Flip.once(On)','binder-free constructor')
mutation('wrong representation language',lesson14,'one = I','one = On','foreign constructor')
mutation('reject snapshot as object',lesson14,'internalize $saved = Bits(Flip.twice);','snapshot $saved = program(Flip.twice);','unknown encoded expression')
run('capture composed paths',parity+'print program(Direct.color);',0,'Translation(Paint, Endpoints(Middle, End))')
run('capture nested private dependency',parity+'print program(Direct.color);',0,'Function(#map.Paint.color.even,')
run('reject unsupported proof map',compose+'print program(Direct.send);',1,'does not support proof maps')
run('reject implicit reflection',tiny+numbering+'print program(Number.mp);',1,'unsupported ProgramV1 operation')
run('reject unresolved calls',lesson14.replace('compose twice = Flip.once then Flip.once;', 'map twice($x:State)->State { Flip.unknown($x) }'),1,'unsupported ProgramV1 operation')
run('no need to run the program',lesson14.replace('compose twice = Flip.once then Flip.once;', 'map twice($x:State)->State { Flip.twice($x) }'),0,'VERIFIED')
archive=lesson14[lesson14.index('language Words'):lesson14.index('internalize')]
small="""language L { State ::= On | Off; Name ::= identifier; }
system S using L {
    condition ok($s:State) { eq($s,On) }
    rule Accept($x:State) { where ok($x); conclude $x; }
}
abbr Mark($s:State):State = $s;
translation T: S -> S {
    map f($s:State)->State {
        private aux($x:State)->State { Mark($x) }
        match $s { Off => On, On => aux($s) }
    }
}
"""+archive
run('snapshot includes runtime abbreviations',small+'print program(T.f);',0,'Abbreviation(Mark,')
run('snapshot includes condition body',small+'print program(T.f);',0,'Function(#S.ok,')
run('program snapshot detects language growth',small+'snapshot $old = program(T.f); symbol x:Name; verify $old;',1,'stale snapshot')
run('no unresolved conditions',small.replace('{ eq($s,On) }',';')+'print program(T.f);',1,'missing ProgramV1 dependency')
# Save the actual word and check it against a fresh runtime, not a hash.
word=internalization.output(exe,small+'internalize $saved = Bits(T.f); print $saved;')[-1]
def readback(word):
    return 'expr $copy:Word = '+word+'; verify $copy = Bits(T.f);'
run('read exported program in another session',small+readback(word),0,'VERIFIED')
run('tampered leading bit',small+readback(word.replace('I','O',1)),1,'missing initial program bit')
for title,old,new in [
        ('map body','Off => On','Off => Off'),
        ('private dependency','Mark($x)','Mark(On)'),
        ('abbreviation body','State = $s','State = On'),
        ('condition body','eq($s,On)','eq($s,Off)'),
        ('endpoint rule','conclude $x','conclude Off'),
        ('endpoint name','T: S -> S','T: S -> S2')]:
    assert old in small
    changed=small.replace(old,new)
    if title=='endpoint name':
        changed=changed.replace('translation T','system S2 extends S {} translation T')
    run('reject changed '+title,changed+readback(word),1,'program')
run('ignore unrelated maps',small+'translation Ignore: S -> S { identity same: State; }'+readback(word),0,'VERIFIED')
run('scoped word target',lesson14.replace('language Words {','language Words scoped {')
    .replace('Archive : Word','Archive : Words.Word'),0,'VERIFIED')
run('deep representation stops safely',lesson14.replace('Join($a,$b)','Join('*12+'$a'+',O)'*11+',$b)'),2,'Incomplete',fuel=1000000)
run('no stale encoded word after symbol registration',small+'''internalize $w = Bits(T.f);
symbol x:Name; verify $w = Bits(T.f);''',1,'program arity mismatch')
weighted=lesson14.replace('Join(Word,Word);','Join(Word,Word) | Block(Word,Word,Word);').replace(
    'join($a,$b) = Join($a,$b);','join($a,$b,$w) = Block($a,$b,$w); unit = I; combine($a,$b) = Join($a,$b);')
run('weighted packing in another system',weighted,0,'VERIFIED',fuel=500000)
wrong=weighted[weighted.index('representation'):weighted.index('internalize')].replace('Bits','Bad').replace('unit = I','unit = O')
run('wrong digit weight rejected',weighted+wrong+'verify $saved = Bad(Flip.twice);',1,'wrong representation unit',fuel=500000)
run('reject wrong weight composition',weighted+wrong.replace('unit = O','unit = I').replace('Join($a,$b)','Join($b,$a)')+
    'verify $saved = Bad(Flip.twice);',1,'wrong representation',fuel=500000)
run('old reify cannot serve as program encoding',lesson14+'snapshot $old = reify(Flip.twice); verify $old = Bits(Flip.twice);',1,'unknown encoded expression')
lesson15=source('textbook/lessons/15.delta')
run('structural fallback and ordered nested calls',lesson15,0,
    'Calls(Call(Flip.once, Args(On), On, 1, Calls, Off), Call(Flip.once, Args(Off), Off, 2, Calls, On))')
run('structural word without a call',lesson15,0,'INTERNALIZED Flip.twice in Archive')
run('verify compares actual input',lesson15.replace('verify $run = View(Flip.twice($start));',
    'expr $other:State = Off; verify $run = View(Flip.twice($other));'),1,'structural constructor mismatch')
run('program cannot stand for an execution',lesson15.replace('verify $run','verify $code'),1,'structural constructor mismatch')
run('execution requires a value',lesson15.replace('twice($start)','twice(Flip.once($start))'),1,'expression variable or numeral')
run('execution checks input sort',lesson15.replace('twice($start)','twice(0)'),1,'expected State')
run('calling a nullary map differs from quoting it',lesson15.replace('fold once:', 'map start($i:nat)->State { On } map pick()->State { Off } fold once:')+
    'internalize $v = View(Flip.pick()); verify $v = View(Flip.pick()); print execution(Flip.start(3));',0,
    'Call(Flip.start, Args(3), Unit, 1, Calls, On)')
run('explicit empty argument list in output',lesson15.replace('fold once:', 'map pick()->State { Off } fold once:')+
    'internalize $v = View(Flip.pick()); verify $v = View(Flip.pick());',0,'VERIFIED $v = View(Flip.pick())')
run('trace captures private calls in match',parity+'print execution(Direct.color($ticket));',0,
    'Call(#map.Paint.color.choose, Args(1729), false, 2, Calls(Call(#map.Paint.color.even, Args(1729), 9, 6, Calls, false)), Blue)')
run('binary V1 can also transport executions',lesson14+'''
expr $on:State = On;
internalize $run = Bits(Flip.twice($on));
verify $run = Bits(Flip.twice($on));
''',0,'VERIFIED $run',fuel=500000)
run('trace keeps failure',lesson15.replace('compose twice = Flip.once then Flip.once;',
    'map twice($x:State)->State { match $x { Off => On } }'),1,'no matching case')
run('trace keeps budget exhaustion',lesson15.replace('compose twice = Flip.once then Flip.once;',
    'map twice($x:State)->State { Flip.twice($x) }'),2,'Incomplete')
mutation('structural label must take nat',lesson15,'Raw(nat,Data)','Raw(Data,Data)','sort mismatch')
mutation('duplicate direct case',lesson15,'case "Off"','case "On"','duplicate structural case')
mutation('direct constructors are exclusive',lesson15,'= Dark;','= Light;','ambiguous structural constructor')
mutation('fallback root reserved',lesson15,'= Run;','= Raw;','ambiguous structural constructor')
mutation('ambiguous structural list',lesson15,'empty = Nil','empty = Cons(Nil,Nil)','ambiguous child list')
mutation('actual field type checked',lesson15,'| Run(Data,Data)','| Run(nat,Data)','sort mismatch')
run('structural fallback supports scoped languages',lesson15.replace('language Records {','language Records scoped {')
    .replace('Archive : Data','Archive : Records.Data'),0,'VERIFIED')
run('declared case may use subsorts',lesson15.replace('Data ::= Nil','D ::= Light | Dark; Data ::= D | Nil')
    .replace(' | Light | Dark;',';'),0,'VERIFIED')
run('structural representation of PA translator',
    arithmetic('hilbert','logic','substitution','pa','encoding')+
    lesson15[lesson15.index('language Records'):lesson15.index('expr $start')]+
    'internalize $saved = View(Code.formula); verify $saved = View(Code.formula);',
    0,'VERIFIED $saved',fuel=500000)
audit=source('examples/execution.delta')
run('independent table theory checks both executions',audit,0,'PASS Audit.FromDark')
run('different translation changes the theorem',audit.replace('On => Off','On => On').replace(
    'Returns($table,Light,Dark,$a)','Returns($table,Light,Light,$a)'),0,'PASS Audit.FromLight')
mutation('old claim fails after changing the program',audit,'On => Off','On => On','conclusion mismatch')
mutation('unhandled labels fail closed',audit,'case "Off" = Dark;','','missing structural case Off/0')
# Recheck printed target objects in a fresh process without the original map.
book,light,dark=internalization.output(exe,audit+'print $table; print $a; print $b;')[-3:]
only_target=audit[audit.index('language Tables'):audit.index('// Direct renaming')]
standalone=only_target+f'expr $table:Data = {book}; expr $a:Data = {light}; expr $b:Data = {dark};\n'+audit[audit.index('proof FromLight'):]
run('target proof needs no translation or source language',standalone,0,'PASS Audit.FromDark')
run('target rejects wrong branch',standalone.replace('Dark, Second, NoCalls','Dark, First, NoCalls'),1,'conclusion mismatch')
run('target rejects false output',standalone.replace('Second, NoCalls, Light','Second, NoCalls, Dark'),1,'conclusion mismatch')
run('target checks equality to embedded program',standalone.replace('Group(Alias, Ends(Title, Title))','Title',1),1,'conclusion mismatch')
run('target rejects out of order second match',standalone.replace('Row(Light, Dark)','Row(Dark, Dark)')
    .replace(audit[audit.index('proof FromLight'):audit.index('proof FromDark')],''),1,'condition rejected #Audit.different')
run('verify can check exported trace',audit.split('internalize $table')[0]+f'expr $copy:Data = {light}; verify $copy = Native(Flip.once($on));',0,'VERIFIED')
run('verify rejects exported trace with altered output',audit.split('internalize $table')[0]+
    'expr $copy:Data = '+light.replace('NoCalls, Dark','NoCalls, Light')+'; verify $copy = Native(Flip.once($on));',1,'structural constructor mismatch')
reader=arithmetic('trace')
letters=arithmetic('hilbert','logic','substitution','pa','encoding')+reader
run('recursive trace checked by Reader',letters,0,'PASS Reader.Inspect',fuel=2000000)
shorter=letters.replace('Next($j) => S(S($j))','Next($j) => S($j)')
run('changed fold changes expected output',shorter,1,'conclusion mismatch',fuel=2000000)
run('Reader adapts to a different number of successors',shorter.replace('Succ(Succ($one))','Succ($one)'),0,
    'PASS Reader.Inspect',fuel=2000000)
leaf,step=internalization.output(exe,letters+'print $leaf; print $step;',2000000)[-2:]
def in_reader(a,b):
    return reader.split('representation View')[0]+f'expr $leaf:Data={a}; expr $step:Data={b};\n'+reader[reader.index('expr $one'):]
run('recursive certificate checked without PA, CPL or the translation',in_reader(leaf,step),0,'PASS Reader.Inspect',fuel=2000000)
tampered=in_reader(leaf,step).replace('Succ(Succ(Rec(Child)))','Succ(Rec(Child))')
run('changed recursive body with original outputs',tampered,1,'condition rejected #Reader.result',fuel=2000000)
run('changed base with original outputs',in_reader(leaf,step).replace('Arm(Start, Succ(Base))','Arm(Start, Base)'),1,
    'condition rejected #Reader.result',fuel=2000000)
run('wrong nested return',in_reader(leaf,step.replace('NoCalls, Succ(Base)','NoCalls, Base')),1,'premise mismatch',fuel=2000000)
run('wrong matched object',in_reader(leaf,step.replace('Arg(Advance(Start)), Advance(Start)','Arg(Advance(Start)), Start')),1,
    'conclusion mismatch',fuel=2000000)
mutation('list case requires a unary constructor',lesson15,'case "On" = Light','case "On"(*) = Light','expected child list and unary')
mutation('list case requires list operations',audit,'case "Args" = Argument','case "Args"(*) = Argument','expected child list and unary')
run('wrong variadic label',letters.replace('case "Dependencies"','case "Other"'),1,
    'condition rejected #Reader.result',fuel=2000000)
# Totality uses ProgramV1 only. The proofs quantify over inputs, not trace samples.
fold_logic=source('theories/fold-logic.delta')
cpl_pa=arithmetic('hilbert','logic','substitution','pa','encoding')
total=arithmetic('totality')
mode=['--brief']
def total_test(title,src,error=''):
    run(title,src,1 if error else 0,error or 'PASS Folds.FormulaTotal',fuel=2000000,timeout=30)

proofs=total[total.index('proof schema IndicesTotal'):]
prefix=cpl_pa+fold_logic+total[:total.index('proof schema IndicesTotal')]
reported=internalization.output(exe,prefix+proofs+'\nprint $letters; print $program;',2000000)
assert 'PASS Folds.LetterTotal' in reported and 'PASS Folds.FormulaTotal' in reported
index_book,formula_book=reported[-2:]
assert 'Entry(Letters,' in index_book and 'Entry(Formulas,' in formula_book
count+=1
print('ok two closed totality theorems by structural induction')
detached=fold_logic+f'expr $letters:Data={index_book}; expr $program:Data={formula_book};\n'
total_test('universal proofs without loading CPL, PA or any translation',detached+proofs)
total_test('wrong induction variable',detached+proofs.replace('$y := b','$y := a'),'condition rejected #Inductive.absent')
total_test('wrong output witness',detached+proofs.replace('$t := $image','$t := O'),'condition rejected #Inductive.witness')
total_test('changing the program between induction cases',detached+proofs.replace('IndicesTotal($program)','IndicesTotal($letters)'),'line goal mismatch')
total_test('wrong implication witness',detached+proofs.replace('Times($sum,$sum),u','Times($sum,$sum),v'),'condition rejected #Folds.equation')
total_test('cannot assume both children have the same output',detached+proofs.replace('Plus(u,v)','Plus(u,u)')
    .replace('Formulas,b,v','Formulas,b,u').replace('exists v,','exists u,'),'condition rejected #Inductive.freshOutput')
total_test('induction checks both subformulas',detached+proofs.replace('Formulas,b,v','Formulas,a,v').replace('Arrow(a,b)','Arrow(a,a)'),
    'condition rejected #Inductive.instance')
total_test('wrong structure of the source language',detached.replace('Unary(IxSucc, Indices, Indices)',
    'Unary(IxSucc, Indices, Propositions)')+proofs,'condition rejected #Folds.equation')
collapsed=prefix.replace('Next($j) => S(S($j))','Next($j) => $j')
total_test('changed letter fold invalidates old witness',collapsed+proofs,'condition rejected #Folds.equation')
total_test('constant letter map is still total with its own witness',collapsed+proofs.replace('Up(Up(u))','u'))
# Keep all three pattern shapes, but ask the last branch to recurse on its entire input.
loop=cpl_pa.split('    fold formula:')[0]+'''
    map formula($value:Prop)->Term {
        match $value {
            F => Zero, Atom($i) => Code.letter($i),
            Imp($a,$b) => Code.formula($value)
        }
    }
}
'''
total_test('self call on unchanged input cannot pass as a child call',loop+fold_logic+total,
    'condition rejected #Folds.equation')
mode=[]
# Delta.Syntax: selecting a dependency keeps the outer program intact.
lesson16=source('textbook/lessons/16.delta')
run('choose an entry in a saved program',lesson16,0,'CURRENT $f = entry($p, Flip.once)')
run('read ordered branches',lesson16,0,'Cases(Case(On, Off), Case(Off, On))')
run('qualified syntax names only',lesson16.replace('entry($p, Flip.once)','entry($p, once)'),1,'expected qualified entry')
run('no lookup outside the saved closure',lesson16.replace('program(Flip.twice)','program(Flip.once)').replace(
    'entry($p, Flip.once)','entry($p, Flip.twice)'),1,'entry not in program snapshot')
run('entry rejects system snapshot',lesson16.replace('program(Flip.twice)','system_code(S)'),1,'expected program snapshot')
run('encoding outside syntax translation',lesson16.replace('Delta.Syntax','S'),1,'encoding requires Delta.Syntax')
run('no duplicate encoding',lesson16.replace('encoding save','encoding name'),1,'duplicate encoding')
run('entry is not the standalone program',lesson16+'verify $copy = Read.save(Flip.once);',1,'structural label')
run('reject system in program view',lesson16+'print Read.name(system_code(S));',1,'expects program')
run('check selected entry against current dependencies',lesson16.replace('State ::= On | Off;',
    'State ::= On | Off; Name ::= ident::SmallLetter;').replace('verify $f;', 'symbol x:Name; verify $f;'),1,'stale snapshot')
run('inspect historical entry after symbol',lesson16.replace('State ::= On | Off;',
    'State ::= On | Off; Name ::= ident::SmallLetter;').replace('verify $f;', 'symbol x:Name; print Read.name($f);'),0,'VERIFIED $copy')
for view,out in [('definitionOf','Function(Flip.once'),('resultOf','State'),('parametersOf','Params($value(State))'),
                 ('subjectOf','$value'),('packageOf','Code(ProgramV1(Flip.twice')]:
    run('program view '+view,lesson16.replace('branchesOf',view),0,out)

mode=['--brief']
library=fold_logic+arithmetic('study','fold-proofs')
study=arithmetic('derived-totality')
new=cpl_pa+library+study
total_test('derive five witnesses from one package',new)
total_test('derive changed letter witness',new.replace('Next($j) => S(S($j))','Next($j) => $j'))
total_test('reject a forged derived witness',new.replace('$atom,$image) from','$atom,$zero) from'),'condition rejected #Folds.equation')
total_test('reject a recursive call on the parent in witness construction',loop+library+study,'no matching case in #map.Study.witness.child')
names=['program','zero','next','falseImage','atom','image']
values=internalization.output(exe,new+''.join('print $'+n+';' for n in names),2000000)[-len(names):]
assert values[0]==formula_book, 'nested encoding changed the original structural representation'
# print shows internal object identifiers. Restore the two Folds variable names for source.
values[1:]=[v.replace('@u','u').replace('@v','v') for v in values[1:]]
objects=''.join(f'expr ${n} : {"Data" if n=="program" else "Output"} = {v};' for n,v in zip(names,values))
total_test('replay generated witnesses without Study or source',fold_logic+arithmetic('fold-proofs')+objects+study[study.index('proof LetterTotal'):])
# A nonrecursive translation. Check the abbreviation body, not just its name.
contexts=source('theories/glivenko/contexts.delta')
read_context=source('theories/glivenko/read.delta')
properties=source('theories/glivenko/properties.delta')
def context_test(title,src,error=''):
    run(title,src,1 if error else 0,error or 'PASS Contexts.Faithful',fuel=2000000,timeout=30)
context_test('Glivenko formula context, totality and injectivity',glivenko+contexts+read_context+properties)
# Drop the unrelated example proofs so they cannot reject the mutation first.
bare=glivenko.split('expr $p : Prop')[0]
experiment=bare+contexts+read_context+properties
context_test('same call but one negation in the abbreviation',
    experiment.replace('Not(Not($a))','Not($a)'),'condition rejected #Contexts.wrapper')
context_test('constant argument instead of the input',experiment.replace('{ NN($a) }','{ NN(Bot) }'),
    'condition rejected #Contexts.wrapper')
context_test('recovery cannot descend into falsity',experiment.replace('by GoLeft from 2','by GoRight from 2'),
    'premise mismatch')
context_test('proof map quotation remains unsupported',bare+'print program(Glivenko.lift);',
    'ProgramV1 does not support proof maps')
book=internalization.output(exe,glivenko+contexts+read_context+'print $book;',2000000)[-1]
context_test('Glivenko replay with only the encoded book',contexts+'expr $book:Data='+book+';'+properties)
context_test('reject detached book with wrong argument',contexts+'expr $book:Data='+book.replace(
    'Cons(Arg, Nil)','Cons(BottomNode, Nil)')+';'+properties,'condition rejected #Contexts.wrapper')
context_test('renaming the wrapper preserves its action',experiment.replace('NN(', 'TwiceNeg('))
constant=bare.replace('Not(Not($a))','Bot')+contexts+read_context+'''
proof Constant in Contexts : Total($book) {
    1. Reads(BottomNode,Falsity) by Bottom;
    2. Acts($book,Falsity) by Expand from 1;
    3. Total($book) by Exists from 2;
}
'''
run('constant map remains total',constant,0,'PASS Contexts.Constant',fuel=2000000)
context_test('a constant has no hole to recover',constant+'''
proof Invalid in Contexts : Recoverable(Falsity) {
    1. Recoverable(Falsity) by Here;
}
''','conclusion mismatch')
# Four translation studies. Each is loaded in its own environment.
def sample(*files):
    return '\n'.join(source('theories/samples/'+f+'.delta') for f in files)
def study_run(name,script,expected,error=False):
    run(name,script,int(error),expected,fuel=5000000,timeout=30)

unary=sample('unary/source')
triple=unary.replace('Next(Next($w))','Next(Next(Next($w)))')
height=arithmetic('logic','substitution','pa','addition')
endpoint=sample('unary/pa')
family=sample('unary/sets')
study_run('height soundness and completeness in PA',height+unary+endpoint,'PASS PA.Complete')
study_run('intersection of all closed sets',unary+family,'PASS Sets.Complete')
study_run('read the actual three-step rule',triple+family.split('proof Sound')[0]+'print $closed;',
          'Stable(Succ(Succ(Succ(O))))')
study_run('three steps invalidate the PA successor proof',height+triple+endpoint,'conclusion mismatch',True)
study_run('three steps invalidate the old family proof',triple+family,'premise mismatch',True)
study_run('three steps yield the multiples of three',triple+family.replace('Succ(Succ(O))','Succ(Succ(Succ(O)))'),
          'PASS Sets.Complete')
study_run('reject a different unary alphabet',unary.replace('Z | Next','Z | Other | Next'),
          'no matching case',True)
study_run('reject a different initial rule',unary.replace('Initial: Z','Initial: Next(Z)'),
          'no matching case',True)
study_run('reject a constant jump',unary.replace('Next(Next($w))','Next(Next(Z))'),
          'no matching case',True)

ski=sample('ski/calculus','ski/compiler','ski/check')
study_run('SKI nested reduction and shadowing',ski,'PASS SKI.Shadow')
study_run('SKI actually replays a derivation',ski,'PASS SKI.Beta from Walk.Nested')
study_run('SKI rejects an incorrect substitution',ski.replace('Pair($j,V($j)) => $n','Pair($j,V($j)) => $m'),
          'translated conclusion mismatch',True)
study_run('SKI cannot discard the bound variable',ski.replace('Pair(true,V(_)) => I','Pair(true,V(_)) => K'),
          'translated conclusion mismatch',True)
study_run('SKI cannot use a constant certificate with a free occurrence',
          ski.replace('V(0),V(2)) by Hit','V(0),V(2)) by Constant'),'condition rejected',True)
duality=sample('duality/lattice','duality/dual')
study_run('lattice duality round trip',duality,'PASS L.Recover')
study_run('reversing cut requires swapping premises',duality.replace('Cut from 2,1','Cut from 1,2'),
          'premise mismatch',True)
study_run('preserving entailment direction is wrong',duality.replace('=> $b ⊢ $a','=> $a ⊢ $b'),
          'translated conclusion mismatch',True)
study_run('dual requires swapping top and bottom',duality.replace('Top => Bot','Top => Top'),
          'translated conclusion mismatch',True)

quoted=source('textbook/lessons/17.delta')
run('source system brackets in proof',quoted,0,'PASS Lamp.Check')
lesson17=quoted.replace('Panel[[On]]','Signal(On)')
run('inline lesson with a hand-written target',lesson17,0,'PASS Lamp.Check')
run('inline translation supplies no theorem',lesson17.replace('Signal(On)','Signal(Off)'),1,'final goal mismatch')
run('wrong inline output category',lesson17.replace('$lit : Color','$lit : Claim'),1,'no matching inline')
run('inline source rejects target constructors',lesson17.replace('Signal.color(On)','Signal.color(Green)'),1,'foreign constructor')
run('unknown explicit map',lesson17.replace('Signal.color','Signal.missing'),1,'no matching inline')
run('no open input in schemas',lesson17+'''
translation Stay: Lamp -> Lamp { identity same: Color; }
proof schema Bad($x:Color) in Lamp : Shows(Stay($x)) { 1. Shows(Green) by Ready; }
''',1,'concrete input')
run('inline syntax unavailable in rules',lesson17+'''
system More using Lights { axiom Bad: Shows(Signal(On)); }
''',1,'unknown object')
alt=lesson17.replace('fold color:', '''map other($s:State)->Color { match $s { Off => Green } }
    fold color:''')
run('ambiguous even when only one map runs',alt,1,'Signal.color or Signal.other')
run('qualified map resolves ambiguity',alt.replace('Signal(On)','Signal.color(On)'),0,'PASS Lamp.Check')
run('no retry after a partial map fails',alt.replace('Signal(On)','Signal.other(On)'),1,'no matching case')
run('wrong language inside ambiguous call',alt.replace('Signal(On)','Signal(Signal.other(On))'),1,'target language mismatch')
run('result type selects a map in a constructor',lesson17.replace('fold color:', '''
    map claim($s:State)->Claim { Shows(Red) }
    fold color:''')+'expr $c : Claim = Signal(Off); print $c;',0,'Shows(Red)')
run('explicit multiple source arguments',lesson17.replace('fold color:', '''
    map pick($s:State,$t:State)->Color { Signal.color($t) }
    fold color:''').replace('Signal.color(On)','Signal.pick(Off,On)'),0,'PASS Lamp.Check')
run('ambiguity precedes inner map execution',alt.replace('translation Signal:', '''
translation Self: Panel -> Panel {
    map partial($s:State)->State { match $s { Off => On } }
}
translation Signal:''').replace('Signal(On)','Signal(Self(On))'),1,'ambiguous inline')
run('inline resource exhaustion',lesson17.replace('fold color:', '''
    map loop($s:State)->Color { Signal.loop($s) }
    fold color:''').replace('Signal.color(On)','Signal.loop(On)'),2,'Incomplete',fuel=150)
scopes='''language A scoped { F ::= X | F "+" F as Pair left 50; }
language B scoped { F ::= X | F "+" F as Pair right 50; }
language C scoped { F ::= X | F "+" F as Pair left 50; }
system One using A {}
system Two using B {}
system Three using C {}
translation AB: One -> Two {
    map read($x:A.F)->B.F { match $x { A.Pair(A.Pair(A.X,A.X),A.X) => B.X } }
}
translation BC: Two -> Three {
    map read($x:B.F)->C.F { match $x { B.Pair(B.X,B.Pair(B.X,B.X)) => C.X } }
}
expr $x : C.F = BC(AB(X + X + X) + X + X) + X + X;
print $x;
'''
run('nested inline operator scopes restore associativity',scopes,0,'C.Pair(C.Pair(C.X, C.X), C.X)')
run('wrong intermediate language',scopes.replace('BC(AB','AB(AB'),1,'target language mismatch')
run('inner call fails without a fallback',scopes.replace('AB(X + X + X)','AB(X)'),1,'no matching case')
run('shared spelling in two source languages',scopes+'''
translation AC: One -> Three { map read($x:A.F)->C.F { C.X } }
expr $both : C.F = AC(X) + BC(X + X + X);
print $both;
''',0,'C.Pair(C.X, C.X)')
run('translation name is not a source system',quoted.replace('Panel[[','Signal[['),1,'unknown source system')
run('source quote needs a closing pair',quoted.replace('On]]','On]'),1,'expected ]')
run('source quote needs a direct translation',quoted.split('translation Signal')[0]+
    'expr $x : Color = Panel[[On]];',1,'no matching translation from Panel')
run('source quote rejects a wrong target proof',quoted.replace('Panel[[On]]','Panel[[Off]]'),1,'final goal mismatch')
other='''
system Spare using Lights {}
translation Backup: Panel -> Spare { map color($s:State)->Color { Red } }
'''
both=quoted.replace('proof Check',other+'proof Check')
run('same language different proof target',both,0,'PASS Lamp.Check')
run('standalone target ambiguity',both+'expr $x : Color = Panel[[On]];',1,'Backup.color or Signal.color')
run('two translations to one system',both.replace('Panel -> Spare','Panel -> Lamp'),1,'Backup.color or Signal.color')
run('name the translation to resolve a tie',both.replace('Panel -> Spare','Panel -> Lamp')
    .replace('Panel[[On]]','Signal.color(On)'),0,'PASS Lamp.Check')
run('exact source even with shared language',quoted.replace('proof Check','system Clone using Switch {} proof Check')
    .replace('Panel[[On]]','Clone[[On]]'),1,'no matching translation from Clone')
run('nested system brackets',scopes.replace('BC(AB(X + X + X) + X + X)','Two[[One[[X + X + X]] + X + X]]'),
    0,'C.Pair(C.Pair(C.X, C.X), C.X)')
run('no implicit path search',scopes+'expr $y : C.F = One[[X]];',1,'no matching translation from One')

lesson18=source('textbook/lessons/18.delta')
run('valuation template',lesson18,0,'If(AtP(W), AtQ(W))')
run('valuation schema instantiated',lesson18,0,'PASS Study.Instance')
run('explicit template fold',lesson18.replace('CPL[[P → Q]]','Holds.sat(P → Q)'),0,'If(AtP(W), AtQ(W))')
run('formula remains a source expression',lesson18.replace('P → Q]]','P → V]]'),1,'foreign constructor')
run('target argument stays outside',lesson18.replace('Q]]($v)','Q]](P)'),1,'foreign constructor')
run('template requires actuals',lesson18.replace('Q]]($v)','Q]]'),1,'no matching translation')
run('template extra actual',lesson18.replace('Q]]($v)','Q]]($v,W)'),1,'no matching translation')
run('wrong target argument sort',lesson18.replace('Q]]($v)','Q]](AtP(W))'),1,'no matching translation')
run('template expression requires argument',lesson18.replace('$under(W)','$under'),1,'arity')
run('template expression checks argument',lesson18.replace('$under(W)','$under(AtP(V))'),1,'expression template argument')
run('no recursive expr template',lesson18.replace('CPL[[P → Q]]($v)','$under($v)'),1,'unknown metavariable')
run('slot cannot shadow a pattern',lesson18.replace('sat($v:Val)','sat($a:Val)').replace('AtP($v);','AtP($a);').replace('AtQ($v);','AtQ($a);'),1,'distinct fold variables')
run('bad parameter language',lesson18.replace('sat($v:Val)','sat($v:Fm)'),1,'invalid parameter')
run('no implicit proof from template',lesson18.replace('P → P]](V)','P → Q]](V)'),1,'final goal mismatch')
run('no upward escape',lesson18.replace('P → Q]]','P → ↑$v]]'),1,'expected identifier')
run('ordinary map cannot masquerade as template',quoted.replace('Panel[[On]]','Panel[[On]](Green)'),1,'no matching translation')
pair=lesson18.split('expr $under')[0].replace('sat($v:Val)','sat($v:Val,$w:Val)').replace('Q => AtQ($v)','Q => AtQ($w)')
run('two ordered target arguments',pair+'expr $x : Claim = CPL[[P → Q]](V,W); print $x;',0,'If(AtP(V), AtQ(W))')
duplicate=lesson18.replace('expr $under','''translation Other: CPL -> Study {
    fold alt($v:Val): Fm -> Claim { P => AtQ($v); Q => AtP($v); $a → $b => If($a,$b); }
}
expr $under''')
run('template ambiguity before expansion',duplicate,1,'Holds.sat or Other.alt')
run('avoid binder capture in target', '''
language Input { Letter ::= P; }
system Source using Input {}
language Target {
    Name ::= indexed(x);
    Claim ::= Name "=" Name as Eq non 50 | "∀" Name Claim as All binder;
}
system Host using Target {}
translation T: Source -> Host {
    fold bind($v:Name): Letter -> Claim { P => ∀x, $v = x; }
}
expr $c : Claim = Source[[P]](x);
print $c;
''',0,'All(@x0, Eq(@x, @x0))')
run('target grammar restored before template application', '''
language Src scoped { F ::= P | F "+" F as Add left 50; }
language Dst scoped { T ::= V | T "+" T as Sum right 50; }
system A using Src {}
system B using Dst {}
translation Read: A -> B {
    fold at($v:Dst.T): Src.F -> Dst.T {
        P => $v;
        $a + $b => $a + $b;
    }
}
expr $x : Dst.T = A[[P + P + P]](V + V + V);
print $x;
''',0,'Dst.Sum(Dst.Sum(Dst.Sum(Dst.V, Dst.Sum(Dst.V, Dst.V)), Dst.Sum(Dst.V, Dst.Sum(Dst.V, Dst.V))), Dst.Sum(Dst.V, Dst.Sum(Dst.V, Dst.V)))')
mode=[]
print(count,'tests passed')
