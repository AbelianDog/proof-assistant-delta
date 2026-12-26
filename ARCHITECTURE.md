# Delta 0.30.0 实现地图

## 文件与名字解析

[src/modules.inc](src/modules.inc) 先用 discover 按规范路径遍历整个依赖图。loading 保存活动路径，loadedFiles 记录已完成的文件，moduleFiles 检查重名，orderedFiles 保存依赖优先的执行顺序。每个文件只词法分析一次。导入深度达到 128 的资源限制时报告 Incomplete。

loadModules 在运行每份脚本前设置当前模块与直接依赖。Parser 的 declaration 和 reference 分别处理声明和引用，保留规则标签、文法内部名字和局部形参。命名模块中语言采用 scoped 的记号表。检查限定名时沿名字前缀判断私有性，自动选择翻译时也检查可见性。表达式环境在命名模块边界保存和恢复。

进入原核验器的仍然是具体系统和证明。路径不进入系统名或 ProgramV1，模块名会进入限定名。移动文件并保持声明不变时，数学对象的名字不变。private 限制源码中的名字解析，不能隐藏公开定义经反射带出的依赖。匿名文件仍共用全局环境。

## 行内翻译的信任边界

[inline.inc](src/inline.inc) 的 inlineObject 只在现代 expr 和证明的表达式位置启用 Parser 的 sourceOps。每对翻译括号保存外层运算符表，按源语言读完实参后恢复。对于 `S[[e]]`，readings 先固定源系统 S，将它传作 e 的目标系统。证明位置传入确切系统名，独立 expr 只按目标语言过滤。候选来自已声明的直接翻译。readings 从子式向外按声明的类别生成候选，保留歧义见证。selectReading 再按所在位置筛选。只有整式选定唯一方案后，syntax 才会遇到解析器内部的 `#inline:` 标记，由 runInline 将已检查的实参通过局部环境传给原求值器。

输入和输出均按对应语言复查，展开后的目标树照常检查高度、类别和推导。两个系统共享语言时可以共用表达式，证明的归属仍由原有核验器检查。程序可以耗尽预算，返回 Incomplete。原始文法、缩写定义与系统规则不启用这个入口。保存的证明记录只有展开后的对象，无法从中还原调用源码。

## 带参数的结构翻译

Parser 在读完双括号并恢复目标运算符表后读取实参。readings 分别在源、目标语境中构造候选，匹配 templateFolds 中的签名。普通 functions 不接收这一后缀。选定入口后，applyFold 仅沿源树的同类孩子递归，目标参数保持不变。异类孩子沿用已有普通 fold。每个分支和 expr 模板共用 fillTemplate，按参数表检查、避开名字冲突并代入，最终目标表达式仍过 sortOf 和原证明检查。

模板入口单独保存分支及其参数表，未纳入 ProgramV1。现阶段不能用程序引用研究这类入口本身。旧 fold 的编译和引用格式保持原样。

## 证明行的展开与核验

contextOf 同步遍历两棵已实例化的树，只产生参数候选。它不解释绑定或等号。argumentsOf 将候选与显式参数一同交给匹配和类型检查。模板参数先检查类别，原始规则参数由 checkStep 检查。

replay 保持同行号的证明记录与已核验结论一一对应。同系统中 checkStep 可以直接比较前提的已知结论，每个新步骤仍核验侧条件。带前提模板的输入已在调用处逐一匹配。跨系统重新标记后递归核验。proofDef 保存具体证明之前再由 check 从根递归检查整份记录。复制证明前 chargeProof 按展开的步骤数扣预算，包括未用于最终结论的分支。记录仍是树，预算消耗与旧版不同。

## 带前提的证明模板

src/lines.inc 在 Script 中记录前提行数。解析时限制引用方向和直接父系统关系。调用时 replay 先匹配目标和有序前提，再将已有证明记录填入模板开头，逐行核验实例。带前提的父模板在调用系统中重放，使子系统的证明可作为输入。封闭的父证明仍按原机制迁移。模板名不会成为新的规则，Translation 读取展开后的证明树。

## 程序入口与受限编码

Delta.Syntax 是内建源端点，无公理和推导规则。programReference 从当前声明构造 ProgramV1。entry 只选择该包 Dependencies 中的公开方法，返回 Code(EntryV1(限定名),原包)。验证时重新构造同一入口和包，再逐项对照目标编码。

[Study](theories/classical/pa/study.delta) 读取 Cases 构造见证。[两个模板](theories/classical/pa/fold-proofs.delta)仍逐行经过原有核验路径。见证构造器的错误可由 Folds.equation 拒绝。C++ 无 CPL 专用代码。

## 结构表示和具体执行记录

[内部化机制](docs/translation/INTERNALIZATION.md)沿用 ProgramV1，执行记录的外层为 ExecutionV1。observe 将已求得的对象参数交给原有 eval。只有请求记录时才传入收集子调用的容器。新函数帧先核验参数，再收集匹配对象和所选分支的内部调用。返回值类型通过检查后，recordCall 才追加记录。参数求值产生的调用归入当时正在求值的调用者。失败时不会登记部分输出。

structuralPatterns 静态检查直接构造子、变长列表和后备模板是否能区分。packStructure 与 checkStructure 直接遍历有序树。固定元数优先，随后是同标签的变长列表，再用通用节点保存标签和孩子列表。没有可用分支时拒绝。目标项仍通过 sortOf。核对执行记录需要再次运行程序。审阅理论只使用普通 DML 推导规则和侧条件，目标推导不调用原映射。

## 从运行时映射到目标项

[src/internalization.inc](src/internalization.inc) 中的 program 从 functions 的实际定义出发，沿调用收集表达式映射、辅助计算、缩写和端点。端点提供语言、规则与条件声明，条件实现也加入待访问集合。每份函数只收集一次。Macro 额外保存声明的结果类别供 ProgramV1 使用。旧 reify 与 system_code 的树形保持不变。

二进制路径的 writeProgram 遍历有序树，packBits 通过用户声明的线性模板生成对象项，累积项高并在超限时中止。checkEncoding 使用 sortOf、readBits 和 readProgram 验证合式性及逆向读取，成功后才写 expressions。仅引用程序时不调用求值器执行待研究的映射，不创建证明记录。程序表示和可逆性论证见 [ProgramV1](docs/translation/INTERNALIZATION.md)。

## 读取系统定义

system_code、reify、program 和 entry 的返回值作为元层实参直接传入。内核不保存可命名的元层查询结果。verify 只接受编码对照，源定义或依赖发生变化时须重新通过核验。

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

K 的 P 是名字，IPC 的 P(0) 是带数字叶子的构造子。

## 前缀证明项

src/terms.inc 从目标向下按前提数读取证明，按后序生成普通 Line。每次调用用新鲜的内部孔位替换形参，外围模式形参保持刚性。合一按构造子和有序子树进行，绑定前检查循环。所有约束收集后，未确定的孔位可采用目标中唯一符合其声明类别约束的叶子。求解和展开消耗预算。最后检查类别并交给 replay。证明模式在具体使用时重放，侧条件仍由原规则检查。proofmap 读取展开后的行。

## 混合记号

Parser::production 按首记号保存构造子和每个参数后的分隔记号。primary 按顺序读取各参数并直接构造普通树。expr 在遇到下一段起始记号时停止中缀解析。surface 按同一表还原记号。后续的类别检查、翻译和推导核验使用原有构造子接口。

## 标识符类别与引用

openNames 保存每个句法范畴允许的类别集合。空字符串沿用裸 identifier 的小写起首规则。syntax 在当前语言中对未知对象叶子调用 implicitName，唯一匹配的 ident:: 范畴与 symbol 共用 registerName，refreshLanguage 更新已登记系统，新系统在完成声明时同步语言。nameTests 按 ASCII 拼写筛选，category 仍只查询 names 和 series。不同类别的范围可交叠。名字登记时检查同一命名空间的标识符、构造子、缩写与记号。直接匹配 lastRule 时保留原规则标签，即使存在同名对象。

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
| tests/test.py | 独立进程检查退出码、诊断、导出规则和编码结果。 |

## 限定名与语言归属

Runtime::language 在 scoped 声明登记时统一限定类别、构造子、对象名和记号对应的构造子。名字表、signature 和 owner 仍使用字符串键。localOps 按语言保存解析表，systemDef 按系统语言切换，块结束后恢复全局表。Tree 的结构比较、规则核验和 system_code 因此都能区分 Left.Eq 与 Right.Eq。手写限定名与自动限定名占用同一个键。导出保留核心名字，未保存记号表或可重放的环境。

## 语言扩张和规则范围

Runtime::language 保存 scoped 文法块的词元。扩张时在新前缀下重放祖先产生式，再处理新增声明，共用类别包含和绑定检查。languageParent 与系统继承的 parent 独立。多层扩张会复制文法，当前没有共享存储。

src/imports.inc 在 Runtime 内实现 importRule 和 changeLanguage。导出时扩张语言多一个 Extends 节点。普通规则保持五字段，引入规则追加第六字段 Preserve 或 Reinstantiate，记录源语言、目标语言、源系统和源规则。Preserve 的条件保留原语言树，check 在源语言重新检查实参及类别包含，再用换回前缀的实参执行条件。前提和结论始终在目标系统核验。导出仍需外部源语言环境才能重放。

## 证据路径

src/proofs.inc 处理对象引用、形参、侧条件。由 Parser::metaName 读取带 $ 的声明。syntax 仅把 $ 名字解析为形参或 expr，裸名按对象文法处理。匹配和替换保留 $ 前缀。object 调用 sortOf 检查语言归属与类别。拼接保留原树，不扫描自由变量。axiom 展开成无前提、无条件的 Rule。规则的前提和结论直接是原语言树，Derive 只限制结论。

src/lines.inc 把 proof 解析为有序行。replay 匹配结论和有序前提，并将推得的实参、显式补参和子记录交给 Runtime::check 复核。保存的 Script 保留引用来源，内部记录仍为 Step。子证明可能被复制并重复核验，较深的证明受资源限制。模板登记时只检查语法、名字、类别和引用等静态要求，实例化时再核验。引用直接父系统的已核验证明会重标并复核全部节点。

condition 属于声明系统。私有辅助计算用源码不能拼写的内部名字链接，linkBody 限制调用范围。where 执行时信任通用求值器，不保证终止。Translation 的 map 使用同一求值器，不能从条件调用。lastRule 只读记录的末步标签。输出数词或公式不构成目标证明。system_code 仍按名收集依赖，不能充当独立重放包。

## 当前理论库

theories 下的系统都用分行证明语法。FOL 共享规则，两种语言分别在 theories/checks 中实现无捕获代入和自由出现检查。Post 的 Has、Ready 和 Hoare 的 Triple、Entails 都是各自对象语言的构造子。推导的根类别统一为各自的 Claim。赋值、循环和后果规则都在 DML 中定义，运行时无需理解程序状态。

测试对照五套系统完整导出的固定摘要，并独立运行侧条件和证明实例。PA 译文与 tests/fixtures/pa-term.txt 中的具体算术项对照。

## 验证边界

解析器、展开器、通用求值器和核验器均可能影响结果。C++ 实现没有经过形式验证。核验通过也不保证用户的定义表达了预期数学含义。

运行 make test，根据失败标题在 tests/test.py 中查找脚本的加载顺序、预算、退出码和预期诊断。
