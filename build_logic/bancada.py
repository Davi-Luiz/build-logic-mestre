"""Bancadas reproduzíveis. Nenhum acesso a caminhos recebidos do cliente."""
from pathlib import Path
import hashlib
import re
from .eeprom import decodificar

PASTA = Path(__file__).with_name("bancadas")
MODELOS = {
    "ab": ("AB-auto", 10, ["referência", "endereço"]),
    "v2": ("AB-8-testes", 5, ["referência", "endereço", "dados", "referência",
                               "set", "reset", "endereço + dados", "referência"]),
    "v3": ("AB-V3", 5, ["duas em série" if i in (2, 3, 5, 8) else "uma ativa"
                         for i in range(1, 9)]),
}
RGB2 = {"R2": "e", "R1": "f", "G1": "g", "G2": "h", "B1": "i", "B2": "j"}

def gerar(nome):
    if not isinstance(nome, str) or nome not in MODELOS:
        raise ValueError("Bancada desconhecida. Use ab, v2, v3 ou rgb2.")
    arquivo, segundos, etapas = MODELOS[nome]
    texto = (PASTA / (arquivo + ".legacy.txt")).read_text("ascii")
    return dict(legacy_save=texto, pecas=texto.count(";")+1,
                fios=sum(texto.count(c) for c in "^.*"), caracteres=len(texto),
                sha256=hashlib.sha256(texto.encode()).hexdigest(),
                etapas=etapas, segundos_por_etapa=segundos,
                aviso="Use um slot vazio em servidor privado. A bancada altera a carga. "
                      "Aperte o botão verde uma vez e exporte após a luz verde final.")

def assinatura(texto):
    # Exportar remove cores e pode escapar separadores. Preserve IDs, tempos e fios.
    normal = []
    memoria = None
    for item in texto.strip().rstrip(";").split(";"):
        n = 2 if item.startswith("#") else 1
        tipo = item[:n]
        dados = item[n+5:].replace(chr(92), "")
        dados = re.sub(r"^[a-zA-Z0-9#$]*", "", dados)
        if tipo == "X":
            valor, _, fios = dados.partition("^")
            memoria = valor.removeprefix("/")
            dados = "^" + fios
        normal.append((tipo, dados))
    return normal, memoria

def ler(texto):
    if not isinstance(texto, str) or len(texto)>100000 or texto.count(";")>600:
        return None
    rede, valor = assinatura(texto)
    for nome, (_, segundos, etapas) in MODELOS.items():
        if rede == assinatura(gerar(nome)["legacy_save"])[0]:
            break
    else:
        return None
    mem = decodificar("X", valor)
    fim = len(etapas)*8-1
    rel = {"bancada": nome, "segundos_nominais": segundos, "completa": False}
    faltam = [8*i+k for i in range(len(etapas))
              for k in range(7 if nome=="v3" else 6) if 8*i+k not in mem]
    if mem.get(fim)!=165 or faltam:
        return dict(rel, aviso="Sem marcador A5 ou faltam bytes. Não interpretar como zero.",
                    ausentes=faltam)
    def contar(base):
        return sum(mem[base+k] << (8*k) for k in range(3))
    linhas = []
    for i, etapa in enumerate(etapas):
        a,b = contar(i*8),contar(i*8+3)
        linha = dict(etapa=i+1, teste=etapa, A=a, B=b, hz_A=a/segundos, hz_B=b/segundos)
        if nome=="v3":
            flag=mem[i*8+6]
            linha.update(sinal_1=bool(flag&2), sinal_2=bool(flag&8),
                         sinais_ok=flag==(138 if etapa=="duas em série" else 130))
        linhas.append(linha)
    rel.update(completa=True, resultados=linhas, aviso="Hz estimados. O save não mede /serverhealth.")
    if any(not l.get("sinais_ok",True) for l in linhas):
        return dict(rel, aviso="Atividade diferente da prevista. Comparação suspensa.")
    def media(grupo, canal):
        amostras=[l[canal] for l in linhas if l["teste"]==grupo]
        return sum(amostras)/len(amostras)
    rel["medias"]={g:{c:media(g,c) for c in "AB"} for g in dict.fromkeys(etapas)}
    return rel

def painel():
    pecas=[dict(id="tela",tipo="#8",pos=[120,0,120],rot=[0,2,0]),
           dict(id="ligado",tipo="%1",pos=[123,0,119]),
           dict(id="pintar",tipo="s",pos=[127,0,121],cor=[0,127,255])]
    fios=[["ligado","1","tela",k] for k in "3c"]+[["pintar","1","tela","1"]]
    for i,(nome,pino) in enumerate(RGB2.items()):
        pecas.append(dict(id=nome,tipo="u",pos=[120+i,0,121]))
        fios.append([nome,"1","tela",pino])
    return dict(pecas=pecas,fios=fios)
