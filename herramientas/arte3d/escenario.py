"""Escenario: pisos, muros, puertas, mallas, torre y subsuelo.

Casi todo se repite cientos de veces y empalma con su vecino. Por eso aquí las caras se arman a mano: cada pieza trae solo
las que se pueden ver y los bordes que tocan otra casilla llegan justo a ±0.5, con el mismo color a lado y lado.
"""
import math
from functools import partial

import numpy as np

from .malla import Malla, caja, capsula, cilindro, esfera, extruir, repetir, torno, tubo, unir
from .paleta import a_rgb, aclarar, mezclar, oscurecer

NORTE, ESTE, SUR, OESTE = 1, 2, 4, 8


# ---------------------------------------------------------------- caras sueltas

def _cara(puntos, color, angulo=None) -> Malla:
    """Polígono convexo, en sentido contrario al reloj visto desde afuera. `color`: uno solo o una lista, uno por punto."""
    puntos = np.asarray(puntos, dtype=float)
    varios = isinstance(color, list)
    tonos = np.array([a_rgb(c) for c in color]) if varios else np.tile(a_rgb(color), (len(puntos), 1))
    orden = np.array([(0, i, i + 1) for i in range(1, len(puntos) - 1)])
    p = puntos[orden]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    return Malla(p[area > 1e-9], tonos[orden][area > 1e-9], angulo=angulo)


def _rect(x0, z0, x1, z1, y, color) -> Malla:
    """Rectángulo acostado. Lista de colores: noroeste, suroeste, sureste, noreste."""
    return _cara([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], color)


def _poligono(puntos, y, color) -> Malla:
    """Silueta acostada (x, z) en forma de estrella alrededor de su centro."""
    puntos = [tuple(p) for p in puntos]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(puntos, puntos[1:] + puntos[:1])) > 0:
        puntos.reverse()
    cx, cz = np.mean(puntos, axis=0)
    return unir([_cara([(cx, y, cz), (a[0], y, a[1]), (b[0], y, b[1])], color)
                 for a, b in zip(puntos, puntos[1:] + puntos[:1])])


def _borron(x, z, rx, rz, y, color, puntas=8, irregular=0.2, semilla=1) -> Malla:
    """Mancha acostada de borde irregular."""
    azar = np.random.default_rng(semilla)
    t = np.arange(puntas) * 2 * math.pi / puntas
    r = 1 + azar.uniform(-irregular, irregular, puntas)
    return _poligono([(x + rx * k * math.sin(f), z + rz * k * math.cos(f)) for k, f in zip(r, t)], y, color)


def _raya(puntos, ancho, y, color, punta=0.25) -> Malla:
    """Línea quebrada acostada (x, z) que se adelgaza hacia los extremos: grietas, raíces, rayones."""
    p = np.asarray(puntos, dtype=float)
    n = len(p)
    a, b = [], []
    for i in range(n):
        d = p[min(i + 1, n - 1)] - p[max(i - 1, 0)]
        d = np.array([d[1], -d[0]]) / max(1e-9, np.linalg.norm(d)) * ancho / 2 * (punta if i in (0, n - 1) else 1)
        for orilla, q in ((a, p[i] + d), (b, p[i] - d)):
            q = np.clip(q, -0.5, 0.5)
            orilla.append((q[0], y, q[1]))
    return unir([_cara([a[i], b[i], b[i + 1], a[i + 1]], color) for i in range(n - 1)])


def _mata(x, z, largo, y, color, hojas=6, semilla=1) -> Malla:
    """Hojas de pasto aplastadas que salen de un punto."""
    azar = np.random.default_rng(semilla)
    piezas = []
    for i in range(hojas):
        t = 2 * math.pi * (i + azar.uniform(-0.3, 0.3)) / hojas
        r = largo * azar.uniform(0.65, 1.0)
        s, k = math.sin(t), math.cos(t)
        a = 0.22 * largo
        piezas.append(_cara([(x + k * a, y, z - s * a), (x - k * a, y, z + s * a), (x + s * r, y, z + k * r)], color))
    return unir(piezas)


# ---------------------------------------------------------------- pisos

JUNTA = 0.0025      # altura de las juntas
DETALLE = 0.005     # altura de manchas y grietas
ENCIMA = 0.008      # lo que va sobre una mancha


def _juntas(cortes, ancho, color) -> Malla:
    """Líneas entre baldosas: enteras en los cortes y media en el borde de la casilla (la otra media es del vecino)."""
    a = ancho / 2
    tiras = [(-0.5, -0.5 + a), (0.5 - a, 0.5)] + [(c - a, c + a) for c in cortes]
    return unir([_rect(u, -0.5, v, 0.5, JUNTA, color) for u, v in tiras],
                [_rect(-0.5, u, 0.5, v, JUNTA, color) for u, v in tiras])


def _baldosas(n, colores) -> Malla:
    """n×n baldosas; `colores(i, j)` da el tono de cada una."""
    lado = 1 / n
    return unir([_rect(-0.5 + i * lado, -0.5 + j * lado, -0.5 + (i + 1) * lado, -0.5 + (j + 1) * lado, 0, colores(i, j))
                 for i in range(n) for j in range(n)])


def _prado(base, claro, oscuro, semilla, fuerza=0.55) -> Malla:
    """Cuadrícula de 4×4 con tonos mezclados por dentro y borde parejo: empalma aunque se gire."""
    azar = np.random.default_rng(semilla)
    tonos = [[a_rgb(base) for _ in range(5)] for _ in range(5)]
    for i in range(1, 4):
        for j in range(1, 4):
            v = azar.uniform(-1, 1)
            tonos[i][j] = mezclar(base, claro if v > 0 else oscuro, abs(v) * fuerza)
    g = [-0.5 + k / 4 for k in range(5)]
    return unir([_rect(g[i], g[j], g[i + 1], g[j + 1], 0,
                       [tonos[i][j], tonos[i][j + 1], tonos[i + 1][j + 1], tonos[i + 1][j]])
                 for i in range(4) for j in range(4)])


def _desague(x, z, color, marco) -> Malla:
    """Rejilla cuadrada."""
    return unir(_rect(x - 0.13, z - 0.13, x + 0.13, z + 0.13, DETALLE, marco),
                [_rect(x - 0.10, z - 0.10 + 0.075 * i, x + 0.10, z - 0.10 + 0.075 * i + 0.04, ENCIMA, color) for i in range(3)])


def piso_celda(v):
    base = mezclar('concreto_claro', 'hueso', 0.25)
    piso = _rect(-0.5, -0.5, 0.5, 0.5, 0, base) + _juntas((), 0.03, oscurecer(base, 0.13))
    gasto = aclarar(base, 0.05)
    piso += _borron(0.06, 0.02, 0.32, 0.25, DETALLE - 0.001, gasto, 9, 0.22, 4)
    if v:
        grieta = oscurecer(base, 0.34)
        piso += _raya([(-0.5, -0.16), (-0.27, -0.10), (-0.12, 0.09), (0.10, 0.10), (0.24, 0.27)], 0.04, ENCIMA, grieta)
        piso += _raya([(-0.12, 0.09), (-0.16, 0.28)], 0.032, ENCIMA, grieta)
    return piso


def piso_pasillo(v):
    a, b = mezclar('crema', 'concreto_claro', 0.35), mezclar('crema', 'concreto_claro', 0.62)
    piso = _baldosas(2, lambda i, j: a if (i + j) % 2 else b) + _juntas((0,), 0.026, oscurecer(b, 0.14))
    if v:       # una baldosa remendada con otra que no era
        piso += _rect(0.015, 0.015, 0.485, 0.485, DETALLE, mezclar('zocalo', b, 0.55))
        piso += _raya([(0.10, 0.485), (0.20, 0.30), (0.36, 0.22), (0.485, 0.05)], 0.032, ENCIMA, mezclar('zocalo', 'tinta', 0.25))
    return piso


def piso_comedor(v):
    a, b = mezclar('crema', 'arena', 0.35), mezclar('ladrillo', 'arena', 0.72)
    piso = _baldosas(2, lambda i, j: a if (i + j) % 2 else b) + _juntas((0,), 0.024, mezclar(a, 'concreto', 0.5))
    if v:       # sopa derramada
        sopa = mezclar('mostaza', b, 0.55)
        piso += _borron(-0.08, 0.10, 0.20, 0.15, DETALLE, sopa, 9, 0.25, 7)
        piso += _borron(0.20, -0.06, 0.06, 0.05, DETALLE, sopa, 6, 0.1, 2)
    return piso


def piso_cocina(v):
    a = mezclar('blanco', 'concreto_claro', 0.22)
    b = mezclar('celeste', a, 0.72)
    piso = _baldosas(3, lambda i, j: b if i == j == 1 else a) + _juntas((-1 / 6, 1 / 6), 0.026, mezclar('concreto', a, 0.35))
    if v:
        piso += _desague(0, 0, 'gris_oscuro', 'acero')
    return piso


def piso_taller(v):
    base = mezclar('concreto', 'arena', 0.18)
    piso = _rect(-0.5, -0.5, 0.5, 0.5, 0, base) + _juntas((), 0.04, oscurecer(base, 0.18))
    piso += _raya([(-0.30, 0.22), (0.05, 0.30)], 0.03, DETALLE, aclarar(base, 0.14))
    piso += _raya([(0.12, -0.30), (0.34, -0.17)], 0.03, DETALLE, aclarar(base, 0.14))
    if v:       # aceite
        piso += _borron(0.02, -0.02, 0.33, 0.25, DETALLE, mezclar(base, 'carbon', 0.45), 10, 0.24, 11)
        piso += _borron(0.05, -0.02, 0.19, 0.13, ENCIMA, mezclar(base, 'carbon', 0.72), 8, 0.2, 5)
        piso += _borron(-0.30, 0.33, 0.06, 0.05, DETALLE, mezclar(base, 'carbon', 0.6), 6, 0.1, 5)
    return piso


def piso_lavanderia(v):
    a, b = mezclar('agua', 'blanco', 0.55), mezclar('agua', 'blanco', 0.68)
    a, b = mezclar(a, 'concreto_claro', 0.28), mezclar(b, 'concreto_claro', 0.28)
    piso = _baldosas(2, lambda i, j: a if (i + j) % 2 else b) + _juntas((0,), 0.026, aclarar(b, 0.35))
    if v:       # agua y espuma
        piso += _borron(0.02, 0.0, 0.31, 0.22, DETALLE, mezclar('celeste', b, 0.35), 10, 0.22, 3).metal(0.5)
        piso += _borron(-0.12, 0.06, 0.09, 0.05, ENCIMA, 'blanco', 7, 0.15, 3)
    return piso


def piso_guardias(v):
    base = mezclar(mezclar('azul', 'blanco', 0.50), 'concreto_claro', 0.38)
    cruz = mezclar('azul_guardia', base, 0.42)
    piso = _rect(-0.5, -0.5, 0.5, 0.5, 0, base) + _juntas((), 0.024, aclarar(base, 0.28))
    for sx in (-1, 1):
        for sz in (-1, 1):       # un cuarto de rombo en cada esquina: entre cuatro casillas lo completan
            r = 0.15
            esquina = [(sx * 0.5, sz * 0.5), (sx * (0.5 - r), sz * 0.5), (sx * 0.5, sz * (0.5 - r))]
            piso += _cara([(x, DETALLE, z) for x, z in (esquina if sx * sz < 0 else esquina[::-1])], cruz)
    if v:       # el pocillo dejó su aro
        tinto = mezclar('madera_oscura', base, 0.35)
        piso += _borron(0.05, 0.02, 0.15, 0.15, DETALLE, tinto, 10, 0.02, 1)
        piso += _borron(0.05, 0.02, 0.105, 0.105, ENCIMA, base, 10, 0.02, 1)
        piso += _borron(-0.20, 0.20, 0.05, 0.04, DETALLE, tinto, 6, 0.1, 1)
    return piso


def piso_patio(v):
    base = mezclar('concreto_claro', 'arena', 0.45)
    verde = mezclar('pasto', base, 0.30)
    piso = _rect(-0.5, -0.5, 0.5, 0.5, 0, base) + _juntas((), 0.045, mezclar('pasto_seco', base, 0.62))
    piso += _mata(-0.5 + 0.02, 0.18, 0.09, DETALLE, verde, 5, 3).deformar(lambda x, y, z: (np.maximum(x, -0.5), y, z))
    if v:
        grieta = [(-0.40, 0.5), (-0.24, 0.24), (0.02, 0.12), (0.18, -0.14), (0.42, -0.22)]
        piso += _raya(grieta, 0.045, DETALLE, mezclar('pasto_oscuro', base, 0.35))
        piso += _mata(0.02, 0.10, 0.20, ENCIMA, 'pasto', 9, 5) + _mata(0.0, 0.08, 0.11, 0.0105, aclarar('pasto', 0.22), 6, 8)
    return piso


def piso_tierra(v):
    base = mezclar('pasto_seco', 'arena', 0.42)
    piso = _prado(base, 'arena', 'pasto_seco', 21 + v, 0.5)
    piso += _mata(0.22, -0.20, 0.11, DETALLE, mezclar('pasto_seco', 'pasto_oscuro', 0.25), 5, 2)
    if v:
        piso += _mata(-0.14, 0.12, 0.22, DETALLE, mezclar('pasto', 'pasto_seco', 0.45), 9, 4)
        piso += _mata(-0.14, 0.12, 0.12, ENCIMA, mezclar('amarillo', 'pasto_seco', 0.5), 6, 9)
    else:
        piso += _mata(-0.22, 0.24, 0.10, DETALLE, mezclar('pasto_seco', 'arena', 0.8), 5, 6)
    return piso


def piso_afuera(v):
    base = mezclar('pasto', 'pasto_seco', 0.22)
    piso = _prado(base, aclarar('pasto', 0.18), 'pasto_oscuro', 31 + v, 0.32)
    piso += _mata(0.20, 0.22, 0.12, DETALLE, mezclar('pasto_oscuro', base, 0.35), 5, 2)
    piso += _mata(-0.24, -0.16, 0.12, DETALLE, aclarar(base, 0.16), 5, 5)
    if v:       # florecitas
        for i, (x, z) in enumerate(((0.05, -0.05), (0.21, -0.22), (-0.12, 0.20))):
            piso += _borron(x, z, 0.055, 0.055, ENCIMA, 'blanco', 5, 0.0, 1)
            piso += _cara([(x - 0.025, 0.011, z + 0.02), (x + 0.025, 0.011, z + 0.02), (x, 0.011, z - 0.025)], 'mostaza')
    return piso


# ---------------------------------------------------------------- muros

CHAFLAN = 0.045
# Los lados cerrados van un pelo adentro y no llegan a tocar las caras de al lado: si coinciden, el mapa de sombras los
# dibuja como una rayita en cada empalme.
METIDO = 0.012
RETIRO = 0.025


def _contorno(m, salida):
    """Las 8 esquinas (x, z) de la casilla, con los lados abiertos corridos hacia afuera y las esquinas libres en chaflán.
    Van en orden norte, este, sur, oeste; el tramo entre pares impares es el chaflán."""
    n, e, s, o = (salida if m & lado else 0.0 for lado in (NORTE, ESTE, SUR, OESTE))
    x0, x1, z0, z1 = -0.5 - o, 0.5 + e, -0.5 - n, 0.5 + s
    ne, es, so, on = (CHAFLAN if m & a and m & b else 0.0
                      for a, b in ((NORTE, ESTE), (ESTE, SUR), (SUR, OESTE), (OESTE, NORTE)))
    return [(x1 - ne, z0), (x0 + on, z0), (x0, z0 + on), (x0, z1 - so),
            (x0 + so, z1), (x1 - es, z1), (x1, z1 - es), (x1, z0 + ne)]


def _paredes(m, franjas, cerrado, tapa) -> Malla:
    """Prisma de una casilla. `franjas`: (salida, y, color de aquí hacia arriba o [abajo, arriba]); la última solo da el borde.
    `cerrado`: color de los lados que pegan con otro muro. `tapa`: color de la cara de arriba."""
    lados = (NORTE, 0, OESTE, 0, SUR, 0, ESTE, 0)
    niveles = [(np.array(_contorno(m, d)), y) for d, y, _ in franjas]
    borde, tope = niveles[-1]
    piezas = [_cara([(x, tope, z) for x, z in borde], tapa)]
    for i, lado in enumerate(lados):
        j = (i + 1) % 8
        abierto = lado == 0 or m & lado
        ai = aj = np.zeros(2)
        if not abierto:         # adentro y sin tocar las caras vecinas (ver RETIRO)
            hacia_j = {NORTE: (-1, 0), OESTE: (0, 1), SUR: (1, 0), ESTE: (0, -1)}[lado]
            hacia_j, adentro = np.array(hacia_j), np.array((hacia_j[1], -hacia_j[0])) * METIDO
            ai = adentro + hacia_j * (RETIRO if m & lados[i - 2] else METIDO)
            aj = adentro - hacia_j * (RETIRO if m & lados[(i + 2) % 8] else METIDO)
        for k in range(len(franjas) - 1):
            (c0, y0), (c1, y1) = niveles[k], niveles[k + 1]
            color = franjas[k][2]
            abajo, arriba = color if isinstance(color, list) else (color, color)
            if not abierto:
                y1 = min(y1, tope - METIDO)
                if y1 - y0 < 1e-6:
                    continue
                abajo = arriba = cerrado
            esquinas = (c0[i] + ai, y0), (c0[j] + aj, y0), (c1[j] + aj, y1), (c1[i] + ai, y1)
            piezas.append(_cara([(x, y, z) for (x, z), y in esquinas], [abajo, abajo, arriba, arriba], 48))
    return unir(piezas)


def muro(m):
    """Muro interior: zócalo verde agua, pintura crema, cornisa clara y tapa oscura."""
    zocalo, pared, tapa = mezclar('zocalo', 'blanco', 0.16), mezclar('pared', 'blanco', 0.5), a_rgb('tope_muro')
    filo = a_rgb('blanco')
    return _paredes(m, (
        (0.022, 0.00, [oscurecer(zocalo, 0.25), zocalo]),
        (0.022, 0.12, zocalo),
        (0.022, 0.40, aclarar(zocalo, 0.30)),
        (0.000, 0.425, [oscurecer(pared, 0.05), pared]),
        (0.000, 0.75, pared),
        (0.000, 1.13, filo),
        (0.034, 1.16, filo),
        (0.034, 1.27, filo),
        (0.004, 1.30, filo),
        (-0.040, 1.30, tapa),
        (-0.052, 1.285, tapa)), oscurecer(pared, 0.12), tapa)


# Hiladas de ladrillo: dónde se parte cada una. Los medios ladrillos del borde se completan con los del vecino.
HILADAS = ((-0.5, 0.0, 0.5), (-0.5, -0.25, 0.25, 0.5))


def muro_ext(m):
    """Muro exterior: ladrillo sobre base de concreto, remate volado y vidrios rotos encima, como en las tapias del barrio."""
    junta, ladrillo = mezclar('ladrillo_oscuro', 'concreto', 0.35), mezclar('ladrillo', 'arena', 0.16)
    concreto, tapa = a_rgb('concreto_claro'), mezclar('tope_muro', 'concreto_oscuro', 0.35)
    y0, y1, filas = 0.26, 1.84, 8
    piezas = [_paredes(m, (
        (0.035, 0.00, [oscurecer('concreto', 0.25), a_rgb('concreto')]),
        (0.035, 0.22, concreto),
        (0.000, y0, junta),
        (0.000, y1, oscurecer(concreto, 0.10)),
        (0.055, 1.89, concreto),
        (0.055, 2.06, aclarar(concreto, 0.2)),
        (0.015, 2.10, tapa)), mezclar('ladrillo', junta, 0.6), tapa)]
    alto = (y1 - y0) / filas
    fila_tono = (0.06, 0.02, 0.12, 0.07, 0.03, 0.10, 0.09, 0.05)
    for lado, izq, der, giro in ((SUR, OESTE, ESTE, 0), (ESTE, SUR, NORTE, 90)):     # la cámara nunca ve el norte ni el oeste
        if not m & lado:
            continue
        ladrillos = []
        for f in range(filas):
            cortes = HILADAS[f % 2]
            for a, b in zip(cortes, cortes[1:]):
                if a == -0.5:
                    a = -0.5 + (CHAFLAN if m & izq else 0.016 if f % 2 == 0 else 0)
                else:
                    a += 0.016
                if b == 0.5:
                    b = 0.5 - (CHAFLAN if m & der else 0.016 if f % 2 == 0 else 0)
                else:
                    b -= 0.016
                tono = oscurecer(ladrillo, fila_tono[f]) if f % 2 else mezclar(ladrillo, 'naranja', fila_tono[f])
                y = y0 + f * alto
                ladrillos.append(_cara([(a, y + 0.016, 0.506), (b, y + 0.016, 0.506), (b, y + alto - 0.016, 0.506),
                                        (a, y + alto - 0.016, 0.506)], tono))
        piezas.append(unir(ladrillos).girar('y', giro))
    piezas.append(_vidrios())
    return unir(piezas)


def _vidrios() -> Malla:
    """Picos de botella pegados en el remate."""
    azar = np.random.default_rng(5)
    piezas = []
    for i, (x, z) in enumerate(((-0.36, 0.20), (-0.12, -0.20), (0.13, 0.24), (0.37, -0.08))):
        t, alto = azar.uniform(-0.5, 0.5), azar.uniform(0.13, 0.20)
        s, k = math.sin(t) * 0.07, math.cos(t) * 0.07
        vidrio = mezclar('agua', 'blanco', 0.55) if i % 2 else mezclar('verde', 'blanco', 0.45)
        a, b, c = (x - k, 2.09, z + s), (x + k, 2.09, z - s), (x + k * 0.5, 2.10 + alto, z - s * 0.5)
        d = (x + s, 2.09, z - k * 1.2)
        piezas += [_cara(q, tono, 0) for q, tono in (((a, b, c), aclarar(vidrio, 0.3)), ((b, d, c), vidrio), ((d, a, c), vidrio))]
    return unir(piezas).metal(0.8).brillar(0.25)


# ---------------------------------------------------------------- puertas

FRENTE = 0.42       # dónde va la hoja: cerca de la cara sur del muro, para que el muro de al lado no la tape


def _marco(color, abierta) -> Malla:
    """Dos jambas, dintel, umbral y el bombillo: rojo con llave, verde abierta."""
    jamba = caja(0.13, 1.18, 0.24, color, 0.02, en=(0.445, 0, FRENTE)).subdividir(0.45)
    foco = 'luz_verde' if abierta else 'luz_roja'
    return unir(jamba, jamba.espejo(), caja(1.03, 0.17, 0.26, color, 0.025, en=(0, 1.13, FRENTE)),
                caja(0.76, 0.014, 0.20, 'concreto_oscuro', 0.0, en=(0, 0, FRENTE)),
                caja(0.22, 0.12, 0.03, 'tinta', 0.012, en=(0, 1.155, FRENTE + 0.135)),
                esfera(0.05, foco, 8).escalar(1.3, 1, 0.7).mover(0, 1.215, FRENTE + 0.152).brillar())


def _colgar(hoja, abierta) -> Malla:
    """La hoja se modela cerrada, centrada en x, con el grosor en z = 0. Abierta se dobla al norte, contra la jamba oeste."""
    if not abierta:
        return hoja.mover(0, 0.015, FRENTE + 0.03)
    return hoja.escalar(0.94, 1, 1).girar('y', 90).mover(-0.415, 0.015, -0.10)


def puerta_celda(abierta):
    """Reja de barrotes con su caja de cerradura."""
    fierro, claro = a_rgb('acero'), a_rgb('acero_claro')
    barrotes = repetir(cilindro(0.028, 1.08, claro, 7, 0).mover(-0.285, 0.02, 0), 5, x=0.1425)
    travesanos = [caja(0.75, alto, 0.06, fierro, 0.012, en=(0, y, 0)) for y, alto in ((0.03, 0.065), (0.50, 0.075), (1.02, 0.065))]
    hoja = unir(barrotes, travesanos,
                [caja(0.045, 1.06, 0.05, fierro, 0.01, en=(x, 0.03, 0)) for x in (-0.355, 0.355)],
                caja(0.21, 0.25, 0.11, 'mostaza', 0.025, en=(0.245, 0.42, 0)),
                cilindro(0.038, 0.13, 'tinta', 8, 0).girar('x', 90).mover(0.245, 0.565, -0.065),
                caja(0.03, 0.08, 0.13, 'tinta', 0, en=(0.245, 0.475, 0))).metal(0.4)
    return _marco(mezclar('acero_oscuro', 'acero', 0.35), abierta) + _colgar(hoja, abierta)


def puerta_patio(abierta):
    """Portón de lámina mostaza con refuerzo en cruz; el dintel lleva franjas de peligro."""
    lamina, fierro = aclarar('mostaza', 0.12), a_rgb('ladrillo')
    canales = [caja(0.128, 1.04, 0.05, oscurecer(lamina, 0.12 if i % 2 else 0), 0, en=(-0.305 + 0.122 * i, 0.03, 0))
               .subdividir(0.27) for i in range(6)]
    marco = [caja(0.75, 0.085, 0.07, fierro, 0.012, en=(0, y, 0)) for y in (0.02, 1.0)]
    marco += [caja(0.075, 1.07, 0.07, fierro, 0.012, en=(x, 0.02, 0)) for x in (-0.337, 0.337)]
    cruz = [caja(1.10, 0.06, 0.066, fierro, 0.0, en=(0, -0.03, 0)).girar('z', g).mover(0, 0.555, 0) for g in (55, -55)]
    manija = tubo([(0.24, 0.42, 0.03), (0.24, 0.42, 0.085), (0.24, 0.66, 0.085), (0.24, 0.66, 0.03)], 0.022, 'acero_claro', 6)
    z = FRENTE + 0.1315
    franja = [_cara([(x, 1.145, z), (x + 0.08, 1.145, z), (x + 0.135, 1.285, z), (x + 0.055, 1.285, z)], 'tinta')
              for x in (-0.49, -0.32, 0.14, 0.31)]
    return unir(_marco('mostaza', abierta), franja, _colgar(unir(canales, marco, cruz, manija.metal()), abierta))


def puerta_guardias(abierta):
    """Puerta metálica azul con ventanilla y estrella."""
    azul = mezclar('azul_guardia', 'azul', 0.65)
    estrella = [(r * math.sin(i * math.pi / 5), r * math.cos(i * math.pi / 5)) for i, r in enumerate((0.13, 0.058) * 5)]
    vidrio = caja(0.36, 0.22, 0.082, 'luz_fria', 0.0, en=(0, 0.775, 0)).brillar(0.45)
    hoja = unir(caja(0.75, 1.09, 0.055, azul, 0.02, en=(0, 0.01, 0)).subdividir(0.2),
                caja(0.64, 0.17, 0.068, 'acero', 0.012, en=(0, 0.05, 0)).metal(0.6),
                caja(0.46, 0.32, 0.075, 'acero_claro', 0.02, en=(0, 0.725, 0)).metal(0.5), vidrio,
                [caja(0.03, 0.22, 0.09, 'acero_oscuro', 0, en=(x, 0.775, 0)) for x in (-0.06, 0.06)],
                extruir(estrella, 0.075, 'amarillo').mover(-0.08, 0.48, 0),
                caja(0.10, 0.18, 0.075, 'acero', 0.015, en=(0.27, 0.40, 0)).metal(0.6),
                capsula(0.028, 0.18, 'acero_claro', 6).girar('z', 90).mover(0.30, 0.50, 0.062).metal(0.8))
    return _marco(mezclar('azul_guardia', 'azul', 0.25), abierta) + _colgar(hoja, abierta)


# ---------------------------------------------------------------- mallas

PASO = 0.25         # ancho del rombo
TUBO_ALTO = 1.27
PUAS = 1.40


def _tira(a, b, ancho, color, normal) -> Malla:
    """Cinta plana de dos caras entre dos puntos."""
    a, b, normal = (np.asarray(v, dtype=float) for v in (a, b, normal))
    lado = np.cross(normal, b - a)
    lado *= ancho / 2 / max(1e-9, np.linalg.norm(lado))
    q = [a - lado, b - lado, b + lado, a + lado]
    return unir(_cara(q, color, 0), _cara(q[::-1], color, 0))


def _recortar(a, b, x0, x1, y0, y1):
    """Parte del segmento que queda dentro del rectángulo, o None."""
    t0, t1 = 0.0, 1.0
    d = (b[0] - a[0], b[1] - a[1])
    for k, (bajo, alto) in enumerate(((x0, x1), (y0, y1))):
        u, v = sorted(((bajo - a[k]) / d[k], (alto - a[k]) / d[k]))
        t0, t1 = max(t0, u), min(t1, v)
    if t1 - t0 < 1e-6:
        return None
    return [(a[0] + d[0] * t, a[1] + d[1] * t) for t in (t0, t1)]


def _partir(corte, n, sirve):
    """Pedazos del segmento donde `sirve(punto)`, probando n puntos."""
    puntos = [tuple(np.add(corte[0], np.subtract(corte[1], corte[0]) * i / n)) for i in range(n + 1)]
    pedazos, inicio = [], None
    for q, bien in [(q, sirve(q)) for q in puntos] + [(None, False)]:
        if bien:
            inicio, fin = inicio or q, q
        elif inicio:
            if fin != inicio:
                pedazos.append([inicio, fin])
            inicio = None
    return pedazos


def _rombos(x0, x1, color, hueco=None) -> Malla:
    """Tejido de alambre en el plano z = 0, de x0 a x1. `hueco(x, y)`: dónde no hay alambre."""
    y0, y1 = 0.06, TUBO_ALTO
    piezas = []
    for signo in (-1, 1):
        for k in range(-12, 16):
            c = k * PASO
            corte = _recortar((-1, c - signo), (1, c + signo), x0, x1, y0, y1)
            if corte is None:
                continue
            tramos = [corte] if hueco is None else _partir(corte, 60, lambda q: not hueco(*q))
            piezas += [_tira((*a, 0.0), (*b, 0.0), 0.030, color, (0, 0, 1)) for a, b in tramos]
    return unir(piezas)


def _rollo(x0, x1, color, cintas=2) -> Malla:
    """Alambre de púas enrollado: cintas en zigzag que se cruzan, cuatro vueltas por casilla."""
    n = round((x1 - x0) * 8)
    piezas = []
    for signo in (-1, 1)[:cintas]:
        puntos = [(x0 + (x1 - x0) * i / n, PUAS + 0.10 * signo * (1 if i % 2 else -1), 0.03 * signo) for i in range(n + 1)]
        piezas += [_tira(a, b, 0.030, color, (0, 0, 1)) for a, b in zip(puntos, puntos[1:])]
    return unir(piezas)


def _solera(x0, x1) -> Malla:
    """Tubo de arriba y murete de abajo, abiertos en las puntas para seguir en la casilla vecina."""
    r, hz, alto = 0.034, 0.055, 0.07
    lados = [(0, r), (r, 0), (0, -r), (-r, 0)]         # (z, y) del tubo, en rombo
    tubo_alto = [_cara([(x0, TUBO_ALTO + a[1], a[0]), (x0, TUBO_ALTO + b[1], b[0]), (x1, TUBO_ALTO + b[1], b[0]),
                        (x1, TUBO_ALTO + a[1], a[0])], 'acero', 0) for a, b in zip(lados, lados[1:] + lados[:1])]
    perfil = [(-hz, 0), (-hz, alto), (hz, alto), (hz, 0)]
    murete = [_cara([(x0, a[1], a[0]), (x0, b[1], b[0]), (x1, b[1], b[0]), (x1, a[1], a[0])], 'concreto', 0)
              for a, b in zip(perfil, perfil[1:])]
    return unir(tubo_alto).metal(0.5) + unir(murete)


def _tramo(x0, x1, cintas=2) -> Malla:
    """Cerca de x0 a x1: tejido, tubo de arriba, murete y púas."""
    return unir(_rombos(x0, x1, aclarar('acero_claro', 0.15)), _solera(x0, x1), _rollo(x0, x1, a_rgb('acero_claro'), cintas))


def _poste(grueso) -> Malla:
    tono = mezclar('acero_oscuro', 'acero', 0.7)
    return torno([(grueso, 0), (grueso, 0.60), (grueso, 1.34), (grueso * 1.4, 1.34), (0, 1.43)], tono, 6)


def malla(m):
    recta, brazos = m in (NORTE | SUR, ESTE | OESTE), bin(m).count('1')
    cintas = 2 if brazos < 3 else 1       # los cruces ya son densos
    piezas = [_poste(0.038 if recta else 0.055)]
    if m & (ESTE | OESTE):
        piezas.append(_tramo(-0.5 if m & OESTE else 0.0, 0.5 if m & ESTE else 0.0, cintas))
    if m & (NORTE | SUR):
        piezas.append(_tramo(-0.5 if m & NORTE else 0.0, 0.5 if m & SUR else 0.0, cintas if brazos < 4 else 0).girar('y', -90))
    return unir(piezas)


def malla_cortada():
    """Tramo a lo largo de x con un hueco en arco: el tejido abierto hacia el sur como dos cortinas y un jirón de uniforme."""
    ancho, recto, alto = 0.42, 0.40, 1.04

    def borde(y):
        """Media abertura a esa altura."""
        k = np.clip((y - recto) / (alto - recto), 0, 1)
        return ancho * np.sqrt(1 - k * k)
    alambre, claro = aclarar('acero_claro', 0.15), a_rgb('blanco')
    piezas = [_rombos(-0.5, 0.5, alambre, lambda x, y: y < alto and abs(x) < borde(y)), _rollo(-0.5, 0.5, a_rgb('acero_claro'))]
    piezas.append(_solera(-0.5, 0.5))
    cortina = []
    for signo in (-1, 1):
        for k in range(-2, 7):
            corte = _recortar((-1, k * PASO - signo), (1, k * PASO + signo), 0.02, ancho, 0.10, alto)
            for a, b in _partir(corte, 40, lambda q: q[0] < borde(q[1])) if corte else ():
                n = max(1, round(math.dist(a, b) / 0.13))
                puntos = [np.add(a, np.subtract(b, a) * i / n) for i in range(n + 1)]
                cortina += [_tira((*p, 0), (*q, 0), 0.034, claro, (0, 0, 1)) for p, q in zip(puntos, puntos[1:])]

    def abrir(x, y, z):
        bisagra = borde(y)
        t = np.maximum(0, bisagra - x) / 0.42 * 2.9         # se enrosca hacia afuera
        r = 0.42 / 2.9 * 1.25
        return bisagra - r * np.sin(t) * 0.55, y - 0.05 * t / 2.9, r * (1 - np.cos(t))
    piezas.append(unir(cortina).deformar(abrir).simetrica())
    arco = [(ancho, 0.07), (ancho, recto)] + [(float(borde(y)), y) for y in (0.66, 0.86, 0.98)] + [(0.0, alto)]
    arco += [(-x, y) for x, y in arco[-2::-1]]
    piezas.append(tubo([(x, y, 0) for x, y in arco], 0.020, 'cobre', 4))
    piezas.append(_jiron().mover(0.30, 0.88, 0.02))
    huella = mezclar('tierra_clara', 'arena', 0.25)
    piezas.append(_borron(0.0, 0.0, 0.36, 0.46, 0.010, huella, 11, 0.16, 3))
    return unir(piezas)


def _jiron() -> Malla:
    """Trapo que se quedó enganchado en el alambre."""
    puntos = [(-0.07, 0.03), (-0.09, -0.17), (-0.04, -0.12), (-0.01, -0.24), (0.04, -0.13), (0.09, -0.19), (0.07, 0.03)]
    return extruir(puntos, 0.03, 'naranja').deformar(lambda x, y, z: (x, y, z + 0.05 * np.sin(y * 14)))


# ---------------------------------------------------------------- torre

def _viga(a, b, grueso, color, lados=4) -> Malla:
    return tubo([a, b], grueso, color, lados)


def torre():
    """Torre de vigilancia de 2×2 y 4 de alto, centrada en el origen: patas, escalera al sur, garita y reflector al sureste."""
    palo, claro, fierro = a_rgb('madera'), a_rgb('madera_clara'), mezclar('acero_oscuro', 'acero', 0.4)
    piso, d = 2.22, 0.88        # la plataforma pasa por encima del muro exterior (2.10)
    piezas = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            piezas.append(caja(0.30, 0.16, 0.30, 'concreto', 0.03, en=(sx * d, 0, sz * d)))
            piezas.append(tubo([(sx * k, y, sz * k) for k, y in ((d, 0.1), (0.80, 1.1), (0.72, piso))], 0.085, palo, 6))
    for giro in range(4):           # riostras de cada costado
        lado = [_viga((-0.80, 1.12, 0.80), (0.80, 1.12, 0.80), 0.045, claro)]
        for y0, y1, x0, x1 in ((0.22, 1.10, 0.87, 0.80), (1.14, 2.12, 0.80, 0.73)):
            lado += [_viga((-x0, y0, x0), (x1, y1, x1), 0.035, claro), _viga((x0, y0, x0), (-x1, y1, x1), 0.035, claro)]
        piezas.append(unir(lado).girar('y', 90 * giro))
    for i in range(7):              # tablones
        piezas.append(caja(0.27, 0.10, 1.92, claro if i % 2 else palo, 0.018, en=(-0.81 + 0.27 * i, piso, 0)))
    piezas += [caja(1.86, 0.10, 0.12, 'madera_oscura', 0.02, en=(0, piso - 0.09, z)) for z in (-0.70, 0.70)]
    y = piso + 0.10
    escalon = (0.05, 0.47)          # por ahí llega la escalera
    for giro in range(4):           # barandal
        cortes = [(-0.90, 0.90)] if giro else [(-0.90, escalon[0]), (escalon[1], 0.90)]
        for a, b in cortes:
            tramo = [_viga((a, y + h, 0.90), (b, y + h, 0.90), 0.030, fierro, 6) for h in (0.22, 0.44)]
            n = max(1, round((b - a) / 0.45))
            tramo += [cilindro(0.026, 0.45, fierro, 6, 0, en=(a + (b - a) * i / n, y, 0.90)) for i in range(n + 1)]
            piezas.append(unir(tramo).metal(0.4).girar('y', 90 * giro))
    # garita
    m = 0.60
    pared, zocalo = mezclar('pared', 'blanco', 0.5), mezclar('zocalo', 'blanco', 0.16)
    piezas.append(caja(2 * m, 0.26, 2 * m, zocalo, 0.025, en=(0, y, 0)).subdividir(0.6))
    piezas.append(caja(2 * m - 0.03, 0.26, 2 * m - 0.03, pared, 0.02, en=(0, y + 0.25, 0)).subdividir(0.6))
    piezas.append(caja(2 * m + 0.10, 0.05, 2 * m + 0.10, 'blanco', 0.015, en=(0, y + 0.50, 0)))
    alto = 0.58
    vidrio = caja(2 * m - 0.10, alto, 2 * m - 0.10, 'luz_calida', 0, en=(0, y + 0.55, 0))
    piezas.append(vidrio.degradado('mostaza', 'luz_calida', y + 0.55, y + 0.95).brillar(0.5))
    for giro in range(4):
        piezas.append(unir(caja(0.12, alto, 0.12, pared, 0.02, en=(m - 0.06, y + 0.55, m - 0.06)),
                           caja(0.045, alto, 0.05, fierro, 0, en=(0, y + 0.55, m - 0.055))).girar('y', 90 * giro))
    techo = y + 0.55 + alto
    lamina, r, k = mezclar('ladrillo', 'arena', 0.12), 0.75, 0.24
    piezas.append(caja(2 * r, 0.07, 2 * r, oscurecer(lamina, 0.30), 0.02, en=(0, techo, 0)))
    for giro in range(4):           # aguas de zinc oxidado, acanaladas
        n = 7
        for i in range(n):
            a, b = -r + 2 * r * i / n, -r + 2 * r * (i + 1) / n
            tono = lamina if i % 2 else mezclar(lamina, 'oxido' if (i + giro) % 4 else 'arena', 0.28)
            y0, y1 = techo + 0.07, techo + 0.33
            piezas.append(_cara([(a, y0, r), (b, y0, r), (b * k, y1, r * k), (a * k, y1, r * k)], tono, 0).girar('y', 90 * giro))
    piezas.append(caja(2 * r * k + 0.04, 0.06, 2 * r * k + 0.04, oscurecer(lamina, 0.30), 0.02, en=(0, techo + 0.31, 0)))
    # altoparlantes y luz de aviso
    bocina = torno([(0.03, 0), (0.05, 0.10), (0.13, 0.22), (0.14, 0.24), (0.10, 0.22), (0.0, 0.14)], 'acero_claro', 10)
    bocina = bocina.metal(0.4).girar('x', 78).mover(0, techo + 0.40, 0.04)
    piezas += [bocina, bocina.girar('y', 90), cilindro(0.025, 0.15, fierro, 6, 0, en=(0, techo + 0.35, 0)),
               esfera(0.045, 'luz_roja', 8, en=(0, techo + 0.52, 0)).brillar()]
    # escalera
    pie, cima = np.array((0, 0.0, 1.0)), np.array((0, y + 0.30, 0.93))
    for x in (0.11, 0.41):
        piezas.append(_viga(pie + (x, 0, 0), cima + (x, 0, 0), 0.030, fierro, 6))
    for i in range(1, 10):
        q = pie + (cima - pie) * i / 10
        piezas.append(_viga(q + (0.11, 0, 0), q + (0.41, 0, 0), 0.024, 'acero_claro'))
    piezas.append(_reflector().girar('y', 45).mover(0.80, y + 0.46, 0.80))
    piezas.append(unir(cilindro(0.045, 0.09, 'blanco', 8, 0.01), cilindro(0.036, 0.004, 'madera_oscura', 8, 0, en=(0, 0.088, 0)))
                  .mover(-0.40, y + 0.55, m + 0.0))        # el tinto del centinela
    return unir(piezas)


def _reflector() -> Malla:
    """Farol grande que mira a +z y un poco hacia abajo, sobre su horqueta."""
    perfil = [(0, -0.16), (0.10, -0.15), (0.17, -0.05), (0.20, 0.12), (0.225, 0.13), (0.225, 0.17), (0.19, 0.17)]
    tambor = torno(perfil, 'acero_oscuro', 14).metal(0.6)
    lente = torno([(0.19, 0.155), (0.12, 0.185), (0, 0.195)], 'luz_calida', 14).brillar()
    cabeza = (tambor + lente).girar('x', 108).mover(0, 0.26, 0)
    brazos = [caja(0.035, 0.26, 0.07, 'mostaza', 0.01, en=(x, 0.02, 0)) for x in (-0.235, 0.235)]
    return unir(cabeza, brazos, caja(0.50, 0.04, 0.08, 'mostaza', 0.01),
                cilindro(0.05, 0.06, 'acero_oscuro', 8, en=(0, -0.04, 0)))


# ---------------------------------------------------------------- hueco de la celda

BASE_CELDA = mezclar('concreto_claro', 'hueso', 0.25)


def _piedra(x, y, z, lado, color, semilla) -> Malla:
    """Terrón o cascote: caja torcida."""
    azar = np.random.default_rng(semilla)
    giro = azar.uniform(0, 90)
    return (caja(lado, lado * 0.6, lado * azar.uniform(0.7, 1.0), color, lado * 0.16).girar('y', giro)
            .girar('x', azar.uniform(-12, 12)).mover(x, y, z).facetar())


def _boca(radio, irregular, semilla, n=16):
    """Borde irregular del hueco (x, z), con puntos en los mismos ángulos de `_piso_roto`."""
    azar = np.random.default_rng(semilla)
    r = radio * (1 + azar.uniform(-irregular, irregular, n))
    t = np.arange(n) * 2 * math.pi / n
    return [(k * math.sin(f), k * math.cos(f)) for k, f in zip(r, t)]


def _piso_roto(boca, fondo, tierra, suela) -> Malla:
    """Piso de celda con un hueco de borde `boca`: canto de concreto, paredes de tierra y suelo en y = -fondo."""
    n = len(boca)
    piezas = [_juntas((), 0.03, oscurecer(BASE_CELDA, 0.13))]
    marco = []
    for i in range(n):
        s, k = math.sin(2 * math.pi * i / n), math.cos(2 * math.pi * i / n)
        lejos = 0.5 / max(abs(s), abs(k))
        marco.append((round(s * lejos, 9), round(k * lejos, 9)))
    canto = min(0.07, fondo * 0.5)
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = boca[i], boca[j], marco[j], marco[i]
        piezas.append(_cara([(a[0], 0, a[1]), (d[0], 0, d[1]), (c[0], 0, c[1]), (b[0], 0, b[1])], BASE_CELDA))
        filas = [(1.0, 0.0), (1.0, -canto), (0.98, -canto), (0.94, -(canto + fondo) / 2), (0.80, -fondo)]
        tonos = [aclarar('concreto', 0.05), tierra, mezclar(tierra, 'tierra_clara', 0.55), mezclar(tierra, 'tierra_clara', 0.25)]
        for (k0, y0), (k1, y1), tono in zip(filas, filas[1:], tonos):
            esquinas = (a, k0, y0), (b, k0, y0), (b, k1, y1), (a, k1, y1)
            piezas.append(_cara([(q[0] * k, y, q[1] * k) for q, k, y in esquinas], tono, 0))
    piezas.append(_poligono([(x * 0.80, z * 0.80) for x, z in boca], -fondo, suela))
    return unir(piezas)


def _piso_celda_liso() -> Malla:
    return _rect(-0.5, -0.5, 0.5, 0.5, 0, BASE_CELDA) + _juntas((), 0.03, oscurecer(BASE_CELDA, 0.13))


def _cascotes(donde, semilla) -> Malla:
    """Pedazos de piso y de tierra alternados. `donde`: (x, z, lado) de cada uno."""
    tonos = aclarar('concreto_claro', 0.05), 'tierra_clara'
    return unir([_piedra(x, 0.0, z, lado, tonos[i % 2], semilla + i) for i, (x, z, lado) in enumerate(donde)])


def hueco_floja():
    """Una baldosa que baila: medio salida y con la junta comida."""
    losa = caja(0.60, 0.035, 0.60, aclarar(BASE_CELDA, 0.06), 0.012).girar('x', -2.2).mover(0, 0.012, 0)
    raya = _raya([(-0.20, 0.20), (-0.02, 0.10), (0.10, 0.16)], 0.034, 0.0525, 'concreto_oscuro')
    sombra = _rect(-0.33, -0.33, 0.33, 0.33, DETALLE, oscurecer('concreto_oscuro', 0.10))
    return unir(_piso_celda_liso(), unir(losa, raya, sombra).girar('y', 7).mover(0.02, 0, 0),
                _cascotes(((0.39, 0.28, 0.08), (0.42, 0.14, 0.05), (-0.36, -0.36, 0.06)), 0))


# Por golpe: radio de la boca, irregularidad, semilla, fondo, grietas (x, z) y cascotes (x, z, lado)
PICADO = {
    1: (0.17, 0.22, 3, 0.07,
        (((0.12, 0.08), (0.26, 0.10), (0.42, 0.24)), ((-0.10, 0.12), (-0.18, 0.28), (-0.34, 0.36)),
         ((-0.12, -0.08), (-0.30, -0.12), (-0.44, -0.28)), ((0.08, -0.13), (0.12, -0.28), (0.30, -0.42))),
        ((0.28, -0.12, 0.10), (-0.26, 0.06, 0.08), (0.08, 0.27, 0.09), (-0.04, -0.30, 0.06))),
    2: (0.28, 0.16, 8, 0.20,
        (((0.22, 0.14), (0.34, 0.16), (0.46, 0.30)), ((-0.20, 0.20), (-0.28, 0.34), (-0.42, 0.40)),
         ((-0.22, -0.16), (-0.44, -0.30)), ((0.14, -0.24), (0.20, -0.36), (0.36, -0.44))),
        ((0.37, -0.10, 0.14), (-0.36, 0.05, 0.12), (0.06, 0.38, 0.13), (-0.08, -0.38, 0.10), (0.30, 0.34, 0.08))),
    3: (0.375, 0.07, 12, 0.60,
        (((0.30, 0.24), (0.46, 0.38)), ((-0.30, 0.28), (-0.44, 0.44)), ((0.28, -0.30), (0.45, -0.42))),
        ((0.43, -0.16, 0.10), (-0.43, 0.10, 0.11), (0.14, 0.43, 0.10), (-0.42, -0.36, 0.13))),
}


def hueco(golpes):
    """1 y 2: cada vez más picado; 3: abierto, con la escalera asomada."""
    radio, irregular, semilla, fondo, grietas, cascotes = PICADO[golpes]
    piezas = [_piso_roto(_boca(radio, irregular, semilla), fondo, a_rgb('tierra'), aclarar('tierra', 0.08)),
              [_raya(q, 0.038, ENCIMA, oscurecer(BASE_CELDA, 0.42)) for q in grietas], _cascotes(cascotes, 40)]
    if golpes == 2:
        piezas += [_piedra(-0.08, -fondo, -0.06, 0.10, 'tierra_clara', 20), _piedra(0.08, -fondo, 0.02, 0.10, 'tierra_clara', 21)]
    if golpes == 3:
        piezas.append(_escalera((-0.02, -fondo, -0.10), (-0.02, 0.34, -0.33), 0.34, 5))
    return unir(*piezas)


def _escalera(pie, cima, ancho, peldanos) -> Malla:
    """Escalera de palo amarrada, de `pie` a `cima`."""
    pie, cima = np.array(pie), np.array(cima)
    lado = np.array((ancho / 2, 0, 0))
    piezas = [tubo([pie + s * lado, cima + s * lado], 0.034, 'madera_clara', 6) for s in (-1, 1)]
    for i in range(peldanos):
        q = pie + (cima - pie) * (i + 0.7) / peldanos + (0, 0, 0.012)
        piezas.append(tubo([q - lado * 1.22, q + lado * 1.22], 0.028, aclarar('madera_clara', 0.15), 6))
    return unir(piezas)


def hueco_tapado():
    """El hueco bajo un cartón de caja pegado con cinta, con una esquina que no se dejó."""
    carton = mezclar('madera_clara', 'arena', 0.35)
    lamina = caja(0.86, 0.022, 0.80, carton, 0.0).subdividir(0.22)
    lamina = lamina.deformar(lambda x, y, z: (x, y + 0.10 * np.clip((x + z - 0.50) / 0.33, 0, 1) ** 2, z))
    alto = 0.0245
    marca = mezclar('madera_oscura', carton, 0.25)
    flechas = [unir(_cara([(x - 0.075, alto, -0.02), (x + 0.075, alto, -0.02), (x, alto, -0.15)], marca),
                    _rect(x - 0.026, -0.02, x + 0.026, 0.12, alto, marca)) for x in (-0.13, 0.07)]
    raya = _rect(-0.21, 0.155, 0.15, 0.19, alto, marca)
    cinta = mezclar('hueso', 'mostaza', 0.18)
    cintas = [_rect(-0.07, -0.13, 0.07, 0.13, 0, cinta).girar('y', g).mover(x, 0.027, z)
              for x, z, g in ((-0.40, 0.22, 80), (-0.36, -0.36, 40), (0.37, -0.36, -40))]
    doblez = _rect(-0.43, -0.215, 0.43, -0.195, alto, oscurecer(carton, 0.18))
    tapa = unir(lamina, flechas, raya, cintas, doblez).escalar(0.92, 1, 0.92).girar('y', -5).mover(0, 0.012, 0)
    asomo = _borron(0.31, 0.32, 0.14, 0.12, DETALLE, 'tierra_oscura', 8, 0.15, 3)       # lo que delata al hueco
    return unir(_piso_celda_liso(), tapa, asomo, _piedra(-0.46, 0, -0.10, 0.06, 'tierra_clara', 3))


# ---------------------------------------------------------------- subsuelo

ALTO_TIERRA = 0.8
TIBIEZA = 0.22      # algo de luz propia: bajo tierra siempre es de noche y la tierra se vería negra
SUELO_TUNEL = mezclar('tierra', 'tierra_clara', 0.72)


def _tibio(*piezas) -> Malla:
    malla = unir(*piezas)
    return malla._con(b=np.maximum(malla.b, TIBIEZA))


def _terron(tapa) -> Malla:
    """Bloque de 1×1×0.8 con capas en los costados y el borde de arriba apenas matado, para contar casillas al cavar."""
    t = [mezclar('tierra', 'tierra_clara', k) for k in (0.05, 0.25, 0.50, 0.85)]
    capas = ((0.0, 0.00, [t[0], t[1]]), (0.0, 0.22, t[1]), (0.0, 0.34, t[2]), (0.0, 0.62, t[3]),
             (0.0, 0.77, aclarar(tapa, 0.10)), (-0.03, ALTO_TIERRA, tapa))
    piezas = []
    for giro in range(4):
        franjas = capas if giro < 2 else (capas[0], *capas[-2:])        # la cámara nunca ve el norte ni el oeste
        for (d0, y0, color), (d1, y1, _) in zip(franjas, franjas[1:]):
            abajo, arriba = color if isinstance(color, list) else (color, color)
            a, b = 0.5 + d0, 0.5 + d1
            cara = _cara([(-a, y0, a), (a, y0, a), (b, y1, b), (-b, y1, b)], [abajo, abajo, arriba, arriba], 0)
            piezas.append(cara.girar('y', 90 * giro))
    return unir(piezas, _rect(-0.47, -0.47, 0.47, 0.47, ALTO_TIERRA, tapa))


def _piedras_de_costado(semilla) -> Malla:
    """Piedritas a ras en las caras sur y este."""
    azar = np.random.default_rng(semilla)
    piezas = []
    for giro in (0, 90):
        for x, y in ((-0.26, 0.17), (0.20, 0.46)):
            r, t = azar.uniform(0.05, 0.08), np.arange(6) * math.pi / 3 + azar.uniform(0, 1)
            puntos = [(x + r * 1.3 * k, y + r * s, 0.503) for k, s in zip(np.cos(t), np.sin(t))]
            piezas.append(_cara(puntos, mezclar('concreto', 'tierra_clara', 0.35)).girar('y', giro))
    return unir(piezas)


TAPA_TIERRA = mezclar('tierra_clara', 'arena', 0.42)


def _guijarro(x, y, z, r, color) -> Malla:
    return cilindro(r, r * 0.7, color, 6, 0, r * 0.55).escalar(1.25, 1, 0.9).girar('y', x * 500).mover(x, y, z)


def tierra(v):
    y = ALTO_TIERRA
    piezas = [_terron(TAPA_TIERRA), _piedras_de_costado(3 + v)]
    if v == 0:
        piezas.append(_borron(0.10, 0.08, 0.27, 0.22, y + 0.004, aclarar(TAPA_TIERRA, 0.035), 9, 0.25, 4))
        piezas.append(_guijarro(-0.18, y, 0.26, 0.045, mezclar('concreto_claro', TAPA_TIERRA, 0.45)))
    else:
        raiz = mezclar('madera_oscura', TAPA_TIERRA, 0.30)
        piezas.append(_raya([(-0.47, -0.20), (-0.20, -0.12), (0.02, -0.22), (0.26, -0.10)], 0.06, y + 0.006, raiz))
        piezas.append(_raya([(-0.20, -0.12), (-0.08, 0.06), (0.04, 0.10)], 0.045, y + 0.006, raiz))
        piezas += [_guijarro(x, y, z, r, 'concreto_claro') for x, z, r in ((0.30, 0.20, 0.07), (0.20, 0.31, 0.045))]
        lombriz = [(-0.32 + 0.045 * i, y + 0.018 + 0.028 * (i % 2), 0.26 + 0.05 * math.sin(i * 1.5)) for i in range(5)]
        piezas.append(tubo(lombriz, 0.024, 'rosado', 5))
    return _tibio(piezas)


def tierra_roca():
    """Bloque con una piedra que no se deja cavar."""
    gris, y = mezclar('concreto', 'acero', 0.35), ALTO_TIERRA
    azar = np.random.default_rng(9)
    n = 9
    filas = ((0.44, y - 0.01, 0.10), (0.42, y + 0.11, 0.09), (0.26, y + 0.20, 0.12))
    anillos = [[(r * (1 + azar.uniform(-k, k)) * math.sin(2 * math.pi * i / n), h + azar.uniform(-0.02, 0.02) * (h > y),
                 r * (1 + azar.uniform(-k, k)) * math.cos(2 * math.pi * i / n)) for i in range(n)] for r, h, k in filas]
    piezas = [_terron(TAPA_TIERRA)]
    for f, (a, b) in enumerate(zip(anillos, anillos[1:])):
        for i in range(n):
            j = (i + 1) % n
            tono = mezclar(gris, 'blanco', 0.10 + 0.18 * f + azar.uniform(-0.05, 0.05))
            piezas.append(_cara([a[i], a[j], b[j], b[i]], tono, 0))
    piezas.append(_cara(anillos[-1], mezclar(gris, 'blanco', 0.45), 0))
    for giro in (0, 90):        # la piedra también asoma por los costados
        lado = [(-0.36, 0.14), (0.08, 0.06), (0.38, 0.20), (0.36, 0.52), (0.02, 0.64), (-0.34, 0.48)]
        piezas.append(_cara([(x, h, 0.504) for x, h in lado], mezclar(gris, 'tierra', 0.12), 0).girar('y', giro))
        claro = [(-0.30, 0.34), (0.05, 0.28), (0.02, 0.60), (-0.30, 0.46)]
        piezas.append(_cara([(x, h, 0.508) for x, h in claro], mezclar(gris, 'blanco', 0.22), 0).girar('y', giro))
    piezas.append(_raya([(-0.12, 0.10), (0.02, -0.02), (0.12, 0.02)], 0.03, y + 0.235, oscurecer(gris, 0.35)))
    return _tibio(piezas)


def _piso_tunel() -> Malla:
    claro = aclarar(SUELO_TUNEL, 0.09)
    return unir(_rect(-0.5, -0.5, 0.5, 0.5, 0, SUELO_TUNEL), _borron(0.04, -0.02, 0.33, 0.29, 0.003, claro, 9, 0.18, 6))


def tunel(v):
    piezas = [_piso_tunel(), _guijarro(0.38, 0, -0.36, 0.05, 'concreto'), _guijarro(-0.40, 0, 0.30, 0.04, 'tierra_clara')]
    if v:       # un cabo de vela en el rincón
        x, z = -0.36, -0.36
        halo = _borron(x + 0.05, z + 0.05, 0.19, 0.19, 0.006, mezclar('luz_calida', SUELO_TUNEL, 0.60), 10, 0.05, 1)
        piezas += [halo.deformar(lambda a, b, c: (np.maximum(a, -0.5), b, np.maximum(c, -0.5))).brillar(0.35),
                   cilindro(0.085, 0.025, 'acero', 9, 0.008, en=(x, 0, z)).metal(0.5),
                   cilindro(0.042, 0.13, 'blanco', 8, 0.01, en=(x, 0.02, z)).brillar(0.25),
                   torno([(0, 0), (0.030, 0.035), (0.018, 0.075), (0, 0.12)], 'luz_calida', 7, en=(x, 0.155, z)).brillar()]
    else:
        piezas += [_guijarro(-0.30, 0, -0.38, 0.045, 'concreto')]
    return _tibio(piezas)


def tunel_escalera():
    """Debajo del hueco: la escalera contra la pared norte y la luz que cae en el piso."""
    halo = [_borron(0.02, 0.08, r, r * 0.88, y, mezclar(SUELO_TUNEL, 'luz_calida', k), 14, 0.03, 1).brillar(b)
            for r, y, k, b in ((0.45, 0.005, 0.38, 0.25), (0.33, 0.008, 0.78, 0.55))]
    return _tibio(_piso_tunel(), halo, _escalera((0.0, 0.0, -0.24), (0.0, 1.42, -0.42), 0.42, 7),
                _piedra(0.38, 0, 0.32, 0.10, 'concreto_claro', 60), _piedra(-0.40, 0, 0.20, 0.08, 'concreto_claro', 61))


def puntal():
    """Marco de palos que sostiene el techo del túnel, con un farol. Se cruza de norte a sur; bajo la viga hay 1.56 libres."""
    palo, oscuro = a_rgb('madera_clara'), a_rgb('madera')
    poste = unir(cilindro(0.062, 1.58, palo, 8, 0.012, 0.055, en=(0.43, 0, 0)),
                 caja(0.135, 0.05, 0.16, oscuro, 0.012, en=(0.43, 0, 0)))
    codo = tubo([(0.41, 1.24, 0), (0.20, 1.60, 0)], 0.038, oscuro, 6)
    viga = cilindro(0.075, 1.0, palo, 8, 0.012).girar('z', -90).mover(-0.5, 1.635, 0)
    amarre = torno([(0.072, 0), (0.082, 0.02), (0.082, 0.07), (0.072, 0.09)], 'hueso', 8).mover(0.418, 1.45, 0)
    farol = unir(tubo([(0, 0.24, -0.10), (0, 0.27, 0), (0, 0.20, 0.0)], 0.014, 'acero_oscuro', 5),
                 cilindro(0.065, 0.035, 'rojo_oscuro', 8, 0.008),
                 cilindro(0.048, 0.11, 'luz_calida', 8, 0, en=(0, 0.03, 0)).brillar(),
                 cilindro(0.068, 0.06, 'rojo_oscuro', 8, 0.008, 0.025, en=(0, 0.135, 0))).mover(-0.42, 0.98, 0.15)
    return _tibio(poste, poste.espejo(), codo, codo.espejo(), viga, amarre, amarre.espejo(), farol)


# ---------------------------------------------------------------- lista

ZONAS = {'celda': piso_celda, 'pasillo': piso_pasillo, 'comedor': piso_comedor, 'cocina': piso_cocina,
         'taller': piso_taller, 'lavanderia': piso_lavanderia, 'guardias': piso_guardias, 'patio': piso_patio,
         'tierra': piso_tierra, 'afuera': piso_afuera}

MODELOS = {f'piso_{z}_{v}': partial(piso, v) for z, piso in ZONAS.items() for v in (0, 1)}
MODELOS.update({f'muro_{m}': partial(muro, m) for m in range(16)})
MODELOS.update({f'muro_ext_{m}': partial(muro_ext, m) for m in range(16)})
for _nombre, _puerta in (('celda', puerta_celda), ('patio', puerta_patio), ('guardias', puerta_guardias)):
    MODELOS[f'puerta_{_nombre}'] = partial(_puerta, False)
    MODELOS[f'puerta_{_nombre}_abierta'] = partial(_puerta, True)
MODELOS.update({f'malla_{m}': partial(malla, m) for m in range(16)})
MODELOS.update({
    'malla_cortada': malla_cortada, 'torre': torre, 'puntal': puntal,
    'hueco_0': hueco_floja, 'hueco_1': partial(hueco, 1), 'hueco_2': partial(hueco, 2), 'hueco_3': partial(hueco, 3),
    'hueco_tapado': hueco_tapado, 'tierra_0': partial(tierra, 0), 'tierra_1': partial(tierra, 1), 'tierra_roca': tierra_roca,
    'tunel_0': partial(tunel, 0), 'tunel_1': partial(tunel, 1), 'tunel_escalera': tunel_escalera,
})

# Los huecos bajan de y = 0 y traen su propio piso: el piso supuesto del empaquetado los pondría negros.
SIN_PISO = ('hueco_0', 'hueco_1', 'hueco_2', 'hueco_3', 'hueco_tapado')
