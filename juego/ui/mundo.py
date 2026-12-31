"""Le cuenta a la escena 3D, en cada cuadro, dónde está cada quien, qué hace y con qué luz."""
from math import atan2

import js

from juego.datos.mapa_patio4 import CAMA, CHAZA, FILAS, GUARDIAS, PRESOS, TENDERO
from juego.nucleo import rostros
from juego.ui.fondo import LUZ_REFLECTOR, Fondo
from juego.ui.iconos import JUGADORES, cara_de
from juego.ui.navegador import movimiento_reducido

CUADROS_ENTRE_REVISIONES = 6        # cada cuántos cuadros se buscan cambios en el mapa
CUADROS_CONO = 2
OSCURO = 0.5
CUERPO_PRESO, CUERPO_GUARDIA = 'preso-juego', 'guardia-juego'
SEMILLA_SIN_PARTIDA = 1             # de aquí salen las caras de la ayuda cuando se abre desde el título
AL_AZAR = 'azar'                    # en vez de un rostro: el de quien no ha hecho el suyo
# Número de actor en la escena: 0–3 jugadores, después presos y guardias
PRIMER_PRESO, PRIMER_GUARDIA = 4, 20
GESTOS_ACCION = {
    'esculcar': 'esculcar', 'trabajar': 'golpear', 'picar': 'golpear', 'cavar': 'cavar', 'cortar': 'esculcar',
    'ganzua': 'esculcar', 'dormir': 'dormir', 'comer': 'comer',
}
EN_LA_MANO = {'picar': 'obj_pala', 'cavar': 'obj_pala', 'cortar': 'obj_cortafrio', 'ganzua': 'obj_ganzua', 'comer': 'obj_arepa'}
GESTOS_ESTADO = {'calabozo': 'rendido', 'libre': 'festejar'}
GESTOS_GUARDIA = {'patrulla': 'quieto', 'busca': 'alerta', 'persigue': 'correr'}
MARCA_GUARDIA = {'busca': 'marca_interrogacion', 'persigue': 'marca_exclamacion'}
ALTO_NIVEL = 0.62                   # cuánto más arriba está la cama de encima de la litera
MOSTRADOR = 0.15                    # quien atiende la chaza se para un poco detrás de su casilla
ALTO_CHAZA, ALTO_META = 1.7, 1.0
CALIDA, DE_LINTERNA, DE_REFLECTOR, DE_TUNEL = '#ffd9a0', '#ffe6a8', '#fff2c4', '#ffb870'


def _repartir_rostros(semilla: int) -> dict:
    elenco = {}
    ids = [preso['id'] for preso in PRESOS]
    for quien, rostro in zip(ids, rostros.de_presos(semilla, ids)):
        elenco[quien] = (CUERPO_PRESO, rostros.describir(rostro))
    for guardia, rostro in zip(GUARDIAS, rostros.de_guardias(semilla, len(GUARDIAS))):
        elenco[cara_de(guardia['nombre'])] = (CUERPO_GUARDIA, rostros.describir(rostro, True))
    return elenco


def _camas_de_presos() -> dict:
    """Cama más cercana a la celda de cada preso."""
    camas = {}
    for preso in PRESOS:
        cx, cy = preso['celda']
        for y in range(cy - 1, cy + 2):
            for x in range(cx - 3, cx + 1):
                if FILAS[y][x] == 'c':
                    camas[preso['id']] = (x + 0.5, y + 0.5)
    return camas


def tinte_del_dia(minuto: float) -> float:
    """Fuerza (0 a 1) del tono cálido del amanecer y del atardecer."""
    if minuto < 480:
        return (480 - minuto) / 120
    if 1020 < minuto < 1260:
        return 1 - abs(minuto - 1140) / 120
    return 0.0


class Mundo:
    def __init__(self, lienzo):
        self.escena = js.crearEscena(lienzo)
        self.fondo = Fondo(self.escena)
        self.camas = _camas_de_presos()
        self.partida = None
        self.cuadros = 0
        self.destacado = None           # (x, y) en casillas de lo que se puede tocar
        self.objetivo = None            # {'x', 'y', 'texto'} hacia donde apunta la flecha
        self.margenes = (0, 0, 0, 0)    # arriba, derecha, abajo, izquierda: lo que tapa el HUD, en píxeles CSS
        self.actores = []               # por puesto: el rostro con el que ese jugador está en escena, o None
        self.sin_vaiven = False
        self.espectador = False         # en grupo: el jugador no está en juego y mira a los demás
        self.seguido = None             # a quien sigue la cámara
        self.mi_rostro = None           # el que hizo la persona de este teléfono; None: al azar
        self.elenco = {}                # quién es quién: {'efrain': (cuerpo, rostro descrito), 'guardia_tapias': …}
        self.rostros_de_sala = {}       # puesto: rostro, o None. En grupo, el de los demás

    def usar_partida(self, partida):
        self.partida = partida
        self.destacado = None
        self.objetivo = None
        self.fondo.usar_partida(partida)
        self.actores = [None, None, None, None]
        self.elenco = _repartir_rostros(partida.carcel.semilla_rostros)
        for n, preso in enumerate(partida.presos):
            self.escena.crearActor(PRIMER_PRESO + n, CUERPO_PRESO, '', self.elenco[preso.id][1])
        for n, guardia in enumerate(partida.guardias):
            self.escena.crearActor(PRIMER_GUARDIA + n, CUERPO_GUARDIA, 'guardia', self.elenco[cara_de(guardia.nombre)][1])

    def redimensionar(self, ancho: int, alto: int):
        """Medidas en píxeles CSS."""
        self.sin_vaiven = movimiento_reducido()
        self.escena.redimensionar(ancho, alto)

    def soltar_camara(self):
        """En el próximo cuadro la cámara aparece sobre el jugador en vez de deslizarse."""
        self.escena.soltarCamara()

    # --- Cuadro ---

    def dibujar(self, dt: float, t: float, ms: float = 16.0):
        p = self.partida
        if p is None:
            return
        self.cuadros += 1
        if self.cuadros % CUADROS_ENTRE_REVISIONES == 0:
            self.fondo.sincronizar()
        self.seguido = seguido = self._a_quien_seguir(p)
        en_tunel = seguido.capa == 1
        if self.sin_vaiven:
            t = 0.0                     # flecha, marcas y resaltado quedan quietos
        self.escena.seguir(seguido.x, seguido.y, dt)
        self._poner_luces(p, seguido, en_tunel)
        self._mover_jugadores(p)
        self._mover_presos(p, en_tunel)
        self._mover_guardias(p, en_tunel, t)
        self._poner_ayudas(p, t)
        self.escena.dibujar(dt, ms)

    def _a_quien_seguir(self, p):
        if self.espectador:
            for otro in p.companeros:
                if otro.estado == 'jugando':
                    return otro
        return p.jugador

    def _poner_luces(self, p, seguido, en_tunel: bool):
        escena, noche = self.escena, p.oscuridad ** 1.4
        escena.luz(noche, tinte_del_dia(p.minuto), en_tunel)
        if en_tunel:
            escena.foco(0, seguido.x, seguido.y, 4.6, 0.95, DE_TUNEL)
            return
        if noche > 0.02:
            escena.foco(0, seguido.x, seguido.y, 3.2, 0.42 * noche, CALIDA)
            for n, guardia in enumerate(p.guardias):
                escena.foco(1 + n, guardia.x, guardia.y, 2.2, 0.55 * noche, DE_LINTERNA)
        for n in range(len(LUZ_REFLECTOR)):
            x, y, radio = p.reflectores[n] if n < len(p.reflectores) else (0, 0, 0)
            escena.reflector(n, x, y, radio, LUZ_REFLECTOR[n][0], LUZ_REFLECTOR[n][1])
            if radio:
                escena.foco(8 + n, x, y, radio * 1.4, 1.1, DE_REFLECTOR)

    # --- Personajes ---

    def _mover_jugadores(self, p):
        capa = self.seguido.capa
        yo = p.yo
        self._asegurar_jugador(yo, 'jugador')
        accion = p.accion_en_curso
        durmiendo = p.durmiendo or (accion is not None and accion['id'] == 'dormir')
        gesto = GESTOS_ESTADO.get(p.estado) or (accion and GESTOS_ACCION.get(accion['id'])) or 'caminar'
        mira = None
        if accion and not durmiendo:
            dx, dy = accion['x'] + 0.5 - p.jugador.x, accion['y'] + 0.5 - p.jugador.y
            if abs(dx) + abs(dy) > 0.2:
                mira = atan2(dy, dx)
        self.escena.ocultar(yo, p.jugador.capa != capa or self.espectador and p.estado == 'libre')
        self._mover_jugador(p, yo, p.jugador, gesto, durmiendo, mira)
        self.escena.empunar(yo, EN_LA_MANO.get(accion['id'], '') if accion else '')
        for otro in p.companeros:
            self._asegurar_jugador(otro.i, 'jugador')
            visible = otro.capa == capa and otro.estado != 'libre'
            self.escena.ocultar(otro.i, not visible)
            if visible:
                gesto = GESTOS_ESTADO.get(otro.estado) or GESTOS_ACCION.get(otro.accion) or 'caminar'
                self._mover_jugador(p, otro.i, otro, gesto, otro.durmiendo, None)
                self.escena.empunar(otro.i, EN_LA_MANO.get(otro.accion, ''))
        if len(p.companeros) + 1 < 4 - self.actores.count(None):
            self._sacar_ausentes(p, yo)

    def _asegurar_jugador(self, i: int, resalta: str):
        """Lo pone en escena, y otra vez si le cambió el rostro: llegó después que él, o en ese puesto se sentó otra persona."""
        elegido = self._elegido(i)
        if self.actores[i] != elegido:
            self.actores[i] = elegido
            self.escena.crearActor(i, CUERPO_PRESO, resalta, self._rostro_de_jugador(i))

    def _elegido(self, i: int):
        mio = self.partida is None or i == self.partida.yo
        return (self.mi_rostro if mio else self.rostros_de_sala.get(i)) or AL_AZAR

    def _rostro_de_jugador(self, i: int) -> str:
        rostro = self._elegido(i)
        if rostro is AL_AZAR:
            rostro = rostros.de_jugador(self.partida.carcel.semilla_rostros if self.partida else SEMILLA_SIN_PARTIDA, i)
        return rostros.describir(rostro)

    def retrato(self, quien: str):
        """Lienzo con el busto de `quien`: 'yo', 'jugador2'…, 'efrain' o 'guardia_tapias'. Después hay que volver a dibujar."""
        if quien == 'yo':
            quien = JUGADORES[self.partida.yo if self.partida else 0]
        if quien in JUGADORES:
            return self.escena.retrato(CUERPO_PRESO, self._rostro_de_jugador(JUGADORES.index(quien)))
        if not self.elenco:
            self.elenco = _repartir_rostros(SEMILLA_SIN_PARTIDA)
        return self.escena.retrato(*self.elenco[quien])

    def _sacar_ausentes(self, p, yo: int):
        """Alguien dejó la sala."""
        presentes = [yo] + [otro.i for otro in p.companeros]
        for i in range(4):
            if self.actores[i] is not None:
                self.escena.ocultar(i, i not in presentes)

    def _mover_jugador(self, p, i: int, persona, gesto: str, durmiendo: bool, mira):
        x, y, alto = persona.x, persona.y, 0
        if durmiendo:
            cama = self._cama_de(p, i)
            x, y, alto, gesto = cama[0] + 0.5, cama[1] + 0.5, cama[2] * ALTO_NIVEL, 'dormir'
        elif gesto == 'caminar' and not persona.moviendo:
            gesto = 'quieto'
        self.escena.subir(i, alto)
        self.escena.mover(i, x, y, persona.dir, persona.paso, persona.moviendo, gesto, mira)

    def _cama_de(self, p, i: int) -> tuple:
        for cama in p.camas:
            if cama['jugador'] == i:
                return (cama['x'], cama['y'], cama['nivel'])
        return (CAMA[0], CAMA[1], 0)

    def _mover_presos(self, p, en_tunel: bool):
        momento = p.momento
        for n, preso in enumerate(p.presos):
            self.escena.ocultar(PRIMER_PRESO + n, en_tunel)
            x, y, gesto = preso.x, preso.y, 'caminar'
            if not preso.moviendo:
                gesto = 'quieto'
                if preso.id == TENDERO and (int(x), int(y)) == CHAZA:
                    y -= MOSTRADOR
                elif momento == 'noche':
                    cama = self.camas.get(preso.id)
                    if cama and abs(cama[0] - x) + abs(cama[1] - y) < 3:
                        x, y, gesto = cama[0], cama[1], 'dormir'
                elif momento == 'trabajo':
                    gesto = 'golpear'
                elif momento == 'comida':
                    gesto = 'comer'
            self.escena.mover(PRIMER_PRESO + n, x, y, preso.dir, preso.paso, preso.moviendo, gesto, None)

    def _mover_guardias(self, p, en_tunel: bool, t: float):
        escena, noche = self.escena, p.oscuridad
        turno = self.cuadros % CUADROS_CONO
        for n, guardia in enumerate(p.guardias):
            escena.ocultar(PRIMER_GUARDIA + n, en_tunel)
            if en_tunel:
                escena.marca('guardia%d' % n, '', 0, 0, 0)
                continue
            gesto = GESTOS_GUARDIA[guardia.estado]
            if guardia.moviendo and gesto != 'correr':
                gesto = 'caminar'
            elif not guardia.moviendo and gesto == 'correr':
                gesto = 'alerta'
            escena.mover(PRIMER_GUARDIA + n, guardia.x, guardia.y, guardia.dir, guardia.paso, guardia.moviendo, gesto, guardia.angulo)
            if n % CUADROS_CONO == turno:       # no se recalculan todos en el mismo cuadro
                escena.vigia(n, guardia.x, guardia.y, guardia.angulo, guardia.rango, guardia.estado, noche)
            salto = abs((t * 2.6) % 2 - 1) * 0.12
            escena.marca('guardia%d' % n, MARCA_GUARDIA.get(guardia.estado, ''), guardia.x, guardia.y, 1.7 + salto)

    # --- Ayudas ---

    def _poner_ayudas(self, p, t: float):
        escena, jugador = self.escena, p.jugador
        destacado = self.destacado
        escena.destacar(destacado[0] if destacado else 0, destacado[1] if destacado else 0, destacado is not None, t)
        accion = p.accion_en_curso
        escena.avance(jugador.x, jugador.y, min(1.0, accion['progreso']) if accion else -1)
        con_sueno = p.cama_muneco or p.durmiendo or (accion and accion['id'] == 'dormir')
        cama = self._cama_de(p, p.yo)
        escena.marca('sueno', 'marca_zzz' if con_sueno and self.seguido.capa == 0 else '', cama[0] + 0.7, cama[1] + 0.2,
                     1.05 + cama[2] * ALTO_NIVEL + abs((t * 0.6) % 2 - 1) * 0.12)
        meta = self.objetivo
        if not meta or p.estado != 'jugando':
            escena.guiar(False, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            return
        arriba, derecha, abajo, izquierda = self.margenes
        alto = ALTO_CHAZA if (meta['x'], meta['y']) == CHAZA else ALTO_META
        escena.guiar(True, meta['x'] + 0.5, meta['y'] + 0.5, alto, meta['guia_x'] + 0.5, meta['guia_y'] + 0.5,
                     jugador.x, jugador.y, t, arriba, derecha, abajo, izquierda)

    def lejos(self, x: int, y: int, px: float, py: float) -> float:
        """Distancia en la pantalla, en casillas, entre un toque y lo que hay en la casilla (x, y)."""
        return self.escena.lejos(x + 0.5, y + 0.5, px, py)
