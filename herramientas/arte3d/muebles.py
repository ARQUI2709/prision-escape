"""Muebles de la cárcel. El frente mira a +z y el respaldo (lo que va contra la pared) a −z."""
import math
from functools import partial

import numpy as np

from .malla import (Malla, _sin_vacios, aro, bloque, caja, capsula, cilindro, elipsoide, esfera, extruir, mancha, plano,
                    texto, torno, tubo)
from .malla import unir as _unir
from .paleta import a_rgb, aclarar, mezclar, oscurecer

JABON = '#a9dcc6'       # el muñeco tiene cabeza de barra de jabón


# ---------------------------------------------------------------- piezas compartidas

def unir(*piezas) -> Malla:
    """Como la del kit, pero acepta listas dentro de listas."""
    def sueltas(cosas):
        for x in cosas:
            if isinstance(x, (list, tuple)):
                yield from sueltas(x)
            else:
                yield x
    return _unir(list(sueltas(piezas)))


def _relleno(ancho, alto, fondo, color, en=(0, 0, 0)) -> Malla:
    """Caja de 12 triángulos para lo que casi no se ve (fondos, sombras, papeles)."""
    return caja(ancho, alto, fondo, color, 0, en)


def _pote(radio, alto, color, lados=8, arriba=None, en=(0, 0, 0)) -> Malla:
    """Cilindro sencillo sin fondo, para frascos y tarros que ya están apoyados en algo."""
    punta = radio if arriba is None else arriba
    return torno([(radio, 0), (punta, alto), (0, alto)], color, lados, en)


def _etiqueta(ancho, alto, color, en=(0, 0, 0)) -> Malla:
    """Rectángulo de dos triángulos que mira a +z, para pegarlo casi a ras de otra cara (0.004 de separación)."""
    x, y = ancho / 2, alto
    return Malla([[(-x, 0, 0), (x, 0, 0), (x, y, 0)], [(-x, 0, 0), (x, y, 0), (-x, y, 0)]], a_rgb(color)).mover(*en)


def _cubierta(ancho, fondo, color, en=(0, 0, 0), lado=0.4) -> Malla:
    """Cara de arriba con vértices propios. Sin ella, una tabla con las esquinas metidas en los postes sale toda
    oscura: la sombra de contacto se calcula en los vértices y se reparte por la cara. `en` va 0.004 sobre la tabla."""
    return plano(ancho, fondo, color, en).subdividir(lado)


def _disco(radio, grueso, color, en=(0, 0, 0), lados=10, bisel=0.012, eje='z') -> Malla:
    """Cilindro acostado que crece desde `en` hacia +z o +x: perillas, ruedas, lentes, discos."""
    m = cilindro(radio, grueso, color, lados, bisel)
    return (m.girar('x', 90) if eje == 'z' else m.girar('z', -90)).mover(*en)


def _corrida(parte, alto, fondo, color, bisel=0.02, y=0.0, z=0.0, borde=0.0) -> Malla:
    """Pieza larga en x que empalma: llega recta a ±0.5 donde sigue y remata biselada en 0.47 − borde donde termina."""
    x0 = -0.5 if parte != 'izq' else -0.47 + borde
    x1 = 0.5 if parte != 'der' else 0.47 - borde

    def recta(x, y, z):
        if parte != 'izq':
            x = np.where(x < x0 + bisel * 1.01, x0, x)
        if parte != 'der':
            x = np.where(x > x1 - bisel * 1.01, x1, x)
        return x, y, z
    return _sin_vacios(caja(x1 - x0, alto, fondo, color, bisel, ((x0 + x1) / 2, y, z)).deformar(recta))


def _riel(parte, radio, color, y, z, borde=0.0, lados=6) -> Malla:
    """Tubo largo en x que empalma."""
    x0 = -0.5 if parte != 'izq' else -0.47 + borde
    x1 = 0.5 if parte != 'der' else 0.47 - borde
    return tubo([(x0, y, z), (x1, y, z)], radio, color, lados)


def _rayado(puntos, radio, colores, lados=6) -> Malla:
    """Tubo con un color por tramo: medias, cuerdas."""
    m = tubo(puntos, radio, colores[0], lados)
    c = m.c.copy()
    for i in range(len(puntos) - 1):
        c[i * lados * 2:(i + 1) * lados * 2] = a_rgb(colores[i % len(colores)])
    return m._con(c=c)


def _calcado(malla) -> Malla:
    """Solo la cara de adelante: letras y calcomanías pegadas a otra pieza."""
    n = np.cross(malla.p[:, 1] - malla.p[:, 0], malla.p[:, 2] - malla.p[:, 0])
    ver = n[:, 2] > 0.7 * np.linalg.norm(n, axis=1)
    return malla._con(**{campo: getattr(malla, campo)[ver] for campo in 'pcbma'})


def _estrella(radio, color, grueso=0.02) -> Malla:
    """Calcomanía de cinco puntas, de pie."""
    t = np.arange(10) * math.pi / 5
    r = np.where(np.arange(10) % 2 == 0, radio, radio * 0.48)
    return extruir(np.column_stack([r * np.sin(t), r * np.cos(t)]), grueso, color)


def _acostar(malla) -> Malla:
    """Lo que estaba de pie mirando a +z queda boca arriba, con la cabeza hacia −z."""
    return malla.girar('x', -90)


# ---------------------------------------------------------------- camas

def _cobija(y, alto, color, franja, bulto=None) -> Malla:
    """Sábana doblada y cobija en una sola tela, tendida sobre un colchón de 0.84 desde `y`. `bulto(x, z)` la levanta."""
    dentro = (-0.24, -0.12, 0.0, 0.12, 0.24) if bulto else (-0.2, 0.2)
    ancho = [(-0.455, 0.0), (-0.455, alto - 0.05), (-0.39, alto), *((x, alto) for x in dentro), (0.39, alto),
             (0.455, alto - 0.05), (0.455, 0.0)]
    # (hasta z, color del tramo, altura relativa)
    largo = [(0.17, 'blanco', 0.80), (0.20, 'blanco', 1.04), (0.33, 'blanco', 1.04), (0.345, color, 0.97)]
    largo += [(z, color, 1.0) for z in ((0.48, 0.62, 0.78, 0.94) if bulto else ())]
    largo += [(1.08, color, 1.0), (1.17, franja, 1.0), (1.26, color, 1.0), (1.35, franja, 1.0), (1.42, color, 0.98),
              (1.45, color, 0.70), (1.455, color, 0.0)]
    filas = []
    for z, _, k in largo:
        filas.append([(x, y + h * k + (bulto(x, z) if bulto and h == alto and abs(x) < 0.3 else 0), z) for x, h in ancho])
    caras, colores = [], []
    for f0, f1, (_, c, _) in zip(filas, filas[1:], largo[1:]):
        for i in range(len(ancho) - 1):
            caras += [(f0[i], f1[i], f1[i + 1]), (f0[i], f1[i + 1], f0[i + 1])]
            colores += [a_rgb(c)] * 2
    return Malla(np.array(caras), np.array(colores)[:, None, :], angulo=75)


def _bulto(x, z):
    """Silueta de alguien «durmiendo»: hombros, cadera, piernas y pies parados."""
    def loma(zc, largo, alto, ancho):
        return alto * max(0.0, 1 - ((z - zc) / largo) ** 2) * max(0.0, 1 - (x / ancho) ** 2)
    return max(loma(0.46, 0.24, 0.23, 0.34), loma(0.78, 0.26, 0.15, 0.28), loma(1.24, 0.14, 0.22, 0.27),
               loma(1.0, 0.34, 0.07, 0.24))


def _cama_tendida(y, color, franja, muneco=False) -> Malla:
    """Colchón, almohada y cobija; `y` es la base del colchón. La cobija queda en y + 0.14."""
    return unir(
        caja(0.84, 0.11, 1.84, 'crema', 0.04, (0, y, 0.5)), _cubierta(0.76, 0.54, 'crema', (0, y + 0.113, -0.12), 0.5),
        caja(0.62, 0.11, 0.32, 'blanco', 0.045, (0, y + 0.09, -0.22)) if muneco else
        bloque(0.62, 0.13, 0.32, 'blanco', 0.06, 1, (0, y + 0.08, -0.22)),
        _cobija(y, 0.14, color, franja, _bulto if muneco else None),
    )


def _cabeza_jabon(y, x=0.0, ladeo=0.0) -> Malla:
    """Barra de jabón con la cara pintada y peluca de medias, recostada en la almohada; `y` es la base del colchón."""
    # se arma mirando hacia arriba y luego se inclina hacia los pies y hacia un lado
    cara = [caja(0.36, 0.20, 0.37, JABON, 0.075)]
    cara += [torno([(0.042, 0), (0.042, 0.03), (0, 0.03)], 'tinta', 7, (s * 0.082, 0.185, -0.01)) for s in (-1, 1)]
    cara.append(tubo([(-0.09, 0.20, 0.075), (0, 0.205, 0.12), (0.09, 0.20, 0.075)], 0.02, 'rojo', 4))
    caida = [(-0.03, 0.10, -0.19), (0.11, 0.21, -0.15), (0.20, 0.15, -0.10), (0.235, 0.04, -0.03), (0.25, -0.04, 0.06)]
    cara += [_rayado(caida, 0.056, ('rojo', 'blanco'), 5),
             _rayado([(-a, b, c) for a, b, c in caida], 0.056, ('mostaza', 'azul_oscuro'), 5),
             _rayado([(0, 0.06, -0.21), (0, 0.20, -0.17), (0.03, 0.225, -0.09)], 0.05, ('mostaza', 'azul_oscuro'), 5)]
    return unir(cara).girar('x', 30).girar('z', -ladeo).mover(x, y + 0.17, -0.24)


def cama(muneco=False):
    fierro, y = 'acero_oscuro', 0.24

    def arco(alto, z):
        return tubo([(-0.43, 0, z), (-0.43, alto - 0.10, z), (-0.35, alto, z), (0.35, alto, z), (0.43, alto - 0.10, z),
                     (0.43, 0, z)],
                    0.036, fierro, 7)
    armazon = unir(arco(0.72, -0.44), arco(0.50, 1.44), caja(0.88, 0.07, 1.86, fierro, 0.02, (0, y - 0.06, 0.5)),
                   [tubo([(x, 0.25, -0.44), (x, 0.72, -0.44)], 0.024, fierro, 5) for x in (-0.2, 0, 0.2)]).metal(0.5)
    chanclas = [unir(cilindro(1, 0.03, 'mostaza', 8, 0).escalar(0.065, 1, 0.13),
                     caja(0.12, 0.05, 0.05, 'azul', 0.015, (0, 0.015, 0.02))).girar('y', g).mover(0.38, 0, z)
                for g, z in ((10, 0.74), (-35, 1.02))]
    piezas = [armazon, _cama_tendida(y, 'rojo', 'mostaza', muneco), chanclas]
    if muneco:
        piezas.append(_cabeza_jabon(y, 0.02, 8))
    else:       # remiendo cosido
        piezas.append(caja(0.22, 0.02, 0.20, 'celeste', 0.008).girar('y', 14).mover(0.16, y + 0.133, 0.70))
    return unir(piezas)


def litera(abajo=False, arriba=False):
    fierro, y0, y1 = 'acero_oscuro', 0.20, 0.84
    postes = [tubo([(x, 0, z), (x, 1.27, z)], 0.036, fierro, 6) for x in (-0.44, 0.44) for z in (-0.44, 1.44)]
    barras = [tubo([(-0.44, y, z), (0.44, y, z)], 0.026, fierro, 5) for z in (-0.44, 1.44) for y in (1.22, 0.54)]
    marcos = [_relleno(0.88, 0.07, 1.86, fierro, (0, y - 0.06, 0.5)) for y in (y0, y1)]
    escalera = [tubo([(0.452, 0, z), (0.452, 1.12, z)], 0.026, 'mostaza', 6) for z in (1.02, 1.30)]
    escalera += [tubo([(0.452, y, 1.02), (0.452, y, 1.30)], 0.024, 'mostaza', 5) for y in (0.24, 0.48, 0.72, 0.96)]
    piezas = [unir(postes, barras, marcos).metal(0.5), escalera, _cama_tendida(y0, 'rojo', 'mostaza', abajo),
              _cama_tendida(y1, 'agua', 'crema', arriba)]
    if abajo:
        piezas.append(_cabeza_jabon(y0, 0.17, 24))
    if arriba:
        piezas.append(_cabeza_jabon(y1, 0.02, 8))
    return unir(piezas)


# ---------------------------------------------------------------- celda

def sanitario():
    loza = unir(
        torno([(0, 0), (0.17, 0), (0.15, 0.05), (0.13, 0.13), (0.21, 0.30), (0.225, 0.36), (0.20, 0.385), (0.15, 0.37),
               (0.12, 0.28), (0, 0.25)],
              'blanco', 14).escalar(1, 1, 1.25).mover(0, 0, 0.12),
        caja(0.22, 0.34, 0.22, 'blanco', 0.03, (0, 0, -0.22)),
        bloque(0.56, 0.34, 0.22, 'blanco', 0.05, 1, (0, 0.38, -0.34)),
        caja(0.60, 0.06, 0.26, 'blanco', 0.025, (0, 0.71, -0.34)),
    ).metal(0.3)
    asiento = aro(0.185, 0.034, 'madera_oscura', 14, 5).escalar(1, 0.8, 1.22).mover(0, 0.395, 0.12)
    agua = cilindro(0.135, 0.02, 'celeste', 10, 0).escalar(1, 1, 1.2).mover(0, 0.30, 0.12).metal(0.5)
    # tapa levantada con forro tejido: toque de la abuela
    tapa = unir(_disco(0.225, 0.03, 'crema', lados=14), _disco(0.195, 0.06, 'rosado', lados=12, bisel=0.03),
                [esfera(0.04, 'crema', 5, (x, y, 0.065)) for x, y in ((0, 0.07), (-0.065, -0.04), (0.065, -0.04))],
                esfera(0.045, 'mostaza', 5, (0, 0, 0.065))).escalar(1, 1.08, 1).girar('x', -10).mover(0, 0.60, -0.205)
    papel = unir(cilindro(0.075, 0.13, 'crema', 10, en=(0.15, 0.77, -0.34)),
                 cilindro(0.03, 0.135, 'madera', 6, 0, en=(0.15, 0.77, -0.34)),
                 caja(0.11, 0.30, 0.02, 'crema', 0.005, (0.15, 0.52, -0.215)))
    chupa = unir(elipsoide(0.115, 0.13, 0.115, 'rojo', 10, (0, 0, 0), 0.5),
                 cilindro(0.028, 0.50, 'madera_clara', 6, 0, en=(0, 0.10, 0))).mover(0.36, 0, 0.02)
    palanca = unir(_disco(0.03, 0.04, 'acero_claro', (-0.19, 0.62, -0.23), 6, 0),
                   caja(0.12, 0.035, 0.03, 'acero_claro', 0.01, (-0.15, 0.60, -0.195))).metal(0.7)
    return unir(loza, asiento, agua, tapa, papel, chupa, palanca)


def _cajonera(madera, tapa, gaveta, perilla) -> Malla:
    """Nochero de dos gavetas con la de arriba entreabierta. La tapa queda en y = 0.62."""
    fondo_gaveta = 0.17
    piezas = [caja(0.12, 0.08, 0.12, oscurecer(madera, 0.35), 0.02, (x, 0, z)) for x in (-0.30, 0.30) for z in (-0.36, 0.14)]
    piezas += [
        caja(0.78, 0.50, 0.62, madera, 0.035, (0, 0.06, -0.12)).degradado(oscurecer(madera, 0.2), madera),
        caja(0.86, 0.07, 0.70, tapa, 0.03, (0, 0.55, -0.12)),
        _relleno(0.66, 0.40, 0.01, oscurecer(madera, 0.55), (0, 0.11, 0.193)),
        caja(0.66, 0.19, 0.05, gaveta, 0.02, (0, 0.10, 0.21)),
        # gaveta abierta: frente, costados y fondo
        caja(0.66, 0.19, 0.05, gaveta, 0.02, (0, 0.33, 0.21 + fondo_gaveta)),
        _relleno(0.58, 0.02, fondo_gaveta, oscurecer(madera, 0.45), (0, 0.36, 0.20 + fondo_gaveta / 2)),
    ]
    piezas += [_relleno(0.03, 0.14, fondo_gaveta, tapa, (x, 0.35, 0.20 + fondo_gaveta / 2)) for x in (-0.29, 0.29)]
    piezas += [_disco(0.045, 0.045, perilla, (0, 0.195, 0.235), 8).metal(0.5),
               _disco(0.045, 0.045, perilla, (0, 0.425, 0.235 + fondo_gaveta), 8).metal(0.5)]
    return unir(piezas)


def cajon():
    pocillo = unir(torno([(0, 0), (0.07, 0), (0.075, 0.13), (0.055, 0.13), (0.05, 0.04), (0, 0.04)], 'celeste', 10),
                   tubo([(0.07, 0.10, 0), (0.12, 0.085, 0), (0.12, 0.04, 0), (0.07, 0.03, 0)], 0.016, 'celeste', 5),
                   tubo([(-0.03, 0.05, 0), (0.06, 0.24, -0.02)], 0.018, 'rojo', 5),
                   caja(0.05, 0.07, 0.04, 'blanco', 0.01, (0.07, 0.21, -0.02))).mover(-0.22, 0.62, -0.22)
    libro = unir(caja(0.26, 0.05, 0.20, 'verde_oscuro', 0.012),
                 _relleno(0.24, 0.03, 0.20, 'crema', (0.012, 0.01, 0.006)),
                 caja(0.23, 0.04, 0.19, 'mostaza', 0.012,
                      (0.01, 0.05, 0)).girar('y', 12)).girar('y', -14).mover(0.17, 0.62, -0.12)
    papeles = unir(_relleno(0.20, 0.01, 0.14, 'blanco').girar('y', 20).girar('x', 25).mover(0.14, 0.47, 0.30),
                   _relleno(0.18, 0.012, 0.12, 'crema').girar('x', 15).mover(-0.10, 0.45, 0.30))
    return unir(_cajonera('madera', 'madera_clara', 'madera_clara', 'acero_claro'), pocillo, libro, papeles)


def cajon_propio():
    media = _rayado([(0.12, 0.42, 0.30), (0.13, 0.55, 0.34), (0.14, 0.53, 0.43), (0.14, 0.42, 0.455),
                     (0.14, 0.31, 0.455), (0.14, 0.23, 0.455), (0.05, 0.19, 0.46)],
                    0.058, ('blanco', 'rojo'), 6).mover(0.02, 0, -0.045)
    estrella = _acostar(_estrella(0.21, 'amarillo', 0.02)).girar('y', 18).mover(-0.04, 0.625, -0.14)
    # más estrellas a los lados y atrás: en la celda queda girado y no se le ve el frente
    pegada = _calcado(_estrella(0.15, 'amarillo'))
    lados = [pegada.girar('z', 14).mover(0, 0.31, 0.382).girar('y', g) for g in (90, -90)]
    lados.append(pegada.girar('z', -10).mover(0.10, 0.31, 0.425).girar('y', 180))
    return unir(_cajonera('azul', 'celeste', aclarar('azul', 0.12), 'amarillo'), media, estrella,
                [x.mover(0, 0, -0.12) for x in lados[:2]], lados[2])


def caneca():
    cuerpo = torno([(0, 0), (0.25, 0), (0.27, 0.03), (0.315, 0.54), (0.35, 0.56), (0.35, 0.62), (0.30, 0.62),
                    (0.29, 0.50), (0, 0.47)],
                   'verde', 14)
    cuerpo = unir(cuerpo.degradado(oscurecer('verde', 0.3), 'verde'),
                  torno([(0.285, 0.20), (0.305, 0.21), (0.31, 0.26), (0.29, 0.27)], 'verde_oscuro', 14))
    bolsa = torno([(0.352, 0.575), (0.37, 0.60), (0.35, 0.645), (0.29, 0.63), (0.27, 0.52), (0, 0.50)], 'tinta', 14)
    basura = [esfera(r, c, 6, en).facetar()
              for r, c, en in ((0.13, 'blanco', (-0.10, 0.62, 0.06)), (0.11, 'crema', (0.02, 0.62, -0.15)),
                               (0.12, 'mostaza', (-0.15, 0.60, -0.12)))]
    lata = unir(cilindro(0.075, 0.17, 'rojo', 8, 0.01),
                cilindro(0.076, 0.05, 'blanco', 8, 0,
                         en=(0, 0.06, 0))).girar('z', -50).girar('y', 40).mover(0.08, 0.58, -0.02)
    # cáscara de banano desmayada sobre el borde
    cascara = [tubo([(0, 0.13, 0), (0.05, 0.10, 0), (0.11, 0.03, 0), (0.13, -0.08, 0),
                     (0.115, -0.17 - 0.03 * (i % 2), 0)],
                    0.036, 'amarillo', 5).girar('y', g)
               for i, g in enumerate((-90, -40, 20, 170))]
    cascara.append(cilindro(0.03, 0.09, 'madera_oscura', 5, 0, en=(0, 0.11, 0)))
    return unir(cuerpo, bolsa, basura, lata, unir(cascara).mover(0.19, 0.66, 0.20))


# ---------------------------------------------------------------- comedor y cocina

def _bandeja(color) -> Malla:
    return unir(caja(0.40, 0.035, 0.30, color, 0.015), _relleno(0.34, 0.004, 0.24, oscurecer(color, 0.18), (0, 0.035, 0)))


def mesa(parte):
    piezas = [_corrida(parte, 0.05, 0.86, 'agua', 0.02, 0.50).degradado('agua', aclarar('agua', 0.25)),
              _corrida(parte, 0.035, 0.90, 'acero_claro', 0.012, 0.485, borde=-0.005).metal(0.5)]
    pata = unir(tubo([(0, 0.02, -0.34), (0, 0.46, -0.30), (0, 0.46, 0.30), (0, 0.02, 0.34)], 0.035, 'acero_oscuro', 6),
                caja(0.12, 0.03, 0.12, 'carbon', 0.01, (0, 0, -0.34)),
                caja(0.12, 0.03, 0.12, 'carbon', 0.01, (0, 0, 0.34))).metal(0.4)
    piezas.append(pata.mover({'izq': -0.36, 'centro': 0, 'der': 0.36}[parte]))
    piezas.append(_riel(parte, 0.028, 'acero_oscuro', 0.20, 0, 0.11, 5))
    if parte == 'izq':
        plato = unir(torno([(0, 0), (0.10, 0), (0.15, 0.03), (0.13, 0.03), (0, 0.015)], 'blanco', 12),
                     elipsoide(0.075, 0.05, 0.075, 'blanco', 8, (-0.04, 0.02, -0.02), 0.5),
                     elipsoide(0.06, 0.04, 0.07, 'rojo_oscuro', 8, (0.055, 0.02, -0.02), 0.5),
                     elipsoide(0.07, 0.02, 0.05, 'amarillo', 6, (0.01, 0.025, 0.065), 0.5))
        piezas += [unir(_bandeja('naranja'), plato.mover(-0.05, 0.035, 0),
                        cilindro(0.04, 0.09, 'rosado', 8, 0.01, 0.048,
                                 en=(0.14, 0.035, -0.06))).girar('y', 8).mover(0.02, 0.55, 0.20)]
    elif parte == 'centro':
        piezas += [unir(cilindro(0.062, 0.13, aclarar('rojo', 0.12), 9, 0.012),
                        cilindro(0.055, 0.09, aclarar('verde', 0.2), 9, 0, 0.018,
                                 en=(0, 0.13, 0))).mover(-0.15, 0.55, 0.0),
                   unir(cilindro(0.058, 0.10, 'blanco', 9, 0.012),
                        cilindro(0.062, 0.045, 'acero', 9, 0.015, en=(0, 0.10, 0)).metal(0.6)).mover(0.05, 0.55, 0.12),
                   unir(caja(0.24, 0.12, 0.13, 'acero_claro', 0.025).metal(0.6),
                        caja(0.17, 0.09, 0.035, 'blanco', 0.01, (0, 0.10, 0))).girar('y', 15).mover(0.05, 0.55, -0.17)]
    else:
        vaso = cilindro(0.045, 0.12, 'mostaza', 8, 0.01, 0.055).girar('z', 90).girar('y', 25).mover(0.10, 0.60, -0.16)
        piezas += [vaso, mancha(0.13, 'mostaza', 8, 0.3, 3, (-0.08, 0.556, -0.11)).metal(0.4),
                   unir(_bandeja('naranja'), elipsoide(0.09, 0.05, 0.06, 'madera_clara', 8, (0.02, 0.035, 0), 0.5),
                        cilindro(0.06, 0.02, 'crema', 8, 0,
                                 en=(-0.11, 0.036, 0.04))).girar('y', -12).mover(0.05, 0.55, 0.20)]
    return unir(piezas)


def banca(parte):
    piezas = [_corrida(parte, 0.06, 0.20, c, 0.02, 0.26, z) for c, z in (('madera_clara', -0.105), ('madera', 0.105))]
    pata = unir(tubo([(0, 0.006, -0.17), (0, 0.24, -0.13), (0, 0.24, 0.13), (0, 0.006, 0.17)], 0.032, 'acero_oscuro',
                     6)).metal(0.4)
    piezas.append(pata.mover({'izq': -0.34, 'centro': 0, 'der': 0.34}[parte]))
    piezas.append(_riel(parte, 0.024, 'acero_oscuro', 0.13, 0, 0.12, 5))
    if parte == 'izq':
        piezas.append(_acostar(_estrella(0.07, 'madera_oscura', 0.01)).mover(0.10, 0.32, 0.10))
    elif parte == 'der':        # chicle
        piezas.append(elipsoide(0.045, 0.03, 0.04, 'rosado', 6, (0.12, 0.315, 0.12), 0.5))
    return unir(piezas)


def _cubeta(color, alto=0.05) -> Malla:
    """Bandeja de acero llena de comida para la barra."""
    return unir(caja(0.40, 0.035, 0.50, 'acero_oscuro', 0.012).metal(0.6),
                bloque(0.34, 0.06 + alto, 0.44, color, 0.08, 1, (0, -0.02, 0)))


def _cucharon(largo=0.30) -> Malla:
    return tubo([(0, 0, 0), (0.03, largo * 0.7, 0.05), (0.05, largo, 0.10), (0.05, largo - 0.03, 0.15)], 0.02,
                'acero_claro', 5).metal(0.7)


def barra(parte):
    y = 0.60
    piezas = [
        _corrida(parte, 0.52, 0.70, 'crema', 0.02, 0.06, -0.08, 0.02).degradado('hueso', 'crema'),
        _corrida(parte, 0.08, 0.64, 'carbon', 0.01, 0, -0.10, 0.04),
        _corrida(parte, 0.10, 0.012, 'rojo', 0.004, 0.30, 0.275, 0.05),
        _corrida(parte, 0.05, 0.80, 'acero_claro', 0.02, y - 0.05, -0.07).metal(0.7),
    ]
    piezas += [_riel(parte, 0.022, 'acero_claro', 0.46, z).metal(0.8) for z in (0.38, 0.45)]
    piezas += [tubo([(x, 0.30, 0.27), (x, 0.44, 0.45)], 0.02, 'acero_oscuro', 5)
               for x in ((-0.25, 0.25) if parte == 'centro' else (0,))]
    a, b = {'izq': ('blanco', 'rojo_oscuro'), 'centro': ('verde', 'mostaza'), 'der': ('naranja', 'amarillo')}[parte]
    piezas += [_cubeta(a).mover(-0.23, y, -0.10), _cubeta(b).mover(0.23, y, -0.10)]
    if parte == 'izq':
        piezas += [_cucharon().mover(0.20, y + 0.04, -0.10),
                   elipsoide(0.12, 0.05, 0.14, 'blanco', 8, (-0.24, y + 0.07, -0.12), 0.5)]
    elif parte == 'centro':     # la sopa del día trae una bota
        perfil = [(-0.06, 0), (0.06, 0), (0.07, 0.10), (0.20, 0.13), (0.235, 0.18), (0.22, 0.24), (-0.07, 0.24)]
        bota = unir(extruir(perfil, 0.13, 'madera_oscura', bisel=0.03),
                    caja(0.33, 0.04, 0.15, 'hueso', 0.015, (0.08, 0.235, 0)),
                    caja(0.09, 0.06, 0.15, 'hueso', 0.015, (-0.03, 0.255, 0)))
        piezas += [bota.girar('z', 12).girar('y', 38).mover(-0.27, y + 0.03, -0.08)]
        piezas += [elipsoide(0.06, 0.045, 0.05, 'madera_clara', 6, (0.23 + dx, y + 0.06, -0.10 + dz))
                   for dx, dz in ((-0.07, 0.08), (0.06, 0.02), (-0.04, -0.12))]
    else:
        piezas += [caja(0.09, 0.03, 0.16, 'mostaza', 0.012).girar('y', g).mover(0.23 + dx, y + 0.08, -0.10 + dz)
                   for g, dx, dz in ((30, -0.06, 0.08), (-40, 0.07, 0.03), (75, -0.02, -0.12))]
        piezas += [_disco(0.055, 0.17, 'rojo_oscuro', (-0.30, y + 0.10, -0.28 + 0.13 * i), 6, 0.02, 'x') for i in range(3)]
    return unir(piezas)


def bandejas():
    carro = [tubo([(x, 0.05, z), (x, 0.62, z)], 0.028, 'acero', 6) for x in (-0.36, 0.36) for z in (-0.30, 0.30)]
    carro += [caja(0.78, 0.045, 0.66, 'acero_claro', 0.015, (0, h, 0)) for h in (0.14, 0.40)]
    carro += [_cubierta(0.70, 0.58, aclarar('acero_claro', 0.6), (0, h + 0.049, 0), 0.35) for h in (0.14, 0.40)]
    carro.append(tubo([(0.36, 0.60, -0.30), (0.45, 0.66, -0.28), (0.45, 0.66, 0.28), (0.36, 0.60, 0.30)], 0.028,
                      'acero_oscuro', 6))
    ruedas = [_disco(0.06, 0.05, 'tinta', (x - 0.025, 0.06, z), 8, 0, 'x') for x in (-0.36, 0.36) for z in (-0.30, 0.30)]
    colores = ('naranja', 'agua', 'naranja', 'mostaza', 'naranja', 'agua', 'naranja')
    giros = (0, 5, -4, 7, -8, 3, 13)
    pila = [caja(0.52, 0.05, 0.40, c, 0.02,
                 (0, 0.445 + i * 0.055, 0)).girar('y', g).mover(-0.08 + 0.012 * (i % 3), 0, 0.02)
            for i, (c, g) in enumerate(zip(colores, giros))]
    y = 0.445 + 7 * 0.055
    # la de encima quedó sin lavar: compartimientos y media empanada
    sucia = unir([_relleno(a, 0.008, b, oscurecer('naranja', 0.22), en)
                  for a, b, en in ((0.20, 0.30, (-0.12, 0, 0)), (0.18, 0.13, (0.10, 0, -0.085)),
                                   (0.18, 0.13, (0.10, 0, 0.085)))],
                 extruir([(0.10 * math.cos(a), 0.10 * math.sin(a)) for a in np.linspace(0, math.pi, 8)], 0.06,
                         'mostaza', bisel=0.02).girar('x', -65).girar('y', 25).mover(-0.12, 0.035, 0.05),
                 mancha(0.05, 'rojo', 7, 0.3, 2, (0.10, 0.012, 0.09))).girar('y', 13).mover(-0.08, y - 0.004, 0.02)
    cubiertos = unir(cilindro(0.075, 0.16, 'rojo', 10, 0.012),
                     [tubo([(0.02 * i, 0.08, 0), (0.05 * i, 0.27, 0.03 * i * i - 0.03)], 0.018, 'acero_claro', 5)
                      for i in (-1, 0, 1)],
                     [elipsoide(0.035, 0.05, 0.02, 'acero_claro', 6, (0.05 * i, 0.29, 0.03 * i * i - 0.03))
                      for i in (-1, 1)]).mover(0.27, 0.445, 0.12)
    return unir(unir(carro).metal(0.6), ruedas, pila, sucia, cubiertos)


def estufa():
    y = 0.58
    cuerpo = unir(caja(0.92, 0.50, 0.78, 'crema', 0.03, (0, 0.07, -0.06)).degradado('hueso', 'blanco'),
                  _relleno(0.84, 0.08, 0.68, 'carbon', (0, 0, -0.06)),
                  caja(0.94, 0.05, 0.84, 'carbon', 0.02, (0, y - 0.04, -0.05)),
                  caja(0.94, 0.24, 0.07, 'crema', 0.025, (0, y - 0.02, -0.43)))
    horno = unir(caja(0.66, 0.24, 0.04, 'carbon', 0.015, (0, 0.13, 0.33)),
                 _relleno(0.46, 0.12, 0.012, mezclar('carbon', 'naranja', 0.35), (0, 0.17, 0.351)),
                 tubo([(-0.28, 0.35, 0.35), (-0.26, 0.355, 0.40), (0.26, 0.355, 0.40), (0.28, 0.35, 0.35)], 0.024,
                      'acero_claro', 6).metal(0.7))
    perillas = [_disco(0.062, 0.06, 'rojo', (x, 0.475, 0.325), 10) for x in (-0.34, -0.12, 0.10)]
    perillas.append(_disco(0.04, 0.03, 'luz_verde', (0.33, 0.475, 0.325), 8, 0).brillar())
    puestos = ((-0.22, -0.20), (0.24, -0.20), (-0.22, 0.17), (0.22, 0.17))
    quemadores = [cilindro(0.165, 0.03, 'tinta', 12, 0, en=(x, y + 0.005, z)).metal(0.3) for x, z in puestos[1:3]]
    fuego = [torno([(0.15, 0), (0.17, 0.035), (0.10, 0.035)], 'naranja', 10, (-0.22, y + 0.008, -0.20)).brillar(0.8),
             aro(0.09, 0.02, 'naranja', 10, 4, (0.24, y + 0.04, -0.20)).brillar(0.8)]
    olla = unir(torno([(0, 0), (0.17, 0), (0.185, 0.03), (0.185, 0.27), (0.20, 0.29), (0.17, 0.29), (0.165, 0.24),
                       (0, 0.235)],
                      'acero_claro', 14),
                [tubo([(s * 0.18, 0.20, -0.05), (s * 0.24, 0.20, -0.04), (s * 0.24, 0.20, 0.04),
                       (s * 0.18, 0.20, 0.05)],
                      0.018, 'acero_oscuro', 4)
                 for s in (-1, 1)]).metal(0.7)
    olla = unir(olla, cilindro(0.165, 0.01, 'naranja', 10, 0, en=(0, 0.235, 0)), _cucharon(0.22).mover(0.05, 0.20, 0.0),
                [esfera(0.045, 'amarillo', 5, en)
                 for en in ((-0.07, 0.245, 0.05), (0.05, 0.245, 0.09),
                            (-0.05, 0.245, -0.07))]).mover(-0.22, y + 0.035, -0.20)
    sarten = unir(torno([(0, 0), (0.14, 0), (0.185, 0.06), (0.165, 0.06), (0.13, 0.02), (0, 0.02)], 'carbon', 12),
                  caja(0.05, 0.035, 0.18, 'madera_oscura', 0.012, (0, 0.03, 0.24)))
    huevo = unir(mancha(0.135, 'blanco', 9, 0.18, 4, (0, 0.035, 0)),
                 elipsoide(0.055, 0.05, 0.055, 'mostaza', 8, (0.01, 0.03, -0.01), 0.5))
    return unir(cuerpo, horno, perillas, quemadores, fuego, olla,
                unir(sarten, huevo).girar('y', -20).mover(0.22, y + 0.035, 0.15))


def _tarro(color, tapa, alto=0.16, radio=0.055) -> Malla:
    return unir(_pote(radio, alto, color, 9), _pote(radio * 1.1, 0.035, tapa, 9, en=(0, alto - 0.01, 0)))


def alacena():
    madera, alto = 'mostaza', 0.87
    oscura = oscurecer(madera, 0.22)
    piezas = [
        caja(0.92, alto, 0.05, madera, 0.015, (0, 0, -0.42)),
        caja(0.96, 0.06, 0.62, madera, 0.022, (0, alto, -0.15)),
        caja(0.88, 0.42, 0.50, oscura, 0.02, (0, 0.05, -0.17)),
        _relleno(0.80, 0.06, 0.46, 'madera_oscura', (0, 0, -0.17)),
        _relleno(0.84, 0.035, 0.44, oscura, (0, 0.67, -0.18)),
        _relleno(0.80, alto - 0.5, 0.01, oscurecer(madera, 0.5), (0, 0.48, -0.39)),
    ]
    piezas += [caja(0.06, alto, 0.54, madera, 0.02, (x, 0, -0.17)) for x in (-0.43, 0.43)]
    # dos puertas abajo, con sus perillas
    piezas += [caja(0.41, 0.38, 0.04, madera, 0.018, (x, 0.07, 0.095)) for x in (-0.205, 0.205)]
    piezas += [_disco(0.035, 0.04, 'tinta', (x, 0.29, 0.11), 7, 0.01) for x in (-0.05, 0.05)]
    # por detrás, tres tablas
    piezas += [_etiqueta(0.022, alto - 0.04, oscura, (x, 0.02, 0.449)).girar('y', 180) for x in (-0.16, 0.16)]
    # entrepaños con mercado y un ratón cobrando su parte
    piezas += [_tarro('rojo', 'crema').mover(-0.32, 0.47, -0.02), _tarro('verde', 'crema').mover(-0.19, 0.47, -0.05),
               _tarro('rojo', 'crema').mover(-0.25, 0.705, -0.05),
               _tarro('celeste', 'acero_oscuro', 0.13, 0.07).mover(0.26, 0.705, -0.05),
               _tarro('naranja', 'acero_oscuro', 0.13, 0.06).mover(0.10, 0.705, -0.05)]
    raton = unir(elipsoide(0.06, 0.055, 0.085, 'gris', 8, (0, 0.05, 0)),
                 [_disco(0.035, 0.02, 'rosado', (s * 0.045, 0.10, -0.01), 7, 0) for s in (-1, 1)],
                 elipsoide(0.018, 0.018, 0.018, 'tinta', 5, (0, 0.05, 0.085)),
                 tubo([(0, 0.03, -0.07), (0.06, 0.02, -0.12), (0.14, 0.03, -0.10)], 0.015, 'rosado', 4))
    queso = extruir([(0, 0), (0.16, 0), (0, 0.10)], 0.10, 'amarillo', bisel=0.012)
    piezas += [raton.girar('y', 35).mover(0.10, 0.47, 0.0), queso.mover(0.18, 0.47, 0.02)]
    # arriba: costal de papa y racimo de plátanos
    costal = unir(torno([(0.15, 0), (0.185, 0.07), (0.175, 0.15), (0.145, 0.21), (0.18, 0.25), (0.17, 0.285),
                         (0.11, 0.24)],
                        'arena', 10),
                  torno([(0.188, 0.07), (0.186, 0.13)], 'rojo', 10),
                  [elipsoide(0.07, 0.055, 0.06, 'madera', 6, en)
                   for en in ((-0.06, 0.265, 0.03), (0.05, 0.265, -0.05),
                              (0.04, 0.27, 0.06))]).escalar(1.05, 1, 0.95).mover(-0.24, alto + 0.055, -0.15)
    platanos = [_rayado([(0.02, 0.10, -0.15), (0, 0.07, -0.08), (0, 0.045, 0.02), (0, 0.05, 0.12), (0, 0.10, 0.19)],
                        0.048, (c, c, c, 'madera_oscura'), 5).girar('y', g).mover(0.05 * i, 0.012 * (i % 2), 0)
                for i, (g, c) in enumerate(((-34, 'amarillo'), (-12, 'verde'), (10, 'amarillo'), (30, 'amarillo')))]
    platanos.append(caja(0.16, 0.08, 0.09, 'verde_oscuro', 0.03, (0.07, 0.07, -0.16)))
    return unir(piezas, costal, unir(platanos).mover(0.15, alto + 0.062, -0.16))


# ---------------------------------------------------------------- taller

def banco_trabajo(parte):
    lado = 1 if parte == 'der' else -1
    y = 0.58
    piezas = [_corrida(parte, 0.09, 0.27, c, 0.022, y - 0.09, z)
              for c, z in (('madera_clara', -0.28), (aclarar('madera_clara', 0.12), 0.0), ('madera_clara', 0.28))]
    piezas += [caja(0.12, 0.50, 0.12, 'madera', 0.025, (lado * 0.36, 0, z)) for z in (-0.32, 0.32)]
    piezas += [_corrida(parte, 0.09, 0.05, 'madera', 0.015, 0.39, z, 0.08) for z in (-0.32, 0.32)]
    piezas.append(_corrida(parte, 0.04, 0.66, 'madera', 0.012, 0.12, 0, 0.06))
    if parte == 'izq':
        prensa = unir(caja(0.20, 0.06, 0.18, 'azul', 0.02, (0, 0, -0.02)),
                      caja(0.12, 0.10, 0.10, 'azul', 0.02, (0, 0.05, -0.03)),
                      caja(0.24, 0.12, 0.08, 'azul', 0.02, (0, 0.10, -0.04)),
                      caja(0.24, 0.12, 0.07, 'azul', 0.02, (0, 0.10, 0.10)),
                      _disco(0.035, 0.15, 'acero_claro', (0, 0.12, 0.12), 7, 0.01).metal(0.7),
                      tubo([(-0.10, 0.12, 0.25), (0.10, 0.12, 0.25)], 0.02, 'acero_claro', 5).metal(0.7))
        martillo = unir(tubo([(0, 0.03, -0.17), (0, 0.035, 0.13)], 0.026, 'mostaza', 6),
                        caja(0.20, 0.07, 0.08, 'acero_oscuro', 0.02, (0, 0, -0.17)).metal(0.6))
        dientes = [(-0.24 + 0.04 * i, -0.055 - 0.03 * (i % 2)) for i in range(13)]
        sierra = unir(_acostar(extruir([*dientes, (0.24, 0.07), (-0.24, 0.02)], 0.022, 'acero_claro')).metal(0.7),
                      caja(0.13, 0.05, 0.17, 'rojo', 0.022, (0.29, -0.015, 0.0)))
        piezas += [prensa.mover(-0.28, y, 0.20), martillo.girar('y', -35).mover(0.12, y, 0.19),
                   sierra.girar('y', 12).mover(-0.02, y + 0.02, -0.24)]
    else:                       # casita para los copetones, a medio pintar
        casa = unir(extruir([(-0.15, 0), (0.15, 0), (0.15, 0.20), (0, 0.32), (-0.15, 0.20)], 0.24, 'celeste',
                            bisel=0.015),
                    _disco(0.055, 0.02, 'tinta', (0, 0.17, 0.115), 9, 0),
                    tubo([(0, 0.07, 0.10), (0, 0.07, 0.19)], 0.02, 'madera_oscura', 5))
        techo = caja(0.25, 0.04, 0.32, 'rojo', 0.014, (0.10, 0, 0)).girar('z', -38.7).mover(0, 0.335, 0)
        casa = unir(casa, techo, techo.espejo('x'))
        tarro = unir(cilindro(0.085, 0.13, 'acero_claro', 10, 0.01).metal(0.6),
                     cilindro(0.075, 0.012, 'rojo', 10, 0, en=(0, 0.127, 0)),
                     tubo([(0.0, 0.14, 0.0), (0.10, 0.16, 0.03), (0.20, 0.16, 0.05)], 0.022, 'madera_oscura', 5))
        piezas += [casa.girar('y', 24).mover(-0.08, y, -0.10), tarro.mover(0.27, y, 0.22),
                   caja(0.40, 0.035, 0.12, 'crema', 0.01).girar('y', 10).mover(-0.18, y, 0.29),
                   mancha(0.12, 'crema', 8, 0.3, 2, (0.10, y + 0.004, 0.30))]
    return unir(piezas)


def caja_herramientas():
    guacal = [caja(0.86, 0.10, 0.045, 'madera', 0.012, (0, h, z)) for z in (-0.29, 0.29) for h in (0.03, 0.16)]
    guacal += [caja(0.045, 0.10, 0.54, 'madera', 0.012, (x, h, 0)) for x in (-0.40, 0.40) for h in (0.03, 0.16)]
    guacal += [_relleno(0.76, 0.24, 0.52, 'madera_oscura'), caja(0.88, 0.04, 0.62, 'madera_clara', 0.015, (0, 0.27, 0))]
    y = 0.31
    cuerpo = unir(caja(0.76, 0.22, 0.38, 'rojo', 0.03, (0, y, 0)).degradado('rojo_oscuro', 'rojo'),
                  _relleno(0.68, 0.012, 0.30, 'tinta', (0, y + 0.214, 0)),
                  [caja(0.10, 0.09, 0.03, 'acero_claro', 0.012, (x, y + 0.11, 0.19)).metal(0.7) for x in (-0.22, 0.22)])
    # la tapa, abierta hacia atrás
    tapa = caja(0.76, 0.05, 0.30, 'rojo', 0.022, (0, 0, 0.15)).girar('x', -112).mover(0, y + 0.21, -0.18)
    manija = tubo([(-0.16, 0, 0), (-0.14, 0.07, 0), (0.14, 0.07, 0), (0.16, 0, 0)], 0.024, 'tinta',
                  6).girar('x', -112).mover(0, y + 0.30, -0.26)
    martillo = unir(tubo([(0, 0, 0), (0, 0.30, 0)], 0.03, 'mostaza', 6),
                    caja(0.22, 0.09, 0.09, 'acero_claro', 0.025,
                         (0.01, 0.28, 0)).metal(0.7)).girar('z', 16).mover(-0.14, y + 0.14, 0.02)
    boca = [(-0.035, 0), (0.035, 0), (0.035, 0.20), (0.085, 0.25), (0.085, 0.34), (0.035, 0.36), (0.035, 0.29),
            (-0.035, 0.29), (-0.035, 0.36), (-0.085, 0.34), (-0.085, 0.25), (-0.035, 0.20)]
    llave = extruir(boca, 0.045, 'acero_claro', bisel=0.008).metal(0.8).girar('z', -18).mover(0.10, y + 0.10, 0.04)
    destornillador = unir(cilindro(0.04, 0.15, 'azul', 7, 0.015),
                          cilindro(0.045, 0.04, 'amarillo', 7, 0.01,
                                   en=(0, 0.10, 0))).girar('z', -30).mover(0.26, y + 0.18, 0.0)
    curita = caja(0.20, 0.075, 0.02, 'hueso', 0.008, (0, 0, 0)).girar('z', 22).mover(0.02, y + 0.07, 0.19)
    return unir(guacal, cuerpo, tapa, manija, martillo, llave, destornillador, curita)


# ---------------------------------------------------------------- lavandería

def lavadora():
    alto = 0.92
    cuerpo = unir(caja(0.92, alto - 0.05, 0.80, 'blanco', 0.05, (0, 0.05, -0.07)).degradado('hueso', 'blanco'),
                  _relleno(0.82, 0.07, 0.70, 'carbon', (0, 0, -0.07)),
                  caja(0.90, 0.16, 0.05, 'agua', 0.02, (0, alto - 0.20, 0.33)))
    y = 0.41
    lente = unir(_disco(0.31, 0.06, 'acero_claro', (0, y, 0.33), 18, 0.02).metal(0.7),
                 _disco(0.245, 0.055, 'azul_oscuro', (0, y, 0.35), 16, 0.02).metal(0.5))
    # ropa que da vueltas detrás del vidrio
    ropa = [_disco(r, 0.02, c, (x, y + dy, 0.398), 8, 0.008)
            for r, c, x, dy in ((0.11, 'naranja', -0.08, -0.08), (0.09, 'crema', 0.09, -0.12),
                                (0.045, 'celeste', 0.05, 0.10), (0.03, 'celeste', 0.13, 0.05),
                                (0.03, 'celeste', -0.06, 0.15))]
    manija = caja(0.07, 0.16, 0.06, 'acero_oscuro', 0.02, (0.285, y - 0.08, 0.37)).metal(0.5)
    mandos = unir(_disco(0.06, 0.05, 'blanco', (0.27, alto - 0.12, 0.35), 10, 0.015),
                  _disco(0.03, 0.03, 'luz_verde', (0.10, alto - 0.12, 0.345), 7, 0).brillar(),
                  _relleno(0.22, 0.06, 0.02, 'tinta', (-0.25, alto - 0.15, 0.35)))
    # caja de jabón, media olvidada y espuma que se sale
    jabon = unir(caja(0.24, 0.26, 0.14, 'mostaza', 0.015), _relleno(0.245, 0.10, 0.145, 'rojo', (0, 0.08, 0)),
                 _calcado(_estrella(0.055, 'blanco')).mover(0, 0.13, 0.066)).girar('y', 14).mover(-0.24, alto, -0.24)
    media = _rayado([(0.16, alto + 0.03, -0.20), (0.25, alto + 0.035, -0.06), (0.24, alto + 0.03, 0.08),
                     (0.14, alto + 0.03, 0.14)],
                    0.05, ('rojo', 'blanco', 'rojo'), 6).escalar(1, 0.8, 1, (0, alto, 0))
    espuma = [elipsoide(r, r * 0.7, r, 'blanco', 8, (x, 0, z), 0.5)
              for r, x, z in ((0.11, -0.28, 0.36), (0.08, -0.16, 0.40), (0.07, -0.38, 0.39))]
    return unir(cuerpo, lente, ropa, manija, mandos, jabon, media, espuma)


def estante():
    niveles = (0.08, 0.44, 0.80)
    piezas = [tubo([(x, 0, z), (x, 1.14, z)], 0.03, 'acero_oscuro', 6).metal(0.5) for x in (-0.42, 0.42)
              for z in (-0.40, 0.26)]
    piezas += [caja(0.90, 0.045, 0.74, 'madera_clara', 0.015, (0, y, -0.07)) for y in niveles]
    piezas += [_cubierta(0.78, 0.68, aclarar('madera_clara', 0.2), (0, y + 0.049, -0.07), 0.4) for y in niveles]
    piezas += [tubo([(-0.42, y, -0.41), (0.42, y2, -0.41)], 0.02, 'acero_oscuro', 5).metal(0.5)
               for y, y2 in ((0.10, 1.10), (1.10, 0.10))]
    pilas = ((0, -0.21, ('naranja', 'naranja', 'naranja')), (1, 0.21, ('agua', 'blanco', 'agua')),
             (2, -0.21, ('blanco', 'celeste', 'blanco')), (2, 0.21, ('naranja', 'naranja')))
    for nivel, x, colores in pilas:
        for i, c in enumerate(colores):
            prenda = caja(0.34, 0.075, 0.42, c, 0.032).girar('y', (-3, 4, -2)[i])
            piezas.append(prenda.mover(x, niveles[nivel] + 0.045 + 0.072 * i, -0.06))
    # la plancha dejó su huella en la sábana de encima
    punta = [(-0.095, -0.15), (0.095, -0.15), (0.095, -0.02), (0.06, 0.09), (0, 0.17), (-0.06, 0.09), (-0.095, -0.02)]
    huella = unir(extruir(punta, 0.012, mezclar('madera', 'crema', 0.15)),
                  [_disco(0.016, 0.008, 'blanco', (x, y, 0.004), 5, 0)
                   for x, y in ((0, 0.10), (-0.04, 0.0), (0.04, 0.0), (0, -0.09))])
    piezas.append(_acostar(huella).girar('y', 20).mover(-0.21, niveles[2] + 0.045 + 0.219, -0.06))
    canasto = unir(torno([(0, 0), (0.15, 0), (0.18, 0.20), (0.19, 0.22), (0.16, 0.22), (0.15, 0.15), (0, 0.13)],
                         'madera_clara', 10),
                   elipsoide(0.13, 0.08, 0.13, 'rosado', 8, (0, 0.17, 0), 0.5))
    botella = unir(cilindro(0.07, 0.17, 'morado', 8, 0.02), cilindro(0.035, 0.07, 'blanco', 7, 0.01, en=(0, 0.165, 0)))
    piezas += [canasto.mover(0.20, niveles[0] + 0.045, 0.0), botella.mover(-0.28, niveles[1] + 0.045, 0.02),
               botella.pintar('celeste').mover(-0.10, niveles[1] + 0.045, -0.04)]
    return unir(piezas)


def ducha():
    piezas = [caja(0.96, 0.05, 0.96, 'celeste', 0.02), _relleno(0.84, 0.006, 0.84, 'blanco', (0, 0.05, 0))]
    piezas += [_relleno(0.02, 0.003, 0.84, 'celeste', (x, 0.0555, 0)) for x in (-0.21, 0.0, 0.21)]
    piezas += [_relleno(0.84, 0.003, 0.02, 'celeste', (0, 0.0555, z)) for z in (-0.21, 0.0, 0.21)]
    piezas.append(mancha(0.32, mezclar('azul', 'celeste', 0.55), 14, 0.13, 5, (0.04, 0.062, 0.12)).metal(0.8))
    piezas.append(cilindro(0.075, 0.02, 'acero_oscuro', 10, 0.005, en=(0.04, 0.055, 0.12)).metal(0.6))
    tubo_agua = tubo([(0, 0.04, -0.40), (0, 1.02, -0.40), (0, 1.14, -0.34), (0, 1.16, -0.20), (0, 1.10, -0.10)], 0.045,
                     'acero_claro', 8)
    regadera = cilindro(0.21, 0.08, 'acero_claro', 14, 0.018, 0.07).girar('x', -18).mover(0, 1.03, -0.05)
    piezas.append(unir(tubo_agua, regadera).metal(0.8))
    piezas.append(_disco(0.18, 0.015, 'agua_oscuro', (0, 0, 0), 12, 0).girar('x', 72).mover(0, 1.03, -0.05))
    llave = unir(_disco(0.045, 0.09, 'acero_oscuro', (0, 0.55, -0.40), 8, 0.01).metal(0.6),
                 aro(0.10, 0.028, 'rojo', 10, 5).girar('x', 90).mover(0, 0.55, -0.30),
                 [tubo([(-0.08 * c, 0.55 - 0.08 * s, -0.30), (0.08 * c, 0.55 + 0.08 * s, -0.30)], 0.018, 'rojo', 4)
                  for c, s in ((1, 0), (0, 1))])
    gotas = [elipsoide(0.026, 0.055, 0.026, mezclar('azul', 'celeste', 0.7), 6, en).metal(0.5)
             for en in ((-0.08, 0.86, 0.0), (0.07, 0.74, 0.04), (0.0, 0.58, 0.05), (-0.05, 0.36, 0.09),
                        (0.09, 0.30, 0.07))]
    pato = unir(elipsoide(0.10, 0.07, 0.12, 'amarillo', 10, (0, 0.06, 0)),
                esfera(0.068, 'amarillo', 8, (0, 0.17, 0.06)),
                caja(0.06, 0.025, 0.06, 'naranja', 0.01, (0, 0.15, 0.13)),
                [esfera(0.015, 'tinta', 5, (s * 0.045, 0.19, 0.105)) for s in (-1, 1)],
                cilindro(0.04, 0.08, 'amarillo', 6, 0, 0.0).girar('x', -60).mover(0, 0.08, -0.09))
    return unir(piezas, llave, gotas, pato.girar('y', 50).mover(-0.24, 0.05, 0.24))


# ---------------------------------------------------------------- guardias

def archivador():
    color, alto = mezclar('acero', 'agua_oscuro', 0.5), 1.00

    def y(i):               # base de cada gaveta
        return 0.07 + 0.31 * i
    frente = aclarar(color, 0.15)
    piezas = [caja(0.80, alto - 0.03, 0.64, color, 0.03, (0, 0.03, -0.14)).degradado(oscurecer(color, 0.2), color),
              _relleno(0.72, 0.04, 0.56, 'tinta', (0, 0, -0.14))]
    piezas += [caja(0.72, 0.28, 0.05, frente, 0.018, (0, y(i), 0.185)).metal(0.4) for i in (0, 1)]
    # la gaveta de arriba no cierra: demasiados expedientes
    sale = 0.21
    piezas += [caja(0.72, 0.28, 0.05, frente, 0.018, (0, y(2), 0.185 + sale)).metal(0.4),
               _relleno(0.64, 0.03, sale, color, (0, y(2), 0.19 + sale / 2))]
    piezas += [_relleno(0.03, 0.20, sale, color, (x, y(2), 0.19 + sale / 2)) for x in (-0.31, 0.31)]
    piezas += [_relleno(0.56, 0.24 + 0.03 * (i % 2), 0.022, c,
                        (0.0, y(2) + 0.02, 0.215 + 0.045 * i)).girar('x', -6 + 5 * i, (0, y(2), 0.3))
               for i, c in enumerate(('amarillo', 'crema', 'rosado', 'amarillo'))]
    for i in range(3):
        z = 0.21 + (sale if i == 2 else 0)
        piezas += [tubo([(-0.10, y(i) + 0.10, z), (-0.09, y(i) + 0.10, z + 0.035), (0.09, y(i) + 0.10, z + 0.035),
                         (0.10, y(i) + 0.10, z)],
                        0.02, 'acero_claro', 5).metal(0.8),
                   _relleno(0.20, 0.07, 0.012, 'crema', (0, y(i) + 0.165, z + 0.001))]
    piezas += [_etiqueta(0.30, 0.20, 'mostaza', (0.10, 0.62, 0.464)).girar('z', 5, (0.1, 0.7, 0)).girar('y', 180),
               _etiqueta(0.22, 0.035, 'tinta', (0.10, 0.70, 0.467)).girar('z', 5, (0.1, 0.7, 0)).girar('y', 180)]
    # cactus con flor y arrume de papeles
    cactus = unir(cilindro(0.065, 0.09, 'ladrillo', 8, 0.01, 0.08), capsula(0.06, 0.15, 'verde', 8, (0, 0.06, 0)),
                  capsula(0.032, 0.09, 'verde', 6, (0.08, 0.09, 0)), esfera(0.034, 'rosado', 6, (0, 0.21, 0)))
    papeles = [caja(0.26, 0.05, 0.32, c, 0.01, (0, 0.05 * i, 0)).girar('y', g)
               for i, (c, g) in enumerate((('crema', 5), ('amarillo', -8), ('blanco', 12)))]
    return unir(piezas, cactus.mover(-0.22, alto, -0.18), unir(papeles).mover(0.17, alto, -0.18))


def escritorio(parte):
    y, madera = 0.55, 'madera'
    piezas = [_corrida(parte, 0.06, 0.84, 'madera_oscura', 0.022, y - 0.06, -0.03),
              _corrida(parte, 0.30, 0.04, madera, 0.012, 0.19, -0.38, 0.03),
              _corrida(parte, 0.012, 0.46, 'verde_oscuro', 0.004, y - 0.004, 0.10, 0.06)]
    if parte == 'izq':
        piezas += [caja(0.44, 0.49, 0.72, madera, 0.022, (-0.22, 0, -0.03))]
        piezas += [caja(0.37, 0.135, 0.03, aclarar(madera, 0.14), 0.012, (-0.22, 0.045 + 0.148 * i, 0.335))
                   for i in range(3)]
        piezas += [_disco(0.032, 0.035, 'mostaza', (-0.22, 0.113 + 0.148 * i, 0.345), 7, 0.01).metal(0.6) for i in range(3)]
        # monitor de vigilancia: la cámara mira… un gato
        tele = unir(caja(0.46, 0.38, 0.30, 'hueso', 0.035, (0, 0.04, 0)),
                    caja(0.36, 0.28, 0.14, 'gris_claro', 0.03, (0, 0.08, -0.20)), caja(0.26, 0.05, 0.22, 'gris', 0.015),
                    caja(0.38, 0.28, 0.02, 'tinta', 0.008, (0, 0.09, 0.15)),
                    _relleno(0.33, 0.23, 0.012, mezclar('celeste', 'agua', 0.4), (0, 0.115, 0.16)).brillar(0.55))
        gato = extruir([(-0.08, 0), (0.08, 0), (0.07, 0.09), (0.075, 0.16), (0.03, 0.12), (-0.03, 0.12), (-0.075, 0.16),
                        (-0.07, 0.09)],
                       0.012, 'azul_oscuro', en=(0, 0.115, 0.17))
        tele = unir(tele, gato, tubo([(0, 0.40, -0.02), (-0.13, 0.62, -0.04)], 0.017, 'acero_claro', 4).metal(0.7),
                    tubo([(0, 0.40, -0.02), (0.11, 0.60, -0.04)], 0.017, 'acero_claro', 4).metal(0.7))
        piezas += [tele.girar('y', 14).mover(-0.18, y, -0.16),
                   caja(0.12, 0.05, 0.20, 'tinta', 0.015).girar('y', -15).mover(0.22, y, 0.10),
                   tubo([(0.19, y + 0.03, 0.02), (0.16, y + 0.16, -0.04)], 0.018, 'tinta', 5)]
    else:
        piezas += [caja(0.06, 0.49, 0.72, madera, 0.02, (0.42, 0, -0.03))]
        pantalla = unir(cilindro(0.145, 0.14, 'agua_oscuro', 12, 0.012, 0.05),
                        esfera(0.075, 'luz_calida', 8, (0, -0.005, 0)).brillar())
        lampara = unir(cilindro(0.10, 0.035, 'agua_oscuro', 10, 0.012),
                       tubo([(0, 0.02, 0), (0.06, 0.24, -0.06), (-0.03, 0.42, 0.0)], 0.024, 'acero_claro',
                            6).metal(0.7),
                       pantalla.girar('x', -48).girar('y', -20).mover(-0.05, 0.36, 0.09))
        tinto = unir(cilindro(0.10, 0.015, 'blanco', 10, 0, 0.11),
                     torno([(0, 0.01), (0.05, 0.01), (0.07, 0.10), (0.055, 0.10), (0.05, 0.085), (0, 0.085)], 'blanco',
                           10),
                     cilindro(0.053, 0.006, 'pelo_castano', 10, 0, en=(0, 0.082, 0)),
                     tubo([(0.06, 0.08, 0), (0.11, 0.07, 0), (0.10, 0.035, 0), (0.05, 0.035, 0)], 0.015, 'blanco', 4))
        cuadros = ((0, 0), (2, 0), (1, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3), (3, 3))
        crucigrama = unir(_relleno(0.26, 0.014, 0.32, 'blanco'),
                          [_acostar(_etiqueta(0.05, 0.05, 'tinta')).mover(-0.075 + 0.05 * i, 0.018, -0.035 + 0.05 * j)
                           for i, j in cuadros],
                          _acostar(_etiqueta(0.20, 0.035, 'rojo')).mover(0, 0.018, -0.10),
                          tubo([(0.02, 0.03, 0.13), (0.16, 0.03, 0.0)], 0.018, 'mostaza', 5))
        piezas += [lampara.mover(0.28, y, -0.26), tinto.mover(0.27, y + 0.006, 0.18),
                   crucigrama.girar('y', 12).mover(-0.10, y + 0.006, 0.12)]
    return unir(piezas)


# ---------------------------------------------------------------- patio

def pesas():
    # gimnasio de patio: barra con tarros de pintura rellenos de cemento
    banco = unir(bloque(0.30, 0.10, 0.74, 'rojo', 0.045, 1, (0, 0.26, 0.09)),
                 caja(0.31, 0.104, 0.09, 'gris_claro', 0.04, (0, 0.258, 0.22)),
                 [tubo([(-0.16, 0.02, z), (-0.10, 0.28, z), (0.10, 0.28, z), (0.16, 0.02, z)], 0.028, 'acero_oscuro', 6)
                  for z in (-0.12, 0.38)])
    soporte = [tubo([(x, 0.0, -0.32), (x, 0.60, -0.32)], 0.036, 'acero_oscuro', 7).metal(0.5) for x in (-0.22, 0.22)]
    soporte += [caja(0.09, 0.05, 0.28, 'acero_oscuro', 0.02, (x, 0, -0.32)) for x in (-0.22, 0.22)]
    soporte += [tubo([(x, 0.58, -0.32), (x, 0.61, -0.24), (x, 0.68, -0.23)], 0.026, 'acero_oscuro', 5)
                for x in (-0.22, 0.22)]
    y, z = 0.65, -0.28
    barra_ = tubo([(-0.46, y, z), (0.46, y, z)], 0.026, 'acero_claro', 7).metal(0.8)
    discos = [unir(_disco(0.185, 0.13, c, (0, y, z), 14, 0.012, 'x'),
                   _disco(0.165, 0.012, 'concreto_claro', (0.126, y, z), 12, 0, 'x'),
                   _disco(0.165, 0.012, 'concreto_claro', (-0.008, y, z), 12, 0, 'x'),
                   _disco(0.19, 0.03, 'blanco', (0.05, y, z), 14, 0.01, 'x'))
              for c in ('azul', 'mostaza')]
    suelta = unir(_disco(0.12, 0.11, 'verde', (-0.17, 0.12, 0), 10, 0.012, 'x'),
                  _disco(0.105, 0.012, 'concreto_claro', (-0.065, 0.12, 0), 10, 0, 'x'),
                  _disco(0.12, 0.11, 'verde', (0.06, 0.12, 0), 10, 0.012, 'x'),
                  _disco(0.105, 0.012, 'concreto_claro', (0.165, 0.12, 0), 10, 0, 'x'),
                  tubo([(-0.1, 0.12, 0), (0.1, 0.12, 0)], 0.028, 'acero_claro', 6))
    return unir(banco, soporte, barra_, discos[0].mover(-0.435, 0, 0), discos[1].mover(0.305, 0, 0),
                suelta.escalar(0.8).girar('y', 62).mover(0.335, 0, 0.26))


def banca_patio(parte):
    verde = aclarar('verde', 0.06)
    piezas = [_corrida(parte, 0.05, 0.13, verde, 0.018, 0.30, z) for z in (-0.08, 0.07, 0.22)]
    piezas += [_corrida(parte, 0.12, 0.05, verde, 0.018, y).girar('x', -14, (0, 0.30, 0)).mover(0, 0, -0.19)
               for y in (0.42, 0.57)]
    perfil = [(-0.26, 0), (0.24, 0), (0.24, 0.07), (0.15, 0.12), (0.17, 0.22), (0.30, 0.245), (0.30, 0.31),
              (-0.12, 0.31), (-0.235, 0.69), (-0.335, 0.69), (-0.25, 0.25), (-0.16, 0.12), (-0.26, 0.07)]
    piezas.append(extruir(perfil, 0.13, 'concreto_claro',
                          bisel=0.02).girar('y', -90).mover({'izq': -0.30, 'der': 0.30}[parte], 0, 0))
    if parte == 'izq':          # amor de patio
        mitad = [(0, -0.11), (0.06, -0.055), (0.105, 0.0), (0.11, 0.045), (0.08, 0.08), (0.04, 0.078), (0, 0.04)]
        corazon = extruir(mitad + [(-x, y) for x, y in mitad[-2:0:-1]], 0.02, 'rojo')
        piezas.append(_acostar(_calcado(corazon)).mover(0.10, 0.346, 0.075))
    else:                       # paloma instalada, con su firma
        paloma = unir(elipsoide(0.085, 0.085, 0.13, 'acero', 10, (0, 0.10, 0)),
                      esfera(0.058, 'agua_oscuro', 8, (0, 0.215, 0.085)),
                      cilindro(0.055, 0.10, 'acero', 7, 0, 0.045, en=(0, 0.12, 0.075)),
                      cilindro(0.022, 0.05, 'mostaza', 5, 0, 0.0).girar('x', 95).mover(0, 0.21, 0.135),
                      caja(0.09, 0.03, 0.13, 'acero_oscuro', 0.012).girar('x', 12).mover(0, 0.10, -0.15),
                      [elipsoide(0.025, 0.055, 0.095, 'acero_oscuro', 7, (s * 0.078, 0.11, -0.02)) for s in (-1, 1)],
                      [esfera(0.013, 'naranja', 5, (s * 0.05, 0.225, 0.105)) for s in (-1, 1)],
                      [_relleno(0.02, 0.05, 0.03, 'rojo', (s * 0.03, 0, 0.01)) for s in (-1, 1)])
        piezas += [paloma.girar('y', 35).mover(-0.10, 0.35, 0.06),
                   mancha(0.05, 'blanco', 8, 0.4, 3, (0.16, 0.354, 0.20)),
                   mancha(0.03, 'blanco', 7, 0.4, 5, (0.08, 0.354, 0.24))]
    return unir(piezas)


def _tarro_dulces(color, tapa) -> Malla:
    return unir(_pote(0.09, 0.16, color), torno([(0.093, 0.05), (0.093, 0.10)], 'blanco', 8),
                _pote(0.07, 0.045, tapa, 8, en=(0, 0.16, 0)))


def chaza():
    # Mostrador bajo adelante y toldo alto y corto atrás: quien atiende, de pie en x = 0, z = −0.15, queda a la vista
    frente, y = 0.29, 0.52
    piezas = [caja(2.90, 0.45, 0.32, 'agua', 0.025, (0, 0.04, frente)).degradado('agua_oscuro', 'agua'),
              _relleno(2.80, 0.05, 0.26, 'tinta', (0, 0, frente)),
              caja(2.96, 0.06, 0.38, 'madera_clara', 0.022, (0, y - 0.06, frente - 0.01))]
    piezas += [_etiqueta(0.09, 0.40, 'mostaza', (x, 0.055, frente + 0.164)) for x in (-1.36, -0.64, 0.64, 1.36)]
    letrero = unir(caja(1.04, 0.28, 0.03, 'amarillo', 0.012),
                   _calcado(texto('CHUCHO', 0.145, 'rojo', 0.01,
                                  (0, 0.055, 0.014)))).girar('z', -3, (0, 0.14, 0)).mover(0, 0.13, frente + 0.165)
    # toldo de tiras con el borde en ondas
    tiras, ancho = 10, 2.94 / 10
    alto0, alto1, z0, z1 = 2.04, 1.84, -0.47, -0.02
    toldo = []
    for i in range(tiras):
        xa, xb, c = -1.47 + ancho * i, -1.47 + ancho * (i + 1), ('rojo', 'crema')[i % 2]
        v = [(xa, alto0, z0), (xa, alto1, z1), (xb, alto1, z1), (xb, alto0, z0)]
        toldo += [Malla([[v[0], v[1], v[2]], [v[0], v[2], v[3]]], a_rgb(c)),
                  Malla([[v[0], v[2], v[1]], [v[0], v[3], v[2]]], oscurecer(c, 0.2))]
        borde = [((xa + xb) / 2 + ancho / 2 * math.cos(a), alto1 - 0.05 + 0.06 * math.sin(a))
                 for a in np.linspace(math.pi, 2 * math.pi, 4)]
        toldo.append(extruir([(xb, alto1), (xa, alto1), *borde], 0.03, c).mover(0, 0, z1))
    postes = [tubo([(x, 0, z0 + 0.03), (x, alto0 - 0.02, z0 + 0.03)], 0.036, 'madera', 6) for x in (-1.42, 1.42)]
    postes += [tubo([(x, 1.52, z0 + 0.03), (x, alto1 - 0.01, z1 - 0.03)], 0.026, 'madera', 4) for x in (-1.42, 1.42)]
    # alacenas bajas a los lados de quien atiende, con el surtido
    lados = [caja(0.84, 0.66, 0.36, 'madera', 0.02, (x, 0, -0.27)) for x in (-1.0, 1.0)]
    paquetes = [caja(0.15, 0.22, 0.08, c, 0.03).girar('x', -12).girar('y', g).mover(x, 0.66, -0.25)
                for x, g, c in ((-1.30, 10, 'amarillo'), (-1.12, -6, 'rojo'), (-0.94, 8, 'verde'),
                                (-0.76, -10, 'morado'))]
    radio = unir(caja(0.34, 0.20, 0.14, 'celeste', 0.03), _disco(0.065, 0.02, 'tinta', (-0.08, 0.10, 0.065), 8, 0),
                 _etiqueta(0.12, 0.05, 'crema', (0.08, 0.11, 0.075)),
                 tubo([(0.13, 0.18, 0), (0.20, 0.40, -0.02)], 0.015, 'acero_claro',
                      4)).girar('y', 12).mover(0.84, 0.66, -0.26)
    dulces = [_tarro_dulces(c, 'acero_claro').mover(x, y, frente - 0.02)
              for x, c in ((-1.30, 'rojo'), (-1.08, 'naranja'), (-0.86, 'morado'))]
    arepa = torno([(0.09, 0), (0.09, 0.03), (0.06, 0.052), (0, 0.05)], 'amarillo', 7)
    arepas = unir(_pote(0.18, 0.03, 'carbon', 10),
                  [arepa.mover(*en)
                   for en in ((-0.08, 0.03, 0.05), (0.09, 0.03, 0.03), (0.0, 0.03, -0.09),
                              (0.01, 0.075, 0.0))]).mover(0.76, y, frente - 0.01)
    termo = unir(cilindro(0.085, 0.26, 'rojo', 8, 0.02), _pote(0.055, 0.08, 'crema', 7, en=(0, 0.255, 0)),
                 _relleno(0.05, 0.05, 0.07, 'crema', (0, 0.19, 0.09))).mover(1.09, y, frente - 0.05)
    tinto = unir(torno([(0.032, 0), (0.045, 0.085), (0, 0.075)], 'blanco', 7),
                 _pote(0.036, 0.008, 'pelo_castano', 7, en=(0, 0.074, 0)))
    tintos = [tinto.mover(x, y, z) for x, z in ((1.25, frente + 0.06), (1.35, frente - 0.06))]
    return unir(piezas, letrero, toldo, postes, lados, paquetes, radio, dulces, arepas, termo, tintos)


MODELOS = {
    'cama': cama, 'cama_muneco': partial(cama, True), 'litera': litera,
    'litera_muneco_abajo': partial(litera, True, False), 'litera_muneco_arriba': partial(litera, False, True),
    'litera_muneco_ambos': partial(litera, True, True),
    'sanitario': sanitario, 'cajon': cajon, 'cajon_propio': cajon_propio, 'caneca': caneca,
    'bandejas': bandejas, 'estufa': estufa, 'alacena': alacena,
    'caja_herramientas': caja_herramientas, 'lavadora': lavadora, 'estante': estante, 'ducha': ducha,
    'archivador': archivador, 'chaza': chaza, 'pesas': pesas,
}
MODELOS.update({f'{m.__name__}_{p}': partial(m, p) for m in (mesa, banca, barra) for p in ('izq', 'centro', 'der')})
MODELOS.update({f'{m.__name__}_{p}': partial(m, p) for m in (banco_trabajo, escritorio, banca_patio)
                for p in ('izq', 'der')})
