# 一张表总会漏掉一个子集

把集合 o 的元素当行号。第 i 行列出所有满足 (i,j) ∈ r 的 j。
能否安排这张表，使 o 的每个子集都出现在某一行？

不能。[main.delta](main.delta) 的 Rows 在 ZFC 中证明了这一点。
即使有的行包含 o 以外的元素，结论也成立。

## 先看证明

用分离公理模式从 o 中取出集合 d。对每个 i ∈ o，如果第 i 行没有列出 i，就把 i 放进 d。
假如第 i 行恰好列出了 d，那么只问这一行是否列出了 i，就会得到矛盾。

- 第 1、2 步复用 [DiagonalLanguage](../automata/scheme.delta)，得到 d 和每一行在自身位置上的分歧。该文件只依赖 ZFC 逻辑引理。
- 第 3 至 6 步假设某一行与 d 逐项相同，把列号 j 换成 i，推出矛盾。
- 第 7 至 9 步保留同一个 d，得到存在性结论。

## 改变行的含义

Reindexed 允许一个新行号 i 通过关系 t 指向多个旧行号 k。新行是这些旧行的并。
如果没有对应的旧行，新行就是空集。

证明只需要给出两个公式。第一式表示新行包含 j，第二式把 j 换成 i。

```delta
expr $lookup : Fm = ∃k, Edge(t,i,k) ∧ Edge(r,k,j);
expr $selfLookup : Fm = ∃k, Edge(t,i,k) ∧ Edge(r,k,i);
```

第 3 步的 Inst 检查这次代入。若把最后一个 i 写成 k，就查成了旧行自己的对角项。
这时原证明无法通过。

两次实例化共用 Cantor 证明模式，各自构造 d。这里研究同一理论内的证明复用，
没有建立两个形式系统间的 translation，也没有声称原来的 d 在重新编号后仍然有效。

## 在仓库根目录核验

```sh
./delta --brief --fuel=2000000000 theories/samples/cantor/main.delta
```

```text
PASS ZFC.Rows
PASS ZFC.Reindexed
```
