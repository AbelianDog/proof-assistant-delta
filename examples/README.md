# 按用途找示例

命令从项目根目录运行。教材的完整练习在 [textbook](../textbook/README.md)，多文件数学项目在 [theories](../theories/README.md)。

## 独立运行

- [名字与编号](language/indices.delta) 和 [扩张与侧条件](conditions.delta)
- [翻译复合](translation/compose.delta)、[按编号奇偶选择译文](translation/parity.delta)、[传递证明见证](translation/witness.delta)
- [从开关程序到句法证明](translation/syntax-guide.delta) 与 [读取执行记录](execution.delta)

```sh
./delta examples/language/indices.delta
./delta examples/translation/syntax-guide.delta
```

## 先加载对应理论

[反射](reflection/rule-number.delta)读取系统定义。第三个文件选用与第一个文件对应的 [IPC](reflection/ipc.delta)、[K](reflection/k.delta) 或 [CPL](reflection/cpl.delta) 调用脚本。

```sh
./delta theories/ipc.delta examples/reflection/rule-number.delta examples/reflection/ipc.delta
```

[IPC](ipc.delta)、[模态 K](k.delta)、[Post](post.delta)、[Hoare](hoare.delta)、[群](group.delta)、[集合论](zf.delta) 都需要先加载相应定义。完整命令见[理论目录](../theories/README.md)。

## 兼容性材料

以下文件保留旧语法，运行时加 --legacy。它们用于核对早期设计。

- [名字](language/names.delta)、[作用域](language/scoped.delta)、[扩张](language/extension.delta)
- [表面记号](surface.delta)、[类型论](tt.delta)、[Hoare 翻译](fold.delta)。最后一个需要先加载 [旧 Hoare 定义](../std/hoare.delta)。

## 旧路径对照

原先直接放在 examples 的 indices、names、scoped、extension 移入 language。compose、parity、witness、syntax-guide 移入 translation。rule-number 和对应的驱动文件放在 reflection。保留原文件名。
