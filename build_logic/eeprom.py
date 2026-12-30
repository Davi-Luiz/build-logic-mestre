"""Leitura do conteúdo gravado em EEPROM de 8 e de 16 bits."""
from __future__ import annotations

BL71 = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!@$%?&<()'
VALOR_DA_LETRA = {letra: valor for valor, letra in enumerate(BL71)}
FORMATOS = {'X': (2, 8), '#d': (3, 16)}  # código da peça -> (letras por número, bits)
BITS_POR_DIGITO_HEXADECIMAL = 4


class ValorEepromInvalido(ValueError):
    """O valor gravado não segue o formato de pares endereço/dado."""


def _numero(texto: str) -> int:
    total = 0
    for letra in texto:
        valor = VALOR_DA_LETRA.get(letra)
        if valor is None:
            raise ValorEepromInvalido('O valor gravado tem um caractere fora do alfabeto BL71.')
        total = total * 71 + valor
    return total


def _inverter_bits(valor: int, largura: int) -> int:
    return int(format(valor, f'0{largura}b')[::-1], 2)


def digitos_hexadecimais(codigo: str) -> int:
    """Quantos dígitos hexadecimais mostram um endereço ou dado dessa EEPROM."""
    return FORMATOS[codigo][1] // BITS_POR_DIGITO_HEXADECIMAL


def decodificar(codigo: str, valor: str | None) -> dict:
    """Devolve {endereço: dado} de uma EEPROM, na ordem em que está no save."""
    if codigo not in FORMATOS:
        raise ValorEepromInvalido('A peça não é uma EEPROM de 8 ou de 16 bits.')
    letras, bits = FORMATOS[codigo]
    texto = valor or ''
    if len(texto) % (2 * letras):
        raise ValorEepromInvalido(f'Tamanho {len(texto)} não é múltiplo de {2 * letras}.')
    memoria = {}
    for inicio in range(0, len(texto), 2 * letras):
        endereco = _numero(texto[inicio:inicio + letras])
        dado = _numero(texto[inicio + letras:inicio + 2 * letras])
        if endereco >= 1 << bits or dado >= 1 << bits:
            raise ValorEepromInvalido('Valor maior que a largura da EEPROM.')
        memoria[_inverter_bits(endereco, bits)] = _inverter_bits(dado, bits)
    return memoria
