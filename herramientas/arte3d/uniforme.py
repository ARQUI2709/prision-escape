"""Cuerpo y uniformes de presos y guardias: caqui con naranja y camuflado azul pixelado.

Usa el esqueleto de `humano.py`. El cuerpo es liso y los detalles van pintados: rostro, solapas, bolsillos, botones y correa son
figuras planas que `calcar` proyecta sobre la superficie. Solo tiene volumen lo que cuelga o se lleva en la mano.
El camuflado también es color: un cuadro de la malla es un «píxel» de la tela.
"""
import numpy as np

from .humano import CABEZA, HUESOS, Figura
from .malla import Malla, bloque, capsula, elipsoide, extruir, texto, torno, tubo, unir
from .paleta import a_rgb, aclarar, mezclar, oscurecer

CAQUI, NARANJA, BOTA_PRESO = '#a88c5e', '#f0702e', '#54402f'
CAMUFLADO = ('#22386a', '#34548c', '#5a80b8', '#8dabd6')
NEGRO = '#2b2c33'
ESTRECHA = (0.80, 1.0, 0.90)        # la cabeza de `humano` se angosta a esto, con pelo y accesorios
ABRE = 20                           # grados que se separan los brazos del cuerpo
PIERNA_X = 0.125
CUADRADO = 2.7                      # exponente de la planta del tronco: 2 es un óvalo; más, un cuadro redondeado
# altura, medio ancho, medio fondo
TRONCO = np.array([(0.405, 0.258, 0.172), (0.44, 0.262, 0.178), (0.55, 0.258, 0.180), (0.66, 0.250, 0.172), (0.76, 0.238, 0.158),
                   (0.82, 0.226, 0.146), (0.862, 0.186, 0.124), (0.90, 0.105, 0.095)])


# ---------------------------------------------------------------- superficies

def lienzo(puntos, color) -> Malla:
    """Superficie de una cuadrícula de puntos (filas, columnas, 3). Los triángulos salen de a dos por cuadro."""
    q = np.asarray(puntos, dtype=float)
    a, b, c, d = q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]
    return Malla(np.stack([a, b, c, a, c, d], 2).reshape(-1, 3, 3), a_rgb(color), angulo=60)


def anillos(filas, color, lados=20, n=CUADRADO, en=(0, 0, 0)) -> Malla:
    """Tubo vertical de sección redondeada. `filas`: (altura, medio ancho, medio fondo), de abajo hacia arriba."""
    t = np.linspace(0, 2 * np.pi, lados + 1)
    s, k = np.sin(t), np.cos(t)
    r = (np.abs(s) ** n + np.abs(k) ** n) ** (-1 / n)
    return lienzo([np.column_stack([s * r * hx, np.full(lados + 1, y), k * r * hz]) for y, hx, hz in filas], color).mover(*en)


def _repartir(filas, paso):
    """Las mismas filas, con una cada `paso` de altura."""
    filas = np.asarray(filas, dtype=float)
    y = np.linspace(filas[0, 0], filas[-1, 0], max(2, round((filas[-1, 0] - filas[0, 0]) / paso) + 1))
    return np.column_stack([y, np.interp(y, filas[:, 0], filas[:, 1]), np.interp(y, filas[:, 0], filas[:, 2])])


def _filtrar(malla: Malla, cuales) -> Malla:
    """La malla con solo esos triángulos."""
    return malla._con(**{campo: getattr(malla, campo)[cuales] for campo in 'pcbma'})


def camuflar(malla: Malla, semilla=0) -> Malla:
    """Pinta cada cuadro de un `lienzo` con uno de los cuatro azules, en manchas de borde pixelado."""
    centro = malla.p.reshape(-1, 6, 3).mean(1) + semilla * 1.7
    x, y, z = centro.T * 21
    ruido = (np.sin(x + 1.3 * np.sin(y * 1.1)) + np.sin(y * 1.2 + 1.5 * np.sin(z * 0.9 + x * 0.4)) + np.sin(z * 1.1 - x * 0.7))
    ruido += np.random.default_rng(semilla + 5).uniform(-0.9, 0.9, len(ruido))
    tono = np.searchsorted([-1.0, 0.35, 1.45], ruido)
    color = np.array([a_rgb(c) for c in CAMUFLADO])[tono]
    return malla._con(c=np.broadcast_to(np.repeat(color, 2, 0)[:, None], malla.p.shape))


# ---------------------------------------------------------------- pintura

def plana(contorno, color, huecos=()) -> Malla:
    """Figura (x, y) sin grosor que mira a +z."""
    return _solo_frente(extruir(contorno, 0.01, color, huecos))


def calcar(destino: Malla, figura: Malla, capa=1, giro=0, inclina=0, lado=0.035) -> Malla:
    """Proyecta una figura plana sobre `destino`. `giro` es la cara que se pinta (0 frente, 90 costado izquierdo, 180 espalda) e
    `inclina` la mira desde arriba. La `capa` mayor queda encima."""
    base = destino.girar('y', -giro).girar('x', inclina)
    figura = figura.subdividir(lado)
    x, y = figura.p[..., 0].ravel(), figura.p[..., 1].ravel()
    a, b, c = base.p[:, 0], base.p[:, 1], base.p[:, 2]
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    bien = np.abs(det) > 1e-10
    a, b, c, det = a[bien], b[bien], c[bien], det[bien]
    dx, dy = x[:, None] - c[:, 0], y[:, None] - c[:, 1]
    u = ((b[:, 1] - c[:, 1]) * dx + (c[:, 0] - b[:, 0]) * dy) / det
    v = ((c[:, 1] - a[:, 1]) * dx + (a[:, 0] - c[:, 0]) * dy) / det
    z = np.where((u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6), u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2], -np.inf).max(1)
    if not np.isfinite(z).all():
        raise ValueError('La figura se sale de la superficie')
    p = np.stack([x, y, z + 0.0025 + 0.0015 * capa], -1).reshape(-1, 3, 3)
    return figura._con(p=p).girar('x', -inclina).girar('y', giro)


def redondeado(x0, x1, y0, y1, radio=0.014):
    """Contorno de un rectángulo de esquinas redondas."""
    t = np.radians([0, 45, 90])
    return np.concatenate([np.column_stack([cx + radio * np.cos(t + g), cy + radio * np.sin(t + g)]) for cx, cy, g in (
        (x1 - radio, y1 - radio, 0), (x0 + radio, y1 - radio, np.pi / 2), (x0 + radio, y0 + radio, np.pi), (x1 - radio, y0 + radio, 1.5 * np.pi))])


def costura(x0, x1, y0, y1, color, grueso=0.009) -> Malla:
    """Solo el borde de un rectángulo: bolsillos."""
    g = grueso
    return plana(redondeado(x0, x1, y0, y1), color, [redondeado(x0 + g, x1 - g, y0 + g, y1 - g, 0.007)])


def raya(x0, y0, x1, y1, color, grueso=0.009) -> Malla:
    d = np.array([x1 - x0, y1 - y0], dtype=float)
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * grueso / 2
    a, b = np.array([x0, y0]), np.array([x1, y1])
    return plana([a - n, b - n, b + n, a + n], color)


# ---------------------------------------------------------------- tronco

class Tronco:
    """El tronco de alguien: `ancho` lo ensancha y `barriga` empuja el frente."""

    def __init__(self, ancho=1.0, barriga=0.0):
        self.ancho, self.barriga = ancho, barriga

    def _bulto(self, y):
        return self.barriga * np.clip(1 - ((np.asarray(y) - 0.55) / 0.24) ** 2, 0, 1)

    def cuerpo(self, color, lados=28, paso=None) -> Malla:
        filas = TRONCO * (1, self.ancho, 1)
        if paso:
            filas = _repartir(filas, paso)
        filas = np.vstack([(0.42, 0.17 * self.ancho, 0.11), filas])     # el revés del ruedo
        return self._panza(anillos(filas, color, lados))

    def _panza(self, malla):
        return malla.deformar(lambda x, y, z: (x, y, np.where(z > 0, z * (1 + self._bulto(y) / 0.17), z)))

    def hombros(self, color, fondo=1.0) -> Malla:
        """Retazo de color en cada hombro, del cuello a la costura de la manga, por delante y por detrás. `fondo` es hasta qué z llega."""
        filas = _repartir(TRONCO, 0.02)
        filas = filas[filas[:, 0] > 0.795] * (1, self.ancho * 1.015, 1.025) + (0.004, 0, 0)
        m = anillos(filas, color, 48)
        centro = np.abs(m.p.reshape(-1, 6, 3).mean(1).repeat(2, 0))
        lado = (centro[:, 0] > 0.112) & (centro[:, 2] < fondo)
        return _filtrar(m, lado)


def _solapas(cuerpo, color, fondo, borde) -> Malla:
    """Cuello abierto en V, pintado: `fondo` es lo que se ve adentro. Atrás lleva una tirilla que abraza la nuca."""
    escote = plana([(-0.066, 0.872), (0, 0.735), (0.066, 0.872)], fondo)
    ala = [(0.000, 0.728), (0.060, 0.748), (0.090, 0.772), (0.150, 0.790), (0.122, 0.864), (0.060, 0.874)]
    orilla = [(-0.004, 0.716), (0.064, 0.737), (0.095, 0.761), (0.163, 0.782), (0.129, 0.868), (0.052, 0.878)]
    nuca = torno([(0.150, 0.846), (0.128, 0.905), (0.092, 0.895)], color, 16).escalar(1, 1, 0.92)
    atras = nuca.p.mean(1)[:, 2] < 0.05
    nuca = _filtrar(nuca, atras)
    return unir(calcar(cuerpo, plana(orilla, borde), 6).simetrica(), calcar(cuerpo, plana(ala, color), 7).simetrica(),
                calcar(cuerpo, escote, 8), nuca)


# ---------------------------------------------------------------- brazos y piernas

def _al_hombro(malla, lado) -> Malla:
    """De brazo colgando a brazo abierto, girando en el hombro."""
    return malla.girar('z', ABRE * lado, HUESOS['brazo_izq'][1] if lado > 0 else HUESOS['brazo_der'][1])


def _mano(piel, lado, x) -> Malla:
    """Manopla lisa con pulgar."""
    palma = anillos([(0.385, 0.004, 0.004), (0.392, 0.024, 0.028), (0.415, 0.037, 0.044), (0.450, 0.045, 0.053), (0.485, 0.044, 0.050),
                     (0.515, 0.040, 0.043)], piel, 10, 2.2)
    return unir(palma.mover(x, 0, 0.008), capsula(0.020, 0.080, piel, 8).girar('x', -35).mover(x - 0.026 * lado, 0.425, 0.045))


def brazo(lado, piel, tela, larga=False, grosor=1.0, camuflado=False) -> Malla:
    x, g = 0.245 * lado, grosor
    piezas = [_mano(piel, lado, x)]
    if larga:
        filas = [(0.525, 0.070 * g, 0.070 * g), (0.60, 0.082 * g, 0.082 * g), (0.70, 0.086 * g, 0.088 * g), (0.79, 0.084 * g, 0.090 * g),
                 (0.835, 0.060 * g, 0.070 * g), (0.856, 0.012, 0.012)]
        manga = anillos(_repartir(filas, 0.040) if camuflado else filas, tela, 14 if camuflado else 12, 2.1)
        puno = anillos([(0.505, 0.045, 0.045), (0.500, 0.068 * g, 0.068 * g), (0.540, 0.074 * g, 0.074 * g)],
                       CAMUFLADO[0] if camuflado else tela, 12, 2.1)
        piezas += [(camuflar(manga, 2 + lado) if camuflado else manga).mover(x), puno.mover(x)]
    else:
        antebrazo = anillos([(0.480, 0.043, 0.045), (0.54, 0.052 * g, 0.054 * g), (0.57, 0.056 * g, 0.057 * g),
                              (0.60, 0.058 * g, 0.059 * g), (0.63, 0.060 * g, 0.060 * g), (0.68, 0.062 * g, 0.062 * g)], piel, 12, 2)
        manga = anillos([(0.660, 0.060 * g, 0.060 * g), (0.632, 0.093 * g, 0.095 * g), (0.645, 0.096 * g, 0.098 * g),
                         (0.74, 0.090 * g, 0.095 * g), (0.80, 0.082 * g, 0.090 * g), (0.835, 0.060 * g, 0.070 * g), (0.856, 0.012, 0.012)],
                        tela, 14, 2.1)
        ruedo = anillos([(0.650, 0.0985 * g, 0.1005 * g), (0.661, 0.0975 * g, 0.1000 * g)], oscurecer(tela, 0.26), 14, 2.1)
        piezas += [antebrazo.mover(x), manga.mover(x), ruedo.mover(x)]
    return _al_hombro(unir(piezas), lado)


def bota(lado, color, suela, cana=0.17) -> Malla:
    """Bota de punta redonda con los cordones pintados."""
    x = PIERNA_X * lado
    cuero = unir(bloque(0.196, cana - 0.02, 0.200, color, 0.07, 1, (0, 0.02, -0.012)).metal(0.2),
                 bloque(0.212, 0.124, 0.262, color, 0.080, 1, (0, 0.014, 0.058)).metal(0.3))
    cordones = unir([raya(-0.032, y, 0.032, y, aclarar(color, 0.30), 0.010) for y in (-0.062, -0.038, -0.014)])
    return unir(cuero, calcar(cuero, cordones, inclina=45),
                anillos([(0, 0.106, 0.156), (0.034, 0.108, 0.158), (0.036, 0.080, 0.125)], suela, 16, 2.9, (0, 0, 0.036))).mover(x)


def pierna(lado, tela, color_bota, suela, camuflado=False) -> Malla:
    x = PIERNA_X * lado
    filas = [(0.150, 0.080, 0.085), (0.134, 0.106, 0.114), (0.160, 0.112, 0.120), (0.235, 0.108, 0.118), (0.26, 0.109, 0.120),
             (0.285, 0.110, 0.122), (0.31, 0.111, 0.124), (0.335, 0.113, 0.126),
             (0.47, 0.112, 0.130)]
    if camuflado:
        filas = np.vstack([filas[:1], _repartir(filas[1:], 0.042)])
    tubo_tela = anillos(filas, tela, 16, 2.5)
    return unir((camuflar(tubo_tela, 7 + lado) if camuflado else tubo_tela).mover(x), bota(lado, color_bota, suela))


# ---------------------------------------------------------------- los dos uniformes

def _z_cara(x, y):
    """z de la piel del rostro, antes de angostar la cabeza."""
    c, radio = CABEZA, 0.17
    dx = np.maximum(np.abs(x) - (c['ancho'] / 2 - radio), 0)
    dy = np.maximum(np.abs(y - c['base'] - c['alto'] / 2) - (c['alto'] / 2 - radio), 0)
    return c['fondo'] / 2 - radio + np.sqrt(np.maximum(radio ** 2 - dx * dx - dy * dy, 0))


def pintar(contorno, color, capa=1, huecos=()) -> Malla:
    """Figura plana (x, y) pintada en la piel: sigue la curva del rostro y no tiene volumen. La `capa` mayor queda encima."""
    m = plana(contorno, color, huecos).subdividir(0.06)
    return m.deformar(lambda x, y, z: (x, y, _z_cara(x, y) + 0.0015 + 0.0015 * capa))


def ovalo(x, y, rx, ry, color, capa=1, giro=0, lados=14) -> Malla:
    t, g = np.arange(lados) * 2 * np.pi / lados, np.radians(giro)
    a, b = rx * np.cos(t), ry * np.sin(t)
    return pintar(np.column_stack([x + a * np.cos(g) - b * np.sin(g), y + a * np.sin(g) + b * np.cos(g)]), color, capa)


def trazo(puntos, grueso, color, capa=1) -> Malla:
    """Pincelada por `puntos`, llena en el centro y fina en las puntas."""
    q = np.asarray(puntos, dtype=float)
    d = np.gradient(q, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    medio = grueso / 2 * (0.45 + 0.55 * np.sin(np.linspace(0, np.pi, len(q))))[:, None]
    return pintar(np.concatenate([q - n * medio, (q + n * medio)[::-1]]), color, capa)


def arco(x, y, ancho, curva, veces=7):
    """Puntos de una curva centrada en (x, y); con `curva` positiva las puntas suben."""
    u = np.linspace(-1, 1, veces)
    return np.column_stack([x + u * ancho / 2, y + curva * u * u])


def cara(piel, cejas, ceja=0.0, pestanas=False, ojos=True, nariz=1.0, tono_nariz=None, orejas=1.0) -> Malla:
    """Cabeza con el rostro pintado: ojos, cejas, nariz y rubor. `ceja` positiva la frunce. La boca la pone cada quien."""
    c, y = CABEZA, 1.130
    pincelada = arco(0.100, y + 0.080, 0.100, -0.012)
    pincelada[:, 1] += (pincelada[:, 0] - 0.100) * ceja
    k = orejas
    lado = [trazo(pincelada, 0.020 if pestanas else 0.026, cejas), ovalo(0.158, y - 0.066, 0.030, 0.019, mezclar(piel, 'rojo', 0.20)),
            elipsoide(0.042 * k, 0.058 * k, 0.045, piel, 8, (c['ancho'] / 2 + 0.006 * k ** 4, y - 0.035, -0.01))]
    if ojos:
        lado += [ovalo(0.098, y, 0.036, 0.047, 'tinta'), ovalo(0.110, y + 0.018, 0.012, 0.014, 'blanco', 2, lados=8),
                 ovalo(0.089, y - 0.020, 0.007, 0.008, 'gris_claro', 2, lados=6)]
    if pestanas:
        lado.append(trazo([(0.062, y + 0.036), (0.098, y + 0.050), (0.130, y + 0.040), (0.156, y + 0.052)], 0.020, 'tinta', 2))
    punta = trazo(arco(0, y - 0.048, 0.050, 0.012), 0.016, oscurecer(piel, 0.30))
    if nariz > 1:
        punta = unir(ovalo(0, y - 0.042, 0.030 * nariz, 0.022 * nariz, tono_nariz or oscurecer(piel, 0.12)),
                     ovalo(-0.012, y - 0.034, 0.012, 0.007, aclarar(tono_nariz or piel, 0.35), 2, lados=8))
    return unir(bloque(c['ancho'], c['alto'], c['fondo'], piel, 0.17, 3, (0, c['base'], 0)), unir(lado).simetrica(), punta)


def boca(ancho=0.11, y=1.022, curva=0.016, color='#6b2428', grueso=0.016) -> Malla:
    """Boca cerrada: con `curva` positiva sonríe, negativa regaña."""
    return trazo(arco(0, y, ancho, curva), grueso, color, 2)


def sonrisa(ancho=0.13, y=1.040, alto=0.050, oro=None) -> Malla:
    """Boca abierta pintada, con los dientes de arriba. `oro` es la x del diente dorado."""
    t = np.linspace(0, np.pi, 10)
    luna = np.column_stack([-ancho / 2 * np.cos(t), y - alto * np.sin(t) ** 0.8 + 0.010 * np.cos(t) ** 2])
    dientes = np.column_stack([-ancho * 0.38 * np.cos(t), y - 0.004 - alto * 0.36 * np.sin(t) ** 0.5])
    capas = [pintar(luna, '#6b2428', 2), pintar(dientes, 'blanco', 3)]
    if oro is not None:
        capas.append(pintar(redondeado(oro - 0.014, oro + 0.014, y - alto * 0.40, y - 0.005, 0.005), 'mostaza', 4))
    return unir(capas)


def bigote(color, ancho=0.20, y=1.044) -> Malla:
    """Mostacho pintado de una sola pieza, con las puntas caídas."""
    k = ancho / 0.20
    medio = [(0, 0.018), (0.030, 0.026), (0.065, 0.014), (0.100, -0.026), (0.066, -0.030), (0.030, -0.018), (0, -0.008)]
    borde = medio + [(-a, b) for a, b in medio[-2:0:-1]]
    return pintar([(a * k, y + b) for a, b in borde], color, 5)


def preso(piel, cejas, numero, encima=(), ancho=1.0, barriga=0.0, grosor=1.0, **rasgos) -> Figura:
    """Uniforme caqui: hombros y franja naranjas, bolsillo al pecho y botas cafés. `encima` es la boca, el pelo y lo que lleve en la
    cabeza, a la medida de `CABEZA`; `rasgos` son los de `cara`."""
    f, t = Figura(), Tronco(ancho, barriga)
    hilo, claro = oscurecer(CAQUI, 0.36), aclarar(CAQUI, 0.10)
    cuerpo = t.cuerpo(CAQUI)
    f.sumar('cabeza', unir(cara(piel, cejas, **rasgos), *encima).escalar(*ESTRECHA))
    f.sumar('cadera', bloque(0.43 * ancho, 0.13, 0.27, CAQUI, 0.06, 1, (0, 0.385, 0)))
    f.sumar('torso', cuerpo, t.hombros(NARANJA), capsula(0.098, 0.14, piel, 10, (0, 0.815, 0)), _solapas(cuerpo, claro, piel, hilo))
    f.sumar('torso', calcar(cuerpo, unir(raya(0.028, 0.412, 0.028, 0.735, hilo, 0.007), costura(0.075, 0.180, 0.590, 0.722, hilo),
                                         raya(0.080, 0.690, 0.175, 0.690, hilo))))
    for capa, radio, color in ((1, 0.016, hilo), (2, 0.011, aclarar(CAQUI, 0.5))):
        f.sumar('torso', calcar(cuerpo, unir([plana(_circulo(0, y, radio), color) for y in (0.45, 0.53, 0.61, 0.69)]), capa))
    f.sumar('torso', calcar(cuerpo, _solo_frente(texto(numero, 0.14, NARANJA, 0.01, (0, 0.56, 0))), giro=180))
    franja = anillos([(0.140, 0.112, 0.120), (0.235, 0.111, 0.121), (0.26, 0.112, 0.123), (0.285, 0.113, 0.125), (0.31, 0.114, 0.127),
                      (0.335, 0.116, 0.129), (0.46, 0.115, 0.133)], NARANJA, 32, 2.5)
    medio = franja.p.reshape(-1, 6, 3).mean(1).repeat(2, 0)
    al_lado = (medio[:, 0] > 0.09) & (medio[:, 2] > -0.045) & (medio[:, 2] < 0.075)
    franja = _filtrar(franja, al_lado).mover(PIERNA_X)
    for lado, hueso in ((1, 'izq'), (-1, 'der')):
        f.sumar(f'pierna_{hueso}', pierna(lado, CAQUI, BOTA_PRESO, '#33271f'), franja if lado > 0 else franja.espejo())
        f.sumar(f'brazo_{hueso}', brazo(lado, piel, CAQUI, grosor=grosor))
    return f


def _circulo(x, y, radio, lados=10):
    u = np.arange(lados) * 2 * np.pi / lados
    return np.column_stack([x + radio * np.cos(u), y + radio * np.sin(u)])


def _solo_frente(m: Malla) -> Malla:
    normal = np.cross(m.p[:, 1] - m.p[:, 0], m.p[:, 2] - m.p[:, 0])
    al_frente = normal[:, 2] > 0.9 * np.linalg.norm(normal, axis=1)
    return _filtrar(m, al_frente)


def guardia(piel, cejas, encima=(), ancho=1.0, barriga=0.0, grosor=1.0, llaves=False, talla=1.0, ladeo=0, **rasgos) -> Figura:
    """Camuflado azul: camiseta negra, hombreras, correa con hebilla y estuche, tonfa, botas negras, linterna y gorra. `talla` y
    `ladeo` son de la gorra."""
    f, t = Figura(), Tronco(ancho, barriga)
    hilo = '#182950'
    cuerpo = camuflar(t.cuerpo(CAMUFLADO[0], 32, 0.044), 1)
    craneo = unir(cara(piel, cejas, **rasgos), *encima).escalar(*ESTRECHA)
    f.sumar('cabeza', _filtrar(craneo, ~(craneo.p[..., 1] > 1.27).all(1)), gorra(talla, ladeo))
    f.sumar('cadera', bloque(0.43 * ancho, 0.13, 0.27, CAMUFLADO[1], 0.06, 1, (0, 0.385, 0)))
    f.sumar('torso', cuerpo, t.hombros(NEGRO, 0.055), capsula(0.098, 0.14, piel, 10, (0, 0.815, 0)),
            _solapas(cuerpo, CAMUFLADO[2], NEGRO, hilo))
    bolsillo = unir(costura(0.060, 0.186, 0.605, 0.728, hilo), raya(0.065, 0.688, 0.181, 0.688, hilo),
                    plana(_circulo(0.123, 0.676, 0.009, 8), hilo))
    f.sumar('torso', calcar(cuerpo, raya(0, 0.412, 0, 0.735, hilo)), calcar(cuerpo, bolsillo).simetrica(), _correa(t, cuerpo))
    if llaves:
        aro_llaves = plana(_circulo(-0.130, 0.474, 0.036, 14), 'mostaza', [_circulo(-0.130, 0.474, 0.021, 12)])
        llave = unir(raya(-0.146, 0.450, -0.160, 0.412, 'acero_claro', 0.020), raya(-0.118, 0.450, -0.106, 0.416, 'acero_claro', 0.020))
        f.sumar('torso', calcar(cuerpo, llave, 1), calcar(cuerpo, aro_llaves, 2))
    for lado, hueso in ((1, 'izq'), (-1, 'der')):
        pantalon = pierna(lado, CAMUFLADO[0], NEGRO, '#1b1b20', True)
        cargo = unir(costura(-0.062, 0.062, 0.225, 0.345, hilo), raya(-0.056, 0.308, 0.056, 0.308, hilo))
        f.sumar(f'pierna_{hueso}', pantalon, calcar(pantalon, cargo, giro=90 * lado))
        f.sumar(f'brazo_{hueso}', brazo(lado, piel, CAMUFLADO[0], True, grosor, True))
    f.sumar('brazo_der', _al_hombro(_linterna(), -1))
    return f


def _linterna() -> Malla:
    """En la mano derecha, algo caída: al doblar el codo queda apuntando al frente."""
    m = unir(torno([(0, -0.10), (0.036, -0.09), (0.036, 0.08), (0.066, 0.125), (0.068, 0.175)], 'carbon', 10),
             torno([(0.068, 0.170), (0.075, 0.180), (0.072, 0.206), (0.056, 0.206)], 'acero_claro', 10).metal(0.8),
             torno([(0.058, 0.200), (0.030, 0.210), (0, 0.212)], 'luz_calida', 10).brillar())
    return m.girar('x', 122).mover(-0.245, 0.45, 0.034)


def _correa(t: Tronco, cuerpo) -> Malla:
    """La cinta y la hebilla van pintadas; el estuche y la tonfa cuelgan."""
    a = t.ancho
    filas = _repartir(TRONCO, 0.005)
    filas = filas[(filas[:, 0] > 0.498) & (filas[:, 0] < 0.565)][[0, -1]] * (1, a, 1) + (0, 0.004, 0.004)
    cinta = t._panza(anillos(filas, NEGRO, 32))
    hebilla = calcar(cinta, plana(redondeado(-0.050, 0.050, 0.503, 0.558, 0.012), '#6b6d78').metal(0.5), 1)
    broche = calcar(cinta, unir(raya(-0.016, 0.508, -0.016, 0.553, NEGRO, 0.007), raya(0.016, 0.508, 0.016, 0.553, NEGRO, 0.007)), 2)
    estuche = bloque(0.056, 0.145, 0.105, NEGRO, 0.024, 1, (0, 0.425, 0))
    palo = torno([(0, 0.17), (0.022, 0.175), (0.027, 0.20), (0.025, 0.50), (0.020, 0.51), (0.020, 0.60), (0.029, 0.61), (0.027, 0.645), (0, 0.65)],
                 '#24242a', 8).metal(0.5)
    mango = tubo([(0, 0.49, 0), (0, 0.49, 0.095)], 0.018, '#24242a', 6).metal(0.5) + elipsoide(0.028, 0.028, 0.028, '#24242a', 6, (0, 0.49, 0.105))
    return unir(cinta, hebilla, broche, estuche.mover(-0.283 * a, 0, 0.050), unir(palo, mango).mover(0.302 * a, 0, 0.010))


def tendera(piel, cejas, encima=(), **rasgos) -> Figura:
    """Doña Chela no lleva uniforme: blusa roja de flores, falda y delantal, con los estampados pintados."""
    f, t = Figura(), Tronco(1.0, 0.02)
    cuerpo = t.cuerpo('rojo')
    f.sumar('cabeza', unir(cara(piel, cejas, **rasgos), *encima).escalar(*ESTRECHA))
    f.sumar('torso', cuerpo, capsula(0.098, 0.14, piel, 10, (0, 0.815, 0)), _solapas(cuerpo, 'crema', piel, 'rojo_oscuro'))
    flores = ((-0.175, 0.74, 'mostaza'), (0.180, 0.72, 'celeste'), (0.190, 0.60, 'mostaza'), (-0.190, 0.62, 'celeste'), (0.185, 0.49, 'celeste'),
              (-0.185, 0.50, 'mostaza'))
    atras = flores + ((-0.06, 0.74, 'mostaza'), (0.07, 0.68, 'celeste'), (-0.05, 0.62, 'celeste'), (0.05, 0.56, 'mostaza'))
    for giro, ramo in ((0, flores), (180, atras)):
        f.sumar('torso', calcar(cuerpo, unir([plana(_circulo(x, y, 0.024), c) for x, y, c in ramo]), 1, giro),
                calcar(cuerpo, unir([plana(_circulo(x, y, 0.009, 6), 'blanco') for x, y, _ in ramo]), 2, giro))
    f.sumar('torso', calcar(cuerpo, plana(redondeado(-0.130, 0.130, 0.412, 0.715), 'blanco'), 1),
            calcar(cuerpo, unir(plana(redondeado(-0.130, 0.130, 0.680, 0.715, 0.010), 'agua'), costura(-0.075, 0.075, 0.450, 0.560, 'agua')), 2),
            calcar(cuerpo, raya(-0.23, 0.52, 0.23, 0.52, 'blanco', 0.030), 1, 180))
    falda = anillos([(0.215, 0.10, 0.08), (0.205, 0.262, 0.200), (0.30, 0.258, 0.196), (0.46, 0.235, 0.165)], 'rojo_oscuro', 28)
    f.sumar('cadera', falda, calcar(falda, plana([(-0.150, 0.235), (0.150, 0.235), (0.130, 0.450), (-0.130, 0.450)], 'blanco')))
    for lado, hueso in ((1, 'izq'), (-1, 'der')):
        x = 0.110 * lado
        media = anillos([(0.05, 0.058, 0.060), (0.18, 0.066, 0.070), (0.235, 0.068, 0.072), (0.26, 0.069, 0.073), (0.285, 0.070, 0.074),
                         (0.31, 0.071, 0.075), (0.335, 0.072, 0.076), (0.45, 0.076, 0.080)], piel, 12, 2, (x, 0, 0))
        f.sumar(f'pierna_{hueso}', media, bloque(0.165, 0.105, 0.270, 'tinta', 0.055, 1, (x, 0, 0.035)).metal(0.3))
        f.sumar(f'brazo_{hueso}', brazo(lado, piel, 'rojo'))
    return f


def gorra(talla=1.0, ladeo=0) -> Malla:
    """Gorra camuflada de visera corta. Va sobre la cabeza ya angostada."""
    filas = [(-0.010, 0.198, 0.207), (0.04, 0.206, 0.215), (0.10, 0.208, 0.214), (0.135, 0.196, 0.202)]
    copa = camuflar(anillos(_repartir(filas, 0.036), CAMUFLADO[0], 24, 2.5), 4)
    tapa = camuflar(anillos([(0.135, 0.196, 0.202), (0.152, 0.150, 0.156), (0.158, 0.075, 0.078), (0.159, 0.001, 0.001)],
                            CAMUFLADO[0], 20, 2.5), 6)
    banda = anillos([(-0.014, 0.190, 0.200), (-0.014, 0.206, 0.215), (0.022, 0.211, 0.220), (0.022, 0.200, 0.210)], CAMUFLADO[0], 24, 2.5)
    u = np.radians(np.linspace(-62, 62, 9))
    adentro = np.column_stack([0.190 * np.sin(u), 0.200 * np.cos(u)])
    afuera = np.column_stack([0.208 * np.sin(u), 0.206 * np.cos(u) + 0.082 * np.cos(u * 90 / 62)])
    visera = extruir(np.concatenate([afuera, adentro[::-1]]), 0.024, CAMUFLADO[1], bisel=0.008).girar('x', 90)
    visera = visera.deformar(lambda x, y, z: (x, y - 0.12 * (z - 0.2) - 0.5 * x * x, z))
    return unir(copa, tapa, banda, visera).escalar(talla).girar('x', -7).girar('z', ladeo).mover(0, 1.235, -0.004)
