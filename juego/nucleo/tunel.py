"""El hueco del piso de la celda y las casillas cavadas bajo tierra."""
from juego.datos.mapa_patio4 import ALTO, ANCHO, HUECO, ROCAS
from juego.nucleo.mapa import TOTAL
from juego.nucleo.reglas import GOLPES_HUECO


def es_roca(x: int, y: int) -> bool:
    return (x, y) in ROCAS


def es_borde(x: int, y: int) -> bool:
    return x <= 0 or y <= 0 or x >= ANCHO - 1 or y >= ALTO - 1


class Tunel:
    def __init__(self):
        self.golpes = 0
        self.tapado = False
        self.cavadas = []
        self.libre = bytearray(TOTAL)       # misma forma que Mapa.libre, para caminar por dentro

    @property
    def abierto(self) -> bool:
        return self.golpes >= GOLPES_HUECO

    @property
    def a_la_vista(self) -> bool:
        """Un guardia que revise la celda notaría el hueco."""
        return self.golpes > 0 and not self.tapado

    def es_cavada(self, x: int, y: int) -> bool:
        return 0 <= x < ANCHO and 0 <= y < ALTO and self.libre[y * ANCHO + x] == 1

    def golpear(self):
        if self.abierto:
            return
        self.golpes += 1
        if self.abierto:
            self.cavar(HUECO[0], HUECO[1])

    def cavar(self, x: int, y: int):
        if not self.es_cavada(x, y):
            self.cavadas.append((x, y))
            self.libre[y * ANCHO + x] = 1

    def poner(self, golpes: int, tapado: bool, cavadas: list):
        """Lo deja exactamente así."""
        self.rellenar()
        for x, y in cavadas:
            self.cavar(x, y)
        self.golpes = golpes
        self.tapado = tapado

    def rellenar(self):
        self.golpes = 0
        self.tapado = False
        self.cavadas = []
        self.libre = bytearray(TOTAL)
