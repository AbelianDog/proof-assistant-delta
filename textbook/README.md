# 用 DML 写一份证明

[阅读 PDF](Delta.pdf) · [Typst 源稿](main.typ) · [语言手册](../DML.md)

第一次写证明先读第 2–3 页。第 4–5 页对照对象名 x 和元变量 `$x`，第 6–7 页逐步推演证明模板。第 12 页对照源式和译文。第 13 页介绍开放符号。第 14 页介绍有前提的模板。第 15 页结合 PA 演示改写。第 16 页介绍标识符类别。第 17 页用 Hoare 逻辑演示赋值。第 18 页介绍证明翻译。第 19 页介绍恒等与复合。第 20 页介绍反射。第 21 页把程序本身编成对象表达式。第 22 页读取一次执行。第 23 页在程序包里选取入口。第 24 页介绍行内翻译。第 25 页介绍带参数的翻译。第 26 页介绍文件导入和同名系统。三道练习的答案在第 27 页，语法和报错速查在第 28 页。第 29 页介绍自定义证明策略和前行参数。第 30 页介绍自动化简。第 31 页介绍命名规则集。第 32–34 页讲解模式中的条件改写、子目标和递归准入，以及可表示性示例的假设。

第七课之后可以读[命题逻辑到一阶逻辑的完整案例](../theories/classical/README.md)，看怎样把译文放入证明。

每一课都有一个入口文件。请在项目根目录单独运行，每次只传一课。Windows 用 `./delta.exe textbook/lessons/01.delta`，Linux 用 `./delta textbook/lessons/01.delta`。

| 文件 | 练习 |
|---|---|
| [01](lessons/01.delta) | 给定 P 和 P → Q，推出 Q |
| [02](lessons/02.delta) | 分辨脚本中的 x 和对象名 x |
| [03](lessons/03.delta) | 实例化五步证明 |
| [04](lessons/04.delta) | 声明条件，编写私有辅助计算 |
| [05](lessons/05.delta) | 引用父系统的证明 |
| [06](lessons/06.delta) | 比较两种公理模式的参数范围 |
| [07](lessons/07.delta) | 将证明编码为数词和公式 |
| [08](lessons/08.delta) | 按需声明变量、节点和关系 |
| [09](lessons/09.delta) | 把两次 MP 合成一步 |
| [10](lessons/10.delta) | 混用固定名字和标识符类别 |
| [11](lessons/11.delta) | 检查目标证明是否证明了指定译文 |
| [12](lessons/12.delta) | 比较翻转两次和保持原样 |
| [13](lessons/13.delta) | 读取继承前后的规则 |
| [14](lessons/14.delta) | 把翻译程序存成一个字并核对 |
| [15](lessons/15.delta) | 跟踪两次翻转的执行顺序 |
| [16](lessons/16.delta) | 选取程序入口，读取分支并核对编码 |
| [17](lessons/17.delta) | 用 Panel[[On]] 指明源系统和表达式 |
| [18](lessons/18.delta) | 给同一个命题公式传入不同赋值 |
| [19](lessons/19.delta) | 导入 [Left](lessons/modules/left.delta) 和 [Right](lessons/modules/right.delta)，区分同名系统 |

读完第三课可以试试 [IPC 理论](../theories/ipc.delta) 和 [配套证明](../examples/proofs/ipc-identity.delta)。按顺序一起加载两个文件。

## 维护

正文直接读取十九课的源码。第十九课还需要 lessons/modules 下的两个文件。改代码后核对行号和答案，重新编译 PDF，运行回归。需要 Typst、Fira Code、模板目录内的楷体和 zh-format 0.1.0。首次编译可能需获取该包。

```sh
typst compile --font-path textbook/typst-template textbook/main.typ textbook/Delta.pdf
python -B -X utf8 tests/test.py ./delta.exe
```
