#import "typst-template/template.typ": *
#import "typst-template/callout.typ": *
#import "@preview/zh-format:0.1.0": *
#show: template
#show: zh-format
#set page(paper: "a4", margin: (x: 20mm, y: 18mm),
  footer: [Delta 0.35.0 · DML 入门与查阅 #h(1fr) #context counter(page).display()])
#set text(size: 12pt, lang: "zh", features: ("calt": 0))
#set par(leading: 0.65em,first-line-indent: 0pt)
#let code(s,label) = {
  set text(size: 10pt)
  Code(s.trim(),label: label)
}
#let src(n) = read("lessons/"+n+".delta").trim().replace("\r","")
#let lesson(n) = code(src(n),n+".delta")
#let part(n,start,end) = code(src(n).split("\n").slice(start - 1,end).join("\n"), n+".delta · 第 "+str(start)+"–"+str(end)+" 行")
#let output(s) = code(s,"运行结果")
#let chapter(title) = {pagebreak(); heading(level: 1,title)}
#center-title[用 DML 写一份证明]
已知 P 和 P → Q，怎样推出 Q？读完第一课，你就能把这段推理写成一个文件，交给 Delta 检查。后面十八课会用到同一套写法，逐步加入量词、证明模板、侧条件和跨系统翻译。

你需要一个纯文本编辑器和 Delta 0.35.0。没有学过编程也可以从第一课开始。箭头 P → Q 在这里读作“如果 P，那么 Q”。
#block[
  #set text(size: 8.9pt)
  #set par(leading: 0.14em)
  #outline(title: [目录],depth: 1)
]
== 第一次运行
在项目根目录打开终端。用 Windows PowerShell 时，如果已有 delta.exe，跳过第一行。否则先准备支持 C++17 的 g++。
#code("g++ -std=c++17 -O2 src/main.cpp -o delta.exe\n./delta.exe textbook/lessons/01.delta","Windows · Linux 下把 delta.exe 换成 delta")
#output("PASS S.Result = Q")
每课单独运行，把文件名换成相应的编号即可。动手改代码时，先把课程文件复制到根目录，取名 `work.delta`。保存为 UTF-8 无 BOM，再运行 `./delta.exe work.delta`。书中灰色行号不用抄，证明里带点的步骤号要保留。

#chapter[第一课　写出从 P 和 P → Q 到 Q 的三步证明]
== 先规定可以写什么
#part("01",1,3)
`language` 给语言起名。`Fm` 是我们给公式取的类别名。`::=` 后面列出三种写法，用竖线分隔。P 是公式，Q 也是公式。把两个公式用箭头连接，仍然得到公式。

`as Imp` 给箭头取了一个便于程序处理的名字。同一条公式可以写成 `P → Q` 或 `Imp(P,Q)`。`right 20` 指定向右结合、优先级为 20，所以 P → Q → P 读作 P → (Q → P)。
== 再规定哪些公式可以推出
#part("01",4,13)
`system S using Prop` 让系统 S 使用刚才的语言。`derive Fm` 规定结论必须是公式。两条 `axiom` 分别允许直接写下 P 和 P → Q。Given 和 Link 是我们给它们取的名字。

`rule MP($a:Fm,$b:Fm)` 中的 `$a` 和 `$b` 可以各填一条公式。`premise` 列出需要的前提，`conclude` 写出得到的结论。美元符号表示元变量。对象公式里的 P、Q 直接写。
#align(center)[#table(columns: (auto,auto,auto),inset: 5pt,
[规则位置],[写在规则里的式子],[填入 `$a = P`、`$b = Q` 后],
[第一前提],[`$a → $b`],[P → Q],
[第二前提],[`$a`],[P],
[结论],[`$b`],[Q])]
到这里，Delta 已经知道有哪些写法和规则。还差一件事，告诉它这次证明用了哪几条规则。

#chapter[第一课续　写证明、读输出、改错]
把下面几行接在上一页的系统声明之后。文件 `01.delta` 已经包含这三段代码。
#part("01",15,19)
`proof Result in S` 把证明取名为 Result，并指定使用系统 S。冒号后面的 `Q` 是你打算证明的目标。

+ 第 1 步引用公理 Link，得到 P → Q。
+ 第 2 步引用公理 Given，得到 P。
+ 第 3 步引用规则 MP。`from 1,2` 把第 1 步交给第一条前提，把第 2 步交给第二条前提。Delta 从这些式子里确定 `$a` 和 `$b` 的值。

每一步都通过后，Delta 比较最后一行和标题里的目标。成功时打印证明的全名和结论。
#output("PASS S.Result = Q")
也可以把第 3 行写成 `3. Q by auto using (MP, 1, 2);`。运行 `./delta --prf=first.prf work.delta`，首次找到 MP 1 2，再次运行就读取见证重新检查。见到 Incomplete 表示本次没完成。
#Exercise[练习一　保留下面两行的顺序，只补第三行，使整份证明仍然推出 Q。]
#code("1. P by Given;\n2. P → Q by Link;\n3. Q by MP from …;","替换原证明中的三行")
== 如果程序报错
假如写成 `from 1,2`，第一条前提收到的是 P。它没有箭头，无法和 `$a → $b` 匹配，所以报 `premise mismatch MP`。错误信息里可能同时出现文件位置和证明行的位置。先找带有 MP 的那一行。

如果前三步都写对，却把标题改成 `P`，会报 `final goal mismatch`。这次推导已经得到 Q，问题出在目标。

#chapter[第二课　公式中的 x 和脚本中的 x]
这一课要写出 ∀x, x ∈ y。先直接写，再用保存过的公式拼出同样的结果。
#part("02",1,13)
`Name` 包括 x、y 及带数字后缀的名字。`In` 构造属于式，`All` 构造全称式。`binder` 允许把 `All(x,In(x,y))` 写成 `∀x, x ∈ y`。这里还没有引入任何集合论公理。

`expr $x : Name = y;` 把对象名 y 保存在元变量 `$x` 中。对象名 x 仍然指 x。冒号后的 Name 是类别，Delta 在保存前会检查它。
#output("@y\nIn(@x, @y)\nAll(@x, In(@x, @y))\nAll(@x, In(@x, @y))")
输出中的 @ 标出对象名。对照后三行，`$p` 保存了 x ∈ y，`$q` 和 `$built` 都是 ∀x(x ∈ y)。
#Definition[什么时候加美元符号？][
写对象公式，直接写 `∀x, x ∈ y`。要把已经保存的公式放到量词下面，写 `∀x, $p`。这里 `$p` 代表整个 x ∈ y，插入时不改名。
]
再试一次，把最后一个表达式改成 `∀$x, $p`。这次量词后面取的是 y，得到 ∀y, x ∈ y。只多一个美元符号，量词后面的名字就变了。

#chapter[第二课续　从具体公理到公理模式]
接着读 `02.delta` 的末尾。我们在自己定义的 Demo 中约定，每个名字 t 都允许写出 t ∈ t。这是一条为演示匹配而自定的公理模式。
#part("02",14,19)
Self 中的 `$t` 是局部参数。用 Self 时，两个位置必须填入同一个名字。`$x ∈ $x` 中的两个 `$x` 则引用前面保存的表达式。因为脚本中的 `$x` 保存的是 y，本行得到 y ∈ y。
#output("PASS Demo.Test = In(@y, @y)")
#Exercise[练习二　保留 Demo 不动，另写一份名为 Other 的证明，目标是 x ∈ x。你需要引用元变量 `$x` 吗？]
== 如果只改证明行
将原来的 `$x ∈ $x` 改成 `x ∈ x`。Self 可以推出这条公式，但标题还要求 y ∈ y，因此最后的比较会失败。
== 如果改成 x ∈ y
即使把标题和证明行都改成 `x ∈ y`，Self 也不适用。第一个位置已经要求 `$t` 取 x，第二个位置却要求 `$t` 取 y。规则匹配要求两次取值完全相同。
#Remark[如果想用的符号是 x，就写 x，即使系统里已经有一个同名的元变量 `$x`。]

#chapter[第三课　把证明写成可重复使用的模板]
第一课里的系统把 P 当成公理。现在换一个系统 H，只用 K、S 和 MP，分别证明 Q → Q 和 (P → Q) → (P → Q)。
#lesson("03")
先看最后两份证明。`H.Id(Q)` 把 Q 填到模板的 `$a` 处。第二次把 P → Q 整体填进去。`by proof` 后面要写所属系统和模板名。
#output("PASS H.Simple = Imp(Q, Q)\nPASS H.Instance = Imp(Imp(P, Q), Imp(P, Q))")

#chapter[第三课续　把五步证明拆开看]
读长公式时，先找最外层的箭头。为了看清第 3 步，暂时把前两行分别叫作 X 和 Y，把目标叫作 Z。这三个字母只在本页解释中使用。下面用 a 简写模板的参数 `$a`。
#align(center)[#table(columns: (auto,1fr,auto),inset: 7pt,
[简称],[公式],[来自],
[X],[a → ((a → a) → a)],[第 1 步],
[Y],[a → (a → a)],[第 2 步],
[Z],[a → a],[目标])]
== 前两步怎么想到的？
把 K 读作“u → (v → u)”。第 1 步取 u 为 a，v 为 a → a。第 2 步仍取 u 为 a，v 改成 a。两次都直接使用公理模式，无须引用前面的行。
== 第 3 步为什么可以用 S？
S 的三个参数依次填入 a、a → a、a，得到 X → (Y → Z)。这里可以拿纸把每个位置展开，与源码第 3 步逐项核对。
#align(center)[#table(columns: (auto,1fr,1fr),inset: 7pt,
[步骤],[需要的前提],[得到],
[4],[第 3 步 X → (Y → Z)，第 1 步 X],[Y → Z],
[5],[第 4 步 Y → Z，第 2 步 Y],[Z])]
也可以把五步写成一棵树。MP 先取蕴含再取前件。内层 MP 用 S 和 K 得到 Y → Z，外层再用 K 得到 Z。
#code("proof Short in H : Q → Q := MP (MP S K) K;","前缀证明项")
#Remark[`proof schema` 保存一份带参数的模板。Delta 在调用时展开并核验具体实例。所以这里有两条 PASS。仅仅保存 Id 还没有证明它的每个实例都能通过。]

#chapter[第四课　给规则加一个条件]
现在换一种语言。End 表示空串，Dot 给它包上一层。我们规定只有 Dot 的个数为偶数时，规则 Accept 才能直接推出这个串。
#lesson("04")
`condition` 声明需要检查什么，`where` 指定在哪条规则里检查，`implement` 写出检查方法。这里没有 premise，所以使用 Accept 无须给前提行号。
#output("PASS Pairs.Two = Dot(Dot(End))")
`match` 从上往下试。空串返回 true，单个点返回 false。输入两个点时，`Dot($rest)` 取到的 `$rest` 是 Dot(End)。私有辅助计算 tail 再去掉一个点，剩下 End，递归调用 even 得到 true。
#Remark[把证明中两处 `Dot(Dot(End))` 都改成 `Dot(End)`，会得到 `condition rejected`。单点是合式的 Word，但这条规则不接受它。]

#chapter[第五课　引用已有证明]
已经在 Base 证明了 P。现在想在 More 中使用这个结果，再多走一步得到 Q。
#lesson("05")
#output("PASS Base.First = P\nPASS More.Second = Q")
`extends` 让 More 保留 Base 的规则。`by proof Base.First` 指定了证明的出处。Delta 会把这份证明的每一步放到 More 中重新检查。当前版本只允许这样引用本系统或直接父系统的证明。
== 三种容易混淆的引用
- `by Start` 直接使用公理。More 继承了它。
- `by proof Base.First` 使用一份已核验的证明。如果写 `by First`，Delta 会去找名为 First 的规则。
- `by Next from 1` 把本证明的第 1 步交给 Next。Next 后面的空括号表示没有形参。它仍要求一条前提。
#Exercise[练习三　给 More 增加一条规则，允许从 Q 推出 P。再写一份新证明，先引用 More.Second，最后用新规则得到 P。]

#chapter[第六课　给语言增加一个谓词]
上一课增加了推导规则。这次给语言本身增加一种公式 P(x)，再比较同一条公理模式的两种用法。
#lesson("06")
`scoped` 让类别名带上语言前缀。Plus 继承 Pure 的写法，`Fm += P(Term)` 再允许一种原子式。B 引入 Id 两次，分别叫作 Old 和 Wide。
#output("PASS B.Narrow = Plus.Imp(Plus.Eq(@Plus.x, @Plus.x),\n                         Plus.Eq(@Plus.x, @Plus.x))\nPASS B.Broad = Plus.Imp(Plus.P(@Plus.x), Plus.P(@Plus.x))")
上面第一条输出为排版折行。Old 要求实参在原文法里也能写出，Eq(x,x) 符合要求。Wide 用 `reinstantiate` 把参数范围扩大到 Plus.Fm，所以 P(x) 也可以。
#Remark[把最后的 `by Wide` 改成 `by Old`。错误信息会提到 Pure.P，因为检查原参数范围时，Delta 回到 Pure 的文法里找这个符号。]

#chapter[第七课　给一份证明编号]
源系统 S 只有两条公理。我们用 Zero 代表使用 First 的证明，用 Next(Zero) 代表使用 Second 的证明。看看同一个输入怎样得到两种输出。
#lesson("07")
#output("PASS S.Example = A\nZero\nIs(@x, Zero)")
`map number` 接受一份证明，读取它最后使用的规则名，返回数词。`map formula` 把数词放进 Is 的第二个位置。这里 x 是对象名，`$d` 是输入的证明。

本例每份推导都只有一步，末步足以区分两份记录。一般的多步证明可能有相同的末步。目标系统 T 没有规则，打印出的公式只说明构造成功。

要保存译文，在文件末尾加上
`expr $image : Formula = translate Encode.formula(S.Example);`
再写 `print $image;`，会得到 `Is(@x, Zero)`。要只保存数词，把 Formula 改成 Num，同时把 Encode.formula 改成 Encode.number。

#chapter[第七课续　从译文读回源式]
在 07.delta 末尾追加下面的代码。前面的 translation 定义了两种翻译，这里的 translate 才实际调用它们。
#code("translate Encode {\n    $number = number(S.Example);\n    $image = formula(S.Example);\n}", "追加到 07.delta")
#output("Encode : S -> T\n  number  S.Example : A ↦ Zero    [$number : Num]\n  formula  S.Example : A ↦ Is(x, Zero)    [$image : Formula]")
读第二行。输入是 S.Example 这份证明，它的结论为 A。箭头右边是译文 Zero。现在可以直接在后面的表达式里使用 `$number`。如果已经做过上一页保存译文的练习，请先去掉末尾的两行，避免重复定义 `$image`。

== 同一个命题有三种读法
在 theories/classical/instance.delta 中找到下列代码。运行整个例子的命令见同目录的 README。
#code("translate Quote {\n    $code = formula($identity);\n    $provable = proved(CPL.Identity);\n    $valid = valid($identity);\n}", "摘自 instance.delta")
这里 `$identity` 是命题公式 $p_0 arrow.r p_0$。看输出时先找 ↦，再看右边。
- `Letter(Zero) ↝ Letter(Zero)` 是表示该公式的一阶项。
- `Theorems ∋ (Letter(Zero) ↝ Letter(Zero))` 断言这个项属于定理类。
- `∀v, v ⊨ (Letter(Zero) ↝ Letter(Zero))` 断言每个赋值都满足它。

最后两行还需要证明。打开 replay.delta，找到 `by Apply from Apply(7,5),3`。先用第 7、5 行作一次分离，再用所得结论和第 3 行作第二次分离。内层步骤没有行号，仍然要通过相同的规则检查。

#chapter[第八课　需要时再给符号取名]
写一个图的语言。我们知道图里会有节点和关系，但写文法时还不知道将来会谈到哪些节点、哪些关系。
#lesson("08")
#output("All(@x, Edge(Home, @x))\nPASS Demo.Identity = Imp(Edge(Home, @y), Edge(Home, @y))")
`Var ::= identifier;` 留出变量的位置。定义好系统后，`symbol x, y : Var;` 才给两个变量取名。Home 是一个节点。`Relation(Term*)` 允许自选参数个数，Edge 选了两个，每个都必须是项。

观察最后一行输出。FromHome(y) 已经展开成 Edge(Home,y)，所以左右相同，可以用 Id。Edge 仍留在树里。声明它没有告诉我们图里真的存在任何边。

练习：在文件末尾加入一个只接收一个项的关系 Visit，并写出 Visit(Home)。可用 `symbol Visit : Relation(1);` 和 `expr $q : Fm = Visit(Home);`。试加第二个参数，检查器会报告元数不符。

#chapter[第九课　把两次 MP 合成一步]
手里有 A、A → B 和 B → C。先推出 B，再推出 C。如果经常这样推理，可以把这两步写成模板 Twice。
#lesson("09")
#output("PASS S.Result = C")
先看最下面的 Result。前三行各自证明一个公式。第 4 行把这三份证明按顺序交给 Twice。模板里的行号从 1 重新开始。

模板开头的 premise 列出需要的输入。把 A 填入 `$p`，从 A → B 读出 `$q` 是 B，从 B → C 读出 `$r` 是 C。模板第 4 行用第 2、1 行推出 B，第 5 行用第 3、4 行推出 C。Delta 会逐步检查这两次 MP。

练习：把 Result 末行改为 `from 1,3,2;`。第二个输入现在是 B → C，但模板需要一个以 A 开头的蕴涵，所以匹配失败。恢复原顺序，再试着显式写出 `S.Twice(A,B,C)`。

#chapter[实战　只改等式右边的 y]
在加法交换律的归纳基例里，我们需要证明 0 + y = y + 0。先读下面四行。上方的 `$left` 已定义为 `Zero + x = x`。
#code("1. ∀x, $left by proof PA.ZeroPlus;\n2. Zero + y = y by proof FOL.Specialize from 1 with $t := y;\n3. y + Zero = y by AddZero;\n4. Zero + y = y + Zero by proof FOL.Backward from 3,2;","AddComm 的前四行")
第 1 行引用已经证明的左零律。第 2 行取 x 为 y。第 3 行是加法公理。现在有两份证明。
#code("Zero + y = y
     y + Zero = y","第 2 行和第 3 行的结论")
第 4 行的 `from 3,2` 先给出要用的等式，再给出要改写的公式。Backward 从右向左使用第 3 行，把第 2 行右边的 y 换成 y + Zero。左边也有 y，为什么它没变？

因为你写出了目标。模板比较原式与目标，只把发生变化的位置标出来。
#code("Zero + y = y
Zero + y = y + Zero
Zero + y = slot","原式、目标、提取出的公式")
在逻辑库中，Forward 使用 `$p via context($u,$v,$a,$b,slot)`。前两个参数给出原式和目标，接着是要替换的项与新项，最后是占位用的变量。Backward 先把等式反向，再调用 Forward。检查器还要核验把两个项分别填回 slot 后能否得到原式和目标。

在项目根目录运行下面的命令。Windows 下把 delta 换成 delta.exe。
#code("cd theories/classical/pa
../../../delta --brief logic.delta substitution.delta pa.delta addition.delta","检查完整证明")
#output("PASS PA.ZeroPlus
PASS PA.SuccPlus
PASS PA.AddComm")
练习：把第 4 行的 Backward 改成 Forward。此时要求把 y + Zero 换成 y，方向与目标相反。恢复 Backward 后再运行一次。

#chapter[第十课　规定名字的写法]
我们想让命题字母可以用 p、q，也可以用任选的单个大写字母。另有一类人名，允许用大写首字母或 Alice 这样的名字。
#lesson("10")
#output("PASS Logic.Example = Imp(@P, Imp(@q, @P))")
元变量可写 `$A` 或 `$a`，二者不同。第 2 行列出了 p 和 q，所以可以直接写 q。`ident::BigLetter` 允许登记单个大写字母。P 同时符合 Atom 和 Name，所以第 6 行要明确指定。若只有 Atom 接收 P，首次使用就会自动登记。

把第 7 行的 X 换成 P，会报 `overlapping identifier`。第 6 行已将 P 登记为命题字母，不能再用作人名。把它改回 X。

== 练习　允许 PA 当作命题字母
先把第 6 行改成 `symbol P, Q, PA : Atom;`。PA 有两个字母，所以不符合 BigLetter。要允许任意长度的全大写单词，把第 2 行改为
#code("Atom ::= p | q | ident::BigWord;","替换第 2 行")
BigWord 也接受单个大写字母，所以原证明仍然能通过。再试着把证明中的 P 全部换成 PA。

小写字母和全小写单词分别用 SmallLetter 和 SmallWord。Capitalized 接受 Alice，拒绝 ALICE 和 A。Any 允许字母起首，后面可以带数字和下划线。使用时都要加上 `ident::`。

== x1 和 Atom(1) 有什么区别？
`Name ::= ident::SmallLetter [nat];` 允许登记带数字的名字 x1。要单独取出数字，用 `Atom(nat)` 构造 Atom(1)。运行 `./delta examples/language/indices.delta`，试把 1729 换成 0。

#chapter[实战　从赋值后的目标倒推]
希望程序执行完 `y ← x` 后，y 与 x 相等。执行前需要什么条件？

先把目标 y = x 中的 y 换成赋值右边的 x，得到 x = x。这个等式是赋值前要满足的条件。Hoare 逻辑把前置条件、程序、后置条件合写成一个三元组。
#code("[x = x] y ← x [y = x]","从左到右读作前提、程序、结果")
方括号里的两项是断言，中间是命令。它与 `Triple(x = x,y ← x,y = x)` 生成同一棵树。现在多做一步。先让 x 增加一，再把它复制给 y。下面是 examples/proofs/hoare-programs.delta 里的第一份证明。
#code("symbol x, y : Var;\nexpr $any : Assertion = Zero = Zero;\n"+"proof CopyNext in Hoare : [$any] Seq(x ← S(x),y ← x) [y = x] {\n    1. Triple(S(x) = S(x),x ← S(x),x = x) by Assignment;\n    2. [x = x] y ← x [y = x] by Assignment;\n    3. Triple(S(x) = S(x),Seq(x ← S(x),y ← x),y = x) by Sequence from 1,2;\n    4. $any ⇒ S(x) = S(x) by Refl;\n    5. y = x ⇒ y = x by Id;\n    6. [$any] Seq(x ← S(x),y ← x) [y = x] by Consequence from 4,3,5;\n}","CopyNext")
第 2 行就是上面的赋值。它要求执行前有 x = x。把这个等式作为第 1 行的目标，将两处 x 都换成 S(x)，就得到 S(x) = S(x)。中间的条件相同，所以第 3 行用 Sequence 把两步接起来。

第 4 行用等号自反说明，从恒成立的 0 = 0 就能得到所需的前提。第 5 行保留原结论。第 6 行用 Consequence 换掉前提。

在项目根目录运行完整示例。Windows 下把 delta 换成 delta.exe。
#code("./delta --brief theories/hoare.delta examples/proofs/hoare-programs.delta","运行")
#output("PASS Hoare.CopyNext\nPASS Hoare.Reset\nPASS Hoare.Countdown")
练习：只把第 1 行前提改成 `S(x) = x`，再运行。检查器会拒绝，因为右边的 x 也必须替换。后两份证明分别处理条件分支和循环。循环只保证程序退出时满足后置条件。

#chapter[第十一课　翻译一份证明]
Start 只有一条公理，能推出 A。我们约定 A 译成 C，B 译成 D。在 End 中，C 和 D 都有证明。能否随便挑一个交给翻译程序？
#lesson("11")
#output("PASS Start.Input = A\nPASS End.Output = C\nPASS End.Wrong = D\nSend : Start -> End\nPASS End.Copy from Start.Input via Send.move\nPASS End.Again = C")
先看 fold。它列出每个构造子的像。尽管 Start 目前只证明了 A，B 也是合法公式，因此也要给出 B 的译文。

再看 proofmap。via convert 要求目标证明的结论与 convert 给出的译文相同。Start.Input 只用了 First，程序便查找 First 这一行，取出 End.Output。核验通过后得到 End.Copy，最后一行可以像平常一样引用它。

练习：把 First 右边的 End.Output 换成 End.Wrong。后者确实证明了 D，但 A 的译文是 C，所以会看到 translated conclusion mismatch。改回原名，删掉 B 的翻译分支，再观察 missing fold case。

另一个练习：运行 `./delta examples/translation/witness.delta`。Item(7) 译成 Exists，模板却要用 7 构造 Mark(7)。`with $w := $index` 把源规则的编号交给目标模板。删去这段再运行，看看为什么仅凭 Exists 推不出编号。

#chapter[第十二课　把两次翻译接起来]
开关只有 On 和 Off 两种状态。翻转两次，结果和原来一样吗？先猜下面三次调用各会得到什么，再运行 `./delta textbook/lessons/12.delta`。
#lesson("12")
#output("Flip : S -> S\n  once  On ↦ Off    [$one : State]\n  twice  On ↦ On    [$two : State]\n  keep  On ↦ On    [$same : State]")
once 负责翻转。keep 是恒等映射，输入什么就返回什么。twice 从左向右执行 then 两边的映射。第一次调用得到 Off，第二次把 Off 送回 once，得到 On。

练习一　把起始状态改成 Off。三行结果应当依次为 On、Off、Off。至此已经试遍了这门语言的两种状态。

练习二　把 then 右边改成 Flip.keep，保留 Off 作为输入。第一次翻转得到 On，第二次保持 On，所以 twice 的结果变为 On。

== 在不同系统之间复合
运行 `./delta examples/translation/compose.delta`。Count 把 A 译成 One，Paint 再把 One 译成 Red。Direct.color 把两步合在一起。Direct.send 则把两份证明翻译接起来。中间系统的证明也要通过检查，最后才能在 End 中引用结果。

运行 `./delta examples/translation/parity.delta`。试把 Ticket(1729) 改成 Ticket(1728)，输出从 Blue 变为 Red。第二段的 `lastDigit($i)` 取出末位，私有计算 even 判断它是否为偶数。调用者仍只写 `color($ticket)`。

#chapter[第十三课　读取系统的规则]
Two 只写了一条公理，为什么下面的程序会数出两条？运行 `./delta textbook/lessons/13.delta`。
#lesson("13")
#output("1\n2")
One 有 Start。Two 继承 Start，又加了 Stop。公理也是规则，所以 `ruleNames` 在 Two 中读到 `More(Start,More(Stop,End))`。从外向里看，每个 More 放一个名字和剩下的列表，End 表示到头了。

每次调用 `system_code` 都读取当前系统的定义。Two 继承了 One 的规则，又增加了自己的公理。再读 One 仍然只有一条规则。

count 的参数是系统定义。换成 Two 时仍能用同一段代码，这叫参数化。程序能读到系统实际登记的规则，这叫反射。

练习　在 Two 中再加 `axiom Again: On;`。目前 size 只认识零到两项，会报 no matching case。试在最后一支后加逗号，再补 `More(_,More(_,More(_,End))) => 3`。第二行应变为 3。

#chapter[第十四课　把翻译程序存成一个字]
第十二课给 twice 一个开关状态，得到翻转两次后的状态。这次要保存 twice 的写法，包括它调用的 once。运行 `./delta textbook/lessons/14.delta`。
#lesson("14")
#output("INTERNALIZED Flip.twice in Archive [$saved : Word]\nVERIFIED $saved = Bits(Flip.twice)")
Archive 的语言只有一种对象 Word。O 和 I 分别写一个零和一个一，Join 把两个字接在一起。例如 Join(I,O) 写的是 10。Bits 告诉 Delta 怎样用这三种写法保存程序。

internalize 从 Flip.twice 出发找出所需定义，编成一个字，再读回来核对。现在 `$saved` 和手写的 Join(I,O) 同属 Word，可以用在 Archive 需要 Word 的地方。想看编码之前的程序，在文件末尾加 `print program(Flip.twice);`。

练习　只把最后一行的 twice 改为 once。verify 会报错，因为保存的是调用两次的程序。再把上一行的 twice 也改成 once，就能通过。

这一课的 verify 核对程序内容。要说明翻转两次是否总能恢复原状，还得研究程序怎样执行。Archive 目前连一条推理规则都没有。

#chapter[第十五课　读一次翻译的执行记录]
上次保存了程序。这次还想知道两次翻转各选了哪一行。运行 `./delta textbook/lessons/15.delta`，看输出末尾的两次 once。
#lesson("15")
#code("Call(Flip.once, Args(On), On, 1, Calls, Off)\nCall(Flip.once, Args(Off), Off, 2, Calls, On)","从最后一行摘出的两个子调用")
第一行读作“给 once 传入 On，拿 On 去匹配，选中第 1 支，没有子调用，返回 Off”。第二次收到 Off，选中第 2 支，返回 On。

`$code` 保存程序，`$run` 还包含这次运行。加一行 `print $run;` 看目标表达式。View 用 Light 写 On，用 Dark 写 Off。没有专门取名的节点用 Raw 存标签，用 Nil 和 Cons 存子项。

练习　把起始状态改为 Off。两个分支的顺序会变成 2、1。试运行 `./delta --brief examples/execution.delta`，看 Audit 怎样用自己的两条规则检查一次翻转。

#chapter[第十六课　在一个程序里选入口]
twice 调用了 once。我们想看这份程序中的 once 怎样处理 On 和 Off。运行 `./delta textbook/lessons/16.delta`。
#lesson("16")
#output("Flip.twice\nFlip.once\nCases(Case(On, Off), Case(Off, On))")
前三行告诉我们，程序从 twice 开始。选中 once 后，第一支把 On 变成 Off，第二支把 Off 变成 On。这里没有给开关设置初始状态，也没有运行翻转。

`program(Flip.twice)` 取出程序和依赖。`entry(program(Flip.twice), Flip.once)` 在这份程序中选中 once。保存的 `$copy` 属于 Archive 的 Data。verify 重新选取同一入口，逐项检查编码。

练习　把 verify 中的整个 entry 调用换成 Flip.once。为什么失败？单独引用 once 时，包里没有调用它的 twice，也没有选取入口的记录。改回原来的 entry 调用即可。

#chapter[第十七课　在证明里写另一门语言的式子]
开关用 On 和 Off 表示状态，指示灯用 Green 和 Red 表示颜色。已知灯是绿的。怎样在灯的系统里写出“灯显示开关打开时对应的颜色”？

运行 `./delta textbook/lessons/17.delta`。
#lesson("17")
#output("PASS Lamp.Check = Shows(Green)\nGreen")
读证明标题时，从 Shows 往里看。它需要一种颜色。`Panel[[On]]` 指明 On 是 Panel 的式子。标题中的 `in Lamp` 给出了目标系统。Delta 找到从 Panel 到 Lamp 的翻译 Signal。翻译表第一行把 On 换成 Green，所以要证的是 Shows(Green)。证明的第 1 行用 Ready 给出了它。

如果另有一份翻译也把开关状态译成灯的颜色，Delta 会列出两个入口。此时可像第 17 行那样写 `Signal.color(On)`，明确选用 Signal 的 color。

练习　只把证明标题里的 On 改成 Off。目标现在是 Shows(Red)，末行仍是 Shows(Green)，会报 `final goal mismatch`。改回 On，再把 `Panel[[On]]` 换成 `Signal.color(On)`，结果与原来相同。

#chapter[第十八课　同一个公式，不同的赋值]
P 在赋值 V 下成立，写成 AtP(V)。换成 W 就写 AtP(W)。怎样只写一次 P → Q，就能分别谈论它在两种赋值下是否成立？运行 `./delta textbook/lessons/18.delta`。
#lesson("18")
#output("If(AtP(W), AtQ(W))\nPASS Study.Instance = If(AtP(V), AtP(V))")
`CPL[[P → Q]]($v)` 分两段读。双括号里写 CPL 公式。外面的 `$v` 是 Study 里的赋值。sat 先把 P 和 Q 分别写成 AtP 和 AtQ，两处都填入同一个赋值，再用 If 连接。把这段写法存成 `$under` 后，填 W 就得到输出第一行。

证明用的是 P → P。翻译给出目标，Refl 提供证明。练习　把 `$under(W)` 改成 `$under(V)`。第一行的两个 W 都变成 V，证明不变。

#chapter[第十九课　两个系统都叫 S，怎样一起用？]
打开 `lessons/modules/left.delta`。第一行给文件里的定义加上共同的名字 Left。
#lesson("modules/left")
另一个文件 `modules/right.delta` 的模块叫 Right。它也有一个系统 S，但它的 Start 给出 Q。试着运行 `./delta textbook/lessons/19.delta`。
#lesson("19")
#output("PASS Right.S.Check = Right.L.Q")
这里只列最后一行。前两条 import 从第十九课所在目录找文件，先检查两份文件里的证明。同一个依赖只运行一次。

在 `Right.S` 中写 `Left.S[[P]]`，Delta 找到 Exchange，把左边的 P 翻成右边的 Q。第 1 行用右边已经证明的 Result 交出证据。翻译本身只给出了目标。

练习　在文件末尾追加 `print Left.S.Result;`，会看到 `Left.L.P`。再把 Result 换成 First。Left 在内部能用 First，但 private 让外面的文件不能按名引用它。

#chapter[练习答案　把修改放回原文件运行]
== 一　交换公理的使用顺序
保留第一课的 language 和 system，替换整个 proof。MP 的第一条前提需要 P → Q，它现在位于第 2 步。
#code("proof Result in S : Q {\n    1. P by Given;\n    2. P → Q by Link;\n    3. Q by MP from 2,1;\n}","替换 01.delta 的证明")
#output("PASS S.Result = Q")
== 二　引用对象名 x
两处都直接写目标公式。这里没有引用脚本里的 `$x`。
#code("proof Other in Demo : x ∈ x {\n    1. x ∈ x by Self;\n}","追加到 02.delta 末尾")
#output("PASS Demo.Other = In(@x, @x)")
== 三　加一条规则，并引用 More.Second
第一段要放在 More 的右花括号之前。第二段追加到已有证明之后，保证引用时 Second 已经通过核验。
#code("rule Back() {\n    premise Q;\n    conclude P;\n}","加入 05.delta 的 More 系统")
#code("proof Return in More : P {\n    1. Q by proof More.Second;\n    2. P by Back from 1;\n}","追加到 05.delta 末尾")
#output("PASS More.Return = P")

#chapter[使用手册　从报错找到要改的位置]
#set text(size: 11pt)
== 常用写法
#table(columns: (auto,1fr),inset: 6pt,stroke: .4pt + luma(175),
[写法],[作用],
[`expr $p : Fm = P;`],[保存表达式并检查类别，后面用 `$p` 引用它。],
[`derive Fm;`],[限定结论类别。省略时允许本语言任何合式表达式作结论。],
[`axiom Given: P;`],[给出无条件起点。可声明形参，不能加前提或侧条件。],
[`rule R($a:Fm)`],[后接花括号。依次写 premise、where 和唯一的 conclude。前两种可省略或重复。],
[`by R from 1,2`],[按前提顺序引用较早的证明行。],
[`by R with $x := P`],[参数无法从目标和前提推得时，显式填写。with 放在 from 后面。],
[`by proof H.Id(Q)`],[将 Q 代入 H 中的证明模板 Id。普通证明省略参数表。],
[`print S.Result;`],[打印具体证明的结论。])
== 按检查顺序排错
#table(columns: (auto,1fr),inset: 6pt,stroke: .4pt + luma(175),
[消息片段],[先检查什么],
[`unknown object`],[引用元变量时漏写了 `$` 吗？若是对象符号，文法里声明过吗？],
[`expected earlier line`],[引用的步骤号必须小于当前步骤号。],
[`conclusion mismatch`],[规则的结论能否匹配当前行写的公式？],
[`premise mismatch`],[前提顺序和重复参数的取值是否一致？],
[`condition rejected`],[检查 where 的实参以及条件返回值。],
[`final goal mismatch`],[比较最后一行和证明标题，尤其注意括号。],
[`Incomplete`],[这次运行资源不足。不能据此判定公式不可推导。])
命令行退出码 0 表示脚本完成，1 表示出错，2 表示资源不足。详细语法见项目根目录的 DML.md。

#chapter[专题　把证明步骤写成策略]

第一课的 MP 先要蕴含式，再要前件。如果你习惯先给前件，可以把交换顺序的工作写一次，取名 Apply。

#code("tactic Apply in S { exact MP 2 1; }\nproof Again in S : Q {\n    1. P → Q by Link;\n    2. P by Given;\n    3. Q by tactic Apply from 2,1;\n}","追加到第一课末尾")

先看第三行。from 2,1 把第 2 行的 P 放在第一个位置，把第 1 行的 P → Q 放在第二个位置。再看 exact MP 2 1。MP 先取第二个输入 P → Q，再取第一个输入 P，恰好得到 Q。

*练习*　如果改用 from 1,2，策略应怎样写？如果每次都用 Link 和 Given，能否省掉前两行？

*答案*　输入已经按 MP 的要求排列，改成 exact MP 1 2 即可。固定使用两条公理时，可以直接写出整棵证明树。

#code("tactic Direct in S { exact MP Link Given; }\nproof Short in S : Q := tactic Direct;","追加到第一课末尾")

试着交换 Link 和 Given 再运行。前提顺序错误，策略会失败。要看如何让一个策略尝试多种证明，打开 examples/proofs/pa-tactics.delta，按顺序读 Arithmetic 的三个分支。

#chapter[专题　把算术目标化简到自反式]

运行下面的例子。先看第一条证明 Nested。

#code("./delta examples/proofs/pa-simp.delta","在项目根目录运行")
#code("tactic Reduce in PA {\n    simp via proof FOL.Backward using (AddZero, MulZero, AddSucc) close Refl;\n}\nproof Nested in PA : (x + Zero) + S(Zero) = S(x) := tactic Reduce;","文件中的策略和第一条证明")

Zero 表示零，S 表示后继。目标左边有两次加法。先找最里面能改写的部分。运行结果中的三个规则名可以这样读。

#code("(x + Zero) + S(Zero) = S(x)\nx + S(Zero) = S(x)          // AddZero\nS(x + Zero) = S(x)          // AddSucc\nS(x) = S(x)                 // AddZero","每次改写后的目标")

最后两边完全相同，close Refl 用自反律证明最后一行。怎样从最后一行得到第一行？via 指定的 FOL.Backward 每次接收一条等式和改写后的证明，沿上表倒走一步。这三步也都要核验。

*练习*　复制示例到同目录，删掉 Reduce 列表里的 MulZero，再试着删掉 AddSucc。哪一次会失败？

*答案*　第一条证明没有用乘法，删掉 MulZero 仍然成功。删掉 AddSucc 后，化简停在第二行，Refl 无法收尾。第二条证明 Product 有自己的规则列表。

#chapter[专题　让两种策略共用一组规则]

上一页的化简策略用到了 AddZero 和 MulZero。如果你还想让 auto 用这两条公理，可以把它们放在一个列表里，取名 Zeros。

#code("ruleset Zeros in PA = (AddZero, MulZero);\nproof Sum in PA : x + Zero = x := auto using Zeros;\nproof Product in PA : x × Zero = Zero := auto using Zeros;","在 PA 中声明并使用规则集")

运行 examples/proofs/pa-rulesets.delta。Sum 选中 AddZero，Product 选中 MulZero。

再看文件末尾的 Combined。这里 simp 先用 MulZero，再用 AddZero。两种策略可以从同一份列表中选择不同的步骤。

#code("proof Combined in PA : (x × Zero) + Zero = Zero :=\n    simp via proof FOL.Backward using Zeros close Refl;","两次改写")

*练习*　怎样让上一页 Nested 的化简策略也能使用 AddSucc，同时保持 Zeros 不变？

*答案*　把 Zeros 和 AddSucc 放在新列表中。

#code("ruleset Arithmetic in PA = (ruleset Zeros, AddSucc);","在 Zeros 声明之后写")

若已经知道几条规则怎样组合成一个推导，仍然可以用 proof schema 保存这段推导。规则集只保存有哪些依据可选。

#chapter[专题　先证明改写需要的条件]

在项目根目录运行下面的例子。Zero 表示零，MulZero 给出任意数乘以零等于零。

#code("./delta examples/proofs/pa-conditional.delta","先运行完整文件")
#code("proof schema ZeroFactor($a:Term,$b:Term) in PA : $a × $b = Zero {\n    1. premise $b = Zero;\n    2. $a × Zero = Zero by MulZero;\n    3. $a × $b = Zero by proof FOL.Backward from 1,2;\n}","已知右因子等于零时才能使用")

怎样证明 x × (x × Zero) 等于零？外层乘积的右因子是 x × Zero。想用 ZeroFactor，就要先证明 x × Zero = Zero。这正是 MulZero 能解决的目标。

#code("tactic ZeroTest in PA { exact MulZero; }\ntactic Reduce in PA {\n    simp via proof FOL.Backward using (proof PA.ZeroFactor, AddZero)\n        discharge ZeroTest close Refl;\n}","discharge 指定谁来证明前提")

打开文件末尾的 Simplify。它用参数 `$t` 代替 x，最后还加了零。策略先生成模板。Use 把 x 代进去，重放全部步骤后才会打印 PASS PA.Use。

*练习*　把 ZeroTest 中的 MulZero 换成 AddZero，为什么会失败？

*答案*　AddZero 的左边是加法，不能证明这里的乘法等式。删除 discharge 也不行，系统要求交代带前提的改写如何取得前提。

#chapter[专题　给每个前提安排证明]

在 examples/proofs/pa-graphs.delta 中，Total 要证明对每一对输入 x、y，存在一个输出。先看库里的策略。

#code("tactic TermGraph in PA {\n    exact proof PA.Value;\n    exact proof PA.Unique;\n    apply Gen { TermGraph; }\n}","theories/classical/pa/graphs.delta")

Gen 从一个公式推出给它加上全称量词的公式。反过来看目标，最外层是 ∀x，先证明去掉这层量词后的公式就够了。这就是一个子目标。花括号里写处理该前提的策略名。

处理 Total 时，TermGraph 先后去掉 ∀x、∀y。此时 Value 能直接证明剩下的存在命题。程序再应用两次 Gen，恢复原来的结论。

*为什么可以再次调用自己？* 每次处理 Gen 的前提，目标都是原目标的严格子树。程序可以在读入文件时检查这一点。

*练习*　运行下面的程序，观察 OBLIGATION、VERIFIED 和 PASS 出现的顺序。

#code("./delta examples/proofs/termination.delta","同样大的目标怎么办")

把 Cold(A) 改成 Hot(A) 没有缩短目标。示例里的 Phase 系统给出了从冷到热算下降的依据。先证明 Delta 生成的目标，再用 verify tactic 登记该证明，最后才可调用 Solve。删去 verify tactic 那行试试。

即使通过验证，若所选理论对下降的解释有误，策略仍可能用尽预算。得到的每个证明仍需在原系统中核验。

#chapter[专题　复合函数的图像]

关系 p 描述 f 的图像，关系 q 描述 g 的图像。复合函数先算 f 再算 g。要从输入 x 到输出 z，就要能找到中间结果 y，使 p(x,y) 和 q(y,z) 都成立。示例用 Via(p,q) 表示这个关系。

#code("./delta examples/proofs/representation.delta","运行图像翻译和两条证明")
#code("tactic Representability in Coding {\n    apply proof Graphs.Composition { Representability; Representability; }\n    auto using BasicGraphs;\n}","见 theories/representability.delta")

读 Composition 的前两行。它分别要求两个函数的图像表示证明。花括号中的第一个策略负责前者，第二个负责后者。遇到基本操作时，auto 从 BasicGraphs 中选用依据。

在文件末尾，GraphOf 先把操作表达式翻译为图像表达式。Defined 检查定义关系，Represented 还要用到图像的全域性与单值性。

*练习*　从 BasicGraphs 中删去 Negation，再运行。它为什么无法沿原来的路径完成证明？

*答案*　Coding 把对角代入和否定的图像可表示性列为假设。组合规则只能从已有依据继续推导。缺少否定的基本依据，就无法处理这个叶子。Incomplete 仅说明这次搜索没有完成。

作为对照，pa-graphs.delta 直接用 PA 的公理和规则证明了算术项图像的存在性和唯一性，包括编码蕴涵所用的算术项。一般公式代入的可表示性还有待证明。
