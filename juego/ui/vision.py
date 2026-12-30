"""Conos de visión de los guardias, recortados por los muros."""
from math import cos, pi, sin

from juego.datos.mapa_patio4 import ALTO, ANCHO

MEDIO_ANGULO = 50 * pi / 180
RAYOS = 13
CUADROS_EN_CACHE = 3
TOTAL = ANCHO * ALTO


def lanzar_rayo(opaco, x: float, y: float, dx: float, dy: float, alcance: float) -> float:
    """Distancia libre desde (x, y) hasta el primer obstáculo, casilla por casilla."""
    columna, fila = int(x), int(y)
    ancho_x = abs(1 / dx) if dx else 1e9
    alto_y = abs(1 / dy) if dy else 1e9
    if dx > 0:
        paso_x, t_x = 1, (columna + 1 - x) * ancho_x
    else:
        paso_x, t_x = -1, (x - columna) * ancho_x
    if dy > 0:
        paso_y, t_y = ANCHO, (fila + 1 - y) * alto_y
    else:
        paso_y, t_y = -ANCHO, (y - fila) * alto_y
    i = fila * ANCHO + columna
    while True:
        if t_x < t_y:
            distancia = t_x
            t_x += ancho_x
            i += paso_x
        else:
            distancia = t_y
            t_y += alto_y
            i += paso_y
        if distancia >= alcance:
            return alcance
        if not 0 <= i < TOTAL or opaco[i]:
            return distancia


class Cono:
    """Contorno del campo de visión de un guardia, relativo a su posición."""

    def __init__(self, turno: int):
        self.edad = turno       # turnos distintos: no se recalculan todos en el mismo cuadro
        self.puntos = [0.0] * (RAYOS * 2)
        self.calculado = False

    def actualizar(self, guardia, opaco):
        self.edad += 1
        if self.calculado and self.edad % CUADROS_EN_CACHE:
            return
        self.calculado = True
        puntos = self.puntos
        angulo = guardia.angulo - MEDIO_ANGULO
        salto = 2 * MEDIO_ANGULO / (RAYOS - 1)
        x, y, alcance = guardia.x, guardia.y, guardia.rango
        for i in range(0, RAYOS * 2, 2):
            dx, dy = cos(angulo), sin(angulo)
            distancia = lanzar_rayo(opaco, x, y, dx, dy, alcance)
            puntos[i] = dx * distancia
            puntos[i + 1] = dy * distancia
            angulo += salto
