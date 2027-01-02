# Delta 0.60.0

0.60.0 有不兼容改动。裸名 Bot 和 bot 都是固定标识符，零元构造子写 Bot()。旧项目按需迁移，尚未全部适配。新语法见 [UI.md](UI.md)，独立检查使用 python -B tests/grammar_cutover.py ./delta。

0.59.8 移除了独立的 `sort` 和 `ctor` 声明。请用 `Term ::= Zero() | Next(Term);` 定义范畴和构造子。已有范畴可在语言定义内部用 `+=` 追加产生式。参见 [BNF 示例](examples/grammar.delta)。

VS Code 和网页面板在手动核验语言定义后使用内核返回的完整文法绘制 BNF。打开 [混合记号示例](examples/proofs/mix-display.delta)，逐步推进到语言和 display 声明结束，再悬停查看 Triples。未核验部分仍提供源码预览。内核与编辑器请一起更新。

[多段变长参数](examples/proofs/segments.delta)中，`Frame(Var*, Term*)` 允许任一段为空。若变量也能作项，`Frame(x: Var, y: Var, t: Term)` 指定前两个参数属于变量段，最后一个属于项段。能唯一切分时可以省略标注。

[变长构造子](examples/proofs/variadic.delta)允许 `Tuple(Term*)` 接收零个或多个项。`Frame(Var, Term*, Var)` 保留首尾两个变量，中间可为空。用 `python -B -X utf8 tests/variadic.py ./delta` 检查边界和代入。

[命名空间示例](examples/proofs/namespaces.delta)让两种语言同时使用 `Formula`、`Imp` 和 `A`。用 `open Left;` 引入短名，用 `namespace Left { ... }` 添加缩写。两个已打开的语言同名时写 `Right.Formula`。系统中的规则可写成 `R.Id`，同一系统的定理可直接用短名。

[混合记号示例](examples/proofs/mix-display.delta)把 `[p] Skip [q]` 显示成 `skip : p ⇝ q`。在 VS Code 中悬停于 Triple 或 SkipLaw 即可对照文法和公理。面板中的数学式保留原文作为悬停提示。

同一构造子可以声明多组绑定。例如 Branch 的 `binds $x in $a binds $y in $b` 让两个分支各自绑定自己的名字。编辑器中，独立 display 模板可以调整中缀表达式及对应 BNF 的参数显示顺序。

[作用域示例](examples/proofs/scopes.delta)对比 Let、LetRec、Split、Branch 和带类型标注的 lambda。运行 `./delta --brief examples/proofs/scopes.delta` 核验五个代入实例，运行 `python -B -X utf8 tests/scopes.py ./delta` 检查遮蔽、捕获、改名、名字耗尽和编码差异。

[全称实例化](examples/proofs/subscripts.delta)演示独立的 display 声明和规则结论中的 `$p[$x := $t]`。证明末尾只写 `Inst` 即可。表达式也可用双引号命名和引用，例如 `expr "R(x,c)" : Formula := R(x,c);` 和 `expr $q : Formula = "R(x,c)"[x := x_1];`。

[带下标的一阶逻辑](examples/proofs/subscripts.delta)使用 `#lower_#num`、`Function(Term*)` 和显式 `binds`。运行 `./delta --brief examples/proofs/subscripts.delta`，应看到 `PASS Logic.Example`。专项测试为 `python -B -X utf8 tests/subscripts.py ./delta`。

[一阶逻辑示例](use-experience/trans.delta)展示了如何用 `Formula $phi, $psi ::= Bot;` 指定 BNF 代表元。显式代表元是元变量，必须带 $，显示为 φ、ψ，不引入任何对象符号。其余位置从范畴名首字母的小写形式起按字母顺序补齐，跳过占用的名字，z 后回到 a。

[悬停设计室](editors/vscode/web/hover.html)可直接在浏览器打开。选择样例后编辑模板、文案和外观，导出 `delta-hover.json` 用于设计审阅。网页与 VS Code 各有一套模板，VS Code 为近似预览。

[反推数学实验](reverse-mathematics/README.md)从二阶算术的句法和 RCA₀ 公理模式出发。ACA₀ 已证明单射值域原理，反向证明进行中。

0.57.0 在交互面板保留源系统的双括号表达式。打开 [CheckInstance](reverse-mathematics/main.delta)，逐行执行 unfold IR. 和 unfold Injection. 查看译文和缩写定义。

0.56.0 支持构造子和侧条件的 display，规则可直接使用 where Syntax.instance(...)。见[可运行示例](examples/guards.delta)。

0.55.0 在[模态文法示例](examples/grammar.delta)按 Ctrl+↓ 核验语言定义。指向面板中的代表符号 可查看句法范畴。ident::Greek 支持用 ASCII 输入希腊字母名。

0.54.4 证明面板优先展示当前子目标，保留可恢复的缩写。悬停框读取缩进证明模式的前提。

0.54.3 修复多行定理标题的绿色进度。两个[数学实验](LAB.md)分别存放系统和证明，悬停可读取导入文件的显示记号。

0.54.2 支持对称定界符。[三角不等式](analysis/triangle.delta)用 `|x + y|` 表示 `Abs(x + y)`，悬停时按 LaTeX 排版。

0.54.1 修复[三角不等式](analysis/triangle.delta)等多行证明模式在标题后被提前截断的问题。

0.54.0 网页和 VS Code 只提供手动核验。Ctrl+↓ 前进，Ctrl+↑ 回退。打开文件时从起点开始。

0.53.0 支持给缩写声明前缀、中缀和绑定记号。可在记号后附加 display 指定悬停排版，见[记号示例](examples/proofs/notation.delta)。词条只出现在悬停窗口。

0.52.0 支持直接引用限定名，例如 [PA 算术示例](examples/proofs/pa-numerals.delta)中的 `by FOL.Forward 1 2`。在编辑器中指向语言名可查看产生式，指向系统名可查看定义。

0.51.0 用 `theorem`、`lemma` 或 `proposition` 声明和引用已证结果。三者共用核验流程，信息框保留声明时的称呼。见 [PA 算术示例](examples/proofs/pa-numerals.delta)。旧写法 `proof` 仍可用。

0.50.1 更新规则卡片和跨文件提示。手动模式读入证明标题后绿色区域会推进，等待下一步时保留上次的进度。

0.50.0 增加[手动核验](docs/INTERACTIVE.md)。打开 [SelfLaw 示例](examples/proofs/steps.delta)，在网页或 VS Code 证明面板点“下一步”。前两次分别读入语言和系统，第三次显示证明目标，随后逐行核验。也可将光标放在第 19 行，直接点“运行至光标”。

0.49.0 支持继承化简配置和直接调用策略。[PA 算术示例](examples/proofs/pa-numerals.delta)中可写 `2 × 2 = 4 := norm_num` 或 `2 × 2 = 4 := simp`。编辑器可在具体多步证明核验期间显示进度。

Delta 用于定义形式语言和推导规则，核验有限证明，研究系统之间的构造性翻译。启动时不预加载任何逻辑。

[纯 PA 数论示例](theories/classical/pa/numbers.delta)用自动编号的多步证明推导加法消去律、乘法分配律等八条定理。可从[四步归纳证明](theories/classical/pa/README.md)读起。

0.48.0 支持[逐步核验证明](docs/INTERACTIVE.md)。在[算术示例](examples/proofs/pa-numerals.delta)中，光标移到某一步即可查看截至该行的已证公式。证明中完整的步骤可以用换行分隔，同一行的多步仍用分号。系统声明的语法不变。

0.47.0 在系统内用 `abbr nat = Zero | S;` 声明[对象数字缩写](examples/proofs/pa-numerals.delta)。PA 中的 `2` 展开为 `S(S(Zero))`。优先级、证明行号和声明为 `nat` 的参数继续使用 Delta 数字。普通参数化 `abbr` 可省略结果范畴。

0.46.0 支持[省略编号的多步证明](examples/proofs/steps.delta)。在 `:=` 后逐步写 `公式 by 证明项;`，用整数引用前面的步骤。打开证明面板查看自动编号和展开的公式。

0.45.1 推理式使用数学字体，省略元变量前的 `$`。源码与原文提示保留原记号。

0.45.0 加入[浏览器界面设计器](docs/INTERACTIVE.md#调整设计)。运行 `python -B src/panel.py examples/proofs/goals.delta`，点击“调整设计”即可预览并导出 JSON。词条现在能识别整个 `ident::BigLetter`。

0.44.2 在证明面板和浏览器中用本地 KaTeX 排版公理与推理规则。浏览器悬停延迟为 350 毫秒。VS Code 原生浮窗用等宽横线，延迟由编辑器设置控制。

0.44.1 支持[词条悬停与光标高亮](docs/INTERACTIVE.md#查看一个词)。在 `MP Link Given` 中指向 `MP` 可以查看规则声明。词条支持当前文件及工作区内的导入文件。已安装旧扩展时请重新打包并安装新版。

0.44.0 提供 [VS Code 扩展和独立浏览器证明面板](docs/INTERACTIVE.md)。在仓库根目录运行 `python -B src/panel.py examples/proofs/goals.delta`，打开终端输出的本机网址。把 `MP Link Given` 改成 `MP Link ?`，面板会显示还需证明 `P`。浏览器里的修改不会写回文件。

0.43.0 支持在具体证明的前缀项中写 `?` 查看子目标。编号证明可以写 `by ?;` 或 `by (MP 1 ?);`。迁移时用 `solving` 按原推导节点补证。运行 `./delta examples/proofs/goals.delta`，再按[交互示例](docs/INTERACTIVE.md#第三阶段证明状态与子目标)删去一步试试。未完成的证明返回 Incomplete，不登记定理。

0.42.0 的 [LSP 服务](docs/INTERACTIVE.md)会保留最近两个入口的核验环境。编辑证明时复用未改动的声明前缀，悬停在通过核验的具体证明或编号行上可以查看结论。修改依赖后自动重验。运行 `python -B tests/lsp.py ./delta.exe` 对比会话和冷启动结果。

0.41.0 加入实验性 [LSP 服务与交互式核验设计](docs/INTERACTIVE.md)。支持未保存文件及其导入依赖的实时诊断。需要 Python 3.10+ 和能启动外部语言服务器的客户端。该版按入口重新核验。

0.40.0 起只允许能静态确认结构下降的递归。侧条件、map、私有辅助计算和 tactic 都受此限制。即使从未调用，无法通过检查的定义也会报错。递归时可传入匹配得到的子树，或像 [Subset](theories/samples/automata/subset.delta) 一样沿输入边表控制遍历。详见[递归检查](ARCHITECTURE.md#结构递归)。

0.39.1 在核验同一份具体证明时复用已完整检查的共享子推导。集合论库改用通用的名字与代入检查，见[核验范围](ARCHITECTURE.md#共享子推导的核验)。

0.39.0 内建形式系统 `Delta.Syntax`。用 `expr $p:Delta.Tree.Node = S[[∀y, x = y]];` 取得规范句法树，用 `Syntax.free`、`Syntax.instance` 等直接检查原语言对象。运行 `./delta examples/syntax.delta` 查看[完整示例](examples/syntax.delta)。[有序域](theories/samples/q0/trials/ordered.delta)的两条侧条件各用一行实现。

0.38.0 支持用 `proof ViaField in ZFC := transfer ZFC.Detachment via Piecewise;` 更换解释并重新核验前缀证明。运行 `./delta --brief --fuel=3000000000 theories/samples/q0/trials/short.delta` 对比有序域、WeakSet 和 ZFC 三条路线。[样例与限制](IMPROVE.md)

0.37.0 允许沿 `system ... extends ...` 引用任意层祖先的证明和模板。例如 ZFC 经 ZF 继承 FOL，可以直接写 `proof Example in ZFC : x = y → x = y := proof FOL.Id;`。该例先导入 [Gödel 逻辑库](theories/godel/logic.delta)。祖先的规则集与策略也可以显式调用。

0.36.0 支持给递归 map 的译文传入目标语言名字。[一阶 Q₀](theories/samples/q0/README.md) 在 ZFC 中用 `Q0[[$omit]](m,f,z)` 指定论域、后继关系和零。

0.35.3 把两个仅有变量名区别的编译对角定理合并为一个。[两个具体实例](theories/samples/automata/instances.delta)分别代入子集构造和正则表达式编译实际生成的编码对。

0.35.2 的[自动机实验](theories/samples/automata/README.md)用 ZFC 核验基于转移图的对角定理，另用 Delta 检查具体编译表、解码和自输入。可先运行 `./delta --brief --fuel=3000000000 theories/samples/automata/catalogue.delta`。

0.35.1 共享重复的句法子树，降低长证明的内存占用。[Q 不完备性项目](theories/godel/README.md)采用 Gödel–Rosser 论证，只假设 Q 一致。已核验 Q 的有限检查推导模式和 ZFC 的条件定理。[Q 到 PA 的翻译](theories/godel/pa.delta)重放五份证明。证明编码、逐数码可表示性和实际不动点仍待形式化。

0.35.0 让 auto、simp 和 tactic 可以生成证明模式。策略可以[递归证明各个前提](DML.md#分派子目标)，也可以[证明改写所需的条件](DML.md#带前提的改写)。运行 `./delta examples/proofs/pa-graphs.delta`，在 PA 中核验多项式和蕴涵编码的图像存在性与唯一性。[抽象复合示例](examples/proofs/representation.delta)则明确假设两个基本操作可表示。

0.34.0 支持[命名规则集](DML.md#命名规则集)。运行 `./delta examples/proofs/pa-rulesets.delta`，看 auto 和 simp 怎样共用同一组算术引理。

0.33.0 增加[自动化简](DML.md#自动化简)。运行 `./delta examples/proofs/pa-simp.delta`，观察用户指定的等式怎样逐步化简嵌套算术表达式。

0.32.0 允许在指定系统中定义[证明策略](DML.md#自定义证明策略)。运行 `./delta examples/proofs/pa-tactics.delta` 看同一个策略如何证明四条 PA 公式。

0.31.1 在搜索中提前排除构造子冲突，复用已核验的前行。0.31 支持有限证明搜索和见证重放。运行 `./delta --prf=self.prf use-experience/helloworld.delta`，首次搜索并新建见证，重复运行时直接复核。详见[搜索范围与限制](DML.md#局部搜索与见证)。

[用前缀证明项推导自蕴含](use-experience/helloworld.delta)。0.30 可以写 `MP PC1 (MP PC1 PC2)`，也可以在分行证明中组合规则和行号。见[证明项](DML.md#前缀证明项)。0.29 支持大写元变量、按唯一类别隐式登记名字，以及 Hoare 三元组等[混合记号](DML.md#混合记号)。

**[语言设计书 PDF · 0.28](docs/design/Delta.pdf)** · **[读教程 PDF](textbook/Delta.pdf)** · [十九课源码](textbook/lessons) · [DML 使用手册](DML.md) · [研究纲领](PHILOSOPHY.md) · [架构](ARCHITECTURE.md) · [路线图](ROADMAP.md)

现在可以在目标证明中直接写源式。例如 `Ap(Lambda[[$f]],V(2))` 先把 λ 项翻译成 SKI 项，再写出它对 V(2) 的应用。见[第十七课](textbook/lessons/17.delta)和[四个实验](theories/samples/README.md)。

在 [第十八课](textbook/lessons/18.delta) 中，`CPL[[P → Q]]($v)` 把命题公式译成关于赋值 `$v` 的目标公式。双括号内写源式，右侧圆括号内写目标参数。

项目可以用 [import](DML.md#文件导入和命名空间) 声明依赖。运行以下任一入口即可加载整套证明。要让两个同名的系统在一份证明中共存，见[第十九课](textbook/lessons/19.delta)。

```sh
./delta --brief --fuel=30000000 theories/glivenko/main.delta
./delta --brief --fuel=5000000 theories/samples/ski/main.delta
```

## 从哪里开始

| 想做什么 | 打开这里 |
|---|---|
| 跑第一份证明 | [编译和运行](#编译和运行) · [教材](textbook/README.md) |
| 看一个短小的数学项目 | [Q₀ 的一阶语义与无有限模型证明](theories/samples/q0/README.md) · [用单元素集解释后继](theories/samples/q0/weakset/README.md) · [自动机与对角语言](theories/samples/automata/README.md) · [四个翻译实验](theories/samples/README.md) · [双重否定](theories/glivenko/README.md) |
| 找一门逻辑和它的例子 | [理论库](theories/README.md) · [按用途找示例](examples/README.md) |
| 理解 Delta 怎样读取程序 | [逐行教程](docs/translation/SYNTAX_GUIDE.md) · [可运行的开关示例](examples/translation/syntax-guide.delta) |
| 研究命题逻辑 | [一阶逻辑中的条件证明](theories/classical/README.md) · [PA 中的进度](theories/classical/pa/README.md) |
| 查开发资料 | [文档目录](docs/README.md) |

## 编译和运行

教程第一课分步讲解下面的证明。第二课对照 `∀x, x ∈ y` 和 `∀x, $p`，解释如何复用已经保存的公式。练习答案与常见错误见 PDF 末两页。

在项目根目录用 C++17 编译。Windows PowerShell 可用以下命令。

```powershell
g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/main.cpp -o delta.exe
./delta.exe textbook/lessons/01.delta
python -B -X utf8 tests/test.py ./delta.exe
```

Linux 使用 `make test`，再运行 `./delta textbook/lessons/01.delta`。也提供 CMake 配置。第一次运行应看到 `PASS S.Result = Q`。

## 一个完整证明

```dml
language Prop { Fm ::= P | Q | Fm "→" Fm as Imp right 20; }
system S using Prop {
    derive Fm;
    axiom Given: P;
    axiom Link: P → Q;
    rule MP($a:Fm,$b:Fm) {
        premise $a → $b;
        premise $a;
        conclude $b;
    }
}
proof Result in S : Q {
    1. P → Q by Link;
    2. P by Given;
    3. Q by MP from 1,2;
}
```

规则按顺序要求两个前提。交换末行的 1、2 会得到 premise mismatch。证明结束时系统还会检查末行与标题里的目标是否相同。

## 试一份完整理论

运行 `./delta.exe theories/ipc.delta examples/proofs/ipc-identity.delta`。理论定义在 theories，配套证明在 examples/proofs，tests 仅存放回归脚本、比对数据和结果。运行方式见[理论目录](theories/README.md)。

0.27 仅接受当前语法。直接使用 `system_code(S)`、`program(T.f)` 和 `entry(program(T.f), T.g)`。需要保留译文时，用 translate 或 internalize 生成目标对象，再用 verify 核对。历史版本可从 Git 查看。

## 验证边界

通过只说明所提交的记录符合所选规则。proof schema 只在具体实例上核验，Translation 可以输出表达式，计算结果本身不能证明性质。资源不足返回 Incomplete。解释器只用于可信本地脚本。
