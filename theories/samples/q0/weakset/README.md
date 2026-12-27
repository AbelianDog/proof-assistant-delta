# 用单元素集解释后继

在 WeakSet 中，零由空集解释，后继由取单元素集解释。要看这两件事怎样写成一阶公式，先读 [theory.delta](theory.delta)，再读 [main.delta](main.delta)。

```sh
./delta --brief --fuel=300000000 theories/samples/q0/weakset/main.delta
./delta --brief --fuel=3000000000 theories/samples/q0/trials/sets.delta
```

第一条命令核验 WeakSet 内部的解释。第二条还会重放两段推导，在 ZFC 中应用 Q₀ 定理。

## 第一步　给项指定值

WeakSet 在带等号的一阶逻辑上增加外延、空集和配对三条公理。它和 ZFC 共用集合论语言。文件导入了原来的模型解释，以便两个目标系统可以同场核验。WeakSet 只继承 FOL 的规则。它和经 ZF 继承 FOL 的 ZFC 共用[一阶逻辑引理](../../../sets-logic.delta)。

WeakSet 的项只有变量。表达“u 是 x 的单元素集”需要一条公式，不能把花括号当作现成的项构造子。

```delta
abbr EmptyAt($s:Name):Fm = ∀w, ¬(w ∈ $s);
abbr UnitAt($s:Name,$a:Name):Fm = ∀w, w ∈ $s ↔ w = $a;
```

[existence.delta](existence.delta) 用配对公理取两次 x，得到只含 x 的集合。外延公理分别保证空集和这个集合唯一。这样，每次用存在量词引入一个中间值，都有确定的数学含义。

例如 `Next(Next(x)) = y` 的译文如下。

```delta
∃i, UnitAt(i,x) ∧ UnitAt(y,i)
```

## 第二步　证明两条译像

在 WeakSet 的证明中，`Q0[[$cancel]]` 和 `Q0[[$omit]]` 由 Singleton.holds 翻译。若等号两边都是复合项，就问是否存在同一个值 u。

```delta
∀x y, (∃u, UnitAt(u,x) ∧ UnitAt(u,y)) → x = y
∀x, ¬(∃u, UnitAt(u,x) ∧ EmptyAt(u))
```

第一行中，x 属于 u，而 u 的每个元素都等于 y。第二行中，x 属于 u 就足以排除 u 为空。两步都只依赖一阶逻辑。实际证明先在 FOL 中得到 CancelAt 和 Apart，再在 WeakSet 中处理存在量词与全称量词。

只证明这两行还不够。若没有任何单元素集，两个存在量词都会落空，蕴含和否定仍然可以成立。这就是第一步必须独立核验的原因。

## 第三步　重用证明

[replay.delta](replay.delta) 中的 Graph.replay 读取 CancelAt 和 Apart 的实际推导，把每个成员关系换成 `Edge(r,x,u)`，逐步调用 ZFC 中相应的逻辑规则。两份结果叫 CancelGraph 和 ApartGraph。这个替换只用于这里的逻辑引理，r 在原证明中没有被量词绑定。它不把 WeakSet 的三条公理当作 ZFC 对任意 r 的断言。

[sets.delta](../trials/sets.delta) 给定论域 m、空集的代表 z、单元素集的图 f 和成员关系图 r。
它要求 z 属于 m、f 在 m 上给出自映射、z 没有 r 成员、f 的每条边确实给出相应的单元素集。图可以取成只含论域内有序对的关系。此时可以直接沿用两条逻辑引理中对所有集合的量化。

[transfer.delta](../trials/transfer.delta) 将这两个局部结论组装成原模型条件。最后一步是同一份 `ZFC.InfiniteQ`，论域 m 完全没变。

**核验边界**　ZFC.SingletonInfinity 的前提显式包含 z 和 f 的见证条件。在 ZFC 内从任意 WeakSet 模型的三条公理满足式构造这些见证，仍待证明。这里也没有为任意 Q₀ 推导实现通用的证明翻译。
