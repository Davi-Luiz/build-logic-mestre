# Build Logic Mestre

[Baixar ZIP](https://github.com/Davi-Luiz/build-logic-mestre/archive/refs/heads/main.zip) · [Versões](https://github.com/Davi-Luiz/build-logic-mestre/releases) · [Skill para IA](skills/build-logic-mestre/SKILL.md)

Ferramentas independentes para Build Logic! no Roblox. Gere circuitos, compare portas e leia os resultados de bancadas de EEPROM. A edição pública usa cinco ferramentas MCP e trabalha com texto. Não precisa de uma conta Roblox no computador nem de acesso aos arquivos de outro jogador.

## Instalação para IA

Extraia o ZIP. Na pasta que contém `pyproject.toml`, instale o [uv](https://docs.astral.sh/uv/) e execute uma vez:

```bash
uv tool install ".[mcp]"
```

Se o terminal não encontrar `bl-mcp`, execute `uv tool update-shell` e abra um terminal novo. Para atualizar, baixe a nova versão e use `uv tool install --force ".[mcp]"`.

### Claude Code

```bash
claude mcp add --transport stdio --scope user build-logic-mestre -- bl-mcp
```

Consulte [Claude Code e MCP](https://code.claude.com/docs/en/mcp). Em outros clientes com suporte a stdio, use o caminho absoluto de `bl-mcp` como comando, sem argumentos.

### Gemini CLI

```bash
gemini mcp add -s user build-logic-mestre bl-mcp
```

Confira com `gemini mcp list`. Veja [Gemini CLI e MCP](https://geminicli.com/docs/tools/mcp-server/).

### ChatGPT

Se a sua conta permite adicionar apps MCP, siga o [guia de conexão da OpenAI](https://developers.openai.com/api/docs/guides/custom-mcp-server). Para uma instalação local, escolha Secure MCP Tunnel e crie seu próprio túnel. Configure o cliente de túnel para iniciar um servidor stdio com o caminho absoluto de `bl-mcp` que aparece em `uv tool dir --bin` (no Windows, `bl-mcp.exe`). Mantenha o cliente de túnel ativo. Não publique chaves ou o perfil do túnel. A instalação do ZIP sozinha não conecta o ChatGPT.

Sem suporte a MCP, anexe [a skill](skills/build-logic-mestre/SKILL.md) ao chat para orientar a IA e execute o gerador localmente. A skill sozinha não executa ferramentas. A CLI funciona com Python 3.10+ sem dependências.

## Testar a conexão

Peça à IA “Use bl_gerar_save com o modelo de bancada rgb2 e devolva o Legacy Save em uma linha”. Para o painel 16×16, o gerador aceita G2, B1 e B2 como destinos. Teste no jogo o pixel e as intensidades de cada canal.


## Bancadas de EEPROM e painel RGB2 16×16

Use `bl_gerar_save(modelo={"bancada":"v3"})` para a comparação de uma EEPROM ativa com duas em série. Também existem `ab` (dois testes), `v2` (oito operações) e `rgb2` (seis alavancas de cor). Nas bancadas de EEPROM, use um servidor privado vazio. A própria bancada interfere na carga. Aperte o botão verde uma vez e espere a luz verde final. Passe a exportação sem cortes a `bl_eeprom(texto=...)`. Se faltar o marcador ou algum byte, não estime o resultado. Compare os sinais da V3 antes de concluir. O indicador /serverhealth é independente.
No painel #8, G2 B1 B2 são h i j. R2 R1 G2 são e f h, conforme a observação do jogador na V6. Use os nomes dos canais como pinos de destino no gerador. A opção cor da peça não pinta os pixels. Confirme a intensidade de cada canal isolado na bancada rgb2. No chip X, Set 6 e Save EEPROM r foram usados na gravação das bancadas.

Crie **Legacy Saves** do Roblox Build Logic! com um modelo de peças e fios ou uma tabela verdade. Você também pode comparar circuitos e procurar portas repetidas. Roda com Python 3.10 ou superior. O terminal só precisa da biblioteca padrão.

## Gerar um save para colar

Extraia o ZIP, abra um terminal na pasta que contém o README e rode um exemplo. No Windows, use `py` no lugar de `python3`.

```bash
python3 -m build_logic --build-table 0110 --output minha-xor.legacy.txt
```

Abra o arquivo novo e copie o conteúdo inteiro para a importação Legacy do Build Logic. Mude as alavancas A e B. A luz deve acender só com uma delas ligada. A sequência de teste é 00, 10, 01 e 11. O arquivo [xor.legacy.txt](examples/xor.legacy.txt) já vem pronto. Sem `--output`, o terminal imprime a linha do save. Se o destino existir, a ferramenta recusa sobrescrevê-lo.

### Gerar com peças e fios

```bash
python3 -m build_logic --generate examples/porta-and.json --output minha-and.legacy.txt
```

Use [o modelo AND](examples/porta-and.json) como referência e `python3 -m build_logic --catalog` para ver os 54 tipos, seus códigos e pinos. Cada peça exige `tipo` e aceita `id` em texto, `pos` como [x,y,z] de 0 a 255, `rot` em quartos de volta [x,y,z] de 0 a 3 e `cor` em RGB de 0 a 255. Para placas e botões de texto, use `valor` ASCII. Delay e Timer aceitam o código do intervalo. Sem posição, as peças ocupam uma grade a partir de [112,0,128]. Para peças grandes defina posições explícitas. O campo `extensao` indica o deslocamento até o canto oposto antes do giro.

Cada ligação é uma lista com quatro textos, na ordem ID de origem, pino de saída, ID de destino e pino de entrada. O gerador aceita até 4.096 peças, 16.384 fios e 60.000 caracteres. A validação verifica ocupação, limites, pinos, entradas duplicadas e conexões por saída. Peças com `bancada: true` exigem confirmação da pinagem ou do comportamento em jogo. O gerador usa o subconjunto do catálogo que você pode consultar, e a síntese automática cobre expressões com até três portas. Use um slot de teste para a primeira importação.

### Pedir a uma IA

Depois da instalação MCP, abra uma conversa nova com a ferramenta habilitada e cole:

> Use bl_gerar_save com tabela 0110 para criar um XOR com duas alavancas e uma luz. Entregue o campo legacy_save em uma linha, pronto para colar.

Para construções personalizadas, a IA pode consultar `bl_catalogo_gerador`, compor o modelo e gerar o save. O servidor devolve o conteúdo, o tamanho e o SHA-256. O cliente pode criar o arquivo a partir da resposta. Somente a CLI com `--output` grava uma nova cópia.

## Procurar circuitos menores


```bash
python3 -m build_logic --save examples/fatorar.legacy.txt
```

O exemplo usa três alavancas e uma luz. Duas AND alimentam uma OR. A entrada A é comum às duas AND, então dá para fazer a OR de B e C primeiro.

| Circuito | Portas | Fios internos e de entrada | Níveis |
|---|---:|---:|---:|
| `(A AND B) OR (A AND C)` | 3 | 6 | 2 |
| `A AND (B OR C)` | 2 | 4 | 2 |

O relatório associa A, B e C aos IDs 1, 2 e 3. A saída do trecho é o ID 6. As duas expressões dão o mesmo resultado nas oito combinações. Os exemplos são didáticos e a montagem física requer teste no jogo.

## Usar com um save seu

```bash
python3 -m build_logic --save meu.legacy.txt --limit 10
```

Use `--save -` para ler pela entrada padrão. Para procurar um circuito antes de construir, passe a tabela verdade. A alterna primeiro, depois B, C e D. A primeira linha tem todas as entradas em zero.

```bash
python3 -m build_logic --table 0110
```

Resultado esperado: `XOR(A, B)`, uma porta. A busca enumera expressões com até três portas e prefere menos conexões e depois menos níveis em caso de empate. Uma saída sem proposta indica que a busca não encontrou economia dentro dos limites.

## Usar no Codex ou Claude Code

O servidor MCP roda localmente pelo transporte stdio. As ferramentas recebem texto e devolvem JSON. O cliente de IA que você escolher pode enviar esse texto ao seu provedor. Use o terminal para analisar só no seu computador.

Com [uv](https://docs.astral.sh/uv/) instalado, abra a pasta extraída e execute o comando do seu cliente. Para o Codex em Linux ou macOS, use:

```bash
codex mcp add build-logic-mestre -- uv run --no-project --with ".[mcp]" --directory "$PWD" python -m build_logic.server
```

Para o Claude Code, use:

```bash
claude mcp add --scope user build-logic-mestre -- uv run --no-project --with ".[mcp]" --directory "$PWD" python -m build_logic.server
```

Também é possível instalar diretamente na pasta do projeto com `python3 -m pip install ".[mcp]"` em um ambiente virtual. Aponte o cliente para o executável `bl-mcp` instalado nesse ambiente. Mantenha a pasta no local cadastrado no cliente.

Copie a pasta [skills/build-logic-mestre](skills/build-logic-mestre) para `~/.agents/skills/` (Codex) ou `~/.claude/skills/` (Claude Code). Se você já usa o pacote Mestre completo, confira se as cinco ferramentas já aparecem antes de instalar a edição pública. Abra uma sessão nova e peça “Analise este save com bl_eficiencia e mostre a troca que economiza mais portas”.

| Ferramenta | Entrada | O que devolve |
|---|---|---|
| `bl_gerar_save` | `modelo` ou `tabela`, com `origem` opcional | Legacy Save em uma linha, contagens e hash |
| `bl_catalogo_gerador` | Sem parâmetros | Peças, pinos, tamanhos e um modelo de exemplo |
| `bl_eficiencia` | `texto` e `limite` de 1 a 30 | IDs, portas removíveis em cada proposta, ganhos, fios e profundidade |
| `bl_sintetizar` | `tabela` com 2, 4, 8 ou 16 bits | Expressão encontrada e quantidade de portas |
| `bl_eeprom` | `texto` com a bancada exportada | Contagens e integridade da gravação |

## Como interpretar

O analisador encontra portas duplicadas mesmo com entradas invertidas e compara as tabelas verdade de trechos com até quatro entradas. A busca preserva saídas usadas por outros ramos e confere o limite de 64 conexões por saída. As propostas são independentes e podem disputar as mesmas peças. Aplique uma por vez em uma cópia e rode a análise de novo.

A edição pública reconhece Legacy Saves UTF-8 com entradas `s` e `u`, luz `0` e portas AND, NAND, OR, NOR, XOR, XNOR e NOT. Componentes conectados a memória, relógios, realimentação, tipos ou pinos desconhecidos ficam bloqueados. Placas aceitam texto Unicode. Estados ativos e fios próprios são lidos. Confira `portas_analisadas` e `portas_protegidas` antes de interpretar um resultado com zero propostas. IDs duplicados, origens ausentes e fios ilegíveis podem impedir a análise. Limites de 1,8 MB, 100 mil registros, 24 expansões por saída e 200 mil passos de busca. `busca_interrompida` indica o teto global. Os números de profundidade medem camadas do trecho. Não há medição de tempo ou colisão física. Teste no jogo antes de substituir sua construção.

A edição compartilhável contém o otimizador, a skill e as cinco ferramentas acima. O plugin completo utilizado no desenvolvimento possui outras auditorias locais. Projeto independente de fãs.

## Desenvolvimento

Rode `python3 -m unittest discover -s tests -v`. O teste de MCP também requer o extra `mcp`. Os testes locais exercitam o terminal e o MCP. Exemplos de regressão são bem-vindos com circuitos mínimos e a tabela verdade esperada.

Para placas SignWATT (`C`) e Text Button (`(`), use `frente` com a posição do leitor em relação à peça. Use +Z (B), -Z (J), +X (F), -X (N). Em -Z, D inverte o texto e J mantém a leitura em pé. Resolva a direção depois de girar o prédio. Confira cada fachada separadamente. Para o teclado no chão use A. Em mapas existentes, confira as placas e os acessos dos lotes antes de posicionar a expansão.
