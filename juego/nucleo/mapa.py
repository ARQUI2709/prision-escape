"""La cárcel como cuadrícula: qué se puede pisar, qué tapa la vista y qué zona es cada casilla."""
from juego.datos.mapa_patio4 import (
    ALTO, ANCHO, CONTENEDORES, ESCONDITE, FILAS, LITERAS, SOLIDOS, TAPAN_VISTA, ZONAS,
)
from juego.nucleo.movimiento import MEDIO_CUERPO

TOTAL = ANCHO * ALTO
PUERTAS = 'DPG'
ZONAS_AJENAS = ('celda_ajena',)


def _marcar(caracteres: str) -> bytearray:
    """1 en cada casilla cuyo dibujo está en `caracteres`."""
    marcas = bytearray(TOTAL)
    i = 0
    for fila in FILAS:
        for letra in fila:
            if letra in caracteres:
                marcas[i] = 1
            i += 1
    return marcas


def _invertir(marcas) -> bytearray:
    return bytearray([0 if marca else 1 for marca in marcas])


def _calcular_zonas():
    nombres = ['tierra', 'afuera']
    zonas = bytearray(_marcar('~'))         # 0 = tierra, 1 = afuera
    for nombre, x0, y0, x1, y1 in reversed(ZONAS):      # al revés: gana la primera
        if nombre not in nombres:
            nombres.append(nombre)
        numero = nombres.index(nombre)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                zonas[y * ANCHO + x] = numero
    return nombres, zonas


def _buscar_puertas() -> list:
    return [(x, y, letra) for y, fila in enumerate(FILAS) for x, letra in enumerate(fila) if letra in PUERTAS]


def _buscar_contenedores() -> list:
    """Casillas esculcables como (índice, letra, zona). El cajón propio no cuenta."""
    lista = []
    for y, fila in enumerate(FILAS):
        for x, letra in enumerate(fila):
            if letra in CONTENEDORES and (x, y) != ESCONDITE:
                i = y * ANCHO + x
                lista.append((i, letra, NOMBRES[ZONA_DE[i]]))
    return lista


NOMBRES, ZONA_DE = _calcular_zonas()
LISTA_PUERTAS = _buscar_puertas()
LISTA_CONTENEDORES = _buscar_contenedores()
MUROS = _marcar(TAPAN_VISTA)
SOLIDO = _marcar(SOLIDOS)
MALLA = _marcar('=')
AFUERA = _marcar('~')
# Presos y guardias abren cualquier puerta, pero nunca salen de la cárcel
PASO_PERSONAL = _invertir(_marcar(SOLIDOS + '~'))


def dentro(x, y) -> bool:
    return 0 <= x < ANCHO and 0 <= y < ALTO


class Mapa:
    """Lo que cambia de la cárcel.

    `cuerpos` son las posiciones de los jugadores, una tras otra: x, y, x, y… Nada se cierra encima de ellos.
    """

    def __init__(self):
        self.puertas = LISTA_PUERTAS
        self.cortes = []                            # (x, y) de las mallas cortadas
        self.forzadas = []                          # (x, y) de las puertas abiertas con ganzúa
        self.por_reparar = False
        self.segunda_litera = False
        self.libre = _invertir(SOLIDO)              # dónde cabe el jugador
        self.tapa_vista = bytearray(MUROS)
        self.paso_guardias = bytearray(PASO_PERSONAL)   # en persecución cruzan los cortes
        self.estorba_guardias = _invertir(PASO_PERSONAL)
        self._abierta = bytearray(TOTAL)
        self._esculcado = bytearray(TOTAL)
        self._por_cerrar = []
        self.poner_puertas(True)

    # --- consulta ---
    def caracter(self, x: int, y: int) -> str:
        if self.segunda_litera and x == LITERAS[1][0] and 0 <= y - LITERAS[1][1] <= 1:
            return 'c' if y == LITERAS[1][1] else 'C'
        return FILAS[y][x] if dentro(x, y) else '~'

    def zona(self, x, y) -> str:
        return NOMBRES[ZONA_DE[int(y) * ANCHO + int(x)]] if dentro(x, y) else 'afuera'

    def puerta_abierta(self, x: int, y: int) -> bool:
        return dentro(x, y) and self._abierta[y * ANCHO + x] == 1

    def malla_cortada(self, x: int, y: int) -> bool:
        return (x, y) in self.cortes

    def esculcado(self, x: int, y: int) -> bool:
        return dentro(x, y) and self._esculcado[y * ANCHO + x] == 1

    # --- puertas ---
    def poner_puertas(self, de_dia: bool, *cuerpos):
        """Deja cada puerta como toca a esta hora. Si alguien estorba, espera a que salga."""
        self._por_cerrar = []
        for puerta in self.puertas:
            px, py, tipo = puerta
            i = py * ANCHO + px
            if (de_dia and tipo != 'G') or (px, py) in self.forzadas:
                self._abrir(i)
            elif self._abierta[i] and _la_pisan(px, py, cuerpos):
                self._por_cerrar.append(puerta)
            else:
                self._cerrar(i)

    def forzar_puerta(self, x: int, y: int):
        if (x, y) not in self.forzadas:
            self.forzadas.append((x, y))
        self._abrir(y * ANCHO + x)

    @property
    def abiertas(self) -> int:
        """Las puertas abiertas en un solo número: el bit n es la puerta n."""
        suma = 0
        for n, puerta in enumerate(self.puertas):
            if self._abierta[puerta[1] * ANCHO + puerta[0]]:
                suma |= 1 << n
        return suma

    @abiertas.setter
    def abiertas(self, suma: int):
        for n, puerta in enumerate(self.puertas):
            i = puerta[1] * ANCHO + puerta[0]
            if suma >> n & 1:
                self._abrir(i)
            else:
                self._cerrar(i)

    def esta_libre(self, x, y) -> bool:
        return self.libre[int(y) * ANCHO + int(x)] == 1

    def _abrir(self, i: int):
        self._abierta[i] = 1
        self.libre[i] = 1
        self.tapa_vista[i] = 0

    def _cerrar(self, i: int):
        self._abierta[i] = 0
        self.libre[i] = 0
        self.tapa_vista[i] = 1

    def terminar_pendientes(self, *cuerpos):
        """Cierra puertas y repara mallas que esperaban a que se quitaran de encima."""
        for puerta in list(self._por_cerrar):
            if not _la_pisan(puerta[0], puerta[1], cuerpos):
                self._cerrar(puerta[1] * ANCHO + puerta[0])
                self._por_cerrar.remove(puerta)
        if self.por_reparar:
            self.reparar_malla(*cuerpos)

    @property
    def hay_pendientes(self) -> bool:
        return self.por_reparar or len(self._por_cerrar) > 0

    # --- malla ---
    def cortar(self, x: int, y: int):
        if (x, y) not in self.cortes:
            self.cortes.append((x, y))
        self._poner_paso(y * ANCHO + x, True)

    def reparar_malla(self, *cuerpos):
        quedan = []
        for corte in self.cortes:
            if _la_pisan(corte[0], corte[1], cuerpos):
                quedan.append(corte)
            else:
                self._poner_paso(corte[1] * ANCHO + corte[0], False)
        self.cortes = quedan
        self.por_reparar = len(quedan) > 0

    def _poner_paso(self, i: int, hay_paso: bool):
        """Abre o cierra una casilla para todos: jugadores y guardias en persecución."""
        self.libre[i] = self.paso_guardias[i] = 1 if hay_paso else 0
        self.estorba_guardias[i] = 0 if hay_paso else 1

    # --- segunda litera ---
    def poner_litera(self, hay: bool):
        """La de los jugadores 3 y 4: es sólida y ocupa dos casillas de la celda."""
        self.segunda_litera = hay
        x, y = LITERAS[1]
        self._poner_paso(y * ANCHO + x, not hay)
        self._poner_paso((y + 1) * ANCHO + x, not hay)

    def pisa_litera(self, x: float, y: float) -> bool:
        cabecera = LITERAS[1]
        return self.segunda_litera and (_pisa(cabecera[0], cabecera[1], x, y) or _pisa(cabecera[0], cabecera[1] + 1, x, y))

    # --- contenedores ---
    def marcar_esculcado(self, i: int):
        self._esculcado[i] = 1

    def renovar_contenedores(self):
        self._esculcado = bytearray(TOTAL)

    def lista_esculcados(self) -> list:
        return [i for i, _, _ in LISTA_CONTENEDORES if self._esculcado[i]]


def _la_pisan(px: int, py: int, cuerpos) -> bool:
    for n in range(0, len(cuerpos), 2):
        if _pisa(px, py, cuerpos[n], cuerpos[n + 1]):
            return True
    return False


def _pisa(px: int, py: int, x: float, y: float) -> bool:
    return (px - MEDIO_CUERPO < x < px + 1 + MEDIO_CUERPO
            and py - MEDIO_CUERPO < y < py + 1 + MEDIO_CUERPO)
