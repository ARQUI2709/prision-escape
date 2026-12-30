"""Bolso y escondite: una lista corta de [id_objeto, usos_restantes]."""
from juego.datos.objetos import OBJETOS


class Inventario:
    def __init__(self, capacidad: int):
        self.capacidad = capacidad
        self.casillas = []

    @property
    def lleno(self) -> bool:
        return len(self.casillas) >= self.capacidad

    def valida(self, i) -> bool:
        """True si `i` es el número de una casilla ocupada."""
        return isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(self.casillas)

    def tiene(self, id_objeto: str) -> bool:
        return self.buscar(id_objeto) >= 0

    def buscar(self, id_objeto: str) -> int:
        for i, casilla in enumerate(self.casillas):
            if casilla[0] == id_objeto:
                return i
        return -1

    def agregar(self, id_objeto: str) -> bool:
        return self.recibir([id_objeto, OBJETOS[id_objeto]['usos']])

    def recibir(self, casilla: list) -> bool:
        if self.lleno:
            return False
        self.casillas.append(casilla)
        return True

    def tomar(self, i: int) -> list:
        return self.casillas.pop(i)

    def quitar(self, id_objeto: str) -> bool:
        i = self.buscar(id_objeto)
        if i < 0:
            return False
        self.casillas.pop(i)
        return True

    def gastar_uso(self, id_objeto: str) -> bool:
        """Gasta un uso del más gastado. Devuelve True si con eso se acabó y desapareció."""
        elegido = -1
        for i, casilla in enumerate(self.casillas):
            if casilla[0] == id_objeto and (elegido < 0 or casilla[1] < self.casillas[elegido][1]):
                elegido = i
        if elegido < 0:
            return False
        self.casillas[elegido][1] -= 1
        if self.casillas[elegido][1] > 0:
            return False
        self.casillas.pop(elegido)
        return True

    def decomisar(self) -> list:
        """Quita todo lo prohibido y devuelve sus ids."""
        perdidos = [casilla[0] for casilla in self.casillas if OBJETOS[casilla[0]]['prohibido']]
        self.casillas = [casilla for casilla in self.casillas if not OBJETOS[casilla[0]]['prohibido']]
        return perdidos
