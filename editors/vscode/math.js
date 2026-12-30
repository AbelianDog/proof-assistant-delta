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
  OutputJax:new SVG({fontCache:'none'})
})
module.exports=function formula(tex,light) {
  if(tex.length>4096) return
  const svg=adaptor.outerHTML(adaptor.firstChild(doc.convert(tex.replace(/\\Box\b/g,'□').replaceAll('\\dfrac','\\frac'),{display:true})))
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
