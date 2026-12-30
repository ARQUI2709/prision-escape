"""Objetos, recetas, botín de cada lugar y tienda."""

# id: nombre, descripción, prohibido (lo decomisan), usos (0 = no se gasta),
#     precio en la chaza (0 = no se vende), energía que da al consumirlo
OBJETOS = {
    'cuchara': {'nombre': 'Cuchara', 'desc': 'De aluminio, doblada. Con paciencia, cava.', 'prohibido': False, 'usos': 0, 'precio': 0, 'energia': 0},
    'palo': {'nombre': 'Palo de escoba', 'desc': 'Sin escoba. Nadie pregunta por ella.', 'prohibido': False, 'usos': 0, 'precio': 0, 'energia': 0},
    'cinta': {'nombre': 'Cinta gris', 'desc': 'Lo arregla todo, menos tu situación jurídica.', 'prohibido': False, 'usos': 0, 'precio': 15, 'energia': 0},
    'cobija': {'nombre': 'Cobija', 'desc': 'Pica, pero abriga.', 'prohibido': False, 'usos': 0, 'precio': 20, 'energia': 0},
    'media': {'nombre': 'Media sola', 'desc': 'La otra se fugó primero.', 'prohibido': False, 'usos': 0, 'precio': 8, 'energia': 0},
    'jabon': {'nombre': 'Jabón', 'desc': 'Con buena luz, parece una cabeza.', 'prohibido': False, 'usos': 0, 'precio': 8, 'energia': 0},
    'carton': {'nombre': 'Cartón', 'desc': 'De caja de panela. Aguanta el peso de un guardia.', 'prohibido': False, 'usos': 0, 'precio': 8, 'energia': 0},
    'alambre': {'nombre': 'Alambre', 'desc': 'Tieso y delgado, como tu coartada.', 'prohibido': True, 'usos': 0, 'precio': 25, 'energia': 0},
    'lima': {'nombre': 'Lima', 'desc': 'La de metal, no la de limonada.', 'prohibido': True, 'usos': 0, 'precio': 0, 'energia': 0},
    'tijeras': {'nombre': 'Tijeras', 'desc': 'De la lavandería. Cortan casi todo.', 'prohibido': True, 'usos': 0, 'precio': 0, 'energia': 0},
    'tubo': {'nombre': 'Tubo', 'desc': 'Hace buena palanca.', 'prohibido': True, 'usos': 0, 'precio': 0, 'energia': 0},
    'arepa': {'nombre': 'Arepa', 'desc': 'Fría, pero arepa es arepa. Recupera energía.', 'prohibido': False, 'usos': 0, 'precio': 8, 'energia': 30},
    'tinto': {'nombre': 'Tinto', 'desc': 'Café negro bien cargado. Recupera energía.', 'prohibido': False, 'usos': 0, 'precio': 5, 'energia': 18},
    'pala': {'nombre': 'Pala hechiza', 'desc': 'Sirve para el piso flojo de tu celda.', 'prohibido': True, 'usos': 12, 'precio': 0, 'energia': 0},
    'tapete': {'nombre': 'Tapete falso', 'desc': 'Tapa el hueco. Desde la puerta se ve como piso.', 'prohibido': True, 'usos': 0, 'precio': 0, 'energia': 0},
    'muneco': {'nombre': 'Muñeco', 'desc': 'Duerme en tu cama mientras tú trabajas.', 'prohibido': True, 'usos': 0, 'precio': 0, 'energia': 0},
    'ganzua': {'nombre': 'Ganzúa', 'desc': 'Abre puertas que no son tuyas.', 'prohibido': True, 'usos': 4, 'precio': 0, 'energia': 0},
    'cortafrio': {'nombre': 'Cortafrío', 'desc': 'La malla no tiene oportunidad.', 'prohibido': True, 'usos': 3, 'precio': 0, 'energia': 0},
}

# resultado: ingredientes (un objeto de cada uno)
RECETAS = (
    ('pala', ('cuchara', 'palo', 'cinta')),
    ('tapete', ('carton', 'cinta')),
    ('muneco', ('cobija', 'media', 'jabon')),
    ('ganzua', ('alambre', 'lima')),
    ('cortafrio', ('tijeras', 'tubo', 'cinta')),
)

# Botín por lugar: se reparte como un mazo barajado que no repite hasta agotarse,
# así todo objeto aparece tarde o temprano. Las canecas ('r') tienen mazo propio.
BOTIN = {
    'celda_ajena': ('media', 'jabon', 'cinta', 'tinto', 'cuchara', 'lima', 'carton', 'arepa', 'cobija'),
    'guardias': ('lima', 'tijeras', 'alambre', 'tinto', 'ganzua', 'tubo'),
    'lavanderia': ('cobija', 'jabon', 'tijeras', 'media', 'palo', 'media', 'jabon', 'cobija', 'palo'),
    'comedor': ('cuchara', 'carton', 'cuchara'),
    'cocina': ('palo', 'carton', 'arepa', 'cuchara', 'palo'),
    'taller': ('alambre', 'tubo', 'cinta', 'lima', 'cinta', 'palo', 'carton', 'palo', 'tinto'),
    'caneca': ('carton', 'media', 'palo', 'carton', 'alambre', 'jabon'),
}

NOMBRES_CONTENEDOR = {
    'k': 'Cajón', 'a': 'Archivador', 'r': 'Caneca', 'q': 'Bandejas', 'n': 'Alacena',
    't': 'Caja de herramientas', 'e': 'Estante',
}

CASILLAS_BOLSO = 6
CASILLAS_ESCONDITE = 10

# Tienda: cada día ofrece la cinta y 4 artículos al azar de los que tienen precio
ARTICULOS_TIENDA = 4
PESOS_INICIALES = 10
PAGO_PIEZA = 6
PIEZAS_POR_DIA = 6
