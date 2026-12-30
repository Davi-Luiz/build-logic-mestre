"""Geração determinística de Legacy Saves, sem escrita em disco pelo MCP."""

import ast
import hashlib
import re
from collections import Counter, defaultdict

from .optimizer import DIGITS, OPS, synthesize
from .parts import PARTS
from . import bancada

ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789#$"

NAMES = {k: v[0] for k, v in PARTS.items()}
NAMES.update({**OPS, "G": "Block", "#b": "Beam 1x4", "#c": "Beam 1x7", "t": "Sign"})
# SignWATT and Text Button have their printed face on local +Y.
# Keep local -Z up on a wall. D faces -Z but inverts the lettering.
TEXT_FACES = {"+Z": "B", "-Z": "J", "+X": "F", "-X": "N"}
NAMES["C"] = "SignWATT"
PINS = {k: (v[1], v[2]) for k, v in PARTS.items()}
MAX_RECORDS = 4096
MAX_BYTES = 60000
EXAMPLE = {
    "pecas": [
        {"id": "a", "tipo": "u"},
        {"id": "b", "tipo": "u"},
        {"id": "porta", "tipo": "AND"},
        {"id": "luz", "tipo": "0"},
    ],
    "fios": [
        ["a", "1", "porta", "1"],
        ["b", "1", "porta", "2"],
        ["porta", "3", "luz", "1"],
    ],
}


def catalog():
    entries = []
    for code, name in NAMES.items():
        ins, outs = PINS.get(code, ("", ""))
        entries.append(
            {
                "tipo": code,
                "nome": name,
                "entradas": ins,
                "saidas": outs,
                "bancada": PARTS[code][4] if code in PARTS else False,
                "extensao": extent(code),
            }
        )
    return {
        "pecas": entries,
        "bancadas": [*bancada.MODELOS, "rgb2", "rgb2_faixas"],
        "rgb2_16x16": {"pinos": bancada.RGB2, "azul": ["G2","B1","B2"],
                        "exemplo": ["fonte", "1", "tela", "G2"]},
        "exemplo": EXAMPLE,
        "frente_texto": {"tipos": ["C", "("], "rotacoes": TEXT_FACES},
        "fios": "[origem, pino de saída, destino, pino de entrada]",
    }


def encode(value):
    result = ""
    while value:
        value, rem = divmod(value, 71)
        result = DIGITS[rem] + result
    return result or "0"


def vector(seq, top=255):
    if (
        not isinstance(seq, list)
        or len(seq) != 3
        or any(type(k) != int or not 0 <= k <= top for k in seq)
    ):
        raise ValueError(f"Esperados três inteiros de 0 a {top}.")
    return seq


def pack(seq):
    a, b, c = vector(seq)
    value = a + (b << 8) + (c << 16)
    return "".join(ABC[value >> shift & 63] for shift in (0, 6, 12, 18))


def extent(code):
    if code in PARTS:
        return PARTS[code][3]
    return [0, 0, {"#b": 3, "#c": 6}.get(code, 0)]


def occupied(code, point, rotation):
    a, b, c = extent(code)
    for _ in range(rotation[2]):
        a, b = -b, a
    for _ in range(rotation[0]):
        b, c = -c, b
    for _ in range(rotation[1]):
        a, c = c, -a

    def axis(start, delta):
        return range(min(start, start + delta), max(start, start + delta) + 1)

    for x in axis(point[0], a):
        for y in axis(point[1], b):
            for z in axis(point[2], c):
                yield x, y, z


def from_table(table):
    result = synthesize(table)
    if result["expressao"] is None:
        raise ValueError(
            "Não encontrei uma expressão com até três portas. Envie o modelo de peças e fios."
        )
    names = {name: code for code, name in OPS.items()}
    parts = [
        {"id": chr(65 + i), "tipo": "u"} for i in range(len(table).bit_length() - 1)
    ]
    wires = []

    def build(node):
        if isinstance(node, ast.Name):
            return node.id, "1"
        code = names[node.func.id]
        inputs = [build(arg) for arg in node.args]
        label = "g" + str(len(parts) + 1)
        parts.append({"tipo": code, "id": label})
        for k, (source, pin) in enumerate(inputs, 1):
            wires.append([source, pin, label, str(k)])
        return label, PINS[code][1]

    # Only parse the expression produced by our own synthesizer.
    source, pin = build(ast.parse(result["expressao"], mode="eval").body)
    parts.append({"id": "luz", "tipo": "0"})
    wires.append([source, pin, "luz", "1"])
    return {"pecas": parts, "fios": wires}, result


def checked_name(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9_-]{1,40}", value):
        raise ValueError(
            "Use IDs de 1 a 40 letras ASCII, números, hífen ou sublinhado."
        )
    return value


def generate(model=None, table="", origin=None):
    if (model is None) == (table == ""):
        raise ValueError("Passe modelo ou tabela, um por vez. Exemplo: tabela='0110'.")
    if not isinstance(table, str):
        raise ValueError("Use uma tabela em texto.")
    if isinstance(model, dict) and set(model)=={"bancada"}:
        if origin is not None:
            raise ValueError("Bancadas têm posição fixa. Omita origem.")
        if model["bancada"] == "rgb2_faixas":
            texto = (bancada.PASTA / "RGB2-faixas.legacy.txt").read_text("ascii")
            return dict(legacy_save=texto, pecas=10, fios=29, caracteres=len(texto),
                        sha256=hashlib.sha256(texto.encode()).hexdigest(),
                        teste="Seis faixas R2 G2 B2 R1 G1 B1. A branca identifica o fim. Aguarde a varredura.")
        if model["bancada"] == "rgb2":
            result = generate(bancada.painel())
            result["teste"] = "Alavancas em +X: R2 G2 B2 R1 G1 B1. Teste uma por vez e aperte o botão para pintar o primeiro pixel."
            return result
        return bancada.gerar(model["bancada"])
    plan = None
    if model is None:
        model, plan = from_table(table)
    if not isinstance(model, dict) or set(model) - {"pecas", "fios"}:
        raise ValueError(
            "Use um objeto com pecas e fios. Consulte bl_catalogo_gerador."
        )
    parts = model.get("pecas")
    wires = model.get("fios", [])
    if not isinstance(parts, list) or not 1 <= len(parts) <= MAX_RECORDS:
        raise ValueError("Informe de 1 a 4096 peças.")
    if not isinstance(wires, list) or len(wires) > 16384:
        raise ValueError("Use uma lista com até 16384 fios.")
    start = vector(origin if origin is not None else [112, 0, 128])
    ids = {}
    codes = {}
    records = {}
    cells = {}
    names = {n.upper(): c for c, n in NAMES.items()}
    for idx, part in enumerate(parts, 1):
        if not isinstance(part, dict) or set(part) - {
            "id",
            "tipo",
            "pos",
            "rot",
            "frente",
            "cor",
            "valor",
        }:
            raise ValueError(f"Peça {idx}: use id, tipo, pos, rot ou frente, cor e valor.")
        label = checked_name(part.get("id", str(idx)))
        if label in ids:
            raise ValueError(f"ID repetido: {label}.")
        code = part.get("tipo")
        if not isinstance(code, str):
            raise ValueError(f"Falta o tipo da peça {label}.")
        if code not in NAMES:
            code = names.get(code.upper().removesuffix(" GATE")) or names.get(
                code.upper()
            )
        if not code:
            raise ValueError(
                f"Tipo desconhecido em {label}. Consulte bl_catalogo_gerador."
            )
        pos = vector(
            part.get(
                "pos", [start[0] + (idx - 1) % 32, start[1], start[2] + (idx - 1) // 32]
            )
        )
        if "frente" in part:
            face = part["frente"]
            if code not in ("C", "(") or "rot" in part:
                raise ValueError(f"{label}: frente exige placa C ou botão ( e substitui rot.")
            if not isinstance(face, str) or face not in TEXT_FACES:
                raise ValueError(f"{label}: escolha +Z, -Z, +X ou -X.")
            angle = ABC.index(TEXT_FACES[face])
            rot = [angle % 4, angle // 4, 0]
        else:
            rot = vector(part.get("rot", [0, 0, 0]), 3)
            if code in ("C", "(") and rot == [3, 0, 0]:
                rot = [1, 2, 0]
        for cell in occupied(code, pos, rot):
            if not all(0 <= i < 256 for i in cell):
                raise ValueError(f"{label} ultrapassa o mundo.")
            if cell in cells:
                raise ValueError(f"Sobreposição entre {cells[cell]} e {label}.")
            cells[cell] = label
        line = code + pack(pos) + ABC[rot[0] + 4 * rot[1] + 16 * rot[2]]
        if "cor" in part:
            line += pack(part["cor"])
        if "valor" in part:
            val = part["valor"]
            if (
                not isinstance(val, str)
                or not re.fullmatch("[ -~]{1,120}", val)
                or set(val) & set(";^=>")
            ):
                raise ValueError(f"Valor inválido em {label}. Use ASCII sem ; ^ = >.")
            if code in ("p", "q") and (
                len(val) != 1
                or val not in ("1234567" if code == "p" else "123456789abc")
            ):
                raise ValueError(f"Tempo inválido em {label}.")
            if code not in ("p", "q", "t", "C", "("):
                raise ValueError(f"{label} não aceita valor.")
            line += "/" + val
        ids[label] = encode(idx)
        codes[label] = code
        records[label] = line

    inputs = defaultdict(dict)
    loads = Counter()
    for j, w in enumerate(wires, 1):
        if (
            not isinstance(w, list)
            or len(w) != 4
            or not all(isinstance(a, str) for a in w)
        ):
            raise ValueError(
                f"Fio {j}: use quatro strings [origem, saída, destino, entrada]."
            )
        src, q, dst, p = w
        if src not in ids or dst not in ids or src == dst:
            raise ValueError(f"Fio {j}: origem ou destino ausente ou ligação própria.")
        if codes[dst] == "#8":
            p = bancada.RGB2.get(p, p)
        if len(q) != 1 or q not in PINS.get(codes[src], ("", ""))[1]:
            raise ValueError(f"Fio {j}: saída inválida em {src}.")
        if len(p) != 1 or p not in PINS.get(codes[dst], ("", ""))[0]:
            raise ValueError(f"Fio {j}: entrada inválida em {dst}.")
        if p in inputs[dst]:
            raise ValueError(f"Entrada repetida em {dst}.{p}.")
        loads[src, q] += 1
        if loads[src, q] > 64:
            raise ValueError(f"{src}.{q} ultrapassa 64 conexões.")
        inputs[dst][p] = (src, q)
    lines = []
    for label, base in records.items():
        links = inputs.get(label, {})
        if codes[label] in OPS and len(links) != len(PINS[codes[label]][0]):
            raise ValueError(f"Há entrada de porta sem fio em {label}.")
        if not links and PINS.get(codes[label], ("", ""))[1]:
            base += "=" + ids[label]
        for j, (pin, (src, q)) in enumerate(sorted(links.items())):
            base += (
                "^" + pin + ids[label] + "_" + q + ids[src]
                if j == 0
                else "." + pin + ids[src] + q
            )
        lines.append(base)
    text = ";".join(lines)
    if len(text) > MAX_BYTES:
        raise ValueError("Divida a montagem em módulos de até 60 mil caracteres.")
    result = {
        "legacy_save": text,
        "pecas": len(parts),
        "fios": len(wires),
        "caracteres": len(text),
        "sha256": hashlib.sha256(text.encode("ascii")).hexdigest(),
        "conferido": "Coordenadas, células, pinos e limite de fios. Falta teste no jogo.",
    }
    result["bancada"] = sorted(
        {k for k in codes.values() if k in PARTS and PARTS[k][4]}
    )
    if plan is not None:
        result["logica"] = plan
    return result
