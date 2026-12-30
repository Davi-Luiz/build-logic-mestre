"""Local MCP entrypoint. All tools operate in memory."""

import json
from importlib.util import find_spec

if find_spec("mcp.server.mcpserver"):
    from mcp.server.mcpserver import MCPServer
else:
    from mcp.server.fastmcp import FastMCP as MCPServer
from .generator import catalog, generate
from .optimizer import analyze, synthesize

server = MCPServer(
    "build-logic-mestre",
    instructions="Quando pedirem uma construção, use bl_gerar_save diretamente. Para consultar o formato, use bl_catalogo_gerador. Entregue legacy_save sem alterar os bytes. Responda no idioma do jogador.",
)


@server.tool()
def bl_gerar_save(
    modelo: dict | None = None, tabela: str = "", origem: list[int] | None = None
) -> str:
    """Use modelo={"bancada":"v3"} para testes ab, v2, v3 ou rgb2. O painel #8 aceita G2, B1 e B2 como pinos. Gere do zero um Legacy Save pronto para colar. Use tabela="0110" para um XOR com duas alavancas e luz ou modelo={"pecas":[{"id":"a","tipo":"u"},{"id":"b","tipo":"0"}],"fios":[["a","1","b","1"]]}. Posição pos=[x,y,z], rot, cor e valor opcionais. Placa C ou botão de texto aceita frente (+Z, -Z, +X, -X) no lugar de rot. Para -Z use J. Consulte bl_catalogo_gerador para peças e pinos. Devolve legacy_save sem gravar arquivos."""
    try:
        result = generate(modelo, tabela, origem)
    except ValueError as error:
        result = {"erro": str(error)}
    return json.dumps(result, ensure_ascii=False)


@server.tool()
def bl_catalogo_gerador() -> str:
    """Liste peças disponíveis para bl_gerar_save, com entradas, saídas, tamanhos e um exemplo de fios."""
    return json.dumps(catalog(), ensure_ascii=False)


@server.tool()
def bl_eficiencia(texto: str, limite: int = 12) -> str:
    """Compare peças, fios e níveis lógicos num Legacy Save colado. Somente leitura."""
    try:
        data = analyze(texto, limite)
    except ValueError as error:
        data = {"erro": str(error)}
    return json.dumps(data, ensure_ascii=False)


@server.tool()
def bl_sintetizar(tabela: str) -> str:
    """Busque uma expressão com até três portas. Use 2, 4, 8 ou 16 bits com A alternando primeiro."""
    try:
        result = synthesize(tabela)
    except ValueError as error:
        result = {"erro": str(error)}
    return json.dumps(result, ensure_ascii=False)


@server.tool()
def bl_eeprom(texto: str) -> str:
    """Leia o Legacy Save exportado das bancadas ab, v2 ou v3. Confere marcador, canais e contagens."""
    from .bancada import ler
    try:
        result = ler(texto) or {"erro": "Bancada não reconhecida."}
    except ValueError as error:
        result = {"erro": str(error)}
    return json.dumps(result, ensure_ascii=False)


def main():
    server.run("stdio")


if __name__ == "__main__":
    main()
