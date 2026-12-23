# 给定任意命题公式，Code.formula 都有输出吗？

**在 Folds 中，答案是肯定的。** 这是关于两份实际编译程序的全称定理。证明文件不提供样例输入，不请求执行记录。

```sh
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/fold-logic.delta theories/classical/pa/totality.delta
```

最后应看到 `PASS Folds.LetterTotal` 和 `PASS Folds.FormulaTotal`。建议先读[证明的最后九行推理](totality.delta)，再读[研究理论的定义](../../fold-logic.delta)。

## 0.23 由程序生成见证

```sh
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/fold-logic.delta theories/classical/pa/study.delta theories/classical/pa/fold-proofs.delta theories/classical/pa/derived-totality.delta
```

先读[三行证明](derived-totality.delta)。两个定理现在都指向 Code.formula 的包，LetterTotal 取其中 Letters 入口。上面原版的 LetterTotal 单独打包，两个版本的 FormulaTotal 使用同一程序。请分开运行两组文件。

[Study.witness](study.delta)从编译结果中取出分支，把对应子调用替换成 u、v，按目标构造子生成见证。例如把 Next 改成直接使用子结果，生成的见证会从 Up(Up(u)) 变成 u。[模板](fold-proofs.delta)仍需用 NextValue 核对实际程序。模板中五步和九步推理都可查看。三行指使用模板后的证明行数，未计程序声明、模板和见证生成代码。

这些模板只适用于 Folds 的两个类别与五种分支。尚未证明任意结构递归程序都全定义。独立重验测试导出程序和五个见证，将打印的 @u、@v 还原为脚本中的 u、v，再只加载 Folds、模板、数据与最后两个证明。

## 定理里的量词

[实际翻译](encoding.delta)从 CPL 的编号和公式生成 PA 的项。我们在第三个系统 Folds 中谈论这件事。以下两行只取程序定义。

```delta
internalize $letters = Inspect(Code.letter);
internalize $program = Inspect(Code.formula);
```

| 在 Folds 中核验的闭公式 | 量词范围 |
|---|---|
| `forall i, exists u, Eval($letters,Letters,i,u)` | i 走遍由 Z 和 Next 写出的有限编号 |
| `forall a, exists u, Eval($program,Formulas,a,u)` | a 走遍由 F、Atom、Imp 写出的有限公式，字母编号和嵌套深度没有预设上界 |

u 表示由 Zero、S、Add、Mul 构成的有限闭项。这些是目标 PA 语言的一部分。比如要交付的可以是一个乘法项，无需先算出相应的十进制数。Eval 的第一个参数固定整份程序和依赖，第二个参数选取其中的函数。证明字母分支时必须使用当前程序里那份 Letters。

## 论证用了哪些原则

**程序表示。** Inspect 把 ProgramV1 的节点对应到 Folds 语言。依据[表示约定](../../../docs/translation/INTERNALIZATION.md)，Z、Next、Atom 等标签按名称和元数区分，函数体中的递归调用也保留下来。侧条件 source 核对源文法的两个类别和五种构造子。此处采用保守的形状匹配，重新排列声明、改名或扩展语言可能需要相应调整。目标语言中构造子的类别由原翻译的合式性检查提供。

**有限求值。** 对给定的合法程序包，取以下五条规则在闭输入、闭输出上的最小封闭关系，作为 Eval 的预期解释。可把一个关系实例的证据理解为一棵有限的求值树。

| 规则 | 要先给出哪些子调用的结果 |
|---|---|
| InitialValue、FalseValue | 没有子调用，直接检查常量分支的右侧 |
| NextValue | 前一个编号的结果 |
| LetterValue | 字母编号的结果 |
| ArrowValue | 左右子公式各自的结果 |

每条规则都要通过 equation。它找到编译后的有序分支，逐层比较右侧和提出的结果项。只能在规定位置用已给的子结果替换对应的递归调用。对整个原输入的自调用不能冒充对子项的调用。这五条规则没有量词，也没有任何一条宣称存在输出。

**存在与归纳。** Inductive 明列了存在引入、单个和两个见证的传递、全称量词下的推理以及两条结构归纳规则。自由的输入、输出变量分属不同类别。Combine 要求两个见证变量互异，不能自由出现在对方的假设中，也不能从结论的存在量词中逸出。归纳规则检查每个前提是否确为同一性质的相应代入式。代入只覆盖本证明需要的公式形状。

## 证明过程

1. 对编号归纳。零号的见证为 S(Zero)。若前一个编号有结果 u，则 Next 分支给出 S(S(u))。用 Transport 消去对特定 u 的依赖，再用 IndexInduction 得到第一个全称结论。
2. 对公式归纳。假常量的见证为 Zero。对任意字母编号 i，在包含 Code.formula 的程序包内再核验编号引理，取其输出作 Atom(i) 的见证。
3. 对蕴涵，分别取两个子公式的输出 u、v。记 s 为 u+v，提出见证 S(S(2×(s×s+u)))。这里的 2 写成 S(S(Zero))。ArrowValue 核对它和程序分支的对应。Combine 从两个独立的存在前提推出该见证存在。FormulaInduction 把三种情形合成第二个全称结论。

## 从定理到实际运行还隔着什么

上面的闭公式由 Delta 在 Folds 中核验。以下联系是对该片段的外部论证。源文法的闭树和 Folds 的闭输入按构造子一一对应。对五个分支分别看，编译后的 match 都在对应输入处选中唯一的分支。对分支右侧作结构归纳，常量和构造子直接产生相应的项，每处递归调用都由所需子推导提供结果。同一子调用可以重复出现，复制有限次证据仍然有限。这样可把有限求值树展开为该程序的有限计算。反过来，按完成的调用树自底向上读，可取得每一步所需的子结果和分支实例。

这个论证依赖实际的程序提取、编译和求值实现。没有在 Folds 中验证 C++ 解释器。没有声称每个输入都能在固定的内存、项高和 --fuel 限制下完成。耗尽资源仍报告 Incomplete。

## 可检验的区别

[回归测试](../../../tests/test.py)导出两个程序对象，在不加载 CPL、PA 和任何翻译定义的进程里重新核验定理，还尝试替换归纳变量、交换程序和伪造见证。把 Next 分支改成直接返回子结果后，全部字母都得到相同的项。原见证失败，改用子结果作见证后仍能证明全定义性。故全定义性不蕴含单射性。这里也没有证明推导保持性、语义可靠性或完全性。
