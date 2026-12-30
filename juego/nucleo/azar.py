"""Azar propio con semilla: igual en todas partes y se puede guardar."""

_MODULO = 2147483647


class Azar:
    def __init__(self, semilla: int):
        self.estado = int(semilla) % (_MODULO - 1) + 1
        for _ in range(3):          # semillas vecinas empiezan muy parecidas
            self._avanzar()

    @staticmethod
    def desde_estado(estado: int):
        azar = Azar(0)
        azar.estado = estado
        return azar

    @staticmethod
    def estado_valido(estado) -> bool:
        return 0 < estado < _MODULO

    def _avanzar(self) -> int:
        self.estado = self.estado * 48271 % _MODULO
        return self.estado

    def decimal(self, minimo: float, maximo: float) -> float:
        return minimo + (maximo - minimo) * self._avanzar() / _MODULO

    def entero(self, cuantos: int) -> int:
        """Entero de 0 a cuantos - 1."""
        return (self._avanzar() >> 4) % cuantos

    def elegir(self, opciones):
        return opciones[self.entero(len(opciones))]

    def barajar(self, lista: list) -> list:
        for i in range(len(lista) - 1, 0, -1):
            j = self.entero(i + 1)
            lista[i], lista[j] = lista[j], lista[i]
        return lista
