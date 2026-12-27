# 从后继到右子操作

这是早期的闭句标签实验。要查看带等号与量词的 Q₀ 及其语义翻译，请读[一阶 Q₀](../q0/README.md)。

假设每个节点都有左右两个孩子。不同节点的右孩子互不相同，根也从来不是右孩子。
这样的结构能只有有限多个节点吗？

只看右孩子，就得到了一个单射，且它的像中缺少根。这个论证对后继与零同样适用。
本例在 ZFC 中先做一次后继的证明，再把结论用到有两个操作的结构上。

## 运行

在仓库根目录执行。Windows 可用 `./delta.exe`。

```sh
./delta --brief --fuel=3000000000 theories/samples/reduct/main.delta
```

重点看下面四条输出，省略其他已核验的引理。

```text
PASS Tree.Image from Q0.Laws via Embed.replay
PASS ZFC.Preserved from Tree.Image via Sound.lift
PASS ZFC.NoFiniteQ
PASS ZFC.NoFiniteTree
```

## 1　先读两个理论

[signatures.delta](signatures.delta) 只为本题的闭句和合取写文法。每个原子句代表一条完整的律。
例如 CancelNext 表示“任意两个元素，后继相等就相等”。具体含义由下一节的 ZFC 公式给出。

| Q₀ 的公理 | 在 Tree 中的译像 | 如何证明 |
|---|---|---|
| CancelNext | CancelRight | 取 RightBranch 的第一项 |
| OmitZero | RightMissesRoot | 取 RightBranch 的第二项 |

Tree 对左右操作分别要求单射和避开根。允许两个操作取值相同，也允许存在从根走不到的节点。
因此结论涵盖满足这些条件的所有结构。这里没有形式化完整的树理论或通用一阶语法。

`Embed.law` 逐句翻译，`Embed.replay` 按原来的推导顺序重建 Tree 证明。
如果把 OmitZero 的证明错配给 CancelRight，目标系统会拒绝这一步。

## 2　模型在 ZFC 中是什么意思

[models.delta](models.delta) 用集合 m 表示论域，z 表示零或根，f 表示后继或右子操作，g 表示左子操作。
这些字母在最终定理里都受全称量词约束。

- `Endo(m,f)` 要求每个 m 中的输入恰有一个 m 中的输出。只读取关系 f 落在 m × m 内的有序对。
- `OneToOne(m,f)` 要求有相同输出的两个输入相等。
- `Hit(m,f,z)` 表示 m 中存在一个输入，其输出是 z。

`$qModel` 要求 z 属于 m，f 给出自映射，且两条 Q₀ 公理都成立。
`$treeModel` 额外要求 g 也给出自映射，并要求 Tree 的左右两组公理都成立。

`Interpret` 直接解释 Q₀，`Evaluate` 解释 Tree。
对于本次公理合取，先翻译再解释所得的公式和直接解释所得的公式展开后完全相同。
因此 `Commutes` 只需使用 ZFC 已证的 P → P。若在解释右子操作时误用了 g，就无法这样证明。

## 3　证明从哪来

[sound.delta](sound.delta) 把 Tree 的一句话 P 译成“如果 Tree 的公理成立，则 P 成立”。
两条公理各用一次合取消去，取分量和合并则用相应的 ZFC 推导。
`Sound.lift` 读取上一步得到的 `Tree.Image`，逐步构造 `ZFC.Preserved`。
由此得到 `ImageHolds`，即 Tree 的公理成立时，Q₀ 公理的译像也成立。

[main.delta](main.delta) 分三段。

1. `InfiniteQ` 假设论域戴德金有限。于是单射 f 必满射，必能取到 z，与 OmitZero 冲突。
   `NoFiniteQ` 对 m、z、f 全称化。
2. `Reduct` 保留 m、z、f，忘掉 g。由 `ImageHolds` 和 `Commutes` 得到 Q₀ 两条公理。
   同一个 m 出现在两个模型中，所以有限性的公式原样保留。
3. `NoFiniteTree` 把 `Reduct` 和全称化之前的 `InfiniteQ` 接起来，再对四个变量全称化。

## 4　审查边界

本例采用戴德金有限的定义，即每个从论域到自身的单射都满射。
`Pigeonhole` 是该定义的一次全称实例化。这里没有另证它和“与某个自然数等势”等价。

对象公理清单、模型解释、规则对应和取出子结构的证明由作者提供。
两个 proofmap 自动重放这份具体推导。Delta 没有从任意 translation 自动推断模型转换，
也没有在 ZFC 内对所有 translation 量化。改变公理时须一并核对公理清单是否仍然完整。
