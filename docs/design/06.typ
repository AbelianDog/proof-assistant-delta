#import "style.typ": *

#topic("6","第六章　可运行实验",first:true)
每个实验都从仓库根目录单独启动。长命令的反斜线表示在 POSIX shell 中续行。在 PowerShell 中请去掉续行符，将各行用空格连成一行。代码框右上角的路径和行号标明节选范围，执行时加载完整文件。

#context {
  let labs=query(heading.where(level:2)).filter(h=>h.location().page()>here().page()).slice(0,27)
  set text(size:10pt)
  grid(columns:(1fr,1fr),column-gutter:10pt,row-gutter:10pt,
    ..labs.enumerate().map(pair=>{
      let (i,item)=pair
      link(item.location())[#text(fill:teal,font:mono,size:8pt)[#(if i < 9 {"0"} else {""})#str(i+1)] #item.body #h(1fr)#item.location().page()]
    }))
}

#v(6pt)
#note("建议顺序")[01–10 练习语言和证明。11–18 跟踪翻译和内部化。19 处理模块。20–27 在具体的数学项目里追查每个结果所依赖的系统。]
#refline("textbook/lessons · theories/samples · theories/glivenko · theories/classical/pa")

#topic("6.1","从空文件到第一份证明",first:false)

把第 1 行证明的蕴含式与规则的第一条 premise 对齐，再寻找前件。

#file("textbook/lessons/01.delta",a:1,b:19,size:8pt)

#code("./delta textbook/lessons/01.delta",lang:"sh",size:8pt)

#code("PASS S.Result = Q",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[交换 from 后的两个编号。失败说明有序前提不能视作集合。]

#refline("textbook/lessons/01.delta")

#topic("6.2","分清 x 和 $x",first:false)

先预测四条 print 的结果。对象名 x 和保存了 y 的元变量使用两张不同的名字表。

#file("textbook/lessons/02.delta",a:6,b:19,size:8pt)

#code("./delta textbook/lessons/02.delta",lang:"sh",size:8pt)

#code("PASS Demo.Test = In(@y, @y)",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[末行两个 `$x` 都展开成 y。把其中一个换成对象名 x，就无法同时满足 Self 的两次出现。]

#refline("textbook/lessons/02.delta")

#topic("6.3","实例化恒等证明",first:false)

Id 的第 4 行先消掉最外层蕴含，第 5 行再消掉内层蕴含。

#file("textbook/lessons/03.delta",a:14,b:27,size:8pt)

#code("./delta textbook/lessons/03.delta",lang:"sh",size:8pt)

#code("PASS H.Instance = Imp(Imp(P, Q), Imp(P, Q))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[用复合公式代入时，整棵树占据一个参数位置。数一数末行输出中 Imp 出现了几次。]

#refline("textbook/lessons/03.delta")

#topic("6.4","让计算拒绝一个实例",first:false)

even 每次递归减少两个点，最短的两个输入直接分支。

#file("textbook/lessons/04.delta",a:11,b:23,size:8pt)

#code("./delta textbook/lessons/04.delta",lang:"sh",size:8pt)

#code("PASS Pairs.Two = Dot(Dot(End))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[在标题和证明行一起去掉一个点。检查失败来自条件。若仅改标题，还会混入目标不符的问题。]

#refline("textbook/lessons/04.delta")

#topic("6.5","复用父系统证明",first:false)

沿着 extends 找原系统，再看新规则或公理是在何处出现的。

#file("textbook/lessons/05.delta",a:1,b:17,size:8pt)

#code("./delta textbook/lessons/05.delta",lang:"sh",size:8pt)

#code("PASS More.Second = Q",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[试着倒过来引用。先找子系统中新增的规则，判断父系统能否解释这份推导。]

#refline("textbook/lessons/05.delta")

#topic("6.6","扩大规则的适用范围",first:false)

Old 和 Wide 导入同一个模式。观察两个实例分别用了哪种构造子。

#file("textbook/lessons/06.delta",a:9,b:22,size:8pt)

#code("./delta textbook/lessons/06.delta",lang:"sh",size:8pt)

#code("PASS B.Broad = Plus.Imp(Plus.P(@Plus.x), Plus.P(@Plus.x))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[把 Broad 里的 Wide 换成 Old。P 是扩张后才有的构造子，原来的语言无法接收它。]

#refline("textbook/lessons/06.delta")

#topic("6.7","把证明送入目标公式",first:false)

从最后一条规则提取一个编号，然后把编号放在目标谓词的第二个位置。

#file("textbook/lessons/07.delta",a:15,b:27,size:8pt)

#code("./delta textbook/lessons/07.delta",lang:"sh",size:8pt)

#code("Is(@x, Zero)",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[改用 Second 证明 B，预测结果会多出一个 Next。目标系统是否能证明该结果是另一个问题。]

#refline("textbook/lessons/07.delta")

#topic("6.8","增加二元关系",first:false)

先固定 Edge 的元数，再固定其第一个实参，得到只需填写一个位置的缩写。

#file("textbook/lessons/08.delta",a:14,b:23,size:8pt)

#code("./delta textbook/lessons/08.delta",lang:"sh",size:8pt)

#code("PASS Demo.Identity = Imp(Edge(Home, @y), Edge(Home, @y))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[删掉 Edge 的第二个实参。此时应检查关系的元数，毋须修改 Id。]

#refline("textbook/lessons/08.delta")

#topic("6.9","从三条已知事实推两步",first:false)

先读 Twice 的三条 premise，再逐项对照调用处的三个行号。

#file("textbook/lessons/09.delta",a:10,b:22,size:8pt)

#code("./delta textbook/lessons/09.delta",lang:"sh",size:8pt)

#code("PASS S.Result = C",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[调换第 2、3 项引用。检查中间公式 B 为何不再能同时满足两次 MP。]

#refline("textbook/lessons/09.delta")

#topic("6.10","控制名字的拼写",first:false)

区分固定名字 p、q 和尚需登记的单个大写字母。

#file("textbook/lessons/10.delta",a:1,b:15,size:8pt)

#code("./delta textbook/lessons/10.delta",lang:"sh",size:8pt)

#code("PASS Logic.Example = Imp(@P, Imp(@q, @P))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[试把 X 换成 P。拼写虽符合 Name，P 已经被 Atom 使用。]

#refline("textbook/lessons/10.delta")

#topic("6.11","逐条翻译推导",first:false)

目标系统里有两份已经核验的证明。只有一份的结论等于 A 的像。

#file("textbook/lessons/11.delta",a:6,b:19,size:8pt)

#code("./delta textbook/lessons/11.delta",lang:"sh",size:8pt)

#code("PASS End.Again = C",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[把 Output 换成 Wrong。输出证明本身成立，调用仍因目标不符失败。]

#refline("textbook/lessons/11.delta")

#topic("6.12","比较恒等和两次翻转",first:false)

从 On 出发，分别走一步、两步、零次改动。下方摘录末次输出。

#file("textbook/lessons/12.delta",a:1,b:18,size:8pt)

#code("./delta textbook/lessons/12.delta",lang:"sh",size:8pt)

#code("keep  On ↦ On    [$same : State]",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[把输入换为 Off。比较两次翻转与 keep 的结果，说明为什么两次实验仍不构成一般证明。]

#refline("textbook/lessons/12.delta")

#topic("6.13","读取系统规则表",first:false)

给同一个读取程序两份系统定义。先预测继承来的 Start 是否计入 Two。

#file("textbook/lessons/13.delta",a:1,b:18,size:8pt)

#code("./delta textbook/lessons/13.delta",lang:"sh",size:8pt)

#code("2",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[输出先为 1 后为 2。若加第三条规则，需扩充 size 的分支。]

#refline("textbook/lessons/13.delta")

#topic("6.14","把程序保存成字",first:false)

目标语言只有两个位值和拼接操作。先保存程序，再按相同入口核对。

#file("textbook/lessons/14.delta",a:8,b:16,size:8pt)

#code("./delta textbook/lessons/14.delta",lang:"sh",size:8pt)

#code("VERIFIED $saved = Bits(Flip.twice)",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[将 verify 的入口换成 Flip.once。想一想这次改变的是程序还是输入。]

#refline("textbook/lessons/14.delta")

#topic("6.15","查看一次执行",first:false)

同一个表示可接收程序或本次运行。末行输出很长，下方只取开头。

#file("textbook/lessons/15.delta",a:13,b:26,size:8pt)

#code("./delta textbook/lessons/15.delta",lang:"sh",size:8pt)

#code("ExecutionV1(Code(ProgramV1(Flip.twice, Tran…",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[对比两处 internalize。加入实际参数后，记录才能描述这一次的中间调用。]

#refline("textbook/lessons/15.delta")

#topic("6.16","在依赖中切换入口",first:false)

先打包 twice，再把焦点移到它调用的 once。读取该入口的分支。

#file("textbook/lessons/16.delta",a:10,b:24,size:8pt)

#code("./delta textbook/lessons/16.delta",lang:"sh",size:8pt)

#code("VERIFIED $copy = Read.save(entry(program(Flip.twice), Flip.once))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[对比前两次打印的名字。入口变化并不要求重写整份依赖包。]

#refline("textbook/lessons/16.delta")

#topic("6.17","把源对象写进目标",first:false)

证明标题中有两个语言环境。用笔标出切换到 Panel 和返回 Lamp 的位置。

#file("textbook/lessons/17.delta",a:1,b:21,size:8pt)

#code("./delta textbook/lessons/17.delta",lang:"sh",size:8pt)

#code("Green",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[把 On 换成 Off。译文会要求 Red，Ready 只能给出 Green。]

#refline("textbook/lessons/17.delta")

#topic("6.18","给译文一个赋值",first:false)

先用 W 构造一个具体值，再用 V 实例化证明。两次调用的目标参数彼此独立。

#file("textbook/lessons/18.delta",a:14,b:30,size:8pt)

#code("./delta textbook/lessons/18.delta",lang:"sh",size:8pt)

#code("PASS Study.Instance = If(AtP(V), AtP(V))",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[把 W 放进源式。CPL 的文法里没有这个赋值构造子，应当在右侧圆括号传参。]

#refline("textbook/lessons/18.delta")

#topic("6.19","并用两个同名系统",first:false)

读取两个模块文件，比较其中同名的 S 和不同的 Result。

#file("textbook/lessons/19.delta",a:1,b:12,size:8pt)

#code("./delta textbook/lessons/19.delta",lang:"sh",size:8pt)

#code("PASS Right.S.Check = Right.L.Q",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[交换两个导入指令的次序。限定名继续指向原来的模块。]

#refline("textbook/lessons/19.delta")

#topic("6.20","ZF、ZFC 与 ZFCI",first:false)

同一个文件出现三种系统限定。先检查每条 proof 的 in，再检查它使用的公理。

#file("examples/proofs/zf-axioms.delta",a:13,b:24,size:8pt)

#code("./delta --brief theories/sets.delta theories/fol.delta \\\n  theories/checks/sets-conditions.delta theories/zf.delta \\\n  examples/proofs/zf-axioms.delta",lang:"sh",size:8pt)

#code("PASS ZFCI.Large",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[Large 依赖 Inaccessible。不能把这个结果列为 ZF 的核验成果。]

#refline("examples/proofs/zf-axioms.delta")

#topic("6.21","Hoare 循环的后置条件",first:false)

先指出循环不变式，再看退出测试怎样参与后置条件的推导。

#file("examples/proofs/hoare-programs.delta",a:30,b:46,size:8pt)

#code("./delta --brief theories/hoare.delta \\\n  examples/proofs/hoare-programs.delta",lang:"sh",size:8pt)

#code("PASS Hoare.Countdown",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[末行用 Consequence 调整断言。仅从这个三元组不能读出一个循环终止证明。]

#refline("examples/proofs/hoare-programs.delta")

#topic("6.22","从经典推导到 IPC",first:false)

检查被转换的证明引用，再读目标 IPC 中使用译后结果的行。

#file("theories/glivenko/example.delta",a:51,b:67,size:8pt)

#code("./delta --brief --fuel=30000000 theories/glivenko/main.delta",lang:"sh",size:8pt)

#code("PASS IPC.CheckImage",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[区分对一个经典结论作双重否定和构造该译文的直觉主义证明。最后输出来自入口的后续检查。]

#refline("theories/glivenko/example.delta")

#topic("6.23","CPL 编码的全定义性",first:false)

留意公式中的两个量词。这一次目标明确要求每个输入都有一个输出。

#file("theories/classical/pa/derived-totality.delta",a:15,b:24,size:8pt)

#code("./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta \\\n  theories/classical/pa/logic.delta \\\n  theories/classical/pa/substitution.delta theories/classical/pa/pa.delta \\\n  theories/classical/pa/encoding.delta theories/fold-logic.delta \\\n  theories/classical/pa/study.delta \\\n  theories/classical/pa/fold-proofs.delta \\\n  theories/classical/pa/derived-totality.delta",lang:"sh",size:8pt)

#code("PASS Folds.FormulaTotal",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[看清 in Folds。程序源自向 PA 的编码，关于执行的定理在 Folds 内核验。不能把它登记为 PA 的定理。]

#refline("theories/classical/pa/derived-totality.delta")

#topic("6.24","E 的步数表示",first:false)

把可达理解为存在步数 k 使长度等于步长乘 k。比较偶数的另一种写法。

#file("theories/samples/unary/pa.delta",a:55,b:63,size:8pt)

#code("./delta --brief --fuel=5000000 theories/classical/pa/logic.delta \\\n  theories/classical/pa/substitution.delta theories/classical/pa/pa.delta \\\n  theories/classical/pa/addition.delta theories/samples/unary/source.delta \\\n  theories/samples/unary/pa.delta",lang:"sh",size:8pt)

#code("PASS PA.Complete",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[文件后半还证逆向。核验对象是 PA 中给定的两个算术公式，编码与原推导的对应需单独审阅。]

#refline("theories/samples/unary/pa.delta")

#topic("6.25","E 的集合表示",first:false)

取封闭集合族的交，再证它与偶数集互相包含。观察同一源对象怎样根据位置选定译法。

#file("theories/samples/unary/sets.delta",a:48,b:64,size:8pt)

#code("./delta --brief --fuel=5000000 theories/samples/unary/source.delta \\\n  theories/samples/unary/sets.delta",lang:"sh",size:8pt)

#code("PASS Sets.Complete",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[逆向使用 Sets 自己的 Induct。对照上页，比较两个目标系统各自提供了哪些推理资源。]

#refline("theories/samples/unary/sets.delta")

#topic("6.26","从 λ 项到 SKI",first:false)

先看 Walk 如何记录遍历，再看 reduce 交出的归约证明怎样用于 Check。

#file("theories/samples/ski/check.delta",a:2,b:16,size:8pt)

#code("./delta --brief --fuel=5000000 theories/samples/ski/main.delta",lang:"sh",size:8pt)

#code("PASS SKI.Shadow",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[Shadow 的内层使用相同编号。这个遮蔽实例通过，尚不能据此概括所有 λ 项。]

#refline("theories/samples/ski/check.delta")

#topic("6.27","对偶与往返",first:false)

外层和内层都写 L。由内向外读，每层都进行一次翻译。

#file("theories/samples/duality/dual.delta",a:61,b:73,size:8pt)

#code("./delta --brief --fuel=5000000 theories/samples/duality/lattice.delta \\\n  theories/samples/duality/dual.delta",lang:"sh",size:8pt)

#code("PASS L.Recover",lang:"text",caption:"输出节选",size:8pt)

#note("复核")[末行给出手写的原式作为对照。Recover 核验这个实例。若要证明一般对合律，须先选择能量化输入的系统。]

#refline("theories/samples/duality/dual.delta")
