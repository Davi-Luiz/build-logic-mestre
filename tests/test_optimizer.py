from pathlib import Path
from unittest import TestCase

from build_logic.optimizer import analyze, library, number, synthesize

root = Path(__file__).resolve().parents[1]
example = (root / "examples/fatorar.legacy.txt").read_text().strip()


def evaluate(expr, bits):
    if expr in "ABCD" and len(expr) == 1:
        return bits[ord(expr) - 65]
    name, args = expr[:-1].split("(", 1)
    depth = 0
    if name == "NOT":
        return not evaluate(args, bits)
    for i, ch in enumerate(args):
        if ch == "," and depth == 0:
            a = evaluate(args[:i], bits)
            b = evaluate(args[i + 2 :], bits)
            return {
                "AND": a and b,
                "OR": a or b,
                "XOR": a != b,
                "NAND": not (a and b),
                "NOR": not (a or b),
                "XNOR": a == b,
            }[name]
        depth += (ch == "(") - (ch == ")")
    raise AssertionError(expr)


class Tests(TestCase):
    def test_tables(self):
        for n in range(1, 5):
            for value, (cost, _, _, expr) in library(n).items():
                self.assertEqual(expr.count("("), cost)
                for row in range(2**n):
                    inputs = [bool(row >> bit & 1) for bit in range(n)]
                    self.assertEqual(bool(value >> row & 1), evaluate(expr, inputs))
        self.assertEqual(synthesize("0110")["expressao"], "XOR(A, B)")
        self.assertEqual(synthesize("1000")["expressao"], "NOR(A, B)")
        self.assertIsNone(synthesize("1001011001101000")["expressao"])

    def test_factor(self):
        p = analyze(example)["propostas"][0]
        self.assertEqual((p["economia"], p["fios_a_menos"], p["casos"]), (1, 2, 8))
        self.assertEqual(p["expressao"], "AND(A, OR(B, C))")
        self.assertEqual(p["remover"], [4, 5, 6])
        self.assertEqual(number("10"), 71)

    def test_shared(self):
        data = analyze((root / "examples/compartilhar.legacy.txt").read_text())
        self.assertEqual(data["propostas"][0]["usar"], 3)
        self.assertFalse(
            any(
                4 in v["remover"]
                for v in analyze(example + ";0HAAAA^18_34")["propostas"]
            )
        )

    def test_protection(self):
        for bad in [
            example.replace("0G", "SG"),
            example.replace("_34", "_24"),
            example.replace("1DAAAA^14_11", "1DAAAA^14_36"),
        ]:
            self.assertEqual(analyze(bad)["total"], 0)
        for bad in [
            example + ";sAAAAA=1",
            example.replace("_34", "_3Z"),
            example.replace(".221", ".121"),
            "",
            "bad",
        ]:
            with self.assertRaises(ValueError):
                analyze(bad)

    def test_mixed_save(self):
        mixed = example.replace("=1", ">1") + (
            ";C4FgjN/× ÷ → /=20;\x03AAAAA;+8BweA>;1IBAlA^120-3*23"
            ";eMBAlA^12t_22Z*23;dAAAAA=2Z;#*xBweI^5P_8Q;#PAAAAA=Q"
        )
        result = analyze(mixed)
        self.assertEqual(result["pecas"], 15)
        self.assertEqual(result["fios"], 12)
        self.assertEqual(result["portas_protegidas"], 3)
        self.assertEqual(result["propostas"][0]["economia"], 1)
        for suffix in ["^120-3*", "^120-3*234", "^120_11.2", "^120-31"]:
            with self.assertRaises(ValueError):
                analyze(example + ";1IBAlA" + suffix)

    def test_limit(self):
        base = "uAAAAA=1;dBAAAA^12_11;dCAAAA^13_22;0DAAAA^14_23;0EAAAA^15_23"
        sinks = ["0FAAAA^1" + str(i) + "_11" for i in range(10, 74)]
        self.assertEqual(analyze(";".join([base] + sinks[:-1]))["total"], 0)
        self.assertEqual(analyze(";".join([base] + sinks[:-2]))["total"], 1)
        with self.assertRaises(ValueError):
            analyze(base, True)
        with self.assertRaises(ValueError):
            synthesize("101")
