"""El preso que controla la persona: camina con joystick, choca por ejes y se acomoda en las esquinas."""
from math import sqrt

from juego.datos.mapa_patio4 import ANCHO, INICIOS
from juego.datos.textos import NOMBRE_SOLO
from juego.nucleo.movimiento import MEDIO_CUERPO, direccion, mover_en_x, mover_en_y
from juego.nucleo.personaje import Personaje
from juego.nucleo.reglas import PASOS_POR_CASILLA, ZONA_MUERTA

SUPERFICIE = 0
TUNEL = 1

_CABE = 0.5 - MEDIO_CUERPO          # desvío máximo del centro con el que ya pasa por un hueco de 1
_ALCANCE_ESQUINA = 0.85             # desvío máximo desde el que lo acomodamos
_EMPUJE_LATERAL = 0.45              # más joystick de lado que esto y manda la persona
_QUIETO = 0.0005


class Jugador(Personaje):
    """El cuerpo del preso y lo que los demás ven de él."""

    def __init__(self, i: int = 0, nombre: str = NOMBRE_SOLO):
        Personaje.__init__(self, INICIOS[i][0] + 0.5, INICIOS[i][1] + 0.5)
        self.capa = SUPERFICIE
        self.i = i                  # su puesto en la partida, de 0 a 3
        self.nombre = nombre
        self.estado = 'jugando'
        self.durmiendo = False      # acostado, esperando a los demás
        self.accion = ''            # id de lo que está haciendo
        self.muneco = False         # hay un muñeco en su cama

    def ir_a_celda(self):
        self.capa = SUPERFICIE
        self.colocar(INICIOS[self.i][0] + 0.5, INICIOS[self.i][1] + 0.5)

    def caminar(self, libre, mx: float, my: float, distancia_maxima: float) -> float:
        """Mueve según el joystick y devuelve la distancia que de verdad avanzó."""
        fuerza = sqrt(mx * mx + my * my)
        if fuerza < ZONA_MUERTA:
            self.moviendo = False
            return 0.0
        self._mirar(mx, my)
        distancia = distancia_maxima * min(1.0, fuerza)
        dx = mx / fuerza * distancia
        dy = my / fuerza * distancia
        x0 = self.x
        y0 = self.y
        if dx:
            self.x = mover_en_x(libre, x0, y0, dx)
        if dy:
            self.y = mover_en_y(libre, self.x, y0, dy)
        if abs(self.x - x0) < _QUIETO and abs(my) <= abs(mx) * _EMPUJE_LATERAL:
            self.y = self._acomodar(libre, self.y, int(self.x) + (1 if mx > 0 else -1), True, distancia)
        elif abs(self.y - y0) < _QUIETO and abs(mx) <= abs(my) * _EMPUJE_LATERAL:
            self.x = self._acomodar(libre, self.x, int(self.y) + (1 if my > 0 else -1), False, distancia)
        dx = self.x - x0
        dy = self.y - y0
        avance = sqrt(dx * dx + dy * dy)
        self.moviendo = avance > _QUIETO
        self.paso += avance * PASOS_POR_CASILLA
        return avance

    def _mirar(self, mx: float, my: float):
        """Mira al eje dominante; en diagonal conserva el que tenía para no parpadear."""
        horizontal = self.dir == 1 or self.dir == 2
        ventaja = 1.25
        if horizontal and abs(mx) * ventaja >= abs(my) and mx:
            self.dir = 2 if mx > 0 else 1
        elif not horizontal and abs(my) * ventaja >= abs(mx) and my:
            self.dir = 0 if my > 0 else 3
        else:
            self.dir = direccion(mx, my)

    def _acomodar(self, libre, lado: float, siguiente: int, horizontal: bool, distancia: float) -> float:
        """Choca de frente pero hay un hueco al lado: se desliza hacia el centro de ese hueco.

        `lado` es la coordenada perpendicular al avance y `siguiente` la fila o columna de enfrente.
        """
        carril = int(lado)
        aqui = int(self.x) if horizontal else int(self.y)
        if not _hay_paso(libre, siguiente, carril, horizontal):
            carril += 1 if lado - carril > 0.5 else -1
            if not (_hay_paso(libre, siguiente, carril, horizontal) and _hay_paso(libre, aqui, carril, horizontal)):
                return lado
        desvio = carril + 0.5 - lado
        if abs(desvio) <= _CABE or abs(desvio) > _ALCANCE_ESQUINA:
            return lado
        paso = min(distancia, abs(desvio))
        return lado + (paso if desvio > 0 else -paso)


def _hay_paso(libre, avance: int, carril: int, horizontal: bool) -> bool:
    if horizontal:
        return libre[carril * ANCHO + avance] == 1
    return libre[avance * ANCHO + carril] == 1
