"""Reflectores del patio: recorren su circuito toda la noche; su sitio depende solo de la hora."""
from math import sqrt

from juego.datos.horario import MINUTOS_POR_SEGUNDO
from juego.datos.mapa_patio4 import RADIO_REFLECTOR, REFLECTORES, VELOCIDAD_REFLECTOR
from juego.nucleo.rutina import INICIO_NOCHE


def _medir(puntos) -> tuple:
    """Lados del circuito cerrado como (x, y, dx, dy, largo) y su largo total."""
    lados = []
    total = 0.0
    for i, (x, y) in enumerate(puntos):
        x2, y2 = puntos[(i + 1) % len(puntos)]
        largo = sqrt((x2 - x) ** 2 + (y2 - y) ** 2)
        lados.append((x + 0.5, y + 0.5, x2 - x, y2 - y, largo))
        total += largo
    return lados, total


_CIRCUITOS = [_medir(puntos) for puntos in REFLECTORES]


def posiciones(minuto: float) -> list:
    """(x, y, radio) de cada reflector a esa hora; vacía si es de día."""
    if minuto < INICIO_NOCHE:
        return []
    recorrido = (minuto - INICIO_NOCHE) / MINUTOS_POR_SEGUNDO * VELOCIDAD_REFLECTOR
    luces = []
    for lados, total in _CIRCUITOS:
        falta = recorrido % total
        for x, y, dx, dy, largo in lados:
            if falta < largo:
                avance = falta / largo
                luces.append((x + dx * avance, y + dy * avance, RADIO_REFLECTOR))
                break
            falta -= largo
    return luces


def ilumina(luces: list, x: float, y: float) -> bool:
    for lx, ly, radio in luces:
        dx = x - lx
        dy = y - ly
        if dx * dx + dy * dy <= radio * radio:
            return True
    return False
