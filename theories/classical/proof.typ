#set document(title: "经典命题逻辑的可靠性与完全性——一个纯一阶条件证明")
#let ink = rgb("#173755")
#let jade = rgb("#00685f")
#let rust = rgb("#99451f")
#let sans = ("Microsoft YaHei", "SimHei")
#set page(paper: "a4", margin: (x: 23mm, y: 24mm),
  header: text(font: sans, size: 9pt, fill: ink)[DELTA　/　数理逻辑 #h(1fr) 经典命题逻辑 · 条件证明],
  footer: context text(size: 9pt, fill: ink)[Hilbert 演算 #h(1fr) #counter(page).display("01")　/　#counter(page).final().first()])
#set text(font: ("Libertinus Serif", "STSong", "SimSun"), size: 12pt, lang: "zh", fill: rgb("#182533"))
#set par(justify: true, leading: 0.72em)
#show heading: set text(font: sans, fill: ink)
#show heading.where(level: 1): set text(size: 20pt)
#show heading.where(level: 2): set text(size: 14pt)
#let tag(t, c) = text(font: sans, fill: c, weight: "bold", size: 11pt)[#t　]
#let defn = tag("定义", jade)
#let boxnote(t, c, body) = block(width: 100%, inset: 10pt, stroke: (left: 2pt + c), fill: c.lighten(94%))[#tag(t,c)#body]
#let hyp = boxnote.with("预设", rust)
#let thm = boxnote.with("结论", ink)
#let sec(n,t) = {pagebreak(); heading(level: 1)[#text(fill: jade)[#n]　#t]}
#let tab(..args) = table(stroke: (x,y) => (bottom: 0.45pt + rgb("#c7d5dd")), inset: 6pt, ..args)

= 经典命题逻辑的可靠性与完全性
#text(size: 14pt, fill: jade)[一个纯一阶条件证明]
#v(6pt)

给定一个有限命题公式 $A$，我们可以做两件事。第一，寻找一列以 $A$ 结尾的 Hilbert 推导。第二，列出 $A$ 中出现的命题字母的全部二值赋值，检查每一行的计算结果。为什么这两种判据给出相同的答案？

本文只考虑无前提定理。外部要说明的对应为
$ tack.r A quad "当且仅当" quad A " 在每个二值赋值下为真。" $

== 把问题写成一阶命题
用一阶项编码命题公式。令 $D(x)$ 表示可证性断言，$E(v,x)$ 表示满足关系，记 $V(x) := forall v thin E(v,x)$。这些符号的预期意义需要条件来约束。设 $H_0$ 为可靠性用到的条件，$H$ 为全部条件，具体列于第 3、4 页。

#thm[在无等号的经典一阶逻辑中，分别证明
$ H_0 &=> forall x (D(x) => V(x)), \
  H &=> forall x (V(x) => D(x)), \
  H &=> forall x (D(x) <=> V(x)). $
第三式由前两式及 $H => H_0$ 得到。]

== 怎样读这份证明
#defn 展开一个缩写不会增加任何前提。例如 $V(x)$ 可以处处换回 $forall v thin E(v,x)$。

#hyp[指定某个符号满足一条性质，会限制允许的解释。例如要求有一个类码代表某赋值下的全部真式。这类要求都进入条件命题的前件。]

可靠性从任意赋值出发，证明真式类对演算封闭。完全性反过来从恒真式出发，先处理无字母公式，再逐个消去字母。第 7 页给出这些条件的一种共同解释，并说明所得结论的限度。

== 预设在何处使用
#tab(columns: (1fr,1fr),
 [证明步骤],[直接使用的条件],
 [证明真式类封闭，再应用最小性],[$Sigma$ 与 $L$],
 [决定无字母公式],[$C(d)$、$u$ 的成员条件与 $I_0$],
 [排除恒真式的否定可证],[可靠性、假与蕴涵的真值条件],
 [由两支回到原式],[$W$、$C(d)$、$k$ 的成员条件与 $I_1$])

#sec("01", "源演算与句法编码")
#defn 命题公式是按下列文法生成的有限树，其中 $i$ 为非负整数。
$ A ::= bot quad | quad p_i quad | quad (A arrow.r A). $
约定 $¬ A := A arrow.r bot$，$top := bot arrow.r bot$。把 $A$ 中每一处 $p_i$ 同时替换为 $top$ 或 $bot$，所得公式分别记作 $A_i^+$、$A_i^-$。替换只检查字母编号，且与蕴涵构造交换。例如
$ (p_0 arrow.r p_0)_0^+ = (top arrow.r top), quad
  (p_0 arrow.r p_0)_0^- = (bot arrow.r bot). $

== 一套 Hilbert 公理基
#tab(columns: (auto,1fr,auto),
 [编号],[公理或公理模式],[用途],
 [1],[$bot arrow.r bot$],[否定假式],
 [2],[$B arrow.r (A arrow.r B)$],[后件可证],
 [3],[$¬ A arrow.r (A arrow.r B)$],[前件可反驳],
 [4],[$A arrow.r (¬ B arrow.r ¬ (A arrow.r B))$],[反驳蕴涵],
 [5],[$A_i^+ arrow.r (A_i^- arrow.r A)$],[合并两个替换分支])
#v(3pt)
#defn 一份证明是非空有限公式列。每一行或者是表中一项的实例，或者由先前两行 $A arrow.r B$、$A$ 得到 $B$（分离规则，MP）。存在以 $A$ 结尾的证明，记作 $tack.r A$。第 5 项的两个前件由同一个 $A$ 和同一个 $i$ 确定，不能任意选取。

== 二值赋值
#defn 在一棵公式树上，给每个出现的字母指定一个值 $0$ 或 $1$，同一字母的各次出现取相同值。递归计算
$ w(bot)=0, quad w(A arrow.r B)=max(1-w(A),w(B)). $
若每次赋值都给出 $1$，就称该公式为重言式。含 $n$ 个不同字母的公式只需考虑 $2^n$ 行，其中无字母公式恰有一行。

== 将公式写成一阶项
用 $0$ 和一元符号 $S$ 写编号 $overline(i) := S^i(0)$。用常量 $f$、一元符号 $P$ 和二元符号 $r$ 递归定义编码 $q$。
$ q(bot) &= f, quad q(p_i) = P(overline(i)), \
  q(A arrow.r B) &= r(q(A),q(B)). $
于是 $q(p_0 arrow.r p_0)=r(P(0),P(0))$。右侧是一阶项，放入谓词 $E$ 的第二个位置才得到一阶公式。下文用 $arrow.r$ 写源语言蕴涵，用 $=>$ 写一阶蕴涵。编码等式是关于记号的外部约定。

#sec("02", "可靠性的前件")
所有一阶变元都在同一个非空论域上取值。$a,b,x$ 提示公式码，$i$ 提示编号，$v$ 提示赋值，$s$ 提示类码。这些提示不限制量词的范围。下列条件中未写出的自由变元一律全称闭合。

#defn 写 $s[x] := M(s,x)$，其中 $M$ 是二元谓词。以 $d$ 表示定理类码，$T(v)$ 表示真式类码。约定
$ D(x) := d[x], quad N(a) := r(a,f), quad V(x) := forall v thin E(v,x). $
$h(a,i)$ 和 $l(a,i)$ 分别意指真替换和假替换的结果。此处它们只是二元函数符号。

== 真值与替换
#hyp[记下列五条的合取为 $Sigma$。
$ &¬ E(v,f), \
  &E(v,r(a,b)) <=> (E(v,a) => E(v,b)), \
  &E(v,P(i)) => (E(v,h(a,i)) => E(v,a)), \
  &¬ E(v,P(i)) => (E(v,l(a,i)) => E(v,a)), \
  &T(v)[x] <=> E(v,x). $]
第三、四条只要求在当前字母取值与替换相符时，从分支的真推出原式的真。第五条保证能在下面的最小性条件中取 $s=T(v)$。

== 什么叫对演算封闭
#defn $C(s)$ 缩写下列六式的合取。每行分别对 $a,b,i$ 中实际出现的变量全称闭合，保留参数 $s$。
$ &s[N(f)], quad s[r(b,r(a,b))], quad s[r(N(a),r(a,b))], \
  &s[r(a,r(N(b),N(r(a,b))))], \
  &s[r(h(a,i),r(l(a,i),a))], \
  &s[r(a,b)] => (s[a] => s[b]). $
#hyp[最小性 $L := forall s (C(s) => forall x (D(x) => s[x]))$。]
#boxnote("汇总",jade)[可靠性的全部前件为 $H_0 := Sigma ∧ L$。这里还没有要求 $C(d)$。]

为什么要区分两个方向？若 $d$ 代表空类，$L$ 自动成立，却连第一条公理的代码都不属于它。若 $d$ 代表全域，则 $C(d)$ 自动成立，却连假式也属于它。单独任何一条都不足以刻画可证性。

#sec("03", "完全性额外需要什么")
#defn 引入常量 $g,u,k$，写 $G(x):=g[x]$。预期 $G(x)$ 表示公式不含命题字母。用 $v^+(i)$、$v^-(i)$ 简写两个二元函数项，意指把第 $i$ 位分别置真、置假后的赋值。

#hyp[封闭性与赋值更新。要求 $C(d)$，并记下列两式的全称闭合之合取为 $W$。
$ E(v^+(i),a) &=> E(v,h(a,i)), \
  E(v^-(i),a) &=> E(v,l(a,i)). $]
这里从更新赋值下的原式转向原赋值下的分支。第 3 页的替换条件沿相反方向使用，并要求当前字母已有相应取值。

#hyp[两个类码的成员条件。记下列两式的合取为 $R$。
$ forall x (u[x] &<=> (D(x) ∨ D(N(x)))), \
  forall x (k[x] &<=> (V(x) => D(x))). $]
要求论域中有这样的代表，强于引入两个文字缩写。特别地，第二式没有断定 $forall x thin k[x]$。后者正是下面要归纳证明的命题。

== 两个归纳预设
#defn 为使公式易读，记
$ B(s) &:= forall x (G(x) => s[x]), \
  J(s) &:= forall a forall b (s[a] => (s[b] => s[r(a,b)])), \
  K(s) &:= forall a forall i (s[h(a,i)] => (s[l(a,i)] => s[a])). $
#hyp[无字母公式的结构归纳与消去字母的归纳分别为
$ I_0 &:= forall s ((s[f] ∧ J(s)) => B(s)), \
  I_1 &:= forall s ((B(s) ∧ K(s)) => forall x thin s[x]). $]
它们量化的是类码。第一个归纳取 $s=u$，第二个取 $s=k$。这里没有对任意性质作二阶量化。

#boxnote("汇总",jade)[忽略合取的结合次序，全部前件为
$ H := H_0 ∧ C(d) ∧ W ∧ R ∧ I_0 ∧ I_1. $]

#sec("04", "可靠性证明")
#thm[在 $H_0$ 下，$forall x (D(x) => V(x))$。]

任取 $v$。要在最小性 $L$ 中代入 $T(v)$，须先证明 $C(T(v))$。由 $Sigma$ 的最后一条，只需逐项验证真值。以下暂记 $e(a):=E(v,a)$。蕴涵真值条件可向两个方向使用，故
$ e(r(a,b)) <=> (e(a) => e(b)), quad e(N(a)) <=> (e(a) => e(f)). $

== 五类公理的验证
#tag("1",jade)由 $e(f) => e(f)$ 得 $e(N(f))$。这里甚至不需要假式的真值条件。

#tag("2",jade)假定 $e(b)$。再假定 $e(a)$ 仍有 $e(b)$。依次解除假定，得 $e(b) => (e(a) => e(b))$，故 $e(r(b,r(a,b)))$。

#tag("3",jade)假定 $e(N(a))$ 与 $e(a)$。两式给出 $e(f)$，与 $¬ e(f)$ 矛盾。由矛盾得 $e(b)$，故 $e(r(N(a),r(a,b)))$。

#tag("4",jade)假定 $e(a)$、$e(N(b))$ 与 $e(r(a,b))$。第一、三项给出 $e(b)$，再由第二项得 $e(f)$。依次解除三项假定，得
$ e(r(a,r(N(b),N(r(a,b))))). $

#tag("5",jade)假定 $e(h(a,i))$ 与 $e(l(a,i))$。对 $e(P(i))$ 使用排中律。若成立，真替换条件给出 $e(a)$。若不成立，假替换条件同样给出 $e(a)$。因而
$ e(r(h(a,i),r(l(a,i),a))). $

== 分离规则与最小性
若 $e(r(a,b))$ 且 $e(a)$，由蕴涵真值条件得 $e(b)$。将上述各步的任意参数全称化，得 $C(T(v))$。于是
$ L, C(T(v)) quad tack.r quad forall x (D(x) => T(v)[x]). $

任取 $x$ 并假定 $D(x)$，得到 $T(v)[x]$，再得 $E(v,x)$。因为 $v$ 不自由出现于 $H_0$ 或 $D(x)$，可以推广为 $forall v thin E(v,x)$。解除假定并推广 $x$，即得所证。#h(1fr)$□$

#sec("05", "完全性证明")
#thm[在 $H$ 下，$forall x (V(x) => D(x))$。]

== 第一步　无字母公式可证或可反驳
要用 $I_0$ 证明 $B(u)$。由 $C(d)$ 的第一项得到 $D(N(f))$，故 $u[f]$。假定 $u[a]$ 与 $u[b]$，按 $R$ 展开并分类。表中每次分离都使用 $C(d)$ 的末项。

#tab(columns: (1.2fr,1.5fr,1.2fr),
 [已知],[公理及分离次数],[所得],
 [$D(N(a))$],[第 3 项，一次],[$D(r(a,b))$],
 [$D(a), D(b)$],[第 2 项，一次],[$D(r(a,b))$],
 [$D(a), D(N(b))$],[第 4 项，两次],[$D(N(r(a,b)))$])
#v(3pt)
三种情形都给出 $u[r(a,b)]$，故 $J(u)$ 成立。由 $I_0$ 得 $B(u)$。这里没有假设对任意公式都能证明它或它的否定。

== 第二步　无字母恒真式可证
假定 $G(x)$ 且 $V(x)$。由 $B(u)$ 得 $D(x) ∨ D(N(x))$。若后一项成立，则由可靠性，任取 $v$ 都有 $E(v,N(x))$。同时 $V(x)$ 给出 $E(v,x)$，推出 $E(v,f)$，矛盾。故 $D(x)$。解除 $V(x)$ 后用 $R$ 得 $k[x]$，于是 $B(k)$。

== 第三步　合并两个分支
任取 $a,i$，假定 $k[h(a,i)]$ 和 $k[l(a,i)]$。再假定 $V(a)$。对任意 $v$，分别在 $v^+(i)$ 与 $v^-(i)$ 实例化，利用 $W$ 并推广 $v$ 得
$ V(h(a,i)) ∧ V(l(a,i)). $
由两项分支假定及 $R$ 得 $D(h(a,i))$ 与 $D(l(a,i))$。对 $C(d)$ 的第 5 项先后分离两次，依次得到 $D(r(l(a,i),a))$、$D(a)$。解除 $V(a)$ 得 $k[a]$，故 $K(k)$。

由 $I_1$、$B(k)$、$K(k)$ 得 $forall x thin k[x]$。按 $R$ 展开即得完全性。又 $H$ 蕴涵 $H_0$，合并两个方向便得 $H => forall x (D(x) <=> V(x))$。#h(1fr)$□$

#sec("06", "前件的共同解释与证明边界")
== 一种具体解释
取全体有限命题公式为单一论域。它们可按有限字符串枚举。选取两套编号，分别使域元素与非负整数、非负整数的有限子集一一对应。前者解释字母编号及零与后继，后者解释赋值的真值支持集。每个公式只读有限多个字母，任意赋值限制到这些字母后都可由有限支持赋值代表。

令 $f,P,r$ 按公式构造解释，$h,l$ 作实际替换，$v^+(i), v^-(i)$ 分别向支持集加入、移除编号 $i$。令 $E$ 按真值表递归计算。对公式树归纳可见，真替换后的求值等于原式在置真赋值下的求值。字母情形只需比较编号，蕴涵情形分别应用两个子树的结论。假替换同理。由此得到 $W$ 及 $Sigma$ 中的替换条件。

为 $d,g,u,k$ 和每个 $T(v)$ 分配互异的域元素作类码。按有限可证式、无字母式、两条成员条件和各赋值下的真式解释其成员关系，其他类码可代表空类。公理有单行证明，拼接两列证明再作分离给出封闭性。对证明行号归纳，任一封闭类包含每一行，故有最小性。

$I_0$ 来自无字母公式树的结构归纳。对 $I_1$，按不同字母数归纳。数目非零时选择实际出现的字母，两个替换分支均少一个字母。即使公式变长，这个数仍严格下降。以上是对前件的外部说明。

== 例　同一个公式的两个结论
令 $A=p_0 arrow.r p_0$，$t=q(A)$。先由公理 1 得 $top$，再由公理 2 及分离得 $top arrow.r top$。公理 5 在此给出
$ (top arrow.r top) arrow.r (top arrow.r A). $
两次分离即得 $tack.r A$。另一方面，在一阶定理中代入 $t$ 得
$ H => (D(t) <=> forall v thin E(v,t)). $

#boxnote("边界",rust)[全称实例化保留了前件。一般定理没有断言每个满足前件的解释都是有限公式树，也没有证明任意具体编码过程都保持推导。若要从给定证明统一得到其结论的可证性断言，还需验证逐行编码与封闭条件的对应。]
