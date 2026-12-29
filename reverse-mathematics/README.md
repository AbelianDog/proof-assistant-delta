# R10　单射值域与算术理解

在 RCA₀ 上，下面两条原理等价。

* 对每个只对数作量化、允许数和集合参数的公式，满足它的自然数组成一个集合。
* 每个从自然数到自然数的单射函数（即处处有定义的单射，不要求满射）都有值域集合。

第一条加到 RCA₀ 得到 ACA₀。这里讨论每个公式的理解实例，未在对象语言中量化公式。

## 运行与审阅

在仓库根目录执行 `.\delta.exe reverse-mathematics/main.delta`。先看 [range.delta](range.delta) 的两个证明，再看 [main.delta](main.delta) 中如何使用它们。

- [comprehension.delta](comprehension.delta) 列出共用的基础引理及两个扩展。Base 只收录本证明用到的 RCA₀ 推论。Delta 将这些推论视为原始规则。下面给出它们在 RCA₀ 中的数学论证。
- [formulas.delta](formulas.delta) 只定义算术公式的逻辑骨架。Formed 表示构造完成，不表示公式为真。
- [transfer.delta](transfer.delta) 指定每条源规则的目标证明。Use 开头的模板只重放共用规则。关键两行是 `Exists => Ranges.Projection` 和 `Image => Arithmetic.Range`。
- [main.delta](main.delta) 的 Interpret 把公式构造推导译为集合存在推导。Reverse 把里面每次任意投影替换为一次单射值域构造。Forward 则把单射值域换成投影。两个扩展共用 Claim，所以这两次迁移保持结论的字面形式。

例如取任意两个集合参数 A、B，考察

$$
\{n:\forall m\,\exists k\, (\langle\langle n,m\rangle,k\rangle\in A
\land \langle\langle n,m\rangle,k\rangle\notin B)\}.
$$

MatrixExample 把全称量词写成否定、存在、否定。Arithmetic.AllSome 先对差集投影，再对补集投影，最后取补。Ranges.Pulled 在不使用 Exists 规则的情况下得到同一结论。CheckReverse 中内层 `SyntaxTree[[...]]` 表示该公式对应的集合存在命题，外层 `Arithmetic[[...]]` 把它读到 Ranges 中。方括号只生成命题，实际证明来自 replay。CheckForward 独立检查相反方向。

## RCA₀ 中的基础论证

使用经典二阶算术，数的基本运算、Σ₁⁰ 归纳和 Δ₁⁰ 理解，允许集合参数。用三角数给数对编号，令
$T_s=s(s+1)/2$，$\langle n,m\rangle=T_{n+m}+m$。
给定 t，在 $s\le t$ 中取满足 $T_s\le t$ 的最大 s。由 $T_{s+1}=T_s+s+1$，有 $m=t-T_s\le s$，$n=s-m$。这给出唯一解码。除以二可写成有界等式 $2T_s=s(s+1)$。以下只需固定长度的嵌套数对。

Pred 可以描述一个条件，即使尚未得到其外延集合。Has(P) 表示存在以该条件为成员资格的集合。Same 表示逐点等价，Ext 用同一个集合见证两端的存在性。Parameter(i) 表示任给的集合参数。补、交以及 Even 所表示的 $n\mapsto 2n$ 下的逆像都由有界理解给出。这里有界理解是 Δ₁⁰ 理解的特例。

### 正向

用 $\langle y,x\rangle\in G$ 表示 $f(x)=y$。Injection 要求图 G 已存在、每个输入有唯一输出且不同输入的输出不同，因此 Graph 可取出图。算术理解应用于 $\exists x\,\langle y,x\rangle\in G$ 立即得到值域，即 Project(G)。此处确实没有用到单射性。

### 反向

任取已存在的集合 P，目标是形成其投影。写 $P(n,m)$ 表示数对编码属于 P。

1. **Least、Unique、Minimum**。由有界理解形成
   $D(n,m)\iff P(n,m)\land\forall j<m\,\neg P(n,j)$。
   同一 n 不可能有两个不同的最小见证。若有见证 b，只需在 $0,\ldots,b$ 中作有界最小化即可得到最小见证。反过来 D 蕴含 P。因此两者投影逐点相同。这里没有先假设任何投影集合存在。
2. **Branch**。对每个输入 $t=\langle n,m\rangle$，若 $D(n,m)$ 则输出 $2n$，否则输出 $2t+1$。解码和查 D 都是有界的，按此条件对输出、输入数对作有界理解得到函数图 Tag(D)。两个分支互斥且穷尽，输出唯一。
3. **Separate**。一奇一偶不相等。两奇数相等推出输入相等。两偶数相等推出 n 相等，由 Unique 得 m 也相等，所以输入相等。由此函数是单射。若直接使用 P，两个不同的见证会产生同一个偶数。
4. **Image**。仅在此处调用额外原理，取得该单射的值域 R。
5. **Pull、Decode、Ext**。用有界理解取 $E=\{n:2n\in R\}$。若 $2n\in R$，产生它的输入必走偶数分支，第一坐标必为 n，第二坐标就给出 D 的见证。反之任一这样的见证都使对应输入输出 $2n$。故 E 是 D 的投影，由第一步也是 P 的投影。

### 从任意投影到整个理解模式

按给定算术公式的有限构造做外部归纳。把自由数变量的值编码为环境 e，进入数量词时扩展为 $\langle e,m\rangle$。固定数参数和集合参数。每处原子公式的满足条件只涉及有限次项运算、坐标读取和集合查询，故可在 RCA₀ 中形成相应的环境集合。给每处原子分配编号 i，其环境集合即 Parameter(i)。

否定取补，合取取交，存在量词投影，其他经典联结词和全称量词由这三者定义。归纳得到所有满足原公式的环境组成的集合。固定其余参数，对所求自由变量作编码逆像，即得该实例。对每个公式分别给出有限证明，无需一个统一真谓词。

## 核验边界与反例

机器检查了上述封闭演算的模板和两个方向的具体迁移。数对运算、有界理解、最小化、奇偶分离和原子环境的构造仍由上面的数学证明支撑。尚未把它们从二阶算术原始公理逐行导出，也未在另一元系统证明转换程序对所有输入保真。

回归测试分别尝试去掉最小见证、在 Ranges 偷用 Exists、把不同原子编号都映到零。最后一种错误说明为何 Interpret 还须显式传源编号。若目标参数只由错误译文反推，得到的证明可能合法却回答了另一个问题。
