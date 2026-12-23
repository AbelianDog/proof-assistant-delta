# Delta 语言设计书

[阅读 PDF](Delta.pdf) · [Typst 入口](main.typ) · [实验](06.typ) · [未决问题](07.typ)

本书对应 Delta 0.28.0，解释器和示例基线为 90cf2b5。01 至 07 分别说明设计目标、语法、数据模型、核验机制、接口、实验与未决问题。附录收录术语、关键字、部分 EBNF、诊断、实现索引与版本沿革。

## 从仓库根目录构建

使用 Typst 0.15.1 验证。排版使用 Microsoft YaHei、KaiTi_GB2312、Fira Code 和 New Computer Modern。请检查本机字体，字体替换会改变分页。

```sh
typst compile --root . --font-path textbook/typst-template docs/design/main.typ docs/design/Delta.pdf
```

正文通过 Typst read 直接读取仓库脚本。更改示例后要重新审阅行号、正文和结果。第六章的摘录来自完整命令的输出。运行以下命令可检查所有实验退出状态与末行摘录。Windows 将可执行文件路径换成 ./delta.exe。

```sh
python -B -X utf8 docs/design/verify.py ./delta
```

验证脚本只运行书中列出的 Delta 输入，不经 shell。请仅对可信仓库执行。附录 D 的改错实验另按说明用副本复核。解释器回归命令见[开发说明](../../AGENTS.md)。
