# Delta 语言定义修正案

本文记录下一版的设计目标。示例使用目标语法，不能据此判断 0.57.7 已支持哪些写法。末节列出待定问题。

## 1　语言与命名空间

| 写法 | 作用 |
|---|---|
| `language L {}` | 声明语言，自动建立命名空间 |
| `language L extends Base {}` | 在独立的语言中继承文法，保留祖先定义 |
| `open L;` | 允许在当前作用域使用 L 中的短名称 |
| `namespace L {}` | 在 L 的命名空间下声明内容 |
| `L.Term`、`FOL.MP` | 用点限定名称 |

系统内部默认使用所属语言，证明内部默认使用所属系统。短名有歧义时须限定，不能以打开顺序决定。取消 scoped。重新进入命名空间不能修改已封闭的文法。

## 2　文法

```delta
language FirstOrder {
    Var $x, $y ::= #lower[#num];
    Constant $c ::= #lower[#num];
    Function $f ::= #any[#num];
    Relation $R ::= #any[#num];

    Term $t, $u ::= Var | Constant | Function(Term*);
    Formula $phi, $psi ::= Bot()
        | Relation(Term*)
        | Term "=" Term as Eq infix 50
        | Formula "->" Formula as Imp infixr 20
        | "forall" ($x:Var) ($phi:Formula)
            as All prefix 10 binds $x in $phi;
}
```

| 写法 | 含义 |
|---|---|
| `T ::= ...;` | 定义范畴 |
| `T += ...;` | 仅在语言声明内部追加产生式 |
| `Term ::= Var;` | 引用已声明的范畴，允许 Var 作为 Term |
| `bot`、`Bot` | 排除范畴引用后，裸名均为固定标识符 |
| `Bot()`、`Eq(Term, Term)` | 零元、二元构造子 |
| `Formula $phi, $psi` | 排版代表元，不引入对象名字 |

统一采用 BNF，移除 sort、ctor。迁移旧文法时，原零元构造子须补括号以保持树节点身份。代表元不足时从范畴名首字母的小写形式起补位，跳过已用名字，z 后回到 a。

## 3　官方接口与下标

`#` 引出 Delta 提供的接口。以下词法类别取代 identifier、indexed 及 ident:: 系列写法。

| 类别 | 允许的名字 |
|---|---|
| `#lower`、`#upper` | 单个小写、大写字母 |
| `#lowerword`、`#upperword` | 全小写、全大写的词 |
| `#capital` | 首字母大写、其余小写的词 |
| `#greek` | 希腊字母的英文名 |
| `#any` | 任意合法的标识符 |

`[]` 表示下标。方括号内指定下标允许使用的符号。

| 声明 | 含义 |
|---|---|
| `#lower[#num]` | 小写字母可带自然数下标，如 x₀、x₁₂ |
| `#lower[#any]` | 小写字母可用任意允许的符号作下标，如 xᵢ |
| `abbr #nat = Zero \| Succ;` | 在系统内将数词展开成对象表达式 |

本阶段对象标识符本体禁用数字。数字只允许出现在显式开放的自然数下标中。普通数字后缀暂不引入。#num 不可单独作为产生式，不调用 #nat。优先级、元数、参数重复次数等使用 Delta 自己的数字。

## 4　开放符号与参数

开放符号的名字来自普通句法范畴。移除语言内独立的 symbol 族声明。文法封闭后仍能在外部登记符合声明的具体符号。

```delta
open FirstOrder;
symbol x, y : Var;
symbol c : Constant;
symbol f : Function(1);
symbol R : Relation(2);
```

| 产生式片段 | 参数规则 |
|---|---|
| `Pair(Term*2)` | 等同于 Pair(Term, Term) |
| `C(Term*2, Var, Term*3)` | 两个 Term、一个 Var、三个 Term |
| `Tuple(Term*)` | 固定构造子，每次可取任意有限多个 Term，包括零个 |
| `Function(Term*)` | Function 已声明为名字范畴，具体符号 f 登记后元数固定 |
| `C(Term*, Var, Term*)` | 切分歧义时要求显式标注范畴，如 C(x:Term, y:Var, z:Term) |

名字归属唯一时允许隐式登记。归属不唯一时用 symbol 指明。需要指定元数的符号必须预先登记。同一语言中的同一个具体名字不能重复登记到不同范畴。

## 5　记号与绑定

| 记号 | 示例 |
|---|---|
| 前缀、后缀 | `"~" F as Not prefix 60`、`T "!" as Fact postfix 80` |
| 左结合、右结合 | `T "+" T as Add infixl 40`、`F "->" F as Imp infixr 20` |
| 不结合 | `T "=" T as Eq infix 50` |
| 混合记号 | `"[" F "]" Cmd "[" F "]" as Triple mixfix 10` |

优先级为 1 至 999，数值越大结合越紧。淘汰 left、right、non 和 binder。

绑定参数用带括号的 `($名字:范畴)`。第 2 节的 All 仍是二元构造子，binds 指定名字声明位置和作用域。参数名只在该产生式中有效。自由出现、代入、遮蔽、α 等价检查和 Delta.Syntax 编码共用绑定信息。单纯出现检查不排除绑定出现。

代入保留可代入性侧条件及 Syntax.instance。匹配时先处理普通位置，再从自由出现处提取候选项，复查全部出现和捕获。没有自由出现时不能唯一恢复替换项，必要时显式给参。

## 6　独立排版

```delta
display FirstOrder {
    Bot := "$\bot$";
    Eq($t,$u) := "$t$ = $u$";
    Imp($p,$q) := "$p$ $\to$ $q$";
    All($x,$p) := "$\forall$ $x$ $p$";
}
```

显示模板可另存文件。参数按位置对应。缩写定义左端和调用处使用相同记号。未声明别名的构造子和运算符按原文显示。元变量省略 $，希腊字母元变量保留数学排版。对象标识符的显示遵守其所属语言，不因无关导入改变。

排版不改变句法树、翻译或证明核验。编辑器应复用内核提供的结构化文法，展示继承后的完整定义。

## 7　待讨论

- 下标与代入如何共用方括号。下标的具体输入形式、允许嵌套的范围。
- 表达式元变量的引用名如何书写，如何区分名字本身与数学显示。数字开头和含运算符的名字如何引用。
- 公理、规则、系统等声明名称的词法边界，限定名中的点和特殊字符如何引用。
- 多个变长参数段在范畴标注后仍有歧义时如何分段。变长参数的绑定作用域如何指定。
- 旧文法中独立的 nat 范畴如何迁移。不得直接替换成 #num 或 #nat。

自动生成推导陈述范畴及其翻译接口另案研究。
