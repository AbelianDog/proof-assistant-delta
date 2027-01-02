'use strict'
const {mathjax}=require('./mathjax')['mathjax.js']
const {TeX}=require('./mathjax')['input/tex.js']
const {SVG}=require('./mathjax')['output/svg.js']
const {liteAdaptor}=require('./mathjax')['adaptors/liteAdaptor.js']
const {RegisterHTMLHandler}=require('./mathjax')['handlers/html.js']
const adaptor=liteAdaptor()
RegisterHTMLHandler(adaptor)
const doc=mathjax.document('',{
  InputJax:new TeX({packages:['base'],maxBuffer:4096,maxMacros:500}),
  OutputJax:new SVG({fontCache:'local'})
})
module.exports=function formula(tex,light) {
  if(tex.length>4096) return
  // The bundled base TeX package lacks these AMS arrow commands.
  tex=tex.replace(/\\(?:leadsto|rightsquigarrow)\b/g,'\\mathrel{⇝}')
  const svg=adaptor.outerHTML(adaptor.firstChild(doc.convert(tex.replaceAll('\\text{\\textasciitilde}','\\text{~}').replace(/\\Box\b/g,'□').replaceAll('\\dfrac','\\frac'),{display:true})))
  if(svg.includes('merror') || svg.length>300000) return
  const data=Buffer.from(svg.replaceAll('currentColor',light?'#222222':'#eeeeee')).toString('base64')
  return '![formula](data:image/svg+xml;base64,'+data+')'
}

module.exports.inline=function(md,tex,light,fallback) {
  let image
  try { image=module.exports(tex,light) } catch { /* Keep unsupported TeX readable. */ }
  if(image) md.appendMarkdown(image)
  else md.appendText(fallback)
}
module.exports.block=function(md,tex,light,fallback) {
  md.appendMarkdown('\n\n')
  module.exports.inline(md,tex,light,fallback)
}

// VS Code limits each hover MarkdownString. Keep each SVG self-contained.
module.exports.cards=function(model,light){
  if(model.laws?.length===0||model.rows?.length===0)return []
  const blocks=[]
  function append(tex,plain){
    let image
    try { image=module.exports(tex,light) } catch {}
    blocks.push(image&&image.length<95000?{image}:{plain})
  }
  // Keep columns aligned on short definitions.
  if(model.tex.length<360){
    append(model.tex,model.tex)
    if(blocks[0].image)return blocks
    blocks.pop()
  }
  if(model.rows){
    for(const row of model.rows){
      const heading='\\mathsf{'+row.sort.replace(/_/g,'\\_')+'}\\quad '+row.names.map(n=>n.tex).join(',')+'\\quad\\text{::=}\\quad '
      let line=heading,width=0
      for(const parts of row.choices){
        const arm=parts.map(p=>p.tex).join(' ')
        const size=arm.replace(/\\\w+/g,'x').replace(/\s/g,'').length
        if(width&&width+size>44){
          append(line,line)
          line='\\quad '
          width=0
        }
        line+=(line===heading?'':'\\mid ')+arm
        width+=size+2
      }
      append(line,line)
    }
  }else if(model.laws?.length){
    for(const law of model.laws)
      append('\\mathsf{'+law.name.replace(/_/g,'\\_')+'}\\qquad '+law.tex,law.name+'  '+law.plain)
  }else append(model.tex,model.tex)
  return blocks
}
