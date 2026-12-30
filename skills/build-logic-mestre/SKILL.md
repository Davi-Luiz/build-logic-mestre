---
name: build-logic-mestre
description: "Use para gerar Legacy Saves do zero, criar peças, posicionar, ligar fios, reduzir portas e fios de Legacy Saves do Roblox Build Logic! ou encontrar um circuito por tabela verdade."
---

# Build Logic Mestre

Quando o jogador pedir uma construção, chame **bl_gerar_save**. O servidor cria o texto do Legacy Save diretamente, mesmo sem arquivo anterior. Exemplo rápido: `bl_gerar_save(tabela="0110")` gera duas alavancas, um XOR e uma luz. Para um projeto personalizado, chame `bl_catalogo_gerador()`, monte o modelo e passe-o em `bl_gerar_save(modelo=...)`.

```json
{"pecas":[{"id":"botao","tipo":"s","pos":[120,0,128]},{"id":"luz","tipo":"0","pos":[121,0,128]}],"fios":[["botao","1","luz","1"]]}
```

Cada fio traz origem, saída, destino, entrada. Entregue `legacy_save` completo numa única linha ou em arquivo novo .legacy.txt. Informe peças, fios e teste de bancada. Se a ferramenta ainda não apareceu, procure a CLI `bl-otimizar --build-table 0110` ou `python3 -m build_logic --generate projeto.json` na pasta instalada. Em uma montagem fora do catálogo indique a peça exata e o que precisa ser medido. Nunca invente um pino.

Para um save, use `bl_eficiencia(texto=..., limite=12)` com o texto do jogador. Com a CLI instalada, use `bl-otimizar --save arquivo.legacy.txt`. Para uma função nova, use `bl_sintetizar(tabela="0110")`. O primeiro caso é todo zero. A alterna primeiro.

1. Informe o número de peças bloqueadas, a cobertura e qualquer limite atingido. Pare na primeira ambiguidade de formato e peça um trecho pequeno reproduzível.
2. Priorize uma alternativa por vez. Mostre os IDs de origem, a saída e os fios necessários, incluindo derivações compartilhadas. Compare economia, fios e profundidade. Não some propostas sobrepostas.
3. Exemplo: substitua OR(AND(A,B),AND(A,C)) por AND(A,OR(B,C)). Use as oito linhas da tabela para conferir.
4. Antes de sugerir uma troca perto de memória, clock, reset ou pulso, confira a temporização em bancada. Equivalência booleana só cobre entradas estáveis. Preserve o original. Só edite uma cópia a pedido.
5. Ao final, informe o que foi testado em arquivo e o que falta conferir no Roblox.

Para placas SignWATT (`C`) e Text Button (`(`), use `frente` com a posição do leitor em relação à peça. Use +Z (B), -Z (J), +X (F), -X (N). Em -Z, D inverte o texto e J mantém a leitura em pé. Resolva a direção depois de girar o prédio. Confira cada fachada separadamente. Para o teclado no chão use A. Em mapas existentes, confira as placas e os acessos dos lotes antes de posicionar a expansão.

## Bancadas de EEPROM e painel RGB2 16×16

Use `bl_gerar_save(modelo={"bancada":"v3"})` para a comparação de uma EEPROM ativa com duas em série. Também existem `ab` (dois testes), `v2` (oito operações) e `rgb2` (seis alavancas de cor). Nas bancadas de EEPROM, use um servidor privado vazio. A própria bancada interfere na carga. Aperte o botão verde uma vez e espere a luz verde final. Passe a exportação sem cortes a `bl_eeprom(texto=...)`. Se faltar o marcador ou algum byte, não estime o resultado. Compare os sinais da V3 antes de concluir. O indicador /serverhealth é independente.
No painel #8, G2 B1 B2 são h i j. R2 R1 G2 são e f h, conforme a observação do jogador na V6. Use os nomes dos canais como pinos de destino no gerador. A opção cor da peça não pinta os pixels. Confirme a intensidade de cada canal isolado na bancada rgb2. No chip X, Set 6 e Save EEPROM r foram usados na gravação das bancadas.
