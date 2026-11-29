"""Focused regression checks for assembler encoding and K=24 symbols output."""

import tempfile
import unittest
from pathlib import Path

from assembler import assemble


class AssemblerTests(unittest.TestCase):
    def test_a_and_c_instruction_encoding(self):
        machine, symbols = assemble("@21\nD=A\nM=D+1;JGT\n")
        self.assertEqual(machine, [
            "0000000000010101",
            "1110110000010000",
            "1110011111001001",
        ])
        self.assertEqual(symbols, {})

    def test_labels_and_variable_addresses(self):
        source = "// comment\n(START)\n@item\nM=1\n@START\n0;JMP\n"
        machine, symbols = assemble(source)
        self.assertEqual(machine[0], "0000000000010000")
        self.assertEqual(machine[2], "0000000000000000")
        self.assertEqual(symbols, {"START": 0, "item": 16})

    def test_invalid_instruction_has_source_line(self):
        with self.assertRaisesRegex(ValueError, "Line 2"):
            assemble("// first\nD=NOPE\n")


if __name__ == "__main__":
    unittest.main()
