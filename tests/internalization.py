"""Read the PA value independently of the kernel's syntactic round trip."""
import re
import subprocess
import tempfile
from pathlib import Path


def decode_pa(term):
    # Evaluate the actual closed term in standard arithmetic. In particular this
    # checks the direction of multiplication, the shift widths and leading bit.
    tokens = re.finditer(r"Zero|S\(|Add\(|Mul\(", term)
    tags = [m.group() for m in tokens]
    stack = []
    for tag in reversed(tags):
        if tag == "Zero":
            stack.append(0)
        elif tag == "S(":
            stack[-1] += 1
        else:
            a, b = stack.pop(), stack.pop()
            stack.append(a + b if tag == "Add(" else a * b)
    assert len(stack) == 1
    return decode_word(bin(stack[0] - 1)[2:])


def decode_word(word):
    assert word.startswith("1") and len(word) % 8 == 1
    data = iter(bytes(int(word[i:i+8], 2) for i in range(1, len(word), 8)))
    dictionary = []

    def number():
        result = shift = 0
        for byte in data:
            result += (byte & 127) << shift
            if byte < 128:
                return result
            shift += 7
        raise ValueError("truncated number")

    def node():
        index = number()
        if index:
            name = dictionary[index-1]
        else:
            name = bytes(next(data) for _ in range(number())).decode()
            assert name not in dictionary
            dictionary.append(name)
        children = [node() for _ in range(number())]
        return name + ("(" + ", ".join(children) + ")" if children else "")

    root = node()
    assert next(data, None) is None
    return root


def output(exe, script, fuel=100000):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "program.delta"
        path.write_text(script, encoding="utf-8")
        return subprocess.check_output(
            [exe, "--brief", f"--fuel={fuel}", path], text=True, encoding="utf-8", timeout=30
        ).splitlines()


def check_pa(exe, script):
    lines = output(exe, script + """
print program(Code.formula);
print reify(Code.formula);
print system_code(CPL);
print system_code(PA);
print $program;
""", 20000000)
    assert "PASS PA.ProgramNotZero" in lines
    expected, old, source, target, term = lines[-5:]
    assert decode_pa(term) == expected
    assert expected.startswith("Code(ProgramV1(Code.formula, Translation(Code, Endpoints(CPL, PA)))")
    # Both earlier quotation formats must be recoverable without retranscribing
    # the fold or the axioms. Dependencies are sorted once in the new format.
    for quote in [old, source, target]:
        main, deps = quote[5:-1].rsplit(", Dependencies", 1)
        assert main in expected
        if deps:
            assert deps[1:-1] in expected

def check_flip(exe, script):
    # Fixed V1 fixture, independent of the current program() printer.
    term = output(exe, script + "print $saved;")[-1]
    bits = "".join(re.findall("[OI]", term)).replace("O", "0").replace("I", "1")
    assert len(bits) == 1969
    assert decode_word(bits) == (
        "Code(ProgramV1(Flip.twice, Translation(Flip, Endpoints(S, S))), "
        "Dependencies(System(S, Language(Switch, Sort(State), Ctor(On, State), Ctor(Off, State))), "
        "Function(Flip.once, Params($value(State)), State, $value, Case(On, Off), Case(Off, On)), "
        "Function(Flip.twice, Params($value(State)), State, $value, Case(_, Flip.once(Flip.once($value))))))"
    )
