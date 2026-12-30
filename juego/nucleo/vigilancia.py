"""Qué opinan los guardias de cada jugador: situación, sospecha, persecución y revisiones de la celda.

Hay una Vigilancia por jugador y una sola lista de guardias para todas. mover_guardias() decide a quién atiende cada guardia.
"""
from juego.datos.mapa_patio4 import CAMA, PUERTA_CELDA
from juego.nucleo.guardias import PATRULLA, PERSIGUE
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
_SIN_VERLO2 = 10000.0       # más que cualquier distancia: primero los que ve
_TERQUEDAD = 0.8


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
    """Lo que los guardias saben de un jugador."""

    def __init__(self, guardias: list, i: int = 0):
        self.guardias = guardias
        self.poner_puesto(i)
        self.situacion = 'ok'
        self.sospecha = 0.0
        self.persecucion = False
        self.visto = False
        self.sin_verlo = 0.0        # segundos desde la última vez que lo vieron
        self.ultimo_x = 0.0         # dónde creen que está
        self.ultimo_y = 0.0
        self._rastro = 0.0          # segundos que aún saben hacia dónde dobló
        self._aviso_en = None       # lugar que revisarán si la persecución empieza sin verlo

    def poner_puesto(self, i: int):
        self.i = i
        self.bit = 1 << i               # el suyo en las listas de los guardias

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
            if jugador.capa != TUNEL and guardia.ve(tapa_vista, jugador.x, jugador.y):
                guardia.ve_a |= self.bit
                self.visto = True
            else:
                guardia.ve_a &= ~self.bit
        return self.visto

    def dejar_de_mirar(self):
        """Ya no está en juego: nadie lo ve ni lo busca."""
        self.terminar(0)
        self.visto = False
        for guardia in self.guardias:
            guardia.ve_a &= ~self.bit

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
            if guardia.objetivo < 0 or guardia.objetivo == self.i:      # los demás siguen con otro jugador
                guardia.volver_a_patrullar()

    # --- captura y ronda ---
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
        """True una sola vez cada vez que un guardia pasa cerca de la puerta de la celda y puede revisar su cama."""
        revisa = False
        for guardia in self.guardias:
            dx = guardia.x - PUERTA_CELDA[0] - 0.5
            dy = guardia.y - PUERTA_CELDA[1] - 0.5
            cerca = dx * dx + dy * dy <= _RONDA2
            if not cerca:
                guardia.en_ronda = 0
                continue
            if not guardia.en_ronda & self.bit and not self.persecucion and guardia.estado != PERSIGUE:
                revisa = True
            guardia.en_ronda |= self.bit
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


# --- A quién atiende cada guardia ----------------------------------------------------------

def mover_guardias(dt: float, guardias: list, vistas: list, momento: str, mapa, rutas, azar):
    """Mueve a todos los guardias. `vistas` son los jugadores que siguen en juego."""
    perseguidos = []
    otros = []
    for vista in vistas:
        vigilancia = vista.vigilancia
        if vigilancia.persecucion:
            perseguidos.append(vigilancia)
            rutas.perseguir(indice(vigilancia.ultimo_x, vigilancia.ultimo_y), vigilancia.i)
        elif vigilancia.visto and vigilancia.situacion != 'ok':
            otros.append(vista)
    for guardia in guardias:
        if perseguidos and _perseguir(dt, guardia, _elegir_perseguido(guardia, perseguidos), mapa, rutas):
            continue
        intruso = _mas_cercano(guardia, otros) if otros else None
        if intruso:
            guardia.objetivo = intruso.i
            guardia.curiosear(dt, intruso.x, intruso.y)
        elif guardia.estado == PATRULLA:
            guardia.patrullar(dt, momento, rutas, azar)
        elif perseguidos and _sigue_un_rastro(guardia, perseguidos):
            guardia.registrar(dt, mapa, azar)
        else:
            guardia.olvidar(dt)


def _perseguir(dt: float, guardia, caso, mapa, rutas) -> bool:
    """El guardia corre tras `caso` si le corresponde. False si está lejos o ya perdió el rastro."""
    if guardia.estado != PERSIGUE and (caso.visto or guardia.estado == PATRULLA):
        dx = guardia.x - caso.ultimo_x
        dy = guardia.y - caso.ultimo_y
        if dx * dx + dy * dy < _REFUERZO2:
            guardia.empezar_a_perseguir()
    if guardia.estado != PERSIGUE:
        return False
    guardia.objetivo = caso.i
    guardia.perseguir(dt, caso.ultimo_x, caso.ultimo_y, guardia.ve_a & caso.bit != 0, mapa, rutas.campo_hacia(caso.i))
    return True


def _elegir_perseguido(guardia, perseguidos: list):
    """El que ve más cerca; si no ve a ninguno, el rastro que ya seguía; si no, el rastro más cercano."""
    if len(perseguidos) == 1:
        return perseguidos[0]
    elegido = None
    menor = 0
    for caso in perseguidos:
        dx = guardia.x - caso.ultimo_x
        dy = guardia.y - caso.ultimo_y
        d2 = dx * dx + dy * dy
        if not guardia.ve_a & caso.bit:
            d2 += _SIN_VERLO2
        if caso.i == guardia.objetivo:      # a distancias parecidas no cambia de presa a cada paso
            d2 = d2 * _TERQUEDAD if d2 < _SIN_VERLO2 else _SIN_VERLO2
        if elegido is None or d2 < menor:
            menor = d2
            elegido = caso
    return elegido


def _mas_cercano(guardia, vistas: list):
    """El jugador más cercano de los que ve, o None."""
    elegido = None
    menor = _SIN_VERLO2
    for vista in vistas:
        if guardia.ve_a & vista.vigilancia.bit:
            jugador = vista.jugador
            d2 = (guardia.x - jugador.x) ** 2 + (guardia.y - jugador.y) ** 2
            if d2 < menor:
                menor = d2
                elegido = jugador
    return elegido


def _sigue_un_rastro(guardia, perseguidos: list) -> bool:
    """Falso si lo que miraba era a un jugador que nadie persigue."""
    if guardia.objetivo < 0:
        return True
    for caso in perseguidos:
        if caso.i == guardia.objetivo:
            return True
    return False
