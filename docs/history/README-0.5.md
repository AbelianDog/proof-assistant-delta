> 本文保留 0.5 的用法。使用 0.6 解释器时，在第一个文件名前加 --legacy，并将该选项放在所有其他选项之前。新语法见 DML.md。

# Delta 0.5.0 · DML

第一次使用 Delta？打开 [DML 教程与使用手册 PDF](../../textbook/Delta.pdf)，跟着七课从空文件写到跨系统推导翻译。另有[配套代码和编译说明](../../textbook/README.md)及 [DML 语言手册](../../DML.md)。

先运行独立示例。保存源码时使用 UTF-8。

```sh
make
./delta examples/surface.delta
./delta theories/sets.delta theories/fol.delta theories/zf.delta tests/zf.delta
make test
```

## 从一个缩写开始

```dml
language Sets {
    Name ::= indexed(x,y,z);
    Term ::= Name;
    Fm ::= Term "∈" Term as In non 60
         | Fm "→" Fm as Imp right 20
         | "∀" Name Fm as Forall binder;
}

abbr Subset(a:Term,b:Term):Fm = ∀z, z ∈ a → z ∈ b;

print Subset(x,y);
print Subset(z,y);
```

第二次展开把模板中的 z 改为 x0。实参 z 仍然自由。使用 print 可以看到含 @ 的核心树。

### 记号

每个带引号的备选式生成一个固定元数的构造子。as 给它命名，模式匹配和 Translation 仍然可以写 Forall、In 等。语法分析后，规则声明照常检查类别。简单文法不能调用程序或附加 where。标识符、类别包含、固定元数构造与有限选择仍是核心机制。

- 中缀写成 `A "符号" B as C left 40`。left 左结合，right 右结合，non 禁止同级连写。同级中缀必须使用相同结合性。优先级 1 至 999，大数优先。前缀写成 `"符号" A as C prefix 50`，操作数包括同级中缀。
- `"符号" Name Fm as C binder` 绑定一个名字，作用域是第二个参数。Name 必须只生成名字。Fm 必须是当前结果类别。使用时 `∀x y, p` 从右向左嵌套，逗号后尽量往右读至当前表达式结束。要缩短作用域请用圆括号。
- 记号可用单个 Unicode 非 ASCII 字符、ASCII 单词、-> 和一部分单字符标点。每个记号在进程内只声明一次。单词记号应避开当前文件的关键字、函数和局部变量。无任意混合位置文法，无自动排版。前缀构造器式仍然有效。
- src/core.hpp 处理词法与表达式解析，src/main.cpp 加载文法并检查核心树。新记号不增加任何推理规则。

### 缩写

abbr 需要至少一个带类别的参数，名字大写开头，结果类别显式给出。模板可以使用构造子、形参、已声明的缩写和局部绑定的名字。侧条件、程序、$ 拼接、递归和前向引用均不允许进入模板。调用点可以先用 DML 算出具体实参。普通 fn 和 $ 仍然是独立机制，没有自动换名保证。

src/templates.inc 在声明时检查并展开依赖。模板绑定位置使用具体名字，不能使用形参。模板内属于绑定名字类别的字面名字必须局部绑定。展开时保守收集实参中全部名字，包括已绑定者。发现冲突后，在相同类别中选用未被占用的名字，按作用域重命名模板，实参原样插入。名字耗尽会报错。此机制只识别 binder 显式声明的构造子。它不改变一般替换函数，不将仅差绑定名字的树判为相等。

规则中的缩写在装载时展开。含绑定符的缩写暂时只接受具体规则实参，避免未来实例化时发生捕获。模式规则可直接写量词并用 where 明确限制新鲜性，参见 Separation。缩写不作为原始符号进入展开后的规则。system_code 导出规则时不保留排版和缩写信息。reify 对调用缩写的普通函数尚不能独立打包缩写环境。

测试中的 tests/legacy/zf03.delta 保留 0.3 版本供对照，运行入口是 theories/zf.delta。tests/syntax.delta 测试结合性、作用域和嵌套换名。运行预算与深度限制可能提前中断大型输入。

## 从形式语言开始

先运行 `./delta examples/language/names.delta`。集合论与群论的完整加载命令见 [theories/README.md](../../theories/README.md)。当前示例由 DML 直接加载。tests/legacy 单独保存 0.2 的生成器和回归样本。

```dml
language Named {
    Variable ::= indexed(x,y,z);
    Constant ::= identifier(a,b);
    Relation ::= indexed(r);
    Term ::= Variable | Constant;
    Formula ::= Atom(Relation,Term,Term) | Forall(Variable,Formula);
}
```

- identifier 枚举准确拼写。indexed 允许原名或追加任意非空十进制数字串。x01 和 x1 区分。前缀不能以数字结尾。名字以 ASCII 小写字母起首，随后可用字母、数字和下划线。true 和 false 保留。不同类别不允许重叠。
- Term 包含 Variable 和 Constant，树上不增加包装。构造子大写起首，括号内写已声明类别或当前递归类别。裸写已声明类别表示包含，零元构造子可用 E() 消歧。可在同一语言声明块里写 Formula += ...; 追加选项。scoped 语言支持跨文件扩张，先加载基语言。见 [同名语言](../../examples/language/scoped.delta) 和 [定义消去](../../examples/language/extension.delta)。
- Atom(r2,x,a) 是公式。Atom(x,r2,a) 和 Forall(a,Atom(r2,x,a)) 在合式性检查时被拒绝。固定元数的关系也可以直接声明为 In(Term,Term)。DML 的普通 AST 构造操作允许构造未检查的树，规则声明、类型边界和证明核验时检查类别。
- 规则形参、函数参数、模式绑定或当前 let 优先于同名对象。@x 明指对象语言的 x，打印时也带 @。match 中普通小写模式仍然绑定，匹配固定名字用 @x。零参数函数不可与对象名重名。各语言在同一运行中共享名字表。
- 规则模板中的 $name 插入已有 let 树，插入时检查其类别。它保留对象名，允许外层量词绑定。函数调用仍用普通表达式。旧例见 tests/legacy/zf03.delta。

## 0.5.0 的语言扩张

运行 `./delta examples/language/scoped.delta` 查看不同语言如何复用同一套记号，再运行 `./delta examples/language/extension.delta` 查看新增谓词的定义与消去。引入规则时，`import` 默认保留原参数范围，`reinstantiate` 显式扩大范围。详见 [DML 手册](../../DML.md)。示例核验具体推导，一般保守性仍待证明。

## 继承和推导

`system Child extends Parent { ... }` 只允许添加新规则，继承语言和判断，禁止覆盖。system_code 给出展开后的系统。infer(S,p) 检查推导并返回结论。lift(S,T,p) 沿继承链复制证明，重标每个证明节点后复核结论。跨语言翻译仍由 DML 编写。

从这里开始。只需 C++17 标准库。Python 3 用于回归测试。以下命令在解压后的 Delta 目录执行。

```sh
g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/main.cpp -o delta
./delta examples/tt.delta
./delta std/hoare.delta examples/fold.delta
python3 tests/test.py ./delta
```

Windows PowerShell 已用 MSYS2 UCRT64 g++ 和 Python 通过回归。以下 Visual Studio Developer PowerShell 命令尚未实测。

```powershell
cl /std:c++17 /EHsc /utf-8 src/main.cpp /Fe:delta.exe
.\delta.exe examples\tt.delta
.\delta.exe std\hoare.delta examples\fold.delta
py tests\test.py .\delta.exe
```

也提供 Makefile 和 CMakeLists.txt。已测试 Linux 下的 GCC 和 make 路径。

## 先改一次程序

打开 examples/fold.delta。找到 Double.word，把 Dot 分支的两层 Bar 改成一层，删除具体输出的 assert 行，重新执行第二条示例。程序会打印 Fold(Put(Keep))。原来的证书给出的是两层 Put，因此最后的目标检查会报 goal mismatch。接着从 std/hoare.delta 中删掉 Identity 规则并恢复原始示例，检查会报告 unknown rule。这两项改动都无须重新编译 C++。

## 两项实验的边界

**tt.delta** 定义简单类型 λ 演算与一阶自然演绎的一个片段。用索引表示变量，用空上下文限制全称引入。对闭项 λf:A→B.λa:A.f a 的推导，先检查 TT，再执行 Erase.go，最后检查目标推导和全称闭包。这里只核验给定推导。没有把上一轮 C++ 原型中的 TT 专用归纳检查移入内核。

**fold.delta** 使用两个不同的语言。Double.word 把每个点变成两根竖线。DMLToH.compile 分析实际函数定义，只接受空串分支返回 Nil、后继分支在直接尾递归结果外包若干层 Bar 的程序。输出的 Fold 表示从 Nil 起步，对每个点执行同一个动作。Keep 保留尾部结果，Put 在动作结果外包一根竖线。该翻译只依赖代码结构，可更换 Double 的名字。

**std/hoare.delta** 是用户可替换的普通规则文件。TotalEven 是一个特定完全正确性三元组的简写。前置条件为任意有限点串，后置条件为输出由偶数根竖线构成。Identity 允许 Keep，Two 在保持偶数的动作外再加两根。Induction 由动作保持偶数推出整个 Fold 满足契约，其依据是空串输出 Nil，且每次对更短的尾部递归。这条归纳规则由这个系统直接给出。通过检查只表示该证书在该系统中成立。尚未证明编译器的保真性、这套规则的可靠性或 TT→FOL 的一般正确性。当前还没有通用 Hoare 断言语言。

## DML 速查

- 文件按命令行顺序加载到同一进程。标识符使用 ASCII。双斜线到行末为注释。构造子及判断名大写开头，模式变量和规则参数小写开头。scoped 语言可以复用本地名，块外用限定名。零元树可写 Nil 或 Nil()。
- language 先声明 sort，再写 ctor。system 引用一个语言，先声明 judgment，再声明规则。模板参数须显式声明。前提有序，空前提即公理。where 目前接受已定义的 Bool 函数及由规则参数和构造子组成的实参。
- fn 体是单个表达式或顶层 match。模式按序选择，重复变量要求同一棵树，_ 通配。仅有函数调用、树构造、参数和自递归等基本能力。函数不捕获脚本 let。translation 内调用同组函数也要写限定名。endpoints(Erase) 返回源和目标，端点目前只检查声明存在。
- Step(系统,规则,Args(实参...),From(前提...)) 是候选推导树。Proof 参数只检查根标签。check(系统,记录,目标) 递归核对规则、类别、所有前提、条件和结论。成功返回 true，失败终止脚本。任意普通树都不能凭自身标签获得推导效力。
- print 表达式; 输出树。assert 布尔表达式; 检查运行结果。eq 比较结构。split 取得根名和子树。isBinder 辨认小写模式名。
- reify(函数名) 和 system_code(系统名) 返回 Code(定义,Dependencies(...))。依赖通过符号名保守收集，可多收同名引用，依赖当前语言签名环境。to_ast 把树转为 Node(@名称,子项链) 以供查看。Code 可手工构造，不能充当来源证明。尚无独立包加载和版本身份机制。
- 退出码 0 表示完成，1 表示错误，2 表示资源不足。--fuel=100000 设置后续求值、类别判断与证明检查共用的剩余调用预算。另有深度限制。预算只用于限制本次运行，不是可移植的证明证据，也不限制所有内存操作。限于本地可信示例。

## 下一步

先把名称解析、绑定、规范程序表示和依赖快照做完整，再把动态 make_system、执行证据重放及通用 DeltaSyntax 接入同一表示。当前版本只支持声明式系统构造，不能直接运行完整 2.2 草案。尚无 REPL、一般替换、静态类型推断或通用程序验证器。

src/core.hpp 提供树、解析和匹配。src/main.cpp 提供声明加载、执行、引用和规则核对。tests/test.py 包含正例、故意篡改和资源限制测试。
