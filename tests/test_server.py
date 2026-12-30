import importlib.util
import json
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Instale a opção mcp")
class ServerTest(unittest.TestCase):
    def test_tools(self):
        from build_logic.server import bl_eficiencia, bl_sintetizar

        save = Path(__file__).resolve().parents[1] / "examples/fatorar.legacy.txt"
        self.assertEqual(json.loads(bl_sintetizar("0110"))["portas"], 1)
        self.assertIn("erro", json.loads(bl_sintetizar("x")))
        self.assertIn("erro", json.loads(bl_eficiencia("")))
        self.assertEqual(
            json.loads(bl_eficiencia(save.read_text()))["propostas"][0]["economia"], 1
        )

    def test_new_save(self):
        from build_logic.server import bl_catalogo_gerador, bl_gerar_save

        self.assertEqual(json.loads(bl_gerar_save(tabela="0110"))["fios"], 3)
        self.assertIn("erro", json.loads(bl_gerar_save(modelo={"pecas": []})))
        model = json.loads(bl_catalogo_gerador())["exemplo"]
        self.assertEqual(json.loads(bl_gerar_save(modelo=model))["pecas"], 4)
