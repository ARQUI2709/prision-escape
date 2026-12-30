"""Qué opinan los guardias del jugador: situación, sospecha, persecución y revisiones de la celda."""
from juego.datos.mapa_patio4 import CAMA, PUERTA_CELDA
from juego.nucleo.guardias import BUSCA, PATRULLA, PERSIGUE
from juego.nucleo.jugador import TUNEL
from juego.nucleo.mapa import ZONAS_AJENAS
from juego.nucleo.movimiento import indice
from juego.nucleo.reflectores import ilumina
from juego.nucleo.reglas import (
    BAJADA_OK, BAJADA_SIN_VER, DISTANCIA_CAPTURA, DISTANCIA_REFUERZO, DISTANCIA_RONDA, RANGO_DIA, RANGO_OSCURO,
    SEGUNDOS_INTUICION, SEGUNDOS_SIN_VERLO, SOSPECHA_REFLECTOR, SOSPECHA_TRAS_PERSECUCION, SOSPECHA_VISTO,
    ZONAS_PROHIBIDAS,
)

LUGAR_CELDA = (CAMA[0] + 1.5, CAMA[1] + 0.5)       # a donde corren si la ronda ve algo raro
_CAPTURA2 = DISTANCIA_CAPTURA ** 2
_REFUERZO2 = DISTANCIA_REFUERZO ** 2
_RONDA2 = DISTANCIA_RONDA ** 2


def calcular_situacion(rutina, zona: str, capa: int) -> str:
    """'ok', 'fuera', 'ajena', 'prohibido' o 'noche', según dónde está y qué toca."""
    if capa == TUNEL:           # bajo tierra nadie lo ve, pero se nota si falta
        return 'ok' if rutina.en_gracia or not rutina.zonas else 'fuera'
    if rutina.es_noche and zona != 'celda_propia':
        return 'noche'
    if zona in ZONAS_PROHIBIDAS:
        return 'prohibido'
    if zona in ZONAS_AJENAS:
        return 'ajena'
    if rutina.en_gracia or not rutina.zonas or zona in rutina.zonas:
        return 'ok'
    return 'fuera'


class Vigilancia:
    def __init__(self, guardias: list):
        self.guardias = guardias
        self.sospecha = 0.0
        self.persecucion = False
        self.visto = False
        self.sin_verlo = 0.0        # segundos desde la última vez que lo vieron
        self.ultimo_x = 0.0         # dónde creen que está
        self.ultimo_y = 0.0
        self._rastro = 0.0          # segundos que aún saben hacia dónde dobló
        self._aviso_en = None       # lugar que revisarán si la persecución empieza sin verlo

    def sumar(self, cuanto: float):
        self.sospecha = max(0.0, min(100.0, self.sospecha + cuanto))

    def alarmar(self, x=None, y=None):
        """Sospecha al máximo. Con (x, y), los guardias van a buscar allá."""
        self.sospecha = 100.0
        if x is not None:
            self._aviso_en = (x, y)

    # --- cada cuadro ---
    def mirar(self, jugador, tapa_vista, oscuro: bool) -> bool:
        rango = RANGO_OSCURO if oscuro else RANGO_DIA
        self.visto = False
        for guardia in self.guardias:
            guardia.rango = rango
            guardia.lo_ve = jugador.capa != TUNEL and guardia.ve(tapa_vista, jugador.x, jugador.y)
            if guardia.lo_ve:
                self.visto = True
        return self.visto

    def actualizar(self, dt: float, jugador, situacion: str, reflectores: list) -> str:
        """Sube o baja la sospecha. Devuelve 'empieza' o 'termina' si cambió la persecución."""
        iluminado = bool(reflectores) and jugador.capa != TUNEL and ilumina(reflectores, jugador.x, jugador.y)
        if self.persecucion:
            return self._seguir_rastro(dt, jugador, self.visto or iluminado)
        ritmo = SOSPECHA_VISTO[situacion] if self.visto else 0
        if iluminado:
            ritmo = max(ritmo, SOSPECHA_REFLECTOR)
        if self.sospecha >= 100:        # ya la subió una alarma: no alcanza a bajar
            pass
        elif ritmo:
            self.sumar(ritmo * dt)
        elif situacion == 'ok':
            self.sumar(-BAJADA_OK * dt)
        elif not self.visto:
            self.sumar(-BAJADA_SIN_VER * dt)
        if self.sospecha >= 100:
            self._empezar(jugador)
            return 'empieza'
        return ''

    def _empezar(self, jugador):
        self.persecucion = True
        self.sin_verlo = self._rastro = 0.0
        self.ultimo_x, self.ultimo_y = self._aviso_en or (jugador.x, jugador.y)
        self._aviso_en = None

    def _seguir_rastro(self, dt: float, jugador, lo_ven: bool) -> str:
        if lo_ven:
            self.sin_verlo = 0.0
            self._rastro = SEGUNDOS_INTUICION
        else:
            self.sin_verlo += dt
            self._rastro = 0.0 if jugador.capa == TUNEL else self._rastro - dt
        if self._rastro > 0:
            self.ultimo_x = jugador.x
            self.ultimo_y = jugador.y
        if self.sin_verlo >= SEGUNDOS_SIN_VERLO:
            self.terminar()
            return 'termina'
        return ''

    def terminar(self, sospecha: float = SOSPECHA_TRAS_PERSECUCION):
        self.persecucion = False
        self.sospecha = float(sospecha)
        self.sin_verlo = 0.0
        self._aviso_en = None
        for guardia in self.guardias:
            guardia.volver_a_patrullar()

    # --- movimiento de los guardias ---
    def mover_guardias(self, dt: float, jugador, situacion: str, momento: str, mapa, rutas, azar):
        if self.persecucion:
            rutas.perseguir(indice(self.ultimo_x, self.ultimo_y))
            for guardia in self.guardias:
                self._mover_perseguidor(dt, guardia, momento, mapa, rutas, azar)
            return
        for guardia in self.guardias:
            if guardia.lo_ve and situacion != 'ok':
                guardia.curiosear(dt, jugador.x, jugador.y)
            elif guardia.estado != PATRULLA:
                guardia.olvidar(dt)
            else:
                guardia.patrullar(dt, momento, rutas, azar)

    def _mover_perseguidor(self, dt: float, guardia, momento: str, mapa, rutas, azar):
        if guardia.estado != PERSIGUE and (self.visto or guardia.estado == PATRULLA):
            dx = guardia.x - self.ultimo_x
            dy = guardia.y - self.ultimo_y
            if dx * dx + dy * dy < _REFUERZO2:
                guardia.empezar_a_perseguir()
        if guardia.estado == PERSIGUE:
            guardia.perseguir(dt, self.ultimo_x, self.ultimo_y, mapa, rutas)
        elif guardia.estado == BUSCA:
            guardia.registrar(dt, mapa, azar)
        else:
            guardia.patrullar(dt, momento, rutas, azar)

    def lo_alcanzan(self, jugador) -> bool:
        if not self.persecucion or jugador.capa == TUNEL:
            return False
        for guardia in self.guardias:
            dx = guardia.x - jugador.x
            dy = guardia.y - jugador.y
            if guardia.corriendo and dx * dx + dy * dy < _CAPTURA2:
                return True
        return False

    def pasa_ronda(self) -> bool:
        """True una sola vez cada vez que un guardia pasa cerca de la puerta de la celda."""
        revisa = False
        for guardia in self.guardias:
            dx = guardia.x - PUERTA_CELDA[0] - 0.5
            dy = guardia.y - PUERTA_CELDA[1] - 0.5
            cerca = dx * dx + dy * dy <= _RONDA2
            if cerca and not guardia.en_ronda and not self.persecucion:
                revisa = True
            guardia.en_ronda = cerca
        return revisa

    # --- guardado ---
    def a_dict(self) -> dict:
        return {
            'sospecha': self.sospecha, 'persecucion': self.persecucion, 'sin_verlo': self.sin_verlo,
            'ultimo_x': self.ultimo_x, 'ultimo_y': self.ultimo_y,
        }

    def restaurar(self, datos: dict):
        self.sospecha = datos['sospecha']
        self.persecucion = datos['persecucion']
        self.sin_verlo = datos['sin_verlo']
        self.ultimo_x = datos['ultimo_x']
        self.ultimo_y = datos['ultimo_y']

