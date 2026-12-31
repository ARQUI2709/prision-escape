"""Dibujos que ayudan a ubicarse: la planta de la cárcel sobre la tierra, vista desde el túnel."""
from .malla import plano
from .paleta import mezclar

ALTO_TIERRA = 0.815
BRILLO = 0.22                       # el mismo de la tierra: de noche no queda negra


def _losa(color):
    return plano(1, 1, color, (0, ALTO_TIERRA, 0)).brillar(BRILLO)


MODELOS = {
    'plano_muro': lambda: _losa(mezclar('tierra', 'crema', 0.34)),
    'plano_malla': lambda: plano(0.4, 0.4, mezclar('tierra', 'crema', 0.42), (0, ALTO_TIERRA, 0)).brillar(BRILLO),
    'plano_puerta': lambda: _losa(mezclar('tierra', 'mostaza', 0.42)),
}
SIN_PISO = tuple(MODELOS)
