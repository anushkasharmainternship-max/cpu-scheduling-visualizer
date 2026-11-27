"""Replay a recorded menu session so execution evidence is reproducible.

Usage: python scripts/replay.py sessions/01_cpu.in > output/sessions/01_cpu.txt

Feeds the answers in the .in file to main.py one line at a time and echoes
each answer after its prompt, so the output looks exactly like the terminal.
"""
import builtins
import os
import runpy
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        answers = iter([ln.rstrip("\n") for ln in f if not ln.startswith("#")])

    def scripted_input(prompt=""):
        try:
            a = next(answers)
        except StopIteration:
            raise EOFError
        print(f"{prompt}{a}")
        return a

    builtins.input = scripted_input
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    sys.argv = ["main.py"]
    try:
        runpy.run_path(os.path.join(ROOT, "main.py"), run_name="__main__")
    except SystemExit as e:
        return e.code or 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
