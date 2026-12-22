# Delta.Syntax 是什么？怎样用一份翻译研究另一份翻译？

按 Delta 0.23.0 的实际行为讲解。前六节可以跟着运行，最后两节讨论设计选择和还没有实现的部分。只想看一条完整的数学论证，可以从第四节开始。

## 一、从同一个问题的三种问法开始

我们写了一个翻译 G。给它一个经典命题公式 A，它在 A 外面加两层否定，得到直觉主义命题语言中的公式。

1. **把排中律交给 G，得到什么？** 给程序一个具体输入，运行一次即可。
2. **G 到底是怎样写的？** 拿到它的定义，查看参数、分支和用到的缩写。这个问题不需要输入公式。
3. **会不会有两个不同的公式，经过 G 得到完全相同的式子？** 这次要研究 G 对任意输入的作用。我们得说清楚在哪个理论里推理，怎样在这个理论里写出 G，以及依据什么规则得出结论。

`Delta.Syntax` 直接解决第二问，并让第三问有了一个可靠的起点。我们可以让 Delta 从已经加载的定义中取出 G，交给另一个翻译处理。这样就不用凭记忆在研究理论里重写一遍 G，再希望两份定义碰巧相同。

这里最容易误解的是“另一个翻译”。先把两次工作的输入写在纸上。

```text
第一次    一条公式 A     ── Glivenko.formula ──→  一条公式 ¬¬A
第二次    上面那个程序的定义 ── Inspect.book ────→  一份描述该程序的数据
```

第二次的输入是第一行**箭头上写的东西**。即使从来没有给 G 传过一个公式，也可以做第二件事。这和把第一行的输出再翻译一次有根本区别。

## 二、内核里本来就有树，为什么还要 Delta.Syntax？

写下 `P(0) → Bot`，解析器按照 IPC 的文法把它读成下面的结构。

```text
Imp
├── P
│   └── 0
└── Bot
```

在 [C++ 源码](src/core.hpp) 里，Tree 只有两个主要成员。tag 记这个位置写的名字，args 依次保存下面的各棵子树。上面这棵树打印成 `Imp(P(0), Bot)`。左右顺序有意义。交换两边就得到另一棵树。

单凭这棵树，Delta 不知道蕴涵的真值表，也不知道能否从这条公式推出别的公式。甚至它是不是一条公式，都得查所选语言有没有声明 Imp、P 和 Bot，以及各自需要什么参数。推导还要另外查系统的规则。

Delta 也用树保存程序。比如，一个分支可以写成 `Case(On, Off)`。它和 `Imp(P(0), Bot)` 在 C++ 里都能装进 Tree。前者是程序的一部分，后者是 IPC 语言中的公式。两者能做什么，由使用它们的地方决定。

现在假设你想在 Delta 文件里写一个翻译，读出另一个程序的第二个分支。你遇到的第一个问题是，C++ 里有一个 Tree，并没有告诉你在 Delta 文件里该写什么才能拿到它。第二个问题是，哪怕拿到了这个分支，其中用到的名字到哪里查？

这就是公开接口要解决的事。它规定用户能引用哪些定义、得到怎样的有限数据、用什么操作读取，以及遇到尚不支持的内容时在哪里停下。

| 名字 | 可以把它理解成什么 | 本例中做的事 |
|---|---|---|
| `Tree` | 实现保存有序句法结构的方式 | 保存公式、分支、程序包等 |
| `Delta.Syntax` | 可以写在 translation 左边的内建来源名 | 让翻译读取已引用的程序 |
| `Code` | 元层保存整份引用所用的数据类别 | 保存 G 的程序包 |
| `Ast` | 元层可供程序拆看的一般树数据 | 保存取出的分支表 |
| `Contexts` | 项目里用 Delta 写出的一个研究系统 | 在自己的语言中谈论 G，按自己的规则核验证明 |
| 拟议的 `Syntax` | 希望以后能共同使用的句法理论库 | 将不同项目反复需要的句法推理放到一起 |

日常说“内核里的 Syntax”时，最好想清楚自己是在问树长什么样，还是问用户如何引用它。0.23 没有把 C++ 的内存布局交给脚本，也没有预装一个会证明数学定理的 Syntax 系统。

## 三、亲手取出一份程序

打开[第十六课](textbook/lessons/16.delta)。文件很短，可以一边看一边在项目根目录运行。Windows 下把命令里的 `./delta` 换成 `.\delta.exe`。

```sh
./delta textbook/lessons/16.delta
```

### 1. 为什么不只保存一行函数体？

```delta
translation Flip: S -> S {
    fold once: State -> State { On => Off; Off => On; }
    compose twice = Flip.once then Flip.once;
}
```

twice 做两次翻转。只看到它用了两次 once，你仍不知道 once 怎样工作。用下面这行把程序取出来。

```delta
snapshot $p = program(Flip.twice);
```

在课文末尾加上 `print $p;`，会看到下面这棵树。这里只调整了换行和缩进。

```text
Code(
  ProgramV1(Flip.twice, Translation(Flip, Endpoints(S, S))),
  Dependencies(
    System(S, Language(Switch, Sort(State), Ctor(On, State), Ctor(Off, State))),
    Function(Flip.once, Params($value(State)), State, $value,
      Case(On, Off), Case(Off, On)),
    Function(Flip.twice, Params($value(State)), State, $value,
      Case(_, Flip.once(Flip.once($value))))
  )
)
```

先读第一行里面的 ProgramV1。它记着从哪里开始，以及 Flip 从哪个系统翻到哪个系统。再读 Dependencies。这里有 S 的定义，还有 once 和 twice 的实际写法。沿着最末一行的调用名往上找，就能找到 once。

这也解释了为什么源文件里明明写的是 compose，读出来却出现了嵌套调用。**引用的是编译后供 Delta 使用的定义。** 有些写法已经展开，有些名字仍需在包里查找。文件的注释、空格和排版不属于这份引用。

如果程序递归调用自己，包里也只需放一份函数定义，调用处留名字即可。有限的程序文本可以描述一次永远不返回的计算。把文本收集完毕并不能证明它会停机。

### 2. 怎样在同一份程序里切换阅读位置？

```delta
snapshot $f = entry($p, Flip.once);
```

这句话的意思是“仍拿着刚才那份程序，现在看其中的 once”。三种操作看起来很像，得到的内容却有差别。

| 操作 | 现在看谁 | 还保留 twice 吗 |
|---|---|---|
| `program(Flip.twice)` | twice | 保留 |
| `entry($p, Flip.once)` | once | 保留，原包不变 |
| `program(Flip.once)` | once | 这个例子里不保留，once 没用到 twice |

如果一个名字不在这份包里，entry 会拒绝它，即使当前环境中恰好另有同名定义。要在原包中再选一个入口，仍从 `$p` 开始。

### 3. translation 怎样读它？

```delta
translation Read: Delta.Syntax -> Archive {
    map name($p:Code)->Ast { entryOf($p) }
    map cases($p:Code)->Ast { branchesOf($p) }
}
```

这是课文中 Read 的节选。翻译头左边写 Delta.Syntax，说明我们要处理程序句法。右边的 Archive 是用户声明的目标系统。这里的两个 map 先返回供脚本查看的 Ast。此时还没有产生 Archive 中的对象。

```delta
print Read.name($p);
print Read.name($f);
print Read.cases($f);
```

```text
Flip.twice
Flip.once
Cases(Case(On, Off), Case(Off, On))
```

注意这里有两个作用范围。map 括号里的 `$p` 是形参，调用 `Read.cases($f)` 时它拿到的是 `$f` 保存的值。分支表依次列出 On 和 Off 两种情况。程序没有实际翻转任何开关。

想查别的部分，可在同一翻译中把 branchesOf 换成 definitionOf、parametersOf、resultOf 或 subjectOf。packageOf 返回选取入口之前的整份包。[手册](DML.md)列出了这些操作。

### 4. 为什么已经拿到了树，还要写 encoding？

看课文中目标语言的全部声明。

```delta
language Records { Data ::= Nil | Cons(Data,Data) | Raw(nat,Data); }
system Archive using Records {}
```

Archive 里能写 Nil、Cons 和 Raw。它根本没有名叫 Function 或 Case 的构造子。直接把 `Case(On, Off)` 放进一条要求 Data 的公式里，合式性检查就无从通过。写 encoding 是在交代怎样用目标语言已有的符号把这份材料写下来。

```delta
encoding save: Data {
    empty = Nil;
    more($x,$xs) = Cons($x,$xs);
    node($label,$xs) = Raw($label,$xs);
}
```

以 `Case(On, Off)` 为例。先分别写下 On 和 Off。它们没有孩子，所以孩子列表都写 Nil。再依原顺序把两项排成表，给这张表加上 Case 的编号。下图用“编号”代替长数词，仅供阅读。

```text
Raw(编号(Case),
    Cons(Raw(编号(On), Nil),
         Cons(Raw(编号(Off), Nil), Nil)))
```

编号由实现按标签的字节生成。人不需要查表或手算。研究理论也可以给常用节点另取名字，下一节会看到实例。

```delta
translate Read { $copy = save($f); }
verify $copy = Read.save($f);
verify $f;
```

- `$f` 是元层的程序引用。`$copy` 是 Archive 中的 Data 项，保存的是带有入口选择的整份程序。
- 第一条 verify 问“按这个编码读回 `$copy`，是否逐项符合保存的 `$f`？”
- 第二条 verify 问“按现在的定义重新取出 twice，再选择 once，是否仍然得到 `$f`？”

若原定义后来有变化，旧数据仍可能完全符合旧快照。两项检查因而可以得出不同结果。它们都没有证明 Flip.twice 对所有输入等于恒等翻译。实际上，Archive 连一条推导规则都没有。

这里也能看清 map 和 encoding 的分工。name 只给你一个名字，丢掉了其他信息，仍然很有用。save 要保存完整内容，所以受模板限制，还要接受回读检查。两者可以写在同一个 translation 里。普通 map 没有自动生成的逆映射。

## 四、把双重否定翻译放进另一个系统，证明它是单射

这一次把 Archive 换成一个确实会做推理的系统。请按顺序打开[翻译定义](theories/glivenko/example.delta)、[读取程序](theories/glivenko/read.delta)、[证明](theories/glivenko/properties.delta)。需要查某一步的依据时，再看 [Contexts 的规则](theories/glivenko/contexts.delta)。

```sh
./delta --brief --fuel=2000000 theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta theories/glivenko/contexts.delta theories/glivenko/read.delta theories/glivenko/properties.delta
```

运行末尾应有三行。

```text
PASS Contexts.Action
PASS Contexts.Defined
PASS Contexts.Faithful
```

为什么三行开头都写 Contexts？先把三个系统摆在一起看。

| 什么地方 | 里面能写什么 | 这里用来做什么 |
|---|---|---|
| CPL | 经典命题公式和经典推导 | 提供翻译的输入 |
| IPC | 直觉主义命题公式和直觉主义推导 | 接收译文，可以进一步证明译文 |
| Contexts | 描述程序、表达式空位以及恢复输入的方法的式子 | 证明关于翻译程序本身的性质 |

CPL 和 IPC 都不必为了这项研究添一个“程序”谓词。研究完成后，它们原有的语言和规则原封不动。

### 第一步，找出究竟给输入加了几层否定

原翻译中处理公式的部分只有一行。

```delta
map formula($a:Prop)->Prop { NN($a) }
```

取出它的程序包，查看分支。

```delta
snapshot $g = program(Glivenko.formula);
print Inspect.cases($g);
```

结果为 `Cases(Case(_, NN($a)))`。下划线表示这条分支无需区分输入的形状。到这里，我们只知道它调用 NN。即使只加一次否定，作者也可以把缩写命名为 NN。

因此再看包里的另一项。下面摘出运行 `print $g;` 所得的两个节点。

```text
Function(Glivenko.formula, Params($a(Prop)), Prop, Unit, Case(_, NN($a)))
Abbreviation(NN, Params($a(Prop)), Prop, Imp(Imp($a, Bot), Bot))
```

第一项说明传给 NN 的是原参数。第二项说明 NN 将这个参数放在两个蕴涵的左边。两条信息缺一不可。比如把第一项中的调用改为 `NN(Bot)`，第二项一字不动，这个新程序就会把所有输入译成同一条公式。

### 第二步，让 Contexts 有办法指称这段定义

```delta
translate Inspect { $book = book($g); }
verify $book = Inspect.book($g);
```

在 [Inspect.book](theories/glivenko/read.delta) 中，作者决定把常见的节点写得短一些。下表沿着缩写体从里到外读。

| 原程序包中的树 | 编成 Contexts 的 Data | 作为一个带空位的式子来读 |
|---|---|---|
| `$a` | `Arg` | `Hole` |
| `Bot` | `BottomNode` | `Falsity` |
| `Imp($a, Bot)` | `ImpNode(Arg,BottomNode)` | `Arrow(Hole,Falsity)` |
| `Imp(Imp($a,Bot),Bot)` | `ImpNode(ImpNode(Arg,BottomNode),BottomNode)` | `Neg(Neg(Hole))` |

最后一行用了缩写 `Neg(c) = Arrow(c,Falsity)`。Hole 就是留给输入的空位。把 A 填进去，得到 ((A → ⊥) → ⊥)。

**表的左半边由编码程序计算，右半边要在 Contexts 中给出推导。** 例如，表中第三行右侧为何可以这样读？证明先用 Input 读出空位，用 Bottom 读出假常量，再用 Apply 把两次读取的结果组成一个蕴涵。这就是 [Action](theories/glivenko/properties.delta) 的前三行。

读者可能会问，直接让编码器输出 Neg(Neg(Hole))，岂不更省事？问题在于任意程序都能被一个写错的编码器翻成同一个结果。现在保留整份定义，研究理论就能检查“这个上下文确实来自我正在谈论的那个程序”。

### 第三步，把读出来的式子和这份程序对上

Action 的前四步只解释了一小棵树。到第五步才出现整份程序。

```delta
5. Acts($book,Neg(Neg(Hole))) by Expand from 4;
```

Expand 的侧条件 wrapper 检查包里的函数和缩写是否对得上。它检查两个端点的文法是否相同、是否有假常量和蕴涵，再核对分支调用的名字、实参以及证明第四步所读的缩写体。名字相同但定义被替换，或调用时没有传入原参数，这一步都会失败。

这里容易混淆两次检查。即使有人把 NN 改成一次否定，重新编码后也能顺利通过 verify，因为新数据忠实记录了新定义。旧的双重否定证明却应该失败。第一个检查关心有没有抄错，第二个检查关心抄下来的程序实际上做了什么。

### 第四步，证明每个输入都有输出，还能从输出找回输入

给一个有限的带空位的式子填入合式公式，结果仍是合式公式。Contexts 把这条原则明确写成从 Acts 推出 Total 的 Exists 规则。它是这个研究系统选择的推理原则。可以按空位、假常量、蕴涵三种构造分别解释它为什么合理。目前这段解释还没有在更基础的理论中形式化。

再看单射性。假如 G(A) 和 G(B) 是逐个节点相同的树，就有下面三行。

```text
((A → ⊥) → ⊥)  与  ((B → ⊥) → ⊥)  相同
 (A → ⊥)       与   (B → ⊥)       相同    取左边
  A             与    B             相同    再取左边
```

证明从空位向外构造这条取回路径，所以顺序看起来恰好反过来。

```delta
proof Faithful in Contexts : Injective($book) {
    1. Acts($book,Neg(Neg(Hole))) by proof Contexts.Action;
    2. Recoverable(Hole) by Here;
    3. Recoverable(Neg(Hole)) by GoLeft from 2;
    4. Recoverable(Neg(Neg(Hole))) by GoLeft from 3;
    5. Injective($book) by Cancel from 1,4;
}
```

Here、GoLeft 和 Cancel 将自由句法树的分解性质写进了 Contexts 的规则。读者可以精确指出论证用了什么。这里的“相同”指逐个节点相同。只知道 IPC 可以证明两式等价，无法做上面的两次取左边。

还有一个容易误读的地方。文件里另有一个 `Glivenko.lift`，负责把 CPL 的证明翻成 IPC 的证明。刚才选取的入口是 `Glivenko.formula`。它的单射性既不能推出 lift 对所有证明都成功，也不能推出每个经典定理的译文都在 IPC 中可证。0.23 的 ProgramV1 还不支持引用 proofmap。这个界限可以直接用 `print program(Glivenko.lift);` 检验，当前会明确拒绝。

## 五、再换一个项目，看看翻译怎样帮助我们写证明

上一个例子里，程序把整个输入放进空位。这里的 [Code.formula](theories/classical/pa/encoding.delta) 要先把两个子公式分别翻成算术项，再把两个结果配成一个项。这次的 CPL 是另一套命题演算，请另开一次运行。

```sh
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/fold-logic.delta theories/classical/pa/study.delta theories/classical/pa/fold-proofs.delta theories/classical/pa/derived-totality.delta
```

打开[最终证明](theories/classical/pa/derived-totality.delta)。第一行读入 Code.formula，第二行在同一份包中找到翻译字母编号的 Code.letter。接下来的 translate 块做两种工作。

```delta
translate Study {
    $program = book($root);
    $zero = witness($letters,$initial);
    $next = witness($letters,$later);
    $falseImage = witness($root,$bottom);
    $atom = witness($root,$variable);
    $image = witness($root,$conditional);
}
```

第一行保存待研究的程序。后五行各自提出一个候选答案，供证明使用。以最后一行为例，作者想证明“任何蕴涵式都有译文”。按归纳假设，左子式已有译文 u，右子式已有译文 v。现在要给出一个具体的项，说明整个蕴涵式的译文可以是什么。这个项就叫存在证明的**见证**。

[Study.witness](theories/classical/pa/study.delta) 从程序里找出蕴涵分支，沿着分支右侧逐项读取。遇到对子式的调用，按左右位置换成 u 或 v。遇到加法、乘法和后继，就保留相应的构造。最后得到的候选项可以简写成 `ArrowCode(PairCode(u,v))`。证明作者无须手抄配对算式。

如果这个辅助程序把 u 和 v 放反了呢？[证明模板](theories/classical/pa/fold-proofs.delta)第七步仍须使用 ArrowValue。[Folds 的 equation](theories/fold-logic.delta) 会把候选项和原程序分支逐层比对。候选项不合要求就过不了这一步。即便通过了，还要用 Combine 处理两个存在前提，最后用 FormulaInduction 完成归纳。

现在读这条结论。

```delta
proof FormulaTotal in Folds : forall a, exists u, Eval($program,Formulas,a,u)
```

- `$program` 指一个已经固定的有限对象。它包含 Code.formula 和那份程序实际使用的依赖。
- a 和 u 是 Folds 公式中受量词约束的变量。证明时并没有把“任意 a”当作一个具体输入交给 C++ 执行。
- Formulas 指这份程序中的公式入口。若改为 Letters，研究的就是另一个入口。
- `in Folds` 指明核验这段推理用的是谁的规则。PA 是这份翻译的目的地。若希望结论成为 PA 的定理，还得在 PA 中表示程序、定义求值并用 PA 的原则证明相应的算术命题。

这个例子里，同一套接口既能把研究材料交给理论，也能帮作者寻找证明所需的项。两种工作可以分别改进。换一个更聪明的见证生成器，原有的证明规则仍能逐步核对它的结果。

## 六、看到一个 PASS，究竟可以相信到哪一步？

设想把上面的证明寄给一个只有 Delta 和 Folds、没有 CPL 或 PA 源文件的人。连同证明模板一起寄去程序编码和五个见证，对方仍能核验证明。[回归测试](tests/test.py)实际做了这件事。这说明 Folds 的推理可以独立检查。对方如果还想知道“这份编码是不是我昨天修改后的 Code.formula”，就必须另外拿到相应的源定义来比对。

以下几件事可以彼此分开做。

| 想确认的事 | 现在可以怎样检查 | 检查以后仍然留下的问题 |
|---|---|---|
| 选中了哪份程序 | program、entry、verify 快照 | 编译与抽取实现是否正确 |
| 程序有没有被照原样写进研究理论 | encoding、回读以及与原包比较 | 研究理论怎样解释这些数据 |
| 给一个具体输入会发生什么 | 运行 map，必要时用 execution 保存这次成功调用 | 换一个输入会怎样 |
| 一份具体译后证明是否合法 | 在目标系统中重验这份证明 | 是否每份源证明都可以翻译 |
| 一个关于任意输入的断言是否可推导 | 在明确指定的研究理论里提交有限证明 | 采用的原则为什么合适，内部求值与实际执行是否一致 |

最后一行尤其重要。假如有人自己加一条公理，声称所有程序都能停机，Delta 可以正确核验一份使用那条公理的推导。此时读者有理由质疑那条公理。也正因为如此，文章里必须保留“在 Folds 中”或“在 Contexts 中”几个字。

若要从内部定理进一步断言实际程序会返回，还要说明内部输入覆盖了实际输入，内部求值证据能还原为实际有限计算，并为使用的理论原则给出相应的可靠性论证或可执行的见证提取方法。反过来，若要声称内部关系完整记录了实际执行，还须说明每次实际成功运行怎样给出内部证据。现有项目只对特定片段给出[外部说明](theories/classical/pa/TOTALITY.md)。固定时间、内存或燃料不足时仍可能得到 Incomplete。

## 七、既然内核已经有了树，能否让研究理论直接使用它？

可以分三步理解“直接使用”。其中第一步已经可用，第二步可以继续改善，第三步需要明确的理论选择。

**第一步，让脚本直接读树。** 今天就可以在 map 里调用 branchesOf。比如只想检查某个分支长什么样，打印一次就够了。没有必要先定义一个研究系统来证明什么，也不必把程序算术化。

**第二步，让不同研究项目共用一套写法。** 目前 Inspect 和 Study 各自写了不少 case，把 Function、Case 等名字翻成目标语言中的构造子。以后可以提供一套可复用的声明和编码，让愿意采用的理论直接使用。对于这种理论，作者只需引用程序一次。内部可以沿用同样的标签和孩子次序。即使两边表示长得一模一样，也应检查这棵树在目标类别里合式。

**第三步，在理论中对任意树推理。** 取出一棵具体的树，沿着它的孩子走完一遍，是有限计算。要断言“对所有合式表达式，只要各个子项满足某个性质，整式便满足它，从而一切合式表达式都有此性质”，还需要归纳原则。在 Delta 的设计中，应当能指出它是哪个系统的规则，或者由哪些定理推出来。

考虑两个极端例子，就能看清为什么要保留选择。

- Archive 的语言能把任何已支持的程序写成数据，但它不提供推导规则。仅仅让它收到一棵树，不应当突然让它获得归纳法。
- 若目标是原来的 PA，作者可能要求最终公式只使用 PA 已有的符号。把 Function、Case、Hole 直接塞进去会改变题目。作者应能选择算术编码，并在阅读时隐藏长数词，在复核时展开它们。

因此，共享句法最值得做的部分，是让人只写一次对程序结构的描述。至于在研究理论中把它写成树、自然数还是别的表达式，仍然由这个理论的作者决定。

## 八、下一步应当把什么做得更简单？

这一节是设计建议。前面的命令不依赖这些建议。

### 先解决找定义的问题

要理解 `NN($a)`，人自然会去查 NN 的声明。现有 [wrapper](theories/glivenko/contexts.delta) 却不得不写出 Dependencies 列表里两份系统、一个缩写和一个函数的排列。若多带进来一份无关定义，整段匹配就可能失败。

更自然的接口应允许作者表达“在这份快照里找到当前分支调用的缩写，取出它的形参、结果类别和定义体”。它只查这份快照，不回到今天的全局环境找同名声明。查询失败时，应能分辨名字不存在、拿到的定义种类不对、格式暂不支持这几种情形。

不过，能方便地在脚本里查到定义，仍只解决了写程序的问题。若证明只引用查出来的一小段，研究理论还应能核对这段确实属于原包。否则，作者可能无意间拿了另一份程序的缩写体。这是设计读取接口时必须同时考虑的两件事。

### 再区分“把输入放进去”和“拿输入再算一次”

比较下面三种右侧。这里是数学示意，假定各处的表达式类别都相容。

| 分支的工作 | 它还需要先算什么 |
|---|---|
| 把 A 放进 ((□ → ⊥) → ⊥) | 无递归调用 |
| 对 A → B，先求 T(A)、T(B)，再配对 | 两次调用，输入都是严格子式 |
| 对 A → B，要求先求 T(A → B) | 同一个问题又出现了，子式归纳无法提供这个结果 |

前两行都使用有限的目标表达式。区别在于空位里填的是现成材料，还是尚须由子调用取得的结果。将来若把这两类空位说清楚，就有希望用同一条定理解释 Glivenko 与 PA 两个例子的全定义性。第三行需要其他下降依据，不能靠同一条定理放行。

这也是未来公共 Syntax 理论最先值得尝试的任务。先让它能谈论有限文法、表达式、空位和填入，再由 Computation 谈论调用和求值。理论中的归纳、唯一分解和消去原则都要明写。现在的 Contexts 和 Folds 各自承担了一部分工作，还没有一条已经证明的公共定理可以直接替代它们。

---

### 按问题继续阅读

- 想自己写一个能读程序的翻译，先运行[第十六课](textbook/lessons/16.delta)，再查 [DML 手册](DML.md)。
- 想核查原始程序包中究竟收录哪些信息，读[内部化说明](INTERNALIZATION.md)和[实现](src/internalization.inc)。
- 想核查数学依据，从 [Contexts 的规则](theories/glivenko/contexts.delta)或 [Folds 的归纳与求值规则](theories/fold-logic.delta)开始。
- 想讨论通用理论和后续语法，读[实施设计稿](DELTA_SYNTAX.md)。其中的 research 等写法仍是提案。
