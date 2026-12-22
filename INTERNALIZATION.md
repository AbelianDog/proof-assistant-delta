# 把翻译程序送进指定理论

在 PA 实验中，下面两行分别回答两个问题。

```delta
expr $first : Prop = Atom(Z);
expr $image : Term = translate Code.formula($first);
internalize $program = Binary(Code.formula);
```

translate 需要一个具体的命题公式 $first。internalize 不需要输入公式。它读取正在使用的 Code.formula，连同字母分支调用的 Code.letter、两个系统及其依赖，生成一个表示这份程序的 PA 闭项。更改输入公式会影响译文。更改没有在这次输入上执行的程序分支，也会影响程序编码。

## 运行

从仓库根目录运行。[第十四课](textbook/lessons/14.delta)使用普通二进制字，第二条命令在 [PA](theories/classical/pa/program.delta) 中使用算术项。加上 --brief 可以避免在终端输出整个算术项。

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

用 `print program(Code.formula);` 查看读取的树。可以在 [encoding.delta](theories/classical/pa/encoding.delta) 之后、program.delta 之前另加这个命令。只看执行体时可与 `print reify(Code.formula);` 对照。

0.21 的 ProgramV1 以**编译后的单个表达式映射**为入口。它从求值器使用的 Function 表读取参数、结果类别、匹配对象、有序分支和所有可见的递归调用。fold 已编译为 match，compose 已编译为嵌套调用。空白、注释、原始记号和已展开的缩写拼法不参与编码。分支顺序、形参名、限定名和实际登记的符号参与编码。它不对程序作等价化简。

- 根为 Code，两个孩子为 ProgramV1 和 Dependencies。ProgramV1 的第一个孩子是入口限定名，随后每个被用到的翻译组各有一项 Translation(组名, Endpoints(源, 目标))。
- Dependencies 依次收集端点系统、端点未包含的额外语言、绑定构造子标记、运行时缩写和函数定义。每一组按内部名称排序。系统内使用已有 system_code 的系统树，保留原声明顺序、继承后规则、符号登记和条件声明。函数表也包含这些条件的实现、被引用的私有辅助计算和入口本身。递归调用只记录名字，每份定义只收一次。DML.Syntax 是内建来源名，没有用户系统树。
- 这个范围有意比单次运行的大。给端点语言新登记一个变量，即使程序没有用到，也会改变快照。给翻译组增加一份未引用的映射不会改变它。需要较小快照时先单独加载必要的定义。
- 暂支持普通表达式计算、结构匹配、构造、缩写、eq、十进制拆位、私有计算、递归和由这些操作编译出的映射。证明映射、Proof 参数、动态系统或程序查询、带 import 元数据的规则、未实现条件、未知调用会被拒绝。捕获定义不执行这些函数，不能据此判断它们是否终止或在所有输入上都有类型正确的输出。
- reify 与 system_code 保留旧格式。前者没有自动升级为完整环境。新命令只从当前已登记的入口取材，不能把自行构造的 Code 当作已核对的程序。ProgramV1 没有加载或执行外来字节的接口。

## V1 的表示和逆向检查

实现见 [internalization.inc](src/internalization.inc)。以下约定使另一份实现可以从目标值恢复树。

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

## 如何检验和继续

[独立测试](tests/internalization.py)在 Python 中以标准自然数计算实际 PA 项，直接从数值解码，再比对 program、reify 和两个 system_code。另有一棵固定的 Flip.twice 参考树。[回归](tests/test.py)还把导出的字放进新进程，分别修改入口、私有计算、缩写、侧条件、规则、端点或一个位。任一变化都应使原核对失败。

下一步是在指定系统里定义怎样识别和执行这个格式的程序。可以先做 Code.letter 的一条有限执行记录，显式核对调用的定义、所选分支、参数代入和返回项，再研究一般执行关系。现有 PA 中尚未定义这个解码器和执行关系，也没有证明全定义性或对实际 CPL 的推导保持性。
