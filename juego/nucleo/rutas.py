"""Campos de dirección: para un destino, hacia dónde caminar desde cada casilla.

Se calculan con una búsqueda en anchura repartida entre cuadros y se guardan, porque los
destinos de la rutina siempre son los mismos. El de cada persecución se rehace sin parar.
Cada casilla vale 0 (sin ruta), 1 + dirección (0 abajo, 1 izquierda, 2 derecha, 3 arriba) o LLEGO.
"""
from array import array

from juego.datos.mapa_patio4 import ANCHO
from juego.nucleo.mapa import PASO_PERSONAL, TOTAL
from juego.nucleo.reglas import CASILLAS_POR_CUADRO

LLEGO = 5
SALTO = (0, ANCHO, -1, 1, -ANCHO)       # de una casilla a la siguiente, según el valor del campo


class _Busqueda:
    """Una búsqueda en anchura que se puede pausar. El borde del mapa nunca es paso libre."""

    def __init__(self):
        self.cola = array('H', [0] * TOTAL)
        self.primero = 0
        self.ultimo = 0
        self.campo = None
        self.paso = None

    def empezar(self, paso, destino: int, campo):
        self.paso = paso
        self.campo = campo
        campo[destino] = LLEGO
        self.cola[0] = destino
        self.primero = 0
        self.ultimo = 1

    @property
    def activa(self) -> bool:
        return self.campo is not None

    def avanzar(self, presupuesto: int) -> int:
        """Expande hasta `presupuesto` casillas y devuelve cuántas gastó."""
        cola = self.cola
        campo = self.campo
        paso = self.paso
        ultimo = self.ultimo
        inicio = self.primero
        fin = inicio + presupuesto
        i = inicio
        while i < fin and i < ultimo:
            aqui = cola[i]
            i += 1
            vecina = aqui + ANCHO
            if paso[vecina] and not campo[vecina]:
                campo[vecina] = 4
                cola[ultimo] = vecina
                ultimo += 1
            vecina = aqui - ANCHO
            if paso[vecina] and not campo[vecina]:
                campo[vecina] = 1
                cola[ultimo] = vecina
                ultimo += 1
            vecina = aqui - 1
            if paso[vecina] and not campo[vecina]:
                campo[vecina] = 3
                cola[ultimo] = vecina
                ultimo += 1
            vecina = aqui + 1
            if paso[vecina] and not campo[vecina]:
                campo[vecina] = 2
                cola[ultimo] = vecina
                ultimo += 1
        self.primero = i
        self.ultimo = ultimo
        if i >= ultimo:
            self.campo = None
        return i - inicio


class _Persecucion:
    """El campo hacia donde creen que está un jugador; el anterior sirve mientras se calcula el nuevo."""

    def __init__(self):
        self.campo = None
        self._busqueda = _Busqueda()
        self._destino = -1
        self._destino_nuevo = -1
        self._siguiente = None

    @property
    def activa(self) -> bool:
        return self._destino_nuevo >= 0

    def apuntar(self, destino: int):
        self._destino_nuevo = destino

    def terminar(self):
        self.campo = None
        self._busqueda.campo = None
        self._siguiente = None
        self._destino = self._destino_nuevo = -1

    def procesar(self, paso_guardias, presupuesto: int) -> int:
        busqueda = self._busqueda
        if not busqueda.activa:
            if self._destino_nuevo == self._destino:
                return 0
            self._destino = self._destino_nuevo
            self._siguiente = bytearray(TOTAL)
            busqueda.empezar(paso_guardias, self._destino, self._siguiente)
        gastadas = busqueda.avanzar(presupuesto)
        if not busqueda.activa:
            self.campo = self._siguiente
        return gastadas


class Rutas:
    def __init__(self):
        self.casillas_gastadas = 0          # en el último cuadro, para las pruebas
        self._campos = {}
        self._pendientes = []
        self._rutina = _Busqueda()
        self._persecuciones = [_Persecucion()]      # una por jugador; las demás se crean al necesitarlas
        self._siguiente_rutina = None

    def campo(self, destino: int):
        """El campo hacia `destino`, o None mientras se calcula."""
        campo = self._campos.get(destino)
        if campo is None and destino not in self._pendientes:
            self._pendientes.append(destino)
        return campo

    @property
    def campo_persecucion(self):
        return self.campo_hacia(0)

    def campo_hacia(self, i: int):
        """El campo hacia el rastro del jugador `i`, o None."""
        return self._persecuciones[i].campo if i < len(self._persecuciones) else None

    def perseguir(self, destino: int, i: int = 0):
        while i >= len(self._persecuciones):
            self._persecuciones.append(_Persecucion())
        self._persecuciones[i].apuntar(destino)

    def dejar_de_perseguir(self, i: int = 0):
        if i < len(self._persecuciones):
            self._persecuciones[i].terminar()

    def procesar(self, paso_guardias):
        """Avanza las búsquedas pendientes sin pasarse del presupuesto del cuadro."""
        gastadas = 0
        activas = 0
        for persecucion in self._persecuciones:
            if persecucion.activa:
                activas += 1
        for persecucion in self._persecuciones:
            if persecucion.activa:
                gastadas += persecucion.procesar(paso_guardias, CASILLAS_POR_CUADRO // activas)
        if self._pendientes and gastadas < CASILLAS_POR_CUADRO:
            gastadas += self._procesar_rutina(CASILLAS_POR_CUADRO - gastadas)
        self.casillas_gastadas = gastadas

    def _procesar_rutina(self, presupuesto: int) -> int:
        busqueda = self._rutina
        destino = self._pendientes[0]
        if not busqueda.activa:
            self._siguiente_rutina = bytearray(TOTAL)
            busqueda.empezar(PASO_PERSONAL, destino, self._siguiente_rutina)
        gastadas = busqueda.avanzar(presupuesto)
        if not busqueda.activa:
            self._campos[destino] = self._siguiente_rutina
            self._pendientes.pop(0)
        return gastadas
