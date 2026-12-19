#let numbered-lines(rows, num-format: i => text(size: 0.82em, fill: luma(130))[#i], row-gutter: 0.35em, gutter: 6pt) = {
  grid(
    columns: (auto, 1fr), column-gutter: gutter, row-gutter: row-gutter,
    align: (right + top, left + top),
    ..rows.enumerate().map(((i, body)) => (num-format(i + 1), body)).flatten(),
  )
}

#let Callout(title: [Note], color: gray, body) = {
    block(
    width: 100%,
    fill: color.lighten(90%),
    stroke: 1pt + color.darken(20%),
    radius: 4pt,
    inset: (top: 1.5em, rest: 10pt),
    above: 1.2em,
    breakable: true, // 允许跨页
    {
      place(
        dy: -2.2em,
        rect(fill: color, radius: 3pt, text(fill: white)[#title])
      )
      body
    },
  )
}

#let Code(body, label: "代码") = {
  let raws = (if type(body) == content and body.has("children") { body.children } else { (body,) })
    .filter(it => type(it) == content and it.func() == raw)
  let code = if type(body) == str { body } else if raws.len() == 1 { raws.at(0).text }
  let num = text.with(font: "Fira Code", fill: luma(150))
  let src = text.with(font: ("Fira Code", "KaiTi_GB2312"), fill: rgb("#222222"))
  let lines = if code == none { () } else { code.split("\n") }
  if lines.len() > 1 and lines.last() == "" { lines.pop() }

  let code-body = if code == none { body } else {
    numbered-lines(
      lines.map(l => src(if l == "" { "\u{00a0}" } else { l })),
      num-format: i => box(num([#i])),
      row-gutter: 0.55em,
    )
  }

  let accent = rgb("#282c34")
  if label == none {
    block(width: 100%, fill: accent.lighten(90%), stroke: 1pt + accent.darken(20%),
      radius: 4pt, inset: 10pt, breakable: true, code-body)
  } else {
    Callout(title: label, color: accent, code-body)
  }
}

#let Axiom(title, content) = Callout(title: title, color: rgb("#FF4136"), content)

#let Definition(title, content) = Callout(title: title ,color: rgb("#0074D9"), content)

#let Theorem(title, content) = Callout(title: title, color: rgb("#00CF00"), content)

#let Proof(content) = Callout(title: "证明", color: rgb("#02B044"),
                              content+ h(1fr)+$square$)

#let Example(content) = Callout(title: "例子", color: rgb("D6D831"), content)

#let Remark(content) = Callout(title: "注记", color: rgb("#FF851B"), content)

#let Exercise(content) = Callout(title: "练习", color: rgb("#6C5CE7"), content)
