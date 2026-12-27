# 在 ZFC 中证明 Q₀ 的模型都是戴德金无限的

给一个非空集合，选一个元素当作零，再给出一个后继函数。如果不同元素的后继不同，而且零从来不是后继，那么这个集合能是有限集吗？

本例在 ZFC 中证明答案为否。先读 [theory.delta](theory.delta) 末尾的两条公理，再读 [semantics.delta](semantics.delta) 和 [main.delta](main.delta)。从仓库根目录运行以下命令，Windows 可用 `./delta.exe`。

```sh
./delta --brief --fuel=3000000000 theories/samples/q0/main.delta
./delta --brief --fuel=5000000 theories/samples/q0/checks.delta
```

第一条命令最后应显示 `PASS ZFC.NoFiniteQ`。第二条单独检查代入和嵌套项的译文。

## 1　Q₀ 是什么

这里的 Q₀ 只取零与后继的两条公理。语言里没有加法、乘法，也没有归纳公理。
`SuccFOL` 是这份签名上的带等号经典一阶逻辑。量词实例化和等号替换检查代入是否会捕获变量。
它沿用仓库中一阶逻辑的规则写法和算术代入检查方法，另设作用域以便和 ZFC 的语言同时使用。

```delta
expr $cancel : Succ.Fm = ∀x y, Next(x) = Next(y) → x = y;
expr $omit : Succ.Fm = ∀x, ¬(Next(x) = Zero);

system Q0 extends SuccFOL {
    axiom Injective: $cancel;
    axiom Nonzero: $omit;
}
```

两个 expr 保存完整的公式。公理声明和下面的翻译读取同一份公式，因此只改一处就能检验改动会怎样影响证明。

## 2　把公式解释到 ZFC 中

m 是论域，z 解释零，f 是用集合表示的后继关系。`Edge(f,x,y)` 表示有序对 (x,y) 属于 f。
`Endo(m,f)` 要求对 m 中每个输入，在 m 中恰有一个输出。论域以外的有序对不参与解释。

`Satisfaction.holds` 按公式的构造递归生成 ZFC 公式。它不检查公理的名字。

| 源表达式 | 如何得到译文 |
|---|---|
| Zero | 用 z 表示 |
| x、y、v | 用 ZFC 中对应的自由变量表示赋值 |
| ∀x, P | 写成 ∀x, x ∈ m → P 的译文，内层同名量词遮蔽外层绑定 |
| ¬P 和 P → Q | 先译子式，再使用 ZFC 的否定和蕴含 |
| Next(x) = Zero | 询问 Edge(f,x,z) |
| Next(x) = Next(y) | 询问是否有 u ∈ m 同时为两项的值 |
| Next(Next(x)) = y | 询问是否有 i ∈ m 满足 Edge(f,x,i) 和 Edge(f,i,y) |

更深的后继项交替使用 i、j 保存中间值。它们和公共值 u、编码有序对用的 w1 至 w4 都与源变量分开。
[checks.delta](checks.delta) 用一个含三层后继的开公式检查自由变量和遮蔽。对开公式，使用者须在 m 中给自由变量赋值。两条公理都是闭句。

```delta
expr $model : Fm = (z ∈ m ∧ Endo(m,f)) ∧
    (Q0[[$cancel]](m,f,z) ∧ Q0[[$omit]](m,f,z));
```

`map holds($p:Succ.Fm)(m,f,z)->Fm` 将译文里的三个自由名字按论域、后继关系、零的顺序开放给调用者。换一组解释，可以直接写 `Q0[[∀x, ¬(Next(x) = Zero)]](a,b,r)`，结果是 `∀x, x ∈ a → ¬Edge(b,x,r)`。若将论域也命名为 x，展开时会给量词改名。自由的源变量仍由赋值解释。

## 3　为什么不能有限

本例采用戴德金有限的定义。对 m 上的每个单射自映射 f，m 中的每个元素都必须有原像。

1. `Injective` 检查第一条译文是否与独立写出的单射定义一致。两式展开相同，所以可用 P → P。
2. `MissesZero` 从第二条译文推出零没有原像。若 x 是原像，实例化量词就会同时得到 Edge(f,x,z) 和它的否定。
3. `Pigeonhole` 将戴德金有限的定义应用于 f。
4. `InfiniteQ` 从模型条件取出单射性和 z ∈ m。若 m 戴德金有限，则 z 有原像，与第 2 步冲突。
5. `NoFiniteQ` 对 m、z、f 全称化。定理适用于任意满足条件的结构。

## 4　核验范围

- ZFC 核验生成的公式及其推导。公理清单和符号解释由作者指定。翻译程序对任意公式的正确性尚未在 ZFC 内证明。
- 目前变量对应表列出 x、y、v。新增变量需登记源名字并在 variable 中指定一个未占用的目标名字。未匹配的名字会使翻译失败。
- 未另证戴德金有限与“等势于某个自然数”等价。本例不依赖旧的闭句标签实验。后续的 [WeakSet 实验](weakset/README.md)单独验证单元素集解释与推导重放。
