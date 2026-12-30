"""Movimiento sin saltos en el teléfono de un invitado, aunque las fotos lleguen de a doce por segundo y tarde."""
from math import pi, sqrt

from juego.nucleo.jugador import Jugador
from juego.nucleo.reglas import PASOS_POR_CASILLA

SALTO2 = 2.5 ** 2           # más lejos que esto no caminó: lo cambiaron de sitio

# Jugador propio
_MEMORIA = 1.2              # segundos de joystick que se recuerdan: más que cualquier retraso con el que se pueda jugar
_PASO = 0.05                # al repetir lo caminado
_CORRECCION = 12.0          # fracción del error que se corrige por segundo
_SIN_ERROR2 = 0.02 ** 2
_RETRASO_INICIAL = 0.15
_PARECIDO = 2               # diferencia, en centésimas de joystick, que es solo redondeo


class Seguidor:
    """Lleva a una persona hasta donde la puso la última foto, a paso parejo."""

    def __init__(self, persona):
        self.persona = persona
        self._vx = 0.0
        self._vy = 0.0
        self._giro = 0.0
        self._falta = 0.0           # segundos para llegar
        self._camina = False

    def apuntar(self, x: float, y: float, dir: int, moviendo: bool, segundos: float):
        persona = self.persona
        persona.dir = dir
        self._camina = moviendo
        dx = x - persona.x
        dy = y - persona.y
        if dx * dx + dy * dy > SALTO2:
            persona.x = x
            persona.y = y
            dx = dy = 0.0
        self._vx = dx / segundos
        self._vy = dy / segundos
        self._falta = segundos
        self._giro = 0.0

    def girar_a(self, angulo: float):
        """Solo guardias: mira hacia `angulo` por el lado corto. Va después de apuntar()."""
        self._giro = ((angulo - self.persona.angulo + pi) % (2 * pi) - pi) / self._falta

    def avanzar(self, dt: float):
        persona = self.persona
        persona.moviendo = self._camina
        if self._falta <= 0:
            return
        if dt > self._falta:
            dt = self._falta
        self._falta -= dt
        dx = self._vx * dt
        dy = self._vy * dt
        if dx or dy:
            persona.x += dx
            persona.y += dy
            persona.paso += sqrt(dx * dx + dy * dy) * PASOS_POR_CASILLA
        if self._giro:
            persona.angulo = (persona.angulo + self._giro * dt + pi) % (2 * pi) - pi


class Adelantado:
    """El jugador propio: camina de inmediato, sin esperar al anfitrión, y se corrige sin que se note.

    La foto dice dónde estaba hace un momento, con lo que el anfitrión sabía entonces del joystick. Desde ahí se repite,
    con los mismos choques, lo que se ha caminado después: donde termine es donde debe estar ahora.
    """

    def __init__(self, jugador):
        self.jugador = jugador
        self._doble = Jugador()         # el que repite el camino
        self._tramos = []               # [segundos, mx × 100, my × 100, velocidad], del más viejo al más nuevo
        self._recordado = 0.0           # segundos que suman los tramos
        self._error_x = 0.0
        self._error_y = 0.0
        self._reloj = 0.0
        self._desfase = None            # entre este reloj y el del anfitrión, sin los temblores de la red
        self._retraso = _RETRASO_INICIAL

    def colocar(self, x: float, y: float):
        self.jugador.colocar(x, y)
        self._tramos = []
        self._recordado = 0.0
        self._error_x = self._error_y = 0.0

    # --- cada cuadro ---
    def avanzar(self, dt: float, mx: float, my: float, velocidad: float, libre):
        """Camina a esa velocidad (0 si ahora no puede) y corrige una parte del error."""
        jugador = self.jugador
        self._reloj += dt
        self._recordar(dt, round(mx * 100), round(my * 100), velocidad)
        if velocidad:
            jugador.caminar(libre, mx, my, velocidad * dt)
        else:
            jugador.moviendo = False
        if self._error_x or self._error_y:
            parte = min(1.0, _CORRECCION * dt)
            jugador.x += self._error_x * parte
            jugador.y += self._error_y * parte
            self._error_x -= self._error_x * parte
            self._error_y -= self._error_y * parte

    def _recordar(self, dt: float, mx: int, my: int, velocidad: float):
        tramos = self._tramos
        ultimo = tramos[-1] if tramos else None
        if ultimo and ultimo[1] == mx and ultimo[2] == my and ultimo[3] == velocidad:
            ultimo[0] += dt
        else:
            tramos.append([dt, mx, my, velocidad])
        self._recordado += dt
        while self._recordado - tramos[0][0] > _MEMORIA:
            self._recordado -= tramos.pop(0)[0]

    # --- cada foto ---
    def comparar(self, x: float, y: float, mando: tuple, segundos: float, libre):
        """El anfitrión lo tenía en (x, y) con ese joystick cuando su reloj marcaba `segundos`."""
        doble = self._doble
        doble.colocar(x, y)
        self._repetir(self._medir_retraso(mando, segundos), libre)
        dx = doble.x - self.jugador.x
        dy = doble.y - self.jugador.y
        error2 = dx * dx + dy * dy
        if error2 > SALTO2:
            self.colocar(doble.x, doble.y)
        elif error2 < _SIN_ERROR2:
            self._error_x = self._error_y = 0.0
        else:
            self._error_x = dx
            self._error_y = dy

    def _repetir(self, segundos: float, libre):
        """El doble camina lo de los últimos `segundos`."""
        saltar = self._recordado - segundos
        for duracion, mx, my, velocidad in self._tramos:
            if saltar >= duracion:
                saltar -= duracion
                continue
            falta = duracion - max(0.0, saltar)
            saltar = 0.0
            if not velocidad:
                continue
            while falta > 0:
                self._doble.caminar(libre, mx / 100, my / 100, velocidad * min(_PASO, falta))
                falta -= _PASO

    def _medir_retraso(self, mando: tuple, segundos: float) -> float:
        """Hace cuánto movió el joystick como el anfitrión lo tenía en la foto.

        Los relojes dicen cuánto cambió el retraso desde la foto anterior; el joystick, entre qué límites está: si el
        anfitrión lo tenía a la derecha, fue mientras estuvo a la derecha.
        """
        desfase = self._reloj - segundos
        if self._desfase is None or abs(desfase - self._desfase) > 0.5:
            self._desfase = desfase
        temblor = desfase - self._desfase
        self._desfase += temblor * 0.1
        estimado = self._retraso + temblor
        cambio = None                   # el menor que lo pone en un tramo con ese joystick
        hasta = 0.0
        for n in range(len(self._tramos) - 1, -1, -1):
            duracion, mx, my, _ = self._tramos[n]
            desde = hasta
            hasta += duracion
            if abs(mx - mando[0]) <= _PARECIDO and abs(my - mando[1]) <= _PARECIDO:
                falta = max(desde, min(hasta, estimado)) - estimado
                if cambio is None or abs(falta) < abs(cambio):
                    cambio = falta
        self._retraso = max(0.0, min(_MEMORIA, self._retraso + (cambio or 0.0)))
        return max(0.0, estimado + (cambio or 0.0))
