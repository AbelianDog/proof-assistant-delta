'use strict'

const lexKinds={lower:'SmallLetter',upper:'BigLetter',lowerword:'SmallWord',upperword:'BigWord',
  capital:'Capitalized',greek:'Greek',any:'Any'}
function lexClass(raw){
  const m=raw.match(/^#([a-z]+)(?:_#([a-z]+))?$/)
  if(!m||!Object.hasOwn(lexKinds,m[1])||(m[2]&&m[2]!=='num'&&!Object.hasOwn(lexKinds,m[2])))return
  return {raw,kind:lexKinds[m[1]],sub:m[2]}
}

function punctuation(t){
  if(/^[=<>+\-*/!|:]+$/.test(t)&&t.length>1)return '\\texttt{'+t+'}'
  if(t==='~')return '\\text{\\textasciitilde}'
  if(t==='^')return '\\text{^}'
  if(t==='\\')return '\\text{\\textbackslash{}}'
}

function displayTex(parts){
  return parts.filter(p=>p.text).map(p=>p.math?'{'+p.text+'}':'\\text{'+p.text.replace(/[\\{}%#&_]/g,'\\$&')+'}').join('')
}

function conditionTex(call,descriptions,literal){
  const m=call.match(/^(\w+)\s*\((.*)\)$/)
  const template=m&&descriptions?.get(m[1])
  if(!template)return literal(call)
  const args=[]
  let depth=0,start=0
  for(let i=0;i<m[2].length;i++){
    const c=m[2][i]
    if('([{'.includes(c))depth++
    if(')]}'.includes(c))depth--
    if(!depth&&c===','){args.push(m[2].slice(start,i));start=i+1}
  }
  args.push(m[2].slice(start))
  return displayTex(template.text.split('$').map((text,i)=>{
    const j=template.params.indexOf('$'+text)
    return {math:i%2===1,text:i%2&&j>=0&&args[j]?literal(args[j]):text}
  }))
}

function sourceTex(system,body,tex){
  // A single name or application already has a clear right boundary.
  const atom=/^\$?[\w.]+(?:\s*\([^()]*\))?$/.test(body.trim())
  const formula=atom?tex:'\\bigl('+tex+'\\bigr)'
  return '{'+formula+'}_{\\mathsf{'+system.replace(/_/g,'\\_')+'}}'
}

// A display block can live in a different file from the grammar it decorates.
function displayBlocks(files,current){
  const tables=new Map()
  for(const file of files){
    const clean=file.replace(/"[^"\n]*"|\/\/[^\n]*/g,x=>x.startsWith('/')?'':x)
    const module=file!==current&&clean.match(/^\s*module\s+(\w+)\s*;/)?.[1]
    for(const block of clean.matchAll(/\bdisplay\s+([\w.]+)\s*\{((?:"[^"]*"|[^"}])*)\}/g)){
      const key=module&&!block[1].includes('.')?module+'.'+block[1]:block[1]
      const table=tables.get(key)||new Map()
      tables.set(key,table)
      for(const m of block[2].matchAll(/([\w.]+)\s*(?:\(([^()]*)\))?\s*:=\s*"([^"]*)"\s*;/g)){
        const params=m[2]?.match(/\$\w+/g)||[]
        const parts=m[3].split('$').map((text,i)=>({text,math:i%2===1,
          slot:i%2===1?params.indexOf('$'+text):-1}))
        const symbol=parts.filter(p=>p.slot<0&&p.text.trim())
        table.set(m[1],{params,parts,symbol})
      }
    }
  }
  return tables
}
function inference(entry) {
  const {kind,snippet}=entry
  const source=snippet.replace(/\/\/[^\n]*/g,' ').replace(/\s+/g,' ')
  const premises=[],conditions=[]
  let bottom
  const bar=kind==='规则'||entry.schema
  if(kind==='缩写'){
    const body=source.replace(/\s+as\s+"[^"]+"[^;]*;$/, ';')
    const m=body.match(/^abbr ([\w.]+)(?:\s*\(([^()]*)\))?\s*:\s*[\w.]+\s*=\s*(.+);$/)
    if(!m)return
    const args=m[2]?.match(/\$\w+/g)||[]
    bottom=m[1]+(args.length?'('+args.join(',')+')':'')+' := '+m[3]
  } else if(entry.statement) {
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
  // Keep source syntax before numeral compression and mathematical layout.
  let signature
  if(entry.name && kind!=='缩写'){
    const params=source.match(/^\w+\s+(?:(?:schema|scheme)\s+)?[\w.]+\s*(\([^()]*\))/)?.[1]||''
    signature=entry.name+params+' : '+bottom.trim()
  }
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
  const tokensTex=(s,marks)=>s.replace(/"[^"]*"|\$?[A-Za-z_][A-Za-z_0-9.]*|:=|->|=>|[^\s]/gu,t=>{
    if(t.startsWith('"'))return '\\texttt{'+t.slice(1,-1).replace(/[\\{}%#&_$^~]/g,'\\$&')+'}'
    if(t===':=')return ':='
    const alias=marks?.get(t)
    if(alias) return alias.embedded??displayTex(alias)
    const indexed=t.match(/^\$?([a-zA-Z]+)_([a-zA-Z]+|\d+)$/)
    const greek=marks?.get('@greek')
    if(greek&&!t.startsWith('$')&&greekTex(indexed?indexed[1]:t)&&
       (!indexed||greek.sub==='num'&&/^\d+$/.test(indexed[2])||greek.sub==='any'&&/^[A-Za-z]+$/.test(indexed[2])))
      return indexed?greekTex(indexed[1])+'_{'+indexed[2]+'}':greekTex(t)
    if(indexed){
      const base=indexed[1],sub=indexed[2]
      const head=(t.startsWith('$')&&greekTex(base))||base
      return head+'_{'+sub+'}'
    }
    if(t==='[')return '\\;['
    if(t===']')return ']\\;'
    const mark=punctuation(t)
    if(mark)return mark
    if(/^[A-Za-z_$]/.test(t) && t!=='$') {
      if(t.startsWith('$')&&greekTex(t.slice(1)))return greekTex(t.slice(1))
      const name=display(t).replace(/_/g,'\\_')
      if(name.length===1) return name
      return (t.startsWith('$')?'\\mathit{':'\\mathrm{')+name+'}'
    }
    if(/[{}$%#&]/.test(t)) return '\\'+t
    return t
  })
  function callsTex(s,marks,depth=0){
    if(depth>32||!marks)return tokensTex(s,marks)
    const re=/\$?[\w.]+\s*\(/g
    let start=0,out=''
    for(let m;(m=re.exec(s));){
      const spec=marks.get('@display:'+m[0].slice(0,-1).trim())
      if(!spec)continue
      const args=[]
      let i=re.lastIndex,begin=i,level=1
      for(;i<s.length;i++){
        if('(['.includes(s[i]))level++
        if(')]'.includes(s[i])&&!--level)break
        if(level===1&&s[i]===','){args.push(s.slice(begin,i));begin=i+1}
      }
      if(level)break
      if(i>begin)args.push(s.slice(begin,i))
      if(args.length!==spec.params.length)continue
      const values=args.map(a=>callsTex(a,marks,depth+1))
      if(values.some(v=>v.length>12000))return tokensTex(s,marks)
      out+=tokensTex(s.slice(start,m.index),marks)+displayTex(spec.parts.map(p=>
        p.slot<0?p:{math:true,text:values[p.slot]}))
      start=re.lastIndex=i+1
    }
    return out+tokensTex(s.slice(start),marks)
  }
  // Apply a layout only if the complete input can be grouped unambiguously.
  // Incomplete source and unsupported notation keep their literal spelling.
  function notationTex(s,marks){
    if(!marks?.has('@notation'))return
    const ts=s.match(/"[^"]*"|\$?[\w.]+|:=|->|=>|[^\s]/gu)||[]
    if(!ts.length||ts.length>1024)return
    let pos=0
    const incomplete={}
    function take(expected){
      if(ts[pos]!==expected)throw incomplete
      pos++
    }
    function render(spec,args){
      if(!spec||spec.params.length!==args.length)throw incomplete
      let length=0
      const parts=spec.parts.map(p=>{
        const text=p.slot<0?p.text:args[p.slot]
        if((length+=text.length)>16000)throw incomplete
        return {math:p.math,text}
      })
      return displayTex(parts)
    }
    function parse(power,depth){
      if(depth>64||pos>=ts.length)throw incomplete
      const head=ts[pos++],op=marks.get('@op:'+head)
      let left
      if(head==='('){
        left='('+parse(0,depth+1)+')'
        take(')')
      }else if(op?.fix==='mixfix'){
        const args=[]
        for(const sep of op.after){
          args.push(parse(sep?0:op.power,depth+1))
          if(sep)take(sep)
        }
        left=render(op.spec,args)
      }else if(op?.fix==='binder'){
        const ids=[]
        while(/^\$?[\w.]+$/.test(ts[pos]||''))ids.push(tokensTex(ts[pos++],marks))
        if(!ids.length)throw incomplete
        take(',')
        left=parse(op.power,depth+1)
        for(const id of ids.reverse())left=render(op.spec,[id,left])
      }else if(op?.fix==='prefix'){
        left=render(op.spec,[parse(op.power,depth+1)])
      }else if(op)throw incomplete
      else if(ts[pos]==='('){
        pos++
        const args=[]
        if(ts[pos]!==')')for(;;){
          args.push(parse(0,depth+1))
          if(ts[pos]!==',')break
          pos++
        }
        take(')')
        const spec=marks.get('@display:'+head)
        left=spec?render(spec,args):tokensTex(head,marks)+'('+args.join(',')+')'
      }else left=tokensTex(head,marks)
      while(ts[pos]==='['&&ts[pos+2]===':='){
        pos++
        const name=ts[pos++]
        take(':=')
        left+='['+tokensTex(name,marks)+':='+parse(0,depth+1)+']'
        take(']')
      }
      while(pos<ts.length){
        const next=marks.get('@op:'+ts[pos])
        if(!next||next.power<power||['mixfix','prefix','binder'].includes(next.fix))break
        pos++
        if(next.fix==='postfix')left=render(next.spec,[left])
        else if(['infix','infixl','infixr','non','left','right'].includes(next.fix)){
          const right=parse(next.power+(['right','infixr'].includes(next.fix)?0:1),depth+1)
          left=render(next.spec,[left,right])
        }else throw incomplete
      }
      return left
    }
    try{
      const result=parse(0,0)
      if(pos===ts.length)return result
    }catch(e){if(e!==incomplete)throw e}
  }
  function formula(s,marks,depth=0){
    if(depth>=64||!s.includes('[[')){
      const call=namedCalls(s,marks)
      return notationTex(call,marks)??callsTex(call,marks)
    }
    const openings=/\b([A-Za-z_][\w.]*)\s*\[\[/g
    const embedded=new Map(marks)
    let start=0,out='',m,id=0
    while((m=openings.exec(s))){
      const begin=openings.lastIndex
      let i=begin,level=2
      for(;i<s.length&&level;i++){
        if(s[i]==='[')level++
        if(s[i]===']')level--
      }
      if(level||s.slice(i-2,i)!==']]')break
      const body=s.slice(begin,i-2)
      const source=entry.sourceAliases?.(m[1])||marks
      let marker
      do{marker='DeltaEmbedded'+id++}while(s.includes(marker)||embedded.has(marker))
      embedded.set(marker,{embedded:sourceTex(m[1],body,formula(body,source,depth+1))})
      out+=s.slice(start,m.index)+marker
      start=openings.lastIndex=i
    }
    if(!start)return tokensTex(s,marks)
    return formula(out+s.slice(start),embedded,64)
  }
  function namedCalls(s,marks,depth=0){
    if(!marks||depth>=32)return s
    const calls=/\$?[\w.]+\s*\(/g
    let out='',start=0
    for(let m;(m=calls.exec(s));){
      const name=m[0].slice(0,-1).trim()
      if(marks.has('@display:'+name))continue
      const op=marks.get('@abbr:'+name)
      if(!op)continue
      let level=1,i=calls.lastIndex,begin=i
      const args=[]
      for(;i<s.length;i++){
        if(s[i]==='(')level++
        if(s[i]===')'&&!--level)break
        if(level===1&&s[i]===','){args.push(s.slice(begin,i).trim());begin=i+1}
      }
      if(level)continue
      args.push(s.slice(begin,i).trim())
      const [a,b]=args.map(arg=>namedCalls(arg,marks,depth+1))
      let result
      if(op.fix==='prefix'&&args.length===1)result=op.mark+' '+(/^\$?\w+$/.test(a)?a:'('+a+')')
      if(args.length===2&&['left','right','non','infix','infixl','infixr'].includes(op.fix))result='(('+a+') '+op.mark+' ('+b+'))'
      if(op.fix==='postfix'&&args.length===1)result='('+a+') '+op.mark
      if(args.length===2&&op.fix==='binder')result='('+op.mark+' '+a+', '+b+')'
      if(result){out+=s.slice(start,m.index)+result;start=calls.lastIndex=i+1}
    }
    return out+s.slice(start)
  }
  const literal=s=>formula(s,entry.aliases)
  const main=kind==='缩写'?literal(bottom.split(' := ')[0])+' := '+literal(bottom.slice(bottom.indexOf(' := ')+4)):!bar?literal(bottom):'\\dfrac{\\displaystyle '+premises.map(literal).join('\\qquad ')+'}{\\displaystyle '+literal(bottom)+'}'
  const notes=conditions.map(c=>conditionTex(c,entry.descriptions,literal))
  const wide=notes.some(n=>n.includes('\\text{'))&&width+notes.join('').length>52
  const tex=wide?'\\begin{array}{c}'+main+' \\\\ '+notes.join(' \\\\ ')+'\\end{array}':
    main+(side?'\\quad '+notes.join(', '):'')
  const note=entry.context && bottom!==entry.statement ?
    bottom.split('[')[0]+' 表示同一个句法模板，方括号表示填入的项。实际应用仍须通过侧条件检查。':''
  return {tex,plain,bar,note,signature,premises:top,conclusion,conditions:side}
}

// A source index for display only. Never infer proof validity from a match.
function deltaWords(source, imports=[], collect, grammars={}) {
  const help = {
    theorem:'定理',lemma:'引理',proposition:'命题',scheme:'证明模式',schema:'证明模式',
    language:'声明形式语言及其句法范畴。', system:'声明形式系统及其推导规则。',
    derive:'限制规则结论的句法范畴。', using:'指定系统使用的形式语言。',
    extends:'继承已有定义。', rule:'声明推导规则。应用时按顺序提供前提的证明。',
    condition:'声明系统的侧条件。规则用 where 调用，核验时按该系统的实现检查。源码中的声明本身不提供证明。',
    fresh:'FOL.fresh(x, p) 检查变量 x 是否不在公式 p 中自由出现。其他系统以各自实现为准。',
    instance:'FOL.instance(x, t, p, q) 检查把公式 p 中自由出现的 x 替换为项 t 后是否得到 q，并检查变量捕获。其他系统以各自实现为准。',
    'Syntax.instance':'Syntax.instance(p,x,t,q) 检查将 p 中自由出现的 x 安全替换为 t 后是否得到 q。',
    'Syntax.fresh':'Syntax.fresh(x,p) 检查 x 是否不在 p 中自由出现。',
    'Syntax.free':'Syntax.free(x,p) 检查 x 是否在 p 中自由出现。',
    'Syntax.occurs':'Syntax.occurs(x,p) 检查 x 是否在 p 中出现。',
    'Syntax.alpha':'Syntax.alpha(p,q) 检查两个表达式是否 α 等价。',
    'Syntax.freeFor':'Syntax.freeFor(t,x,p) 检查 t 能否安全地替换 p 中的 x。',
    display:'为记号、构造子或侧条件指定显示内容。成对的 $ 包围数学片段，其他文字照原样显示。',
    axiom:'声明零前提规则。', premise:'声明应用规则时需要的一个前提。',
    conclude:'声明应用规则后得到的结论。', proof:'给出证明，或引用已有证明。',
    by:'给出这一步的证明依据。', in:'指定证明所在的系统。',
    translation:'声明从源系统到目标系统的翻译。', fold:'按源句法结构分支翻译。',
    representation:'指定如何用目标系统的句法对象表示程序和执行记录。',
    internalize:'把程序或一次执行的记录编码为目标系统的对象。',
    verify:'核对已有编码与当前程序或执行记录是否一致，不产生定理。',
    where:'应用规则时必须通过的侧条件。', implement:'给出已声明侧条件的判定程序。',
    tactic:'声明或调用证明策略。', ruleset:'声明可供证明策略使用的规则集合。',
    map:'声明翻译中的表达式映射。', proofmap:'指定翻译推导时如何处理源规则。',
    binder:'声明绑定记号。',non:'不可结合的中缀记号。',
    'Syntax.subst':'Syntax.subst(p,x,t) 返回安全代入后的句法对象，不能直接用于 where。',
    unfold:'展开当前目标中的缩写或源系统引用。用 at 1 选择第一次出现，in 1 指定已核验的第 1 行，in * 同时展开目标与已有各行。',
    transfer:'沿指定翻译重建已有推导。', via:'指定迁移使用的翻译。',
    solving:'按原推导的节点编号补充证明。', '?':'待补的证明项。核验后可查看子目标。',
    auto:'尝试自动搜索证明。', expr:'声明表达式。', abbr:'声明句法缩写。',
    namespace:'在命名空间内声明内容。', open:'在当前作用域内使用命名空间的短名称。', module:'声明模块。', import:'导入模块。', as:'为记号指定构造子名称。',
    nat:'自然数。', ident:'标识符类别。', right:'右结合记号。', left:'左结合记号。',
    prefix:'前缀记号。', '::=':'给出句法范畴的产生式。', ':=':'给出定义或证明项。'
  }
  const kinds = {condition:'函数',theorem:'定理',lemma:'引理',proposition:'命题',language:'语言',system:'系统',rule:'规则',axiom:'公理',proof:'证明',
    representation:'表示方案',map:'表达式映射',proofmap:'推导映射',translation:'翻译',tactic:'策略',ruleset:'规则集',expr:'表达式',abbr:'缩写',module:'模块',fold:'结构翻译'}
  const tokens = [], defs = new Map(), stack = [], families = []
  const descriptions = {Greek:'希腊字母英文名，如 alpha、Beta',BigLetter:'单个大写字母 A–Z',SmallLetter:'单个小写字母 a–z',
    BigWord:'全大写字母的词',SmallWord:'全小写字母的词',Capitalized:'首字母大写，其后为小写字母',Any:'以字母开头的标识符'}
  const names = {Greek:{test:n=>/^[A-Za-z]+$/.test(n)&&!!greekTex(n)},SmallLetter:/^[a-z]$/,BigLetter:/^[A-Z]$/,SmallWord:/^[a-z]+$/,
    BigWord:/^[A-Z]+$/,Capitalized:/^[A-Z][a-z]+$/,Any:/^[a-zA-Z]/}
  let row = 1
  for (const m of source.matchAll(/\/\/[^\r\n]*|"[^"\r\n]*"?|\n|#[a-z]+(?:_#[a-z]+)?|\$?[a-zA-Z_][\w.]*|\d+|::=|:=|->|=>|[^\s]/gu)) {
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
  // Namespace braces delimit lexical opens, not rule or proof bodies.
  let opened=new Set(),prefix=''
  for(let i=0;i<tokens.length;i++){
    const t=tokens[i]
    if(t.scope?.namespace){
      if(t.text==='}'){
        opened=t.scope.saved
        prefix=t.scope.parent
      }
      t.scope=undefined
    }
    t.opened=opened
    t.prefix=prefix
    if(!t.scope&&t.text==='open'&&tokens[i+2]?.text===';')opened=new Set([...opened,tokens[i+1].text])
    if(t.text==='{'&&tokens[i-2]?.text==='namespace'){
      t.namespace=true
      t.saved=opened
      t.parent=prefix
      prefix=[prefix,tokens[i-1].text].filter(Boolean).join('.')
    }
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
  const greekSources=[source,...imports.map(i=>i.text)].map(s=>s.replace(/"[^"\n]*"|\/\/[^\n]*/g,' '))
  if(greekSources.some(s=>/ident\s*::\s*Greek\b/.test(s))){
    const indexed=greekSources.some(s=>/ident\s*::\s*Greek\s*\[\s*nat\s*\]/.test(s))
    for(const {text} of tokens){
      const glyph=greekTex(text)
      if(glyph&&(indexed||!/\d/.test(text)))aliases.set(text,[{text:glyph,math:true}])
    }
  }
  for(let i=0;i<tokens.length;i++) {
    if(at(i)!=='display' || !at(i+1)?.startsWith('"')) continue
    let j=i-1
    if(at(j)===')'){
      while(j>=0&&at(j)!=='(')j--
      j--
    }
    const bare=j>0&&['=','::=','|'].includes(at(j-1))&&/^\w+$/.test(at(j))
    if(!bare)j=i-1
    while(!bare&&j>=0 && !at(j).startsWith('"') && ![';','{','}','|'].includes(at(j))) j--
    if(!bare&&!at(j)?.startsWith('"')) continue
    const alias=at(i+1).slice(1,-1)
    if (alias.split('$').length%2===0) continue
    const parts=alias.split('$').map((text,n)=>({text,math:n%2===1}))
    const symbol=bare?at(j):at(j).slice(1,-1)
    tokens[i].displaySymbol=symbol
    aliases.set(symbol,parts)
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
    if(k==='abbr' && ['nat','#nat'].includes(at(i+1))){
      if(system && at(i+2)==='=' && at(i+4)==='|')
        numerals.set(system,{zero:at(i+3),succ:at(i+5)})
      tokens[i+1].hint='当前系统的数字缩写。只在对象表达式中展开，不改变优先级或步骤引用。'
      continue
    }
    if(language && /^\d+$/.test(k) && ['right','left','non','prefix','postfix','infix','infixl','infixr'].includes(at(i-1)))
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
    t.language=language
    t.owner = t.scope?.owner || proof
    if (k==='{' && !t.scope) t.owner = system || proof
    if (!t.scope && (k===';' || k==='}')) system = proof = undefined
    if (k==='}' && !t.scope?.scope) system = proof = language = undefined
    // Index the entire declaration before resolving uses, even in unchecked buffers.
    if(!t.scope && k==='symbol'){
      const ids=[]
      let j=i+1
      while(/^[A-Za-z_]\w*$/.test(at(j)||'')){
        ids.push(tokens[j++])
        if(at(j)!==',')break
        j++
      }
      if(!ids.length||tokens[j-1]!==ids.at(-1)||at(j)!==':')continue
      const sort=at(++j)
      if(!/^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$/.test(sort||''))continue
      let type=sort
      if(at(j+1)==='('){
        if(!/^\d+$/.test(at(j+2)||'')||at(j+3)!==')')continue
        type+='('+at(j+2)+')'
        j+=3
      }
      if(at(j+1)!==';' && tokens[j+1]?.row===tokens[j].row)continue
      for(const id of ids){
        const entry=add(id.text,'符号',i,j,t.prefix||undefined)
        entry.type=type
        entry.snippet=id.text+' : '+type
        entry.row=id.row
        entry.nameOffset=id.start
        id.declaration=entry
      }
      continue
    }
    if (k.startsWith('$') && at(i+1)===':' && at(i+2)) {
      // Parameter scopes also cover a rule's header before its opening brace.
      let j=t.boundary
      if (at(j)===':=') j=tokens[j+1]?.boundary??tokens.length
      add(k,'参数',i,i+2,null,[t.start,tokens[tokens[j]?.close??j]?.end??source.length])
    }
    let op=i+1
    if(language && !t.grammarRow && /^\$\w+$/.test(at(op)||'')){
      op++
      while(at(op)===',')op+=2
    }
    if (!t.grammarRow && (at(op)==='::='||(language&&at(i+1)==='+'&&at(i+2)==='='))) {
      const end=t.boundary
      const marks=new Set()
      const row={sort:k,language:defs.get(language)?.find(d=>d.kind==='语言')}
      for(let j=i;j<end;j++)tokens[j].grammarRow=row
      for(let j=i+1;j<op;j++)if(at(j).startsWith('$')){
        const rep=add(at(j),'参数',j,j,null,[tokens[j].start,tokens[j].end])
        rep.snippet=at(j)+' : '+language+'.'+k
        tokens[j].declaration=rep
      }
      for (let j=op+1;j<end;j++) {
        const name = at(j)
        const lexical=lexClass(name)
        if(lexical){
          families.push({...lexical,sort:k,language,row:tokens[j].row})
          tokens[j].family={...tokens[j],kind:'标识符类别',owner:language,
            detail:descriptions[lexical.kind]+(lexical.sub?'，可带下标 #'+lexical.sub:'')}
        }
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
        const mark=name.startsWith('"')&&at(j-1)!=='display'
        const first=['|','::='].includes(at(j-1))||(j===i+3&&at(i+1)==='+')
        const ctor=at(j-1)==='as'||(first&&name!==k&&name!=='ident'&&/^[A-Za-z_]/.test(name))
        if(mark&&marks.has(name))continue
        if(mark)marks.add(name)
        if(mark||ctor){
          const symbol=mark?name.slice(1,-1):name
          const member=add(symbol,mark?'记号':'构造子',i,end,language)
          if(member){
            member.sort=k
            if(ctor){
              let a=j,b=j
              while(a>op+1&&at(a-1)!=='|')a--
              while(b+1<end&&!['|','as','display','binds'].includes(at(b+1)))b++
              const raw=source.slice(tokens[a].start,tokens[b].end)
              const args=at(j-1)==='as'
                ?source.slice(tokens[a].start,tokens[j-1].start).replace(/"[^"]*"|\$\w+\s*:/g,' ').match(/\w+/g)||[]
                :raw.match(/^[^(]+\((.*)\)$/)?.[1].split(',').map(x=>x.trim()).filter(Boolean)||[]
              member.signature=name+(args.length||at(j+1)==='('? '('+args.join(', ')+')':'')+' : '+language+'.'+k
            }
            member.language=defs.get(language)?.find(d=>d.kind==='语言')
          }
        }
      }
      const sort=at(op)==='::='&&add(k,'句法范畴',i,end,language)
      if(sort)sort.language=defs.get(language)?.find(d=>d.kind==='语言')
    }
    if (!Object.hasOwn(kinds,k) || (theorem && !proofHeader)) continue
    if ((k==='tactic'||k==='ruleset') && (t.scope || at(i+2)!=='in')) continue
    const n = i+(schema?2:1)
    if(k==='expr'&&at(n)?.startsWith('"')){
      const end=at(t.boundary)===':='?tokens[t.boundary+1]?.boundary:t.boundary
      if(end<tokens.length)add(at(n),kinds[k],i,end)
      continue
    }
    if (!/^[A-Za-z_$]/.test(at(n)||'')) continue
    const j=t.boundary
    const block=k==='system'||k==='language'
    const last = (block||k==='rule') && at(j)==='{' ? (tokens[j].close??j) : j-(at(j)===';'?0:1)
    const owner = ['axiom','rule','condition'].includes(k)?system:theorem?proof:k==='abbr'?t.prefix||undefined:undefined
    const entry=add(at(n),kinds[k],i,last,owner)
    if(entry)tokens[n].declaration=entry
    if(entry&&t.prefix&&(block||k==='abbr')){
      entry.qualified=t.prefix+'.'+entry.name
      defs.set(entry.qualified,[entry])
    }
    if(entry&&k==='abbr'){
      for(let pos=n+1;pos<last;pos++){
        if(at(pos)==='as'&&at(pos+1).startsWith('"')){
          const mark=at(pos+1).slice(1,-1)
          add(mark,'缩写',i,last,owner)
          if(aliases.has(mark))aliases.set('@abbr:'+at(n),{mark,fix:at(pos+2)})
        }
      }
    }
    if(entry&&k==='rule')entry.system=defs.get(system)?.find(d=>d.kind==='系统')
    if(entry && block && tokens[j]?.close!==undefined) {
      entry.snippet=source.slice(t.start,tokens[last].end)
      entry.endLine=tokens[last].row
      entry.scoped=k==='language'
      for(let pos=n+1;pos<j;pos++){
        if(['using','extends'].includes(at(pos))){
          const key=at(pos+1)
          entry.base=t.prefix&&defs.has(t.prefix+'.'+key)?t.prefix+'.'+key:key
        }
      }
      if(k==='language'){
        entry.marks=new Map()
        for(let pos=j+1;pos<last;pos++){
          const lexical=lexClass(at(pos))
          if(lexical?.kind==='Greek')entry.marks.set('@greek',lexical)
          // An unaliased production masks same-spelled aliases from other languages.
          if(at(pos).startsWith('"')&&at(pos-1)!=='display')
            entry.marks.set(at(pos).slice(1,-1),null)
          if(['::=','|','as'].includes(at(pos-1))&&/^[A-Z]/.test(at(pos)))
            entry.marks.set(at(pos),null)
          if(tokens[pos].displaySymbol)entry.marks.set(tokens[pos].displaySymbol,tokens[pos+1].alias)
        }
      }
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
  // Pair ordinary brackets too: mixfix terms may close immediately before ]].
  // Attach the span to tokens so a lookup also covers gaps between them.
  const brackets=[]
  for(let i=0;i<tokens.length;i++){
    if(at(i)==='[')brackets.push(i)
    if(at(i)!==']'||!brackets.length)continue
    const open=brackets.pop()
    tokens[open].close=i
    if(!/^[A-Za-z_][\w.]*$/.test(at(open-1)||'')||at(open+1)!=='['||
       tokens[open+1].close!==i-1||i<=open+3)continue
    const quote={system:at(open-1),start:tokens[open+1].end,end:tokens[i-1].start}
    for(let j=open+1;j<i-1;j++){
      if(tokens[j].quote)j=tokens[j].quote.last
      else tokens[j].quote=quote
    }
    quote.last=i-2
  }
  const displays=displayBlocks([...imports.map(i=>i.text),source],source)
  for(const [name,model] of Object.entries(grammars||{})){
    const local=name.startsWith(at(1)+'.')&&at(0)==='module'?name.slice(at(1).length+1):name
    const lang=(defs.get(local)||external.get(name)||[]).find(d=>d.kind==='语言')
    if(!lang?.marks)continue
    const table=new Map(),seen=new Set()
    for(let g=model;g&&!seen.has(g);g=g.base&&Object.hasOwn(grammars,g.base)?grammars[g.base]:null){
      seen.add(g)
      for(const [ctor,{params,text}] of Object.entries(g.displays)){
        if(table.has(ctor))continue
        const parts=text.split('$').map((text,i)=>({text,math:i%2===1,slot:i%2?params.indexOf('$'+text):-1}))
        table.set(ctor,{params,parts,symbol:parts.filter(p=>p.slot<0&&p.text.trim())})
      }
    }
    lang.checked={rows:model.rows,table}
    // Imported members may point at the original entry rather than its file-qualified copy.
    if(lang.file)for(const row of model.rows){
      for(const d of external.get(name+'.'+row.sort)||[])if(d.language)d.language.checked=lang.checked
    }
    displays.set(local,table)
    for(const row of model.rows)for(const arm of row.choices){
      if(arm.alias!==undefined)lang.marks.set(arm.operator?.symbol||arm.name,
        arm.alias.split('$').map((text,i)=>({text,math:i%2===1})))
    }
  }
  for(const [name,table] of displays){
    const lang=(defs.get(name)||external.get(name)||[]).find(d=>d.kind==='语言')
    if(!lang?.marks)continue
    for(const [ctor,spec] of table){
      lang.marks.set('@display:'+ctor,spec)
      lang.marks.set('@display:'+name+'.'+ctor,spec)
      const abbr=(defs.get(name+'.'+ctor)||external.get(name+'.'+ctor)||defs.get(ctor)||external.get(ctor)||[])
        .find(d=>d.kind==='缩写'&&(!d.owner||d.owner===name))
      if(abbr){
        abbr.aliases=new Map(abbr.aliases)
        abbr.aliases.set('@display:'+ctor,spec)
        const mark=abbr.snippet.match(/\bas\s+"([^"]+)"/)?.[1]
        if(mark){
          const [,fix,power]=abbr.snippet.match(/\bas\s+"[^"]+"\s+(\w+)\s*(\d*)/)||[]
          lang.marks.set(mark,spec.symbol)
          lang.marks.set('@notation',true)
          lang.marks.set('@op:'+mark,{fix,power:Number(power),spec})
        }
      }
      if(!spec.params.length){
        lang.marks.set(ctor,spec.symbol)
        lang.marks.set(name+'.'+ctor,spec.symbol)
      }
    }
    if(lang.checked){
      for(const row of lang.checked.rows)for(const arm of row.choices){
        const op=arm.operator
        if(!op)continue
        const spec=table.get(arm.name)
        if(spec)lang.marks.set(op.symbol,spec.symbol)
        if(!table.size)continue
        let params=[],parts=[]
        for(const item of productionParts(arm)){
          if(item.sort){
            parts.push({slot:params.length,math:true})
            params.push(item.sort)
          }else{
            const alias=lang.marks.get(item.text)
            parts.push({slot:-1,math:true,text:alias?displayTex(alias):punctuation(item.text)||item.text})
          }
        }
        lang.marks.set('@notation',true)
        lang.marks.set('@op:'+op.symbol,{...op,spec:spec?.params.length?spec:{params,parts}})
      }
      continue
    }
    // Read all operators, including unformatted ones embedded in a template.
    // Keep each separator attached to its preceding operand, as in Parser::Op.
    const fragments=[],seen=new Set()
    for(let d=lang;d&&!seen.has(d);){
      seen.add(d)
      fragments.unshift(d.snippet)
      const key=d.module&&external.has(d.module+'.'+d.base)?d.module+'.'+d.base:d.base
      d=(defs.get(key)||external.get(key)||[]).find(x=>x.kind==='语言')
    }
    const grammar=fragments.join('\n').replace(/"[^"]*"|\/\/[^\n]*/g,x=>x.startsWith('/')?'':x)
    for(const m of grammar.matchAll(/((?:"[^"]*"|[^";|{}])*)\bas\s+(\w+)(?:\s+(prefix|postfix|infix[lr]?|left|right|non|binder|mixfix)\b(?:\s+(\d+))?)?/g)){
      const [,raw,ctor,kind,power]=m
      const pattern=raw.split(/::=|\+=/).pop().replace(/\(\s*\$\w+\s*:\s*(\w+)\s*\)/g,' $1 ')
      const tokens=pattern.match(/"[^"]+"|\w+/g)||[]
      const symbol=tokens.find(t=>t.startsWith('"'))?.slice(1,-1)
      if(!symbol)continue
      const after=[],literal=[],params=[]
      for(const t of tokens){
        if(t.startsWith('"')){
          if(params.length)after[params.length-1]=t.slice(1,-1)
          literal.push({text:tokensTexLiteral(t.slice(1,-1)),slot:-1,math:true})
        }else{
          literal.push({slot:params.length,math:true})
          params.push(t)
          after.push('')
        }
      }
      const fix=kind==='prefix'&&params.length===2?'binder':kind||'mixfix'
      if(fix==='binder'&&!table.get(ctor)?.params.length)
        literal.splice(2,0,{text:',',slot:-1,math:true})
      const spec=table.get(ctor)
      if(!spec&&!lang.snippet.includes(m[0]))continue
      if(spec)lang.marks.set(symbol,spec.symbol)
      lang.marks.set('@notation',true)
      lang.marks.set('@op:'+symbol,{fix,power:Number(power||0),after,
        spec:spec?.params.length?spec:{params,parts:literal}})
      function tokensTexLiteral(t){
        const alias=lang.marks.get(t)
        return alias?displayTex(alias):punctuation(t)||t.replace(/[\\{}%#&_$]/g,'\\$&')
      }
    }
  }
  function sourceAliases(system){
    const seen=new Set(),result=new Map(aliases),languages=[]
    let key=system
    while(key&&!seen.has(key)){
      seen.add(key)
      const choices=(defs.get(key)||external.get(key)||[]).filter(d=>d.kind==='系统'||d.kind==='语言')
      if(choices.length!==1)break
      const d=choices[0]
      if(d.marks)languages.push(d.marks)
      key=d.base
      if(key&&d.module&&external.has(d.module+'.'+key))key=d.module+'.'+key
    }
    for(const marks of languages.reverse())for(const [symbol,parts] of marks){
      if(parts)result.set(symbol,parts)
      else result.delete(symbol)
    }
    return result
  }
  function scopedEntry(d){
    const system=['系统','语言'].includes(d.kind)?d.qualified||d.name:d.owner
    if(!system)return {...d,sourceAliases}
    const key=d.module?d.module+'.'+system:system
    const marks=sourceAliases(key)
    if(d.kind==='缩写'&&d.aliases?.has('@display:'+d.name))
      marks.set('@display:'+d.name,d.aliases.get('@display:'+d.name))
    return {...d,aliases:marks,sourceAliases}
  }
  function quotation(q){
    if(q.word)return q.word
    const {start,end,system}=q,text=source.slice(start,end)
    const statement=text.replace(/\/\/[^\n]*/g,' ').replace(/\s+/g,' ').trim()
    const rule=inference({snippet:'',statement,premises:[],aliases:sourceAliases(system),sourceAliases})
    if(!rule)return
    rule.tex=sourceTex(system,statement,rule.tex)
    rule.plain='('+rule.plain+') ['+system+']'
    return q.word={start,end,text,kind:'翻译源式',system,rule,detail:rule.plain}
  }
  function matchesFamily(name,f){
    if(!f.raw)return names[f.kind].test(f.indexed?name.replace(/\d+$/,''):name)
    const m=name.match(/^([A-Za-z]+)(?:_([A-Za-z]+|\d+))?$/)
    return m&&names[f.kind].test(m[1])&&(!m[2]||f.sub&&(f.sub==='num'?/^\d+$/.test(m[2]):names[lexKinds[f.sub]].test(m[2])))
  }
  // Editing rolls the manual checker back. Only reject spellings when a
  // complete, unambiguous local grammar supplies all possible classes.
  inspect.spelling=[]
  for(const t of tokens){
    const d=t.declaration
    if(d?.kind!=='符号')continue
    const type=d.type.replace(/\(\d+\)$/,'')
    const local=type.split('.').pop()
    const choices=(defs.get(local)||[]).filter(x=>x.kind==='句法范畴'&&
      (type===local||type===x.owner+'.'+local))
    if(choices.length!==1||external.has(type))continue
    const sort=choices[0]
    if(!sort.language?.endLine||sort.language.base||sort.row>d.row)continue
    const allowed=families.filter(f=>f.raw&&f.language===sort.owner&&f.sort===local)
    if(!allowed.length||allowed.some(f=>matchesFamily(d.name,f)))continue
    d.spellingError=true
    inspect.spelling.push({start:t.start,end:t.end,
      message:d.name+' 不符合 '+type+' 的标识符格式 '+allowed.map(f=>f.raw).join(' | ')})
  }
  function inspect(offset, trailing=false) {
    let lo=0, hi=tokens.length
    while (lo<hi) {
      const mid=(lo+hi)>>>1
      if (tokens[mid].start<=offset) lo=mid+1
      else hi=mid
    }
    let t=tokens[lo-1]
    if(t?.quote&&offset>=t.quote.start&&offset<t.quote.end)return quotation(t.quote)
    if (trailing && t?.start===offset && /^[;(),{}]$/.test(t.text)) t=tokens[lo-2]
    if (!t || offset>t.end || (!trailing && offset===t.end) || /^[;(),{}]$/.test(t.text)) return
    // Resolve the enclosing production even for punctuation, display strings
    // and repeated mixfix delimiters that do not have a unique symbol entry.
    const row=t.grammarRow
    const rowModel=sort=>row?.language?.endLine?
      deltaWords.definition(row.language,source,imports,sort):undefined
    if(t.family)return {...t.family,production:rowModel(row.sort)}
    if(t.hint) return {start:t.start,end:t.end,text:t.text,detail:t.hint,production:row&&rowModel(row.sort)}
    const {start,end,text}=t
    if(text.startsWith('"')&&!row&&!t.alias){
      const quoted=(defs.get(text)||external.get(text))?.find(d=>d.kind==='表达式')
      if(quoted)return {start,end,text,code:text.slice(1,-1),detail:quoted.snippet,kind:quoted.kind}
    }
    const name = text.replace(/^"|"$/g,'')
    let matches = (defs.get(name)||[]).filter(d=>!d.scope || (start>=d.scope[0] && start<d.scope[1]))
    if (!matches.length && name.includes('.')) {
      const [owner,key]=name.split('.')
      if (name===owner+'.'+key) matches=(defs.get(key)||[]).filter(d=>d.owner===owner)
    }
    if (!matches.length) matches=external.get(name)||[]
    if (!matches.length) matches=[...t.opened].flatMap(ns=>external.get(ns+'.'+name)||defs.get(ns+'.'+name)||[])
    if(t.declaration)matches=[t.declaration]
    else if(!name.includes('.')){
      const opened=matches.filter(d=>t.opened.has(d.owner)||t.opened.has(d.module))
      if(opened.length)matches=opened
    }
    const prev=at(lo-2)
    const kind=prev==='language'?'语言':prev==='system'||prev==='in'?'系统':
      prev==='using' && at(lo-4)==='system'?'语言':undefined
    if(kind && matches.some(d=>d.kind===kind)) matches=matches.filter(d=>d.kind===kind)
    matches=matches.filter(d=>d.kind!=='构造子'||!matches.some(x=>
      x.kind==='句法范畴'&&x.owner===d.owner&&x.file===d.file))
    if(!t.language&&!t.declaration&&matches.some(d=>d.language?.scoped)){
      const scope=(defs.get(t.owner)||external.get(t.owner))?.find(d=>d.kind==='系统')?.base
      const visible=matches.filter(d=>scope?d.language?.name===scope:!d.language?.scoped)
      if(visible.length)matches=visible
    }
    const local = matches.filter(d=>d.owner && d.owner===t.owner)
    if (local.length) matches=local
    const sorts=matches.filter(d=>d.kind==='句法范畴'&&d.owner===t.language)
    if(sorts.length)matches=sorts
    let detail
    if (matches.length) {
      detail = matches.slice(0,4).map(d=>d.kind+(d.file?' · '+d.file:'')+(d.owner?' · '+d.owner:'')+' · 第 '+d.row+' 行\n'+d.snippet).join('\n\n')
      if (matches.length>1) detail = '共有 '+matches.length+' 个同名候选\n'+detail
    } else if (Object.hasOwn(help,name)) detail=help[name]
    else if (/^\d+$/.test(name)) detail='数字'
    else if (name.startsWith('$')) detail='元变量或表达式引用'
    else {
      const options = families.filter(f=>matchesFamily(name,f)).slice(0,4)
      detail=options.length?'按拼写匹配的候选范畴\n'+options.map(f=>
        f.language+'.'+f.sort+' · '+(f.raw||'ident::'+f.kind+(f.indexed?'[nat]':''))+' · 第 '+f.row+' 行').join('\n'):'本文件未找到对应声明'
    }
    let rule=matches.length===1?inference(scopedEntry(matches[0])):undefined
    if(rule?.conditions&&matches[0].system?.endLine){
      const sys=deltaWords.definition(scopedEntry(matches[0].system),source,imports)
      const law=sys?.laws?.find(l=>l.name===matches[0].name)
      if(law)rule.tex=law.tex
    }
    if(rule&&matches[0].kind!=='缩写') {
      const d=matches[0]
      const title={规则:'Rule',公理:'Axiom',定理:'Theorem',引理:'Lemma',命题:'Proposition',证明:'Theorem'}[d.kind]
      rule.label=title+(d.schema?' Schema ':' ')+[d.module,d.owner,d.name].filter(Boolean).join('.')
    }
    const entry=matches.length===1?matches[0]:null
    const definition=entry && ['系统','语言'].includes(entry.kind)
    if(definition) detail=entry.grammar||entry.snippet
    const alias=t.alias||(!entry||entry.kind==='记号'?aliases.get(name)||entry?.aliases.get(name):undefined)||
      (entry?.kind==='记号'?[{text:name,math:false}]:undefined)
    const parent=entry?.language||(definition?entry:null)
    let model
    if(row)model=rowModel(entry?.kind==='句法范畴'?entry.name:row.sort)
    else if(parent?.endLine)model=deltaWords.definition(scopedEntry(parent),source,imports,entry?.language?(entry.sort||entry.name):null)
    const production=model?.tex!==undefined?model:null
    return {start,end,text,entry,detail,alias,rule,definition:!row&&definition,production,grammar:entry?.grammar,file:entry?.file,kind:entry?.kind,owner:entry?.owner,row:entry?.row,snippet:entry?.snippet}
  }
  inspect.formula=(system,text)=>{
    if(!system||!text||text.length>4096||text.includes('?'))return
    const marks=sourceAliases(system)
    if(!marks.has('@notation')&&![...marks.keys()].some(k=>k.startsWith('@display:')))return
    return inference({snippet:'',statement:text,premises:[],aliases:marks,sourceAliases})?.tex
  }
  inspect.atLine=line=>{
    for(const list of defs.values())for(const d of list)
      if(['语言','系统'].includes(d.kind)&&d.endLine===line){
        const result=definition(scopedEntry(d),source,imports)
        if(result?.tex!==undefined)return {name:d.name,...result}
      }
  }
  // Both editors consume the same hover model. Keep raw lookup available
  // for the design gallery and for diagnostics that need spelling candidates.
  const lineStarts=[0]
  for(let i=0;i<source.length;i++)if(source[i]==='\n')lineStarts.push(i+1)
  inspect.hover=(offset,diagnostics=[])=>{
    const w=inspect(offset)
    if(!w)return
    const {start,end,text,entry:d}=w
    if(d?.spellingError)return
    for(const issue of diagnostics){
      if(issue.severity!==1||!issue.data?.rejectPreview)continue
      const {start:a,end:b}=issue.range
      const from=lineStarts[a.line]+a.character,to=lineStarts[b.line]+b.character
      if(start<to&&end>from)return
      // A later use may resolve to a symbol rejected on an earlier line.
      if(d&&!d.file&&d.nameOffset>=from&&d.nameOffset<to)return
    }
    const card=(kind,name,math,code,description,grammar)=>({
      start,end,text,title:kind&&{kind,name},math,code,description,grammar
    })
    if(w.kind==='翻译源式')return card(null,null,w.rule)
    if(text==='#nat'&&w.detail.includes('数字缩写'))
      return card('Abbreviation','#nat',null,'#nat = #nat.0 | #nat.S',
        '将自然数写成零和后继的有限复合。0 表示零，每增加 1 就再应用一次后继构造子。')
    if(w.kind==='标识符类别')return card('Identifier Class',text,null,null,w.detail)
    if(!d){
      if(text.startsWith('Syntax.')&&Object.hasOwn(help,text)){
        const [,signature,desc]=help[text].match(/^(\S+)\s+(.+)$/)
        return card('Function',text,null,signature,desc)
      }
      return
    }
    const full=[d.module,d.owner,d.name].filter(Boolean).join('.')
    const formula=(statement,marks)=>inference({snippet:'',statement,premises:[],aliases:marks||aliases,sourceAliases})
    if(d.kind==='符号'){
      const sort=d.type.replace(/\(\d+\)$/,'')
      const options=(defs.get(sort)||external.get(sort)||[]).filter(x=>x.kind==='句法范畴')
      const visible=options.filter(x=>x.owner===d.owner)
      const chosen=visible.length===1?visible:options
      const lang=chosen.length===1?chosen[0].owner:sort.split('.').slice(0,-1).join('.')
      const type=lang&&!sort.includes('.')?lang+'.'+d.type:d.type
      return card('Symbol',d.type,formula(d.name,lang?sourceAliases(lang):aliases),d.name+' : '+type)
    }
    if(d.kind==='函数'){
      const desc=d.snippet.match(/\bdisplay\s+"([^"]+)"/)?.[1]
      return card('Function',full,null,d.snippet.match(/^condition\s+([^(]+\([^)]*\))/)?.[1]||d.name,desc)
    }
    if(d.kind==='构造子'||d.kind==='缩写'){
      const abbr=d.kind==='缩写'
      const sig=abbr?d.snippet.replace(/^abbr\s+/,'').split('=')[0].trim():d.signature
      const name=abbr?sig.split('(')[0].trim():d.name
      const title=[d.module,d.owner,name].filter(Boolean).join('.')
      if(!abbr){
        // Select the actual production, including its representative names,
        // display template, argument order and repeated fields.
        const model=w.production
        const parts=model?.rows?.find(r=>r.sort===d.sort)?.choices[model.constructors.get(name)]
        const math=parts?.length?{tex:parts.map(p=>p.tex).join(' '),plain:sig}:null
        return card('Constructor',title,math,sig)
      }
      const args=sig.match(/\$\w+/g)||[]
      const call=name+(args.length?'('+args.join(',')+')':'')
      return card('Abbreviation',title,formula(call,scopedEntry(d).aliases),sig)
    }
    if(w.rule?.label){
      const i=w.rule.label.lastIndexOf(' ')
      return card(w.rule.label.slice(0,i),w.rule.label.slice(i+1),w.rule,w.rule.signature)
    }
    const kinds={语言:'Language',系统:'System',句法范畴:'Category',记号:'Notation',参数:'Metavariable',
      表达式:'Expression',翻译:'Translation',策略:'Tactic',规则集:'Ruleset',模块:'Module',
      表示方案:'Representation',表达式映射:'Map',推导映射:'Proofmap',结构翻译:'Fold'}
    if(!kinds[d.kind])return
    const grammar=['语言','系统','句法范畴','记号'].includes(d.kind)?w.production:null
    return card(kinds[d.kind],full,d.kind==='参数'?formula(d.name):null,grammar?null:d.snippet.split('{')[0].trim(),null,grammar)
  }
  return inspect
}
deltaWords.sameSources=(a,b)=>a?.length===b.length && b.every((d,i)=>
  d.file===a[i].file && d.text===a[i].text)
if (typeof module!=='undefined') module.exports=deltaWords

// Display only. Resolve the entire chain before printing any production.
function productionParts(arm){
  const lit=text=>({text})
  if(arm.kind==='Includes')return [{sort:arm.value}]
  if(!arm.fields)return [lit(arm.value||'identifier')]
  const op=arm.operator, mark={text:op?.symbol||arm.name,mark:true}
  const args=arm.fields.map(({sort})=>({sort}))
  if(!op){
    const parts=[mark]
    if(!args.length)return parts
    parts.push(lit('('))
    args.forEach((a,i)=>{
      if(i)parts.push(lit(','))
      parts.push(a)
      if(arm.fields[i].repeat)parts.push(lit(','),lit('...'),lit(','),a)
    })
    return parts.concat(lit(')'))
  }
  if(op.fix==='prefix')return [mark,args[0]]
  if(op.fix==='postfix')return [args[0],mark]
  if(op.fix==='binder')return [mark,...args]
  if(op.fix==='mixfix')return [mark,...args.flatMap((a,i)=>op.after[i]?[a,lit(op.after[i])]:[a])]
  return [args[0],mark,args[1]]
}
function definition(w,text,imports=[],onlySort=null){
  const kind=w.kind==='语言'?'language':'system'
  const clean=s=>s.replace(/"[^"\n]*"|\/\/[^\n]*/g,v=>v.startsWith('/')?'':v)
  const sources=w.checked?[]:[clean(text),...imports.map(i=>clean(i.text))]
  const bodies=[],seen=new Set(),displays=w.checked?null:displayBlocks(sources.reverse(),clean(text))
  const notation=w.checked?.table||new Map()
  let src=w.checked?'':clean(w.snippet)
  while(src){
    const m=src.match(/^(language|system)\s+([\w.]+)(?:\s+scoped)?(?:\s+(using|extends)\s+([\w.]+))?\s*\{([\s\S]*)\}$/)
    if(!m||seen.has(m[2]))return
    seen.add(m[2])
    const target=w.name===m[2]&&w.qualified?w.qualified:m[2]
    for(const [key,spec] of displays.get(w.module?w.module+'.'+target:target)||[])if(!notation.has(key))notation.set(key,spec)
    bodies.unshift(m[5])
    if(m[3]!=='extends')break
    const parents=[]
    for(const file of sources){
      for(const h of file.matchAll(/\b(language|system)\s+([\w.]+)(?:\s+scoped)?(?:\s+(?:using|extends)\s+[\w.]+)?\s*\{/g)){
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
    const laws=[],descriptions=new Map()
    let nat
    for(const body of bodies){
      let rest=body.trim()
      while(rest){
        // A condition may contain nested match blocks and internal semicolons.
        if(/^condition\b/.test(rest)){
          const desc=rest.match(/^condition\s+(\w+)\s*\(([^()]*)\)\s*display\s+"([^"]+)"/)
          if(desc)descriptions.set(desc[1],{params:desc[2].match(/\$\w+/g)||[],text:desc[3]})
          let depth=0,end=0
          for(const token of rest.matchAll(/"[^"]*"|[{};]/g)){
            if(token[0]==='{')depth++
            if(token[0]==='}')depth--
            if(!depth&&['}',';'].includes(token[0])){end=token.index+1;break}
          }
          if(!end)return
          rest=rest.slice(end).trim()
          continue
        }
        const m=rest.match(/^(?:(?:derive|abbr\s+#?nat)\s+[^;]+;|(axiom|rule)\s+(\w+)\s*(?:\([^()]*\))?\s*(?::[^;]+;|\{[^{}]*\}))/)
        if(!m)return
        const digits=m[0].match(/^abbr\s+#?nat\s*=\s*(\w+)\s*\|\s*(\w+)/)
        if(digits)nat={zero:digits[1],succ:digits[2]}
        if(m[1]){
          const rule=inference({kind:m[1]==='rule'?'规则':'公理',snippet:m[0],aliases:w.aliases,sourceAliases:w.sourceAliases,nat,descriptions})
          if(!rule)return
          laws.push({name:m[2],tex:rule.tex,plain:rule.plain})
        }
        rest=rest.slice(m[0].length).trim()
      }
    }
    const lines=laws.map(l=>'\\mathsf{'+tex(l.name)+'}&\\quad '+l.tex)
    return {laws,tex:lines.length?aligned(lines).slice(2,-2):''}
  }
  const preferred=new Map(),rules=new Map()
  for(const row of w.checked?.rows||[]){
    preferred.set(row.sort,row.names)
    rules.set(row.sort,row.choices.map(a=>a.kind==='IdentifierClass'?
      (a.value.startsWith('#')?a.value:'ident::'+a.value):a))
  }
  for(const body of bodies)for(const line of body.match(/(?:"[^"]*"|[^";])+/g)||[]){
    if(!line.trim())continue
    const m=line.trim().match(/^(\w+)(?:\s+(?<names>\$\w+(?:\s*,\s*\$\w+)*))?\s*(::=|\+=)\s*([\s\S]+)$/)
    if(!m||rules.has(m[1])!==(m[3]==='+='))return
    if(m.groups.names)preferred.set(m[1],m.groups.names.replace(/\$/g,'').split(/\s*,\s*/))
    const arms=rules.get(m[1])||[]
    for(const chunk of m[4].match(/(?:"[^"]*"|[^"|])+/g)||[]){
      const raw=chunk.trim()
      if(!raw)continue
      if(!lexClass(raw)&&!/^ident::/.test(raw)&&!/^["\w]/.test(raw))return
      arms.push(raw)
    }
    rules.set(m[1],arms)
  }
  const used=new Set([...preferred.values()].flat()),slots=new Map()
  for(const sort of rules.keys()){
    slots.set(sort,(preferred.get(sort)||[]).map(key=>({sort,key,
      tex:greekTex(key)||key.replace(/_/g,'\\_')})))
  }
  function slot(sort,i){
    const list=slots.get(sort)
    if(!list[i]){
      const base=sort[0].toLowerCase()
      let key,j=0
      do {
        const letter=String.fromCharCode(97+((/^[a-z]$/.test(base)?base.charCodeAt(0)-97:0)+j)%26)
        key=letter+(j<26?'':Math.floor(j/26))
        j++
      }while(used.has(key))
      used.add(key)
      list.push({sort,key,tex:key.replace(/(\d+)$/,'_{$1}')})
    }
    return list[i]
  }
  for(const sort of rules.keys())slot(sort,0)
  const rows=[],constructors=new Map()
  for(const [sort,arms] of rules){
    const choices=[]
    for(const arm of arms){
      if(typeof arm!=='string'){
        if(arm.name||arm.kind==='Identifier')constructors.set(arm.name||arm.value,choices.length)
        const counts=new Map(),spec=notation.get(arm.name)
        const label=spec?displayTex(spec.symbol):arm.alias&&displayTex(
          arm.alias.split('$').map((text,i)=>({text,math:i%2===1})))
        const parts=productionParts(arm).map(item=>{
          if(item.sort&&rules.has(item.sort)){
            const n=counts.get(item.sort)||0
            counts.set(item.sort,n+1)
            return slot(item.sort,n)
          }
          const t=item.text??item.sort
          const raw=punctuation(t)||t.replace(/[\\{}%#&_$]/g,'\\$&')
          return {tex:item.mark&&label?label:t==='...'?'\\ldots':
            /^[A-Za-z_]\w+$/.test(t)?'\\mathrm{'+raw+'}':raw}
        })
        const args=parts.filter(x=>x.sort)
        choices.push(spec?.params.length&&spec.params.length===args.length?
          spec.parts.filter(p=>p.text.trim()).map(p=>p.slot<0?{tex:displayTex([p])}:args[p.slot]):parts)
        continue
      }
      const lexical=lexClass(arm)
      const id=lexical?[arm,lexical.kind,lexical.sub]:arm.match(/^ident::(\w+)(\s*\[nat\])?$/)
      if(id){
        const examples={
          SmallLetter:['a','b','c'],BigLetter:['A','B','C'],
          SmallWord:['ab','cd','ef'],BigWord:['AB','CD','EF'],
          Capitalized:['Ab','Cd','Ef'],Any:['a','B','word'],
          Greek:['alpha','beta','gamma']
        }
        if(!Object.hasOwn(examples,id[1]))return
        const parts=[]
        examples[id[1]].forEach((name,i)=>{
          if(i)parts.push({tex:',\\,'})
          const sub=lexical?.sub&&lexical.sub!=='num'?examples[lexKinds[lexical.sub]][0]:'0'
          const key=name+(id[2]?(lexical?'_':'')+sub:'')
          const glyph=id[1]==='Greek'?'\\'+name:name.length>1?'\\mathrm{'+name+'}':name
          parts.push({key,sort,tex:glyph+(id[2]?'_{'+(lexical?.sub==='greek'?greekTex(sub):sub)+'}':'')})
        })
        parts.push({tex:',\\,\\ldots'})
        choices.push(parts)
        continue
      }
      const [raw,decl]=arm.split(/\s+as\s+(?=\w+[^"]*(?:"[^"]*")?\s*$)/)
      const pattern=raw.replace(/\s+binds\s+\$[\s\S]*$/,'').replace(/\s+display\s+"[^"]*"\s*$/,'')
        .replace(/\(\s*\$\w+\s*:\s*(\w+)\s*\)/g,' $1 ')
        .replace(/"[^"]*"|(\w+)\s*\*\s*(\d+)/g,(raw,sort,n)=>
          sort&&Number(n)>0&&Number(n)<=32?Array(Number(n)).fill(sort).join(','):raw)
        .replace(/\b(\w+)\s*\*\s*(?=[,)])/g,'$1,...,$1')
      const marked=/\s+display\s+/.test(raw)?raw.match(/^\w+/)?.[0]:null
      const label=(decl||raw).match(/display\s+"([^"]+)"/)?.[1]
      const target=(decl||raw).match(/^\w+/)?.[0]
      if(target&&!rules.has(target))constructors.set(target,choices.length)
      const spec=notation.get(target)
      const alias=spec?displayTex(spec.symbol):label&&displayTex(label.split('$').map((text,i)=>({text,math:i%2===1})))
      const counts=new Map(),parts=[]
      for(const m of pattern.matchAll(/"([^"]+)"|\w+|[^\s]/g)){
        const key=m[1]||m[0]
        if(!m[1]&&rules.has(key)){
          const i=counts.get(key)||0
          counts.set(key,i+1)
          parts.push(slot(key,i))
        }else{
          const value=((key===marked||m[1])&&alias)||punctuation(key)||(/^[A-Za-z_]\w+$/.test(key)&&key.length>1?'\\mathrm{'+tex(key)+'}':key.replace(/[\\{}%#&_$]/g,'\\$&'))
          parts.push({tex:value})
        }
      }
      const operands=parts.filter(p=>p.sort)
      if(spec?.params.length&&operands.length===spec.params.length){
        choices.push(spec.parts.filter(p=>p.text.trim()).map(p=>
          p.slot<0?{tex:displayTex([p])}:operands[p.slot]))
      }else choices.push(spec&&!decl&&!spec.params.length?[{tex:alias}]:parts)
    }
    if(!onlySort||onlySort===sort)rows.push({sort,names:slots.get(sort),choices})
  }
  const lines=rows.map(row=>'\\mathsf{'+tex(row.sort)+'}\\quad '+row.names.map(n=>n.tex).join(',')+
    ' &\\text{::=}\\quad '+row.choices.map(parts=>parts.map(p=>p.tex).join(' ')).join(' \\mid '))
  if(onlySort&&!rows.length)return
  return {rows,constructors,tex:rows.length?aligned(lines).slice(2,-2):''}
}
const greekLetters='alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega'.split(' ')
function greekTex(name){
  const m=name.match(/^([a-zA-Z]+)(\d*)$/)
  if(!m)return
  const i=greekLetters.indexOf(m[1].toLowerCase())
  if(i<0||m[1].slice(1)!==greekLetters[i].slice(1))return
  const letter=(m[1]===greekLetters[i]?'αβγδεζηθικλμνξοπρστυφχψω':'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ')[i]
  return letter+(m[2]?'_{'+m[2]+'}':'')
}
deltaWords.definition=definition
