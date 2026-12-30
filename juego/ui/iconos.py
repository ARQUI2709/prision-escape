"""Íconos de la interfaz: dibujos de píxeles convertidos a SVG, y sprites para usar en HTML."""
from juego.datos.sprites import SPRITES, ANCHO_HOJA, ALTO_HOJA

DIBUJOS = {
    'ojo': (
        '....#####....',
        '..##.....##..',
        '.#...###...#.',
        '#...##.##...#',
        '#...#####...#',
        '#...#####...#',
        '.#...###...#.',
        '..##.....##..',
        '....#####....'),
    'rayo': (
        '....####',
        '...####.',
        '..####..',
        '.####...',
        '#######.',
        '...####.',
        '..####..',
        '..###...',
        '.###....',
        '.##.....',
        '.#......'),
    'bolso': (
        '....####....',
        '...#....#...',
        '...#....#...',
        '.##########.',
        '.#........#.',
        '############',
        '#....##....#',
        '#....##....#',
        '#..........#',
        '#..........#',
        '############'),
    'mapa': (
        '#############',
        '#...........#',
        '#.##........#',
        '#.##.##.....#',
        '#.......##..#',
        '#........#..#',
        '#..#...#.#..#',
        '#...#.#.....#',
        '#....#..##..#',
        '#...#.#.....#',
        '#..#...#....#',
        '#...........#',
        '#############'),
    'pausa': (
        '###..###',
        '###..###',
        '###..###',
        '###..###',
        '###..###',
        '###..###',
        '###..###',
        '###..###',
        '###..###'),
    'cerrar': (
        '##.....##',
        '###...###',
        '.###.###.',
        '..#####..',
        '...###...',
        '..#####..',
        '.###.###.',
        '###...###',
        '##.....##'),
    'chulo': (
        '.........##',
        '........###',
        '.......###.',
        '##....###..',
        '###..###...',
        '.######....',
        '..####.....',
        '...##......'),
    'compartir': (
        '.....#.....',
        '....###....',
        '...#.#.#...',
        '.....#.....',
        '####.#.####',
        '#....#....#',
        '#....#....#',
        '#....#....#',
        '#.........#',
        '#.........#',
        '###########'),
    'atras': (
        '....##...',
        '...##....',
        '..##.....',
        '.########',
        '.########',
        '..##.....',
        '...##....',
        '....##...'),
}


def _svg(filas: tuple) -> str:
    trazos = []
    for y, fila in enumerate(filas):
        x = 0
        while x < len(fila):
            if fila[x] != '#':
                x += 1
                continue
            inicio = x
            while x < len(fila) and fila[x] == '#':
                x += 1
            trazos.append('M%d %dh%dv1h-%dz' % (inicio, y, x - inicio, x - inicio))
    return ('<svg class="ico" viewBox="0 0 %d %d" aria-hidden="true" shape-rendering="crispEdges">'
            '<path fill="currentColor" d="%s"/></svg>') % (len(filas[0]), len(filas), ''.join(trazos))


ICONOS = {nombre: _svg(filas) for nombre, filas in DIBUJOS.items()}


def sprite_html(nombre: str, escala: int, recorte_alto: int = 0) -> str:
    """Un sprite de la hoja como elemento HTML. `recorte_alto` muestra solo la parte de arriba."""
    if nombre not in SPRITES:
        return '<i class="sprite" style="width:%dpx;height:%dpx"></i>' % (16 * escala, 16 * escala)
    x, y, ancho, alto = SPRITES[nombre]
    alto = recorte_alto or alto
    return ('<i class="sprite" style="width:%dpx;height:%dpx;background-position:-%dpx -%dpx;'
            'background-size:%dpx %dpx"></i>') % (
        ancho * escala, alto * escala, x * escala, y * escala, ANCHO_HOJA * escala, ALTO_HOJA * escala)


def objeto_html(id_objeto: str, escala: int = 3) -> str:
    return sprite_html('obj_' + id_objeto, escala)
