"""Qué hay cada día en los contenedores y en la chaza de Doña Chela."""
from juego.datos.objetos import ARTICULOS_TIENDA, BOTIN, OBJETOS
from juego.nucleo.mapa import LISTA_CONTENEDORES

ARTICULO_FIJO = 'cinta'
# Ordenados: MicroPython no conserva el orden de los diccionarios
ARTICULOS = sorted([i for i in OBJETOS if OBJETOS[i]['precio'] > 0 and i != ARTICULO_FIJO])


def nombre_mazo(letra: str, zona: str) -> str:
    return 'caneca' if letra == 'r' else zona


class Botin:
    """Reparte cada lugar como un mazo barajado que no repite hasta agotarse."""

    def __init__(self, azar):
        self._azar = azar
        self.mazos = {nombre: [] for nombre in BOTIN}
        self.contenidos = []            # un id por contenedor, en el orden de LISTA_CONTENEDORES
        self.tienda = []

    def renovar(self):
        self.contenidos = [self._robar(nombre_mazo(letra, zona)) for _, letra, zona in LISTA_CONTENEDORES]
        articulos = self._azar.barajar(list(ARTICULOS))
        self.tienda = [ARTICULO_FIJO] + articulos[:ARTICULOS_TIENDA]

    def contenido(self, i: int) -> str:
        """El objeto del contenedor que está en la casilla `i`."""
        for numero, contenedor in enumerate(LISTA_CONTENEDORES):
            if contenedor[0] == i:
                return self.contenidos[numero]
        return ''

    def _robar(self, nombre: str) -> str:
        mazo = self.mazos[nombre]
        if not mazo:
            mazo = self._azar.barajar(list(BOTIN[nombre]))
            self.mazos[nombre] = mazo
        return mazo.pop()
