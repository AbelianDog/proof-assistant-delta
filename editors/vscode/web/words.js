'use strict'

function inference(entry) {
  const {kind,snippet}=entry
  const source=snippet.replace(/\/\/[^\n]*/g,' ').replace(/\s+/g,' ')
  const premises=[],conditions=[]
  let bottom
  const bar=kind==='规则'||entry.schema
  if(entry.statement) {
    bottom=entry.statement
    premises.push(...entry.premises)
    if(entry.context) {
      const [p,u,v,a,b]=entry.context
      const i=premises.indexOf(u)
      if(i>=0 && bottom===v) {
        const symbol=p.slice(1).toUpperCase()
        premises[i]=symbol+'['+a+']'
        bottom=symbol+'['+b+']'
      }
    }
  } else if(kind==='公理') bottom=source.match(/^axiom [\w.]+\s*(?:\([^()]*\))?\s*:\s*([^;]+);$/)?.[1]
  else if(kind==='规则') {
    const body=source.match(/\{([^{}]*)\}$/)?.[1]
    if (!body) return
    for(const part of body.split(';')) {
      if(!part.trim()) continue
      const m=part.trim().match(/^(premise|where|conclude) (.+)$/)
      if(!m) return
      if(m[1]==='premise') premises.push(m[2])
      else if(m[1]==='where') conditions.push(m[2])
      else if(!bottom) bottom=m[2]
      else return
    }
  }
  if(!bottom) return
  if(entry.nat) {
    const {zero,succ}=entry.nat
    const compact=text=>{
      const tokens=text.match(/\$?[\w.]+|\s+|./gu)||[]
      for(let i=0;i<tokens.length;i++) {
        if(tokens[i]!==zero) continue
        let a=i,b=i,n=0
        while(tokens[a-1]==='(' && tokens[a-2]===succ && tokens[b+1]===')') {
          a-=2;b++;n++
        }
        tokens.splice(a,b-a+1,String(n))
        i=a
      }
      return tokens.join('')
    }
    bottom=compact(bottom)
    for(const group of [premises,conditions]) group.forEach((v,i)=>group[i]=compact(v))
  }
  const display=s=>s.replace(/\$(?=[A-Za-z_])/g,'')
  const top=display(premises.join('    ')),side=display(conditions.join(', '))
  const conclusion=display(bottom)
  const width=Math.max(top.length,conclusion.length)+2
  const center=s=>' '.repeat(Math.floor((width-s.length)/2))+s
  const plain=!bar?conclusion:(top?center(top)+'\n':'')+'─'.repeat(width)+(side?'  '+side:'')+'\n'+center(conclusion)
  // Only generated commands enter KaTeX. Object-language symbols are data.
  const commands={'→':'to','∀':'forall','∃':'exists','¬':'neg','∧':'land','∨':'lor','↔':'leftrightarrow',
    '⊥':'bot','⊤':'top','∈':'in','⊢':'vdash','⇒':'Rightarrow','≤':'le','≥':'ge','≠':'ne'}
  const literal=s=>s.replace(/\$?[A-Za-z_][A-Za-z_0-9.]*|->|=>|[^\s]/gu,t=>{
    const alias=entry.aliases?.get(t)
    if(alias) return alias.map(part=>part.math?'{'+part.text+'}':'\\text{'+part.text.replace(/[\\{}%#&_]/g,'\\$&')+'}').join('')
    if(t==='->') return '\\to '
    if(t==='=>') return '\\Rightarrow '
    if(/^[A-Za-z_$]/.test(t) && t!=='$') {
      const name=display(t).replace(/_/g,'\\_')
      if(name.length===1) return name
      return (t.startsWith('$')?'\\mathit{':'\\mathrm{')+name+'}'
    }
    if(commands[t]) return '\\'+commands[t]+' '
    if(/[{}$%#&]/.test(t)) return '\\'+t
    return ({'\\':'\\text{\\textbackslash{}}','~':'\\sim ','^':'\\text{\\textasciicircum{}}'}[t] || t)
  })
  const tex=!bar?literal(bottom):'\\dfrac{'+premises.map(literal).join('\\qquad ')+'}{'+literal(bottom)+'}'+
    (side?'\\quad '+conditions.map(literal).join(', '):'')
  const note=entry.context && bottom!==entry.statement ?
    bottom.split('[')[0]+' 表示同一个句法模板，方括号表示填入的项。实际应用仍须通过侧条件检查。':''
  return {tex,plain,bar,note,premises:top,conclusion,conditions:side}
}

// A source index for display only. Never infer proof validity from a match.
function deltaWords(source, imports=[], collect) {
  const help = {
    theorem:'定理',lemma:'引理',proposition:'命题',scheme:'证明模式',schema:'证明模式',
    language:'声明形式语言及其句法范畴。', system:'声明形式系统及其推导规则。',
    derive:'限制规则结论的句法范畴。', using:'指定系统使用的形式语言。',
    extends:'继承已有定义。', rule:'声明推导规则。应用时按顺序提供前提的证明。',
    condition:'声明系统的侧条件。规则用 where 调用，核验时按该系统的实现检查。源码中的声明本身不提供证明。',
    fresh:'FOL.fresh(x, p) 检查变量 x 是否不在公式 p 中自由出现。其他系统以各自实现为准。',
    instance:'FOL.instance(x, t, p, q) 检查把公式 p 中自由出现的 x 替换为项 t 后是否得到 q，并检查变量捕获。其他系统以各自实现为准。',
    display:'为记号指定显示别名。成对的 $ 包围数学片段，其他文字照原样显示。',
    axiom:'声明零前提规则。', premise:'声明应用规则时需要的一个前提。',
    conclude:'声明应用规则后得到的结论。', proof:'给出证明，或引用已有证明。',
    by:'给出这一步的证明依据。', in:'指定证明所在的系统。',
    translation:'声明从源系统到目标系统的翻译。', fold:'按源句法结构分支翻译。',
    transfer:'沿指定翻译重建已有推导。', via:'指定迁移使用的翻译。',
    solving:'按原推导的节点编号补充证明。', '?':'待补的证明项。核验后可查看子目标。',
    auto:'尝试自动搜索证明。', expr:'声明表达式。', abbr:'声明句法缩写。',
    module:'声明模块。', import:'导入模块。', as:'为记号指定构造子名称。',
    nat:'自然数。', ident:'标识符类别。', right:'右结合记号。', left:'左结合记号。',
    prefix:'前缀记号。', '::=':'给出句法范畴的产生式。', ':=':'给出定义或证明项。'
  }
  const kinds = {theorem:'定理',lemma:'引理',proposition:'命题',language:'语言',system:'系统',rule:'规则',axiom:'公理',proof:'证明',
    translation:'翻译',tactic:'策略',ruleset:'规则集',expr:'表达式',abbr:'缩写',module:'模块',fold:'结构翻译'}
  const tokens = [], defs = new Map(), stack = [], families = []
  const descriptions = {BigLetter:'单个大写字母 A–Z',SmallLetter:'单个小写字母 a–z',
    BigWord:'全大写字母的词',SmallWord:'全小写字母的词',Capitalized:'首字母大写，其后为小写字母',Any:'以字母开头的标识符'}
  const names = {SmallLetter:/^[a-z]$/,BigLetter:/^[A-Z]$/,SmallWord:/^[a-z]+$/,
    BigWord:/^[A-Z]+$/,Capitalized:/^[A-Z][a-z]+$/,Any:/^[a-zA-Z]/}
  let row = 1
  for (const m of source.matchAll(/\/\/[^\r\n]*|"[^"\r\n]*"?|\n|\$?[a-zA-Z_][\w.]*|\d+|::=|:=|->|=>|[^\s]/gu)) {
    const text = m[0]
    if (text==='\n') { row++; continue }
    if (text.startsWith('//')) continue
    const t = {text,row,start:m.index,end:m.index+text.length,scope:stack.at(-1)}
    if (text==='{') stack.push(t)
    if (text==='}') {
      const open = stack.pop()
      if (open) open.close = tokens.length
    }
    tokens.push(t)
  }
  function add(name,kind,first,last,owner,scope) {
    if (!name || last<first) return
    const t = tokens[first]
    const end = tokens[last]?.end ?? source.length
    const snippet = source.slice(t.start,Math.min(t.start+650,end)).trim() + (end>t.start+650?'…':'')
    const entry = {name,kind,snippet,row:t.row,owner,scope,private:tokens[first-1]?.text==="private"}
    if (!defs.has(name)) defs.set(name,[])
    entry.nat=numerals.get(owner)
    entry.aliases=aliases
    defs.get(name).push(entry)
    return entry
  }
  const at = i => tokens[i]?.text
  const aliases=new Map()
  for(let i=0;i<tokens.length;i++) {
    if(at(i)!=='display' || !at(i+1)?.startsWith('"')) continue
    let j=i-1
    while(j>=0 && !at(j).startsWith('"') && ![';','{','}','|'].includes(at(j))) j--
    if(!at(j)?.startsWith('"')) continue
    const alias=at(i+1).slice(1,-1)
    if (alias.split('$').length%2===0) continue
    const parts=alias.split('$').map((text,n)=>({text,math:n%2===1}))
    aliases.set(at(j).slice(1,-1),parts)
    tokens[i+1].alias=parts
  }
  const numerals=new Map()
  let system, proof, language
  let boundary = tokens.length
  for (let i=tokens.length-1;i>=0;i--) {
    if ([';','{','}',':='].includes(at(i))) boundary=i
    tokens[i].boundary=boundary
  }
  for (let i=0;i<tokens.length;i++) {
    const t = tokens[i], k = t.text
    if(k==='abbr' && at(i+1)==='nat'){
      if(system && at(i+2)==='=' && at(i+4)==='|')
        numerals.set(system,{zero:at(i+3),succ:at(i+5)})
      tokens[i+1].hint='当前系统的数字缩写。只在对象表达式中展开，不改变优先级或步骤引用。'
      continue
    }
    if(language && /^\d+$/.test(k) && ['right','left','non','prefix'].includes(at(i-1)))
      t.hint='Delta 记号优先级，不属于对象表达式。'
    if (!t.scope && k==='system') system = at(i+1)
    if (!t.scope && k==='language') language=at(i+1)
    const theorem=['proof','theorem','lemma','proposition'].includes(k)
    const schema=['schema','scheme'].includes(at(i+1))
    const proofHeader=!t.scope && theorem && (schema||at(i+2)==='in')
    if (proofHeader) {
      for (let j=i+2;j<t.boundary;j++) {
        if (at(j)==='in') { proof=at(j+1); break }
      }
    }
    t.owner = t.scope?.owner || proof
    if (k==='{' && !t.scope) t.owner = system || proof
    if (!t.scope && (k===';' || k==='}')) system = proof = undefined
    if (k==='}' && !t.scope?.scope) system = proof = language = undefined
    if (k.startsWith('$') && at(i+1)===':' && at(i+2)) {
      // Parameter scopes also cover a rule's header before its opening brace.
      let j=t.boundary
      if (at(j)===':=') j=tokens[j+1]?.boundary??tokens.length
      add(k,'参数',i,i+2,null,[t.start,tokens[tokens[j]?.close??j]?.end??source.length])
    }
    if(k==='as' && at(i+1)?.startsWith('"')) add(at(i+1).slice(1,-1),'记号',i,i+1)
    if (at(i+1)==='::=') {
      const end=t.boundary
      for (let j=i+2;j<end;j++) {
        const name = at(j)
        if (name==='ident' && at(j+1)===':' && at(j+2)===':' && Object.hasOwn(names,at(j+3))) {
          const indexed=at(j+4)==='[' && at(j+5)==='nat' && at(j+6)===']'
          const family={sort:k,language,kind:at(j+3),row:tokens[j].row,indexed}
          families.push(family)
          const last=indexed?j+6:j+3
          const start=tokens[j].start,end=tokens[last].end
          if (tokens[last].row===family.row) {
            const word={start,end,text:source.slice(start,end),kind:'标识符类别',owner:language,row:family.row,
              detail:descriptions[family.kind]+(indexed?'，可带数字后缀':'')+'\n'+language+'.'+k+' · 第 '+family.row+' 行'}
            for(let n=j;n<=last;n++) tokens[n].family=word
          }
        }
        if (name.startsWith('"')) add(name.slice(1,-1),'记号',i,end,language)
        if (at(j-1)==='as' || (['|','::='].includes(at(j-1)) && name!==k && name!=='ident' && /^[A-Za-z_]/.test(name)))
          add(name,'构造子',i,end,language)
      }
      add(k,'句法范畴',i,end,language)
    }
    if (!Object.hasOwn(kinds,k) || (theorem && !proofHeader)) continue
    if ((k==='tactic'||k==='ruleset') && (t.scope || at(i+2)!=='in')) continue
    const n = i+(schema?2:1)
    if (!/^[A-Za-z_$]/.test(at(n)||'')) continue
    const j=t.boundary
    const block=k==='system'||k==='language'
    const last = (block||k==='rule') && at(j)==='{' ? (tokens[j].close??j) : j-(at(j)===';'?0:1)
    const owner = ['axiom','rule'].includes(k)?system:theorem?proof:undefined
    const entry=add(at(n),kinds[k],i,last,owner)
    if(entry && block && tokens[j]?.close!==undefined) {
      entry.snippet=source.slice(t.start,tokens[last].end)
      if(k==='language' && j===n+1) {
        const body=tokens.slice(j+1,last).map(x=>x.text)
        const sorts=new Set(body.filter((_,i)=>body[i+1]==='::='))
        const rows=[]
        let start=0
        for(let end=0;end<body.length;end++) {
          if(body[end]!==';') continue
          if(body[start+1]!=='::=') break
          const row=body.slice(start,end).map(x=>sorts.has(x)?'<'+x+'>':x)
          rows.push(row.join(' ').replace(/ : : /g,'::'))
          start=end+1
        }
        if(start===body.length) entry.grammar=rows.join('\n')
      }
    }
    if (entry && theorem && (at(j)==='{'||at(j)===':=')) {
      const colon=tokens.slice(n,j).find(x=>x.text==='in')
      if (!colon) continue
      const header=source.slice(colon.end,tokens[j].start).replace(/\/\/[^\n]*/g,' ')
      const statement=header.match(/^\s*[\w.]+\s*:\s*([\s\S]+)$/)?.[1].trim()
      if (!statement) continue
      entry.statement=statement
      entry.schema=schema
      entry.premises=[]
      if (schema) {
        let end=tokens[tokens[j].close]?.start??source.length
        if (at(j)===':=') {
          // Premises form a contiguous prefix of the indented body.
          const next=source.slice(tokens[j].end).search(/\n(?=\S)/)
          if(next>=0) end=tokens[j].end+next
        }
        const body=source.slice(tokens[j].end,end).replace(/\/\/[^\n]*/g,'')
        const context=body.match(/(\$\w+)\s+via\s+context\(\s*(\$\w+)\s*,\s*(\$\w+)\s*,\s*(\$\w+)\s*,\s*(\$\w+)\s*,\s*[\w$]+\s*\)/)
        if(context) entry.context=context.slice(1)
        const premise=/\s*(?:\d+\.\s*)?premise\s+([^;]+?)(?:;|\n(?=\s*(?:\d+\.|premise\b|[^\n;]*\bby\b))|$)/y
        let match
        while ((match=premise.exec(body))) entry.premises.push(match[1].trim())
      }
    }
  }
  if (collect) {
    collect(defs,at(0)==='module'?at(1):'',aliases)
    return
  }
  const external=new Map(), importedMarks=new Map()
  for (const {file,text} of imports) {
    deltaWords(text,[],(entries,module,marks)=>{
      for (const [symbol,parts] of marks) {
        if (importedMarks.has(symbol) && JSON.stringify(importedMarks.get(symbol))!==JSON.stringify(parts))
          importedMarks.set(symbol,null)
        else importedMarks.set(symbol,parts)
      }
      for(const [key,list] of entries) for(const d of list) {
        if(d.scope || d.private) continue
        const item={...d,file,module}
        const aliases=[key]
        if(d.owner) aliases.push(d.owner+'.'+key)
        for(const alias of aliases) {
          const qualified=module?module+'.'+alias:alias
          if(!external.has(qualified)) external.set(qualified,[])
          external.get(qualified).push(item)
        }
      }
    })
  }
  // Local notation wins. Never choose between conflicting imported displays.
  for (const [symbol,parts] of importedMarks)
    if (parts && !aliases.has(symbol)) aliases.set(symbol,parts)
  return function inspect(offset, trailing=false) {
    let lo=0, hi=tokens.length
    while (lo<hi) {
      const mid=(lo+hi)>>>1
      if (tokens[mid].start<=offset) lo=mid+1
      else hi=mid
    }
    let t=tokens[lo-1]
    if (trailing && t?.start===offset && /^[;(),{}]$/.test(t.text)) t=tokens[lo-2]
    if (!t || offset>t.end || (!trailing && offset===t.end) || /^[;(),{}]$/.test(t.text)) return
    if(t.family) return t.family
    if(t.hint) return {start:t.start,end:t.end,text:t.text,detail:t.hint}
    const {start,end,text}=t
    const name = text.replace(/^"|"$/g,'')
    let matches = (defs.get(name)||[]).filter(d=>!d.scope || (start>=d.scope[0] && start<d.scope[1]))
    if (!matches.length && name.includes('.')) {
      const [owner,key]=name.split('.')
      if (name===owner+'.'+key) matches=(defs.get(key)||[]).filter(d=>d.owner===owner)
    }
    if (!matches.length) matches=external.get(name)||[]
    const prev=at(lo-2)
    const kind=prev==='language'?'语言':prev==='system'||prev==='in'?'系统':
      prev==='using' && at(lo-4)==='system'?'语言':undefined
    if(kind && matches.some(d=>d.kind===kind)) matches=matches.filter(d=>d.kind===kind)
    const local = matches.filter(d=>d.owner && d.owner===t.owner)
    if (local.length) matches=local
    let detail
    if (matches.length) {
      detail = matches.slice(0,4).map(d=>d.kind+(d.file?' · '+d.file:'')+(d.owner?' · '+d.owner:'')+' · 第 '+d.row+' 行\n'+d.snippet).join('\n\n')
      if (matches.length>1) detail = '共有 '+matches.length+' 个同名候选\n'+detail
    } else if (Object.hasOwn(help,name)) detail=help[name]
    else if (/^\d+$/.test(name)) detail='数字'
    else if (name.startsWith('$')) detail='元变量或表达式引用'
    else {
      const options = families.filter(f=>names[f.kind].test(f.indexed?name.replace(/\d+$/,''):name)).slice(0,4)
      detail=options.length?'按拼写匹配的候选范畴\n'+options.map(f=>
        f.language+'.'+f.sort+' · ident::'+f.kind+(f.indexed?'[nat]':'')+' · 第 '+f.row+' 行').join('\n'):'本文件未找到对应声明'
    }
    const rule=matches.length===1?inference(matches[0]):undefined
    if(rule) {
      const d=matches[0]
      const title={规则:'Rule',公理:'Axiom',定理:'Theorem',引理:'Lemma',命题:'Proposition',证明:'Theorem'}[d.kind]
      rule.label=title+(d.schema?' Schema ':' ')+[d.module,d.owner,d.name].filter(Boolean).join('.')
    }
    const entry=matches.length===1?matches[0]:null
    const definition=entry && ['系统','语言'].includes(entry.kind)
    if(definition) detail=entry.grammar||entry.snippet
    const alias=t.alias||aliases.get(name)||entry?.aliases.get(name)||
      (entry?.kind==='记号'?[{text:name,math:false}]:undefined)
    return {start,end,text,detail,alias,rule,definition,grammar:entry?.grammar,file:entry?.file,kind:entry?.kind,owner:entry?.owner,row:entry?.row,snippet:entry?.snippet}
  }
}
deltaWords.sameSources=(a,b)=>a?.length===b.length && b.every((d,i)=>
  d.file===a[i].file && d.text===a[i].text)
if (typeof module!=='undefined') module.exports=deltaWords
