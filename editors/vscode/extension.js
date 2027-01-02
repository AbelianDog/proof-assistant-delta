const v = require('vscode')
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const DeltaManual = require('./web/manual')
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
  const sessions=new Map(), versions=new Map()
  let serial=0
  const passed=win.createTextEditorDecorationType({isWholeLine:true,backgroundColor:'#20bb7728'})
  const failed=win.createTextEditorDecorationType({isWholeLine:true,backgroundColor:'#ed48483d'})
  const painted=new WeakMap()
  function paint(e,view) {
    const id=[e.document.version,view?.passed,view?.error].join('/')
    if (painted.get(e)===id) return
    painted.set(e,id)
    e.setDecorations(passed,view?.passed?[new v.Range(0,0,view.passed-1,0)]:[])
    e.setDecorations(failed,view?.error?[new v.Range(view.error-1,0,view.error-1,0)]:[])
  }
  const imports=new Map()
  const indexes = new WeakMap()
  const mark = v.window.createTextEditorDecorationType({
    backgroundColor:new v.ThemeColor('editor.wordHighlightStrongBackground'),
    borderRadius:'3px'
  })
  function lookup(doc,pos,caret=false) {
    let index = indexes.get(doc)
    if (index?.version!==doc.version) {
      index = {version:doc.version,inspect:deltaWords(doc.getText(),imports.get(key(doc)),null,states.get(key(doc))?.grammars)}
      indexes.set(doc,index)
    }
    const word = index.inspect(doc.offsetAt(pos),caret)
    if (!word) return {}
    return {word,range:new v.Range(doc.positionAt(word.start),doc.positionAt(word.end))}
  }
  function refresh() {
    const doc = editor?.document
    const {range} = doc ? lookup(doc,editor.selection.active,true) : {}
    if (editor) editor.setDecorations(mark,range?[range]:[])
    const state = doc && states.get(key(doc))
    const position=doc && sessions.get(key(doc))?.view(state)
    if (editor) paint(editor,position)
    if (!panel) return
    const line = editor?.selection.active.line
    if (state && state===lastState) {
      panel.webview.postMessage({cursor:line})
      return
    }
    lastState = state
    const grammar=doc && position?.passed===position?.limit && position?.passed
      ? indexes.get(doc)?.inspect.atLine(position.limit) : undefined
    panel.webview.postMessage({grammar,source:doc?.getText(),name:doc && path.basename(doc.fileName),line,state,failure,position})
  }
  function invalidate() {
    states.clear()
    diagnostics.clear()
    refresh()
  }
  const client = require('./client').start(config.get('python'),server,binary,root.toString(),state=>{
    const doc = docs.get(state.uri)
    if (!doc || versions.get(state.uri) !== state.version) return
    if (state.imports && !deltaWords.sameSources(imports.get(state.uri),state.imports)) {
      imports.set(state.uri,state.imports)
      indexes.delete(doc)
    }
    if(state.grammars||states.get(state.uri)?.grammars)indexes.delete(doc)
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
    if (action==='didOpen') sessions.set(uri,new DeltaManual(doc.getText()))
    const session=sessions.get(uri)
    if (session && action==='didChange') session.edit(doc.getText())
    const textDocument = {uri,version:++serial}
    versions.set(uri,serial)
    if (session) textDocument.deltaLines=session.limit
    const params = {textDocument}
    if (action==='didOpen') Object.assign(textDocument,{text:doc.getText(),languageId:'delta'})
    if (action==='didChange') params.contentChanges = [{text:doc.getText()}]
    if (action==='didClose') {
      sessions.delete(uri)
      versions.delete(uri)
      imports.delete(uri)
      docs.delete(uri)
      if (editor?.document===doc) editor = undefined
    }
    invalidate()
    client.send('textDocument/'+action,params)
  }
  function select(e) {
    if (!e) return
    if (editor && e!==editor) {editor.setDecorations(mark,[]);paint(editor)}
    editor = docs.has(key(e.document)) ? e : undefined
    refresh()
  }
  function control(action) {
    if (!editor) return
    const doc=editor.document, uri=key(doc)
    const session=sessions.get(uri)
    if (!session) return
    session.move(action,editor.selection.active.line,states.get(uri))
    if (session.limit && action!=='to') editor.revealRange(doc.lineAt(session.limit-1).range)
    sync(doc,'didChange')
  }
  function show() {
    if (panel) return panel.reveal(v.ViewColumn.Beside,true)
    const folder = v.Uri.file(context.asAbsolutePath('web'))
    panel = win.createWebviewPanel('delta.proofs','Delta · Proof State',
      {viewColumn:v.ViewColumn.Beside,preserveFocus:true},
      {enableScripts:true,localResourceRoots:[folder]})
    panel.onDidDispose(()=>{panel=undefined})
    panel.webview.onDidReceiveMessage(msg=>{
      if (msg.action) return control(msg.action)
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
  context.subscriptions.push(client,diagnostics,mark,passed,failed,
    {dispose(){panel?.dispose()}},
    v.commands.registerCommand('delta.showProof',show),
    ...['back','next'].map(action=>v.commands.registerCommand('delta.'+action,()=>{
      if (!panel) show()
      control(action)
    })),
    w.onDidOpenTextDocument(d=>sync(d,'didOpen')),
    w.onDidChangeTextDocument(e=>{if(e.contentChanges.length) sync(e.document,'didChange')}),
    w.onDidSaveTextDocument(d=>sync(d,'didSave')),
    w.onDidCloseTextDocument(d=>sync(d,'didClose')),
    win.onDidChangeActiveTextEditor(select),
    win.onDidChangeTextEditorSelection(e=>{if(e.textEditor===editor) refresh()}),
    v.languages.registerHoverProvider('delta',{provideHover(d,p){
      const {word,range} = lookup(d,p)
      if (!word) return
      const md = new v.MarkdownString()
      if(word.code){
        const fence='\x60'.repeat(1+Math.max(0,...(word.code.match(/\x60+/g)||[]).map(s=>s.length)))
        md.appendMarkdown(fence+' '+word.code+' '+fence+'\n\n')
        md.appendCodeblock(word.detail,'delta')
        return new v.Hover(md,range)
      }
      const light=[v.ColorThemeKind.Light,v.ColorThemeKind.HighContrastLight].includes(win.activeColorTheme.kind)
      const math=require('./math')
      if(word.production){
        const cards=math.cards(word.production,light).map(({image,plain})=>{
          const card=new v.MarkdownString()
          return image?card.appendMarkdown(image):card.appendText(plain)
        })
        if(word.definition){
          md.appendMarkdown(word.production.laws?'**System** ':'**Language** ')
          cards.unshift(md.appendText(word.text))
        }
        return new v.Hover(cards,range)
      }
      if(word.alias) {
        for(const part of word.alias) {
          if(part.math) math.inline(md,part.text,light,part.text)
          else md.appendText(part.text)
        }
        return new v.Hover(md,range)
      }
      if(word.rule?.label){
        const split=word.rule.label.lastIndexOf(' ')
        md.appendMarkdown('**'+word.rule.label.slice(0,split)+'** ')
        md.appendText(word.rule.label.slice(split+1))
      }else if(!word.rule)md.appendText(word.text)
      if (word.rule) {
        math.block(md,word.rule.tex,light,word.rule.plain)
        md.appendMarkdown('\n\n')
        if(word.rule.note) md.appendText(word.rule.note)
      }
      else md.appendCodeblock(word.detail,'delta')
      if(word.kind==='翻译源式')return new v.Hover(md,range)
      const text = states.get(key(d))?.lines[p.line]
      if (text) md.appendCodeblock(text,'delta')
      return new v.Hover(md,range)
    }}))
  for (const d of w.textDocuments) sync(d,'didOpen')
  select(win.activeTextEditor)
}
