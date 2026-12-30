"""Dibuja todo el arte de Fuga del Patio 4.

Genera, siempre igual:
  recursos/sprites.png        hoja única de sprites
  juego/datos/sprites.py      coordenadas de cada sprite
  recursos/iconos/*.png       íconos de la aplicación
  recursos/portada.png        ilustración de la pantalla de título

Uso: python3 herramientas/generar_sprites.py
Los sprites son plantillas de texto (una letra = un color) o formas dibujadas píxel a píxel.
"""

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from juego.datos.objetos import OBJETOS  # noqa: E402

# ---------------------------------------------------------------- paleta

PALETA = {
    'K': '#1d1b26',  # tinta (contornos)
    'k': '#3a3546',  # tinta clara
    '0': '#575263',  # gris oscuro
    '1': '#7f7a85',  # gris medio
    '2': '#a59f9c',  # gris claro
    '3': '#cbc4b4',  # gris crema
    'W': '#fff8e4',  # blanco cálido
    'C': '#f3e6c4',  # crema
    'c': '#d9c295',  # crema en sombra
    'b': '#ad8f66',  # beige oscuro
    'Y': '#f8d06a',  # mostaza con luz
    'M': '#e0a52e',  # mostaza
    'm': '#ad701f',  # mostaza en sombra
    'O': '#dd7442',  # naranja quemado
    'R': '#b5452c',  # ladrillo
    'r': '#7d2c28',  # ladrillo en sombra
    'A': '#7cc4ac',  # verde agua con luz
    'T': '#3c8d84',  # verde agua
    't': '#265f61',  # verde agua en sombra
    'N': '#141a33',  # noche
    'n': '#2b3a6e',  # azul de guardia
    'B': '#3f5a98',  # azul medio
    'L': '#8db0d4',  # celeste
    'V': '#93b452',  # verde con luz
    'G': '#5f8c3f',  # verde
    'g': '#3d6234',  # verde en sombra
    'E': '#bd8452',  # madera clara
    'D': '#8b5a38',  # madera
    'd': '#5f3b2b',  # madera oscura
    'e': '#432a22',  # tierra oscura
    'P': '#f2bf90',  # piel clara
    'p': '#cf8f5f',  # piel media
    'q': '#9c623f',  # piel oscura
    'x': '#6d4129',  # piel oscura en sombra
    'I': '#e8998a',  # rosado
}

# Tonos de piso: bajo contraste a propósito, para que resalten personajes y objetos.
TONOS_PISO = {
    'celda': ('#a49c8d', '#978f82', '#aea697', '#847c72'),
    'pasillo': ('#d2c5a4', '#c6b893', '#dbcfb1', '#b3ba9f', '#b8a883'),
    'comedor': ('#c5a583', '#bc9b79', '#ceaf8e', '#a98664'),
    'cocina': ('#c9cabc', '#b9bbae', '#d5d6c9', '#a5a89c'),
    'taller': ('#8d8683', '#827b7a', '#979089', '#716a6c'),
    'lavanderia': ('#a5c0b2', '#96b2a5', '#b1cabd', '#83a095'),
    'guardias': ('#92a0b1', '#8694a6', '#9dabbb', '#758396'),
    'patio': ('#b9b1a2', '#ada596', '#c2bbad', '#9a9286', '#c9bd98'),
    'pasto': ('#93995a', '#858c4e', '#a1a666', '#9f9360'),
    'afuera': ('#719c48', '#64903f', '#82ab54', '#4f7a38'),
    'tierra': ('#553729', '#482d23', '#64432f', '#7a5540'),
    'tunel': ('#a97c52', '#9c7049', '#b5895e', '#865d3c'),
    'tope': ('#494456', '#423d4e', '#524d60', '#5d576b'),
    'tope_ext': ('#8f8883', '#837c79', '#9a938c', '#6f6869'),
}
for _nombre, _tonos in TONOS_PISO.items():
    for _i, _color in enumerate(_tonos):
        PALETA[f'{_nombre}{_i}'] = _color
PALETA['sombra'] = '#1d1b2666'

# Tonos nocturnos, solo para la portada.
PALETA.update({
    'cielo1': '#1b2549', 'cielo2': '#26345f', 'cielo3': '#36477a', 'cerro': '#10142a',
    'muro_noche0': '#33202e', 'muro_noche1': '#5a2a33', 'muro_noche2': '#74363a',
    'piso_noche0': '#2c2d45', 'piso_noche1': '#383a55', 'piso_noche2': '#474a66',
})


def a_rgba(clave):
    if clave is None:
        return (0, 0, 0, 0)
    h = PALETA[clave][1:]
    return tuple(int(h[i:i + 2], 16) for i in range(0, len(h), 2)) + ((255,) if len(h) == 6 else ())


# ---------------------------------------------------------------- lienzo


class Dibujo:
    """Rejilla de claves de color; None es transparente."""

    def __init__(self, ancho=16, alto=16, fondo=None):
        self.ancho, self.alto = ancho, alto
        self.celdas = [[fondo] * ancho for _ in range(alto)]

    def ver(self, x, y):
        if 0 <= x < self.ancho and 0 <= y < self.alto:
            return self.celdas[y][x]
        return None

    def punto(self, x, y, color):
        if 0 <= x < self.ancho and 0 <= y < self.alto:
            self.celdas[y][x] = color
        return self

    def puntos(self, color, *pares):
        for x, y in pares:
            self.punto(x, y, color)
        return self

    def rect(self, x, y, ancho, alto, color):
        for j in range(y, y + alto):
            for i in range(x, x + ancho):
                self.punto(i, j, color)
        return self

    def marco(self, x, y, ancho, alto, color):
        self.rect(x, y, ancho, 1, color).rect(x, y + alto - 1, ancho, 1, color)
        return self.rect(x, y, 1, alto, color).rect(x + ancho - 1, y, 1, alto, color)

    def linea(self, x0, y0, x1, y1, color, grueso=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        error = dx + dy
        while True:
            self.rect(x0, y0, grueso, grueso, color)
            if (x0, y0) == (x1, y1):
                return self
            doble = 2 * error
            if doble >= dy:
                error += dy
                x0 += sx
            if doble <= dx:
                error += dx
                y0 += sy

    def elipse(self, cx, cy, rx, ry, color):
        for y in range(self.alto):
            for x in range(self.ancho):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self.celdas[y][x] = color
        return self

    def plantilla(self, filas, x=0, y=0, mapa=None):
        """Pinta un dibujo de texto; `mapa` cambia letras por claves de la paleta."""
        mapa = mapa or {}
        if isinstance(filas, str):
            filas = [f.strip() for f in filas.strip().splitlines()]
        for j, fila in enumerate(filas):
            for i, letra in enumerate(fila):
                if letra != '.':
                    self.punto(x + i, y + j, mapa.get(letra, letra))
        return self

    def pegar(self, otro, x=0, y=0):
        for j in range(otro.alto):
            for i in range(otro.ancho):
                if otro.celdas[j][i] is not None:
                    self.punto(x + i, y + j, otro.celdas[j][i])
        return self

    def contorno(self, color='K'):
        """Rodea lo dibujado con una línea de 1 px (sin diagonales)."""
        borde = [(x, y) for y in range(self.alto) for x in range(self.ancho)
                 if self.celdas[y][x] is None and any(
                     self.ver(x + i, y + j) not in (None, color)
                     for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        return self.puntos(color, *borde)

    def cambiar(self, mapa):
        self.celdas = [[mapa.get(c, c) for c in fila] for fila in self.celdas]
        return self

    def espejo(self):
        copia = Dibujo(self.ancho, self.alto)
        copia.celdas = [list(reversed(fila)) for fila in self.celdas]
        return copia

    def imagen(self):
        img = Image.new('RGBA', (self.ancho, self.alto))
        img.putdata([a_rgba(c) for fila in self.celdas for c in fila])
        return img


# ---------------------------------------------------------------- pisos


def moteado(d, tonos, azar, cantidad, margen=0):
    """Puntos sueltos de los tonos dados, para romper lo plano."""
    for _ in range(cantidad):
        x, y = azar.randrange(margen, 16 - margen), azar.randrange(margen, 16 - margen)
        d.punto(x, y, azar.choice(tonos))


GRIETA_A = ((3, 4), (4, 5), (5, 5), (6, 6), (6, 7), (7, 8), (8, 8), (9, 9), (9, 10), (10, 11), (7, 6), (8, 5))
GRIETA_B = ((12, 3), (11, 4), (11, 5), (10, 6), (9, 7), (9, 8), (8, 9), (10, 9), (11, 10))


def piso_celda(v, azar):
    d = Dibujo(fondo='celda0')
    moteado(d, ('celda1', 'celda2'), azar, 10, 1)
    d.rect(0, 15, 16, 1, 'celda1').rect(15, 0, 1, 16, 'celda1')
    if v == 1:
        d.puntos('celda3', *GRIETA_A[:8])
    elif v == 2:
        d.elipse(6, 9, 4, 2.5, 'celda1').puntos('celda1', (11, 8), (12, 10))
    elif v == 3:
        # rayitas de llevar la cuenta de los días
        for i in range(4):
            d.rect(4 + i * 2, 5, 1, 4, 'celda3')
        d.linea(3, 8, 11, 5, 'celda3')
    return d


def piso_pasillo(v, azar):
    d = Dibujo(fondo='pasillo0')
    d.rect(0, 15, 16, 1, 'pasillo1').rect(15, 0, 1, 16, 'pasillo1')
    # baldosa de cemento: rombo al centro y cuartos de rombo en las esquinas
    for i in range(4):
        d.rect(7 - i, 4 + i, 2 * i + 1, 1, 'pasillo1').rect(7 - i, 10 - i, 2 * i + 1, 1, 'pasillo1')
    d.puntos('pasillo3', (7, 5), (6, 6), (7, 6), (8, 6), (5, 7), (6, 7), (8, 7), (9, 7), (6, 8), (7, 8), (8, 8), (7, 9))
    d.punto(7, 7, 'pasillo2')
    for sx, ox in ((1, 0), (-1, 14)):
        for sy, oy in ((1, 0), (-1, 14)):
            d.puntos('pasillo3', (ox, oy), (ox + sx, oy), (ox, oy + sy))
    if v == 1:
        d.puntos('pasillo1', (3, 11), (4, 12), (5, 12), (6, 13), (4, 11))
    elif v == 2:
        d.puntos('pasillo4', (11, 1), (12, 2), (12, 3), (11, 4), (11, 5), (10, 6))
    elif v == 3:
        d.puntos('pasillo2', (2, 4), (3, 3), (11, 11), (12, 12), (12, 11)).puntos('pasillo1', (2, 12), (12, 4))
    return d


def piso_ajedrez(nombre, v, azar):
    """Baldosa de 8×8 en dos tonos."""
    a, b, luz, marca = (nombre + str(i) for i in range(4))
    d = Dibujo(fondo=a)
    d.rect(8, 0, 8, 8, b).rect(0, 8, 8, 8, b)
    d.rect(0, 0, 7, 1, luz).rect(8, 8, 7, 1, luz)
    if v == 1:
        d.puntos(marca, (3, 10), (4, 11), (4, 12), (5, 13))
    elif v == 2:
        d.puntos(marca, (10, 3), (11, 3), (12, 4), (11, 4)).puntos(luz, (10, 5))
    elif v == 3:
        d.puntos(luz, (2, 3), (3, 4), (11, 11), (12, 12)).puntos(marca, (13, 10))
    return d


def piso_cocina(v, azar):
    d = Dibujo(fondo='cocina0')
    for i in range(0, 16, 8):
        d.rect(0, i + 7, 16, 1, 'cocina1').rect(i + 7, 0, 1, 16, 'cocina1')
        d.rect(i, 0, 1, 1, 'cocina2')
    d.puntos('cocina3', (7, 7), (15, 15), (7, 15), (15, 7))
    if v == 1:
        d.puntos('pasillo1', (3, 10), (4, 10), (4, 11), (5, 11), (3, 11))
    elif v == 2:
        d.rect(8, 0, 7, 7, 'cocina2')
    elif v == 3:
        d.puntos('cocina3', (10, 2), (11, 3), (11, 4), (12, 5))
    return d


def piso_taller(v, azar):
    d = Dibujo(fondo='taller0')
    moteado(d, ('taller1', 'taller2'), azar, 14)
    if v == 1:
        d.elipse(9, 8, 4, 2.6, 'taller1').elipse(9, 8, 2, 1, 'taller3')
    elif v == 2:
        d.puntos('E', (4, 5), (6, 4), (10, 10)).puntos('comedor3', (5, 6), (11, 9), (3, 12), (12, 4))
    elif v == 3:
        d.puntos('taller3', *GRIETA_B)
    return d


def piso_lavanderia(v, azar):
    d = Dibujo(fondo='lavanderia0')
    for i in (3, 7, 11, 15):
        d.rect(0, i, 16, 1, 'lavanderia1').rect(i, 0, 1, 16, 'lavanderia1')
    if v == 1:
        d.rect(4, 4, 3, 3, 'lavanderia2').rect(8, 8, 3, 3, 'lavanderia1')
    elif v == 2:
        d.puntos('lavanderia2', (5, 9), (6, 9), (7, 9), (8, 10), (6, 10), (7, 10), (5, 10)).punto(6, 8, 'W')
    elif v == 3:
        d.rect(12, 0, 3, 3, 'lavanderia2').rect(0, 8, 3, 3, 'lavanderia3')
    return d


def piso_patio(v, azar):
    d = Dibujo(fondo='patio0')
    moteado(d, ('patio1', 'patio2'), azar, 14)
    if v == 1:
        d.puntos('patio3', (2, 3), (3, 4), (4, 4), (5, 5), (6, 6), (6, 7), (7, 8), (8, 8), (9, 9), (7, 5), (8, 4)).puntos('pasto1', (5, 6), (8, 7))
    elif v == 2:
        # resto de pintura de cancha, muy gastada
        for y, (a, b) in enumerate(((3, 9), (2, 12), (4, 13))):
            for x in range(a, b):
                if azar.random() < 0.7:
                    d.punto(x, y + 6, 'patio4')
    elif v == 3:
        d.elipse(9, 6, 3.4, 2, 'patio1').puntos('patio3', (3, 11), (4, 12), (5, 12), (6, 13))
    return d


def mata(d, x, y, tono, luz):
    d.puntos(tono, (x, y), (x + 1, y - 1), (x + 2, y), (x + 1, y)).punto(x + 1, y - 2, luz)


def piso_pasto(v, azar):
    d = Dibujo(fondo='pasto0')
    moteado(d, ('pasto1', 'pasto2'), azar, 18)
    if v == 0:
        d.puntos('pasto1', (4, 6), (5, 5), (11, 12), (12, 11))
    elif v == 1:
        mata(d, 4, 8, 'pasto1', 'pasto2')
        mata(d, 10, 12, 'pasto1', 'pasto2')
    elif v == 2:
        d.elipse(8, 8, 4.6, 2.6, 'pasto3').puntos('pasto1', (6, 7), (10, 9), (4, 8), (11, 6), (7, 10))
    elif v == 3:
        d.puntos('2', (9, 6), (10, 6)).puntos('1', (9, 7), (10, 7), (11, 7))
        mata(d, 3, 12, 'pasto1', 'pasto2')
    return d


def piso_afuera(v, azar):
    d = Dibujo(fondo='afuera0')
    moteado(d, ('afuera1', 'afuera2'), azar, 18)
    if v == 1:
        mata(d, 3, 7, 'afuera3', 'afuera2')
        mata(d, 10, 12, 'afuera3', 'afuera2')
    elif v == 2:
        d.puntos('W', (5, 5), (4, 6), (6, 6), (5, 7)).punto(5, 6, 'M').punto(5, 8, 'afuera3')
        d.puntos('W', (11, 10), (10, 11), (12, 11), (11, 12)).punto(11, 11, 'M').punto(11, 13, 'afuera3')
    elif v == 3:
        mata(d, 6, 10, 'afuera3', 'afuera2')
        d.puntos('I', (11, 4), (12, 5), (10, 5), (11, 6)).punto(11, 5, 'Y')
    return d


def tierra(v, azar):
    d = Dibujo(fondo='tierra0')
    moteado(d, ('tierra1', 'tierra1', 'tierra2'), azar, 34)
    if v == 1:
        d.puntos('tierra3', (4, 5), (5, 5), (4, 6)).puntos('tierra1', (5, 6), (4, 7), (5, 7))
        d.puntos('tierra3', (11, 11)).punto(12, 12, 'tierra1')
    elif v == 2:
        # raíz
        d.puntos('tierra3', (2, 3), (3, 4), (4, 4), (5, 5), (6, 5), (7, 6), (5, 6), (4, 7))
    elif v == 3:
        # un huesito: algún perro lo intentó primero
        d.puntos('tierra3', (6, 9), (7, 8), (8, 8), (9, 7), (5, 9), (6, 10), (9, 6), (10, 7)).punto(7, 8, 'b')
    return d


def tunel(v, azar):
    d = Dibujo(fondo='tunel0')
    moteado(d, ('tunel1', 'tunel2'), azar, 22)
    if v == 1:
        d.puntos('tunel3', (4, 5), (5, 5), (11, 10), (12, 10), (11, 11))
    elif v == 2:
        d.puntos('tunel3', (3, 11), (4, 10), (5, 10), (10, 4), (11, 4)).puntos('tunel2', (4, 11), (10, 5))
    elif v == 3:
        d.puntos('1', (7, 8), (8, 8)).puntos('2', (7, 7)).punto(8, 9, 'tunel3').punto(7, 9, 'tunel3')
    return d


def dibujar_pisos():
    pisos = {
        'piso_celda': piso_celda, 'piso_pasillo': piso_pasillo,
        'piso_comedor': lambda v, a: piso_ajedrez('comedor', v, a), 'piso_cocina': piso_cocina,
        'piso_taller': piso_taller, 'piso_lavanderia': piso_lavanderia,
        'piso_guardias': lambda v, a: piso_ajedrez('guardias', v, a), 'piso_patio': piso_patio,
        'piso_pasto': piso_pasto, 'piso_afuera': piso_afuera, 'tierra': tierra, 'tunel': tunel,
    }
    return {f'{nombre}_{v}': pintar(v, random.Random(f'{nombre}{v}'))
            for nombre, pintar in pisos.items() for v in range(4)}


# ---------------------------------------------------------------- muros, malla y puertas


def muro_tope():
    d = Dibujo(fondo='tope0')
    moteado(d, ('tope1', 'tope2'), random.Random('tope'), 16)
    return d


def muro_frente():
    d = Dibujo()
    d.rect(0, 0, 16, 1, 'tope3').rect(0, 1, 16, 1, 'K')
    d.rect(0, 2, 16, 8, 'C').rect(0, 2, 16, 1, 'c')
    d.rect(0, 10, 16, 1, 't').rect(0, 11, 16, 4, 'T').rect(0, 11, 16, 1, 'A').rect(0, 15, 16, 1, 'K')
    # desgaste: descascarado y raspones
    d.puntos('c', (4, 7), (5, 7), (5, 8)).puntos('W', (11, 4), (12, 4)).puntos('t', (9, 13), (10, 13))
    return d


def muro_ext_tope():
    """Remate de cemento con vidrios de botella, como en tanto muro de barrio."""
    d = Dibujo(fondo='tope_ext0')
    moteado(d, ('tope_ext1', 'tope_ext2'), random.Random('vidrios'), 14)
    for x, y, claro, medio in ((3, 1, 'A', 'T'), (10, 4, 'V', 'G'), (4, 9, 'E', 'D'), (11, 12, 'A', 'T')):
        d.puntos(claro, (x, y), (x, y + 1), (x - 1, y + 2), (x, y + 2)).puntos(medio, (x + 1, y + 1), (x + 1, y + 2))
        d.rect(x - 1, y + 3, 4, 1, 'tope_ext3')
    return d


def muro_ext_frente():
    d = Dibujo(fondo='R')
    for y in range(2, 16):
        hilada = (y - 2) // 3
        if (y - 2) % 3 == 2:
            d.rect(0, y, 16, 1, 'r')
        else:
            for x in range(16):
                if (x + (hilada % 2) * 4) % 8 == 7:
                    d.punto(x, y, 'r')
    d.puntos('O', (0, 2), (1, 2), (8, 2), (9, 2), (4, 5), (5, 5), (12, 5), (0, 8), (9, 8), (5, 11), (12, 11), (13, 11))
    d.rect(0, 0, 16, 1, 'tope_ext2').rect(0, 1, 16, 1, 'K').rect(0, 15, 16, 1, 'K')
    return d


def malla_h():
    d = Dibujo()
    # rombos del tejido
    for y in range(4, 13):
        for x in range(16):
            if (x + y) % 4 == 0:
                d.punto(x, y, '3')
            elif (x - y) % 4 == 0:
                d.punto(x, y, '1')
    d.rect(0, 3, 16, 1, '3').rect(0, 4, 16, 1, '0').rect(0, 13, 16, 1, '2').rect(0, 14, 16, 1, 'k')
    # alambre de púas
    d.rect(0, 1, 16, 1, '0').puntos('k', (3, 0), (4, 2), (7, 0), (8, 2), (11, 0), (12, 2), (15, 0))
    return d.rect(0, 0, 2, 15, '3').rect(1, 0, 1, 15, '0').rect(0, 15, 2, 1, 'K')


def malla_v():
    d = Dibujo()
    # tejido visto casi de canto: baranda clara a la izquierda, sombra a la derecha
    d.rect(5, 0, 1, 16, '3').rect(10, 0, 1, 16, 'k')
    for y in range(16):
        d.punto(6 + y % 4, y, '2').punto(9 - y % 4, y, '1')
    d.puntos('0', (4, 7), (11, 5), (4, 13), (11, 11))
    return d.rect(5, 0, 6, 3, 'K').rect(6, 0, 4, 2, '3').rect(8, 0, 2, 2, '2')


def malla_esquina():
    d = Dibujo()
    d.rect(1, 0, 14, 16, 'K').rect(2, 1, 12, 5, 'tope_ext2').rect(2, 1, 12, 1, '3')
    d.rect(2, 6, 12, 9, 'tope_ext0').rect(12, 6, 2, 9, 'tope_ext3').rect(2, 6, 12, 1, 'tope_ext3')
    d.puntos('tope_ext3', (4, 9), (5, 10), (5, 11), (9, 13)).puntos('0', (4, 3), (6, 2), (8, 4), (10, 3), (11, 4))
    return d


def malla_cortada_h():
    d = malla_h()
    # boquete: el tejido abierto hacia los lados, con las puntas dobladas
    for y, (a, b) in enumerate(((6, 10), (5, 11), (4, 12), (4, 12), (4, 13), (3, 13), (3, 13), (3, 13), (3, 14), (3, 14), (3, 14))):
        d.rect(a, y + 5, b - a, 1, None)
    d.puntos('W', (5, 5), (4, 6), (3, 8), (10, 5), (11, 6), (12, 8), (3, 11), (13, 11))
    return d.puntos('2', (6, 6), (5, 7), (4, 9), (10, 7), (11, 9), (4, 12), (12, 12), (3, 13), (13, 13))


def malla_cortada_v():
    d = malla_v()
    d.rect(4, 4, 8, 10, None)
    d.puntos('W', (5, 4), (4, 5), (10, 4), (11, 5), (4, 13), (11, 13))
    return d.puntos('2', (6, 4), (3, 6), (9, 4), (12, 6), (5, 13), (10, 13), (3, 12), (12, 12))


def dintel(d, color='0'):
    """Remate y marco superior, alineado con muro_frente."""
    return d.rect(0, 0, 16, 1, 'tope3').rect(0, 1, 16, 1, 'K').rect(0, 2, 16, 1, color)


def puerta_celda(abierta=False):
    d = Dibujo(fondo=None if abierta else 'k')
    dintel(d, '1').rect(0, 2, 1, 14, '1').rect(15, 2, 1, 14, '0')
    if abierta:
        for x in (1, 3):
            d.rect(x, 3, 1, 12, '3').rect(x + 1, 3, 1, 12, 'K')
        return d.rect(1, 8, 4, 1, '1').rect(1, 15, 4, 1, 'K').rect(5, 3, 10, 1, 'sombra')
    for x in (2, 5, 8, 11):
        d.rect(x, 3, 1, 12, '3').rect(x + 1, 3, 1, 12, '1')
    d.rect(1, 6, 14, 1, '2').rect(1, 7, 14, 1, '0').rect(1, 14, 14, 1, '1').rect(0, 15, 16, 1, 'K')
    return d.rect(12, 7, 3, 4, 'M').rect(12, 10, 3, 1, 'm').punto(13, 8, 'K')


def puerta_patio(abierta=False):
    d = Dibujo(fondo=None if abierta else 'T')
    dintel(d, 't').rect(0, 2, 1, 14, 't').rect(15, 2, 1, 14, 't')
    if abierta:
        d.rect(1, 3, 2, 12, 'T').rect(1, 3, 1, 12, 'A').rect(13, 3, 2, 12, 'T').rect(12, 3, 1, 12, 'K').rect(3, 3, 1, 12, 'K')
        return d.rect(4, 3, 8, 1, 'sombra').rect(0, 15, 4, 1, 'K').rect(12, 15, 4, 1, 'K')
    d.rect(1, 3, 14, 1, 'A').rect(2, 4, 12, 4, 'k')
    for x in (3, 6, 9, 12):
        d.rect(x, 4, 1, 4, 'A')
    d.rect(1, 8, 14, 1, 'A').rect(3, 10, 10, 3, 't').rect(3, 12, 10, 1, 'A').rect(0, 15, 16, 1, 'K')
    return d.rect(13, 9, 2, 2, 'M').punto(14, 10, 'm')


def puerta_guardias(abierta=False):
    d = Dibujo(fondo=None if abierta else 'B')
    dintel(d, 'n').rect(0, 2, 1, 14, 'n').rect(15, 2, 1, 14, 'n')
    if abierta:
        d.rect(1, 3, 3, 12, 'B').rect(1, 3, 1, 12, 'L').rect(4, 3, 1, 12, 'K').punto(3, 9, 'Y')
        return d.rect(5, 3, 10, 1, 'sombra').rect(0, 15, 5, 1, 'K')
    d.rect(1, 3, 14, 1, 'L').rect(14, 4, 1, 11, 'n').rect(4, 5, 8, 3, 'K').rect(5, 5, 6, 2, 'L').puntos('W', (6, 5), (7, 5), (6, 6))
    d.rect(1, 11, 14, 2, 'M')
    for x in range(2, 15, 4):
        d.puntos('K', (x, 11), (x + 1, 11), (x - 1, 12), (x, 12))
    return d.rect(12, 9, 2, 1, 'Y').rect(0, 15, 16, 1, 'K')


def puerta_vertical(claro, medio, oscuro, abierta=False):
    """Hoja vista de canto, para una puerta en un muro que corre de arriba abajo."""
    d = Dibujo()
    if abierta:
        d.rect(1, 1, 14, 5, 'K').rect(2, 2, 12, 1, claro).rect(2, 3, 12, 2, medio).punto(3, 3, 'Y')
        return d.rect(2, 6, 12, 1, 'sombra')
    d.rect(4, 0, 8, 16, 'K').rect(5, 0, 2, 16, claro).rect(7, 0, 3, 16, medio).rect(10, 0, 1, 16, oscuro)
    return d.rect(5, 4, 6, 1, oscuro).rect(5, 11, 6, 1, oscuro).rect(3, 7, 2, 2, 'Y').rect(11, 7, 2, 2, 'm')


def dibujar_estructura():
    sprites = {f.__name__: f() for f in (
        muro_tope, muro_frente, muro_ext_tope, muro_ext_frente,
        malla_h, malla_v, malla_esquina, malla_cortada_h, malla_cortada_v)}
    for tipo, pintar, tonos in (('celda', puerta_celda, '310'), ('patio', puerta_patio, 'ATt'), ('guardias', puerta_guardias, 'LBn')):
        for sufijo, abierta in (('', False), ('_abierta', True)):
            sprites[f'puerta_{tipo}{sufijo}'] = pintar(abierta)
            sprites[f'puerta_{tipo}{sufijo}_v'] = puerta_vertical(*tonos, abierta)
    return sprites


# ---------------------------------------------------------------- muebles

CAMA_CABECERA = '''
.KKKKKKKKKKKKKK.
.K222222222221K.
.K2K1K1K1K1K10K.
.KKKKKKKKKKKKKK.
.KKWWWWWWWWWCKK.
.KWWWWWWWWWWCCK.
.KWWCWWWWWWCCcK.
.KWWWWWWWWCCCcK.
.KcCCCCCCCCccbK.
.KKccccccccccKK.
.KCCCCCCCCCCCcK.
.KcccccccccccbK.
.KATTTTTTTTTTtK.
.KTTTTTTTTTTTtK.
.KOOOOOOOOOOORK.
.KCCCCCCCCCCCcK.
'''

CAMA_PIES = '''
.KOOOOOOOOOOORK.
.KATTTTTTTTTTtK.
.KTTTTTTTTtTTtK.
.KTTTtTTTTtTTtK.
.KTTTtTTTTTTTtK.
.KOOOOOOOOOOORK.
.KCCCCCCCCCCCcK.
.KOOOOOOOOOOORK.
.KTTTTTTTTTTTtK.
.KttttttttttttK.
.KKKKKKKKKKKKKK.
.K222222222221K.
.K2K1K1K1K1K10K.
.K100000000000K.
.KKKKKKKKKKKKKK.
.KK..........KK.
'''

SANITARIO = '''
....KKKKKKKK....
...KWWWWWWWCK...
...KWWWWW11CK...
...KCCCCCCCcK...
...KccccccccK...
...KKKKKKKKKK...
..KWWWWWWWWWCK..
..KWWKKKKKKWCK..
..KWKLLLLLLKcK..
..KWKBLLLLBKcK..
..KWWKBBBBKCcK..
...KWWKKKKCcK...
...KCWWWWCCcK...
....KCCCCcbK....
.....KcccbK.....
.....KKKKKK.....
'''

CAJON = '''
................
.KKKKKKKKKKKKKK.
.KEEEEEEEEEEEDK.
.KEcEEEEEEEEEDK.
.KEEEEEEEEEEDDK.
.KKKKKKKKKKKKKK.
.KEDDDDDDDDDDdK.
.KDDDDKKKKDDDdK.
.KDDDD3322DDDdK.
.KddddddddddddK.
.KKKKKKKKKKKKKK.
.KEDDDDDDDDDDdK.
.KDDDD3322DDDdK.
.KddddddddddddK.
.KKKKKKKKKKKKKK.
..KK........KK..
'''

CANECA = '''
......KKKK......
...KKKK22KKKK...
..K3332222211K..
..K2222211110K..
..KKKKKKKKKKKK..
...K32222110K...
...K32K22K10K...
...K32K22K10K...
...K32K22K10K...
...K32222110K...
...K32K22K10K...
...K32K22K10K...
...K32K22K10K...
...K22221100K...
....KKKKKKKK....
................
'''

MESA = '''
................
KKKKKKKKKKKKKKKK
KCCCCCCCCCCCCCCc
KCCCCCCCCCCCCCCc
KCCCWWWCCCCCCCCc
KCCCCCCCCCCCCCCc
KCCCCCCCCCCccCCc
KCCCCCCCCCCCCCCc
KCCCCCCCCCCCCCCc
Kccccccccccccccb
KKKKKKKKKKKKKKKK
KTTTTTTTTTTTTTTt
KKKKKKKKKKKKKKKK
..K21K....K21K..
..K10K....K10K..
..KKKK....KKKK..
'''

BANCA = '''
................
................
................
................
................
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEED
KEEEcEEEEEEEEEED
KDDDDDDDDDDDDDDd
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEED
KDDDDDDDDDDDDDDd
KKKKKKKKKKKKKKKK
..K0K......K0K..
..KKK......KKK..
................
'''

BARRA = '''
KKKKKKKKKKKKKKKK
KLLLLLLLLLLLLLLB
KKKKKKKKKKKKKKKK
K333333333333332
KKKKKKKKKKKKKKKK
KKWWWWKrrRrKYYKK
KKWCWWKrRrrKMYKK
KKWWCWKRrrRKYMKK
KKCCCCKrrrrKmmKK
KKKKKKKKKKKKKKKK
K222222222222221
KKKKKKKKKKKKKKKK
K322222222222221
K211111111111110
K100000000000000
KKKKKKKKKKKKKKKK
'''

BANDEJAS = '''
................
...KKKKKKKKKK...
..KOOOOOOOOOOK..
.KOORRRRRRRROOK.
.KORRRRRRRRRROK.
.KOOOOOOOOOOOOK.
.KKKKKKKKKKKKKK.
.KRRRRRRRRRRRrK.
.KKKKKKKKKKKKKK.
.KTTTTTTTTTTTtK.
.KKKKKKKKKKKKKK.
.KRRRRRRRRRRRrK.
.KKKKKKKKKKKKKK.
.K2K........K1K.
.K2K........K1K.
.KKK........KKK.
'''

ESTUFA = '''
KKKKKKKKKKKKKKKK
K11111111111110K
K0KKKKKK00KKKK0K
KK333332KKR11RKK
K3WKKKK2KK1KK1KK
K3KOMOK1KK1KK1KK
K2KMOMK1KKR11RKK
K22KKK11K0KKKK0K
KK111110K000000K
K0KKKKKK0000000K
KKKKKKKKKKKKKKKK
K2W22R2R2R22211K
KKKKKKKKKKKKKKKK
K1KOMMOMMOMMOK0K
K10KKKKKKKKKK00K
KKKKKKKKKKKKKKKK
'''

ALACENA = '''
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEDK
KEEEEEEEEEEEEDDK
KKKKKKKKKKKKKKKK
KDEEEEDKDEEEEDdK
KDEKKEDKDEKKEDdK
KDK33KDKDKMRKDdK
KDK3AKDKDKMRKDdK
KDEKKEDKDEKKEDdK
KDEEEE3K3EEEEDdK
KDEEEE3K3EEEEDdK
KDEEEEDKDEEEEDdK
KdDDDDdKdDDDDddK
KKKKKKKKKKKKKKKK
KddddddddddddddK
KKKKKKKKKKKKKKKK
'''

BANCO_TRABAJO = '''
................
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEED
KEKKKKKEEEEEKKKK
KKLLLBBKEEKK3WKD
KKBBKBnKEK3WKKED
KEKnnnKEKRKKEEED
KEEK1KEEKRRKEEED
KEEKKKEEEKKEEYED
KDDDDDDDDDDDDDDd
KKKKKKKKKKKKKKKK
KDDdKDDDDDDKDDdd
KDDdKDDYYDDKDDdd
KDDdKKKKKKKKDDdd
KDDdK......KDDdK
KKKKK......KKKKK
'''

CAJA_HERRAMIENTAS = '''
................
................
.....KKKKKK.....
....K222221K....
....K2KKKK1K....
.KKKKKKKKKKKKKK.
.KOOOOOOOOOOORK.
.KORRRRRRRRRRrK.
.KRRRRRRRRRRRrK.
.KKKKK3322KKKKK.
.KRRRK2K11KRRrK.
.KORRRKKKKRRRrK.
.KRRRRRRRRRRRrK.
.KrrrrrrrrrrrrK.
.KKKKKKKKKKKKKK.
................
'''

LAVADORA = '''
KKKKKKKKKKKKKKKK
KWWWWWWWWWWWWWCK
KWWWWWWWWWWWWCCK
KKKKKKKKKKKKKKKK
KWMWTWWWWW111WcK
KWWWWWWWWWWWWCcK
KWWWKKKKKKWWWCcK
KWWK3LLLLBKWWCcK
KWK3LWLLBBBKWCcK
KWK2LLOOBBBKWCcK
KWK2LOOOOBBKWCcK
KWWK1BBCCBKWWCcK
KWWWKKKKKKWWWCcK
KCCCCCCCCCCCCccK
KccccccccccccbbK
KKKKKKKKKKKKKKKK
'''

ESTANTE = '''
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEDK
KKKKKKKKKKKKKKKK
KdWWWCKAAATKdddK
KdCCCcKTTTtKOORK
KdWWWCKAAATKRRrK
KdCCCcKTTTtKOORK
KEEEEEEEEEEEEEDK
KKKKKKKKKKKKKKKK
KdddKLLLBKWWWCdK
KdYMKBBBnKCCCcdK
KdYMKLLLBKWWWCdK
KdYmKBBBnKCCCcdK
KEEEEEEEEEEEEEDK
KKKKKKKKKKKKKKKK
KK............KK
'''

ARCHIVADOR = '''
.KKKKKKKKKKKKKK.
.KLLLLLLLLLLLBK.
.KLLLLLLLLLLBBK.
.KKKKKKKKKKKKKK.
.KLBBBBBBBBBBnK.
.KBBBKWWWCKBBnK.
.KBBBBKKKKBBBnK.
.KBBBK3322KBBnK.
.KnnnnnnnnnnnnK.
.KKKKKKKKKKKKKK.
.KLBBBBBBBBBBnK.
.KBBBKWWWCKBBnK.
.KBBBK3322KBBnK.
.KnnnnnnnnnnnnK.
.KKKKKKKKKKKKKK.
................
'''

ESCRITORIO = '''
................
KKKKKKKKKKKKKKKK
KEEEEEEEEEEEEEED
KEKKKKKEEEKKKKKD
KEKWWWKKEKRRRRrK
KEKW11WKEKKKRKKK
KEKWWWWKEEKRRrKD
KEKW11CKEEKrrrKD
KEKKKKKKEEKKKKKD
KDDDDDDDDDDDDDDd
KKKKKKKKKKKKKKKK
KDDDDKDDDDDKDDDd
KDYYDKKKKKKKDYYd
KDDDDK.....KDDDd
KKKKKK.....KKKKK
................
'''

PESAS = '''
................
................
................
..KKK......KKK..
.K010K....K010K.
.K010KKKKKK010K.
KK0103222210010K
K10103111110010K
KK010KKKKKK010KK
.K010K....K010K.
.K0k0K....K0k0K.
..KKK......KKK..
................
................
................
................
'''

BANCA_PATIO = '''
................
................
................
................
KKKKKKKKKKKKKKKK
K333333333333332
K323333333313332
K333313333333332
K222222222222221
KKKKKKKKKKKKKKKK
K211112112111110
KKKKKKKKKKKKKKKK
.K2110K..K2110K.
.K1100K..K1100K.
.KKKKKK..KKKKKK.
................
'''

ROCA = '''
................
.....KKKKKK.....
...KK333322KK...
..K3333322221K..
.K333332222211K.
.K333322222111K.
K33322222221110K
K32222222211110K
K22222222111110K
K22221122111100K
K12221111111000K
K11111111110000K
.K111111100000K.
..KK11000000KK..
....KKKKKKKK....
................
'''

CHAZA_IZQ = '''
.KKKKKKKKKKKKKKK
KRRRWWWRRRWWWRRR
KRRRWWWRRRWWWRRR
KRRRCCCRRRCCCRRR
KKrKKcKKrKKcKKrK
.KEK.K.K..K.K.K.
.KEKYYKOK.TTKMMK
.KEKYMKRK.TtKMmK
KKEKKKKKKKKKKKKK
KEEEEEEEEEEEEEEE
KDDDDDDDDDDDDDDD
KKKKKKKKKKKKKKKK
KDDdDDDDdDDDDdDD
KDDdDDDDdDDDDdDD
KdddddddddddddddK
KKKKKKKKKKKKKKKK
'''


def chaza():
    """Tres casillas: techo de rayas a los lados y el centro libre para la tendera."""
    izq = Dibujo().plantilla(CHAZA_IZQ)
    der = izq.espejo()
    centro = Dibujo()
    centro.rect(0, 8, 16, 1, 'K').rect(0, 9, 16, 1, 'E').rect(0, 10, 16, 1, 'D').rect(0, 11, 16, 1, 'K')
    for x in range(16):
        raya = 'R' if (x + 1) // 3 % 2 else 'C'
        centro.rect(x, 12, 1, 2, raya).punto(x, 14, 'r' if raya == 'R' else 'c')
    centro.rect(0, 15, 16, 1, 'K')
    centro.plantilla(['.KKK....KKKKKK..', 'KTAAK..KYMYMYMK.', 'KTTAK..KMYMYMYK.', 'KKKKKKKKKKKKKKKK'], 0, 5)
    return {'chaza_izq': izq, 'chaza_centro': centro, 'chaza_der': der}


def cama_muneco():
    d = Dibujo(16, 32).plantilla(CAMA_CABECERA).plantilla(CAMA_PIES, 0, 16)
    # cabeza de jabón con gorro de media, y el bulto bajo la cobija
    d.plantilla(['...KKKK...', '..KOWOWK..', '.KWOWOWOK.', '.KKKKKKKK.', '.KIIIIIIK.', '.KIKIIKIK.',
                 '.KIIIIIIK.', '..KIKKIK..', '...KKKK...'], 3, 2)
    d.rect(1, 12, 14, 1, 'K')
    for y in range(12, 25):
        d.punto(4, y, 'A' if d.ver(4, y) == 'T' else d.ver(4, y)).punto(3, y, 't' if d.ver(3, y) in ('T', 'A') else d.ver(3, y))
        d.punto(12, y, 't' if d.ver(12, y) == 'T' else d.ver(12, y))
    return d


def cajon_propio():
    """El escondite: cajón verde agua con herrajes mostaza y un radio de pilas encima."""
    d = Dibujo().plantilla(CAJON).cambiar({'E': 'A', 'D': 'T', 'd': 't', 'c': 'A', '3': 'Y', '2': 'M'})
    return d.plantilla(['.......1..', '......1...', 'KKKKKKKKKK', 'KORRRKYYMK', 'KR1R1KYKMK', 'KrrrrKMMmK', 'KKKKKKKKKK'], 3, -1)


def ducha():
    d = piso_lavanderia(0, random.Random('ducha')).cambiar({'lavanderia0': 'lavanderia2', 'lavanderia1': 'lavanderia0'})
    d.marco(0, 0, 16, 16, 'lavanderia3')
    d.rect(5, 9, 6, 5, 'lavanderia3').rect(6, 10, 4, 3, 't').puntos('A', (6, 11), (8, 11), (7, 10), (9, 12))
    d.plantilla(['.KKKKKK.', 'K332211K', '.KKKKKK.'], 4, 1)
    return d.puntos('W', (5, 5), (8, 6), (11, 5), (6, 8), (10, 8), (3, 7), (12, 8)).puntos('L', (5, 6), (8, 7), (11, 6), (3, 8))


def hueco(etapa):
    d = piso_celda(0, random.Random('hueco'))
    if etapa == 0:
        # baldosa floja: borde marcado y una esquina levantada
        d.marco(2, 2, 12, 12, 'celda3').rect(3, 3, 10, 10, 'celda2').rect(3, 12, 10, 1, 'celda1')
        return d.puntos('celda3', (5, 5), (6, 6), (6, 7), (7, 8), (10, 10), (9, 9)).puntos('K', (12, 12), (13, 12), (12, 13), (13, 13), (11, 13))
    if etapa == 4:
        # cartón pintado como baldosa, con la cinta delatora
        d.rect(1, 1, 14, 14, 'celda3').rect(2, 2, 12, 12, 'celda0').rect(2, 2, 12, 1, 'celda2')
        d.puntos('b', (14, 13), (13, 14), (14, 14)).rect(1, 6, 2, 3, '3').rect(13, 4, 2, 3, '3').punto(2, 8, '2').punto(14, 6, '2')
        return d.puntos('celda1', (6, 6), (9, 9), (10, 5))
    radio = (0, 3.2, 5, 6.6)[etapa]
    escombro = random.Random(f'escombro{etapa}')
    d.elipse(7.5, 8, radio + 1.2, radio * 0.86 + 1, 'tierra3')
    d.elipse(7.5, 8, radio, radio * 0.86, 'K')
    if etapa == 1:
        d.elipse(7.5, 8.4, 1.8, 1.2, 'e')
    if etapa >= 2:
        d.elipse(7.5, 9.2, radio - 1.2, radio * 0.86 - 1.6, 'e')
    if etapa == 3:
        d.elipse(7.5, 10, 3.6, 2.2, 'K')
        # escalerita de palos
        d.rect(5, 4, 1, 8, 'E').rect(9, 4, 1, 8, 'D').rect(5, 5, 5, 1, 'E').rect(5, 8, 5, 1, 'E').rect(5, 11, 5, 1, 'D')
    for _ in range(3 + etapa * 2):
        x, y = escombro.choice(((1, 3), (2, 13), (13, 2), (14, 12), (12, 14), (1, 11), (3, 1), (14, 5), (5, 14), (10, 1)))
        d.punto(x, y, 'D').punto(x + 1, y, 'tierra3')
    return d


def dibujar_muebles():
    sprites = {nombre: Dibujo().plantilla(filas) for nombre, filas in {
        'cama_cabecera': CAMA_CABECERA, 'cama_pies': CAMA_PIES, 'sanitario': SANITARIO, 'cajon': CAJON,
        'caneca': CANECA, 'mesa': MESA, 'banca': BANCA, 'barra': BARRA, 'bandejas': BANDEJAS, 'estufa': ESTUFA,
        'alacena': ALACENA, 'banco_trabajo': BANCO_TRABAJO, 'caja_herramientas': CAJA_HERRAMIENTAS,
        'lavadora': LAVADORA, 'estante': ESTANTE, 'archivador': ARCHIVADOR, 'escritorio': ESCRITORIO,
        'pesas': PESAS, 'banca_patio': BANCA_PATIO, 'roca': ROCA}.items()}
    sprites.update(chaza())
    sprites.update(cama_muneco=cama_muneco(), cajon_propio=cajon_propio(), ducha=ducha(), hueco_tapado=hueco(4))
    for etapa in range(4):
        sprites[f'hueco_{etapa}'] = hueco(etapa)
    return sprites


# ---------------------------------------------------------------- personajes
# Letras de rol: S/s piel, H/h/j pelo (medio, sombra, luz), X/x camisa, U/u pantalón,
# Z zapatos, F franja o adorno. Las demás son de la paleta.
# El cuerpo ocupa las filas 13 a 23; la cabeza, las filas 0 a 13.

CUERPOS = {
    'normal': {
        'frente': ('''
            ...KXXXXXXXXK...
            ..KXXXXXXXXXXK..
            ..KXKXXXXXXKXK..
            ..KFKXXXXXXKFK..
            ..KSKXXXXXXKSK..
            ...KKUUUUUUKK...
            ....KUUUUUUK....
            ....KUUKKUUK....
            ....KUUKKUUK....
            ....KZZKKZZK....
            ....KKKKKKKK....''', '''
            ................
            ...KXXXXXXXXK...
            ..KXXXXXXXXXXK..
            ..KFKXXXXXXKXK..
            ..KSKXXXXXXKFK..
            ...KKUUUUUUKSK..
            ....KUUUUUUKK...
            ....KUUKUUUK....
            ....KUUKKZZK....
            ....KZZK.KKK....
            ....KKKK........'''),
        'lado': ('''
            ....KXXXXXXK....
            ....KXxXXxXK....
            ....KXxXXxXK....
            ....KXxFFxXK....
            ....KXKSSKXK....
            ....KUUKKUUK....
            ....KUUUUUUK....
            .....KUUUUK.....
            .....KUUUUK.....
            .....KZZZZZK....
            .....KKKKKKK....''', '''
            ................
            ....KXXXXXXK....
            ...KKXXXXXXK....
            ..KFFKXXXXXK....
            ..KSSKXXXXXK....
            ...KKUUUUUUK....
            ....KUUUUUUK....
            ...KuuuKKUUUK...
            ..KZuuK..KUUK...
            ..KZZK...KZZZK..
            ...KK....KKKKK..''', '''
            ................
            ....KXXXXXXK....
            ....KXXXXXXKK...
            ....KXXXXKFFSK..
            ....KXXXXXKKKK..
            ....KUUUUUUK....
            ....KUUUUUUK....
            ...KUUUKKuuuK...
            ..KZUUK..KuuK...
            ..KZZK...KZZZK..
            ...KK....KKKKK..'''),
    },
    'ancho': {
        'frente': ('''
            ..KXXXXXXXXXXK..
            .KXXXXXXXXXXXXK.
            .KXKXXXXXXXXKXK.
            .KFKXXXXXXXXKFK.
            .KSKXXXXXXXXKSK.
            ..KKUUUUUUUUKK..
            ...KUUUUUUUUK...
            ...KUUUKKUUUK...
            ...KUUUKKUUUK...
            ...KZZZKKZZZK...
            ...KKKKKKKKKK...''', '''
            ................
            ..KXXXXXXXXXXK..
            .KXXXXXXXXXXXXK.
            .KFKXXXXXXXXKXK.
            .KSKXXXXXXXXKFK.
            ..KKUUUUUUUUKSK.
            ...KUUUUUUUUKK..
            ...KUUUKUUUUK...
            ...KUUUKKZZZK...
            ...KZZZK.KKKK...
            ...KKKKK........'''),
        'lado': ('''
            ...KXXXXXXXK....
            ...KXxXXxXXXK...
            ...KXxXXxXXXK...
            ...KXxFFxXXXK...
            ...KXKSSKXXXK...
            ...KUUKKUUUUK...
            ...KUUUUUUUUK...
            ....KUUUUUUK....
            ....KUUUUUUK....
            ....KZZZZZZZK...
            ....KKKKKKKKK...''', '''
            ................
            ...KXXXXXXXK....
            ..KKXXXXXXXXK...
            .KFFKXXXXXXXK...
            .KSSKXXXXXXXK...
            ..KKUUUUUUUUK...
            ...KUUUUUUUUK...
            ..KuuuuKKUUUK...
            .KZuuuK.KUUUUK..
            .KZZZK..KZZZZZK.
            ..KKK...KKKKKKK.''', '''
            ................
            ...KXXXXXXXK....
            ...KXXXXXXXXKK..
            ...KXXXXXKFFSSK.
            ...KXXXXXXKKKK..
            ...KUUUUUUUUK...
            ...KUUUUUUUUK...
            ..KUUUUKKuuuK...
            .KZUUUK.KuuuuK..
            .KZZZK..KZZZZZK.
            ..KKK...KKKKKKK.'''),
    },
    'delgado': {
        'frente': ('''
            ....KXXXXXXK....
            ...KXXXXXXXXK...
            ...KXKXXXXKXK...
            ...KFKXXXXKFK...
            ...KSKXXXXKSK...
            ....KUUUUUUK....
            ....KUUUUUUK....
            ....KUUKKUUK....
            ....KUUKKUUK....
            ....KZZKKZZK....
            ....KKKKKKKK....''', '''
            ................
            ....KXXXXXXK....
            ...KXXXXXXXXK...
            ...KFKXXXXKXK...
            ...KSKXXXXKFK...
            ....KUUUUUKSK...
            ....KUUUUUUK....
            ....KUUKUUUK....
            ....KUUKKZZK....
            ....KZZK.KKK....
            ....KKKK........'''),
    },
    'vestido': {
        'frente': ('''
            ...KXXWXXWXXK...
            ..KXXXWWWWXXXK..
            ..KXKWWWWWWKXK..
            ..KFKWWWWWWKFK..
            ..KSKCCCCCCKSK..
            ...KWWWWWWWWK...
            ...KWWWCCWWWK...
            ...KWWWWWWWCK...
            ...KXCCCCCCXK...
            ....KSSKKSSK....
            ....KZZKKZZK....''', '''
            ................
            ...KXXWXXWXXK...
            ..KXXXWWWWXXXK..
            ..KFKWWWWWWKXK..
            ..KSKCCCCCCKFK..
            ...KWWWWWWWWKSK.
            ...KWWWCCWWWKK..
            ...KWWWWWWWCK...
            ...KXCCCCCCXK...
            ....KSSKKZZK....
            ....KZZK.KKK....'''),
        'espalda': ('''
            ...KXXWXXWXXK...
            ..KXXXXWWXXXXK..
            ..KXKXXWWXXKXK..
            ..KFKXWXXWXKFK..
            ..KSKWWWWWWKSK..
            ...KXXWXXWXXK...
            ...KXXWXXWXXK...
            ...KXXXXXXXXK...
            ...KXXXXXXXXK...
            ....KSSKKSSK....
            ....KZZKKZZK....''', '''
            ................
            ...KXXWXXWXXK...
            ..KXXXXWWXXXXK..
            ..KFKXXWWXXKXK..
            ..KSKWWWWWWKFK..
            ...KXXWXXWXXKSK.
            ...KXXWXXWXXKK..
            ...KXXXXXXXXK...
            ...KXXXXXXXXK...
            ....KSSKKZZK....
            ....KZZK.KKK....'''),
        'lado': ('''
            ....KXXXXWWK....
            ....KxXXxWWK....
            ....KxXXxWWWK...
            ....KxFFxWWWK...
            ....KWKSSKWCK...
            ...KXXKKWWWWK...
            ...KXXXXWWWWK...
            ...KXXXXWWWCK...
            ...KXXXXCCCXK...
            .....KSSSSK.....
            .....KZZZZZK....''', '''
            ................
            ....KXXXXWWK....
            ...KKXXXXWWWK...
            ..KFFKXXXWWWK...
            ..KSSKWWWWWCK...
            ...KKXXXWWWWK...
            ...KXXXXWWWWK...
            ...KXXXXWWWCK...
            ...KXXXXCCCXK...
            ....KSSKKSSK....
            ....KZZK.KZZK...''', '''
            ................
            ....KXXXXWWK....
            ....KXXXXWWWK...
            ....KXXXKFFSSK..
            ....KXWWWKKKK...
            ...KXXXXWWWWK...
            ...KXXXXWWWWK...
            ...KXXXXWWWCK...
            ...KXXXXCCCXK...
            ....KSSKKSSK....
            ....KZZK.KZZK...'''),
    },
}
CUERPOS['delgado']['lado'] = CUERPOS['normal']['lado']

CABEZAS = {
    'jugador': {'abajo': '''
        .......KK.KK....
        .....KKHHKHHK...
        ...KKHHHHHHHK...
        ..KHHHjjHHHHHK..
        ..KHjjHHHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHHSHHSSHSHK..
        .KKHSSSSSSSSHKK.
        .KSSSKSSSSKSSSK.
        .KsSSKSSSSKSSsK.
        ..KSSSSssSSSSK..
        ..KsSSSKKKSSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....''', 'lado': '''
        ......KK.KK.....
        ....KKHHKHHK....
        ...KHHHHHHHHK...
        ..KHHjjHHHHHHK..
        ..KHjHHHHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHHHHHHHSHSK..
        ..KHHHSHHSSSSK..
        ..KHHSSSSSSKSK..
        ..KHHsSSSSSKSSK.
        ...KHHSSSSSSsK..
        ...KKsSSSSKKK...
        ....KsSSSSSSK...
        .....KKKKKKK....''', 'arriba': '''
        .......KK.KK....
        .....KKHHKHHK...
        ...KKHHHHHHHK...
        ..KHHHjjHHHHHK..
        ..KHjjHHHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHHHHHHHHHHK..
        .KKHHHHHHHHHHKK.
        .KSHHHHHHHHHHSK.
        .KsHHHHHHHHHHsK.
        ..KHHHHHHHHHHK..
        ..KKHHHHHHHHKK..
        ...KsHsSSsHsK...
        ....KKKKKKKK....'''},
    'guardia': {'abajo': '''
        ....KKKKKKKK....
        ..KKnnBBBBnnKK..
        .KnnnnnYYnnnnNK.
        .KnnnnYYYYnnnNK.
        ..KnnnnMMnnnNK..
        ..KNNNNNNNNNNK..
        ..KKKKKKKKKKKK..
        .KKsssssssssSKK.
        .KSSKKSSSSKKSSK.
        .KsSSKSSSSKSSsK.
        ..KSSSssssSSSK..
        ..KSHHHHHHHHSK..
        ...KHSSSSSSHK...
        ....KKKKKKKK....''', 'lado': '''
        ....KKKKKKKK....
        ..KKnnBBBnnnKK..
        .KnnnnnnnnnYYK..
        .KnnnnnnnnYYYK..
        ..KNnnnnnnnMMK..
        ..KNNNNNNNNNNKK.
        ..KHHKKKKKKKKKKK
        ..KHHHsssssssK..
        ..KHHSSSSSKKSK..
        ..KHSsSSSSSKSSK.
        ...KSSSSSSSSSK..
        ...KsSSSSHHHHK..
        ....KsSSSSKKHK..
        .....KKKKKKKK...''', 'arriba': '''
        ....KKKKKKKK....
        ..KKnnBBBBnnKK..
        .KnnnnnnnnnnnNK.
        .KnnnnnnnnnnnNK.
        ..KnnnnnnnnnNK..
        ..KNNNNNNNNNNK..
        ..KHHHHHHHHHHK..
        .KKHHHHHHHHHHKK.
        .KSHHHHHHHHHHSK.
        .KsSHHHHHHHHSsK.
        ..KSSSSSSSSSSK..
        ..KsSssssssSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'efrain': {'abajo': '''
        ................
        .....KKKKKK.....
        ...KKSSSSSSKK...
        ..KSSWWSSSSSSK..
        ..KSWSSSSSSSsK..
        ..KSSSSSSSSSSK..
        .KHKWWSSSSWWKHK.
        .KHHMMMSSMMMHHK.
        .KSHLKLMMLKLHSK.
        .KsHLKLssLKLHsK.
        ..KHSSHHHHSSHK..
        ..KHHHHKKHHHhK..
        ...KHHHHHHHhK...
        ....KKhHHhKK....''', 'lado': '''
        ................
        .....KKKKKK.....
        ...KKSSSSSSKK...
        ..KSSWWSSSSSSK..
        ..KSSSSSSSSSSK..
        ..KHSSSSSSSSSK..
        ..KHHSSSSSSWWK..
        ..KHHHSSMMMMMK..
        ..KHSSHSSSLKLK..
        ..KHSsHSSSLKLSK.
        ...KHHHHHSSHHK..
        ...KhHHHHHHHKK..
        ....KhHHHHHHHK..
        .....KKhhhhKK...''', 'arriba': '''
        ................
        .....KKKKKK.....
        ...KKSSSSSSKK...
        ..KSSWWSSSSSSK..
        ..KSWSSSSSSSsK..
        ..KSSSSSSSSSsK..
        .KHKSSSSSSSSKHK.
        .KHHHSSSSSSHHHK.
        .KSHHHHHHHHHHSK.
        .KsHHHHHHHHHHsK.
        ..KhHHhHHhHHhK..
        ..KKhhShhShhKK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'mono': {'abajo': '''
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHjjHHjHHHK..
        .KHHjHHHjHHHHHK.
        .KHjHHHHHHHHjHK.
        .KHHHHhHHhHHHHK.
        .KHhHShHShhHShK.
        .KHSSSSSSSSSSHK.
        .KHSSKSSSSKSSHK.
        .KhSSKSSSSKSShK.
        ..KSSSSssSSSSK..
        ..KsSKWWWKSSsK..
        ...KsShhhSSsK...
        ....KKKKKKKK....''', 'lado': '''
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHjjHHjHHHK..
        ..KHjjHHjHHHHHK.
        .KHHjHHHHHHHjHK.
        .KHHHHHHhHHhHK..
        .KHHHHhHHShHSK..
        .KHHhHHhSSSSSK..
        .KHHhSSSSSSKSK..
        .KhHSsSSSSSKSSK.
        ..KhhSSSSSSSSK..
        ...KKsSSSSWWK...
        ....KsSSSSShK...
        .....KKKKKKK....''', 'arriba': '''
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHjjHHjHHHK..
        .KHHjHHHjHHHHHK.
        .KHjHHHHHHHHjHK.
        .KHHHHHHHHHHHHK.
        .KHHHHHHHHHHHhK.
        .KHHhHHHHhHHHHK.
        .KHHhHHhHhHHhHK.
        .KhHHhHhHHhHhhK.
        ..KhhHhhHhHhhK..
        ..KKShShhShSKK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'pecas': {'abajo': '''
        ...K..K..K.K....
        ..KHKKHKKHKHK...
        ..KHHKHHKHHHKK..
        ..KjHHjHHHjHHK..
        ..KHjHHjHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHSHHSSHHSHK..
        .KKSSSSSSSSSSKK.
        .KSSSKSSSSKSSSK.
        .KsSSKSSSSKSSsK.
        ..KFSFSssFSFSK..
        ..KsSSKWWKSSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....''', 'lado': '''
        ..K..K..K..K....
        .KHKKHKKHKKHK...
        ..KHHKHHKHHHK...
        ..KHjHHjHHHjHK..
        ..KHHjHHHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHHHHHHSHHSK..
        ..KHHSSHSSSSSK..
        ..KhHSSSSSSKSK..
        ..KhHHsSSSSKSSK.
        ...KhSSSSFSFSK..
        ...KKsSSSSFWK...
        ....KsSSSSSSK...
        .....KKKKKKK....''', 'arriba': '''
        ...K..K..K.K....
        ..KHKKHKKHKHK...
        ..KHHKHHKHHHKK..
        ..KjHHjHHHjHHK..
        ..KHjHHjHHHHHK..
        ..KHHHHHHHHHHK..
        ..KHHHHHHHHHHK..
        .KKHHHHHHHHHHKK.
        .KSHHHHHHHHHHSK.
        .KsHHHHHHHHHHsK.
        ..KhHHhHHhHHhK..
        ..KKhHShhSHhKK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'muela': {'abajo': '''
        .....KKKKKK.....
        ....KHHHHHHK....
        ...KHHjHHHHHK...
        ...KHjHHHHHHK...
        ...KHHHHHHHHK...
        ...KSSSSSSSSK...
        ..KKSKKSSKKSKK..
        ..KSSKSSSSKSSK..
        .KKSSKSSSSKSSKK.
        .KSSSSSssSSSSSK.
        .KSSKWWWYWKSSSK.
        .KsSSKKKKKSSSsK.
        ..KsSSSSSSSSsK..
        ...KKKKKKKKKK...''', 'lado': '''
        .....KKKKKK.....
        ....KHHHHHHK....
        ...KHHjHHHHHK...
        ...KHjHHHHHHK...
        ...KHHHHHHHHK...
        ...KHHHSSSSSK...
        ...KSSSSSKKSK...
        ...KSsSSSSKSKK..
        ..KSSsSSSSKSSSK.
        ..KSSSSSSSSSSK..
        ..KSSSSSSWWYWK..
        ..KsSSSSSSKKKK..
        ...KsSSSSSSSSK..
        ....KKKKKKKKK...''', 'arriba': '''
        .....KKKKKK.....
        ....KHHHHHHK....
        ...KHHjHHHHHK...
        ...KHjHHHHHHK...
        ...KHHHHHHHHK...
        ...KHHHHHHHHK...
        ..KKHHHHHHHHKK..
        ..KSHHHHHHHHSK..
        .KKSSHHHHHHSSKK.
        .KSSSSSSSSSSSSK.
        .KSSsssssssSSSK.
        .KsSSSSSSSSSSsK.
        ..KsSsssssSSsK..
        ...KKKKKKKKKK...'''},
    'nato': {'abajo': '''
        ......KKKK......
        ....KKHHHHKK....
        ...KHHjHHHhHK...
        ..KHHjHHhHHhHK..
        ..KHjHHhHHHhHK..
        ..KFFFFFFFFFFK..
        ..KKFKFKFKFKFK..
        .KKKSSSSSSSSKKK.
        .KSSSKSSSSKSSSK.
        .KsSSKSSSSKSSsK.
        ..KSSssssssSSK..
        ..KsSSKKKKSSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....''', 'lado': '''
        .....KKKKK......
        ...KKHHHHHKK....
        ..KHHjHHHhHHK...
        ..KHjHHhHHHhHK..
        ..KHHHhHHHhHHK..
        ..KFFFFFFFFFFK..
        ..KFKFKFKFKFKK..
        ..KKKKSSSSSSSK..
        ..KKSSSSSSKKSK..
        ..KSSsSSSSSKSSK.
        ...KSSSSSSSsKSK.
        ...KsSSSSSSSSK..
        ....KsSSSSKKK...
        .....KKKKKKK....''', 'arriba': '''
        ......KKKK......
        ....KKHHHHKK....
        ...KHHjHHHhHK...
        ..KHHjHHhHHhHK..
        ..KHjHHhHHHhHK..
        ..KFFFFFFFFFFK..
        ..KKFKFKFKFKFK..
        .KKkkkkkkkkkkKK.
        .KSkkkkkkkkkkSK.
        .KsSkkkkkkkkSsK.
        ..KSSSSSSSSSSK..
        ..KsSssssssSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'chucho': {'abajo': '''
        ................
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHjHHHHjHHK..
        ..KHjHHhhHHjHK..
        .KHFFFFFFFFFFHK.
        .KHhSSSSSSSShHK.
        .KHHSSSSSSSSHHK.
        .KHHSKSSSSKSHHK.
        .KHHSKSSSSKSHHK.
        .KHHhSSssSShHHK.
        .KHHhhhhhhhhHHK.
        .KHHKhhKKhhKHHK.
        .KhHKKhhhhKKHhK.''', 'lado': '''
        ................
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHHjjHHHHHK..
        ..KHHjHHHHHHHK..
        ..KFFFFFFFFFFK..
        ..KHHHHHHhSSSK..
        ..KHHjHHHhSSSK..
        ..KHHHHHhSSKSK..
        ..KHHHHHhSSKSSK.
        ..KHHHHHhSSSSK..
        ..KHHHHhhhhhhK..
        ..KHHHHhhhhKKK..
        ..KhHHhKhhhhK...''', 'arriba': '''
        ................
        .....KKKKKK.....
        ...KKHHHHHHKK...
        ..KHHjHHHHHHHK..
        ..KHjHHHHHHHHK..
        .KHFFFFFFFFFFHK.
        .KHHHHHHHHHHHHK.
        .KHHHHhHHhHHHHK.
        .KHHhHHHHHHhHHK.
        .KHHhHHhHHHhHHK.
        .KHHhHHhHHHhHHK.
        .KHHhHHhHHHhHHK.
        .KhHhHhhHhHhHhK.
        .KKhKhhKhhKhKKK.'''},
    'tuto': {'abajo': '''
        ...KKKKKKKKK....
        ..KHHjHHjHHHKK..
        .KHjHHHHHjHHHHK.
        KHHHHjHHHHHjHHHK
        KHjHHHHHjHHHHHHK
        KHHHHHHHHHHHjHhK
        KHhHhSHhShSHhHhK
        .KHhSSSSSSSShHK.
        .KhSSKSSSSKSShK.
        .KsSSKSSSSKSSsK.
        ..KSSSSssSSSSK..
        ..KSSHHHHHHSSK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....''', 'lado': '''
        ...KKKKKKKK.....
        ..KHHjHHjHHKK...
        .KHjHHHHHjHHHK..
        KHHHHjHHHHHjHHK.
        KHjHHHHHjHHHHHK.
        KHHHHHHHHHHjHHK.
        KHhHHjHHHhHhSK..
        KHHHHHHhhSSSSK..
        .KhHhSShSSSKSK..
        .KhhhSsSSSSKSSK.
        ..KKhSSSSSSSSK..
        ...KsSSSSHHHHK..
        ....KsSSSSSKK...
        .....KKKKKKK....''', 'arriba': '''
        ...KKKKKKKKK....
        ..KHHjHHjHHHKK..
        .KHjHHHHHjHHHHK.
        KHHHHjHHHHHjHHHK
        KHjHHHHHjHHHHHHK
        KHHHHHHHHHHHjHhK
        KHhHHHjHHHHHHHhK
        .KHhHHHHHHjHhHK.
        .KhHHjHHHHHHHhK.
        .KsKhHhHhHhHKsK.
        ..KKhhHhhHhhKK..
        ..KsSShSShSSsK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
    'chela': {'abajo': '''
        .....KKKKKK.....
        ....KHjHHHhK....
        ....KhHHHhhK....
        ...KKKhhhhKKK...
        ..KHHHjHHjHHHK..
        ..KHHjHHHHjHHK..
        ..KHhSSSSSShHK..
        ..KhSSSSSSSShK..
        .KSSSKSSSSKSSSK.
        .KsSSKSSSSKSSsK.
        .KYIISSssSSIIYK.
        ..KISSRRRRSSIK..
        ...KSSSRRSSSK...
        ....KKKKKKKK....''', 'lado': '''
        ..KKKKK.........
        .KHjHHhK........
        .KhHHhhKKKKK....
        ..KKhhHHHHHHK...
        ..KHHHjjHHHHHK..
        ..KHHjHHHHHHHK..
        ..KHHHHHHhSSSK..
        ..KHHHHHhSSSSK..
        ..KhHSShSSSKSK..
        ..KhHSsSSSSKSSK.
        ...KhYSSSIISSK..
        ...KKsSSSISRRK..
        ....KsSSSSSSK...
        .....KKKKKKK....''', 'arriba': '''
        .....KKKKKK.....
        ....KHjHHHhK....
        ....KhHHHhhK....
        ...KKKhhhhKKK...
        ..KHHHhhhhHHHK..
        ..KHHjHHHHjHHK..
        ..KHjHHHHHHjHK..
        ..KHHHHHHHHHHK..
        .KSHHHHHHHHHHSK.
        .KsHHhHHHHhHHsK.
        .KYKhHHHHHHhKYK.
        ..KSShhhhhhSSK..
        ...KsSSSSSSsK...
        ....KKKKKKKK....'''},
}

UNIFORME = {'X': 'c', 'x': 'b', 'F': 'O', 'U': 'R', 'u': 'r', 'Z': 'k'}
PIEL_CLARA = {'S': 'P', 's': 'p'}
PIEL_MEDIA = {'S': 'p', 's': 'q'}
PIEL_OSCURA = {'S': 'q', 's': 'x'}

# altura: +1 más alto, -2 más bajo que el resto
PERSONAJES = {
    'jugador': {'cuerpo': 'normal', 'altura': 0, 'piel': PIEL_MEDIA, 'pelo': 'ekd',
                'ropa': {'X': 'M', 'x': 'm', 'F': 'M', 'U': 'B', 'u': 'n', 'Z': 'W'}},
    'guardia': {'cuerpo': 'ancho', 'altura': 0, 'piel': PIEL_MEDIA, 'pelo': 'eke',
                'ropa': {'X': 'n', 'x': 'N', 'F': 'n', 'U': 'n', 'u': 'N', 'Z': 'k'}},
    'efrain': {'cuerpo': 'normal', 'altura': -1, 'piel': PIEL_MEDIA, 'pelo': 'W3W', 'ropa': UNIFORME},
    'mono': {'cuerpo': 'normal', 'altura': 0, 'piel': PIEL_CLARA, 'pelo': 'YMW', 'ropa': UNIFORME},
    'pecas': {'cuerpo': 'delgado', 'altura': 0, 'piel': PIEL_CLARA, 'pelo': 'ORY', 'ropa': UNIFORME, 'cara': {'F': 'O'}},
    'muela': {'cuerpo': 'ancho', 'altura': 0, 'piel': PIEL_MEDIA, 'pelo': 'qxp', 'ropa': UNIFORME},
    'nato': {'cuerpo': 'normal', 'altura': -2, 'piel': PIEL_OSCURA, 'pelo': 'TtA', 'ropa': UNIFORME, 'cara': {'F': 'C'}},
    'chucho': {'cuerpo': 'delgado', 'altura': 1, 'piel': PIEL_MEDIA, 'pelo': 'dex', 'ropa': UNIFORME, 'cara': {'F': 'R'}},
    'tuto': {'cuerpo': 'normal', 'altura': 0, 'piel': PIEL_MEDIA, 'pelo': 'kK0', 'ropa': UNIFORME},
    'chela': {'cuerpo': 'vestido', 'altura': 0, 'piel': PIEL_MEDIA, 'pelo': '101', 'ropa': {'X': 'R', 'x': 'r', 'F': 'R', 'Z': 'k'}},
}


def lineas(texto):
    return [f.strip() for f in texto.strip().splitlines()]


def con_sombra(filas):
    """La luz viene de la izquierda: el último píxel de camisa y pantalón de cada fila va en sombra."""
    salida = []
    for fila in filas:
        for tono in 'XU':
            i = fila.rfind(tono)
            if i >= 0:
                fila = fila[:i] + tono.lower() + fila[i + 1:]
        salida.append(fila)
    return salida


def dibujar_cuerpo(tipo, vista, paso):
    vistas = CUERPOS[tipo]
    if vista == 'lado':
        return con_sombra(lineas(vistas['lado'][paso]))
    cuadros = vistas['espalda'] if vista == 'arriba' and 'espalda' in vistas else vistas['frente']
    filas = lineas(cuadros[min(paso, 1)])
    return con_sombra([f[::-1] for f in filas] if paso == 2 else filas)


def ajustar_altura(filas, altura):
    """Quita o repite filas de pierna para que los pies sigan en el piso."""
    pierna = 7
    if altura < 0:
        return filas[:pierna + altura + 1] + filas[pierna + 1:]
    return filas[:pierna] + [filas[pierna - 1]] * altura + filas[pierna:]


def detallar_ropa(d, quien, vista, y):
    """Adornos que no caben en la plantilla común del cuerpo. `y` es la fila de los hombros."""
    if quien == 'guardia' and vista == 'abajo':
        d.puntos('L', (6, y + 1), (9, y + 1)).puntos('B', (7, y + 2), (7, y + 3)).punto(10, y + 2, 'Y')
        d.rect(4, y + 4, 8, 1, 'K').rect(7, y + 4, 2, 1, 'M')
    elif quien == 'guardia' and vista == 'arriba':
        d.rect(4, y + 4, 8, 1, 'K').puntos('B', (6, y + 2), (7, y + 2), (8, y + 2), (9, y + 2))
    elif quien == 'jugador' and vista == 'abajo':
        d.puntos('Y', (5, y + 2), (5, y + 3))
    elif 'O' == PERSONAJES[quien]['ropa']['F'] and vista != 'lado':
        # número de interno en el pecho o la espalda
        ancho = 4 if vista == 'arriba' else 3
        d.rect(6 if vista == 'arriba' else 8, y + 2, ancho, 1, 'O')


def dibujar_personaje(quien, vista, paso):
    ficha = PERSONAJES[quien]
    base, sombra, luz = ficha['pelo']
    comunes = {**ficha['piel'], 'H': base, 'h': sombra, 'j': luz}
    altura = ficha['altura']
    rebote = 1 if paso else 0
    d = Dibujo(16, 24)
    filas = ajustar_altura(dibujar_cuerpo(ficha['cuerpo'], vista, paso), altura)
    y = 24 - len(filas)
    d.plantilla(filas, 0, y, {**comunes, **ficha['ropa']})
    detallar_ropa(d, quien, vista, y + rebote)
    d.plantilla(CABEZAS[quien][vista], 0, y - 13 + rebote, {**comunes, **ficha.get('cara', {})})
    return d


def dibujar_personajes():
    return {f'{quien}_{vista}_{paso}': dibujar_personaje(quien, vista, paso)
            for quien in PERSONAJES for vista in ('abajo', 'lado', 'arriba') for paso in range(3)}


# ---------------------------------------------------------------- objetos (dentro de 14×14; el contorno se agrega solo)


def obj_cuchara(d):
    d.linea(2, 13, 8, 7, '1', 2).linea(2, 12, 8, 6, '3').punto(2, 13, '2')
    d.elipse(11, 4.5, 3.2, 3.2, '2').elipse(10.6, 4, 2, 2, '3').puntos('W', (10, 3), (9, 4)).puntos('1', (13, 6), (12, 7), (11, 7))


def obj_palo(d):
    d.linea(2, 12, 11, 3, 'D', 2).linea(2, 12, 11, 3, 'E').linea(4, 9, 6, 7, 'c')
    d.rect(11, 1, 3, 3, 'R').punto(11, 1, 'O').puntos('r', (13, 3), (12, 4)).punto(1, 14, 'D')


def obj_cinta(d):
    d.elipse(7.5, 7, 6.2, 6.2, '2').elipse(7, 6.4, 5.2, 5.2, '3').elipse(7.5, 7, 4.4, 4.4, '1')
    d.elipse(7.5, 7, 3.4, 3.4, 'b').elipse(7.5, 7, 2.4, 2.4, 'K').elipse(7.5, 7, 1.6, 1.6, None)
    d.rect(8, 12, 6, 2, '2').rect(8, 12, 6, 1, '3').puntos('1', (13, 13))


def obj_cobija(d):
    d.plantilla('''
        ................
        ................
        ..RRRRRRRRRRRr..
        .RORRRRRRRRRRrr.
        .CCCCCCCCCCCCcc.
        .TTTTTTTTTTTTtt.
        .RRRRRRRRRRRRrr.
        .KKKKKKKKKKKKKK.
        .RORRRRRRRRRRrr.
        .CCCCCCCCCCCCcc.
        .TATTTTTTTTTTtt.
        .RRRRRRRRRRRRrr.
        .rrrrrrrrrrrrrr.
        .C.C.C.C.C.C.C..''')


def obj_media(d):
    d.plantilla('''
        ................
        ....RRRRRR......
        ....RRRRRr......
        ....CCCCCc......
        ....RRRRRr......
        ....CCCCCc......
        ....WCCCCc......
        ....WCCCCc......
        ....WCCCCCc.....
        ....WCCCCCCCc...
        ...RRCCCCCCCRR..
        ...RRRCCCCCRRRr.
        ....RRCCCCcRRRr.
        .....cccccccrr..''')


def obj_jabon(d):
    d.plantilla('''
        ................
        ..........WL....
        ..........LL....
        ...WL...........
        ...LL...........
        ....IIIIIIIII...
        ..IIWWWWIIIIIII.
        .IWWIIIIIIIIIII.
        .IWIIOOOOOIIIII.
        .IIIIOIIIOIIIIO.
        .IIIIOOOOOIIIOO.
        .OIIIIIIIIIIOOR.
        ..OOOOOOOOOOOR..
        ................''')


def obj_carton(d):
    d.plantilla('''
        ................
        ..cccccccc.ccc..
        .cEEEEEEEEcEEED.
        .cEEEEEEEEEEEED.
        .cEEERREEEEDEED.
        .cEERRRREEEDEED.
        .cERRRRRREEDEED.
        .cEEERREEEEDEED.
        .cEEERREEEEDEED.
        .cERRRRRREEDEED.
        .cEEEEEEEEEEEED.
        .DDDDDDDDDDDDDD.
        .cdcdcdcdcdcdcd.
        .DDDDDDDDDDDDDd.''')


def obj_alambre(d):
    # rollo amarrado, con la punta suelta
    for radio, tono in ((6.4, '1'), (5.5, '3'), (4.6, '1')):
        d.elipse(7, 8.6, radio, radio * 0.9, tono)
    d.elipse(7, 8.6, 3.7, 3.3, None)
    d.linea(10, 4, 14, 0, '3').puntos('1', (14, 1), (13, 2)).rect(6, 12, 3, 3, 'R').punto(6, 12, 'O')


def obj_lima(d):
    d.linea(1, 13, 5, 9, 'D', 2).linea(1, 12, 5, 8, 'E', 1).rect(5, 8, 2, 2, 'M')
    d.linea(7, 6, 12, 1, '2', 3).linea(7, 6, 12, 1, '3')
    d.puntos('0', (8, 7), (9, 6), (10, 5), (11, 4), (12, 3), (13, 2), (9, 8), (11, 6), (13, 4)).punto(14, 1, '3')


def obj_tijeras(d):
    d.linea(3, 1, 8, 8, '3', 2).linea(4, 1, 9, 8, '1').linea(12, 1, 7, 8, '2', 2).linea(12, 1, 7, 8, 'W')
    d.rect(7, 7, 2, 2, '0')
    for x in (2, 9):
        d.plantilla(['.OOR.', 'O...R', 'O...R', 'O...r', '.RRr.'], x, 9)


def obj_tubo(d):
    d.rect(3, 3, 5, 9, '2').rect(3, 3, 1, 9, '3').rect(4, 3, 1, 8, 'W').rect(6, 3, 2, 6, '1')
    d.rect(4, 9, 9, 4, '2').rect(5, 9, 8, 1, '3').rect(4, 12, 9, 1, '0').rect(4, 11, 9, 1, '1').punto(3, 11, '1')
    # roscas de las dos puntas
    d.rect(2, 1, 7, 3, '2').rect(2, 1, 1, 3, 'W').rect(3, 1, 5, 1, '0').rect(7, 2, 2, 2, '1')
    d.rect(12, 7, 3, 7, '2').rect(12, 7, 3, 1, 'W').rect(12, 12, 3, 2, '0').rect(14, 8, 1, 4, '1')


def obj_arepa(d):
    d.elipse(7.5, 8.8, 6.6, 5, 'm').elipse(7.5, 7.6, 6.6, 5.2, 'Y').elipse(7.3, 7.2, 5.6, 4.2, 'C').elipse(6, 5.8, 3, 1.6, 'W')
    # marcas de la parrilla
    d.linea(3, 9, 7, 4, 'E').linea(6, 11, 11, 5, 'E').puntos('m', (5, 7), (9, 8))


def obj_tinto(d):
    d.plantilla('''
        ................
        ................
        ................
        ................
        ................
        ..WWWWWWWWWW....
        ..WddddddddC.CC.
        ..WWeeeeeeCCC.C.
        ..WWWWWWWWCc..C.
        ..WTTTTTTTTt.cc.
        ..WWWWWWWCCccc..
        ...WWWWWCCc.....
        ....WCCCcc......
        .3332222222211..
        ...22222211.....''')


def obj_pala(d):
    d.linea(8, 7, 13, 2, 'D', 2).linea(8, 7, 13, 2, 'E').rect(12, 1, 3, 2, 'E').punto(14, 2, 'D')
    d.rect(7, 6, 3, 3, '3').puntos('1', (9, 8), (8, 8), (9, 7)).punto(7, 7, 'W')
    d.elipse(4.5, 10.5, 3.6, 3.6, '2').elipse(4, 10, 2.2, 2.2, '3').puntos('W', (3, 9), (2, 10)).puntos('1', (7, 12), (6, 13), (5, 13))


def obj_tapete(d):
    """Pedazo de piso falso con una esquina doblada que muestra el cartón."""
    for y in range(13):
        for x in range(14):
            if x + y <= 19:
                d.punto(x + 1, y + 1, 'E' if x >= 7 and y >= 6 else '2')
    d.rect(1, 1, 14, 1, '3').rect(1, 1, 1, 13, '3').rect(1, 6, 14, 1, '1').rect(8, 1, 1, 6, '1').rect(5, 7, 1, 7, '1')
    d.rect(8, 7, 7, 1, 'c').rect(8, 7, 1, 7, 'c').puntos('D', *((x + 1, 20 - x) for x in range(7, 14)))
    d.puntos('0', (3, 3), (4, 4), (4, 5), (11, 3), (12, 4))


def obj_muneco(d):
    d.plantilla('''
        .....RRRR.......
        ....RCRCRR......
        ...RCRCRCRR.....
        ...RRRRRRRR.....
        ...IIIIIIII.....
        ...IKIIIKII.....
        ...IIIOIIIO.....
        ...IIKKKIIO.....
        ....IIIIIO......
        ..RRRRRRRRRRr...
        .RCCCCCCCCCCcr..
        .TTTTTTTTTTTTtt.
        .RRRRRRRRRRRRrr.
        .CCCCCCCCCCCCcc.''')


def obj_ganzua(d):
    d.linea(5, 9, 11, 3, '2', 2).linea(5, 9, 11, 3, 'W')
    d.puntos('W', (12, 2), (13, 2)).puntos('2', (13, 3), (14, 3), (14, 4), (13, 4), (14, 5)).punto(13, 5, '1')
    # mango de cinta
    d.linea(1, 12, 4, 9, 'T', 3).linea(1, 12, 4, 9, 'A').linea(3, 14, 6, 11, 't').puntos('t', (3, 11), (4, 12), (5, 9), (6, 10))


def obj_cortafrio(d):
    d.linea(2, 12, 6, 7, 'R', 2).linea(2, 12, 6, 7, 'O').linea(12, 12, 8, 7, 'r', 2).linea(12, 12, 8, 7, 'R')
    d.rect(1, 13, 3, 2, 'k').rect(12, 13, 3, 2, 'k')
    d.plantilla(['.33...11.', '333...211', '33.....11', '332...211', '.3322211.', '..32221..', '..32K21..'], 3, 1)


def dibujar_objetos():
    sprites = {}
    for id_objeto in OBJETOS:
        d = Dibujo()
        globals()[f'obj_{id_objeto}'](d)
        sprites[f'obj_{id_objeto}'] = d.contorno()
    # el vapor va sin contorno
    sprites['obj_tinto'].puntos('2', (4, 3), (5, 2), (5, 1), (4, 0), (8, 3), (7, 2), (7, 1), (8, 0))
    return sprites


# ---------------------------------------------------------------- marcas


def dibujar_marcas():
    signo = Dibujo().rect(6, 2, 4, 7, 'R').rect(6, 2, 1, 7, 'O').rect(6, 11, 4, 3, 'R').punto(6, 11, 'O').contorno()
    pregunta = Dibujo().plantilla([
        '.YYYYYY.', 'YYMMMMYM', 'YM....MM', '.....YMM', '...YYMM.', '...YM...', '........', '...YM...', '...MM...'], 4, 3).contorno()
    zzz = Dibujo().plantilla(['WWWWWWW', 'LLLLWWL', '...WWL.', '..WWL..', '.WWL...', 'WWWWWWW', 'LLLLLLL'], 1, 8)
    zzz.plantilla(['WWWWW', '...WL', '..WL.', '.WL..', 'WWWWW'], 9, 1).contorno()
    flecha = Dibujo().plantilla('''
        ................
        ................
        ........Y.......
        ........YY......
        ........YYY.....
        .YYYYYYYYYYY....
        .YMMMMMMMMMMM...
        .MMMMMMMMMMMMM..
        .MMMMMMMMMMMm...
        .mmmmmmmMMMm....
        ........MMm.....
        ........Mm......
        ........m.......''').contorno()
    sombra = Dibujo(14, 6).elipse(6.5, 2.5, 7, 3, 'sombra')
    return {'marca_exclamacion': signo, 'marca_interrogacion': pregunta, 'marca_zzz': zzz, 'flecha': flecha, 'sombra': sombra}


# ---------------------------------------------------------------- íconos y portada

CARA_GRANDE = '''
..........KKK...KKKK......
.......KKKHHHKKKHHHHK.....
.....KKHHHHHHHHHHHHHHKK...
...KKHHHHHHHHHHHHHHHHHHK..
..KHHHHjjjjHHHHHHHHHHHHHK.
..KHHHjjjHHHHHHHHHHHHHHHK.
.KHHHjjHHHHHHHHHHHHHHHHHHK
.KHHHjHHHHHHHHHHHHHHHHHhHK
.KHHHHHHHHHHHHHHHHHHHHHhHK
.KHHHHHHHHHHHHHHHHHHHHHhHK
.KHHHHSHHHHSSHHHHSHHHHhhHK
.KHHHSSHHHSSSSHHHSSHHHhhHK
.KHHSSSSHSSSSSSHSSSSHHhhK.
.KHHSSSSSSSSSSSSSSSSSHhhK.
KKHSSHHHHSSSSSSHHHHSSShKK.
KSSSSSSSSSSSSSSSSSSSSSSSSK
KSsSSWWWWSSSSSSWWWWSSSSsSK
KSsSSWWKKSSSSSSWWKKSSSSsSK
KsSSSWWKKSSSSSSWWKKSSSSSsK
.KKSSWWKKSSSSSSWWKKSSSSKK.
...KSSSSSSSSssSSSSSSSSsK..
...KSSSSSSSsssSSSSSSSssK..
...KsSSSSSSSSSSSSKSSSsK...
....KsSSSSKKKKKKKSSssK....
.....KsSSSSSSSSSSSssK.....
......KKssssssssssKK......
........KKKKKKKKKK........
'''

MANO = '''
.KKKKKK.
KSSKSKSK
KSSKSKSK
KSsKsKsK
.KKKKKK.
'''

CUCHARA = '''
.KKKK.
K3WW2K
K3W22K
K32221
K22211
.K211K
..K1K.
..K2K.
..K2K.
..K2K.
..K2K.
..K2K.
..K2K.
'''

ROL_JUGADOR = {'S': 'p', 's': 'q', 'H': 'e', 'h': 'k', 'j': 'd'}


def ladrillos(d, x0, y0, ancho, alto, tonos, pieza=8, hilada=4):
    medio, junta, luz = tonos
    d.rect(x0, y0, ancho, alto, medio)
    for y in range(alto):
        fila = y // hilada
        for x in range(ancho):
            corrido = (x + x0 + fila % 2 * (pieza // 2)) % pieza
            if y % hilada == hilada - 1 or corrido == 0:
                d.punto(x0 + x, y0 + y, junta)
            elif y % hilada == 0 and corrido < 4 and (fila * 7 + (x + x0) // pieza * 3) % 4 == 0:
                d.punto(x0 + x, y0 + y, luz)


def icono(lado):
    """El preso se asoma por un hueco bajo el muro. El motivo ocupa 36×36; lo que sobra es fondo."""
    d, m = Dibujo(lado, lado), (lado - 36) // 2
    azar = random.Random('icono')
    ladrillos(d, 0, 0, lado, lado, ('R', 'r', 'O'))
    d.elipse(m + 17.5, m + 19, 16.6, 18.6, 'r').elipse(m + 17.5, m + 19, 15.6, 17.6, 'N')
    d.plantilla(CARA_GRANDE, m + 5, m + 3, ROL_JUGADOR)
    d.rect(m + 9, m + 29, 18, 4, 'M').rect(m + 8, m + 29, 1, 4, 'K').rect(m + 27, m + 29, 1, 4, 'K').rect(m + 23, m + 29, 4, 4, 'm')
    # tierra: tapa todo lo que queda por debajo del borde del hueco
    d.rect(0, m + 32, lado, lado, 'D').rect(0, m + 31, m + 3, 1, 'K').rect(m + 33, m + 31, lado, 1, 'K').rect(0, m + 32, lado, 1, 'E')
    for _ in range(lado * 2):
        d.punto(azar.randrange(lado), azar.randrange(m + 33, lado), azar.choice('dEd'))
    d.plantilla(CUCHARA, m + 29, m + 17)
    return d.plantilla(MANO, m, m + 28, ROL_JUGADOR).plantilla(MANO, m + 28, m + 28, ROL_JUGADOR)


def dibujar_iconos():
    """Ampliaciones enteras del motivo; los restos se recortan por igual a cada lado."""
    def ampliar(rejilla, veces, lado):
        grande = icono(rejilla).imagen().resize((rejilla * veces, rejilla * veces), Image.NEAREST).convert('RGB')
        sobra = (rejilla * veces - lado) // 2
        return grande.crop((sobra, sobra, sobra + lado, sobra + lado))
    # en el adaptable el motivo ocupa el 77 % del ancho: dentro de la zona segura del 80 %
    return {'icono-32': ampliar(32, 1, 32), 'icono-180': ampliar(36, 5, 180), 'icono-192': ampliar(39, 5, 192),
            'icono-512': ampliar(37, 14, 512), 'icono-512-maskable': ampliar(47, 11, 512)}


ANCHO_PORTADA, ALTO_PORTADA = 240, 160
TRAMA = ((0, 2), (3, 1))        # tramado ordenado de 2×2 para los degradados


def portada_cielo(d, azar):
    tonos = ('N', 'cielo1', 'cielo2', 'cielo3')
    for y in range(90):
        for x in range(ANCHO_PORTADA):
            nivel = y / 90 * 3 + TRAMA[y % 2][x % 2] / 4
            d.punto(x, y, tonos[min(3, int(nivel))])
    for _ in range(90):
        d.punto(azar.randrange(ANCHO_PORTADA), azar.randrange(56), azar.choice(('L', 'cielo3', 'cielo3', 'C')))
    luna_x, luna_y = 138, 38
    for y in range(luna_y - 24, luna_y + 25):
        for x in range(luna_x - 24, luna_x + 25):
            distancia = ((x - luna_x) ** 2 + (y - luna_y) ** 2) ** 0.5
            if distancia < 23 and TRAMA[y % 2][x % 2] < (23 - distancia) / 2.2:
                d.punto(x, y, 'cielo3')
    d.elipse(luna_x, luna_y, 15.4, 15.4, 'c').elipse(luna_x - 1, luna_y - 1, 14.2, 14.2, 'C').elipse(luna_x - 3, luna_y - 4, 10, 9, 'W')
    d.elipse(luna_x + 5, luna_y + 4, 3.4, 2.8, 'c').elipse(luna_x - 6, luna_y + 5, 2.4, 2, 'c').elipse(luna_x + 2, luna_y - 7, 2, 1.6, 'c')


def portada_cerros(d, azar):
    """Cerros con el barrio encendido, detrás del muro."""
    alturas = (63, 55, 50, 53, 60, 66, 63, 57, 52, 53, 60, 64, 58)
    for x in range(ANCHO_PORTADA):
        tramo, parte = divmod(x, 20)
        parte /= 20
        suave = parte * parte * (3 - 2 * parte)
        cima = round(alturas[tramo] * (1 - suave) + alturas[tramo + 1] * suave)
        d.rect(x, cima, 1, 90 - cima, 'cerro')
        for y in range(cima + 3, 86, 2):
            if x % 2 == 0 and azar.random() < 0.16:
                d.punto(x, y, azar.choice(('M', 'Y', 'm', 'm', 'O')))


def portada_muro(d):
    ladrillos(d, 0, 80, ANCHO_PORTADA, 32, ('muro_noche1', 'muro_noche0', 'muro_noche2'), 12, 5)
    d.rect(0, 75, ANCHO_PORTADA, 5, 'tope3').rect(0, 75, ANCHO_PORTADA, 1, '1').rect(0, 79, ANCHO_PORTADA, 1, 'K')
    # vidrios de botella y rollos de alambre sobre el muro
    for x in range(3, ANCHO_PORTADA, 9):
        claro, medio = (('A', 'T'), ('V', 'g'), ('E', 'd'))[x // 9 % 3]
        d.puntos(claro, (x, 72), (x, 73), (x, 74)).puntos(medio, (x + 1, 73), (x + 1, 74), (x - 1, 74))
    for x in range(-4, ANCHO_PORTADA, 8):
        for i, j in ((2, 0), (3, 0), (4, 0), (5, 1), (6, 2), (7, 3), (7, 4), (6, 5), (5, 6), (1, 1), (0, 2), (0, 3), (0, 4), (1, 5), (2, 6)):
            d.punto(x + i, 66 + j, '2' if j < 3 else '0')


def portada_piso(d, azar):
    d.rect(0, 112, ANCHO_PORTADA, 48, 'piso_noche1').rect(0, 112, ANCHO_PORTADA, 2, 'piso_noche0')
    for _ in range(560):
        d.punto(azar.randrange(ANCHO_PORTADA), azar.randrange(114, ALTO_PORTADA), azar.choice(('piso_noche0', 'piso_noche2')))
    # líneas de la cancha, gastadas
    for x in range(ANCHO_PORTADA):
        if azar.random() < 0.7:
            d.punto(x, 144, 'piso_noche2')
        if azar.random() < 0.7:
            d.punto(x, 145, 'piso_noche2')


def portada_torre(d):
    # patas y travesaños
    for x in (66, 91):
        d.rect(x, 62, 4, 52, 'K').rect(x + 1, 62, 2, 51, 'd').rect(x + 1, 62, 1, 51, 'D')
    for y in (66, 86):
        d.linea(70, y, 90, y + 18, 'K', 2).linea(70, y + 18, 90, y, 'K', 2).linea(70, y, 90, y + 18, 'd').linea(70, y + 18, 90, y, 'd')
    # piso, baranda y caseta
    d.rect(60, 58, 41, 5, 'K').rect(61, 59, 39, 2, 'D').rect(61, 61, 39, 1, 'd')
    d.rect(65, 34, 31, 24, 'K').rect(66, 35, 29, 23, 't').rect(66, 47, 29, 11, 'D').rect(66, 47, 29, 1, 'E')
    for x in range(70, 95, 5):
        d.rect(x, 48, 1, 10, 'd')
    d.rect(68, 36, 25, 10, 'm').rect(69, 37, 23, 9, 'M').rect(69, 37, 23, 2, 'Y')
    # guardia a contraluz
    d.rect(76, 37, 7, 2, 'K').rect(75, 38, 9, 1, 'K').rect(77, 39, 9, 1, 'K').rect(76, 40, 7, 3, 'K').punto(83, 41, 'K')
    d.rect(78, 43, 4, 1, 'K').rect(74, 44, 12, 1, 'K').rect(73, 45, 14, 1, 'K')
    # techo de zinc
    for i in range(7):
        d.rect(63 - i, 28 + i, 35 + 2 * i, 1, 'K')
    for i in range(5):
        for x in range(64 - i, 97 + i):
            d.punto(x, 29 + i, '1' if x % 3 else '0')
    # reflector
    d.rect(96, 48, 9, 9, 'K').rect(97, 49, 4, 7, '0').rect(101, 49, 3, 7, 'Y').rect(102, 50, 2, 5, 'W')


def portada_malla(d):
    """Malla en primer plano, abierta al centro: enmarca al protagonista."""
    for x0, x1 in ((0, 62), (178, ANCHO_PORTADA)):
        for y in range(91, 124):
            for x in range(x0, x1):
                if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                    d.punto(x, y, '1')
        d.rect(x0, 89, x1 - x0, 2, '2').rect(x0, 91, x1 - x0, 1, 'K').rect(x0, 124, x1 - x0, 1, '0')
        for x in range(x0 + (2 if x0 else 1), x1, 29):
            d.rect(x, 83, 4, 45, 'K').rect(x + 1, 84, 2, 43, '2').rect(x + 2, 84, 1, 43, '0')


def portada_protagonista(azar):
    """El preso saliendo del hueco, en su propio dibujo; se pega de una sola vez donde haga falta."""
    d = Dibujo(74, 52)
    # montón de tierra y boca del hueco
    d.elipse(37, 40, 36.5, 11, 'e').elipse(37, 39, 34.5, 9.6, 'd').elipse(36, 38, 31.5, 8, 'D')
    for _ in range(190):
        x, y = azar.randrange(74), azar.randrange(29, 51)
        if d.ver(x, y) in ('d', 'D', 'e'):
            d.punto(x, y, azar.choice('EdeD'))
    d.elipse(37, 37, 25, 6, 'K')
    # hombros y mangas
    for y in range(28, 41):
        medio = min(17, 9 + (y - 28) * 2)
        d.rect(37 - medio - 1, y, 2 * medio + 2, 1, 'K').rect(37 - medio, y, 2 * medio, 1, 'M')
        d.rect(37 + medio // 2, y, medio - medio // 2, 1, 'm').rect(37 - medio, y, 2, 1, 'Y')
    d.rect(25, 34, 1, 6, 'm').rect(48, 34, 1, 6, 'K')
    d.rect(31, 27, 12, 3, 'q').rect(33, 30, 8, 1, 'q')
    d.plantilla(CARA_GRANDE, 24, 2, ROL_JUGADOR)
    # borde de tierra delante del cuerpo
    for x in range(12, 63):
        arriba = 39 - (x * 7 % 5 == 0) - (x * 3 % 7 == 0) - abs(x - 37) // 12
        d.rect(x, arriba, 1, 45 - arriba, 'D').punto(x, arriba, 'E')
    for _ in range(60):
        d.punto(azar.randrange(14, 60), azar.randrange(41, 46), azar.choice('Ede'))
    d.plantilla(CUCHARA, 58, 21)
    return d.plantilla(MANO, 14, 33, ROL_JUGADOR).plantilla(MANO, 56, 33, ROL_JUGADOR)


def dibujar_portada():
    azar = random.Random('portada')
    fondo = Dibujo(ANCHO_PORTADA, ALTO_PORTADA)
    portada_cielo(fondo, azar)
    portada_cerros(fondo, azar)
    portada_muro(fondo)
    portada_piso(fondo, azar)
    imagen = fondo.imagen()
    # haz del reflector: pasa por encima del protagonista y cae a su derecha
    haz = Image.new('RGBA', imagen.size)
    trazo = ImageDraw.Draw(haz)
    trazo.polygon(((103, 50), (103, 55), (170, 124), (226, 112)), fill=(248, 208, 106, 52))
    trazo.polygon(((103, 51), (103, 54), (182, 121), (216, 114)), fill=(255, 248, 228, 74))
    trazo.ellipse((168, 108, 230, 128), fill=(255, 248, 228, 96))
    imagen.alpha_composite(haz)
    frente = Dibujo(ANCHO_PORTADA, ALTO_PORTADA)
    portada_torre(frente)
    portada_malla(frente)
    frente.pegar(portada_protagonista(azar), 83, 87)
    imagen.alpha_composite(frente.imagen())
    return imagen.convert('RGB')


# ---------------------------------------------------------------- hoja


def armar_hoja(sprites, ancho=256):
    """Acomoda por filas, de mayor a menor altura, con 1 px libre entre sprites."""
    lugares, x, y, alto_fila = {}, 1, 1, 0
    for nombre, d in sorted(sprites.items(), key=lambda par: -par[1].alto):
        if x + d.ancho + 1 > ancho:
            x, y, alto_fila = 1, y + alto_fila + 1, 0
        lugares[nombre] = (x, y, d.ancho, d.alto)
        x += d.ancho + 1
        alto_fila = max(alto_fila, d.alto)
    hoja = Image.new('RGBA', (ancho, y + alto_fila + 1))
    for nombre, (x, y, _, _) in lugares.items():
        hoja.paste(sprites[nombre].imagen(), (x, y))
    return hoja, {nombre: lugares[nombre] for nombre in sprites}


def escribir_coordenadas(ruta, hoja, lugares):
    texto = ['"""Coordenadas de cada sprite en la hoja. Lo escribe herramientas/generar_sprites.py: no editar."""', '',
             "HOJA = 'recursos/sprites.png'", f'ANCHO_HOJA = {hoja.width}', f'ALTO_HOJA = {hoja.height}', '',
             '# nombre: (x, y, ancho, alto)', 'SPRITES = {']
    texto += [f'    {nombre!r}: {lugar},' for nombre, lugar in lugares.items()]
    ruta.write_text('\n'.join(texto) + '\n}\n', encoding='utf-8')


def principal():
    sprites = {**dibujar_pisos(), **dibujar_estructura(), **dibujar_muebles(),
               **dibujar_personajes(), **dibujar_objetos(), **dibujar_marcas()}
    hoja, lugares = armar_hoja(sprites)
    hoja.save(RAIZ / 'recursos' / 'sprites.png', optimize=True)
    escribir_coordenadas(RAIZ / 'juego' / 'datos' / 'sprites.py', hoja, lugares)
    carpeta = RAIZ / 'recursos' / 'iconos'
    carpeta.mkdir(exist_ok=True)
    for nombre, imagen in dibujar_iconos().items():
        imagen.save(carpeta / f'{nombre}.png', optimize=True)
    dibujar_portada().save(RAIZ / 'recursos' / 'portada.png', optimize=True)
    print(f'{len(sprites)} sprites en {hoja.width}×{hoja.height}')


if __name__ == '__main__':
    principal()
