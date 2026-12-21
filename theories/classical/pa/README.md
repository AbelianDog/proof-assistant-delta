# 在 PA 中研究经典命题逻辑

本目录是独立实验。不要同时加载上级目录的旧 CPL 和 Pure。两个版本使用了不同的 Hilbert 公理基。此处目标是无前提定理与重言式的对应，目前完成了源演算、PA 的定义与首批编码检验。

从仓库根目录运行，Windows 下将 ./delta 换成 ./delta.exe。

```sh
./delta --brief theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/addition.delta theories/classical/pa/encoding.delta theories/classical/pa/example.delta
```

应看到 PA.ZeroPlus、PA.SuccPlus、PA.AddComm、CPL.FirstIdentity、PA.AboveOne、PA.Distinct 和 PA.IdentityNotFirst 通过，另有 Code 的输入与译文对照。

## 两个独立的系统

[hilbert.delta](hilbert.delta) 采用 H1—H4 和唯一的推导规则 MP，¬A 是 A → F 的缩写。可直接读 Identity 的四行推导。它仅用 H1、H2 和 MP，实例见 [example.delta](example.delta)。原子使用有限编号 Z、Next(Z) 等，使编号成为公式本身的一部分，避免把名字的声明顺序当成编码。

[logic.delta](logic.delta) 在固定算术签名上给出带等号的经典一阶 Hilbert 演算。只用假、蕴涵和全称量词。证明没有开放假设，故可对定理直接推广。Distribute 的自由变量限制、Universal 和 Replace 的代入由 [substitution.delta](substitution.delta) 核验。内层同名绑定会遮蔽外层变量。若代入会捕获自由变量，须先选用合适的绑定名，这里没有自动改名。

[pa.delta](pa.delta) 给出后继、加法、乘法公理和归纳模式。令 P 为任意算术公式，可有其他自由参数。每次使用归纳模式都要核验公式的两个实例。

```text
P(0) ⇒ ((∀x, P(x) ⇒ P(S(x))) ⇒ (∀x, P(x)))
```

[addition.delta](addition.delta) 取 P(x) 为 0+x=x。加法公理递归于第二个参数，只直接给出 x+0=x。第 2 行把 0+S(x) 写成 S(0+x)，第 3 行用 IfEqual 得到归纳步。它比较第 2 行的公式和目标后件，找到 S 内部的替换位置，再调用 Replace 和 ApplyUnder。第 4 行把基例与归纳步交给 PA.Induct。

SuccPlus 证明 S(x)+y=S(x+y)。先固定 x，对 y 归纳，最后再对 x 推广。第 7 行用 Backward 逆用第 6 行的等式，只改蕴涵的后件。AddComm 用这两条引理证明交换律。第 4 行将等式右边的 y 改成 y+0，左边的 y 保持不动。

Forward 顺用等式，Backward 逆用等式，IfEqual 把等式留作蕴涵的前件。三者使用逻辑库声明的变量 slot。遇到名字冲突，可显式指定其他变量调用 Rewrite。可以单独运行这份算术证明。

```sh
./delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/addition.delta
```

## 翻译的选择与代价

fold formula 的右侧直接使用孩子的译文。Atom 中的编号由前面的 fold letter 翻译，蕴涵的两个子公式由 formula 递归翻译。PairCode 是算术缩写。回归使用[旧程序](../../../tests/legacy/encoding015.delta)比较一条嵌套公式的实际结果，尚未证明所有输入上的等价性。

[encoding.delta](encoding.delta) 把一条命题公式译为闭算术项。以下用通常的自然数运算说明其预期值，a、b 表示左右子公式的编码值。

| 公式 | 编码值 |
|---|---|
| 假 | 0 |
| 第 i 个字母 | 2i+1 |
| 蕴涵 | 2+2·((a+b)²+a) |

在标准自然数中，三类分别落在零、奇数、正偶数。固定 s=a+b 时，配对值在 s² 到 s²+s 之间，严格小于 (s+1)²，所以能恢复 s，再恢复 a 和 b。这是外部论证。配对只用 PA 已有的加乘符号，但展开平方会复制子项，偏斜长公式的译文可能指数增长。当前方案用于检验接口，尚未选定大规模证明的编码格式。

旧实验中不同字母编号允许重合。这里 PA.AboveOne 由后继单射与零不是后继推出 ∀x S(S(x))≠S(0)。PA.Distinct 用具体译文实例化它，得到第二个字母与第一个字母的编码不同。PA.IdentityNotFirst 同理区分 p₀→p₀ 与 p₀。改动 Code 使两个编号重合，会在 Universal 的代入检查处失败。

## 仍待证明

以上是具体实例。一般编码的单射性、解码、有限序列、合法推导与有限赋值的算术定义，以及它们与实际 CPL 的对应仍待建立。随后才能分别对推导与公式进行归纳，证明可靠性、真值引理与完全性。当前没有把这些性质或 Prove、Sat 的预期含义作为 PA 公理。

分阶段证明目标与验收条件见[证明计划](PLAN.md)。
