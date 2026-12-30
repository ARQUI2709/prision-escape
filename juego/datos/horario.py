"""Horario de la cárcel. El reloj va de 360 (06:00) a 1800 (06:00 del día siguiente)."""

MINUTOS_POR_SEGUNDO = 4         # un día completo dura 6 minutos reales
INICIO_DIA = 360
FIN_DIA = 1800
GRACIA = 45                     # minutos de juego para llegar al sitio (11 s reales)
HORA_REQUISA = 600              # 10:00, revisan las celdas

# (minuto en que empieza, id, nombre visible, zonas permitidas, momento para las patrullas)
# Zonas permitidas vacías = tiempo libre: cualquier zona que no esté siempre prohibida.
HORARIO = (
    (360, 'conteo', 'Conteo', ('pasillo',), 'conteo'),
    (450, 'desayuno', 'Desayuno', ('comedor',), 'comida'),
    (540, 'trabajo', 'Trabajo', ('taller',), 'trabajo'),
    (720, 'almuerzo', 'Almuerzo', ('comedor',), 'comida'),
    (810, 'patio', 'Patio', ('patio',), 'patio'),
    (990, 'libre', 'Tiempo libre', (), 'libre'),
    (1080, 'cena', 'Cena', ('comedor',), 'comida'),
    (1170, 'conteo_noche', 'Conteo', ('pasillo',), 'conteo'),
    (1230, 'celda', 'A la celda', ('celda_propia',), 'noche'),
)

# Castigo en sospecha si nunca apareciste en la actividad
FALTAS = {'conteo': 35, 'conteo_noche': 35, 'trabajo': 15}
