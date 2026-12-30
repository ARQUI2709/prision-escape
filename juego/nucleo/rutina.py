"""El reloj y el horario: qué actividad toca, si hay gracia, si es de noche y cuánta luz hay."""
from juego.datos.horario import FIN_DIA, GRACIA, HORARIO, INICIO_DIA

INICIO_NOCHE = HORARIO[-1][0] + GRACIA      # cuando cierran las celdas

# Atardecer de 18:00 a 20:30; amanece de 05:00 a 07:00, a medias al cambiar el día
_ATARDECER = (1080, 1230)
_ALBA = (1740, 1800)
_MANANA = (360, 420)


def _suave(minuto: float, desde: float, hasta: float) -> float:
    """0 antes de `desde`, 1 después de `hasta` y una curva suave en medio."""
    t = (minuto - desde) / (hasta - desde)
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Rutina:
    def __init__(self):
        self.minuto = float(INICIO_DIA)
        self._indice = 0

    def poner(self, minuto: float):
        self.minuto = minuto
        self._indice = 0
        while self._indice + 1 < len(HORARIO) and HORARIO[self._indice + 1][0] <= minuto:
            self._indice += 1

    @property
    def inicio(self) -> int:
        return HORARIO[self._indice][0]

    @property
    def fin(self) -> int:
        if self._indice + 1 < len(HORARIO):
            return HORARIO[self._indice + 1][0]
        return FIN_DIA

    @property
    def actividad(self) -> str:
        return HORARIO[self._indice][1]

    @property
    def nombre(self) -> str:
        return HORARIO[self._indice][2]

    @property
    def zonas(self) -> tuple:
        return HORARIO[self._indice][3]

    @property
    def momento(self) -> str:
        return HORARIO[self._indice][4]

    @property
    def restante(self) -> float:
        return max(0.0, min(1.0, (self.fin - self.minuto) / (self.fin - self.inicio)))

    @property
    def en_gracia(self) -> bool:
        return self.minuto < self.inicio + GRACIA

    @property
    def es_noche(self) -> bool:
        return self.minuto >= INICIO_NOCHE

    @property
    def oscuridad(self) -> float:
        minuto = self.minuto
        if minuto < _MANANA[1]:
            return 0.5 * (1 - _suave(minuto, _MANANA[0], _MANANA[1]))
        if minuto < _ALBA[0]:
            return _suave(minuto, _ATARDECER[0], _ATARDECER[1])
        return 1 - 0.5 * _suave(minuto, _ALBA[0], _ALBA[1])

    def hora_texto(self) -> str:
        minutos = int(self.minuto) % 1440
        return f'{minutos // 60:02d}:{minutos % 60:02d}'
