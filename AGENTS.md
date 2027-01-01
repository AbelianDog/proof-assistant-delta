# Delta 开发交接

适用于本目录及子目录。与用户用中文沟通。基线为 0.55.0，C++17。这里记录长期约束，具体任务以用户本轮指示为准。不要把路线图当成已经授权的开发任务。

## 版本与提交

- Git 提交使用 Conventional Commits 格式，标题和正文均用英文。例如 `feat(kernel): support open symbol families` 或 `chore: refresh test results`。

- 除非用户明确要求，不再更新 textbook 教材、教材 PDF 和 DML.md 语言使用手册。

- 完成一批实质性功能或修复后，自行判断是否更新版本号。同步更新 README、ROADMAP 和相关架构说明、示例、测试记录及构建配置。
- 更新完成并验证后，自行检查差异并提交相关改动到本地 Git。保留用户无关的未提交工作。推送到远程另按用户指示执行。

## 第一次进入项目

1. 先读 [PHILOSOPHY.md](PHILOSOPHY.md)，理解“系统间关系”和“内部化”在本项目中的含义。读 [ARCHITECTURE.md](ARCHITECTURE.md) 确认信任边界。
2. 写 DML 前读 [DML.md](DML.md)，先看 textbook/lessons 的独立示例。理论定义见 theories，配套证明见 examples/proofs。研究翻译时看 theories/samples 和 examples/translation。
3. 读 [ROADMAP.md](ROADMAP.md) 区分现状、建议和未决问题。若只接到“熟悉项目”，先报告理解和基线，不直接按路线图改代码。
4. 先检查本地变动。若有 Git 仓库，保留用户未提交的工作。优先运行与改动相关的精简测试，避免每次遍历所有项目。按影响范围或用户要求安排完整回归。构建命令见下。

## 不可悄悄改变的设计决定

- Delta 研究用户定义的形式系统及其关系。不要假定一切系统都建立在一阶逻辑、类型论、集合论、PRA 或某套 Hoare 逻辑上。对象系统完全可以包含非构造性公理。
- 内核执行通用句法操作及有限推导核验。任何具体数学推理原则都要出现在所选系统的规则中。禁止为某个例子在 C++ 中特判证明成功。求值结果、超时、测试覆盖率均不能代替证明。
- 保持原始语言的合式性可判定。语言作者声明有限文法，内核统一检查。不要让任意 DML 回调决定原始合式性。更复杂的合法性先放进系统判断与规则。
- 公理是零前提规则。保留规则模式、显式参数、有序前提和程序化侧条件。递归调用须通过结构下降检查，证书不能豁免。资源耗尽报告 Incomplete，不能据此断定条件为假或程序发散。
- 保持记号、无环缩写、增加原始符号并附加定义公理、一般程序四者分离。缩写不能调用程序。改绑定处理时测试自由变量、遮蔽、嵌套及名字耗尽。
- Translation 是可执行代码。要能把程序本身作为句法对象送入用户定义的系统。区分执行一次、核验一次目标推导、在指定系统中证明一般性质、证明编码保真四项工作。
- 核心机制保持通用。优先将逻辑、公理、β 归约等写入 DML。新增数学示例应可由人直接读写。勿将生成文件恢复为主要源码。

- 新写的 Delta 源码用 ASCII 标识符和可直接键入的 ASCII 记号。数学排版使用 display 别名。注释可用中文。这是书写约定，不限制解析器接受已有源码。

## 构建与验收

在含 Makefile 的目录运行。Linux 或有相应工具的终端使用以下命令。

```sh
make test
./delta textbook/lessons/01.delta
./delta textbook/lessons/14.delta
./delta textbook/lessons/15.delta
./delta textbook/lessons/16.delta
./delta textbook/lessons/17.delta
./delta textbook/lessons/18.delta
./delta textbook/lessons/19.delta
./delta --brief --fuel=30000000 theories/glivenko/main.delta
./delta --brief --fuel=5000000 theories/samples/ski/main.delta
./delta --brief --fuel=5000000 theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/addition.delta theories/samples/unary/source.delta theories/samples/unary/pa.delta
./delta --brief --fuel=5000000 theories/samples/unary/source.delta theories/samples/unary/sets.delta
./delta --brief --fuel=5000000 theories/samples/ski/calculus.delta theories/samples/ski/compiler.delta theories/samples/ski/check.delta
./delta --brief --fuel=5000000 theories/samples/duality/lattice.delta theories/samples/duality/dual.delta
./delta --brief --fuel=2000000 theories/ipc.delta theories/glivenko/lemmas.delta theories/glivenko/example.delta theories/glivenko/contexts.delta theories/glivenko/read.delta theories/glivenko/properties.delta
./delta --brief examples/execution.delta
./delta --brief examples/proofs/pa-tactics.delta
./delta --brief examples/proofs/pa-simp.delta
./delta --brief examples/proofs/pa-rulesets.delta
./delta --brief examples/proofs/pa-conditional.delta
./delta --brief examples/proofs/pa-graphs.delta
./delta --brief examples/proofs/representation.delta
./delta --brief examples/proofs/termination.delta
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/fold-logic.delta theories/classical/pa/totality.delta
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/fold-logic.delta theories/classical/pa/study.delta theories/classical/pa/fold-proofs.delta theories/classical/pa/derived-totality.delta
./delta --brief --fuel=2000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/classical/pa/trace.delta
./delta --brief --fuel=20000000 theories/classical/pa/hilbert.delta theories/classical/pa/logic.delta theories/classical/pa/substitution.delta theories/classical/pa/pa.delta theories/classical/pa/encoding.delta theories/classical/pa/program.delta
./delta examples/conditions.delta
./delta --brief theories/hoare.delta examples/proofs/hoare-programs.delta
./delta --brief theories/sets.delta theories/fol.delta theories/checks/sets-conditions.delta theories/zf.delta examples/proofs/zf-axioms.delta
```

Windows PowerShell 已安装 g++ 和 Python 启动器时可用下列命令。已在 Windows 用 MSYS2 UCRT64 g++ 和 python -B -X utf8 通过回归。

```powershell
g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/main.cpp -o delta.exe
py -3 -X utf8 tests/test.py .\delta.exe
```

- 基线 876 项。测试数量会变化，报告实际结果。缺依赖时说明哪些验证没做。不要改弱反例以消除失败。
- 改规则或语法时补一个正例和至少一个会被错误实现接受的反例。改内部化时测试源程序篡改或依赖改变。改表示格式时解释兼容性，并保留对旧表示的可核查比较。
- 行为变更同步修订相关示例和路线图。向用户说明实际测试、已知缺陷和自行决定的事项。元概念通常用自然语言解释，公式留给明确指定的对象系统。
