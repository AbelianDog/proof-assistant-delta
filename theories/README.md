## 经典到直觉主义的翻译

[Glivenko 双重否定翻译](glivenko/README.md)复用 IPC，演示公式翻译与推导模拟的区别。

## 0.6 直觉主义命题逻辑

从项目根目录运行 `./delta theories/ipc06.dml examples/ipc06.dml`。以下保留旧理论的使用说明。

> 本文保留 0.5 的用法。使用 0.6 解释器时，在第一个文件名前加 --legacy，并将该选项放在所有其他选项之前。新语法见 DML.md。

# Delta 0.5 的系统实验

从项目根目录运行。每行启动一个独立的名字环境。运行时只需要 delta。

```sh
./delta theories/algebra.dml theories/fol.dml theories/group.dml tests/group.dml
./delta theories/sets.dml theories/fol.dml theories/zf.dml tests/zf.dml
./delta theories/k.dml tests/k.dml
./delta theories/ipc.dml tests/ipc.dml
./delta theories/post.dml tests/post.dml
```

## 先读群的例子

打开 group.dml。Group 只增加五条零前提规则。Algebra 从 FOL 继承同一套判断和规则。tests/group.dml 先对右逆公理做全称概括，再将变量实例化成复合项，最后用 MP 得到结论。把 Group 换成 Algebra，右逆公理就不能调用了。

泛代数采用固定有限运算签名下的非空单载体等式理论。Algebra 默认不附加恒等式。等号的自反与替换来自含等号一阶逻辑，运算的相容性可以在其中推导。修改运算签名时同步修改 absent 和 substT 的分支。旧版 Python 签名生成器放在 tests/legacy，仅供旧语法回归和旧项目使用。

## 共用的一阶逻辑

先加载 sets.dml 或 algebra.dml，再加载 fol.dml。两份签名分别提供原子式与项的替换、自由出现检查。fol.dml 定义共享的经典 Hilbert 演算。Forall、Exists、Not、And、Or、Imp、Iff 都是独立原始符号。And、Or、Iff、Exists 各有一对蕴含公理连接到原有演算。没有内核自动展开。

Name 接受指定名字及其十进制后缀。Term 包含 Name。algebra.dml 还包含常元 e 和运算。Forall 与 Exists 的第一个参数只能属于 Name。Inst 和 Leibniz 接受显式结果，用 instance 同时检查可替换性和结果。单独的 subst 是原始递归替换。若有捕获风险，规则拒绝实例，暂不自动改名。Dist 要求变量在前件中不自由出现。Gen 只作用于无开放假设的定理。

## ZF、ZFC、ZFCI

直接读 zf.dml。PairOf、Edge、Regular 等是无环的句法缩写，使用时自动避免捕获。基础记号见 sets.dml。测试逐字节比较新旧文件在同一签名下导出的 system_code(ZFCI)，并单独检查九个固定公理的闭合性。

- ZF 含外延、空集、配对、并集、幂集、无穷、基础，以及分离和替换两个模式。
- Separation 的参数依次为元素名、原集合名、结果集名和任意公式。结果集恰好收集原集合中满足公式的元素。
- Replacement 的参数依次为输入名、输出名、原集合名、结果集名、备用名、关系公式和更换输出变量后的副本。若原集合的每个元素恰有一个输出，就存在恰好收集这些输出的集合。副本由 instance 核验。两模式都允许任意额外自由参数，可继续用 Gen 概括。原集合和结果集用新名字，外部参数可在概括后实例化。
- ZFC 增加选择公理。对一族非空集合，存在一个关系，在每个集合的成员中恰好选中一个。关系在这些候选对以外的值不受限制，用分离便可限制成选择函数。
- ZFCI 增加存在一个强不可达基数。采用传递且成员均传递的序数刻画，依赖基础公理。要求该序数是非零极限序数且含有非零极限序数。对任一更小序数，从它到该序数的每个函数值域有严格上界，排除奇异性和非初始序数。再要求按该基数索引的任一更小序数的子集族都有重复行，排除向较小序数幂集的单射。关系用 Kuratowski 序对编码。所有这些条件都展开到纯隶属语言。

tests/zf.dml 独立写出两个模式实例的预期结论。新版固定公理有独立的自由变量扫描。旧版生成器同步测试保留在回归套件中。测试覆盖规则调用、文本同步和部分结构性质，不能保证每条公理都与预想等价。拒绝指定规则名也不构成独立性证明。

## 另外三个系统

- K 使用经典命题公理、MP、分配公理和必然化。例子从一个蕴含定理推出加框后的蕴含。
- IPC 以蕴含、合取、析取和底为原始构造，否定可写成到 Bot 的蕴含。例子推导同一律，再用析取引入。
- Post 采用有限 Post 典范系统。Grammar 是产生式列表，Has 的首参数固定当前文法。Lit 表示字母，Hole 匹配任意有限字，包括空字。Env 按首个绑定取值，缺省为空字。Ready 串起任意多个前提，Apply 检查产生式属于文法并按同一环境实例化。例子包含从空字连续包裹得到 aabb，以及由 a、b 两前提拼出 ab。
