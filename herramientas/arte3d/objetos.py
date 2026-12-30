"""Objetos: lo que se guarda en el bolso y se ve en la mano, y las marcas que flotan sobre los personajes.

Cada objeto se modela «de frente» (x derecha, y arriba, z hacia quien mira) y al final `_posar` lo acuesta un poco
hacia atrás y lo gira hacia la cámara del sureste, para que sirva de ícono sin más trabajo.
Las piezas que se repiten (cuenco de cuchara, vueltas de cinta, tela de la cobija, media) son funciones: así cada
objeto hechizo se ve armado con los mismos ingredientes de su receta.
"""
import math

import numpy as np

from .malla import (_encoger, Malla, aro, bloque, caja, capsula, cilindro, elipsoide, esfera, extruir, texto,
                    torno, tubo, unir)
from .paleta import a_rgb, aclarar, mezclar, oscurecer

LADO = 0.8              # cubo que llena un objeto
ANCHO_PANTALLA = 0.98   # y lo máximo que ocupa visto desde la cámara, a lo ancho o a lo alto
ELEVACION = math.radians(40)

# Un material por ingrediente: el mismo color en el objeto suelto y en lo que se arma con él.
ALUMINIO, ALUMINIO_HONDO = '#aebac6', '#76828f'
PALO, TAPA_PALO = 'madera_clara', 'rojo'
CINTA, CINTA_BORDE = '#a3a9b3', '#6f7682'
ALAMBRE = 'cobre'
TUBO, TUBO_ROSCA = 'azul', 'acero'
MANGO_TIJERA = 'rojo'
CARTON, CARTON_CANAL = '#c08d55', '#8a5d34'
JABON, JABON_HUNDIDO = 'rosado', '#c26a7a'
LANA, LANA_CLARA, LANA_RAYA = '#b03a35', 'crema', 'mostaza'
MEDIA, MEDIA_RAYA, MEDIA_PUNTA = 'agua', 'crema', 'mostaza'


# ---------------------------------------------------------------- pose

def _encajar(m: Malla, tam=1.0) -> Malla:
    """Escala al tamaño de los objetos, centra en x y z, y apoya en y = 0."""
    p = m.p.reshape(-1, 3)
    s, k = math.sin(ELEVACION), math.cos(ELEVACION)
    ancho = np.ptp((p[:, 0] - p[:, 2]) * math.sqrt(0.5))
    alto = np.ptp(p[:, 1] * k - (p[:, 0] + p[:, 2]) * math.sqrt(0.5) * s)
    factor = tam * min(ANCHO_PANTALLA / max(ancho, alto), LADO / np.ptp(p, axis=0).max())
    m = m.escalar(factor)
    a, b = m.caja_limite()
    return m.mover(-(a[0] + b[0]) / 2, -a[1], -(a[2] + b[2]) / 2)


def _posar(m: Malla, rodar=0.0, recostar=30.0, giro=45.0, tam=1.0) -> Malla:
    """`rodar` inclina en la pantalla (negativo: la punta va arriba a la derecha); `recostar` = 40 queda de frente exacto."""
    return _encajar(m.girar('z', rodar).girar('x', -recostar).girar('y', giro), tam)


# ---------------------------------------------------------------- piezas propias

def _curva(puntos, pasos=4):
    """Línea suave que pasa por los puntos."""
    q = np.asarray(puntos, dtype=float)
    if q.shape[1] == 2:
        q = np.column_stack([q, np.zeros(len(q))])
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    salida = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for t in np.arange(pasos) / pasos:
            salida.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(salida + [q[-2]])


def _barrido(puntos, medidas, color, lados=8, forma=1.0, puntas=(0.0, 0.0), angulo=None) -> Malla:
    """Cuerpo que sigue una línea más o menos plana en xy, con sección ovalada variable.

    `medidas`: (medio ancho, medio grueso) para todos los puntos o uno por punto. `forma` menor que 1 la vuelve
    rectangular de esquinas suaves. `puntas`: cuánto sobresale la tapa redonda de cada extremo.
    `color`: uno solo o una función del recorrido (0 a 1), para rayas de borde nítido.
    """
    p = np.asarray(puntos, dtype=float)
    if p.shape[1] == 2:
        p = np.column_stack([p, np.zeros(len(p))])
    medidas = np.broadcast_to(np.asarray(medidas, dtype=float), (len(p), 2)).copy()
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s /= s[-1]
    anillos = [(p[i], d[i], medidas[i], s[i]) for i in range(len(p))]
    for lado, sale in zip((0, -1), puntas):
        if sale > 0:
            q, dd, mm, ss = anillos[lado]
            extra = [(q + dd * sale * math.sin(f) * (1 if lado else -1), dd, mm * math.cos(f), ss) for f in (0.7, 1.3)]
            anillos = extra[::-1] + anillos if lado == 0 else anillos + extra
    t = np.arange(lados) * 2 * math.pi / lados + math.pi / lados
    cx, sx = np.cos(t), np.sin(t)
    cx, sx = np.sign(cx) * np.abs(cx) ** forma, np.sign(sx) * np.abs(sx) ** forma
    v = []
    for q, dd, (a, b), _ in anillos:
        ancho = np.cross([0, 0, 1], dd)
        ancho /= np.linalg.norm(ancho)
        grueso = np.cross(dd, ancho)
        v.append(q + np.outer(cx * a, ancho) + np.outer(sx * b, grueso))
    v = np.array(v)
    tris, colores = [], []
    for i in range(len(v) - 1):
        tono = a_rgb(color((anillos[i][3] + anillos[i + 1][3]) / 2) if callable(color) else color)
        for j in range(lados):
            k = (j + 1) % lados
            tris += [(v[i, j], v[i, k], v[i + 1, k]), (v[i, j], v[i + 1, k], v[i + 1, j])]
            colores += [tono, tono]
    for i, orden in ((0, -1), (len(v) - 1, 1)):
        tapa = v[i][::orden]
        tono = a_rgb(color(anillos[i][3]) if callable(color) else color)
        for j in range(1, lados - 1):
            tris.append((tapa[0], tapa[j], tapa[j + 1]))
            colores.append(tono)
    return Malla(np.array(tris), np.repeat(np.array(colores)[:, None], 3, axis=1), angulo=angulo)


def _trazo(puntos, anchos, puntas=5):
    """Contorno de una línea gorda de puntas redondas: para «?», «!» y hojas. `anchos`: medio ancho por punto."""
    p = np.asarray(puntos, dtype=float)[:, :2]
    w = np.broadcast_to(np.asarray(anchos, dtype=float), (len(p),))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.column_stack([-d[:, 1], d[:, 0]])
    giro = np.linspace(0, math.pi, puntas + 2)[1:-1]
    fin = [p[-1] + w[-1] * (n[-1] * math.cos(f) + d[-1] * math.sin(f)) for f in giro]
    inicio = [p[0] + w[0] * (-n[0] * math.cos(f) - d[0] * math.sin(f)) for f in giro]
    return np.array(list(p + n * w[:, None]) + fin + list((p - n * w[:, None])[::-1]) + inicio)[::-1]


def _redondear(poligono, radio, pasos=3):
    """Recorta las esquinas de un polígono con una curva."""
    q, salida = np.asarray(poligono, dtype=float), []
    for i, b in enumerate(q):
        a, c = q[i - 1], q[(i + 1) % len(q)]
        r = min(radio, np.linalg.norm(a - b) * 0.45, np.linalg.norm(c - b) * 0.45)
        p0, p2 = b + (a - b) / np.linalg.norm(a - b) * r, b + (c - b) / np.linalg.norm(c - b) * r
        for t in np.linspace(0, 1, pasos + 1):
            salida.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p2)
    return np.array(salida)


def _circulo(radio, x=0.0, y=0.0, lados=16):
    t = np.arange(lados) * 2 * math.pi / lados
    return np.column_stack([x + radio * np.cos(t), y + radio * np.sin(t)])


def _filtrar(m: Malla, cuales) -> Malla:
    """Solo las caras marcadas: para botar las que quedan adentro de otra pieza."""
    return m._con(**{campo: getattr(m, campo)[cuales] for campo in 'pcbma'})


def _boton(radio, grueso, color, en=(0, 0, 0), lados=12) -> Malla:
    """Disco que mira a +z, con la cara de atrás en z = en[2]."""
    return cilindro(radio, grueso, color, lados, bisel=grueso * 0.35).girar('x', 90).mover(*en)


def _cuenco(ancho, largo, hondo, afuera=ALUMINIO, adentro=ALUMINIO_HONDO, lados=20) -> Malla:
    """Cuenco de cuchara que mira a +z, centrado, con la punta arriba."""
    fuera = torno([(0, -hondo - 0.04), (0.5, -hondo * 0.8 - 0.04), (0.88, -hondo * 0.35 - 0.035), (1, -0.02), (1, 0.012),
                   (0.95, 0.022), (0.86, 0.012)], afuera, lados)
    dentro = torno([(0.86, 0.012), (0.72, -hondo * 0.5), (0.4, -hondo * 0.9), (0, -hondo)], adentro, lados)
    m = (fuera + dentro).escalar(ancho / 2, 1, largo / 2).girar('x', 90)
    return m.deformar(lambda x, y, z: (x * (1 - 0.32 * y / largo), y, z)).metal(0.7)


def _palo(largo, radio=0.055, lados=10) -> Malla:
    """Palo de escoba de pie, desde y = 0: punta pintada y cordón para colgarlo."""
    pintura = largo - 0.2
    f = np.linspace(-0.5, math.pi + 0.5, 9)
    cordon = [(0.062 * math.cos(a), largo + 0.03 + 0.075 * math.sin(a), 0) for a in f]
    return unir(
        torno([(0, 0)] + [(radio, pintura * p) for p in (0, 0.2, 0.5, 0.8, 1)], PALO, lados),     # anillos de más: si no, la sombra lo mancha entero
        torno([(radio, 0), (radio + 0.006, 0.012), (radio + 0.006, largo - pintura - 0.05), (radio * 0.75, largo - pintura - 0.012),
               (0, largo - pintura)], TAPA_PALO, lados, en=(0, pintura, 0)),
        cilindro(radio + 0.003, 0.05, 'crema', lados, bisel=0, en=(0, pintura - 0.085, 0)),
        tubo(cordon, 0.02, 'crema', 5),
    )


def _vuelta_cinta(rx, rz, alto, en=(0, 0, 0), ladeo=0.0) -> Malla:
    """Cinta gris enrollada en algo de pie: una banda ancha y el filo oscuro de cada vuelta."""
    banda = torno([(0, 0), (0.96, 0), (1, 0.01), (1, alto - 0.01), (0.96, alto), (0, alto)], aclarar(CINTA, 0.1), 12)
    filos = [torno([(1.0, y - 0.011), (1.012, y), (1.0, y + 0.011)], CINTA_BORDE, 12) for y in (alto * 0.36, alto * 0.7)]
    return unir(banda, filos).escalar(rx, 1, rz).mover(0, -alto / 2, 0).girar('z', ladeo).mover(*en).metal(0.3)


# ---------------------------------------------------------------- objetos sencillos

def cuchara():
    mango = _curva([(0, 0.12), (0, -0.02), (0.0, -0.13), (0.07, -0.25), (0.19, -0.33), (0.32, -0.39)])
    anchos = np.interp(np.linspace(0, 1, len(mango)), [0, 0.15, 0.5, 0.85, 1], [0.065, 0.058, 0.062, 0.095, 0.1])
    return _posar(unir(
        _cuenco(0.44, 0.56, 0.12).mover(0, 0.36, 0.02),
        _barrido(mango, np.column_stack([anchos, np.full(len(mango), 0.036)]), ALUMINIO, 8, 0.7, (0.02, 0.08)).metal(0.7),
        _boton(0.034, 0.02, ALUMINIO_HONDO, (0.28, -0.372, 0.026), 8),
    ), rodar=-36)


def palo():
    # de la escoba solo quedan el casquillo y tres cerdas necias
    cerdas = [_barrido(_curva([(0, 0.02), (0.35 * dx, -0.07), (dx, -a)], 2), (0.021, 0.021), 'amarillo', 5, 1, (0, 0.01)).mover(x, 0, z)
              for x, z, dx, a in ((-0.075, 0.02, -0.07, 0.12), (-0.01, 0.04, 0.0, 0.17), (0.07, 0.02, 0.09, 0.13))]
    casquillo = torno([(0, 0), (0.12, 0), (0.13, 0.015), (0.125, 0.08), (0.092, 0.14), (0.084, 0.17), (0, 0.17)], TAPA_PALO, 12)
    vetas = [_barrido([(x - 0.01, y), (x, y + a / 2), (x - 0.006, y + a)], (0.008, 0.008), 'madera', 5, 1, (0.02, 0.02)).mover(0, 0, 0.068)
             for x, y, a in ((0.02, 0.24, 0.24), (-0.018, 0.44, 0.24), (0.02, 0.7, 0.12))]
    return _posar(unir(_palo(1.04, 0.076).mover(0, 0.02, 0), casquillo, cerdas, vetas), rodar=-45)


def _rollo_cinta():
    canto = mezclar(CINTA, CINTA_BORDE, 0.75)
    surco = mezclar(CINTA, CINTA_BORDE, 0.1)
    cuerpo = unir(
        torno([(0.37, -0.004), (0.385, 0.008), (0.385, 0.252), (0.37, 0.264)], aclarar(CINTA, 0.15), 24).metal(0.35),
        torno([(0.24, 0), (0.37, -0.004)], canto, 24), torno([(0.37, 0.264), (0.24, 0.26)], canto, 24),
        torno([(0.245, 0.27), (0.215, 0.27), (0.2, 0.26), (0.2, 0), (0.215, -0.01), (0.245, -0.01)], CARTON, 20),
    )
    return unir(cuerpo, [torno([(r + 0.02, 0.262), (r + 0.01, 0.27), (r, 0.262)], surco, 24) for r in (0.275, 0.325)])


def cinta():
    rollo = _rollo_cinta().girar('x', 90)
    # la punta suelta sale por arriba y cuelga a la derecha, cortada en dientes
    lengua = _curva([(-0.1, 0.375), (0.08, 0.392), (0.28, 0.36), (0.47, 0.24), (0.53, 0.04)], 3)
    tira = _barrido(lengua, (0.016, 0.13), aclarar(CINTA, 0.25), 6, 0.4).mover(0, 0, 0.13).metal(0.35)
    dientes = [extruir([(-0.032, 0.012), (0.032, 0.012), (0, -0.06)], 0.03, aclarar(CINTA, 0.25)).girar('y', 90).mover(0.532, 0.03, 0.035 + 0.063 * i)
               for i in range(4)]
    return _posar(unir(rollo, tira, dientes), recostar=18, giro=26)


def _tela_cobija(s, repite=1.0):
    """Rayas de la cobija de lana según el recorrido."""
    t = (s * repite) % 1
    for a, b, tono in ((0.1, 0.2, LANA_CLARA), (0.24, 0.29, LANA_RAYA), (0.33, 0.43, LANA_CLARA), (0.68, 0.76, LANA_RAYA)):
        if a <= t < b:
            return tono
    return LANA


def cobija():
    # doblada en tres: cada raya da la vuelta por el doblez
    x, h, puntos = 0.29, 0.21, []
    for piso in range(3):
        lado = 1 if piso % 2 == 0 else -1
        puntos += [(u * lado * x, piso * h) for u in np.linspace(-1, 1, 10)]
        if piso < 2:
            puntos += [(lado * (x + h / 2 * math.sin(f)), piso * h + h / 2 * (1 - math.cos(f))) for f in np.linspace(0, math.pi, 7)[1:-1]]
    tela = _barrido(puntos, (0.1, 0.33), lambda s: _tela_cobija(s, 2.35), 12, 0.5, (0.02, 0.02), 65)
    flecos = [capsula(0.028, 0.15, LANA_CLARA, 6).girar('z', -72).mover(x + 0.0, 2 * h - 0.0, -0.25 + 0.1 * i) for i in range(6)]
    return _posar(unir(tela, flecos).girar('y', -35), recostar=-8)


def _media(largo_pie=0.36, cana=0.62):
    """Media de pie: la caña hacia arriba y la punta hacia la derecha."""
    puntos = _curva([(-0.01, cana), (0, cana * 0.66), (0.0, 0.3), (0.045, 0.14), (0.2, 0.09), (largo_pie, 0.085)], 5)
    s = np.linspace(0, 1, len(puntos))
    ancho = np.interp(s, [0, 0.4, 0.6, 0.72, 0.85, 1], [0.135, 0.12, 0.15, 0.15, 0.115, 0.105])

    def color(t):
        if t < 0.17 or 0.25 <= t < 0.31 or 0.37 <= t < 0.43:
            return MEDIA_RAYA
        return MEDIA_PUNTA if t > 0.86 else MEDIA
    return _barrido(puntos, np.column_stack([ancho, ancho * 0.72]), color, 12, 0.9, (0, 0.1))


def media():
    boca = unir(
        aro(0.118, 0.035, MEDIA_RAYA, 14, 6).escalar(1.02, 1, 0.78).mover(-0.01, 0.62, 0),
        cilindro(0.11, 0.02, 'agua_oscuro', 12, bisel=0).escalar(1, 1, 0.72).mover(-0.01, 0.615, 0),
    )
    talon = elipsoide(0.115, 0.12, 0.112, MEDIA_PUNTA, 10, en=(-0.045, 0.115, 0))
    remiendo = unir(
        caja(0.12, 0.12, 0.03, 'rojo', 0.012, en=(0, -0.06, 0)),
        [caja(0.014, 0.045, 0.02, 'blanco', 0, en=(x, y, 0.014)) for x, y in ((-0.05, -0.02), (0.05, -0.02), (0, 0.035), (0, -0.085))],
    ).girar('z', 14).mover(0.02, 0.27, 0.094)
    return _posar(unir(_media(), boca, talon, remiendo), rodar=6, recostar=24)


def _cara_jabon(dormida: bool):
    """La marca hundida del jabón, que parece una cara; en el muñeco, además, duerme."""
    tono = 'tinta' if dormida else JABON_HUNDIDO
    ojo = (_barrido(_curva([(-0.06, 0.02), (0, -0.02), (0.06, 0.02)], 3), (0.017, 0.012), tono, 5, 1, (0.012, 0.012)) if dormida
           else elipsoide(0.04, 0.052, 0.014, tono, 10))
    boca = _barrido(_curva([(-0.1, 0.02), (0, -0.035), (0.1, 0.02)], 3), (0.018, 0.012), tono, 5, 1, (0.012, 0.012))
    return unir(ojo.mover(-0.12, 0.05, 0), ojo.mover(0.12, 0.05, 0), boca.mover(0, -0.09, 0))


def jabon():
    barra = bloque(0.78, 0.54, 0.27, JABON, 0.13, 2, en=(0, -0.27, 0)).degradado(oscurecer(JABON, 0.12), aclarar(JABON, 0.1))
    marco = _barrido([(0.29 * np.sign(c) * abs(c) ** 0.7, 0.185 * np.sign(s) * abs(s) ** 0.7) for c, s in
                      ((math.cos(f), math.sin(f)) for f in np.linspace(0, 2 * math.pi, 25))], (0.014, 0.014), JABON_HUNDIDO, 5)
    # la espuma le queda como un peinado
    burbujas = [esfera(r, 'blanco' if i % 3 else 'celeste', 10, en=(x, y, z)).metal(0.5) for i, (x, y, z, r) in enumerate((
        (-0.3, 0.27, 0.04, 0.11), (-0.14, 0.33, 0.0, 0.13), (0.03, 0.31, 0.05, 0.1), (0.16, 0.28, 0.0, 0.075),
        (-0.4, 0.15, 0.06, 0.075), (0.37, -0.23, 0.1, 0.09)))]
    return _posar(unir(barra, marco.mover(0, 0, 0.135), _cara_jabon(False).mover(0, 0.0, 0.132), burbujas), rodar=8, recostar=30, giro=38)


def carton():
    # caja de panela desarmada: un panel con cuatro aletas; por el borde se ve el cartón corrugado
    a, b, g = 0.38, 0.22, 0.03

    def hoja(ancho, alto):     # nace en y = 0: papel, canal corrugado, papel
        return unir(caja(ancho, alto, g, CARTON, 0.006, en=(0, 0, g)), caja(ancho, alto, g, CARTON, 0.006, en=(0, 0, -g)),
                    caja(ancho - 0.012, alto - 0.012, g * 1.2, CARTON_CANAL, 0, en=(0, 0.006, 0)))
    aleta = hoja(a - 0.015, 0.17)
    aletas = [aleta.girar('x', giro).escalar(1, s, 1).mover(lado * a / 2, s * b, 0)
              for lado, s, giro in ((-1, 1, 24), (1, 1, 38), (-1, -1, 12), (1, -1, 20))]
    doblez = [caja(2 * a, 0.016, 0.012, CARTON_CANAL, 0, en=(0, y - 0.008, g * 1.5)) for y in (b - 0.02, -b + 0.02)]
    panela = unir(caja(0.22, 0.13, 0.03, 'madera_oscura', 0.012, en=(0, 0.02, 0.05)), caja(0.16, 0.06, 0.03, 'cobre', 0.012, en=(0, 0.06, 0.058)))
    letrero = texto('PANELA', 0.12, 'rojo_oscuro', 0.016, en=(0, -0.155, 0.05))
    return _posar(unir(hoja(2 * a, 2 * b).mover(0, -b, 0), aletas, doblez, panela, letrero), rodar=-8, recostar=24, giro=36)


def alambre():
    # rollo de cuatro vueltas flojas, amarrado, con las dos puntas tiesas
    puntos = []
    for i in range(61):
        f = 2 * math.pi * i / 16
        r = 0.27 + 0.025 * math.sin(i * 0.62)
        puntos.append((r * math.cos(f), r * math.sin(f), -0.09 + 0.05 * i / 16 + 0.018 * math.sin(i * 1.7)))
    puntos = [(0.3, -0.42, -0.1), (0.31, -0.2, -0.1)] + puntos + [(-0.05, -0.34, 0.11), (0.14, -0.45, 0.13)]
    rollo = tubo(puntos, 0.031, ALAMBRE, 6).metal(0.6)
    amarres = [tubo([(r * math.cos(f), r * math.sin(f), z) for r, z in ((0.33, -0.02), (0.31, 0.12), (0.22, 0.12), (0.2, -0.02), (0.22, -0.13), (0.31, -0.13))],
                    0.026, 'acero_oscuro', 5, cerrado=True) for f in (0.75, 2.6)]
    return _posar(unir(rollo, amarres), recostar=28, giro=40)


def lima():
    # rectangular y de punta chata, con el picado cruzado: que no parezca cuchillo
    hoja = [(-0.09, -0.12), (0.09, -0.12), (0.1, 0.1), (0.098, 0.42), (0.062, 0.64), (-0.062, 0.64), (-0.098, 0.42), (-0.1, 0.1)]
    picado = []
    for i in range(8):
        y = -0.06 + 0.088 * i
        largo = 0.225 if y < 0.42 else 0.17
        for s in (-1, 1):
            picado.append(caja(0.018, largo, 0.012, 'acero_claro', 0, en=(0, -largo / 2, 0)).girar('z', 52 * s).mover(0, y, 0.041))
    mango = torno([(0, 0), (0.075, 0.01), (0.108, 0.07), (0.1, 0.17), (0.072, 0.28), (0.082, 0.36), (0.06, 0.4), (0, 0.4)], 'pasto', 14)
    limon = unir(_boton(0.062, 0.016, 'verde_oscuro'), _boton(0.052, 0.022, 'amarillo'),
                 [_boton(0.016, 0.028, 'verde', (0.03 * math.cos(f), 0.03 * math.sin(f), 0), 6) for f in np.arange(5) * 1.257])
    return _posar(unir(
        extruir(hoja, 0.075, 'acero_oscuro', bisel=0.015).metal(0.5), unir(picado).metal(0.7),
        cilindro(0.078, 0.07, 'mostaza', 12, en=(0, -0.19, 0)).metal(0.5),
        mango.mover(0, -0.57, 0), limon.mover(0, -0.46, 0.095),
    ).escalar(1.2, 1, 1.1), rodar=42)


def _hoja_tijera(largo, ancho):
    return extruir([(-ancho * 0.5, -0.06), (ancho * 0.5, -0.06), (ancho * 0.55, largo * 0.45), (-ancho * 0.05, largo), (-ancho * 0.35, largo * 0.97),
                    (-ancho * 0.5, largo * 0.5)], 0.05, ALUMINIO, bisel=0.012).metal(0.7)


def tijeras():
    def mitad():
        ojo = [(0.125 * math.cos(f), -0.44 + 0.155 * math.sin(f)) for f in np.arange(16) * math.pi / 8]
        return unir(
            _hoja_tijera(0.6, 0.15),
            _barrido(_curva([(0, -0.02), (-0.01, -0.16), (-0.02, -0.3)], 3), (0.055, 0.04), MANGO_TIJERA, 8, 0.8),
            tubo([(x, y, 0) for x, y in ojo], 0.045, MANGO_TIJERA, 8, cerrado=True).mover(0.05, 0, 0),
        )
    una = mitad().girar('z', 19).mover(0, 0, 0.028)
    otra = mitad().espejo('x').girar('z', -19).mover(0, 0, -0.028)
    tornillo = _boton(0.05, 0.03, 'mostaza', (0, 0, 0.05), 10).metal(0.7)
    return _posar(unir(una, otra, tornillo), rodar=-14)


def _boca_tubo(radio, color, en=(0, 0, 0)):
    """Punta abierta de tubo que mira hacia +y, con el fondo oscuro."""
    return unir(torno([(radio, -0.12), (radio, -0.008), (radio - 0.008, 0), (radio - 0.03, 0), (radio - 0.034, -0.05)], color, 14).metal(0.5),
                cilindro(radio - 0.028, 0.01, 'tinta', 12, bisel=0, en=(0, -0.05, 0))).mover(*en)


def tubo_agua():
    r = 0.1
    codo = _curva([(0, 0.16), (0.0, 0.25), (0.05, 0.34), (0.14, 0.38), (0.24, 0.38)], 3)
    rosca = [aro(r - 0.008, 0.016, TUBO_ROSCA, 12, 5, en=(0, -0.47 + 0.042 * i, 0)).metal(0.6) for i in range(3)]
    acople = cilindro(r + 0.035, 0.12, TUBO, 8, bisel=0.02).facetar().metal(0.4)
    m = unir(
        cilindro(r, 0.56, TUBO, 14, bisel=0, en=(0, -0.38, 0)).metal(0.4),
        cilindro(r - 0.012, 0.14, TUBO_ROSCA, 14, bisel=0, en=(0, -0.5, 0)).metal(0.6), rosca,
        _boca_tubo(r - 0.01, TUBO_ROSCA).girar('x', 180).mover(0, -0.5, 0),
        acople.mover(0, 0.08, 0), acople.girar('z', -90).mover(0.17, 0.38, 0),
        _barrido(codo, (r + 0.012, r + 0.012), TUBO, 12).metal(0.4),
        cilindro(r, 0.2, TUBO, 14, bisel=0).girar('z', -90).mover(0.24, 0.38, 0).metal(0.4),
        _boca_tubo(r - 0.005, TUBO_ROSCA).girar('z', -90).mover(0.52, 0.38, 0),
        unir(_boton(0.055, 0.012, 'oxido', (0.02, -0.08, r - 0.008), 7), _boton(0.032, 0.012, 'oxido', (-0.03, -0.18, r - 0.012), 6)).girar('y', 25),
    )
    return _posar(m.girar('y', -30), rodar=28)      # la boca del codo da un poco a la cámara, para que se vea hueco


def arepa():
    # asada en parrilla y servida con quesito sobre hoja de plátano
    disco = torno([(0, 0), (0.3, 0), (0.365, 0.035), (0.385, 0.09), (0.36, 0.145), (0.3, 0.172), (0, 0.18)], '#f0c878', 22)
    disco = disco.degradado('#b8763a', '#f4d08a', 0.02, 0.16).girar('x', 90)
    dorado = mezclar('#f4d08a', 'cobre', 0.45)
    tostado = [_boton(a, 0.02, dorado, (d * math.cos(f), d * math.sin(f), 0.163), 10).escalar(1.3, 1, 1)
               for a, d, f in ((0.075, 0.2, 2.6), (0.06, 0.2, 4.6), (0.055, 0.19, 0.4))]
    rayas = [_barrido([(-a, d), (0, d), (a, d)], (0.027, 0.014), 'madera_oscura', 6, 1, (0.025, 0.025)).mover(0, 0, 0.177)
             for d, a in ((-0.21, 0.17), (-0.07, 0.25), (0.07, 0.25), (0.21, 0.17))]
    queso = unir(bloque(0.3, 0.24, 0.09, 'blanco', 0.035, 1, en=(0, -0.12, 0)),
                 capsula(0.036, 0.17, 'blanco', 8, en=(0.09, -0.2, -0.01)), capsula(0.03, 0.12, 'blanco', 8, en=(-0.07, -0.17, -0.01)))
    hoja = extruir(_trazo([(-0.54, -0.1), (-0.42, -0.07), (-0.25, -0.04), (0, 0), (0.25, 0.03), (0.42, 0.03), (0.54, 0.02)],
                          [0.015, 0.12, 0.2, 0.24, 0.2, 0.12, 0.015], 1), 0.03, 'verde', bisel=0.008)
    nervio = caja(0.96, 0.02, 0.012, aclarar('verde', 0.4), 0, en=(0, -0.03, 0.018))
    return _posar(unir(
        disco, tostado, unir(rayas).girar('z', 38), queso.girar('z', -14).mover(0.07, 0.05, 0.21),
        (hoja + nervio).girar('z', 14).mover(0, -0.27, -0.03),
    ), recostar=34)


def tinto():
    taza = torno([(0, 0), (0.17, 0), (0.2, 0.025), (0.25, 0.2), (0.27, 0.42), (0.26, 0.44), (0.235, 0.43), (0.225, 0.36)], 'rojo', 18).metal(0.3)
    borde = aro(0.256, 0.024, 'crema', 18, 6, en=(0, 0.43, 0))
    cafe = unir(cilindro(0.236, 0.02, 'tierra_oscura', 18, bisel=0, en=(0, 0.38, 0)),
                torno([(0.205, 0.402), (0.18, 0.402)], 'tierra_clara', 18))
    asa = tubo(_curva([(0.24, 0.36, 0), (0.38, 0.35, 0), (0.42, 0.22, 0), (0.36, 0.1, 0), (0.22, 0.09, 0)], 3), 0.038, 'rojo', 8).metal(0.3)
    plato = torno([(0, 0), (0.24, 0), (0.4, 0.045), (0.41, 0.06), (0.39, 0.07), (0.22, 0.03), (0, 0.03)], 'agua', 20)
    vapor = []
    for x, y, alto, lado in ((-0.1, 0.5, 0.36, 1), (0.08, 0.47, 0.46, 1)):
        t = np.linspace(0, 1, 11)
        puntos = np.column_stack([x + lado * 0.045 * np.sin(t * 5.6), y + alto * t])
        vapor.append(_barrido(puntos, np.column_stack([np.interp(t, [0, 0.4, 1], [0.02, 0.045, 0.012])] * 2), 'celeste', 7, 1, (0.02, 0.02)))
    return _encajar(unir(plato, unir(taza, borde, cafe, asa).mover(0, 0.03, 0), unir(vapor)).girar('y', 45))


# ---------------------------------------------------------------- objetos hechizos

def pala():
    cuello = _curva([(0, -0.3), (0, -0.2), (0, -0.05), (0, 0.1)], 2)
    return _posar(unir(
        _palo(0.8, 0.072).mover(0, -0.24, -0.05),
        _cuenco(0.48, 0.5, 0.12).girar('z', 180).mover(0, -0.5, 0.03),
        elipsoide(0.14, 0.11, 0.04, 'tierra', 9, en=(0.02, -0.6, -0.04)).manchar(0.05),
        _barrido(cuello, (0.055, 0.03), ALUMINIO, 8, 0.7, (0.02, 0.05)).mover(0, 0, 0.05).metal(0.7),
        _vuelta_cinta(0.1, 0.118, 0.2, (0, -0.1, 0), 7), _vuelta_cinta(0.096, 0.114, 0.09, (0, 0.075, 0), -9),
        caja(0.16, 0.075, 0.022, aclarar(CINTA, 0.1), 0.004).girar('z', -30).mover(0.14, -0.2, 0.05).metal(0.3),
    ), rodar=-42)


def tapete():
    # cartón pintado como el piso de la celda, a medio enrollar: por fuera del rollo se ve que es cartón
    g, largo, doblez = 0.05, 1.18, 0.6
    plano_ = [0, 0.025, 0.285, 0.315, 0.575, doblez]
    u = np.concatenate([plano_, np.linspace(doblez, largo, 19)[1:]])
    v = [-0.4, -0.37, -0.015, 0.015, 0.37, 0.4]

    def punto(s, alto, z):      # s: distancia desde el borde suelto (este) hacia el rollo (oeste)
        if s <= doblez:
            return 0.42 - s, alto, z
        f = (s - doblez) / 0.105
        r = 0.135 - 0.0095 * f - alto
        return 0.42 - doblez - r * math.sin(f), 0.135 - r * math.cos(f), z

    tris, colores = [], []

    def cara(puntos, color):
        a, b, c, d = (np.array(punto(*q)) for q in puntos)
        tris.extend([(a, b, c), (a, c, d)])
        colores.extend([a_rgb(color)] * 2)
    for i, (s0, s1) in enumerate(zip(u, u[1:])):
        for j, (z0, z1) in enumerate(zip(v, v[1:])):
            orilla, junta = i == 0 or j in (0, 4), i == 2 or j == 2
            tono = CARTON if orilla else 'gris_oscuro' if junta else '#c9c1b2' if (i < 2) == (j < 2) else '#8b9896'
            cara([(s1, g, z0), (s1, g, z1), (s0, g, z1), (s0, g, z0)], tono)
        cara([(s1, 0, -0.4), (s0, 0, -0.4), (s0, 0, 0.4), (s1, 0, 0.4)], CARTON)
        cara([(s1, 0, 0.4), (s0, 0, 0.4), (s0, g, 0.4), (s1, g, 0.4)], CARTON_CANAL)
        cara([(s0, 0, -0.4), (s1, 0, -0.4), (s1, g, -0.4), (s0, g, -0.4)], CARTON_CANAL)
    cara([(0, 0, 0.4), (0, 0, -0.4), (0, g, -0.4), (0, g, 0.4)], CARTON_CANAL)
    cara([(largo, 0, -0.4), (largo, 0, 0.4), (largo, g, 0.4), (largo, g, -0.4)], CARTON_CANAL)
    hoja = Malla(np.array(tris), np.repeat(np.array(colores)[:, None], 3, axis=1))
    tiras = unir([caja(0.26, 0.022, 0.1, aclarar(CINTA, 0.15), 0.006, en=(0.34, g - 0.004, z)).girar('y', a, (0.34, 0, z)).metal(0.35)
                  for z, a in ((-0.32, -45), (0.32, 45))])
    grieta = _barrido([(0.1, -0.3), (0.15, -0.23), (0.13, -0.17), (0.2, -0.08)], (0.012, 0.006), 'gris_oscuro', 4).girar('x', -90).mover(0, g, 0)
    return _posar(unir(hoja, tiras, grieta).girar('y', -45), recostar=-18)


def muneco():
    def tela(s):
        return _tela_cobija(s, 1.0)
    alto = np.linspace(0, 1, 11)
    radios = np.interp(alto, [0, 0.12, 0.45, 0.8, 1], [0.2, 0.27, 0.27, 0.2, 0.12])
    cuerpo = _barrido(np.column_stack([np.zeros(11), alto * 0.46]), np.column_stack([radios, radios * 0.8]), tela, 12, 0.9)
    brazo = _barrido(_curva([(0.15, 0.36, 0.05), (0.28, 0.27, 0.09), (0.33, 0.13, 0.13)], 2), (0.07, 0.07), lambda s: LANA_CLARA if s > 0.7 else LANA, 7, 1, (0, 0.05))
    cabeza = bloque(0.44, 0.4, 0.3, JABON, 0.13, 2, en=(0, 0.42, 0.02)).degradado(oscurecer(JABON, 0.1), aclarar(JABON, 0.1))
    alto_cara = cabeza.p[..., 1]
    cabeza = _filtrar(cabeza, (alto_cara.min(1) < 0.79) & (alto_cara.max(1) > 0.44))      # el resto lo tapan el gorro y el cuerpo
    cachetes = [_boton(0.04, 0.012, JABON_HUNDIDO, (x, 0.565, 0.165), 7) for x in (-0.15, 0.15)]
    # la media sola, de gorro de dormir
    gorro = _curva([(0, 0.0), (0.0, 0.1), (0.05, 0.2), (0.17, 0.26), (0.3, 0.2), (0.36, 0.08)], 3)
    s = np.linspace(0, 1, len(gorro))
    ancho = np.interp(s, [0, 0.3, 0.7, 1], [0.215, 0.18, 0.1, 0.075])
    media_gorro = _barrido(gorro, np.column_stack([ancho, ancho * 0.78]),
                           lambda t: MEDIA_RAYA if t < 0.1 or 0.3 < t < 0.4 or 0.52 < t < 0.6 else MEDIA_PUNTA if t > 0.84 else MEDIA, 10, 0.95, (0, 0.07))
    return _posar(unir(
        cuerpo, brazo, brazo.espejo('x'), cabeza, cachetes, _cara_jabon(True).escalar(0.95).mover(0, 0.62, 0.168),
        media_gorro.mover(0, 0.76, 0.02),
    ).escalar(1.14, 1, 1.05), rodar=5, recostar=16, giro=40)


def ganzua():
    # dos alambres en una argolla: uno de gancho y otro en zigzag, con las puntas limadas hasta brillar
    gancho = [(0, -0.2), (0, 0.0), (0, 0.16), (0, 0.28), (0.0, 0.4), (0.04, 0.46), (0.12, 0.48), (0.23, 0.48)]
    zigzag = _curva([(0, -0.2), (0, 0.06), (-0.03, 0.17), (-0.15, 0.27), (0.04, 0.38), (-0.14, 0.49), (0.05, 0.6)], 3)
    varas = [_barrido(linea, (0.052, 0.052), lambda s, c=corte: ALUMINIO if s > c else ALAMBRE, 8, 1, (0, 0.035)).mover(0, 0.36, 0)
             .girar('z', giro).mover(0, -0.36, z) for linea, corte, giro, z in ((gancho, 0.5, -17, 0.03), (zigzag, 0.36, 17, -0.03))]
    argolla = tubo([(0.17 * math.cos(f), -0.36 + 0.17 * math.sin(f), 0) for f in np.arange(18) * math.pi / 9], 0.052, ALAMBRE, 8, cerrado=True)
    vueltas = [aro(0.09, 0.034, ALAMBRE, 12, 6).girar('z', 8).mover(0, -0.15 + 0.06 * i, 0) for i in range(2)]
    return _posar(unir(varas, argolla, vueltas).metal(0.6), rodar=22)


def cortafrio():
    def brazo():
        return unir(
            cilindro(0.062, 0.62, TUBO, 10, bisel=0.01, en=(0, -0.72, 0)).metal(0.4),
            _boca_tubo(0.07, TUBO_ROSCA).girar('x', 180).mover(0, -0.72, 0),
            _vuelta_cinta(0.074, 0.074, 0.17, (0, -0.16, 0), 6),
            _barrido([(0, -0.14), (0, 0.0)], (0.05, 0.04), MANGO_TIJERA, 8, 0.8),
        )
    quijada = extruir([(-0.09, -0.05), (0.06, -0.07), (0.115, 0.04), (0.105, 0.17), (0.0, 0.3), (-0.045, 0.29), (0.01, 0.17), (-0.03, 0.05)],
                      0.075, ALUMINIO, bisel=0.015).metal(0.7)
    derecho = unir(brazo().girar('z', 17).mover(0.06, -0.02, 0), quijada.mover(0.045, 0, 0))
    placa = unir(caja(0.3, 0.09, 0.05, 'acero_oscuro', 0.02, en=(0, -0.045, 0.045)),
                 [_boton(0.035, 0.025, 'mostaza', (x, 0, 0.066), 8).metal(0.7) for x in (-0.09, 0.09)])
    return _posar(unir(derecho, derecho.espejo('x'), placa), rodar=-36)


# ---------------------------------------------------------------- marcas, flecha, moneda y campana

def _con_borde(contornos, color, fondo=0.13, borde=0.05) -> Malla:
    """Figura gorda de color con una silueta oscura más grande por detrás."""
    contornos = [np.asarray(c)[::-1] if _signo(c) < 0 else np.asarray(c) for c in contornos]
    return unir([extruir(c, fondo, color, bisel=0.03) for c in contornos],
                [extruir(_encoger(c, -borde), fondo * 0.7, 'tinta', bisel=0.02, en=(0, 0, -fondo * 0.4)) for c in contornos])


def _signo(c):
    x, y = np.asarray(c, dtype=float).T
    return np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def _flotar(m: Malla, alto=0.55) -> Malla:
    """De frente exacto a la cámara, con luz propia para que se lea de noche."""
    m = m.girar('x', -40).girar('y', 45)
    a, b = m.caja_limite()
    m = m.escalar(alto / (b[1] - a[1]))
    a, b = m.caja_limite()
    return m.mover(-(a[0] + b[0]) / 2, -a[1], -(a[2] + b[2]) / 2).brillar(0.6)


def marca_exclamacion():
    palo_ = _trazo([(0, 0.32), (0, 0.45), (0, 0.6)], [0.075, 0.105, 0.132], 6)
    return _flotar(_con_borde([palo_, _circulo(0.108, 0, 0.09, 16)], 'rojo', 0.15, 0.05))


def marca_interrogacion():
    arco = [(0.15 * math.cos(f), 0.5 + 0.14 * math.sin(f)) for f in np.radians(np.linspace(172, -35, 12))]
    return _flotar(_con_borde([_trazo(arco + [(0.05, 0.36), (0.0, 0.3), (0.0, 0.25)], 0.07, 5), _circulo(0.085, 0, 0.08, 14)], 'mostaza', 0.15, 0.05))


def marca_zzz():
    def zeta(lado, x, y):
        a, g = lado / 2, lado * 0.3
        return np.array([(-a, a), (a, a), (a, a - g), (-a + g * 1.35, -a + g), (a, -a + g), (a, -a), (-a, -a), (-a, -a + g), (a - g * 1.35, a - g), (-a, a - g)]) + (x, y)
    letras = [zeta(0.22, -0.28, 0.0), zeta(0.29, 0.0, 0.17), zeta(0.38, 0.35, 0.42)]
    return _flotar(_con_borde(letras, 'celeste', 0.13, 0.042))


def flecha():
    punta = _redondear([(-0.27, -0.085), (0.0, -0.085), (0.0, -0.22), (0.26, 0), (0.0, 0.22), (0.0, 0.085), (-0.27, 0.085)], 0.045)
    cuerpo = unir(extruir(punta, 0.11, 'mostaza', bisel=0.02, en=(0, 0, 0.055)),
                  extruir(_encoger(punta, -0.05), 0.085, 'tinta', bisel=0.015, en=(0, 0, 0.0425)))
    m = cuerpo.girar('x', -90).brillar(0.6)
    a, b = m.caja_limite()
    return m.mover(-(a[0] + b[0]) / 2, -a[1], 0)


def moneda():
    # media moneda; la otra mitad es la misma por detrás. El fondo no lleva vértices bajo el signo: saldrían manchados de sombra
    borde = torno([(0.366, 0), (0.366, 0.034), (0.335, 0.062), (0.285, 0.062), (0.268, 0.042)], 'amarillo', 24).girar('x', 90)
    fondo = extruir(_circulo(0.272, lados=24), 0.04, 'mostaza', en=(0, 0, 0.022))
    cara = unir(borde, fondo, texto('$', 0.37, 'oxido', 0.026, en=(0, -0.185, 0.048)))
    return _posar(unir(cara, cara.girar('y', 180)).metal(0.8), recostar=20, giro=34)


def campana():
    # a medio toque: ladeada, con la boca hacia la cámara para que asome el badajo
    cuerpo = torno([(0.24, 0.06), (0.32, 0.0), (0.35, 0.03), (0.3, 0.12), (0.235, 0.24), (0.21, 0.4), (0.17, 0.5), (0.08, 0.55), (0, 0.56)], 'mostaza', 22).metal(0.8)
    dentro = torno([(0, 0.3), (0.15, 0.28), (0.24, 0.06)], 'oxido', 18)
    return _posar(unir(
        cuerpo, dentro, aro(0.265, 0.02, 'amarillo', 22, 5, en=(0, 0.185, 0)).metal(0.8),
        cilindro(0.03, 0.3, 'madera_oscura', 6, bisel=0, en=(0, 0, 0)), esfera(0.095, 'rojo_oscuro', 10, en=(0.05, -0.03, 0)).metal(0.4),
        aro(0.085, 0.036, 'rojo_oscuro', 12, 6).girar('x', 90).mover(0, 0.62, 0),
    ), rodar=-24, recostar=62)


MODELOS = {
    'obj_cuchara': cuchara, 'obj_palo': palo, 'obj_cinta': cinta, 'obj_cobija': cobija, 'obj_media': media,
    'obj_jabon': jabon, 'obj_carton': carton, 'obj_alambre': alambre, 'obj_lima': lima, 'obj_tijeras': tijeras,
    'obj_tubo': tubo_agua, 'obj_arepa': arepa, 'obj_tinto': tinto, 'obj_pala': pala, 'obj_tapete': tapete,
    'obj_muneco': muneco, 'obj_ganzua': ganzua, 'obj_cortafrio': cortafrio,
    'marca_exclamacion': marca_exclamacion, 'marca_interrogacion': marca_interrogacion, 'marca_zzz': marca_zzz,
    'flecha': flecha, 'moneda': moneda, 'campana': campana,
}
SIN_PISO = tuple(MODELOS)       # van en la mano, en el bolso o flotando: el piso no les hace sombra
