"""Geometría sobre la cuadrícula: colisión por ejes y línea recta entre dos puntos.

Las cuadrículas son bytearrays indexados con y * ANCHO + x.
"""
from juego.datos.mapa_patio4 import ANCHO

MEDIO_CUERPO = 0.3
_HOLGURA = 0.001
_NUNCA = 1000000000.0

# Direcciones del contrato: 0 abajo, 1 izquierda, 2 derecha, 3 arriba
DIR_X = (0, -1, 1, 0)
DIR_Y = (1, 0, 0, -1)


def indice(x, y) -> int:
    return int(y) * ANCHO + int(x)


def direccion(dx: float, dy: float) -> int:
    if abs(dx) > abs(dy):
        return 2 if dx > 0 else 1
    return 0 if dy > 0 else 3


def mover_en_x(libre, x: float, y: float, dx: float) -> float:
    """Avanza en x hasta donde quepa. Solo mira la columna en la que entra."""
    nuevo = x + dx
    borde = MEDIO_CUERPO if dx > 0 else -MEDIO_CUERPO
    columna = int(nuevo + borde)
    if columna == int(x + borde):
        return nuevo
    if (libre[int(y - MEDIO_CUERPO + _HOLGURA) * ANCHO + columna]
            and libre[int(y + MEDIO_CUERPO - _HOLGURA) * ANCHO + columna]):
        return nuevo
    if dx > 0:
        return columna - MEDIO_CUERPO - _HOLGURA
    return columna + 1 + MEDIO_CUERPO + _HOLGURA


def mover_en_y(libre, x: float, y: float, dy: float) -> float:
    nuevo = y + dy
    borde = MEDIO_CUERPO if dy > 0 else -MEDIO_CUERPO
    fila = int(nuevo + borde)
    if fila == int(y + borde):
        return nuevo
    if (libre[fila * ANCHO + int(x - MEDIO_CUERPO + _HOLGURA)]
            and libre[fila * ANCHO + int(x + MEDIO_CUERPO - _HOLGURA)]):
        return nuevo
    if dy > 0:
        return fila - MEDIO_CUERPO - _HOLGURA
    return fila + 1 + MEDIO_CUERPO + _HOLGURA


def linea_despejada(estorbos, x0: float, y0: float, x1: float, y1: float) -> bool:
    """Recorre las casillas entre dos puntos; la de salida no cuenta."""
    columna = int(x0)
    fila = int(y0)
    dx = x1 - x0
    dy = y1 - y0
    casillas = abs(int(x1) - columna) + abs(int(y1) - fila)
    i = fila * ANCHO + columna
    if dx > 0:
        salto_x, cada_x = 1, 1 / dx
        falta_x = (columna + 1 - x0) * cada_x
    elif dx < 0:
        salto_x, cada_x = -1, -1 / dx
        falta_x = (x0 - columna) * cada_x
    else:
        salto_x, cada_x, falta_x = 0, 0, _NUNCA
    if dy > 0:
        salto_y, cada_y = ANCHO, 1 / dy
        falta_y = (fila + 1 - y0) * cada_y
    elif dy < 0:
        salto_y, cada_y = -ANCHO, -1 / dy
        falta_y = (y0 - fila) * cada_y
    else:
        salto_y, cada_y, falta_y = 0, 0, _NUNCA
    for _ in range(casillas):
        if falta_x < falta_y:
            falta_x += cada_x
            i += salto_x
        else:
            falta_y += cada_y
            i += salto_y
        if estorbos[i]:
            return False
    return True
