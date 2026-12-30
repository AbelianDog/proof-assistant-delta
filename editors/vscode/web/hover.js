'use strict'
;(()=>{
const $=id=>document.getElementById(id)
function add(parent,tag,text,cls){
  const e=document.createElement(tag)
  if(text!=null)e.textContent=text
  if(cls)e.className=cls
  parent.append(e)
  return e
}
const samples=[]
let group='推理'
const quantifier=[{file:'formulas.delta',text:'language L { F ::= "forall" V F as All binder display "$\\forall$"; }'}]
function example(name,src,imports=[],state=''){
  samples.push({name,group,src,imports,state})
}
example('规则 · 多前提','system Logic using L {\n  rule «MP»($p:F,$q:F) {\n    premise $p -> $q;\n    premise $p;\n    conclude $q;\n  }\n}')
example('规则 · 侧条件','rule «Dist»($x:V,$p:F,$q:F) {\n  where fresh($x,$p);\n  premise $p -> $q;\n  conclude $p -> (forall $x, $q);\n}',quantifier)
example('规则 · 仅侧条件','rule «Spec» { where instance($x,$t,$p,$q); conclude (forall $x, $p) -> $q; }',quantifier)
example('公理 · 无参数','system PC using L { axiom «Given»: P; }')
example('公理 · 参数','system PA using L {\n  abbr nat = Zero | S;\n  axiom «AddZero»($a:Term): $a + Zero = $a;\n}')
example('引理模式 · 缩进前提','lemma schema «Apply»($p:F,$q:F,$r:F) in Logic : $p -> $r :=\n    premise $p -> ($q -> $r)\n    premise $q\n    $p -> $r by MP (MP Compose 1) (MP K 2)')
for(const [k,n] of [['theorem','定理'],['lemma','引理'],['proposition','命题']]){
  example(n,k+' «Identity» in PC : A -> A := PC.Id',[],'PC.Identity : A -> A')
  example(n+'模式 · 无前提',k+' schema «Id»($p:F) in PC : $p -> $p := PC.Self')
  example(n+'模式 · 有前提',k+' schema «Chain»($p:F,$q:F,$r:F) in PC : $p -> $r :=\n    premise $p -> $q\n    premise $q -> $r\n    $p -> $r by Cut 1 2')
}
example('上下文代换 · 附注','proof schema «Forward»($a:T,$b:T,$u:F,$v:F) in FOL : $v {\n  1. premise $a = $b;\n  2. premise $u;\n  3. $v by proof FOL.Rewrite from 1,2 with $x := slot, $p via context($u,$v,$a,$b,slot);\n}')
example('跨文件 · 限定名','A by «Logic.Init»',[{file:'logic.delta',text:'system Logic using L { axiom Init: A; }'}])
example('旧版 proof','proof «Demo» in PC : A := Given;')
group='声明'
example('一阶逻辑','language «FirstOrder» extends Terms {\n  Fm ::= P(Term) | Term "=" Term as Eq non 50 | Bot\n       | Fm "->" Fm as Imp right 20 | "forall" Var Fm as All binder;\n}',[{file:'terms.delta',text:'language Terms { Var ::= ident::SmallLetter; Term ::= Var | c | f(Term); }'}])
samples.at(-1).title='一阶逻辑'
const lang='language Logic { F ::= Atom | F "->" F as Imp right 20; }'
for(const [name,text] of [
 ['语言 · BNF','language «Logic» {\n  F ::= ident::BigLetter | "~" F as Neg prefix 40\n      | F "->" F as Imp right 20;\n}'],['语言 · 完整定义','language Base { F ::= ident::BigLetter; }\nlanguage PC extends Base { F += Bot | F "->" F as Imp right 20; }\nlanguage «Modal» extends PC { F += "box" F as Box prefix 40; }'],
 ['系统','system «PC» using Logic {\n  derive F;\n  axiom K($p:F,$q:F): $p -> ($q -> $p);\n  rule MP($p:F,$q:F) {\n    premise $p;\n    premise $p -> $q;\n    conclude $q;\n  }\n}'],['继承系统','system Eq using L { axiom Refl($a:Term): $a = $a; }\nsystem «Sum» extends Eq { axiom AddZero($a:Term): $a + 0 = $a; }'],
 ['句法范畴',lang.replace('F ::=','«F» ::=')],['构造子',lang.replace('Imp','«Imp»')],
 ['参数','axiom Id(«$p»:F): $p -> $p;'],['表达式 · 声明位置','expr «$p»:F = Atom;'],['表达式 · 引用位置','expr $p:F = Atom;\nprint «$p»;'],
 ['缩写','abbr «Not»($p:F):F = $p -> Bot;'],['模块','module «Arithmetic»;'],
 ['翻译','translation «Read» : L -> M { identity formula: F; }'],
 ['结构翻译','translation Read: L -> M { fold «formula»: F -> F { Atom => Atom; } }'],
 ['策略','tactic «Simplify» in PA { exact Refl; }'],['规则集','ruleset «Basic» in PA { Refl; }'],
 ['未完整声明','theorem «Pending» in PC : A -> A']])example(name,text)
samples.find(s=>s.name==='语言 · 完整定义').title='模态命题逻辑'
samples.find(s=>s.name==='语言 · BNF').title='命题逻辑'
example('跨文件 · 声明来源','«Not»(P)',[{file:'logic.delta',text:'abbr Not($p:F):F = $p -> Bot;'}])
example('跨模块 · 规则','«Logic.MP»',[{file:'pc.delta',text:'module Logic; rule MP { premise $p; premise $p -> $q; conclude $q; }'}])
example('同名候选 · 超过四项',Array.from('ABCDE',n=>'system '+n+' using L { axiom Init: P; }').join('\n')+'\n«Init»')
group='记号'
example('普通记号',lang.replace('"->"','«"->"»'))
example('数学记号 · 使用处','language L { F ::= A | F "->" F as Imp right 20 display "$\\to$"; }\nA «->» A')
example('混合显示别名','language L { F ::= A | F "->" F as Imp right 20 display «"if $p$ then"»; }')
example('纯数学别名','abbr Not($p:F):F = $p -> Bot as "~" prefix 40 display «"$\\neg$"»;')
example('优先级',lang.replace('20','«20»'))
example('数词缩写','system PA using L { abbr «nat» = Zero | S; }')
example('声明 display · 文本与公式','language L { F ::= A | F "+" F as Sum left 30 display "sum $a$"; }\nA «+» A')
example('共享别名 · 两类量词','theorem «Demo» in Logic : forall x, forallSet X, x in X := ?',[{file:'formulas.delta',text:'language L { F ::= "forall" V F as All binder display "$\\forall$" | "forallSet" SetVar F as Every binder display "$\\forall$" | T "in" SetVar as Member non 50 display "$\\in$"; }'}])
example('数字','A by MP «1» 2')
example('数学排版失败 · 文本回退','language L { F ::= A | F "+" F as Add left 30 display «"$\\unknownCommand$"»; }')
group='标识符'
for(const type of ['BigLetter','SmallLetter','BigWord','SmallWord','Capitalized','Any'])
  example(type,'language L { V ::= «ident::'+type+'»; }')
example('带下标','language L { V ::= «ident::SmallLetter[nat]»; }')
example('拼写候选','language L { V ::= ident::SmallLetter[nat]; }\n«x23»')
example('多个同名候选','system A using L { axiom Start: P; }\nsystem B using L { axiom Start: Q; }\n«Start»')
example('未解析的元变量','«$formula»')
example('未找到声明','«Unresolved»')
group='关键字与接口'
for(const k of 'theorem lemma proposition scheme schema language system derive using extends rule condition fresh instance display axiom premise conclude proof by in translation fold transfer via solving ? auto expr abbr module import as nat ident right left prefix ::= :='.split(' '))
  example(k,'«'+k+'»')
// Display only. Resolve the entire chain before printing any production.
function definition(w,text,imports){
  const kind=w.kind==='语言'?'language':'system'
  const clean=s=>s.replace(/"[^"\n]*"|\/\/[^\n]*/g,v=>v.startsWith('/')?'':v)
  const sources=[clean(text),...imports.map(i=>clean(i.text))]
  const bodies=[],seen=new Set()
  let src=clean(w.snippet)
  while(src){
    const m=src.match(/^(language|system)\s+([\w.]+)(?:\s+(using|extends)\s+([\w.]+))?\s*\{([\s\S]*)\}$/)
    if(!m||seen.has(m[2]))return
    seen.add(m[2])
    bodies.unshift(m[5])
    if(m[3]!=='extends')break
    const parents=[]
    for(const file of sources){
      for(const h of file.matchAll(/\b(language|system)\s+([\w.]+)(?:\s+(?:using|extends)\s+[\w.]+)?\s*\{/g)){
        if(h[1]!==kind||h[2]!==m[4])continue
        let depth=1
        for(const token of file.slice(h.index+h[0].length).matchAll(/"[^"\n]*"|[{}]/g)){
          if(token[0]==='{')depth++
          if(token[0]==='}'&&!--depth){
            parents.push(file.slice(h.index,h.index+h[0].length+token.index+1))
            break
          }
        }
      }
    }
    if(parents.length!==1)return '〔缺少唯一的完整定义 · '+m[4]+'〕'
    src=parents[0]
  }
  const tex=s=>s.replace(/_/g,'\\_')
  const aligned=rows=>'$$\\begin{array}{rl}'+rows.join(' \\\\ ')+'\\end{array}$$'
  if(kind==='system'){
    const rows=[]
    for(const body of bodies){
      let rest=body.trim()
      while(rest){
        const m=rest.match(/^(?:(?:derive|condition|abbr\s+nat)\s+[^;]+;|(axiom|rule)\s+(\w+)\s*(?:\([^()]*\))?\s*(?::[^;]+;|\{[^{}]*\}))/)
        if(!m)return
        if(m[1]){
          const rule=deltaWords(m[0],imports)(m[0].indexOf(m[2],m[1].length))?.rule
          if(!rule)return
          rows.push('\\mathsf{'+tex(m[2])+'}&\\quad '+rule.tex)
        }
        rest=rest.slice(m[0].length).trim()
      }
    }
    return rows.length?aligned(rows):'$$\\varnothing$$'
  }
  const symbols={Var:'x',Name:'x',Num:'x',SetVar:'X',Term:'t',Fm:'\\varphi',F:'\\varphi',Formula:'\\varphi',Prop:'p',Expr:'M'}
  const ops={'->':'\\to','~':'\\neg',box:'\\Box',forall:'\\forall',exists:'\\exists',Bot:'\\bot',Zero:'0','*':'\\cdot'}
  const rules=new Map()
  for(const body of bodies)for(const line of body.split(';')){
    if(!line.trim())continue
    const m=line.trim().match(/^(\w+)\s*(::=|\+=)\s*([\s\S]+)$/)
    if(!m||rules.has(m[1])!==(m[2]==='+='))return
    const arms=rules.get(m[1])||[]
    for(const chunk of m[3].match(/(?:"[^"]*"|[^"|])+/g)||[]){
      const raw=chunk.trim()
      if(!raw)continue
      if(!/^ident::/.test(raw)&&!/^["\w]/.test(raw))return
      arms.push(raw)
    }
    rules.set(m[1],arms)
  }
  const sym=n=>Object.hasOwn(symbols,n)?symbols[n]:tex(n)
  const leaf=n=>Object.hasOwn(ops,n)?ops[n]:tex(n)
  const rows=[]
  for(const [sort,arms] of rules){
    const choices=[]
    for(const arm of arms){
      const id=arm.match(/^ident::(\w+)(\s*\[nat\])?$/)
      if(id){
        choices.push((sort==='F'||sort==='Fm'?'p':sym(sort))+(id[2]?'_{i}':''))
        continue
      }
      const [pattern,decl]=arm.split(/\s+as\s+/)
      const alias=decl?.match(/display\s+"\$([^$]+)\$"/)?.[1]
      const output=pattern.replace(/"([^"]+)"|\w+/g,(n,quoted)=>
        quoted?(alias||leaf(quoted)):rules.has(n)?sym(n):leaf(n))
      choices.push(output)
    }
    if(choices.length===1&&choices[0]===sym(sort)&&arms[0].startsWith('ident::'))continue
    rows.push(sym(sort)+' &\\text{::=}\\quad '+choices.join(' \\mid '))
  }
  return rows.length?aligned(rows):undefined
}
const fields={title:'标题',mathText:'数学定义',word:'词',kind:'类别',name:'限定名',detail:'详细信息',formula:'公式',alias:'别名',note:'注解',state:'核验行',owner:'所属',row:'行号',file:'文件',snippet:'源码',premises:'前提',conclusion:'结论',conditions:'侧条件',plain:'纯文本',grammar:'文法'}
const base={bg:'#203344',ink:'#eaf3f6',mark:'#a6ead7',size:14,heading:18,math:21,padding:15,radius:6,align:'left'}
const captions=['背景','文字','高亮','正文','标题','公式','内边距','圆角','对齐']
const format='delta-hover/1'
let cfg={global:{},items:{}},active=0,tab='全部',vsc=false,current,cache=[]
const setting=()=>cfg.items[samples[active].name]??={}
function parse(s,c){
  const src=c.src??s.src
  const a=src.indexOf('«'),b=src.indexOf('»',a+1)
  if(a<0||b<=a+1)return {src,error:'请用 « » 标出一个词'}
  const text=src.slice(0,a)+src.slice(a+1,b)+src.slice(b+1)
  const w=deltaWords(text,s.imports)(a)
  if(!w)return {src,error:'此处没有悬停提示'}
  const r=w.rule
  const label=r?.label||(w.definition?(w.kind==='系统'?'System ':'Language ')+w.text:'')
  const words=label.split(' '),name=words.pop()
  const data={...w,title:s.title||w.text,word:w.text,name:name||w.text,kind:words.join(' ')||w.kind||'',formula:r?.tex,alias:w.alias?.map(p=>p.math?'$'+p.text+'$':p.text).join(''),note:r?.note,state:s.state}
  for(const k of ['premises','conclusion','conditions','plain'])data[k]=r?.[k]
  if(w.definition)data.mathText=definition(w,text,s.imports)
  const layout=data.mathText?'{title}{mathText}':w.alias?'{alias}'+(w.kind==='记号'?'\n{detail}':''):r?'{kind} {name}{formula}'+(r.note?'\n{note}':''):w.definition?'{kind} {word}\n\n{detail}':'{word} · {detail}'
  const md=(data.mathText||w.alias)?layout:(r?'{kind} {name}{formula}'+(r.note?'\n{note}':''):'{word}\n{detail}')+(s.state?'\n{state}':'')
  return {src,data,layout,md,w}
}
function math(node,tex,fallback){
  try{katex.render(tex,node,{output:'mathml',trust:false,strict:'ignore',maxSize:20,maxExpand:300})}
  catch{node.textContent=fallback||tex}
}
// Reflow only generated production arrays, keeping each alternative intact.
const grammarSize=new ResizeObserver(entries=>{
  for(const {target:box,contentRect:{width}} of entries){
    if(!width||width===box.lastWidth)continue
    box.lastWidth=width
    const {head,rows,tail}=box.production
    const result=[]
    math(box,box.production.tex)
    const cells=[...box.querySelectorAll('mtr > mtd:first-child')]
    if(cells.length!==rows.length)continue
    const room=width-Math.max(...cells.map(c=>c.getBoundingClientRect().width))-24
    const probe=add(box,'span')
    probe.style.cssText='position:absolute;visibility:hidden;width:max-content'
    for(const row of rows){
      const [lhs,rhs]=row.split(' &')
      const parts=rhs.split(' \\mid ')
      let line=parts.shift()
      let prefix=lhs+' &'
      for(const alt of parts){
        const next=line+' \\mid '+alt
        math(probe,next)
        if(probe.getBoundingClientRect().width>room){
          result.push(prefix+line)
          prefix=' &'
          line='\\mid '+alt
        }else line=next
      }
      result.push(prefix+line)
    }
    probe.remove()
    if(result.length!==rows.length)math(box,head+result.join(' \\\\ ')+tail)
  }
})
function typeset(box,tex){
  math(box,tex)
  const head='\\begin{array}{rl}',tail='\\end{array}'
  if(!tex.startsWith(head)||!tex.endsWith(tail))return
  const rows=tex.slice(head.length,-tail.length).split(' \\\\ ')
  if(!rows.every(row=>row.includes(' &\\text{::=}')&&row.split('&').length===2))return
  box.production={tex,head,rows,tail}
  grammarSize.observe(box)
}
function paint(node,p,c){
  for(const old of node.querySelectorAll('.formula'))grammarSize.unobserve(old)
  const st={...base,...cfg.global,...c.style}
  Object.assign(node.style,{backgroundColor:st.bg,color:st.ink,fontSize:st.size+'px',padding:st.padding+'px',borderRadius:st.radius+'px',textAlign:st.align})
  node.replaceChildren()
  if(p.error){node.textContent=p.error;return}
  const data={...p.data,...c.values}
  const template=vsc?(c.vsc??p.md):(c.tpl??p.layout)
  for(const part of template.split(/(\{\w+\})/)){
    const key=part.slice(1,-1)
    if(!/^\{\w+\}$/.test(part)||!Object.hasOwn(fields,key)){node.append(part);continue}
    const value=String(data[key]??'')
    if(key==='title')add(node,'strong',value).style.fontSize=st.heading+'px'
    else if(key==='mathText'){
      for(const segment of value.split(/(\$\$[^$]+\$\$|\$[^$]+\$)/g)){
        if(!segment.startsWith('$')){node.append(segment);continue}
        const block=segment.startsWith('$$'),n=block?2:1
        const span=add(node,'span',null,block?'formula':null)
        if(block)span.style.fontSize=st.math+'px'
        typeset(span,segment.slice(n,-n))
      }
    }else if(key==='formula'){
      const box=add(node,'span',null,'formula')
      box.style.fontSize=st.math+'px'
      math(box,value,data.plain)
    }else if(key==='alias'){
      value.split('$').forEach((t,i)=>i%2?math(add(node,'span'),t):node.append(t))
    }else if(key==='kind'&&!vsc)add(node,'strong',value).style.fontSize=st.heading+'px'
    else if(['snippet','grammar','state'].includes(key)||(vsc&&key==='detail'))add(node,'code',value)
    else node.append(value)
  }
}

function store(){
  try{localStorage.setItem(format,JSON.stringify(cfg));$('msg').textContent='已保存到本机'}
  catch{$('msg').textContent='无法本地保存，请导出'}
}
function render(){
  const q=$('q').value.trim().toLowerCase()
  const grid=$('grid')
  for(const old of grid.querySelectorAll('.formula'))grammarSize.unobserve(old)
  grid.replaceChildren()
  cache=[]
  samples.forEach((s,i)=>{
    const c=cfg.items[s.name]||{},p=parse(s,c)
    if(tab!=='全部'&&s.group!==tab)return
    if(q&&!JSON.stringify([s.name,p.src,p.data?.detail,c.note]).toLowerCase().includes(q))return
    const card=add(grid,'article')
    card.tabIndex=0
    card.classList.toggle('active',i===active)
    card.onclick=()=>{active=i;edit();for(const [id,entry] of cache)entry.classList.toggle('active',id===i)}
    card.onkeydown=e=>{if(e.key==='Enter')card.click()}
    const bar=add(card,'div',null,'row')
    add(bar,'b',s.name)
    add(bar,'small',s.group)
    if(p.data?.mathText){
      card.classList.add('paper')
      const toggle=add(bar,'button','源码')
      toggle.onclick=e=>{e.stopPropagation();card.classList.toggle('reveal')}
    }
    const code=add(card,'pre')
    highlight(code,p,c)
    paint(add(card,'div',null,'tip'),p,c)
    cache.push([i,card])
  })
  $('count').textContent=cache.length+' / '+samples.length
  if(!cache.length)add(grid,'p','没有匹配的样例')
}
function highlight(pre,p,c){
  const [a,b,d]=p.src.split(/[«»]/)
  pre.replaceChildren(a)
  if(b)add(pre,'mark',b).style.backgroundColor=c.style?.mark??cfg.global.mark??base.mark
  if(d)pre.append(d)
}
function styleValues(){
  const local=$('scope').selectedIndex===0
  const st={...base,...cfg.global,...(local?setting().style:{})}
  for(const k of Object.keys(base))$('s-'+k).value=st[k]
}
function edit(){
  const s=samples[active],c=setting()
  current=parse(s,c)
  $('title').textContent=s.name
  $('tpl').value=(vsc?(c.vsc??current.md):(c.tpl??current.layout))??''
  $('note').value=c.note??''
  $('src').value=current.src
  $('external').hidden=!s.imports.length
  $('external').textContent=s.imports.map(i=>i.file+'\n'+i.text).join('\n')
  $('key').value=current.data?.mathText?'mathText':current.w?.rule?'formula':current.w?.alias?'alias':'detail'
  fieldValue()
  styleValues()
  paint($('live'),current,c)
}
function fieldValue(){
  const k=$('key').value
  $('val').value=setting().values?.[k]??current.data?.[k]??''
}
function refresh(){
  const c=setting()
  store()
  paint($('live'),current,c)
  const card=cache.find(([i])=>i===active)?.[1]
  if(card){
    highlight(card.querySelector('pre'),current,c)
    paint(card.querySelector('.tip'),current,c)
  }
}
for(const name of ['全部',...new Set(samples.map(s=>s.group))]){
  const button=add($('tabs'),'button',name)
  button.classList.toggle('on',tab===name)
  button.onclick=()=>{
    tab=name
    document.body.classList.toggle('definitions',tab==='声明')
    for(const b of $('tabs').children)b.classList.toggle('on',b===button)
    render()
    cache[0]?.[1].click()
  }
}
for(const [k,name] of Object.entries(fields)){
  add($('key'),'option',name).value=k
  add($('fields'),'button',name).onclick=()=>{
    const t=$('tpl')
    t.setRangeText('{'+k+'}',t.selectionStart,t.selectionEnd,'end')
    t.oninput();t.focus()
  }
}
Object.keys(base).forEach((k,i)=>{
  const label=add($('style'),'label',captions[i])
  const el=add(label,k==='align'?'select':'input')
  el.id='s-'+k
  if(k==='align')for(const [value,title] of [['left','左对齐'],['center','居中'],['right','右对齐']])add(el,'option',title).value=value
  else if(typeof base[k]==='string')el.type='color'
  else {el.type='number';el.min=['padding','radius'].includes(k)?0:8;el.max=60}
  el.oninput=()=>{
    if(!el.value||!el.validity.valid)return
    const local=$('scope').selectedIndex===0
    const obj=local?(setting().style??={}):cfg.global
    obj[k]=el.type==='number'?Number(el.value):el.value
    if(!local)render()
    refresh()
  }
})
$('scope').onchange=styleValues
$('tpl').oninput=e=>{setting()[vsc?'vsc':'tpl']=e.target.value;refresh()}
$('note').oninput=e=>{setting().note=e.target.value;store()}
$('src').oninput=e=>{
  setting().src=e.target.value
  current=parse(samples[active],setting())
  $('tpl').value=(vsc?(setting().vsc??current.md):(setting().tpl??current.layout))??''
  fieldValue()
  refresh()
}
$('key').onchange=fieldValue
$('val').oninput=e=>{(setting().values??={})[$('key').value]=e.target.value;refresh()}
$('auto').onclick=()=>{delete setting().values?.[$('key').value];fieldValue();refresh()}
$('mode').onchange=()=>{vsc=!!$('mode').selectedIndex;render();edit()}
$('q').oninput=()=>{render();cache[0]?.[1].click()}
$('reset').onclick=()=>{delete cfg.items[samples[active].name];edit();refresh()}
$('clear').onclick=()=>{if(confirm('还原所有样例和外观？')){cfg={global:{},items:{}};store();render();edit()}}
$('save').onclick=()=>{
  const a=document.createElement('a')
  a.download='delta-hover.json'
  const data={format,...cfg,examples:samples.map(s=>{
    const p=parse(s,cfg.items[s.name]||{})
    return {name:s.name,group:s.group,source:p.src,imports:s.imports,web:p.layout,vscode:p.md,fields:p.data}
  })}
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function read(raw){
  const {global,items}=JSON.parse(raw)
  const obj=x=>x&&typeof x==='object'&&!Array.isArray(x)
  const valid=st=>obj(st)&&Object.entries(st).every(([k,v])=>Object.hasOwn(base,k)&&
    (typeof base[k]==='number'?Number.isFinite(v)&&v>=0&&v<=60:k==='align'?['left','center','right'].includes(v):/^#[a-f0-9]{6}$/i.test(v)))
  if(!valid(global)||!obj(items))throw Error()
  for(const [key,c] of Object.entries(items)){
    if(!samples.some(s=>s.name===key)||!obj(c))throw Error()
    if(['tpl','vsc','src','note'].some(k=>k in c&&typeof c[k]!=='string'))throw Error()
    if('style' in c&&!valid(c.style))throw Error()
    if('values' in c&&(!obj(c.values)||Object.values(c.values).some(v=>typeof v!=='string')))throw Error()
  }
  return {global,items}
}
$('load').onclick=()=>$('file').click()
$('file').onchange=async e=>{
  const file=e.target.files[0]
  if(!file)return
  try{
    const raw=await file.text()
    if(JSON.parse(raw).format!==format)throw Error()
    const next=read(raw)
    if(confirm('用文件中的设计替换本机设计？')){cfg=next;store();render();edit()}
  }catch{$('msg').textContent='无法导入，请选择 delta-hover.json'}
  e.target.value=''
}
try{cfg=read(localStorage.getItem(format))}catch{}
render();edit()
if(location.hash==='#definitions')$('tabs').children[2].click()
})()
