# Delta.Syntax 与 translation 到底怎样配合？

0.39.0 已加入真正的内建系统和规范翻译，见[当前实现地图](../../ARCHITECTURE.md)与[示例](../../examples/syntax.delta)。下文记录 0.28.0 的程序引用机制。读这篇文章只需知道“把开关翻转一次，开变成关，关变成开”。不要求读过 C++ 源码，也不要求会写 Delta 证明。

假设你写了一个小程序。给它 On，它返回 Off。现在有人问你三个问题。

| 问题 | 回答它需要什么 |
|---|---|
| 给它 On，跑一次会得到什么？ | 执行程序 |
| 它的第二条分支写了什么？ | 取出程序定义，直接阅读 |
| 在我定义的形式系统里，能不能写出并证明“这份程序的两条分支依次是开变关、关变开”？ | 先把程序写成这个系统允许的表达式，再用这个系统的规则推导 |

**Delta.Syntax 让第二件事能够用 Delta 程序来做。** 你写的一个程序，可以把另一份程序的定义当成输入。第三件事还需要你决定，研究所用的系统怎样记录这份定义，允许怎样推理。

### 从哪里读起

- 第 1–3 节回答“怎样把一份程序交给另一份程序”。第 3 节的表可以查六个读取接口。
- 第 4–6 节回答“怎样让程序出现在一条定理里”。第 6 节有一个故意让证明失败的实验。
- 第 7–8 节回到双重否定和算术编码，分别解释两个项目用了哪些预设。
- 第 9 节讨论“内核已经有树，为什么还要另写句法理论”。

把第 1 到第 6 段代码依次追加到同一个 `switch.delta`，每加完一段都可以从头运行。也可以直接打开[完整文件](../../examples/translation/syntax-guide.delta)。在项目根目录运行完整文件的命令是

```sh
./delta --brief examples/translation/syntax-guide.delta
```

Windows 下用 `.\delta.exe` 代替 `./delta`。`--brief` 让通过的证明只显示名字。若用自己建立的文件，把末尾的路径换成 `switch.delta`。

## 1　先会运行一个翻译

Delta 把一组有名字的转换方法称为一份**翻译**。翻译可以把一种语言的公式改写成另一种语言的公式，也可以在同一语言里把一种写法换成另一种写法。我们的第一份翻译叫 Flip，里面只有两个方法，翻一次的 once 和翻两次的 twice。

**第 1 段**

```delta
language Switch { State ::= On | Off; }
system S using Switch {}

translation Flip: S -> S {
    map once($x:State)->State {
        match $x { On => Off, Off => On }
    }
    map twice($x:State)->State {
        Flip.once(Flip.once($x))
    }
}

expr $start : State = On;
print Flip.once($start);
print Flip.twice($start);
```

先看运行结果。

```text
Off
On
```

### 前两行为什么要分开写？

`language` 声明一种**语言**，也就是规定允许写哪些表达式。Switch 是我们起的语言名。花括号把属于这条声明的内容括在一起。

`State ::= On | Off;` 读作“一个 State 可以写成 On，也可以写成 Off”。State 是一个**句法类别**，即一类写法的名字。`::=` 后面列出写法，竖线分隔备选项，分号结束这条声明。这里的 On 和 Off 都只是符号，Delta 没有预先赋予它们开关的含义。

`system` 声明一个**形式系统**。S 是系统名，`using Switch` 表示采用刚才的语言。后面的空花括号表示暂不加任何推导规则。我们已经能写 On、Off，也能用程序处理它们。要在 S 中证明什么，则还没有可用的规则。这正是分成两行的理由。

### 中间这段怎样读？

| 写法 | 在这里的意思 |
|---|---|
| `translation Flip: S -> S` | 声明翻译 Flip。箭头左边写输入所属的系统，右边写输出要送往的系统。这里都是 S |
| `map once($x:State)->State` | 在 Flip 里定义一个叫 once 的转换方法。它接收一个 State，返回一个 State。这里箭头两侧说的是具体数据的类别 |
| `$x:State` | 输入暂时叫 `$x`，冒号后写它必须属于哪一类。美元符号表示这是脚本中存放表达式的变量 |
| `match $x` | 查看传进来的表达式，按书写顺序试下面的分支，采用第一条匹配的分支 |
| `On => Off` | 如果输入写作 On，就给出 Off。`=>` 左边是要认出的形状，右边是命中后要算出的结果 |
| `Flip.once(...)` | 调用 Flip 中的 once。点把翻译名和方法名连起来。这个完整名字叫**限定名** |
| `Flip.once(Flip.once($x))` | 先算内层调用，再把结果交给外层调用 |

书写 `translation` 是在**定义**一份翻译。读到这里，Delta 还没有给 once 传过一个具体的开关状态。

### 最后三行做了什么？

`expr` 保存一个已经写好的表达式。`expr $start : State = On;` 把 On 存在名为 `$start` 的变量里。On 是 Switch 中的符号，`$start` 是我们在脚本里给这个值起的名字。以后想换输入，只要改这一处。

`print` 计算后面的内容并显示结果。`print Flip.once($start);` 先取得 On，把它交给 once，在这次调用中 `$x` 就是 On。第一条分支给出 Off。twice 继续做第二次翻转，所以打印 On。

到这里用的都是普通翻译。我们还没有用到 Delta.Syntax。

## 2　让程序本身成为一份可以传递的数据

**第 2 段**

```delta
print program(Flip.twice);
print entry(program(Flip.twice), Flip.once);
```

先只看第一行。对比下面两种括号里的内容。

| 写法 | 传进去的是什么 | 得到什么 |
|---|---|---|
| `Flip.twice($start)` | 具体输入 On | 运行后的结果 On |
| `program(Flip.twice)` | 一个方法的完整名字，后面没有输入括号 | 这份方法的定义，连同读懂它需要的其他定义 |

twice 用了 once，once 的参数又用到了 State。Delta 顺着这些名字把相关声明收集起来。我们把这份有限的记录叫作**程序包**，把被选来开始阅读的方法叫作**入口**。一个包里可以有许多方法，这里最初的入口是 Flip.twice。

`program` 在每次调用时读取当前定义。需要保存可复查的对象时，用第 5 节的编码方法。

### 打印出来的一大串括号是什么？

下面是 `print program(Flip.twice);` 的完整输出，只增加了换行和缩进。

```text
Code(
  ProgramV1(Flip.twice, Translation(Flip, Endpoints(S, S))),
  Dependencies(
    System(S, Language(Switch, Sort(State), Ctor(On, State), Ctor(Off, State))),
    Function(Flip.once, Params($x(State)), State, $x,
      Case(On, Off), Case(Off, On)),
    Function(Flip.twice, Params($x(State)), State, Unit,
      Case(_, Flip.once(Flip.once($x))))
  )
)
```

这一段是**数据的打印形式**。大写的 Function、Case 等是数据中各个位置的名字，读者不需要照着它们声明函数。读的时候每次只拆一层括号。

1. 最外层 `Code` 表明这是一份定义记录。它在这里有两部分，ProgramV1 和 Dependencies。
2. `ProgramV1` 记默认入口和翻译信息。V1 是这份记录的格式版本。`Translation` 记翻译名称，`Endpoints(S,S)` 记翻译两端的系统。
3. `Dependencies` 列出用到的定义。这些定义叫作**依赖**。其中 `System`、`Language`、`Sort` 分别记录系统、语言、类别。`Ctor(On,State)` 记录“On 是构造 State 的一种写法”。Ctor 是 constructor 的缩写，中文常说**构造子**。
4. 每个 `Function` 保存一个方法。依次看方法名、参数表 Params、返回类别、拿来做匹配的表达式，以及各条 Case 分支。
5. once 明写了 `match $x`，所以第四项是 `$x`。twice 没写 match。Delta 把这种写法整理成一条无条件分支。Unit 在这里占据匹配对象的位置，`_` 表示什么形状都能匹配。

这种把不同写法整理成统一结构的过程，就是这里所说的**编译**。程序包保存编译后的定义。改注释不会改变这棵树，而更换一条分支的结果会改变它。

### 这和内核里的句法树是什么关系？

把 `Case(On, Off)` 画开就明白了。

```text
       Case
      /    \
    On      Off
```

图上的每个位置叫**节点**。这个位置的名字叫**标签**。Case 有两个直接接在下面的节点，叫它的**孩子**，先 On 后 Off。On 和 Off 下面没有孩子。程序包的其他部分也可以这样不断画开。由于这种树记录的是写法及各部分的组合关系，我们叫它**句法树**。

在 [C++ 的 Tree 定义](../../src/core.hpp)里，`tag` 存标签，`args` 按顺序存各个孩子。比较两棵树是否相同，就比较标签和各个孩子，顺序也必须相同。你不必懂 C++ 才能读上面的括号写法。

**内核**在本文中指 Delta 负责保存和检查这些结构、按声明核验推导的基础实现。它能保存 `Case(On, Off)`，也能保存一条数学公式。能用同一种数据结构保存它们，并不意味着可以把一个程序分支当成一条公式使用。

### 为什么还要 entry？

`entry(program(Flip.twice), Flip.once)` 接受原始程序引用和包内一个方法的完整名字，返回一份“选中 once 的记录”。第 2 段把它保存为 `entry(program(Flip.twice), Flip.once)`。第二次打印的最外层变成下面这样，省略号代表刚才那份完整的 Code。

```text
Code(EntryV1(Flip.once), Code(...))
```

原包还在。选中的阅读位置变了。若直接写 `program(Flip.once)`，Delta 会从 once 开始重新收集依赖。once 没有调用 twice，所以新包里没有 twice。这个差别到第 5 段就会用到。

## 3　Delta.Syntax 在哪里出现？它提供哪些接口？

前面我们已经能把整包打印出来。现在希望**由另一段 Delta 程序挑出其中两条分支**。我们把“给它规定的输入，就能按约定取得某种结果”的操作叫作**接口**。例如，给 branchesOf 一份程序记录，它返回当前入口的分支表。

**第 3 段**

```delta
translation Look: Delta.Syntax -> S {
    map name($p:Code)->Ast { entryOf($p) }
    map params($p:Code)->Ast { parametersOf($p) }
    map result($p:Code)->Ast { resultOf($p) }
    map subject($p:Code)->Ast { subjectOf($p) }
    map rows($p:Code)->Ast { branchesOf($p) }
    map original($p:Code)->Code { packageOf($p) }
}

print Look.name(program(Flip.twice));
print Look.name(entry(program(Flip.twice), Flip.once));
print Look.params(entry(program(Flip.twice), Flip.once));
print Look.result(entry(program(Flip.twice), Flip.once));
print Look.subject(entry(program(Flip.twice), Flip.once));
print Look.rows(entry(program(Flip.twice), Flip.once));
print Look.name(Look.original(entry(program(Flip.twice), Flip.once)));
```

### 先读翻译头

`translation Look: Delta.Syntax -> S` 里，Look 是我们起的名字。冒号后面原来写 S 的位置，现在写了 Delta.Syntax。

**Delta.Syntax 是 Delta 预先提供的特殊来源名。** 它告诉 Delta，Look 要以程序的写法为研究材料。Delta 在这种翻译的 map 内提供下面六个读取操作。你不需要自己声明一个叫 Delta 的系统，也不需要去写一个名叫 Syntax 的方法。这里的点是内建名字的一部分。

右边仍然写 S，因为 translation 要指定一个已有的目标系统。这六个方法只做查看，结果用 print 显示，不会给 S 增加符号或定理。第 5 段会换成一个能真正接收数据的目标系统。

### 再读一行方法

`map rows($p:Code)->Ast { branchesOf($p) }` 逐字读作“定义方法 rows，输入叫 `$p`，接收整份定义记录，返回一棵一般的树，内容取自 `$p` 当前入口的分支表”。

- `Code` 在参数处是记录的类别名。它也用于其他定义记录。这里六个接口要求其中装的是 program 得到的程序或 entry 得到的选择记录。
- `Ast` 表示一般的树数据。一个名字、一张参数表、一条分支都可以作为 Ast 返回。返回 Ast 本身不保证这棵树是 S 中的 State。
- `$p` 只在这个方法里代指传进来的值。调用 `Look.rows(entry(program(Flip.twice), Flip.once))` 时，`$p` 就取得 `entry(program(Flip.twice), Flip.once)` 的内容。

Code 和 Ast 都属于**元层**。这个词在这里的意思是，Delta 脚本用它们来描述和处理系统里的东西。与之相对，S 里写的 On、Off 叫作**对象层**的表达式。区分两层，最简单的办法是问“我能把这个值写在 S 要求一个 State 的位置吗？”

### 哪些名字是作者取的？

拿 `print Look.rows(entry(program(Flip.twice), Flip.once));` 来看。print 是 Delta 规定的命令。Look 是我们在 translation 后取的名字，rows 是我们在 map 后取的名字。把定义和调用中的 rows 一起换成 lines，功能不变。方法体里的 branchesOf 则是 Delta 提供的接口，不能随意改名。它出现在翻译内部，脚本外面通过 Look.rows 调用它。

同样，`entry(program(Flip.twice), Flip.once)` 和 `entryOf($p)` 虽然只差两个字母，用途却不同。前者要求你指定一个名字，产生带有选择的记录。后者只读已有记录，告诉你现在选了谁。

### 用真实输出查接口

前两次打印分别得到 `Flip.twice` 和 `Flip.once`。下面以 `entry(program(Flip.twice), Flip.once)` 作为输入，对照所有读取操作。最后一行原包较长，只列开头。

| 在 map 内调用 | 读哪一部分 | 这个例子返回什么 |
|---|---|---|
| `entryOf($p)` | 当前入口的名字 | `Flip.once` |
| `parametersOf($p)` | 参数名和各自的类别 | `Params($x(State))` |
| `resultOf($p)` | 声明的返回类别 | `State` |
| `subjectOf($p)` | match 查看什么 | `$x` |
| `branchesOf($p)` | 按原顺序排列的分支 | `Cases(Case(On, Off), Case(Off, On))` |
| `packageOf($p)` | 去掉入口选择记录后的原包 | `Code(ProgramV1(Flip.twice, ...), ...)` |

最后一次打印 `Look.name(Look.original(entry(program(Flip.twice), Flip.once)))` 得到 `Flip.twice`。内层方法返回完整的 Code，外层方法继续读它的默认入口。这解释了 original 为什么声明返回 Code。

这里还可以看出，`resultOf` 只会告诉你结果应该属于 State。想知道结果究竟是 On 还是 Off，需要第 1 段的实际调用。

### 想看一次运行的经过，应该查什么？

可以在第 3 段末尾临时加上 `print execution(Flip.twice($start));`。execution 接收一次具体调用，会真正运行它。成功后得到一份名为 ExecutionV1 的记录。里面既有程序定义，也有这一次用到的参数、匹配对象、所选分支的序号、内部调用和结果。用 program 时只写方法名，用 execution 时还得给方法传入参数。

再做个小实验。把第 3 段最后一行换成 `print Look.rows(program(Flip.twice));`。这次得到 `Cases(Case(_, Flip.once(Flip.once($x))))`。这是 twice 唯一的分支。虽然里面写了两次 once，但光读这行看不出这次运行先选中了 once 的哪条分支。

## 4　为什么在系统里研究程序还要多走一步？

S 只有 On 和 Off。现在要写“这个程序的第一行是 On 变 Off”，我们至少得能写下“一行”“一份程序”和“这份程序含有哪些行”。因此另建一个很小的研究系统 Audit。它的作用是让我们观察程序怎样进入一条证明。S 保持原样。

**第 4 段**

```delta
language Tables {
    Data ::= Nil | Cons(Data,Data) | Raw(nat,Data)
           | Book(Data,Data) | Deps(Data,Data) | Fn(Data,Data,Data,Data,Data,Data)
           | Row(Data,Data) | Light | Dark;
    Claim ::= Rows(Data,Data,Data);
}

system Audit using Tables {
    derive Claim;
    rule ReadRows($h:Data,$s:Data,$n:Data,$p:Data,$r:Data,$x:Data,$a:Data,$b:Data) {
        conclude Rows(Book($h,Deps($s,Fn($n,$p,$r,$x,$a,$b))),$a,$b);
    }
}
```

这段只有声明，运行后不会增加输出。先把里面的符号分成两类来读。

### Data 写材料，Claim 写要证明的句子

Data 和 Claim 都是我们自己取的类别名。之前的 On 不带参数，自己就是一个 State。现在 `Row(Data,Data)` 带两个参数，表示放入两个 Data 才能构成一个新的 Data。例如 Light 和 Dark 都属于 Data，所以 `Row(Light,Dark)` 也属于 Data。

| Tables 中的写法 | 为什么要有它 |
|---|---|
| Light、Dark | 分别记录原程序中的 On 和 Off |
| Row | 把一条分支的输入形状和结果按顺序放在一起 |
| Fn | 记录一个恰有两条分支的方法。六个位置依次放名字、参数表、返回类别、匹配对象、第一行、第二行 |
| Deps、Book | 这个小例子只打算处理一份系统定义加一个函数。Deps 放这两项，Book 放程序头和 Deps |
| Nil、Cons | 表示空列表、把一项放到列表前面。例如两个孩子可写成 `Cons(Light,Cons(Dark,Nil))` |
| Raw | 对没专门取名的节点，记录标签的编号和孩子列表。`nat` 是内建的自然数写法，可用来写编号 |
| Rows | 写一句可以拿来证明的话。`Rows(某本记录,第一行,第二行)` 表示记录中的两行按这个顺序出现。它属于 Claim |

注意 Row 和 Rows 只差一个字母。Row 写下材料，Rows 提出断言。单独提交 `Row(Light,Dark)`，相当于只写下了表中的一行，还没说想证明什么。

### Audit 凭什么接受这句话？

`derive Claim;` 规定系统里可推导的结论必须属于 Claim。`rule ReadRows(...)` 声明一条推导规则，ReadRows 是作者起的名字。括号里的变量可以由符合所标类别的表达式填入。`conclude` 后面是按这条规则允许得出的结论。

把规则中的结论对齐来看。

```text
Rows(
    Book($h, Deps($s, Fn($n, $p, $r, $x, $a, $b))),
    $a,
    $b
)
```

前四个函数字段是什么，这条规则不关心。它只要求 Fn 里最后两个位置的内容，和 Rows 后两个位置的内容**分别完全相同**。同名变量在一条规则中必须填同一个表达式。两处 `$a` 锁定第一行，两处 `$b` 锁定第二行。

这条规则没有要求先证明其他句子。按 Delta 的约定，这样的零前提规则就是一条公理模式。“模式”指它带有可以填入的变量。**这是我们给 Audit 的明确预设。** 内核只检查提交的结论能否按这条规则填出来。它没有自行发现 Rows 应该是什么意思。

这条规则也不检查程序来源。即使有人手写一个形状合适的 Book，Audit 也可以读出里面的两行。接下来要单独处理来源问题。

## 5　同一个 translation 里，map 和 encoding 各做什么？

我们仍然从 Flip.once 的定义出发。这次希望得到两个 Audit 能用的值。一个只保存第一行，另一个要能保留整份程序。下面把这两种写法放在一起。

**第 5 段**

```delta
translation Inspect: Delta.Syntax -> Audit {
    map first($p:Code)->Data {
        match branchesOf($p) {
            Cases(Case(On,Off),_) => Row(Light,Dark),
            Cases(Case(Off,On),_) => Row(Dark,Light)
        }
    }
    encoding save: Data {
        empty = Nil;
        more($x,$xs) = Cons($x,$xs);
        node($label,$xs) = Raw($label,$xs);
        case "Code" = Book;
        case "Dependencies" = Deps;
        case "Function" = Fn;
        case "Case" = Row;
        case "On" = Light;
        case "Off" = Dark;
    }
}

translate Inspect {
    $first = first(program(Flip.once));
    $book = save(program(Flip.once));
}
print $first;
verify $book = Inspect.save(program(Flip.once));
```

### first 只取需要的部分

`map first($p:Code)->Data` 和第 3 段的 rows 一样，先调用 branchesOf。这次它继续用 match 看分支表的形状。

`Cases(Case(On,Off),_)` 读作“正好两行，第一行是 On 变 Off，第二行随便”。因此这个方法只处理代码列出的两种首行。若没有一条分支匹配，调用就会失败。

第一条分支右边写的是 `Row(Light,Dark)`。这已经是 Tables 允许写的 Data。即使原程序的第二行改了，first 也可能仍给出同样的结果。只想读第一行时，这样做很合适。

### save 要留下整份程序

**编码**在这里指约定一种写法，把来源中的每个部分写成目标语言里的表达式。`encoding save: Data` 声明这种写法叫 save，生成的结果必须属于 Audit 语言的 Data。它使用 Delta 规定的几种模板。模板就是留几个位置、等具体数据来了再填进去的写法。

先读末尾的 `case`。这里的 case 是关键字，双引号里是原树的标签，等号右边是目标语言中声明的构造子。比如 `case "Case" = Row;` 告诉 Delta，遇到两个孩子的 Case，就把两个孩子分别编码，按原顺序交给 Row。

```text
原树                       在 Audit 里写成
On                         Light
Off                        Dark
Case(On, Off)              Row(Light, Dark)
Case(Off, On)              Row(Dark, Light)
```

程序里还有 Params、State 等名字，我们没有为它们逐个写 case。开头三行负责这些情况。

| 模板 | 什么时候用 | 变量表示什么 |
|---|---|---|
| `empty = Nil;` | 开始构造一张空的孩子列表 | 无参数 |
| `more($x,$xs) = Cons($x,$xs);` | 在已有列表前放入一项 | `$x` 是这一项，`$xs` 是其余各项组成的列表 |
| `node($label,$xs) = Raw($label,$xs);` | 没有适用的专门 case 时，记录普通节点 | `$label` 是由 Delta 根据名字算出的编号，`$xs` 是已编码的孩子列表 |

例如 State 没有孩子，写出来就是 Raw 的第一个位置放 State 的编号，第二个位置放 Nil。编号由实现计算，用户不必手写。专门的 case 按**名字和孩子数**一起选。Fn 接收六项，所以这里只有刚好六项的 Function 会写成 Fn。

### translation 和 translate 差一个词尾

`translation Inspect` 定义一组方法。`translate Inspect { ... }` 现在调用这些方法，把结果保存为目标语言的表达式。块里已经写明 Inspect，所以 first 和 save 前面可以省略 `Inspect.`。

这次特意用了 `program(Flip.once)`。它只收进一份系统和一个方法，恰好符合第 4 段 Deps 的两个位置。若改用第 2 段的 `entry(program(Flip.twice), Flip.once)`，所选方法同样是 once，但还保存着入口选择和整个 twice 包。它们是不同的研究材料。

运行后，`print $first;` 得到 `Row(Light, Dark)`。若想看整份数据，临时追加 `print $book;`。下面用省略号遮住尚不关心的字段。

```text
Book(..., Deps(..., Fn(..., ..., ..., ..., Row(Light, Dark), Row(Dark, Light))))
```

从这里开始，`program(Flip.once)` 和 `$book` 指向的内容有关联，但不能混用。前者是脚本层的 Code，能交给 branchesOf。后者是 Audit 的 Data，能填入 Rows 的第一个位置。把 `program(Flip.once)` 直接填进去，Audit 的语言就无法接受。

### 旧例子里的 representation 和 internalize 去哪里了？

在[较早的开关例子](../../examples/execution.delta)中，`representation Native in Audit : Data` 用来单独声明一种表示方法。Native 是名字，Audit 是接收系统，Data 是输出类别。现在也能把同样的模板放进 translation，写为 `encoding save: Data`，目标系统由翻译头给出。旧写法仍然有效。

`internalize` 的作用是“按指定方法把整份程序或一次执行写成对象表达式”。例如在第 5 段末尾追加 `internalize $again = Inspect.save(program(Flip.once));`，会另外保存一个与 `$book` 内容相同的 Data。它也能直接接受入口名。这里若只想看一条分支，用普通 map 就够了。

### verify 核对了什么？

| 核对命令 | 用什么和什么比较 | 成功时的输出 |
|---|---|---|
| `verify $book = Inspect.save(program(Flip.once));` | 按 save 的写法逐项检查 `$book` 是否对应当前的 `program(Flip.once)` | `VERIFIED $book = Inspect.save(program(Flip.once))` |

这种对照编码逐项检查的过程，后文叫**回读**。save 生成结果时已经自动做过一次，显式 verify 可以在定义变化后重新核对。

## 6　最后，把程序写进一条真正的证明

**第 6 段**

```delta
proof Check in Audit : Rows($book,Row(Light,Dark),Row(Dark,Light)) {
    1. Rows($book,Row(Light,Dark),Row(Dark,Light)) by ReadRows;
}
```

`proof` 开始一份证明。Check 是它的名字，`in Audit` 指定允许使用 Audit 的规则。冒号后是最终要得到的句子。大括号内按行号写推理。`by ReadRows` 表示本行要求用 ReadRows 这条规则核验。

这份证明只有一行。它看起来把标题重复了一遍，实际工作在匹配规则时发生。下面是核验者能从 `$book` 读出的两项。

| ReadRows 中的变量 | Fn 中实际保存的值 | 这份证明要求的值 |
|---|---|---|
| `$a` | `Row(Light,Dark)` | `Row(Light,Dark)` |
| `$b` | `Row(Dark,Light)` | `Row(Dark,Light)` |

两行分别相同，整句又正好是标题指定的结论，所以最后打印 `PASS Audit.Check`。PASS 在这里表示“按 Audit 的规则，这份证明通过了”。

**试着让它失败。** 在第 1 段把 `Off => On` 改成 `Off => Off`，其余各段不动，重新运行。first 仍然得到第一行，verify 也能通过，因为程序和编码确实记录了改后的定义。最后一行证明会报 `conclusion mismatch ReadRows`，意思是提交的句子对不上 ReadRows 允许的结论。程序第二行已变成 `Row(Dark,Dark)`，证明还声称它是 `Row(Dark,Light)`。

这个实验也给出了本例的界限。Audit 证明了两个位置上写了什么。要证明 twice 对每个输入都返回原值，还需要说明怎样按顺序选分支、怎样把一次调用的结果交给下一次调用。单从 Rows 的形状推不出这些结论。

## 7　回到双重否定。怎样从“读出两行”走到证明一个一般性质？

现在把开关换成数学公式。先看[原项目的翻译](../../theories/glivenko/example.delta)。下面引用的是其中一个方法，不用追加到开关文件里。

```delta
map formula($a:Prop)->Prop { NN($a) }
```

Prop 是命题公式这一类表达式。输入来自经典命题逻辑 CPL，译文送往直觉主义命题逻辑 IPC。这两个系统使用相同的公式写法，允许的推导规则有差别。我们给这个方法的完整名字是 Glivenko.formula。

现在要问，两个不同的公式有没有可能被它译成逐个符号、逐层结构都相同的式子？若不可能，我们就说这个翻译具有**句法单射性**。

### 先查 NN 是什么

`NN` 是作者自己起的名字。[定义文件](../../theories/glivenko/lemmas.delta)开头有两行。

```delta
abbr Not($a:Prop):Prop = $a → Bot;
abbr NN($a:Prop):Prop = Not(Not($a));
```

`abbr` 声明一个**缩写**。读到左边的写法时，按右边的模板把参数填入就能展开。Bot 表示假，公式中的箭头 `→` 表示蕴涵。这里的箭头属于命题语言，和声明 map 返回类别时的 `->` 用途不同。把 Not 展开两次，得到 ((A → ⊥) → ⊥)。

[读取文件](../../theories/glivenko/read.delta)里用的还是刚才那几步。

```delta
print Inspect.cases(program(Glivenko.formula));
translate Inspect { $book = book(program(Glivenko.formula)); }
verify $book = Inspect.book(program(Glivenko.formula));
```

这里的 Inspect 由这个项目单独定义。cases 是作者给调用 branchesOf 的方法起的名字。它只打印 `Cases(Case(_, NN($a)))`。**只看这一行，还无从判断 NN 加了几层否定。** 在同一文件末尾追加 `print program(Glivenko.formula);`，可以找到下面两个节点。

```text
Function(Glivenko.formula, Params($a(Prop)), Prop, Unit, Case(_, NN($a)))
Abbreviation(NN, Params($a(Prop)), Prop, Imp(Imp($a, Bot), Bot))
```

Abbreviation 记录缩写名、参数、结果类别和展开体。Imp 是写成树时蕴涵的名字。第一行告诉我们，程序把原输入交给 NN。第二行告诉我们，NN 把它放在什么位置。如果把第一行换成调用 NN(Bot)，第二行即使保持原样，输入也已经丢失了。

### 研究系统如何使用这份记录？

这里负责证明的系统叫 [Contexts](../../theories/glivenko/contexts.delta)。名字来自**上下文**，在这个例子里专指留出空位、可以填入公式的写法。用 □ 表示空位，双重否定的上下文就是 ((□ → ⊥) → ⊥)。

| 研究时提出的句子 | 读法 |
|---|---|
| `Reads(Arg,Hole)` | 编码里的参数 Arg 对应一个空位 Hole |
| `Reads(BottomNode,Falsity)` | 编码里的假常量对应上下文里的假常量 |
| `Acts($book,Neg(Neg(Hole)))` | 这份程序把输入填在双重否定的空位上。Neg 是这个研究系统中对蕴涵到假的缩写 |
| `Total($book)` | 每个合式输入都有输出，这个性质叫全定义性 |
| `Recoverable(Neg(Neg(Hole)))` | 从填好的式子能找回填入的原式 |
| `Injective($book)` | 输入不同，输出也不同 |

这些名字都是作者在 Contexts 中声明的。它们的推理依据可以逐条查看。例如下面这条规则把“读出一个上下文”和“确定这就是该程序的作用”接起来。

```delta
rule Expand($p:Data,$body:Data,$c:Context) {
    premise Reads($body,$c);
    where wrapper($p,$body);
    conclude Acts($p,$c);
}
```

- `premise` 写前提，即先得有一份推导，说明缩写体 `$body` 读出来是上下文 `$c`。
- `where` 写**侧条件**，即应用这条规则时还要通过一次指定的计算检查。`condition` 是声明这种检查的关键字。这里的 wrapper 会核对程序确实把原参数交给包内那个缩写，并且该缩写的展开体恰好是前提所读的 `$body`。它还检查两个系统的文法以及假常量和蕴涵的声明。
- `conclude` 写满足前两项后允许得到的结论。这里才把上下文 `$c` 和整份程序 `$p` 联系起来。

在[证明文件](../../theories/glivenko/properties.delta)中，`by Expand from 4` 的意思是使用 Expand，并让本证明的第 4 行提供前提。`by proof Contexts.Action` 则引用已经核验的另一份具名证明。若看到 `by Cancel from 1,4`，表示按次序用第 1 行和第 4 行满足 Cancel 的两个前提。

### 证明单射性究竟用了什么？

假如 ((A → ⊥) → ⊥) 和 ((B → ⊥) → ⊥) 是相同的树，就可以连续取两次左边。

```text
((A → ⊥) → ⊥)       ((B → ⊥) → ⊥)
      ↓                    ↓
  (A → ⊥)              (B → ⊥)
      ↓                    ↓
      A                    B
```

这用到一个明确的原则。两棵蕴涵树完全相同，左右孩子就分别完全相同。Contexts 里的 Here 表示空位本身可以找回输入，GoLeft 表示把可恢复的部分放在蕴涵左边后仍能找回它。用两次 GoLeft，再用 Cancel 将这条路径和已证的 Acts 联系起来，就得到 Injective。

这里没有使用排中律，也没对所有命题公式逐个试算。我们检查的是输入在输出中确实还占着一个可以找到的位置。另一个结论 Total 依靠 Contexts 的 Exists 规则，它采用“把合式公式填入这个有限上下文总能完成”的原则。

这些原则明写在 Contexts 里。若问题换成“对每一份 CPL 证明，能否得到对应的 IPC 证明”，就需要读**推导本身**。项目里的 `proofmap` 用来声明怎样逐步转换一份证明。0.23 的 program 尚不支持引用这种方法。刚才关于公式的证明没有解决这个更大的问题。

要自己重验，可以按 [Glivenko 项目说明](../../theories/glivenko/README.md#用-deltasyntax-研究公式翻译本身)运行。最后三条通过记录属于 Contexts。

## 8　另一个容易混淆的地方。译文属于 PA，证明在哪里？

[命题公式算术编码项目](../../theories/classical/pa/encoding.delta)把公式译成皮亚诺算术 PA 中的项。**项**在这里指零、后继、加法、乘法等组成的表达式。例如 `S(Zero)` 表示零的后继。译出一个这样的表达式无需计算出它代表的十进制数。

这个项目另有一份名叫 Study 的翻译，专门研究前一份程序。它用到的入口选择和第 2 段完全相同。

```delta
print entry(program(Code.formula), Code.letter);
```

这里 `Code.formula` 中的 Code 恰好是作者给翻译起的名字。它和第 3 段 `$p:Code` 中的类别名拼写相同，所处位置不同。

原方法用 `fold` 定义。fold 表示按输入的构造方式分情况，先翻译需要的子项，再用它们的结果拼出整项。遇到蕴涵 A → B，就要用到左右两个子公式的译文。遇到命题字母，就要调用 Code.letter 处理字母编号。为了研究同一份程序，我们始终留在 `program(Code.formula)` 这份包里。

[最终证明](../../theories/classical/pa/derived-totality.delta)里最值得逐字读的是标题。

```delta
proof FormulaTotal in Folds : forall a, exists u, Eval($program,Formulas,a,u)
```

| 片段 | 读法 |
|---|---|
| `in Folds` | 在作者定义的 Folds 系统中核验 |
| `forall a` | 对每个输入公式 a |
| `exists u` | 至少能找到一个输出项 u |
| `Eval($program,Formulas,a,u)` | 在指定程序的公式入口，输入 a 可以得到输出 u |

这里的 forall、exists 和 Eval 都由 [Folds 所用的语言](../../theories/fold-logic.delta)定义。`$program` 是一份已保存的具体程序数据。a 和 u 则写在 Folds 的句子里，分别受“每个”和“存在”约束，所以没有美元符号。证明时并没有给 C++ 传入一个叫“所有公式”的值。

假设左右子公式已有输出 u、v。现在要证明整个蕴涵也有输出，需要提出一个符合条件的具体项。数学上把这个用来说明“存在”的项称为**见证**。[Study.witness](../../theories/classical/pa/study.delta) 读取蕴涵分支，把对子式的调用替换成 u、v，自动构造这个候选项。

谁来检查它？[证明模板](../../theories/classical/pa/fold-proofs.delta)里仍需应用 ArrowValue 等规则。模板用 `proof schema` 声明，意思是先写一份带参数的推导，使用时填入本次材料并核验各步。如果辅助程序交换了左右结果，规则中的检查仍能拒绝错误的见证。最后，FormulaInduction 规则把各个构造情形的证明合起来。这种从每种构造方式推到全部有限输入的推理叫**结构归纳**。

因此，PA 提供的是译文的语言，Folds 提供的是本次证明的推理规则。若要求定理本身也在 PA 中成立，还得在 PA 里表示程序、定义求值、给出相应的算术推导。[项目说明](../../theories/classical/pa/TOTALITY.md)给出了可运行命令和目前的证明范围。

## 9　回到设计本身。内核里既然有树，理论里还要不要再造一份？

先区分三种需求。

**我只想在程序里拆开树。** 第 3 段已经直接做到了。可以拿到名字、参数表和分支，完全不必为此先造一个树理论。内核如何在内存中放置一棵树，也不影响你写 `branchesOf($p)`。

**我想在自己的系统里写出关于这棵树的句子。** 这时要看自己的语言允许写什么。Switch 只允许 On 和 Off，Tables 能写 Row 和 Book，PA 可以用算术项。我们可以让愿意共享写法的项目使用同一份语言声明和同一份编码，免去一遍遍抄写模板。对于坚持只使用原有符号的理论，仍要给出合适的表示。选择哪一种，会影响最后的定理究竟属于哪个系统。

**我想对任意树做数学推理。** 能取出某一棵树的所有孩子，和有权对一切合式树使用结构归纳，是两件事。前者只需执行有限的读取操作。后者需要指出归纳依据的是哪条规则或哪条已经证明的定理。

这就是设计中两个相近名字的来历。

| 名字 | 谁提供 | 它能解决的问题 |
|---|---|---|
| `Delta.Syntax` | 当前 Delta 实现提供的特殊翻译来源及读取接口 | 让脚本能拿到、检查和转换程序定义 |
| 拟议的 `Syntax` | 计划用 Delta 写成、由用户选用的公共理论 | 让多个项目能共用关于合式表达式、空位、填入和结构归纳的推理 |

未来的 Syntax 可以沿用公开的树形写法。是否共用写法，与是否接受同一套公理，可以分别决定。现在还没有一套预装的 Syntax 理论能替代 Contexts 和 Folds。

### 一张图看清两次翻译和最后一次核验

```text
开关状态 On ── 调用 Flip.once ──→ 开关状态 Off

方法名 Flip.once
    │ program 取得当前定义及依赖
    ↓
程序记录 Code
    ├── Look.rows 读取分支 ──→ Cases(...)，供脚本查看
    ├── Inspect.first ───────→ Row(Light,Dark)，只保留第一行
    └── Inspect.save ────────→ Book(...)，保留整份定义
                                   │ 作为 Audit 里的 Data 填入 Rows
                                   ↓
                              用 ReadRows 核验 Check
```

第二次翻译的输入来自第一行的**方法名**，并没有沿用第一行的输出 Off。研究 G 本身也是同一做法。即使从未运行过 G，也能先拿到它的写法，再研究这种写法有什么性质。

### 目前仍然需要人做的工作

- 决定理论里的符号怎样表示程序，哪些信息必须保留。普通 map 可以丢掉信息，带回读检查的 encoding 适合保存原定义。
- 说明所选理论的规则为什么适合这次研究。换一个理论，原证明不能仅凭改掉 `in` 后面的系统名就自动成立。
- 说明理论中的求值记录怎样对应实际执行。核验一份内部证明不会同时验证 C++ 解释器。看到 Incomplete，表示本次资源不足，不能据此判定程序永远不会返回。

下一步最直接的改进是让研究者能在当前引用里按名找到 NN 的声明。第 7 节里 wrapper 还要手工检查整张依赖表。详细的未实现方案单列在[设计稿](DELTA_SYNTAX.md)。要查已发布的用法，见 [DML 手册](../../DML.md)。要查程序包具体保存哪些定义，见[内部化说明](INTERNALIZATION.md)。这里的“内部化”就是把程序写成某个形式系统允许的表达式，让它能出现在该系统的定理里。
