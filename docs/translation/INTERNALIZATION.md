# 把翻译程序送进指定理论

在 PA 实验中，下面两行分别回答两个问题。

```delta
expr $first : Prop = Atom(Z);
expr $image : Term = translate Code.formula($first);
internalize $program = Binary(Code.formula);
```

translate 需要一个具体的命题公式 $first。internalize 不需要输入公式。它读取正在使用的 Code.formula，连同字母分支调用的 Code.letter、两个系统及其依赖，生成一个表示这份程序的 PA 闭项。更改输入公式会影响译文。更改没有在这次输入上执行的程序分支，也会影响程序编码。

## 0.23 保存入口

[第十六课](../../textbook/lessons/16.delta)演示同一程序包中选择入口。原包的树和字节保持 V1。只在显式选择时新增 `Code(EntryV1(入口名), 原包)`，它与单独抽取该入口得到的 ProgramV1 结构不同。EntryV1 的第二层原包仍保留默认入口。没有通用 node 模板的表示需自行覆盖新结构。对原包使用 [Study.book](../../theories/classical/pa/study.delta) 与旧 Inspect 得到逐项相同的项，回归中直接比较。

## 运行

从仓库根目录运行。[第十四课](../../textbook/lessons/14.delta)使用普通二进制字，第二条命令在 [PA](../../theories/classical/pa/program.delta) 中使用算术项。加上 --brief 可以避免在终端输出整个算术项。

```sh
./delta textbook/lessons/14.delta
./delta --brief --fuel=20000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/classical/pa/program.delta
```

第二条命令输出如下。

```text
INTERNALIZED Code.formula in PA [$program : Term]
VERIFIED $program = Binary(Code.formula)
PASS PA.ProgramNotZero
```

第一行表示生成的项已通过文法和往返检查。第二行表示对现有项重新解码，与当前程序逐节点相符。第三行来自 PA 的普通证明核验器。该证明只用到最外层的后继。任何同样包装的字都满足这个结论，包括内部字节无意义的字。

## 哪一份程序

用 `print program(Code.formula);` 查看读取的树。可以在 [encoding.delta](../../theories/classical/pa/encoding.delta) 之后、program.delta 之前另加这个命令。只看执行体时可与 `print reify(Code.formula);` 对照。

0.21 的 ProgramV1 以**编译后的单个表达式映射**为入口。它从求值器使用的 Function 表读取参数、结果类别、匹配对象、有序分支和所有可见的递归调用。fold 已编译为 match，compose 已编译为嵌套调用。空白、注释、原始记号和已展开的缩写拼法不参与编码。分支顺序、形参名、限定名和实际登记的符号参与编码。它不对程序作等价化简。

- 根为 Code，两个孩子为 ProgramV1 和 Dependencies。ProgramV1 的第一个孩子是入口限定名，随后每个被用到的翻译组各有一项 Translation(组名, Endpoints(源, 目标))。
- Dependencies 依次收集端点系统、端点未包含的额外语言、绑定构造子标记、运行时缩写和函数定义。每一组按内部名称排序。系统内使用已有 system_code 的系统树，保留原声明顺序、继承后规则、符号登记和条件声明。函数表也包含这些条件的实现、被引用的私有辅助计算和入口本身。递归调用只记录名字，每份定义只收一次。Delta.Syntax 是内建来源名，没有用户系统树。
- 这个范围有意比单次运行的大。给端点语言新登记一个变量，即使程序没有用到，也会改变快照。给翻译组增加一份未引用的映射不会改变它。需要较小快照时先单独加载必要的定义。
- 暂支持普通表达式计算、结构匹配、构造、缩写、eq、十进制拆位、私有计算、递归和由这些操作编译出的映射。证明映射、Proof 参数、动态系统或程序查询、带 import 元数据的规则、未实现条件、未知调用会被拒绝。捕获定义不执行这些函数，不能据此判断它们是否终止或在所有输入上都有类型正确的输出。
- reify 与 system_code 保留旧格式。前者没有自动升级为完整环境。新命令只从当前已登记的入口取材，不能把自行构造的 Code 当作已核对的程序。ProgramV1 没有加载或执行外来字节的接口。

## V1 的二进制表示和逆向检查

实现见 [internalization.inc](../../src/internalization.inc)。以下约定使另一份实现可以从目标值恢复树。

1. 前序遍历有序树。字典初始为空，编号从 1 开始。新标签写整数 0、标签字节数、原始字节，随即按首次出现顺序登记。旧标签写字典编号。两种情况下接着都写直接孩子个数，再按顺序写各个孩子。
2. 上述非负整数均用最短的无符号 LEB128 编码。低七位组在先，后面还有组时置本字节的最高位。每个字节按最高位在先展开成八位。整串最前面加一个 1，保留开头的零。
3. 单个位按 zero 或 one 表示。长度 n 大于 1 的块分成左、右两块，右块长为 max(1, floor(n/8))，左块取剩余部分。用 join 的前两个参数分别接收左右译文。较短的右块可以减少普通算术树中反复写出移位权重的成本。
4. 如果声明了第三个参数，传入右块的权重。长度 1 的权重取 unit，长度 k 大于 1 时用 combine 连接长度 floor(k/2) 与剩余长度的权重。可选的 wrap 在最外层应用一次。
5. 所有模板都只使用目标文法的无绑定构造子、数字及形参。每个参数恰好出现一次。zero 和 one 是互异的固定树，两者均不匹配 join。检查器先核对目标类别，再拆 wrap、识别分支、递归读两个孩子、按实际位数复查分块和权重。最后检查前导位、整字节边界、字典、标签、元数及完整消耗。verify 不靠重新编码再比对两个输出。

### 为什么能恢复原树

对位串长度归纳。叶子有唯一的位值。非叶子的 join 模板中，左右参数各自的位置固定且没有丢弃。故可以分别取回两棵较短的树并按原顺序连接。权重是由右块长度唯一决定的固定树。wrap 有唯一的参数位置。这样就还原了原位串。

去掉首位 1 后按八位切分。整数的终止位和标签的长度给出了唯一的字段边界。在每个节点，已读前缀确定了当前字典，随后的元数确定要读多少个孩子。对节点数归纳，可唯一恢复整棵树。这是关于指定格式的外部有限句法论证。还需要信任编译器、程序提取器和实际的检查实现。

### PA 表示的额外论证

在标准自然数中，unit 取 2，combine 取乘法。对块长归纳，长度 k 对应的权重就是 2 的 k 次方。于是 join 的算术值为左块的值乘以右块权重再加右块的值，恰好是二进制拼接。外层 S 使最终值加一，解码时先减一。前导 1 使标准二进制展开可以还原全部位数。

这个论证用到了 Binary 的具体解释。若在另一种表示里把 join 写成普通加法，左右交换可能得到相同的算术值，即使两棵句法树能区分。内核只担保检查过的句法往返，不能替对象理论判定这类等式。

## 结构表示与执行记录（0.22）

之前的二进制表示和 ProgramV1 字节格式保持不变。现在还可以直接把每个程序节点写成目标语言的构造子。目标理论可以利用节点形状匹配推理规则。它也可以继续只用算术项。表示方法由研究者选择。

```sh
./delta textbook/lessons/15.delta
./delta --brief examples/execution.delta
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/classical/pa/trace.delta
```

### 只读程序，还是实际运行

```delta
internalize $table = Native(Flip.once);
internalize $a = Native(Flip.once($on));
verify $a = Native(Flip.once($on));
```

第一行取程序。第二行对给定输入执行一次，生成包含该程序的记录。第三行在当前环境下重做调用，再把已有对象与执行记录核对。程序或参数已改变时，核对可能失败。若调用不终止，复查同样会耗尽预算。verify 不产生定理。可用 `print execution(Flip.once($on));` 查看表示之前的记录。

ExecutionV1 有两个孩子，依次为完整的 Code(ProgramV1(...),Dependencies(...)) 和根 Call。下例是翻转两次时的根调用，省略前面的程序树。

```text
Call(Flip.twice, Args(On), On, 1,
     Calls(Call(Flip.once, Args(On), On, 1, Calls, Off),
           Call(Flip.once, Args(Off), Off, 2, Calls, On)),
     On)
```

每个 Call 按顺序记录函数限定名、实参值列表、匹配对象的值、从 1 起算的分支位置、子调用列表、结果。无 match 的函数按编译后的单个通配分支记录。分支位置针对当前编译定义，不能当成行号。

- 只记录通过类型检查的 Function 调用。子调用按求值顺序排列，先计算匹配对象，再计算命中的分支。参数先于被调函数的主体求值。上例中内外两次 once 都是在 twice 的分支里求值，故它们是同级的两个调用。
- 构造子、缩写展开、eq 和十进制拆位等原语不产生 Call。它们的使用保留在程序定义里。这里没有记录每一个微小步骤，也没有根据失败或超时生成反证。
- 入口的实参写已有的对象表达式元变量或规范十进制数字。嵌套的外部调用先单独求出输入。若映射没有参数，引用写 F.m，运行写 F.m()。
- 两种表示都能保存程序和执行记录。执行记录包含程序，引用环境也会影响结果。深度和预算限制继续生效。

### 怎样绕开二进制

[第十五课](../../textbook/lessons/15.delta)使用三种可搭配的写法，按以下顺序选用。

1. `case "On" = Light;` 把标签和元数匹配的节点直接换成目标构造子，保留其全部孩子及次序。元数由目标构造子的签名给出。可以为同一标签的不同元数分别取名。只写 case 时不需要 nat、树理论或列表，覆盖不全会报告缺少的标签和元数。
2. `case "Dependencies"(*) = Definitions;` 把任意个孩子组成列表，交给一元目标构造子。需先用 empty、more 定义列表。固定元数的 case 优先。
3. 还想保留没有显式命名的节点时，声明 `node($label,$xs) = Raw($label,$xs);`。第一个参数为 nat，第二个为按原顺序保存的孩子列表。标签的字节逐个写成三位十进制数，在最前面加 1。譬如字母 A 的字节是 65，标签写成 1065。nat 在这里仅用作句法叶子。此方案对较长的孩子列表可能触发项高限制。

empty 和 more 必须能区分。每个 case 独占其结果构造子，且不能占用 node 的根构造子。直接映射时，目标构造子的参数类别可以比整体类别更窄，生成后要对每个实际子项检查。目标项表示使用的构造子不能绑定名字。可选的一元 wrap 仍只用一次。

恢复时从目标根构造子可确定是直接映射、变长列表还是通用节点。第一种恢复标签和有序孩子，第二种按列表读出孩子，第三种再按三位一组读回标签。对孩子递归即得原树。实际核对还会拒绝把本应走专用 case 的节点改写为后备形式。这个可逆性只谈固定表示下的句法，目标理论可能把不同项判为相等。

### 在两个独立的目标理论里核验证据

[Audit](../../examples/execution.delta) 没有使用 nat。ReadFirst 把表中第一行的键和值与实际输入、匹配对象和返回值逐个对齐。ReadSecond 还要求第一行的键不等于输入。规则中的重复参数保证执行记录内的表与结论指定的表相同。给定这份表和输入，结论的输出须与表和记录都一致。

[Reader](../../theories/classical/pa/trace.delta) 读取实际 Code.letter 的递归定义和两次执行。程序的源是 CPL，译入 PA，审阅记录的是第三个系统 Reader。它的 Leaf 规则检查零分支，Step 规则要求给出子调用的证明。两步必须引用同一份程序并共享同一份子记录。侧条件 result 从引用里找出入口定义，按选中分支的右侧逐层消去后继，直至到达零或子调用的返回值。向用户显示的三层后继来自要证明的结论，核验规则没有写死递归分支添加几个后继。

回归测试在新进程中只加载审阅理论、导出的目标表达式和证明，再重验结论。删除源程序、翻译器声明和 representation 不影响这些目标推导。篡改表的行次、递归体、匹配对象或子调用结果会被相应的规则拒绝。把 Code.letter 改为每次加一个后继，原先声称有三个后继的证明失败，改成两个后继后通过。

两个例子只检查各自声明的程序片段，均以给定的程序树为研究对象。它们没有检查所有外围声明的合法性，也没有为任意输入证明终止性。要确认给定的树对应正在运行的源程序，仍要在原环境里做内部化或 verify。

## 不提供输入的全称证明

[全定义性实验](../../theories/classical/pa/TOTALITY.md)只读取 ProgramV1。Folds 对编号和公式归纳，分别证明 Code.letter 和 Code.formula 对任意合式输入有输出。Reader 和 Audit 的目标是核验一份给定的有限记录，Folds 解决的是能否为每个输入构造结果的问题。

## 如何检验和继续

[独立测试](../../tests/internalization.py)在 Python 中以标准自然数计算实际 PA 项，直接从数值解码，再比对 program、reify 和两个 system_code。另有一棵固定的 Flip.twice 参考树。[回归](../../tests/test.py)还把导出的字放进新进程，分别修改入口、私有计算、缩写、侧条件、规则、端点或一个位。任一变化都应使原核对失败。

下一步可把两个专用的核验关系扩展到任意个分支、嵌套模式和多次递归调用。PA 内对字节格式的读取与执行关系仍待定义。
