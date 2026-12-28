const v = require('vscode')
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const deltaWords = require('./web/words')

exports.activate = function(context) {
  const {workspace:w,window:win} = v
  const root = w.workspaceFolders?.[0]?.uri
  if (!root || root.scheme !== 'file') {
    win.showWarningMessage('Delta: Open a local workspace folder first.')
    return
  }
  const config = w.getConfiguration('delta')
  const binary = config.get('executable') || path.join(root.fsPath,process.platform==='win32'?'delta.exe':'delta')
  const bundled = context.asAbsolutePath('lsp.py')
  const server = fs.existsSync(bundled) ? bundled : context.asAbsolutePath('../../src/lsp.py')
  const diagnostics = v.languages.createDiagnosticCollection('delta')
  const docs = new Map(), states = new Map()
  let panel, editor, failure, lastState
  const key = d => d.uri.toString()
  const indexes = new WeakMap()
  const mark = v.window.createTextEditorDecorationType({
    backgroundColor:new v.ThemeColor('editor.wordHighlightStrongBackground'),
    borderRadius:'3px'
  })
  function lookup(doc,pos,caret=false) {
    let index = indexes.get(doc)
    if (index?.version!==doc.version) {
      index = {version:doc.version,inspect:deltaWords(doc.getText())}
      indexes.set(doc,index)
    }
    const word = index.inspect(doc.offsetAt(pos),caret)
    if (!word) return {}
    return {word,range:new v.Range(doc.positionAt(word.start),doc.positionAt(word.end))}
  }
  function refresh() {
    const doc = editor?.document
    const {word,range} = doc ? lookup(doc,editor.selection.active,true) : {}
    if (editor) editor.setDecorations(mark,range?[range]:[])
    if (!panel) return
    const state = doc && states.get(key(doc))
    const line = editor?.selection.active.line
    if (state && state===lastState) {
      panel.webview.postMessage({cursor:line,word})
      return
    }
    lastState = state
    panel.webview.postMessage({name:doc && path.basename(doc.fileName),line,state,failure,word})
  }
  function invalidate() {
    states.clear()
    diagnostics.clear()
    refresh()
  }
  const client = require('./client').start(config.get('python'),server,binary,root.toString(),state=>{
    const doc = docs.get(state.uri)
    if (!doc || doc.version !== state.version) return
    states.set(state.uri,state)
    diagnostics.set(doc.uri,state.diagnostics.map(d=>{
      const {start:a,end:b} = d.range
      return new v.Diagnostic(new v.Range(a.line,a.character,b.line,b.character),d.message,
        d.severity===1?v.DiagnosticSeverity.Error:v.DiagnosticSeverity.Warning)
    }))
    refresh()
  }, msg=>{
    failure = msg
    invalidate()
    win.showErrorMessage('Delta: '+msg)
  })
  function sync(doc,action) {
    const uri = key(doc)
    if (action==='didOpen') {
      if (doc.languageId!=='delta' || w.getWorkspaceFolder(doc.uri)?.uri.toString()!==root.toString()) return
      docs.set(uri,doc)
    } else if (!docs.has(uri)) return
    const textDocument = {uri,version:doc.version}
    const params = {textDocument}
    if (action==='didOpen') Object.assign(textDocument,{text:doc.getText(),languageId:'delta'})
    if (action==='didChange') params.contentChanges = [{text:doc.getText()}]
    if (action==='didClose') {
      docs.delete(uri)
      if (editor?.document===doc) editor = undefined
    }
    invalidate()
    client.send('textDocument/'+action,params)
  }
  function select(e) {
    if (!e) return
    if (editor && e!==editor) editor.setDecorations(mark,[])
    editor = docs.has(key(e.document)) ? e : undefined
    refresh()
  }
  function show() {
    if (panel) return panel.reveal(v.ViewColumn.Beside,true)
    const folder = v.Uri.file(context.asAbsolutePath('web'))
    panel = win.createWebviewPanel('delta.proofs','Delta · Proof State',
      {viewColumn:v.ViewColumn.Beside,preserveFocus:true},
      {enableScripts:true,localResourceRoots:[folder]})
    panel.onDidDispose(()=>{ panel = undefined })
    panel.webview.onDidReceiveMessage(msg=>{
      if (msg.ready) {
        lastState = undefined
        refresh()
      }
      if (editor && Number.isInteger(msg.line) && msg.line>=0 && msg.line<editor.document.lineCount) {
        const pos = new v.Position(msg.line,0)
        editor.selection = new v.Selection(pos,pos)
        editor.revealRange(new v.Range(pos,pos))
      }
    })
    const nonce = crypto.randomBytes(16).toString('hex')
    panel.webview.html = fs.readFileSync(path.join(folder.fsPath,'index.html'),'utf8')
      .replaceAll('NONCE',nonce)
      .replaceAll('ASSET/',panel.webview.asWebviewUri(folder).toString()+'/')
  }
  context.subscriptions.push(client,diagnostics,mark,
    {dispose(){panel?.dispose()}},
    v.commands.registerCommand('delta.showProof',show),
    w.onDidOpenTextDocument(d=>sync(d,'didOpen')),
    w.onDidChangeTextDocument(e=>{if(e.contentChanges.length) sync(e.document,'didChange')}),
    w.onDidSaveTextDocument(d=>sync(d,'didSave')),
    w.onDidCloseTextDocument(d=>sync(d,'didClose')),
    win.onDidChangeActiveTextEditor(select),
    win.onDidChangeTextEditorSelection(e=>{if(e.textEditor===editor) refresh()}),
    v.languages.registerHoverProvider('delta',{provideHover(d,p){
      const {word,range} = lookup(d,p)
      if (!word) return
      const md = new v.MarkdownString().appendText(word.text)
      if (word.rule) md.appendText(' · '+word.rule.label).appendCodeblock(word.rule.plain,'text')
      else md.appendCodeblock(word.detail,'delta')
      const text = states.get(key(d))?.lines[p.line]
      if (text) md.appendCodeblock(text,'delta')
      return new v.Hover(md,range)
    }}))
  for (const d of w.textDocuments) sync(d,'didOpen')
  select(win.activeTextEditor)
}
