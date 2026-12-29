# 皮亚诺算术

## 具体数字等式

导入 logic.delta、substitution.delta、pa.delta、fol-simp.delta 和 norm-num.delta 后可写

```delta
proof Mixed in PA : 2 × (1 + 1) = 3 + 1 := norm_num
```

`norm_num` 在 PA 中使用 AddZero、AddSucc、MulZero、MulSucc 逐步展开加乘，由 FOL.Backward 传递等式，最后用 Refl 收尾。也可以直接写 `:= simp`。FOL 在 fol-simp.delta 里指定如何替换和收尾，PA 在 norm-num.delta 里选定 Arithmetic 规则集。策略的名字是 `norm_num`，适用系统由 `in PA` 限定。较大的数字可能耗尽化简步数或计算预算。策略失败不能推出等式为假。

## 自然数上的八条定理

[pa.delta](pa.delta) 在系统内声明 `abbr nat = Zero | S;`。先看 [1 + 1 = 2](../../../examples/proofs/pa-numerals.delta) 如何通过递归公理和等号替换得到。数字缩写本身不计算加法。

打开 [numbers.delta](numbers.delta) 即可运行全部证明。变量只取自然数。零和后继是原始符号，1 表示零的后继，2 表示 1 的后继。加法和乘法由 [PA 公理](pa.delta) 约束。等号替换和反证所需的逻辑推导见 [logic.delta](logic.delta)。本例不依赖集合论。

```powershell
.\delta.exe --brief theories/classical/pa/numbers.delta
python -B src/panel.py theories/classical/pa/numbers.delta
```

| 定理 | 结论 | 读证明时看哪里 |
|---|---|---|
| NoFixedPoint | S(x) ≠ x | 假如后继是固定点，单射性会让前一个数也成为固定点。 |
| AddOne | x + 1 = S(x) | 用加法递归式展开 1。 |
| MulOne | x × 1 = x | 先化到 0 + x，再用已证的 ZeroPlus。 |
| Double | x × 2 = x + x | 将 MulOne 的全称结论实例化。 |
| ZeroTimes | 0 × x = 0 | 公理直接给出 x × 0 = 0，交换两侧因子后的式子需要证明。 |
| AddAssoc | (a + b) + c = a + (b + c) | 对 c 归纳，两边都化为原式的后继。 |
| AddCancel | x + z = y + z ⇒ x = y | 第 9 步消掉一层后继，第 10 步接上归纳假设。 |
| MulDistrib | x × (y + z) = x × y + x × z | 第 11 至 13 步用结合律把最后一个 x 移进括号。 |

先读 NoFixedPoint。第 1 行证明零的情形。第 2 行用后继的单射性。第 3 行取逆否命题，得到归纳步。最后一行的 `proof PA.Induct 1 3` 指定第 1 行为基础、第 3 行为归纳步。将 3 改为问号，面板会显示待补的蕴含式，后件仍是待推断的参数。补回第 3 行后，归纳规则会检查后件是否把 x 正确替换成了 S(x)。

## 在 PA 中研究经典命题逻辑

本目录是独立实验。不要同时加载上级目录的旧 CPL 和 Pure。两个版本使用了不同的 Hilbert 公理基。此处目标是无前提定理与重言式的对应，目前完成了源演算、PA 的定义与编码的三类分离证明。

从仓库根目录运行，Windows 下将 ./delta 换成 ./delta.exe。

```sh
./delta --brief --fuel=500000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/addition.delta theories/classical/pa/encoding.delta theories/classical/pa/example.delta theories/classical/pa/separation.delta
```

应看到 PA.ZeroPlus、PA.SuccPlus、PA.AddComm、CPL.FirstIdentity、PA.AboveOne、PA.Distinct 和 PA.IdentityNotFirst 通过，另有 Code 的输入与译文对照。最后应看到 PA.ArrowNotLetter 和 PA.IdentityNotSecond。完整推导需要高于默认值的预算。

## 单独研究 Code.formula 程序

[program.delta](program.delta) 从编译后的表达式映射生成 PA 闭项，执行反向核对，再以 Nonzero 证明该项不等于零。见[精确运行命令和表示说明](../../../docs/translation/INTERNALIZATION.md)。本实验另行运行，加载的端点语言中登记了哪些变量也会影响编码。完整算术项很大，运行时建议使用 --brief。

## 对所有输入证明有输出

[全定义性证明](TOTALITY.md)在 Folds 中给出两个全称存在定理。它读取编译后的 Code.letter、Code.formula 及相应依赖，检查五种构造子的分支方程，对编号和命题公式作结构归纳。无需给出执行样本。证明和 PA 中关于编码算术性质的定理可分别运行。

## 在第三个系统中核验 Code.letter

[trace.delta](trace.delta) 对 Z 和 Next(Z) 分别取执行记录。Reader 检查基础分支和递归分支，最后证明 Next(Z) 在这份记录中产生三个后继。证明只依赖 Reader 的规则和给定的目标表达式。该规则适用于以零及其后继作初值、在一次递归结果外添加若干后继的片段。见[运行方法及限制](../../../docs/translation/INTERNALIZATION.md)。PA 内的一般执行关系仍待定义。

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

fold formula 的右侧直接使用孩子的译文。Atom 中的编号由前面的 fold letter 翻译，蕴涵的两个子公式由 formula 递归翻译。PairCode 是算术缩写。回归使用[固定算术项](../../../tests/fixtures/pa-term.txt)比较一条嵌套公式的实际结果，尚未证明所有输入上的等价性。

[encoding.delta](encoding.delta) 把一条命题公式译为闭算术项。以下用通常的自然数运算说明其预期值，a、b 表示左右子公式的编码值。

| 公式 | 编码值 |
|---|---|
| 假 | 0 |
| 第 i 个字母 | 2i+1 |
| 蕴涵 | 2+2·((a+b)²+a) |

在标准自然数中，三类分别落在零、奇数、正偶数。固定 s=a+b 时，配对值在 s² 到 s²+s 之间，严格小于 (s+1)²，所以能恢复 s，再恢复 a 和 b。配对单射性目前只有这段外部论证。三类的分离已在 PA 内证明。配对只用 PA 已有的加乘符号，但展开平方会复制子项，偏斜长公式的译文可能指数增长。当前方案用于检验接口，尚未选定大规模证明的编码格式。

旧实验中不同字母编号允许重合。这里 PA.AboveOne 由后继单射与零不是后继推出 ∀x S(S(x))≠S(0)。PA.Distinct 用具体译文实例化它，得到第二个字母与第一个字母的编码不同。PA.IdentityNotFirst 同理区分 p₀→p₀ 与 p₀。改动 Code 使两个编号重合，会在 Universal 的代入检查处失败。

## 为什么任何蕴涵码都不会是字母码

[separation.delta](separation.delta) 中的 Twice、LetterCode 和 ArrowCode 都是[编码文件](encoding.delta)中的算术项缩写。令 i 为字母下标，n 为配对的结果。PA 证明了以下三个闭公式，这里用常用数学记号书写。

| 定理 | 结论 |
|---|---|
| LetterNotFalse | ∀i (2i+1 ≠ 0) |
| ArrowNotFalse | ∀n (2n+2 ≠ 0) |
| ArrowNotLetter | ∀n ∀i (2n+2 ≠ 2i+1) |

前两项直接用后继非零。第三项允许 n 取任意值，所以即使还没有证明配对函数的单射性，也能先证明这一步。

1. DoubleStep 从乘法、加法递归方程得到 2(x+1) = 2x+2。
2. EvenOdd 对 x 归纳证明 ∀y (2x ≠ 2y+1)。当 x 为零，用等号对称性和后继非零。
3. 在归纳步，把 y 分成零与后继。若 y 为零，左边至少有两个后继，右边只有一个。若 y 为后继，假设两边相等，消去两层后继就与归纳假设冲突。Cases 用现有归纳公理导出这次分类，Distribute 检查 y 在归纳假设中没有自由出现。
4. 把 x 换成 n+1，再用 DoubleStep 改写，得到 ArrowNotLetter。

## 这和翻译程序有什么关系

蕴涵分支直接使用 ArrowCode。字母分支按 Z、Next 递归添加后继。LetterBase 和 LetterStep 证明算术项 LetterCode 的初值和递推式与这两条分支一致。对有限源编号作外部结构归纳，便可逐个构造译文等于该算术项的 PA 证明。这里没有在 PA 中定义 DML 程序的执行。

IdentityNotSecond 实际取出 Code 产生的 p₀→p₀、p₁ 和配对项。先将配对项、1 依次代入一般定理，再用字母的两个方程改写到实际译文。证明不需要展开求出那个平方的数值。改变蕴涵分支的配对值，即便奇偶性仍对，原来的特化也会失败。

## 仍待证明

一般编码的单射性、解码、有限序列、合法推导与有限赋值的算术定义，以及它们与实际 CPL 的对应仍待建立。随后才能分别对推导与公式进行归纳，证明可靠性、真值引理与完全性。当前没有把这些性质或 Prove、Sat 的预期含义作为 PA 公理。

分阶段证明目标与验收条件见[证明计划](PLAN.md)。

## 算术项的图像

单独运行 `./delta examples/proofs/pa-graphs.delta`。[graphs.delta](graphs.delta) 使用已有的 Universal、Replace 和派生规则。以 out = t 为图像，先证明存在输出，再证明任意两个输出相同。请为 out、other、slot 保留新鲜名字，具体实例仍受代入检查。示例覆盖多项式及 Code.formula 对蕴涵使用的算术项。这里没有证明这个编码对所有输入都单射，也没有假定任意可计算函数的图像都能在 PA 中定义。

另一个独立实验 [Coding](../../representability.delta) 讨论由已知图像构造复合图像。对角代入和否定的两条基本依据是 Coding 的公理，未加入 PA。
