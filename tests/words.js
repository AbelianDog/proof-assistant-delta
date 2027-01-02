const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const index = require('../editors/vscode/web/words')
const example = fs.readFileSync(path.join(__dirname,'../examples/proofs/goals.delta'),'utf8')
const inspect = index(example)
const mp = inspect(example.indexOf('MP Link')+1)
assert.equal(example.slice(mp.start,mp.end),'MP')
const katex = require('../editors/vscode/web/katex.min')
const math = word=>katex.renderToString(word.rule.tex,{output:'mathml',strict:'error',trust:false})
assert.match(math(mp),/<mfrac>/)
assert.match(mp.rule.plain,/a → b    a\n─+\n +b/)
assert.match(math(mp),/<mi>a<\/mi>/)
assert.doesNotMatch(mp.rule.tex,/\$|\\text/)
const arrow=index('axiom Id($A:Fm): $A -> $A;')(6)
assert.equal(arrow.rule.tex,'A \\texttt{->} A')
assert.match(arrow.snippet,/\$A/)
const link=inspect(example.indexOf('Link Given'))
assert.equal(link.rule.tex,'P → Q')
assert.doesNotMatch(math(link),/<mfrac>/)
const guarded='rule R { premise $x; where fresh($x,$p); where second($x); conclude $p; }'
const r=index(guarded)(5)
assert.equal(r.rule.conclusion,'p')
assert.equal(r.rule.premises,'x')
assert.equal(r.rule.conditions,'fresh(x,p), second(x)')
assert.match(r.rule.plain,/─+  fresh\(x,p\), second\(x\)/)
assert.match(math(r),/<\/mfrac>.*fresh/)
assert.equal(index('rule R { premise P; }')(5).rule,undefined)
const literal=index('axiom X: \\href;')(6)
assert.match(literal.rule.tex,/textbackslash/)
assert.doesNotMatch(math(literal),/<a /)
assert.match(mp.detail,/规则 · Logic/)
assert.match(mp.detail,/premise \$a → \$b;/)
assert.match(inspect(example.indexOf('Link Given')).detail,/axiom Link:/)
assert.match(inspect(example.indexOf('conclude')).detail,/结论/)
assert.match(inspect(example.indexOf('$b;')).detail,/\$b:Fm/)
assert.match(inspect(example.indexOf('→')).detail,/记号/)
assert.equal(inspect(example.indexOf('Replace')),undefined)

const text = [
  'language L { F ::= ident::BigLetter | F "->" F as Imp right 10; }',
  'system One using L { axiom Common: A; }',
  'system Two using L { axiom Common: B; }',
  'proof First in One : A := Common;',
  'proof Second in Two : B := Common;',
  'proof schema Arg($x:F) in Two : $x := ?;',
  '// 中文 😀 Common',
  'proof Last in Two : A := ?;'
].join('\r\n')
const find = index(text)
assert.match(find(text.indexOf('10')).detail,/优先级/)
const notation='system A using L { abbr nat = Z | S; } language M { I ::= N(nat); }'
const hint=index(notation)
assert.match(hint(notation.indexOf('nat')).detail,/数字缩写/)
assert.doesNotMatch(hint(notation.lastIndexOf('nat')).detail,/数字缩写/)
const indexed='language L { F ::= ident::BigLetter[nat]; } A123'
assert.equal(index(indexed)(indexed.indexOf('nat')).text,'ident::BigLetter[nat]')
assert.match(index(indexed)(indexed.indexOf('A123')).detail,/L.F · ident::BigLetter\[nat\]/)
assert.doesNotMatch(index(text+' A123')(text.length+1).detail,/L.F · ident::BigLetter/)
for(let i=0;i<'ident::BigLetter'.length;i++){
  const family=find(text.indexOf('ident::BigLetter')+i)
  assert.equal(family.text,'ident::BigLetter')
  assert.match(family.detail,/A–Z\nL.F/)
}
assert.match(find(text.indexOf('Common;')).detail,/Common: A/)
assert.doesNotMatch(find(text.lastIndexOf('Common;')).detail,/Common: A/)
assert.match(find(text.lastIndexOf('Common;')).detail,/Common: B/)
assert.match(find(text.lastIndexOf('$x')).detail,/参数/)
assert.match(find(text.lastIndexOf('A :=')).detail,/L.F · ident::BigLetter/)
assert.equal(find(text.indexOf('😀')+1),undefined)
assert.equal(find(text.lastIndexOf('?')).start,text.lastIndexOf('?'))
assert.equal(find(text.indexOf('Common;')+6,true).text,'Common')
assert.equal(find(text.indexOf('Common;')+6),undefined)
assert.doesNotThrow(()=>index('language X { F ::= "未完成'))
assert.equal(mp.rule.label,'Rule Logic.MP')
const imported=index('MP Logic.Link Hidden',[{file:'logic.delta',text:example+'\nprivate tactic Hidden in Logic {}'}])
assert.equal(imported(0).rule.label,'Rule Logic.MP')
assert.equal(imported(0).file,'logic.delta')
assert.equal(imported(4).rule.label,'Axiom Logic.Link')
assert.equal(imported(15).kind,undefined)
const pa=index('PA.Second norm_num',[{file:'lib.delta',text:
  'proof First in PA : A := X\nproof Second in PA : A := X\ntactic norm_num in PA { exact Refl; }'}])
assert.equal(pa(0).kind,'证明')
assert.equal(pa(11).kind,'策略')
for(const keyword of ['theorem','lemma','proposition']) {
  const proof=index(keyword+' Direct in Logic : Q := Given')(keyword.length+1)
  assert.equal(proof.rule.plain,'Q')
  assert.doesNotMatch(math(proof),/<mfrac>/)
  const schema=index(keyword+' scheme Test($p:F) in Logic : $p {\n 1. premise $p;\n 2. $p by X;\n}')(keyword.length+8)
  assert.equal(schema.rule.premises,'p')
  assert.match(math(schema),/<mfrac>/)
}
const nat=index('system N { abbr nat = Z | S; axiom A: S(S(Z)) = Z; }')
assert.equal(nat('system N { abbr nat = Z | S; axiom '.length).rule.plain,'2 = 0')
const lib=fs.readFileSync(path.join(__dirname,'..','theories/classical/pa/pa.delta'),'utf8')
const library=index('Induct AddZero',[{file:'pa.delta',text:lib}])
assert.equal(library(0).rule.premises,'base    p ⇒ next')
assert.equal(library(8).rule.plain,'a + 0 = a')
const logic=fs.readFileSync(path.join(__dirname,'../theories/classical/pa/logic.delta'),'utf8')
const importedLogic=index('FOL.Forward FOL Arithmetic',[{file:'logic.delta',text:logic}])
const forward=importedLogic(0)
assert.equal(forward.rule.premises,'a = b    P[a]')
assert.equal(forward.rule.conclusion,'P[b]')
assert.match(math(forward),/<mfrac>/)
assert.match(importedLogic(12).detail,/rule Replace/)
assert.match(importedLogic(16).detail,/<Term> ::=/)
assert.match(index('language Child extends Parent { X ::= A; }')(10).detail,/extends Parent/)
const render=require('../editors/vscode/math')
assert.match(render(mp.rule.tex,false),/^!\[formula\]\(data:image\/svg\+xml;base64,/)
for (const name of ['condition','fresh','instance']) assert.doesNotMatch(index(name)(0).detail,/未找到/)
const named='language L { F ::= A | F "⇒" F as Imp right 20 display "= $a$ =>"; }'
const alias=index(named)(named.indexOf('⇒')).alias
assert.deepEqual(alias.map(p=>p.text),['= ','a',' =>'])
assert.equal(alias[1].math,true)
const ordinary='language L { F ::= A | F "+" F as Plus left 10; }'
assert.equal(index(ordinary)(ordinary.indexOf('+')).alias[0].text,'+')
const notationSource=fs.readFileSync(path.join(__dirname,'../examples/proofs/notation.delta'),'utf8')
const sample=index(notationSource)(notationSource.indexOf('Sample'))
assert.match(sample.rule.tex,/\\exists/)
assert.ok(render(sample.rule.tex,true))
const bounds=fs.readFileSync(path.join(__dirname,'../analysis/triangle.delta'),'utf8')
const boundsDefinition=fs.readFileSync(path.join(__dirname,'../analysis/bounds.delta'),'utf8')
const triangleCard=index(bounds,[{file:'bounds.delta',text:boundsDefinition}])(bounds.indexOf('Triangle('))
assert.equal(triangleCard.rule.conclusion,'|a + b| ≤ |a| + |b|')
assert.equal((triangleCard.rule.tex.match(/\\vert/g)||[]).length,6)
const conflict=index(bounds,[{file:'bounds.delta',text:boundsDefinition},
  {file:'other.delta',text:boundsDefinition.replace('\\vert','\\mid')}])(bounds.indexOf('Triangle('))
assert.doesNotMatch(conflict.rule.tex,/\\vert|\\mid/)
assert.ok(render(triangleCard.rule.tex,false))
assert.match(math(triangleCard),/∣/)
const basic=fs.readFileSync(path.join(__dirname,'../reverse-mathematics/basic.delta'),'utf8')
const formulas=fs.readFileSync(path.join(__dirname,'../reverse-mathematics/formulas.delta'),'utf8')
const info=index(basic,[{file:'formulas.delta',text:formulas}])
const apply=info(basic.indexOf('Apply('))
assert.equal(apply.rule.premises,'p -> (q -> r)    q')
assert.equal(apply.rule.conclusion,'p -> r')
assert.ok(render(apply.rule.tex,false))
const double=info(basic.indexOf('Double('))
assert.match(double.rule.tex,/\\leftrightarrow/)
assert.match(double.rule.tex,/\\neg/)
assert.ok(render(double.rule.tex,false))
assert.ok(math(double))
const quantifiers='theorem Q in Logic : forall x, forallSet X, exists y, existsSet Y, x in Y := ?'
const quantified=index(quantifiers,[{file:'formulas.delta',text:formulas}])(quantifiers.indexOf('Q in'))
assert.equal((quantified.rule.tex.match(/\\forall/g)||[]).length,2)
assert.equal((quantified.rule.tex.match(/\\exists/g)||[]).length,2)
assert.ok(render(quantified.rule.tex,false))
assert.ok(math(quantified))
const modal='language Base { Prop ::= ident::SmallLetter; Formula ::= Prop | Bot; }\n'+
 'language Modal extends Base { Formula += Formula "->" Formula as Imp right 20 | "box" Formula as Box prefix 30; }'
const forms=index(modal)
const card=forms(modal.indexOf('Modal'))
const rows=forms.atLine(2).rows
assert.deepEqual(rows[1].names.map(n=>n.key),['f','g'])
assert.equal(rows[1].choices[0][0].sort,'Prop')
assert.equal(rows[1].choices[2][2].key,'g')
assert.equal(forms.atLine(3),undefined)
const generic=index('language L { Fm ::= A | Fm "->" Fm as Imp right 20; Fruit ::= B; Var ::= x; }').atLine(1)
assert.deepEqual(generic.rows.map(r=>r.names.map(n=>n.key)),[['f','h'],['g'],['v']])
assert.equal(generic.rows[0].choices[1][2].tex,'h')
assert.ok(render(card.production.tex,false))
assert.ok(katex.renderToString(card.production.tex,{output:'mathml'}))
const greek='language L { V ::= ident::Greek[nat]; } alpha Beta2'
assert.equal(index(greek)(greek.indexOf('alpha')).alias[0].text,'α')
assert.equal(index(greek)(greek.indexOf('Beta2')).alias[0].text,'Β_{2}')
assert.equal(index('alpha')(0).alias,undefined)
const demo=fs.readFileSync(path.join(__dirname,'../examples/grammar.delta'),'utf8')
assert.match(index(demo)(demo.indexOf('Start')).rule.tex,/α.*Β/)
assert.equal(index(demo).atLine(5),undefined)
assert.equal(index(demo).atLine(6).rows[1].choices[0][0].sort,'Prop')
assert.equal(index('// ident::Greek\nalpha')(16).alias,undefined)
const exampleGrammar=index(demo)(demo.indexOf('Modal')).production
assert.doesNotMatch(exampleGrammar.tex,/SmallLetter|Greek/)
assert.deepEqual(exampleGrammar.rows[0].choices.map(parts=>parts.filter(p=>p.sort==='Prop').map(p=>p.key)),
  [['a','b','c'],['alpha','beta','gamma']])
assert.equal(exampleGrammar.tex.match(/\\ldots/g).length,2)
for(const kind of ['Greek','SmallLetter','BigLetter','BigWord','SmallWord','Capitalized','Any']){
  const ids=index(greek.replace('Greek',kind)).atLine(1).rows[0].choices[0].filter(x=>x.key)
  assert.equal(ids.length,3)
  for(const id of ids){assert.match(id.tex,/_\{0\}$/);assert.match(id.key,/0$/)}
}
assert.ok(render(exampleGrammar.tex,false))
assert.ok(katex.renderToString(exampleGrammar.tex,{output:'mathml'}))
const markdown=[]
render.block({appendMarkdown:s=>markdown.push(s),appendText:s=>markdown.push(s)},
  card.production.tex,false,card.detail)
assert.match(markdown.join(''),/^\n\n!\[formula\]\(data:image\/svg\+xml;base64,/)
const demoIndex=index(demo)
for(const pos of [demo.indexOf('Formula'),demo.lastIndexOf('Formula')]){
  const single=demoIndex(pos).production
  assert.deepEqual(single.rows,[exampleGrammar.rows[1]])
  assert.ok(render(single.tex,false))
  assert.doesNotMatch(single.tex,/SmallLetter|display|prefix/)
}
assert.deepEqual(demoIndex(demo.indexOf('Prop |')).production.rows,[exampleGrammar.rows[0]])
assert.deepEqual(forms(modal.indexOf('Formula +=')).production.rows,[rows[1]])
const extended=demo+'\nsystem More extends Demo { rule Copy($p:Formula) { premise $p; conclude $p; } axiom Last: Bot; }'
const systemCard=index(extended)(extended.indexOf('More')).production
assert.deepEqual(systemCard.laws.map(l=>l.name),['Start','Copy','Last'])
assert.deepEqual(demoIndex.atLine(11).laws,[systemCard.laws[0]])
assert.doesNotMatch(systemCard.tex,/derive|extends|Formula/)
assert.match(systemCard.laws[0].tex,/\\Box/)
assert.match(systemCard.laws[1].tex,/\\dfrac/)
assert.ok(render(systemCard.tex,false))
assert.ok(katex.renderToString(systemCard.tex,{output:'mathml'}))
const execution=fs.readFileSync(path.join(__dirname,'../examples/execution.delta'),'utf8')
const tableIndex=index(execution)
const tableWord=name=>tableIndex(execution.indexOf(name))
assert.deepEqual(tableWord('Book').production.rows.map(r=>r.sort),['Data'])
assert.deepEqual(tableWord('Audit').production.laws.map(l=>l.name),['ReadFirst','ReadSecond'])
assert.match(tableWord('Audit').production.laws[1].tex,/different/)
for(const name of ['Tables','Book','Audit']){
  const blocks=render.cards(tableWord(name).production,false)
  assert.ok(blocks.length>1&&blocks.every(b=>b.image&&b.image.length<95000),name)
}
for(const name of ['Record','Program']){
  const rule=tableWord(name).rule
  assert.match(rule.tex,/:=/)
  assert.ok(render(rule.tex,false).length<95000)
}
const reviewSource=fs.readFileSync(path.join(__dirname,'../examples/hover.delta'),'utf8')
const reviewIndex=index(reviewSource)
const reviewAt=s=>reviewIndex(reviewSource.indexOf(s))
for(const key of ['Tables {','Audit using','SecondOrder {','Logic using','RCA0 extends','ACA0 extends','IR extends','Commands {','Triples using']){
  const model=reviewAt(key).production
  assert.ok(model,key)
  assert.ok(render.cards(model,false).every(c=>c.image),key)
}
assert.match(reviewAt('Bot |').production.tex,/\\mathrm\{Bot\}/)
assert.match(reviewAt('Zero |').production.tex,/\\mathrm\{Zero\}/)
assert.doesNotMatch(reviewAt('SecondOrder {').production.tex,/\\bot|\\cdot/)
assert.match(reviewAt('SecondOrder {').production.tex,/\\forall/)
assert.match(reviewAt('Iff(').rule.tex,/\\leftrightarrow.*:=/)
assert.doesNotMatch(reviewAt('Iff(').rule.tex,/\b(display|right|non)\b/)
const emptySystem=reviewAt('S using Switch').production
assert.deepEqual(emptySystem.laws,[])
assert.equal(emptySystem.tex,'')
assert.deepEqual(render.cards(emptySystem,false),[])
assert.deepEqual(reviewIndex.atLine(5).laws,[])
const guards=fs.readFileSync(path.join(__dirname,'../examples/guards.delta'),'utf8')
const guardIndex=index(guards)
const guardAt=s=>guardIndex(guards.indexOf(s))
const guardModel=guardAt('Guards using').production
assert.match(guardAt('Bot display').production.tex,/\\bot/)
assert.match(guardAt('Next(').production.tex,/\{S\}/)
assert.match(guardAt('Zero display').production.tex,/\{0\}/)
const dist=guardAt('Dist(').rule
assert.match(dist.tex,/v.*不在.*a.*自由出现/)
assert.equal(dist.tex,guardModel.laws[0].tex)
assert.ok(render(dist.tex,false))
assert.ok(katex.renderToString(dist.tex,{output:'mathml'}))
assert.ok(render.cards(guardModel,false).every(c=>c.image))
assert.match(reviewAt('Sequence(').rule.tex,/\\dfrac\{\\displaystyle/)
assert.match(reviewAt('IR extends').production.laws.find(l=>l.name==='Dist').tex,/自由出现/)
assert.match(reviewAt('Triples using').production.laws[1].tex,/\\displaystyle/)
assert.match(guardAt('Formula ::=').production.tex,/\\bot/)
assert.doesNotMatch(dist.tex,/fresh|display\b/)
for(const token of ['"forall"', 'forall $v', '"->"', '"="', 'All prefix 1']){
  assert.deepEqual(guardAt(token).production,guardAt('Formula ::=').production,token)
}
assert.deepEqual(reviewAt('"["').production,reviewAt('Triple ::=').production)
assert.equal(reviewAt('"iff"').rule.tex,reviewAt('Iff(').rule.tex)
assert.equal(reviewAt('iff (').rule.tex,reviewAt('Iff(').rule.tex)
assert.deepEqual(guardAt('::= Bot').production,guardAt('Formula ::=').production)
assert.deepEqual(guardAt('| "forall"').production,guardAt('Formula ::=').production)
assert.deepEqual(guardAt('"$\\forall$"').production,guardAt('Formula ::=').production)
assert.deepEqual(guardAt('Term "="').production,guardAt('Term ::=').production)
assert.deepEqual(reviewAt('#upper_#num').production,reviewAt('SetVar ::=').production)
assert.deepEqual(forms(modal.indexOf('+=')).production.rows,[rows[1]])
const separator='language SeqLang { Cmd ::= Skip | Cmd ";" Cmd as Seq right 10; }'
assert.equal(index(separator)(separator.indexOf('";"')).production.rows[0].choices.length,2)
assert.match(index(named)(named.indexOf('⇒')).production.tex,/\\text\{= \}/)
const reverseSource=fs.readFileSync(path.join(__dirname,'../reverse-mathematics/main.delta'),'utf8')
const reverseIndex=index(reverseSource)
const body='Injection(G) -> RangeExists(G)'
const start=reverseSource.indexOf(body+']]')
const quoted=reverseIndex(start)
assert.equal(quoted.text,body)
assert.equal(quoted.system,'IR')
assert.equal(quoted.end,start+body.length)
for(let i=0;i<body.length;i++)assert.equal(reverseIndex(start+i),quoted)
assert.match(quoted.rule.tex,/Injection.*\\texttt\{->\}.*RangeExists.*_\{\\mathsf\{IR\}\}$/)
assert.ok(render(quoted.rule.tex,false))
assert.ok(math(quoted))
for(const i of [-4,-2,-1,body.length,body.length+1])assert.notEqual(reverseIndex(start+i)?.system,'IR')
const mixed='M.S_1[[[p] Skip [q]\n -> r]]($v)'
assert.equal(index(mixed)(mixed.indexOf('Skip')).text,'[p] Skip [q]\n -> r')
assert.notEqual(index(mixed)(mixed.indexOf('$v')).kind,'翻译源式')
assert.notEqual(index('IR[[p')(4)?.kind,'翻译源式')
assert.notEqual(index('// IR[[p]]')(7)?.kind,'翻译源式')
const conflicting='language Wrong { X ::= X "->" X as Op right 20 display "$\\lor$"; } IR[[p -> q]]'
const sourceFiles=['formulas','logic','comprehension'].map(file=>({file,text:fs.readFileSync(path.join(__dirname,'../reverse-mathematics/'+file+'.delta'),'utf8')}))
const preview=index(conflicting,sourceFiles)(conflicting.indexOf('p ->'))
assert.match(preview.rule.tex,/\\to/)
assert.doesNotMatch(preview.rule.tex,/\\lor/)
const bareProp=reviewAt('PropLang {').production
assert.match(bareProp.tex,/\\texttt\{->\}/)
assert.doesNotMatch(bareProp.tex,/\\to\b|\\sim\b|\\phi|\\psi/)
const separateNotation='language L scoped { F ::= A | F "->" F as Arr right 20; } system PC using L { axiom Self: A -> A; } language Other scoped { F ::= A | F "->" F as Arr right 20 display "$\\to$"; } PC[[A -> A]]'
const localIndex=index(separateNotation)
for(const location of ['PC using','Self:','A -> A]]']){
  const w=localIndex(separateNotation.indexOf(location))
  assert.match((w.rule||w.production).tex,/\\texttt\{->\}/)
}
assert.match(localIndex(separateNotation.indexOf('Other scoped')).production.tex,/\\to\b/)
const receive=reviewAt('Receive in Receiver').rule
assert.equal(receive.tex,reviewAt('Double(High)]]').rule.tex)
assert.match(receive.tex,/Double.*\\top.*_\{\\mathsf\{Circuit\}\}$/)
assert.doesNotMatch(receive.tex,/\\bigl|\[|\]/)
assert.equal(reverseIndex(reverseSource.indexOf('CheckInstance')).rule.tex,quoted.rule.tex)
const nested='axiom Test: Pair(A[[[p] c [q]]],B[[Foo]]($v));'
const nestedTex=index(nested)(nested.indexOf('Test')).rule.tex
assert.match(nestedTex,/mathsf\{A\}.*mathsf\{B\}.*\(v\)/)
assert.ok(render(nestedTex,false))
const rawSVG=Buffer.from(render(bareProp.tex,false).split(',')[1],'base64').toString()
for(const code of ['2D','3E','7E'])assert.ok(rawSVG.includes('data-c="'+code+'"'))
assert.doesNotMatch(rawSVG,/data-c="(2192|223C|5C)"/)
const rawMath=katex.renderToString(bareProp.tex,{output:'mathml'})
assert.match(rawMath,/>-&gt;</)
assert.match(rawMath,/>~</)
assert.deepEqual(bareProp.rows[0].names.map(n=>n.key),['f','g'])
const reps='language L { Formula $phi, $psi ::= Quad(Formula,Formula,Formula,Formula); Zed ::= Pair(Zed,Zed); }'
const repIndex=index(reps)
const repRows=repIndex(9).production.rows
assert.deepEqual(repRows[0].names.map(n=>n.key),['phi','psi','f','g'])
assert.deepEqual(repRows[1].names.map(n=>n.key),['z','a'])
assert.deepEqual(repIndex(reps.indexOf('Quad')).production.rows,[repRows[0]])
const folSource=fs.readFileSync(path.join(__dirname,'../use-experience/trans.delta'),'utf8')
const currentFOL='language L { Predicate ::= #any; Term ::= X; Formula $phi, $psi ::= Bot() | Predicate(Term*); }'
const folCard=index(currentFOL)(currentFOL.indexOf('L')).production
assert.ok(!index('language L { T ::= X; symbol Function(T*) : T; }').hover(9).grammar)
assert.deepEqual(folCard.rows[2].names.map(n=>n.tex),['φ','ψ'])
assert.match(folCard.tex,/Predicate/)
const namedFOL=folSource.replace(/axiom K.*;/,'axiom K($p:Formula): Not(Not($p)) -> $p;')
assert.match(index(namedFOL)(namedFOL.indexOf('K(')).rule.tex,/\\neg.*\\neg/)
assert.match(index(folSource)(folSource.indexOf('Inst(')).rule.tex,/φ.*ψ/)
assert.ok(render.cards(folCard,true).every(c=>c.image))
for(const m of reviewSource.matchAll(/^[ \t]*(language|system|theorem|lemma|proposition|axiom|rule|abbr) (?:schema )?(\w+)/gm)){
  if(m[0].trim()==='abbr nat')continue
  const word=reviewIndex(m.index+m[0].lastIndexOf(m[2]))
  if(word.production){
    assert.ok(render.cards(word.production,false).every(c=>c.image),m[0])
    assert.ok(katex.renderToString(word.production.tex,{output:'mathml'}))
  }else{
    assert.ok(word.rule,m[0])
    assert.ok(render(word.rule.tex,false),m[0])
    assert.ok(math(word))
  }
}
// Exercise the studio's actual sample index and parser without a DOM.
const studio=fs.readFileSync(path.join(__dirname,'../editors/vscode/web/hover.js'),'utf8')
const catalog=studio.slice(studio.indexOf('const samples=[]'),studio.indexOf('// Reflow only'))
const entries=Function('deltaWords',catalog+'\nreturn samples.map(s=>[s.name,parse(s,{})])')(index)
for(const [name,preview] of entries){
  assert.ok(!preview.error,name)
  if(preview.w?.math)assert.ok(render(preview.w.math.tex,false),name)
}
for(const key of ['system','in','language','::='])assert.ok(entries.find(([name])=>name===key)[1].silent)

assert.ok(entries.find(([name])=>name==='翻译源式 · 系统下标')[1].data.formula.includes('mathsf{IR}'))
const quotedExpr='expr "2+2=4" : Formula := P; expr $q : Formula = "2+2=4";'
assert.equal(index(quotedExpr)(quotedExpr.lastIndexOf('2+2=4')).code,'2+2=4')
const tupleCode=fs.readFileSync(path.join(__dirname,'../examples/proofs/variadic.delta'),'utf8')
const tupleBNF=index(tupleCode)(tupleCode.indexOf('Tuples')).production
assert.doesNotMatch(tupleBNF.tex,/\*/)
assert.ok(render.cards(tupleBNF,true).every(c=>c.image))
const scopeCode=fs.readFileSync(path.join(__dirname,'../examples/proofs/scopes.delta'),'utf8')
const scopeGrammar=index(scopeCode)(scopeCode.indexOf('Terms')).production
assert.doesNotMatch(scopeGrammar.tex,/binds|mixfix|\$|\* 2/)
assert.match(scopeGrammar.tex,/Split\} \( x , y , t , u \)/)
assert.ok(render.cards(scopeGrammar,true).every(c=>c.image))
const subCode=fs.readFileSync(path.join(__dirname,'../examples/proofs/subscripts.delta'),'utf8')
const subWords=index(subCode)
const subBNF=subWords(subCode.indexOf('FirstOrder')).production
assert.equal(subBNF.rows.length,6)
assert.doesNotMatch(subBNF.tex,/binds|\$|#num/)
assert.match(subBNF.tex,/a_\{0\}/)
assert.ok(render.cards(subBNF,true).every(c=>c.image))
assert.match(subWords(subCode.indexOf('Example in')).rule.tex,/x_\{0\}/)
assert.match(subBNF.tex,/\\bot.*\\to.*\\forall/)
assert.match(subWords(subCode.indexOf('Inst(')).rule.tex,/\\forall.*\\to/)
const splitDisplay=subCode.match(/display FirstOrder \{[\s\S]*?\n\}/)[0]
const withoutDisplay=subCode.replace(splitDisplay,'')
const acrossFiles=index(withoutDisplay,[{file:'layout.delta',text:splitDisplay}])
assert.match(acrossFiles(withoutDisplay.indexOf('Example in')).rule.tex,/\\forall.*\\to/)
const namedDisplay=withoutDisplay.replace('R(f_0(c),x_1)','Eq(c,x_1)')
const custom=index(namedDisplay,[{file:'layout.delta',text:splitDisplay.replace('$s$ = $t$','$t$ $\\sim$ $s$')}])
assert.match(custom(namedDisplay.indexOf('Example in')).rule.tex,/x_\{1\}.*\\sim.*c/)
const infixDisplay=namedDisplay.replace('Eq(c,x_1)','c = x_1')
const reversed=index(infixDisplay,[{file:'layout.delta',text:splitDisplay.replace('$s$ = $t$','$t$ $\\sim$ $s$')}])
assert.match(reversed(infixDisplay.indexOf('Example in')).rule.tex,/x_\{1\}.*\\sim.*c/)
const eqChoice=reversed(infixDisplay.indexOf('FirstOrder')).production.rows.find(r=>r.sort==='Formula').choices[2]
assert.deepEqual(eqChoice.filter(p=>p.sort).map(p=>p.key),['u','t'])
const mixedSource=fs.readFileSync(path.join(__dirname,'../examples/proofs/mix-display.delta'),'utf8')
const mixedWords=index(mixedSource)
const mixedLaw=mixedWords(mixedSource.indexOf('SkipLaw'))
assert.match(mixedLaw.rule.tex,/skip.*p.*\\leadsto.*p/)
math(mixedLaw)
for(const light of [true,false]){
  assert.ok(render(mixedLaw.rule.tex,light))
  assert.ok(render.cards(mixedWords(mixedSource.indexOf('Triples')).production,light).every(card=>card.image))
}
assert.deepEqual(mixedWords(mixedSource.indexOf('Triples')).production.rows.at(-1).choices[0]
  .filter(p=>p.sort).map(p=>p.sort),['Cmd','Prop','Prop'])
const namespaces=fs.readFileSync(path.join(__dirname,'../examples/proofs/namespaces.delta'),'utf8')
const names=index(namespaces)
assert.match(names(namespaces.indexOf('First in')).rule.tex,/\\to/)
assert.doesNotMatch(names(namespaces.indexOf('Second in')).rule.tex,/\\to/)
assert.match(names(namespaces.indexOf('Twice(')).rule.tex,/mathsf.*Twice/)
assert.match(names(namespaces.indexOf('Again in')).rule.tex,/mathsf.*Twice/)
assert.match(mixedWords.formula('Commands','[p] Skip [q]'),/skip.*p.*\\leadsto.*q/)
assert.match(mixedWords.formula('Commands','Triple(p,Skip,q)'),/skip.*p.*\\leadsto.*q/)
assert.match(names.formula('L','Left.Twice(A)'),/mathsf.*Twice/)
assert.match(names.formula('L','A -> R[[A]]'),/\\to.*mathsf\{R\}/)
const derivedDisplay=mixedSource.replace('display Triples','language Derived extends Triples {}\ndisplay Derived')
  .replace('using Triples','using Derived')
assert.match(index(derivedDisplay).formula('Commands','[p] Skip [q]'),/skip.*p.*\\leadsto.*q/)
const moduleMix='theorem FromImport in M.Commands : [p] Skip [q] := SkipLaw'
const importedLayout=index(moduleMix,[{file:'m.delta',text:'module M;\n'+mixedSource}])
assert.match(importedLayout(moduleMix.indexOf('FromImport')).rule.tex,/skip.*p.*\\leadsto.*q/)
const nestedDisplay=namespaces+String.raw`
namespace Left {
  system Local using Left { axiom X: A -> A; }
}
theorem Next in Left.Local : A -> A := X
`
const nestedIndex=index(nestedDisplay)
assert.match(nestedIndex(nestedDisplay.indexOf('Next in')).rule.tex,/\\to/)
const greekIndex='language H { V ::= #greek_#num; } system A using H { axiom Test: phi_1; }'
assert.equal(index(greekIndex)(greekIndex.indexOf('Test')).rule.tex,'φ_{1}')
const latinIndex=greekIndex.replace('#greek','#any')
assert.equal(index(latinIndex)(latinIndex.indexOf('Test')).rule.tex,'phi_{1}')
console.log('Hover samples:',entries.length)
console.log('Word information passed')
{
  const text = 'language L { Var ::= #lower_#num; Constant ::= #lower_#num; }\n' +
    'symbol x, x_0, x_1 : Var;\nsymbol f_0 : L.Function(1);\naxiom A: f_0(x_0);'
  const hover=index(text)
  for(const id of ['x','x_0','x_1']){
    const word=hover(text.indexOf(id,text.indexOf('symbol')))
    assert.equal(word.snippet,id+' : Var')
    assert.doesNotMatch(word.detail,/Constant/)
  }
  assert.equal(hover(text.lastIndexOf('x_0')).snippet,'x_0 : Var')
  assert.equal(hover(text.lastIndexOf('f_0')).snippet,'f_0 : L.Function(1)')
  assert.match(index(text+'\nx_2')(text.length+1).detail,/Constant/)
}

{
  const source='language L { V ::= #lower_#num; F ::= Bot | Z() | S(F); }\n'+
    'symbol x, x_0 : V; system A using L { abbr #nat = Z | S; condition ok($x:V) { true } }\n'+
    'abbr Twice($t:F):F = S(S($t)); Syntax.free($x,$p)'
  const hover=index(source).hover
  const at=name=>hover(source.indexOf(name))
  for(const name of ['language','system','symbol',':',',',';','using','condition','abbr',' '])
    assert.equal(at(name),undefined,name)
  for(const name of ['Bot','Z','S(F)','Twice']){
    const card=at(name)
    assert.equal(card.title.kind,name==='Twice'?'Abbreviation':'Constructor')
    assert.ok(card.code && !card.grammar)
    assert.ok(render(card.math.tex,false))
  }
  assert.equal(at('x_0').code,'x_0 : L.V')
  assert.equal(at('x_0').math.tex,'x_{0}')
  assert.equal(at('#nat').code,'#nat = #nat.0 | #nat.S')
  assert.ok(at('#nat').description && !at('#nat').math)
  for(const name of ['ok','Syntax.free'])assert.equal(at(name).title.kind,'Function')
}

{
  const source='language L { V $x ::= #lower; F $phi, $psi ::= Bot | F "->" F as Imp infixr 20 display "$\\to$" | "all" ($x:V) ($p:F) as All prefix 10 binds $x in $p; }'
  const hover=index(source).hover
  assert.match(hover(source.indexOf('Imp')).math.tex,/φ.*\\to.*ψ/)
  assert.match(hover(source.indexOf('All')).math.tex,/x.*φ/)
  assert.equal(hover(source.indexOf('$phi')).title.kind,'Metavariable')
  assert.equal(hover(source.indexOf('$p:')).title.kind,'Metavariable')
  const proofs='system S using L { axiom Base: Bot; rule R($p:F) { premise $p; conclude $p; } }\n'+
    'theorem Start in S : Bot := Base;\nlemma schema Id($p:F) in S : $p -> $p := R;'
  const card=index(proofs).hover
  for(const [key,sig] of [['Base:','Base : Bot'],['R(','R($p:F) : $p'],['Start','Start : Bot'],['Id(','Id($p:F) : $p -> $p']])
    assert.equal(card(proofs.indexOf(key)).code,sig)
}

{
  const src='language L { Var ::= #any_#num; }\nsymbol x, x_0, xyz_1 : Var;\nsymbol y : Var;\nxyz_1'
  const issue={severity:1,data:{rejectPreview:true},range:{start:{line:1,character:15},end:{line:1,character:20}}}
  const hover=index(src).hover
  for(const pos of [src.indexOf('xyz_1'),src.lastIndexOf('xyz_1')]){
    assert.equal(hover(pos,[issue]),undefined)
    assert.equal(hover(pos,[]).title.kind,'Symbol')
    assert.equal(hover(pos,[{...issue,severity:2}]).title.kind,'Symbol')
  }
  for(const pos of [src.indexOf('x_0'),src.indexOf('y :')])
    assert.equal(hover(pos,[issue]).title.kind,'Symbol')
}

{
  const src='language L { Var ::= #lower_#num; }\nsymbol x, x_0, xyz_12r : Var;\nxyz_12r'
  const inspect=index(src)
  assert.deepEqual(inspect.spelling.map(e=>src.slice(e.start,e.end)),['xyz_12r'])
  assert.equal(inspect.hover(src.indexOf('xyz')),undefined)
  assert.equal(inspect.hover(src.lastIndexOf('xyz')),undefined)
  assert.equal(inspect.hover(src.indexOf('x_0')).title.kind,'Symbol')
  assert.equal(index(src.replace('xyz_12r','z_12')).spelling.length,0)
  assert.equal(index(src.replace('#lower_#num','#lower_#num | #any_#any').replace('xyz_12r','xyz_r')).spelling.length,0)
}
