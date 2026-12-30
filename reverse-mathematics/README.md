# R10　在 RCA₀ 上研究单射值域原理

目标是在 RCA₀ 上证明，算术理解模式与“每个从自然数到自然数的单射都有值域集合”等价。**正向已核验，反向未完成。** 旧版集合封闭演算已移除。

在仓库根目录执行

```powershell
.\delta.exe --brief --fuel=5000000 reverse-mathematics/main.delta
```

单独查看正向可运行 `.\delta.exe reverse-mathematics/range.delta`。反向的图公式展开较大，默认预算可能返回 Incomplete。

## 从句法开始

[formulas.delta](formulas.delta) 中小写字母表示数变量，大写字母表示集合变量，均可带数字下标。数项由变量、Zero、后继、加法、乘法组成。原子公式包括数的等式、小于和隶属。集合相等可逐元素表达。没有集合项构造器或原始投影操作。

[logic.delta](logic.delta) 采用经典 Hilbert 演算，数和集合各有全称量词、概括、实例化、分配规则。数变量可代入数项，集合变量只可代入集合变量。存在量词、合取和双条件均展开成蕴含、假和全称量词。例如

```delta
existsSet R, forall y, y in R iff (exists x, Pair(x,y) in F)
```

数变量用 `forall` 和 `exists`，集合变量用 `forallSet` 和 `existsSet`。两类全称记号都显示为 ∀，两类存在记号都显示为 ∃。

整句断言存在一个集合 R，其元素恰是图 F 中出现的第二坐标。Pair 是数项缩写，展开为 (x+y)²+x。图使用先输入、后输出的顺序。尚未在 RCA₀ 内证明这个配对项的单射性。

## 三个理论

[comprehension.delta](comprehension.delta) 中 RCA0 在逻辑之上加入后继、加乘递归和小于的零与后继公理，以及两条模式。

1. Induction 只接受 Σ₁⁰ 公式。检查起点和后继式是否为同一公式的合法代入。基例与归纳步都在蕴含式左侧。[basic.delta](basic.delta) 用它证明 0+x=x。
2. Delta 接受两个 Σ₁⁰ 公式 p、q，要求新集合变量在两者中均不自由出现。结论为“若对所有 x，p 等价于非 q，则存在恰好收集满足 p 的 x 的集合”。要得到集合存在，仍须给出互补性的证明。Copy 取 p 为 x 属于 F，q 为非 p，使用逻辑引理 Double。

Σ₁⁰ 的输入采用存在前缀加有界矩阵的形式，允许空前缀。矩阵接受原子式、假、蕴含及 `forall x, x < t -> p`，要求界项 t 中没有自由的 x。可用否定有界全称表达有界存在。没有自动前束化或等价公式识别。

ACA0 在 RCA0 上加入算术理解。允许自由集合参数，拒绝集合量词和待定义集合的自由出现。IR 在 RCA0 上只增加一条闭句 RangePrinciple，前件为全域、单值和单射，后件为值域存在。两者都不假定其他集合存在规则。

## 正向证明

[range.delta](range.delta) 以“存在 x 使 Pair(x,y) 属于 F”为理解公式，取得值域。K 加入单射前件，GenSet 对 F 概括。正向不依赖单射性。

[transfer.delta](transfer.delta) 的 ReadIR 把 IR 公式原样送至 ACA0。proofmap 对 RangePrinciple 使用刚才证明的 Forward，其他步骤重放逻辑和算术规则。[main.delta](main.delta) 中 IR[[...]] 给出预期结论，replay 把 IR.UseRange 的推导变为 ACA0.Instance。被核验的是这个实例。若仅提供固定参数的 Image，翻译后的全称公理无法匹配，回归测试要求拒绝。

## 反向证明的进度

[graph.delta](graph.delta) 定义有界公式。给定集合 P，First(n,m,P) 表示 m 是第一个使 Pair(n,m) 属于 P 的见证。输入 t 若编码这样的数对则输出 2n，否则输出 2t+1。没有数对编码的输入也走后一分支。Edge(a,P) 要求 a 是一个符合该条件的输入输出对的编码。

[reverse.delta](reverse.delta) 核验了三步。

- MakeGraph 在 RCA₀ 中用 Delta 取得恰好满足 Edge 的编码集合 G。
- EvenPart 在 RCA₀ 中对任意 R 取得满足 2n 属于 R 的 n 构成的集合。
- UseRange 在 IR 中将全称公理实例化为关于 G 的条件句。它还需要 Injection(G)。

剩余证明必须在数项层面证明配对编码唯一、坐标界、最小见证存在和唯一、奇偶分离及倍增消去，进而证明 G 全域、单值、单射。随后才能应用 UseRange，证明偶数部分恰好给出 P 的投影，并对任意算术公式的构造恢复理解实例。目前没有将这些待证结论登记为规则或公理。
