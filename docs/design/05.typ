#import "style.typ": *

#topic("5.1","第五章　接口规范",first:true)
=== 命令行入口

#code("./delta [--brief] [--fuel=N] file.delta ...",lang:"sh")

方括号表示可选项。可执行文件在 Windows 下可写作 `.\delta.exe`。输入至少一个文件。进程先发现文件依赖，再运行已排序的文件。

#gridtable([参数],
[用途],
[`file.delta`],
[路径。文件以 UTF-8 无 BOM 保存。多个入口共享这次运行的环境。],
[`--brief`],
[缩短成功消息，省去 PASS 后的完整目标。],
[`--fuel=N`],
[为整次运行设置预算。示例中的 N 写十进制整数。])

#code("./delta --brief --fuel=2000000 textbook/lessons/01.delta",lang:"sh")

#code("PASS S.Result",lang:"text")

使用者负责选择可信输入。预算不提供文件隔离或完整的资源防护。诊断与退出状态见 5.11。

#refline("src/main.cpp · README.md · DML.md")

#topic("5.2","语言作者的声明接口")
#lesson("08",b:16)

=== 按使用顺序

1. language 提供文法。Term 接受 Var，Fm 有全称和蕴含两种记号。Node 和 Relation 预留以后增加具体符号的位置。

2. `symbol x, y : Var;` 注册两个名字。Home 通过 Node 进入 Term。Edge 通过 Relation 固定为二元，两个参数都是 Term。

3. 后文可用 `Edge(Home,y)` 构造 Fm。少填一个参数会破坏已登记的元数。

#note("前置条件")[名字要满足声明类别和占用限制。给同一语言增加名字后，依赖该语言登记表的读取结果也可能改变。]

#refline("DML.md · 按需声明标识符和符号")

#topic("5.3","保存、复用和观察表达式")
#lesson("08",a:14)

#gridtable([写法],
[输入、结果和影响],
[`abbr`],
[将形式参数和展开体登记为缩写。实参须符合声明。展开体不可调用一般程序。],
[`expr`],
[给已检查的对象或模板命名，供后文用带美元号的名字引用。],
[`print`],
[求取给定表达式的观察结果并输出。普通对象显示为树，不为它作证。])

=== 检查缩写究竟做了什么

把 FromHome(y) 展开后，蕴含两侧都是 Edge(Home,y)，所以可以用 Id。这里没有新增一条关于 Home 的数学公理。

#refline("src/templates.inc · textbook/lessons/08.delta")

#topic("5.4","规则与侧条件接口")
#lesson("04",a:4,b:19)

=== 调用约定

rule 的参数表必须出现，空表写 `()`。先写有序的 premise，再写 where，最后给一条 conclude。条件要先声明。implement 使用系统限定名，参数沿用声明。

=== 返回约定

主计算要返回 Bool。private 辅助计算可返回对象值。分支按序试配，无分支命中是错误。条件中的计算不能借此登记一条新规则。

#note("另一种组织")[短条件可在系统内部直接写实现体。例如 `condition allowed($x:T) { eq($x,A) }`，前提是 T 和 A 已声明。]

#refline("DML.md · 公理和规则 · 侧条件")

#topic("5.5","证明行的调用接口")
#lesson("09",a:10)

=== 输入与输出

premise 行必须集中在模式开头。调用者依序提供对应证明，检查器从前提与目标匹配参数。这里三条输入共同确定 p、q、r。结果是一份结论为 C 的推导。

=== 何时写明参数

若参数无法唯一恢复，可按声明写显式实参或在支持的理由上用 with 绑定。无前提模式可如 `by proof H.Id(Q)` 调用。普通规则可以在嵌套理由中用前行编号组合。

#note("失败位置")[若第 3 行改成从 A 到 C，第二次 MP 所需的 B 到 C 就缺失了。即使 C 恰好能用别的推导得到，这个调用仍会失败。]

#refline("src/lines.inc · textbook/lessons/09.delta")

#topic("5.6","用两个式子找出变化的位置")
有一类参数描述“哪里需要替换”。手写时最容易误改相同子式的另一次出现。context 根据一对已经写出的式子提取这个参数。

#code("with $p via context($u,$v,$a,$b,slot)",lang:"delta")

#gridtable([位置],
[调用者给什么],
[`$u` 和 `$v`],
[改动前后的完整对象。],
[`$a` 和 `$b`],
[被换掉和换入的子树。],
[`slot`],
[对象语言里的占位表达式。])

#code("原式     x + Zero = x + Zero\n目标式   x + Zero = x\n变化     x + Zero  →  x\n提取     x + Zero = slot",lang:"text")

左右同步比较。指定的变化处填 slot，相同部分保留，其余同形节点继续比较孩子。出现无法解释的差异时失败。

#note("结果用途")[得到的树只用来填写参数 p。替换是否允许、结论是否可推导，仍由实际调用的规则或模式决定。]

#refline("DML.md · 根据变化的位置填写参数 · src/lines.inc")

#topic("5.7","选择映射并取得结果")
#lesson("12")

=== 接口选择

translation 登记一组有共同端点的映射。identity 要求端点相同。compose 的两个限定名须已存在。translate 块调用组内入口，左侧新名字在块后可用。

=== 可观察结果

one 得到 Off，two 和 same 得到 On。运行会显示映射的输入与输出。若只想把颜色写入另一个式子，可以使用 4.9 的限定调用或源式记号。

#refline("DML.md · 翻译实验 · textbook/lessons/12.delta")

#topic("5.8","程序可读的视图")
#gridtable([调用示例],
[作用及边界],
[`split($t)`],[返回 Parts，两个孩子分别是根标签与保存所有孩子的 Children。],
[`systemName($s)`],[读取 system_code 给出的系统名。],
[`eq($a,$b)`],
[比较树结构，返回布尔值。],
[`lastDigit(1729)`],
[得到 9。参数须为 nat。],
[`dropDigit(1729)`],
[得到 172。单个数字返回 0，递归须留意零。],
[`lastRule($d)`],
[读取证明记录的末规则。],
[`infer(CPL,$d)`],
[在指定系统核验推导并取得结论。],
[`ruleNames($s)`],
[读取系统定义中的规则名列表。],
[`rulesOf($s)`],
[读取规则及有序前提、条件和结论等。],
[`declarationsOf($s)`],
[取得语言的登记信息。])

=== 输入也有来源

在 map 里读取系统表时，`$s` 来自 `system_code(S)`。给出程序引用会失败。不能把表中每一项当作全局可调用的顶层函数。

#refline("src/translation.inc · src/proofs.inc · DML.md")

#topic("5.9","选择程序的入口")
#lesson("16",a:10)

=== 读取结果

entryOf 返回当前入口名，packageOf 取回原包。parametersOf 和 resultOf 读取参数及结果类别，subjectOf 和 branchesOf 用于查看匹配对象及有序分支。

=== 保存限制

只能选包内可达的入口。encoding 要写在从 Delta.Syntax 出发的翻译组里。保存前检查表示。普通 map 不能把 encoding 当成一般计算调用。

#refline("textbook/lessons/16.delta · src/internalization.inc")

#topic("5.10","模块对调用者公开什么")
#file("textbook/lessons/modules/left.delta")

#gridtable([使用处],
[约定],
[模块声明],
[放在文件首部。模块名大写字母起首，不能使用保留名 Delta。],
[其他文件],
[先直接导入路径，再用模块限定名。模块名与文件名分开。],
[公开成员],
[语言、系统、证明、翻译、缩写和表示默认公开。private 限制外部按名引用。],
[局部值],
[命名模块的 expr 及其模板只在本文件使用。])

=== 证明还有一个归属

在命名模块 Client 中给 Left.S 写 Check，完整名为 `Client.Left.S.Check`。第一个部分说明证明声明在哪里，中间部分说明按哪个系统核验。

#note("隐私边界")[公开定义可以依赖私有定义。读取程序或证明结构时，可能看到这些内容。private 不能用于保密。]

#refline("src/modules.inc · DML.md · 文件导入和命名空间")

#topic("5.11","宿主如何判断运行结果")
#gridtable([退出状态],
[调用者应如何处理],
[0],
[本次正常结束。按任务读取标准输出。],
[1],
[检查标准错误。解释器捕获的一般异常以 Failed 开头。缺少命令行参数时显示用法。],
[2],
[标准错误给出 Incomplete。保留输入、预算与执行版本。])

#code("import subprocess\n\nrun = subprocess.run(\n    [\"./delta\", \"--brief\", \"textbook/lessons/01.delta\"],\n    capture_output=True, encoding=\"utf-8\",\n)\nprint(run.returncode, run.stdout.strip())\nif run.returncode:\n    print(run.stderr.strip())",lang:"python")

这是宿主调用示例。预期打印 `0 PASS S.Result`。在 Windows 下使用实际的可执行文件路径。

#note("接口状态")[当前可依据的是命令行和本版输出。稳定的结构化诊断、可嵌入库与外部调用约定见 `[TBD] 15–16`。]

#refline("src/main.cpp · main · tests/test.py")
