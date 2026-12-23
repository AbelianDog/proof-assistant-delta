#let ink = rgb("#192F44")
#let teal = rgb("#006861")
#let muted = rgb("#496579")
#let paper = rgb("#EFF5F5")
#let orange = rgb("#994310")
#let mono = ("Fira Code", "Microsoft YaHei", "New Computer Modern")
#let version = "0.28.0"
#let book(body) = {
  set document(title: "Delta 语言设计书 · " + version, author: "Delta")
  set text(font: ("New Computer Modern", "KaiTi_GB2312"), lang: "zh", size: 12pt, fill: ink, features: ("calt":0))
  set page(width: 180mm, height: 250mm, margin: (x: 16mm, top: 19mm, bottom: 18mm),
    header: context if counter(page).get().first()>1 {
      set text(font: mono, size: 8.5pt,fill: muted)
      [DELTA  /  LANGUAGE DESIGN #h(1fr) 语言设计书   ·   #version]
      line(length:100%, stroke: .5pt + rgb("#B8C9CF"))
    },
    footer: context if counter(page).get().first()>1 {
      set text(font: mono, size: 9pt, fill: muted)
      [90cf2b5 #h(1fr) #counter(page).display("1")]
    })
  set par(leading: .64em, spacing: .9em, justify: false)
  show raw: set text(font: mono, size: .83em, fill: teal)
  show heading: set text(font:"Microsoft YaHei",weight:"bold",fill:ink)
  show heading.where(level:1): set text(size: 19pt)
  show heading.where(level:2): set text(size: 16pt)
  show heading.where(level:3): set text(size: 12pt,fill:teal)
  show heading: set block(above: 1.05em, below: .7em)
  body
}
#let topic(id,t,first:false) = {
  pagebreak(weak:true)
  text(font:mono,size:9pt,fill:teal,weight:"bold",id)
  context metadata((id:id,p:here().page()))
  heading(level: if first {1} else {2},t)
}
#let refline(t) = {
  v(1fr)
  line(length:100%,stroke:.4pt+rgb("#BED1D4"))
  set text(size:8.4pt, font:mono,fill:muted)
  [依据  /  #t]
}
#let note(head,body) = block(width:100%,fill:paper,inset:10pt,stroke:(left:2pt+teal),radius:2pt)[
  #text(font:"Microsoft YaHei",fill:teal,size:10pt,weight:"bold",head)
  #h(.35em) #body
]
#let code(s,lang:"delta",size:9pt,caption:"") = block(width:100%,fill:rgb("#F2F5F8"),radius:3pt,inset:(x:9pt,y:7pt))[
  #set par(leading:.42em,spacing:.4em)
  #text(font:mono,size:7.7pt,fill:muted)[#lang #h(1fr) #caption]
  #v(3pt)
  #text(font:mono,size:size,fill:ink,features:("calt":0,"liga":0),s.trim())
]
#let file(path,a:1,b:none,size:9pt) = {
  let lines=read("../../"+path).replace("\r","").trim().split("\n")
  let end=if b==none {lines.len()} else {b}
  code(lines.slice(a - 1,end).join("\n"),size:size,caption:path + " · " + str(a) + "–" + str(end))
}
#let lesson(n,a:1,b:none,size:9pt)=file("textbook/lessons/"+n+".delta",a:a,b:b,size:size)
#let gridtable(..cells) = {
  set text(size:10.5pt)
  set par(leading:.55em)
  table(columns:(31%,69%), inset:7pt,stroke:none,
    fill:(x,y)=>if y==0 {rgb("#D4E7E5")} else if calc.odd(y) {rgb("#F1F5F7")},
    ..cells.pos())
}
