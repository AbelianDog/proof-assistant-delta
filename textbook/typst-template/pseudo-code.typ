#import "callout.typ": numbered-lines
#let algo-counter = counter("algorithm")
#let kw(body) = strong(body)

#let _alg-body(depth, body) = if depth == 0 { body } else {
  pad(left: depth * 1.4em, block(
    stroke: (left: 0.6pt + luma(180)),
    inset: (left: 0.7em),
    body,
  ))
}

#let algorithm(title: none, input: none, output: none, steps: (), numbered: true) = {
  algo-counter.step()
  set text(size: 10pt)
  context {
    let no = algo-counter.get().first()
    block(
      width: 100%,
      stroke: (top: 0.9pt + black, bottom: 0.9pt + black),
      inset: (y: 0.75em),
      {
        grid(columns: (auto, 1fr), column-gutter: 0.5em,
          align: (left + horizon, left + horizon),
          if numbered { text(weight: "bold")[Algorithm #no] } else { [] },
          if title != none { text(weight: "bold")[#title] } else { [] })
        v(0.6em)
        if input != none {
          grid(columns: (auto, 1fr), column-gutter: 0.6em,
            align: (left + top, left + top), [*Require:*], input)
          v(0.15em)
        }
        if output != none {
          grid(columns: (auto, 1fr), column-gutter: 0.6em,
            align: (left + top, left + top), [*Ensure:*], output)
          v(0.15em)
        }
        v(0.5em)
        numbered-lines(
          steps.map(s => _alg-body(s.at(0), s.at(1))),
          row-gutter: 0.5em, gutter: 0.7em,
        )
      },
    )
  }
}

// ---------------- 示例（直接编译本文件可见；被 import 时不渲染）----------------
#set page(width: 14cm, height: auto, margin: 1.2cm)
#set text(font: ("New Computer Modern", "KaiTi_GB2312"), size: 11pt, lang: "zh")

#algorithm(
  title: [二分查找],
  input: [长度为 $n$ 的升序数组 $a$，目标值 $x$],
  output: [$x$ 在 $a$ 中的下标；不存在时返回 $-1$],
  steps: (
    (0, [$"lo" <- 1$，$"hi" <- n$]),
    (0, [*while* $"lo" <= "hi"$ *do*]),
    (1, [$"mid" <- floor(("lo" + "hi") / 2)$]),
    (1, [*if* $a["mid"] = x$ *then*]),
    (2, [*return* $"mid"$]),
    (1, [*else if* $a["mid"] < x$ *then*]),
    (2, [$"lo" <- "mid" + 1$]),
    (1, [*else*]),
    (2, [$"hi" <- "mid" - 1$]),
    (0, [*end while*]),
    (0, [*return* $-1$]),
  ),
)

#v(0.8em)

#algorithm(
  title: [插入排序],
  input: [数组 $a[1..n]$],
  output: [$a$ 升序排列],
  steps: (
    (0, [*for* $i <- 2$ *to* $n$ *do*]),
    (1, [$"key" <- a[i]$，$j <- i - 1$]),
    (1, [*while* $j >= 1$ *and* $a[j] > "key"$ *do*]),
    (2, [$a[j + 1] <- a[j]$]),
    (2, [$j <- j - 1$]),
    (1, [$a[j + 1] <- "key"$]),
  ),
)
