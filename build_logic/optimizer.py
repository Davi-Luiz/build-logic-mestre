"""Read-only synthesis for the combinational subset of Build Logic! Legacy Saves."""

import re
from collections import Counter, defaultdict
from functools import lru_cache

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!@$%?&<()"
OPS = {
    "1": "AND",
    "b": "NAND",
    "e": "OR",
    "c": "NOR",
    "2": "XOR",
    "g": "XNOR",
    "d": "NOT",
}
OUTPUT = {**dict.fromkeys(OPS, "3"), "d": "2", "s": "1", "u": "1"}
MAX_WORK = 200_000


def number(token):
    if not 1 <= len(token) <= 8:
        raise ValueError("ID inválido.")
    result = 0
    for char in token:
        if char not in DIGITS:
            raise ValueError("ID fora do alfabeto BL71.")
        result = result * 71 + DIGITS.index(char)
    return result


def links(raw):
    """First wire uses _ or -, additional wires use . or *."""
    first = re.match(r"(.)([^_-]+)([_-])(.)([^.*]*)", raw)
    if not first:
        raise ValueError("Fio inicial incompleto.")
    port, target, mode, pin, source = first.groups()
    index = number(target)
    if mode == "-" and source:
        raise ValueError("Realimentação com ID extra.")
    pins = [(port, index if mode == "-" else number(source), pin)]
    next_wire = re.compile(r"([.*])(.)([^.*]+)")
    offset = first.end()
    while offset < len(raw):
        wire = next_wire.match(raw, offset)
        if not wire:
            raise ValueError("Fio extra incompleto.")
        mode, port, data = wire.groups()
        if mode == "*" and len(data) != 1:
            raise ValueError("Realimentação ambígua.")
        pins.append((port, index if mode == "*" else number(data[:-1]), data[-1]))
        offset = wire.end()
    return index, pins


def parse(text):
    """Read structural fields only. Keep labels and escaped markers out of the graph."""
    if not isinstance(text, str) or not text or len(text.encode("utf-8")) > 1_800_000:
        raise ValueError("Cole um Legacy Save de até 1,8 MB.")
    text = text.rstrip("\r\n").removesuffix(";")
    if text.count(";") >= 100000:
        raise ValueError("Use até 100 mil peças.")
    nodes = {}
    skipped = 0
    for row, raw in enumerate(text.split(";"), 1):
        if not raw:
            continue
        start = 2 if raw.startswith(("#", "%")) else 1
        code = raw[:start]
        if not re.fullmatch("[A-Za-z0-9#$]{5}", raw[start : start + 5]):
            raise ValueError(f"Cabeçalho inválido na peça {row}.")
        extra = raw[start + 5 :]
        marker = re.search(r"(?<!/)\^|(?<!/)[=>][0-9a-zA-Z!@$%?&<()]*\Z", extra)
        if not marker or marker.group() in ("=", ">"):
            if not marker and extra.startswith(("=", ">")):
                raise ValueError(f"ID inválido na peça {row}.")
            skipped += 1
            continue
        style = extra[:marker.start()]
        if not re.fullmatch("[A-Za-z0-9#$]*", style.partition("/")[0]):
            raise ValueError(f"Estilo inválido na peça {row}.")
        try:
            if marker.group() == "^":
                index, pins = links(extra[marker.end():])
            else:
                index, pins = number(marker.group()[1:]), []
        except ValueError as error:
            raise ValueError(f"Peça {row}. {error}") from error
        if index in nodes or len(pins) != len({p for p, _, _ in pins}):
            raise ValueError(f"ID ou entrada repetida na peça {row}.")
        nodes[index] = (code if "/" not in style and len(style) <= 5 else "?", pins)
    if not nodes:
        raise ValueError("Nenhuma peça com ID legível.")
    return nodes, skipped


def truth(op, a, b, mask):
    if op == "NOT":
        return mask ^ a
    v = {
        "AND": a & b,
        "NAND": a & b,
        "OR": a | b,
        "NOR": a | b,
        "XOR": a ^ b,
        "XNOR": a ^ b,
    }[op]
    return v ^ mask if op in ("NAND", "NOR", "XNOR") else v


def variables(n):
    cases = 1 << n
    return [
        (1 << cases) - 1,
        [sum(((row >> j) & 1) << row for row in range(cases)) for j in range(n)],
    ]


@lru_cache(maxsize=4)
def library(n):
    """Enumerate small expression trees by increasing cost. Keep one best per truth vector."""
    mask, inputs = variables(n)
    levels = [inputs, [], [], []]
    best = {v: (0, 0, 0, chr(65 + i)) for i, v in enumerate(inputs)}
    for cost in range(1, 4):

        def keep(v, op, *children, cost=cost):
            args = [best[c] for c in children]
            plan = (
                cost,
                len(args) + sum(a[1] for a in args),
                1 + max(a[2] for a in args),
                op + "(" + ", ".join(a[3] for a in args) + ")",
            )
            if v not in best:
                levels[cost].append(v)
                best[v] = plan
            elif plan < best[v]:
                best[v] = plan

        for a in levels[cost - 1]:
            keep(mask ^ a, "NOT", a)
        for left in range((cost - 1) // 2 + 1):
            right = cost - 1 - left
            for a in levels[left]:
                for b in levels[right]:
                    if left == right and a >= b:
                        continue
                    for op in ("AND", "OR", "XOR", "NAND", "NOR", "XNOR"):
                        keep(truth(op, a, b, mask), op, a, b)
    return best


def synthesize(table):
    if (
        not isinstance(table, str)
        or len(table) not in (2, 4, 8, 16)
        or set(table) - set("01")
    ):
        raise ValueError(
            "Use 2, 4, 8 ou 16 bits em ordem crescente. A é o bit menos significativo."
        )
    plan = library(len(table).bit_length() - 1).get(int(table[::-1], 2))
    return {
        "tabela": table,
        "expressao": plan[3] if plan else None,
        "portas": plan[0] if plan else None,
        "limite_portas": 3,
        "ordem": "A alterna primeiro. O primeiro caso tem todas as entradas em zero.",
    }


def analyze(text, limit=12):
    return analyze_nodes(*parse(text), limit)


def analyze_nodes(nodes, without_id, limit=12, protected=()):
    if type(limit) != int or not 1 <= limit <= 30:
        raise ValueError("Use um limite entre 1 e 30.")
    parents = {}
    children = defaultdict(set)
    loads = Counter()
    blocked = set(protected)
    for i, (code, pins) in nodes.items():
        ports = {p for p, _, _ in pins}
        expected = {"1"} if code in ("0", "d") else {"1", "2"} if code in OPS else set()
        if (
            (code not in OUTPUT and code != "0")
            or ports != expected
            or len(pins) != len(ports)
        ):
            blocked.add(i)
        parents[i] = tuple(j for _, j, _ in sorted(pins))
        for _, j, q in pins:
            if j not in nodes:
                raise ValueError(f"Origem ausente no ID {i}.")
            if OUTPUT.get(nodes[j][0]) != q:
                blocked.update((i, j))
            children[j].add(i)
            loads[j] += 1
            if loads[j] > 64:
                blocked.add(j)

    # Exclude whole connected components containing state, malformed gates or cycles.
    def spread():
        stack = list(blocked)
        while stack:
            i = stack.pop()
            for j in (*parents[i], *children[i]):
                if j not in blocked:
                    blocked.add(j)
                    stack.append(j)

    spread()
    degree = {i: len(set(src)) for i, src in parents.items() if i not in blocked}
    order = [i for i, d in degree.items() if d == 0]
    for i in order:
        for j in sorted(children[i]):
            degree[j] -= 1
            if degree[j] == 0:
                order.append(j)
    blocked.update(degree.keys() - set(order))
    spread()
    order = [i for i in order if i not in blocked]
    found = []
    signatures = {}
    depth = {}
    work = 0
    for i in order:
        code = nodes[i][0]
        if code not in OPS:
            depth[i] = 0
            continue
        src = parents[i]
        depth[i] = 1 + max(depth[j] for j in src)
        key = (code, tuple(sorted(signatures.get(j, j) for j in src)))
        same = signatures.setdefault(key, i)
        signatures[i] = same
        if not children[i]:
            continue
        if same != i and loads[same] + loads[i] <= 64 and depth[i] == depth[same]:
            found.append(
                {
                    "tipo": "compartilhar",
                    "saida": i,
                    "usar": same,
                    "remover": [i],
                    "economia": 1,
                    "fios_a_menos": len(src),
                    "profundidade": [depth[i], depth[same]],
                    "carga_final": loads[i] + loads[same],
                    "prova": "Mesma estrutura e entradas, inclusive ordem invertida.",
                }
            )
        # Expand a removable subgraph backwards, stopping at any shared dependency.
        cone = {i}
        boundary = set(src)
        for _ in range(24):
            work += len(boundary) + 1
            if work > MAX_WORK:
                break
            eligible = [
                j for j in boundary if nodes[j][0] in OPS and children[j] <= cone
            ]
            if not eligible:
                break
            boundary.difference_update(eligible)
            cone.update(eligible)
            for j in eligible:
                boundary.update(parents[j])
        if work > MAX_WORK:
            break
        if not 1 <= len(boundary) <= 4:
            continue
        sources = sorted(boundary)
        mask, bits = variables(len(sources))
        values = dict(zip(sources, bits))
        heights = dict.fromkeys(sources, 0)
        for j in sorted(cone, key=lambda j: (depth[j], j)):
            inputs = parents[j]
            values[j] = truth(
                OPS[nodes[j][0]], values[inputs[0]], values[inputs[-1]], mask
            )
            heights[j] = 1 + max(heights[k] for k in inputs)
        plan = library(len(sources)).get(values[i])
        if not plan or plan[0] >= len(cone):
            continue
        cost, wires, height, expr = plan
        # Count individual input pins, including two wires from one output.
        cuts = Counter(k for j in cone for k in parents[j] if k in boundary)
        extra = {
            k: (
                len(re.findall(r"(?<![A-Z])" + chr(65 + j) + r"(?![A-Z])", expr))
                if cost
                else loads[i] * int(expr == chr(65 + j))
            )
            for j, k in enumerate(sources)
        }
        if any(loads[k] - cuts[k] + extra[k] > 64 for k in sources):
            continue
        found.append(
            {
                "tipo": "ressintese",
                "saida": i,
                "variaveis": dict(zip("ABCD", sources)),
                "expressao": expr,
                "remover": sorted(cone),
                "economia": len(cone) - cost,
                "fios_a_menos": sum(len(parents[j]) for j in cone) - wires,
                "profundidade": [heights[i], height],
                "casos": 1 << len(sources),
                "tabela": format(values[i], f"0{1 << len(sources)}b")[::-1],
            }
        )
    found.sort(
        key=lambda item: (-item["economia"], -item["fios_a_menos"], item["saida"])
    )
    gates = {i for i, (code, _) in nodes.items() if code in OPS}
    return {
        "pecas": len(nodes) + without_id,
        "fios": sum(loads.values()),
        "portas_analisadas": len(gates - blocked),
        "portas_protegidas": len(gates & blocked),
        "pecas_com_id": len(nodes),
        "registros_sem_id": without_id,
        "pecas_bloqueadas": len(blocked),
        "busca_interrompida": work > MAX_WORK,
        "total": len(found),
        "propostas": found[:limit],
        "aviso": "Alternativas individuais. Não some ganhos. Valide os atrasos e a montagem no jogo. O original é somente leitura.",
    }
