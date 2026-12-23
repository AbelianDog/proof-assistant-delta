"""Replay chapter 6 from the repository root and compare output excerpts."""
import json
from pathlib import Path
import subprocess
import sys


def main():
    executable = Path(sys.argv[1]).resolve()
    source = Path(__file__).with_name("06.typ").read_text(encoding="utf-8")
    labs = source.split('#topic("6.')[1:]
    if len(labs) != 27:
        raise ValueError("Expected 27 labs")
    for number, lab in enumerate(labs, 1):
        command, excerpt = [
            json.JSONDecoder().raw_decode(line[len("#code("):])[0]
            for line in lab.splitlines() if line.startswith("#code(")
        ]
        name, *args = command.replace("\\\n", " ").split()
        if name != "./delta":
            raise ValueError(command)
        run = subprocess.run(
            [executable, *args], capture_output=True, encoding="utf-8", check=True
        )
        last = run.stdout.strip().splitlines()[-1].strip()
        if excerpt.endswith("…"):
            last = last[:len(excerpt) - 1] + "…"
        if last != excerpt:
            raise ValueError(f"Lab {number}: {last!r} != {excerpt!r}")
    print(f"{len(labs)} labs passed")


if __name__ == "__main__":
    main()
