"""Proof automation regressions through the public Delta CLI."""
from pathlib import Path
import subprocess
import tempfile


def suite(exe, root):
    count = 0
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        script = folder / "test.delta"
        witness = folder / "result.prf"

        def run(title, code, status, expected, *options):
            nonlocal count
            script.write_text(code, encoding="utf-8")
            result = subprocess.run([exe, *options, script], capture_output=True,
                                    encoding="utf-8", timeout=12)
            output = result.stdout + result.stderr
            if result.returncode != status or expected not in output:
                raise RuntimeError(title + "\n" + output)
            count += 1
            print("ok", title)

        def replay(title, code, expected):
            witness.unlink(missing_ok=True)
            run(title, code, 0, expected, "--save-prf="+str(witness))
            run(title+" replay", code, 0, expected, "--check-prf="+str(witness))
            witness.write_text(witness.read_text(encoding="utf-8").rstrip()+"!\n", encoding="utf-8")
            run(title+" tampered", code, 1, "mismatch", "--check-prf="+str(witness))

        def example(name):
            path = root / "examples/proofs" / (name+".delta")
            return "".join((path.parent / line.split('"')[1]).read_text(encoding="utf-8")+"\n"
                           if line.startswith("import ") else line
                           for line in path.read_text(encoding="utf-8").splitlines(True))

        conditional = example("pa-conditional")
        replay("conditional schema", conditional, "PASS PA.Use")
        run("missing discharge", conditional.replace("discharge ZeroTest",""), 1, "premise-free")
        run("wrong discharge", conditional.replace("exact MulZero","exact AddZero"), 1, "no successful")
        run("unconditional schema", conditional.split("proof schema ZeroFactor")[0]+"""
proof schema Plus($a:Term) in PA : ($a + Zero) + Zero = $a :=
    simp via proof FOL.Backward using (AddZero) close Refl;
proof Closed in PA : (x + Zero) + Zero = x := proof PA.Plus;
""", 0, "PASS PA.Closed")
        graphs = example("pa-graphs")
        replay("PA term graphs", graphs, "PASS PA.ArrowFunctional")
        run("graph capture rejected", graphs.replace("Polynomial(x,y)", "S(out)"),
            1, "no successful tactic")
        rep = example("representation")
        replay("representability", rep, "PASS Coding.Represented")
        run("missing base graph", rep.replace("(Id, Substitution, Negation)", "(Id, Substitution)"),
            2, "Incomplete")
        run("wrong translated graph", rep.replace("Negate => NegGraph","Negate => SubGraph"),
            2, "Incomplete")
        run("swapped composition", rep.replace("Via($f,$g)", "Via($g,$f)"), 2, "Incomplete")
        calls = example("termination")
        replay("relative termination", calls, "PASS S.Result")
        run("missing certificate", calls.replace("verify tactic Solve by proof Phase.PhaseDrop;", ""),
            1, "unverified tactic termination")
        run("wrong certificate", calls.replace(": $termination",": WF(One(Edge(Before(After(After(V))),After(After(V)))))"),
            1, "wrong termination certificate")
        run("recursive fallback included", calls.replace("exact Done;", "exact Done; apply Heat { Solve; }"),
            1, "missing structural case")
        run("modified recursive edge", calls.replace("premise Hot($x)", "premise Cold(Hot($x))"),
            1, "non-structural recursion")
        run("no structural decrease", calls.replace(" requires $termination via Calls","").replace("conclude Cold(Hot($x))","conclude Cold($x)"),
            1, "non-structural recursion")
        run("cyclic certification", calls.replace("proof PhaseDrop", "proof Attack in S: Cold(A) := tactic Solve; proof PhaseDrop"),
            1, "unverified tactic termination")

        base = """language L { F ::= A | B | C | And(F,F) | Imp(F,F); }
system S using L {
    axiom One:A;
    axiom Two:B;
    axiom Link:Imp(A,C);
    rule Join($a:F,$b:F){ premise $a; premise $b; conclude And($a,$b); }
    rule MP($a:F,$b:F){ premise Imp($a,$b); premise $a; conclude $b; }
    rule Loop($a:F){ premise $a; conclude $a; }
}
tactic Solve in S {
    apply Join { Solve; Solve; }
    exact One;
    exact Two;
}
"""
        tree = "proof Test in S : And(And(A,B),And(B,A)) := tactic Solve;"
        replay("structural subgoals", base+tree, "PASS S.Test")
        nested = base.replace("axiom One:A;", "axiom Other:A; axiom One:A;").replace(
            "exact One;", "auto using (One, Other);") + tree
        witness.unlink()
        run("save nested search", nested, 0, "PASS S.Test", "--save-prf="+str(witness))
        run("reuse inner choices after reorder", nested.replace("(One, Other)", "(Other, One)"),
            0, "PASS S.Test", "--check-prf="+str(witness))
        run("removed inner candidate", nested.replace("(One, Other)", "(Other)"),
            1, "disallowed witness step", "--check-prf="+str(witness))
        run("missing right subtree", base+tree.replace("B,A","B,C"), 1, "no successful")
        run("wrong child count", base.replace("Solve; Solve;","Solve;"), 1, "expected identifier")
        run("self loop", base+"tactic Bad in S { apply Loop { Bad; } }", 1, "non-structural recursion")
        run("unknown intermediate", base+"tactic Bad in S { apply MP { Solve; Solve; } }",
            1, "goal-determined premise")
        steps = """tactic Chain in S { apply MP { 1; Solve; } }
proof Test in S : C { 1. Imp(A,C) by Link; 2. C by tactic Chain from 1; }
"""
        replay("propagate rule parameter", base+steps, "PASS S.Test")
        run("wrong shared parameter", base.replace("Link:Imp(A,C)", "Link:Imp(B,C)")+
            steps.replace("Imp(A,C)","Imp(B,C)").replace("Solve;", "OnlyA;").replace(
            "tactic Chain","tactic OnlyA in S {exact One;} tactic Chain"), 1, "no successful")
        run("recursive rollback",base+"""
tactic Bad in S {exact Link;}
tactic Retry in S {apply Join { Solve; Bad; } use Solve;}
proof Result in S : And(A,B) := tactic Retry;
""", 0, "PASS S.Result")
        replay("schema premise reuse",base+"""
proof schema Copy($x:F) in S:$x {1. premise $x; 2. $x by auto using (1);}
proof Test in S:A := proof S.Copy One;
""", "PASS S.Test")
        conditional_guard = (root / "textbook/lessons/04.delta").read_text().split("proof Two")[0]+"""
tactic Check in Pairs {exact Accept;}
proof schema Maybe($w:Word) in Pairs:$w := tactic Check;
proof Test in Pairs:Dot(Dot(End)) := proof Pairs.Maybe;
"""
        replay("conditional template",conditional_guard,"PASS Pairs.Test")
        run("guard rechecked at instance",conditional_guard.replace(":Dot(Dot(End))",":Dot(End)"),
            1,"condition rejected")
        run("recursive budget",base+tree,2,"Incomplete","--fuel=12")
        circular = calls.replace("premise Hot($x)", "premise Cold(Hot($x))").replace(
            "Edge(Before(After($x)),After($x))", "Edge(Before(After($x)),Before(After($x)))")
        run("certificate cannot bypass structural descent", circular, 1, "non-structural recursion")
        run("pending tactic unavailable through use", calls.replace("proof PhaseDrop",
            "tactic Other in S {use Solve;} proof PhaseDrop"), 1, "unverified tactic termination")
        run("wrap required", calls.replace("wrap($edges) = WF($edges);",""),
            1, "termination representation needs wrap")
        run("template rejects false closer",conditional.replace("close Refl","close MulZero"),
            1,"no successful tactic")
        local = conditional.split("tactic ZeroTest")[0]+"""
tactic Known in PA {exact 1;}
tactic Reduce in PA {
    simp via proof FOL.Backward using (proof PA.ZeroFactor) discharge Known close Refl;
}
proof Test in PA : x × (x × Zero) = Zero {
    1. x × Zero = Zero by MulZero;
    2. x × (x × Zero) = Zero by tactic Reduce from 1;
}
"""
        replay("local condition",local,"PASS PA.Test")
        run("wrong local condition",local.replace("1. x × Zero = Zero by MulZero","1. x = x by Refl"),
            1, "no successful tactic")
        alternatives = conditional.split("tactic ZeroTest")[0]+"""
tactic Reject in PA {exact Nonzero;}
proof Test in PA : x × Zero = Zero :=
    simp via proof FOL.Backward using (proof PA.ZeroFactor, MulZero) discharge Reject close Refl;
"""
        run("rejected condition tries next rule",alternatives,0,"PASS PA.Test")
        replay("conditional auto fallback", alternatives.replace("exact Nonzero", "auto using (Nonzero)"),
               "PASS PA.Test")
        run("condition without fallback",alternatives.replace(", MulZero)",")"),1,"simplification failed")
        run("ill formed conditional",base+"""
proof Test in S: B := simp via MP using (MP) discharge Solve close One;
""",1,"binary conclusion")
        run("premise copy is rigid",base+"""
proof schema Bad($x:F,$y:F) in S:$y {1. premise $x; 2. $y by auto using (1);}
""",2,"Incomplete")
        run("schema shadow names",base+"""
proof schema Twice($a:F) in S : And($a,$a) {
    1. premise $a;
    2. And($a,$a) by auto using (Join,1);
}
proof Test in S : And(B,B) := proof S.Twice Two;
""",0,"PASS S.Test")

    return count
