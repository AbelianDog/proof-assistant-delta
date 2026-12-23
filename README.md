# Delta 0.23.0

Delta 用于定义形式语言和推导规则，核验有限证明，研究系统之间的构造性翻译。启动时不预加载任何逻辑。

**[读教程 PDF](textbook/Delta.pdf)** · [十六个独立示例](textbook/lessons) · [DML 使用手册](DML.md) · [研究纲领](PHILOSOPHY.md) · [架构](ARCHITECTURE.md) · [路线图](ROADMAP.md)

[从头理解 Delta.Syntax 与 Translation](SYNTAX_GUIDE.md) · 从[可运行的开关示例](examples/syntax-guide.delta)开始，逐行解释程序引用、读取分支、编码和证明。

研究提案见[参数化翻译与哥德尔证明](PARAMETRIC_TRANSLATION.md)。新语法尚未实现。

0.23 新增 [Delta.Syntax](textbook/lessons/16.delta)。在同一程序包中选取入口，读取分支，直接在 translation 内声明编码。[三行证明](theories/classical/pa/derived-totality.delta)从实际程序取得五个见证，再调用普通证明模板。

另见 [Glivenko 实验](theories/glivenko/README.md#用-deltasyntax-研究公式翻译本身)。在独立的 Contexts 演算中核对实际缩写，证明公式翻译的全定义性和句法单射性。

[全定义性证明](theories/classical/pa/TOTALITY.md)在用户定义的 Folds 中证明，每个有限编号和每个合式命题公式经这份翻译都有输出。证明只读取程序，使用两次结构归纳。

0.22 可以把程序和一次执行直接写成目标语言的构造子。见[第十五课](textbook/lessons/15.delta)、[两行表的审阅规则](examples/execution.delta)和[由第三个系统核验 Code.letter 的递归调用](theories/classical/pa/trace.delta)。

0.21 可以把实际翻译程序连同依赖编码成目标系统的表达式。先运行[第十四课](textbook/lessons/14.delta)，再看[把 Code.formula 编成 PA 闭项](INTERNALIZATION.md)。生成时自动解码核对。PA 中的一般执行关系仍待定义。

0.20 允许翻译读取系统的声明和规则。先看[第十三课](textbook/lessons/13.delta)，再用[同一程序给三个系统中的 MP 编号](TRANSLATION.md#四参数化与反射)。

0.19 支持在 map 内定义私有辅助计算。[按编号奇偶分类](examples/parity.delta)展示了如何一次调用带分支的复合翻译。

0.18 支持恒等翻译与复合。先试[翻转两次](textbook/lessons/12.delta)，再看[三个系统间的证明复合](examples/compose.delta)和 [Glivenko 往返实验](theories/glivenko/roundtrip.delta)。

0.17 的 proofmap 可以把源规则的实例参数传给目标证明模板。见[隐藏见证的例子](examples/witness.delta)。Glivenko 自动翻译减少了反复复制和核验。

0.16 新增 fold 和 proofmap。[第十一课](textbook/lessons/11.delta)展示如何检查证明的译文。[Glivenko 实验](theories/glivenko/README.md)自动构造 IPC 推导。后续目标见[五阶段研究计划](TRANSLATION.md)。

0.15 统一使用 `.delta` 后缀。模态 K 可直接写 `□P → □(Q → P)`，IPC 用 `P(0)` 编号。见[名字与编号示例](examples/indices.delta)。

0.14 将 [theories 中的形式系统](theories/README.md)统一到当前语法，新增 [Hoare 部分正确性](theories/hoare.delta)及[顺序、分支和循环证明](examples/hoare.delta)。

0.13 支持 `Atom ::= p | q | ident::BigLetter;`。固定名字可以直接使用，符合类别的新名字用 symbol 登记。见[第十课](textbook/lessons/10.delta)。

0.12 可以从改写前后的表达式提取替换位置。见 [PA 加法交换律](theories/classical/pa/addition.delta)和[无前提可靠性与完全性的证明计划](theories/classical/pa/PLAN.md)。

0.11 支持带前提的证明模板。[第九课](textbook/lessons/09.delta)演示如何把两次分离合成一步。[PA 加法证明](theories/classical/pa/addition.delta)用同一种机制复用等号替换和归纳。

0.10 支持按需声明变量和原始符号。可先定义图的文法，再用 `symbol Edge : Relation(2);` 引入二元关系。见[第八课](textbook/lessons/08.delta)。

0.9 新增 [translate 块](theories/classical/README.md#读懂一次翻译) 和 [行内推导](DML.md#分行证明)。用 `--brief` 隐藏 PASS 后展开的目标，保留源式和译文对照。

## 双重否定翻译

[Glivenko 实验](theories/glivenko/README.md)把排中律、双重否定消去和皮尔士律译到 IPC，并演示如何证明翻译后的 MP。

## 经典命题逻辑的可靠性与完全性

[在 PA 中重写的实验](theories/classical/pa/README.md) 已核验加法归纳及假、字母和蕴涵三类编码的一般分离定理。一般可靠性与完全性仍待在 PA 中证明。

[运行与阅读证明](theories/classical/README.md)。0.8 加入一个 Hilbert 演算和纯一阶逻辑中的条件证明。对任意公式代码，在给定真值、替换、封闭与归纳条件下，无前提可证等价于对每个赋值为真。示例还将实际证明的结论译成一阶项并实例化定理。

第一次读证明建议从 [Equivalence 与引理阅读顺序](theories/classical/README.md#先读哪几段证明) 开始。要看如何从三个源证明的结论构造一份目标推导，可单独运行 [Replay](theories/classical/replay.delta)。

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

运行 `./delta.exe theories/ipc.delta examples/ipc.delta`。第一个文件给出直觉主义命题逻辑的公理模式和 MP，第二个文件用五步证明模板推导恒等式，再作析取引入。

## 旧文件如何运行

0.7 直接写对象公式，元变量声明和使用都带美元符号。0.6 的双括号文件用 `./delta --v06 tests/legacy/v06/lessons/02.delta`。

当前版本默认采用分行证明和直接的对象表达式。旧理论存于 tests/legacy/v05，历史示例保留原文件，运行时将 `--legacy` 放在第一个参数位置。两种语法分别启动进程。

```sh
./delta --legacy examples/tt.delta
./delta --legacy std/hoare.delta examples/fold.delta
./delta --legacy tests/legacy/v05/sets.delta tests/legacy/v05/fol.delta tests/legacy/v05/zf.delta tests/zf.delta
```

新示例 [conditions.delta](examples/conditions.delta) 展示语言扩张与条件替换。[旧手册](DML-0.5.md) 和 [旧版示例说明](README-0.5.md) 可用于对照。

## 验证边界

通过只说明所提交的记录符合所选规则。proof schema 只在具体实例上核验，Translation 可以输出表达式，计算结果本身不能证明性质。资源不足返回 Incomplete。解释器只用于可信本地脚本。
