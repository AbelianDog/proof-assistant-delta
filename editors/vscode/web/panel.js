'use strict'
const find = selector => document.querySelector(selector)
const statusLabel = find('#status'), info = find('#info'), links = find('#links')
const host = typeof acquireVsCodeApi === 'function' ? acquireVsCodeApi() : null
const input = find('textarea')

function jump(line) {
  if (host) return host.postMessage({line})
  const offset = input.value.split('\n').slice(0,line).reduce((n,s)=>n+s.length+1,0)
  input.focus()
  input.setSelectionRange(offset,offset)
  input.scrollTop = Math.max(0,(line-3)*parseFloat(getComputedStyle(input).lineHeight))
  cursor()
}

function card(title,text,kind='',system) {
  const heading = document.createElement('h2'), content = document.createElement('pre')
  heading.textContent = title
  if(!system||!inspect?.formula||text.length>16000)content.textContent=text
  else for(const [i,line] of text.split('\n').entries()){
    if(i)content.append('\n')
    const prefix=line.match(/^(?:(?:Target|Checked) in [\w.]+:\s*|\d+(?:\.\d+)?\.?\s+)/)?.[0]||''
    const expr=line.slice(prefix.length)
    try{
      const formula=inspect.formula(system,expr)
      if(!formula){content.append(line);continue}
      const span=document.createElement('span')
      katex.render(formula,span,{output:'mathml',trust:false,strict:'ignore',maxExpand:300,maxSize:20})
      span.title=expr
      content.append(prefix,span)
    }catch{content.append(line)}
  }
  content.className = kind
  info.append(heading,content)
}

function grammarTable(node,{rows,laws},interactive){
  if(laws?.length===0||rows?.length===0)return
  const grid=document.createElement('div')
  grid.className='grammar'
  node.append(grid)
  function span(parent,cls=''){
    const el=document.createElement('span')
    el.className=cls
    parent.append(el)
    return el
  }
  function symbol(parent,p){
    const el=span(parent)
    try{katex.render(p.tex,el,{output:'mathml',trust:false,strict:'ignore',maxExpand:300,maxSize:20})}
    catch{el.textContent=p.tex}
    if(interactive&&p.sort){
      el.className='grammar-symbol'
      el.tabIndex=0
      el.title=p.key+': '+p.sort
      el.setAttribute('aria-label',el.title)
      el.onmouseenter=el.onfocus=()=>{hint.textContent=el.title}
      el.onmouseleave=el.onblur=()=>{hint.textContent=''}
    }
  }
  if(laws){
    grid.classList.add('laws')
    for(const law of laws){
      span(grid,'grammar-sort').textContent=law.name
      symbol(grid,law)
    }
    return
  }
  for(const row of rows){
    span(grid,'grammar-sort').textContent=row.sort
    const names=span(grid)
    row.names.forEach((p,i)=>{if(i)names.append(', ');symbol(names,p)})
    span(grid).textContent='::='
    const rhs=span(grid,'grammar-rhs')
    row.choices.forEach((parts,i)=>{
      const arm=span(rhs)
      if(i)arm.append('∣ ')
      parts.forEach(p=>symbol(arm,p))
    })
  }
  const hint=interactive?span(node,'grammar-hint'):null
}
function showWord(node,word,hover=false) {
  if(word.production){
    if(word.definition)showRuleTitle(node,{label:(word.production.laws?'System ':'Language ')+word.text})
    grammarTable(node,word.production,false)
    return
  }
  node.classList.toggle("rule-card",!!word.rule)
  if(word.code){
    const code=document.createElement('code')
    code.textContent=word.code
    node.append(code,'\n'+word.detail)
    return
  }
  if(word.alias) {
    for(const part of word.alias) {
      if(!part.math) node.append(part.text)
      else {
        const span=document.createElement('span')
        try {katex.render(part.text,span,{output:'mathml',trust:false,strict:'ignore',maxExpand:300,maxSize:20})} catch {span.textContent=part.text}
        node.append(span)
      }
    }
    return
  }
  if (word.definition) {
    showRuleTitle(node,{label:(word.kind==='系统'?'System ':'Language ')+word.text})
    node.append('\n\n'+word.detail)
    return
  }
  if (window.designer) return window.designer.format(node,word,hover)
  if (hover && !word.rule) node.append(word.text+' · ')
  if (!word.rule) { node.append(word.detail); return }
  if(word.rule.label)showRuleTitle(node,word.rule)
  showMath(node,word.rule)
}
function showRuleTitle(node,rule) {
  const title=document.createElement('span')
  title.className='rule-title'
  const kind=document.createElement('strong')
  const parts=rule.label.split(' ')
  const name=parts.pop()
  kind.textContent=parts.join(' ')
  title.append(kind,' ',name)
  node.append(title)
}
function showMath(node,rule) {
  const math=document.createElement('span')
  math.className='inference'
  try {
    katex.render(rule.tex,math,{output:'mathml',trust:false,strict:'ignore'})
  } catch {
    math.textContent=rule.plain
  }
  node.append(math)
  if (rule.note) {
    const note=document.createElement('small')
    note.textContent=rule.note
    node.append(note)
  }
}
let manual
function controls(view) {
  find('#position').textContent=view?.limit?'已提交至第 '+view.limit+' 行':'尚未运行'
  if (host) return
  const style=getComputedStyle(input)
  const y=n=>parseFloat(style.paddingTop)+n*parseFloat(style.lineHeight)-input.scrollTop
  const bands=[]
  if (view?.passed) bands.push('linear-gradient(#20bb7728 0 '+y(view.passed)+'px,transparent 0)')
  if (view?.error) bands.push('linear-gradient(transparent 0 '+y(view.error-1)+'px,#ed48483d 0 '+y(view.error)+'px,transparent 0)')
  input.style.backgroundImage=bands.join(',')
}
function render({name,line,state,failure,position,grammar}) {
  const view=host?position:manual?.view(state)
  controls(view)
  if (view) line=Math.max(0,(view.error||view.limit)-1)
  find('#name').textContent = name || ''
  links.replaceChildren()
  info.replaceChildren()
  const problem = state?.diagnostics[0]
  statusLabel.dataset.type = failure || problem?.severity===1 ? 'bad' : problem || state?.checking ? 'warn' : state ? 'ok' : ''
  statusLabel.textContent = failure ? '连接失败' : !name ? '请选择 Delta 文件' :
    !state ? '核验中…' : state.checking ? '已核验至第 '+state.checking+' 行，继续检查中…' : !problem ? '✓ 核验通过' : problem.severity===1 ? '核验失败' : '未完成'
  if (view && !failure && !view.limit) {
    statusLabel.textContent='手动模式'
    return card('尚未运行','点击“下一步”开始核验。')
  }
  if (view && state && !problem && !state.checking) statusLabel.textContent='✓ 已核验至第 '+view.passed+' 行'
  if (failure) return card('服务消息',failure)
  if (!state) return
  if (view?.passed && view.passed===view.limit && !problem && !state.checking) {
    const decl=host?grammar:inspect?.atLine(view.limit)
    if(decl){
      card((decl.laws?'System ':'Language ')+decl.name,'')
      grammarTable(info.lastElementChild,decl,true)
      return
    }
  }
  if (view && !problem && !state.checking && !state.lines[line] && !Object.values(state.proofs||{}).some(p=>p.end===line)) return card('当前位置','已核验至第 '+view.limit+' 行。点击“下一步”继续。')
  const open = Object.keys(state.lines).filter(i=>state.lines[i].startsWith('Target in '))
  const rows = open.length ? open.map(Number) : problem ? [problem.range.start.line] : []
  for (const row of rows) {
    const button = document.createElement('button')
    button.textContent = '定位第 '+(row+1)+' 行'
    button.onclick = ()=>jump(row)
    links.append(button)
  }
  const here = state.lines[line]
  const sequence=Object.entries(state.proofs||{}).reverse().find(([start,p])=>start<=line && (line<=p.end || (state.checking && p.end===state.checking-1)))
  const label=state.lines[open[0]]||state.lines[sequence?.[0]]||here||''
  const system=label.match(/^(?:Target|Checked) in ([\w.]+)/)?.[1]||
    label.match(/^([\w.]+)\.\w+(?: |$)/)?.[1]
  const formulas=(title,text,kind)=>card(title,text,kind,system)
  const beforeOpen = sequence && open.length && line < Number(open[0])
  if (open.length) {
    const row = open.includes(String(line)) ? line : Number(open[0])
    const rest = state.lines[row].split('\n').slice(1).filter(x=>!/^\d+\. /.test(x))
    for (const goal of rest) {
      const split = goal.indexOf(' |- ')
      formulas(split<0?'待证项':goal.slice(0,split),split<0?goal:goal.slice(split+4),'goal')
    }
  }
  if (sequence) {
    const [start,proof]=sequence
    const name=state.lines[start].split(' : ')[0]
    const count=proof.rows?.filter(row=>row<=line).length
    const steps=proof.rows && Number(start)!==line ?
      proof.steps.filter(s=>parseInt(s,10)<=count) : proof.steps
    if (proof.rows && (state.checking || line<proof.end || (problem && problem.range.start.line<=proof.end)) && (!open.length || beforeOpen))
      formulas('证明目标',state.lines[start].split(' : ').slice(1).join(' : '))
    if (steps.length) formulas(/^(Checked|Target) in /.test(name)?'已核验的步骤':name+' · 形式证明',steps.join('\n'))
  } else if (here && !open.includes(String(line))) card('第 '+(line+1)+' 行 · 已核验',here)
  if (beforeOpen) return
  if (open.length) {
    const row = open.includes(String(line)) ? line : Number(open[0])
    const [target,...rest] = state.lines[row].split('\n')
    formulas('第 '+(row+1)+' 行 · '+(window.designer?.label('goal')??'证明目标'),target)
    const facts = rest.filter(x=>/^\d+\. /.test(x))
    if (facts.length) formulas(window.designer?.label('facts')??'可用前提',facts.join('\n'))
  } else if (problem) card('诊断',problem.message,'goal')
  else if (!here && !sequence) card('第 '+(line+1)+' 行',window.designer?.label('help')??'将光标移到具体证明或编号步骤，查看已核验的结论。')
}

let current = {}, revision = 0, timer
const mirror = find('#mirror'), highlight = find('#highlight'), tip = find('#tip')
let sources=[], models, inspect, caret, hoverTimer
function mark(word,event) {
  clearTimeout(hoverTimer)
  highlight.hidden = tip.hidden = true
  highlight.replaceChildren()
  if (!word) return
  const range = document.createRange()
  range.setStart(mirror.firstChild,word.start)
  range.setEnd(mirror.firstChild,word.end)
  const box = range.getBoundingClientRect(), area = input.getBoundingClientRect()
  if (event && (event.clientX<box.left || event.clientX>box.right ||
      event.clientY<box.top || event.clientY>box.bottom)) return
  const x = Math.max(area.left,box.left), y = Math.max(area.top,box.top)
  const w = Math.min(area.left+input.clientWidth,box.right)-x
  const h = Math.min(area.top+input.clientHeight,box.bottom)-y
  if (w<=0 || h<=0) return
  Object.assign(highlight.style,{left:x-area.left+'px',top:y-area.top+'px',width:w+'px',height:h+'px'})
  // Keep the rest of each line unmarked for multi-line quotations.
  const rects=Array.from(range.getClientRects())
  highlight.style.backgroundColor=rects.length>1?'transparent':''
  if(rects.length>1){
    for(const rect of rects){
      const part=document.createElement('span')
      Object.assign(part.style,{position:'absolute',backgroundColor:'#55cbbb45',
        left:(rect.left-x)+'px',top:(rect.top-y)+'px',width:rect.width+'px',height:rect.height+'px'})
      highlight.append(part)
    }
  }
  highlight.hidden = false
  if (event) {
    tip.replaceChildren()
    showWord(tip,word,true)
    tip.hidden = false
    tip.style.left = Math.max(4,Math.min(box.left,innerWidth-tip.offsetWidth-10))+'px'
    tip.style.top = (box.bottom+tip.offsetHeight+8<innerHeight ? box.bottom+5 :
      Math.max(4,box.top-tip.offsetHeight-5))+'px'
  }
}
function cursor() {
  if (current.state?.imports && !deltaWords.sameSources(sources,current.state.imports)) {
    sources=current.state.imports
    inspect=undefined
  }
  if(models!==current.state?.grammars){models=current.state?.grammars;inspect=undefined}
  if (mirror.textContent!==input.value || !inspect) {
    mirror.textContent = input.value
    inspect = deltaWords(input.value,sources,null,models)
  }
  const offset = input.selectionDirection==='backward'?input.selectionStart:input.selectionEnd
  caret = inspect(offset,true)
  window.designer?.preview()
  mark(caret)
  render({...current,line:input.value.slice(0,offset).split('\n').length-1})
}
async function request(load,id) {
  try {
    const response = await fetch('check',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(load?{loadOnly:true}:{text:manual.source(),stream:true})})
    if (!response.ok) throw Error('HTTP '+response.status)
    if (response.headers.get('Content-Type')?.includes('ndjson')) {
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
      let buffer = ''
      while (true) {
        const {done,value} = await reader.read()
        if (id!==revision) return reader.cancel()
        if (done) break
        buffer += value
        const frames = buffer.split('\n')
        buffer = frames.pop()
        if (frames.length) {
          for (const raw of frames) {
            current = JSON.parse(raw)
            if (load && current.text!==undefined) {
              input.value = current.text
              input.setSelectionRange(0,0)
              input.scrollTop = 0
              input.disabled = false
            }
          }
          cursor()
        }
      }
      if ((!current.state && !current.failure) || current.state?.checking || buffer) throw Error('Incomplete response')
      return
    }
    const result = await response.json()
    if (id!==revision) return
    current = result
    if (load && result.text!==undefined) {
      input.value = result.text
      manual=new DeltaManual(input.value)
      sources=result.imports||[]
      inspect=undefined
      input.setSelectionRange(0,0)
      input.scrollTop = 0
    }
  } catch(e) {
    if (id!==revision) return
    current = {failure:String(e)}
  }
  input.disabled = false
  cursor()
}
function update(load) {
  clearTimeout(timer)
  const id = ++revision
  input.disabled = load
  current = {name:current.name || 'Delta'}
  cursor()
  if (!load && manual && !manual.limit) return
  timer = setTimeout(()=>request(load,id),0)
}
find('#controls').onclick = e=>control(e.target.dataset.action)
window.addEventListener('keydown',e=>{
  if (!e.ctrlKey || e.shiftKey || e.altKey || e.metaKey || !['ArrowUp','ArrowDown'].includes(e.key)) return
  if (!host && e.target.closest('#studio')) return
  e.preventDefault()
  control(e.key==='ArrowUp'?'back':'next')
})
function control(action) {
  if (!action) return
  if (host) return host.postMessage({action})
  if (input.disabled || !manual) return
  manual.move(action,input.value.slice(0,input.selectionStart).split('\n').length-1,current.state)
  if (manual.limit && action!=='to') {
    const height=parseFloat(getComputedStyle(input).lineHeight)
    const bottom=manual.limit*height+14
    if (bottom>input.scrollTop+input.clientHeight || bottom-height<input.scrollTop)
      input.scrollTop=Math.max(0,bottom-input.clientHeight/2)
  }
  update(false)
}
if (host) {
  window.addEventListener('message',event=>{
    if (Number.isInteger(event.data.cursor)) {
      current.line = event.data.cursor
    }
    else {
      current = event.data
      inspect=current.source?deltaWords(current.source,current.state?.imports||[],null,current.state?.grammars):undefined
    }
    render(current)
  })
  host.postMessage({ready:true})
} else {
  find('main').className = 'local'
  find('section').hidden = false
  input.onkeydown = e=>{
    if (e.isComposing || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented) return
    if (!['Enter','Backspace','(',')','[',']','{','}'].includes(e.key)) return
    const edit=DeltaManual.editKey(input.value,input.selectionStart,input.selectionEnd,e.key)
    if (!edit) return
    e.preventDefault()
    if (edit.insert!==undefined) {
      input.setSelectionRange(edit.start,edit.end)
      // Keep browser undo history when the native editing command is available.
      if (!document.execCommand?.(edit.insert?'insertText':'delete',false,edit.insert)) {
        input.setRangeText(edit.insert,edit.start,edit.end,'end')
        input.dispatchEvent(new Event('input',{bubbles:true}))
      }
    }
    input.setSelectionRange(edit.caret,edit.anchor??edit.caret)
  }
  input.oninput = ()=>{
    if (manual) {
      const prefix=manual.source()
      manual.edit(input.value)
      if (manual.source()===prefix) return cursor()
    }
    update(false)
  }
  input.onmousemove = event=>{
    clearTimeout(hoverTimer)
    if (event.buttons || !inspect) return
    const word=pointerWord(event)
    if (!tip.hidden && word && tip.dataset.offset===String(word.start)) return
    mark(caret)
    if (!word) return
    hoverTimer=setTimeout(()=>{
      tip.dataset.offset=String(word.start)
      mark(word,event)
    },window.designer?.delay()??350)
  }
  function pointerWord(event) {
    mirror.classList.add('probe')
    const p = document.caretPositionFromPoint?.(event.clientX,event.clientY)
    const r = p ? null : document.caretRangeFromPoint?.(event.clientX,event.clientY)
    mirror.classList.remove('probe')
    const offset = (p?.offsetNode || r?.startContainer)===mirror.firstChild ?
      (p?.offset ?? r?.startOffset) : -1
    return inspect(offset,true)
  }
  input.onmouseleave = ()=>mark(caret)
  input.onscroll = ()=>{
    controls(manual?.view(current.state))
    mirror.scrollTop = input.scrollTop
    mirror.scrollLeft = input.scrollLeft
    mark(caret)
  }
  new ResizeObserver(()=>{
    mirror.style.width = input.clientWidth+2+'px'
    mirror.style.height = input.clientHeight+2+'px'
    input.onscroll()
  }).observe(input)
  input.onclick = input.onkeyup = input.onselect = cursor
  find('#reset').onclick = ()=>{if(confirm('放弃临时修改并从磁盘重新读取？')) {manual=undefined; update(true)}}
  update(true)
}
