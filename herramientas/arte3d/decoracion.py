"""Decoraciones: lo que cuelga de los muros, lo pintado y tirado en el piso, y el barrio de afuera.

Se ubican en `juego/datos/decoracion.py`. Tres clases:
- De muro: miran a +z y se apoyan en el plano z = 0. Lo pintado son calcos: solo la cara de adelante, casi sin triángulos.
- De piso: acostadas, entre y = 0.004 y 0.03. Se dibujan de pie, como un cuadro, y `al_piso` las tumba (arriba = norte).
- De afuera: sólidas. Lo largo (bus, camión, cercas, cables) va a lo largo de x.
"""
import math
from functools import partial

import numpy as np

from .malla import (Malla, alrededor, aro, bloque, caja, capsula, cilindro, elipsoide, esfera, extruir, texto, torno, tubo)
from .malla import unir as _unir
from .paleta import a_rgb, aclarar, mezclar, oscurecer

TAU = 2 * math.pi
PAPEL = 0.012           # qué tan despegado del muro va lo pintado


# ---------------------------------------------------------------- herramientas

def unir(*piezas):
    """Como el del kit, pero acepta listas dentro de listas."""
    def sueltas(cosas):
        for cosa in cosas:
            if isinstance(cosa, (list, tuple)):
                yield from sueltas(cosa)
            elif cosa is not None:
                yield cosa
    return _unir(list(sueltas(piezas)))


def cara(malla, eje=2, minimo=0.5):
    """Deja solo los triángulos que miran hacia el lado positivo del eje: a lo pintado le sobran los costados."""
    cruz = np.cross(malla.p[:, 1] - malla.p[:, 0], malla.p[:, 2] - malla.p[:, 0])
    bien = cruz[:, eje] > minimo * np.linalg.norm(cruz, axis=1)
    return malla._con(**{campo: getattr(malla, campo)[bien] for campo in 'pcbma'})


def circulo(radio, lados=16, cx=0.0, cy=0.0, desde=0.0, grados=360.0, alto=None):
    """Puntos de un círculo, un arco o (con `alto`) un óvalo."""
    n = lados if grados >= 360 else lados + 1
    t = [math.radians(desde + grados * i / lados) for i in range(n)]
    return [(cx + radio * math.cos(a), cy + (alto or radio) * math.sin(a)) for a in t]


def rect(ancho, alto, cx=0.0, cy=0.0):
    x, y = ancho / 2, alto / 2
    return [(cx - x, cy - y), (cx + x, cy - y), (cx + x, cy + y), (cx - x, cy + y)]


def ovalo_roto(radio, lados=10, irregular=0.2, semilla=1, cx=0.0, cy=0.0, alto=None):
    azar = np.random.default_rng(semilla)
    return [(cx + (x - cx) * k, cy + (y - cy) * k)
            for (x, y), k in zip(circulo(radio, lados, cx, cy, alto=alto), 1 + azar.uniform(-irregular, irregular, lados))]


def calco(contorno, color, z=PAPEL, huecos=()):
    """Figura plana pegada al muro."""
    return cara(extruir(contorno, 0.02, color, huecos, en=(0, 0, z - 0.01)))


def trazo(puntos, ancho, color, z=PAPEL, cerrado=False):
    """Línea de pintura de ancho parejo que pasa por los puntos (x, y)."""
    p = np.asarray(puntos, dtype=float)
    antes, luego = np.roll(p, 1, 0), np.roll(p, -1, 0)
    if not cerrado:
        antes[0], luego[-1] = 2 * p[0] - p[1], 2 * p[-1] - p[-2]
    d0, d1 = p - antes, luego - p
    d0 /= np.maximum(1e-9, np.linalg.norm(d0, axis=1))[:, None]
    d1 /= np.maximum(1e-9, np.linalg.norm(d1, axis=1))[:, None]
    n = np.column_stack([-(d0 + d1)[:, 1], (d0 + d1)[:, 0]])
    n /= np.maximum(0.7, (n * n).sum(1) / 2)[:, None]
    izq, der = p + n * ancho / 2, p - n * ancho / 2
    a = np.arange(len(p) if cerrado else len(p) - 1)
    b = (a + 1) % len(p)
    t = np.concatenate([np.stack([der[a], der[b], izq[b]], 1), np.stack([der[a], izq[b], izq[a]], 1)])
    return Malla(np.concatenate([t, np.full((*t.shape[:2], 1), z)], axis=2), a_rgb(color))


def letras(frase, alto, color, en=(0, 0, PAPEL)):
    """Letras pintadas: `en` es el centro en x, la base en y, y el plano z."""
    return cara(texto(frase, alto, color, 0.02, (en[0], en[1], en[2] - 0.01)))


def disco(radio, grueso, color, lados=16, bisel=0.012, en=(0, 0, 0)):
    """Moneda pegada al muro: `en` es el centro de su espalda."""
    return cilindro(radio, grueso, color, lados, bisel).girar('x', 90).mover(*en)


def al_piso(malla, y=0.01):
    """Tumba un calco: lo de arriba queda al norte."""
    return malla.girar('x', -90).mover(0, y - PAPEL, 0)


def girado(malla, grados, cx=0.0, cy=0.0):
    return malla.girar('z', grados, (cx, cy, 0))


def tela(ancho, alto, color, ondas=2.0, fondo=0.025, pasos=(10, 5), en=(0, 0, 0)):
    """Trapo colgado: `en` es el centro del borde de arriba. `color` puede ser una función (u, v) de 0 a 1; v = 0 es arriba."""
    nx, ny = pasos

    def punto(i, j):
        u, v = i / nx, j / ny
        x = (u - 0.5) * ancho * (1 - 0.06 * math.sin(v * math.pi))
        return x + en[0], en[1] - v * alto + 0.012 * v * math.cos(u * TAU * ondas), \
            en[2] + 0.03 + fondo * (0.35 + 0.65 * v) * math.sin(u * TAU * ondas + v)
    p, c = [], []
    for i in range(nx):
        for j in range(ny):
            a, b, d, e = punto(i, j), punto(i + 1, j), punto(i + 1, j + 1), punto(i, j + 1)
            tono = a_rgb(color((i + 0.5) / nx, (j + 0.5) / ny) if callable(color) else color)
            p += [(e, d, b), (e, b, a)]
            c += [[tono] * 3] * 2
    return Malla(p, np.array(c), angulo=80)


def follaje(bolas, abajo, arriba, lados=10, bulto=0.07, semilla=0):
    """Copa de árbol: esferas (radio, x, y, z) abolladas, más claras hacia el sol."""
    masa = unir([elipsoide(r, r * 0.86, r, abajo, lados, (x, y, z)) for r, x, y, z in bolas])

    def f(x, y, z):
        k = 1 + bulto * np.sin(7 * x + semilla) * np.cos(6 * z + y * 5) / 0.8
        return x * k, y + bulto * 0.6 * np.sin(6 * x + 5 * z + semilla), z * k
    return masa.deformar(f).degradado(abajo, arriba).manchar(0.02, semilla + 1)


def corazon(ancho, cx=0.0, cy=0.0, lados=18):
    k = ancho / 32
    return [(cx + k * 16 * math.sin(t) ** 3,
             cy + k * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
            for t in np.linspace(0, TAU, lados, endpoint=False)]


def estrella(radio, puntas=5, cx=0.0, cy=0.0, dentro=0.45):
    return [(cx + radio * (dentro if i % 2 else 1) * math.sin(math.pi * i / puntas),
             cy + radio * (dentro if i % 2 else 1) * math.cos(math.pi * i / puntas)) for i in range(puntas * 2)]


def marco(ancho, alto, borde, fondo, color, cy, cx=0.0, bisel=0.012):
    """Marco rectangular hueco apoyado en el muro."""
    return extruir(rect(ancho, alto, cx, cy), fondo, color, [rect(ancho - borde * 2, alto - borde * 2, cx, cy)], bisel,
                   (0, 0, fondo / 2))


# ---------------------------------------------------------------- de muro: ventanas y luces

def ventana(prendida=False, matera=False):
    """Barrotes gruesos sobre el cielo, o sobre un cuarto con la luz prendida."""
    y = 0.80
    vidrio = _panel(0.68, 0.50, 'celeste', PAPEL, y - 0.25, 0.12)
    vidrio = vidrio.degradado('luz_calida', aclarar('luz_calida', 0.4)).brillar(0.95) if prendida \
        else vidrio.degradado(aclarar('celeste', 0.55), 'celeste').brillar(0.45)
    piezas = [vidrio, marco(0.82, 0.64, 0.08, 0.09, 'concreto_oscuro', y),
              caja(0.90, 0.055, 0.15, 'concreto_claro', 0.015, (0, y - 0.35, 0.075))]
    piezas += [cilindro(0.023, 0.5, 'tinta', 6, 0, en=(x, y - 0.25, 0.055)).metal(0.4) for x in (-0.24, -0.08, 0.08, 0.24)]
    piezas.append(caja(0.68, 0.035, 0.03, 'tinta', 0, (0, y - 0.02, 0.055)))
    if matera:
        piezas += [cilindro(0.055, 0.10, 'rojo', 10, 0.008, 0.062, (0.25, y - 0.295, 0.105)),
                   cilindro(0.057, 0.03, 'crema', 10, 0, en=(0.25, y - 0.26, 0.105)),
                   follaje([(0.075, 0.23, y - 0.13, 0.10), (0.065, 0.29, y - 0.10, 0.11), (0.06, 0.25, y - 0.04, 0.10)],
                           'verde_oscuro', 'verde', 8, 0.0),
                   esfera(0.028, 'rosado', 6, (0.27, y - 0.02, 0.15)), esfera(0.028, 'rosado', 6, (0.20, y - 0.09, 0.165))]
    return unir(piezas)


def aplique():
    """Tortuga: vidrio gordo con reja, la lámpara de toda cárcel."""
    y = 1.02
    def reja(a):
        return tubo([(0.150 * math.cos(a) * math.sin(t), y + 0.175 * math.sin(a) * math.sin(t), 0.05 + 0.145 * math.cos(t))
                     for t in np.linspace(-math.pi / 2, math.pi / 2, 7)], 0.013, 'tinta', 4)

    return unir(elipsoide(0.185, 0.215, 0.055, 'agua_oscuro', 14, (0, y, 0)),
                elipsoide(0.135, 0.160, 0.130, 'luz_calida', 12, (0, y, 0.05)).brillar(1.0), reja(0), reja(math.pi / 2))


def farol():
    """Lámpara de muro exterior: brazo torcido, globo grande y sus polillas."""
    y, z = 1.42, 0.30
    return unir(caja(0.14, 0.34, 0.05, 'acero_oscuro', 0.015, (0, y - 0.32, 0.025)),
                tubo([(0, y - 0.22, 0.04), (0, y - 0.24, 0.18), (0, y - 0.15, z)], 0.030, 'tinta', 6),
                cilindro(0.075, 0.06, 'tinta', 10, 0.01, en=(0, y - 0.17, z)),
                esfera(0.155, 'luz_calida', 14, (0, y, z)).brillar(1.0),
                cilindro(0.085, 0.05, 'agua_oscuro', 10, 0.01, 0.03, (0, y + 0.135, z)), [
                    elipsoide(0.030, 0.010, 0.018, 'tinta', 6, (a, y + b, z + c))
                    for a, b, c in ((0.20, 0.10, 0.05), (-0.10, 0.02, 0.19), (0.14, -0.12, 0.12))
                ])


# ---------------------------------------------------------------- de muro: letreros

def _icono(cual, tinta, fondo, z):
    """Dibujito de 0.2 centrado en el origen."""
    if cual == 'cubiertos':
        dientes = [calco(rect(0.018, 0.07, -0.06 + d, 0.055), tinta, z) for d in (-0.026, 0, 0.026)]
        return unir(dientes, calco(rect(0.07, 0.022, -0.06, 0.018), tinta, z), calco(rect(0.026, 0.12, -0.06, -0.04), tinta, z),
                    calco(circulo(0.034, 10, 0.05, 0.05, alto=0.048), tinta, z), calco(rect(0.026, 0.12, 0.05, -0.04), tinta, z))
    if cual == 'olla':
        return unir(calco([(-0.08, 0.02), (-0.07, -0.08), (0.07, -0.08), (0.08, 0.02)], tinta, z),
                    calco(rect(0.21, 0.026, 0, 0.035), tinta, z), calco(rect(0.04, 0.03, 0, 0.068), tinta, z))
    if cual == 'martillo':
        return unir(girado(unir(calco(rect(0.034, 0.17, 0, -0.02), tinta, z), calco(rect(0.15, 0.06, 0, 0.07), tinta, z)), -35))
    if cual == 'camisa':
        return calco([(-0.05, -0.09), (0.05, -0.09), (0.05, 0.02), (0.08, 0.0), (0.11, 0.05), (0.045, 0.09), (0, 0.06),
                      (-0.045, 0.09), (-0.11, 0.05), (-0.08, 0.0), (-0.05, 0.02)], tinta, z)
    if cual == 'estrella':
        return calco(estrella(0.11), tinta, z)
    return unir(
        calco(rect(0.15, 0.11, 0, -0.035), tinta, z),
        calco(circulo(0.014, 8, 0, -0.03), fondo, z + 0.004),  # candado
        trazo(circulo(0.048, 8, 0, 0.02, 0, 180), 0.026, tinta, z))


def letrero(frase, icono, fondo, tinta='crema', alto=0.17):
    """Tabla pintada a mano con el nombre del cuarto."""
    y = 0.94
    rotulo = letras(frase, alto, tinta)
    a, b = rotulo.caja_limite()
    ancho = b[0] - a[0] + 0.40
    z = 0.055
    rotulo = rotulo.mover(0.12, y + 0.14 - alto / 2, z - PAPEL)
    borde = trazo(rect(ancho - 0.07, 0.225, 0, y + 0.14), 0.014, tinta, z - 0.003, True)
    clavos = [disco(0.017, 0.012, 'acero_claro', 6, 0, (s * (ancho / 2 - 0.035), y + 0.14, z - 0.006)) for s in (-1, 1)]
    return unir(caja(ancho, 0.28, 0.05, fondo, 0.02, (0, y, 0.025)), borde, rotulo, clavos,
                _icono(icono, tinta, fondo, z).mover(-ancho / 2 + 0.17, y + 0.14, 0))


def numero(n):
    """Plaquita esmaltada junto a la puerta de cada celda."""
    y = 0.93
    return unir(disco(0.175, 0.035, 'agua_oscuro', 18, 0.012, (0, y, 0)),
                trazo(circulo(0.145, 18, 0, y), 0.016, 'crema', 0.038, True), letras(str(n), 0.17, 'crema',
                                                                                     (0, y - 0.085, 0.041)))


def letrero_patio4():
    """El mural de bienvenida que pintaron los presos: cerros, sol y letras gordas."""
    piezas = [
        calco([(-1.42, 0.27), (1.42, 0.27), (1.40, 0.95), (1.05, 1.04), (0.5, 1.02), (0, 1.10), (-0.6, 1.0), (-1.38, 1.03)],
              'celeste', 0.006),
        calco(circulo(0.27, 14, 1.0, 0.82), 'mostaza', 0.008),
        [
            trazo([(1.0 + 0.32 * math.cos(t), 0.82 + 0.32 * math.sin(t)), (1.0 + 0.42 * math.cos(t), 0.82 + 0.42 * math.sin(t))],
                  0.045, 'mostaza', 0.0085) for t in (0.25, 0.85, 1.5, 2.15)
        ],
        calco([(-1.42, 0.27), (1.42, 0.27), (1.42, 0.55), (1.0, 0.78), (0.62, 0.52), (0.1, 0.86), (-0.45, 0.55), (-0.95, 0.9),
               (-1.42, 0.6)], 'agua', 0.009),
        calco([(-1.42, 0.27), (1.42, 0.27), (1.42, 0.40), (0.7, 0.50), (0.0, 0.42), (-0.7, 0.52), (-1.42, 0.42)], 'verde', 0.010)
    ]
    piezas += [letras('PATIO 4', 0.42, 'rojo_oscuro', (0.045, 0.415, 0.011)), letras('PATIO 4', 0.42, 'crema', (0, 0.45, 0.013))]
    piezas += [
        calco(circulo(0.055, 5, x, y), c, 0.012) for x, y, c in  # manos y flores de quienes ayudaron
        ((-1.33, 0.34, 'rojo'), (-1.2, 0.32, 'amarillo'), (1.33, 0.35, 'rosado'), (1.2, 0.32, 'rojo'), (-1.07, 0.35, 'rosado'))
    ]
    return unir(piezas)


def porton_principal():
    """La entrada de la cárcel, por fuera: dos hojas de lámina que solo se abren para visitas y mercado."""
    piezas = [caja(0.24, 1.72, 0.16, 'concreto_claro', 0.03, (s * 1.12, 0, 0.08)) for s in (-1, 1)]
    piezas += [caja(2.6, 0.38, 0.20, 'agua_oscuro', 0.03, (0, 1.52, 0.10)),
               letras('EL PATIO 4', 0.21, 'crema', (0, 1.61, 0.205)),
               trazo(rect(2.48, 0.29, 0, 1.71), 0.018, 'mostaza', 0.203, True)]
    for s in (-1, 1):
        piezas.append(
            caja(0.98, 1.48, 0.07, 'acero_oscuro', 0.015, (s * 0.50, 0.03, 0.045)).degradado('oxido', 'acero_oscuro', -0.5,
                                                                                             0.7).metal(0.4))
        piezas += [caja(0.90, 0.05, 0.03, 'acero', 0.01, (s * 0.50, y, 0.085)).metal(0.4) for y in (0.14, 0.72, 1.30)]
        piezas.append(tubo([(s * 0.10, 0.20, 0.09), (s * 0.90, 1.26, 0.09)], 0.02, 'acero', 5).metal(0.4))
        piezas.append(aro(0.055, 0.016, 'mostaza', 10, 5, (0, 0, 0)).girar('x', 90).mover(s * 0.09, 0.84, 0.10))
    piezas += [caja(0.24, 0.16, 0.02, 'tinta', 0.005, (-0.5, 0.98, 0.085)),       # la mirilla, con alguien mirando
               [disco(0.03, 0.006, 'blanco', 8, 0, (-0.5 + d, 1.06, 0.095)) for d in (-0.05, 0.05)],
               [disco(0.014, 0.004, 'tinta', 6, 0, (-0.49 + d, 1.055, 0.102)) for d in (-0.05, 0.05)]]
    return unir(piezas)


# ---------------------------------------------------------------- de muro: avisos y papeles

def _lamina(ancho, alto, color, y, grados=0.0):
    """Lámina con puntillas; devuelve también el giro que hay que darle a lo pintado encima."""
    return unir(
        caja(ancho, alto, 0.025, color, 0.01, (0, y - alto / 2, 0.0135)),
        [disco(0.018, 0.01, 'acero_oscuro', 6, 0, (s * (ancho / 2 - 0.045), y + alto / 2 - 0.045, 0.026)) for s in (-1, 1)])


def aviso_fugarse():
    y = 0.80
    preso = unir(
        calco(circulo(0.040, 10, 0.035, y + 0.045), 'tinta', 0.030),  # el muñequito que corre
        trazo([(0.02, y - 0.01), (-0.02, y - 0.09), (0.05, y - 0.13), (0.03, y - 0.21)], 0.04, 'tinta', 0.030),
        trazo([(-0.02, y - 0.09), (-0.07, y - 0.15), (-0.14, y - 0.14)], 0.04, 'tinta', 0.030),
        trazo([(-0.10, y - 0.05), (-0.04, y - 0.015), (0.04, y - 0.045), (0.10, y - 0.0)], 0.032, 'tinta',
              0.030)).mover(0, 0.07, 0)
    return unir(_lamina(0.96, 0.84, 'blanco', y), calco(rect(0.94, 0.17, 0, y + 0.32), 'rojo', 0.0275),
                letras('PROHIBIDO', 0.095, 'blanco', (0, y + 0.27, 0.030)),
                preso, trazo(circulo(0.185, 18, 0, y), 0.042, 'rojo', 0.033, True),
                trazo([(-0.13, y + 0.13), (0.13, y - 0.13)], 0.04, 'rojo', 0.034),
                letras('FUGARSE', 0.105, 'rojo_oscuro', (0, y - 0.36, 0.030)))


def aviso_dias():
    """Cero días sin fugas: el numerito está colgado encima de otros."""
    y = 0.80
    return unir(
        _lamina(0.94, 0.62, 'mostaza', y), calco(rect(0.86, 0.54, 0, y), 'crema', 0.0275),
        letras('DÍAS SIN', 0.085, 'tinta', (0, y + 0.14, 0.030)), letras('FUGAS', 0.105, 'rojo', (-0.16, y - 0.07, 0.030)),
        letras('NO TOCAR', 0.045, 'tinta', (-0.16, y - 0.20, 0.030)),
        girado(
            unir(caja(0.24, 0.30, 0.02, 'blanco', 0.006, (0.27, y - 0.22, 0.040)),
                 letras('0', 0.19, 'tinta', (0.27, y - 0.165, 0.052))), -7, 0.27, y))


def aviso_sonria():
    y = 0.84
    return unir(_lamina(0.68, 0.70, 'amarillo', y), calco(circulo(0.19, 18, 0, y + 0.10), 'tinta', 0.0275),
                calco(circulo(0.165, 18, 0, y + 0.10), 'blanco', 0.030),
                [calco(circulo(0.022, 8, d, y + 0.14, alto=0.035), 'tinta', 0.032) for d in (-0.06, 0.06)],
                trazo(circulo(0.10, 8, 0, y + 0.10, 200, 140), 0.026, 'tinta', 0.032),
                letras('SONRÍA', 0.095, 'tinta', (0, y - 0.20, 0.030)),
                letras('LO ESTAMOS VIENDO', 0.034, 'tinta', (0, y - 0.29, 0.030)))


def aviso_fiado():
    """Cartón escrito a mano por Doña Chela."""
    y = 0.80
    cartas = unir(
        calco([(-0.46, y - 0.24), (0.44, y - 0.26), (0.46, y + 0.23), (0.10, y + 0.25), (-0.45, y + 0.24)], 'madera_clara'),
        letras('HOY NO FÍO', 0.095, 'tinta', (0, y + 0.06, 0.016)), letras('MAÑANA SÍ', 0.095, 'rojo', (0, y - 0.12, 0.016)),
        calco(rect(0.14, 0.05, -0.40, y + 0.22), 'hueso', 0.018), calco(rect(0.14, 0.05, 0.40, y + 0.21), 'hueso', 0.018))
    return girado(cartas, 3, 0, y)


def menu():
    """Tablero del comedor. No hay mucho que escoger."""
    y = 0.98
    return unir(caja(0.98, 0.52, 0.03, 'carbon', 0, (0, y - 0.26, 0.015)), marco(1.04, 0.58, 0.04, 0.055, 'madera', y),
                letras('MENÚ', 0.075, 'amarillo', (0, y + 0.13, 0.034)),
                trazo([(-0.3, y + 0.10), (0.3, y + 0.10)], 0.010, 'amarillo', 0.034),
                letras('HOY: SOPA', 0.075, 'blanco', (0, y - 0.02, 0.034)),
                letras('MAÑANA: SOPA', 0.075, 'blanco', (0, y - 0.17, 0.034)))


def cartelera():
    y = 0.80
    hojas = [(-0.31, 0.10, 0.20, 0.24, 'blanco', 4), (-0.07, 0.12, 0.18, 0.18, 'amarillo', -6),
             (0.14, 0.09, 0.16, 0.22, 'celeste', 3), (0.33, 0.12, 0.16, 0.18, 'rosado', -4),
             (-0.30, -0.15, 0.22, 0.16, 'naranja', -3), (-0.05, -0.13, 0.20, 0.24, 'blanco', 5),
             (0.22, -0.15, 0.26, 0.16, 'verde', -5)]
    piezas = [caja(0.92, 0.62, 0.03, mezclar('madera_clara', 'tierra_clara', 0.4), 0, (0, y - 0.31, 0.015)),
              marco(0.98, 0.68, 0.05, 0.055, 'madera_oscura', y)]
    for i, (x, dy, a, h, color, g) in enumerate(hojas):
        z = 0.033 + i * 0.001
        hoja = [calco(rect(a, h, x, y + dy), color, z), calco(circulo(0.017, 6, x, y + dy + h / 2 - 0.02), 'rojo', z + 0.003)]
        renglones = int(h / 0.055) - 1
        hoja += [
            calco(rect(a * (0.68 if k % 2 else 0.5), 0.016, x - a * 0.05, y + dy + h / 2 - 0.065 - k * 0.045), 'gris', z + 0.002)
            for k in range(renglones)
        ]
        piezas.append(girado(unir(hoja), g, x, y + dy))
    return unir(piezas)


def calendario():
    y = 0.98
    piezas = [
        calco(rect(0.46, 0.68, 0, y - 0.12), 'blanco'),
        calco(rect(0.42, 0.24, 0, y + 0.08), 'celeste', 0.014),
        calco([(-0.21, y - 0.04), (0.21, y - 0.04), (0.21, y + 0.02), (0.08, y + 0.14), (-0.02, y + 0.03), (-0.10, y + 0.09),
               (-0.21, y)], 'agua', 0.016),
        calco(circulo(0.035, 8, 0.14, y + 0.15), 'mostaza', 0.015),
        calco(rect(0.42, 0.06, 0, y - 0.09), 'rojo', 0.014),
        letras('ENERO', 0.042, 'blanco', (0, y - 0.111, 0.016))
    ]
    for i in range(20):
        cx, cy = -0.16 + (i % 5) * 0.08, y - 0.17 - (i // 5) * 0.07
        piezas.append(calco(rect(0.056, 0.048, cx, cy), 'gris_claro', 0.014))
        if i < 13:
            piezas += [
                trazo([(cx - 0.026, cy - s * 0.022), (cx + 0.026, cy + s * 0.022)], 0.017, 'rojo', 0.016 + s * 0.0005)
                for s in (-1, 1)
            ]
    piezas.append(tubo([(-0.06, y + 0.215, 0.02), (0, y + 0.255, 0.02), (0.06, y + 0.215, 0.02)], 0.008, 'tinta', 4))
    return unir(piezas)


def se_busca():
    """La foto no ayuda mucho a la captura."""
    y = 0.80
    papel = unir(
        calco([(-0.25, y - 0.37), (0.20, y - 0.37), (0.25, y - 0.32), (0.25, y + 0.38), (-0.25, y + 0.38)], 'crema'),
        calco([(0.20, y - 0.37), (0.25, y - 0.32), (0.20, y - 0.32)], 'arena', 0.014),
        letras('SE BUSCA', 0.062, 'rojo_oscuro', (0, y + 0.29, 0.016)), calco(rect(0.36, 0.36, 0, y + 0.075), 'arena', 0.014),
        calco([(-0.15, y - 0.105), (0.15, y - 0.105), (0.13, y - 0.02), (-0.13, y - 0.02)], 'blanco',
              0.016), [calco(rect(0.28, 0.018, 0, y - 0.045 - k * 0.04), 'tinta', 0.0165) for k in range(2)],
        calco(circulo(0.105, 12, 0, y + 0.075, alto=0.12), 'piel_media', 0.018),
        calco([(-0.115, y + 0.10), (-0.08, y + 0.15), (0.08, y + 0.15), (0.115, y + 0.10), (0.12, y + 0.17), (0.06, y + 0.235),
               (-0.06, y + 0.235), (-0.12, y + 0.17)], 'pelo_negro', 0.020),
        [calco(circulo(0.017, 6, d, y + 0.095), 'tinta', 0.020) for d in (-0.042, 0.042)],
        calco([(0, y + 0.055), (0.10, y + 0.0), (0.05, y + 0.005), (0, y + 0.025), (-0.05, y + 0.005), (-0.10, y + 0.0)],
              'pelo_negro', 0.021), letras('$ 200', 0.095, 'tinta', (0, y - 0.24, 0.016)),
        calco(rect(0.36, 0.022, 0, y - 0.30), 'gris', 0.014))
    return girado(papel, -2, 0, y)


def fotos():
    """Fotos de la familia pegadas con cinta, junto a la cama."""
    piezas = []
    cuadros = ((-0.27, 0.93, 7, 'celeste', ('pelo_castano', 'piel_media')), (0.02, 0.98, -5, 'verde', ('pelo_cano',
                                                                                                       'piel_morena')),
               (0.28, 0.90, 4, 'mostaza', ('pelo_negro', 'piel_oscura')), (-0.10, 0.64, -3, 'rosado', None))
    for i, (x, y, g, fondo, quien) in enumerate(cuadros):
        z = 0.012 + i * 0.001
        foto = [calco(rect(0.24, 0.28, x, y), 'blanco', z), calco(rect(0.20, 0.19, x, y + 0.025), fondo, z + 0.002),
                calco(rect(0.09, 0.035, x, y + 0.145), 'crema', z + 0.006)]
        if quien:
            foto += [
                calco(circulo(0.075, 8, x, y - 0.07, 0, 180), 'rojo', z + 0.003),
                calco(circulo(0.058, 10, x, y + 0.055), quien[0], z + 0.0035),
                calco(circulo(0.046, 10, x, y + 0.03), quien[1], z + 0.004)
            ]
        else:
            foto.append(calco(corazon(0.13, x, y + 0.03), 'rojo', z + 0.003))
        piezas.append(girado(unir(foto), g, x, y))
    return unir(piezas).escalar(1.14, 1.14, 1, (0, 0.80, 0))


def retrato():
    """El señor director, torcido desde el último temblor."""
    y = 0.78
    cuadro = unir(
        calco(rect(0.46, 0.58, 0, y), 'agua', 0.02),
        marco(0.56, 0.68, 0.06, 0.055, 'mostaza', y).metal(0.4),
        calco([(-0.20, y - 0.28), (0.20, y - 0.28), (0.17, y - 0.11), (0.06, y - 0.07), (-0.06, y - 0.07), (-0.17, y - 0.11)],
              'azul_guardia', 0.024), calco(rect(0.035, 0.16, 0, y - 0.19), 'rojo', 0.026),
        calco(circulo(0.115, 14, 0, y + 0.055, alto=0.135), 'piel_clara', 0.026),
        calco([(-0.15, y + 0.10), (0.15, y + 0.10), (0.13, y + 0.15), (0.14, y + 0.23), (-0.14, y + 0.23), (-0.13, y + 0.15)],
              'azul_oscuro', 0.029), calco(circulo(0.028, 6, 0, y + 0.18), 'mostaza', 0.031),
        [calco(circulo(0.016, 6, d, y + 0.065), 'tinta', 0.029) for d in (-0.045, 0.045)],
        calco([(0, y + 0.03), (0.075, y - 0.005), (0.11, y + 0.02), (0.06, y - 0.045), (0, y - 0.02), (-0.06, y - 0.045),
               (-0.11, y + 0.02), (-0.075, y - 0.005)], 'pelo_cano', 0.031))
    return girado(cuadro, -6, 0, y)


# ---------------------------------------------------------------- de muro: rayones y pintura

def rayitas():
    """Los días contados, de a cinco."""
    azar = np.random.default_rng(7)
    piezas = []
    for grupo in range(7):
        x, y = -0.44 + (grupo % 4) * 0.245, 0.95 - (grupo // 4) * 0.30
        for k in range(4 if grupo < 6 else 2):
            t, h = azar.uniform(-0.012, 0.012, 2)
            piezas.append(trazo([(x + k * 0.046 + t, y - 0.115), (x + k * 0.046 - t, y + 0.115 + h)], 0.026, 'gris_oscuro'))
        if grupo < 6:
            piezas.append(
                trazo([(x - 0.035, y - 0.07), (x + 0.175, y + 0.075)], 0.026, 'rojo' if grupo == 3 else 'gris_oscuro', 0.014))
    return unir(piezas)


def grafiti_mama():
    y = 0.80
    return unir(calco(corazon(0.72, 0, y + 0.03, 22), 'rojo_oscuro', 0.008), calco(corazon(0.64, 0, y + 0.035, 22), 'rojo'),
                calco([(-0.42, y - 0.09), (-0.34, y + 0.08), (0.44, y + 0.13), (0.36, y - 0.03)], 'tinta', 0.014),
                calco([(-0.40, y - 0.075), (-0.33, y + 0.065), (0.42, y + 0.115), (0.35, y - 0.02)], 'crema', 0.016),
                girado(letras('MAMÁ', 0.105, 'tinta', (0.01, y - 0.03, 0.018)), 3.5, 0, y),
                trazo(circulo(0.10, 5, -0.17, y + 0.14, 100, 70), 0.03, 'rosado', 0.014))


def grafiti_libertad():
    """Una paloma con la rama en el pico y mucha fe."""
    y = 0.42
    paloma = unir(
        calco([(-0.20, 0.02), (0.02, 0.05), (0.13, 0.13), (0.20, 0.11), (0.25, 0.13), (0.20, 0.06), (0.10, -0.05), (-0.04, -0.06),
               (-0.22, -0.05)], 'blanco', 0.014),
        calco([(-0.02, 0.03), (-0.20, 0.25), (-0.10, 0.22), (-0.03, 0.24), (0.07, 0.06)], 'blanco', 0.015),
        calco([(-0.22, 0.06), (0.0, 0.08), (0.12, 0.17), (0.20, 0.15), (0.29, 0.14), (0.22, 0.03), (0.11, -0.085), (-0.05, -0.09),
               (-0.25, -0.08)], 'azul', 0.010),
        calco([(-0.04, 0.03), (-0.24, 0.29), (-0.10, 0.26), (-0.01, 0.28), (0.10, 0.06)], 'azul', 0.011),
        trazo([(0.24, 0.12), (0.32, 0.05), (0.38, 0.07)], 0.02, 'verde', 0.016),
        [calco(circulo(0.028, 6, a, b), 'verde', 0.017) for a, b in ((0.31, 0.09), (0.35, 0.03), (0.39, 0.10))],
        calco(circulo(0.012, 5, 0.185, 0.10), 'tinta', 0.017))
    return unir(letras('LIBERTAD', 0.155, 'azul_oscuro', (0.018, y - 0.015, 0.010)),
                letras('LIBERTAD', 0.155, 'mostaza', (0, y, 0.012)), paloma.mover(0, 0.85, 0))


def grafiti_monigotes():
    """El de la gorra nunca alcanza al otro."""
    def mono(x, y, color, corre):
        return unir(
            trazo(circulo(0.065, 10, x, y + 0.30), 0.026, color, cerrado=True),
            trazo([(x, y + 0.235), (x - 0.02, y + 0.07)], 0.028, color),
            trazo([(x + 0.13 * corre, y - 0.03), (x + 0.05 * corre, y + 0.02), (x - 0.02, y + 0.08), (x - 0.08, y - 0.02),
                   (x - 0.15, y)], 0.028, color, 0.013),
            trazo([(x - 0.11, y + 0.13), (x, y + 0.19), (x + 0.12, y + 0.20)], 0.026, color, 0.014))
    y = 0.50
    guardia = unir(mono(-0.26, y, 'azul_guardia', 1),
                   calco([(-0.36, y + 0.34), (-0.13, y + 0.34), (-0.18, y + 0.42), (-0.34, y + 0.42)], 'azul_guardia', 0.016),
                   trazo([(-0.14, y + 0.20), (-0.05, y + 0.27)], 0.034, 'tinta', 0.016))
    return unir(guardia, mono(0.24, y, 'rojo', 1), trazo([(0.32, y + 0.30), (0.36, y + 0.33)], 0.022, 'rojo'),
                letras('¡YA CASI!', 0.075, 'azul_guardia', (-0.12, y + 0.50, 0.012)), [
                    trazo([(-0.02 - k * 0.02, y + 0.04 + k * 0.08), (0.06 - k * 0.02, y + 0.04 + k * 0.08)], 0.02, 'gris')
                    for k in range(3)
                ])


def grafiti_sol():
    """Casa, árbol y sol en tiza: lo dejó una visita de cinco años."""
    y = 0.40
    return unir(calco(circulo(0.10, 12, 0.32, y + 0.58), 'mostaza'), [
        trazo([(0.32 + 0.13 * math.cos(t), y + 0.58 + 0.13 * math.sin(t)),
               (0.32 + 0.20 * math.cos(t), y + 0.58 + 0.20 * math.sin(t))], 0.026, 'mostaza')
        for t in np.linspace(0, TAU, 8, endpoint=False)
    ], trazo([(-0.38, y), (-0.38, y + 0.32), (-0.20, y + 0.52), (-0.02, y + 0.32), (-0.02, y)], 0.034, 'rojo'),
                trazo([(-0.42, y + 0.31), (0.02, y + 0.31)], 0.030, 'rojo', 0.014),
                trazo([(-0.26, y), (-0.26, y + 0.18), (-0.14, y + 0.18), (-0.14, y)], 0.028, 'azul'),
                trazo([(-0.47, y), (0.47, y)], 0.034, 'verde', 0.015), trazo([(0.24, y), (0.24, y + 0.18)], 0.045, 'madera'),
                calco(ovalo_roto(0.13, 10, 0.12, 3, 0.24, y + 0.27), 'verde', 0.014))


def remiendo(semilla=1):
    """Donde se cayó el pañete se asoma el ladrillo."""
    azar = np.random.default_rng(semilla)
    ancho, alto, y = 0.42, 0.30, 0.68
    borde = ovalo_roto(ancho, 13, 0.22, semilla, 0, y, alto)
    piezas = [calco(borde, 'concreto_claro', 0.008),
              calco([(x * 0.88, y + (b - y) * 0.86) for x, b in borde], oscurecer('concreto_oscuro', 0.1), 0.010)]
    for fila in range(-3, 4):
        cy = y + fila * 0.092
        for k in range(-3, 4):
            cx = (k + (0.5 if fila % 2 else 0)) * 0.20
            if (cx / (ancho * 0.84)) ** 2 + ((cy - y) / (alto * 0.86)) ** 2 < 1:
                piezas.append(
                    calco(rect(0.178, 0.070, cx, cy), mezclar('ladrillo', 'ladrillo_oscuro', azar.uniform(0, 0.8)), 0.013))
    return unir(piezas)


def tablero_aro():
    """No hubo presupuesto para el aro: lo pintaron."""
    y = 0.80
    red = [
        trazo([(-0.13 + k * 0.065, y - 0.10), (-0.085 + k * 0.0425 + (0.03 if k % 2 else -0.03), y - 0.36)], 0.018, 'blanco',
              0.016) for k in range(5)
    ]
    return unir(calco(rect(0.94, 0.66, 0, y + 0.09), 'azul_guardia'),
                trazo(rect(0.90, 0.62, 0, y + 0.09), 0.045, 'blanco', 0.014, True),
                trazo(rect(0.34, 0.24, 0, y + 0.10), 0.038, 'blanco', 0.014, True), red,
                trazo(circulo(0.075, 14, 0, y - 0.255, alto=0.018), 0.014, 'blanco', 0.017, True),
                trazo(circulo(0.155, 16, 0, y - 0.09, alto=0.045), 0.045, 'naranja', 0.018, True))


def arco_pintado():
    """Portería de muro, con el puntaje de cada esquina."""
    y0, y1, x = 0.27, 1.18, 0.90
    red = [trazo([(-x + k * 0.257, y0), (-x + k * 0.257, y1)], 0.013, 'gris_claro', 0.009) for k in range(1, 7)]
    red += [trazo([(-x, y0 + k * 0.227), (x, y0 + k * 0.227)], 0.013, 'gris_claro', 0.010) for k in range(1, 4)]
    puntos = [(calco(circulo(0.14, 14, s * 0.66, 0.97), c, 0.013), letras(n, 0.12, 'blanco', (s * 0.66, 0.91, 0.016)))
              for s, c, n in ((-1, 'rojo', '10'), (1, 'azul', '10'))]
    pelota = [calco(circulo(0.12, 14, 0.12, 0.62), 'tinta', 0.012), calco(circulo(0.10, 14, 0.12, 0.62), 'blanco', 0.014),
              calco(circulo(0.04, 5, 0.12, 0.62), 'tinta', 0.016)]
    return unir(red, trazo([(-x, y0), (-x, y1), (x, y1), (x, y0)], 0.075, 'blanco', 0.018), puntos, pelota)


# ---------------------------------------------------------------- de muro: cosas colgadas

def reloj():
    """Se paró hace años a las diez y diez; por eso el conteo se hace a gritos."""
    y = 0.98
    marcas = [
        trazo([(0.128 * math.sin(t), y + 0.128 * math.cos(t)), (0.165 * math.sin(t), y + 0.165 * math.cos(t))],
              0.028 if k % 3 == 0 else 0.013, 'tinta', 0.052) for k, t in enumerate(np.linspace(0, TAU, 12, endpoint=False))
    ]
    return unir(disco(0.235, 0.05, 'rojo_oscuro', 20, 0.015, (0, y, 0)), calco(circulo(0.195, 20, 0, y), 'blanco', 0.051), marcas,
                trazo([(0.02, y - 0.012), (-0.085, y + 0.05)], 0.034, 'tinta', 0.055),
                trazo([(-0.02, y - 0.015), (0.125, y + 0.075)], 0.026, 'tinta', 0.056),
                trazo([(0, y + 0.03), (0, y - 0.13)], 0.012, 'rojo', 0.058), disco(0.022, 0.012, 'rojo', 8, 0, (0, y, 0.052)))


def altar():
    """La Virgen del Patio, con velas, flores y bombillitos de Navidad que nadie quitó."""
    y, z = 0.36, 0.105
    arco = [(-0.29, y), (0.29, y)] + circulo(0.29, 10, 0, y + 0.52, 0, 180)
    dentro = [(-0.235, y + 0.03), (0.235, y + 0.03)] + circulo(0.235, 10, 0, y + 0.52, 0, 180)
    nicho = unir(cara(extruir(arco, 0.12, 'blanco', [dentro], 0.015, (0, 0, 0.06)), 2, -0.5),
                 calco(dentro, 'rosado', 0.014).degradado('rosado', 'crema'))
    manto = torno([(0.125, 0), (0.13, 0.05), (0.105, 0.18), (0.10, 0.28), (0.065, 0.37), (0.078, 0.42), (0.068, 0.48),
                   (0, 0.525)], 'azul', 12)
    virgen = unir(manto.degradado('azul_guardia', 'azul'), elipsoide(0.062, 0.21, 0.05, 'blanco', 8, (0, 0.17, 0.085)),
                  esfera(0.058, 'piel_media', 10, (0, 0.425, 0.042)),
                  elipsoide(0.030, 0.045, 0.03, 'piel_media', 6, (0, 0.27, 0.125)),
                  [disco(0.0085, 0.004, 'tinta', 5, 0, (d, 0.43, 0.096)) for d in (-0.022, 0.022)],
                  calco(estrella(0.028, 5, 0, 0.09), 'mostaza', 0.137))
    velas = [
        unir(cilindro(0.034, h, c, 8, 0, en=(x, y, 0.15)),
             elipsoide(0.024, 0.045, 0.024, 'luz_calida', 6, (x, y + h + 0.04, 0.15)).brillar(1.0))
        for x, h, c in ((-0.21, 0.15, 'blanco'), (0.20, 0.10, 'rojo'), (0.29, 0.16, 'blanco'))
    ]
    flores = [cilindro(0.045, 0.09, 'acero', 8, 0, en=(-0.30, y, 0.13)).metal(0.6)]
    flores += [esfera(0.042, c, 6, (-0.30 + a, y + 0.125 + b, 0.13 + d)) for a, b, d, c in
               ((-0.035, 0, 0.02, 'rosado'), (0.035, 0.01, 0.02, 'rojo'), (0, 0.045, 0, 'amarillo'))]
    luces = [esfera(0.028, c, 5, (0.29 * math.cos(t), y + 0.52 + 0.29 * math.sin(t), 0.125)).brillar(0.9)
             for t, c in zip(np.linspace(0.1, math.pi - 0.1, 7), ('luz_roja', 'luz_calida', 'luz_verde', 'luz_fria') * 2)]
    return unir(nicho,
                virgen.girar('y', 32).mover(0, y, z),
                disco(0.115, 0.012, 'luz_calida', 14, 0, (0, y + 0.44, 0.03)).brillar(0.55), velas, flores, luces,
                caja(0.76, 0.055, 0.23, 'madera', 0.015, (0, y - 0.055, 0.115)),
                [caja(0.05, 0.10, 0.14, 'madera_oscura', 0, (s * 0.26, y - 0.15, 0.07)) for s in (-1, 1)])


def tuberia(llave=False, goteo=False):
    """Tubo que sale del muro y se vuelve a meter. Con llave roja, o remendado con cinta y goteando."""
    y, z = 1.10, 0.075
    piezas = [tubo([(-0.44, y, 0), (-0.44, y, z - 0.02), (-0.41, y, z), (0.41, y, z), (0.44, y, z - 0.02), (0.44, y, 0)], 0.045,
                   'oxido' if goteo else 'acero', 8).metal(0.4)]
    piezas += [caja(0.05, 0.13, 0.13, 'acero_oscuro', 0.012, (x, y - 0.065, 0.065)) for x in (-0.26, 0.26)]
    if llave:
        piezas += [
            tubo([(0, y, z), (0, 0.27, z)], 0.045, 'acero', 8).metal(0.4),
            cilindro(0.065, 0.07, 'acero_oscuro', 10, 0.01, en=(0, 0.66, z)),
            tubo([(0, 0.70, z), (0, 0.70, z + 0.09)], 0.018, 'acero_oscuro', 6),
            aro(0.085, 0.020, 'rojo', 14, 6).girar('x', 90).mover(0, 0.70, z + 0.09),
            [caja(0.17, 0.022, 0.018, 'rojo', 0, (0, -0.011, 0)).girar('z', g).mover(0, 0.70, z + 0.09) for g in (0, 90)],
            cilindro(0.06, 0.06, 'acero_oscuro', 10, 0.01, en=(0, 0.25, z))
        ]
    if goteo:
        piezas += [cilindro(0.057, 0.20, 'gris_claro', 10, 0.01).girar('z', 90).mover(0.10, y, z),
                   cilindro(0.062, 0.05, 'gris', 10, 0.01).girar('z', 80).mover(0.03, y, z)]
        piezas += [torno([(0, 0), (0.024, 0.02), (0.018, 0.045), (0, 0.085)], 'celeste', 7, (0.0 + d, h, z + 0.02)).metal(0.6)
                   for d, h in ((0.0, 0.92), (0.01, 0.66), (-0.01, 0.34))]
        piezas.append(
            calco([(-0.05, 0.27), (0.07, 0.27), (0.045, 0.7), (0.05, 1.08), (-0.04, 1.08), (-0.02, 0.6)],
                  mezclar('pared', 'concreto_oscuro', 0.55), 0.006))
    return unir(piezas)


def extintor():
    y = 0.36
    return unir(
        cilindro(0.095, 0.40, 'rojo', 14, 0.04, en=(0, y, 0.12)).metal(0.4),
        cilindro(0.034, 0.05, 'tinta', 8, 0, en=(0, y + 0.39, 0.12)),
        caja(0.16, 0.035, 0.05, 'tinta', 0.01, (0.03, y + 0.45, 0.12)),
        tubo([(-0.03, y + 0.42, 0.13), (-0.13, y + 0.36, 0.15), (-0.13, y + 0.12, 0.17)], 0.018, 'tinta', 6),
        cilindro(0.097, 0.12, 'crema', 14, 0, en=(0, y + 0.14, 0.12)),
        caja(0.24, 0.04, 0.06, 'acero_oscuro', 0.01, (0, y + 0.28, 0.03)), caja(0.26, 0.26, 0.02, 'rojo', 0.008,
                                                                                (0, 0.96, 0.012)),
        calco([(0, 1.18), (0.045, 1.11), (0.075, 1.055), (0.05, 1.0), (0, 0.985), (-0.05, 1.0), (-0.075, 1.055), (-0.03, 1.09)],
              'blanco', 0.026))


def fusibles():
    """Caja de los tacos: ábrase solo con la izquierda y rezando."""
    y = 0.50
    rayo = [(0.02, 0.12), (-0.06, -0.01), (-0.005, -0.01), (-0.03, -0.12), (0.065, 0.025), (0.01, 0.025)]
    return unir(
        caja(0.46, 0.58, 0.11, 'acero', 0.02, (0, y, 0.055)).metal(0.4),
        caja(0.38, 0.50, 0.02, 'acero_claro', 0.01, (0, y + 0.04, 0.115)).metal(0.4),
        calco([(-0.155, y + 0.18), (0.155, y + 0.18), (0, y + 0.46)], 'tinta', 0.128),
        calco([(-0.12, y + 0.20), (0.12, y + 0.20), (0, y + 0.42)], 'amarillo', 0.130),
        calco([(a * 0.72, b * 0.72 + y + 0.285) for a, b in rayo], 'tinta', 0.132),
        caja(0.05, 0.10, 0.03, 'tinta', 0.01, (0.15, y + 0.08, 0.125)),
        [tubo([(x, y + 0.57, 0.05), (x, 1.25, 0.05)], 0.026, 'gris', 6) for x in (-0.10, 0.08)], [
            tubo([(x, y + 0.03, 0.07), (x + 0.03, y - 0.08, 0.10), (x + d, y - 0.15, 0.08),
                  (x + d * 1.8, y - 0.11, 0.09)], 0.013, c, 5)
            for x, d, c in ((-0.12, -0.05, 'rojo'), (-0.05, 0.03, 'amarillo'), (0.02, 0.07, 'azul'))
        ])


def camara():
    """Apunta al sureste, que es donde está la acción."""
    y = 1.02
    cuerpo = unir(bloque(0.19, 0.18, 0.30, 'blanco', 0.035, 1, (0, -0.09, 0)),
                  caja(0.22, 0.03, 0.31, 'azul_guardia', 0.01, (0, 0.085, -0.01)),
                  disco(0.078, 0.05, 'tinta', 12, 0.01, (0, -0.005, 0.14)),
                  disco(0.045, 0.012, 'celeste', 10, 0, (0, -0.005, 0.186)).metal(0.9),
                  esfera(0.026, 'luz_roja', 6, (0.065, 0.055, 0.150)).brillar(1.0))
    return unir(disco(0.085, 0.03, 'acero_oscuro', 12, en=(0, y, 0)),
                tubo([(0, y, 0.02), (0, y, 0.09), (0, y - 0.03, 0.14)], 0.026, 'acero_oscuro', 6),
                cuerpo.girar('x', 4).girar('y', 35).mover(0.03, y, 0.17))


def sirena():
    y = 0.98
    return unir(
        caja(0.30, 0.10, 0.20, 'tinta', 0.02, (0, y - 0.05, 0.10)),
        torno([(0.105, 0), (0.105, 0.07), (0.085, 0.13), (0, 0.17)], 'luz_roja', 12, (0, y + 0.05, 0.11)).brillar(0.6),
        [caja(0.02, 0.10, 0.22, 'tinta', 0, (s * 0.115, y + 0.04, 0.11)) for s in (-1, 1)],
        torno([(0.04, 0), (0.045, 0.10), (0.13, 0.20), (0.135, 0.215), (0.0, 0.14)], 'acero',
              12).girar('x', 100).mover(0, y - 0.16, 0.02).metal(0.4))


def ventilador():
    """Mueve el aire caliente de un lado al otro."""
    y = 0.93
    aspas = alrededor_z([calco([(0.03, 0.0), (0.05, 0.17), (-0.04, 0.19), (-0.11, 0.12), (-0.03, 0.0)], 'agua', 0.125)] * 3, 0, y)
    jaula = [
        aro(0.235, 0.020, 'blanco', 18, 6).girar('x', 90).mover(0, y, 0.12),
        aro(0.13, 0.010, 'blanco', 14, 4).girar('x', 90).mover(0, y, 0.165)
    ]
    jaula += [
        tubo([(0.23 * math.cos(t), y + 0.23 * math.sin(t), 0.13), (0.12 * math.cos(t), y + 0.12 * math.sin(t), 0.165),
              (0, y, 0.17)], 0.008, 'blanco', 4) for t in np.linspace(0, TAU, 8, endpoint=False)
    ]
    cintas = [
        tubo([(x, y - 0.23, 0.14), (x + 0.03, y - 0.33, 0.20), (x + 0.01, y - 0.44, 0.22)], 0.014, c, 4)
        for x, c in ((-0.05, 'rojo'), (0.06, 'mostaza'))
    ]
    return unir(disco(0.09, 0.09, 'gris_claro', 10, en=(0, y, 0)), disco(0.22, 0.01, 'agua_oscuro', 18, 0, (0, y, 0.10)), aspas,
                jaula, cintas, disco(0.045, 0.02, 'rojo', 10, 0.008, (0, y, 0.165)))


def alrededor_z(mallas, cx, cy):
    """Reparte las mallas en círculo sobre el muro; vienen dibujadas alrededor del origen."""
    return [m.girar('z', 360 * i / len(mallas)).mover(cx, cy, 0) for i, m in enumerate(mallas)]


def toalla(a='rosado', b='blanco'):
    y = 1.12
    trapo = tela(0.42, 0.62, lambda u, v: b if int(v * 6) in (1, 4) else a, 1.5, 0.025, (8, 6), (0.0, y + 0.01, 0.045))
    return unir([cilindro(0.028, 0.10, 'acero_oscuro', 6, 0).girar('x', 90).mover(s * 0.27, y, 0) for s in (-1, 1)],
                tubo([(-0.31, y, 0.085), (0.31, y, 0.085)], 0.020, 'acero', 6).metal(0.6), trapo)


def repisa_radio():
    """Radio de pilas, pocillo de tinto y un cactus que tampoco sale nunca."""
    y = 0.62
    radio = unir(
        bloque(0.36, 0.23, 0.13, 'rojo', 0.03, 1, (-0.12, y, 0.10)), disco(0.082, 0.01, 'tinta', 14, 0,
                                                                           (-0.20, y + 0.115, 0.162)),
        disco(0.055, 0.012, 'gris_claro', 12, 0, (-0.20, y + 0.115, 0.164)),
        calco(rect(0.13, 0.05, -0.035, y + 0.16), 'luz_calida', 0.168).brillar(0.7),
        [disco(0.022, 0.02, 'crema', 8, 0, (-0.07 + d, y + 0.07, 0.160)) for d in (0, 0.07)],
        tubo([(0.02, y + 0.21, 0.07), (0.17, y + 0.55, 0.05)], 0.010, 'acero_claro', 5).metal(0.8),
        esfera(0.018, 'acero_claro', 6, (0.17, y + 0.55, 0.05)),
        tubo([(-0.25, y + 0.21, 0.10), (-0.22, y + 0.27, 0.10), (-0.02, y + 0.27, 0.10), (0.01, y + 0.21, 0.10)], 0.012, 'tinta',
             5))
    return unir(caja(0.80, 0.045, 0.21, 'madera', 0.012, (0, y - 0.045, 0.105)),
                [caja(0.04, 0.12, 0.15, 'madera_oscura', 0.01, (s * 0.28, y - 0.165, 0.075)) for s in (-1, 1)], radio,
                cilindro(0.045, 0.085, 'crema', 10, 0.008, 0.052, (0.17, y, 0.13)),
                aro(0.026, 0.009, 'crema', 8, 5).girar('x', 90).mover(0.225, y + 0.045, 0.13),
                cilindro(0.045, 0.075, 'naranja', 10, 0.006, 0.055, (0.32, y, 0.10)),
                capsula(0.040, 0.17, 'verde', 8, (0.32, y + 0.06, 0.10)), esfera(0.022, 'rosado', 6, (0.32, y + 0.24, 0.10)))


def bandera():
    """La del Patio 4: verde agua, crema y mostaza, con su sol."""
    y = 1.16
    trapo = tela(0.64, 0.80, lambda u, v: 'agua' if v < 0.34 else 'crema'
                 if v < 0.67 else 'mostaza', 1.5, 0.02, (9, 6), (0, y, 0.03))
    return unir(tubo([(-0.38, y, 0.06), (0.38, y, 0.06)], 0.022, 'madera_oscura', 6),
                [esfera(0.036, 'mostaza', 8, (s * 0.39, y, 0.06)) for s in (-1, 1)], trapo,
                calco(circulo(0.092, 12, 0, y - 0.40), 'rojo', 0.092), [
                    calco([(x * k, y - 0.40 + b * k)
                           for x, b in ((-0.028, 0.11), (0.028, 0.11),
                                        (0, 0.17))], 'rojo', 0.092).girar('z', 45 * i, (0, y - 0.40, 0)) for k in (1, )
                    for i in range(8)
                ])


def espejo():
    """Le falta la esquina, y a quien se mira también."""
    y = 0.96
    luna = [(-0.17, y - 0.23), (0.17, y - 0.23), (0.17, y + 0.12), (0.06, y + 0.23), (-0.17, y + 0.23)]
    return unir(caja(0.42, 0.54, 0.03, 'agua_oscuro', 0.012, (0, y - 0.27, 0.015)), calco(rect(0.34, 0.46, 0, y), 'tinta', 0.032),
                calco(luna, 'celeste', 0.034).degradado('celeste', aclarar('celeste', 0.6)).metal(0.9), [
                    calco([(a + d, y - 0.20), (a + d + 0.05, y - 0.20), (a + d + 0.17, y + 0.18),
                           (a + d + 0.12, y + 0.18)], 'blanco', 0.036) for a, d in ((-0.13, 0.0), (-0.04, 0.0))
                ], [
                    trazo(t, 0.012, 'tinta', 0.038)
                    for t in ([(0.08, y + 0.21), (-0.01, y + 0.06), (-0.06, y - 0.12)], [(-0.01, y + 0.06), (0.17, y - 0.04)])
                ])


def siluetas():
    """Tablero de herramientas del taller: el serrucho anda perdido."""
    y = 0.80
    z = 0.034
    martillo = unir(
        calco(rect(0.045, 0.34, -0.32, y - 0.04), 'tinta', z),
        calco([(-0.42, y + 0.10), (-0.24, y + 0.10), (-0.20, y + 0.17), (-0.24, y + 0.19), (-0.42, y + 0.19)], 'tinta', z))
    llave = unir(calco(rect(0.055, 0.28, -0.08, y - 0.03), 'tinta', z),
                 trazo(circulo(0.055, 8, -0.08, y + 0.17, 130, 280), 0.035, 'tinta', z),
                 trazo(circulo(0.045, 10, -0.08, y - 0.20), 0.035, 'tinta', z, True))
    dientes = [(0.26 - k * 0.03, -0.075 + (0.028 if k % 2 else 0)) for k in range(12)]
    serrucho = girado(
        unir(calco([(-0.08, 0.06), (0.27, -0.02)] + dientes, 'crema', z),
             calco([(-0.22, -0.09), (-0.07, -0.09), (-0.07, 0.08), (-0.20, 0.10)], 'crema', z, [circulo(0.034, 6, -0.145, 0)])),
        -62).mover(0.27, y - 0.02, 0)
    return unir(caja(0.98, 0.66, 0.03, 'madera_clara', 0.012, (0, y - 0.33, 0.015)), martillo, llave, serrucho,
                letras('?', 0.17, 'rojo', (0.31, y - 0.12, z + 0.003)),
                [disco(0.018, 0.035, 'acero', 6, 0, (x, y + 0.24, 0.03)).metal(0.6) for x in (-0.32, -0.08, 0.27)],
                [disco(0.012, 0.01, 'madera_oscura', 5, 0, (x, y + b, 0.026)) for x in (-0.45, 0.45) for b in (-0.29, 0.29)])


def ollas():
    """Riel de la cocina: sartén, olla y cucharón."""
    y = 1.14
    ganchos = [tubo([(x, y + 0.02, 0.06), (x, y - 0.05, 0.085)], 0.010, 'tinta', 4) for x in (-0.32, 0.03, 0.34)]
    sarten = unir(caja(0.045, 0.20, 0.025, 'tinta', 0.008, (-0.32, y - 0.22, 0.07)),
                  disco(0.145, 0.05, 'carbon', 16, 0.012, (-0.32, y - 0.34, 0.04)),
                  disco(0.115, 0.012, 'gris_oscuro', 16, 0, (-0.32, y - 0.34, 0.082)).metal(0.5))
    olla = unir(caja(0.17, 0.045, 0.04, 'tinta', 0.01, (0.03, y - 0.09, 0.06)),
                disco(0.135, 0.11, 'cobre', 16, 0.02, (0.03, y - 0.22, 0.02)).metal(0.8),
                disco(0.10, 0.012, mezclar('cobre', 'blanco', 0.25), 14, 0, (0.03, y - 0.22, 0.124)).metal(0.8))
    cucharon = unir(
        caja(0.032, 0.30, 0.02, 'acero_claro', 0.006, (0.34, y - 0.33, 0.07)).metal(0.7),
        elipsoide(0.068, 0.068, 0.045, 'acero_claro', 10, (0.34, y - 0.37, 0.07)).metal(0.7))
    return unir(tubo([(-0.46, y, 0.05), (0.46, y, 0.05)], 0.020, 'acero', 6).metal(0.6), ganchos, sarten, olla, cucharon)


def tendedero():
    """Camisa de rayas, calzoncillos de corazones y una media viuda."""
    y = 1.16
    cuerda = [(-0.72, y, 0.05), (-0.36, y - 0.045, 0.07), (0, y - 0.06, 0.07), (0.36, y - 0.045, 0.07), (0.72, y, 0.05)]
    camisa = [(-0.62, 0.0), (-0.52, 0.02), (-0.42, -0.02), (-0.32, 0.02), (-0.22, 0.0), (-0.12, -0.17), (-0.22, -0.23),
              (-0.26, -0.17), (-0.26, -0.54), (-0.58, -0.54), (-0.58, -0.17), (-0.62, -0.23), (-0.72, -0.17)]
    calzon = [(-0.02, 0.0), (0.36, 0.0), (0.40, -0.32), (0.20, -0.33), (0.17, -0.19), (0.14, -0.33), (-0.06, -0.32)]
    media = [(0.50, 0.0), (0.62, 0.0), (0.62, -0.26), (0.70, -0.30), (0.70, -0.38), (0.55, -0.38), (0.50, -0.32)]

    def prenda(contorno, color, dy):
        return extruir([(a, b + y + dy) for a, b in contorno], 0.03, color, bisel=0.006, en=(0, 0, 0.075))
    rayas = [calco(rect(0.32, 0.055, -0.42, y - 0.17 - k * 0.12), 'carbon', 0.092) for k in range(4)]
    corazones = [
        calco(corazon(0.085, a, y + b, 10), 'rojo', 0.092)
        for a, b in ((0.03, -0.13), (0.17, -0.12), (0.30, -0.15), (0.05, -0.27), (0.29, -0.28))
    ]
    pinzas = [
        caja(0.03, 0.08, 0.06, c, 0.006, (x, y - 0.075, 0.075))
        for x, c in ((-0.52, 'rojo'), (-0.32, 'azul'), (0.03, 'amarillo'), (0.31, 'rojo'), (0.56, 'verde'))
    ]
    return unir(tubo(cuerda, 0.012, 'crema', 5), [disco(0.03, 0.06, 'acero_oscuro', 8, 0, (s * 0.72, y, 0)) for s in (-1, 1)],
                prenda(camisa, 'blanco', -0.05), rayas, prenda(calzon, 'crema', -0.06), corazones,
                prenda(media, 'mostaza', -0.03), calco(rect(0.12, 0.04, 0.56, y - 0.10), 'rojo', 0.092), pinzas)


def dardos():
    """Con más huecos afuera que adentro."""
    y = 0.84
    anillos = [disco(0.29, 0.05, 'madera_oscura', 20, 0.012, (0, y, 0))]
    anillos += [
        calco(circulo(r, 18, 0, y), c, 0.050 + i * 0.003)
        for i, (r, c) in enumerate(((0.255, 'crema'), (0.195, 'verde_oscuro'), (0.135, 'crema'), (0.075, 'rojo')))
    ]
    dardo = unir(tubo([(0, 0, 0), (0, 0.05, 0.14)], 0.014, 'acero_claro', 5),
                 caja(0.075, 0.012, 0.07, 'mostaza', 0, (0, 0.055, 0.155)),
                 caja(0.012, 0.075, 0.07, 'mostaza', 0, (0, 0.02, 0.155)))
    return unir(anillos, dardo.mover(-0.11, y + 0.08, 0.05), dardo.mover(0.06, y - 0.12, 0.05), dardo.mover(0.35, y + 0.23, 0.0),
                [
                    calco(circulo(0.013, 5, a, y + b), 'carbon', 0.008)
                    for a, b in ((0.34, -0.10), (-0.35, 0.16), (0.31, 0.02), (-0.33, -0.15), (0.22, 0.29))
                ])


def buzon_quejas():
    """No tiene fondo: las quejas caen a la caneca."""
    y = 0.66
    return unir(caja(0.52, 0.44, 0.17, 'azul', 0.025, (0, y, 0.085)),
                caja(0.58, 0.05, 0.22, 'azul_guardia', 0.015, (0, y + 0.43, 0.105)),
                calco(rect(0.30, 0.045, 0, y + 0.34), 'tinta', 0.173), calco(rect(0.44, 0.13, 0, y + 0.18), 'crema', 0.173),
                letras('QUEJAS', 0.062, 'tinta', (0, y + 0.15, 0.176)),
                girado(caja(0.15, 0.13, 0.01, 'blanco', 0, (0.05, y + 0.34, 0.15)), 8, 0.05, y + 0.36), [
                    girado(caja(0.14, 0.18, 0.01, 'blanco', 0, (x, y - d, 0.09)), g, x, y - d)
                    for x, d, g in ((-0.13, 0.14, 12), (0.06, 0.22, -18), (0.17, 0.11, 25))
                ])


# ---------------------------------------------------------------- de piso

def _gastada(puntos, ancho, color, semilla, cerrado=False, tramo=0.55):
    """Línea pintada en el cemento, con pedazos que ya se borraron."""
    azar = np.random.default_rng(semilla)
    p = [np.array(q, dtype=float) for q in puntos] + ([np.array(puntos[0], dtype=float)] if cerrado else [])
    piezas, corrida = [], [p[0]]
    for a, b in zip(p, p[1:]):
        partes = max(1, round(np.linalg.norm(b - a) / tramo))
        for k in range(1, partes + 1):
            q = a + (b - a) * k / partes
            if azar.random() < 0.10:
                if len(corrida) > 1:
                    piezas.append(trazo(corrida, ancho, color))
                corrida = [a + (b - a) * (k - azar.uniform(0.35, 0.7)) / partes if partes > 1 else q, q]
            else:
                corrida.append(q)
    piezas.append(trazo(corrida, ancho, color))
    return unir([m for m in piezas if len(m)])


def cancha_futbol(largo=15.6, ancho=6.2):
    """La cancha del patio, pintada a brocha: 15.6 por 6.2."""
    x, y, g, c = largo / 2, ancho / 2, 0.095, 'blanco'
    piezas = [
        _gastada(rect(largo, ancho), g, c, 3, True),
        _gastada([(0, -y), (0, y)], g, c, 4),
        _gastada(circulo(1.15, 28), g, c, 8, True),
        calco(circulo(0.12, 10), c)
    ]
    for s in (-1, 1):
        piezas += [_gastada([(s * x, -1.75), (s * (x - 2.1), -1.75), (s * (x - 2.1), 1.75), (s * x, 1.75)], g, c, 5 + s),
                   _gastada([(s * x, -0.85), (s * (x - 0.8), -0.85), (s * (x - 0.8), 0.85), (s * x, 0.85)], g * 0.85, c, 12 + s),
                   calco(circulo(0.08, 8, s * (x - 1.45), 0), c),
                   _gastada(circulo(0.85, 8, s * (x - 1.45), 0, (180 if s > 0 else 0) - 48, 96), g, c, 20 + s)]
    return al_piso(unir(piezas).pintar(mezclar('blanco', 'concreto_claro', 0.18)), 0.008)


def cancha_basquet():
    """Media cancha contra el muro norte; el aro está pintado ahí."""
    c, g = 'mostaza', 0.095
    piezas = [
        _gastada([(-3.2, 0), (-3.2, -4.6), (3.2, -4.6), (3.2, 0)], g, c, 31),
        _gastada([(-1.0, 0), (-1.0, -2.5), (1.0, -2.5), (1.0, 0)], g, c, 32),
        _gastada(circulo(1.0, 14, 0, -2.5, 180, 180), g, c, 33),
        _gastada([(-2.6, 0), (-2.6, -1.1)] + circulo(2.6, 18, 0, -1.1, 180, 180) + [(2.6, 0)], g, c, 34),
        _gastada(circulo(1.0, 10, 0, -4.6, 0, 180), g, c, 35),
        calco(rect(1.86, 2.36, 0, -1.25), mezclar('rojo', 'concreto', 0.55), 0.010)
    ]
    return al_piso(unir(piezas), 0.0085)


def rayuela():
    """La golosa: del 1 al cielo."""
    casillas = [(0, 0, '1'), (0, 1, '2'), (-0.5, 2, '3'), (0.5, 2, '4'), (0, 3, '5'), (-0.5, 4, '6'), (0.5, 4, '7')]
    colores = ('rojo', 'azul', 'mostaza', 'verde_oscuro', 'morado', 'azul', 'rojo')
    k, piezas = 0.46, []
    for (x, y, n), color in zip(casillas, colores):
        piezas += [
            trazo(rect(k * 0.94, k * 0.94, x * k, y * k), 0.05, color, cerrado=True),
            letras(n, 0.20, color, (x * k, y * k - 0.10, PAPEL))
        ]
    cielo = [(-k, 4.5 * k), (k, 4.5 * k)] + circulo(k, 10, 0, 4.5 * k, 0, 180)[1:-1]
    piezas += [trazo(cielo, 0.05, 'blanco', cerrado=True), letras('CIELO', 0.13, 'blanco', (0, 4.72 * k, PAPEL))]
    return al_piso(unir(piezas).mover(0, -2.6 * k, 0), 0.011)


def huellas():
    """Dónde pararse para el conteo."""
    pie = [(-0.045, -0.13), (0.045, -0.13), (0.055, -0.03), (0.065, 0.10), (0.03, 0.15), (-0.03, 0.14), (-0.055, 0.06),
           (-0.05, -0.03)]
    return al_piso(
        unir(trazo(circulo(0.36, 18), 0.055, 'mostaza', cerrado=True),
             [calco([(s * a + s * 0.095, b) for a, b in pie], 'mostaza') for s in (-1, 1)]), 0.009)


def numero_piso(n):
    """El número de las celdas del sur, pintado con plantilla frente a la puerta."""
    return al_piso(unir(calco(circulo(0.30, 20), 'agua_oscuro'), trazo(circulo(0.25, 20), 0.028, 'crema', 0.0125, True),
                        letras(str(n), 0.30, 'crema', (0, -0.15, 0.013))), 0.009)


def linea_fila():
    """Raya amarilla y «espere su turno»."""
    return al_piso(unir(_gastada([(-1.9, -0.13), (1.9, -0.13)], 0.10, 'mostaza', 44, tramo=0.4),
                        letras('ESPERE SU TURNO', 0.18, 'rojo_oscuro', (0, 0.0, PAPEL))), 0.009)


def charco(semilla=1):
    """Agua con el cielo metido adentro."""
    r = 0.36 + 0.05 * (semilla % 2)
    borde = ovalo_roto(r, 18, 0.10, semilla, alto=r * 0.72)
    return al_piso(
        unir(calco(borde, mezclar('celeste', 'concreto_oscuro', 0.42)),
             calco([(a * 0.86 + 0.01, b * 0.84 + 0.012) for a, b in borde], mezclar('celeste', 'concreto_claro', 0.12), 0.013),
             calco(ovalo_roto(0.10, 8, 0.2, semilla + 3, -0.10, 0.07, 0.045), 'blanco', 0.014),
             calco(circulo(0.05, 8, r + 0.12, -0.12, alto=0.035), mezclar('celeste', 'concreto_oscuro', 0.42))), 0.012).metal(0.8)


def aceite():
    borde = ovalo_roto(0.32, 16, 0.13, 41, alto=0.24)
    gotas = [
        calco(circulo(r, 8, a, b, alto=r * 0.8), mezclar('carbon', 'concreto_oscuro', 0.25))
        for r, a, b in ((0.055, 0.36, 0.12), (0.035, 0.44, 0.03), (0.045, -0.33, -0.16))
    ]
    return al_piso(
        unir(calco(borde, mezclar('carbon', 'concreto_oscuro', 0.55)),
             calco([(a * 0.90, b * 0.88) for a, b in borde], mezclar('carbon', 'concreto_oscuro', 0.15), 0.0125), gotas,
             trazo(circulo(0.15, 8, -0.05, 0.02, 100, 130, alto=0.10), 0.03, 'morado', 0.013),
             trazo(circulo(0.11, 8, -0.05, 0.02, 100, 130, alto=0.07), 0.025, 'agua', 0.0135)), 0.012).metal(0.5)


def tapete(tipo='rayas'):
    """Tapete tejido, de rayas y con flecos; o el redondo de trapos."""
    if tipo == 'redondo':
        colores = ('rojo', 'mostaza', 'agua', 'crema', 'rojo_oscuro', 'mostaza')
        return al_piso(unir([calco(circulo(0.70 - i * 0.115, 22), c, PAPEL + i * 0.0015) for i, c in enumerate(colores)]), 0.014)
    franjas = ('rojo_oscuro', 'mostaza', 'agua', 'crema', 'rojo', 'crema', 'agua', 'mostaza', 'rojo_oscuro')
    a = 1.5 / len(franjas)
    piezas = [calco(rect(a, 0.86, -0.75 + a * (i + 0.5), 0), c) for i, c in enumerate(franjas)]
    piezas += [calco(estrella(0.10, 4, x, y, 0.5), 'crema', 0.0135) for x in (-0.60, 0.60) for y in (-0.24, 0, 0.24)]
    piezas += [calco(rect(0.09, 0.03, s * 0.79, -0.38 + k * 0.127), 'crema') for s in (-1, 1) for k in range(7)]
    return al_piso(unir(piezas), 0.014)


def desague():
    ranuras = [calco(rect(0.030, 0.30 * math.cos(x * 5), x, 0), 'tinta', 0.0145) for x in (-0.14, -0.07, 0, 0.07, 0.14)]
    return al_piso(unir(calco(circulo(0.27, 16), 'concreto_oscuro'), calco(circulo(0.225, 16), 'acero_oscuro', 0.0135), ranuras),
                   0.010)


def hojas(semilla=1):
    """Hojas secas que trae el viento."""
    azar = np.random.default_rng(semilla + 90)
    contorno = [(0, -0.11), (0.062, -0.03), (0.05, 0.06), (0, 0.125), (-0.05, 0.06), (-0.062, -0.03)]
    piezas = []
    for i in range(8):
        x, y = -0.33 + (i % 3) * 0.33 + azar.uniform(-0.12, 0.12), -0.30 + (i // 3) * 0.30 + azar.uniform(-0.12, 0.12)
        color = ('mostaza', 'naranja', 'oxido', 'pasto_seco')[i % 4]
        piezas.append(
            girado(
                unir(calco(contorno, color, PAPEL + i * 0.0006),
                     trazo([(0, -0.155), (0, 0.08)], 0.016, 'madera_oscura', PAPEL + i * 0.0006 + 0.0003)),
                azar.uniform(0, 360)).mover(x, y, 0))
    return al_piso(unir(piezas), 0.016)


def periodico():
    """El titular: «SE FUGÓ OTRO»."""
    def hoja(cx, z):
        return unir(calco(rect(0.36, 0.52, cx, 0), 'hueso',
                          z), [calco(rect(0.13, 0.018, cx - 0.08, -0.02 - k * 0.045), 'gris', z + 0.001) for k in range(5)],
                    [calco(rect(0.13, 0.018, cx + 0.08, -0.02 - k * 0.045), 'gris', z + 0.001) for k in range(5)])

    return al_piso(
        girado(
            unir(hoja(-0.185, 0.012), girado(hoja(0.185, 0.0125), -4), letras('SE FUGÓ', 0.052, 'tinta', (-0.185, 0.19, 0.0142)),
                 letras('OTRO', 0.075, 'tinta', (-0.185, 0.085, 0.0142)),
                 calco(rect(0.26, 0.16, 0.19, 0.14), 'gris_oscuro', 0.0142),
                 calco(circulo(0.045, 8, 0.19, 0.15), 'gris_claro', 0.0150), calco(rect(0.04, 0.52, 0, 0), 'arena', 0.0138)), 14),
        0.014)


# ---------------------------------------------------------------- de afuera: monte

def _tronco(alto, abajo, arriba, curva=0.1, color='madera_oscura', lados=8):
    perfil = [(abajo * 1.5, -0.02), (abajo, alto * 0.12), ((abajo + arriba) / 2, alto * 0.55), (arriba, alto), (0, alto)]
    return torno(perfil, color, lados).deformar(lambda x, y, z: (x + curva * np.sin(y / alto * 2.4), y, z)).degradado(
        color, aclarar(color, 0.12))


def arbol(frutas=None, semilla=1):
    """Árbol de copa redonda; con `frutas` es un mango."""
    hojas_abajo, hojas_arriba = (('verde_oscuro', 'verde') if frutas else ('pasto_oscuro', mezclar('pasto', 'amarillo', 0.12)))
    copa = follaje([(0.80, 0.10, 1.95, 0), (0.62, -0.62, 1.70, 0.15), (0.62, 0.72, 1.62, 0.20), (0.55, 0.15, 1.55, 0.62),
                    (0.52, -0.10, 2.42, -0.10), (0.50, 0.25, 1.65, -0.60)], hojas_abajo, hojas_arriba, 10, 0.08, semilla)
    piezas = [
        _tronco(1.7, 0.15, 0.11, 0.12),
        tubo([(0.08, 0.95, 0), (0.36, 1.25, 0.10), (0.60, 1.5, 0.15)], 0.06, 'madera_oscura', 6), copa
    ]
    if frutas:
        piezas += [
            elipsoide(0.085, 0.115, 0.085, frutas, 7, q)
            for q in ((0.55, 1.22, 0.78), (-0.35, 1.30, 0.72), (0.15, 1.12, 1.08), (1.22, 1.35, 0.45), (0.95, 1.9, 0.55),
                      (-0.15, 2.0, 0.72), (0.45, 2.45, 0.35), (1.08, 1.35, -0.25))
        ]
    return unir(piezas)


def palma():
    """Palma de cera en miniatura, siempre peinada por el viento."""
    alto = 3.1
    tronco = torno([(0.17, -0.02), (0.11, 0.25), (0.085, 1.8), (0.075, alto), (0, alto)], 'concreto_claro', 8)
    tronco = unir(tronco, [
        torno([(0.105 - i * 0.004, 0), (0.105 - i * 0.004, 0.05)], 'concreto_oscuro', 8, (0, 0.4 + i * 0.42, 0)) for i in range(6)
    ])
    tronco = tronco.deformar(lambda x, y, z: (x + 0.10 * (y / alto) ** 2 * 3, y, z))
    hojas_ = []
    for i in range(9):
        largo, caida = 1.15 + 0.12 * (i % 3), 0.75 + 0.25 * (i % 2)
        filo = [(0.02, 0.03)] + [(t * largo, 0.05 + 0.17 * math.sin(math.pi * min(1, t * 1.05) ** 0.7))
                                 for t in (0.2, 0.42, 0.64, 0.84)] + [(largo, 0.0)]
        filo += [(a, -b) for a, b in reversed(filo[:-1])]
        hoja = extruir(filo, 0.03, 'pasto_oscuro').girar('x', 90).subdividir(0.45)
        hoja = hoja.deformar(lambda x, y, z, c=caida, l=largo: (x * (1 - 0.18 * (x / l) ** 2), y + 0.42 * x - c *
                                                                (x / l) ** 2 * l - np.abs(z) * 0.35, z))
        hojas_.append(hoja.degradado('verde_oscuro', 'pasto' if i % 2 else 'pasto_oscuro', -0.45, 0.2).girar('y', i * 40 + 11))
    cocos = [esfera(0.085, 'madera_oscura', 8, (0.10 * math.sin(t), -0.06, 0.10 * math.cos(t))) for t in (0.4, 2.0, 3.6, 5.2)]
    return unir(tronco, unir(hojas_, cocos, esfera(0.09, 'pasto', 8)).mover(0.30, alto, 0))


def arbusto(flor=None):
    mata = follaje([(0.34, 0, 0.22, 0), (0.26, -0.32, 0.15, 0.08), (0.27, 0.32, 0.16, 0.05), (0.22, 0.08, 0.14, 0.28)],
                   'verde_oscuro', 'pasto', 9, 0.06, 3)
    if not flor:
        return mata
    return unir(mata, [
        esfera(0.055, flor, 6, q) for q in ((0.05, 0.50, 0.12), (-0.30, 0.34, 0.20), (0.33, 0.36, 0.16), (0.12, 0.28, 0.46),
                                            (-0.10, 0.36, 0.33), (0.44, 0.20, 0.22), (0.22, 0.48, -0.05))
    ])


def matorral():
    """Maleza alta: hojas en punta."""
    azar = np.random.default_rng(5)
    piezas = []
    for i in range(13):
        h, r = azar.uniform(0.28, 0.62), azar.uniform(0.04, 0.26)
        hoja = cilindro(0.045, h, 'pasto', 4, 0, 0.0).deformar(lambda x, y, z, h=h: (x + 0.30 * (y / h) ** 2 * h, y, z))
        piezas.append(
            hoja.degradado('pasto_oscuro', 'pasto_seco' if i % 3 == 0 else 'pasto', 0, h).mover(r).girar('y', i * 360 / 13 * 2.4))
    return unir(piezas)


def piedras():
    def piedra(r, x, z, s):
        return elipsoide(r, r * 0.72, r * 0.86, 'concreto', 9, (0, r * 0.42, 0)).deformar(lambda a, b, c: (a * (1 + 0.14 * np.sin(
            9 * c + s)), b * (1 + 0.10 * np.sin(8 * a + s)), c * (1 + 0.12 * np.sin(7 * b + s)))).degradado(
                'concreto_oscuro', 'concreto_claro').girar('y', s * 50).mover(x, 0, z)
    return unir(piedra(0.42, 0, 0, 1), piedra(0.26, 0.50, 0.18, 2), piedra(0.18, -0.36, 0.34, 3),
                elipsoide(0.16, 0.05, 0.14, 'pasto', 8, (0.02, 0.45, -0.02)))


# ---------------------------------------------------------------- de afuera: el barrio en la ladera

NIVEL = 1.15            # lo que sube la ladera de una fila de casas a la siguiente


def _terreno(nivel, ancho=3.7, fondo=3.5):
    """La terraza de una casa: muro de contención al frente y talud de pasto a los lados y atrás."""
    if nivel == 0:
        return caja(3.3, 0.05, 1.0, 'concreto', 0.02, (0, 0, 1.2))
    h, zf = nivel * NIVEL, fondo / 2
    azar = np.random.default_rng(nivel)

    def talud(x, y, z):
        k = 1 - y / h
        return x + np.sign(x) * 0.75 * k, y, z - 0.75 * k * (z < 0)

    piezas = [
        caja(ancho, h - 0.03, fondo, 'pasto', 0).deformar(talud),
        caja(ancho, 0.08, fondo, 'pasto', 0.03, (0, h - 0.08, 0)),
        caja(ancho + 0.02, h - 0.10, 0.12, 'concreto_oscuro', 0.02, (0, 0, zf))
    ]
    filas = int((h - 0.12) / 0.33)
    for fila in range(filas):
        for k in range(6):
            x0 = max(-ancho / 2 + 0.02, -ancho / 2 - 0.30 + k * 0.72 + (0.36 if fila % 2 else 0))
            x1 = min(ancho / 2 - 0.02, -ancho / 2 + 0.38 + k * 0.72 + (0.36 if fila % 2 else 0))
            if x1 - x0 > 0.1:
                piezas.append(
                    calco(rect(x1 - x0, 0.28, (x0 + x1) / 2, 0.20 + fila * 0.33),
                          mezclar('concreto', 'concreto_claro', azar.uniform(-0.5, 1)), zf + 0.075))
    return unir(piezas)


def _panel(ancho, alto, color, z=0.0, y=0.0, orilla=0.28):
    """Pared plana con vértices lejos de las esquinas: así la sombra de contacto se queda en la orilla y no oscurece todo."""
    xs = (-ancho / 2, -ancho / 2 + orilla, ancho / 2 - orilla, ancho / 2)
    ys = (y, y + orilla, y + alto - orilla, y + alto) if alto > orilla * 3 else (y, y + alto)
    t = []
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            t += [((x0, y0, z), (x1, y0, z), (x1, y1, z)), ((x0, y0, z), (x1, y1, z), (x0, y1, z))]
    return Malla(np.array(t), a_rgb(color))


def _cuarto(ancho, alto, fondo, y, z=0.0, color='ladrillo', semilla=1):
    """Un piso de ladrillo a la vista, con columnas y vigas de concreto."""
    azar = np.random.default_rng(semilla)
    piezas = [
        _panel((ancho if i % 2 == 0 else fondo) - 0.27, alto - 0.13, color, (fondo if i % 2 == 0 else ancho) / 2)
        .girar('y', i * 90).mover(0, y, z) for i in range(4)
    ]
    piezas += [
        caja(ancho + 0.10, 0.13, fondo + 0.10, 'concreto', 0.02, (0, y + alto - 0.13, z))
    ]
    piezas += [
        caja(0.17, alto - 0.10, 0.17, 'concreto', 0, (sx * (ancho / 2 - 0.05), y, z + sz * (fondo / 2 - 0.05))) for sx in (-1, 1)
        for sz in (-1, 1)
    ]
    if color == 'ladrillo':
        for _ in range(9):         # ladrillos de otro horno
            tono = 'ladrillo_oscuro' if azar.random() < 0.6 else 'naranja'
            a, b = azar.uniform(-0.40, 0.40), azar.uniform(0.08, 0.82)
            lado = calco(rect(0.24, 0.085), mezclar('ladrillo', tono, 0.55), 0.006)
            piezas.append(lado.mover(a * ancho, y + b * alto, z + fondo / 2))
            piezas.append(lado.girar('y', 90).mover(ancho / 2, y + (0.9 - b) * alto, z - a * fondo))
            piezas.append(lado.girar('y', -90).mover(-ancho / 2, y + (0.9 - b) * alto, z + a * fondo))
    return unir(piezas)


def _hueco(ancho, alto, prendida, marco_='blanco'):
    """Ventana de casa, con reja y repisa. Centro en el origen, contra z = 0."""
    vidrio = calco(rect(ancho, alto), 'luz_calida', 0.02).brillar(0.9) if prendida else calco(
        rect(ancho, alto), 'agua_oscuro', 0.02).metal(0.6)
    return unir(vidrio, trazo(rect(ancho, alto), 0.055, marco_, 0.03, True),
                [calco(rect(0.022, alto, x * ancho, 0), marco_, 0.032) for x in (-0.25, 0, 0.25)],
                caja(ancho + 0.14, 0.05, 0.10, 'concreto_claro', 0.01, (0, -alto / 2 - 0.05, 0.05)))


def _puerta(color, x, y, z):
    return unir(caja(0.54, 1.08, 0.06, color, 0.02, (x, y, z)),
                calco(rect(0.20, 0.24, x, y + 0.82), 'luz_calida', z + 0.036).brillar(0.7),
                esfera(0.035, 'mostaza', 6, (x + 0.18, y + 0.50, z + 0.05)))


def _teja_zinc(ancho, fondo, color='acero', semilla=1):
    """Lámina ondulada con piedras y una llanta para que no se la lleve el viento."""
    n = 26
    onda = [(-ancho / 2 + ancho * i / n, 0.035 * (1 if i % 2 else -1)) for i in range(n + 1)]
    lamina = extruir(onda + [(a, b - 0.03) for a, b in reversed(onda)], fondo, color)
    remiendo_ = extruir([(a * 0.27 + 0.55, b + 0.02) for a, b in onda[::3]] + [(a * 0.27 + 0.55, b - 0.02)
                                                                               for a, b in reversed(onda[::3])], fondo * 0.55,
                        'oxido', en=(0, 0, fondo * 0.12))
    encima = [
        elipsoide(0.13, 0.09, 0.11, 'concreto', 7, (x, 0.09, z))
        for x, z in ((-ancho * 0.36, fondo * 0.3), (-ancho * 0.05, -fondo * 0.25), (ancho * 0.38, -fondo * 0.3))
    ]
    return unir(lamina.metal(0.3), remiendo_, encima, aro(0.19, 0.075, 'tinta', 12, 6, (-ancho * 0.18, 0.10, fondo * 0.14)))


def _tanque(color='azul'):
    """Tanque de agua plástico sobre la plancha."""
    return unir(
        torno([(0, 0), (0.30, 0),
               (0.33, 0.10), (0.31, 0.22), (0.33, 0.25), (0.31, 0.40), (0.33, 0.43), (0.30, 0.55), (0.14, 0.66), (0.14, 0.72),
               (0, 0.73)], color, 12), [caja(0.16, 0.10, 0.62, 'concreto', 0, (x, -0.10, 0)) for x in (-0.2, 0.2)])


def _varillas(ancho, fondo, y, z=0.0):
    """La esperanza: las varillas del piso que algún día se va a hacer."""
    return unir([
        cilindro(0.017, 0.42 + 0.06 * ((i * 7) % 3), 'oxido', 4, 0,
                 en=(sx * (ancho / 2 - 0.05) + d, y, z + sz * (fondo / 2 - 0.05) + e))
        for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))) for d, e in ((-0.04, 0.03), (0.04, -0.03))
    ])


def _ropa(largo, y, z):
    """Cuerda de ropa en la azotea."""
    prendas = (('rojo', 0.26, 0.32), ('blanco', 0.34, 0.24), ('celeste', 0.20, 0.36), ('mostaza', 0.28, 0.28), ('rosado', 0.22,
                                                                                                                0.20))
    paso = largo / len(prendas)
    return unir(
        [cilindro(0.025, 0.72, 'madera_oscura', 5, 0, en=(s * largo / 2, y, z)) for s in (-1, 1)],
        tubo([(-largo / 2, y + 0.68, z), (0, y + 0.62, z), (largo / 2, y + 0.68, z)], 0.010, 'crema', 4),
        [caja(a, b, 0.025, c, 0, (-largo / 2 + paso * (i + 0.5), y + 0.63 - b, z)) for i, (c, a, b) in enumerate(prendas)])


def casa_zinc(nivel=0):
    """Un piso, techo de zinc y matas en la puerta."""
    y = nivel * NIVEL
    w, h, f = 2.9, 1.42, 2.4
    casa = unir(_cuarto(w, h, f, 0, -0.15, semilla=nivel + 1),
                _teja_zinc(w + 0.5, f + 0.55).girar('x', 7).mover(0, h + 0.20, -0.10), _puerta('verde', -0.55, 0, 1.08),
                _hueco(0.72, 0.58, True).mover(0.62, 0.82, 1.05),
                _hueco(0.62, 0.55, False).girar('y', 90).mover(w / 2, 0.80, -0.2),
                _hueco(0.62, 0.55, True).girar('y', -90).mover(-w / 2, 0.80, -0.2), [
                    unir(cilindro(0.09, 0.16, 'rojo', 8, 0, 0.11,
                                  (x, 0, 1.32)), follaje([(0.15, x, 0.27, 1.32)], 'verde_oscuro', 'pasto', 7, 0.05))
                    for x in (-1.10, 0.05)
                ])
    return unir(_terreno(nivel), casa.mover(0, y, 0))


def casa_terraza(nivel=0, fachada='rosado'):
    """Dos pisos: la fachada pintada y los lados en obra negra. Arriba, la ropa."""
    y = nivel * NIVEL
    w, h, f = 2.7, 1.38, 2.3
    frente = [
        _panel(w - 0.27, h - 0.53, fachada, 1.02, 0.40),
        _panel(w - 0.27, 0.40, mezclar(fachada, 'rojo_oscuro', 0.5), 1.02)
    ]
    casa = unir(_cuarto(w, h, f, 0, -0.15, semilla=nivel + 4), frente, _puerta('azul', 0.72, 0, 1.03),
                _hueco(0.80, 0.60, False).mover(-0.50, 0.78, 1.03), _cuarto(w, h, 1.5, h, -0.55, semilla=nivel + 6),
                _hueco(0.70, 0.60, True).mover(-0.60, h + 0.75, 0.20), _puerta('madera', 0.60, h, 0.21),
                caja(w + 0.08, 0.10, 0.72, 'concreto', 0.02, (0, h - 0.10, 0.62)),
                [caja(0.045, 0.46, 0.045, 'blanco', 0, (-1.28 + k * 0.32, h, 0.94)) for k in range(9)],
                caja(w, 0.05, 0.06, 'blanco', 0.01, (0, h + 0.44, 0.94)),
                _hueco(0.55, 0.50, True).girar('y', 90).mover(w / 2, h + 0.72, -0.55),
                _hueco(0.55, 0.50, True).girar('y', -90).mover(-w / 2, 0.80, -0.1), _ropa(2.2, h * 2, -0.35),
                _varillas(w, 1.5, h * 2, -0.55),
                _tanque('azul').mover(0.75, h * 2 + 0.10, -0.85))
    return unir(_terreno(nivel), casa.mover(0, y, 0))


def casa_tienda(nivel=0):
    """La tienda de la esquina: toldo de rayas, y un segundo piso que ya casi terminan."""
    y = nivel * NIVEL
    w, h, f = 2.8, 1.45, 2.3
    toldo = unir([
        caja(w / 7, 0.05, 0.56, 'rojo' if i % 2 else 'crema', 0, (-w / 2 + w / 7 * (i + 0.5), 0, 0.28)) for i in range(7)
    ]).girar('x', 24).mover(0, h - 0.18, 1.0)
    vitrina = unir(
        calco(rect(1.45, 0.72, 0, 0), 'luz_calida', 0.02).brillar(0.8), trazo(rect(1.45, 0.72), 0.06, 'agua_oscuro', 0.03, True),
        [
            caja(0.13, 0.20 + 0.06 * (i % 3), 0.05, c, 0, (-0.60 + i * 0.20, -0.34, 0.04))
            for i, c in enumerate(('rojo', 'verde', 'mostaza', 'azul', 'rosado', 'naranja', 'agua'))
        ])
    casa = unir(_cuarto(w, h, f, 0, -0.15, 'pared', nivel + 9), _panel(w - 0.27, 0.42, 'agua', 1.02),
                vitrina.mover(-0.42, 0.72, 1.02), _puerta('agua_oscuro', 0.85, 0, 1.03), toldo,
                caja(1.5, 0.30, 0.06, 'amarillo', 0.015, (-0.2, h + 0.08, 0.98)),
                letras('TIENDA', 0.19, 'rojo_oscuro', (-0.2, h + 0.135, 1.02)), _cuarto(w, 0.75, f, h, -0.15, semilla=nivel + 11),
                _varillas(w, f, h + 0.75, -0.15),
                _hueco(0.6, 0.5, False).girar('y', 90).mover(w / 2, 0.8, -0.2),
                _hueco(0.6, 0.5, True).girar('y', -90).mover(-w / 2, 0.8, -0.2),
                _tanque('tinta').mover(-0.7, h + 0.85, -0.6),
                _ropa(1.6, h + 0.75, 0.25).mover(0.35))
    return unir(_terreno(nivel), casa.mover(0, y, 0))


def casa_plancha(nivel=0):
    """Tres pisos flacos: abajo la mamá, en la mitad el hijo, arriba la antena."""
    y = nivel * NIVEL
    w, h, f = 2.2, 1.30, 2.2
    piezas = []
    for piso in range(3):
        a = w + 0.18 * (piso > 0)
        piezas += [
            _cuarto(a, h, f, piso * h, -0.15, 'ladrillo' if piso != 1 else 'mostaza', nivel * 3 + piso),
            _hueco(0.58, 0.56, piso != 2, 'crema').mover(-0.50, piso * h + 0.74, 0.96),
            _hueco(0.55, 0.52, piso == 2).girar('y', 90).mover(a / 2, piso * h + 0.72, -0.1),
            _hueco(0.55, 0.52, piso == 1).girar('y', -90).mover(-a / 2, piso * h + 0.72, -0.1)
        ]
        piezas.append(
            _puerta('rojo', 0.50, 0, 0.98) if piso == 0 else _hueco(0.58, 0.56, piso ==
                                                                    2, 'crema').mover(0.52, piso * h + 0.74, 0.96))
    plato = torno([(0, 0), (0.16, 0.03), (0.30, 0.12), (0.29, 0.14), (0.15, 0.06), (0, 0.04)], 'gris_claro',
                  12).girar('x', 55).mover(0.55, 0.42, 0.45)
    arriba = unir(_varillas(w, f, 0, -0.15),
                  _tanque('azul').mover(-0.45, 0.10, -0.55), plato, cilindro(0.03, 0.42, 'acero_oscuro', 5, 0,
                                                                             en=(0.55, 0, 0.42)))
    return unir(_terreno(nivel), unir(piezas, arriba.mover(0, h * 3, 0)).mover(0, y, 0))


def ladera(nivel=1):
    """Terraza sin casa: escaleras de cemento, monte y un poco de baranda."""
    h = nivel * NIVEL
    pasos = 5 * nivel
    escalones = [
        caja(0.95,
             h * (i + 1) / pasos, 0.20, 'concreto_claro' if i % 2 else 'concreto', 0.015,
             (0.85, 0, 1.76 + (pasos - i) * 0.17 - 0.08)) for i in range(pasos)
    ]
    baranda = tubo([(0.32, 0.55, 1.80 + pasos * 0.17), (0.32, h + 0.55, 1.75), (0.32, h + 0.55, 0.6)], 0.03, 'agua', 6)
    mata = unir(
        arbusto('rosado').mover(-0.9, h, 0.9),
        arbusto().escalar(1.3).mover(-1.1, h, -0.9),
        matorral().mover(-0.2, h, 0.2),
        matorral().mover(1.4, h, -1.2))
    return unir(_terreno(nivel), escalones if nivel == 1 else [], baranda if nivel == 1 else [], mata,
                arbol(semilla=nivel).escalar(0.85).mover(0.3 if nivel == 1 else -0.4, h, -0.7))


# ---------------------------------------------------------------- de afuera: camino, postes y carros

def camino(curva=False):
    """Camino destapado, 3 de ancho: huellas de llanta, piedritas y pasto en la mitad. Empalma cada 4 en x."""
    azar = np.random.default_rng(3)
    n = 9
    if curva:            # de oeste a sur, con centro en (-2, -2) del dibujo
        def p(r, t):
            return -2 + r * math.sin(t), -2 + r * math.cos(t)
        angulos = np.linspace(0, math.pi / 2, n)
        borde = [p(3.5 + 0.10 * math.sin(i * 2.6) * (0 < i < n - 1), t) for i, t in enumerate(angulos)]
        borde += [p(0.5 + 0.06 * math.cos(i * 2.1) * (0 < i < n - 1), t) for i, t in reversed(list(enumerate(angulos)))]
        lineas = [[p(r, t) for t in angulos] for r in (1.35, 2.0, 2.65)]
        piedritas = [p(azar.uniform(0.7, 3.3), azar.uniform(0.1, 1.45)) for _ in range(9)]
    else:
        xs = np.linspace(-2, 2, n)
        borde = [(x, -1.5 + 0.11 * math.sin(i * 2.6) * (0 < i < n - 1)) for i, x in enumerate(xs)]
        borde += [(x, 1.5 + 0.11 * math.cos(i * 1.9) * (0 < i < n - 1)) for i, x in reversed(list(enumerate(xs)))]
        lineas = [[(x, b) for x in xs] for b in (-0.65, 0, 0.65)]
        piedritas = [(azar.uniform(-1.9, 1.9), azar.uniform(-1.3, 1.3)) for _ in range(9)]
    piezas = [
        calco(borde, 'tierra_clara', 0.010),
        trazo(lineas[0], 0.42, mezclar('tierra_clara', 'tierra', 0.40), 0.012),
        trazo(lineas[2], 0.42, mezclar('tierra_clara', 'tierra', 0.40), 0.012)
    ]
    piezas += [calco(ovalo_roto(0.17, 7, 0.3, i, *lineas[1][i], alto=0.10), 'pasto', 0.014) for i in (1, 3, 4, 7)]
    piezas += [calco(ovalo_roto(0.065, 6, 0.2, i, *q), 'concreto_claro', 0.015) for i, q in enumerate(piedritas)]
    return al_piso(unir(piezas), 0.010)


def poste(cable=True):
    """Poste de luz con su transformador y el enredo de cables. Los cables llegan hasta el siguiente, 6 más allá en x."""
    alto = 3.5
    piezas = [
        cilindro(0.115, alto, 'concreto', 10, 0.02, 0.080),
        caja(0.09, 0.08, 1.05, 'madera_oscura', 0.01, (0, alto - 0.30, 0)),
        [cilindro(0.035, 0.09, 'crema', 6, 0, en=(0, alto - 0.22, z)) for z in (-0.45, 0.45)],
        cilindro(0.17, 0.42, 'acero', 10, 0.02, en=(-0.02, alto - 0.95, -0.24)).metal(0.4),
        caja(0.10, 0.06, 0.20, 'acero_oscuro', 0, (0, alto - 0.75, -0.12)),
        tubo([(0, alto - 0.65, 0.05), (0, alto - 0.42, 0.42), (0, alto - 0.45, 0.80)], 0.030, 'acero_oscuro', 6),
        bloque(0.16, 0.08, 0.26, 'gris_claro', 0.03, 1, (0, alto - 0.48, 0.82)),
        elipsoide(0.13, 0.10, 0.20, 'luz_calida', 10, (0, alto - 0.50, 0.86)).brillar(1.0),
        calco(rect(0.20, 0.26, 0, 1.25), 'amarillo', 0.125),
        calco(rect(0.13, 0.025, 0, 1.30), 'tinta', 0.128),
        calco(rect(0.13, 0.025, 0, 1.24), 'tinta', 0.128)
    ]
    if cable:
        for z, y, caida in ((-0.45, alto - 0.14, 0.42), (0.45, alto - 0.14, 0.50), (0.0, alto - 0.42, 0.62)):
            piezas.append(tubo([(x, y - caida * (1 - (x / 3 - 1) ** 2), z) for x in np.linspace(0, 6, 9)], 0.016, 'tinta', 4))
        piezas += [
            tubo([(2.05, alto - 0.70, 0.45), (2.02, alto - 1.05, 0.45)], 0.010, 'tinta', 4),
            tubo([(2.13, alto - 0.70, 0.45), (2.16, alto - 0.98, 0.45)], 0.010, 'tinta', 4),
            caja(0.10, 0.06, 0.22, 'rojo', 0.02, (2.02, alto - 1.10, 0.48)),
            caja(0.10, 0.06, 0.22, 'rojo', 0.02, (2.16, alto - 1.03, 0.48))
        ]  # los tenis colgados
    return unir(piezas)


def _rueda(x, y, z, r=0.27, ancho=0.17):
    """Llanta que mira a +z si z > 0, y a -z si no."""
    rueda = unir(disco(r, ancho, 'tinta', 14, 0.03),
                 calco(circulo(r * 0.58, 12), 'acero_claro', ancho + 0.004).metal(0.6),
                 calco(circulo(r * 0.40, 10), 'acero', ancho + 0.007).metal(0.6),
                 calco(circulo(r * 0.18, 7), 'rojo', ancho + 0.010))
    return (rueda if z > 0 else rueda.girar('y', 180)).mover(x, y, z)


def bus():
    """Chiva: escalera de colores, sin puertas, con bultos, plátanos y una gallina en el techo. Mira a +x."""
    w = 1.5
    piezas = [
        bloque(3.3, 0.42, w, 'rojo', 0.08, 1, (-0.45, 0.30, 0)),
        bloque(0.95, 0.60, 1.16, 'rojo', 0.12, 1, (1.55, 0.30, 0)),
        caja(0.14, 0.16, 1.42, 'amarillo', 0.03, (1.99, 0.33, 0))
    ]
    piezas.append(caja(3.45, 0.11, w + 0.14, 'amarillo', 0.03, (-0.42, 1.56, 0)))
    colores = ('mostaza', 'azul', 'verde', 'naranja', 'agua')
    for s in (-1, 1):
        z = s * w / 2
        for i in range(6):           # parales entre banca y banca
            piezas.append(caja(0.09, 0.90, 0.09, 'azul' if i % 2 else 'amarillo', 0, (-2.0 + i * 0.63, 0.70, z - s * 0.05)))
        franja = unir([
            calco([(-2.06 + i * 0.33, 0.44), (-1.90 + i * 0.33, 0.33), (-1.74 + i * 0.33, 0.44),
                   (-1.90 + i * 0.33, 0.55)], colores[i % 5], 0.006) for i in range(10)
        ], trazo([(-2.05, 0.62), (1.15, 0.62)], 0.055, 'amarillo', 0.005),
                      trazo([(-1.9, 1.615), (1.1, 1.615)], 0.05, 'rojo', 0.074))
        piezas.append(franja.mover(0, 0, w / 2) if s > 0 else franja.espejo('x').girar('y', 180).mover(0, 0, -w / 2))
        piezas += [
            _rueda(1.45, 0.27, s * 0.47),
            _rueda(-1.35, 0.27, s * 0.60),
            bloque(0.70, 0.12, 0.24, 'azul', 0.05, 1, (1.45, 0.50, s * 0.62))
        ]
        piezas.append(disco(0.10, 0.04, 'luz_calida', 10, 0.01).brillar(0.7).girar('y', 90).mover(2.0, 0.62, s * 0.40))
    for i in range(5):               # bancas y pasajeros que se bajaron a ver qué pasó
        piezas.append(caja(0.12, 0.42, w - 0.16, colores[i], 0.02, (-1.72 + i * 0.63, 0.70, 0)))
    piezas += [
        caja(0.05, 0.62, w - 0.14, 'celeste', 0.01, (1.12, 0.90, 0)).metal(0.7),
        caja(0.10, 0.90, w - 0.10, 'rojo', 0.02, (-2.05, 0.70, 0)),
        caja(0.06, 0.20, 1.20, 'azul', 0.02, (1.28, 1.66, 0)),
        letras('LA FUGA', 0.13, 'amarillo', (0, 1.695, 0.0)).girar('y', 90).mover(1.312, 0, 0),
        [caja(0.03, 0.05, 0.62, 'acero_claro', 0, (2.03, 0.50 + k * 0.09, 0)).metal(0.6) for k in range(3)]
    ]
    carga = [
        bloque(0.50, 0.34, 0.42, 'arena', 0.13, 1, (-1.60, 1.66, 0.30)),
        bloque(0.46, 0.32, 0.44, 'hueso', 0.13, 1, (-1.62, 1.66, -0.30)),
        caja(0.62, 0.36, 0.55, 'madera_clara', 0.02, (-0.85, 1.66, 0.22)),
        [caja(0.64, 0.05, 0.57, 'madera', 0, (-0.85, 1.72 + k * 0.13, 0.22)) for k in range(2)],
        bloque(0.48, 0.40, 0.30, 'azul', 0.05, 1, (-0.90, 1.66, -0.35)),
        [
            capsula(0.05, 0.40, 'pasto' if k % 2 else 'amarillo',
                    6).girar('z', 62 + k * 9).mover(0.02 + k * 0.07, 1.68 + (k % 3) * 0.05, 0.12 * (k - 2.5)) for k in range(6)
        ],
        gallina(6).escalar(1.1).girar('y', 60).mover(0.62, 1.66, 0.25)
    ]
    return unir(piezas, carga)


def camion():
    """El trasteo del que se va del barrio: colchón, nevera, silla patas arriba y mata. Mira a +x."""
    w = 1.45
    piezas = [
        bloque(1.05, 1.02, w - 0.06, 'agua', 0.12, 1, (1.30, 0.32, 0)),
        bloque(0.40, 0.42, w - 0.10, 'agua', 0.10, 2, (1.86, 0.32, 0)),
        caja(0.72, 0.38, w - 0.02, 'celeste', 0.04, (1.32, 0.86, 0)).metal(0.7),
        caja(0.06, 0.36, w - 0.28, 'celeste', 0.02, (1.815, 0.87, 0)).metal(0.7),
        caja(0.14, 0.16, w + 0.04, 'crema', 0.03, (2.04, 0.33, 0)),
        caja(2.6, 0.12, w, 'madera_oscura', 0.02, (-0.55, 0.42, 0)),
        caja(3.5, 0.12, 0.7, 'carbon', 0, (-0.1, 0.30, 0)),
        caja(0.10, 0.10, 0.75, 'acero_claro', 0.01, (2.05, 0.50, 0)).metal(0.6)
    ]
    for s in (-1, 1):
        piezas += [
            caja(2.6, 0.12, 0.06, 'mostaza' if k % 2 else 'madera', 0.015, (-0.55, 0.60 + k * 0.20, s * (w / 2 - 0.03)))
            for k in range(4)
        ]
        piezas += [caja(0.08, 0.86, 0.09, 'madera_oscura', 0, (-1.78 + k * 0.82, 0.50, s * (w / 2 - 0.04))) for k in range(4)]
        piezas += [
            _rueda(1.35, 0.28, s * 0.58, 0.28),
            _rueda(-1.05, 0.28, s * 0.58, 0.28),
            disco(0.09, 0.04, 'luz_calida', 10, 0.01).brillar(0.7).girar('y', 90).mover(2.05, 0.62, s * 0.52)
        ]
    colchon = unir(bloque(1.55, 0.95, 0.20, 'crema', 0.06, 1),
                   [calco(rect(0.07, 0.86, -0.60 + k * 0.24, 0.475), 'azul', 0.104)
                    for k in range(6)]).girar('x', -12).mover(-0.85, 0.62, 0.30)
    silla = unir(caja(0.42, 0.05, 0.42, 'rojo', 0.015),
                 [caja(0.05, 0.42, 0.05, 'madera', 0, (a * 0.17, 0.05, b * 0.17)) for a in (-1, 1)
                  for b in (-1, 1)]).girar('z', 12).mover(-0.35, 1.52, -0.32)
    nevera = unir(bloque(0.62, 1.10, 0.56, 'blanco', 0.06, 1, (0.30, 0.54, -0.22)),
                  caja(0.03, 0.30, 0.04, 'acero_oscuro', 0.01, (0.12, 1.20, 0.07)),
                  calco(corazon(0.12, 0.40, 1.30, 10), 'rojo', 0.063))
    mata = unir(cilindro(0.13, 0.22, 'naranja', 8, 0, 0.17, (0.42, 1.64, -0.20)),
                follaje([(0.20, 0.42, 1.98, -0.20), (0.15, 0.30, 2.10, -0.10)], 'verde_oscuro', 'pasto', 8, 0.05))
    baul = bloque(0.85, 0.55, 0.60, 'madera', 0.06, 1, (-1.20, 0.54, -0.35))
    return unir(piezas, colchon, silla, nevera, mata, baul,
                tubo([(-1.8, 1.35, 0.68), (-0.9, 1.72, 0.45), (0.0, 1.70, -0.1), (0.7, 1.30, -0.68)], 0.02, 'amarillo', 5))


def moto():
    """La de los domicilios. Mira a +x."""
    def rueda(x):
        return unir(aro(0.215, 0.062, 'tinta', 12, 5), alrededor(caja(0.40, 0.03, 0.035, 'acero_claro', 0,
                                                                      (0, -0.015, 0)), 2, 180),
                    cilindro(0.05, 0.12, 'acero', 8, 0, en=(0, -0.06, 0))).girar('x', 90).mover(x, 0.275, 0)

    return unir(rueda(-0.46), rueda(0.50),
                tubo([(0.50, 0.275, 0.08), (0.36, 0.72, 0.08), (0.30, 0.90, 0.05)], 0.028, 'acero_claro', 6).metal(0.6),
                tubo([(0.50, 0.275, -0.08), (0.36, 0.72, -0.08), (0.30, 0.90, -0.05)], 0.028, 'acero_claro', 6).metal(0.6),
                tubo([(0.26, 0.92, 0.30), (0.31, 0.90, 0.12), (0.31, 0.90, -0.12), (0.26, 0.92, -0.30)], 0.026, 'tinta', 6),
                bloque(0.40, 0.20, 0.24, 'rojo', 0.08, 1, (0.12, 0.60, 0)),
                bloque(0.52, 0.10, 0.23, 'tinta', 0.045, 1, (-0.28, 0.64, 0)),
                bloque(0.30, 0.26, 0.20, 'acero_oscuro', 0.05, 1, (0.02, 0.26, 0)).metal(0.4),
                tubo([(0.05, 0.28, 0.11), (-0.20, 0.22, 0.14), (-0.62, 0.30, 0.15)], 0.040, 'acero_claro', 7).metal(0.8),
                tubo([(-0.46, 0.275, 0.09), (-0.20, 0.55, 0.08), (0.10, 0.55, 0.06)], 0.026, 'rojo', 6),
                tubo([(-0.46, 0.275, -0.09), (-0.20, 0.55, -0.08), (0.10, 0.55, -0.06)], 0.026, 'rojo', 6),
                bloque(0.40, 0.38, 0.42, 'mostaza', 0.05, 1, (-0.58, 0.72, 0)),
                letras('YA VOY', 0.062, 'tinta', (-0.58, 0.88, 0.215)),
                disco(0.085, 0.07, 'luz_calida', 10, 0.01).brillar(0.7).girar('y', 90).mover(0.36, 0.76, 0),
                caja(0.24, 0.03, 0.15, 'rojo', 0.012, (0.50, 0.56, 0)), esfera(0.125, 'agua', 10, (0.24, 1.0, 0.27), 0.2),
                tubo([(0, 0.27, -0.08), (-0.06, 0.02, -0.28)], 0.02, 'tinta', 5))


def valla():
    """Negocio redondo: lotes con vista a la cárcel."""
    y = 1.45
    piezas = [
        caja(4.2, 1.95, 0.10, 'crema', 0.02, (0, y, 0)),
        marco(4.36, 2.11, 0.10, 0.16, 'acero_oscuro', y + 0.975).mover(0, 0, -0.08),
        [cilindro(0.09, y + 1.7, 'acero_oscuro', 8, 0, en=(x, 0, -0.14)) for x in (-1.4, 1.4)],
        [tubo([(x, 0.02, -0.95), (x, y + 0.6, -0.16)], 0.045, 'acero_oscuro', 5) for x in (-1.4, 1.4)]
    ]
    z = 0.056
    piezas += [
        calco(rect(4.14, 0.62, 0, y + 0.34), 'agua', z),
        calco([(-2.07, y + 0.65), (2.07, y + 0.65), (2.07, y + 0.90), (1.30, y + 1.05), (0.4, y + 0.82), (-0.6, y + 1.02),
               (-2.07, y + 0.80)], 'pasto', z + 0.002),
        letras('SE VENDEN LOTES', 0.235, 'rojo', (0, y + 1.50, z + 0.004)),
        letras('CON VISTA AL PATIO 4', 0.165, 'crema', (0, y + 0.38, z + 0.004)),
        letras('PREGUNTE EN LA TIENDA', 0.092, 'amarillo', (0, y + 0.14, z + 0.004))
    ]
    piezas += [
        unir(calco(rect(0.30, 0.24, x, y + 1.06), 'ladrillo', z + 0.006),
             calco([(x - 0.21, y + 1.17), (x + 0.21, y + 1.17), (x, y + 1.36)], 'rojo_oscuro', z + 0.007),
             calco(rect(0.08, 0.13, x, y + 1.005), 'luz_calida', z + 0.008)) for x in (-1.35, -0.75, 1.55)
    ]
    piezas += [
        calco(circulo(0.16, 12, 0.55, y + 1.24), 'mostaza', z + 0.005),
        [caja(0.05, 0.05, 0.50, 'acero_oscuro', 0, (x, y - 0.12, 0.25)) for x in (-1.2, 1.2)],
        [bloque(0.34, 0.09, 0.14, 'luz_calida', 0.03, 1, (x, y - 0.10, 0.50)).brillar(1.0) for x in (-1.2, 1.2)]
    ]
    return unir(piezas)


def cerca():
    """Cerca de estacas torcidas y dos alambres; empalma cada 2 en x."""
    azar = np.random.default_rng(12)
    estacas = [
        capsula(0.055, 0.78 + azar.uniform(-0.08, 0.08), 'madera' if i % 2 else 'madera_oscura',
                7).girar('z', azar.uniform(-5, 5)).girar('x', azar.uniform(-4, 4)).mover(-0.75 + i * 0.5, -0.03, 0)
        for i in range(4)
    ]
    return unir(estacas, [caja(2.0, 0.085, 0.045, 'madera_clara', 0.015, (0, y, 0.05)) for y in (0.26, 0.52)])


def paradero():
    """Paradero con banca: aquí para la chiva, si le provoca."""
    return unir([cilindro(0.045, 1.9, 'agua_oscuro', 8, 0, en=(x, 0, z)) for x in (-0.95, 0.95) for z in (-0.35, 0.30)],
                caja(2.4, 0.08, 1.05, 'agua', 0.02).girar('x', 6).mover(0, 1.88, 0),
                caja(2.0, 0.95, 0.05, 'celeste', 0.01, (0, 0.72, -0.35)).metal(0.4),
                caja(1.7, 0.07, 0.34, 'madera', 0.02, (0, 0.42, -0.08)),
                [caja(0.08, 0.42, 0.28, 'concreto', 0, (x, 0, -0.08)) for x in (-0.7, 0.7)],
                caja(1.5, 0.30, 0.06, 'amarillo', 0.01, (0, 1.89, 0.52)), letras('PARADERO', 0.165, 'tinta', (0, 1.955, 0.553)),
                calco(corazon(0.20, 0.55, 1.35, 12), 'rojo', -0.318))


def tanque_elevado():
    """El tanque de agua del barrio, con su gotera de siempre."""
    patas = [
        tubo([(sx * 0.95, 0, sz * 0.95), (sx * 0.60, 2.6, sz * 0.60)], 0.075, 'acero_oscuro', 6) for sx in (-1, 1)
        for sz in (-1, 1)
    ]
    cruces = []
    for y0, y1 in ((0.15, 1.3), (1.3, 2.5)):
        a, b = 0.95 - 0.35 * y0 / 2.6, 0.95 - 0.35 * y1 / 2.6
        for g in range(4):
            cruces.append(
                unir(tubo([(-a, y0, a), (b, y1, b)], 0.028, 'acero', 4), tubo([(a, y0, a), (-b, y1, b)], 0.028, 'acero',
                                                                              4)).girar('y', g * 90))
    cuba = torno([(0, 2.62), (0.90, 2.62), (1.0, 2.70), (1.0, 3.10), (1.03, 3.13), (1.03, 3.20), (1.0, 3.23), (1.0, 3.85),
                  (1.06, 3.88), (0.45, 4.28), (0, 4.36)], 'agua', 18).metal(0.2).degradado('agua_oscuro', 'agua', 2.6, 3.9)
    rotulo = letras('AGUA', 0.36, 'crema',
                    (0, 3.34, 0.02)).subdividir(0.25).deformar(lambda x, y, z: (1.015 * np.sin(x), y, 1.015 * np.cos(x)))
    return unir(patas, cruces, cuba, rotulo, rotulo.girar('y', 90), tubo([(0, 0, 0), (0, 2.65, 0)], 0.07, 'acero', 7),
                esfera(0.07, 'luz_roja', 8, (0, 4.42, 0)).brillar(1.0),
                [tubo([(1.04, 0.0, x), (0.92, 2.6, x), (1.08, 3.9, x)], 0.02, 'acero_claro', 4) for x in (-0.12, 0.12)])


# ---------------------------------------------------------------- de afuera: animales

def perro():
    """El criollo que lo vio todo y no va a hablar. Echado, con la cabeza sobre las patas y un ojo abierto."""
    pelo, claro = '#d29a56', 'crema'
    cuerpo = elipsoide(0.40, 0.19, 0.24, pelo, 11,
                       (-0.12, 0.175, 0)).deformar(lambda x, y, z: (x, y * (1 + 0.18 * np.cos(4 * x)), z)).degradado(
                           oscurecer(pelo, 0.12), pelo)
    anca = [elipsoide(0.19, 0.16, 0.12, pelo, 8, (-0.32, 0.15, s * 0.17)) for s in (-1, 1)]
    patas = [capsula(0.055, 0.42, claro if s > 0 else pelo, 7).girar('z', -90).mover(0.18, 0.055, s * 0.13) for s in (-1, 1)]
    patas += [capsula(0.05, 0.30, claro, 6).girar('z', -90).mover(-0.38, 0.05, s * 0.27) for s in (-1, 1)]
    cabeza_ = unir(bloque(0.27, 0.23, 0.29, pelo, 0.10, 2, (0, 0, 0)), bloque(0.20, 0.13, 0.17, claro, 0.06, 1, (0.17, 0.005, 0)),
                   elipsoide(0.038, 0.032, 0.045, 'tinta', 8, (0.275, 0.115, 0)),
                   [elipsoide(0.016, 0.030, 0.024, 'tinta', 7, (0.132, 0.145, s * 0.075)).metal(0.6) for s in (-1, 1)],
                   elipsoide(0.012, 0.045, 0.045, claro, 8, (0.128, 0.150, 0.075)),
                   elipsoide(0.010, 0.030, 0.026, 'tinta', 7, (0.139, 0.150, 0.075)).metal(0.6),
                   elipsoide(0.035, 0.10, 0.065, oscurecer(pelo, 0.35), 8, (-0.02, 0.26, 0.105)).girar('x', 14, (0, 0.2, 0.1)),
                   elipsoide(0.035, 0.09, 0.06, oscurecer(pelo, 0.35), 8, (0.0, 0.155, -0.155)))
    cola = tubo([(-0.48, 0.16, 0), (-0.64, 0.12, 0.05), (-0.70, 0.09, 0.18), (-0.62, 0.08, 0.30)], 0.040, pelo, 7)
    manchas = [
        elipsoide(0.15, 0.10, 0.17, claro, 9, (0.08, 0.235, 0.05)),
        elipsoide(0.12, 0.05, 0.12, oscurecer(pelo, 0.30), 9, (-0.22, 0.335, 0.02))
    ]
    return unir(cuerpo, anca, patas,
                cabeza_.girar('y', -28).mover(0.32, 0.095, 0.03), cola, manchas,
                capsula(0.045, 0.09, claro, 7).girar('x', 90).mover(-0.60, 0.08, 0.27))


def gallina(lados=8):
    return unir(elipsoide(0.17, 0.145, 0.12, 'blanco', lados + 1, (0, 0.20, 0)),
                elipsoide(0.07, 0.12, 0.07, 'blanco', lados, (0.13, 0.31, 0)), esfera(0.065, 'blanco', lados, (0.16, 0.39, 0)),
                cilindro(0.028, 0.07, 'mostaza', 5, 0, 0.0).girar('z', -90).mover(0.21, 0.385, 0),
                [elipsoide(0.026, 0.035, 0.014, 'rojo', 5, (0.13 + k * 0.035, 0.455 - k * 0.008, 0)) for k in range(3)],
                elipsoide(0.018, 0.035, 0.018, 'rojo', 6,
                          (0.205, 0.335, 0)), [esfera(0.013, 'tinta', 5, (0.20, 0.405, s * 0.045)) for s in (-1, 1)], [
                              elipsoide(0.09, 0.11, 0.025, c, 7, (-0.17, 0.29, z)).girar('z', 28, (-0.15, 0.2, 0))
                              for c, z in (('gris_oscuro', 0.03), ('blanco', -0.03))
                          ], [elipsoide(0.10, 0.075, 0.03, 'hueso', lados, (-0.02, 0.21, s * 0.11))
                              for s in (-1, 1)], [cilindro(0.014, 0.09, 'mostaza', 5, 0, en=(0.0, 0, s * 0.05)) for s in (-1, 1)],
                [caja(0.09, 0.018, 0.06, 'mostaza', 0, (0.02, 0, s * 0.05)) for s in (-1, 1)])


def vaca():
    """Pasta tranquila: aquí la única presa es ella, y ni se ha enterado."""
    cuerpo = bloque(1.05, 0.50, 0.48, 'blanco', 0.18, 2, (0, 0.38, 0))
    patas = [
        unir(cilindro(0.075, 0.42, 'blanco', 7, 0, 0.09, (sx * 0.36, 0, sz * 0.15)),
             cilindro(0.082, 0.09, 'carbon', 7, 0, en=(sx * 0.36, 0, sz * 0.15))) for sx in (-1, 1) for sz in (-1, 1)
    ]
    manchas = [
        elipsoide(0.20, 0.17, 0.06, 'carbon', 8, (-0.20, 0.70, 0.215)),
        elipsoide(0.13, 0.13, 0.05, 'carbon', 7, (0.22, 0.58, 0.225)),
        elipsoide(0.24, 0.05, 0.17, 'carbon', 7, (0.12, 0.862, -0.05)),
        elipsoide(0.05, 0.15, 0.13, 'carbon', 7, (-0.505, 0.68, 0.05))
    ]
    cabeza_ = unir(bloque(0.28, 0.30, 0.27, 'blanco', 0.09, 1), bloque(0.15, 0.16, 0.24, 'rosado', 0.06, 1, (0.15, -0.02, 0)),
                   [esfera(0.022, 'rojo_oscuro', 5, (0.225, 0.07, s * 0.055))
                    for s in (-1, 1)], [elipsoide(0.018, 0.032, 0.026, 'tinta', 7, (0.135, 0.20, s * 0.085)) for s in (-1, 1)],
                   [elipsoide(0.04, 0.05, 0.11, 'carbon', 6, (-0.05, 0.22, s * 0.20)) for s in (-1, 1)],
                   [cilindro(0.03, 0.12, 'hueso', 6, 0, 0.008).girar('x', s * 25).mover(-0.02, 0.28, s * 0.085) for s in (-1, 1)],
                   elipsoide(0.05, 0.06, 0.09, 'carbon', 7, (0.105, 0.23, 0.09)))
    return unir(cuerpo, patas, manchas, bloque(0.34, 0.24, 0.26, 'blanco', 0.09, 1, (0.50, 0.55, 0)),
                cabeza_.girar('y', -22).mover(0.70, 0.56, 0.03),
                tubo([(-0.52, 0.80, 0), (-0.62, 0.70, 0.02), (-0.62, 0.35, 0.05)], 0.022, 'blanco', 5),
                capsula(0.045, 0.14, 'carbon', 6, (-0.62, 0.24, 0.05)), elipsoide(0.13, 0.07, 0.12, 'rosado', 6,
                                                                                  (-0.16, 0.38, 0)),
                elipsoide(0.035, 0.05, 0.03, 'mostaza', 7, (0.60, 0.52, 0.17)).metal(0.6))


# ---------------------------------------------------------------- catálogo

DE_MURO = {
    'ventana': ventana, 'ventana_matera': partial(ventana, matera=True), 'ventana_prendida': partial(ventana,
                                                                                                     True), 'aplique': aplique,
    'farol': farol, 'letrero_comedor': partial(letrero, 'COMEDOR', 'cubiertos',
                                               'rojo'), 'letrero_cocina': partial(letrero, 'COCINA', 'olla', 'naranja'),
    'letrero_taller': partial(letrero, 'TALLER', 'martillo',
                              'agua_oscuro'), 'letrero_lavanderia': partial(letrero, 'LAVANDERÍA', 'camisa', 'azul', alto=0.15),
    'letrero_guardias': partial(letrero, 'GUARDIAS', 'estrella', 'azul_oscuro',
                                'amarillo'), 'letrero_calabozo': partial(letrero, 'CALABOZO', 'candado', 'carbon',
                                                                         'luz_roja'), 'letrero_patio4': letrero_patio4,
    'porton_principal': porton_principal, 'aviso_fugarse': aviso_fugarse, 'aviso_dias': aviso_dias, 'aviso_sonria': aviso_sonria,
    'aviso_fiado': aviso_fiado, 'menu': menu, 'cartelera': cartelera, 'calendario': calendario, 'se_busca': se_busca,
    'fotos': fotos, 'retrato': retrato, 'rayitas': rayitas, 'grafiti_mama': grafiti_mama, 'grafiti_libertad': grafiti_libertad,
    'grafiti_monigotes': grafiti_monigotes, 'grafiti_sol': grafiti_sol, 'remiendo_1': remiendo, 'remiendo_2': partial(
        remiendo,
        5), 'tablero_aro': tablero_aro, 'arco_pintado': arco_pintado, 'reloj': reloj, 'altar': altar, 'tuberia': tuberia,
    'tuberia_llave': partial(tuberia, True), 'tuberia_rota': partial(tuberia, goteo=True), 'extintor': extintor,
    'fusibles': fusibles, 'camara': camara, 'sirena': sirena, 'ventilador': ventilador, 'toalla': toalla, 'toalla_azul': partial(
        toalla, 'azul', 'mostaza'), 'repisa_radio': repisa_radio, 'bandera': bandera, 'espejo': espejo, 'siluetas': siluetas,
    'ollas': ollas, 'tendedero': tendedero, 'dardos': dardos, 'buzon_quejas': buzon_quejas,
    **{f'numero_{n}': partial(numero, n)
       for n in range(1, 5)},
}
DE_PISO = {
    'cancha_futbol': cancha_futbol, 'cancha_basquet': cancha_basquet, 'rayuela': rayuela, 'huellas': huellas,
    'linea_fila': linea_fila, 'charco_1': charco, 'charco_2': partial(charco, 2), 'aceite': aceite, 'tapete_rayas': tapete,
    'tapete_redondo': partial(tapete, 'redondo'), 'desague': desague,
    **{f'numero_piso_{n}': partial(numero_piso, n)
       for n in range(5, 9)}, 'hojas_1': hojas, 'hojas_2': partial(hojas, 2), 'periodico': periodico,
}
DE_AFUERA = {
    'arbol': arbol, 'arbol_mango': partial(arbol, 'naranja',
                                           4), 'palma': palma, 'arbusto': arbusto, 'arbusto_flor': partial(arbusto, 'rosado'),
    'matorral': matorral, 'piedras': piedras, **{f'casa_zinc_{n}': partial(casa_zinc, n)
                                                 for n in range(3)}, 'casa_terraza_0': casa_terraza,
    'casa_terraza_1': partial(casa_terraza, 1, 'celeste'), 'casa_terraza_2': partial(casa_terraza, 2,
                                                                                     'amarillo'), 'casa_tienda': casa_tienda,
    'casa_plancha_0': casa_plancha, 'casa_plancha_1': partial(casa_plancha, 1), 'casa_plancha_2': partial(casa_plancha, 2),
    'ladera_1': ladera, 'ladera_2': partial(ladera, 2), 'camino': camino, 'camino_curva': partial(camino, True), 'poste': poste,
    'poste_fin': partial(poste, False), 'bus': bus, 'camion': camion, 'moto': moto, 'valla': valla, 'cerca': cerca,
    'paradero': paradero, 'tanque_elevado': tanque_elevado, 'perro': perro, 'gallina': gallina, 'vaca': vaca,
}
MODELOS = {**DE_MURO, **DE_PISO, **DE_AFUERA}
SIN_PISO = tuple(DE_MURO)
