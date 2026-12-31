"""Los otros presos: cada uno va a su puesto según el momento del día."""
from juego.datos.mapa_patio4 import ANCHO, CHAZA, PRESOS, PUNTOS_LIBRE, PUNTOS_PATIO, TENDERO
from juego.nucleo.movimiento import direccion
from juego.nucleo.personaje import Personaje
from juego.nucleo.reglas import ACTIVIDADES_TIENDA

_VELOCIDADES = (2.7, 3.0, 3.3, 2.9, 3.1, 2.8, 3.2)
_PUESTO_FIJO = {'conteo': 'conteo', 'comida': 'comedor', 'trabajo': 'taller', 'noche': 'celda'}
_SEGUNDOS_CHARLA = 2.5
_FILA_PASILLO = 13          # en el conteo miran al centro del pasillo
_FILA_MESAS = 25            # mesas del comedor y bancos del taller


class Preso(Personaje):
    def __init__(self, datos: dict, velocidad: float):
        Personaje.__init__(self, datos['celda'][0] + 0.5, datos['celda'][1] + 0.5)
        self.id = datos['id']
        self.nombre = datos['nombre']
        self.velocidad = velocidad
        self.destino = datos['celda']
        self.espera = 0.0
        self.pasea = False
        self._datos = datos

    def ir_a_celda(self):
        """Lo deja de una vez en su celda (se usa al saltar la noche)."""
        self.destino = self._datos['celda']
        self.colocar(self.destino[0] + 0.5, self.destino[1] + 0.5)

    def cambiar_momento(self, momento: str, ocupados: list, azar):
        """Nuevo destino. Sale con un retraso al azar para que no caminen todos a la vez."""
        atiende = self.id == TENDERO and momento in ACTIVIDADES_TIENDA
        self.pasea = momento not in _PUESTO_FIJO and not atiende
        self.espera = azar.decimal(0.2, 2.5)
        if atiende:
            self.destino = CHAZA
        elif self.pasea:
            self._pasear(momento, ocupados, azar)
        else:
            self.destino = self._datos[_PUESTO_FIJO[momento]]

    def _pasear(self, momento: str, ocupados: list, azar):
        puntos = PUNTOS_PATIO if momento == 'patio' else PUNTOS_LIBRE
        self.destino = azar.elegir([punto for punto in puntos if punto not in ocupados])

    def actualizar(self, dt: float, momento: str, presos: list, rutas, azar):
        if self.espera > 0:
            self.espera -= dt
            self.moviendo = False
            if self.espera <= 0 and self.pasea and self._en_destino():
                self._pasear(momento, [otro.destino for otro in presos], azar)
            return
        campo = rutas.campo(self.destino[1] * ANCHO + self.destino[0])
        if campo is None:
            self.moviendo = False
        elif self.seguir(campo, self.velocidad * dt) and self.pasea:
            self.espera = azar.decimal(6, 16)
        elif not self.moviendo and self._en_destino():
            self._acomodarse()

    def atender(self, jugador):
        """Se detiene un momento y mira a quien le habla."""
        self.espera = max(self.espera, _SEGUNDOS_CHARLA)
        self.moviendo = False
        self.dir = direccion(jugador.x - self.x, jugador.y - self.y)

    def _en_destino(self) -> bool:
        return int(self.x) == self.destino[0] and int(self.y) == self.destino[1]

    def _acomodarse(self):
        """Mira hacia donde tiene sentido: el centro del pasillo o la mesa."""
        fila = self.destino[1]
        if self.destino == CHAZA:
            self.dir = 0
        elif self.destino == self._datos['conteo']:
            self.dir = 0 if fila < _FILA_PASILLO else 3
        elif self.destino != self._datos['celda']:
            self.dir = 0 if fila < _FILA_MESAS else 3
        else:
            self.dir = 0

    def a_dict(self) -> dict:
        return {'x': self.x, 'y': self.y, 'dir': self.dir}


def hay_tendero(presos: list) -> bool:
    """¿Ya está detrás del mostrador quien atiende la chaza?"""
    for preso in presos:
        if preso.id == TENDERO:
            return (int(preso.x), int(preso.y)) == CHAZA
    return False


def crear_presos() -> list:
    return [Preso(datos, _VELOCIDADES[i % len(_VELOCIDADES)]) for i, datos in enumerate(PRESOS)]


def repartir(presos: list, momento: str, azar):
    """Da destino a todos sin repetir sitio."""
    ocupados = []
    for preso in presos:
        preso.cambiar_momento(momento, ocupados, azar)
        ocupados.append(preso.destino)
