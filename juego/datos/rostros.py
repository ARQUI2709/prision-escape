"""Catálogo de los rostros. Un rostro es una lista de números: la opción elegida en cada parte de PARTES, en ese orden.

El nombre de cada opción es también el de su modelo ('pelo_corto', 'sombrero_vueltiao') o el de su dibujo en escena/rostro.js.
Los números quedan guardados en los teléfonos: las opciones nuevas se agregan al final.
"""

PIELES = ('#f0ab89', '#f7c9a8', '#d99468', '#b87449', '#8d5433', '#643a26')
TINTES = ('#2b2324', '#4b3024', '#7a4a2b', '#d9a441', '#b4482a', '#b9b4ab', '#ece7dc')     # del negro al blanco
RUBIO, CANO = 3, 5
IRIS = ('#5b3620', '#b0702a', '#3fa050', '#2f8be6', '#8b9aae')

PARTES = (
    ('piel', PIELES),
    ('pelo', ('calvo', 'corto', 'rizado', 'puntas', 'largo', 'trenzas', 'cresta', 'afro')),
    ('tinte', TINTES),                  # pelo, cejas y barba
    ('ojos', ('redondos', 'dormidos', 'vivos')),
    ('iris', IRIS),
    ('cejas', ('rectas', 'gruesas', 'arqueadas')),
    ('nariz', ('normal', 'chata', 'larga')),
    ('boca', ('sonrisa', 'seria', 'dientes', 'mueca', 'labios', 'lengua', 'oro')),
    ('barba', ('ninguna', 'sombra', 'bigote', 'candado', 'larga')),
    ('marca', ('ninguna', 'pecas', 'cicatriz', 'lunar')),
    ('gafas', ('ninguna', 'redondas', 'oscuras', 'parche')),
    ('sombrero', ('ninguno', 'lana', 'vueltiao', 'gorra', 'panoleta')),
    ('arete', ('ninguno', 'dorado')),
    ('mascara', ('ninguna', 'antifaz', 'lucha', 'calavera', 'payaso', 'marimonda')),
)
NOMBRES_PARTES = tuple([parte[0] for parte in PARTES])

# Cada cuánto sale una opción al azar; las que no están pesan lo mismo entre ellas. El vueltiao
# solo sale si se escoge: así Chucho se reconoce de lejos. Las máscaras tampoco salen al azar: taparían la cara.
PESOS = {
    'pelo': (2, 6, 4, 4, 4, 3, 2, 3), 'tinte': (5, 4, 3, 1, 1, 1, 1), 'barba': (4, 2, 2, 1, 2), 'marca': (5, 1, 1, 1),
    'gafas': (12, 2, 2, 1), 'sombrero': (12, 2, 0, 2, 2), 'arete': (4, 1), 'iris': (4, 4, 1, 1, 1),
    'boca': (4, 4, 3, 4, 4, 1, 1), 'mascara': (1, 0, 0, 0, 0, 0),
}

# Lo que siempre se le ve a cada quien; lo demás cambia en cada partida
RASGOS = {
    'efrain': {'tinte': CANO, 'barba': 'larga', 'sombrero': 'ninguno'},
    'mono': {'tinte': RUBIO, 'pelo': 'puntas', 'sombrero': 'ninguno'},
    'pecas': {'marca': 'pecas', 'piel': 1, 'barba': 'ninguna'},
    'muela': {'boca': 'dientes'},
    'nato': {'nariz': 'chata'},
    'chucho': {'sombrero': 'vueltiao'},
    'tuto': {'gafas': 'redondas'},
}
# Cómo se llama cada opción en la pantalla «Personalizar». Las que no están se llaman como aparecen arriba.
LETREROS = {
    'puntas': 'De puntas', 'dientes': 'Sin un diente', 'oro': 'Diente de oro', 'panoleta': 'Pañoleta', 'lana': 'De lana', 'lucha': 'De lucha',
}
NOMBRES_COLORES = {
    '#f0ab89': 'durazno', '#f7c9a8': 'clara', '#d99468': 'dorada', '#b87449': 'canela', '#8d5433': 'morena', '#643a26': 'oscura',
    '#2b2324': 'negro', '#4b3024': 'castaño oscuro', '#7a4a2b': 'castaño', '#d9a441': 'rubio', '#b4482a': 'pelirrojo',
    '#b9b4ab': 'canoso', '#ece7dc': 'blanco',
    '#5b3620': 'café', '#b0702a': 'miel', '#3fa050': 'verde', '#2f8be6': 'azul', '#8b9aae': 'gris',
}
VARIADAS = ('piel', 'pelo', 'tinte', 'ojos', 'nariz', 'boca')      # en un mismo grupo se procura no repetirlas
GORRO_GUARDIA = 'guardia'               # no está en el catálogo: nadie más lo puede llevar
