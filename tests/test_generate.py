import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

from build_logic.generator import EXAMPLE, catalog, generate, occupied
from build_logic.optimizer import library, parse

root = Path(__file__).resolve().parents[1]


class Generation(TestCase):
    def test_xor(self):
        result = generate(table="0110")
        raw = result["legacy_save"]
        self.assertEqual(raw, (root / "examples/xor.legacy.txt").read_text())
        self.assertEqual(result["sha256"], hashlib.sha256(raw.encode()).hexdigest())
        self.assertEqual(parse(raw)[0][3], ("2", [("1", 1, "1"), ("2", 2, "1")]))
        self.assertEqual((result["pecas"], result["fios"]), (4, 3))

    def test_all_synthesized_circuits(self):
        for n in range(1, 5):
            for vector, (cost, _, _, expr) in library(n).items():
                table = format(vector, "0" + str(2**n) + "b")[::-1]
                result = generate(table=table)
                pieces, _ = parse(result["legacy_save"])
                self.assertEqual(len(pieces), cost + n + 1)
                for row in range(2**n):
                    bits = {}
                    for i, (code, pins) in pieces.items():
                        if code == "u":
                            bits[i] = row >> (i - 1) & 1
                            continue
                        sources = [bits[src] for _, src, _ in pins]
                        a, b = sources[0], sources[-1]
                        if code == "0":
                            self.assertEqual(a, int(table[row]), expr)
                        else:
                            bits[i] = {
                                "1": a & b,
                                "e": a | b,
                                "2": a ^ b,
                                "d": 1 - a,
                                "g": 1 ^ (a ^ b),
                                "b": 1 - (a & b),
                                "c": 1 - (a | b),
                            }[code]

    def test_model(self):
        self.assertEqual(
            generate(EXAMPLE),
            generate(json.loads((root / "examples/porta-and.json").read_text())),
        )
        result = generate(
            {
                "pecas": [
                    {"tipo": "G", "pos": [0, 0, 0], "cor": [255, 255, 255]},
                    {"tipo": "t", "valor": "OK"},
                ]
            }
        )
        self.assertEqual(result["legacy_save"].split(";")[0], "GAAAAA$$$$")
        for i in range(4):
            cells = list(occupied("#b", [8, 8, 8], [0, i, 0]))
            self.assertEqual(len(set(cells)), 4)
        self.assertGreaterEqual(len(catalog()["pecas"]), 50)
        self.assertIn("#8", generate({"pecas": [{"tipo": "#8"}]})["bancada"])


    def test_sign_orientation(self):
        for face, rot in [("+Z", "B"), ("-Z", "J"), ("+X", "F"), ("-X", "N")]:
            for kind in ("C", "("):
                sign = {"tipo": kind, "valor": "CASA MODELO", "frente": face}
                data = generate({"pecas": [sign]})["legacy_save"]
                self.assertTrue(data.startswith(kind + data[1:5] + rot + "/CASA MODELO"))
                with self.assertRaises(ValueError):
                    generate({"pecas": [dict(sign, rot=[0, 0, 0])]})
        for code in ("C", "(", "#b"):
            raw = generate({"pecas": [{"tipo": code, "rot": [3, 0, 0]}]})
            self.assertEqual(raw["legacy_save"][len(code) + 4], "D" if code == "#b" else "J")
        with self.assertRaises(ValueError):
            generate({"pecas": [{"tipo": "u", "frente": "+X"}]})

    def test_invalid(self):
        for model in [
            {"pecas": [{"tipo": "u", "id": "a"}, {"tipo": "0", "id": "a"}]},
            {"pecas": [{"tipo": "u", "pos": [True, 1, 2]}]},
            {"pecas": [{"tipo": "u", "rot": [0, 4, 2]}]},
            {"pecas": [{"tipo": "t", "valor": "ok;uAAAAA=1"}]},
            {"pecas": [{"tipo": "#c", "pos": [0, 0, 254]}]},
            {
                "pecas": [
                    {"tipo": "#b", "pos": [0, 0, 1]},
                    {"tipo": "G", "pos": [0, 0, 3]},
                ]
            },
            {"pecas": [{"tipo": "#8", "pos": [0, 0, 128]}]},
            {"pecas": [{"tipo": "AND"}]},
            {"pecas": [{"tipo": "xUNKNOWN"}]},
            {"pecas": [{"tipo": "u"}, {"tipo": "0"}], "fios": [["1", "2", "2", "1"]]},
            {
                "pecas": [{"tipo": "u"}, {"tipo": "0"}],
                "fios": [["1", "1", "2", "1"]] * 2,
            },
            {"pecas": [{"tipo": "u"}, {"tipo": "0"}], "fios": [["9", "1", "2", "1"]]},
            {
                "pecas": [{"tipo": "s"}] + [{"tipo": "0"}] * 65,
                "fios": [["1", "1", str(i), "1"] for i in range(2, 67)],
            },
        ]:
            with self.subTest(model=str(model)[:50]), self.assertRaises(ValueError):
                generate(model)
        with self.assertRaises(ValueError):
            generate()
        with self.assertRaises(ValueError):
            generate(EXAMPLE, table="0110")

    def test_cli_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "exemplo.legacy.txt"
            cmd = [
                sys.executable,
                "-B",
                "-m",
                "build_logic",
                "--generate",
                "examples/porta-and.json",
                "--output",
                str(target),
            ]
            subprocess.run(cmd, cwd=root, check=True, capture_output=True)
            self.assertEqual(
                target.read_bytes(), generate(EXAMPLE)["legacy_save"].encode()
            )
            target.write_text("preservado")
            self.assertNotEqual(
                subprocess.run(cmd, cwd=root, capture_output=True).returncode, 0
            )
            self.assertEqual(target.read_text(), "preservado")
