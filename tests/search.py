"""Search and replay only through the public command line."""
from pathlib import Path
import subprocess
import tempfile


def suite(exe, root):
    count = 0
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        script = folder / "test.delta"
        witness = folder / "result.prf"
        save = "--save-prf=" + str(witness)
        check = "--check-prf=" + str(witness)

        def run(title, code, flags, status, expected):
            nonlocal count
            script.write_text(code)
            result = subprocess.run([exe, *flags, script], capture_output=True, text=True, timeout=8)
            output = result.stdout + result.stderr
            if result.returncode != status or expected not in output:
                raise RuntimeError(title + "\n" + output)
            count += 1
            print("ok", title)

        hello = (root / "use-experience/helloworld.delta").read_text()
        run("find self", hello, [save], 0, "MP PC1 MP PC1 PC2")
        cache = "--prf=" + str(folder / "cache.prf")
        run("create cache", hello, [cache], 0, "FOUND PC.FindSelf")
        run("reuse cache", hello, [cache], 0, "REPLAY PC.FindSelf")
        original = witness.read_text()
        run("replay self", hello, [check], 0, "REPLAY PC.FindSelf")
        run("no witness overwrite", hello, [save], 1, "already exists")
        run("search fuel", hello, ["--fuel=1"], 2, "Incomplete")
        run("bounded search", hello.replace(":= auto;", ":= auto using (PC1);"), [], 2, "Incomplete")
        run("restricted witness", hello.replace(":= auto;", ":= auto using (PC1);"),
            [check], 1, "disallowed witness step")
        for title, data, error in [
            ("changed evidence", original.replace("Step(", "Bad("), "derivation mismatch"),
            ("wrong target", original.replace("FindSelf", "Bad"), "target mismatch"),
            ("trailing entry", original + "extra\n", "unexpected witness"),
            ("missing witness", "Delta.prf 1\n", "target mismatch"),
            ("short witness", original.replace(" PC2", "", 1), "incomplete witness"),
            ("changed step", original.replace(" PC2", " PC3", 1), "proof term mismatch"),
        ]:
            witness.write_text(data)
            run(title, hello, [check], 1, error)
        witness.write_text(original)
        changed = hello.split("proof SelfLaw")[0].replace("$A -> ($B -> $A)", "$B") + """
proof FindSelf in PC: A -> A := auto;
"""
        run("changed axiom", changed, [check], 1, "mismatch")
        witness.unlink()
        local = (root / "textbook/lessons/01.delta").read_text().replace(
            "by MP from 1,2", "by auto using (MP, 1, 2)")
        run("local steps", local, [save], 0, "MP 1 2")
        run("repeat earlier line", local.replace("3. Q by", "3. P by auto using (2); 4. Q by"),
            [], 0, "PASS S.Result")
        run("local replay", local, [check], 0, "PASS S.Result")
        run("earlier line", local.replace("MP, 1, 2", "MP, 1, 3"), [], 1, "earlier line")
        run("lemma", local + "proof Again in S: Q := auto using (proof S.Result);",
            [], 0, "proof:S.Result")
        schema = (root / "textbook/lessons/09.delta").read_text().replace(
            "by proof S.Twice from 1,2,3", "by auto using (proof S.Twice, 1, 2, 3)")
        run("schema", schema, [], 0, "proof:S.Twice 1 2 3")
        witness.unlink()
        guarded = (root / "textbook/lessons/04.delta").read_text().replace("by Accept", "by auto")
        run("schema search rejects arbitrary formula", hello + "proof schema X($X:Fm) in PC: $X := auto;", [],
            2, "Incomplete")
        run("guarded witness", guarded, [save], 0, "PASS Pairs.Two")
        run("guard alternative", guarded.replace("End => true", "End => false").replace("    }\n}\nimplement",
            "    }\n    axiom Good: Dot(Dot(End));\n}\nimplement"), [], 0, " := Good")
        run("changed guard", guarded.replace("End => true", "End => false"),
            [check], 1, "condition rejected")
        run("failed guard search", guarded.replace("End => true", "End => false"),
            [], 2, "Incomplete")
        # The first branch proves its first child, then fails a guard.
        # The next branch must start with only the original checked prefix.
        rollback = """language L { F ::= A | B | C; }
system S using L {
    axiom Start: A;
    condition reject($x:F) { eq($x,C) }
    rule Bad() { premise A; where reject(A); conclude B; }
    rule Good() { premise A; conclude B; }
}
proof Backtrack in S: B { 1. A by Start; 2. B by auto using (Bad, Good, 1); }
"""
        run("discard failed suffix", rollback, [], 0, " := Good 1")
        run("reject invalid prefix", rollback.replace("1. A by", "1. C by"), [], 1, "conclusion mismatch")
        noisy = "language L { F ::= A | B; } system S using L { axiom Start:A; " + "".join(
            f"rule Bad{i}() {{ premise A; conclude A; }} " for i in range(12)
        ) + "rule End(){premise A; premise A; conclude B;} } proof Test in S:B := auto;"
        run("prune conflicting conclusions", noisy, ["--fuel=300"], 0, " := End Start Start")
        repeated = "language L { F ::= A | B; } system S using L { axiom Start:A; condition reject($x:F){ eq($x,B) } " + "".join(
            f"rule Bad{i}($x:F) {{ where reject($x); conclude $x; }} " for i in range(12)
        ) + "} proof Test in S:A { " + "".join(
            f"{i}. A by Start; " for i in range(1,41)
        ) + "41. A by auto using (" + ", ".join(f"Bad{i}" for i in range(12)) + ", Start); }"
        run("reuse checked prefix", repeated, ["--fuel=700"], 0, " := Start")
        witness.unlink()
        tac = """language L { F ::= P | Q | Imp(F,F); }
system S using L {
    axiom A: P;
    axiom B: Imp(P,Q);
    rule MP($a:F,$b:F){premise Imp($a,$b); premise $a; conclude $b;}
}
tactic Direct in S { match Imp($a,$a) => exact B; exact A; }
tactic Solve in S { use Direct; exact MP 2 1; }
proof Test in S : Q {
    1. P by tactic Direct;
    2. Imp(P,Q) by B;
    3. Q by tactic Solve from 1,2;
}
"""
        run("tactic backtracking and inputs", tac, [save], 0, "MP 2 1")
        run("tactic replay", tac, [check], 0, "REPLAY S.Test 3 Q := MP 2 1")
        run("tactic stale exact", tac.replace("MP 2 1", "MP 1 2"), [check], 1, "mismatch")
        run("tactic input direction", tac.replace("from 1,2", "from 2,1"), [], 1, "no successful tactic")
        run("tactic missing input", tac.replace("from 1,2", "from 1"), [], 1, "missing tactic input")
        run("tactic forward input", tac.replace("from 1,2", "from 1,3"), [], 1, "earlier line")
        run("tactic repeated variable", tac+"proof Bad in S: Imp(P,Q) := tactic Direct;", [], 1, "no successful tactic")
        run("tactic no recursion", tac+"tactic Loop in S {use Loop;}", [], 1, "unknown tactic")
        run("tactic endpoint", tac+"system U using L {} proof Bad in U:P := tactic Direct;", [], 1, "wrong tactic system")
        run("tactic abort budget", tac, ["--fuel=1"], 2, "Incomplete")
        run("tactic failed search", tac+"tactic Only in S {auto using (A);} proof Bad in S:Q := tactic Only;", [], 2, "Incomplete")
        run("tactic unknown rule", tac+"tactic Fake in S { exact MadeUp; }", [], 1, "unknown rule")
        run("tactic wrong condition", guarded.split("proof Two")[0]+
            "tactic Test in Pairs {exact Accept;} proof Odd in Pairs:Dot(End) := tactic Test;",
            [], 1, "no successful tactic")
        witness.unlink()
        lib = folder / "lib.delta"
        lib.write_text("module Lib; language L { F ::= P; } system S using L { axiom A:P; } "
                       "private tactic Hidden in S {exact A;} tactic Public in S {use Hidden;}")
        client = 'import "lib.delta"; proof X in Lib.S:P := tactic Lib.Public;'
        run("public tactic", client, [], 0, "PASS Lib.S.X")
        run("private tactic", client.replace("Public","Hidden"), [], 1, "private or unimported")
        arithmetic = (root / "examples/proofs/pa-tactics.delta").read_text()
        unit = "".join((root / "theories/classical/pa" / (n+".delta")).read_text()+"\n"
                       for n in ("logic","substitution","pa")) + arithmetic[arithmetic.index("symbol x"):]
        run("PA tactic", unit, [save], 0, "PASS PA.AboveOne")
        run("PA tactic replay", unit, [check], 0, "REPLAY PA.AboveOne")
        witness.write_text(witness.read_text().replace("Arithmetic#1","Arithmetic#999",1))
        run("unknown tactic branch", unit, [check], 1, "unknown tactic witness")
        witness.unlink()
        simp = (root / "examples/proofs/pa-simp.delta").read_text()
        pa = unit[:unit.index("symbol x")] + simp[simp.index("symbol x"):]
        run("simp nested PA", pa, [save], 0, "AddZero AddSucc AddZero close Refl")
        run("simp replay", pa, [check], 0, "REPLAY PA.Product")
        witness.write_text(witness.read_text().replace("AddSucc","MulZero",1))
        run("simp stale witness", pa, [check], 1, "simp witness mismatch")
        run("simp wrong direction", pa.replace("FOL.Backward","FOL.Forward"), [], 1, "no successful tactic")
        run("simp missing lemma", pa.replace(", AddSucc",""), [], 1, "no successful tactic")
        run("simp wrong closer", pa.replace("close Refl","close AddZero"), [], 1, "no successful tactic")
        run("simp arity", pa.replace("proof FOL.Backward","Refl"), [], 1, "two premises")
        run("simp rollback", pa.replace("simp via proof FOL.Backward",
            "simp via proof FOL.Forward using (AddZero) close Refl; simp via proof FOL.Backward",1),
            [], 0, "FOUND Reduce#2")
        other = """language L { F ::= A | B | Rel(F,F); }
system S using L {
    axiom StepAB: Rel(A,B);
    axiom StepBA: Rel(B,A);
    axiom Done: B;
    rule Back() { premise Rel(A,B); premise B; conclude A; }
}
proof Test in S : A { 1. A by simp via Back using (StepAB) close Done; }
"""
        run("simp non equality", other, [], 0, "PASS S.Test")
        run("simp cycle", other.replace("(StepAB)","(StepAB,StepBA)"), [], 2, "Incomplete")
        run("simp invalid transport", other.replace("premise B","premise A"), [], 1, "simplification failed")
        schema = """language L { F ::= A | B | Rel(F,F); }
system S using L {
    axiom Collapse($x:F): Rel(Rel($x,B),B);
    axiom Done: B;
    rule Back() { premise Rel(Rel(A,B),B); premise B; conclude Rel(A,B); }
}
proof schema Step($x:F) in S : Rel(Rel($x,B),B) {
    1. Rel(Rel($x,B),B) by Collapse;
}
proof Test in S : Rel(A,B) := simp via Back using (proof S.Step) close Done;
"""
        run("simp schema", schema, [], 0, "PASS S.Test")
        witness.unlink()
        groups = (root / "examples/proofs/pa-rulesets.delta").read_text()
        grouped = pa[:pa.index("symbol x")] + groups[groups.index("symbol x"):]
        run("rulesets PA", grouped, [save], 0, "PASS PA.Combined")
        run("rulesets replay", grouped, [check], 0, "REPLAY PA.Nested")
        run("rulesets restricted replay", grouped.replace("(AddZero, MulZero)", "(MulZero)"),
            [check], 1, "disallowed witness step")
        inline = grouped.replace("using Zeros", "using (AddZero, MulZero)").replace(
            "using Arithmetic close", "using (AddZero, MulZero, AddSucc) close")
        run("rulesets inline replay", inline, [check], 0, "REPLAY PA.Combined")
        base = """language L { F ::= P | Q; }
system S using L {
    axiom First: P;
    axiom Second: P;
    axiom ruleset: P;
    rule Next() { premise P; conclude Q; }
}
ruleset Starts in S = (Second, First);
"""
        run("rulesets order", base+"proof A in S:P := auto using Starts;", [], 0, ":= Second")
        run("rulesets local", base+"""ruleset Step in S = (Next);
proof A in S:Q { 1. P by First; 2. Q by auto using (ruleset Step, 1); }""", [], 0, ":= Next 1")
        run("rulesets tactic", base+"""tactic Find in S { auto using Starts; }
proof A in S:P := tactic Find;""", [], 0, ":= Second")
        run("rulesets old name", base+"proof A in S:P := auto using (ruleset);", [], 0, ":= ruleset")
        run("rulesets no new rule", base+"proof A in S:P := Starts;", [], 1, "unknown rule")
        run("rulesets duplicate", base+"ruleset Starts in S = (First);", [], 1, "duplicate ruleset")
        run("rulesets forward", base+"ruleset R in S = (ruleset R);", [], 1, "unknown ruleset")
        run("rulesets empty", base+"ruleset Empty in S = ();", [], 1, "empty ruleset")
        run("rulesets no local", base+"ruleset R in S = (1);", [], 1, "expected earlier line")
        run("rulesets endpoint", base+"system T using L {} proof A in T:P := auto using Starts;",
            [], 1, "wrong ruleset system")
        run("rulesets simp restriction", grouped.replace("MulZero);","MulZero, proof FOL.Backward);"), [], 1, "premise-free binary")
        lib.write_text("module Lib; language L { F ::= P; } system S using L { axiom A:P; } "
                       "private proof Fact in S:P := A; private ruleset Hidden in S = (proof S.Fact); "
                       "ruleset Public in S = (ruleset Hidden);")
        client = 'import "lib.delta"; proof X in Lib.S:P := auto using Lib.Public;'
        run("rulesets public", client, [], 0, "PASS Lib.S.X")
        run("rulesets private", client.replace("Lib.Public","Lib.Hidden"), [], 1, "private or unimported")
        run("rulesets private proof", client.replace("Lib.Public","(proof Lib.S.Fact)"),
            [], 1, "private or unimported")
    return count
