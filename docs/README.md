# 文档目录

先找自己要做的事。现有命令以[语言手册](../DML.md)为准。设计稿包含实验性写法。

| 想了解什么 | 建议顺序 |
|---|---|
| 初次使用 | [教材与独立练习](../textbook/README.md) → [示例目录](../examples/README.md) |
| 为什么要研究形式系统之间的关系 | [研究纲领](../PHILOSOPHY.md) → [四个短实验](../theories/samples/README.md) |
| 翻译如何处理程序本身 | [逐行讲解](translation/SYNTAX_GUIDE.md) → [程序包、编码和回读](translation/INTERNALIZATION.md) |
| 当前实现和信任边界 | [实现地图](../ARCHITECTURE.md) → [测试记录](../tests/results.txt) |
| 尚在研究什么 | [路线图](../ROADMAP.md) → [翻译的五个目标](translation/TRANSLATION.md) |
| 设计提案 | [Delta.Syntax](translation/DELTA_SYNTAX.md) → [参数化翻译和哥德尔证明](translation/PARAMETRIC_TRANSLATION.md) |

## 历史资料

- [功能沿革和例子](history/RELEASES.md)
- [早期翻译设计](history/DESIGN-TRANSLATION.md)和 [0.6 设计讨论](history/DESIGN-0.6.md)
- [0.5 使用说明](history/README-0.5.md)与[旧手册](history/DML-0.5.md)

专题文档从根目录移至 translation，早期版本资料移至 history。示例中的命令依然从项目根目录运行。
