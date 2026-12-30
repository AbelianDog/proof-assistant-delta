'use strict'

// These are navigation boundaries only. Delta checks the actual source prefix.
class DeltaManual {
  constructor(text) {
    this.passed = 0
    this.limit = 0
    this.edit(text)
  }
  edit(text) {
    const lines = text.split(/\r?\n/)
    let same = 0
    while (same<this.limit && lines[same]===this.lines[same]) same++
    this.lines = lines
    this.stops = [0]
    this.headers = new Set()
    let braces=0, proof=false, parens=0, declaration=''
    let schemaIndent=null, schemaEnd=0
    for (let i=0; i<lines.length; i++) {
      const code = lines[i].replace(/"(?:\\.|[^"\\])*"|\/\/.*/g,m=>m.startsWith('/')?'':'""').trim()
      if (!code) continue
      const indent=lines[i].match(/^\s*/)[0].replace(/\t/g,'    ').length
      if (schemaIndent!==null && schemaEnd && indent<=schemaIndent) {
        this.stops.push(schemaEnd)
        schemaIndent=null
        schemaEnd=0
        declaration=''
      }
      if (!declaration) {
        declaration=code
        if (/^(?:private\s+)?(?:proof|theorem|lemma|proposition)\s+(?:schema|scheme)\b/.test(code))
          schemaIndent=indent
      }
      // Open goals are only available in concrete proofs. Keep an indented
      // schema body together until the next top-level declaration.
      if (schemaIndent!==null) {
        if (schemaEnd || code.includes(':=')) {
          schemaEnd=i+1
          continue
        }
        if (code.includes('{')) schemaIndent=null
      }
      for (const ch of code) {
        if (ch==='{') {
          if (!braces) proof=/^(private\s+)?(?:proof|theorem|lemma|proposition)\s+(?!(?:schema|scheme)\b)/.test(declaration) && !/\bsolving\b/.test(code)
          braces++
        }
        if (ch==='}') braces--
        if (ch==='(') parens++
        if (ch===')') parens--
      }
      if (parens>0 || braces>Number(proof) || /\bby$/.test(code)) continue
      if (!braces && /^(private\s+)?abbr\b/.test(declaration) && !code.endsWith(';')) continue
      if (/^by\b/.test(code) && this.stops.at(-1)===i && i>0 && !/[;{]$/.test(lines[i-1].trim()))
        this.stops.pop()
      if (braces===1 && proof && !code.endsWith('{') && !/\bby\b|;$/.test(code)) continue
      if (!braces && !/[;}]$/.test(code) && !/(:=|\bby\b)/.test(code) &&
          /^(private\s+)?(language|system|rule|proof|theorem|lemma|proposition|tactic|translation|ruleset)\s/.test(declaration)) continue
      if (/^(?:private\s+)?(?:proof|theorem|lemma|proposition)\s+(?!(?:schema|scheme)\b)/.test(declaration)
          && /(?::\s*=|\{)$/.test(code)) this.headers.add(i+1)
      this.stops.push(i+1)
      if (!braces) declaration=''
    }
    if (schemaEnd) this.stops.push(schemaEnd)
    if (this.stops.at(-1)!==lines.length && lines.slice(this.stops.at(-1)).some(l=>l.trim()&&!l.trim().startsWith('//')))
      this.stops.push(lines.length)
    this.limit=this.before(same)
    this.passed=Math.min(this.passed,this.limit)
  }
  before(n) { return this.stops.filter(i=>i<=n).at(-1) ?? 0 }
  move(action, cursor, state) {
    const issue=state?.diagnostics[0]
    if (action==='next') {
      if (issue?.severity===1) return
      this.limit=this.stops.find(i=>i>this.limit) ?? this.limit
    }
    if (action==='back') this.limit=this.before(issue?.severity===1 ? issue.range.start.line : this.limit-1)
    if (action==='to') this.limit=this.before(cursor+1)
    if (action==='all') this.limit=this.stops.at(-1)
    if (action==='clear') this.limit=0
  }
  source() { return this.lines.slice(0,this.limit).join('\n') }
  view(state) {
    const issue=state?.diagnostics[0]
    const error=issue?.severity===1 ? Math.min(this.limit,issue.range.start.line+1) : 0
    let passed=Math.min(this.limit,this.passed)
    if (state && !state.checking) {
      if (error) passed=this.before(error-1)
      else if (!issue) passed=this.limit
      else if (/Goal \d+ \|-/.test(issue.message)) {
        const rows=Object.values(state.proofs||{}).flatMap(p=>p.rows||[])
        const header=this.headers.has(this.limit)||/^\s*unfold\s+/.test(this.lines[this.limit-1])
        passed=header?this.limit:rows.reduce((n,i)=>Math.max(n,i+1),this.before(issue.range.start.line))
      } else passed=0
    }
    this.passed=passed
    return {limit:this.limit,passed,error}
  }
}
// Return the replacement and caret range for one edit in the browser panel.
DeltaManual.editKey = function(text,start,end,key) {
  const pairs={'(':')','[':']','{':'}'}
  const line=text.slice(0,start).split('\n').pop()
  const indent=line.match(/^[ \t]*/)[0]
  const next=text[end]||''
  const empty=start===end
  const before=text[start-1]
  const code=line.replace(/"(?:\\.|[^"\\])*"/g,'X')
  const prefix=code.split('//',1)[0].trimEnd()
  const literal=prefix.includes('"')||code.includes('//')
  if (key==='Enter') {
    const unit=indent.includes('\t')?'\t':'    '
    const open=!prefix.includes('"') && /(?:[({\[]|:=)$/.test(prefix)
    const inner='\n'+indent+(open?unit:'')
    const split=open && pairs[prefix.slice(-1)]===next
    return {start,end,insert:inner+(split?'\n'+indent:''),caret:start+inner.length}
  }
  if (literal) return
  if (Object.hasOwn(pairs,key) && (!empty || !next || /[\s;:.,=)}\]]/.test(next))) {
    return {start,end,insert:key+text.slice(start,end)+pairs[key],caret:start+1,anchor:end+1}
  }
  if (!empty) return
  if (key==='Backspace' && next && pairs[before]===next)
    return {start:start-1,end:end+1,insert:'',caret:start-1}
  if ([')',']','}'].includes(key)) {
    if (next===key) return {caret:start+1}
    if (line===indent && indent) {
      const from=start-indent.match(/(?:\t| {1,4})$/)[0].length
      return {start:from,end,insert:key,caret:from+1}
    }
  }
}
if (typeof module!=='undefined') module.exports=DeltaManual
