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
assert.match(arrow.rule.tex,/A \\to\s+A/)
assert.match(arrow.snippet,/\$A/)
const link=inspect(example.indexOf('Link Given'))
assert.match(link.rule.tex,/^\\dfrac\{\}/)
assert.match(math(link),/<mfrac>/)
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
console.log('Word information passed')
