# Glivenko 双重否定翻译

从仓库根目录运行。直接执行 `./delta --brief --fuel=30000000 theories/glivenko/main.delta` 可同时检查例子和自动翻译。以下命令只检查基础例子。Windows 下将 ./delta 换成 ./delta.exe。

```sh
./delta --brief theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta
```

[目标 IPC](../ipc.delta) 采用 Hilbert 演算。这里的 CPL 在同一语言上给 IPC 加入 ¬¬A → A 这一公理模式。与 [PA 实验](../classical/pa/hilbert.delta) 的蕴涵和假片段采用不同公理基，两个同名 CPL 请分开加载。只有 CPL 能用 Eliminate。IPC 不会继承子系统的公理。

## 先读翻译

[example.delta](example.delta) 中的 Glivenko 只在整条公式外加两次否定。Not(A) 缩写 A → Bot。输入 CPL.Excluded 时，formula 的参数类别是 Prop，所以得到的是这份证明的结论。输出依然是一条公式，需要在 IPC 中证明。

```dml
translation Glivenko: CPL -> IPC {
    map formula($a:Prop)->Prop { NN($a) }
}
```

设 p 为 P(0)，q 为 P(1)。每行的 IPC 证明都直接使用 translate 返回的表达式。

| CPL 定理 | IPC 目标 | 实际核验的证明 |
|---|---|---|
| 排中律 | ¬¬(p ∨ ¬p) | ExcludedImage |
| 双重否定消去 | ¬¬(¬¬p → p) | EliminationImage |
| 皮尔士律 | ¬¬(((p → q) → p) → p) | PeirceImage |

[lemmas.delta](lemmas.delta) 的 Split 给出共同证法。若有 A → C 和 ¬A → C，假定 ¬C 就分别得到 ¬A 和 ¬¬A，推出矛盾。因此有 ¬¬C。这里的“假定”在脚本里写成蕴涵。三个实例各用 A = p。

- 排中律的两个分支直接用析取引入。
- 消去律在 p 成立时直接得到 p。在 ¬p 成立时，¬¬p 会导致矛盾，再用爆炸律得到 p。
- 皮尔士律在 p 成立时直接得到 p。在 ¬p 成立时可推出 p → q，再应用前提 (p → q) → p。

## 为什么翻译后不能直接用 MP

G(A → B) 是 ¬¬(A → B)，与 G(A) → G(B) 的句法不同。IPC.NNMP 解决的是下面的问题。

```text
¬¬(A → B)    ¬¬A
────────────────
       ¬¬B
```

若 ¬B，则 A → B 会导致 ¬A，与第二个输入矛盾。因此 ¬(A → B)，又与第一个输入矛盾。于是 ¬¬B。

取 E = p ∨ ¬p，A = ¬¬E，B = E。CPL.Excluded 用两条已证前提 ¬¬E → E 与 ¬¬E 推出 E。IPC.ExcludedViaMP 分别取两条前提的真实译文，证明它们，再用 NNMP 得到 G(E)。可把最后一行改为 `4. $em by MP from 1,3;`，观察前提匹配失败。CPL.Recover 演示反方向，先引用 IPC 的译文证明，再用经典消去。

## 自动翻译整份证明

```sh
./delta --brief --fuel=2000000 theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta theories/glivenko/automatic.delta
```

在 [example.delta](example.delta) 中，proofmap lift via formula 指定要证明的结论。共同公理交给 Intro，消去公理交给 NNElimination，MP 的两条前提翻译后交给 NNMP。[automatic.delta](automatic.delta) 仅指定输入证明和结果名。最后 CheckImage 用生成的 IPC.AutoPeirce 证明已有的译文。可以在末尾追加 `translate Glivenko { proof Another = lift(CPL.Minor); }`。

自动版本逐步重建展开后的源推导，比手写的直接证明耗费更多预算。默认预算下可能得到 Incomplete。去掉最后一个文件即可运行较短的手写对照。

## 往返翻译

```sh
./delta --brief --fuel=2000000 theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta theories/glivenko/roundtrip.delta
```

[roundtrip.delta](roundtrip.delta) 的 Include 沿 IPC 到 CPL 的包含关系逐步重建证明。RoundTrip.send 先用 Glivenko.lift，再用 Include.embed。取 A 为双重否定消去公理的一个实例，CPL.Returned 证明的是 ¬¬A。RecoverElimination 的第 2、3 行再用经典消去和 MP 恢复 A。若在第 1 行直接声称得到 A，检查器会拒绝。这一区别在两个系统共用同一语言时依然存在。

## 一般结论与核验范围

对本项目的无前提演算，有 CPL ⊢ A 当且仅当 IPC ⊢ ¬¬A。正向按有限推导归纳。IPC 自身公理用 Intro，新增的消去公理用 NNElimination，唯一推理规则 MP 用 NNMP。反向利用 IPC 的每条规则均为 CPL 的规则，再在 CPL 中消去两次否定。

这段归纳是外部数学证明。Delta 实际核验了上表中的具体源定理、译文、一次 MP 的模拟和一次反向恢复。模板在调用时才核验实例。程序可尝试转换本演算中任意已核验的具体证明。尚未在另一个形式系统中证明它对所有输入都成功。

## 用 Delta.Syntax 研究公式翻译本身

双重否定会不会把两个不同的公式变成同一个公式？先运行下面的文件。最后应看到 Contexts.Action、Contexts.Defined 和 Contexts.Faithful 三个 PASS。

```sh
./delta --brief --fuel=2000000 theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta theories/glivenko/contexts.delta theories/glivenko/read.delta theories/glivenko/properties.delta
```

先读[证明](properties.delta)。把任意输入公式的位置留空，用 □ 表示。将公式 A 填进去，整条译文就是 ((A → ⊥) → ⊥)。输入多长、有多少变元、有没有合取或析取都不影响这次填入。

| 在 Contexts 中核验的断言 | 读法 |
|---|---|
| Acts($book,Neg(Neg(Hole))) | 这个程序的作用是把输入填进 ((□ → ⊥) → ⊥) |
| Total($book) | 每个合式输入都有合式输出 |
| Injective($book) | 两个输出的句法树相同，则两个输入的句法树也相同 |

**为什么能找回输入？** 看译文最外层的蕴涵，取其左边，再取一次左边，就回到了输入。Here 标出空位，GoLeft 两次记录这条路径，Cancel 将它用于已经核验的程序。即使 IPC 证明两个译文逻辑等价，也不能由这个定理推出原公式的句法相同。

**为什么要读缩写？** [读取脚本](read.delta)输出 `Cases(Case(_, NN($a)))`。单看这一行，NN 完全可以只加一次否定。程序包还保存 NN 的展开体。[研究理论](contexts.delta)的 wrapper 核对两个端点共用文法，含有假常量和蕴涵，唯一分支把参数原样交给包中同名缩写。它还显式比较缩写体和 Reads 前提中的树。测试中单独更改缩写体会让 Expand 失败。只给缩写改名则不影响证明。

**证明用了哪些原则？** Contexts 是一个用户定义的专用演算。Acts、Total、Injective 是其公式构造子。Exists 规则采用有限上下文的填入总能完成这一原则。理由是空位返回输入，假常量返回自身，蕴涵把两个已填好的子式拼起来。GoLeft、GoRight 和 Cancel 采用自由句法构造子的可消去性。这些规则的数学解释在这里给出，尚未在 PA 等独立基础理论中证明。测试将编码项导出后，只加载 Contexts、该项和证明也能重验。

**复用的边界。** 这里的输入范围来自完整的 Prop，输出上下文只用空位、假常量和蕴涵。读取器针对当前 CPL、IPC 和单参数 $a 的单分支缩写调用，依赖表的布局也要匹配。若缩写恒返回 Bot，仍能得到 Total，但从常量中找不到空位。公式翻译的单射性不说明推导保持性。ProgramV1 尚不能引用 Glivenko.lift，关于所有证明的归纳仍见上节。

## 参照工作

[斯坦福哲学百科 §4.3](https://plato.stanford.edu/entries/intuitionistic-logic-development/) 介绍 Glivenko 的命题结果与双重否定排中律等引理。[Coq 项目 DNegMod 的报告](https://www8.cs.fau.de/wp-content/uploads/media/ws16/ober/miriam-ulrich-slides.pdf) 对照了整式和逐子式翻译。相关论文 [Negative Translations and Normal Modality](https://drops.dagstuhl.de/storage/00lipics/lipics-vol084-fscd2017/LIPIcs.FSCD.2017.27/LIPIcs.FSCD.2017.27.pdf) 进一步研究正规模态逻辑。定理 12、14 给出双重否定完全性失败的情形，定理 21、22 在加入模态双重否定移位的条件下给出正面结果。本项目只涉及非模态命题逻辑。外部项目的范围依据报告和论文，未复跑其 Coq 源码。
