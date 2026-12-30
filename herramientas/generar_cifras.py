"""Dibuja 2, 5, B y C para Pixelify Sans (los originales se confunden con S, 8 y G) y los deja en base64.

Uso: python3 generar_cifras.py    (requiere fonttools y brotli)
"""
import base64
import io

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

LETRAS = {
    '2': ('.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####'),
    '5': ('#####', '#....', '####.', '....#', '....#', '#...#', '.###.'),
    'B': ('####.', '#...#', '#...#', '####.', '#...#', '#...#', '####.'),
    'C': ('.###.', '#...#', '#....', '#....', '#....', '#...#', '.###.'),
}
# Rejilla medida en cada peso: avance, origen x e y, salto x e y, ancho y alto del píxel
PESOS = {400: (586, 60, -12, 91, 90.5, 101, 100), 700: (603, 61, -11, 88.25, 85.3, 128, 137)}


def dibujar(filas, medidas):
    _, ox, oy, sx, sy, ancho, alto = medidas
    pluma = TTGlyphPen(None)
    for fila, puntos in enumerate(filas):
        columna = 0
        while columna < 5:
            if puntos[columna] != '#':
                columna += 1
                continue
            inicio = columna
            while columna < 5 and puntos[columna] == '#':
                columna += 1
            x0, x1 = round(ox + inicio * sx), round(ox + (columna - 1) * sx + ancho)
            y0 = round(oy + (6 - fila) * sy)
            y1 = y0 + alto
            pluma.moveTo((x0, y0))
            for punto in ((x0, y1), (x1, y1), (x1, y0)):
                pluma.lineTo(punto)
            pluma.closePath()
    glifo = pluma.glyph()
    glifo.flags[0] |= 0x40      # los rectángulos se montan a propósito
    return glifo


for peso, medidas in PESOS.items():
    fb = FontBuilder(1000, isTTF=True)
    nombres = {c: 'g%d' % ord(c) for c in LETRAS}
    fb.setupGlyphOrder(['.notdef'] + list(nombres.values()))
    fb.setupCharacterMap({ord(c): n for c, n in nombres.items()})
    glifos = {n: dibujar(LETRAS[c], medidas) for c, n in nombres.items()}
    glifos['.notdef'] = TTGlyphPen(None).glyph()
    fb.setupGlyf(glifos)
    fb.setupHorizontalMetrics({n: (medidas[0], 0 if n == '.notdef' else glifos[n].xMin if hasattr(glifos[n], 'xMin') else medidas[1]) for n in glifos})
    fb.setupHorizontalHeader(ascent=920, descent=-280)
    fb.setupNameTable({'familyName': 'Patio Cifras', 'styleName': 'Bold' if peso == 700 else 'Regular'})
    fb.setupOS2(sTypoAscender=920, sTypoDescender=-280, usWinAscent=920, usWinDescent=280, usWeightClass=peso)
    fb.setupPost(keepGlyphNames=False)
    salida = io.BytesIO()
    fb.font.flavor = 'woff2'
    fb.save(salida)
    print(peso, len(salida.getvalue()), base64.b64encode(salida.getvalue()).decode())
