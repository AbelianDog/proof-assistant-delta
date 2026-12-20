# 在纯一阶逻辑中证明经典命题逻辑的可靠性与完全性

[数学讲义（PDF）](proof.pdf) · [Typst 源稿](proof.typ)。讲义独立于程序，按定义、预设和证明展开。

[替换与编码的相容性](substitution.md) 给出一个编号重合的反例，说明具体替换与 Hi 的可证性为何可能不同，并推导验证 Split 保真性所需的较弱条件。

从仓库根目录执行以下命令。Windows 将 ./delta 换成 ./delta.exe。文件顺序有意义，预算由所有文件共享。

```sh
./delta --fuel=50000000 theories/classical/hilbert.dml theories/classical/first_order.dml theories/classical/quantifiers.dml theories/classical/hypotheses.dml theories/classical/metatheorems.dml theories/classical/translation.dml theories/classical/instance.dml
```

除了各引理，还应看到 Pure.Soundness、Pure.Completeness、Pure.Equivalence、CPL.Identity 和 Pure.Instance 通过。输出会展开缩写，阅读时可直接看 [条件与结论](hypotheses.dml) 和 [逐行推导](metatheorems.dml)。

## 先读哪几段证明

先从文件末尾的 Equivalence 往前读。九行中只引用了两个定理。分别找到它们的标题，再按需要展开下表中的引理。每个 proof 独立编号。

| 主证明 | 引用的结论 | 在这里做了什么 |
|---|---|---|
| Soundness（21 步） | TruthClosed | 第 6 行引用任意赋值的真式类封闭性。第 8 行才将它代入最小性，第 19 行推广赋值 |
| Completeness（18 步） | GroundComplete、CombineBranches | 第 9、10 行给出归纳基础和归纳步。第 11 行取 Sufficient 为归纳对象，第 13 行得出所有式子都是成员 |
| GroundComplete | DecideGround、Soundness | 在无字母公式的两个决定结果中，排除恒真式的否定可证 |
| DecideGround | DecideFalse、DecideArrow | 对无字母公式做结构归纳 |
| TruthClosed | 前六个引理 | 只用 $sem，逐一验证五类公理和 MP。$least 不参与这部分推理 |

Valid(x) 展开为对赋值的全称量化。TrueAt(v,x) 表示 x 属于 v 的真式类，需用 $truthSet 才能与 E(v,x) 互推。Dec、Suf 也只是成员关系的缩写，不能仅靠缩写展开得到成员性质。

## 单独核验一次推导的翻译

[replay.dml](replay.dml) 不加载一般定理。可在仓库根目录独立运行。

```sh
./delta --fuel=1000000 theories/classical/hilbert.dml theories/classical/first_order.dml theories/classical/quantifiers.dml theories/classical/hypotheses.dml theories/classical/translation.dml theories/classical/replay.dml
```

令 T 为 F → F。源证明从 T 和 T → (p₁ → T) 分离出 p₁ → T。Quote.proved 依次把三份证明的结论译为三个断言。目标证明 Replay 的第 3、7 行从公理封闭推出前两个断言，第 11 行实例化 MP 封闭条件，最后两次 Apply 得到第三个断言。最终前件只有 $dClosed。把第三份输入换成同样合法的 CPL.Base，源证明仍通过，但第 11 行不再是合法实例。

这里手工写出了目标推导。要把这种方法用于 Identity 的 Split 步，还差一条对应关系。例如把 p₀ → p₀ 中的字母换成真后，译文为 Arr(N(FalseCode),N(FalseCode))。而 $dBranch 中相应项是 Hi(Arr(Letter(Zero),Letter(Zero)),Zero)。两棵树不同，当前一阶签名没有等号，也没有让 Hi 自动执行的规则。赋值替换律仅谈 E，无法直接替换 D 内的项。一般的证明翻译仍须解决这个问题。

## 从一个命题到两个一阶公式

[源演算](hilbert.dml) 用 F 表示假，用 → 表示蕴涵。原子按 Z、Succ(Z)、… 编号。[翻译](translation.dml) 逐个构造子把公式送到一阶项。例如取 p 为 Atom(Z)，p → p 的代码 t 是 Arr(Letter(Zero),Letter(Zero))。对同一项可以问两个问题。

- M(Theorems,t) 简写 D(t)，表示 t 属于无前提可证式类。Quote.proved 读取已核验源推导的结论，构造这条断言。不同推导可以得到同一断言。
- ∀v, E(v,t) 表示每个赋值都满足 t。Quote.valid 从源公式构造这条断言。

[实例](instance.dml) 用六行证明 p → p，再把 t 代入下面的全称结论。最后仍保留 H。若把 Quote.valid 中的公式改成 FalseCode，实例化核验就会失败。

## 证明的精确范围

[Pure](first_order.dml) 是无等号、单域的经典一阶逻辑片段。每行 C ⇒ P 都是一阶公式，局部假设写成 C 的合取项。[量词侧条件](quantifiers.dml) 检查推广和代入。遇到可能捕获时保守拒绝，不自动换名。E、M 和所有编码函数在逻辑规则中没有特殊解释。

令 V(x) 简记 ∀v, E(v,x)，H 代表文件中的 $hyp，H₀ 代表 $soundAssumptions。已核验三个封闭条件命题。

```text
H₀ ⇒ ∀x (D(x) ⇒ V(x))
H  ⇒ ∀x (V(x) ⇒ D(x))
H  ⇒ ∀x (D(x) ↔ V(x))
```

这里的 x 在预期解释下遍历所有有限公式。没有任意前提集 Γ，也没有使用紧致性。以下假设均以 expr 定义，只有放在前件中才能使用。

## 为什么可证式都恒真

H₀ 给出假与蕴涵的真值条件、赋值与替换的一致性、真式类的成员条件，以及可证式类的最小性。具体地，对任意类码 s，若 s 包含下列五类式子并对 MP 封闭，那么所有 D 中的式子都属于 s。

用 ¬a 简写 a → F，T 简写 F → F，h 和 l 分别将 a 中第 i 个字母的所有出现换成 T 和 F。

| 模式 | 形式 | 在固定赋值下成立的理由 |
|---|---|---|
| Truth | F → F | 前后件相同 |
| Consequent | b → (a → b) | 已有 b 时可忽略 a |
| Vacuous | ¬a → (a → b) | a 和 ¬a 产生矛盾 |
| Refute | a → (¬b → ¬(a → b)) | 由 a 和 a → b 得 b，与 ¬b 矛盾 |
| Split | h → (l → a) | 对字母的真假用排中律，选与赋值一致的分支 |

这是为本证明选取的 Hilbert 公理基。Split 写成带句法侧条件的零前提规则，只核对两次树替换。唯一有前提的规则 MP 从 a → b 与 a 得到 b。

固定 v，取 s 为 TruthSet(v)。依次验证表中五项，再用蕴涵真值条件验证 MP 保真。此时才应用最小性得到 D(x) ⇒ E(v,x)，最后推广。

## 为什么恒真式都可证

H 还要求 D 本身满足上述六项封闭条件，并提供两个归纳原理、两个类的定义和两条更新赋值的替换律。

1. 先看不含命题字母的式子。令 Decided 的成员条件为 D(a) ∨ D(¬a)。F 的否定由 Truth 得到。对于 a → b，若已有 ¬a，用 Vacuous。若已有 a 和 b，用 Consequent。若已有 a 和 ¬b，用 Refute。逐次 MP 后，每种情形都得到了原式或其否定的证明。由 $groundInd，无字母式都能这样决定。
2. 若无字母式恒真，便不能有其否定的证明，否则可靠性推出 F 为真。因此它可证。
3. 令 Sufficient 的成员条件为 V(a) ⇒ D(a)。$sufDef 只定义成员资格，尚未断言任何式子是成员。上一步给出了归纳基础。若 a 恒真，把任意 v 的第 i 位分别置真和置假，a 仍为真。由 $setOn、$setOff，h 和 l 对任意 v 成立。若两者都属于 Sufficient，则 D(h) 和 D(l) 成立。对 Split 连用两次 MP 得 D(a)。
4. 用 $splitInd 得到所有式子都属于 Sufficient，展开成员条件即得完全性。在有限树上，这个归纳原理的理由是每次选取一个实际出现的字母，两个分支中不同字母的数量都严格减少。分支树的大小可以增加。

## 前件的预期解释和边界

可取所有有限命题公式作单一论域。用枚举将域元素解释为字母编号，另用枚举解释为有限真值支持集。任一公式只读有限多位，因此每种相关赋值都有代表。On 和 Off 添加或删除一位。Zero、Next 按编号解释，Hi、Lo 做实际替换。E 按真值表解释。

给 Theorems、Ground、Decided、Sufficient 和各 TruthSet(v) 分配互异的类码，M 按相应成员条件解释，其余类码可代表空类。Theorems 取实际有限推导的结论集，其最小性来自对推导的归纳。两个归纳条件分别来自无字母树的结构和有限字母数。这里量化的是域中的类码，无须假定每个子集都有代码。

这是对预期解释的外部说明。Pure 尚未证明任意 DML 程序与这些解释吻合，也未证明 Quote 或 branches 的程序保真性。修改源演算不会自动更新前件。用别的 Hilbert 公理基时，需要重新核对封闭条件并证明相应引理。
