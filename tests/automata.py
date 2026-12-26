"""Run real imports and compare compiled languages against independent oracles."""
from itertools import product
from pathlib import Path
import re
import subprocess
import tempfile


def suite(exe, root):
    base = root / 'theories/samples/automata'
    count = 0

    def check(title, entry, marker, bad=False):
        nonlocal count
        result = subprocess.run([exe, '--brief', '--fuel=500000000', base / entry],
                                capture_output=True, text=True, timeout=240)
        if result.returncode != int(bad) or marker not in result.stdout + result.stderr:
            raise RuntimeError(title + '\n' + result.stdout + result.stderr)
        count += 1
        print('ok', title)

    check('automata three ZFC diagonals', 'diagonal.delta', 'PASS ZFC.RegexDiagonal')
    check('automata ZFC counterexample transfer', 'transfer.delta', 'PASS ZFC.Transfer')
    check('automata self-input and epsilon loops', 'examples.delta', 'PASS Execution.ForkA')
    with tempfile.TemporaryDirectory() as tmp:
        original = base
        base = Path(tmp)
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
        (base / 'words.delta').write_text('\n'.join(tests), encoding='utf8')
        check('automata 60 short words against reference languages', 'words.delta', 'PASS Execution.Sample62')

        def mutate(file, old, new):
            src = (original / file).read_text(encoding='utf8')
            assert src.count(old) == 1
            (base / file).write_text(src.replace(old, new), encoding='utf8')

        mutate('binary.delta', 'GraphCode.code($m),$f', 'Binary.code(Subset.table($m)),$f')
        check('automata cannot replace the input with target code', 'examples.delta', 'condition rejected', True)
        (base / 'binary.delta').write_bytes((original / 'binary.delta').read_bytes())
        mutate('examples.delta', 'Read(A,Read(B,Empty)),No', 'Read(A,Read(B,Empty)),Yes')
        check('automata cannot assert false acceptance', 'examples.delta', 'condition rejected', True)
    return count
