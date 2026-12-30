"""Esqueleto de todos los personajes. El cuerpo y la ropa están en `uniforme.py`; las medidas no se tocan.

El personaje mira a +z, con los pies en y = 0; su izquierda es +x. Mide 1.5 con pelo.
Cada parte se modela en su sitio, en pose de reposo (brazos algo abiertos); el juego la gira alrededor de su pivote.
"""
from .malla import Malla, unir

# hueso: (padre, pivote). El orden es parte del formato: escena/actores.js lo usa.
HUESOS = {
    'cadera': (None, (0, 0.44, 0)),
    'torso': ('cadera', (0, 0.46, 0)),
    'cabeza': ('torso', (0, 0.88, 0)),
    'brazo_izq': ('torso', (0.235, 0.82, 0)),
    'brazo_der': ('torso', (-0.235, 0.82, 0)),
    'pierna_izq': ('cadera', (0.105, 0.44, 0)),
    'pierna_der': ('cadera', (-0.105, 0.44, 0)),
    'codo_izq': ('brazo_izq', (0.320, 0.617, 0)),
    'codo_der': ('brazo_der', (-0.320, 0.617, 0)),
    'rodilla_izq': ('pierna_izq', (0.105, 0.285, 0)),
    'rodilla_der': ('pierna_der', (-0.105, 0.285, 0)),
}
# Articulaciones que doblan la malla de su padre: a esta distancia de cada lado del pivote empieza y termina el doblez.
# No llevan piezas propias: brazos y piernas se modelan enteros y escena/modelos.js reparte los vértices.
DOBLEZ = {'codo_izq': 0.050, 'codo_der': 0.050, 'rodilla_izq': 0.050, 'rodilla_der': 0.050}

# Medidas útiles para vestirlo
CABEZA = dict(ancho=0.46, alto=0.44, fondo=0.42, base=0.90, centro=1.12, cara=0.21)   # la cara está en z = 0.21


class Figura:
    """Partes de un personaje por hueso. `figura.sumar('cabeza', malla, ...)` agrega piezas."""

    def __init__(self):
        self.partes = {hueso: unir() for hueso in HUESOS}

    def sumar(self, hueso: str, *mallas):
        self.partes[hueso] = unir(self.partes[hueso], *mallas)
        return self

    def entera(self) -> Malla:
        return unir(list(self.partes.values()))
