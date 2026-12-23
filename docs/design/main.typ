#import "style.typ": *
#show: book
#rect(width:100%,height:5pt,fill:teal,stroke:none)
#v(15mm)
#text(size:12pt,font:mono,fill:teal)[DELTA   /   LANGUAGE DESIGN]
#v(7mm)
#text(size:34pt,font:"Microsoft YaHei",weight:"bold")[Delta 语言设计书]
#v(4mm)
#text(size:17pt)[形式系统的定义、推导、翻译与内部化]
#v(20mm)
#block(width:100%,fill:ink,inset:17pt,radius:4pt)[
  #set text(fill:white,font:mono,size:11pt)
  #text(fill:rgb("#93DDCE"),size:9pt)[delta   /   第六章 · 实验 17]
  #v(5pt)
  #text(read("../../textbook/lessons/17.delta").split("proof Check").last().split("print").first().replace("\r","").trim().replace(regex("^in Lamp"),"proof Check in Lamp"))
]
#v(1fr)
#text(size:13pt,fill:teal)[版本  #version   ·   实现基线  90cf2b5]
#v(3pt)
面向语言使用者、形式系统作者与核验器维护者
#pagebreak()
= 阅读约定
第一次接触 Delta，建议先读第一章的三行证明。想定义自己的演算，接着读 2.3 和第四章。想用一个系统研究另一个系统，可从 4.8 开始，配合第六章的实验 07、11、17、18。

#gridtable([标记],[如何理解],
[已实现],[本书对基线解析器、核验器和可运行示例的描述。除特别标注外，语法说明均属此类。],
[设计决定],[项目已采用的哲学立场或边界。它本身不构成数学定理。],
[实现说明],[C++ 中的具体算法、树形或上限。不能据此承诺未来版本保持相同布局。],
[`[TBD]`],[尚未规定、尚未实现或需要另行证明。编号可在第七章查到。])
本书按仓库根目录给出路径。灰底框上方写明语言或数据格式。带行号范围的例子摘自文件，完整运行时请加载该文件和它声明或说明的依赖。节选并不总能单独运行。

#note("版本边界")[解释器行为以此版源码和测试为据。研究动机据 PHILOSOPHY.md，规划据 ROADMAP.md。历史草案与当前行为冲突时，正文按现行实现说明，分歧另列。]
#refline("CMakeLists.txt · PHILOSOPHY.md · DML.md · ARCHITECTURE.md")
#pagebreak()
#heading(outlined:false)[目录]
#set outline.entry(fill:repeat[.])
#outline(title:none,depth:1)
#v(6mm)
#note("快速定位")[附录 B 按书写位置找关键字，附录 C 是文法速查。遇到报错先看附录 D，再沿附录 E 的文件路径核对实现。]
#include "01.typ"
#include "02.typ"
#include "03.typ"
#include "04.typ"
#include "05.typ"
#include "06.typ"
#include "07.typ"
#include "appendix.typ"
