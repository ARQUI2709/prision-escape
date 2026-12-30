"""Los presos del Patio 4, los cuatro jugadores y Doña Chela.

Todos los presos llevan el mismo uniforme (`uniforme.preso`); se distinguen por el pelo, los accesorios, la contextura y el rostro,
que va pintado. El pelo se modela a la medida de `CABEZA` y `uniforme` lo angosta junto con ella.
"""
import math

import numpy as np

from .malla import Malla, aro, bloque, cilindro, elipsoide, esfera, torno, tubo, unir
from .paleta import aclarar, mezclar, oscurecer
from .uniforme import (_al_hombro, _circulo, anillos, arco, bigote, boca, calcar, ovalo, pintar, plana, preso, sonrisa, tendera, trazo)


# ---------------------------------------------------------------- pelo

def mechon(desde, hasta, radio, color, lados=7) -> Malla:
    """Huso con punta que va de un punto a otro: copetes, crestas, puntas de pelo."""
    a, b = np.array(desde, dtype=float), np.array(hasta, dtype=float)
    d = b - a
    largo = np.linalg.norm(d)
    perfil = [(0, 0), (radio * 0.85, largo * 0.08), (radio, largo * 0.35), (radio * 0.66, largo * 0.72), (0, largo)]
    m = torno(perfil, color, lados, angulo=80)
    m = m.girar('x', math.degrees(math.acos(np.clip(d[1] / largo, -1, 1)))).girar('y', math.degrees(math.atan2(d[0], d[2])))
    return m.mover(*a)


def cuadrar(malla, hx, hz, n=3.0) -> Malla:
    """Convierte un torno de radio 1 en un anillo con la planta de la cabeza (un cuadrado de esquinas redondas de mitades hx, hz)."""
    def f(x, y, z):
        r = np.hypot(x, z)
        k = np.where(r > 1e-9, r / np.maximum(1e-9, (np.abs(x) ** n + np.abs(z) ** n) ** (1 / n)), 1)
        return x * k * hx, y, z * k * hz
    return malla.deformar(f)


def casco(color, tope=1.40, frente=1.225, nuca=0.98, hx=0.258, hz=0.238, atras=0.012, lados=20) -> Malla:
    """Masa de pelo que envuelve el cráneo: corta sobre la frente y larga hasta la nuca, con el borde lleno."""
    perfil = [(0.82, 0), (0.97, 0.05), (1, 0.24), (0.99, 0.56), (0.91, 0.79), (0.68, 0.94), (0.36, 0.99), (0, 1)]
    m = cuadrar(torno(perfil, color, lados, angulo=80), hx, hz, 2.8)

    def f(x, y, z):
        t = np.clip((z + 0.06) / 0.13, 0, 1)
        borde = nuca + (frente - nuca) * t
        return x, borde + (tope - borde) * y, z - atras
    return m.deformar(f)


def banda(color, y, alto=0.07, hx=0.262, hz=0.245, n=2.9, inclina=-10, lados=20, atras=0.012) -> Malla:
    """Cinta que rodea la cabeza."""
    m = torno([(0.94, 0), (1, 0.012), (1, alto - 0.012), (0.94, alto)], color, lados, angulo=60)
    return cuadrar(m, hx, hz, n).mover(0, -alto / 2).girar('x', inclina).mover(0, y, -atras)


def peinar(malla, color, sombra=0.28, luz=0.12, y0=1.0, y1=1.46):
    """Más oscuro abajo y más claro arriba, para que el volumen se lea desde lejos."""
    return malla.degradado(oscurecer(color, sombra), aclarar(color, luz), y0, y1)


# ---------------------------------------------------------------- jugadores

def jugador():
    """El nuevo: despeinado, risueño y con un trapo rojo amarrado en la muñeca."""
    pelo = 'pelo_castano'
    puntas = [((0.02, 1.33, 0.10), (0.20, 1.45, 0.29), 0.085), ((-0.10, 1.33, 0.10), (-0.02, 1.47, 0.29), 0.080),
              ((-0.16, 1.30, 0.08), (-0.25, 1.37, 0.24), 0.070), ((0.16, 1.32, 0.02), (0.34, 1.42, 0.10), 0.075),
              ((0.08, 1.36, -0.08), (0.22, 1.53, -0.06), 0.080), ((-0.08, 1.36, -0.02), (-0.18, 1.53, 0.04), 0.080),
              ((-0.17, 1.30, -0.10), (-0.33, 1.40, -0.16), 0.075), ((0.06, 1.30, -0.18), (0.14, 1.42, -0.34), 0.080),
              ((-0.08, 1.24, -0.19), (-0.14, 1.32, -0.35), 0.080), ((0.10, 1.10, -0.20), (0.15, 1.05, -0.31), 0.070),
              ((-0.05, 1.06, -0.20), (-0.09, 0.98, -0.30), 0.070)]
    melena = peinar(unir(casco(pelo), [mechon(a, b, r, pelo) for a, b, r in puntas]), pelo)
    f = preso('piel_media', pelo, '1', [sonrisa(), melena])
    trapo = anillos([(0.525, 0.056, 0.057), (0.565, 0.061, 0.062)], 'rojo', 12, 2, (0.245, 0, 0))
    return f.sumar('brazo_izq', _al_hombro(trapo, 1))


def jugador2():
    """La veloz: cola de caballo altísima, balaca verde agua y candongas."""
    pelo = 'pelo_negro'
    cola = [elipsoide(0.095, 0.095, 0.095, pelo, 8, (0, 1.385, -0.20)), elipsoide(0.115, 0.13, 0.105, pelo, 10, (0, 1.39, -0.33)),
            elipsoide(0.105, 0.15, 0.09, pelo, 10, (0.01, 1.24, -0.39)), mechon((0.01, 1.25, -0.39), (0.03, 0.90, -0.36), 0.095, pelo, 8)]
    candonga = aro(0.042, 0.013, 'mostaza', 10, 5).girar('x', 90).mover(0.262, 1.015, -0.005).metal(0.6)
    return preso('piel_morena', pelo, '2', [
        boca(0.11, 1.020, 0.018, 'rojo', 0.020), peinar(casco(pelo, 1.41, 1.245, 1.0), pelo), peinar(unir(cola), pelo),
        aro(0.075, 0.035, 'mostaza', 10, 6).girar('x', -45).mover(0, 1.40, -0.235), banda('agua', 1.285, 0.070, 0.272, 0.252),
        candonga.simetrica()], ancho=0.94, pestanas=True)


def jugador3():
    """El parchado: corte de mesa y audífonos rosados hechos con cinta y alambre."""
    pelo, rosa = 'pelo_negro', mezclar('rosado', 'rojo', 0.35)
    alto = bloque(0.50, 0.30, 0.46, pelo, 0.085, 2, (0, 1.215, -0.012)).afinar(1.10, 0.97)
    mitad = [(0.285, 1.12, 0), (0.292, 1.30, 0), (0.290, 1.44, 0), (0.255, 1.515, 0), (0.18, 1.545, 0)]
    diadema = tubo(mitad + [(-x, y, z) for x, y, z in mitad[::-1]], 0.028, rosa, 6).escalar(1, 1, 1.7)
    copa = cilindro(0.095, 0.075, rosa, 12, 0.02).girar('z', -90) + cilindro(0.055, 0.02, 'crema', 10, 0.006).girar('z', -90).mover(0.07)
    return preso('piel_oscura', pelo, '3', [
        sonrisa(0.14), ovalo(0, 0.968, 0.034, 0.016, pelo), diadema, copa.mover(0.235, 1.10, -0.005).simetrica(),
        peinar(casco(pelo, 1.36, 1.235, 1.03, 0.243, 0.223) + alto, pelo, 0.2, 0.16, 1.05, 1.52)])


def jugador4():
    """La tapada: gorro pescador morado y dos trenzas."""
    pelo, tela = 'pelo_castano', 'morado'
    pasos = [(0.232, 1.01, 0.065), (0.262, 0.945, 0.085), (0.290, 0.880, 0.105)]
    trenza = [elipsoide(0.064 - 0.003 * i, 0.052, 0.058, pelo, 8, q) for i, q in enumerate(pasos)]
    punta = [esfera(0.040, 'mostaza', 8, (0.306, 0.828, 0.118)), mechon((0.306, 0.83, 0.118), (0.335, 0.72, 0.135), 0.046, pelo, 6)]
    perfil = [(0.27, 0.035), (0.375, -0.035), (0.392, -0.012), (0.285, 0.075), (0.262, 0.20), (0.225, 0.245), (0, 0.262)]
    gorro = torno(perfil, tela, 16, angulo=60).degradado(oscurecer(tela, 0.15), aclarar(tela, 0.12))
    cinta = torno([(0.286, 0.072), (0.292, 0.078), (0.284, 0.122), (0.276, 0.126)], 'crema', 16)
    gorro = unir(gorro, cinta, esfera(0.03, 'crema', 8, (0, 0.262, 0))).escalar(1, 1, 0.94).girar('x', -16).mover(0, 1.250, -0.025)
    return preso('piel_clara', pelo, '4', [boca(0.11, 1.020, 0.020), peinar(casco(pelo, 1.36, 1.225, 0.99), pelo),
                                           unir(trenza, punta).simetrica(), gorro], ancho=0.94, pestanas=True)


# ---------------------------------------------------------------- presos

def efrain():
    """Don Efraín: canas peinadas hacia atrás, bigotazo y gafas de fondo de botella."""
    pelo = 'pelo_cano'
    ondas = [((-0.14, 1.30, 0.17), (-0.13, 1.42, -0.14), 0.075), ((0, 1.30, 0.19), (0, 1.45, -0.14), 0.085),
             ((0.14, 1.30, 0.17), (0.13, 1.42, -0.14), 0.075),
             ((0.22, 1.22, 0.06), (0.31, 1.17, -0.13), 0.075), ((-0.22, 1.22, 0.06), (-0.31, 1.17, -0.13), 0.075),
             ((0.10, 1.10, -0.21), (0.12, 0.96, -0.30), 0.075), ((-0.10, 1.10, -0.21), (-0.12, 0.96, -0.30), 0.075),
             ((0, 1.10, -0.22), (0, 0.95, -0.31), 0.075)]
    melena = peinar(unir(casco(pelo, 1.375, 1.265, 0.99), [mechon(a, b, r, pelo, 8) for a, b, r in ondas]), pelo, 0.12, 0.25)
    return preso('piel_media', pelo, '07', [melena, gafas('madera_oscura'), bigote(aclarar(pelo, 0.25), 0.23, 1.036)])


def gafas(montura):
    """Montura gruesa pintada alrededor de los ojos, con patas."""
    y = 1.130
    marco = pintar(_circulo(0.100, y, 0.074, 18), montura, 3, [_circulo(0.100, y, 0.057, 16)])
    pata = tubo([(0.168, y + 0.012, 0.190), (0.222, y + 0.012, 0.13), (0.240, y + 0.005, 0.0)], 0.012, montura, 5)
    return unir(unir(marco, pata).simetrica(), trazo(arco(0, y + 0.016, 0.060, -0.008), 0.018, montura, 3))


def mono():
    """El Mono: rubio de frasco, con la raíz oscura a la vista; cadena y sonrisa de catálogo."""
    pelo = 'pelo_mono'
    copete = [((-0.15, 1.36, -0.02), (0.02, 1.40, 0.31), 0.105), ((-0.13, 1.36, 0.06), (0.24, 1.32, 0.27), 0.100),
              ((-0.10, 1.38, -0.05), (0.33, 1.36, 0.10), 0.100), ((-0.16, 1.34, 0.03), (-0.29, 1.17, 0.12), 0.080),
              ((0.17, 1.30, -0.02), (0.31, 1.15, 0.03), 0.080), ((-0.10, 1.38, -0.08), (0.24, 1.36, -0.24), 0.100),
              ((-0.12, 1.36, -0.08), (-0.27, 1.26, -0.24), 0.095),
              ((0.13, 1.10, -0.20), (0.21, 0.88, -0.26), 0.080), ((0, 1.10, -0.21), (0.02, 0.85, -0.28), 0.085),
              ((-0.13, 1.10, -0.20), (-0.20, 0.88, -0.26), 0.080)]
    raiz = [mechon((-0.12, 1.385, -0.17), (-0.13, 1.40, 0.15), 0.052, 'pelo_castano', 7),
            mechon((-0.12, 1.41, -0.04), (0.02, 1.435, 0.09), 0.040, 'pelo_castano', 6),
            mechon((-0.12, 1.41, -0.06), (0.03, 1.425, -0.13), 0.038, 'pelo_castano', 6)]
    melena = peinar(unir(casco(pelo, 1.40, 1.235, 0.95), [mechon(a, b, r, pelo, 8) for a, b, r in copete]), pelo, 0.22, 0.2)
    f = preso('piel_clara', 'pelo_castano', '23', [sonrisa(0.15, 1.042, 0.054), melena, raiz])
    u = np.linspace(-1, 1, 13)
    cadena = [_circulo(0.072 * v, 0.752 + 0.075 * v * v, 0.0085, 8) for v in u]
    return f.sumar('torso', calcar(f.partes['torso'], unir([plana(c, 'mostaza') for c in cadena]).metal(0.7), 1))


def pecas():
    """Pecas: flaco, colorado y en punta."""
    pelo = 'pelo_rojo'
    puas = []
    for x, y, z, largo in ((0, 1.34, 0.13, 0.225), (0.14, 1.32, 0.11, 0.205), (-0.14, 1.32, 0.11, 0.205), (0.07, 1.36, -0.01, 0.225),
                           (-0.08, 1.36, -0.01, 0.225), (0.19, 1.28, -0.04, 0.185), (-0.19, 1.28, -0.04, 0.185),
                           (0.10, 1.30, -0.15, 0.205), (-0.10, 1.30, -0.15, 0.205), (0, 1.18, -0.20, 0.155)):
        d = np.array([x * 1.5, 0.30 + (y - 1.2), z * 1.1 + 0.02])
        d = d / np.linalg.norm(d) * largo
        puas.append(mechon((x, y, z), (x + d[0], y + d[1], z + d[2]), 0.080, pelo, 6))
    pintas = [(0.120, 1.066), (0.150, 1.080), (0.140, 1.048), (0.176, 1.062), (0.100, 1.050)]
    return preso('piel_clara', pelo, '31', [
        sonrisa(0.12), unir([ovalo(x, y, 0.009, 0.009, 'pelo_rojo', 2, lados=6) for x, y in pintas]).simetrica(),
        peinar(unir(casco(pelo, 1.39, 1.235, 1.00, 0.253, 0.233), puas), pelo, 0.2, 0.28, 1.05, 1.52)], ancho=0.90, grosor=0.90)


def muela():
    """La Muela: grande, con pañuelo de dolor de muelas, el cachete colorado y un diente de oro."""
    piel = 'piel_media'
    rapado = mezclar(piel, 'pelo_castano', 0.62)
    venda = torno([(0.95, 0), (1, 0.014), (1, 0.096), (0.95, 0.11)], 'blanco', 20, angulo=60)
    venda = cuadrar(venda, 0.272, 0.264, 3.4).mover(0, -0.055).girar('x', 90).mover(0, 1.130, 0.005)
    nudo = [elipsoide(0.062, 0.045, 0.058, 'hueso', 8, (0, 1.41, 0.005)), mechon((0.02, 1.40, 0.0), (0.17, 1.55, 0.05), 0.058, 'blanco', 8),
            mechon((-0.02, 1.40, 0.01), (-0.16, 1.52, -0.02), 0.055, 'blanco', 8)]
    return preso(piel, 'pelo_castano', '88', [
        ovalo(0, 1.005, 0.115, 0.060, mezclar(piel, 'pelo_castano', 0.35), 1), ovalo(0.140, 1.050, 0.052, 0.042, mezclar(piel, 'rojo', 0.45), 2),
        sonrisa(0.14, 1.036, 0.050, 0.030), peinar(casco(rapado, 1.358, 1.250, 1.04, 0.241, 0.221), rapado, 0.1, 0.05), venda, nudo],
        ancho=1.12, barriga=0.03, grosor=1.18, ceja=0.18)


def nato():
    """El Ñato: narizón y con catarro eterno; gorro tejido y bufanda."""
    piel, gorro = 'piel_oscura', 'verde'
    tejido = torno([(1.0, 0), (1.02, 0.07), (0.97, 0.15), (0.80, 0.225), (0.50, 0.27), (0, 0.285)], gorro, 20, angulo=70)
    tejido = cuadrar(tejido, 0.262, 0.245).degradado(oscurecer(gorro, 0.25), aclarar(gorro, 0.15))
    vuelta = torno([(0.96, -0.045), (1.05, -0.03), (1.07, 0.02), (1.04, 0.05), (0.97, 0.06)], 'crema', 20, angulo=70)
    tejido = unir(tejido, cuadrar(vuelta, 0.262, 0.245), esfera(0.065, 'crema', 8, (0, 0.30, 0))).girar('x', -14).mover(0, 1.250, -0.016)
    f = preso(piel, 'pelo_negro', '16', [sonrisa(0.13, 1.028, 0.040), tejido, elipsoide(0.20, 0.10, 0.07, 'pelo_negro', 10, (0, 1.10, -0.165))],
              ancho=1.05, barriga=0.02, nariz=1.7, tono_nariz=mezclar(aclarar(piel, 0.08), 'rojo', 0.30))
    lana = mezclar(gorro, 'verde_oscuro', 0.4)
    f.sumar('torso', aro(0.140, 0.050, lana, 14, 6, (0, 0.868, 0.004)).escalar(1.05, 1, 1))
    cola = [plana([(0.055, y), (0.125, y), (0.125, y + 0.066), (0.055, y + 0.066)], c) for y, c in ((0.765, lana), (0.70, 'crema'), (0.635, lana))]
    return f.sumar('torso', calcar(f.partes['torso'], unir(cola), 3))


def chucho():
    """Chucho: largo y flaco, melena y barba, cinta roja en la frente y collar de pepas."""
    pelo, piel = 'pelo_castano', 'piel_media'
    melena = [casco(pelo, 1.43, 1.245, 0.88), mechon((0.225, 1.29, 0.035), (0.258, 0.82, 0.085), 0.080, pelo, 8).simetrica()]
    for x, y in ((0, 0.72), (0.11, 0.75), (-0.11, 0.73), (0.20, 0.80), (-0.20, 0.79)):
        melena.append(mechon((x, 1.22, -0.15), (x * 1.12, y, -0.23 + abs(x) * 0.15), 0.092, pelo, 8))
    barba = [(-0.170, 1.050), (-0.120, 1.024), (-0.060, 1.052), (0, 1.044), (0.060, 1.052), (0.120, 1.024), (0.170, 1.050), (0.150, 0.985),
             (0.090, 0.940), (0, 0.925), (-0.090, 0.940), (-0.150, 0.985)]
    cinta = [mechon((0.10, 1.27, -0.25), punta, 0.035, 'rojo', 6) for punta in ((0.17, 1.11, -0.32), (0.06, 1.08, -0.33))]
    f = preso(piel, pelo, '42', [pintar(barba, oscurecer(pelo, 0.1), 2), boca(0.070, 1.008, 0.008, '#d98f7a', 0.016).mover(0, 0, 0.003),
                                 peinar(unir(melena), pelo, 0.3, 0.14, 0.8, 1.44), banda('rojo', 1.285, 0.058, 0.268, 0.25), cinta],
              ancho=0.90, grosor=0.90)
    u = np.linspace(-1, 1, 9)
    pepas = [plana(_circulo(0.075 * v, 0.752 + 0.075 * v * v, 0.013, 8), 'agua' if i % 2 else 'crema') for i, v in enumerate(u)]
    return f.sumar('torso', calcar(f.partes['torso'], unir(pepas), 1))


def tuto():
    """Tuto: barrigón, crespo y bigotudo, con tierra de tantos túneles."""
    pelo, piel = 'pelo_negro', 'piel_morena'
    azar = np.random.default_rng(4)
    bolas = []
    for x, y, z in ((0, 1.36, 0.14), (0.15, 1.33, 0.14), (-0.15, 1.33, 0.14), (0.21, 1.33, 0), (-0.21, 1.33, 0), (0.07, 1.42, 0.0),
                    (-0.08, 1.42, 0.02), (0, 1.40, -0.13), (0.16, 1.34, -0.14), (-0.16, 1.34, -0.14), (0.23, 1.20, -0.09),
                    (-0.23, 1.20, -0.09), (0.10, 1.20, -0.22), (-0.10, 1.20, -0.22), (0, 1.07, -0.22)):
        bolas.append(esfera(0.105 + azar.uniform(-0.012, 0.012), pelo, 8, (x, y, z)))
    f = preso(piel, pelo, '55', [bigote(pelo, 0.21, 1.044), boca(0.07, 1.000, 0.008),
                                 peinar(unir(casco(pelo, 1.40, 1.245, 1.02, 0.25, 0.23, lados=10), bolas), pelo, 0.2, 0.18, 1.05, 1.5)],
              ancho=1.10, barriga=0.055, grosor=1.10)
    tizne = [(-0.120, 0.600, 0.040), (-0.080, 0.575, 0.030), (0.090, 0.500, 0.042), (0.135, 0.520, 0.030)]
    return f.sumar('torso', calcar(f.partes['torso'], unir([plana(_circulo(x, y, a, 9) * (1, 0.8) + (0, y * 0.2), 'tierra_clara') for x, y, a in tizne])))


# ---------------------------------------------------------------- la tendera

def chela():
    """Doña Chela: moño, candongas, blusa de flores y delantal de bolsillo. Fiado no hay."""
    piel, pelo = 'piel_media', mezclar('pelo_cano', 'gris', 0.45)
    ondas = [mechon((x, 1.265, 0.19 - abs(x) * 0.35), (x * 0.35, 1.44, -0.08), 0.072, pelo, 8) for x in (-0.18, -0.065, 0.065, 0.18)]
    candonga = aro(0.036, 0.014, 'mostaza', 10, 5).girar('x', 90).mover(0.262, 1.02, 0.0).metal(0.6)
    return tendera(piel, pelo, [
        boca(0.11, 1.020, 0.018, 'rojo', 0.020), peinar(unir(casco(pelo, 1.385, 1.265, 1.0, 0.252, 0.232), ondas), pelo, 0.22, 0.2),
        peinar(elipsoide(0.125, 0.105, 0.125, pelo, 10, (0, 1.485, -0.07)), pelo, 0.05, 0.25, 1.36, 1.56),
        aro(0.092, 0.032, 'rojo', 12, 6, (0, 1.415, -0.065)), candonga.simetrica()], pestanas=True)


MODELOS = {
    'jugador': jugador, 'jugador2': jugador2, 'jugador3': jugador3, 'jugador4': jugador4,
    'efrain': efrain, 'mono': mono, 'pecas': pecas, 'muela': muela, 'nato': nato, 'chucho': chucho, 'tuto': tuto, 'chela': chela,
}
