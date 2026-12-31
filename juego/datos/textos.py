"""Textos y diálogos del juego. Personajes y situaciones ficticios."""

TITULO = 'Fuga del Patio 4'
NOMBRE_SOLO = 'Tú'
LEMA = 'Entraste por error. Vas a salir por terco.'

BIENVENIDA = (
    ('Don Efraín', 'Quiubo, mijo. ¿Primera vez en el Patio 4? Tranquilo: aquí nadie muerde. Bueno, La Muela sí.'),
    ('Don Efraín', 'Haz caso al horario y no te molestan. Mira arriba qué toca y sigue la flecha.'),
    ('Don Efraín', 'Si un guardia te pilla donde no es, sospecha. Si se le llena la copa, te corretea y vas al calabozo.'),
    ('Don Efraín', 'Esculca cajones y canecas, compra donde Chucho y arma tus cositas en el bolso.'),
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
        'Me dicen El Mono por lo rubio. Aquí la imaginación no sobra.',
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
        'En la chaza cambio el surtido todos los días. Lo que nunca me falta es cinta.',
        'Yo me iba a fugar, pero ¿y quién atiende el negocio?',
        'A la orden. Fiado no hay, y preguntas tampoco.',
    ),
    'tuto': (
        'De noche cierran las celdas. Sin ganzúa, no sales ni a saludar.',
        'Una vez cavé dos semanas y salí en la oficina del director. Muy amable el señor.',
        'Guarda lo prohibido en tu cajón. Lo que cargas encima, te lo quitan.',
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

# Acciones: (texto del botón, texto mientras se hace)
ACCIONES = {
    'esculcar': ('Esculcar', 'Esculcando…'),
    'escondite': ('Escondite', ''),
    'dormir': ('Dormir', ''),
    'poner_muneco': ('Poner muñeco', ''),
    'quitar_muneco': ('Quitar muñeco', ''),
    'comer': ('Comer', ''),
    'trabajar': ('Trabajar', 'Trabajando…'),
    'hablar': ('Hablar', ''),
    'comprar': ('Comprar', ''),
    'ganzua': ('Abrir puerta', 'Forzando…'),
    'cortar': ('Cortar malla', 'Cortando…'),
    'picar': ('Picar piso', 'Picando…'),
    'tapar': ('Tapar hueco', ''),
    'destapar': ('Destapar', ''),
    'bajar': ('Bajar', ''),
    'subir': ('Subir', ''),
    'cavar': ('Cavar', 'Cavando…'),
    'salir': ('Salir', ''),
}

# Por qué no se puede hacer algo (aparece junto a la acción)
BLOQUEOS = {
    'pala': 'Necesitas una pala',
    'tapete': 'Necesitas un tapete',
    'muneco': 'Necesitas un muñeco',
    'ganzua': 'Necesitas una ganzúa',
    'cortafrio': 'Necesitas un cortafrío',
    'cansado': 'Estás muy cansado: come algo',
    'vacio': 'Ya lo esculcaste hoy',
    'no_es_noche': 'Solo se duerme de noche',
    'buscado': 'Te están buscando',
    'hueco_abierto': 'Tapa el hueco primero',
    'bolso_lleno': 'No te cabe nada más',
    'no_hay_comida': 'No es hora de comer',
    'ya_comiste': 'Ya comiste',
    'no_hay_trabajo': 'No es hora de trabajar',
    'cuota': 'Ya hiciste las piezas de hoy',
    'tienda_cerrada': 'Vuelve en patio o tiempo libre',
    'sin_tendero': 'Chucho ya viene',
    'roca': 'Hay una roca: rodéala',
    'borde': 'Por ahí no hay nada',
    'torres': 'De día te ven desde las torres',
}

MENSAJES = {
    'encontraste': 'Encontraste: {}',
    'no_cabe': 'Bolso lleno. Se queda: {}',
    'fabricaste': 'Armaste: {}',
    'faltan': 'Te faltan ingredientes',
    'compraste': 'Compraste: {}',
    'sin_pesos': 'No te alcanza',
    'escondite_lleno': 'El escondite está lleno',
    'bolso_lleno': 'El bolso está lleno',
    'comiste': 'Buen provecho',
    'repuesto': 'Recuperaste energía',
    'sin_hambre': 'No te hace falta: estás lleno de energía',
    'no_se_usa': '{}: se usa en su sitio, no desde el bolso',
    'botaste': 'Botaste: {}',
    'se_gasto': 'Se dañó: {}',
    'pago': 'Pieza {} de {}: +{} pesos',
    'cuota': 'Cuota cumplida: sospechan menos de ti',
    'sin_tapete': 'Ojo: sin tapete, la ronda verá el hueco',
    'hueco_listo': 'El hueco está abierto',
    'tapado': 'Hueco tapado: parece piso',
    'luz': 'Bajo tierra sale luz: ¡ya casi!',
    'muneco': 'El muñeco duerme por ti',
    'requisa_hueco': 'Requisa: rellenaron el hueco',
    'requisa_muneco': 'Requisa: se llevaron el muñeco',
    'ronda_vacia': '¡La ronda vio tu cama vacía!',
    'ronda_hueco': '¡La ronda vio el hueco!',
    'cierre': 'Cerraron las celdas con llave',
    'falta': 'Faltaste a: {}. Sospechan de ti',
    'corte_visto': 'Repararon la malla y andan alerta',
    'persecucion': '¡Te corretean! Piérdete de vista',
    'perdido': 'Te perdieron el rastro',
    'amanecer': 'Día {}. A formar',
    'acostado': 'Te acostaste. Falta: {}',
    'otro_acostado': '{} ya se acostó',
    'otro_atrapado': 'Agarraron a {}: sale a las 06:00',
    'otro_libre': '¡{} se fugó!',
    'otro_llego': '{} llegó a la celda',
    'otro_se_fue': '{} se fue',
}

# Guía de la flecha
OBJETIVOS = {
    'pasillo': 'Al conteo, en el pasillo', 'comedor': 'Al comedor', 'taller': 'Al taller',
    'patio': 'Al patio', 'celda_propia': 'A tu celda', 'barra': 'Come en la barra',
    'banco': 'Haz piezas en un banco', 'chaza': 'Compra donde Chucho', 'cama': 'Duerme en tu cama',
    'subir': 'Sube: te van a extrañar', 'cavar': 'Cava hasta pasar el muro', 'salir': '¡Sal de aquí!',
}

# Pasos del plan, en el orden en que los cuenta juego/nucleo/guia.py
PASOS_TUNEL = (
    'Arma una pala: cuchara, palo y cinta',
    'Arma un tapete falso: cartón y cinta',
    'Arma un muñeco: cobija, media y jabón',
    'Abre el hueco en el piso flojo de tu celda',
    'De noche, con el muñeco en la cama, cava hasta pasar el muro',
    'Sal al otro lado',
)
PASOS_MALLA = (
    'Arma una ganzúa: alambre y lima',
    'Arma un cortafrío: tijeras, tubo y cinta',
    'Arma un muñeco y déjalo en la cama',
    'De noche, abre tu celda con la ganzúa',
    'Corta la malla del patio, lejos de los reflectores',
    'Corta la malla de afuera y corre',
)
