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

[反射](reflection/rule-number.delta)读取系统定义。第三个文件选用与第一个文件对应的 [IPC](reflection/mp-in-ipc.delta)、[K](reflection/mp-in-k.delta) 或 [CPL](reflection/mp-in-cpl.delta) 调用脚本。

```sh
./delta theories/ipc.delta examples/reflection/rule-number.delta examples/reflection/mp-in-ipc.delta
```

[IPC](proofs/ipc-identity.delta)、[模态 K](proofs/k-distribution.delta)、[Post](proofs/post-grammars.delta)、[Hoare](proofs/hoare-programs.delta)、[群](proofs/group-inverse.delta)、[集合论](proofs/zf-axioms.delta) 都需要先加载相应定义。完整命令见[理论目录](../theories/README.md)。
