"""Revisiones de datos que llegan de afuera (partidas guardadas, fotos): lanzan ValueError si algo no sirve."""
from math import isfinite

from juego.datos.mapa_patio4 import ALTO, ANCHO
from juego.datos.objetos import OBJETOS
from juego.nucleo.mapa import MUROS, dentro
from juego.nucleo.movimiento import indice
from juego.nucleo.reglas import LARGO_NOMBRE

MUCHO = 1000000000


def sub(d: dict, clave: str, tipo):
    valor = d.get(clave)
    if not isinstance(valor, tipo):
        raise ValueError(f'Falta o no sirve: {clave}')
    return valor


def numero(d: dict, clave: str, minimo: float, maximo: float) -> float:
    valor = d.get(clave)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f'No es un número: {clave}')
    if not (isfinite(valor) and minimo <= valor <= maximo):
        raise ValueError(f'Dato fuera de rango: {clave}')
    return float(valor)


def entero(d: dict, clave: str, minimo: int, maximo: int) -> int:
    return valor_entero(d.get(clave), clave, minimo, maximo)


def valor_entero(valor, clave: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f'No es un entero: {clave}')
    if not minimo <= valor <= maximo:
        raise ValueError(f'Dato fuera de rango: {clave}')
    return valor


def logico(d: dict, clave: str) -> bool:
    valor = d.get(clave)
    if not isinstance(valor, bool):
        raise ValueError(f'Debe ser verdadero o falso: {clave}')
    return valor


def texto(d: dict, clave: str) -> str:
    return sub(d, clave, str)


def opcion(d: dict, clave: str, opciones: tuple) -> str:
    valor = d.get(clave)
    if not isinstance(valor, str) or valor not in opciones:
        raise ValueError(f'Valor desconocido: {clave}')
    return valor


def id_objeto(valor) -> str:
    if not isinstance(valor, str) or valor not in OBJETOS:
        raise ValueError('Objeto desconocido')
    return valor


def casilla(valor) -> tuple:
    if not isinstance(valor, (list, tuple)) or len(valor) != 2:
        raise ValueError('Casilla ilegible')
    x = valor_entero(valor[0], 'x', 0, ANCHO - 1)
    y = valor_entero(valor[1], 'y', 0, ALTO - 1)
    return x, y


def posicion(datos) -> tuple:
    """(x, y) con decimales, fuera de los muros."""
    if not isinstance(datos, dict):
        raise ValueError('Persona ilegible')
    x = numero(datos, 'x', 1, ANCHO - 1)
    y = numero(datos, 'y', 1, ALTO - 1)
    if not dentro(x, y) or MUROS[indice(x, y)]:
        raise ValueError('Alguien está dentro de un muro')
    return x, y


def limpiar_nombre(nombre, i: int) -> str:
    """Un nombre corto de una sola línea; si no queda nada legible, uno por defecto."""
    if not isinstance(nombre, str):
        nombre = ''
    letras = []
    for letra in nombre[:LARGO_NOMBRE * 4]:
        codigo = ord(letra)
        invisible = codigo < 32 or 127 <= codigo < 160 or 0x200b <= codigo <= 0x206f or codigo == 0xfeff
        if not invisible:
            letras.append(letra)
    limpio = ''.join(letras).strip()[:LARGO_NOMBRE].strip()
    return limpio or f'Preso {i + 1}'
