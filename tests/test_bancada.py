import unittest
from build_logic.generator import generate
from build_logic.bancada import ler, RGB2
from build_logic.eeprom import BL71

def enc(v):
    k = int(f"{v:08b}"[::-1], 2)
    return BL71[k//71] + BL71[k%71]

class TestBancadas(unittest.TestCase):
    def test_arquivos(self):
        for n in ["ab","v2","v3"]:
            data=generate({"bancada":n})
            self.assertFalse(ler(data["legacy_save"])["completa"])
            self.assertEqual(ler(data["legacy_save"])["bancada"], n)
        self.assertIsNone(ler("XAAAAA/3D2n"))
        with self.assertRaises(ValueError):
            generate({"bancada":"../ab"})

    def test_leitura(self):
        raw=generate({"bancada":"v3"})["legacy_save"].split(";")
        idx=next(i for i,r in enumerate(raw) if r.startswith("X"))
        main,rest=raw[idx].split("^")
        def sim(mem):
            raw[idx]=main+"/"+''.join(enc(a)+enc(b) for a,b in mem.items())+"^"+rest
            return ler(";".join(raw))
        mem={8*i+j:0 for i in range(8) for j in range(7)}
        for i in range(8):
            mem[8*i+6]=138 if i in (1,2,4,7) else 130
        mem.update({0:1,1:2,2:3,63:165})
        self.assertEqual(sim(mem)["resultados"][0]["A"],197121)
        mem[6]=0
        self.assertNotIn("medias",sim(mem))
        del mem[0]
        self.assertFalse(sim(mem)["completa"])

    def test_azul(self):
        self.assertEqual("".join(RGB2[c] for c in ("G2","B1","B2")),"fjg")
        self.assertEqual(generate({"bancada":"rgb2"})["pecas"],9)
        m={"pecas":[{"id":"u","tipo":"u","pos":[10,0,1]},
                     {"id":"t","tipo":"#8","pos":[10,0,2]}],
           "fios":[["u","1","t",p] for p in ("G2","B1","B2")]}
        self.assertIn("^f2_11.g11.j11",generate(m)["legacy_save"])

    def test_rgb2_channels(self):
        self.assertEqual(RGB2,dict(zip("R2 G2 B2 R1 G1 B1".split(),"efghij")))
        self.assertEqual(generate({"bancada":"rgb2_faixas"})["pecas"],10)
