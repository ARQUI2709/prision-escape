"""Pelo, barbas, narices, gafas y sombreros para las cabezas de los cuerpos con texturas.

Las piezas se modelan sobre la superficie real de la cabeza (`radio`, sacado de los GLB) y en su sitio: escena/rostro.js las cuelga del
hueso de la cabeza sin moverlas. Lo que va del color del pelo o de la piel se modela en BLANCO y se tiñe en el juego.
Direcciones en grados desde CENTRO: `t` gira alrededor (0 frente, 90 izquierda del personaje) y `f` sube (0 los ojos, 90 la coronilla).
"""
import json
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

from .malla import Malla, aro, cilindro, elipsoide, esfera, torno, tubo, unir
from .paleta import a_rgb

CAMUFLADO = ('#22386a', '#34548c', '#5a80b8', '#8dabd6')
CENTRO = np.array([0, 1.2, 0.01])
BLANCO = '#ffffff'
CUERPOS = ('preso-juego', 'guardia-juego')
BORDE, CAIDA = 1.265, 0.40      # todo sombrero termina en el plano y = BORDE + CAIDA·z; por encima, escena/rostro.js corta el pelo
OJO = (24, 0.5)                 # dónde está el ojo izquierdo; el mismo que en escena/rostro.js
PASO = 5


# ---------------------------------------------------------------- superficies

def lienzo(puntos, color) -> Malla:
    """Superficie de una cuadrícula de puntos (filas, columnas, 3). Los triángulos salen de a dos por cuadro."""
    q = np.asarray(puntos, dtype=float)
    a, b, c, d = q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]
    return Malla(np.stack([a, b, c, a, c, d], 2).reshape(-1, 3, 3), a_rgb(color), angulo=60)


def camuflar(malla: Malla, semilla=0) -> Malla:
    """Pinta cada cuadro de un `lienzo` con uno de los cuatro azules, en manchas de borde pixelado."""
    centro = malla.p.reshape(-1, 6, 3).mean(1) + semilla * 1.7
    x, y, z = centro.T * 21
    ruido = (np.sin(x + 1.3 * np.sin(y * 1.1)) + np.sin(y * 1.2 + 1.5 * np.sin(z * 0.9 + x * 0.4)) + np.sin(z * 1.1 - x * 0.7))
    ruido += np.random.default_rng(semilla + 5).uniform(-0.9, 0.9, len(ruido))
    tono = np.searchsorted([-1.0, 0.35, 1.45], ruido)
    color = np.array([a_rgb(c) for c in CAMUFLADO])[tono]
    return malla._con(c=np.broadcast_to(np.repeat(color, 2, 0)[:, None], malla.p.shape))


# ---------------------------------------------------------------- la cabeza

def direccion(t, f):
    t, f = np.radians(t), np.radians(f)
    return np.stack(np.broadcast_arrays(np.sin(t) * np.cos(f), np.sin(f), np.cos(t) * np.cos(f)), -1)


def leer_cabeza(cuerpo: str) -> np.ndarray:
    """Triángulos (n, 3, 3) de la cabeza de un GLB."""
    datos = (Path(__file__).parent / f'{cuerpo}.glb').read_bytes()
    largo = struct.unpack('<I', datos[12:16])[0]
    gltf, crudo = json.loads(datos[20:20 + largo]), datos[28 + largo:]

    def leer(i):
        a = gltf['accessors'][i]
        ancho = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(crudo, {5126: '<f4', 5123: '<u2', 5121: 'u1'}[a['componentType']], a['count'] * ancho,
                             gltf['bufferViews'][a['bufferView']].get('byteOffset', 0)).reshape(-1, ancho)
    pieza = gltf['meshes'][0]['primitives'][0]
    p, hueso, peso = (leer(pieza['attributes'][n]) for n in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'))
    cual = [gltf['nodes'][n]['name'] for n in gltf['skins'][0]['joints']].index('cabeza')
    caras = leer(pieza['indices']).reshape(-1, 3)
    suya = ((hueso == cual) * peso).sum(1) > 0.5
    return p[caras[suya[caras].all(1)]].astype(float)


def lanzar(triangulos, d) -> float:
    """Distancia de CENTRO a la superficie en la dirección `d`; nan si por ahí no hay cabeza (el cuello)."""
    a, e1, e2 = triangulos[:, 0] - CENTRO, triangulos[:, 1] - triangulos[:, 0], triangulos[:, 2] - triangulos[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    det = np.where(np.abs(det) > 1e-12, det, np.inf)
    u = -(a * h).sum(1) / det
    k = np.cross(-a, e1)
    v, lejos = k @ d / det, (e2 * k).sum(1) / det
    golpe = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (lejos > 0) & np.isfinite(det)
    return lejos[golpe].max() if golpe.any() else np.nan


@lru_cache(None)
def _tabla() -> np.ndarray:
    """Radio por dirección, sin orejas: el mayor de los cuerpos. Filas f de −90 a 90, columnas t de 0 a 355."""
    f, t = np.arange(-90, 91, PASO), np.arange(0, 360, PASO)
    tablas = []
    for cuerpo in CUERPOS:
        cabeza = leer_cabeza(cuerpo)
        tablas.append([[lanzar(cabeza, direccion(b, a)) for b in t] for a in f])
    r = np.fmax(*np.array(tablas))
    for i, a in enumerate(f):
        if -30 <= a <= 5:               # tapa las orejas uniendo lo que hay a cada lado
            for x0, x1 in ((70, 115), (245, 290)):
                dentro = (t > x0) & (t < x1)
                r[i, dentro] = np.interp(t[dentro], (x0, x1), (r[i, t == x0][0], r[i, t == x1][0]))
    for j in range(len(t)):             # hacia el cuello, sigue el último radio conocido
        bien = np.isfinite(r[:, j])
        r[:, j] = np.interp(f, f[bien], r[bien, j])
    return r


def radio(t, f) -> np.ndarray:
    tabla = _tabla()
    t, f = np.broadcast_arrays(np.asarray(t, float) % 360 / PASO, (np.clip(f, -90, 90) + 90) / PASO)
    i, j = np.minimum(f.astype(int), len(tabla) - 2), t.astype(int) % tabla.shape[1]
    y, x, k = f - i, t - t.astype(int), (j + 1) % tabla.shape[1]
    return (tabla[i, j] * (1 - x) + tabla[i, k] * x) * (1 - y) + (tabla[i + 1, j] * (1 - x) + tabla[i + 1, k] * x) * y


def sobre(t, f, alto=0.0) -> np.ndarray:
    """Punto a `alto` de la superficie."""
    return CENTRO + direccion(t, f) * (radio(t, f) + alto)[..., None]


def plano(y0=BORDE, caida=CAIDA):
    """Función t → f donde la superficie corta el plano y = y0 + caida·z."""
    alturas = np.linspace(-60, 89, 299)

    def limite(t):
        t = np.asarray(t, float)
        p = sobre(t[..., None], alturas)
        return alturas[np.argmin(np.abs(p[..., 1] - y0 - caida * p[..., 2]), -1)]
    return limite


def puntos(*pares):
    """Función t → f que une puntos (t, f), igual a los dos lados. De 0 (frente) a 180 (nuca)."""
    x, y = np.array(pares, float).T
    return lambda t: np.interp(np.abs((np.asarray(t, float) + 180) % 360 - 180), x, y)


# ---------------------------------------------------------------- constructores

def cascaron(limite, grosor, color=BLANCO, columnas=30, filas=8, t0=0.0, t1=360.0, tope=None) -> Malla:
    """Capa que cubre la cabeza desde `limite(t)` hasta la coronilla (o `tope(t)`), con el borde metido en la piel.
    `grosor` es un número o una función (t, f, s), con s de 0 en el borde a 1 arriba."""
    t = np.linspace(t0, t1, columnas + 1)
    abajo, arriba = limite(t), np.full(len(t), 90.0) if tope is None else tope(t)
    capas = [sobre(t, abajo, -0.012)]
    for s in np.linspace(0, 1, filas) ** 1.15:
        f = abajo + (arriba - abajo) * s
        capas.append(sobre(t, f, grosor(t, f, s) if callable(grosor) else np.full(len(t), grosor)))
    if tope is not None:
        capas.append(sobre(t, arriba, -0.012))
    return _limpiar(lienzo(capas, color))


def _limpiar(malla: Malla) -> Malla:
    area = np.linalg.norm(np.cross(malla.p[:, 1] - malla.p[:, 0], malla.p[:, 2] - malla.p[:, 0]), axis=1)
    return malla._con(**{campo: getattr(malla, campo)[area > 1e-9] for campo in 'pcbma'})


def apuntar(malla: Malla, t, f, alto=0.0) -> Malla:
    """Lleva una pieza modelada hacia +y a la superficie, mirando hacia afuera."""
    return malla.girar('x', 90 - f).girar('y', t).mover(*sobre(t, f, alto))


def repartidos(cuantos, limite, separa=0.0):
    """Direcciones (t, f) parejas sobre el cuero cabelludo, por encima de `limite` + `separa`."""
    i = np.arange(cuantos * 4) + 0.5
    f = np.degrees(np.arcsin(1 - 2 * i / len(i)))
    t = (i * 137.508) % 360
    return [(a, b) for a, b in zip(t, f) if b > limite(a) + separa]


def mechon(camino, radios, color=BLANCO, lados=8, ancho=1.0, pasos=6) -> Malla:
    """Mechón curvo que sigue tres puntos (raíz, tirón y punta). `radios` de la raíz a la punta; `ancho` lo aplana (x menor que 1)."""
    a, b, c = (np.asarray(p, float) for p in camino)
    s = np.linspace(0, 1, pasos + 1)
    eje = ((1 - s) ** 2)[:, None] * a + (2 * s * (1 - s))[:, None] * b + (s ** 2)[:, None] * c
    va = np.gradient(eje, axis=0)
    va /= np.linalg.norm(va, axis=1)[:, None]
    lado = np.cross(va, direccion(0, 0) if abs(va[0, 2]) < 0.9 else np.array([0, 1.0, 0]))
    lado /= np.linalg.norm(lado, axis=1)[:, None]
    fondo = np.cross(lado, va)
    r = np.interp(s, np.linspace(0, 1, len(radios)), radios)
    g = np.linspace(0, 2 * np.pi, lados + 1)
    return _limpiar(lienzo(eje[:, None] + r[:, None, None] * (np.sin(g)[None, :, None] * lado[:, None] * ancho + np.cos(g)[None, :, None] * fondo[:, None]), color))


# ---------------------------------------------------------------- pelo

LINEA = ((0, 47), (35, 43), (52, 30), (66, 14), (82, 12), (100, 10), (112, -14), (180, -22))      # frente, patilla, oreja, nuca


def pelo_corto():
    """Peinado hacia atrás, con copete y surcos de peine."""
    def grosor(t, f, s):
        d = direccion(t, f)
        copete = 0.034 * np.exp(-((d[..., 0] - 0.12) / 0.42) ** 2) * np.exp(-((f - 58) / 17) ** 2) * (d[..., 2] > 0)
        surcos = 0.007 * np.abs(np.sin(d[..., 0] * 9)) * np.clip((f - 25) / 25, 0, 1)
        return 0.010 + 0.012 * np.clip(s * 2.2, 0, 1) + copete + surcos
    return cascaron(puntos(*LINEA), grosor, columnas=48, filas=12)


def pelo_rizado():
    limite = puntos(*LINEA)
    bolas = []
    for n, (t, f) in enumerate(repartidos(40, limite, 7)):
        r = 0.040 + 0.008 * ((n * 7) % 5) / 4
        bolas.append(esfera(r, BLANCO, 6).girar('x', n * 47).girar('z', n * 71).mover(*sobre(t, f, 0.022)))
    return unir(cascaron(limite, 0.018, columnas=24, filas=5), bolas)


def pelo_puntas():
    """Mechones grandes peinados hacia arriba y un poco hacia el lado, sobre una base pareja."""
    mechones = []
    #        t     f   largo  radio
    for t, f, largo, radio in ((-34, 58, 0.105, 0.044), (-4, 60, 0.125, 0.048), (28, 57, 0.105, 0.044),
                               (-78, 62, 0.095, 0.046), (72, 60, 0.095, 0.046), (0, 86, 0.130, 0.056),
                               (-130, 60, 0.090, 0.048), (180, 62, 0.100, 0.052), (128, 60, 0.090, 0.048)):
        raiz = sobre(t, f, -0.012)
        sale = direccion(t, f) * (1, 0.7, 1) + (0, 0.45, 0)
        tiron = raiz + sale * largo * 0.60
        punta = raiz + sale * largo * 0.78 + np.array([0.040, 0.030, 0.012])
        mechones.append(mechon((raiz, tiron, punta), (radio * 1.35, radio * 0.95, radio * 0.48, 0.001)))
    return unir(cascaron(puntos(*LINEA), lambda t, f, s: 0.010 + 0.024 * np.clip(s * 1.6, 0, 1), columnas=36, filas=7), mechones)


def pelo_trenzas():
    """Surcos pegados a la cabeza y trenzas que cuelgan por detrás."""
    def grosor(t, f, s):
        d = direccion(t, f)
        return 0.008 + 0.017 * np.abs(np.sin(d[..., 0] * 11)) ** 0.7
    trenzas = []
    for t in (-150, -122, -94, 94, 122, 150, 180):
        arriba, afuera = sobre(t, -8, 0.010), direccion(t, 0)
        y = np.linspace(arriba[1] + 0.02, 1.045, 25)
        baja = np.linspace(0, 1, 25)
        x, z = (arriba[k] + afuera[k] * 0.022 * np.sin(np.pi * baja * 0.6) for k in (0, 2))
        r = 0.0180 + 0.0040 * np.cos(np.arange(25) * np.pi / 2) - 0.004 * baja
        g = np.linspace(0, 2 * np.pi, 8)
        trenzas.append(_limpiar(lienzo([np.column_stack([a + q * np.sin(g), np.full(8, b), c + q * np.cos(g)])
                                        for a, b, c, q in zip(x[::-1], y[::-1], z[::-1], np.append(r[:0:-1], 0.004))], BLANCO)))
        trenzas.append(esfera(0.013, BLANCO, 6).mover(x[-1], y[-1], z[-1]))
    return unir(cascaron(puntos(*LINEA), grosor, columnas=60, filas=8), trenzas)


def pelo_cresta():
    """Rapado a los lados y una cresta de la frente a la nuca."""
    puntas = []
    for f, largo in ((57, 0.080), (69, 0.110), (82, 0.130), (98, 0.130), (114, 0.120), (130, 0.105), (146, 0.085), (162, 0.060)):
        t, g = (0, f) if f <= 90 else (180, 180 - f)
        raiz, sale = sobre(t, g, -0.012), direccion(t, g)
        atras = np.array([0, 0.004, -0.028])
        puntas.append(mechon((raiz, raiz + sale * largo * 0.7, raiz + sale * largo + atras), (0.050, 0.046, 0.030, 0.001), ancho=0.46))
    return unir(cascaron(puntos(*LINEA), 0.011, columnas=36, filas=8), puntas)


def pelo_afro():
    def grosor(t, f, s):
        d = direccion(t, f) * 13
        motas = 0.007 * np.sin(d[..., 0] + 1) * np.sin(d[..., 1] * 1.2) * np.sin(d[..., 2] + 2)
        return 0.012 + (0.092 + motas) * np.sqrt(np.clip(s * 2.6, 0, 1))
    return cascaron(puntos(*LINEA), grosor, columnas=40, filas=13)


def pelo_largo():
    limite = puntos((0, 47), (25, 44), (45, 24), (62, -8), (80, -34), (110, -48), (180, -52))

    def grosor(t, f, s):
        ondas = 0.007 * np.sin(np.radians(t) * 11) * np.clip(1 - s, 0, 1)
        lado = np.clip((np.abs((t + 180) % 360 - 180) - 45) / 30, 0, 1)
        return 0.020 + (0.026 * lado * np.clip(1.25 - s, 0, 1)) + ondas
    return cascaron(limite, grosor, columnas=44, filas=11)


# ---------------------------------------------------------------- cara

def nariz_normal():
    return elipsoide(0.024, 0.027, 0.026, BLANCO, 10).mover(*sobre(0, -9, 0.004))


def nariz_chata():
    p = sobre(0, -10, 0)
    return unir(elipsoide(0.030, 0.020, 0.019, BLANCO, 10).mover(*p),
                [elipsoide(0.017, 0.014, 0.014, BLANCO, 8).mover(p[0] + x, p[1] - 0.003, p[2] - 0.003) for x in (-0.022, 0.022)])


def nariz_larga():
    """Una sola gota: nace fina entre los ojos y termina redonda y salida."""
    filas = []
    g = np.linspace(0, 2 * np.pi, 13)
    #                grados, medio ancho, cuánto sale
    for f, ancho, sale in ((-17.5, 0.002, 0.004), (-17, 0.015, 0.022), (-14.5, 0.023, 0.041), (-11, 0.025, 0.048), (-7, 0.021, 0.041),
                           (-3, 0.016, 0.028), (1, 0.012, 0.015), (5, 0.009, 0.005), (8, 0.004, -0.004)):
        x, y, z = sobre(0, f, 0)
        filas.append(np.column_stack([ancho * np.sin(g), np.full(13, y), z - 0.008 + (sale + 0.008) * np.cos(g) * np.where(np.cos(g) > 0, 1, 0.3)]))
    return _limpiar(lienzo(filas, BLANCO))


def barba_larga():
    arriba = puntos((0, -37), (18, -35), (30, -24), (48, -17), (66, -2), (78, 8))
    abajo = puntos((0, -64), (40, -60), (66, -30), (78, -4))

    def grosor(t, f, s):
        centro = np.exp(-(((t + 180) % 360 - 180) / 34) ** 2)
        return (0.010 + 0.034 * centro + 0.005 * np.sin(np.radians(t) * 13)) * np.sqrt(np.clip(np.sin(np.pi * (0.12 + 0.88 * s)), 0.15, 1))
    barba = cascaron(abajo, grosor, columnas=26, filas=8, t0=-78, t1=78, tope=arriba)
    return unir(barba, _bigote())


def _bigote():
    lado = tubo([sobre(t, f, a) for t, f, a in ((1, -17.5, 0.008), (9, -18.5, 0.009), (18, -23, 0.006), (24, -28, 0.002))], 0.012, BLANCO, 7)
    return lado.simetrica()


# ---------------------------------------------------------------- gafas

def _gafas(montura, lente=None, grueso=0.0060, r=0.050):
    t, f = OJO
    centro = sobre(t, f, 0.016)
    aros = aro(r, grueso, montura, 18, 6).girar('x', 90)
    if lente:
        aros = unir(aros, cilindro(r, 0.006, lente, 18, 0.002).girar('x', 90).metal(0.9))
    ojo = aros.girar('y', t * 0.62).mover(*centro)
    borde = centro + (r * np.cos(np.radians(t * 0.62)), 0.008, -r * np.sin(np.radians(t * 0.62)))
    patilla = tubo([borde, sobre(62, 3, 0.014), sobre(80, 5, 0.012), sobre(98, 3, 0.010)], grueso * 0.9, montura, 5)
    dentro = centro - (r * np.cos(np.radians(t * 0.62)) - 0.002, -0.010, -r * np.sin(np.radians(t * 0.62)))
    puente = tubo([dentro, (0, dentro[1] + 0.006, dentro[2] + 0.006), dentro * (-1, 1, 1)], grueso, montura, 6)
    return unir(unir(ojo, patilla).simetrica(), puente).metal(0.4)


def gafas_redondas():
    return _gafas('#2b2a33')


def gafas_parche():
    """Parche negro en el ojo izquierdo, con la tira inclinada alrededor de la cabeza."""
    t0, f0 = OJO
    x, y = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 2 * np.pi, 19))
    sale = 0.012 + 0.014 * np.sqrt(1 - x ** 2 * 0.98)
    forma = 1 + 0.10 * np.sin(y)                      # más ancho arriba
    parche = lienzo(sobre(t0 + np.degrees(x * forma * 0.050 * np.cos(y) / 0.18), f0 + np.degrees(x * 0.050 * np.sin(y) / 0.19), sale), '#26252c')
    borde = lienzo(np.stack([sobre(t0 + np.degrees(forma[:, -1] * 0.050 * np.cos(y[:, 0]) / 0.18), f0 + np.degrees(0.050 * np.sin(y[:, 0]) / 0.19), a)
                             for a in (0.014, -0.006)], 1), '#26252c')
    t = np.linspace(0, 360, 41)
    tira = tubo(sobre(t, f0 + 26 * np.sin(np.radians(t0 - t)), 0.004)[:-1], 0.0055, '#26252c', 5, cerrado=True)
    return unir(parche, borde, tira)


def gafas_oscuras():
    return _gafas('#c79a3a', '#1d1e26', 0.0055, 0.053)


# ---------------------------------------------------------------- sombreros

def sombrero_lana():
    limite = plano()

    def grosor(t, f, s):
        canal = 0.0035 * np.sign(np.sin(np.radians(t) * 18))
        return 0.034 + canal + 0.030 * np.clip(s - 0.55, 0, 1)
    gorro = cascaron(limite, grosor, '#b5483a', 72, 7)
    vuelta = cascaron(lambda t: limite(t) - 3, lambda t, f, s: 0.053 + 0.003 * np.sin(np.radians(t) * 18), '#d8d0bd', 72, 4,
                      tope=lambda t: limite(t) + 16)
    return unir(gorro, vuelta, esfera(0.042, '#d8d0bd', 9).mover(0, CENTRO[1] + 0.275, 0.0))


def sombrero_vueltiao():
    """Caña trenzada en crema y negro, de ala ancha."""
    limite = plano()
    crema, negro = '#e9dcb8', '#2a2522'
    copa = [cascaron(lambda t, a=a: limite(t) + a, lambda t, f, s: 0.034 + 0.016 * np.clip((f - 30) / 40, 0, 1), c, 32, 3,
                     tope=lambda t, b=b: np.minimum(limite(t) + b, 90.0)) for a, b, c in ((0, 12, negro), (12, 19, crema), (19, 25, negro))]
    copa.append(cascaron(lambda t: limite(t) + 25, lambda t, f, s: 0.034 + 0.016 * np.clip((f - 30) / 40, 0, 1), crema, 32, 5))
    t = np.linspace(0, 360, 41)
    dentro = sobre(t, limite(t), 0.026)
    lado = np.stack([np.sin(np.radians(t)), np.zeros(len(t)), np.cos(np.radians(t))], -1)

    def anillo(ancho, sube):
        alza = 0.045 * np.abs(np.sin(np.radians(t))) ** 2 * (ancho / 0.105) ** 2      # el ala se levanta a los lados
        return dentro + lado * ancho + np.stack([0 * t, sube + alza, 0 * t], -1)
    bandas = [(0, crema), (0.030, negro), (0.043, crema), (0.066, negro), (0.078, crema), (0.096, negro), (0.105, None)]
    ala = [lienzo([anillo(b[0], 0.007), anillo(a[0], 0.007)], a[1]) for a, b in zip(bandas, bandas[1:])]
    ala += [lienzo([anillo(0, -0.006), anillo(0.105, -0.006)], negro), lienzo([anillo(0.105, -0.006), anillo(0.105, 0.007)], negro)]
    return unir(copa, ala)


def _visera(color, giro=0) -> Malla:
    """`giro`: 0 hacia el frente, 180 hacia atrás."""
    limite = plano()
    t = np.linspace(-62, 62, 21)
    dentro = sobre(t + giro, limite(t + giro), 0.030)
    sale = 0.072 * np.cos(np.radians(t * 1.38)) ** 0.8
    lado = np.stack([np.sin(np.radians(t * 0.55 + giro)), np.zeros(len(t)), np.cos(np.radians(t * 0.55 + giro))], -1)
    medio, punta = (dentro + lado * (sale * k)[:, None] - np.stack([0 * t, baja * sale / 0.072, 0 * t], -1) for k, baja in ((0.55, 0.003), (1, 0.014)))
    grueso = np.array([0, 0.010, 0])
    return unir(lienzo([punta, medio, dentro], color), lienzo([dentro - grueso, medio - grueso, punta - grueso], color),
                  lienzo([punta - grueso, punta], color)).metal(0.35)


def sombrero_gorra():
    """Gorra de calle con la visera hacia atrás: sobre la frente quedan la abertura y la correa de ajuste, que es lo que se ve."""
    limite, tela, borde = plano(), '#2f7f86', '#24555e'

    def grosor(t, f, s):
        return 0.034 + 0.010 * np.sin(np.pi * s) - 0.0035 * (np.abs(np.sin(np.radians(t) * 3)) < 0.12)      # costuras de los seis gajos

    def abertura(t, ancho=35, alto=38):
        lejos = ((np.asarray(t) + 180) % 360 - 180) / ancho
        return limite(t) + alto * np.sqrt(np.clip(1 - lejos ** 2, 0, 1))
    banda = cascaron(lambda t: limite(t) - 2, 0.042, borde, 30, 3, t0=36, t1=324, tope=lambda t: limite(t) + 9)
    correa = cascaron(lambda t: limite(t) - 2, 0.038, borde, 12, 3, t0=-38, t1=38, tope=lambda t: limite(t) + 5)
    t = np.linspace(-35, 35, 17)
    ribete = tubo(sobre(t, abertura(t), 0.034), 0.0065, borde, 5)
    boton = elipsoide(0.018, 0.010, 0.018, borde, 8).mover(*sobre(0, 90, 0.036))
    return unir(cascaron(abertura, grosor, tela, 72, 6), banda, correa, ribete, boton, _visera(borde, 180))


def sombrero_panoleta():
    """Pañuelo rojo de pepas blancas, amarrado atrás."""
    limite, tela = plano(), '#b5352f'
    pepas = [apuntar(cilindro(0.0105, 0.004, '#f4ead6', 7, 0.001), t, f, 0.0305) for t, f in repartidos(44, limite, 7)]
    nudo = sobre(180, float(limite(np.array(180.0))) + 5, 0.036)
    puntas = [mechon((nudo, nudo + (x * 0.5, -0.02, -0.045), nudo + (x, -0.115, -0.030)), (0.012, 0.030, 0.034, 0.004), tela, 8, 0.9).escalar(1, 1, 0.45, nudo)
              for x in (-0.055, 0.050)]
    return unir(cascaron(limite, 0.031, tela, 40, 8), pepas, elipsoide(0.030, 0.024, 0.020, tela, 9).mover(*nudo), puntas)


def sombrero_guardia():
    """Gorra de patrulla: camuflado azul, plato aplanado, visera negra y escudo."""
    limite = plano()

    def grosor(t, f, s):
        return 0.030 + 0.020 * np.sin(np.pi * np.clip(s * 1.25, 0, 1)) + 0.010 * s
    gorra = camuflar(cascaron(limite, grosor, CAMUFLADO[1], 40, 9), 3)
    banda = cascaron(lambda t: limite(t) - 2, 0.036, '#1f2a4a', 40, 3, tope=lambda t: limite(t) + 11)
    visera = _visera('#23242c')
    escudo = apuntar(cilindro(0.026, 0.012, '#d9a93c', 8, 0.004), 0, float(limite(np.array(0.0))) + 17, 0.044).metal(0.7)
    return unir(gorra, banda, visera, escudo)


def arete_dorado():
    x, y, z = 0.176, 1.128, 0.012
    return aro(0.016, 0.0045, '#e0b040', 12, 5).girar('z', 90).mover(x, y, z).metal(0.8)


# ---------------------------------------------------------------- máscaras: el dibujo está en escena/rostro.js; aquí va el relieve

CARETA = (1.160, 0.212, 0.142, 0.8)     # altura del centro, medio ancho, medio alto y redondez
RADIO_PINTURA = 0.17                    # MARCO.radio en escena/rostro.js


def en_pintura(x, y, alto=0.0) -> np.ndarray:
    """Punto de la cabeza donde cae (x, y) del dibujo de la cara."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    giro, t, f = np.degrees(x / RADIO_PINTURA), np.degrees(x / RADIO_PINTURA), np.zeros(x.shape)
    for _ in range(60):
        p = sobre(t, f)
        t = t + giro - np.degrees(np.arctan2(p[..., 0], p[..., 2]))
        f = np.clip(f + np.degrees((y - p[..., 1]) / 0.2) * 0.6, -75, 85)
    return sobre(t, f, alto)


def _careta(borde, tira='#2b2a33'):
    """El filo de una máscara que cubre toda la cara y el elástico que la sostiene."""
    y0, rx, ry, redondez = CARETA
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    curva = lambda v: np.sign(v) * np.abs(v) ** redondez
    filo = tubo(en_pintura(rx * curva(np.cos(a)), y0 + ry * curva(np.sin(a)), 0.001), 0.0075, borde, 6, cerrado=True)
    return unir(filo, _elastico(72, tira))


def _elastico(desde, color):
    t = np.linspace(desde, 360 - desde, 25)
    return tubo(sobre(t, 6 + 4 * np.sin(np.radians((t - desde) / (360 - 2 * desde) * 180)), 0.004), 0.0055, color, 5)


def mascara_antifaz():
    return _elastico(76, '#24222b')


def mascara_lucha():
    return _careta('#f7f1e2', '#2458b0')


def mascara_calavera():
    return _careta('#cfc3a5')


def mascara_payaso():
    return unir(_careta('#e2dccf'), esfera(0.037, '#d8352c', 12).mover(*sobre(0, -9, 0.016)))


def mascara_marimonda():
    """La del Carnaval de Barranquilla: trompa larga y orejas grandes."""
    x, y, z = sobre(0, -5, -0.010)
    trompa = mechon(((x, y, z), (x, y + 0.020, z + 0.125), (x, y - 0.095, z + 0.120)), (0.030, 0.027, 0.028, 0.030), '#d8352c', 12, pasos=10)
    punta = esfera(0.031, '#d8352c', 10).mover(x, y - 0.095, z + 0.120)
    oreja = unir(cilindro(0.064, 0.018, '#f4bd35', 20, 0.006), cilindro(0.038, 0.018, '#e2559a', 16, 0.004).mover(0, 0.005, 0))
    oreja = oreja.girar('x', 90).girar('y', 28).mover(0.206, 1.188, 0.020)
    return unir(_careta('#1f7443'), trompa, punta, oreja.simetrica())


MODELOS = {
    'pelo_corto': pelo_corto, 'pelo_rizado': pelo_rizado, 'pelo_puntas': pelo_puntas, 'pelo_largo': pelo_largo,
    'pelo_trenzas': pelo_trenzas, 'pelo_cresta': pelo_cresta, 'pelo_afro': pelo_afro,
    'nariz_normal': nariz_normal, 'nariz_chata': nariz_chata, 'nariz_larga': nariz_larga, 'barba_larga': barba_larga,
    'gafas_redondas': gafas_redondas, 'gafas_oscuras': gafas_oscuras, 'sombrero_lana': sombrero_lana,
    'sombrero_vueltiao': sombrero_vueltiao, 'sombrero_guardia': sombrero_guardia, 'arete_dorado': arete_dorado,
    'gafas_parche': gafas_parche, 'sombrero_gorra': sombrero_gorra, 'sombrero_panoleta': sombrero_panoleta,
    'mascara_antifaz': mascara_antifaz, 'mascara_lucha': mascara_lucha, 'mascara_calavera': mascara_calavera,
    'mascara_payaso': mascara_payaso, 'mascara_marimonda': mascara_marimonda,
}
SIN_PISO = tuple(MODELOS)
