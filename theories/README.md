# Delta 的形式系统

从仓库根目录运行，每行是一份独立实验。Windows 下将 ./delta 换成 ./delta.exe。去掉 --brief 可以看到展开后的公式。

```sh
./delta --brief theories/ipc.delta examples/proofs/ipc-identity.delta
./delta --brief theories/k.delta examples/proofs/k-distribution.delta
./delta --brief theories/post.delta examples/proofs/post-grammars.delta
./delta --brief theories/hoare.delta examples/proofs/hoare-programs.delta
./delta --brief theories/algebra.delta theories/fol.delta theories/checks/algebra-conditions.delta theories/group.delta examples/proofs/group-inverse.delta
./delta --brief theories/sets.delta theories/fol.delta theories/checks/sets-conditions.delta theories/zf.delta examples/proofs/zf-axioms.delta
```

先读 examples/proofs 里的具体证明，再到 theories 查规则。checks 提供 FOL 在各个语言中的侧条件实现。

## 从一条推理开始

- [IPC](ipc.delta) 的 [例子](../examples/proofs/ipc-identity.delta) 先证明 A → A，再推出 (A → A) ∨ ⊥。命题字母现在用 P(0)、P(1) 编号。
- [模态 K](k.delta) 的 [例子](../examples/proofs/k-distribution.delta) 从 P → (Q → P) 开始。必然化先给整个定理加框，分配公理才让我们推出 □P → □(Q → P)。
- [Post](post.delta) 的 [例子](../examples/proofs/post-grammars.delta) 把空字包成 ab，再包成 aabb。Has(g,w) 表示文法 g 生成字 w。Ready 把若干输入模式与同一份替换环境配在一起。Apply 同时检查产生式属于该文法、输出确实来自这份替换。第二个例子从两条前提拼出 ab。Hole 取环境中第一个匹配的绑定，缺省为空字。

## Hoare 逻辑

[定义](hoare.delta)与[三个完整证明](../examples/proofs/hoare-programs.delta)使用自然数变量。Zero 是零，S 是后继，Pred 是在零处截断的前驱。Triple(P,C,Q) 读作“从满足 P 的状态运行 C，若程序结束，结果满足 Q”。这是部分正确性。P ⇒ Q 是断言间的蕴涵，两种句法对象都属于 Claim。

| 证明 | 先读哪几行 | 得到什么 |
|---|---|---|
| CopyNext | 第 2 行把 y = x 中的 y 换成 x，再看第 1 行 | 先增加 x，再复制给 y，最后 y = x |
| Reset | 第 4、7 行分别使用条件及其否定 | 若 x 已为零就跳过，否则清零，最后 x = 0 |
| Countdown | 第 4 行核验循环体，第 5 行应用 Loop | 若循环结束，则 x 和 y 都为零 |

赋值规则从后往前读。要得到 Triple(P,x ← t,Q)，必须把 Q 中每个 x 同时换成 t 得到 P。插入的 t 内部不会再替换。若手里的前提比 P 强，要用 Consequence 并提供相应蕴涵的证明。

循环的条件是 x ≠ 0，不变式是 y = 0。循环体只改 x，因此保留 y = 0。退出时还知道条件不成立，合起来就是 y = 0 ∧ ¬¬(x = 0)。末几行用断言规则消去双重否定。把赋值改成 y ← Pred(x)，第 2 行的代入检查就会失败。

断言规则仅覆盖例子用到的合取、等号自反、双重否定消去和蕴涵传递等推理。这里没有证明运算的算术性质、程序终止或这套演算相对于操作语义的可靠性。

## 两个一阶签名

两条命令的前四个文件按相同顺序组织。

1. 选语言。[代数](algebra.delta) 有常元 e、逆和乘法。[集合](sets.delta) 的项只有变量，原子式还允许隶属。变量写作单个小写字母，可带数字尾缀。在使用处用 symbol 登记名字。两者都叫 FirstOrder，分进程使用。
2. [FOL](fol.delta) 给出共同的 Hilbert 公理和规则。合取、析取、等价、存在量词都是原始符号，各用两个方向的公理连接其他联结词。
3. [代数检查](checks/algebra-conditions.delta)或[集合检查](checks/sets-conditions.delta)实现 fresh 和 instance。前者判断变量不自由出现，后者检查无捕获代入和给出的结果。内层同名量词会遮蔽外层变量。
4. 加载专门理论。[群](group.delta)在 Algebra 上增加五条公理。[群论例子](../examples/proofs/group-inverse.delta)先概括右逆公式，再把变量换成复合项。第二个证明只用等号替换，故在 Algebra 中就能完成。

## ZF、ZFC、ZFCI

[定义](zf.delta)中的 PairOf、Edge、Regular 等都是无环缩写。[例子](../examples/proofs/zf-axioms.delta)有外延公理实例、带自由参数的分离、恒等关系的替换，以及两个扩张各自的公理。

- ZF 含外延、空集、配对、并集、幂集、无穷、基础，以及分离和替换两个模式。
- Separation 的参数依次为元素名、原集合名、结果集名和任意公式。结果集恰好收集原集合中满足公式的元素。
- Replacement 的参数依次为输入名、输出名、原集合名、结果集名、备用名、关系公式和更换输出变量后的副本。若原集合的每个元素恰有一个输出，就存在恰好收集这些输出的集合。副本由 instance 核验。两模式都允许任意额外自由参数，可继续用 Gen 概括。原集合和结果集用新名字，外部参数可在概括后实例化。
- ZFC 增加选择公理。对一族非空集合，存在一个关系，在每个集合的成员中恰好选中一个。关系在这些候选对以外的值不受限制，用分离便可限制成选择函数。
- ZFCI 增加存在一个强不可达基数。采用传递且成员均传递的序数刻画，依赖基础公理。要求该序数是非零极限序数且含有非零极限序数。对任一更小序数，从它到该序数的每个函数值域有严格上界，排除奇异性和非初始序数。再要求按该基数索引的任一更小序数的子集族都有重复行，排除向较小序数幂集的单射。关系用 Kuratowski 序对编码。所有这些条件都展开到纯隶属语言。

## 系统间的翻译

- [四个短实验](samples/README.md) 从一元推导的算术编码与集合封闭性，到 λ 抽象消去和命题对偶。每个实验列出运行命令、依赖和证明范围。

- [Glivenko 双重否定](glivenko/README.md) 将经典定理译入 IPC，并模拟 MP。
- [纯一阶逻辑实验](classical/README.md) 将元理论假设明确写在条件公式里。
- [PA 实验](classical/pa/README.md) 研究算术编码和归纳，目前还没有完成一般可靠性与完全性证明。

回归核对五套系统的导出内容，并用正反例测试侧条件。具体实例无法代替一般的等价性证明。
