# Delta 0.26.0 实现地图

## 行内翻译的信任边界

[inline.inc](src/inline.inc) 的 inlineObject 只在现代 expr 和证明的表达式位置启用 Parser 的 sourceOps。每对翻译括号保存外层运算符表，按源语言读完实参后恢复。对于 `S[[e]]`，readings 先固定源系统 S，将它传作 e 的目标系统。证明位置传入确切系统名，独立 expr 只按目标语言过滤。候选来自已声明的直接翻译。readings 从子式向外按声明的类别生成候选，保留歧义见证。selectReading 再按所在位置筛选。只有整式选定唯一方案后，syntax 才会遇到解析器内部的 `#inline:` 标记，由 runInline 将已检查的实参通过局部环境传给原求值器。

输入和输出均按对应语言复查，展开后的目标树照常检查高度、类别和推导。两个系统共享语言时可以共用表达式，证明的归属仍由原有核验器检查。程序可以耗尽预算，返回 Incomplete。原始文法、缩写定义与系统规则不启用这个入口。保存的证明记录只有展开后的对象，无法从中还原调用源码。

## 带参数的结构翻译

Parser 在读完双括号并恢复目标运算符表后读取实参。readings 分别在源、目标语境中构造候选，匹配 templateFolds 中的签名。普通 functions 不接收这一后缀。选定入口后，applyFold 仅沿源树的同类孩子递归，目标参数保持不变。异类孩子沿用已有普通 fold。每个分支和 expr 模板共用 fillTemplate，按参数表检查、避开名字冲突并代入，最终目标表达式仍过 sortOf 和原证明检查。

模板入口单独保存分支及其参数表，未纳入 ProgramV1。现阶段不能用程序快照研究这类入口本身。旧 fold 的编译和引用格式保持原样。

## 证明行的展开与核验

contextOf 同步遍历两棵已实例化的树，只产生参数候选。它不解释绑定或等号。argumentsOf 将候选与显式参数一同交给匹配和类型检查。模板参数先检查类别，原始规则参数由 checkStep 检查。

replay 保持同行号的证明记录与已核验结论一一对应。同系统中 checkStep 可以直接比较前提的已知结论，每个新步骤仍核验侧条件。带前提模板的输入已在调用处逐一匹配。跨系统重新标记后递归核验。proofDef 保存具体证明之前再由 check 从根递归检查整份记录。复制证明前 chargeProof 按展开的步骤数扣预算，包括未用于最终结论的分支。记录仍是树，预算消耗与旧版不同。

## 带前提的证明模板

src/lines.inc 在 Script 中记录前提行数。解析时限制引用方向和直接父系统关系。调用时 replay 先匹配目标和有序前提，再将已有证明记录填入模板开头，逐行核验实例。带前提的父模板在调用系统中重放，使子系统的证明可作为输入。封闭的父证明仍按原机制迁移。模板名不会成为新的规则，Translation 读取展开后的证明树。

## 程序入口与受限编码

0.23 的 Delta.Syntax 是内建源端点，无公理和推导规则。selectEntry 只从 program 快照的 Dependencies 读取具名函数。选择结果是 Code(EntryV1(限定名),原包)，保留完整 ProgramV1。verifySnapshot 刷新原根后重新选择。inspectProgram 提供的视图只供计算，不能证明数据来源。encoding 与 representation 共用 representationDef、encodeChecked 和 checkEncoding。translate 仅接受已登记的程序快照作为编码输入。

[Study](theories/classical/pa/study.delta) 读取 Cases 构造见证。[两个模板](theories/classical/pa/fold-proofs.delta)仍逐行经过原有核验路径。见证构造器的错误可由 Folds.equation 拒绝。C++ 无 CPL 专用代码。

## 结构表示和具体执行记录

[内部化机制](docs/translation/INTERNALIZATION.md)沿用 ProgramV1，执行记录的外层为 ExecutionV1。observe 将已求得的对象参数交给原有 eval。只有请求记录时才传入收集子调用的容器。新函数帧先核验参数，再收集匹配对象和所选分支的内部调用。返回值类型通过检查后，recordCall 才追加记录。参数求值产生的调用归入当时正在求值的调用者。失败时不会登记部分输出。

structuralPatterns 静态检查直接构造子、变长列表和后备模板是否能区分。packStructure 与 checkStructure 直接遍历有序树。固定元数优先，随后是同标签的变长列表，再用通用节点保存标签和孩子列表。没有可用分支时拒绝。目标项仍通过 sortOf。核对执行记录需要再次运行程序。审阅理论只使用普通 DML 推导规则和侧条件，目标推导不调用原映射。

## 从运行时映射到目标项

[src/internalization.inc](src/internalization.inc) 中的 program 从 functions 的实际定义出发，沿调用收集表达式映射、辅助计算、缩写和端点。端点提供语言、规则与条件声明，条件实现也加入待访问集合。每份函数只收集一次。Macro 额外保存声明的结果类别供 ProgramV1 使用。旧 reify 与 system_code 的树形保持不变。

二进制路径的 writeProgram 遍历有序树，packBits 通过用户声明的线性模板生成对象项，累积项高并在超限时中止。checkEncoding 使用 sortOf、readBits 和 readProgram 验证合式性及逆向读取，成功后才写 expressions。仅引用程序时不调用求值器执行待研究的映射，不创建证明记录。程序表示和可逆性论证见 [ProgramV1](docs/translation/INTERNALIZATION.md)。

## 读取系统定义

snapshotDef 将原查询和当时的 Code 值放进独立的 snapshots 表。observe 为翻译提供值，syntax 不读取此表。verifySnapshot 重做原查询并比较两棵完整的引用树。只覆盖各查询当时实际收集的内容，不能检出未收集的环境变化。它不导入规则，不创建证明。

inspectSystem 从传入的系统引用取视图，不按系统名查询最新版本。列表保持声明顺序，用 More 和 End 表示。每次扫描扣预算，列表超过 256 项报告 Incomplete。Ast 是计算时的树，Code 的形状检查不认证来源。读取侧条件的语法不执行条件，目标证明仍由原检查器核验。

## 映射内部的计算

mapBody 先读取当前 map 的所有 private 定义，再链接匹配对象和分支右侧。内部名字以源码标识符无法表示的 #map. 开始，包含组名和映射名。普通 Function 求值、预算和依赖收集适用于辅助计算。lastDigit 和 dropDigit 只在此处链接为内部操作，按规范十进制串取末位和前缀。没有改变对象文法、条件实现或规则检查。

## 恒等与复合

src/translation.inc 的 route 只引用此前声明的映射。先比对系统端点，再比对类别和映射种类。表达式复合编译成单参数 Function 的嵌套调用，恒等函数直接返回参数。reify 可见生成的函数和依赖。

证明路线使用 Plan。普通 proofmap 有公式映射。恒等证明路线的公式名和阶段表均为空，复合路线保存两个按执行顺序排列的限定名。runPlan 先检查前段证明，再把记录送入后段，只有最外层成功后才登记结果。恒等路线重新检查原记录。引用复合证明时由 ComposeProof 保存顺序，由 Dependencies 按限定名收集子路线，重复使用同一条路线只记录一份定义。运行时仍逐次执行并扣除预算。

## Translation 的两种构造方法

src/translation.inc 中的 foldMap 按源签名检查分支，先把模式变量视为已翻译的孩子检查目标树，再替换为递归调用，写入普通 Function 表。输入类别不能有开放名字、族或类别包含。reify 沿用生成后的代码。

proofMap 登记源规则与目标脚本的对应。imageOf 只接收已核验脚本的记录，按前提顺序递归，使用源规则和实例参数还原当前结论。对每个节点执行公式映射、匹配目标模板、调用 replay 和完整 check。shared axioms 只复用无前提、无侧条件且规则树相同的实例，改系统标签后再核验。成功后登记普通具体证明。系统规则和原核验器未增加数学原则。

reify 读取 ProofMap 时记录当前端点系统、展开的分支表、模板及其引用、相关程序与缩写。它是检查依赖的句法快照，尚未实现独立重放整个运行环境。显式分支的 Bind 节点保存模板参数及取值表达式，未绑定的旧分支表示不变。取值环境由本次源步骤的规则形参与实际 Args 组成。先绑定，再匹配目标与前提，最后检查模板参数类别。引用时一元映射也进入依赖表。

重放期间，调用者的证明记录保持存活且不改动。前提行按序号借用它们，实际组合原始规则或直接返回前提时才复制并扣预算。每个新步骤仍检查匹配、参数和侧条件。imageOf 不再在每一级遍历整棵结果树，translatedProof 在登记前对最终记录执行完整 check。没有跨调用的证明缓存，最终表示仍可能因重复前提增长。

## 十进制编号

当前模式的解析器把规范十进制数字串保存为叶子，sortOf 赋予共享类别 nat。构造子参数和类别包含都能引用 nat。匹配仍比较树，编号不会转成机器整数。标识符类别后的 [nat] 只影响登记时的拼写检查，x1 仍以 @x1 引用。IdentifierClass 在类别名上保留 [nat] 后缀。旧的 indexed 及旧模式继续使用原表示。

K 的 P 现在是名字，IPC 的 P(0) 是带数字叶子的构造子。两者与旧版 Z、S 的语法树不同。旧例在 tests/legacy 中独立核验，不能直接混用新旧公式编码。PA 实验的递归编号在编码程序中按构造子分解，因此保留。

## 标识符类别与引用

openNames 保存每个句法范畴允许的类别集合。空字符串沿用裸 identifier 的小写起首规则。nameTests 仅在声明时筛选 ASCII 拼写，category 仍只查询 names 和 series。不同类别的范围可交叠。名字登记时检查同一命名空间的标识符、构造子、缩写与记号。直接匹配 lastRule 时保留原规则标签，即使存在同名对象。

系统树用 IdentifierClass(范畴, 类别) 保存新分支，具体名字仍是 Identifier(范畴, 名字)。裸 identifier 的 OpenIdentifier 不变。scoped 语言的后补标识符随登记追加到供扩张重放的文法中。派生语言复制当时的声明，此后独立登记。构造子族仍沿用原有机制。

## 开放符号

Runtime::language 登记 openNames 和 families。symbolDef 按返回类找到所属语言，分别把具体标识符或构造子加入 names 或 signature。构造子沿用原有类别检查。绑定位置在定义文法时排除能产生复合项的族。每个参数位置消耗一个预算单位。

语言树新增 OpenIdentifier 和 Family 声明，使用时追加 Identifier 或 Ctor，并刷新使用同一语言的系统所持的文法副本。后续 system_code 因而反映取用过的符号，先前输出的快照不变。没有使用新接口的旧文法保持原表示。语言继承重放文法，具体名字由各语言分别登记。原始符号没有展开体，abbr 仍由模板机制处理。

## 一次运行如何发生

命令行创建一个 Runtime，按参数顺序为每个文件创建 Parser，并立即执行顶层声明。所有文件共享名字表、运算符表和预算。每次启动新进程获得新环境。没有后台守护进程、自动导入或预加载的逻辑。下表按实际代码定位，所说的层次是职责划分，目前还没有独立的可信内核库。

| 位置 | 入口与职责 |
|---|---|
| src/core.hpp | Tree 存标签和有序子树。Parser 分词、解析优先级与参数。replace_vars 对规则模板做结构替换，match 做模式匹配，quoteTree 转成显式子项链 |
| src/main.cpp | main、Runtime::load 管理顺序加载。language、systemDef、function 处理声明。sortOf、typed、check、eval 负责检查与执行 |
| src/templates.inc | 包含在 Runtime 类体内。abbreviation、inspectTemplate、expand、instantiate 处理模板、绑定与改名。不要单独编译 |
| theories | 对象系统及其 DML 程序。两个一阶签名各自提供项操作与原子式操作，复用 fol.delta |
| examples、std | 可运行的实验与可替换的普通标准库系统 |
| tests/test.py | Python 启动独立进程，检查状态码、诊断、独立闭合性扫描和导出结果。tests/legacy 保存历史对照 |

## 限定名与语言归属

Runtime::language 在 scoped 声明登记时统一限定类别、构造子、对象名和记号对应的构造子。名字表、signature 和 owner 仍使用字符串键。localOps 按语言保存解析表，systemDef 按系统语言切换，块结束后恢复全局表。Tree 的结构比较、规则核验和 system_code 因此都能区分 Left.Eq 与 Right.Eq。手写限定名与自动限定名占用同一个键。导出保留核心名字，未保存记号表或可重放的环境。

## 语言扩张和规则范围

Runtime::language 保存 scoped 文法块的词元。扩张时在新前缀下重放祖先产生式，再处理新增声明，共用类别包含和绑定检查。languageParent 与系统继承的 parent 独立。多层扩张会复制文法，当前没有共享存储。

src/imports.inc 在 Runtime 内实现 importRule 和 changeLanguage。导出时扩张语言多一个 Extends 节点。普通规则保持五字段，引入规则追加第六字段 Preserve 或 Reinstantiate，记录源语言、目标语言、源系统和源规则。Preserve 的条件保留原语言树，check 在源语言重新检查实参及类别包含，再用换回前缀的实参执行条件。前提和结论始终在目标系统核验。导出仍需外部源语言环境才能重放。

## 默认模式的证据路径

src/proofs.inc 处理对象引用、形参、侧条件。默认模式由 Parser::metaName 读取带 $ 的声明。syntax 仅把 $ 名字解析为形参或 expr，裸名按对象文法处理。匹配和替换保留 $ 前缀。--v06 复原双括号和裸形参，--legacy 运行 0.5。object 调用 sortOf 检查语言归属与类别。拼接保留原树，不扫描自由变量。axiom 展开成无前提、无条件的 Rule。规则的前提和结论直接是原语言树，Derive 只限制结论。旧接口的 Judgment 节点只在 --legacy 中出现。

src/lines.inc 把 proof 解析为有序行。replay 匹配结论和有序前提，并将推得的实参、显式补参和子记录交给 Runtime::check 复核。保存的 Script 保留引用来源，内部记录仍为 Step。子证明可能被复制并重复核验，较深的证明受资源限制。模板登记时只检查语法、名字、类别和引用等静态要求，实例化时再核验。引用直接父系统的已核验证明会重标并复核全部节点。

condition 属于声明系统。私有辅助计算用源码不能拼写的内部名字链接，linkBody 限制调用范围。where 执行时信任通用求值器，不保证终止。Translation 的 map 使用同一求值器，不能从条件调用。lastRule 只读记录的末步标签。输出数词或公式不构成目标证明。system_code 仍按名收集依赖，不能充当独立重放包。

## 当前理论库

theories 下的系统都用分行证明语法。FOL 共享规则，两种语言分别在 theories/checks 中实现无捕获代入和自由出现检查。Post 的 Has、Ready 和 Hoare 的 Triple、Entails 都是各自对象语言的构造子。推导的根类别统一为各自的 Claim。赋值、循环和后果规则都在 DML 中定义，运行时无需理解程序状态。

tests/legacy/v05 保留原来的八个文件。回归比较五套导出系统的 69 条规则，忽略旧 Th 包装和名称格式，保留参数、前提、条件调用和结论。条件实现的语义由额外的实例覆盖。

## 0.5 兼容模式的推导路径

下文的 ZF、TT、Fold 与手写 Step 均使用 --legacy。

以 tests/legacy/v05/zf.delta 的 Ext 为例。

1. sets.delta 注册 Name、Term、Fm 以及有固定元数的句法构造子。类别包含由 supers 表达。记号表给出解析规则。binder 声明还记录绑定位置供模板使用。
2. fol.delta 声明 Th 判断、经典一阶推理规则和侧条件用的函数。ZF 继承 FOL 的语言、判断与规则，增加自己的规则。当前继承复制规则树，parent 单独记录继承边。
3. Parser 把连续全称量词嵌套成 Forall 树，resolve 区分形参和带 @ 的对象名字，展开已注册的缩写。sortOf 检查构造子所属范围、元数、参数类别和判断根。普通表达式求值仍可构造未检查的树。
4. 调用 infer(ZF,Step(ZF,Ext,Args,From)) 时，check 找到同名规则，验证系统标签、实参数量、类别和前提数。Ext 无参数和前提，直接得到结论。
5. 一般规则还要依次递归检查每份前提，将所得判断与实例化的前提模板作结构比较，再在参数环境里执行 where。全部通过后实例化结论。check 的三参数用户接口再与期望目标比较。结构替换本身不做 α 换名，规则作者须明确对象语言的代换条件。

若改动使 Ext 出现问题，先检查解析后的树，再检查对象名与形参的解析，最后检查系统继承与 sortOf。若仅 Replacement 失败，优先看 tests/zf.delta 的副本参数和 fol.delta 的 instance。

## Translation 的三条现有路径

### 同语言包含

tests/zf.delta 的 Include.go 调用 lift。运行时先检查源推导，再沿 parent 确认目标是相同系统或后继，递归修改推导节点的系统标签，最后在目标中重验并比较结论。不能用它在任意两个结构相似的系统间转换。

### 跨语言推导

examples/tt.delta 自带两个小系统。Erase.F 转换类型，Erase.C 转换上下文，Erase.go 按源证明最后一条规则递归构造目标证明。脚本核验一个闭项的源推导、译后判断和一次全称概括。这里的 FOL 是该文件自带的片段，与 theories/fol.delta 的完整示例分进程使用。没有证明 Erase 对每个源证明都正确。

### 分行证明的展开与显示

src/lines.inc 的 premiseRef 把嵌套规则按从内到外的顺序放入 Script.lines。written 将用户行号映射到展开后的下标。内层参数只从有序前提匹配，不能确定时拒绝。replay 对所有行执行相同检查，包括条件与模式实例。--brief 只影响成功后的输出。

translateBlock 从已登记映射读取返回类，核对端点和输出树。observe 在一次执行中保留用于显示的参数，证明参数显示其限定名与结论。surface 从运算符表恢复记号，嵌套运算加括号。显示文本不参与核验，也不还原缩写。

### 将翻译结果交给证明

src/proofs.inc 的 expressionDef 在当前语法中识别 `expr $x : T = translate Group.map(...);`，核对目标语言，经 src/lines.inc 的 observe 执行映射，再检查构造子归属与结果类。只向表达式表写入对象树。证明表仍由独立的核验路径维护。[经典逻辑示例](theories/classical/README.md) 的归纳条件写在一阶前件内，C++ 没有内置这些原则。

### 翻译程序自身

按顺序加载 std/hoare.delta、examples/fold.delta。跟踪以下中间结果。

| 阶段 | 结果或核验 |
|---|---|
| Double.word | 输入两个 Dot，返回包住 Nil 的四个 Bar。此调用操作词 |
| reify(Double.word) | 读取已登记函数树并携带按名字收集的依赖 |
| DMLToH.compile | 检查函数头、分支、递归调用对象和参数，接受受限的一元递归形状，生成 Fold(Put(Put(Keep))) |
| Hoare | Identity、Two、Induction 构成一棵证书，其目标为 TotalEven(program) |

这里的 Hoare 是专用 Fold 演算。TotalEven 是它定义的判断。没有通用前后条件逻辑、完整 DML 执行语义或编译保真证明。更改脚本时，区分“产生奇数个 Bar 导致旧证书不匹配”和“编译器无法识别程序形状”。

## 表示与信任边界

求值器按标签查找函数。add 和 function 在登记时双向检查完整名字，避免后续函数把侧条件里的已声明构造子解释为调用。判断也适用此检查。未登记的普通树标签仍可能受后续声明影响。

- Tree 没有不可伪造的证明类型。Proof 形参只检查 Step 标签。Code 也可手工构造。进入正式结论要靠实际核验。
- endpoints 是元数据。translation 中的函数没有自动生成的前置条件、后置条件或终止义务。
- bundle 与 deps 遍历标签收集函数。可能误收同名符号，不能保证语言环境、缩写环境、系统引用和程序版本全都被封闭。system_code 包含展开规则，不保留所有源码记号或 parent 边。两份导出相同只说明当前观察到的表示相同。
- 在 0.5 中，解析、声明加载、模板展开、求值和核验都可能影响实际结果。不能声称 C++ 代码已经形式验证。对用户意图的保真还涉及词法、括号、作用域和模板实现。
- 默认 fuel 为 100000，多个文件共享余量。Frame 限制部分调用深度，解析器另有树高和运算链限制。预算不等于完备的时间或内存隔离，只运行可信本地输入。

## 复现故障

从 make test 的第一个失败标题进入 tests/test.py，查看脚本拼接顺序、预期退出码与诊断子串。将复现片段与其所需文件按原顺序交给 delta。新旧 ZFCI 对照实际使用相同的当前签名和 fol.delta，分别替换 zf.delta 与 tests/legacy/zf03.delta。修改导出结构时先定位差异，避免同时覆盖两个对照文件。
