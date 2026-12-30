"""Fondo del mundo: el mapa y el subsuelo dibujados una vez a tamaño 1× y retocados por casilla."""
from juego.datos.mapa_patio4 import (
    ALTO, ANCHO, CAMA, ESCONDITE, FILAS, HUECO, ROCAS, TAPAN_VISTA, ZONAS)
from juego.datos.sprites import SPRITES
from juego.ui.navegador import crear_lienzo

LADO = 16               # píxeles por casilla
MARGEN = 3              # casillas de campo abierto alrededor, para que los controles no tapen el borde
ANCHO_FONDO = (ANCHO + 2 * MARGEN) * LADO
ALTO_FONDO = (ALTO + 2 * MARGEN) * LADO

BORDE = '#1d1b26'
SOMBRA = 'rgba(20,26,51,.3)'
OPACIDAD_PLANTA = 0.16  # la superficie vista desde el túnel

MUEBLES = {
    'c': 'cama_cabecera', 'C': 'cama_pies', 'w': 'sanitario', 'k': 'cajon', 'r': 'caneca', 'm': 'mesa',
    'h': 'banca', 'q': 'bandejas', 'f': 'barra', 'o': 'estufa', 'n': 'alacena', 'b': 'banco_trabajo',
    't': 'caja_herramientas', 'l': 'lavadora', 'e': 'estante', 'd': 'ducha', 'a': 'archivador',
    's': 'escritorio', 'p': 'pesas', 'j': 'banca_patio',
}
PUERTAS = {'D': 'puerta_celda', 'P': 'puerta_patio', 'G': 'puerta_guardias'}
PISO_ZONA = {
    'celda_propia': 'piso_celda', 'celda_ajena': 'piso_celda', 'calabozo': 'piso_celda',
    'guardias': 'piso_guardias', 'pasillo': 'piso_pasillo', 'transito': 'piso_pasillo',
    'lavanderia': 'piso_lavanderia', 'comedor': 'piso_comedor', 'cocina': 'piso_cocina',
    'taller': 'piso_taller', 'patio': 'piso_patio',
}
MUROS = '#M'


def caracter(x: int, y: int) -> str:
    if 0 <= x < ANCHO and 0 <= y < ALTO:
        return FILAS[y][x]
    return '~'


def _pisos_por_casilla() -> list:
    """Nombre del piso de cada casilla, por índice y * ANCHO + x."""
    pisos = ['piso_pasto'] * (ANCHO * ALTO)
    for zona, x0, y0, x1, y1 in reversed(ZONAS):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                pisos[y * ANCHO + x] = PISO_ZONA[zona]
    for y in range(ALTO):
        for x in range(ANCHO):
            if FILAS[y][x] == '~':
                pisos[y * ANCHO + x] = 'piso_afuera'
    return pisos


def _variante(x: int, y: int) -> int:
    """Casi siempre el piso liso; de vez en cuando, uno con detalle. Fijo por casilla."""
    n = (x * 73 + y * 151 + x * y * 7) % 23
    return n % 4 if n < 9 else 0


class Fondo:
    def __init__(self, hoja):
        self.hoja = hoja
        self.superficie = crear_lienzo(ANCHO_FONDO, ALTO_FONDO)
        self.subsuelo = crear_lienzo(ANCHO_FONDO, ALTO_FONDO)
        self.ctx = self.superficie.getContext('2d')
        self.ctx_sub = self.subsuelo.getContext('2d')
        self.pisos = _pisos_por_casilla()
        self.rocas = bytearray(ANCHO * ALTO)
        for x, y in ROCAS:
            self.rocas[y * ANCHO + x] = 1
        self.opaco = bytearray(ANCHO * ALTO)        # 1 donde no pasa la vista
        self.partida = None
        self.puertas = []

    # --- Cambios de la partida ---

    def usar_partida(self, partida):
        """Dibuja todo desde cero para una partida distinta."""
        self.partida = partida
        self.puertas = [(x, y) for x, y, _ in partida.mapa.puertas]
        self._recordar_estado()
        for y in range(ALTO):
            fila = FILAS[y]
            for x in range(ANCHO):
                self.opaco[y * ANCHO + x] = 1 if fila[x] in TAPAN_VISTA else 0
        for i, (x, y) in enumerate(self.puertas):
            self.opaco[y * ANCHO + x] = 0 if self.abiertas[i] else 1
        for y in range(-MARGEN, ALTO + MARGEN):
            for x in range(-MARGEN, ANCHO + MARGEN):
                self._pintar_superficie(x, y)
        for y in range(-MARGEN, ALTO + MARGEN):
            for x in range(-MARGEN, ANCHO + MARGEN):
                self._pintar_subsuelo(x, y)

    def _recordar_estado(self):
        p = self.partida
        self.abiertas = [bool(p.mapa.puerta_abierta(x, y)) for x, y in self.puertas]
        self.cortes = list(p.mapa.cortes)
        self.cavadas = list(p.tunel.cavadas)
        self.hueco = self._sprite_hueco()
        self.muneco = p.cama_muneco

    def _sprite_hueco(self) -> str:
        tunel = self.partida.tunel
        return 'hueco_tapado' if tunel.tapado else 'hueco_%d' % tunel.golpes

    def sincronizar(self):
        """Repinta solo las casillas que cambiaron desde la última vez."""
        p = self.partida
        for i, (x, y) in enumerate(self.puertas):
            abierta = bool(p.mapa.puerta_abierta(x, y))
            if abierta != self.abiertas[i]:
                self.abiertas[i] = abierta
                self.opaco[y * ANCHO + x] = 0 if abierta else 1
                self._pintar_superficie(x, y)
        if p.mapa.cortes != self.cortes:
            cambios = set(p.mapa.cortes) ^ set(self.cortes)
            self.cortes = list(p.mapa.cortes)
            for x, y in cambios:
                self._pintar_superficie(x, y)
        if p.cama_muneco != self.muneco:
            self.muneco = p.cama_muneco
            self._pintar_superficie(CAMA[0], CAMA[1])
            self._pintar_superficie(CAMA[0], CAMA[1] + 1)
        hueco = self._sprite_hueco()
        if hueco != self.hueco:
            self.hueco = hueco
            self._pintar_superficie(HUECO[0], HUECO[1])
        if p.tunel.cavadas != self.cavadas:
            cambios = set(p.tunel.cavadas) ^ set(self.cavadas)
            self.cavadas = list(p.tunel.cavadas)
            for x, y in cambios:
                for vy in (y - 1, y, y + 1):
                    for vx in (x - 1, x, x + 1):
                        self._pintar_subsuelo(vx, vy)

    # --- Dibujo por casilla ---

    def _sprite(self, ctx, nombre: str, px: int, py: int):
        x, y, ancho, alto = SPRITES[nombre]
        ctx.drawImage(self.hoja, x, y, ancho, alto, px, py, ancho, alto)

    def _pintar_superficie(self, x: int, y: int):
        px, py = (x + MARGEN) * LADO, (y + MARGEN) * LADO
        letra = caracter(x, y)
        dentro = 0 <= x < ANCHO and 0 <= y < ALTO
        if letra in MUROS:
            self._pintar_muro(letra, x, y, px, py)
            return
        piso = self.pisos[y * ANCHO + x] if dentro else 'piso_afuera'
        self._sprite(self.ctx, '%s_%d' % (piso, _variante(x + MARGEN, y + MARGEN)), px, py)
        if letra == '=':
            self._pintar_malla(x, y, px, py)
            return
        if letra in PUERTAS:
            self._pintar_puerta(letra, x, y, px, py)
            return
        self._sombra_de_muro(x, y, px, py)
        if letra == 'H':
            self._sprite(self.ctx, self.hueco, px, py)
        elif letra == 'z':
            lado = 'izq' if caracter(x - 1, y) != 'z' else 'der' if caracter(x + 1, y) != 'z' else 'centro'
            self._sprite(self.ctx, 'chaza_' + lado, px, py)
        elif self.muneco and x == CAMA[0] and CAMA[1] <= y <= CAMA[1] + 1:
            sx, sy, _, _ = SPRITES['cama_muneco']
            self.ctx.drawImage(self.hoja, sx, sy + (y - CAMA[1]) * LADO, LADO, LADO, px, py, LADO, LADO)
        elif (x, y) == ESCONDITE:
            self._sprite(self.ctx, 'cajon_propio', px, py)
        elif letra in MUEBLES:
            self._sprite(self.ctx, MUEBLES[letra], px, py)

    def _pintar_muro(self, letra: str, x: int, y: int, px: int, py: int):
        ctx = self.ctx
        base = 'muro_ext_' if letra == 'M' else 'muro_'
        if caracter(x, y + 1) not in MUROS:
            self._sprite(ctx, base + 'frente', px, py)
            return
        self._sprite(ctx, base + 'tope', px, py)
        ctx.fillStyle = BORDE
        if caracter(x, y - 1) not in MUROS:
            ctx.fillRect(px, py, LADO, 1)
        # Al lado de un frente también va línea: el frente queda más abajo que el tope.
        if caracter(x - 1, y) not in MUROS or caracter(x - 1, y + 1) not in MUROS:
            ctx.fillRect(px, py, 1, LADO)
        if caracter(x + 1, y) not in MUROS or caracter(x + 1, y + 1) not in MUROS:
            ctx.fillRect(px + LADO - 1, py, 1, LADO)

    def _sombra_de_muro(self, x: int, y: int, px: int, py: int):
        ctx = self.ctx
        ctx.fillStyle = SOMBRA
        if caracter(x, y - 1) in MUROS:
            ctx.fillRect(px, py, LADO, 3)
        if caracter(x - 1, y) in MUROS:
            ctx.fillRect(px, py, 2, LADO)

    def _pintar_malla(self, x: int, y: int, px: int, py: int):
        horizontal = caracter(x - 1, y) in '=M' or caracter(x + 1, y) in '=M'
        vertical = caracter(x, y - 1) in '=M' or caracter(x, y + 1) in '=M'
        cortada = self.partida.mapa.malla_cortada(x, y)
        if horizontal and vertical:
            nombre = 'malla_esquina'
        elif vertical:
            nombre = 'malla_cortada_v' if cortada else 'malla_v'
        else:
            nombre = 'malla_cortada_h' if cortada else 'malla_h'
        self._sprite(self.ctx, nombre, px, py)

    def _pintar_puerta(self, letra: str, x: int, y: int, px: int, py: int):
        nombre = PUERTAS[letra]
        if self.partida.mapa.puerta_abierta(x, y):
            nombre += '_abierta'
        if letra == 'G' and caracter(x, y - 1) in MUROS and caracter(x, y + 1) in MUROS:
            nombre += '_v'
        self._sprite(self.ctx, nombre, px, py)

    def _pintar_subsuelo(self, x: int, y: int):
        ctx = self.ctx_sub
        px, py = (x + MARGEN) * LADO, (y + MARGEN) * LADO
        dentro = 0 <= x < ANCHO and 0 <= y < ALTO
        cavada = dentro and self.partida.tunel.es_cavada(x, y)
        self._sprite(ctx, '%s_%d' % ('tunel' if cavada else 'tierra', _variante(x + 9, y + 5)), px, py)
        if cavada:
            self._borde_de_tunel(x, y, px, py)
        elif dentro and self.rocas[y * ANCHO + x]:
            self._sprite(ctx, 'roca', px, py)
        ctx.globalAlpha = OPACIDAD_PLANTA
        ctx.drawImage(self.superficie, px, py, LADO, LADO, px, py, LADO, LADO)
        ctx.globalAlpha = 1
        if (x, y) == HUECO:
            ctx.fillStyle = 'rgba(243,230,196,.35)'     # la luz que cae por el hueco
            ctx.fillRect(px + 3, py + 3, LADO - 6, LADO - 6)

    def _borde_de_tunel(self, x: int, y: int, px: int, py: int):
        ctx = self.ctx_sub
        cavada = self.partida.tunel.es_cavada
        ctx.fillStyle = BORDE
        if not cavada(x, y - 1):
            ctx.fillRect(px, py, LADO, 3)
        if not cavada(x, y + 1):
            ctx.fillRect(px, py + LADO - 1, LADO, 1)
        if not cavada(x - 1, y):
            ctx.fillRect(px, py, 1, LADO)
        if not cavada(x + 1, y):
            ctx.fillRect(px + LADO - 1, py, 1, LADO)
