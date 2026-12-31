"""Mapa de la cárcel El Patio 4: dibujo en texto, zonas, puntos y patrullas.

Coordenadas siempre en casillas (x, y), con el origen arriba a la izquierda.
"""

ANCHO = 46
ALTO = 45

# ~ afuera            M muro exterior      = malla              " tierra de nadie
# # muro interior     . piso interior      , piso del patio     H piso flojo (hueco)
# D puerta de celda   P puerta del patio   G puerta de guardias
# c/C cama (cabecera/pies)  w sanitario    k cajón de celda     r caneca
# m mesa  h banca del comedor  f barra de comida  q bandejas    o estufa  n alacena
# b banco de trabajo  t caja de herramientas  l lavadora  e estante  d ducha
# a archivador  s escritorio  z chaza (tienda)  p pesas  j banca del patio
FILAS = (
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
    '~~MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM~~',
    '~~M""""""""""""""""""""""""""""""""""""""""M~~',
    '~~M""""""""""""""""""""""""""""""""""""""""M~~',
    '~~M""""""""""""""""""""""""""""""""""""""""M~~',
    '~~M""####################################""M~~',
    '~~M""#c..k#c..k#c..k#c..k#aa..ss.#c....w#""M~~',
    '~~M""#C...#C...#C...#C...#.......#C.....#""M~~',
    '~~M""#w...#w...#w...#w...#......a#......#""M~~',
    '~~M""###D####D####D####D#####G######G####""M~~',
    '~~M""#...................r..............#""M~~',
    '~~M""#..................................G""M~~',
    '~~M""#.................................r#""M~~',
    '~~M""###D####D####D####D##...############""M~~',
    '~~M""#c...#c...#c...#c...#...#.lll.ee.dd#""M~~',
    '~~M""#C...#C...#C...#C...#............dd#""M~~',
    '~~M""#w..k#w..k#wH.k#w..k#...#e.........#""M~~',
    '~~M""#####################...############""M~~',
    '~~M""#r................................r#""M~~',
    '~~M""#..................................#""M~~',
    '~~M""######..############....####..######""M~~',
    '~~M""#q.......ffff#oo.nn#....#t........t#""M~~',
    '~~M""#.hhhh..hhhh.#.....#....#..........#""M~~',
    '~~M""#.mmmm..mmmm.#.....#....#.bb.bb.bb.#""M~~',
    '~~M""#.hhhh..hhhh.#....n#....#..........#""M~~',
    '~~M""#..................#....#.........t#""M~~',
    '~~M""#####################PP#############""M~~',
    '~~M""=,,,,,,,,,,,,,,,,,r,,,,,,,,,,,,zzz,=""M~~',
    '~~=""=,p,p,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""=,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""=,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""=,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""=,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""=,jj,,,,,,,,,,,,,,,,,,,,,,,,,,,,jj,=""=~~',
    '~~=""=,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,=""=~~',
    '~~=""====================================""=~~',
    '~~=""""""""""""""""""""""""""""""""""""""""=~~',
    '~~=""""""""""""""""""""""""""""""""""""""""=~~',
    '~~=""""""""""""""""""""""""""""""""""""""""=~~',
    '~~==========================================~~',
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
    '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~',
)

SOLIDOS = '#M=cCwkmfqonbtlearszpj'      # no se camina encima
TAPAN_VISTA = '#M'                      # además de las puertas cerradas
CONTENEDORES = 'karqnte'                # se pueden esculcar

# (zona, x0, y0, x1, y1) inclusive. Gana la primera que coincida.
# Lo que no cae en ninguna es 'afuera' si la casilla es '~', o 'tierra' si no.
ZONAS = (
    ('celda_propia', 16, 15, 19, 18),
    ('celda_ajena', 6, 8, 24, 11),
    ('celda_ajena', 6, 15, 24, 18),
    ('guardias', 26, 8, 32, 11),
    ('calabozo', 34, 8, 39, 11),
    ('pasillo', 6, 12, 39, 14),
    ('transito', 26, 15, 28, 19),
    ('lavanderia', 29, 16, 39, 18),
    ('transito', 6, 20, 39, 21),
    ('comedor', 6, 22, 17, 27),
    ('cocina', 18, 23, 23, 27),
    ('transito', 25, 22, 28, 28),
    ('taller', 30, 22, 39, 27),
    ('patio', 6, 29, 39, 36),
)

NOMBRES_ZONA = {
    'celda_propia': 'Tu celda', 'celda_ajena': 'Celda ajena', 'guardias': 'Cuarto de guardias',
    'calabozo': 'Calabozo', 'pasillo': 'Pasillo', 'transito': 'Corredor', 'lavanderia': 'Lavandería',
    'comedor': 'Comedor', 'cocina': 'Cocina', 'taller': 'Taller', 'patio': 'El Patio 4',
    'tierra': 'Tierra de nadie', 'afuera': 'Afuera',
}

# Lugares clave del jugador
INICIO = (18, 17)
CAMA = (16, 16)             # cabecera; los pies están en (16, 17)
ESCONDITE = (19, 18)        # cajón propio
HUECO = (17, 18)            # piso flojo donde empieza el túnel
PUERTA_CELDA = (18, 15)
CALABOZO = (36, 9)          # donde aparece al ser atrapado

# Cooperativo: sitio de cada puesto (el 0 es el de siempre)
JUGADORES_MAXIMOS = 4
INICIOS = (INICIO, (17, 17), (18, 16), (17, 16))
CALABOZOS = (CALABOZO, (37, 9), (36, 10), (37, 10))
LITERAS = (CAMA, (19, 16))  # cabeceras; la segunda solo está con 3 o 4 jugadores

# Centro de cada zona, para la flecha guía
CENTROS = {
    'pasillo': (18, 13), 'comedor': (12, 24), 'taller': (34, 24), 'patio': (24, 32),
    'celda_propia': (18, 17),
}

# Rocas bajo tierra: no se pueden cavar y obligan a dar rodeos
ROCAS = (
    (15, 14), (16, 14), (17, 14), (18, 14), (19, 9), (18, 9), (17, 9), (20, 14), (16, 6), (15, 6),
    (17, 6), (13, 5), (12, 18), (12, 17), (12, 19), (12, 20), (8, 18), (8, 17), (8, 16), (5, 14),
    (5, 13), (5, 20), (5, 21), (22, 11), (23, 11), (24, 7), (10, 11), (11, 11), (9, 8), (14, 22),
    (15, 22), (18, 23), (22, 20), (27, 13), (28, 13), (3, 18), (3, 17), (20, 4), (21, 4), (14, 11),
)

# Guardias: por dónde patrullan según el momento del día.
# Momentos: conteo, comida, trabajo, patio, libre, noche
GUARDIAS = (
    {'nombre': 'Guardia Tapias', 'inicio': (12, 13), 'patrulla': {
        'conteo': ((8, 13), (22, 13)), 'comida': ((8, 13), (36, 13), (27, 17)),
        'trabajo': ((8, 13), (22, 13), (27, 20)), 'patio': ((8, 13), (30, 13)),
        'libre': ((8, 13), (30, 13), (27, 20)), 'noche': ((8, 13), (18, 13), (23, 13), (36, 13))}},
    {'nombre': 'Guardia Bermúdez', 'inicio': (30, 13), 'patrulla': {
        'conteo': ((14, 13), (34, 13)), 'comida': ((7, 27), (17, 27), (12, 23)),
        'trabajo': ((10, 20), (36, 21)), 'patio': ((10, 20), (27, 24)),
        'libre': ((10, 20), (36, 21), (34, 17)), 'noche': ((10, 20), (36, 21), (27, 17))}},
    {'nombre': 'Guardia Quiñones', 'inicio': (27, 17), 'patrulla': {
        'conteo': ((27, 17), (27, 24)), 'comida': ((11, 21), (27, 24)),
        'trabajo': ((31, 27), (38, 26), (36, 24)), 'patio': ((34, 21), (34, 26), (27, 24)),
        'libre': ((34, 21), (12, 23), (27, 24)), 'noche': ((28, 9), (30, 10))}},
    {'nombre': 'Guardia Pulido', 'inicio': (27, 30), 'patrulla': {
        'conteo': ((27, 24), (27, 30)), 'comida': ((27, 30), (27, 24)),
        'trabajo': ((10, 33), (35, 33)), 'patio': ((10, 31), (35, 31), (35, 34), (10, 34)),
        'libre': ((10, 32), (34, 32)), 'noche': ((10, 32), (34, 32), (27, 30))}},
    {'nombre': 'Guardia Rincón', 'inicio': (41, 20), 'patrulla': {
        'siempre': ((41, 39), (22, 39), (4, 39), (4, 6), (41, 6))}},
)

# Otros presos: su celda y su puesto en cada momento
PRESOS = (
    {'id': 'efrain', 'nombre': 'Don Efraín', 'celda': (7, 9), 'conteo': (8, 12), 'comedor': (8, 24), 'taller': (31, 24)},
    {'id': 'mono', 'nombre': 'El Mono', 'celda': (12, 9), 'conteo': (13, 12), 'comedor': (10, 24), 'taller': (32, 24)},
    {'id': 'pecas', 'nombre': 'Pecas', 'celda': (17, 9), 'conteo': (17, 12), 'comedor': (13, 24), 'taller': (35, 24)},
    {'id': 'muela', 'nombre': 'La Muela', 'celda': (22, 9), 'conteo': (23, 12), 'comedor': (15, 24), 'taller': (37, 24)},
    {'id': 'nato', 'nombre': 'El Ñato', 'celda': (7, 17), 'conteo': (8, 14), 'comedor': (7, 26), 'taller': (38, 24)},
    {'id': 'chucho', 'nombre': 'Chucho', 'celda': (12, 17), 'conteo': (13, 14), 'comedor': (9, 26), 'taller': (36, 26)},
    {'id': 'tuto', 'nombre': 'Tuto', 'celda': (22, 17), 'conteo': (23, 14), 'comedor': (14, 26), 'taller': (33, 26)},
)

# Sitios donde los presos pasan el rato
PUNTOS_PATIO = ((9, 32), (12, 34), (17, 31), (20, 34), (24, 32), (28, 34), (31, 31), (34, 34), (37, 31), (8, 31))
PUNTOS_LIBRE = ((17, 31), (24, 32), (31, 31), (37, 31), (34, 17), (12, 24), (30, 13), (12, 13), (20, 20), (34, 20))

# Quien atiende la chaza, detrás del mostrador (no se mueve)
TENDERA = {'id': 'chela', 'nombre': 'Doña Chela', 'x': 37, 'y': 29}

# Reflectores del patio: recorren sus puntos en ciclo durante la noche
RADIO_REFLECTOR = 2.0
VELOCIDAD_REFLECTOR = 3.0
REFLECTORES = (
    ((5, 31), (5, 39), (21, 39), (21, 31)),
    ((41, 39), (41, 31), (25, 31), (25, 39)),
)
