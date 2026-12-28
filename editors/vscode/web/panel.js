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

function card(title,text,kind='') {
  const heading = document.createElement('h2'), content = document.createElement('pre')
  heading.textContent = title
  content.textContent = text
  content.className = kind
  info.append(heading,content)
}

function render({name,line,state,failure}) {
  find('#name').textContent = name || ''
  links.replaceChildren()
  info.replaceChildren()
  const problem = state?.diagnostics[0]
  statusLabel.dataset.type = failure || problem?.severity===1 ? 'bad' : problem ? 'warn' : state ? 'ok' : ''
  statusLabel.textContent = failure ? '连接失败' : !name ? '请选择 Delta 文件' :
    !state ? '核验中…' : !problem ? '✓ 核验通过' : problem.severity===1 ? '核验失败' : '未完成'
  if (failure) return card('服务消息',failure)
  if (!state) return
  const open = Object.keys(state.lines).filter(i=>state.lines[i].startsWith('Target in '))
  const rows = open.length ? open.map(Number) : problem ? [problem.range.start.line] : []
  for (const row of rows) {
    const button = document.createElement('button')
    button.textContent = '定位第 '+(row+1)+' 行'
    button.onclick = ()=>jump(row)
    links.append(button)
  }
  const here = state.lines[line]
  if (here && !open.includes(String(line))) card('第 '+(line+1)+' 行 · 已核验',here)
  if (open.length) {
    const row = open.includes(String(line)) ? line : Number(open[0])
    const [target,...rest] = state.lines[row].split('\n')
    card('第 '+(row+1)+' 行 · 证明目标',target)
    const facts = rest.filter(x=>/^\d+\. /.test(x))
    if (facts.length) card('可用前提',facts.join('\n'))
    for (const goal of rest.slice(facts.length)) {
      const split = goal.indexOf(' |- ')
      card(split<0?'待证项':goal.slice(0,split),split<0?goal:goal.slice(split+4),'goal')
    }
  } else if (problem) card('诊断',problem.message,'goal')
  else if (!here) card('第 '+(line+1)+' 行','将光标移到具体证明或编号步骤，查看已核验的结论。')
}

let current = {}, revision = 0, timer
function cursor() {
  render({...current,line:input.value.slice(0,input.selectionStart).split('\n').length-1})
}
async function request(load,id) {
  try {
    const response = await fetch('check',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(load?{}:{text:input.value})})
    if (!response.ok) throw Error('HTTP '+response.status)
    const result = await response.json()
    if (id!==revision) return
    current = result
    if (load && result.text!==undefined) {
      input.value = result.text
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
  timer = setTimeout(()=>request(load,id),load?0:240)
}
if (host) {
  window.addEventListener('message',event=>{
    if (Number.isInteger(event.data.cursor)) current.line = event.data.cursor
    else current = event.data
    render(current)
  })
  host.postMessage({ready:true})
} else {
  find('main').className = 'local'
  find('section').hidden = false
  input.oninput = ()=>update(false)
  input.onclick = input.onkeyup = input.onselect = cursor
  find('#reset').onclick = ()=>{if(confirm('放弃临时修改并从磁盘重新读取？')) update(true)}
  update(true)
}
