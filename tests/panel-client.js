// Run with Node, passing the Delta executable and Python interpreter.
const assert = require('node:assert/strict')
const path = require('node:path')
const {pathToFileURL} = require('node:url')
const fs = require('node:fs')
const root = path.resolve(__dirname,'..')
const file = path.join(root,'examples/proofs/goals.delta')
const vscodeURI = file => pathToFileURL(file).href.replace(/^file:\/\/\/([A-Za-z]):\//,'file:///$1%3A/')
const uri = vscodeURI(file)
const text = fs.readFileSync(file,'utf8')
const timer = setTimeout(()=>{throw Error('No proof state received')},15000)
const Manual = require('../editors/vscode/web/manual')
const lookupLanguage=require('../editors/vscode/web/words')
const emptyLanguage=lookupLanguage('language langFOL{\n\n}')(10)
assert.ok(emptyLanguage.definition)
assert.deepEqual(emptyLanguage.production,{rows:[],tex:''})
assert.deepEqual(require('../editors/vscode/math').cards(emptyLanguage.production,true),[])
const inherited='language Base { Term ::= Zero; }\nlanguage Child extends Base {}'
const inspectLanguage=lookupLanguage(inherited)
for(const name of ['Base','Child'])
  assert.equal(inspectLanguage(inherited.indexOf(name)).production.rows[0].sort,'Term')
const config=require('../editors/vscode/language-configuration.json')
const increase=new RegExp(config.indentationRules.increaseIndentPattern)
for (const header of ['system PC {','lemma Id in PC : A -> A :=','    rule MP { // premises']) {
  assert.ok(increase.test(header))
  assert.equal(Manual.editKey(header,header.length,header.length,'Enter').insert,'\n'+header.match(/^ */)[0]+'    ')
}
for (const line of ['// {','display "{"','    x by MP']) assert.ok(!increase.test(line))
for (const [left,right] of config.brackets) {
  assert.ok(config.autoClosingPairs.some(([a,b])=>a===left&&b===right))
  assert.equal(Manual.editKey('',0,0,left).insert,left+right)
  assert.equal(Manual.editKey(left+right,1,1,'Enter').insert,'\n    \n')
  assert.equal(Manual.editKey(left+right,1,1,'Backspace').insert,'')
  assert.equal(Manual.editKey(left+right,1,1,right).caret,2)
}
assert.equal(Manual.editKey('IR[]',3,3,'[').insert,'[]')
assert.equal(Manual.editKey('x+y',0,3,'(').insert,'(x+y)')
assert.equal(Manual.editKey('// ',3,3,'{'),undefined)
const steps = fs.readFileSync(path.join(root,'examples/proofs/steps.delta'),'utf8')
const splitAbbr = new Manual('abbr Or($a:F,$b:F):F = Neg($a) ⇒ $b\n    as "∨" right 30 display "$a$";')
assert.deepEqual(splitAbbr.stops,[0,2])
splitAbbr.move('next')
assert.equal(splitAbbr.limit,2)
splitAbbr.move('back')
assert.equal(splitAbbr.limit,0)
const triangle=fs.readFileSync(path.join(root,'analysis/triangle.delta'),'utf8').replace(/\r/g,'')
for(const code of [triangle,triangle.replace('theorem schema','lemma scheme')]) {
  const nav=new Manual(code)
  const last=nav.lines.findIndex(line=>line.includes('Least 1 3'))+1
  const prior=nav.lines.findIndex(line=>line.includes('Triangle('))-1
  assert.equal(nav.before(last-1),prior)
  assert.equal(nav.stops.find(i=>i>prior),last)
  const entry=path.join(root,'analysis/triangle.delta')
  const prefix=nav.lines.slice(0,last).join('\n')
  const input=entry+'\n'+entry+'\n'+Buffer.byteLength(prefix)+'\n'+prefix
  const checked=require('node:child_process').spawnSync(path.resolve(process.argv[2]),['--editor'],{cwd:root,input,encoding:'utf8'})
  assert.equal(checked.status,0,checked.stderr)
  assert.ok(nav.stops.includes(nav.lines.findIndex(line=>line.startsWith('theorem Example'))+1))
}
const rangePath=path.join(root,'reverse-mathematics/range.delta')
const rangeText=fs.readFileSync(rangePath,'utf8')
const rangeNav=new Manual(rangeText)
for (const [i,line] of rangeNav.lines.entries()) {
  if (!line.trimEnd().endsWith(':=')) continue
  rangeNav.move('to',i)
  assert.equal(rangeNav.limit,i+1)
  const goal={range:{start:{line:i-1}},message:'Goal 1 |- Formula',severity:2}
  assert.equal(rangeNav.view({diagnostics:[goal]}).passed,i+1)
  assert.ok(rangeNav.view({diagnostics:[{...goal,severity:1}]}).passed<i+1)
  rangeNav.move('next')
  assert.equal(rangeNav.limit,i+2)
}
const irPath=path.join(root,'reverse-mathematics/main.delta')
const ir=new Manual(fs.readFileSync(irPath,'utf8'))
const irStart=ir.lines.findIndex(line=>line.includes('IR[[Injection(G)'))
ir.move('to',irStart)
for(const [i,goal] of ['IR[[Injection(G) -> RangeExists(G)]]',
  'Injection(G) -> RangeExists(G)','And(Total(G), And(Functional(G), OneToOne(G))) -> RangeExists(G)'].entries()){
  assert.equal(ir.limit,irStart+1+i)
  const src=ir.source()
  const input=irPath+'\n'+irPath+'\n'+Buffer.byteLength(src)+'\n'+src
  const result=require('node:child_process').spawnSync(path.resolve(process.argv[2]),['--editor'],{cwd:root,input,encoding:'utf8'})
  assert.equal(result.status,2,result.stderr)
  assert.ok(result.stderr.includes('Goal 1 |- '+goal),result.stderr)
  const diagnostic={range:{start:{line:ir.limit-1}},message:result.stderr,severity:2}
  assert.equal(ir.view({diagnostics:[diagnostic]}).passed,ir.limit)
  ir.move('next')
}
ir.move('back')
ir.move('back')
assert.equal(ir.limit,irStart+2)
const bindings=require('../editors/vscode/package.json').contributes.keybindings
for (const [key,action] of [['ctrl+up','back'],['ctrl+down','next']])
  assert.ok(bindings.some(b=>b.key===key && b.command==='delta.'+action && b.when.includes('editorLangId == delta')))
const manual = new Manual(steps)
assert.deepEqual(manual.stops,[0,3,15,17,18,19,20,21,23])
manual.move('to',16)
assert.equal(manual.view({diagnostics:[{severity:2,range:{start:{line:16}},message:'Goal 1 |- P'}]}).passed,17)
manual.move('next')
assert.equal(manual.view().passed,17)
assert.equal(manual.view({checking:18,diagnostics:[]}).passed,17)
manual.move('to',18)
const prefix = manual.source()
manual.edit(steps.replace('MP 2 3;', 'Unknown;'))
assert.equal(manual.source(),prefix)
manual.move('next')
assert.equal(manual.limit,20)
manual.move('back')
assert.equal(manual.source(),prefix)
manual.edit(steps.replace('by PC1;', 'by Unknown;'))
assert.equal(manual.limit,17)
manual.move('clear')
assert.equal(manual.source(),'')
const bad = text+'\n"unterminated'
const change = (version,deltaLines)=>client.send('textDocument/didChange',{
  textDocument:{uri,version,deltaLines},contentChanges:[{text:bad}]})
let preview = false
const client = require('../editors/vscode/client').start(process.argv[3]||'python',
  path.join(root,'src/lsp.py'),path.resolve(process.argv[2]),vscodeURI(root),
  state=>{
    if (state.uri===vscodeURI(rangePath)) {
      if (state.checking) return
      assert.equal(state.diagnostics[0]?.severity,2)
      assert.equal(rangeNav.view(state).passed,rangeNav.limit)
      clearTimeout(timer)
      client.dispose()
      console.log('VS Code client integration passed')
      return
    }
    assert.equal(state.uri,uri)
    if (state.checking) {
      assert.ok(Object.values(state.proofs).some(p=>p.end===state.checking-1))
      preview = true
      return
    }
    if(state.version<=3){
      const grammar=state.grammars.Prop
      assert.equal(grammar.rows[0].choices.at(-1).operator.power,20)
      // Deliberately omit the body: the verified model must supply all productions.
      const stub='language Prop {}'
      const checked=lookupLanguage(stub,[],null,state.grammars)
      const bnf=checked(stub.indexOf('Prop')).production
      assert.equal(bnf.rows[0].choices.length,3)
      assert.deepEqual(checked.atLine(1).rows,bnf.rows)
      assert.ok(require('../editors/vscode/math').cards(bnf,true).every(c=>c.image))
    }
    if (state.version===1) {
      assert.equal(state.diagnostics[0].severity,2)
      assert.ok(Object.values(state.lines).some(s=>s.includes('Goal 1 |- P')))
      client.send('textDocument/didChange',{textDocument:{uri,version:2},contentChanges:[{text}]})
    } else if (state.version===2) {
      assert.deepEqual(state.diagnostics,[])
      assert.ok(Object.values(state.lines).includes('Logic.Direct : Q'))
      assert.ok(Object.values(state.proofs).some(p=>p.steps.join('|')==='1.1  P → Q|1.2  P|1  Q'))
      assert.ok(preview)
      change(3,15)
    } else if (state.version===3) {
      assert.deepEqual(state.diagnostics,[])
      assert.ok(Object.values(state.lines).includes('Logic.Direct : Q'))
      assert.ok(!Object.values(state.lines).some(s=>s.includes('Logic.Steps')))
      change(4,0)
    } else if (state.version===4) {
      assert.equal(state.grammars?.Prop,undefined)
      assert.deepEqual(state.lines,{})
      assert.deepEqual(state.diagnostics,[])
      change(5,undefined)
    } else {
      assert.equal(state.version,5)
      assert.equal(state.grammars?.Prop,undefined)
      assert.equal(state.diagnostics[0].severity,1)
      rangeNav.move('clear')
      rangeNav.move('next') // import
      rangeNav.move('next') // Range statement
      client.send('textDocument/didOpen',{textDocument:{uri:vscodeURI(rangePath),
        version:1,languageId:'delta',text:rangeText,deltaLines:rangeNav.limit}})
    }
  },err=>{throw Error(err)})
client.send('textDocument/didOpen',{textDocument:{uri,version:1,languageId:'delta',
  text:text.replace('MP Link Given','MP Link ?')+'// 中文\n'}})
