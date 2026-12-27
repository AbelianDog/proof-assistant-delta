# 四个可以逐行审阅的翻译实验

[一阶 Q₀ 的模型](q0/README.md)从两条一阶公式递归生成 ZFC 公式，证明论域戴德金无限。

旧的[闭句标签实验](reduct/README.md)用两次 proofmap 把后继理论的推导转成 ZFC 中的证明，再沿同一论域迁移结论。

小项目见[康托尔对角论证](cantor/README.md)，在 ZFC 中改变行的定义，复用同一份证明。

进阶实验见[自动机的对角语言与证明迁移](automata/README.md)，比较沿用同一个反例和重用同一种证明方法。

从根目录运行，每条命令单独启动。Windows 将 ./delta 换成 ./delta.exe。去掉 --brief 可以看最终公式。先看源定义和最后几行证明，再按需回看模板。

| 问题 | 从哪里读 | Delta 核验到哪一步 |
|---|---|---|
| E 能推出哪些字？ | [步数编码](unary/pa.delta) | PA 中两个带全称量词的方向 |
| 换成对规则封闭的集合，结论变吗？ | [集合交](unary/sets.delta) | 自定义自然数集合演算中两个集合包含 |
| 消去 λ 后，应用是否实现代入？ | [输入与输出](ski/check.delta) | 对具体输入自动构造并核验 SKI 归约证明 |
| 交换合取与析取，推导怎样变？ | [对偶翻译](duality/dual.delta) | 核验反向推导和往返实例，所有源规则都经过实际转换 |

SKI 可直接运行 `./delta --brief --fuel=5000000 theories/samples/ski/main.delta`，入口文件声明三个依赖。

## 0.25 的写法比较

| 实验 | 之前 | 现在 | 取舍 |
|---|---|---|---|
| PA | 在 translate 块中保存 word 的输出 | `expr $step : Term = E[[$stride]];` | 后面反复用步长，保留短名 |
| 集合 | `Intersection($closed)` | `Intersection(E[[$stride]])` | Intersection 要求 Family，排除了返回 Nat 的 number。证明中仍用 $closed |
| SKI | 先保存两个编译结果 | `Ap(Lambda[[$f]],V(2))` | 直接看出编译了谁。重复调用会重新求值 |
| 对偶 | 手写翻译后的目标 | `Dual.order(...)` 和 `L[[L[[...]]]]` | 标题写变换，末行保留手写结果作独立对照 |

两份 E 实验仍用 Inspect 读取系统引用。SKI 和对偶仍用 proofmap 转换推导。行内调用只负责表达式。

## 一、用步数表示 E 的证明

```sh
./delta --brief --fuel=5000000 theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/addition.delta theories/samples/unary/source.delta theories/samples/unary/pa.delta
```

[源系统 E](unary/source.delta) 的字只由 Z 和 Next 构成。Z 是公理，每一步给上一个字加两层 Next。例如 Z、Next(Next(Z))、再加两层，分别对应 0、2、4。长度翻译把 Z 送到 Zero，把 Next 送到算术后继 S。每个自然数对应唯一一个字。

**程序究竟读了什么？** system_code(E) 取出真实声明。Inspect.stride 检查文法、初始公理、规则个数、参数、前提和侧条件。它从结论外面逐层剥掉 Next，直到回到前提中的原参数，数出步长 d。修改公理、增加规则、改成常量结论或遇到其他文法会使匹配失败。这里只支持规定顺序的单链规则，不能直接用于有多条推理路线的系统。

**为什么 k 可以代表整份证明？** 这里数的是 Advance 的次数，公理记为 0。任何闭推导的末步只有两种可能。若为 Initial，结论长度为 0。若为 Advance，剥掉末步便得到唯一的子推导，长度少 d。归纳得任意 k 步推导的结论长 d×k。反过来，从 Initial 起重复 k 次 Advance 就能重建推导。这个对应是外部数学论证，计数时忽略证明文件中的无关行。

于是把“长 n 的字有证明”写成 ∃k (n=d×k)。偶数独立定义为 ∃k (n=k+k)。程序没有把偶数定义抄进证明检查。读 [PA 文件](unary/pa.delta)时，Not(∀k, Not(...)) 就是经典逻辑中存在量词的写法。

- PA.Base 和 PA.Advance 核对编码的初值和递推。PA.Endpoint 用已有 PA 归纳证明 ∀k (2×k=k+k)。
- ExistsMap 用全称规则和逆否将逐点蕴涵提升到存在量词。PA.Sound 与 PA.Complete 分别证明两个方向，全称量化 n。

这里用的是 [已有 PA](../classical/pa/pa.delta)。没有引入一般序列库，也没有在 PA 中另证解释器或编码器正确。要把任意多前提推导算术化，步数会丢掉分支信息，仍需更强的表示。

## 二、用集合描述相同的 E

```sh
./delta --brief --fuel=5000000 theories/samples/unary/source.delta theories/samples/unary/sets.delta
```

[Sets](unary/sets.delta) 是关于自然数子集的专用演算。完整的 ZF 库目前没有这个实验所需的自然数运算与归纳定理。这份文件明确列出了采用的集合原则，不声称已经从 ZF 公理导出它们。

Family 描述一个集合 X 必须满足的条件。Contains(0) 表示 0 ∈ X，Stable(d) 表示每当 x ∈ X 就有 x+d ∈ X，Both 表示同时满足两项。X 是隐含参数。Member(X,F) 表示 X 满足条件 F，Every(F,G) 表示每个满足 F 的集合都满足 G。Intersection(F) 表示所有满足 F 的自然数子集之交。Multiples(d) 是所有 k×d 组成的集合。

翻译沿用同一份 Inspect.stride，产生条件 Both(Contains(0),Stable(2))。它用构造子保留 X 的位置，尚未生成一条带显式自由变量的 ZFC 公式。这是试验中暴露的参数化表达式需求。

**可靠性。** 偶数集含 0 且加 2 封闭，故属于这个集合族。交集包含于其中。

**完全性。** 交集继承每个成员共有的初值与封闭性。从 0 开始归纳，所有 2 的倍数都属于交集。Induct 规则采用对 k 归纳得到的集合原理，对任意步长 d 和任意 X 适用。

**修改实验。** 把源规则结论改成 Next(Next(Next($w)))，分别运行前两条命令。翻译自动读出 3，旧的偶数证明都失败。将集合脚本中表示 2 的 Succ(Succ(O)) 改成表示 3 的 Succ(Succ(Succ(O))) 后，两条集合包含重新成立。回归测试在内存里做了这些修改。

## 三、λ 项到 SKI

```sh
./delta --brief --fuel=5000000 theories/samples/ski/calculus.delta theories/samples/ski/compiler.delta theories/samples/ski/check.delta
```

[源语言和规则](ski/calculus.delta)用 Var(0) 表示编号 0 的名字，Lam(0,M) 表示 λx.M，其中 x 的名字是 0。编号是名字，非绑定深度。先翻译内层 λ，再消去外层。[Compile.bracket](ski/compiler.delta) 的输入 M 已经没有 λ，变量出现即为自由出现。写 MN 表示 Ap(M,N)。

| 条件 | [x]M | 对应 SKI 推导 |
|---|---|---|
| x 不出现 | K M | K M N ↠ M |
| M 是 x | I | I N ↠ N |
| M 是 A B 且含 x | S ([x]A) ([x]B) | 先用 S，再分别归约两个孩子 |

**一般证明。** 对无绑定项 M 作结构归纳。前两行的右侧恰为 M[x:=N]。第三行先归约到 (([x]A) N) (([x]B) N)。由两个归纳假设及应用的相容性，得到 A[x:=N] B[x:=N]，即所求。这个引理适用于消去内层抽象后的项，不声称任意 λ 等式都能按同一方向归约。

**机器检查。** Walk 的 Visit(x,M,N) 记录按上表处理 M 的分支选择。作者为具体输入给出有限的分支树。Simulation.goal 独立计算抽象应用与代入的两端。proofmap 把每一行转换成 SKI 的普通推导，SKI 自身只有 I、K、S 及归约闭包规则。[例子](ski/check.delta)检查 (λx.x (y x)) z 归约为 z (y z)，以及同名遮蔽 λx.λx.x。一般结构归纳仍是上面的外部论证。没有把 Walk 的成功当成 SKI 的结论。

## 四、命题对偶

```sh
./delta --brief --fuel=5000000 theories/samples/duality/lattice.delta theories/samples/duality/dual.delta
```

[演算 L](duality/lattice.delta)取带上下界的格与逆序的一元否定。A ⊢ B 是表述推导方向的一个对象表达式。此处只主张所列规则下的对偶性，没有假定这套规则刻画全部经典有效式。

**公式往返。** 对公式结构归纳。原子保持不变，上下界交换两次后恢复。否定保留并对孩子用归纳假设。合取、析取交换两次，左右孩子同样由归纳假设恢复。因此 D(D(A)) 与 A 是同一棵树。

**推导反向。** 对推导末步归纳。恒等对应自身，上下界互换，两个投影对应两个注入，合取引入对应析取消去。否定逆序仍用逆序规则。最容易错的是 Cut。原来有 A ⊢ B 与 B ⊢ C。翻译后依次得到 D(B) ⊢ D(A) 和 D(C) ⊢ D(B)，所以要先用第二条，再用第一条。

[Dual.turn](duality/dual.delta)据此把全部 11 条规则对应到模板。Swap、Route、Bounds 和返回方向合计覆盖 11 条。Check 和 Recover 分别核对具体的反向结论和往返结论。Delta 对实例逐步重验，没有在第三个理论中量化任意证明。把 Backwards 的前提顺序改回 1,2 就能看见失败。
