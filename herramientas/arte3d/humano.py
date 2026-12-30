"""Esqueleto y cuerpo base de todos los personajes. Presos y guardias lo visten; las medidas no se tocan.

El personaje mira a +z, con los pies en y = 0; su izquierda es +x. Mide 1.5 con pelo.
Cada parte se modela en su sitio, en pose de reposo (brazos colgando); el juego la gira alrededor de su pivote.
"""
from .malla import Malla, bloque, caja, capsula, elipsoide, torno, unir

# hueso: (padre, pivote). El orden es parte del formato: escena/actores.js lo usa.
HUESOS = {
    'cadera': (None, (0, 0.44, 0)),
    'torso': ('cadera', (0, 0.46, 0)),
    'cabeza': ('torso', (0, 0.88, 0)),
    'brazo_izq': ('torso', (0.235, 0.82, 0)),
    'brazo_der': ('torso', (-0.235, 0.82, 0)),
    'pierna_izq': ('cadera', (0.105, 0.44, 0)),
    'pierna_der': ('cadera', (-0.105, 0.44, 0)),
}

# Medidas útiles para vestirlo
CABEZA = dict(ancho=0.46, alto=0.44, fondo=0.42, base=0.90, centro=1.12, cara=0.21)   # la cara está en z = 0.21
TORSO = dict(ancho=0.40, alto=0.42, fondo=0.27, base=0.46)
BRAZO = dict(radio=0.072, hombro=0.82, mano=0.42, x=0.250)      # x del centro del brazo
PIERNA = dict(radio=0.092, x=0.105, tobillo=0.10)


class Figura:
    """Partes de un personaje por hueso. `figura.sumar('cabeza', malla, ...)` agrega piezas."""

    def __init__(self):
        self.partes = {hueso: unir() for hueso in HUESOS}

    def sumar(self, hueso: str, *mallas):
        self.partes[hueso] = unir(self.partes[hueso], *mallas)
        return self

    def entera(self) -> Malla:
        return unir(list(self.partes.values()))


def cabeza(piel, cejas='pelo_negro', ojos='tinta', nariz=True, orejas=True, ancho=1.0, alto=1.0) -> Malla:
    """Cráneo con ojos, cejas, nariz y orejas. Sin pelo ni boca."""
    c = CABEZA
    a, h = c['ancho'] * ancho, c['alto'] * alto
    piezas = [bloque(a, h, c['fondo'], piel, 0.17, 3, (0, c['base'], 0))]
    y = c['base'] + h * 0.46
    for s in (-1, 1):
        piezas.append(elipsoide(0.034, 0.050, 0.020, ojos, 8, (s * 0.100, y, c['cara'] - 0.002)).metal(0.5))
        piezas.append(bloque(0.085, 0.022, 0.03, cejas, 0.01, 1, (s * 0.102, y + 0.082, c['cara'] - 0.008)))
        if orejas:
            piezas.append(elipsoide(0.035, 0.055, 0.045, piel, 8, (s * (a / 2 + 0.005), y - 0.01, -0.01)))
    if nariz:
        piezas.append(elipsoide(0.032, 0.034, 0.04, piel, 8, (0, y - 0.055, c['cara'] + 0.012)))
    return unir(piezas)


def torso(camisa, ancho=1.0, barriga=0.0) -> Malla:
    """Tronco. `barriga` (0 a 0.12) empuja el frente."""
    t = TORSO
    cuerpo = bloque(t['ancho'] * ancho, t['alto'] + 0.02, t['fondo'], camisa, 0.10, 2, (0, t['base'] - 0.02, 0))

    def f(x, y, z):
        k = (y - t['base']) / t['alto']
        bulto = barriga * (1 - ((k - 0.35) / 0.55) ** 2).clip(0, 1)
        return x * (1 + bulto * 0.8), y, z + (z > 0) * bulto
    return cuerpo.deformar(f)


def brazo(lado: int, manga, piel, largo_manga=1.0, grosor=1.0) -> Malla:
    """`lado` +1 izquierdo, -1 derecho. `largo_manga`: 0 sin manga, 0.45 corta, 1 larga."""
    b = BRAZO
    r, x = b['radio'] * grosor, b['x'] * lado
    piezas = [capsula(r * 0.9, b['hombro'] + 0.05 - b['mano'], piel, 8, (x, b['mano'], 0))]
    piezas.append(elipsoide(0.068, 0.075, 0.07, piel, 8, (x, b['mano'] + 0.03, 0.005)))
    if largo_manga > 0:
        largo = max(0.12, (b['hombro'] + 0.055 - b['mano'] - 0.09) * largo_manga)
        arriba = b['hombro'] + 0.055
        perfil = [(0, arriba - largo), (r * 1.16, arriba - largo), (r * 1.2, arriba - largo + 0.03), (r * 1.1, arriba - 0.05),
                  (r * 0.7, arriba - 0.012), (0, arriba)]
        piezas.append(torno(perfil, manga, 10, (x, 0, 0)))
    return unir(piezas)


def pierna(lado: int, pantalon, zapato, corto=False, piel='piel_media') -> Malla:
    """Pierna con zapato. `corto=True` deja ver la pantorrilla."""
    p = PIERNA
    x = p['x'] * lado
    base = 0.24 if corto else 0.07
    piezas = [bloque(0.19, 0.50 - base, 0.21, pantalon, 0.07, 1, (x, base, 0))]
    if corto:
        piezas.append(capsula(0.065, 0.24, piel, 8, (x, 0.06, 0)))
    piezas.append(bloque(0.17, 0.115, 0.27, zapato, 0.05, 2, (x, 0, 0.035)))
    piezas.append(caja(0.172, 0.03, 0.272, 'tinta', 0.01, (x, 0, 0.035)))
    return unir(piezas)


def persona(piel, camisa, pantalon, zapato='carbon', cejas='pelo_negro', largo_manga=0.45, corto=False,
            ancho=1.0, barriga=0.0, **cara) -> Figura:
    """Cuerpo completo sin pelo, listo para vestir con `sumar`."""
    f = Figura()
    f.sumar('cadera', bloque(0.37 * ancho, 0.16, 0.25, pantalon, 0.07, 1, (0, 0.38, 0)))
    f.sumar('torso', torso(camisa, ancho, barriga))
    f.sumar('torso', capsula(0.085, 0.14, piel, 8, (0, 0.82, 0)))
    f.sumar('cabeza', cabeza(piel, cejas, **cara))
    f.sumar('brazo_izq', brazo(1, camisa, piel, largo_manga))
    f.sumar('brazo_der', brazo(-1, camisa, piel, largo_manga))
    f.sumar('pierna_izq', pierna(1, pantalon, zapato, corto, piel))
    f.sumar('pierna_der', pierna(-1, pantalon, zapato, corto, piel))
    return f
