> 本文保留 0.5 的用法。使用 0.6 解释器时，在第一个文件名前加 --legacy，并将该选项放在所有其他选项之前。新语法见 DML.md。

# DML 0.5.0 实用语言手册

初次使用请先跟着[七课入门教程](../../textbook/Delta.pdf)动手练习。本手册供查阅语法与接口。

以下按执行顺序介绍当前解释器。可单独运行标为 dml 的完整示例。命令行参数必须先列依赖，再列使用方。源码 UTF-8，注释从双斜线至行末。声明顺序有意义。没有模块导入、通用局部语句块或静态类型推断。

## 1. 一个完整的跨系统例子

保存下段为 demo.delta，运行 ./delta demo.delta。两个系统使用不同语言。目标规则把一个源构造层翻译成两个目标构造层。

```dml
language Source {
    Word ::= End | Add(Word);
}
language Target {
    Line ::= Nil | Bar(Line);
}
system S using Source {
    judgment Good(Word);
    rule Base() { conclude Good(End); }
    rule Next(w:Word) {
        premise Good(w);
        conclude Good(Add(w));
    }
}
system T using Target {
    judgment Even(Line);
    rule Base() { conclude Even(Nil); }
    rule Pair(v:Line) {
        premise Even(v);
        conclude Even(Bar(Bar(v)));
    }
}
translation Double: S -> T {
    fn word(w:Word)->Line {
        match w {
            End => Nil,
            Add(t) => Bar(Bar(Double.word(t)))
        }
    }
    fn go(p:Proof)->Proof {
        match p {
            Step(S,Base,Args,From) => Step(T,Base,Args,From),
            Step(S,Next,Args(w),From(h)) =>
                Step(T,Pair,Args(Double.word(w)),From(Double.go(h)))
        }
    }
}
let d = Step(S,Next,Args(End),From(Step(S,Base,Args,From)));
assert check(S,d,Good(Add(End)));
let image = Double.go(d);
assert check(T,image,Even(Double.word(Add(End))));
assert eq(infer(T,image),Even(Bar(Bar(Nil))));
print reify(Double.go);
```

最后两项检查分别使用翻译程序计算出的目标和手写目标。试把 Pair 的结论减去一层 Bar，原证书就不能推出预期结论。例子验证一个输入，不覆盖全部推导。

## 2. 语言、记号与缩写

```dml
language Small {
    Name ::= indexed(x,y,z);
    Constant ::= identifier(a,b);
    Term ::= Name | Constant;
    Fm ::= Term "∈" Term as In non 60
         | Fm "→" Fm as Imp right 20
         | "∀" Name Fm as Forall binder;
}
abbr Subset(s:Term,t:Term):Fm = ∀z, z ∈ s → z ∈ t;
print Subset(z,a);
assert eq(Subset(x,y),Forall(z,Imp(In(z,x),In(z,y))));
```

- identifier 枚举准确拼写。indexed 允许原名及任意非空十进制数字后缀。x01 与 x1 不同。前缀不能以数字结尾。对象名用 ASCII 小写字母起首，可续字母、数字、下划线。true 和 false 保留。类别的名字集合不能重叠。
- 构造子及判断名大写起首。零元可写 End 或 End()。类别包含不增加包装节点。引用已声明类别或当前递归类别，同一语言块内可用 Fm += ...; 添加生成式。禁止包含环。旧式 sort 与 ctor 仍可用，见 examples/tt.delta。
- as 之后是核心构造子名。non 禁止同级连写，left 左结合，right 右结合，prefix 前缀，优先级 1 至 999，大者先算。同级中缀结合性一致。binder 的第一参数是名字，第二参数是同类的体。连续绑定按书写次序从外向内，逗号后尽量向右延伸。使用圆括号控制范围。
- 记号可选 ASCII 单词、单个非 ASCII 字符、箭头 -> 和部分 ASCII 标点。符号表在进程中共享。避免给算符取关键字、局部名或函数名。无通用混合位置解析。
- @x 明指对象名。裸 x 在当前环境存在同名变量时优先取变量。规则模板引用顶层已构造的树需要 $name，插入不自动换名。不要将它与 abbr 混淆。
- abbr 大写开头，至少一个带类别参数。只能引用已有缩写、构造子、形参和允许的字面名字。禁止 fn、$、递归和前向引用。模板绑定位置用具体对象名，属于绑定类别的字面名字必须在模板中被绑定。实现保守避开实参中的全部名字，候选耗尽时报错。上例第一次打印时改名以保留实参 z。
- 含绑定符的缩写用在规则里时需要具体实参。带未实例化规则形参的情况可写成显式公式，按需要用 where 检查新鲜性。自动改名依赖 binder 声明，eq 比较原始结构。

### 同名语言成员

用 `language Left scoped { ... }` 为类别、构造子和对象名加上语言前缀。语言名须大写开头且不含点，块内写无点的本地名。块外写 `Left.Term`、`Left.Eq(Left.x,Left.y)`。在模式中用 `@Left.x` 匹配固定对象名。数字后缀和绑定换名也保留前缀。

使用该语言的 system 块（含继承块）只启用该语言的记号。例如在两个系统中都能写 `t = t`，分别生成 `Left.Eq` 和 `Right.Eq`。块外恢复全局记号，函数、缩写和顶层表达式应显式写出限定构造子。判断仍须全局唯一，可以手写 `S.Th` 和 `T.Th`。函数、缩写及 let 也没有自动加前缀。

运行 `./delta examples/language/scoped.delta` 可查看两个语言之间的项、公式和推导翻译。旧式 language 保留原来的全局名字及导出格式。

## 3. 规则、侧条件和继承

judgment 登记判断头和有序参数类别。多个判断头可以由同一条规则连接，声明本身没有赋予任何推导。Step 记录一次规则应用，From 递归保存子记录。构造 Step 时不核验，infer 返回核验所得的判断，check 再比较目标。lift 只沿同语言系统继承链向后继或自身迁移，递归重标每个 Step 并核对结论，返回新记录。

fn 可以用来生成候选记录。若规则的 where 调用了函数，核验器还必须运行该函数。0.5.0 在此处信任一般递归求值器，没有单独提交的有限执行记录。

```dml
language Letters { Letter ::= identifier(a,b); }
fn allowed(i:Letter)->Bool { eq(i,@a) }
system L using Letters {
    judgment Seen(Letter);
    rule Start(i:Letter) {
        where allowed(i);
        conclude Seen(i);
    }
}
system Larger extends L {
    rule Extra() { conclude Seen(b); }
}
let p = Step(L,Start,Args(a),From);
assert check(Larger,lift(L,Larger,p),Seen(a));
assert check(Larger,Step(Larger,Extra,Args,From),Seen(b));
```

规则参数以小写字母起首。正文依次写零个或多个 premise、零个或多个 where、恰好一个 conclude。where 调用已登记的 Bool 函数，实参由规则形参和已知句法组成。前提顺序固定。继承只可增加新规则，不能改语言、增加判断或覆盖同名规则。不同系统可有同名规则。

### 扩张语言和引入规则

`language Plus extends Base { Fm += P(Term); }` 要求 Base 是 scoped 语言或其后继。Plus 拥有独立的限定名，继承原文法与记号，可再声明类别、构造子、名字及包含关系。原语言保持不变。即使只使用继承符号，Plus.x 和 Base.x 也结构不同。

下面节选自 [extension.delta](../../examples/language/extension.delta)。目标系统须先声明判断。

```dml
system Plain using Plus {
    judgment Prov(Plus.Fm);
    import Original Id as OldId map Th to Prov;
    import Original Id as Id map Th to Prov reinstantiate;
}
```

- import 逐条引入祖先语言上的规则。每种前提和结论判断都要写一组 map，目标判断的参数类别须与换过语言前缀的源签名完全一致。引入后的规则不能再经 import 转引，多级扩张请直接引用原规则。
- OldId 接受 Plus 语法的实参。核验时还要把整棵实参树换回 Base 前缀并按原文法检查，原 where 也在原实参上执行。新增谓词即便嵌套在旧联结词中也会被拒绝。
- Id 显式扩大参数范围。源规则有侧条件时，必须在 reinstantiate 后加 `with(f,g)`，依次指定每个 where 的目标函数。系统检查签名并在推导时执行，函数与原条件的数学关系由使用者论证。
- 引入规则不会建立 lift 路径。用 `./delta examples/language/extension.delta` 运行定义消去示例。最后一条推导的中间公式含 P，结论只用继承符号。脚本核对翻译后的旧语言结论，没有给出一般保守性证明。

## 4. 程序与观察接口

函数的完整名字不能与构造子或判断重名，无论声明顺序和元数如何。第二次声明会报错。旧脚本若使用了冲突名字，请改名并同步更新调用。例如，已有构造子 A 时，顶层不能声明 fn A，但翻译 Copy 中的 fn A 登记为 Copy.A，可以与 A 共存。

```dml
language L { T ::= A | B; }
system S using L { judgment J(T); }
translation Copy: S -> S { fn A()->T { B } }
assert eq(Copy.A(),B);
```

fn 函数体为一个表达式或顶层 match。实参先求值。分支按顺序匹配，裸小写模式变量绑定子树，重复出现要求结构相同，_ 通配，@x 匹配固定对象名。函数不闭包捕获顶层 let。递归写函数名，翻译内同组调用也写限定名。没有匹配项时报错。

| 接口 | 行为 |
|---|---|
| let、assert、print | 顶层保存值、要求结果为 true、打印核心树。每条以分号结束 |
| Ast、Bool、Proof、Code | 任意树、布尔值、候选 Step、双字段 Code。后两者只做浅检查 |
| Step(S,R,Args(...),From(...)) | 依规则声明顺序给实参及前提。空列表写 Args、From |
| infer(S,p) | 递归核验并返回实际判断 |
| check(S,p,g) | 核验并比较 g。成功为 true，失败退出脚本 |
| lift(S,T,p) | 验证继承路径，重标推导节点并复核结论 |
| eq(a,b)、split(t) | 结构相等、拆为 Parts(根名,Children(...)) |
| isBinder(t) | 检查小写模式变量的书写形状，不判断对象变量是否受量词约束 |
| endpoints(T) | 查看翻译的源、目标声明。特殊源 DML.Syntax 用于内部化实验 |
| reify(f)、system_code(S) | 取已有声明及按名字收集的函数依赖 |
| to_ast(t) | 把树改写为 Node、More、End 组成的显式树视图 |

## 5. 常见错误

- unknown constructor or parameter 常见于漏加载签名、名字未声明或把程序调用放进规则模板。
- sort mismatch 先看出错构造子的参数序号。常元可以是项，却不一定是量词能绑定的名字。
- premise mismatch 检查前提顺序及实例化后的判断。goal mismatch 表明所得结论与目标不同，变量改名也可能导致差异。
- condition rejected 表示该次条件返回非真。退出码 1 还覆盖解析、类型与执行错误。退出码 2 表示资源不足，不能作否定结论。可在文件参数之前设置 --fuel=200000，深度上限另计。
