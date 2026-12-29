'use strict'
// Browser-only design controls. Imported text never becomes HTML or CSS.
;(()=>{
  const style=document.createElement('style')
  style.nonce=document.currentScript.nonce
  style.textContent=`
    #studio{position:fixed;inset:0 0 0 auto;width:min(340px,100vw);background:#17232f;color:#e6eef4;z-index:6;overflow:auto;padding:16px;font:13px/1.5 system-ui;border-left:1px solid #385063}
    #studio nav{gap:6px}#studio strong{margin-right:auto;font-size:16px}
    #studio summary{cursor:pointer;color:#85dfce;font-weight:bold;padding:10px 0}
    #studio details{border-top:1px solid #34495a;padding-bottom:8px}
    #studio label{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:7px 0}
    #studio input,#studio select,#studio textarea{accent-color:#6cdeca;min-width:0;max-width:175px;color:inherit;background:#0f1924;border:1px solid #435665;border-radius:5px;padding:4px}
    #studio input[type=color]{width:70px;height:28px;padding:1px}
    #studio textarea{height:100px;max-width:none;font:13px/1.5 monospace}
    #studio button{font-size:12px}#studio button.primary{background:#78dfcf;color:#102130}
    #studio #preview{position:sticky;top:0;background:#17232f;padding:6px 0;z-index:1}
    #studio .fields{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0}
    #sample{max-height:21vh;overflow:auto;margin:0}
    #studio small{display:block;font-size:12px}
    #notice{color:#9ae8dd}
    @media(min-width:960px){body.editing{margin-right:340px}}
    body.tuned{background:var(--bg);color:var(--ink)}
    .tuned header b{color:var(--accent)}
    .tuned main.local{grid-template-columns:var(--split) 1fr}
    .tuned main.flip section{order:2}
    .tuned main.flip{grid-template-columns:1fr var(--split)}
    .tuned main.stack{display:block}
    .tuned main.stack textarea{height:46vh}
    .tuned section,.tuned aside{padding:var(--gap)}
    .tuned #source textarea,.tuned #mirror{font:var(--size)/var(--leading) var(--font)}
    .tuned #highlight{background:var(--mark);opacity:.4}
    .tuned pre{border-radius:var(--radius);border-left-color:var(--accent)}
    .tuned pre.goal{border-color:#ffc574}
    .tuned aside pre{font-size:var(--bodySize);background:var(--card)}
    .tuned #tip,.tuned #sample{background:var(--pop);color:var(--popInk);padding:var(--pad);text-align:var(--align);font-size:var(--tipSize)}
    .tuned #tip{max-width:min(var(--width),92vw)}
    .tuned .inference{font-size:var(--mathSize)}
    @media(max-width:760px){.tuned main.local{display:block}}
  `
  document.head.append(style)
  function el(parent,tag,text,id) {
    const n=document.createElement(tag)
    if(id)n.id=id
    if(text)n.textContent=text
    parent.append(n)
    return n
  }
  const defaults={}, controls={}, validators={}
  let config={}, active='rule'
  const main=find('main'), studio=el(document.body,'div','','studio')
  studio.hidden=true
  const toggle=el(find('header'),'button','调整设计')
  function open(value) {
    studio.hidden=!value
    document.body.classList.toggle('editing',value)
    if(value) preview()
  }
  toggle.onclick=()=>open(true)
  const top=el(studio,'nav')
  el(top,'strong','界面设计')
  const save=el(top,'button','导出 JSON')
  save.className='primary'
  const load=el(top,'button','导入')
  el(top,'button','收起').onclick=()=>open(false)
  const notice=el(studio,'div','','notice')
  const pin=el(studio,'div','','preview')
  const picker=el(pin,'select')
  const sample=el(pin,'pre','','sample')
  const examples={
    rule:'rule MP($A:Fm,$B:Fm) { premise $A → $B; premise $A; conclude $B; }',
    axiom:'axiom K($A:Fm,$B:Fm): $A → ($B → $A);',
    guarded:'rule Gen($x:Name,$p:Fm) { where fresh($x,$p); premise $p; conclude ∀$x, $p; }',
    ident:'language L { Fm ::= ident::BigLetter; }'
  }
  const words={}
  for(const [key,src] of Object.entries(examples)) {
    const full=key==='ident'?src:'system Logic using L {\n'+src+'\n}'
    words[key]=deltaWords(full)(full.indexOf(key==='ident'?'ident':src.split(' ')[1].split('(')[0]))
  }
  for(const [key,name] of Object.entries({rule:'规则 MP',guarded:'含侧条件的规则',axiom:'公理 K',ident:'标识符类别',current:'光标所在词'}))
    picker.add(new Option('浮窗预览 · '+name,key))
  picker.onchange=()=>{active=picker.value;preview()}
  function preview() {
    sample.replaceChildren()
    const word=active==='current'?caret:words[active]
    if(word) format(sample,word,true)
    else sample.textContent='请在源码中点击一个词'
  }
  function group(name,expanded=false) {
    const g=el(studio,'details')
    g.open=expanded
    el(g,'summary',name)
    return g
  }
  function field(parent,key,label,value,options) {
    const row=el(parent,'label')
    const caption=el(row,'span',label)
    const range=typeof value==='number', multi=options==='multi'
    const control=el(row,multi?'textarea':Array.isArray(options)&&!range?'select':'input')
    if(multi)row.style.display='block'
    if(range) {
      const [min,max,step=1]=options
      Object.assign(control,{type:'range',min,max,step})
      validators[key]=x=>Number.isFinite(x)&&x>=min&&x<=max
    } else if(Array.isArray(options)) {
      for(const val of options)control.add(new Option(val,val))
      validators[key]=x=>options.includes(x)
    } else if(value.startsWith('#')) {
      control.type='color'
      validators[key]=x=>typeof x==='string'&&/^#[\da-f]{6}$/i.test(x)
    } else validators[key]=x=>typeof x==='string'&&x.length<=2000
    control.name=key
    defaults[key]=config[key]=value
    controls[key]=()=>{
      control.value=config[key]
      caption.textContent=label+(range?' · '+config[key]:'')
    }
    control.oninput=()=>{
      config[key]=range?Number(control.value):control.value.slice(0,2000)
      if(range)controls[key]()
      notice.textContent=''
      apply()
    }
  }
  const layout=group('布局与字体',true)
  field(layout,'layout','排列','源码在左',['源码在左','源码在右','上下排列'])
  field(layout,'split','源码占比 %',60,[30,80])
  field(layout,'gap','区域边距',20,[4,44])
  field(layout,'font','代码字体','Consolas',['Consolas','monospace','Courier New','Cascadia Code'])
  field(layout,'size','代码字号',14,[11,28])
  field(layout,'leading','行高',1.65,[1.1,2.4,.05])
  field(layout,'bodySize','卡片字号',14,[11,26])
  field(layout,'radius','圆角',4,[0,24])
  const colors=group('颜色')
  for(const [k,n,c] of [['bg','页面','#101923'],['ink','文字','#e0e9ef'],['card','证明卡片','#182330'],['accent','强调色','#6cdeca'],['mark','词条高亮','#55cbbb'],['pop','浮窗背景','#203343'],['popInk','浮窗文字','#edf8fa']])
    field(colors,k,n,c)
  const hover=group('悬停与公式',true)
  field(hover,'delay','延迟 ms',350,[0,1500,50])
  field(hover,'width','最大宽度',470,[220,900,10])
  field(hover,'pad','内边距',14,[2,36])
  field(hover,'tipSize','文字字号',14,[11,26])
  field(hover,'mathSize','公式字号',18,[12,38])
  field(hover,'align','对齐','左对齐',['左对齐','居中','右对齐'])
  const templates=group('提示内容与顺序',true)
  el(templates,'small','先点击下方模板，再点字段插入。可自由换行、增删文字或更改顺序。')
  const fields=el(templates,'div')
  fields.className='fields'
  field(templates,'rule','规则浮窗','{label}{formula}','multi')
  field(templates,'axiom','公理浮窗','{label}{formula}','multi')
  field(templates,'other','其他词条浮窗','{word} · {detail}','multi')
  field(templates,'panel','证明面板中的词条','{label}{formula}','multi')
  let selected=find('#studio textarea')
  for(const area of templates.querySelectorAll('textarea'))area.onfocus=()=>{selected=area}
  const labels={word:'词名',kind:'类别',owner:'所属系统或语言',line:'行号',label:'摘要',source:'声明原文',
    detail:'完整提示',formula:'推理式',premises:'前提',conclusion:'结论',conditions:'侧条件'}
  for(const [key,label] of Object.entries(labels)){
    el(fields,'button',label).onclick=()=>{
      selected.setRangeText('{'+key+'}',selected.selectionStart,selected.selectionEnd,'end')
      selected.focus()
      selected.oninput()
    }
  }
  const copy=group('页面文字')
  field(copy,'brand','标题','Δ DELTA')
  field(copy,'reset','重读按钮','从磁盘重读')
  field(copy,'note','编辑提示','临时编辑 · 不写回文件')
  field(copy,'goal','目标标题','证明目标')
  field(copy,'facts','前提标题','可用前提')
  field(copy,'help','空白行提示','将光标移到具体证明或编号步骤，查看已核验的结论。','multi')
  el(studio,'small','临时设计，刷新前请导出。配置仅含样式和自定义文字，不包含源码或证明状态。')
  const reset=el(studio,'button','恢复默认设计')
  const file=el(studio,'input')
  file.type='file'
  file.accept='.json'
  file.hidden=true
  function format(node,word,hover) {
    const key=!hover?'panel':!word.rule?'other':word.kind==='公理'?'axiom':'rule'
    const values={word:word.text,kind:word.kind,owner:word.owner,line:word.row,
      premises:word.rule?.premises,conclusion:word.rule?.conclusion,conditions:word.rule?.conditions,
      label:word.rule?.label||word.detail,source:word.snippet,detail:word.detail}
    for(const part of config[key].split(/(\{[a-z]+\})/g)) {
      if(part==='{label}' && word.rule) showRuleTitle(node,word.rule)
      else if(part==='{formula}') {
        if(word.rule) showMath(node,word.rule)
      } else {
        const k=part.slice(1,-1)
        node.append(part.startsWith('{')&&part.endsWith('}')&&Object.hasOwn(values,k)?String(values[k]??''):part)
      }
    }
  }
  function apply() {
    const body=document.body
    body.classList.add('tuned')
    main.classList.toggle('flip',config.layout==='源码在右')
    main.classList.toggle('stack',config.layout==='上下排列')
    for(const key of ['size','bodySize','gap','radius','tipSize','mathSize','pad','width'])
      body.style.setProperty('--'+key,config[key]+'px')
    for(const key of ['bg','ink','card','accent','mark','pop','popInk','leading'])
      body.style.setProperty('--'+key,config[key])
    body.style.setProperty('--font',config.font+',monospace')
    body.style.setProperty('--split',config.split+'%')
    body.style.setProperty('--align',({'左对齐':'left','居中':'center','右对齐':'right'})[config.align])
    find('header b').textContent=config.brand
    find('#reset').textContent=config.reset
    find('section small').textContent=config.note
    cursor()
    preview()
  }
  function restore(values) {
    config={...defaults,...values}
    for(const update of Object.values(controls))update()
    apply()
  }
  reset.onclick=()=>{if(confirm('恢复默认设计？'))restore({})}
  save.onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'delta-panel/1',settings:config},null,2)],{type:'application/json'}))
    a.download='delta-panel.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),2000)
  }
  load.onclick=()=>file.click()
  file.onchange=async()=>{
    try {
      const data=file.files[0]
      if(!data||data.size>100000)throw Error()
      const {format,settings}=JSON.parse(await data.text())
      if(format!=='delta-panel/1'||!settings||typeof settings!=='object'||Array.isArray(settings))throw Error()
      for(const [key,value] of Object.entries(settings))
        if(!Object.hasOwn(validators,key)||!validators[key](value))throw Error()
      restore(settings)
      notice.textContent='已应用配置'
    } catch {notice.textContent='配置格式或字段无效，未导入'}
    file.value=''
  }
  window.designer={format,delay:()=>config.delay,label:key=>config[key],preview}
  restore({})
})()
