# Delta 0.26.0

Delta 用于定义形式语言和推导规则，核验有限证明，研究系统之间的构造性翻译。启动时不预加载任何逻辑。

**[读教程 PDF](textbook/Delta.pdf)** · [十八个独立示例](textbook/lessons) · [DML 使用手册](DML.md) · [研究纲领](PHILOSOPHY.md) · [架构](ARCHITECTURE.md) · [路线图](ROADMAP.md)

现在可以在目标证明中直接写源式。例如 `Ap(Lambda[[$f]],V(2))` 先把 λ 项翻译成 SKI 项，再写出它对 V(2) 的应用。见[第十七课](textbook/lessons/17.delta)和[四个实验](theories/samples/README.md)。

在 [第十八课](textbook/lessons/18.delta) 中，`CPL[[P → Q]]($v)` 把命题公式译成关于赋值 `$v` 的目标公式。双括号内写源式，右侧圆括号内写目标参数。

## 从哪里开始

| 想做什么 | 打开这里 |
|---|---|
| 跑第一份证明 | [编译和运行](#编译和运行) · [教材](textbook/README.md) |
| 看一个短小的数学项目 | [四个翻译实验](theories/samples/README.md) · [双重否定](theories/glivenko/README.md) |
| 找一门逻辑和它的例子 | [理论库](theories/README.md) · [按用途找示例](examples/README.md) |
| 理解 Delta 怎样读取程序 | [逐行教程](docs/translation/SYNTAX_GUIDE.md) · [可运行的开关示例](examples/translation/syntax-guide.delta) |
| 研究命题逻辑 | [一阶逻辑中的条件证明](theories/classical/README.md) · [PA 中的进度](theories/classical/pa/README.md) |
| 查开发资料和历史版本 | [文档目录](docs/README.md) · [功能沿革](docs/history/RELEASES.md) |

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

新示例 [conditions.delta](examples/conditions.delta) 展示语言扩张与条件替换。[旧手册](docs/history/DML-0.5.md) 和 [旧版示例说明](docs/history/README-0.5.md) 可用于对照。

## 验证边界

通过只说明所提交的记录符合所选规则。proof schema 只在具体实例上核验，Translation 可以输出表达式，计算结果本身不能证明性质。资源不足返回 Incomplete。解释器只用于可信本地脚本。
