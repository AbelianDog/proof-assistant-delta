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
let preview = false
const client = require('../editors/vscode/client').start(process.argv[3]||'python',
  path.join(root,'src/lsp.py'),path.resolve(process.argv[2]),vscodeURI(root),
  state=>{
    assert.equal(state.uri,uri)
    if (state.checking) {
      assert.ok(Object.values(state.proofs).some(p=>p.end===state.checking-1))
      preview = true
      return
    }
    if (state.version===1) {
      assert.equal(state.diagnostics[0].severity,2)
      assert.ok(Object.values(state.lines).some(s=>s.includes('Goal 1 |- P')))
      client.send('textDocument/didChange',{textDocument:{uri,version:2},contentChanges:[{text}]})
    } else {
      assert.equal(state.version,2)
      assert.deepEqual(state.diagnostics,[])
      assert.ok(Object.values(state.lines).includes('Logic.Direct : Q'))
      assert.ok(Object.values(state.proofs).some(p=>p.steps.join('|')==='1.1  P → Q|1.2  P|1  Q'))
      assert.ok(preview)
      clearTimeout(timer)
      client.dispose()
      console.log('VS Code client integration passed')
    }
  },err=>{throw Error(err)})
client.send('textDocument/didOpen',{textDocument:{uri,version:1,languageId:'delta',
  text:text.replace('MP Link Given','MP Link ?')+'// 中文\n'}})
