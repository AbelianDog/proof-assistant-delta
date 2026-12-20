# 从第一棵树到第一份推导

[打开教程 PDF](Delta.pdf) · [Typst 源文件](main.typ) · [逐课代码](lessons)

从项目根目录开始。按课号顺序加载，前一课的名字会在后一课继续使用。只读前三课就只传前三个文件。第七课也可以独立运行，用来对照同名变量的影响。

```powershell
cd textbook/lessons
../../delta.exe 01.dml 02.dml 03.dml 04.dml 05.dml 06.dml 07.dml
cd ../..
```

Linux 下把命令中的 `../../delta.exe` 换成 `../../delta`。完整运行应有 10 行 PASS，末尾能看到改名后的量词 `All(@x0, ...)`。

## 不写函数的路线

在 lessons 下运行以下两条命令。第一条比较记录、结论与迁移后的记录。第二条独立演示两个判断头共用一套规则。

```powershell
../../delta.exe 01.dml 02.dml 03.dml 05.dml inspect.dml migrate.dml
../../delta.exe manual.dml
```

## 维护

在根目录执行以下命令。需要 Typst、Fira Code 和模板目录中的楷体。首次编译可能需要联网获取 zh-format 0.1.0。

```sh
typst compile --font-path textbook/typst-template textbook/main.typ textbook/Delta.pdf
python -B -X utf8 tests/test.py ./delta.exe
```

正文用 read 直接读取课程文件。改动代码时核对文中的行号、预期输出和书末解答，检查 PDF 分页，再运行回归。练习中的故意错误只在测试中构造，配套文件始终保留可运行的版本。
