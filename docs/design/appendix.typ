#import "style.typ": *

#topic("A","附录 A　中英术语",first:true)
#gridtable([术语],
[在本书中的用法],
[形式语言 language],
[规定式子如何生成，包括范畴、构造子和记号。],
[范畴 sort],
[对象树可占据的位置种类，如项或公式。],
[构造子 constructor],
[取指定数量和类别的孩子形成一个对象。],
[元变量 metavariable],
[脚本中指代某个对象的名字，写作 `$p` 等。],
[形式系统 system],
[选定语言并规定公理、规则和条件。],
[后承 consequence],
[按该系统允许的推导步骤从给定前提得到结论的关系。],
[证明模式 schema],
[带参数或前提、可重放的证明脚本。],
[翻译 translation],
[有指定端点的映射组，可处理表达式、证明或句法材料。],
[内部化 internalization],
[将外部可读的句法材料表示成指定系统能处理的对象。],
[保真性 fidelity],
[表示究竟保留和反映了哪些关系。具体命题要另行定义。])

#refline("PHILOSOPHY.md · DML.md · ARCHITECTURE.md")

#topic("B","附录 B　按位置找关键字",first:true)
这是阅读索引。表内包括上下文词和特殊入口，不能当作一张全局保留字表。

#gridtable([位置],
[查找词与章节],
[文件头],
[module、import、private　4.17、5.10],
[文法],
[language、scoped、extends、symbol、as、binder、left、right、non　2.3–2.6、5.2],
[保存对象],
[expr、abbr、print　3.5、5.3],
[系统],
[system、using、derive、axiom、rule、premise、where、conclude　4.2],
[扩张],
[extends、import、as、reinstantiate　4.7],
[条件],
[condition、implement、private、match　4.6、5.4],
[证明],
[proof、schema、in、by、from、with、via、context　4.3–4.5、5.5–5.6],
[翻译],
[translation、map、fold、proofmap、identity、compose、then、translate　4.8–4.13],
[表示],
[representation、encoding、internalize、verify　4.14–4.16、5.9])

#refline("src/main.cpp · src/modules.inc · DML.md")

#topic("B.2","标识符类别速查")
#gridtable([类别],
[无编号部分的要求],
[`ident::SmallLetter`],
[一个小写字母，如 x。],
[`ident::BigLetter`],
[一个大写字母，如 P。],
[`ident::SmallWord`],
[一个或多个小写字母，如 alpha。],
[`ident::BigWord`],
[一个或多个大写字母，如 PA。],
[`ident::Capitalized`],
[一个大写字母后接至少一个小写字母，如 Alice。],
[`ident::Any`],
[字母起首，后接任意个字母、数字或下划线。])

#lesson("10",b:7)

=== 选择编号方式

`ident::SmallLetter [nat]` 允许有或没有数字尾缀。x 和 x1 要分别登记。若程序要读末位、匹配零或重组编号，用实际的 nat 孩子。若只需让读者区分若干变量，名字中可以有数字。即使同样写到 1，名字 x1 仍是一个完整名字。

#refline("DML.md · 限定标识符的拼写 · examples/language/indices.delta")

#topic("C","附录 C　常用文法片段",first:true)
以下 EBNF 提取常用写法。引号表示记号，花括号表示重复，方括号表示可选。Name、Ref、Type、Object 等由当前位置及已声明的语言决定。这份速查只覆盖所列形式。

#code("Header = [ \"module\", Name, \";\" ],\n         { \"import\", QuotedPath, \";\" } ;\nMeta   = \"$\", LowerName ;\nParam  = Meta, \":\", Type ;\nParams = \"(\", [ Param, { \",\", Param } ], \")\" ;\nValue  = \"expr\", Meta, \":\", Type, \"=\", Object, \";\" ;\nAxiom  = \"axiom\", Name, [ Params ], \":\", Object, \";\" ;\nRule   = \"rule\", Name, Params, \"{\",\n         { \"premise\", Object, \";\" },\n         { \"where\", ConditionCall, \";\" },\n         \"conclude\", Object, \";\", \"}\" ;",lang:"ebnf")

=== 哪些限制不能只读这张表

rule 和 axiom 还要符合所属系统的结论限制。参数名不可随意复用，条件调用要有声明。Value 一行只列出无参数表达式的常用形式。

#note("阅读提醒")[`Object` 取决于当前语言。处理对象运算符时还要查询结合性和优先级。完整规格见 `[TBD] 13`。]

#refline("DML.md · src/main.cpp · src/lines.inc")

#topic("C.2","证明与翻译片段")
#code("Proof = \"proof\", Name, \"in\", Ref, \":\", Object,\n        \"{\", Line, { Line }, \"}\" ;\nLine  = Index, \".\", Object, \"by\", Reason, \";\" ;\nReason = Name, [ \"from\", Indices ]\n       | \"proof\", Ref, [ \"from\", Indices ] ;\nIndices = Index, { \",\", Index } ;\nInline = SourceSystem, \"[\", \"[\", SourceObject, \"]\", \"]\",\n         [ \"(\", TargetObject, { \",\", TargetObject }, \")\" ] ;\nIdentity = \"identity\", Name, \":\", Type, \";\" ;\nCompose = \"compose\", Name, \"=\", Ref, \"then\", Ref, \";\" ;",lang:"ebnf")

Reason 只展开了两种基本理由。带实参的证明引用、嵌套理由、with 列表以及模式开头的前提行另见第五章。

=== 把片段放回实际语境

#lesson("18",a:25)

标题中的源表达式使用 CPL 的箭头。括号里的 V 要在 Study 内解析。单独把两处都替换成任意 Object 会丢失这项约束。

#refline("src/lines.inc · src/inline.inc · src/translation.inc")

#topic("D","附录 D　从失败现象定位问题",first:true)
#gridtable([诊断片段或现象],
[优先检查],
[找不到名字],
[命名模块是否直接导入，名字是否公开，范畴是否用所属语言限定。],
[`wrong premise count`],
[规则有几条前提，from 提供了几个编号。],
[`premise mismatch`],
[按声明顺序代入实际参数，逐项比较引用行的结论。],
[`no matching case`],
[查看实际输入的根标签、孩子数与重复绑定，寻找遗漏分支。],
[`ambiguous inline translation`],
[检查可见映射及目标位置，必要时写明确切入口。],
[`translated conclusion mismatch`],
[比较目标证明的结论和源结论的像，见实验 11。],
[`Incomplete`],
[记录完整命令、预算和输入。检查递归是否下降以及项高是否过大。])

=== 先缩小复现

保留语言、系统和触发错误的最少证明行。对翻译，先单独打印表达式的像，再检查目标证明。输出中即使已有 PASS，也应查看最终退出状态。

#refline("src/main.cpp · src/lines.inc · src/inline.inc · tests/test.py")

#topic("D.2","三个可以手动复现的反例")
复制相应实验的完整文件，每次只做一组改动。保存为 UTF-8 无 BOM，从仓库根目录用同一条命令运行副本。

#code("./delta try.delta",lang:"sh")

=== 实验 01 · 顺序

把 `from 1,2` 改为 `from 2,1`。第一条前提要求蕴含，实际交来 P。规则本身没有改变。预期退出 1。

=== 实验 04 · 条件

把标题和末行中的 `Dot(Dot(End))` 都改为 `Dot(End)`。保持结论一致，单独检验奇数个点的情况。预期退出 1。

=== 实验 11 · 证明翻译

把 `First => End.Output;` 改为 `First => End.Wrong;`。原有三份证明都能先通过。转换 First 时检查到目标 D 与预期 C 不同，退出 1。

#note("另做一次资源实验")[对实验 01 的未修改文件使用 `--fuel=0`。出现资源耗尽时退出 2。与上面三个错误分开记录。]

#refline("textbook/lessons/01.delta、04.delta、11.delta · src/main.cpp")

#topic("E","附录 E　实现与验证依据",first:true)
#gridtable([文件（相对 src）],
[适合核查的问题],
[`main.cpp`],
[命令行、声明分派、计算入口、进程退出状态。],
[`core.hpp`],
[树、解析、匹配、范畴检查和资源保护。],
[`templates.inc`],
[缩写、自由名字检查和展开时的改名。],
[`proofs.inc`、`lines.inc`],
[系统规则、证明行、形参匹配和重放。],
[`imports.inc`],
[规则跨语言迁移与重新实例化。],
[`inline.inc`],
[跨语言解析、行内入口筛选。],
[`translation.inc`],
[结构映射与推导转换。],
[`internalization.inc`],
[程序与执行记录、表示和核对。],
[`modules.inc`],
[依赖发现、模块作用域与可见性。])

=== 从仓库根目录复核基线

#code("g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/main.cpp -o delta\npython -B -X utf8 tests/test.py ./delta",lang:"sh")

本书编写时基线通过 518 项测试。实验页直接读取仓库脚本片段。修改脚本后需重新核对输出。

#refline("CMakeLists.txt · Makefile · tests/test.py · tests/modules.py")

#topic("F","附录 F　设计决定的演变",first:true)
#gridtable([版本],
[与本书写法相关的变化],
[0.23],
[程序引用可以选择入口、读取分支并在翻译组内编码。],
[0.24],
[加入行内翻译和嵌套语言切换。],
[0.25],
[用源系统名写双括号，按目标位置选择直接翻译，保留具名调用。],
[0.26],
[目标侧实参放在双括号之外，支持带参数的结构翻译与表达式模板。],
[0.27],
[清理旧语法。取消独立的元层快照与整段定义访问器，保留按需读取与编码核对。],
[0.28],
[支持文件头导入、依赖去重、循环诊断、命名模块和私有声明。])

=== 怎样读历史设计稿

先看稿件对应的版本。遇到旧接口，先确定当时要研究的是系统声明、程序定义、某次运行，还是一份目标证明。再查第四章相应入口。旧设计的研究问题可以保留，语法以本书标出的实现基线为准。

#note("阅读终点")[能给一段代码准确标出源系统、目标系统、输入、输出，以及究竟在哪个系统里证明了哪条命题，就能独立审阅本书的翻译实验。]

#refline("ROADMAP.md · 0.23–0.28 · DML.md")
