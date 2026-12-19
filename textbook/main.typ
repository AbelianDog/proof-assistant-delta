#import "typst-template/template.typ": *
#import "typst-template/callout.typ": *
#import "@preview/zh-format:0.1.0": *
#show: template
#show: zh-format
#set page(paper: "a4", margin: (x: 21mm, y: 19mm),
  footer: [Delta 0.5.0 · DML 入门 #h(1fr) #context counter(page).display()])
#set text(size: 12.5pt, lang: "zh", features: ("calt": 0))
#set par(leading: 0.75em)
#let code(s, label) = {
  set text(size: 10.5pt)
  Code(s.trim(), label: label)
}
#let lesson(n) = code(read("lessons/" + n + ".dml"), n + ".dml")
#let chapter(title) = {
  pagebreak()
  heading(level: 1, title)
}
#center-title[从第一棵树到第一份推导]
#align(center)[Delta 0.5.0 · DML 动手教程]
#v(1em)
给你一排点，每次只能在左边添两个。从空行开始，能写出四个点吗？你大概已经想到了怎么做。我们要把这个“怎么做”写成一份别人也能逐步核对的记录。

接着，我们只改一条规则，看看同一句话在两个系统中会得到怎样不同的待遇。读完这本小册子，你还会把一份推导变成另一套规则能接受的推导。

#outline(title: [学习路线], depth: 1, indent: 0pt)
#v(1em)
#Definition[怎样用这本书][
不需要学过形式逻辑。准备一台能运行 Delta 的电脑和一个纯文本编辑器。每课先猜输出，再敲代码，最后做练习。代码框左边的数字只是行号。答案集中在书末，建议先保留自己的尝试。
]

== 配套文件
在项目根目录打开终端，进入配套目录，按顺序传入想读的各课。下面演示读到第三课。读第四课就在末尾追加 `04.dml`，依此类推。读完用 `cd ../..` 回到根目录。没有可执行文件时，先读下一页。
#code("cd textbook/lessons\n../../delta.exe 01.dml 02.dml 03.dml", "PowerShell · Linux 下去掉 .exe")

#chapter[起步 · 让 Delta 读到你的文件]
打开项目文件夹，你应该能看到 `src`、`examples` 和 `textbook`。在这里打开终端。下面的命令都从这个目录运行。终端负责启动 Delta，DML 文件负责告诉 Delta 做什么。

== 第一步　准备可执行文件
已有 `delta.exe` 或 `delta` 可以跳过编译。否则先运行 `g++ --version`。如果终端找不到它，请先安装支持 C++17 的编译器。Windows 可用 MSYS2 的 UCRT64 工具链，重新打开能找到 g++ 的终端。
#code("g++ -std=c++17 -O2 src/main.cpp -o delta.exe", "Windows · PowerShell")
#code("g++ -std=c++17 -O2 src/main.cpp -o delta", "Linux · 终端")
编译成功时可能没有输出。检查当前目录是否出现了可执行文件。

== 第二步　做一个十秒钟的实验
新建纯文本文件 `work.dml`，按 UTF-8 无 BOM 保存。确认文件名末尾没有多出来的 `.txt`。只写下面两行。
#code("print eq(A, A);\nassert eq(A, A);", "work.dml")
#code(".\\delta.exe work.dml", "Windows · 运行")
#code("./delta work.dml", "Linux · 运行")
第一行显示 `true`。第二行显示 `PASS`、文件名和行号。`eq` 比较两棵树，`print` 显示结果，`assert` 要求结果为真。这里的 `A` 只是一个标签。
#Exercise[只把第二行的最后一个 `A` 改成 `B`。再运行一次。第一行还会显示吗？看到 `assertion failed` 时，说明你已经能让 Delta 发现并报告一次失败。]

#chapter[第一课 · 把点写成树]
清空 `work.dml`，写入下框。以后每课把新的代码接在文件末尾，保存后仍用上一页的命令运行。每次启动都会从第一行重新执行。你也可以按首页说明直接运行配套文件。
#lesson("01")
== 从内向外读
`language` 为一套书写规则取名。第 2 行读作“一段 Word 可以是 End，也可以是把已有的一段 Word 放进 Dot 中”。竖线分开两种写法。`End` 没有孩子，`Dot` 有一个孩子，括号标出孩子的位置。
#align(center)[#table(columns: (auto,auto,auto), inset: 7pt,
[纸上画的点], [DML 写法], [最外层],
[空行], [`End`], [End],
[●], [`Dot(End)`], [Dot],
[● ●], [`Dot(Dot(End))`], [Dot])]
`let` 给已经算出的值取名。第 5 行找到 `one` 的值，再在外面包一层。第 6 行会显示 `Dot(Dot(End))`。第 7 行用另一种写法检查同一结果。注意每条语句末尾的英文分号。
#Remark[单独打印一棵树时，解释器允许你临时拼装标签。后面把它作为规则参数提交时，解释器才会按照声明检查它是不是合格的 Word。]
#Exercise[用 `two` 写一行 `let three = ...;`。打印它，再用不含 `one` 和 `two` 的写法检查它。]

#chapter[第二课 · 规定哪些点列能得到认可]
三个点完全写得出来。可从空行开始，每次添两个点，能得到三个点吗？先把允许的动作写清楚。
#lesson("02")
#Definition[判断与规则][
`judgment Even(Word)` 规定我们可以提出什么样的判断。`Even(one)` 和 `Even(two)` 都可以提出。哪一个能得到支持，要看后面的规则。
]
第 3 至 5 行给出起点。`Zero` 不需要参数和前提，直接给出 `Even(End)`。这种零前提规则也叫公理。

第 6 至 9 行给出走法。`w:Word` 让你任选一段合格的点列填进 `w`。`premise` 是你必须先取得的判断，`conclude` 是满足要求后得到的判断。两处的 `w` 必须是同一棵树。

第 11 行记下“使用 Pairs 的 Zero 规则”。`Args` 和 `From` 分别是空的参数表和空的前提记录表。`infer` 核验这份记录，成功后打印出的判断是 `Even(End)`。
#Exercise[在纸上把 `AddTwo` 里的 `w` 全部换成 `End`，分别写出需要的前提和可以得到的结论。哪份已有记录可以提供这个前提？]

#chapter[第三课 · 提交一份四个点的推导]
#lesson("03")
先看第 1 行。`Step` 的四个位置依次回答“在哪个系统、用哪条规则、填什么参数、拿什么支持前提”。`Args(End)` 选定起点，`From(z)` 交出起点成立的记录。
#code("q  AddTwo   w = Dot(Dot(End))\n  p  AddTwo   w = End\n    z  Zero", "从最后一步往下查")
从上往下读这棵树，能看出每一步依赖谁。从下往上读，就能复原点列怎样从零个变成两个，再变成四个。`infer` 告诉你实际推出了什么。`check` 还要求它与第三个参数指定的目标完全相同。

== 亲手拆坏它，再修好
临时把第 4 行的 `From(p)` 改成 `From(z)`。第 5 行核验时会出现 `premise mismatch`。因为你选的是 `two`，需要 `Even(two)`，交出的 `z` 只能给出 `Even(End)`。

恢复第 4 行，再把第 5 行的目标改成 `Even(two)`。这次是 `goal mismatch`。每一步都合法，只是实际结论有四个点。恢复原目标继续。
#Exercise[从 `q` 出发构造六个点的推导 `r`。先写出最后一步所需的 `Args`，再填 `From`。用 `check` 核验六个点的目标。]

#chapter[第四课 · 用程序检查一个条件]
还有一种办法判断点数是否为偶数。每次擦掉两个点，最后剩零个就回答真，剩一个就回答假。把这个过程写成函数。
#lesson("04")
`fn` 声明函数，箭头右侧的 `Bool` 表示结果只能是真或假。`match` 从上往下试。遇到 `Dot(Dot(t))`，就把剩下的部分叫作 `t`，重新调用函数。试着用三个点跟一遍，第一次剥掉两个，第二次命中单点分支。

注意大小写。`even(two)` 是一次计算，`Even(two)` 是 Pairs 里的判断。第 10 行开始建立另一个系统，把计算明确写进规则的 `where`。只有结果为真，才能用 Test 得出 `Pass(w)`。
#Exercise[把第 17 行的 `two` 换成 `one`。为什么第 18 行先报 `condition rejected`，而没有走到目标比较？试完还原。]

#chapter[第五课 · 只改一条规则]
如果“Even”这个名字本身就保证点数是偶数，下面的脚本应该失败。请先猜哪一行会失败，再运行。
#lesson("05")
所有断言都会通过。`More` 继承 Pairs 的判断和规则，另加一条公理 Single。这个公理直接允许我们取得单点的判断。第 8 行仍能算出单点测试为假，因为函数的定义没有改变。
#Definition[在什么系统中成立？][
读到 `Even(one)` 时，追问一句“是谁允许的？”在 More 中，可以指给别人看 Single 这条规则。若写成 `Step(Pairs, Single, Args, From)` 再交给 Pairs 核验，就会收到 `unknown rule`。
]
第 4 行的 `lift` 先检查旧推导，然后把每一步的系统标签换成 More，再检查结论是否保持。这样做有依据，因为 More 保存了 Pairs 的全部规则。

反过来，即使某份推导恰好只用到了旧规则，`lift` 也不会沿继承链倒走。若要研究从扩张系统返回原系统的办法，需要另行构造转换。
#Exercise[在 More 里用 Single 和 AddTwo 推出三个点的判断。再问自己，第 8 行提供的计算结果能否撤销这份推导？]

#chapter[第六课 · 把推导交给另一套规则]
现在回到原来的 Pairs。我们已经有了四个点的推导 `q`。ByTest 没有 AddTwo，只认识 Test。怎样让它检查同一个点列？
#lesson("06")
`translation` 给出源系统、目标系统和一组程序。外部用 `Convert.go` 调用其中的函数。`Proof` 参数只要求输入有 Step 标签，所以第 3 行仍要调用 `infer` 检查源记录。

如果核验得到 `Even(w)`，模式就把其中的点列取出来。第 4 行把点列交给目标规则 Test。输出里只剩一步，因为 Test 可以直接对整个点列计算。
#code("Step(ByTest, Test,\n     Args(Dot(Dot(Dot(Dot(End))))), From)", "为便于阅读，将输出折成两行")
#Remark[假如第 4 行总是返回空点列的证书，目标系统仍会承认它。第 10 行却会发现空点列和四个点不同。这就是为什么要核对预期结论。]
#Exercise[把 `Args(w)` 改成 `Args(End)`，检查上面的预测。还原后再把输入 `q` 换成 `p`，目标也相应改为两个点。]
这两次成功各自支持一个具体输入。要讨论程序能否处理所有合格输入，还得给出适用范围和一般论证。

#chapter[第七课 · 让公式读起来像数学]
最后试一种有变量的语言。假设你经常要写“每个属于 a 的东西也属于 b”。我们给这段文字约定一个短写法。
#lesson("07")
`indexed` 允许列出的名字及其数字后缀。引号中的是纸面符号，`as` 后面是树的标签。60 高于 20，所以先组合属于关系，再组合蕴含。`non` 拒绝同级连写，`right` 让连续蕴含向右结合。量词从逗号后一直管到公式末尾。

`abbr` 保存一段可展开的模板。比较两次输出，先找到量词所绑定的名字，再看第一个 In 的右孩子。
#code("All(@z, Imp(In(@z, @x), In(@z, @y)))\nAll(@x0, Imp(In(@x0, @z), In(@x0, @y)))", "两个展开结果")
第二次的实参恰好叫 z。如果仍写“对所有 z，z 属于 z …”，原来想指的那个集合就被量词遮住了。解释器把量词和它管的出现一起改成 x0，留下实参 z。

为什么这里写 `@z`？第二课已经用 `let z` 保存了一份推导。裸写 `z` 会取到那份 Step 记录。`@z` 明确指语言里的对象名。这个区别在多文件共用名字表时尤其有用。
#Exercise[试试 `Sub(x,z)` 和 `Sub(x,@z)`。若只运行这一课，两者的差别还在吗？]

#chapter[练习参考 · 先解释，再运行]
下面各段都以还原后的课文为起点。若已自己定义了同名变量，替换原来的尝试即可，重复声明会失败。
#code("let three = Dot(two);\nprint three;\nassert eq(three, Dot(Dot(Dot(End))));", "第一课 · 由内向外包三层")
第二课需要 `Even(End)`，它由 `z` 提供。结论是 `Even(Dot(Dot(End)))`，这正是第三课 `p` 的结论。
#code("let four = Dot(Dot(two));\nlet r = Step(Pairs, AddTwo, Args(four), From(q));\nassert check(Pairs, r, Even(Dot(Dot(four))));", "第三课 · 参数填四个点")
第四课中 Test 先检查 `even(one)`，结果为假，无法取得判断。只有取得判断后才能比较目标。
#code("let odd = Step(More, AddTwo, Args(one), From(extra));\nassert check(More, odd, Even(Dot(Dot(one))));", "第五课 · 从单点出发")
函数的返回值不能撤销 More 的规则。第六课故意返回空点列时，失败发生在目标比较。换成两个点可写成下面这一行。
#code("assert check(ByTest, Convert.go(p), Pass(two));", "第六课 · 核对同一输入")
第七课单独运行时没有第二课的 `let z`，裸名会指向对象名。把多个文件按顺序加载时，先前的声明会影响后面的名字解析。
#Definition[下一次实验][
另起一个进程运行 `examples/extension.dml`。找出 OldId 和 Id 两条规则。把使用新谓词的 Id 换成 OldId，猜一猜为什么原范围容不下新谓词。再读 DML 手册第三节，查找 `reinstantiate` 的作用。
]
