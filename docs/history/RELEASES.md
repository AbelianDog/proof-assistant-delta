# 0.9 至 0.23 的功能与示例

0.23 新增 [Delta.Syntax](../../textbook/lessons/16.delta)。在同一程序包中选取入口，读取分支，直接在 translation 内声明编码。[三行证明](../../theories/classical/pa/derived-totality.delta)从实际程序取得五个见证，再调用普通证明模板。

另见 [Glivenko 实验](../../theories/glivenko/README.md#用-deltasyntax-研究公式翻译本身)。在独立的 Contexts 演算中核对实际缩写，证明公式翻译的全定义性和句法单射性。

[全定义性证明](../../theories/classical/pa/TOTALITY.md)在用户定义的 Folds 中证明，每个有限编号和每个合式命题公式经这份翻译都有输出。证明只读取程序，使用两次结构归纳。

0.22 可以把程序和一次执行直接写成目标语言的构造子。见[第十五课](../../textbook/lessons/15.delta)、[两行表的审阅规则](../../examples/execution.delta)和[由第三个系统核验 Code.letter 的递归调用](../../theories/classical/pa/trace.delta)。

0.21 可以把实际翻译程序连同依赖编码成目标系统的表达式。先运行[第十四课](../../textbook/lessons/14.delta)，再看[把 Code.formula 编成 PA 闭项](../../docs/translation/INTERNALIZATION.md)。生成时自动解码核对。PA 中的一般执行关系仍待定义。

0.20 允许翻译读取系统的声明和规则。先看[第十三课](../../textbook/lessons/13.delta)，再用[同一程序给三个系统中的 MP 编号](../../docs/translation/TRANSLATION.md#四参数化与反射)。

0.19 支持在 map 内定义私有辅助计算。[按编号奇偶分类](../../examples/translation/parity.delta)展示了如何一次调用带分支的复合翻译。

0.18 支持恒等翻译与复合。先试[翻转两次](../../textbook/lessons/12.delta)，再看[三个系统间的证明复合](../../examples/translation/compose.delta)和 [Glivenko 往返实验](../../theories/glivenko/roundtrip.delta)。

0.17 的 proofmap 可以把源规则的实例参数传给目标证明模板。见[隐藏见证的例子](../../examples/translation/witness.delta)。Glivenko 自动翻译减少了反复复制和核验。

0.16 新增 fold 和 proofmap。[第十一课](../../textbook/lessons/11.delta)展示如何检查证明的译文。[Glivenko 实验](../../theories/glivenko/README.md)自动构造 IPC 推导。后续目标见[五阶段研究计划](../../docs/translation/TRANSLATION.md)。

0.15 统一使用 `.delta` 后缀。模态 K 可直接写 `□P → □(Q → P)`，IPC 用 `P(0)` 编号。见[名字与编号示例](../../examples/language/indices.delta)。

0.14 将 [theories 中的形式系统](../../theories/README.md)统一到当前语法，新增 [Hoare 部分正确性](../../theories/hoare.delta)及[顺序、分支和循环证明](../../examples/hoare.delta)。

0.13 支持 `Atom ::= p | q | ident::BigLetter;`。固定名字可以直接使用，符合类别的新名字用 symbol 登记。见[第十课](../../textbook/lessons/10.delta)。

0.12 可以从改写前后的表达式提取替换位置。见 [PA 加法交换律](../../theories/classical/pa/addition.delta)和[无前提可靠性与完全性的证明计划](../../theories/classical/pa/PLAN.md)。

0.11 支持带前提的证明模板。[第九课](../../textbook/lessons/09.delta)演示如何把两次分离合成一步。[PA 加法证明](../../theories/classical/pa/addition.delta)用同一种机制复用等号替换和归纳。

0.10 支持按需声明变量和原始符号。可先定义图的文法，再用 `symbol Edge : Relation(2);` 引入二元关系。见[第八课](../../textbook/lessons/08.delta)。

0.9 新增 [translate 块](../../theories/classical/README.md#读懂一次翻译) 和 [行内推导](../../DML.md#分行证明)。用 `--brief` 隐藏 PASS 后展开的目标，保留源式和译文对照。
