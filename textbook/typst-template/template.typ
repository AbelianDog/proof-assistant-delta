#let template(body) = {
  
  set text(//文本字体
    font:("New Computer Modern","KaiTi_GB2312"),
    lang:"cn"
  )
  
  show math.equation: it => {//数学模式下文本字体
    show raw: set text(weight: "regular")
    show regex("\p{script=Han}"): set text(font: "KaiTi_GB2312")
    it
  }
  
  set par(first-line-indent: (amount: 2em, all: true))//自然段段首空格
  
  show math.equation.where(block: false): it =>{//数学模式下公式展开
    math.display(it)
    text(bottom-edge: "bounds",top-edge: "bounds")[]
  }
  
  show raw: it => {//渲染行内代码块
    box(
      fill: luma(240),
      inset: (x: 3pt, y: 0pt),
      outset: (y: 3pt),
      radius: 3pt,
      baseline: 0%
    )[
      #text(fill: rgb("#222222"), font: "Fira Code")[#it.text]
    ]
  }
  
  body
  
}


#let sf(it) = $upright(sans(it))$
#let chev(..args) = $chevron.l #args.pos().join($,$) chevron.r$
#let cor(..args) = $corner.l.t #args.pos().join($,$) corner.r.t$
#let cases(..args) = math.cases(..args.named(), ..args.pos().map(a => math.display($#a$)))
#let dfrac(num, denom) = math.frac(math.display($#num$), math.display($#denom$))
#let derive = math.scripts(math.tack)
#let entail = math.scripts(math.tack.rr)
#let satisfy = math.scripts(math.forces)

#let wp = math.op("\u{2118}")
#let space = h(1.6em)
#let sq(body) = box(//外框
  stroke: 0.5pt,
  inset: 3pt,
  radius: 3pt,
  body
)
#let center-title(body) = {
  align(center)[
    #text(size: 20pt, weight: "bold")[#body]
  ]
  v(2em)
}
