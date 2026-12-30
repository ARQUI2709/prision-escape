"""Lo común a todo el que camina: posición, dirección, pasos y seguir un campo de rutas."""
from math import sqrt

from juego.datos.mapa_patio4 import ANCHO
from juego.nucleo.movimiento import direccion
from juego.nucleo.reglas import PASOS_POR_CASILLA
from juego.nucleo.rutas import LLEGO, SALTO


class Personaje:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.dir = 0
        self.moviendo = False
        self.paso = 0.0
        self._tramo = -1            # casilla hacia cuyo centro va caminando
        self._campo = None

    def colocar(self, x: float, y: float):
        self.x = x
        self.y = y
        self.moviendo = False
        self.soltar_ruta()

    def soltar_ruta(self):
        self._tramo = -1
        self._campo = None

    def seguir(self, campo, distancia: float) -> bool:
        """Camina de centro en centro por el campo. Devuelve True si ya está en el destino."""
        if campo is not self._campo:
            self._campo = campo
            self._tramo = -1
        while True:
            if self._tramo < 0:
                aqui = int(self.y) * ANCHO + int(self.x)
                self._tramo = siguiente_casilla(campo, aqui)
                if self._tramo < 0:
                    self.moviendo = False
                    return False
            dx = self._tramo % ANCHO + 0.5 - self.x
            dy = self._tramo // ANCHO + 0.5 - self.y
            falta = sqrt(dx * dx + dy * dy)
            if falta > distancia:
                self.dir = direccion(dx, dy)
                self.x += dx * distancia / falta
                self.y += dy * distancia / falta
                self.paso += distancia * PASOS_POR_CASILLA
                self.moviendo = True
                return False
            self.x += dx
            self.y += dy
            self.paso += falta * PASOS_POR_CASILLA
            distancia -= falta
            llego = campo[self._tramo] == LLEGO
            self._tramo = -1
            if llego:
                self.moviendo = False
                return True


def siguiente_casilla(campo, aqui: int) -> int:
    """La casilla que sigue en el campo; -1 si no hay ruta desde aquí."""
    valor = campo[aqui]
    if valor == LLEGO:
        return aqui
    if valor:
        return aqui + SALTO[valor]
    for salto in (ANCHO, -ANCHO, -1, 1):        # sentado en una banca o parado en un corte
        if campo[aqui + salto]:
            return aqui + salto
    return -1
