"""Guardias: un mismo uniforme azul con gorra de plato, placa y charreteras doradas, y cinco personas distintas."""
import numpy as np

from .humano import BRAZO, PIERNA, TORSO, Figura, cabeza, persona
from .malla import Malla, aro, bloque, caja, cilindro, elipsoide, esfera, extruir, torno, tubo, unir
from .paleta import a_rgb, aclarar, mezclar, oscurecer

AZUL, OSCURO, ORO, CUERO = 'azul_guardia', 'azul_oscuro', 'mostaza', 'tinta'
OJOS = 1.102            # altura de los ojos de la base
GORRA = 1.255           # altura a la que se asienta la gorra


# ---------------------------------------------------------------- ayudas

def _quitar(malla: Malla, sobra) -> Malla:
    """Bota las caras que quedan escondidas: `sobra(x, y, z)` debe cumplirse en sus tres esquinas."""
    fuera = np.broadcast_to(sobra(*np.moveaxis(malla.p, -1, 0)), malla.p.shape[:2]).all(1)
    return malla._con(**{campo: getattr(malla, campo)[~fuera] for campo in 'pcbma'})


def _pecho(x, y, ancho=1.0, barriga=0.0):
    """z del frente de la camisa: la misma cuenta de `humano.torso`."""
    t = TORSO
    r, centro = 0.10, t['base'] - 0.01 + t['alto'] / 2
    dx = np.maximum(np.abs(x) - (t['ancho'] * ancho / 2 - r), 0)
    dy = np.maximum(np.abs(y - centro) - (t['alto'] / 2 + 0.01 - r), 0)
    k = (y - t['base']) / t['alto']
    return (t['fondo'] / 2 - r + np.sqrt(np.maximum(r * r - dx * dx - dy * dy, 0))
            + barriga * np.clip(1 - ((k - 0.35) / 0.55) ** 2, 0, 1))


def _cara(x, y):
    """z de la piel de la cara (cabeza de `humano`, con esquinas de 0.17)."""
    dx, dy = np.maximum(np.abs(x) - 0.06, 0), np.maximum(np.abs(np.asarray(y) - 1.12) - 0.05, 0)
    return 0.04 + np.sqrt(np.maximum(0.17 ** 2 - dx * dx - dy * dy, 0))


# ---------------------------------------------------------------- gorra

def _placa(alto=0.17) -> Malla:
    """Escudo dorado con una cerradura: el emblema inventado de la prisión. Mira a +z, centrado en el origen."""
    k = alto / 0.17
    borde = [(0, -0.088), (0.052, -0.052), (0.072, 0.0), (0.072, 0.062), (0.036, 0.066), (0, 0.084),
             (-0.036, 0.066), (-0.072, 0.062), (-0.072, 0.0), (-0.052, -0.052)]
    return unir(extruir(borde, 0.04, ORO, bisel=0.014).metal(0.7),
                cilindro(0.023, 0.012, CUERO, 8, 0).girar('x', 90).mover(0, 0.018, 0.016),
                caja(0.024, 0.055, 0.012, CUERO, 0, (0, -0.042, 0.022))).escalar(k)


def _gorra(talla=1.0, ladeo=0.0, atras=0.0) -> Malla:
    """Gorra de plato: el frente sube y el plato se ve entero desde arriba y desde atrás."""
    n = 24
    copa = unir(torno([(0.246, 0.062), (0.262, 0.08), (0.316, 0.132)], AZUL, n),
                torno([(0.316, 0.132), (0.338, 0.150), (0.314, 0.170)], ORO, n).metal(0.4),
                torno([(0.314, 0.168), (0.24, 0.187), (0.10, 0.194), (0, 0.196)], aclarar(AZUL, 0.07), n),
                torno([(0.036, 0.190), (0.030, 0.208), (0, 0.214)], ORO, 8).metal(0.4))

    def f(x, y, z):
        k = np.clip((y - 0.062) / 0.09, 0, 1.1)
        return x, y + k * z * 0.24, z - k * np.clip(z / 0.33, 0, 1) ** 2 * 0.095
    copa = copa.deformar(f)
    banda = torno([(0.243, -0.010), (0.247, 0.064)], OSCURO, n)
    t = np.radians(np.linspace(-60, 60, 8))
    adentro = np.column_stack([0.236 * np.sin(t), 0.236 * np.cos(t)])
    afuera = np.column_stack([0.258 * np.sin(t), 0.246 * np.cos(t) + 0.088 * np.cos(t * 90 / 60)])
    visera = extruir(np.concatenate([afuera, adentro[::-1]]), 0.028, CUERO, bisel=0.009).girar('x', 90)
    visera = visera.deformar(lambda x, y, z: (x, y + 0.004 - 0.10 * (z - 0.2) - 0.45 * x * x, z)).metal(0.85)
    cordon = tubo(np.column_stack([0.254 * np.sin(t), 0.026 - 0.2 * np.sin(t) ** 2 * 0.1, 0.254 * np.cos(t)])[1:-1], 0.014, ORO, 5)
    gorra = unir(copa, banda, visera, cordon.metal(0.6)).escalar(1, 1, 0.93)
    gorra += _placa().girar('x', -14).mover(0, 0.135, 0.243)
    return gorra.escalar(talla).girar('x', -atras).girar('z', ladeo).mover(0, GORRA, -0.004)


# ---------------------------------------------------------------- uniforme

def _faja(ancho, fondo, alto, color, esquina=0.10, bisel=0.012) -> Malla:
    """Tira que rodea el cuerpo, con la base en y = 0."""
    giros = np.radians([10, 45, 80])
    borde = []
    for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for g in giros + np.pi / 2 * i:
            borde.append((sx * (ancho / 2 - esquina) + esquina * np.cos(g), sz * (fondo / 2 - esquina) + esquina * np.sin(g)))
    return extruir(borde, alto, color, bisel=bisel).girar('x', 90).mover(0, alto / 2, 0)


def _linterna(adelante=0.02) -> Malla:
    """Linterna corta en la mano derecha, apuntando al frente."""
    piezas = unir(torno([(0, -0.10), (0.036, -0.09), (0.036, 0.08), (0.066, 0.125), (0.068, 0.175)], 'carbon', 10),
                  torno([(0.068, 0.170), (0.075, 0.180), (0.072, 0.206), (0.056, 0.206)], 'acero_claro', 10).metal(0.8),
                  torno([(0.058, 0.200), (0.030, 0.210), (0, 0.212)], 'luz_calida', 10).brillar())
    return piezas.girar('x', 90).mover(-BRAZO['x'], BRAZO['mano'] + 0.03, adelante)


def _brazo(lado: int, piel, grosor=1.0) -> Malla:
    """El de `humano`, siempre de manga larga con puño, sin gastar triángulos en el brazo que va por dentro."""
    x, r, arriba = BRAZO['x'] * lado, BRAZO['radio'] * grosor, BRAZO['hombro'] + 0.055
    manga = [(r * 1.18, 0.540), (r * 1.10, arriba - 0.05), (r * 0.70, arriba - 0.012), (0, arriba)]
    return unir(elipsoide(0.068, 0.075, 0.07, piel, 8, (x, BRAZO['mano'] + 0.03, 0.005)), torno(manga, AZUL, 10, (x, 0, 0)),
                torno([(r * 0.95, 0.500), (r * 1.27, 0.502), (r * 1.29, 0.545), (r * 1.1, 0.550)], OSCURO, 10, (x, 0, 0)))


def _pierna(lado: int, bota, color, adorno=None) -> Malla:
    """La de `humano`, con franja dorada al costado y bota de caña alta."""
    x = PIERNA['x'] * lado
    piezas = [bloque(0.19, 0.50 - bota + 0.03, 0.21, OSCURO, 0.07, 1, (x, bota - 0.03, 0)),
              caja(0.022, 0.40 - bota, 0.050, ORO, 0, (x + 0.090 * lado, bota + 0.03, 0)),
              bloque(0.205, bota - 0.02, 0.226, color, 0.06, 1, (x, 0.055, 0)).metal(0.35),
              bloque(0.18, 0.125, 0.29, color, 0.055, 1, (x, 0, 0.040)).metal(0.35),
              caja(0.178, 0.032, 0.284, 'carbon' if color == CUERO else CUERO, 0.012, (x, 0, 0.040))]
    if adorno:
        piezas.append(_faja(0.215, 0.236, 0.035, adorno, 0.065, 0.008).mover(x, bota + 0.01, 0))
    return unir(piezas)


def _uniforme(f: Figura, piel, ancho=1.0, barriga=0.0, corbata=0.24, grosor=1.0, bota=0.15, color_bota=CUERO, adorno=None,
              linterna=0.02) -> Figura:
    """Lo que llevan todos: corbata, botones, charreteras, correa con hebilla, franja del pantalón, botas y linterna."""
    def en_pecho(malla, sobre=0.0):
        return malla.deformar(lambda x, y, z: (x, y, z + sobre + _pecho(x, y, ancho, barriga)))

    # corbata con pisacorbata
    y = np.linspace(0.835, 0.835 - corbata, 5)
    medio = np.array([0.020, 0.024, 0.030, 0.036, 0.040])
    tira = [(m, v) for m, v in zip(medio, y)] + [(0, y[-1] - 0.045)] + [(-m, v) for m, v in zip(medio, y)][::-1]
    f.sumar('torso', en_pecho(extruir(tira, 0.026, CUERO, bisel=0.006), 0.004),
            caja(0.062, 0.05, 0.05, CUERO, 0.014, (0, 0.835, 0.098)))
    if corbata > 0.2:
        f.sumar('torso', en_pecho(caja(0.080, 0.026, 0.02, ORO, 0, (0, 0.69, 0)).metal(0.6), 0.016))
    # cuello de la camisa
    cuello = extruir([(0.012, 0.0), (0.075, -0.045), (0.125, 0.012), (0.09, 0.042), (0.03, 0.036)], 0.024, aclarar(AZUL, 0.16), bisel=0.006)
    f.sumar('torso', cuello.girar('x', -38).mover(0, 0.845, 0.100).simetrica())
    # charreteras
    charretera = unir(caja(0.165, 0.032, 0.115, ORO, 0.012).metal(0.5), caja(0.045, 0.02, 0.117, OSCURO, 0, (0.022, 0.017, 0)))
    f.sumar('torso', charretera.girar('z', -11).mover(0.215, 0.874, 0).simetrica())
    # correa con hebilla
    def con_barriga(x, y, z):
        b = _pecho(0, y, ancho, barriga) - _pecho(0, y, ancho, 0)
        return x * (1 + b * 0.8), y, z + (z > 0) * b
    f.sumar('torso', _faja(0.40 * ancho + 0.018, 0.27 + 0.018, 0.062, CUERO, 0.088).mover(0, 0.462, 0).deformar(con_barriga))
    z = _pecho(0, 0.495, ancho, barriga)
    f.sumar('torso', caja(0.105, 0.080, 0.04, ORO, 0.012, (0, 0.453, z + 0.004)).metal(0.7),
            caja(0.030, 0.034, 0.02, CUERO, 0, (0, 0.472, z + 0.018)))
    for lado, hueso in ((1, 'izq'), (-1, 'der')):
        f.partes[f'pierna_{hueso}'] = _pierna(lado, bota, color_bota, adorno)
        f.partes[f'brazo_{hueso}'] = _brazo(lado, piel, grosor)
    f.sumar('brazo_der', _linterna(linterna))
    return f


def _cuerpo(piel, cejas, ancho=1.0, barriga=0.0, cara=1.0, orejas=True) -> Figura:
    """La persona base; `cara` ensancha la cabeza (los brazos, las piernas y el resto los pone `_uniforme`)."""
    f = persona(piel, AZUL, OSCURO, CUERO, cejas, ancho=ancho, barriga=barriga)
    f.partes['cabeza'] = cabeza(piel, cejas, orejas=orejas, ancho=cara)
    return f


def _boton(y, ancho, barriga) -> Malla:
    return elipsoide(0.022, 0.022, 0.016, ORO, 6, (0, y, _pecho(0, y, ancho, barriga) + 0.004)).metal(0.6)


# ---------------------------------------------------------------- lo que cuelga

def _radio() -> Malla:
    """Radio en la cadera de atrás, con antena."""
    return unir(caja(0.085, 0.135, 0.055, 'carbon', 0.014), caja(0.055, 0.045, 0.012, 'gris', 0, (0, 0.03, -0.030)),
                caja(0.092, 0.024, 0.062, CUERO, 0.006, (0, 0.012, 0)),
                cilindro(0.015, 0.13, CUERO, 6, 0.004, en=(0.024, 0.125, 0)))


def _bolillo(color='madera_oscura') -> Malla:
    """Cuelga detrás de la pierna, con la empuñadura en la correa: va con la pierna para no cruzarla al caminar."""
    palo = torno([(0, 0), (0.024, 0.004), (0.030, 0.03), (0.027, 0.24), (0.020, 0.26), (0.024, 0.30), (0.031, 0.335), (0, 0.345)], color, 8)
    return unir(palo, torno([(0.026, 0.245), (0.036, 0.247), (0.036, 0.268), (0.026, 0.27)], ORO, 8)).metal(0.25)


def _llave(largo=0.11) -> Malla:
    """Llave de celda, colgando desde y = 0 hacia abajo."""
    return unir(aro(0.026, 0.011, 'acero_claro', 8, 4).girar('x', 90).mover(0, -0.026, 0),
                caja(0.020, largo - 0.05, 0.018, 'acero_claro', 0, (0, -largo, 0)),
                caja(0.040, 0.026, 0.018, 'acero_claro', 0, (0.018, -largo, 0))).metal(0.8)


def _manojo() -> Malla:
    """Argolla grande con tres llaves."""
    return unir(aro(0.040, 0.011, ORO, 10, 4).girar('x', 90).metal(0.7),
                _llave(0.13).girar('z', 16).mover(0.020, -0.030, 0.012), _llave(0.12).girar('z', -14).mover(-0.022, -0.028, 0.004),
                _llave(0.14).mover(0, -0.036, 0.026))


# ---------------------------------------------------------------- caras

def _boca(color='#6b2f2c', ancho=0.13, y=1.004, curva=-0.016, grueso=0.015) -> Malla:
    """`curva` positiva sonríe, negativa regaña."""
    x = np.linspace(-ancho / 2, ancho / 2, 5)
    alto = y + curva * (2 * x / ancho) ** 2
    return tubo(np.column_stack([x, alto, _cara(x, alto) + 0.003]), grueso, color, 5)


def _pelo(color, abajo=0.99, ancho=1.0) -> Malla:
    """Pelo que asoma por debajo de la gorra: nuca y patillas."""
    return bloque(0.46 * ancho + 0.032, 1.27 - abajo, 0.27, color, 0.11, 1, (0, abajo, -0.095))


def _vestir_cabeza(f: Figura, *piezas, **gorra) -> Figura:
    """Pone la gorra y quita la coronilla que ya no se ve."""
    f.partes['cabeza'] = _quitar(f.partes['cabeza'], lambda x, y, z: y > GORRA + 0.03)
    return f.sumar('cabeza', _gorra(**gorra), *piezas)


# ---------------------------------------------------------------- los cinco

def tapias() -> Figura:
    """El veterano de las celdas: bigotón, manojo de llaves y una camisa que ya no cierra."""
    ancho, barriga, piel = 1.14, 0.12, 'piel_media'
    f = _cuerpo(piel, 'pelo_negro', ancho, barriga, cara=1.07)
    _uniforme(f, piel, ancho, barriga, corbata=0.09, grosor=1.08)
    _vestir_cabeza(f, _pelo('pelo_cano', 1.03, 1.07),
                   elipsoide(0.078, 0.036, 0.036, 'pelo_negro', 8).girar('z', -22).mover(0.056, 1.008, 0.206).simetrica(), talla=1.03)
    # del último botón para abajo se asoma la camisilla
    abierta = extruir([(0, 0.665), (-0.030, 0.605), (-0.062, 0.540), (-0.075, 0.500), (0.075, 0.500), (0.062, 0.540), (0.030, 0.605)],
                      0.016, 'blanco').subdividir(0.09).deformar(lambda x, y, z: (x, y, z + _pecho(x, y, ancho, barriga)))
    f.sumar('torso', abierta, _boton(0.725, ancho, barriga), _boton(0.665, ancho, barriga), _radio().mover(-0.10, 0.475, -0.165))
    f.sumar('pierna_izq', _manojo().mover(0.115, 0.455, 0.160))
    return f


def bermudez() -> Figura:
    """La que manda en el comedor: moño rojo de tintura, boca pintada y un pan decomisado, ya mordido, en el bolsillo."""
    ancho, barriga, piel = 1.0, 0.035, mezclar('piel_clara', 'piel_media', 0.45)
    f = _cuerpo(piel, 'pelo_rojo', ancho, barriga)
    _uniforme(f, piel, ancho, barriga)
    _vestir_cabeza(f, _pelo('pelo_rojo', 0.97), esfera(0.105, 'pelo_rojo', 10, (0, 1.10, -0.275)),
                   torno([(0.07, -0.02), (0.090, 0), (0.07, 0.02)], OSCURO, 10).girar('x', 90).mover(0, 1.10, -0.215),
                   _boca('rojo', 0.12, 1.000, -0.010, 0.020),
                   esfera(0.026, ORO, 6).metal(0.7).mover(0.250, 1.035, 0.012).simetrica())
    z = float(_pecho(0.115, 0.67, ancho, barriga))
    pan = unir(torno([(0.040, 0), (0.049, 0.05), (0.046, 0.115), (0.036, 0.142)], 'madera_clara', 9),
               torno([(0.036, 0.142), (0.026, 0.126), (0, 0.120)], 'crema', 9),        # la mordida
               *[caja(0.060, 0.016, 0.02, 'crema', 0).girar('z', 25).mover(0, y, 0.040) for y in (0.045, 0.085)])
    f.sumar('torso', pan.escalar(1, 1, 0.8).girar('z', -14).mover(0.104, 0.665, z + 0.012),
            caja(0.120, 0.090, 0.075, aclarar(AZUL, 0.14), 0.014, (0.115, 0.618, z + 0.022)), _radio().mover(-0.10, 0.475, -0.165))
    f.sumar('pierna_izq', _bolillo().mover(0.150, 0.165, -0.145))
    return f


def quinones() -> Figura:
    """El nuevo: flaco, orejón, con la gorra grande, ojeras de turno doble y el termo de tinto."""
    ancho, piel = 0.86, 'piel_clara'
    f = _cuerpo(piel, 'pelo_castano', ancho, cara=0.94, orejas=False)
    _uniforme(f, piel, ancho, grosor=0.90)
    ojera, z = mezclar(piel, 'morado', 0.5), 0.208
    parpado = elipsoide(0.042, 0.058, 0.030, oscurecer(piel, 0.08), 8, (0.100, OJOS + 0.002, z), corte=0.5)
    _vestir_cabeza(f, _pelo('pelo_castano', 1.03, 0.94), _boca(ancho=0.09, curva=-0.004), parpado.simetrica(),
                   elipsoide(0.042, 0.017, 0.016, ojera, 8, (0.100, OJOS - 0.060, z - 0.002)).simetrica(),
                   elipsoide(0.030, 0.075, 0.055, piel, 8).girar('y', -25).mover(0.248, OJOS, -0.01).simetrica(),
                   talla=1.06, ladeo=-7)
    termo = unir(cilindro(0.048, 0.15, 'verde', 10, 0.012),
                 torno([(0.050, 0.140), (0.050, 0.164), (0.036, 0.166), (0.034, 0.205), (0, 0.208)], 'crema', 10))
    f.sumar('torso', termo.mover(-0.085, 0.470, -0.180), _radio().mover(0.075, 0.475, -0.165))
    return f


def pulido() -> Figura:
    """El del patio: gafas de aviador, pecho inflado, silbato en la boca y medallas que se compró él mismo."""
    ancho, piel = 1.16, 'piel_oscura'
    f = _cuerpo(piel, 'pelo_negro', ancho)
    _uniforme(f, piel, ancho, grosor=1.14)
    y = OJOS - 0.004
    lente = unir(elipsoide(0.072, 0.056, 0.026, CUERO, 10).metal(1).mover(0.092, y, 0.218),
                 tubo([(0.150, y + 0.02, 0.200), (0.212, y + 0.02, 0.135), (0.240, y + 0.02, 0.020)], 0.014, ORO, 4))
    silbato = unir(cilindro(0.036, 0.040, 'acero_claro', 8, 0.006).girar('z', 90).mover(0.020, 0, 0.055),
                   caja(0.036, 0.026, 0.080, 'acero_claro', 0, (0, 0.004, 0.02))).metal(0.8)
    _vestir_cabeza(f, _pelo('pelo_negro', 1.06), _boca(ancho=0.12, curva=-0.010), lente.simetrica(),
                   caja(0.21, 0.024, 0.024, ORO, 0, (0, OJOS + 0.030, 0.222)).metal(0.7),
                   silbato.girar('y', 20).mover(0.040, 0.985, 0.195))
    z = float(_pecho(0.12, 0.72, ancho))
    f.sumar('torso', _radio().mover(-0.10, 0.475, -0.165), *[
        unir(caja(0.050, 0.036, 0.022, c, 0, (x, 0.735, z)),
             cilindro(0.027, 0.02, ORO, 8, 0).girar('x', 90).mover(x, 0.710, z).metal(0.8))
        for x, c in ((0.080, 'rojo'), (0.145, 'verde'))])

    def inflar(x, y, z):
        k = np.clip(1 - ((y - 0.75) / 0.17) ** 2, 0, 1)
        return x * (1 + 0.05 * k), y, z + (z > 0) * 0.05 * k
    f.partes['torso'] = f.partes['torso'].deformar(inflar)
    f.sumar('pierna_izq', _bolillo(CUERO).mover(0.150, 0.165, -0.145))
    return f


def rincon() -> Figura:
    """El de la tierra de nadie: viejo, barba blanca, ruana azul contra el frío y botas pantaneras."""
    ancho, barriga, piel = 1.0, 0.04, mezclar('piel_media', 'piel_morena', 0.4)
    f = _cuerpo(piel, 'pelo_cano', ancho, barriga)
    _uniforme(f, piel, ancho, barriga, bota=0.24, color_bota='verde_oscuro', adorno='amarillo', linterna=0.09)
    f.partes['torso'] = _quitar(f.partes['torso'], lambda x, y, z: (y > 0.60) & (y < 0.90) & (np.abs(x) < 0.205))
    barba = _quitar(bloque(0.455, 0.20, 0.30, 'pelo_cano', 0.10, 1, (0, 0.880, 0.075)), lambda x, y, z: z < -0.02)
    _vestir_cabeza(f, _pelo('pelo_cano', 0.98), barba, _boca(y=1.000, ancho=0.10, grueso=0.018))
    f.sumar('torso', _ruana())
    f.sumar('pierna_izq', _bolillo('madera').mover(0.150, 0.165, -0.145))
    return f


def _ruana() -> Malla:
    """Ruana corta, abierta al frente: tapa los hombros y cae en punta, con los brazos libres por los lados."""
    n, paso = 18, 10
    tela = [((0.125, 0.905), (0.215, 0.895), (0.315, 0.835), (0.352, 0.740), AZUL), ((0.352, 0.740), (0.364, 0.700), 'celeste'),
            ((0.364, 0.700), (0.374, 0.660), AZUL), ((0.374, 0.660), (0.384, 0.620), 'hueso'),
            ((0.384, 0.620), (0.355, 0.615), (0.200, 0.860), OSCURO)]       # la última es el revés: sin él no da sombra
    ruana = unir([torno(p[:-1][::-1], p[-1], n) for p in tela]).girar('y', paso)
    centro = ruana.p.mean(1)
    abertura = (np.abs(centro[:, 0]) < np.abs(centro[:, 2]) * np.tan(np.radians(paso - 1))) & (centro[:, 2] > 0)
    ruana.c[abertura] = Malla(ruana.p[:1], a_rgb(CUERO)).c[0]
    perfil = np.array([(0.135, 0.905), (0.218, 0.897), (0.318, 0.837), (0.366, 0.700), (0.386, 0.620)])
    borde = tubo(np.column_stack([perfil[:, 0] * np.sin(np.radians(paso)), perfil[:, 1], perfil[:, 0] * np.cos(np.radians(paso))]),
                 0.015, 'hueso', 5)

    def f(x, y, z):
        r = np.maximum(np.hypot(x, z), 1e-6)
        k = np.clip((0.88 - y) / 0.27, 0, 1)
        cuadra = 1 + 0.18 * k * (2 * x * z / (r * r)) ** 2
        punta = k * np.clip(1 - (x / 0.26) ** 2, 0, 1) * np.clip(np.abs(z) / 0.2, 0, 1)
        return x * cuadra, y - punta * 0.13, z * cuadra * 0.80
    return unir(ruana, borde.simetrica()).deformar(f)


MODELOS = {
    'guardia_tapias': tapias, 'guardia_bermudez': bermudez, 'guardia_quinones': quinones,
    'guardia_pulido': pulido, 'guardia_rincon': rincon,
}
