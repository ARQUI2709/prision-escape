"""Guardias: patrullan, miran a los lados, sospechan, corretean y buscan."""
from math import atan2, cos, pi, sin, sqrt

from juego.datos.mapa_patio4 import ANCHO, GUARDIAS, JUGADORES_MAXIMOS
from juego.nucleo.movimiento import direccion, linea_despejada, mover_en_x, mover_en_y
from juego.nucleo.personaje import Personaje
from juego.nucleo.reglas import (
    DISTANCIA_CERCA, MEDIO_ANGULO, PASOS_POR_CASILLA, PAUSA_PATRULLA, RANGO_DIA, SEGUNDOS_CURIOSIDAD,
    SEGUNDOS_REACCION, VELOCIDAD_PATRULLA, VELOCIDAD_PERSECUCION,
)

PATRULLA = 'patrulla'
BUSCA = 'busca'
PERSIGUE = 'persigue'
ESTADOS = (PATRULLA, BUSCA, PERSIGUE)
TODOS = (1 << JUGADORES_MAXIMOS) - 1     # los bits de todos los jugadores

_COSENO_VISION = cos(MEDIO_ANGULO * pi / 180)
_CERCA2 = DISTANCIA_CERCA * DISTANCIA_CERCA
_GIRO_PATRULLA = 5.0            # radianes por segundo
_GIRO_PERSECUCION = 11.0
_BARRIDO = 1.0                  # cuánto gira a cada lado al detenerse
_ATASCO = 0.2                   # segundos sin avanzar para volver al campo de rutas
_RODEO = 0.6                    # segundos que sigue el campo tras atascarse


def angulo_de(dx: float, dy: float) -> float:
    return atan2(dy, dx)


def _girar(actual: float, meta: float, maximo: float) -> float:
    """Gira hacia `meta` por el lado corto, sin pasarse de `maximo`."""
    falta = (meta - actual + pi) % (2 * pi) - pi
    if falta > maximo:
        falta = maximo
    elif falta < -maximo:
        falta = -maximo
    return (actual + falta + pi) % (2 * pi) - pi


class Guardia(Personaje):
    def __init__(self, datos: dict):
        Personaje.__init__(self, datos['inicio'][0] + 0.5, datos['inicio'][1] + 0.5)
        self.nombre = datos['nombre']
        self.estado = PATRULLA
        self.angulo = 0.0
        self.rango = RANGO_DIA
        self.ve_a = 0                   # a qué jugadores ve: el bit i es el jugador i
        self.objetivo = -1              # jugador que mira o persigue; -1 si a ninguno
        self.en_ronda = 0               # de qué jugadores ya revisó la cama en esta pasada, por bits
        self.punto = 0
        self._datos = datos
        self._frente = 0.0              # hacia dónde miraba al detenerse
        self._pausa = 0.0
        self._pausa_total = PAUSA_PATRULLA
        self._curiosidad = 0.0
        self._atascado = 0.0
        self._rodeo = 0.0
        self._reaccion = 0.0

    def reiniciar(self):
        self.colocar(self._datos['inicio'][0] + 0.5, self._datos['inicio'][1] + 0.5)
        self.estado = PATRULLA
        self.ve_a = self.en_ronda = 0
        self.objetivo = -1
        self.punto = 0
        self._pausa = self._curiosidad = 0.0

    # --- vista ---
    @property
    def lo_ve(self) -> bool:
        return self.ve_a != 0

    def ve(self, tapa_vista, x: float, y: float) -> bool:
        dx = x - self.x
        dy = y - self.y
        d2 = dx * dx + dy * dy
        if d2 > self.rango * self.rango:
            return False
        if d2 >= _CERCA2 and dx * cos(self.angulo) + dy * sin(self.angulo) < sqrt(d2) * _COSENO_VISION:
            return False
        return linea_despejada(tapa_vista, self.x, self.y, x, y)

    # --- patrulla ---
    def cambiar_momento(self):
        self.punto = 0
        self._pausa = 0.0

    def patrullar(self, dt: float, momento: str, rutas, azar):
        if self._pausa > 0:
            self._pausa -= dt
            self._mirar_a_los_lados()
            if self._pausa <= 0:
                self.punto += 1
            return
        puntos = self._datos['patrulla'].get(momento) or self._datos['patrulla']['siempre']
        self.punto %= len(puntos)
        x, y = puntos[self.punto]
        campo = rutas.campo(y * ANCHO + x)
        if campo is None:
            self.moviendo = False
            return
        if self.seguir(campo, VELOCIDAD_PATRULLA * dt):
            self._detenerse(PAUSA_PATRULLA * azar.decimal(0.8, 1.3))
        elif self.moviendo:
            self._mirar_al_frente(dt, _GIRO_PATRULLA)

    def _detenerse(self, segundos: float):
        self._pausa = self._pausa_total = segundos
        self._frente = self.angulo

    def _mirar_a_los_lados(self):
        avance = 1 - max(0.0, self._pausa) / self._pausa_total
        self.angulo = self._frente + _BARRIDO * sin(2 * pi * avance)
        self.dir = direccion(cos(self.angulo), sin(self.angulo))
        self.moviendo = False

    def _mirar_al_frente(self, dt: float, giro: float):
        frente = (pi / 2, pi, 0.0, -pi / 2)[self.dir]
        self.angulo = _girar(self.angulo, frente, giro * dt)

    # --- algo no le cuadra: se queda mirando ---
    def curiosear(self, dt: float, x: float, y: float):
        """Lo ve donde no debería. Se detiene y lo sigue con la mirada mientras sube la sospecha."""
        self.estado = BUSCA
        self._curiosidad = SEGUNDOS_CURIOSIDAD
        self._encarar(dt, x, y)

    def olvidar(self, dt: float):
        self._curiosidad -= dt
        self.moviendo = False
        if self._curiosidad <= 0:
            self.volver_a_patrullar()

    def volver_a_patrullar(self):
        self.estado = PATRULLA
        self.objetivo = -1
        self._curiosidad = 0.0
        self.soltar_ruta()

    def _encarar(self, dt: float, x: float, y: float):
        self.moviendo = False
        self.angulo = _girar(self.angulo, angulo_de(x - self.x, y - self.y), _GIRO_PERSECUCION * dt)
        self.dir = direccion(x - self.x, y - self.y)

    # --- persecución ---
    @property
    def corriendo(self) -> bool:
        """Persigue y ya reaccionó: solo así puede atrapar."""
        return self.estado == PERSIGUE and self._reaccion <= 0

    def empezar_a_perseguir(self):
        if self.estado != BUSCA or self._curiosidad > 0:    # el que ya venía buscando no se sorprende
            self._reaccion = SEGUNDOS_REACCION
        self.estado = PERSIGUE
        self._pausa = self._curiosidad = self._atascado = self._rodeo = 0.0
        self.soltar_ruta()

    def perseguir(self, dt: float, x: float, y: float, a_la_vista: bool, mapa, campo):
        """Corre a (x, y): derecho si lo ve con camino libre; si no, por el campo de rutas."""
        if self._reaccion > 0:
            self._reaccion -= dt
            self._encarar(dt, x, y)
            return
        distancia = VELOCIDAD_PERSECUCION * dt
        self._rodeo -= dt
        if a_la_vista and self._rodeo <= 0 and linea_despejada(mapa.estorba_guardias, self.x, self.y, x, y):
            self._correr_derecho(dt, x, y, distancia, mapa.paso_guardias)
            return
        if campo is None:
            self._encarar(dt, x, y)
        elif self.seguir(campo, distancia):
            self.estado = BUSCA
            self._frente = self.angulo
        elif self.moviendo:
            self._mirar_al_frente(dt, _GIRO_PERSECUCION)

    def _correr_derecho(self, dt: float, x: float, y: float, distancia: float, paso):
        self.soltar_ruta()
        dx = x - self.x
        dy = y - self.y
        d = sqrt(dx * dx + dy * dy)
        if d < 0.001:
            return
        if d < distancia:
            distancia = d
        x0 = self.x
        y0 = self.y
        self.x = mover_en_x(paso, x0, y0, dx / d * distancia)
        self.y = mover_en_y(paso, self.x, y0, dy / d * distancia)
        avance = abs(self.x - x0) + abs(self.y - y0)
        self.paso += avance * PASOS_POR_CASILLA
        self.moviendo = True
        self.angulo = _girar(self.angulo, angulo_de(dx, dy), _GIRO_PERSECUCION * dt)
        self.dir = direccion(dx, dy)
        if avance < distancia * 0.4:
            self._atascado += dt
            if self._atascado > _ATASCO:
                self._atascado = 0.0
                self._rodeo = _RODEO
        else:
            self._atascado = 0.0

    def registrar(self, dt: float, mapa, azar):
        """Lo perdió: deambula por las casillas vecinas mirando alrededor."""
        if self._tramo < 0:
            self._tramo = self._elegir_vecina(mapa.paso_guardias, azar)
            self._campo = None
            if self._tramo < 0:
                return
        distancia = VELOCIDAD_PATRULLA * dt
        dx = self._tramo % ANCHO + 0.5 - self.x
        dy = self._tramo // ANCHO + 0.5 - self.y
        falta = sqrt(dx * dx + dy * dy)
        if falta <= distancia:
            self.x += dx
            self.y += dy
            self._tramo = -1
        else:
            self.x += dx * distancia / falta
            self.y += dy * distancia / falta
            self.dir = direccion(dx, dy)
        self.paso += min(falta, distancia) * PASOS_POR_CASILLA
        self.moviendo = True
        self._mirar_al_frente(dt, _GIRO_PATRULLA)

    def _elegir_vecina(self, paso, azar) -> int:
        """Una casilla vecina al azar; devolverse es lo último."""
        aqui = int(self.y) * ANCHO + int(self.x)
        atras = aqui - (ANCHO, -1, 1, -ANCHO)[self.dir]
        opciones = [aqui + salto for salto in (ANCHO, -ANCHO, 1, -1) if paso[aqui + salto] and aqui + salto != atras]
        if opciones:
            return azar.elegir(opciones)
        return atras if paso[atras] else -1

    # --- guardado ---
    def a_dict(self) -> dict:
        return {
            'x': self.x, 'y': self.y, 'dir': self.dir, 'angulo': self.angulo, 'estado': self.estado,
            'punto': self.punto, 'pausa': self._pausa, 'frente': self._frente,
            'curiosidad': self._curiosidad, 'reaccion': self._reaccion, 'en_ronda': self.en_ronda != 0,
        }

    def restaurar(self, datos: dict):
        """Recibe datos ya validados por guardado.py."""
        self.colocar(datos['x'], datos['y'])
        self.dir = datos['dir']
        self.angulo = datos['angulo']
        self.estado = datos['estado']
        self.punto = datos['punto']
        self._pausa = datos['pausa']
        self._frente = datos['frente']
        self._curiosidad = datos['curiosidad']
        self._reaccion = datos['reaccion']
        self.en_ronda = TODOS if datos['en_ronda'] else 0


def crear_guardias() -> list:
    return [Guardia(datos) for datos in GUARDIAS]
