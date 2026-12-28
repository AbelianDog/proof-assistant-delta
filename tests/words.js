const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const index = require('../editors/vscode/web/words')
const example = fs.readFileSync(path.join(__dirname,'../examples/proofs/goals.delta'),'utf8')
const inspect = index(example)
const mp = inspect(example.indexOf('MP Link')+1)
assert.equal(example.slice(mp.start,mp.end),'MP')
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
