from pathlib import Path
import hashlib, sys, tempfile, subprocess
root=Path(__file__).resolve().parents[1]
exe=Path(sys.argv[1]).resolve()
def source(p):return (root/p).read_text()
count=0
def run(title,src,status=0,contains='',fuel=100000,timeout=5):
    global count
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'test.delta'
        p.write_text(src)
        r=subprocess.run([exe,*mode,'--fuel='+str(fuel),p],capture_output=True,text=True,timeout=timeout)
        if r.returncode!=status or contains not in r.stdout+r.stderr:
            raise RuntimeError(title+'\n'+r.stdout+r.stderr)
        count+=1
        print('ok',title)
def mutation(title,src,old,new,error):
    assert old in src
    run(title,src.replace(old,new,1),1,error)
mode=[]
for flag in ['--legacy','--v06']:
    mode=[flag]
    run('reject removed mode '+flag,'',1,'unknown option')
mode=[]
run('complete hover gallery',source('examples/hover.delta'),0,'PASS Receiver.Receive')
sliding=source('use-experience/sliding.delta')
run('sliding law by proof reflection',sliding,0,'PASS TwoSided.Sliding')
mutation('sliding needs product reversal',sliding,'$x * $y => $y * $x;','$x * $y => $x * $y;','translated conclusion mismatch Seed')
mutation('sliding needs right induction',sliding,'Induct => TwoSided.Iterate','Induct => TwoSided.Chain','translated premise mismatch Induct')
mutation('two forward proofs cannot give equality',sliding,'Equal LeftStar.Forward TwoSided.Backward','Equal LeftStar.Forward LeftStar.Forward','proof term mismatch')
guards=source('examples/guards.delta')
run('direct syntax condition and display aliases',guards,0,'PASS Guards.Distribute')
mutation('false direct condition',guards,'with $t := Zero','with $t := y','condition rejected Syntax.instance')
mutation('direct condition arity',guards,'Syntax.instance($p,$x,$t,$q)','Syntax.instance($p,$x,$t)','condition arity')
mutation('term result is not a condition',guards,'Syntax.instance($p,$x,$t,$q)','Syntax.subst($p,$x,$t)','boolean syntax operation')
mutation('malformed constructor display',guards,r'$\bot$',r'$\bot','unclosed math segment')
mutation('malformed condition display',guards,'$x$ 不在','$x 不在','unclosed math segment')
unfold="""language L { F ::= A | B | Imp(F,F); }
abbr Twin($p:F):F = Imp($p,$p);
system S using L { axiom X: Imp(A,A); rule Join($p:F){ premise $p; conclude Imp($p,$p); } }
system T extends S {}
translation Embed: S -> T { map keep($p:F)->F { $p } }
theorem One in T : Imp(S[[Twin(A)]],S[[Twin(A)]]) :=
"""
run('fold inline source by default',unfold,2,'Goal 1 |- Imp(S[[Twin(A)]], S[[Twin(A)]])')
run('unfold only first source',unfold+'unfold S at 1.',2,'Goal 1 |- Imp(Twin(A), S[[Twin(A)]])')
run('unfold source then abbreviation',unfold+'unfold S, Twin.',2,'Goal 1 |- Imp(Imp(A, A), Imp(A, A))')
run('unfold earlier line',unfold+'S[[Twin(A)]] by X\nunfold S in 1.',2,'1. Twin(A)')
run('unfold all without changing proof numbers',unfold+'S[[Twin(A)]] by X\nunfold S in *.\nImp(Twin(A),Twin(A)) by Join 1',0,'PASS T.One')
run('reject wrong proof after unfold',unfold+'unfold S. X',1,'proof term mismatch')
run('unfold projection keeps prior hint',unfold.replace('system S using','abbr Id($p:F):F = $p;\nsystem S using').replace('S[[Twin(A)]]','Id(S[[Twin(A)]])')+'unfold Id.',2,'Goal 1 |- Imp(S[[Twin(A)]], S[[Twin(A)]])')
run('unfold by quoted notation',unfold.replace('Imp($p,$p);','Imp($p,$p) as "~" prefix 40;',1)+'unfold S, "~".',2,'Goal 1 |- Imp(Imp(A, A), Imp(A, A))')
run('reject missing occurrence',unfold+'unfold S at 3.',1,'invalid unfold occurrence')
run('reject unknown unfold name',unfold+'unfold Missing.',1,'unknown unfold name')
notation=source('examples/proofs/notation.delta')
run('abbreviation operators and display',notation,0,'PASS Example.Expanded')
mutation('invalid unary infix',notation,'prefix 40','left 40','operator arity')
mutation('missing binder',notation,'¬(∀$x, ¬$p)','¬$p','missing parameter binder')
mutation('display outside notation',notation,'symbol x : Var;', 'symbol x : Var display "$x$";','expected ;')
mutation('unterminated display',notation,'display "$\\lor$"','display "$a"','unclosed math segment')
run('direct program guide',source('examples/translation/syntax-guide.delta'),0,'PASS Audit.Check')
lessons=[source(f'textbook/lessons/{i:02}.delta') for i in range(1,8)]
for i,(src,out) in enumerate(zip(lessons,[
    'PASS S.Result = Q','All(@x, In(@x, @y))\nAll(@x, In(@x, @y))',
    'PASS H.Instance = Imp(Imp(P, Q), Imp(P, Q))','PASS Pairs.Two',
    'PASS More.Second','PASS B.Broad','Is(@x, Zero)']),1):
    run(f'lesson {i}',src,0,out)
first,names,hilbert,even,inherit,extension,encode=lessons
run('scoped conditions',source('examples/conditions.delta'),0,'PASS T.Added')
mutation('forward proof reference',first,'from 1,2','from 1,3','earlier line')
mutation('axiom excludes premises',first,'Given: P;','Given: P; premise Q;','expected rule')
mutation('axiom excludes conditions',first,'Given: P;','Given: P where test();','expected ;')
run('no top-level programming','fn f() -> Bool { true }',1,'expected print')
run('no manual evidence',first+'print Step(S,Given,Args,From);',1,'expected expression')
run('derive optional',first.replace('derive Fm;',''),0,'PASS S.Result')
two='language L { F ::= A; T ::= B; } system S using L { derive F; '
run('derive restricts axioms',two+'axiom X: B; }',1,'outside derive')
run('derive restricts rules',two+'rule X() { conclude B; } }',1,'outside derive')
run('derive does not restrict premises',two+'rule X() { premise B; conclude A; } }')
mutation('proof name qualified',hilbert,'proof H.Id(Q)','proof Id(Q)','unknown qualified proof')
mutation('schema needs an argument',hilbert,'proof H.Id(Q)','proof H.Id','proof arity')
ancestry=inherit+'''
system Last extends More {}
system Leaf extends Last {}
ruleset Roots in Base = (proof Base.First);
tactic StartHere in Base { exact proof Base.First; }
'''
run('ancestor numbered proof',ancestry+'''
proof A in Last : P { 1. P by proof Base.First; }
''',0,'PASS Last.A')
run('ancestor prefix and search',ancestry+'''
proof A in Leaf : Q := Next proof Base.First;
proof B in Leaf : P := auto using (proof Base.First);
proof C in Leaf : P := auto using Roots;
proof D in Leaf : P := tactic StartHere;
''',0,'PASS Leaf.D')
for title,body in [
    ('unrelated proof','system Other using L {} proof Bad in Other : P { 1. P by proof Base.First; }'),
    ('no downward proof lookup','proof Bad in Base : Q := proof More.Second;'),
    ('no sibling proof','system Side extends Base {} proof Bad in Side : Q := proof More.Second;'),
    ('no sibling search','system Side extends Base {} proof Bad in Side : Q := auto using (proof More.Second);'),
]:
    run(title,ancestry+body,1,'this system or an ancestor')
run('condition denies odd words',even.replace('Dot(Dot(End))','Dot(End)'),1,'condition rejected')
mutation('no undeclared guard',even,'where even','where other','undeclared condition')
run('missing condition implementation',even.split('implement')[0]+'proof Two'+even.split('proof Two')[1],1,'missing condition implementation')
run('condition implemented once',even+'implement Pairs.even { true }',1,'implemented condition')
run('unbounded condition rejected',even.replace('even(tail($rest))','even($w)'),1,'non-structural recursion',fuel=300)
mutation('explicit expr sigil',names,'expr $x','expr x','expected $')
mutation('explicit parameter sigil',first,'$a:Fm','a:Fm','expected $')
mutation('unknown meta',names,'∀x, $p','∀x, $z','unknown metavariable')
mutation('bare name is never meta',names,'∀x, $p','∀x, p','unknown object')
mutation('wrong goal despite same spelling',names,'$x ∈ $x','x ∈ x','final goal mismatch')
mutation('repeated parameter mismatch',names,'$x ∈ $x','x ∈ $x','conclusion mismatch')
mutation('bare double brackets rejected',first,'Given: P','Given: [[P]]','expected identifier')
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
digits='''
language L {
 T ::= Z | S(T) | T "+" T as Add left 70;
 F ::= At(nat,T) | T "=" T as Equal non 20 | "~" F as Neg prefix 30;
}
abbr Same($x:T) = $x = $x;
system A using L {
 derive F;
 abbr nat = Z | S;
 axiom Base: At(20,2);
 axiom Reflexive($x:T): Same($x);
}
system B extends A {}
proof Test in B: At(20,S(S(Z))) := Base;
'''
run('system numeral preserves nat fields',digits,0,'At(20, S(S(Z)))')
run('numeral inherits and expands before unification',digits+'proof R in B: 2 = S(S(Z)) := Reflexive;',0,'PASS B.R')
run('numeral preview and precedence',digits+'proof R in A: ~(1 + 2 = 3) := ?;',2,'Goal 1 |- ~ ((1 + 2) = 3)')
run('numeral is not evaluation',digits+'proof R in A: 1 + 1 = 2 := Reflexive;',1,'proof term mismatch')
run('numeral stays local',digits+'system C using L { axiom Bad: At(20,2); }',1,'expected T, got nat')
run('numeral cannot be redeclared',digits+'system D extends B { abbr nat = Z | S; }',1,'duplicate abbr nat')
mutation('numeral needs a constant',digits,'Z | S;','S | S;','abbr nat requires')
mutation('numeral needs unary successor',digits,'Z | S;','Z | Add;','abbr nat requires')
mutation('numeral needs same result category',digits,'Z | S;','Z | Neg;','abbr nat requires')
run('large numeral respects height limit',digits+'proof R in A: 99999999999999999999 = 1 := ?;',2,'Incomplete')
run('numerals across translation endpoints',digits+'''
language Other { U ::= O | Next(U); }
system D using Other { abbr nat = O | Next; axiom Three: 3; }
translation Copy: A -> D {
 fold convert: T -> U { Z => 1; S($x) => Next($x); Add($x,$y) => 0; }
}
proof Cross in D: A[[2]] := Three;
''',0,'PASS D.Cross = Next(Next(Next(O)))')
numeric_pa=pa+arithmetic('fol-simp','norm-num')
run('PA decimal arithmetic and step references',numeric_pa+source('examples/proofs/pa-numerals.delta').split('norm-num.delta";')[-1],0,'PASS PA.TwoTimesTwo')
run('PA norm_num reduces both sides',numeric_pa+'proof Mixed in PA : 2 × (1 + 1) = 3 + 1 := tactic norm_num',0,'PASS PA.Mixed')
run('PA norm_num rejects false equality',numeric_pa+'proof FalseSum in PA : 1 + 1 = 3 := tactic norm_num',1,'no successful tactic branch')
run('PA inherited simp defaults',numeric_pa+'system More extends PA {} proof T in More : 1 + 1 = 2 := simp',0,'PASS More.T')
run('PA bare tactic',numeric_pa+'proof T in PA : 2 × 1 = 2 := norm_num',0,'PASS PA.T')
run('PA default simp rejects false target',numeric_pa+'proof T in PA : 1 + 1 = 3 := simp',1,'simplification failed')
run('PA duplicate default rules',numeric_pa+'simp in PA using Arithmetic;',1,'duplicate simp rules')
run('PA transport arity',pa+'simp in PA via Refl close Refl;',1,'simp transport needs two premises')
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
run('ancestor schema accepts descendant evidence',derived.split('proof Result')[0]+'''
system Middle extends S {}
system Leaf extends Middle { axiom OnlyHere: B → C; }
proof Example in Leaf : C {
    1. C by proof S.Twice from Start(),First(),OnlyHere();
}
proof Prefix in Leaf : C := proof S.Twice Start First OnlyHere;
''',0,'PASS Leaf.Prefix')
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
shared_proof="""language Copies { Fm ::= A; }
system S using Copies {
    axiom Start: A;
    rule Join($p:Fm) { premise $p; premise $p; conclude $p; }
}
proof Result in S : A {
    1. A by Start;
"""+''.join(f'    {i}. A by Join from {i-1},{i-1};\n' for i in range(2,12))+'}'
run('shared proof remains valid',shared_proof,contains='PASS S.Result')
run('shared final check charges repeated branches',shared_proof,2,'Incomplete',fuel=5000)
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
mutation('ambiguous implicit declaration',letters,'symbol P, Q','symbol Q','ambiguous identifier')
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
run('scoped name isolation and reuse',scopedNames,0,'@B.P')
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

# Compare exact exports against the checked baseline, including names, order and conditions.
def check_export(system, files, expected):
    global count
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'system.delta'
        f.write_text(theory(*files)+f'print system_code({system});')
        result=subprocess.check_output([exe,f],text=True,timeout=5)
    if hashlib.sha256(result.encode()).hexdigest()!=expected:
        raise RuntimeError('changed system export '+system)
    count+=1
    print('ok system export',system)

check_export('IPC',['ipc'],
             '0315fa30a83cc607c0171f1f50b8366ef1a1a9b441b64ad549318a6a9e6ee96e')
check_export('K',['k'],
             '78bca19225179e53496eb5e82b9b3f5721f81eb0b265e23759015f6810b7051a')
check_export('Post',['post'],
             'e0fcec109db1d1cc8f859dc9f73257810c0b7c11c111cc61b7045552f9075a54')
check_export('Group',['algebra', 'fol', 'group'],
             'd827e45d68b2af0ad5e669a7149b117047286f08dbdd5812b53a542f1c36e4f6')
check_export('ZFCI',['sets', 'fol', 'zf'],
             '91d7106200d201448d4e1d3c2ea477fe87af20dbebc59a69e368c70c59d77610')

run('large IPC index',theory('ipc')+'expr $a:Prop=P(123456789012345678901234567890); print $a;',0,'P(123456789012345678901234567890)')
run('current IPC',theory('ipc')+source('examples/proofs/ipc-identity.delta'),0,'PASS IPC.Result')
modal=theory('k')+source('examples/proofs/k-distribution.delta')
run('current K distribution',modal,0,'PASS K.BoxWeakening')
mutation('K requires a theorem',modal,'Necessitate from 1','Necessitate','wrong premise count')
group=theory('algebra','fol','checks/algebra-conditions','group')
run('current group and equality',group+source('examples/proofs/group-inverse.delta'),0,'PASS Algebra.Substitute')
run('group law is not logical',group+'symbol x : Name; proof Bad in Algebra : x · e = x { 1. x · e = x by RightUnit; }',1,'unknown rule')
run('algebra rejects capture inside inverse',group+'''
symbol x, y : Name;
proof Bad in FOL : (∀x y, x = y) → (∀y, Inv(y) = y) {
    1. (∀x y, x = y) → (∀y, Inv(y) = y) by Inst with $t := Inv(y);
}''',1,'condition rejected')
sets=theory('sets','fol','checks/sets-conditions','zf')
zfExample=sets+source('examples/proofs/zf-axioms.delta')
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
post=theory('post')+source('examples/proofs/post-grammars.delta')
run('current Post with two grammars',post,0,'PASS Post.Join')
mutation('current Post shares environment',post,'Bind(S(Z),$right,Empty)','Bind(S(Z),$left,Empty)','condition rejected')
mutation('current Post validates production',post,'with $p := Nil','with $p := $hole','condition rejected')
hoare=theory('hoare')+source('examples/proofs/hoare-programs.delta')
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
run('unique suffix inferred',indices+'expr $X:Name=x2; print $X;',0,'@x2')
run('invalid suffix rejected',indices+'expr $bad:Name=xy2;',1,'unknown object')
hello=source('use-experience/helloworld.delta')
run('implicit atom and capital parameters',hello,0,'PASS PC.SelfLaw = Imp(@A, @A)')
run('unparenthesized prefix',hello.replace('(MP PC1 PC2)','MP PC1 PC2'),0,'PASS PC.SelfLaw')
run('prefix reusable schema',hello+"""
proof schema Id($A:Fm) in PC: $A -> $A := MP PC1 MP PC1 PC2;
proof Compound in PC: (A -> B) -> (A -> B) := proof PC.Id;
""",0,'PASS PC.Compound')
mutation('ambiguous free formula',hello,'A -> A :=','(A -> B) -> (A -> B) :=','cannot infer')
run('explicit intermediate',hello+"""
proof Explicit in PC: (A -> B) -> (A -> B) :=
    MP (PC1 with $B := A) (MP PC1 PC2);
""",0,'PASS PC.Explicit')
mutation('prefix wrong result',hello,'A -> A :=','A -> B :=','proof term mismatch')
mutation('prefix incomplete',hello,'MP PC1 PC2','MP PC1','expected identifier')
mutation('prefix trailing term',hello,'PC2);','PC2) PC1;','expected ;')
run('prefix occurs check',"""language L { T ::= Z | S(T) | Pair(T,T); }
system Sys using L {
  axiom Same($x:T): Pair($x,$x);
  rule R($x:T) { premise Pair($x,S($x)); conclude Z; }
}
proof Fail in Sys: Z := R Same;""",1,'cyclic proof term')
run('prefix budget',hello,2,'Incomplete',fuel=1)
run('prefix concrete citation',hello+'proof Copy in PC: A -> A := proof PC.SelfLaw;',0,'PASS PC.Copy')
run('prefix invalid reference',first+'proof Bad in S: Q { 1. Q by (MP Link 1); }',1,'expected earlier line')
run('prefix rigid schema variable',first+'proof schema Bad($X:Fm) in S: $X := Given;',1,'proof term mismatch')
run('prefix schema guard replay',even+
    'proof schema Check($x:Word) in Pairs: $x := Accept; proof Bad in Pairs: Dot(End) := proof Pairs.Check;',1,'condition rejected')
run('prefix condition rejected',even+'proof Odd in Pairs : Dot(End) := Accept;',1,'condition rejected')
run('prefix earlier lines',first+'proof Again in S : Q { 1. P by Given; 2. Q by (MP Link 1); }',0,'PASS S.Again')
run('prefix wrong premise order',first+'proof Wrong in S : Q := MP Given Link;',1,'proof term mismatch')
run('prefix schema with premises',source('textbook/lessons/09.delta')+
    'proof More in S : C := proof S.Twice Start First Second;',0,'PASS S.More')
run('implicit atom reflected',hello+'print system_code(PC);',0,'Identifier(Fm, A)')
mutation('case sensitive metavariables',hello,'premise $A;', 'premise $a;', 'unknown metavariable')
mix='''language L {
    T ::= P | Q | "if" T "then" T "else" T as Choice;
    F ::= "[" T "]" T "[" T "]" as Triple;
}
expr $V:F = [P] if Q then P else Q [Q];
print $V;'''
greek='''language Letters { V ::= ident::Greek[nat]; F ::= Atom(V); }
system L using Letters { axiom First: Atom(alpha); axiom Next: Atom(Beta2); }
theorem Check in L : Atom(Beta2) := Next'''
run('Greek identifier names and subscripts',greek,0,'Atom(@Beta2)')
mutation('Greek spelling is exact',greek,'alpha','alphabet','unknown')
mutation('Greek suffix requires indexed family',greek,'[nat]','','unknown')
mutation('Greek name case is significant',greek,'Atom(Beta2) :=','Atom(beta2) :=','mismatch')
def rm_source(*names):
    return '\n'.join('\n'.join(line for line in source('reverse-mathematics/'+name+'.delta').splitlines()
                               if not line.startswith('import ')) for name in names)+'\n'
rm=rm_source('formulas','logic','comprehension')
run('RCA0 and the injection range principle',rm+rm_source('basic','range','transfer','graph','reverse','main'),
    0,'PASS ACA0.CheckInstance',fuel=5000000)
run('IR image needs a proof of the full axiom',
    rm+rm_source('basic','range','transfer','graph','reverse','main').replace(
        'RangePrinciple => ACA0.Forward','RangePrinciple => ACA0.Image'),
    1,'translated conclusion mismatch RangePrinciple',fuel=5000000)
def rm_check(title,stmt,error=''):
    run(title,rm+stmt,1 if error else 0,error or 'PASS',fuel=1000000)
rm_check('RCA0 sigma induction',
         'theorem ExInd in RCA0 : (exists y, y = 0) -> ((forall x, (exists y, y = x) -> (exists y, y = S(x))) -> (forall x, exists y, y = x)) := Induction')
rm_check('RCA0 excludes unbounded universal induction',
         'theorem Bad in RCA0 : (forall y, y = 0) -> ((forall x, (forall y, y = x) -> (forall y, y = S(x))) -> (forall x, forall y, y = x)) := Induction','sigma')
rm_check('no self-referential arithmetic comprehension',
         'theorem Bad in ACA0 : existsSet R, forall x, Iff(x in R,Not(x in R)) := Arithmetic','freshSet')
rm_check('no set quantifier in arithmetic comprehension',
         'theorem Bad in ACA0 : existsSet R, forall x, Iff(x in R,(forallSet F, x in F)) := Arithmetic','arithmetic')
rm_check('no self-bound number in Delta matrix',
         'theorem Bad in RCA0 : (forall x, Iff((forall y, y < y -> y = x),Not(Bot))) -> (existsSet R, forall x, Iff(x in R,(forall y, y < y -> y = x))) := Delta','sigma')
rm_check('Delta requires both definitions',
         'theorem Bad in RCA0 : (forall x, Iff(Bot,Not(forall y, y = x))) -> (existsSet R, forall x, Iff(x in R,Bot)) := Delta','sigma')
rm_check('set substitution cannot capture',
         'theorem Bad in Logic : (forallSet F R, x in F) -> (forallSet R, x in R) := SpecSet with $t := R','instanceSet')
rm_check('RCA0 cannot invoke arithmetic comprehension',
         'theorem Bad in RCA0 : RangeExists(F) := Arithmetic','unknown rule')
triangle=source('analysis/triangle.delta').replace('import "bounds.delta";',source('analysis/bounds.delta'))
run('paired delimiter triangle',triangle,0,'PASS OrderedSums.Example = Le(Abs(Add(@x, @y)), Add(Abs(@x), Abs(@y)))')
run('nested paired delimiters',triangle+'\nexpr $A:Term = ||x||; print $A;',0,'Abs(Abs(@x))')
mutation('unclosed paired delimiter',triangle,'|x + y| ≤','|x + y ≤','expected |')
run('nested mixfix',mix,0,'Triple(P, Choice(Q, P, Q), Q)')
scopedNames="""language L scoped { T ::= ident::BigLetter; }
system S using L { axiom Start: A; }
proof Check in S: A { 1. A by Start; }
language Wider extends L { U ::= More(T); }
expr $Y:Wider.U=More(A);
print system_code(S);"""
run('inferred in axiom and inherited',scopedNames,0,'Identifier(L.T, L.A)')
run('explicit choice among overlapping classes',
    'language L { V ::= ident::BigLetter; W ::= ident::BigWord; } symbol A:W; expr $X:W=A; print $X;',0,'@A')
run('mixfix delimiters', 'language L { T ::= P | "⟨" T "," T "⟩" as Pair; } expr $X:T=⟨P,⟨P,P⟩⟩; print $X;',0,'Pair(P, Pair(P, P))')
mutation('missing separator',mix,'then P','P','expected then')
mutation('missing final bracket',mix,'[Q];','[Q;','expected ]')
mutation('wrong mixfix category',mix,'[P] if','[[P] Q [P]] if','expected')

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
run('PA fold agrees with direct arithmetic expansion',project+"""
expr $nested : Prop = ($identity → F) → ($second → $first);
expr $new : Term = translate Code.formula($nested);
expr $old : Term = BASELINE;
proof Compare in PA : $old = $new { 1. $old = $new by Refl; }
""".replace("BASELINE",source("tests/fixtures/pa-term.txt").strip()),0,'PASS PA.Compare',fuel=1000000)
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
    code=source('theories/'+theory+'.delta')+'\n'+numbering+source('examples/reflection/mp-in-'+name+'.delta')
    run('reflect '+name+' rule order',code,0,'At('+tag+', '+'After('*(rank-1)+'First'+')'*rank)
tiny='language L { T ::= A; } system IPC using L { axiom MP: A; axiom Other: A; }'
driver=source('examples/reflection/mp-in-ipc.delta')
run('MP first',tiny+numbering+driver,0,'At(Intuitionist, First)')
run('MP moved',tiny.replace('MP: A; axiom Other','Other: A; axiom MP')+numbering+driver,0,'At(Intuitionist, After(First))')
run('missing MP',tiny.replace('MP','Missing')+numbering+driver,1,'no matching case')
run('wrong quotation kind',tiny+numbering+driver.replace('system_code(IPC)','reify(Number.mp)'),1,'expects system_code')
run('no stored metadata',tiny+'snapshot $s = system_code(IPC);',1,'expected print')
run('no historical verifier',tiny+'verify $s;',1,'expected =')
run('reject removed judgments','language L { T ::= A; } system S using L { judgment J(T); }',1,'expected rule')
opened='language L { T ::= ident::SmallLetter; } system S using L {} symbol x:T;'
views='translation View: Delta.Syntax -> S { map grammar($s:Code)->Ast { declarationsOf($s) } }'
run('fresh declarations visible',opened+views+'print View.grammar(system_code(S));',0,'Identifier(T, x)')
run('declarations before symbol',opened.split('symbol x')[0]+views+'print View.grammar(system_code(S));',0,'IdentifierClass(T, SmallLetter), End')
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
# Check the full call graph before any program invocation.
structural="""language Lists { L ::= Nil | Cons(L); }
system S using Lists {}
translation Strip: S -> S {
    map peel($x:L)->L {
        private again($y:L)->L { Strip.peel($y) }
        match $x { Nil => Nil, Cons($tail) => again($tail) }
    }
}
"""
run('mutual recursion descends through helper',structural+"""
expr $two:L = Cons(Cons(Nil));
print Strip.peel($two);
""",contains='Nil')
mutation('unused mutual loop rejected',structural,'again($tail)','again($x)','non-structural recursion')
mutation('rebuilding parent rejected',structural,'again($tail)','again(Cons($tail))','non-structural recursion')
mutation('match subject cannot call itself',structural,'match $x','match Strip.peel($x)','non-structural recursion')
mutation('unguarded digit drop rejected',recursive,'0 => true,','0 => even(dropDigit($i)),','non-structural recursion')
run('cross translation loop rejected',"""
language L { F ::= X; }
system S using L {}
translation First: S -> S { map f($x:F)->F { Second.g($x) } }
translation Second: S -> S { map g($y:F)->F { First.f($y) } }
""",1,'non-structural recursion')
run('alternating resets cannot fake descent',"""
language L { F ::= X | N(F); }
system S using L {}
translation Bad: S -> S {
    map f($x:F,$y:F)->F {
        match Pair($x,$y) {
            Pair(N($a),X) => Bad.f($a,N(X)),
            Pair(X,N($b)) => Bad.f(N(X),$b)
        }
    }
}
""",1,'non-structural recursion')
run('divergent branch rejected',recursive.replace('dropDigit($i)','$i'),1,'non-structural recursion',fuel=200)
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
directOnly=compose.split('translate Count {')[0]+'translate Direct { proof Alone = send(Start.Input); }'
mutation('cannot discard invalid intermediate evidence',directOnly.replace('system Middle using Numbers { derive Number;', 'system Middle using Numbers { derive Number; axiom Bad: Two;').replace('Unit => End.Output;', 'Unit => End.Output; Bad => End.Output;'),'Single in Middle : One := Unit', 'Single in Middle : Two := Bad', 'translated conclusion mismatch First')
roundtrip=glivenko+source('theories/glivenko/roundtrip.delta')
run('Glivenko then inclusion requires classical recovery',roundtrip,0,'PASS CPL.RecoverElimination',fuel=2000000)
run('round trip is not identity',roundtrip.replace('1. $returned by proof CPL.Returned','1. DNE($p) by proof CPL.Returned'),1,'line goal mismatch',fuel=2000000)
switch=source('textbook/lessons/12.delta')
run('lesson twelve double flip',switch,0,'twice  On ↦ On')
run('lesson twelve other state',switch.replace('State = On','State = Off'),0,'twice  Off ↦ Off')
run('lesson twelve identity',switch,0,'keep  On ↦ On')
lesson13=source('textbook/lessons/13.delta')
run('count inherited rules',lesson13,0,'1\n2\n')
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
mutation('reject program as object',lesson14,'internalize $saved = Bits(Flip.twice);','expr $saved:Word = program(Flip.twice);','unknown object')
run('capture composed paths',parity+'print program(Direct.color);',0,'Translation(Paint, Endpoints(Middle, End))')
run('capture nested private dependency',parity+'print program(Direct.color);',0,'Function(#map.Paint.color.even,')
run('reject unsupported proof map',compose+'print program(Direct.send);',1,'does not support proof maps')
run('reject implicit reflection',tiny+numbering+'print program(Number.mp);',1,'unsupported ProgramV1 operation')
run('reject unresolved calls',lesson14.replace('compose twice = Flip.once then Flip.once;', 'map twice($x:State)->State { Flip.unknown($x) }'),1,'unsupported ProgramV1 operation')
run('no need to run the program',lesson14.replace('compose twice = Flip.once then Flip.once;', 'map twice($x:State)->State { match $x { Off => On } }'),0,'VERIFIED')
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
run('program includes runtime abbreviations',small+'print program(T.f);',0,'Abbreviation(Mark,')
run('program includes condition body',small+'print program(T.f);',0,'Function(#S.ok,')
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
    'map twice($x:State)->State { Flip.twice($x) }'),1,'non-structural recursion')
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
    'non-structural recursion')
mode=[]
# Delta.Syntax: selecting a dependency keeps the outer program intact.
lesson16=source('textbook/lessons/16.delta')
run('choose a program entry',lesson16,0,'VERIFIED $copy')
run('read ordered branches',lesson16,0,'Cases(Case(On, Off), Case(Off, On))')
run('qualified syntax names only',lesson16.replace(', Flip.once)',', once)'),1,'expected qualified entry')
run('no lookup outside the dependency closure',lesson16.replace('program(Flip.twice)','program(Flip.once)').replace(
    ', Flip.once)',', Flip.twice)'),1,'entry not in program')
run('entry rejects system',lesson16.replace('entry(program(Flip.twice)','entry(system_code(S)'),1,'entry expects program')
run('encoding outside syntax translation',lesson16.replace('Delta.Syntax','S'),1,'encoding requires Delta.Syntax')
run('no duplicate encoding',lesson16.replace('encoding save','encoding name'),1,'duplicate encoding')
run('entry is not the standalone program',lesson16+'verify $copy = Read.save(Flip.once);',1,'structural label')
run('reject system in program view',lesson16+'print Read.name(system_code(S));',1,'expects program')
run('check selected entry against current dependencies',lesson16.replace('State ::= On | Off;',
    'State ::= On | Off; Name ::= ident::SmallLetter;').replace('verify $copy', 'symbol x:Name; verify $copy'),1,'structural')
run('removed definition accessor',lesson16.replace('branchesOf','definitionOf'),1,'unknown function')
for view,out in [('resultOf','State'),('parametersOf','Params($value(State))'),
                 ('subjectOf','$value'),('packageOf','Code(ProgramV1(Flip.twice')]:
    run('program view '+view,lesson16.replace('branchesOf',view),0,out)

mode=['--brief']
library=fold_logic+arithmetic('study','fold-proofs')
study=arithmetic('derived-totality')
new=cpl_pa+library+study
total_test('derive five witnesses from one package',new)
total_test('derive changed letter witness',new.replace('Next($j) => S(S($j))','Next($j) => $j'))
total_test('reject a forged derived witness',new.replace('$atom,$image) from','$atom,$zero) from'),'condition rejected #Folds.equation')
total_test('reject a recursive call on the parent in witness construction',loop+library+study,'non-structural recursion')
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
numbers=root/'theories/classical/pa/numbers.delta'
result=subprocess.run([exe,'--brief',numbers],capture_output=True,text=True,timeout=30)
for name in ('NoFixedPoint','AddOne','MulOne','Double','ZeroTimes','AddAssoc','AddCancel','MulDistrib'):
    if result.returncode or 'PASS PA.'+name not in result.stdout.splitlines():
        raise RuntimeError(result.stdout+result.stderr)
    print('ok PA number theory',name)
    count+=1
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
    fold color:''').replace('Signal.color(On)','Signal.loop(On)'),1,'non-structural recursion',fuel=150)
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
import search
count+=search.suite(exe,root)
import automation
count+=automation.suite(exe,root)
import modules
count+=modules.suite(exe,root)
mode=['--brief']
def godel(entry):
    parts=[]
    for line in source('theories/godel/'+entry+'.delta').splitlines():
        if line.startswith('import '):
            path=line.split('"')[1]
            parts.append(godel(path[:-6]) if '/' not in path else source('theories/godel/'+path))
        else:
            parts.append(line)
    return '\n'.join(parts)
q=godel('q')
run('Q without induction',q,0,'PASS Q.HasPredecessor',5000000)
run('Q cannot invoke PA induction',q.replace('by Predecessor;', 'by Induction;'),1,'Induction',5000000)
diagonal=godel('diagonal')
run('ZFC diagonal argument',diagonal,0,'PASS ZFC.Diagonal\n',500000000,240)
run('separation needs the domain restriction',
    diagonal.replace('j ∈ o ∧ Edge(n,j,j)','Edge(n,j,j)'),1,'Separation',5000000,30)
rosser=godel('rosser')
run('ZFC Rosser proof comparison',rosser,0,'PASS ZFC.Rosser',50000000,60)
run('Rosser cannot reuse the positive case for both directions',
    rosser.replace('$second → ($no → $yes)', '$first → ($no → $yes)'),1,'Opposite',50000000,60)
run('Q cannot exclude an equal bound',q.replace('Not(x + S(S(S(y))) = $two)','Not(x + S(S(y)) = $two)'),1,'Above',5000000)
least=godel('least')
run('ZFC minimal successful bound',least,0,'PASS ZFC.LeastSuccess',5000000,30)
run('ZFC separation excludes a fresh set as parameter',least.replace('x ∈ s','x ∈ b'),1,'condition rejected #FOL.fresh',5000000,30)
transfer=godel('pa')
run('Rosser branches replay in PA',transfer,0,'PASS PA.NegativeImage from Q.NegativeAtZero',5000000,30)
run('strict bound cannot include the endpoint',transfer.replace('∀x, (∀z, Not(z + S(Zero) = x)) ⇒ x = Zero','∀x, (∀z, Not(z + S(S(Zero)) = x)) ⇒ x = Zero'),1,'StrictNext',5000000)
run('incorrect diagonal value fails substitution',transfer.replace('$r := Zero, $p := x = Zero','$r := S(Zero), $p := x = Zero'),1,'condition rejected #FOL.instance',5000000)
run('predecessor must be derived in PA',transfer.replace('Predecessor => PA.Predecessor;', ''),1,'missing proof case Predecessor',5000000)
def check_cantor():
    sample = 'theories/samples/cantor/main.delta'
    checked = subprocess.run([exe, '--brief', '--fuel=2000000000', root/sample],
                             capture_output=True, text=True, timeout=180)
    if checked.returncode or 'PASS ZFC.Rows\nPASS ZFC.Reindexed' not in checked.stdout:
        raise RuntimeError(checked.stdout + checked.stderr)
    print('ok Cantor rows and relational reindexing in ZFC')
    scheme = source('theories/samples/automata/scheme.delta').split('\n', 1)[1]
    body = source(sample).split('\n', 1)[1]
    bad = body.replace('¬Edge(r,i,i)', '¬Edge(r,i,x)')
    assert bad != body
    run('Cantor rejects reading a fixed column instead of the diagonal',
        godel('logic') + '\n' + scheme + '\n' + bad, 1,
        'condition rejected #FOL.instance', 2000000000, 180)

check_cantor()
count += 1

def check_reduct():
    sample = root / 'theories/samples/reduct'
    checked = subprocess.run([exe, '--brief', '--fuel=3000000000', sample/'main.delta'],
                             capture_output=True, text=True, timeout=240)
    for mark in ('PASS Tree.Image from Q0.Laws', 'PASS ZFC.Preserved from Tree.Image',
                 'PASS ZFC.NoFiniteQ', 'PASS ZFC.NoFiniteTree'):
        if checked.returncode or mark not in checked.stdout:
            raise RuntimeError(checked.stdout + checked.stderr)
    print('ok reduct transfers the obstruction to finite models in ZFC')
    signatures = (sample/'signatures.delta').read_text()
    models = (sample/'models.delta').read_text().splitlines()
    theory = '\n'.join([signatures, godel('logic')] +
                       [line for line in models if not line.startswith('import ')])
    mutation('replay requires the correct translated axiom', signatures,
             'Fresh => Tree.Omit;', 'Fresh => Tree.Cancel;', 'mismatch')
    mutation('semantic check rejects the wrong branch', theory,
             'RightMissesRoot => ¬Hit(m,f,z);', 'RightMissesRoot => ¬Hit(m,g,z);', 'mismatch')

check_reduct()
count += 1

def check_q0():
    folder = root / 'theories/samples/q0'
    result = subprocess.run([exe, '--brief', '--fuel=3000000000', folder/'main.delta'],
                            capture_output=True, text=True, timeout=180)
    if result.returncode or 'PASS ZFC.NoFiniteQ' not in result.stdout:
        raise RuntimeError(result.stdout + result.stderr)
    print('ok Q0 first-order axioms imply Dedekind infinitude in ZFC')

    def body(name):
        return '\n'.join(line for line in (folder/name).read_text().splitlines()
                         if not line.startswith('import '))
    source = body('theory.delta')
    semantic = '\n'.join([source, godel('logic'), body('semantics.delta')])
    checks = semantic + '\n' + body('checks.delta')
    run('Q0 nested successor, shadowing and instantiation', checks, 0, 'PASS ZFC.Nested', 5000000)
    run('Q0 simultaneous output substitution avoids capture', checks, 0, 'PASS ZFC.Avoid', 5000000)
    run('map substitutes only free occurrences and swaps simultaneously', semantic + '''
translation Scope: Q0 -> ZFC {
    map swap($p:Succ.Fm)(m,f)->Fm { And(Eq(m,f),Forall(m,Eq(m,f))) }
}
abbr Scoped($a:Name,$b:Name):Fm = $a = $b ∧ (∀m, m = $b);
proof SwapNames in ZFC : Scope.swap($omit)(f,m) → Scoped(f,m) := proof ZFC.Id;
''', 0, 'PASS ZFC.SwapNames', 5000000)
    mutation('Q0 model components are ordered', checks,
             ']](a,b,r)', ']](a,r,b)', 'mismatch')
    mutation('Q0 model requires three names', checks,
             ']](a,b,r)', ']](a,b)', 'no matching translation')
    mutation('Q0 model rejects a formula as domain', checks,
             ']](a,b,r)', ']](a = a,b,r)', 'no matching translation')
    mutation('Q0 model rejects duplicate parameters', semantic,
             '(m,f,z)->Fm', '(m,m,z)->Fm', 'duplicate output parameter')
    mutation('Q0 output name must belong to ZFC', semantic,
             '(m,f,z)->Fm', '(m,f,Succ.x)->Fm', 'expected target identifier')
    mutation('Q0 nested term cannot change its input', checks,
             'Next(Next(Next(v)))', 'Next(Next(Next(x)))', 'mismatch')
    run('Q0 rejects capture in universal instantiation', source + '''
proof Capture in Q0 :
    (∀x y, x = y) → (∀y, y = y) {
    1. (∀x y, x = y) → (∀y, y = y) by Inst with $t := y;
}
''', 1, 'condition rejected #SuccFOL.instance')
    mutation('Q0 altered axiom no longer gives injectivity', semantic + '\n' + body('main.delta'),
             'Next(x) = Next(y) → x = y', 'Next(x) = Next(y) → x = x', 'mismatch')

    weak = '\n'.join(body('weakset/' + name + '.delta')
                     for name in ('theory', 'existence', 'main'))
    run('WeakSet checks both images and nested singletons', semantic + '\n' + weak + '''
proof Nest in WeakSet : Q0[[Next(Next(x)) = y]] →
    (∃i, UnitAt(i,x) ∧ UnitAt(y,i)) := proof FOL.Id;
''', 0, 'PASS WeakSet.Nest', 300000000, 60)
    for label, old, new, error in [
        ('requires pairing', '    axiom Pair:', '    //', 'Pair'),
        ('requires extensionality', '    axiom Ext:', '    //', 'Ext'),
        ('detects a constant successor', 'UnitAt($out,nameOf($a))', 'UnitAt($out,x)', 'mismatch'),
        ('detects changed zero', 'Succ.Zero => EmptyAt($out)', 'Succ.Zero => UnitAt($out,x)', 'mismatch'),
    ]:
        assert weak.count(old) == 1
        run('WeakSet ' + label, semantic + '\n' + weak.replace(old, new), 1, error, 300000000, 60)

def check_singletons():
    entry = root / 'theories/samples/q0/trials/sets.delta'
    result = subprocess.run([exe, '--brief', '--fuel=3000000000', entry],
                            capture_output=True, text=True, timeout=300)
    for marker in ('PASS WeakSet.ZeroUnique', 'PASS WeakSet.UnitUnique',
                   'PASS WeakSet.Cancellation', 'PASS WeakSet.Omission',
                   'PASS ZFC.CancelGraph from FOL.CancelAt', 'PASS ZFC.ApartGraph from FOL.Apart',
                   'PASS ZFC.SingletonInfinity'):
        if result.returncode or marker not in result.stdout:
            raise RuntimeError(result.stdout + result.stderr)
    print('ok WeakSet logical derivations replay in ZFC and feed the Q0 theorem')

check_singletons()
count += 1

check_q0()
count += 1

# Canonical quotation and the pure name operations.
syntax_sample=source('examples/syntax.delta')
run('syntax example',syntax_sample,contains='true\ntrue\ntrue\nfalse\ntrue\ntrue\nAll(@y, Equal(@z, @y))\ntrue')
syntax_base=syntax_sample.split('print Syntax.occurs')[0]
run('syntax self quotation','print Syntax.system(Delta.Syntax);',contains='Delta.Tree.Theory')
run('syntax quotation agrees with inline',syntax_sample+"""
expr $same:Delta.Tree.Node = translate Syntax.quote(S,$p);
print Syntax.alpha($same,$formula);
print Syntax.proof(S.Example);
""",contains='true\nDelta.Tree.Evidence')
run('syntax captures system changes',"""
language Open { N ::= identifier; }
system S using Open {}
expr $before:Delta.Tree.Node = translate Syntax.system(S);
symbol extra:N;
print Syntax.alpha($before,Syntax.system(S));
""",contains='false')
run('syntax rejects counterfeit source',syntax_base+'expr $bad:Delta.Tree.Node = Missing[[x = x]];',1,'unknown source system')
run('syntax discriminates binders',syntax_sample+'print Inspect.binds(Syntax.quote(S,$x));',contains='All(@y, Equal(@z, @y))\ntrue\nfalse')
run('syntax nested shadowing',syntax_base+"""
expr $a:Fm = ∀y y, x = y;
expr $b:Fm = ∀x, x = y;
expr $c:Fm = ∀z y, x = z;
print Syntax.free($x,$a);
print Syntax.free($y,$a);
print Syntax.occurs($x,$b);
print Syntax.freeFor($y,$x,$b);
print Syntax.instance($b,$x,$y,$b);
print Syntax.instance($p,$x,$y,$p);
print Syntax.alpha($a,$c);
""",contains='true\nfalse\ntrue\ntrue\ntrue\nfalse\nfalse')
run('syntax simultaneous substitution',syntax_base+"""
expr $t:Term = Next(x);
expr $a:Fm = x = x;
print Syntax.subst($a,$x,$t);
""",contains='Equal(Next(@x), Next(@x))')
run('syntax refuses capture',syntax_base+'print Syntax.subst($p,$x,$y);',1,'illegal Syntax.subst')
run('syntax refuses nonname',syntax_base+'print Syntax.free($p,$x);',1,'expects a name')
run('syntax mixed languages',syntax_base+"""
language Other { N ::= w; }
expr $w:N=w;
print Syntax.free($w,$p);
""",1,'mixes languages')
run('syntax wrong quotation source',syntax_base+"""
language Other { N ::= w; }
system T using Other {}
print Syntax.quote(T,$p);
""",1,'foreign constructor')
run('syntax position sort',syntax_base+"""
expr $t:Term = Next(z);
print Syntax.freeFor($t,$x,$p);
""",contains='true')
run('syntax incompatible position',syntax_base.replace('Equal non 60','Equal non 60 | Atom(Name)')+"""
expr $t:Term = Next(z);
expr $a:Fm = Atom(x);
print Syntax.freeFor($t,$x,$a);
""",contains='false')
run('syntax in translation',syntax_base+"""
translation Replace: S -> S {
    map apply($f:Fm,$n:Name,$t:Term)->Fm { Syntax.subst($f,$n,$t) }
}
print Replace.apply($p,$x,$z);
print Syntax.code(program(Replace.apply));
""",contains='All(@y, Equal(@z, @y))\nDelta.Tree.CodeTree')
ordered=source('theories/samples/q0/theory.delta')+source('theories/samples/q0/trials/ordered.delta').split(';',1)[1]
field_inst=ordered+"""
proof AtOne in OrderedField : (∀x, x + One < x × One) → One + One < One × One := Inst with $t := One;
"""
run('ordered syntax instance',field_inst,contains='PASS OrderedField.AtOne')
mutation('ordered syntax wrong instance',field_inst,'One + One <','One + Zero <','condition rejected')
run('ordered syntax capture rejected',ordered+"""
proof Bad in OrderedField : (∀x y, x < y) → (∀y, y < y) := Inst with $t := y;
""",1,'condition rejected')
field_dist=ordered+"""
proof Move in OrderedField : (∀x, y < One → x = x) → (y < One → (∀x, x = x)) := Dist;
"""
run('ordered syntax fresh',field_dist,contains='PASS OrderedField.Move')
run('ordered syntax not fresh',field_dist.replace('y < One','x < One'),1,'condition rejected')

transfer_case="""language Input { A ::= P | Q; }
system Start using Input { derive A; axiom First:P; }
language MidSyntax { B ::= U | V; }
system Middle using MidSyntax { derive B; axiom First:U; }
language Logic { F ::= X | Y | R(F,F); }
system Meta using Logic {derive F; axiom Id($a:F):R($a,$a); axiom Only:R(X,X); }
translation Initial:Start->Meta {fold read: A -> F { P=>X; Q=>X; }}
expr $a:F=Start[[P]];
proof Base in Meta : R($a,$a) := Id;
translation Send:Start->Middle {fold send: A->B {P=>V; Q=>U;}}
translation Read:Middle->Meta {fold read: B->F {U=>X; V=>Y;}}
proof New in Meta := transfer Meta.Base via Send;
proof Expected in Meta : R(Y,Y) := proof Meta.New;
"""
run('transfer composes through middle',transfer_case,contains='PASS Meta.Expected')
run('transfer cannot reuse old axiom',transfer_case.replace(':= Id;',':= Only;'),2,'proof term mismatch at Only')
run('transfer preserves literal',transfer_case.replace('R($a,$a) := Id','R($a,X) := Id'),2,'proof term mismatch at Id')
mutation('transfer rejects wrong source',transfer_case,'via Send','via Read','does not match')
mutation('transfer fixed meta system',transfer_case,'in Meta := transfer','in Middle := transfer','changes the meta')
goals=source("examples/proofs/goals.delta")
steps=source("examples/proofs/steps.delta")
live=steps[:steps.index("proof SelfLaw")]+steps[steps.index("proof SelfLaw"):].replace(";","")
run("line breaks close proof steps",live,contains="PASS PC.Again")
run("multiline proof step",live.replace("by MP 1 PC2","\n        by MP 1\n            PC2"),contains="PASS PC.Again")
run("unfinished line sequence",live.split("    (A -> (A -> A))")[0],2,"Goal 1 |- A -> A")
run("same line needs delimiter",live.replace("by PC1\n    A","by PC1 A"),1,"expected ;")
run("line steps reject forward references",live.replace("MP 1 PC2","MP 3 PC2"),1,"expected earlier line")
run("system still requires delimiter",live.replace("derive Fm;","derive Fm"),1,"expected ;")
for keyword in ('theorem','lemma','proposition'):
    named=steps.replace('proof ',keyword+' ')
    run(keyword+' declaration and citation',named,0,'PASS PC.Again')
    run(keyword+' rejects wrong evidence',named.replace('MP 2 3;', 'MP 1 3;'),1)
run('scheme alias',pa.replace('lemma schema Induct','theorem scheme Induct'),0)
run('qualified theorem without keyword',steps.replace('proof PC.SelfLaw','PC.SelfLaw'),0,'PASS PC.Again')
run('qualified name still requires a theorem',steps.replace('proof PC.SelfLaw','PC.Missing'),1,'unknown qualified proof')
run('implicit proof lines and nested prefix term',steps,contains='PASS PC.Again')
run('implicit proof lines reject forward references',steps.replace('MP 1 PC2','MP 3 PC2'),1,'expected earlier line')
run('display substeps are not references',steps.replace('MP 2 3;', 'MP 2 4;'),1,'expected earlier line')
run('hierarchical labels are display only',steps.replace('MP 2 3;', 'MP 2 3.1;'),1,'expected ;')
run('implicit lines accept from',steps.replace('MP 2 3;', 'MP from 2,3;'),contains='PASS PC.Again')
run('implicit proof lines expose checked premises',steps.replace('MP 2 3;', 'MP 2 ?;'),2,'Goal 1 |-')
run('implicit proof verifies last conclusion',steps.replace('    A -> A by MP 2 3;', ''),1,'final goal mismatch')
run('optional numbers in braces',goals.replace('1. P → Q by Link;', 'P → Q by Link;'),contains='PASS Logic.Steps')
run('complete repaired transfer',goals,contains='PASS Target.Check')
run('two coupled goals',goals.replace("MP Link Given;","MP ? ?;"),2,
    "Goal 1 |- ?0 → Q\nGoal 2 |- ?0")
run('later premise constrains earlier goal',goals.replace("MP Link Given;","MP ? Given;"),2,
    "Goal 1 |- P → Q")
run('numbered proof exposes checked premises',goals.replace("(MP 1 2)","(MP 1 ?)"),2,
    "1. P → Q\n2. P\nGoal 1 |- P")
run('unfinished numbered proof',goals.split('    3. Q')[0],2,'Goal 1 |- Q')
run('unfinished proof rejects invalid prefix',goals.replace("P by Given;","P by Link;").replace("(MP 1 2)","?"),
    1,"conclusion mismatch")
run('no self reference in open theorem',goals.replace("MP Link Given;","proof Logic.Direct;"),
    1,"unknown qualified proof")
without=goals.replace(" solving {\n    1. NewFact;\n}","")
run('transfer requests just the unmatched child',without,2,'transfer step 1 (proof term mismatch at OldFact) |- New')
run('transfer two outstanding children',without.replace('Letter]],Old','Letter]],Source[[Letter]]'),2,
    "transfer step 2 (proof term mismatch at OldFact) |- New")
run('transfer partial repair',goals.replace('Letter]],Old','Letter]],Source[[Letter]]'),2,'transfer step 2')
run('transfer repairs both children',goals.replace('Letter]],Old','Letter]],Source[[Letter]]')
    .replace('1. NewFact;', '1. NewFact; 2. NewFact;').replace('Both(New,Old)','Both(New,New)'),contains='PASS Target.Check')
mutation('invalid repair',goals,'1. NewFact;', '1. OldFact;', 'proof term mismatch')
mutation('invalid transfer step',goals,'1. NewFact;', '4. NewFact;', 'invalid transfer step')
mutation('duplicate transfer step',goals,'1. NewFact;', '1. NewFact; 1. NewFact;', 'invalid transfer step')
mutation('unused repair',goals,'1. NewFact;', '1. NewFact; 3. Join NewFact OldFact;', 'unused transfer repair')
guarded=without.replace("axiom OldFact: Old;", """axiom OldFact: Old;
    condition old($a:Fact) { eq($a,Old) }
    rule Guard($a:Fact) { where old($a); conclude $a; }""").replace("Join OldFact OldFact","Join Guard OldFact")
run('guard failure creates a transfer obligation',guarded,2,'transfer step 1 (Guard, condition rejected')
run('repair failed guard',guarded.replace("via After;","via After solving { 1. NewFact; };"),contains='PASS Target.Check')
run('bad replacement guard is checked',guarded.replace("via After;","via After solving { 1. Guard; };"),1,'condition rejected')
trials=root/'theories/samples/q0/trials'
r=subprocess.run([exe,'--brief','--fuel=3000000000',trials/'short.delta'],capture_output=True,text=True,timeout=60)
if r.returncode or any('PASS ZFC.'+name not in r.stdout for name in ['ViaField','CheckFirst','CheckSecond']):
    raise RuntimeError(r.stdout+r.stderr)
count+=1
print('ok Q0 transfer through ordered field, WeakSet and ZFC')

import automata
count+=automata.suite(exe,root)
print(count,'tests passed')
