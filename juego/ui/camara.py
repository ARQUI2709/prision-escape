"""Qué parte del mundo se ve. Todo en píxeles físicos de la pantalla."""
from math import exp

from juego.ui.fondo import ALTO_FONDO, ANCHO_FONDO, LADO, MARGEN

CASILLAS_VERTICAL = 12      # casillas en el lado corto con el teléfono parado
CASILLAS_HORIZONTAL = 10
ALTURA_VERTICAL = 0.43      # el jugador queda un poco arriba y deja sitio a los pulgares
ALTURA_HORIZONTAL = 0.55    # y un poco abajo de la boleta
RAPIDEZ = 7.0
SALTO = 7                   # casillas: más lejos que esto no se desliza, aparece


class Camara:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.ancho = 1
        self.alto = 1
        self.escala = 1
        self.lado = LADO
        self.altura = 0.5
        self.lista = False      # falso hasta el primer encuadre

    def redimensionar(self, ancho: int, alto: int):
        vertical = alto >= ancho
        casillas = CASILLAS_VERTICAL if vertical else CASILLAS_HORIZONTAL
        self.ancho = ancho
        self.alto = alto
        self.escala = max(1, int(min(ancho, alto) / (casillas * LADO) + 0.5))
        self.lado = self.escala * LADO
        self.altura = ALTURA_VERTICAL if vertical else ALTURA_HORIZONTAL
        self.lista = False

    def _limitar(self, valor: float, visible: int, total: int) -> float:
        if visible >= total:
            return (total - visible) / 2
        return max(0.0, min(valor, float(total - visible)))

    def seguir(self, x: float, y: float, dt: float):
        lado = self.lado
        meta_x = self._limitar((x + MARGEN) * lado - self.ancho / 2, self.ancho, ANCHO_FONDO * self.escala)
        meta_y = self._limitar((y + MARGEN) * lado - self.alto * self.altura, self.alto, ALTO_FONDO * self.escala)
        falta_x, falta_y = meta_x - self.x, meta_y - self.y
        if not self.lista or abs(falta_x) + abs(falta_y) > SALTO * lado:
            self.x, self.y, self.lista = meta_x, meta_y, True
            return
        parte = 1 - exp(-RAPIDEZ * dt)
        self.x += falta_x * parte
        self.y += falta_y * parte
