"""Los presos del Patio 4, los cuatro jugadores y Doña Chela.

Todos parten de `persona(...)` y se visten por hueso. El uniforme es el mismo —camisa beige, pantalón ladrillo, franja y número
naranjas— y cada quien lo lleva a su manera. Los jugadores cambian el beige por su color de acento.
"""
import math

import numpy as np

from .humano import BRAZO, CABEZA, PIERNA, TORSO, Figura, brazo, persona
from .malla import Malla, aro, bloque, caja, capsula, cilindro, elipsoide, esfera, extruir, texto, torno, tubo, unir
from .paleta import aclarar, mezclar, oscurecer

BEIGE = mezclar('crema', 'mostaza', 0.2)
LADRILLO = mezclar('rojo', 'ladrillo', 0.5)
FRANJA = 'naranja'
JEAN = mezclar('azul', 'azul_guardia', 0.25)


# ---------------------------------------------------------------- pegar piezas al cuerpo

def _redondeado(x, y, mx, my, mz, r):
    """Profundidad de la cara frontal de un `bloque` de mitades mx, my, mz en el punto (x, y) medido desde su centro."""
    dx, dy = np.maximum(np.abs(x) - (mx - r), 0), np.maximum(np.abs(y) - (my - r), 0)
    return mz - r + np.sqrt(np.maximum(r * r - dx * dx - dy * dy, 0))


def z_cara(x, y, ancho=1.0, alto=1.0):
    c = CABEZA
    my = c['alto'] * alto / 2
    return _redondeado(x, y - c['base'] - my, c['ancho'] * ancho / 2, my, c['fondo'] / 2, 0.17)


def z_pecho(x, y, ancho=1.0, barriga=0.0):
    """Frente del torso, con la barriga que le pone `humano.torso`."""
    def bulto(y):
        k = (y - TORSO['base']) / TORSO['alto']
        return barriga * np.clip(1 - ((k - 0.35) / 0.55) ** 2, 0, 1)
    t = np.clip((y - 0.54) / 0.24, 0, 1)
    b = np.where((y > 0.54) & (y < 0.78), bulto(0.54) * (1 - t) + bulto(0.78) * t, bulto(y))
    return _redondeado(x / (1 + b * 0.8), y - 0.66, TORSO['ancho'] * ancho / 2, 0.22, TORSO['fondo'] / 2, 0.10) + b


def en_cara(malla, ancho=1.0, alto=1.0, recto=None):
    """Lleva a la cara una pieza hecha alrededor de z = 0. Con `recto` (una altura) no se mete siguiendo la barbilla: así la boca se
    ve también desde arriba."""
    return malla.deformar(lambda x, y, z: (x, y, z + z_cara(x, y if recto is None else np.maximum(y, recto), ancho, alto)))


def en_pecho(malla, ancho=1.0, barriga=0.0):
    return malla.deformar(lambda x, y, z: (x, y, z + z_pecho(x, y, ancho, barriga)))


def en_espalda(malla, ancho=1.0):
    return malla.deformar(lambda x, y, z: (x, y, z + z_pecho(x, y, ancho))).girar('y', 180)


def calcomania(letras, alto, color, en=(0, 0, 0)):
    """Número estampado: solo la cara que mira al frente, un pelo por encima de la tela."""
    m = texto(letras, alto, color, 0.012, en)
    normal = np.cross(m.p[:, 1] - m.p[:, 0], m.p[:, 2] - m.p[:, 0])
    frente = normal[:, 2] > 0.9 * np.linalg.norm(normal, axis=1)
    return _solo(m, frente)


def _solo(malla, cuales):
    """La malla con solo esos triángulos."""
    return malla._con(**{campo: getattr(malla, campo)[cuales] for campo in 'pcbma'})


# ---------------------------------------------------------------- cara

def linea_boca(ancho=0.12, curva=0.02, y=0.960, color='rojo_oscuro', grueso=0.016, cabeza=1.0, alto=1.0):
    """Sonrisa cerrada. Va baja y salida: desde arriba, la nariz tapa lo que tenga justo debajo."""
    xs = np.linspace(-ancho / 2, ancho / 2, 5)
    puntos = [(x, y + curva * (2 * x / ancho) ** 2, z_cara(x, 1.0, cabeza, alto)) for x in xs]
    return tubo(puntos, grueso, color, 5)


def risa(ancho=0.15, alto=0.055, y=1.002, dientes=True, oro=None, cabeza=1.0, alto_cabeza=1.0):
    """Boca abierta con los dientes de arriba. `oro` es la x del diente dorado; `y` es el borde de arriba."""
    t = np.linspace(0, math.pi, 8)
    luna = [(-ancho / 2 * math.cos(a), y - alto * math.sin(a) ** 0.8) for a in t]
    piezas = [extruir(luna, 0.024, mezclar('rojo_oscuro', 'tinta', 0.45))]
    if dientes:
        a = ancho * 0.41
        piezas.append(extruir([(-a, y - 0.003), (-a * 0.86, y - alto * 0.46), (a * 0.86, y - alto * 0.46), (a, y - 0.003)],
                              0.036, 'blanco'))
    if oro is not None:
        piezas.append(caja(0.034, alto * 0.56, 0.044, 'mostaza', 0.006, (oro, y - alto * 0.56, 0)).metal(0.7))
    return en_cara(unir(piezas), cabeza, alto_cabeza, recto=y + 0.01)


def rubor(color, x=0.145, y=1.035, radio=0.034):
    return en_cara(elipsoide(radio, radio * 0.72, 0.008, color, 8, (x, y, 0))).simetrica()


def pestanas(color='tinta'):
    """Una pestaña gruesa hacia afuera en cada ojo."""
    y = CABEZA['base'] + CABEZA['alto'] * 0.46
    return mechon((0.118, y + 0.026, 0.212), (0.165, y + 0.052, 0.198), 0.014, color, 5).simetrica()


def bigote(color, ancho=0.10, grueso=0.034, caida=0.03, y=1.012):
    """Dos mitades gordas que caen hacia los lados."""
    media = elipsoide(ancho * 0.58, grueso, 0.036, color, 8).girar('z', -math.degrees(math.atan2(caida, ancho)))
    return media.mover(ancho * 0.45, y - caida * 0.3, z_cara(ancho * 0.45, y) + 0.008).simetrica()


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


# ---------------------------------------------------------------- ropa

def puno(lado, y, color, radio=0.094, alto=0.04) -> Malla:
    """Doblez de la manga."""
    return torno([(radio * 0.82, 0), (radio, 0.008), (radio, alto - 0.006), (radio * 0.8, alto)], color, 10, (BRAZO['x'] * lado, y, 0))


def punos(f, y, color, radio=0.094, alto=0.04):
    f.sumar('brazo_izq', puno(1, y, color, radio, alto))
    return f.sumar('brazo_der', puno(-1, y, color, radio, alto))


def franjas(f, color=FRANJA, corto=False):
    """Raya a cada lado del pantalón: lo que emparenta a todos los uniformes."""
    y0 = 0.25 if corto else 0.13
    raya = caja(0.024, 0.45 - y0, 0.055, color, 0.008, (PIERNA['x'] + 0.092, y0, 0))
    f.sumar('pierna_izq', raya)
    return f.sumar('pierna_der', raya.espejo())


def camisa(f, tela, numero, tinta=FRANJA, ancho=1.0, barriga=0.0, parche=True, tapeta=True, alto=0.13, y=0.585):
    """Tapeta con botones, parche en el pecho y número en la espalda."""
    if tapeta:
        f.sumar('torso', en_pecho(caja(0.05, 0.17, 0.016, oscurecer(tela, 0.22), 0.004, (0, 0.47, 0))
                                  + caja(0.05, 0.17, 0.016, oscurecer(tela, 0.22), 0.004, (0, 0.64, 0)), ancho, barriga))
    if parche:
        f.sumar('torso', en_pecho(caja(0.085, 0.055, 0.02, tinta, 0.005, (0.105 * ancho, 0.69, 0)), ancho, barriga))
    return f.sumar('torso', en_espalda(calcomania(numero, alto, tinta, (0, y, 0)), ancho))


def esqueleto(f, tela, ancho=1.0, barriga=0.0, claro='blanco'):
    """Camisa abierta: se ve el esqueleto (la camisilla) entre las dos solapas."""
    f.sumar('torso', panel(-0.075, 0.075, 0.455, 0.80, 0.02, claro, ancho, barriga))
    return f.sumar('torso', panel(0.068, 0.108, 0.445, 0.82, 0.046, oscurecer(tela, 0.12), ancho, barriga).simetrica())


def panel(x0, x1, y0, y1, fondo, color, ancho=1.0, barriga=0.0) -> Malla:
    """Tela rectangular que sigue la curva del pecho."""
    alto = (y1 - y0) / 4
    return en_pecho(unir([caja(x1 - x0, alto, fondo, color, 0, ((x0 + x1) / 2, y0 + alto * i, 0)) for i in range(4)]), ancho, barriga)


def _jugador(piel, tela, numero, pelo, ancho=1.0, **mas) -> Figura:
    """Uniforme de los jugadores: camisa de su color con vivos crema, bluyín y tenis blancos."""
    f = persona(piel, tela, JEAN, 'blanco', cejas=pelo, ancho=ancho, **mas)
    punos(f, 0.700, 'crema')
    franjas(f, tela)
    return camisa(f, tela, numero, 'crema', ancho, alto=0.17, y=0.56)


def _preso(piel, cejas, ancho=1.0, barriga=0.0, largo_manga=0.45, corto=False, zapato='carbon', **mas) -> Figura:
    f = persona(piel, BEIGE, LADRILLO, zapato, cejas, largo_manga, corto, ancho, barriga, **mas)
    franjas(f, corto=corto)
    return f


# ---------------------------------------------------------------- jugadores

def jugador():
    """El nuevo: despeinado, camisa mostaza y pañoleta roja."""
    pelo = 'pelo_castano'
    f = _jugador('piel_media', 'mostaza', '1', pelo)
    f.sumar('cabeza', risa(0.14, 0.050))
    puntas = [((0.02, 1.33, 0.10), (0.20, 1.45, 0.29), 0.085), ((-0.10, 1.33, 0.10), (-0.02, 1.47, 0.29), 0.080),
              ((-0.16, 1.30, 0.08), (-0.25, 1.37, 0.24), 0.070), ((0.16, 1.32, 0.02), (0.34, 1.42, 0.10), 0.075),
              ((0.08, 1.36, -0.08), (0.22, 1.53, -0.06), 0.080), ((-0.08, 1.36, -0.02), (-0.18, 1.53, 0.04), 0.080),
              ((-0.17, 1.30, -0.10), (-0.33, 1.40, -0.16), 0.075), ((0.06, 1.30, -0.18), (0.14, 1.42, -0.34), 0.080),
              ((-0.08, 1.24, -0.19), (-0.14, 1.32, -0.35), 0.080), ((0.10, 1.10, -0.20), (0.15, 1.05, -0.31), 0.070),
              ((-0.05, 1.06, -0.20), (-0.09, 0.98, -0.30), 0.070)]
    f.sumar('cabeza', peinar(unir(casco(pelo), [mechon(a, b, r, pelo) for a, b, r in puntas]), pelo))
    return panoleta(f, 'rojo')


def panoleta(f, color):
    """Triángulo al pecho, nudo atrás."""
    pico = extruir([(-0.15, 0.845), (0, 0.655), (0.15, 0.845)], 0.05, color, bisel=0.012)
    f.sumar('torso', en_pecho(pico).mover(0, 0, 0.012))
    f.sumar('torso', aro(0.125, 0.045, color, 12, 6, (0, 0.865, 0)))
    f.sumar('torso', mechon((0, 0.865, -0.15), (0.13, 0.80, -0.22), 0.036, color, 6))
    f.sumar('torso', mechon((0, 0.865, -0.15), (-0.11, 0.785, -0.215), 0.036, color, 6))
    return f


def jugador2():
    """La veloz: cola de caballo altísima, balaca verde agua y candongas."""
    pelo = 'pelo_negro'
    f = _jugador('piel_morena', 'agua', '2', pelo, 0.92)
    f.sumar('cabeza', linea_boca(0.13, 0.022, 0.960, 'rojo', 0.019), pestanas())
    f.sumar('cabeza', peinar(casco(pelo, 1.41, 1.245, 1.0), pelo))
    cola = [elipsoide(0.095, 0.095, 0.095, pelo, 8, (0, 1.385, -0.20)), elipsoide(0.115, 0.13, 0.105, pelo, 10, (0, 1.39, -0.33)),
            elipsoide(0.105, 0.15, 0.09, pelo, 10, (0.01, 1.24, -0.39)), mechon((0.01, 1.25, -0.39), (0.03, 0.90, -0.36), 0.095, pelo, 8)]
    f.sumar('cabeza', peinar(unir(cola), pelo), aro(0.075, 0.035, 'mostaza', 10, 6).girar('x', -45).mover(0, 1.40, -0.235))
    f.sumar('cabeza', banda('agua', 1.270, 0.078, 0.272, 0.252))
    f.sumar('cabeza', aro(0.042, 0.013, 'mostaza', 10, 5).girar('x', 90).mover(0.262, 0.995, -0.005).metal(0.6).simetrica())
    # camisa anudada en la cintura
    nudo = [elipsoide(0.04, 0.035, 0.035, oscurecer('agua', 0.1), 8, (0, 0.485, 0.15)),
            mechon((0, 0.49, 0.15), (0.10, 0.43, 0.165), 0.032, 'agua', 6).simetrica()]
    return f.sumar('torso', nudo)


def jugador3():
    """El parchado: corte de mesa y audífonos rosados hechos con cinta y alambre."""
    pelo = 'pelo_negro'
    f = _jugador('piel_oscura', 'rosado', '3', pelo)
    f.sumar('cabeza', risa(0.16, 0.055))
    alto = bloque(0.50, 0.30, 0.46, pelo, 0.085, 2, (0, 1.215, -0.012)).afinar(1.10, 0.97)
    f.sumar('cabeza', peinar(casco(pelo, 1.36, 1.225, 1.03, 0.243, 0.223) + alto, pelo, 0.2, 0.16, 1.05, 1.52))
    rosa = mezclar('rosado', 'rojo', 0.35)
    arco = [(0.285, 1.12), (0.292, 1.30), (0.290, 1.44), (0.255, 1.515), (0.18, 1.545)]
    arco = [(x, y, 0) for x, y in arco] + [(-x, y, 0) for x, y in arco[::-1]]
    f.sumar('cabeza', tubo(arco, 0.028, rosa, 6).escalar(1, 1, 1.7))
    copa = cilindro(0.095, 0.075, rosa, 12, 0.02).girar('z', -90) + cilindro(0.055, 0.02, 'crema', 10, 0.006).girar('z', -90).mover(0.07)
    f.sumar('cabeza', copa.mover(0.235, 1.10, -0.005).simetrica())
    f.sumar('cabeza', en_cara(elipsoide(0.045, 0.028, 0.02, pelo, 8, (0, 0.945, 0)), recto=0.96))
    return f


def jugador4():
    """La tapada: gorro pescador morado y dos trenzas."""
    pelo = 'pelo_castano'
    f = _jugador('piel_clara', 'morado', '4', pelo, 0.92)
    f.sumar('cabeza', linea_boca(0.13, 0.024), pestanas(), rubor(mezclar('piel_clara', 'rojo', 0.3)))
    f.sumar('cabeza', peinar(casco(pelo, 1.36, 1.20, 0.99), pelo))
    pasos = [(0.232, 1.01, 0.065), (0.262, 0.945, 0.085), (0.290, 0.880, 0.105)]
    trenza = [elipsoide(0.064 - 0.003 * i, 0.052, 0.058, pelo, 8, q) for i, q in enumerate(pasos)]
    punta = [esfera(0.040, 'mostaza', 8, (0.306, 0.828, 0.118)), mechon((0.306, 0.83, 0.118), (0.335, 0.72, 0.135), 0.046, pelo, 6)]
    f.sumar('cabeza', unir(trenza, punta).simetrica())
    tela = 'morado'
    perfil = [(0.27, 0.035), (0.375, -0.035), (0.392, -0.012), (0.285, 0.075), (0.262, 0.20), (0.225, 0.245), (0, 0.262)]
    gorro = torno(perfil, tela, 16, angulo=60).degradado(oscurecer(tela, 0.15), aclarar(tela, 0.12))
    cinta = torno([(0.286, 0.072), (0.292, 0.078), (0.284, 0.122), (0.276, 0.126)], 'crema', 16)
    boton = esfera(0.03, 'crema', 8, (0, 0.262, 0))
    f.sumar('cabeza', unir(gorro, cinta, boton).escalar(1, 1, 0.94).girar('x', -16).mover(0, 1.235, -0.025))
    return f


# ---------------------------------------------------------------- presos

def efrain():
    """Don Efraín: canas peinadas hacia atrás, bigotazo, gafas de fondo de botella y chaleco tejido."""
    pelo, chaleco = 'pelo_cano', 'verde_oscuro'
    f = persona('piel_media', chaleco, LADRILLO, 'madera_oscura', pelo)
    franjas(f)
    f.partes['brazo_izq'], f.partes['brazo_der'] = (brazo(s, BEIGE, 'piel_media', 1.0) for s in (1, -1))
    punos(f, 0.505, FRANJA)
    f.sumar('torso', en_pecho(extruir([(-0.075, 0.80), (0, 0.62), (0.075, 0.80)], 0.022, BEIGE)))
    f.sumar('torso', [en_pecho(esfera(0.018, 'mostaza', 6, (0, y, 0))) for y in (0.505, 0.585)])
    f.sumar('torso', bloque(0.415, 0.08, 0.285, oscurecer(chaleco, 0.3), 0.035, 1, (0, 0.432, 0)))
    f.sumar('torso', en_espalda(calcomania('07', 0.13, FRANJA, (0, 0.585, 0))))
    ondas = [((-0.14, 1.30, 0.17), (-0.13, 1.42, -0.14), 0.075), ((0, 1.30, 0.19), (0, 1.45, -0.14), 0.085),
             ((0.14, 1.30, 0.17), (0.13, 1.42, -0.14), 0.075),
             ((0.22, 1.22, 0.06), (0.31, 1.17, -0.13), 0.075), ((-0.22, 1.22, 0.06), (-0.31, 1.17, -0.13), 0.075),
             ((0.10, 1.10, -0.21), (0.12, 0.96, -0.30), 0.075), ((-0.10, 1.10, -0.21), (-0.12, 0.96, -0.30), 0.075),
             ((0, 1.10, -0.22), (0, 0.95, -0.31), 0.075)]
    masa = unir(casco(pelo, 1.375, 1.265, 0.99), [mechon(a, b, r, pelo, 8) for a, b, r in ondas])
    f.sumar('cabeza', peinar(masa, pelo, 0.12, 0.25))
    f.sumar('cabeza', bigote(aclarar(pelo, 0.25), 0.115, 0.036, 0.035, 1.0), gafas('madera_oscura'))
    return f


def gafas(montura):
    y = CABEZA['base'] + CABEZA['alto'] * 0.46
    lente = cilindro(0.062, 0.012, 'blanco', 12, 0).girar('x', 90).mover(0.1, y, 0.202)
    marco = aro(0.066, 0.014, montura, 12, 5).girar('x', 90).mover(0.1, y, 0.220)
    pata = tubo([(0.162, y + 0.01, 0.215), (0.232, y + 0.015, 0.14), (0.246, y + 0.01, 0.0)], 0.013, montura, 5)
    puente = tubo([(-0.036, y + 0.012, 0.222), (0, y + 0.024, 0.228), (0.036, y + 0.012, 0.222)], 0.013, montura, 5)
    return unir(unir(lente, marco, pata).simetrica(), puente)


def mono():
    """El Mono: rubio de frasco, con la raíz oscura a la vista; camisa abierta, cadena y sonrisa de catálogo."""
    pelo = 'pelo_mono'
    f = _preso('piel_clara', 'pelo_castano')
    punos(f, 0.700, FRANJA)
    esqueleto(f, BEIGE)
    camisa(f, BEIGE, '23', parche=False, tapeta=False)
    f.sumar('cabeza', risa(0.17, 0.055))
    copete = [((-0.15, 1.36, -0.02), (0.02, 1.40, 0.31), 0.105), ((-0.13, 1.36, 0.06), (0.24, 1.32, 0.27), 0.100),
              ((-0.10, 1.38, -0.05), (0.33, 1.36, 0.10), 0.100), ((-0.16, 1.34, 0.03), (-0.29, 1.17, 0.12), 0.080),
              ((0.17, 1.30, -0.02), (0.31, 1.15, 0.03), 0.080), ((-0.10, 1.38, -0.08), (0.24, 1.36, -0.24), 0.100),
              ((-0.12, 1.36, -0.08), (-0.27, 1.26, -0.24), 0.095),
              ((0.13, 1.10, -0.20), (0.21, 0.88, -0.26), 0.080), ((0, 1.10, -0.21), (0.02, 0.85, -0.28), 0.085),
              ((-0.13, 1.10, -0.20), (-0.20, 0.88, -0.26), 0.080)]
    masa = unir(casco(pelo, 1.40, 1.225, 0.95), [mechon(a, b, r, pelo, 8) for a, b, r in copete])
    f.sumar('cabeza', peinar(masa, pelo, 0.22, 0.2))
    raiz = [mechon((-0.12, 1.385, -0.17), (-0.13, 1.40, 0.15), 0.052, 'pelo_castano', 7),
            mechon((-0.12, 1.41, -0.04), (0.02, 1.435, 0.09), 0.040, 'pelo_castano', 6),
            mechon((-0.12, 1.41, -0.06), (0.03, 1.425, -0.13), 0.038, 'pelo_castano', 6)]
    f.sumar('cabeza', raiz)
    cadena = [(0.066 * math.sin(t), 0.775 - 0.10 * math.cos(t), 0.158) for t in np.linspace(-1.5, 1.5, 7)]
    return f.sumar('torso', tubo(cadena, 0.013, 'mostaza', 5).metal(0.7))


def pecas():
    """Pecas: flaco, colorado y en punta, con bermudas y las muelas separadas."""
    pelo = 'pelo_rojo'
    f = _preso('piel_clara', pelo, 0.88, corto=True, zapato='blanco')
    punos(f, 0.700, FRANJA)
    camisa(f, BEIGE, '31', ancho=0.88)
    f.sumar('cabeza', risa(0.13, 0.05))
    pintas = [(0.105, 1.030), (0.150, 1.045), (0.130, 1.005), (0.170, 1.010), (0.085, 1.000)]
    f.sumar('cabeza', en_cara(unir([elipsoide(0.016, 0.016, 0.008, 'pelo_rojo', 6, (x, y, 0)) for x, y in pintas]).simetrica()))
    puas = []
    for x, y, z, largo in ((0, 1.34, 0.13, 0.225), (0.14, 1.32, 0.11, 0.205), (-0.14, 1.32, 0.11, 0.205), (0.07, 1.36, -0.01, 0.225),
                           (-0.08, 1.36, -0.01, 0.225), (0.19, 1.28, -0.04, 0.185), (-0.19, 1.28, -0.04, 0.185),
                           (0.10, 1.30, -0.15, 0.205), (-0.10, 1.30, -0.15, 0.205), (0, 1.18, -0.20, 0.155)):
        d = np.array([x * 1.5, 0.30 + (y - 1.2), z * 1.1 + 0.02])
        d = d / np.linalg.norm(d) * largo
        puas.append(mechon((x, y, z), (x + d[0], y + d[1], z + d[2]), 0.080, pelo, 6))
    f.sumar('cabeza', peinar(unir(casco(pelo, 1.39, 1.225, 1.00, 0.253, 0.233), puas), pelo, 0.2, 0.28, 1.05, 1.52))
    return f


def muela():
    """La Muela: grande, sin mangas, con pañuelo de dolor de muelas, el cachete hinchado y un diente de oro."""
    piel = 'piel_media'
    rapado = mezclar(piel, 'pelo_castano', 0.62)
    f = _preso(piel, 'pelo_castano', 1.18, 0.05, 0.0)
    for lado, hueso in ((1, 'brazo_izq'), (-1, 'brazo_der')):
        f.partes[hueso] = brazo(lado, BEIGE, piel, 0.0, 1.28)
        hombro = [(0.075, 0), (0.108, 0.01), (0.10, 0.06), (0.06, 0.10), (0, 0.108)]
        f.sumar(hueso, torno(hombro, BEIGE, 10, (BRAZO['x'] * lado, 0.785, 0)))
    camisa(f, BEIGE, '88', ancho=1.18, barriga=0.05)
    f.sumar('cabeza', elipsoide(0.115, 0.095, 0.10, piel, 10, (0.150, 0.995, 0.125)))       # el cachete hinchado
    f.sumar('cabeza', elipsoide(0.09, 0.08, 0.09, piel, 8, (-0.160, 0.985, 0.115)))
    f.sumar('cabeza', en_cara(elipsoide(0.115, 0.055, 0.020, mezclar(piel, 'pelo_castano', 0.4), 12, (0, 0.975, 0)), recto=0.98))
    f.sumar('cabeza', risa(0.16, 0.058, 1.0, oro=0.040).mover(0.0, 0, 0.012))
    f.sumar('cabeza', peinar(casco(rapado, 1.358, 1.250, 1.04, 0.241, 0.221), rapado, 0.1, 0.05))
    venda = torno([(0.95, 0), (1, 0.014), (1, 0.096), (0.95, 0.11)], 'blanco', 20, angulo=60)
    venda = cuadrar(venda, 0.272, 0.264, 3.4).mover(0, -0.055).girar('x', 90).mover(0, 1.130, 0.005)
    f.sumar('cabeza', venda)
    nudo = [elipsoide(0.062, 0.045, 0.058, 'hueso', 8, (0, 1.41, 0.005)), mechon((0.02, 1.40, 0.0), (0.17, 1.55, 0.05), 0.058, 'blanco', 8),
            mechon((-0.02, 1.40, 0.01), (-0.16, 1.52, -0.02), 0.055, 'blanco', 8)]
    return f.sumar('cabeza', nudo)


def nato():
    """El Ñato: bajito, narizón y con catarro eterno; gorro tejido, bufanda y mangas remangadas."""
    piel, gorro = 'piel_oscura', 'verde'
    f = _preso(piel, 'pelo_negro', 1.08, 0.03, 0.62, nariz=False, alto=0.95)
    punos(f, 0.645, FRANJA, 0.10, 0.055)
    camisa(f, BEIGE, '16', ancho=1.08, barriga=0.03)
    colorada = mezclar(aclarar(piel, 0.08), 'rojo', 0.22)
    f.sumar('cabeza', elipsoide(0.060, 0.044, 0.062, colorada, 10, (0, 1.062, 0.232)))
    f.sumar('cabeza', elipsoide(0.036, 0.030, 0.040, colorada, 8, (0.054, 1.048, 0.218)).simetrica())
    f.sumar('cabeza', risa(0.17, 0.050, 0.996, alto_cabeza=0.95))
    tejido = torno([(1.0, 0), (1.02, 0.07), (0.97, 0.15), (0.80, 0.225), (0.50, 0.27), (0, 0.285)], gorro, 20, angulo=70)
    tejido = cuadrar(tejido, 0.262, 0.245)
    tejido = tejido.degradado(oscurecer(gorro, 0.25), aclarar(gorro, 0.15))
    vuelta = torno([(0.96, -0.045), (1.05, -0.03), (1.07, 0.02), (1.04, 0.05), (0.97, 0.06)], 'crema', 20, angulo=70)
    vuelta = cuadrar(vuelta, 0.262, 0.245)
    f.sumar('cabeza', unir(tejido, vuelta, esfera(0.065, 'crema', 8, (0, 0.30, 0))).girar('x', -14).mover(0, 1.215, -0.016))
    f.sumar('cabeza', elipsoide(0.20, 0.10, 0.07, 'pelo_negro', 10, (0, 1.10, -0.165)))
    return bufanda(f, mezclar(gorro, 'verde_oscuro', 0.4))


def bufanda(f, color):
    f.sumar('torso', aro(0.15, 0.062, color, 12, 6, (0, 0.855, 0.01)).escalar(1.12, 1, 1))
    cola = [caja(0.10, 0.10, 0.045, c, 0.012, (0.085, y, 0.185)) for y, c in ((0.74, color), (0.65, 'crema'), (0.56, color))]
    return f.sumar('torso', cola)


def chucho():
    """Chucho: largo y flaco, melena y barba, cinta roja en la frente y collar de pepas."""
    pelo, piel = 'pelo_castano', 'piel_media'
    f = _preso(piel, pelo, 0.86, largo_manga=1.0, zapato='madera', alto=1.10)
    punos(f, 0.505, FRANJA)
    esqueleto(f, BEIGE, 0.86, claro=piel)
    camisa(f, BEIGE, '42', ancho=0.86, parche=False, tapeta=False, alto=0.11, y=0.525)
    melena = [casco(pelo, 1.47, 1.31, 0.88), mechon((0.225, 1.29, 0.035), (0.258, 0.82, 0.085), 0.080, pelo, 8).simetrica()]
    for x, y in ((0, 0.72), (0.11, 0.75), (-0.11, 0.73), (0.20, 0.80), (-0.20, 0.79)):
        melena.append(mechon((x, 1.22, -0.15), (x * 1.12, y, -0.23 + abs(x) * 0.15), 0.092, pelo, 8))
    for x, z in ((0.25, 0.10), (0.28, -0.04), (-0.25, 0.10), (-0.28, -0.04)):
        melena.append(mechon((x * 0.05, 1.462, z), (x, 1.375, z * 1.5), 0.072, pelo, 6))
    f.sumar('cabeza', peinar(unir(melena), pelo, 0.3, 0.14, 0.8, 1.46))
    barba = [bloque(0.33, 0.15, 0.17, pelo, 0.07, 1, (0, 0.865, 0.145)), mechon((0, 0.92, 0.19), (0, 0.745, 0.215), 0.085, pelo, 7)]
    f.sumar('cabeza', peinar(unir(barba), pelo, 0.2, 0.0, 0.75, 1.0))
    f.sumar('cabeza', bigote(oscurecer(pelo, 0.1), 0.09, 0.026, 0.03, 1.035))
    f.sumar('cabeza', linea_boca(0.085, 0.010, 0.985, 'rojo_oscuro').mover(0, 0, 0.032))
    f.sumar('cabeza', banda('rojo', 1.325, 0.062, 0.268, 0.25))
    pepas = [(0.085 * math.sin(t), 0.79 - 0.12 * math.cos(t), 0.165) for t in np.linspace(-1.4, 1.4, 6)]
    f.sumar('torso', tubo(pepas, 0.016, 'agua', 5))
    f.sumar('cabeza', [mechon((0.10, 1.29, -0.25), punta, 0.035, 'rojo', 6) for punta in ((0.17, 1.13, -0.32), (0.06, 1.10, -0.33))])
    return f


def torso_redondo(color, hx, hz, barriga) -> Malla:
    """Tronco de barril, con la barriga continua."""
    perfil = [(0, 0.44), (0.80, 0.44), (0.96, 0.475), (1.02, 0.545), (1.02, 0.62), (0.98, 0.70), (0.92, 0.79), (0.72, 0.86), (0, 0.885)]
    m = cuadrar(torno(perfil, color, 20, angulo=80), hx, hz, 3.2)
    return m.deformar(lambda x, y, z: (x, y, z + np.clip(z / hz, 0, 1) * barriga * np.exp(-((y - 0.575) / 0.13) ** 2)))


def z_redondo(x, y, hx, hz, barriga):
    """Frente de `torso_redondo` en su parte llena."""
    z = (1 - np.minimum(1, np.abs(x) / hx) ** 3.2) ** (1 / 3.2)
    return z * (hz + barriga * np.exp(-((y - 0.575) / 0.13) ** 2))


def tuto():
    """Tuto: barrigón, crespo y bigotudo; en esqueleto, con la camisa amarrada a la cintura y tierra de tantos túneles."""
    pelo, piel = 'pelo_negro', 'piel_morena'
    f = persona(piel, 'blanco', LADRILLO, 'carbon', pelo, 0.0, False, 1.12, 0.10)
    franjas(f)
    for lado, hueso in ((1, 'brazo_izq'), (-1, 'brazo_der')):
        f.partes[hueso] = brazo(lado, piel, piel, 0.0, 1.15)
        f.sumar(hueso, elipsoide(0.090, 0.095, 0.092, piel, 10, (BRAZO['x'] * lado, 0.79, 0)))
    f.partes['torso'] = unir(torso_redondo('blanco', 0.232, 0.14, 0.105), capsula(0.085, 0.14, piel, 8, (0, 0.82, 0)))
    tizne = [(-0.120, 0.660, 0.036), (-0.085, 0.640, 0.030), (0.060, 0.565, 0.044), (0.105, 0.580, 0.034)]
    f.sumar('torso', [elipsoide(a, a * 0.7, 0.014, 'tierra_clara', 7, (x, y, z_redondo(x, y, 0.232, 0.14, 0.105))) for x, y, a in tizne])
    f.sumar('pierna_izq', elipsoide(0.05, 0.045, 0.014, 'tierra_clara', 7, (0.115, 0.27, 0.105)))
    numero = calcomania('55', 0.13, FRANJA, (0, 0.575, 0.004))
    f.sumar('torso', numero.deformar(lambda x, y, z: (x, y, z + z_redondo(x, y, 0.232, 0.143, 0))).girar('y', 180))
    f.sumar('torso', caja(0.085, 0.055, 0.03, FRANJA, 0.005, (0.115, 0.715, 0.150)))
    f.sumar('cadera', bloque(0.47, 0.075, 0.36, BEIGE, 0.035, 1, (0, 0.425, 0.012)))
    f.sumar('cadera', esfera(0.05, BEIGE, 8, (0.03, 0.46, 0.215)))
    f.sumar('cadera', [mechon((0.03, 0.47, 0.21), manga, 0.055, BEIGE, 6) for manga in ((0.12, 0.25, 0.235), (-0.05, 0.24, 0.235))])
    f.sumar('cabeza', bigote(pelo, 0.105, 0.032, 0.02, 1.012), linea_boca(0.09, 0.014, 0.955, 'rojo_oscuro'))
    azar = np.random.default_rng(4)
    bolas = []
    for x, y, z in ((0, 1.36, 0.14), (0.15, 1.33, 0.14), (-0.15, 1.33, 0.14), (0.21, 1.33, 0), (-0.21, 1.33, 0), (0.07, 1.42, 0.0),
                    (-0.08, 1.42, 0.02), (0, 1.40, -0.13), (0.16, 1.34, -0.14), (-0.16, 1.34, -0.14), (0.23, 1.20, -0.09),
                    (-0.23, 1.20, -0.09), (0.10, 1.20, -0.22), (-0.10, 1.20, -0.22), (0, 1.07, -0.22)):
        bolas.append(esfera(0.105 + azar.uniform(-0.012, 0.012), pelo, 8, (x, y, z)))
    f.sumar('cabeza', peinar(unir(casco(pelo, 1.40, 1.24, 1.02, 0.25, 0.23, lados=10), bolas), pelo, 0.2, 0.18, 1.05, 1.5))
    return f


# ---------------------------------------------------------------- la tendera

def chela():
    """Doña Chela: moño, candongas, blusa de flores y delantal de bolsillo. Fiado no hay."""
    piel, pelo = 'piel_media', mezclar('pelo_cano', 'gris', 0.45)
    f = persona(piel, 'rojo', 'rojo_oscuro', 'tinta', pelo, 0.5, False, 1.05, 0.045)
    for lado, hueso in ((1, 'pierna_izq'), (-1, 'pierna_der')):
        f.partes[hueso] = unir(capsula(0.062, 0.40, piel, 8, (0.095 * lado, 0.05, 0)),
                               bloque(0.15, 0.10, 0.24, 'tinta', 0.045, 2, (0.095 * lado, 0, 0.03)))
    falda = [(0, 0.20), (0.255, 0.20), (0.27, 0.215), (0.265, 0.25), (0.215, 0.46), (0.19, 0.52), (0, 0.52)]
    f.sumar('cadera', torno(falda, 'rojo_oscuro', 16, angulo=60).escalar(1, 1, 0.92))
    punos(f, 0.685, 'mostaza')
    flores = [(-0.16, 0.74, 'mostaza'), (0.17, 0.72, 'celeste'), (0.165, 0.60, 'mostaza'), (-0.165, 0.62, 'celeste')]
    f.sumar('torso', [en_pecho(elipsoide(0.026, 0.026, 0.01, c, 6, (x, y, 0)), 1.05, 0.045) for x, y, c in flores])
    flores = [(-0.10, 0.74, 'mostaza'), (0.08, 0.68, 'celeste'), (-0.05, 0.60, 'mostaza'), (0.12, 0.57, 'celeste')]
    f.sumar('torso', [en_espalda(elipsoide(0.028, 0.028, 0.01, c, 6, (x, y, 0)), 1.05) for x, y, c in flores])
    f.sumar('torso', panel(-0.125, 0.125, 0.47, 0.755, 0.036, 'blanco', 1.05, 0.045),
            panel(-0.128, 0.128, 0.725, 0.765, 0.044, 'agua', 1.05, 0.045),
            panel(0.085, 0.120, 0.765, 0.86, 0.036, 'blanco', 1.05, 0.045).simetrica())
    f.sumar('cadera', torno([(0.20, 0), (0.247, 0.010), (0.242, 0.045), (0.19, 0.075)], 'blanco', 20, (0, 0.458, 0)).escalar(1, 1, 0.94))
    delantal = torno([(0.262, 0.245), (0.284, 0.25), (0.234, 0.48)], 'blanco', 24, angulo=60).escalar(1, 1, 0.92)
    medio = delantal.p.mean(1)
    f.sumar('cadera', _solo(delantal, medio[:, 2] > np.abs(medio[:, 0]) * 0.75))
    f.sumar('cadera', bloque(0.17, 0.10, 0.03, 'agua', 0.012, 1, (0, -0.05, 0)).girar('x', -12).mover(0, 0.375, 0.243))
    f.sumar('torso', mechon((0, 0.50, -0.215), (0.15, 0.53, -0.285), 0.045, 'blanco', 6).simetrica())
    ondas = [mechon((x, 1.265, 0.19 - abs(x) * 0.35), (x * 0.35, 1.44, -0.08), 0.072, pelo, 8) for x in (-0.18, -0.065, 0.065, 0.18)]
    f.sumar('cabeza', peinar(unir(casco(pelo, 1.385, 1.265, 1.0, 0.252, 0.232), ondas), pelo, 0.22, 0.2))
    mono_pelo = [elipsoide(0.125, 0.105, 0.125, pelo, 10, (0, 1.485, -0.07)), aro(0.092, 0.032, 'rojo', 12, 6, (0, 1.415, -0.065))]
    f.sumar('cabeza', peinar(mono_pelo[0], pelo, 0.05, 0.25, 1.36, 1.56), mono_pelo[1])
    f.sumar('cabeza', linea_boca(0.13, 0.022, 0.960, 'rojo', 0.019), rubor(mezclar(piel, 'rojo', 0.32)), pestanas())
    f.sumar('cabeza', aro(0.036, 0.014, 'mostaza', 10, 5).girar('x', 90).mover(0.262, 1.0, 0.0).metal(0.6).simetrica())
    return f


MODELOS = {
    'jugador': jugador, 'jugador2': jugador2, 'jugador3': jugador3, 'jugador4': jugador4,
    'efrain': efrain, 'mono': mono, 'pecas': pecas, 'muela': muela, 'nato': nato, 'chucho': chucho, 'tuto': tuto, 'chela': chela,
}
