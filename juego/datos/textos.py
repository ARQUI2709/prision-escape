"""Textos y diálogos del juego. Personajes y situaciones ficticios."""

TITULO = 'Fuga del Patio 4'
LEMA = 'Entraste por error. Vas a salir por terco.'

BIENVENIDA = (
    ('Don Efraín', 'Quiubo, mijo. ¿Primera vez en el Patio 4? Tranquilo: aquí nadie muerde. Bueno, La Muela sí.'),
    ('Don Efraín', 'Haz caso al horario y no te molestan. Mira arriba qué toca y sigue la flecha.'),
    ('Don Efraín', 'Si un guardia te pilla donde no es, sospecha. Si se le llena la copa, te corretea y vas al calabozo.'),
    ('Don Efraín', 'Esculca cajones y canecas, compra donde Doña Chela y arma tus cositas en el bolso.'),
    ('Don Efraín', 'Dicen que el piso de tu celda está flojo… y que la malla del patio es puro alambre. Yo no te dije nada.'),
)

CHARLAS = {
    'efrain': (
        'Llevo aquí tanto tiempo que el muro lo pinté yo.',
        'La requisa es a las diez en punto. Hueco destapado es hueco perdido.',
        'Antes de salir de noche, deja un muñeco en la cama. El guardia mira bultos, no caras.',
        'Bajo tierra hay rocas. Si topas con una, rodéala. Así es la vida también.',
    ),
    'mono': (
        'Yo no fui. Pero si hubiera ido, habría sido por la malla.',
        'Los reflectores dan la vuelta siempre igual. Cuéntales los pasos.',
        'En el taller hay alambre y limas. Con eso se hacen milagros… y ganzúas.',
        'Me dicen El Mono y ni rubio soy.',
    ),
    'pecas': (
        'En la lavandería se pierden medias, cobijas y tijeras. Sobre todo tijeras.',
        'Si te corretean, dobla esquinas. Lo que no ven, se les olvida.',
        'El tinto de aquí levanta muertos. Bueno, casi.',
    ),
    'muela': (
        '¿Qué me ves? …Ah, ¿una cuchara? En las bandejas del comedor, pues.',
        'La cocina está prohibida. Por eso allá está lo bueno.',
        'Me sacaron tres muelas y me dejaron el apodo.',
    ),
    'nato': (
        'Con cartón y cinta hice un tapete tan bueno que el guardia se limpió los pies.',
        'La pala se gasta. Lleva dos si el túnel va largo.',
        'Snif… ¿huele a libertad o a almuerzo?',
    ),
    'chucho': (
        'Trabaja en el taller: seis piezas al día y tienes para la cinta.',
        'Doña Chela cambia el surtido todos los días. Lo que nunca le falta es cinta.',
        'Yo me iba a fugar, pero hoy hay fríjoles.',
    ),
    'tuto': (
        'De noche cierran las celdas. Sin ganzúa, no sales ni a saludar.',
        'Una vez cavé dos semanas y salí en la oficina del director. Muy amable el señor.',
        'Guarda lo prohibido en tu cajón. Lo que cargas encima, te lo quitan.',
    ),
    'chela': (
        'A la orden, mi amor. Fiado no hay, y preguntas tampoco.',
    ),
}

ATRAPADO = (
    'Te agarraron. Una noche en el calabozo enfría cualquier idea.',
    'Al calabozo. El colchón es de cemento, pero ortopédico.',
    'Te pillaron con las manos en la masa. Y la masa quedó decomisada.',
)

VICTORIA = {
    'tunel': 'Sacaste la cabeza al otro lado del muro, con tierra hasta en las orejas. Nadie te vio. Solo un perro, y no va a hablar.',
    'malla': 'Un último corte, un rasguño en el pantalón y campo abierto. Atrás quedaron los reflectores dando vueltas.',
}
NOMBRES_RUTA = {'tunel': 'El túnel', 'malla': 'La malla'}
