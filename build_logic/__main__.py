import argparse
import json
import sys

from .generator import catalog, generate
from .optimizer import analyze, synthesize


def main():
    parser = argparse.ArgumentParser(
        description="Procure circuitos menores em um Legacy Save."
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--save", help="Caminho do save ou - para ler a entrada padrão")
    action.add_argument("--table", help="Tabela verdade com 2, 4, 8 ou 16 bits")
    action.add_argument(
        "--generate", help="Modelo JSON ou - para ler da entrada padrão"
    )
    action.add_argument(
        "--build-table", help="Gere alavancas, portas e luz a partir da tabela"
    )
    action.add_argument(
        "--catalog", action="store_true", help="Mostre peças, pinos e exemplo"
    )
    parser.add_argument("--output", help="Caminho novo terminado em .legacy.txt")
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    try:
        if args.output and (
            args.generate is None
            and args.build_table is None
            or not args.output.endswith(".legacy.txt")
        ):
            parser.error(
                "Use --output com --generate ou --build-table e um nome novo .legacy.txt"
            )
        if args.generate is not None:
            if args.generate == "-":
                raw = sys.stdin.buffer.read(1800001)
            else:
                with open(args.generate, "rb") as f:
                    raw = f.read(1800001)
            if len(raw) > 1800000:
                raise ValueError("Modelo maior que 1,8 MB.")
            result = generate(model=json.loads(raw))
        elif args.build_table is not None:
            result = generate(table=args.build_table)
        elif args.catalog:
            result = catalog()
        elif args.table is not None:
            result = synthesize(args.table)
        else:
            if args.save == "-":
                raw = sys.stdin.buffer.read(1800001)
            else:
                with open(args.save, "rb") as source:
                    raw = source.read(1800001)
            result = analyze(raw.decode("utf-8"), args.limit)
        if "legacy_save" in result:
            if args.output:
                with open(args.output, "xb") as dest:
                    dest.write(result["legacy_save"].encode("ascii"))
                result.pop("legacy_save")
                result["arquivo"] = args.output
            else:
                sys.stdout.write(result["legacy_save"])
                return
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
