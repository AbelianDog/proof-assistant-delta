# Delta 语言定义速查

以 0.57.7 为基线。表中各行是独立片段。**拟议**表示尚未实现，**待定**表示仍需选择写法。

## 1　语言与作用域

| 现行语法 | 作用 |
|---|---|
| `language L {}` | 定义语言。模块内自动采用局部命名空间 |
| `language L scoped {}` | 在模块外也使用局部命名空间，外部写 `L.Term` |
| `language L extends Base {}` | 继承已有的 scoped 文法，生成独立的局部命名空间 |

## 2　句法范畴

| 现行语法 | 作用 |
|---|---|
| `Term ::= Var \| Zero \| Succ(Term);` | 声明范畴，列出产生式 |
| `Term $t, $u ::= Var;` | 指定排版代表元，不引入对象符号 |
| `Term += Pair(Term, Term);` | 为已有范畴追加产生式 |
| `Term ::= Var;` | 若 Var 已声明，允许将 Var 用作 Term |
| `Index ::= nat;` | 纳入内置自然数记号 |
| `sort Term;` | 旧式范畴声明 |
| `ctor Zero():Term;` | 旧式零元构造子声明 |
| `ctor Succ(Term):Term;` | 旧式带参构造子声明 |

代表元不足时从范畴名首字母的小写形式起补位，跳过已用名字，z 后回到 a。例：`Formula $phi, $psi` 可显示为 φ、ψ、f、g。

## 3　标识符

| 现行语法 | 作用 |
|---|---|
| `Var ::= x \| y;` | 固定名字 |
| `Var ::= identifier(x,y);` | 显式枚举固定名字 |
| `Var ::= indexed(x,y);` | 固定词干，可带数字后缀 |
| `Var ::= identifier;` | 开放名字，使用前以 `symbol x : Var;` 登记 |
| `Var ::= ident::SmallLetter;` | 按类别开放，归属唯一时可隐式登记 |
| `Var ::= ident::SmallLetter[nat];` | 同上，允许数字后缀 |

| 类别 | 示例 | 类别 | 示例 |
|---|---|---|---|
| `SmallLetter` | a, b | `BigLetter` | A, B |
| `SmallWord` | abc | `BigWord` | ABC |
| `Capitalized` | Name | `Greek` | alpha, Beta |
| `Any` | a, Name | | |

**拟议**　排除已声明范畴等引用后，裸名 `bot`、`Bot` 均声明固定标识符。现行解析器将前者当作名字，后者当作零元构造子。**待定**　是否统一用 `Bot()` 显式声明零元构造子。迁移时需保留旧构造子的树节点身份。

## 4　记号与绑定

下表为产生式右侧。前缀和中缀的优先级为 1–999。

| 形式 | 现行写法 |
|---|---|
| 前缀 | `"~" F as Not prefix 60` |
| 中缀左结合 | `T "+" T as Add left 40` |
| 中缀右结合 | `F "->" F as Imp right 20` |
| 中缀不可结合 | `T "=" T as Eq non 50` |
| 绑定 | `"forall" Var F as All binder` |
| 混合记号 | `"[" F "]" Cmd "[" F "]" as Triple` |
| 成对分隔符 | `"\|" T "\|" as Abs` |
| 显示别名 | `Bot display "$\bot$"`，`F "->" F as Imp right 20 display "$\to$"` |

**拟议**　用带类型的参数和 `binds` 分开声明解析方式与作用域。是否移除旧 `binder` 待定。

```delta
Formula $phi, $psi ::= Bot display "$\bot$"
    | Term "=" Term as Eq non 50
    | Formula "->" Formula as Imp right 20 display "$\to$"
    | "forall" ($x: Var) ($phi: Formula) as All prefix 10 display "$\forall$" binds $x in $phi;
```

## 5　开放符号族与参数

| 语言内部，现行，计划移除 | 语言外部，保留 |
|---|---|
| `symbol Constant : Term;` | `symbol Home : Constant;` |
| `symbol Function(Term*) : Term;` | `symbol Next : Function(1);` |
| `symbol Predicate(Term*) : Formula;` | `symbol Edge : Predicate(2);` |

**拟议**　将族声明移回所属范畴的产生式。具体符号仍在外部登记，登记后元数固定。区分开放族和普通构造子的语法待定。

| 参数列表 | 含义 |
|---|---|
| `Pair(Term, Term)` | 现行，恰好两个参数 |
| `C(Term*2, Var, Term*3)` | 拟议，两个 Term、一个 Var、三个 Term |
| `C(Var, Term*)` | 拟议，一个 Var 后接零个或多个 Term |
| `C(Term*, Var, Term*)` | 拟议，切分歧义时要求标注范畴，如 `C(x:Term, y:Var, z:Term)` |

## 6　显示审查

| 输入 | 当前行为 |
|---|---|
| `Bot`、`->` | 无专属数学别名，需显式声明 display |
| `$phi`、`$psi` | 元变量自动显示为 φ、ψ，独立于对象标识符族 |
| `abbr nat = Zero \| S;` | 按声明将数词结构显示为数字，构造子名字可换 |
| `ident::Greek[nat]` | 编辑器还会扫描同文件和导入文件，可能影响其他语言的排版 |

**希腊字母的边界案例**　以下为公理悬停实测。仅改变导入内容，对象语言本身没有声明 Greek。

| 原意 | 无相关导入 | 导入另一语言的 `ident::Greek[nat]` 后 |
|---|---|---|
| 项目代号 `delta` | delta | δ |
| 版本标签 `alpha2` | alpha2 | α₂ |

**待定**　若希腊字母是全局书写约定，两列应始终使用希腊字母。若按对象语言决定，则两列都应保留原文。当前差异来自导入范围。
