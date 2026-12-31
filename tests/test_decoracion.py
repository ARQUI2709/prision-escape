"""Decoración: cada cosa donde le toca. Lo de muro en un muro que se vea, lo de piso donde se camina y lo de afuera, afuera."""
from math import floor

from juego.datos.decoracion import DE_AFUERA, DE_MURO, DE_PISO, DECORACION
from juego.datos.mapa_patio4 import ALTO, ANCHO, FILAS, SOLIDOS

LEJOS = 14                  # casillas de campo alrededor del mapa
FRANJA = 2                  # casillas libres por fuera del muro y de la malla
PLANO = 'camino'            # lo único de afuera que puede cruzar la franja: se pisa
# Medio ancho de lo que no cabe en un solo muro: todas las casillas que toca deben ser muro
ANCHOS = {
    'letrero_patio4': 1.4, 'porton_principal': 1.25, 'arco_pintado': 0.9, 'tendedero': 0.75, 'grafiti_libertad': 0.6,
    'letrero_comedor': 0.75, 'letrero_cocina': 0.65, 'letrero_taller': 0.65, 'letrero_lavanderia': 0.9, 'letrero_guardias': 0.85,
    'letrero_calabozo': 0.85, 'menu': 0.5,
}


def _casilla(x, y) -> str:
    x, y = floor(x + 0.5), floor(y + 0.5)
    return FILAS[y][x] if 0 <= x < ANCHO and 0 <= y < ALTO else '~'


def test_filas_completas():
    assert DECORACION == DE_MURO + DE_PISO + DE_AFUERA and len(DE_MURO) and len(DE_PISO) and len(DE_AFUERA)
    for fila in DECORACION:
        assert len(fila) == 4, fila
        modelo, _, _, giro = fila
        assert isinstance(modelo, str) and modelo and giro in (0, 90, 180, 270), fila


def test_sin_repetidas():
    vistas = set()
    for fila in DECORACION:
        assert fila not in vistas, fila
        vistas.add(fila)


def test_las_de_muro_se_ven_y_no_tapan_puertas():
    for fila in DE_MURO:
        modelo, x, y, giro = fila
        assert giro in (0, 90), fila
        medio = ANCHOS.get(modelo, 0.1)
        for corre in (-medio, 0, medio):
            cx, cy = (x + corre, y) if giro == 0 else (x, y + corre)
            assert _casilla(cx, cy) in '#M', fila
            frente = _casilla(cx, cy + 1) if giro == 0 else _casilla(cx + 1, cy)
            assert frente not in '#MDPG', fila


def test_las_de_piso_van_donde_se_camina():
    for fila in DE_PISO:
        letra = _casilla(fila[1], fila[2])
        assert letra not in SOLIDOS and letra not in 'DPG~', fila


def test_las_de_afuera_no_estorban_la_salida():
    for fila in DE_AFUERA:
        modelo, x, y, _ = fila
        assert _casilla(x, y) == '~', fila
        assert -LEJOS <= x < ANCHO + LEJOS and -LEJOS <= y < ALTO + LEJOS, fila
        if not modelo.startswith(PLANO):
            en_franja = 2 - FRANJA <= floor(x + 0.5) < ANCHO - 2 + FRANJA and 3 - FRANJA <= floor(y + 0.5) < ALTO - 3 + FRANJA
            assert not en_franja, fila
