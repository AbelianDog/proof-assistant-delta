#import "typst-template/template.typ": *
#import "typst-template/callout.typ": *
#import "@preview/zh-format:0.1.0": *
#show: template
#show: zh-format
#set page(paper: "a4", margin: (x: 20mm, y: 18mm),
  footer: [Delta 0.6.0 · DML 教程与使用手册 #h(1fr) #context counter(page).display()])
#set text(size: 12pt, lang: "zh", features: ("calt": 0))
#set par(leading: 0.65em)
#let code(s,label) = {
  set text(size: 10pt)
  Code(s.trim(),label: label)
}
#let lesson(n) = code(read("lessons/"+n+".dml"), n+".dml")
#let chapter(title) = {pagebreak(); heading(level: 1,title)}
#center-title[用 DML 写一份证明]
给定 P 和 P → Q，怎样推出 Q？在纸上写三行就够了。在 Delta 中也写三行，但要先说明 P 和 Q 怎样写，哪两条是公理，以及允许使用什么规则。第一课会把整个文件写出来。
#outline(title: [目录],depth: 1)
== 开始前
打开项目根目录。若已有 0.6 的可执行文件，直接运行下框第二行。否则先安装支持 C++17 的 g++。在 Windows PowerShell 中运行：
#code("g++ -std=c++17 -O2 src/main.cpp -o delta.exe\n./delta.exe textbook/lessons/01.dml","编译一次，运行第一课")
Linux 下将两行中的 delta.exe 都换成 delta。看到 `PASS S.Result = Q` 就可以开始。每课都是独立文件，单独运行。读到第三课时把命令里的 01 换成 03 即可。
#Remark[练习时复制一份到项目根目录，命名为 `work.dml`，用 UTF-8 无 BOM 保存。每次改完运行 `./delta.exe work.dml`。左侧灰色行号不用抄，证明中带点的步骤号必须写。]

#chapter[第一课　从两个公理推出 Q]
#lesson("01")
从最后四行读起。`Result` 是证明名，`S` 是所用系统，冒号后是目标 Q。第 1 步用 Link 得到 P → Q，第 2 步用 Given 得到 P，第 3 步用 MP 从前两步推出 Q。`from 1,2` 指向证明步骤，和文件行号无关。

回看 MP。它有两个公式参数 a、b。第一条前提是 a → b，第二条是 a，结论是 b。把第一步的 P → Q 和第一条前提对齐，就得到 a = P、b = Q。第二步正好给出 P，所以第三步可以写 Q。Delta 会自己完成这个匹配。

再看开头。`Fm` 是我们给“公式”取的类别名。竖线分开三种写法。P 和 Q 各自就是公式，两个公式中间写箭头仍是公式。`derive Fm` 把这套系统的结论限制为公式。`[[...]]` 引用对象语言里的原文。
#Exercise[把末行改成 `3. [[Q]] by MP from 2,1;`。先想想第一条前提需要什么形状，再运行。恢复顺序后，只把证明标题里的目标 Q 改成 P。两次报错相同吗？]

#chapter[第二课　区别脚本里的名字和公式里的符号]
#lesson("02")
`Name` 允许 x、y 以及 x0、y12 这样的名字。`In` 是属于号的内部写法，`All` 是量词的内部写法。第 6 行有两个 x 的位置需要区分。左侧的 x 是脚本给表达式起的名字。以后单写 x，取到的是 y。写 `[[x]]` 才取到公式里的 x。
#code("@y\nIn(@x, @y)\nAll(@x, In(@x, @y))\nPASS Demo.Test = In(@y, @y)","四行输出")
输出中的 @ 标出对象名。第 8 行把 p 放到量词下面。p 原来写的是 x ∈ y，所以现在得到 ∀x(x ∈ y)。这里直接插入，没有把量词改成别的名字。

第 13 行的 x 是 Self 的形参，只在这条公理模式里生效。第 16 行回到了外面，两个 x 都取第 6 行保存的 y。核验时 Self 的参数也就取 y。
#Exercise[把第 16 行改为 `1. [[x ∈ x]] by Self;`。这一行本身能否通过？如果想让整份证明通过，还要改哪里？]

#chapter[第三课　把五步证明写一次，多次使用]
这次要证明 a → a。先把 a 当作任意一条给定公式。读到第 3 步时，把整条公式最外层的箭头找出来。它的左边正是第 1 步，右边正是第 4 步。
#lesson("03")
`axiom K` 给出一族可以直接使用的公理。`proof schema Id` 保存一份需要参数的证明。最后三行把 P → Q 当作一个整体传给 Id。Delta 把它代入五步证明，逐步核验，最后检查结果是否正好是标题所写的目标。

只保存模板，不会得到一条对所有参数都核验过的定理。要试另一个实例，把最后三行换成下面的写法。
#code("proof Test in H : [[Q → Q]] {\n    1. [[Q → Q]] by proof H.Id([[Q]]);\n}","第二个实例")

#chapter[第四课　只让满足条件的实例通过]
这一课的系统只接受偶数个 Dot。End 表示零个，Dot(End) 表示一个。先看规则 Accept，结论 w 能否使用取决于 `even(w)`。
#lesson("04")
`condition` 在系统中声明条件，`implement` 给出检查方法。`match` 从上往下尝试。零个返回 true，一个返回 false，至少两个就用私有的 tail 去掉两层，再检查剩余部分。因此当前输入经过一次递归就到 End。

去掉 `derive` 时，本语言的任何类别都可以出现在结论处。这里直接推出一个 Word。若只需要无条件起点，可写 `axiom Start: [[End]];`。只要有 where，就必须写 rule。
#Exercise[把证明最后两处 Dot(Dot(End)) 都改成 Dot(End)，观察条件失败。只改标题则会得到另一种错误。]

#chapter[第五课　引用另一个系统中已经证明的结果]
#lesson("05")
Base 允许直接得到 P。More 保留 Base 的规则，又加了一条从 P 得到 Q 的规则。第 15 行写 `by proof Base.First`，明确指向 Base 里已经核验的 First。若只写 `by First`，Delta 会去找名为 First 的规则。

Delta 取出 First 的记录，把其中每一步的系统名改成 More，按 More 的规则重新核验，再与这一行的 P 比较。原记录保持不变。这个过程也适用于含许多步骤的证明。

`Next()` 没有参数，但有一个前提。因此仍须写 `from 1`。第一课的 MP 则有两个参数和两个前提。参数填什么与引用哪几行是两个问题。
#Remark[当前允许引用本系统和直接父系统的证明。两个系统即便碰巧有相同的规则，也不能凭这个理由互相引用。跨多级祖先的自动引用暂未开放。]

#chapter[第六课　加一个谓词，旧公理能用吗？]
#lesson("06")
`scoped` 让类别带上语言名。`Pure.Fm` 和 `Plus.Fm` 可以同时存在。`Plus extends Pure` 在新语言中重建原文法，再加一元谓词 P。这个动作没有给原语言增加 P。

系统 B 两次引入同一条公理。Old 要求实参换回 Pure 的名字后仍符合原文法。Wide 使用扩张后的文法。Eq(x,x) 两边都有，P(x) 只有 Plus 能写。
#Exercise[把最后一行的 Wide 换成 Old。失败信息里为什么出现 Pure.P？再把最后一份证明里的 g 全换成 f 试试。]

#chapter[第七课　把证明编码成一个数词]
S 只有两条无参数公理。我们约定用 Zero 编码第一条，用 Next(Zero) 编码第二条。另一个程序把数词放进公式 Is(x, …) 中。
#lesson("07")
`lastRule(d)` 读取最后一步的规则名。在这个系统里，每份推导恰好只有一步。若有多步推导，仅看末步通常无法区分两份记录。这里得到 Zero 和 Is(\@x, Zero)。目标系统 T 连一条公理都没有，我们仍然能构造它的语言中的公式。
#Exercise[在源证明的标题和正文里把 A 改成 B，把 First 改成 Second。两次打印各会得到什么？]

#chapter[速查　写法、报错和练习答案]

#set text(size: 11pt)
#table(columns: (auto,1fr),inset: 6pt,stroke: .4pt + luma(175),
[写法],[用途],
[`expr p : Fm = [[P]];`],[保存并检查表达式。后面用 p，公式中的字面符号写在双括号内。],
[`axiom A: ...;`],[无前提、无条件。名字后可写形参表。],
[`rule R(x:T) { ... }`],[依次写 premise、where 和唯一的 conclude。前两种可省略或重复。],
[`by R from 1,2`],[按声明顺序引用本证明前面的行。没有前提时省略 from。],
[`by R with x := [[P]]`],[若参数只在条件中出现，无法从公式推断，就显式填写。with 放在 from 后面。],
[`by proof S.Name`],[引用已核验证明。若为模板，在名字后写实参表。],
[`print S.Name;`],[输出具体证明的结论。],
)
== 我该检查哪一行？
- `premise mismatch`　比较所引用行和规则前提，尤其检查顺序和多次出现的同一个参数。
- `conclusion mismatch`　当前行写的结果无法匹配这条规则的结论。
- `final goal mismatch`　检查证明最后一行与标题是否一致。
- `condition rejected`　条件返回了假。`Incomplete` 只说明资源不足，不能推断条件的真假。

== 练习答案
第一课交换顺序会让 MP 的第一条前提遇到 P。只改标题时，三步仍然成立，最后的 Q 与目标 P 不同。第二课新写的行可以用 Self 推出，还要把目标改成 x ∈ x。第四课只改标题会导致最后的目标不符。第六课检查 Old 时，解释器尝试在 Pure 中查 P。换成 f 就可以通过。第七课输出 Next(Zero) 和 Is(\@x, Next(Zero))。
