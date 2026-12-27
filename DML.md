# DML 0.35.3 使用手册

[入门教程](textbook/Delta.pdf) · [示例源码](textbook/lessons)

[Q 不完备性示例](theories/godel/README.md)演示如何用 simp 核验具体算术等式，用 proof schema 和前缀证明项组合 ZFC 推导。核验带前件的定理只保证整条蕴涵成立。

## 文件和执行

`delta [--fuel=N] file.delta ...` 读取 UTF-8 无 BOM 文件。命令行选项适用于整次运行，所有文件共用预算。没有文件导入时按命令行顺序执行。`//` 注释到行末。名字区分大小写。声明块后不写分号，块内的表达式语句和证明行以英文分号结束。退出码 0 表示成功，1 表示失败，2 表示资源不足。默认预算 100000，另有深度限制。只运行可信输入。

## 文件导入和命名空间

把以下内容保存为项目根目录的 `demo.delta`，运行 `./delta demo.delta`。也可直接运行[第十九课](textbook/lessons/19.delta)。

```delta
import "textbook/lessons/modules/left.delta";
import "textbook/lessons/modules/right.delta";
print Left.S.Result;
print Right.S.Result;
```

两份文件都声明了语言 L、系统 S 和证明 Result。最后两行分别打印 `Left.L.P` 和 `Right.L.Q`。Left 和 Right 来自文件首行的 module 声明。文件改名只需要改导入路径。

### 依赖与执行顺序

- 可选的 `module Left;` 必须在最前面。模块名为大写字母起首的单个名字，保留名 Delta 不可使用。一个命名模块对应一个文件。模块成员不能与本模块或直接导入的模块同名。不同文件不能声明同一个模块。
- 文件头可以连续写 `import "相对路径";`。相对路径以写下 import 的文件所在目录为准。推荐用正斜线。路径需要写出扩展名。系统块内的 `import S R as Local;` 仍然只迁移一条规则。
- 按书写顺序先运行各依赖，再运行本文件。依赖通过规范路径去重。即使两个分支都引入同一文件，里面的证明和 print 也只执行一次。遇到循环依赖会列出路径链。文件导入会执行脚本，请只加载可信文件。
- 不声明 module 的文件沿用共享环境，可直接组合现有项目。例如 [SKI 入口](theories/samples/ski/main.delta)。命名模块的名字须直接导入才能使用，不隐式转导出。

### 哪些名字可以引用

[Left 的源码](textbook/lessons/modules/left.delta)里，`language L` 自动采用 scoped 规则，文法内部写 F 和 P，文法外引用类别写 `L.F`。在别的文件里写 `Left.L.F`。在 S 的证明中仍可按当前语言直接写 P。

| 声明 | 模块内 | 导入后 |
|---|---|---|
| 语言和类别 | `L.F` | `Left.L.F` |
| 系统 | `S` | `Left.S` |
| 证明 | `S.Result` | `Left.S.Result` |
| 翻译及其入口 | `T.f` | `Left.T.f` |
| 源系统引用 | `S[[P]]` | `Left.S[[P]]` |

语言、系统、证明、证明策略、规则集、翻译、缩写和表示声明默认公开。前置 `private` 限制外部按名访问，例如 `private proof First in S`。私有翻译不参与外部自动选择。公开声明仍能依赖私有声明，反射得到的证明或程序可能包含依赖的内容。命名模块中的 expr 与表达式模板仅在本文件有效。

命名模块 Client 在导入的系统 Left.S 上新写证明 Check 时，完整名字为 `Client.Left.S.Check`。无模块名的入口文件按原有惯例产生 `Left.S.Check`。同一个证明不能重复声明。模块名与证明所属的系统是两回事，引用另一个系统的证明仍须满足原有检查。

目前不提供导入别名、通配打开和包搜索。命名模块的语言需要显式写出类别所属的语言。给旧脚本添加 module 前，先把类别引用改成 scoped 写法。

## 按需声明标识符和符号

在规则、证明、expr 等对象表达式中，遇到未登记的裸名字，按当前语言的 ident:: 类别查找匹配的范畴。同一范畴匹配多个分支只算一次。唯一匹配时立即登记，后续 system_code 和语言扩张均可看到。多个范畴匹配时报 ambiguous identifier，请在首次使用前用 symbol 指定归属。即使 expr 写了结果类型也遵守此规则。已占用的名字不能重复登记。程序模式和一般计算不会触发推断。

```delta
language Prop { Fm ::= ident::BigLetter | Fm "->" Fm as Imp right 20; }
expr $A : Fm = A -> A;
print $A;
```

这里 A 自动登记为 Fm。美元号后的元变量可以用大小写字母起首，区分大小写，不能包含句点。

[第八课](textbook/lessons/08.delta) 可以单独运行。语言中先声明开放的位置，具体名字在使用前用顶层 symbol 登记。

```dml
language Logic {
    Var ::= identifier;
    Term ::= Var;
    Fm ::= Bottom;
    symbol Constant : Term;
    symbol Function(Term*) : Term;
    symbol Predicate(Term*) : Fm;
}
symbol x, y : Var;
symbol Zero : Constant;
symbol Next : Function(1);
symbol Prove : Predicate(1);
symbol R : Predicate(2);
expr $p : Fm = R(Next(x),Zero);
```

- 裸 identifier 允许补充小写开头的对象名。identifier(x,y) 仅列举已有名，indexed(x) 提供编号系列。裸 identifier 继续要求显式登记。
- 族写在相关类别之后。Term* 表示由具体声明给出参数个数，每个位置接受 Term。元数为非负整数，声明后固定。无参数族如 Constant 直接取名。构造子以大写字母开头。族名由语言作者选择。
- symbol 在当前进程的后续文件中有效，可写在 system 之前或之后。对于 scoped 语言 L，写 `symbol x : L.Var;` 或 `symbol R : L.Predicate(2);`。派生语言继承文法和扩张时已有的标识符，后续登记各自独立。符号族的具体构造子仍须各自登记。尚不支持 proof 内局部声明。
- symbol 增加的名字保留在树中，不附加公理。abbr 给已有表达式起简写，使用时展开。原始谓词可作为公式的构造子，目前不能把谓词头单独传给证明模板。

### 限定标识符的拼写

```dml
language Letters {
    Atom ::= p | q | ident::BigLetter;
    Name ::= ident::BigLetter | ident::Capitalized;
}
symbol P, Q : Atom;
symbol X, Alice : Name;
```

p 和 q 已可使用。P 和 Q 必须先由 symbol 登记。用 `|` 合并多个分支，或用 `Atom += ident::BigWord;` 追加类别。一个名字只需符合其中一项。完整证明见[第十课](textbook/lessons/10.delta)。

| 分支 | ASCII 拼写 | 示例 |
|---|---|---|
| `ident::SmallLetter` | 一个小写字母 | x |
| `ident::BigLetter` | 一个大写字母 | P |
| `ident::SmallWord` | 一个或多个小写字母 | x、alpha |
| `ident::BigWord` | 一个或多个大写字母 | P、PA |
| `ident::Capitalized` | 一个大写字母后接至少一个小写字母 | Alice |
| `ident::Any` | 字母起首，后接任意个字母、数字或下划线 | X_12 |

true 和 false 保留。已声明的范畴名作为分支表示包含。其他小写起首的普通名字可直接列举。大写 P 单独作分支仍是构造子，要列举固定的大写标识符用 `identifier(P)`。identifier、identifier(x,y) 和 indexed(x) 仍可用。

范围重叠不冲突，但同一命名空间内具体名字只能登记一次。上例再写 `symbol P : Name;` 会报 overlapping identifier。用 scoped 让独立语言复用名字。扩张时已登记的标识符会被继承，旧脚本若在扩张后重复登记同一名字需删去重复声明。system_code 同时保留类别限制和实际声明。

### 名字的尾缀与编号

```delta
language Letters {
    Name ::= ident::SmallLetter [nat];
    Formula ::= Atom(nat) | Named(Name);
}
symbol x, x1 : Name;
expr $a : Formula = Named(x1);
expr $b : Formula = Atom(1);
```

`[nat]` 允许名字带一串十进制数字，也允许不带。x1 是一个完整名字，唯一匹配时可自动登记，x01 与 x1 不同。与之相对，Atom(1) 的参数 1 是独立的句法对象。编号用 0 或无前导零的十进制数字串表示，长度不受机器整数位数限制。对象系统没有因此得到算术公理或归纳规则。

nat 可直接作参数类别，也可以用 `Index ::= nat;` 包含它。可写 `expr $i : nat = 1729;`，在模式中直接匹配 0 或用元变量取得编号。[完整翻译示例](examples/language/indices.delta)演示了读取和重新构造。当前模式保留 nat 作为类别名。

## 语言与表达式

```dml
language Sets scoped {
    Name ::= ident::SmallLetter [nat];
    Term ::= Name;
    Fm ::= Term "∈" Term as In non 60
         | "∀" Name Fm as All binder;
}
symbol x, y : Sets.Name;
expr $x : Sets.Name = y;
expr $p : Sets.Fm = x ∈ y;
expr $q : Sets.Fm = ∀x, x ∈ y;
expr $built : Sets.Fm = ∀x, $p;
print $q;
print $built;
```

- `identifier(a,b)` 枚举精确名字，`indexed(x,y)` 还允许数字后缀。类别用 `|` 组合，用 `+=` 追加生成式。已声明类别作为分支表示包含，例如 Name 可以直接作为 Term。构造子大写起首。递归可引用当前类别，禁止类别包含环。
- `as` 后给出核心构造子名。前缀 prefix，中缀 left、right 或 non，优先级 1 至 999，大者结合更紧。binder 声明名字和体，连续名字后写逗号，右侧尽量延伸。括号可改变分组。
- scoped 语言使用限定类别名。其文法块内写本地名，在对应的规则、证明和 expr 中可写本地构造子与本地记号。非 scoped 语言的类别及记号全局共享。
- `expr $p : Fm = x ∈ y;` 保存已检查的表达式。元变量声明和使用都写 $ 前缀，后接小写字母开头的简单名字。局部形参优先于同名 expr。x 与 $x 可以同时存在。示例中 $q 和 $built 都输出 `Sets.All(@Sets.x, Sets.In(@Sets.x, @Sets.y))`。普通拼接不改名。
- abbr 按声明的 binder 避开捕获。缩写无环，不能调用程序。

## 混合记号

```delta
language Commands {
    Assertion ::= P | Q;
    Command ::= Skip | "if" Assertion "then" Command "else" Command as If;
    Claim ::= "[" Assertion "]" Command "[" Assertion "]" as Triple;
}
expr $T : Claim = [P] if Q then Skip else Skip [P];
print $T;
```

结果为 `Triple(P, If(Q, Skip, Skip), P)`。首记号是单词、单个 Unicode 符号或左方括号。其后交替写参数范畴和带引号的分隔记号，至少有一个分隔记号，可用分隔记号或范畴结束。分隔记号可用单词、单个 Unicode 符号、方括号、逗号或冒号。首记号必须唯一。方括号可兼作分隔与起始，其他分隔记号不能兼作运算符。

每个位置读取一个完整表达式。没有结尾记号时，末项尽量向右读，需要提前结束时给整个结构加圆括号。构造子按位置检查参数，原有构造子调用仍可使用。混合记号不引入绑定规则。见 [Hoare 证明](examples/proofs/hoare-programs.delta)。

## 公理和规则

[第一课](textbook/lessons/01.delta) 给出完整文件。`system S using L { ... }` 中可以首先写 `derive Fm;`，使公理和规则结论必须属于 Fm 或其子类。省略时允许本语言任何合式表达式。参数和前提不受 derive 限制。没有独立的 judgment 层。

```dml
language L { T ::= A | B; }
system Choice using L {
    condition allowed($x:T) { eq($x,A) }
    rule Pick($x:T) {
        where allowed($x);
        conclude B;
    }
}
proof Example in Choice : B {
    1. B by Pick with $x := A;
}
```

- `axiom Start: A;` 和 `axiom Id($a:Fm): $a → $a;` 分别声明公理和公理模式。两者都禁止 premise 和 where。
- `rule R($a:T,$b:T) { ... }` 的参数表不可省略，无参数写 ()。依次写零或多条 premise、零或多条 where、恰好一条 conclude。条件必须先在系统中声明。零前提规则也可有条件。

## 自定义证明策略

把反复出现的证明步骤命名。下面的策略接收一个前件和一个蕴含式，把它们排成 MP 所需的顺序。追加到 textbook/lessons/01.delta 即可运行。

```delta
tactic Apply in S { exact MP 2 1; }
proof Again in S : Q {
    1. P → Q by Link;
    2. P by Given;
    3. Q by tactic Apply from 2,1;
}
```

数字按 from 列表从 1 编号。这里 2 指第 1 行，1 指第 2 行。引用缺失的输入会报错。整条证明也可写成 `proof Short in S : Q := tactic ApplyAll;`，需先声明 `tactic ApplyAll in S { exact MP Link Given; }`。

分支以分号结束，按书写顺序尝试，首个核验成功的候选结束调用。

- 可在分支前加 `match $a → $a =>`。同名变量要求子树相同，`_` 匹配任意子树。模式使用原始构造子及其记号，匹配结果只筛选分支。
- `exact` 后写前缀证明项，可用括号分组和 `proof 系统.引理`。参数由合一确定。
- `use Apply;` 将目标和前行原样交给同系统中已声明的策略。不能递归。
- `auto using (MP, Link, Given);` 限定搜索范围，调用处传入的前行自动加入候选。

支持具体证明和证明模式。可声明 private tactic。同名原始规则 tactic 优先。候选失败后继续下一分支，资源耗尽立即中断。全部失败且尝试过搜索时报告 Incomplete，否则报告无成功分支。下节的 .prf 也可保存和重放策略选出的证明项。完整例子见 [PA 策略](examples/proofs/pa-tactics.delta)。

## 在证明模式里使用自动化

下面是 [DoubleStep](theories/classical/pa/separation.delta) 的完整证明模式。Twice 表示二乘以参数。第一步用乘法后继公理，再化简加法。

```delta
proof schema DoubleStep($t:Term) in PA : Twice(S($t)) = S(S(Twice($t))) :=
    simp via proof FOL.Backward using (MulSucc, AddSucc, AddZero) close Refl;
```

auto、simp 和 tactic 都在声明时生成普通模板行。外层 $t 不能由搜索擅自取成 Zero。检查生成行的类别、结论和前提匹配，实际调用时再重放完整推导，包括被引模板及程序化侧条件。生成成功不保证所有实例都可用。实例被拒绝时不会重新为该实例选择其他策略分支。

## 分派子目标

```delta
tactic TermGraph in PA {
    exact proof PA.Value;
    exact proof PA.Unique;
    apply Gen { TermGraph; }
}
```

见 [PA 图像库](theories/classical/pa/graphs.delta)。面对带全称量词的目标，若前两个分支不能直接证明，第三个分支尝试匹配 Gen 的结论。匹配成功后，策略负责证明 Gen 的唯一前提。最后仍要应用 Gen。对于两个前提可写 `apply proof Graphs.Composition { Representability; Representability; }`。

- 花括号里的项按前提顺序排列，每项后写分号。可填同系统中已定义的策略、本策略名或一个正整数。整数指调用时 from 列表中的位置。
- 先匹配结论。数字项用前行继续确定参数。例如 `apply MP { 1; Solve; }` 从第一个输入的蕴涵式确定前件，再由 Solve 证明前件。给子策略的目标必须已由结论及先前的数字项确定。子策略继承同一组输入。
- 子目标失败会撤销整个分支所加的行，再试后续分支。资源耗尽立即报告 Incomplete。各子目标取第一个成功的推导，不枚举先前已成功子目标的其他证明。

## 递归准入

自动接受目标变成严格子树的直接自调用。若外层构造子不变，也允许各参数保持原样或缩成自己的严格子树，其中至少一处严格缩小。检查的是规则或模式给出的句法形状，覆盖所有自调用。use 和 discharge 只能调用已就绪的其他策略。没有互递归。

其余直接自调用需先提出证明义务。以下片段来自[完整示例](examples/proofs/termination.delta)。

```delta
tactic Solve in S requires $termination via Calls {
    apply Heat { Solve; }
    exact Done;
}
proof PhaseDrop in Phase : $termination := SingleEdge Drop;
verify tactic Solve by proof Phase.PhaseDrop;
```

Heat 把待证的 Cold($x) 变成 Hot($x)，目标大小不变。Calls 是用户给出的 representation，指向理论 Phase。其 wrap 用 WF 包住全部递归边的表示。这里生成的 $termination 是 `WF(One(Edge(Before(V),After(V))))`。策略在验证之前不能调用。verify tactic 要求引用指定系统中已核验的具体证明，其结论与生成目标的句法树完全相同。

该准入依赖所选理论及用户赋予 WF 的含义。Delta 检查具体编码和推导，不判断 WF 是否恰当表达了良基性。资源限制始终生效。

## 命名规则集

要保存一段固定的规则复合，可以写 proof 或 proof schema。要保存如何尝试证明，可以写 tactic。若多处仅重复同一份 using 列表，可以给列表取名。

```delta
ruleset Zeros in PA = (AddZero, MulZero);
ruleset Arithmetic in PA = (ruleset Zeros, AddSucc);

proof Sum in PA : x + Zero = x := auto using Zeros;
proof Product in PA : x × Zero = Zero := auto using Zeros;
proof Combined in PA : (x × Zero) + Zero = Zero :=
    simp via proof FOL.Backward using Zeros close Refl;
```

完整文件见 [pa-rulesets.delta](examples/proofs/pa-rulesets.delta)。前两条证明各选一条公理。第三条证明连续用到两条，回推与收尾由调用者另行指定。

- 声明右侧可以是已有组名或非空列表。成员可写规则名、`proof 系统.证明名`（包括证明模式）及 `ruleset 组名`。只能引用同系统内已声明的组。按原位置展开，声明时重复成员只保留第一次。不能把前行编号存入组中。
- `using Zeros` 引用整组。也可写 `auto using (ruleset Zeros, 1)`，临时加入本证明的第 1 行。策略分支中也能用组名。simp 对展开后的每条依据照常检查。组名不能直接充当证明项。
- 同一限定名不能重复声明规则集。模块导入后用 `using 模块名.组名`，private ruleset 仅在模块内部按名引用。公开组可以封装私有依赖。
- .prf 记录实际使用的步骤。保持展开结果不变时，可以在具名与内联写法之间切换。

## 自动化简

在具体证明和证明模式中，`simp` 尝试把目标化到一条已知规则能直接证明的形状。以下例子在 [pa-simp.delta](examples/proofs/pa-simp.delta) 中可运行。

```delta
proof Product in PA : (x × Zero) + Zero = Zero :=
    simp via proof FOL.Backward using (MulZero, AddZero) close Refl;
```

1. `using` 列出非空的有序改写依据。这里先用 MulZero 把左边的乘积换成 Zero，再用 AddZero 化去加法。
2. `close` 指定零前提规则或证明，负责证明最终的 Zero = Zero。
3. `via` 指定有两个前提的规则或证明模式。第一个前提是这一步用的关系事实，第二个前提是改写后的目标，结论必须是改写前的目标。这里 FOL.Backward 先恢复加法，再恢复乘法。

三个位置均可写规则名，引用证明时写 `proof 系统.名称`。默认化简依据无前提，使用 discharge 时可带前提。结论有两个直接子项，左项须有固定的头符号，右项参数须出现在左项。按从左到右、先子项后父项的次序遍历整个目标。每处按列表顺序选首个会改变该处的匹配，改写后从头遍历。系统的类别、侧条件和回推证明仍须通过检查。

可写在 `:=`、编号行的 `by` 后或 tactic 分支中。已有同名规则 simp 在直接调用处优先。策略中的 simp 将 from 输入转交给 discharge。已选定改写链的收尾或回推失败时整条分支回退。循环、超过 64 步、句法节点预算或其他资源耗尽均报 Incomplete。使用 .prf 重放时会重新生成这条确定的链并核对推导。

## 带前提的改写

在 [PA 示例](examples/proofs/pa-conditional.delta) 中，ZeroFactor 由前提 `$b = Zero` 推出 `$a × $b = Zero`。要化简 `x × (x × Zero)`，先匹配左项得到 $b 为 `x × Zero`。ZeroTest 用 MulZero 证明所需前提，才可把外层乘积改写成 Zero。

```delta
tactic ZeroTest in PA { exact MulZero; }
tactic Reduce in PA {
    simp via proof FOL.Backward using (proof PA.ZeroFactor, AddZero)
        discharge ZeroTest close Refl;
}
```

discharge 后写同系统中已有的策略名。每条依据的前提和右项中的参数都须出现在左项。按同一匹配结果代入，依次证明前提。某个前提未解决或具体改写事实被拒绝时，撤销这次尝试并检查下一条依据。推回原目标仍需 via。这里的代入是元变量的句法代入。对象语言中自由变量、绑定和捕获的处理依赖用户系统自己的规则与侧条件。

## 局部搜索与见证

在 [SelfLaw](use-experience/helloworld.delta) 中，手写证明和自动搜索可并列使用。搜索默认只用当前系统的规则（含公理）和当前证明的先前编号行。

```delta
proof FindSelf in PC: A -> A := auto;
```

也可以把第一课的第三步换成下面一行。using 指定完整候选列表，搜索自行排列前提。

```delta
3. Q by auto using (MP, 1, 2);
```

引用已证引理或模式须显式列出，例如 `proof Again in S: Q := auto using (proof S.Result);`。在模式中搜索时，外层参数是固定的句法变量。已有名为 auto 的规则优先。

在同一次搜索中，已核验的前行可供多个候选使用。若目标或前提与候选结论的固定构造子冲突，会跳过该分支。最终仍核验完整证明。按前缀项节点数从小到大尝试，最多 9 个节点，每个公理、规则、行号、证明引用各计一个。参数使用前缀项的合一和补值机制。候选核验失败会继续尝试。无候选、搜索范围耗尽或资源耗尽返回 Incomplete（退出 2），不能推断不可证。增加 fuel 无法改变节点上限。一般递归侧条件可能先用完预算。

```sh
./delta --prf=self.prf use-experience/helloworld.delta
./delta --check-prf=self.prf use-experience/helloworld.delta
```

三个选项互斥，路径相对当前工作目录，要求 .prf 后缀。

- 不带选项时每次搜索。--prf=FILE 在文件不存在时搜索并创建，已有文件只重放。--save-prf=FILE 强制新建，拒绝覆盖。--check-prf=FILE 要求已有文件，关闭搜索。
- 整次运行共用一份文件，按加载顺序每个最外层自动化调用一条。首行为 Delta.prf 1。每条记录包括证明名、位置、目标、前缀项及竖线后的具体推导树或 Template 模板行。复合步骤中嵌套的 auto 选择附在同一行的 `| auto` 后，分号分隔，减号表示放弃该次搜索。重放会重建子目标并核验记录的候选，不重新枚举。proof: 后跟已授权的限定名。文件需配合原脚本使用。
- 重放时核对目标和候选范围，重新推断参数并重放，比较具体推导。多余、缺失或失效的记录报错，不自动覆盖。修改项目后如需重新搜索，选择新的文件名。验证依据为当前推导的合法性，文件不提供来源认证。
- FOUND 和 REPLAY 显示选中的项，--brief 隐藏这些消息。所有输入通过后才创建文件，以最终退出状态判断写入结果。

## 前缀证明项

在 [SelfLaw](use-experience/helloworld.delta) 中，MP 先接收前件的证明，再接收蕴含的证明。下面三种写法可以放在同一个 PC 系统后面。

```delta
proof Short in PC: A -> A := MP PC1 (MP PC1 PC2);
proof schema Identity($X:Fm) in PC: $X -> $X := MP PC1 MP PC1 PC2;
proof Example in PC: (A -> B) -> (A -> B) := proof PC.Identity;
```

- 每个规则名后依次写足其前提需要的子证明。零前提公理直接写名字。圆括号包住一个完整子证明，省略后仍按前提数量分组。规则名与 proof、rule 冲突时用 `rule 名字`。
- 引用已有证明或模式写 `proof 系统.名字`，带前提模式后依次写子证明。模式按具体调用重放，条件失败则该实例失败。跨系统引用沿用分行证明限制。
- 在编号行里写 `by (MP Link 1);` 可把前行当作叶子。这个例子沿用第一课的 S，先用 Link 证明蕴含，再提供第 1 行的前件。只有手写的行占用行号。
- 每次使用规则都会重新分配待定参数。目标和各条前提一起限制参数。外围的模式参数保持原样。若仍有自由参数，尝试目标中唯一符合其类别约束的不同叶子。Short 中 PC1 有一个自由参数，目标仅有 A，故用 A 补齐。存在多个选择或没有选择时需显式给出值。检查失败不会尝试其他赋值。
- 显式绑定紧跟相应规则或证明名，多个绑定用逗号分隔。例如 `MP (PC1 with $B := A) (MP PC1 PC2)` 可证明 `(A -> B) -> (A -> B)`。需要 via context 时使用普通编号行。

## 分行证明

`proof 名字 in 系统 : 目标 { ... }` 至少有一行。行号从 1 连续递增。

| 行尾 | 含义 |
|---|---|
| `by Start;` | 使用零前提规则或公理 |
| `by MP from 1,2;` | 依次引用较早两行，可写 by rule MP |
| `by R from 1 with $x := $a, $y := $b;` | 在匹配之外提供参数，必须与结论和前提一致 |
| `by proof S.Name;` | 引用本系统或直接父系统已核验的证明 |
| `by proof H.Id(P);` | 实例化此前的证明模板 |

当一行只为下一次推导提供前提，可以在 from 中直接写规则应用。例如有第 1 行 `C ⇒ (A ∧ (B ∧ D))`，则 `2. C ⇒ B by Left from Right(1);` 先取右项，再取其中的左项。也可以写 `by Apply from Apply(7,5),3`。括号中依次列出前提，顺序与规则声明相同。

行内规则的全部参数必须仅由前提确定。不能确定时，另写一行，给出结论和必要的 with 参数。行内应用照常检查侧条件，不占用可见行号。模板中也要求在展开前能根据已有行的句法匹配。引用已有证明仍用单独的 by proof 行。

程序先匹配结论，再逐个匹配前提，重复参数要求结构相同。没有搜索或自动补全缺失前提。核验后比较末行与标题。`print S.Name;` 显示具体证明的结论。

`proof schema Id($a:Fm) in H : $a → $a { ... }` 定义有限模板。保存时检查语法、类别、引用及行次等，使用时按顺序代入具体表达式并核验。未使用的模板没有获得一般正确性证书。参见[第三课](textbook/lessons/03.delta)。

### 把几步推理写成可复用的模板

[第九课](textbook/lessons/09.delta)中，Twice 先用前两条输入得到中间结论，再用第三条输入得到目标。

```dml
proof schema Twice($p:Fm,$q:Fm,$r:Fm) in S : $r {
    1. premise $p;
    2. premise $p → $q;
    3. premise $q → $r;
    4. $q by MP from 2,1;
    5. $r by MP from 3,4;
}
```

若第 1–3 行已证明 A、A → B、B → C，可任选一种写法。

```dml
4. C by proof S.Twice from 1,2,3;
4. C by proof S.Twice(A,B,C) from 1,2,3;
4. C by proof S.Twice from 1,2,3 with $q := B;
```

只有 proof schema 可以在开头连续列出编号的 premise。调用时必须按顺序提供全部证明，可用已有行或行内规则。省略位置参数时，先匹配目标，再匹配各前提。无法确定的参数用 with 指定。位置参数和 with 不能混用。

前提是已证明的输入，没有引入或解除临时假设。直接子系统可用自己的证明调用父模板。每次调用都要核验展开的步骤及其侧条件。无前提模板仍按原方式传入全部参数。

### 根据变化的位置填写参数

在普通规则或带前提模板的 with 列表里，可将一项写为 `$p via context($u,$v,$a,$b,slot)`。五个参数都是调用处的对象表达式。依次给出原式、目标式、原子树、替换后的子树和占位表达式。例如从 `x + Zero = x + Zero` 到 `x + Zero = x`，将 `x + Zero` 换成 `x`，得到的参数是 `x + Zero = slot`。

比较从根开始。相同部分原样保留；遇到指定的一对变化，填入占位表达式并停止向下比较；其余位置要求构造子与元数相同，递归比较所有孩子。不能解释的差异报 `unexplained context difference`。两式完全相同时返回原式。没有自动改名或绑定分析。

[逻辑库](theories/classical/pa/logic.delta)的 Forward 用这一写法向 Rewrite 提供公式。候选参数仍受原有类别和侧条件约束。若 slot 与已有变量冲突，可直接调用 Rewrite 并用 with 指定其他变量和完整公式。参见[加法证明](theories/classical/pa/addition.delta)。

## 侧条件

[PA 归纳实例](theories/classical/pa/addition.delta) 展示了如何在一条规则中两次使用同一个代入条件。基础式和后继式都由行内的公式给出。[归纳规则](theories/classical/pa/pa.delta) 检查两者是否从同一公式正确代入得到。归纳原则属于这个系统。

可就地实现，也可在系统内写 `condition even($w:Word);`，在系统外写 `implement Pairs.even { ... }`。实现沿用声明中的形参。缺少实现时依赖它的核验失败。禁止重复实现。完整实例见[第四课](textbook/lessons/04.delta)。

实现体先写可选的 `private tail($t:Word)->Word { ... }` 等私有辅助计算，最后写一个表达式或 match。辅助计算允许返回对象表达式或 Bool。可用 true、false、结构比较 eq、构造子、形参、递归与本条件内的辅助计算。match 按顺序匹配，带 $ 的模式名绑定子树，重复名要求相同，_ 通配，裸名 x 匹配固定对象名。没有分支命中会报错。条件须返回 Bool。没有终止保证。顶层 fn 已移除。

### 例子：Hoare 赋值规则

[Hoare 系统](theories/hoare.delta)把赋值前后的断言放在同一条结论中。符号 ← 属于这个对象语言。以下代码在加载 theories/hoare.delta 后运行。

```dml
symbol x : Var;
proof Increment in Hoare : Triple(S(x) = S(Zero),x ← S(x),x = S(Zero)) {
    1. Triple(S(x) = S(Zero),x ← S(x),x = S(Zero)) by Assignment;
}
```

检查器从后置条件 x = S(Zero) 出发，将 x 换成 S(x)，再与给定的前置条件比较。即使你能用算术证明 x = Zero 与这个前置条件等价，Assignment 本身也只检查句法代入。改变前提要另证蕴涵，再用 Consequence。见[完整示例](examples/proofs/hoare-programs.delta)。

## 系统与语言扩张

`system T extends S` 继承同语言规则和 derive，不能覆盖旧规则。直接引用父系统证明时自动换用目标系统标签并重验。禁止反向、跨语言和跨多级祖先自动引用。

`language Plus extends Base` 要求 Base 为 scoped 语言或其后继。`import S R as Old;` 在扩张系统引入规则，保留源参数范围和原条件。`import S R as Wide reinstantiate;` 按新文法实例化。若原来有条件，须追加 `with(c1,c2)` 指定已声明的目标条件。请直接引入原规则，不可再次转引。见[第六课](textbook/lessons/06.delta)及[条件示例](examples/conditions.delta)。

## 在目标表达式里写源式

[第十七课](textbook/lessons/17.delta)中，Panel 有 On 和 Off，Lamp 有 Green 和 Red。Signal 把前者翻译到后者。以下两处调用都得到 Green。

```delta
expr $lit : Color = Signal.color(On);
proof Check in Lamp : Shows(Panel[[On]]) {
    1. Shows(Green) by Ready;
}
```

- `Panel[[On]]` 中的 Panel 是源系统名。双括号里写一个源表达式。在 `proof ... in Lamp` 中只查从 Panel 到 Lamp 的已声明翻译。即使另一系统也使用 Lights，也不会借用到它的翻译。嵌套时，内层的目标是紧邻的外层源系统。
- 独立 expr 只给出了目标语言和类别。若筛选后仍有多个入口，请改用 `Signal.color(On)` 点名。不会自动沿多个系统搜索路径，也不会自动生成恒等翻译。
- `Signal` 是 translation 名。显式写 `Signal.color(On)` 指定入口，也可给具名入口传多个源语言实参。省略入口名时只考虑公开的一元表达式映射。证明、程序引用和系统引用仍用原接口。
- 括号内按源语言读，右括号后恢复外层语言。可以嵌套，例如 `L[[L[[P(0) ⊢ Top]]]]`。内层结果必须属于外层所需的语言和类别。源式可以有对象变量，也能引用已保存的 expr。不能向翻译传入尚未实例化的证明形参。
- 可用于 expr 右侧、证明目标、证明行、模板前提和证明实参。选择时考虑输入类别、类别包含关系以及外层构造、声明、形参或 derive 指定的结果类别。没有限制的结论位置可能需要手写入口名。原始规则和 abbr 定义里不可调用翻译。
- `ambiguous inline translation` 会列出冲突入口，请指定其中一个。若翻译名与构造子重名也可写限定入口。出现 `no matching inline` 时核对输入和结果类别。选定后求值失败不会改试别的入口。超出预算报告 Incomplete。
- 展开只生成目标对象。上例仍须用 Ready 证明目标。多次使用相同译文时可先用 expr 保存，避免重复求值。原有 translate 块仍可用于查看对照、保存输出与转换证明。

[一阶 Q₀ 示例](theories/samples/q0/semantics.delta)用递归 map 翻译等号两侧的项和量词的辖域。`Satisfaction.holds($cancel)` 接收一条源公式，得到一条以论域、零和后继关系为参数的 ZFC 公式。

### 译文带参数

在[第十八课](textbook/lessons/18.delta)里，P、Q 属于源系统 CPL。目标系统 Study 用 Val 表示赋值，用 AtP(V) 表示 P 在赋值 V 下成立。要表达蕴含在同一赋值下成立，可以这样定义翻译。

```delta
translation Holds: CPL -> Study {
    fold sat($v:Val): Fm -> Claim {
        P => AtP($v);
        Q => AtQ($v);
        $a → $b => If($a,$b);
    }
}
expr $under($v:Val) : Claim = CPL[[P → Q]]($v);
expr $example : Claim = $under(W);
```

`$example` 展开为 `If(AtP(W),AtQ(W))`。若有多种翻译，写 `Holds.sat(P → Q)(W)`。也可在目标证明中直接写 `CPL[[P → Q]](W)`。证明模板的形参可出现在右侧圆括号中。源式仍须确定，不能把外层形参填进双括号。

1. fold 名后的参数表属于目标语言。可声明多个参数，按位置传入。选择入口时同时核对源类别、参数数目、各参数类别和结果类别。不带实参的旧写法只匹配普通入口。空参数表不合法。
2. 递归处理同类子式时沿用全部目标参数。上例的 `$a` 和 `$b` 已经是带入同一份赋值后的子式译文。其他类别的孩子沿用先前声明的普通 fold，nat 原样传递。分支只按源构造子选择。
3. `expr $under($v:Val)` 保存在脚本中，可在后续 expr 和证明里实例化。定义时先展开行内翻译，再保存有限正文。不能递归，也不能把缺少实参的模板当成表达式。与 abbr 共享按类别代入和绑定改名机制。abbr 定义仍不允许执行翻译。
4. 有绑定的模板遵守 abbr 的保守限制。绑定位置须写具体名字，可能被绑定的自由名字应改为参数。实参中若有冲突的具体名字则尝试改名，无新鲜名字或尚有无法检查的符号参数时拒绝。量词及其推理规则均由目标系统规定。
5. 目前只有结构 fold 支持这个后缀。普通 map、proofmap、程序引用和 compose 不接受模板入口。若需要结果供 print 使用，先用 expr 保存一个实例。

## 翻译实验

[四个短实验](theories/samples/README.md)分别展示用步数编码推导、生成集合封闭条件、按分支树构造 SKI 归约，以及怎样交换推导前提的顺序。

[第七课](textbook/lessons/07.delta) 用 `translation Encode: S -> T` 内的 map 分别生成数词和公式。映射按名字调用，可递归，内部调用同组映射使用限定名。`print Encode.number(S.Example);` 将已核验的源证明交给映射。lastRule 读取最后一步的规则名。其他实参可以来自 expr 或映射输出。映射的执行结果不会自动登记为证明，端点也没有规定逐层对应或推导保持义务。

在第七课末尾追加以下内容，可一次执行两项翻译并保存结果。

```dml
translate Encode {
    $number = number(S.Example);
    $image = formula(S.Example);
}
```

```text
Encode : S -> T
  number  S.Example : A ↦ Zero    [$number : Num]
  formula  S.Example : A ↦ Is(x, Zero)    [$image : Formula]
```

translation 声明映射，translate 调用它。块内按顺序执行，等号左边是新的元变量，右边写组内映射名。返回类由 map 声明给出，必须属于目标语言。结果在块外可用。传入证明时会显示源证明的限定名和结论。↦ 是输出分隔符。运算符以语言声明的记号显示，print 仍打印构造树。运行时加 `--brief` 可隐藏 PASS 后的完整目标，不影响核验。

普通 map 的开头可以定义 private 辅助计算。例如[按编号选颜色](examples/translation/parity.delta)中的第二段在内部判断奇偶，调用者只使用 Direct.color。

```delta
private even($i:nat)->Bool {
    match lastDigit($i) {
        0 => true, 2 => true, 4 => true, 6 => true, 8 => true,
        _ => false
    }
}
```

- map 及其辅助计算中，lastDigit(1729) 得到 9，dropDigit(1729) 得到 172。单个数字去掉末位得到 0。递归拆位时要先处理 0。两者只接收一个 nat，不能拆开名字 x1729。
- 辅助计算名以小写字母开头，在当前 map 内直接调用，允许递归和相互调用。参数和返回类别可用对象类别、nat 或 Bool。外部无法直接调用，reify 会收集实际引用的定义。
- 分支选择只决定译文。目标规则的 where 仍独立检查。匹配失败是错误，耗尽预算报告 Incomplete。

要在后续证明中使用译文，可将下列两行追加到第七课。第一行执行一次映射，第二行输出 `Is(@x, Zero)`。

```dml
expr $image : Formula = translate Encode.formula(S.Example);
print $image;
```

`translate` 写在 expr 等号之后，后接限定映射调用。声明的类必须属于目标语言，结果树必须属于该类。源证明参数须带系统名。保存后按普通对象表达式使用 `$image`。在 [一阶实例](theories/classical/instance.delta) 中，译出的项用作 Inst 的代入项，译出的公式用在目标中。推导仍需逐行核验。

`print endpoints(Encode);` 查看端点，`print reify(Encode.number);` 和 `print system_code(S);` 查看当前函数或系统的树及按名收集的依赖。环境尚未完全封闭。

[自动机实验](theories/samples/automata/run.delta)用 `compose table = Thompson.machine then Subset.table;` 将正则表达式直接编译成 DFA。[自输入示例](theories/samples/automata/binary.delta)分别编码原表达式和目标机器，说明为什么要保留源对象。

如需进一步在 ZFC 中谈论编译结果，见[位置编码](theories/samples/automata/bridge.delta)与[转移表翻译](theories/samples/automata/catalogue.delta)。在这个例子中，`expr $moves : Fm = translate Extract.delta($compiled);` 把已有表变成含自由名字的公式。源码用 i 表示输入字，j 表示读到的位置，p 和 q 表示前后状态。引用时由外层量词绑定这些名字。为和集合论的 In 共存，本例中的入口状态从 In(p) 改名为 Entry(p)，其比特编码保持不变。

[编译关系实例](theories/samples/automata/graphs.delta)用 `expr $nEntry : Fm = translate SubsetGraph.entry($n);` 得到一条输入输出记录的集合论公式。其自由名字 i 指源字，k 指输出字。使用 `∃k, $nEntry ∧ Edge(r,k,i)` 时，k 被量词绑定，i 仍作为机器的输入。多个实际结果可以用析取合成有限关系。每次调用只描述本次翻译的结果。

### 把系统定义传给翻译

[第十三课](textbook/lessons/13.delta)可单独运行。参数 `$s:Code` 接收定义的树。用 `Delta.Syntax` 作源端点，允许从语法数据生成目标对象。私有辅助计算也可以用 Ast 接收和返回树。

```delta
print Inspect.count(system_code(One));
print Inspect.count(system_code(Two));
```

普通 map 和它的 private 辅助计算可以读取以下视图。传入 reify 所得的程序会报 expects system_code。

| 调用 | 返回内容 |
|---|---|
| `systemName($s)` | 系统名 |
| `ruleNames($s)` | 按登记顺序排列的规则名，含公理和继承的规则 |
| `rulesOf($s)` | 规则树，含形参、有序前提、侧条件调用和结论 |
| `declarationsOf($s)` | 语言登记项，含构造子、标识符类别及已登记名字 |

列表使用 `More(首项,余项)` 和 End。读出条件调用不会执行条件。超过 256 项的列表报告 Incomplete。查阅[三个系统的例子](docs/translation/TRANSLATION.md#四参数化与反射)。

系统和程序引用在使用时读取当前定义。它们只能作为元层数据使用。若要保留可供目标系统研究的对象，请先编码。

在 [Replay](theories/classical/replay.delta) 中，`expr $resultClaim : Formula = translate Quote.proved(CPL.Result);` 取得目标公式。映射内部的 `infer(CPL,$d)` 提取源证明的结论。要在目标系统中推出这个断言，还需分别引入译出的公理实例并核验分离步骤。这个例子仅依赖演算封闭条件，[可单独运行](theories/classical/README.md#单独核验一次推导的翻译)。

### 选择入口和保存程序（0.23）

想了解程序引用、编码和理论内证明之间的关系，先读 [Delta.Syntax 与 Translation](docs/translation/SYNTAX_GUIDE.md)。

运行 [第十六课](textbook/lessons/16.delta)。下面只列出使用部分。

```delta
print Read.cases(entry(program(Flip.twice), Flip.once));
translate Read { $copy = save(entry(program(Flip.twice), Flip.once)); }
verify $copy = Read.save(entry(program(Flip.twice), Flip.once));
```

结果为 `Cases(Case(On, Off), Case(Off, On))`。entry 的第一项必须是 program 查询，第二项必须是这份包内的公开映射限定名。缺失的映射不会从当前环境补入。verify 对照当前程序及所选入口。

在 `translation Read: Delta.Syntax -> Archive` 的 map 中，对参数 `$p:Code` 可用以下只读操作。原包使用默认入口，选取记录使用指定入口。它们只读编译结果，不调用入口。

| 操作 | 返回的树 |
|---|---|
| entryOf($p) | 当前入口的限定名 |
| packageOf($p) | 去掉选取记录后的原始 Code |
| parametersOf($p)、resultOf($p) | Params 和结果类别 |
| subjectOf($p)、branchesOf($p) | 匹配对象和按原顺序排列的 Cases，逐项为 Case(模式,右侧) |

在同一个翻译中写 `encoding save: Data { ... }`，花括号内沿用下面 representation 的模板。目标系统由翻译端点给出。也可以写 `internalize $copy = Read.save(entry(program(Flip.twice), Flip.once));`。两种形式都在登记表达式前逐项核对编码。普通 map 不能把 encoding 当成函数调用。

### 将程序本身表示到对象系统

先运行[第十四课](textbook/lessons/14.delta)。下面的程序把 Flip.twice 的定义及其依赖保存成 Archive 的 Word，不需要给 Flip.twice 传一个开关状态。

```delta
representation Bits in Archive : Word {
    zero = O;
    one = I;
    join($a,$b) = Join($a,$b);
}
internalize $saved = Bits(Flip.twice);
verify $saved = Bits(Flip.twice);
```

- `print program(Flip.twice);` 查看编译后的 ProgramV1 及其依赖。
- 二进制 representation 按顺序填写两个固定位值和拼接模板。每个参数恰用一次。模板只接受目标文法的无绑定构造子、数字和自己的参数。两个位值必须互异，也不能匹配拼接模板。
- join 可以有第三个形参，表示右块权重。此时须依次声明单个位的 unit 和连接两段权重的 combine。两种形式最后都可以写一元 wrap。见 [PA 的 Binary](theories/classical/pa/program.delta)。
- internalize 右侧写限定映射名时只取程序。生成并反向核对成功后，左侧成为普通对象表达式，可以进入证明。`verify $saved = Bits(Flip.twice);` 会重新读取当前入口并核对已有的 Word。它不会登记定理。
- ProgramV1 只支持表达式映射的一个片段。遇到证明映射、动态查询、导入规则等会报错。遇到 Incomplete 时先检查预算和生成的项高。完整边界、运行命令和字节格式见[内部化说明](docs/translation/INTERNALIZATION.md)。

### 直接映射构造子和记录执行

[第十五课](textbook/lessons/15.delta)提供一个可以独立运行的例子。

```delta
representation View in Archive : Data {
    empty = Nil;
    more($x,$xs) = Cons($x,$xs);
    node($label,$xs) = Raw($label,$xs);
    case "ExecutionV1" = Run;
    case "On" = Light;
    case "Off" = Dark;
}
expr $start : State = On;
internalize $code = View(Flip.twice);
internalize $run = View(Flip.twice($start));
verify $run = View(Flip.twice($start));
print execution(Flip.twice($start));
```

- case 根据双引号中的内部标签和右侧构造子的元数选用，保留孩子次序。不同 case 必须使用不同目标构造子。只写 case 也可以，缺少分支会报告 missing structural case。
- empty 与 more 定义空列表和非空列表。可写 `case "Dependencies"(*) = Definitions;` 将任意个孩子放进列表再交给一元构造子。固定元数优先。可选的 node 把剩余节点保存为 nat 标签和孩子列表，需放在 case 之前。结构表示也可在最后写 wrap。
- 不带实参表取程序，带实参表取一次成功的执行记录，零参数调用也要写括号。实参是已有的对象表达式元变量或十进制数字。想先运行另一个映射时，先把它的结果保存到元变量。
- print execution 展示程序和调用树。Call 按顺序列出函数名、参数、匹配对象、分支序号、有序子调用与返回值。分支从 1 起算。verify 会重跑给定调用并核对记录。两种表示都可以保存执行记录。
- 要从记录推出结论，需在目标系统中给出规则和证明。见[运行方式及证据边界](docs/translation/INTERNALIZATION.md)。

[全定义性证明](theories/classical/pa/TOTALITY.md)演示另一种用法。只传映射名，取出程序定义后，在独立理论中用结构归纳证明所有输入都有输出。量词和归纳原则均由该理论声明。

### fold 按构造子翻译

在 [PA 编码](theories/classical/pa/encoding.delta) 中，先用 fold letter 将 Index 译成 Term，再写

```delta
fold formula: Prop -> Term {
    F => Zero;
    Atom($i) => $i;
    $a → $b => ArrowCode(PairCode($a,$b));
}
```

每个构造子出现一次，只拆一层，孩子必须用互异的元变量。右侧写目标对象表达式。$i 是编号的译文，$a 和 $b 是已经翻译的子公式。同类别递归，其他类别用本组先前声明的 fold，nat 原样传递。每组每个输入类别只允许一个 fold。含开放符号、标识符、类别包含的输入类别暂用普通 map。调用和引用与 map 相同。

### proofmap 由一份证明构造另一份证明

在 translation 中，先写单参数的公式映射，再用它规定各步的目标。

```delta
proofmap lift via formula {
    shared axioms => IPC.Intro;
    Eliminate => IPC.NNElimination;
    MP => IPC.NNMP;
}
```

显式分支按源规则名选择目标系统中的证明或模板，前提数与顺序对应。未列出的无条件公理若在两边定义完全相同，可用 shared axioms 指定统一模板，模板接收这条目标公理的证明。所有源规则都须覆盖。未指定的参数从目标结论及已翻译的前提推断。无法推断时该实例失败。普通 map 不受这些限制。

```delta
translate Glivenko {
    proof AutoEM = lift(CPL.Excluded);
}
```

输入必须是源系统的具体证明。输出登记为 IPC.AutoEM，可用 by proof IPC.AutoEM 引用。执行时检查每步的目标证明与指定译文，失败时不会登记该证明。用 print reify(Glivenko.lift) 查看翻译表及相关定义。在 [Q 到 PA 的翻译](theories/godel/pa.delta)中，公式保持原样，前驱公理改用 PA 的归纳证明，Universal 和 Replace 显式转交代入参数。运行命令和预算见 [Glivenko 实验](theories/glivenko/README.md)。[第十一课](textbook/lessons/11.delta) 可独立运行。

[模型迁移示例](theories/samples/reduct/README.md)把第一份 proofmap 的输出 Tree.Image 交给第二份 proofmap，生成 ZFC.Preserved。两次重放分别由 Tree 和 ZFC 核验，模型之间的联系另在 ZFC 中证明。

### 把源规则的参数传给证明模板

[完整示例](examples/translation/witness.delta)中，Give 的结论 Item(7) 译成 Exists。这个目标不包含 7，但目标模板要先证明 Mark(7)。在显式分支末尾写

```delta
Give => Marks.Introduce with $w := $index;
```

左边的 $w 来自目标模板，右边的 $index 来自当前源规则的参数表。若要先转换编号，可在同一 translation 中先定义 `map number($i:nat)->nat { $i }`，再写 `with $w := number($index)`。此处直接使用组内的一元映射名。多个绑定用逗号分隔。shared axioms 没有统一的源参数表，不接受 with。

参数在每个步骤重新取值，须与目标和所有前提一致。名称和重复绑定在声明时检查，类型和实际匹配在执行时检查。运行 `./delta examples/translation/witness.delta`，再删掉 with 子句，比较结果。

### 恒等与复合

[第十二课](textbook/lessons/12.delta)演示同一系统内的复合。[三个系统的例子](examples/translation/compose.delta)把字母译成编号，再把编号译成颜色。

```delta
translation Stay: Start -> Start {
    identity letter: Letter;
    identity keep: Proof;
}
translation Direct: Start -> End {
    compose color = Count.number then Paint.color;
    compose send = Count.send then Paint.send;
}
```

- identity 要求两个端点是同一个系统。填入对象类别或 nat 得到一元恒等函数，填 Proof 得到恒等证明映射。
- compose 从左往右执行。两边写已经定义的限定映射名，可以引用同组前面的映射。第一条的目标必须等于第二条的源，外侧端点必须与当前 translation 一致。使用相同语言的不同系统也不能混用。
- 表达式映射须各有一个对象参数，前段的返回类别须能用作后段的输入。规则与普通类别包含相同。证明映射只能与证明映射复合。每一段独立核验，内部结果不占用证明名。
- `translate Direct { proof Result = send(Start.Input); }` 登记 End.Result。用 `print reify(Direct.send);` 查看复合顺序及依赖。看到 composition endpoint mismatch 时先核对三个系统，看到 composition sort mismatch 时核对类别。
