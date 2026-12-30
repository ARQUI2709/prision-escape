"""El mapa dibujado a mano que acompaña al plan de fuga."""
from juego.datos.mapa_patio4 import FILAS, HUECO, NOMBRES_ZONA, ZONAS
from juego.datos.sprites import SPRITES

PASO = 18                       # píxeles por casilla
X0, Y0, X1, Y1 = 2, 3, 43, 41   # se recorta el campo de alrededor
ANCHO_PLANO = (X1 - X0 + 1) * PASO
ALTO_PLANO = (Y1 - Y0 + 1) * PASO
LETRA = 30
LETRA_CHICA = 24              # para cuartos angostos

COLORES = {
    '#': '#1d1b26', 'M': '#1d1b26', '=': '#7d7460', 'D': '#e0a52e', 'P': '#e0a52e', 'G': '#b5452c',
}
COLOR_ZONA = {
    'celda_propia': '#e9c469', 'patio': '#dcd0a8', 'comedor': '#d9e0c4', 'taller': '#d9e0c4',
    'lavanderia': '#d9e0c4', 'guardias': '#e3b7a4', 'cocina': '#e3b7a4', 'calabozo': '#e3b7a4',
}
ROTULOS = ('guardias', 'calabozo', 'pasillo', 'lavanderia', 'comedor', 'cocina', 'taller', 'patio')
CORTOS = {'guardias': 'Guardias'}
ANGOSTOS = ('guardias', 'calabozo', 'cocina')
MUEBLE = 'rgba(29,27,38,.16)'


def _esquina(x: float, y: float) -> tuple:
    return ((x - X0) * PASO, (y - Y0) * PASO)


def dibujar_plano(lienzo, hoja, partida):
    """Plano con las zonas, los cortes y el túnel de la partida, y la posición del jugador."""
    ctx = lienzo.getContext('2d')
    ctx.fillStyle = '#efe3c3'
    ctx.fillRect(0, 0, ANCHO_PLANO, ALTO_PLANO)
    for zona, x0, y0, x1, y1 in reversed(ZONAS):
        if zona in COLOR_ZONA:
            px, py = _esquina(x0, y0)
            ctx.fillStyle = COLOR_ZONA[zona]
            ctx.fillRect(px, py, (x1 - x0 + 1) * PASO, (y1 - y0 + 1) * PASO)
    _dibujar_paredes(ctx, partida)
    _dibujar_rotulos(ctx)
    _dibujar_tunel(ctx, partida)
    _dibujar_jugador(ctx, hoja, partida.jugador)


def _dibujar_paredes(ctx, partida):
    for y in range(Y0, Y1 + 1):
        fila = FILAS[y]
        for x in range(X0, X1 + 1):
            letra = fila[x]
            if letra in '.,"~H':
                continue
            px, py = _esquina(x, y)
            if letra == '=':
                ctx.fillStyle = '#b5452c' if (x, y) in partida.mapa.cortes else COLORES['=']
                ctx.fillRect(px + 5, py + 5, PASO - 10, PASO - 10)
            elif letra in COLORES:
                ctx.fillStyle = COLORES[letra]
                ctx.fillRect(px, py, PASO, PASO)
            else:
                ctx.fillStyle = MUEBLE
                ctx.fillRect(px + 2, py + 2, PASO - 4, PASO - 4)


def _dibujar_rotulos(ctx):
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.lineJoin = 'round'
    ctx.lineWidth = 7
    for zona, x0, y0, x1, y1 in ZONAS:
        if zona not in ROTULOS:
            continue
        px, py = _esquina((x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2)
        texto = CORTOS.get(zona, NOMBRES_ZONA[zona])
        ctx.font = "700 %dpx 'Pixelify Sans', sans-serif" % (LETRA_CHICA if zona in ANGOSTOS else LETRA)
        ctx.strokeStyle = '#efe3c3'
        ctx.strokeText(texto, px, py)
        ctx.fillStyle = '#1d1b26'
        ctx.fillText(texto, px, py)


def _dibujar_tunel(ctx, partida):
    ctx.fillStyle = '#8a4a23'
    for x, y in partida.tunel.cavadas:
        px, py = _esquina(x, y)
        ctx.fillRect(px + 1, py + 1, PASO - 2, PASO - 2)
    px, py = _esquina(HUECO[0], HUECO[1])
    ctx.lineWidth = 3
    ctx.strokeStyle = '#8a4a23'
    ctx.strokeRect(px + 2, py + 2, PASO - 4, PASO - 4)


def _dibujar_jugador(ctx, hoja, jugador):
    px, py = _esquina(jugador.x, jugador.y)
    ctx.fillStyle = 'rgba(181,69,44,.28)'
    ctx.beginPath()
    ctx.arc(px, py, 34, 0, 6.2832)
    ctx.fill()
    ctx.strokeStyle = '#b5452c'
    ctx.lineWidth = 4
    ctx.stroke()
    sx, sy, ancho, _ = SPRITES['jugador_abajo_0']
    ctx.imageSmoothingEnabled = False
    ctx.drawImage(hoja, sx, sy + 1, ancho, 15, px - 24, py - 24, 48, 45)
