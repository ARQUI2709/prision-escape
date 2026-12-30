"""El mapa dibujado a mano que acompaña al plan de fuga."""
import js

from juego.datos.iconos3d import CELDA, HOJA, PUESTOS
from juego.datos.mapa_patio4 import FILAS, HUECO, NOMBRES_ZONA, ZONAS
from juego.ui.iconos import JUGADORES

PASO = 24                       # puntos del lienzo por casilla
X0, Y0, X1, Y1 = 2, 3, 43, 41   # se recorta el campo de alrededor
ANCHO_PLANO = (X1 - X0 + 1) * PASO
ALTO_PLANO = (Y1 - Y0 + 1) * PASO
VUELTA = 6.2832

TINTA, PAPEL, CAFE = '#2a2733', '#f9f0d8', '#8a4a23'
MOSTAZA, LADRILLO = '#e8a52a', '#c24a33'
ACUARELAS = {
    'celda_propia': 'rgba(239,178,58,.62)', 'patio': 'rgba(205,187,147,.50)', 'comedor': 'rgba(127,166,80,.30)',
    'taller': 'rgba(127,166,80,.30)', 'lavanderia': 'rgba(79,169,156,.32)', 'pasillo': 'rgba(255,255,255,.45)',
    'guardias': 'rgba(74,114,184,.32)', 'cocina': 'rgba(232,121,58,.26)', 'calabozo': 'rgba(42,39,51,.22)',
}
# zona: (tamaño de la letra, inclinación)
ROTULOS = {
    'guardias': (34, -0.03), 'calabozo': (29, 0.03), 'pasillo': (38, -0.01), 'lavanderia': (38, 0.02), 'comedor': (38, -0.03),
    'cocina': (32, 0.03), 'taller': (38, -0.02), 'patio': (62, -0.03),
}
CORTOS = {'guardias': 'Guardias'}
RADIO_PIN, ALTO_PIN = 60, 92


class _Hoja:
    """Imagen con las caras. Si el plano se pinta antes de que cargue, se repite al llegar."""

    def __init__(self):
        self.imagen = None
        self.pendiente = None       # (lienzo, partida)

    def lista(self) -> bool:
        return self.imagen is not None and self.imagen.complete and self.imagen.naturalWidth > 0

    def pedir(self):
        if self.imagen is None:
            self.imagen = js.Image.new()
            self.imagen.addEventListener('load', self._al_cargar)
            self.imagen.src = HOJA

    def _al_cargar(self, _evento):
        if self.pendiente and self.pendiente[0].isConnected:
            dibujar_plano(self.pendiente[0], self.pendiente[1])
        self.pendiente = None


_hoja = _Hoja()
_trazos = {}                # tramos rectos del mapa por grupo de letras: se calculan una sola vez


def dibujar_plano(lienzo, partida):
    """Plano con las zonas, los cortes y el túnel de la partida, y dónde está cada jugador."""
    ctx = lienzo.getContext('2d')
    ctx.clearRect(0, 0, ANCHO_PLANO, ALTO_PLANO)
    ctx.lineCap = ctx.lineJoin = 'round'
    _pintar_zonas(ctx)
    _mancha_de_tinto(ctx)
    _trazar(ctx, _tramos('cCwkmfqonbtlearszpjh', False), 15, 'rgba(42,39,51,.17)', 0)
    _trazar(ctx, _tramos('=', True), 4, '#6d6a72', 3)
    _puas(ctx)
    _trazar(ctx, _tramos('M', True), 13, '#8a3b2d', 3)
    _trazar(ctx, _tramos('#', True), 9, TINTA, 2)
    _trazar(ctx, _tramos('#', True), 2.5, 'rgba(42,39,51,.55)', 9)
    _puertas_y_cortes(ctx, partida.mapa)
    _dibujar_tunel(ctx, partida.tunel)
    _dibujar_rotulos(ctx)
    _dibujar_jugadores(ctx, partida)
    if not _hoja.lista():
        _hoja.pendiente = (lienzo, partida)
        _hoja.pedir()


# --- Trazo a mano ---

def _punto(x: float, y: float) -> tuple:
    return ((x - X0) * PASO, (y - Y0) * PASO)


def _pulso(n: int, fuerza: float) -> float:
    """Temblor del pulso: siempre el mismo para el mismo trazo."""
    return ((n * 7919 + n * n * 31 + 1013) % 97 / 96 - 0.5) * 2 * fuerza


def _tramos(letras: str, de_pie: bool) -> list:
    """Tramos (x0, y0, x1, y1), en casillas, que forman esas letras a lo largo; con `de_pie`, también hacia abajo."""
    if letras in _trazos:
        return _trazos[letras]
    tramos = []
    for y in range(Y0, Y1 + 1):
        x = X0
        while x <= X1:
            inicio = x
            while x <= X1 and FILAS[y][x] in letras:
                x += 1
            if x - inicio > (1 if de_pie else 0):
                tramos.append((inicio, y, x - 1, y))
            x += 1
    if de_pie:
        for x in range(X0, X1 + 1):
            y = Y0
            while y <= Y1:
                inicio = y
                while y <= Y1 and FILAS[y][x] in letras:
                    y += 1
                if y - inicio > 1:
                    tramos.append((x, inicio, x, y - 1))
                y += 1
    _trazos[letras] = tramos
    return tramos


def _trazar(ctx, tramos: list, grueso: float, tono: str, temblor: float):
    ctx.beginPath()
    for n, (x0, y0, x1, y1) in enumerate(tramos):
        ax, ay = _punto(x0 + 0.5, y0 + 0.5)
        bx, by = _punto(x1 + 0.5, y1 + 0.5)
        n = n * 6 + int(temblor)
        ctx.moveTo(ax + _pulso(n, temblor), ay + _pulso(n + 1, temblor))
        ctx.quadraticCurveTo((ax + bx) / 2 + _pulso(n + 2, temblor * 1.6), (ay + by) / 2 + _pulso(n + 3, temblor * 1.6),
                             bx + _pulso(n + 4, temblor), by + _pulso(n + 5, temblor) + 0.01)
    ctx.strokeStyle = tono
    ctx.lineWidth = grueso
    ctx.stroke()


def _equis(ctx, px: float, py: float, r: float):
    ctx.moveTo(px - r, py - r)
    ctx.lineTo(px + r, py + r)
    ctx.moveTo(px + r, py - r)
    ctx.lineTo(px - r, py + r)


# --- Capas ---

def _pintar_zonas(ctx):
    """Acuarela: el color se sale un poco de la raya."""
    for n, (zona, x0, y0, x1, y1) in enumerate(ZONAS):
        if zona not in ACUARELAS:
            continue
        ax, ay = _punto(x0, y0)
        bx, by = _punto(x1 + 1, y1 + 1)
        n *= 11
        ctx.beginPath()
        ctx.moveTo(ax + _pulso(n, 6), ay + _pulso(n + 1, 6))
        ctx.quadraticCurveTo((ax + bx) / 2, ay + _pulso(n + 2, 9), bx + _pulso(n + 3, 6), ay + _pulso(n + 4, 6))
        ctx.quadraticCurveTo(bx + _pulso(n + 5, 9), (ay + by) / 2, bx + _pulso(n + 6, 6), by + _pulso(n + 7, 6))
        ctx.quadraticCurveTo((ax + bx) / 2, by + _pulso(n + 8, 9), ax + _pulso(n + 9, 6), by + _pulso(n + 10, 6))
        ctx.closePath()
        ctx.fillStyle = ACUARELAS[zona]
        ctx.fill()


def _mancha_de_tinto(ctx):
    px, py = _punto(13.5, 33.4)
    ctx.strokeStyle = 'rgba(122,70,34,.16)'
    for radio, grueso, desde, hasta in ((62, 10, 0.3, 5.9), (57, 3, 1.4, 7.0)):
        ctx.beginPath()
        ctx.arc(px, py, radio, desde, hasta)
        ctx.lineWidth = grueso
        ctx.stroke()


def _puas(ctx):
    """Las equis del alambre, una casilla sí y otra no."""
    ctx.beginPath()
    for x0, y0, x1, y1 in _tramos('=', True):
        for paso in range(1, x1 - x0 + y1 - y0, 2):
            px, py = _punto((x0 + paso if y0 == y1 else x0) + 0.5, (y0 if y0 == y1 else y0 + paso) + 0.5)
            _equis(ctx, px, py, 6)
    ctx.strokeStyle = '#6d6a72'
    ctx.lineWidth = 2.5
    ctx.stroke()


def _puertas_y_cortes(ctx, mapa):
    for x, y, _ in mapa.puertas:
        px, py = _punto(x + 0.5, y + 0.5)
        dx, dy = (9, 0) if FILAS[y][x - 1] in '#MP' or FILAS[y][x + 1] in '#MP' else (0, 9)
        for grueso, tono in ((18, TINTA), (11, MOSTAZA if mapa.puerta_abierta(x, y) else LADRILLO)):
            ctx.beginPath()
            ctx.moveTo(px - dx, py - dy)
            ctx.lineTo(px + dx, py + dy)
            ctx.strokeStyle = tono
            ctx.lineWidth = grueso
            ctx.stroke()
    for x, y in mapa.cortes:
        px, py = _punto(x + 0.5, y + 0.5)
        for grueso, tono in ((15, PAPEL), (7, LADRILLO)):
            ctx.beginPath()
            _equis(ctx, px, py, 12)
            ctx.strokeStyle = tono
            ctx.lineWidth = grueso
            ctx.stroke()


def _dibujar_tunel(ctx, tunel):
    celdas = [(HUECO[0], HUECO[1])] + [(x, y) for x, y in tunel.cavadas]
    for grueso, tono in ((24, CAFE), (15, '#c08a5a')):
        ctx.beginPath()
        for n, (x, y) in enumerate(celdas):
            px, py = _punto(x + 0.5, y + 0.5)
            ctx.moveTo(px, py)
            ctx.lineTo(px + 0.01, py)
            for ox, oy in celdas[:n]:
                if abs(ox - x) + abs(oy - y) == 1:
                    ctx.moveTo(px, py)
                    ctx.lineTo(px + (ox - x) * PASO, py + (oy - y) * PASO)
        ctx.strokeStyle = tono
        ctx.lineWidth = grueso
        ctx.stroke()
    px, py = _punto(HUECO[0] + 0.5, HUECO[1] + 0.5)
    ctx.beginPath()
    ctx.arc(px, py, 9, 0, VUELTA)
    ctx.fillStyle = CAFE if tunel.golpes else PAPEL
    ctx.fill()


def _dibujar_rotulos(ctx):
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    for zona, x0, y0, x1, y1 in ZONAS:
        if zona not in ROTULOS:
            continue
        letra, giro = ROTULOS[zona]
        px, py = _punto((x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2)
        texto = CORTOS.get(zona, NOMBRES_ZONA[zona])
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(giro)
        ctx.font = "%dpx Bungee, sans-serif" % letra if zona == 'patio' else "700 %dpx Rubik, sans-serif" % letra
        ctx.lineWidth = 11
        ctx.strokeStyle = 'rgba(253,246,228,.92)'
        ctx.strokeText(texto, 0, 0)
        ctx.fillStyle = TINTA
        ctx.fillText(texto, 0, 0)
        ctx.restore()


def _dibujar_jugadores(ctx, partida):
    for otro in getattr(partida, 'companeros', ()):
        if otro.estado != 'libre':
            _pin(ctx, JUGADORES[otro.i], otro.x, otro.y, 48, '#1f6a63')
    _pin(ctx, JUGADORES[getattr(partida, 'yo', 0)], partida.jugador.x, partida.jugador.y, RADIO_PIN, LADRILLO)


def _pin(ctx, quien: str, x: float, y: float, radio: int, tono: str):
    """Chinche con la cara de alguien, clavada donde está."""
    px, py = _punto(x, y)
    alto = ALTO_PIN * radio / RADIO_PIN
    cy = max(radio + 6, py - alto)
    ctx.fillStyle = 'rgba(42,39,51,.28)'
    ctx.beginPath()
    ctx.ellipse(px, py + 1, 17, 7, 0, 0, VUELTA)
    ctx.fill()
    ctx.fillStyle = tono
    ctx.beginPath()
    ctx.moveTo(px, py)
    ctx.lineTo(px - radio * 0.62, cy + radio * 0.6)
    ctx.lineTo(px + radio * 0.62, cy + radio * 0.6)
    ctx.closePath()
    ctx.fill()
    for r, color in ((radio, tono), (radio - 6, '#fdf5df')):
        ctx.beginPath()
        ctx.arc(px, cy, r, 0, VUELTA)
        ctx.fillStyle = color
        ctx.fill()
    if _hoja.lista() and quien in PUESTOS:
        columna, fila = PUESTOS[quien]
        ctx.save()
        ctx.clip()              # el último círculo: la cara no se sale del chinche
        lado = radio * 2
        ctx.drawImage(_hoja.imagen, columna * CELDA, fila * CELDA, CELDA, CELDA, px - radio, cy - radio * 0.98, lado, lado)
        ctx.restore()
