"""Run real imports and compare compiled languages against independent oracles."""
from itertools import product
from pathlib import Path
import re
import subprocess
import tempfile


def suite(exe, root):
    base = root / 'theories/samples/automata'
    count = 0

    def check(title, entry, marker, bad=False, fuel=3000000000):
        nonlocal count
        result = subprocess.run([exe, '--brief', f'--fuel={fuel}', base / entry],
                                capture_output=True, text=True, timeout=600)
        if result.returncode != int(bad) or marker not in result.stdout + result.stderr:
            raise RuntimeError(title + '\n' + result.stdout + result.stderr)
        count += 1
        print('ok', title)

    check('automata direct and parametric ZFC diagonals', 'diagonal.delta', 'PASS ZFC.CompiledDiagonal')
    check('ZFC instantiates the two real compiler graphs', 'instances.delta',
          'PASS ZFC.FromNFA\nPASS ZFC.FromRegex', fuel=20000000000)
    check('automata ZFC counterexample transfer', 'transfer.delta', 'PASS ZFC.Transfer')
    check('automata self-input and epsilon loops', 'examples.delta', 'PASS Execution.ForkA')
    check('ZFC finite words and concrete machine runs', 'main.delta', 'PASS ZFC.Automata')
    check('ZFC unique epsilon-closed transitions', 'frontier.delta', 'PASS ZFC.StepUnique')
    check('ZFC local simulation implies output agreement', 'simulation.delta', 'PASS ZFC.Simulation')
    check('graph checks, decoding and translation to ZFC', 'catalogue.delta', 'PASS ZFC.Catalogue')
    check('ZFC inverse decoding implies injectivity', 'inverse.delta', 'PASS ZFC.Injective')
    check('ZFC choice, concatenation and star congruence', 'kleene.delta', 'PASS ZFC.CatPreserved')
    with tempfile.TemporaryDirectory() as tmp:
        original = base
        base = Path(tmp) / 'samples' / 'automata'
        base.mkdir(parents=True)
        for rel in ['godel/logic.delta', 'sets-logic.delta', 'sets.delta', 'fol.delta', 'checks/sets-conditions.delta', 'zf.delta']:
            target = Path(tmp) / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((root / 'theories' / rel).read_bytes())
        for f in original.glob('*.delta'):
            (base / f.name).write_bytes(f.read_bytes())

        tests = ['import "examples.delta";']
        tests.extend(['expr $none : Rx = Void;', 'expr $noD : Table = translate Compile.table($none);'])
        for machine, pattern in [('dfa', '[AB]*A'), ('forkD', 'A+B'), ('loopD', ''), ('noD', '(?!)')]:
            for length in range(4):
                for letters in product('AB', repeat=length):
                    word = 'Empty'
                    for bit in reversed(letters):
                        word = f'Read({bit},{word})'
                    flag = 'Yes' if re.fullmatch(pattern, ''.join(letters)) else 'No'
                    tests.append(f'proof Sample{len(tests)} in Execution : Reads(${machine},{word},{flag}) := Run;')
        (base / 'short.delta').write_text('\n'.join(tests), encoding='utf8')
        check('automata 60 short words against reference languages', 'short.delta', 'PASS Execution.Sample62')

        def mutate(file, old, new):
            src = (original / file).read_text(encoding='utf8')
            assert src.count(old) == 1
            (base / file).write_text(src.replace(old, new), encoding='utf8')

        def reject(title, body, diagnostic='condition rejected'):
            (base / 'invalid.delta').write_text('import "checks.delta";\n' + body, encoding='utf8')
            check(title, 'invalid.delta', diagnostic, True)

        reject('audit rejects a missing sink row', """
            expr $bad : Table = Det(Cons(Q,Nil),Row(Cons(Q,Nil),No,Nil,Nil,Done));
            proof Bad in Audit : Frame(Nondet(Q,Nil,End),$bad) := CheckTable;""")
        reject('audit rejects duplicate keys', """
            expr $s : States = Cons(Q,Nil);
            expr $bad : Table = Det($s,Row($s,Yes,$s,$s,Row($s,Yes,$s,$s,Done)));
            proof Bad in Audit : Frame(Nondet(Q,$s,Arc(Q,On(A),Q,Arc(Q,On(B),Q,End))),$bad) := CheckTable;""")
        reject('audit rejects a wrong final bit on a reachable row', """
            expr $s : States = Cons(Q,Nil);
            expr $t : States = Cons(Next(Q),Nil);
            expr $bad : Table = Det($s,Row($s,No,Nil,$t,Row($t,No,$t,$t,Row(Nil,No,Nil,Nil,Done))));
            proof Bad in Audit : Frame($n,$bad) := CheckTable;""")
        reject('audit rejects a hidden extra Thompson edge', """
            expr $bad : Graph = Nondet(Entry(Root),Cons(Out(Root),Nil),
                Arc(Entry(Root),On(A),Out(Root),Arc(Entry(Root),Skip,Out(Root),End)));
            proof Bad in Audit : Wiring(Lit(A),$bad) := CheckEdges;""")
        reject('decoder rejects trailing symbols', """
            expr $trailing : Word = Read(B,Read(B,Read(A,Read(A,Read(A,Read(A,Empty))))));
            expr $invalid : Description = translate Decode.read($trailing);""", "no match")
        reject('decoder cannot change source kind', """
            proof Bad in Codes : Restores(Pattern($endsA),$nd) := Exact;""", "mismatch")

        mutate('graphs.delta', 'GraphCode.code($g)', 'Binary.code(Subset.table($g))')
        check('NFA binding rejects a compiled input word', 'graphs.delta', 'mismatch', True)
        mutate('graphs.delta', 'Image.output(Compile.table($e))', 'Image.output(Compile.table(Void))')
        check('regex binding rejects a different program output', 'graphs.delta', 'mismatch', True)
        mutate('binary.delta', 'GraphCode.code($m),$f', 'Binary.code(Subset.table($m)),$f')
        check('automata cannot replace the input with target code', 'examples.delta', 'condition rejected', True)
        (base / 'binary.delta').write_bytes((original / 'binary.delta').read_bytes())
        mutate('examples.delta', 'Read(A,Read(B,Empty)),No', 'Read(A,Read(B,Empty)),Yes')
        check('automata cannot assert false acceptance', 'examples.delta', 'condition rejected', True)
    return count
