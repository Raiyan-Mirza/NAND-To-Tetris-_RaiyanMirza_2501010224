#!/usr/bin/env python3
"""A small two-pass assembler for the 16-bit Nand2Tetris Hack ISA.

This student's K is 24, so the required extension writes label and variable
addresses to symbols.txt beside the generated .hack file.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEST = {
    "": "000", "M": "001", "D": "010", "MD": "011",
    "A": "100", "AM": "101", "AD": "110", "AMD": "111",
}
JUMP = {
    "": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}
COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010",
    "D": "0001100", "A": "0110000", "M": "1110000",
    "!D": "0001101", "!A": "0110001", "!M": "1110001",
    "-D": "0001111", "-A": "0110011", "-M": "1110011",
    "D+1": "0011111", "A+1": "0110111", "M+1": "1110111",
    "D-1": "0001110", "A-1": "0110010", "M-1": "1110010",
    "D+A": "0000010", "D+M": "1000010", "D-A": "0010011",
    "D-M": "1010011", "A-D": "0000111", "M-D": "1000111",
    "D&A": "0000000", "D&M": "1000000", "D|A": "0010101",
    "D|M": "1010101",
}
PREDEFINED = {"SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4}
PREDEFINED.update({f"R{i}": i for i in range(16)})
PREDEFINED.update({"SCREEN": 16384, "KBD": 24576})
SYMBOL_RE = re.compile(r"^[A-Za-z_.$:][A-Za-z0-9_.$:]*$")


class AssemblyError(ValueError):
    pass


def clean_source(text: str) -> list[tuple[int, str]]:
    lines = []
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.split("//", 1)[0].strip()
        if line:
            lines.append((line_no, re.sub(r"\s+", "", line)))
    return lines


def assemble(text: str) -> tuple[list[str], dict[str, int]]:
    lines = clean_source(text)
    symbols = dict(PREDEFINED)
    labels: dict[str, int] = {}
    rom = 0

    for line_no, line in lines:
        if line.startswith("(") and line.endswith(")"):
            name = line[1:-1]
            if not SYMBOL_RE.fullmatch(name):
                raise AssemblyError(f"Line {line_no}: invalid label declaration")
            if name in symbols or name in labels:
                raise AssemblyError(f"Line {line_no}: duplicate or reserved label '{name}'")
            labels[name] = rom
        elif line.startswith("(") or ")" in line:
            raise AssemblyError(f"Line {line_no}: malformed label declaration")
        else:
            rom += 1
    symbols.update(labels)

    next_variable = 16
    variables: dict[str, int] = {}
    machine: list[str] = []
    for line_no, line in lines:
        if line.startswith("(") and line.endswith(")"):
            continue
        if line.startswith("@"):
            token = line[1:]
            if not token:
                raise AssemblyError(f"Line {line_no}: missing A-instruction value")
            if token.isdigit():
                value = int(token)
            elif SYMBOL_RE.fullmatch(token):
                if token not in symbols and token not in variables:
                    if next_variable > 32767:
                        raise AssemblyError(f"Line {line_no}: no variable addresses remain")
                    variables[token] = next_variable
                    next_variable += 1
                value = symbols.get(token, variables.get(token))
            else:
                raise AssemblyError(f"Line {line_no}: invalid A-instruction '{line}'")
            if not 0 <= value <= 32767:
                raise AssemblyError(f"Line {line_no}: A-instruction value must be 0..32767")
            machine.append(f"{value:016b}")
            continue

        if line.count("=") > 1 or line.count(";") > 1:
            raise AssemblyError(f"Line {line_no}: invalid C-instruction '{line}'")
        before_jump, sep, jump = line.partition(";")
        if sep and jump not in JUMP:
            raise AssemblyError(f"Line {line_no}: invalid jump mnemonic '{jump}'")
        if "=" in before_jump:
            dest, _, comp = before_jump.partition("=")
        else:
            dest, comp = "", before_jump
        if "=" in before_jump and dest not in DEST:
            raise AssemblyError(f"Line {line_no}: invalid destination '{dest}'")
        if comp not in COMP:
            raise AssemblyError(f"Line {line_no}: invalid computation '{comp}'")
        machine.append("111" + COMP[comp] + DEST[dest] + JUMP[jump])
    symbols.update(variables)
    return machine, {**labels, **variables}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Input .asm file")
    parser.add_argument("-o", "--output", type=Path, help="Output .hack path")
    args = parser.parse_args()
    output = args.output or args.source.with_suffix(".hack")
    try:
        machine, user_symbols = assemble(args.source.read_text(encoding="utf-8"))
        output.write_text("\n".join(machine) + "\n", encoding="ascii")
        symbols_file = output.with_name("symbols.txt")
        rows = [f"{name} {address}" for name, address in sorted(user_symbols.items(),
                key=lambda item: (item[1], item[0]))]
        symbols_file.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
    except (OSError, AssemblyError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Assembled {args.source} -> {output} ({len(machine)} instructions)")
    print(f"Wrote {len(user_symbols)} labels/variables -> {symbols_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
