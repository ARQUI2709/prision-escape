"""Íconos de la interfaz: trazos SVG y retratos en 3D de objetos y personajes."""
from juego.datos.iconos3d import COLUMNAS, FILAS, PUESTOS
from juego.datos.mapa_patio4 import PRESOS

PUNTOS_RETRATO = 256
JUGADORES = ('jugador', 'jugador2', 'jugador3', 'jugador4')

# Dibujos en una cuadrícula de 24. `f` se rellena; `t` es un trazo grueso de puntas redondas.
DIBUJOS = {
    'ojo': '<path fill-rule="evenodd" d="M12 4.6C6.4 4.6 2.5 8.6 1 11.2a1.6 1.6 0 0 0 0 1.6c1.5 2.6 5.4 6.6 11 6.6s9.5-4 11-6.6a1.6 1.6 0 0 0 0-1.6c-1.5-2.6-5.4-6.6-11-6.6Zm0 2.7a4.7 4.7 0 1 1 0 9.4 4.7 4.7 0 0 1 0-9.4Zm0 1.9a2.8 2.8 0 1 0 2.8 2.8 1.3 1.3 0 0 1-1.5-1.5A2.8 2.8 0 0 0 12 9.2Z"/>',
    'rayo': '<path d="M14.2 1.3 4 13.1c-.8.9-.1 2.3 1.1 2.3h4.7l-1.6 6.2c-.4 1.5 1.5 2.5 2.5 1.3L20.6 11c.8-.9.1-2.3-1.1-2.3h-4.6l1.8-6.1c.4-1.5-1.5-2.5-2.5-1.3Z"/>',
    'bolso': '<path class="t" stroke-width="2.4" d="M9 5.4V4.2A2.2 2.2 0 0 1 11.2 2h1.6A2.2 2.2 0 0 1 15 4.2v1.2"/>'
             '<path d="M12 4.3c-4.7 0-8 3.2-8 8v7a3.2 3.2 0 0 0 3.2 3.2h9.6a3.2 3.2 0 0 0 3.2-3.2v-7c0-4.8-3.3-8-8-8Z"/>'
             '<path d="M2.9 12.3A2 2 0 0 0 1.2 14.3v4.4a2 2 0 0 0 1.7 2Zm18.2 0a2 2 0 0 1 1.7 2v4.4a2 2 0 0 1-1.7 2Z"/>'
             '<path fill="var(--acento, #fdf5df)" d="M8.3 13.5h7.4a1.5 1.5 0 0 1 1.5 1.5v3.7a1.5 1.5 0 0 1-1.5 1.5H8.3a1.5 1.5 0 0 1-1.5-1.5V15a1.5 1.5 0 0 1 1.5-1.5Z"/>'
             '<path fill="none" stroke="var(--hueco, #fdf5df)" stroke-width="1.5" stroke-linecap="round" d="M7.5 9.6h9M12 13.8v1.9"/>',
    'mapa': '<path d="M8.3 3.1 2.4 5A1.6 1.6 0 0 0 1.3 6.5v12.7c0 1.1 1 1.8 2 1.5l5-1.6Z"/>'
            '<path opacity=".62" d="M8.3 3.1v16l7.4 2.2v-16Z"/>'
            '<path d="m15.7 21.3 5.9-1.9a1.6 1.6 0 0 0 1.1-1.5V5.2c0-1.1-1-1.8-2-1.5l-5 1.6Z"/>'
            '<path fill="none" stroke="var(--hueco, #fdf5df)" stroke-width="1.9" stroke-linecap="round" d="m17.5 9.8 3.2 3m0-3-3.2 3M5 15.9h.01M8 14.4h.01M11 13.6h.01M14 12.5h.01"/>',
    'pausa': '<rect x="4" y="2.8" width="6.2" height="18.4" rx="2.4"/><rect x="13.8" y="2.8" width="6.2" height="18.4" rx="2.4"/>',
    'cerrar': '<path class="t" stroke-width="4.6" d="m5 5 14 14M19 5 5 19"/>',
    'chulo': '<path class="t" stroke-width="5" d="m4 13 5.5 5.5L20.5 6"/>',
    'compartir': '<path class="t" stroke-width="2.2" d="M8 10H6.5A1.5 1.5 0 0 0 5 11.5v8A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5v-8a1.5 1.5 0 0 0-1.5-1.5H16M12 15V3M8.3 6.5 12 2.8l3.7 3.7"/>',
    'atras': '<path d="M11 3.3 2.7 10.8a1.6 1.6 0 0 0 0 2.4L11 20.7c1 .9 2.5.2 2.5-1.1V15.5H20a1.8 1.8 0 0 0 1.8-1.8v-3.4A1.8 1.8 0 0 0 20 8.5h-6.5V4.4c0-1.3-1.5-2-2.5-1.1Z"/>',
    'candado': '<path fill-rule="evenodd" d="M12 1.2a6 6 0 0 0-6 6V9.6a2.8 2.8 0 0 0-2.3 2.8v7.4a2.8 2.8 0 0 0 2.8 2.8h11a2.8 2.8 0 0 0 2.8-2.8v-7.4A2.8 2.8 0 0 0 18 9.6V7.2a6 6 0 0 0-6-6Zm0 3.2a2.8 2.8 0 0 1 2.8 2.8v2.4H9.2V7.2A2.8 2.8 0 0 1 12 4.4Zm0 8.8a2 2 0 0 1 1 3.7v1.7a1 1 0 0 1-2 0v-1.7a2 2 0 0 1 1-3.7Z"/>',
    'sonido': '<path d="M11.3 3.6 6.7 7.5H4A2.3 2.3 0 0 0 1.7 9.8v4.4A2.3 2.3 0 0 0 4 16.5h2.7l4.6 3.9c.9.8 2.2.1 2.2-1V4.6c0-1.1-1.3-1.8-2.2-1Z"/>'
              '<path class="t" stroke-width="2.4" d="M16.8 9a4.6 4.6 0 0 1 0 6M19.6 6a8.8 8.8 0 0 1 0 12"/>',
    'mudo': '<path d="M11.3 3.6 6.7 7.5H4A2.3 2.3 0 0 0 1.7 9.8v4.4A2.3 2.3 0 0 0 4 16.5h2.7l4.6 3.9c.9.8 2.2.1 2.2-1V4.6c0-1.1-1.3-1.8-2.2-1Z"/>'
            '<path class="t" stroke-width="2.6" d="m17 9.5 5 5m0-5-5 5"/>',
    'libro': '<path fill-rule="evenodd" d="M5.2 1.8A2.7 2.7 0 0 0 2.5 4.5v14.7a3 3 0 0 0 3 3h14.3a1.7 1.7 0 0 0 0-3.4V3.5a1.7 1.7 0 0 0-1.7-1.7Zm.4 17h11v1.5H5.6a.8.8 0 0 1 0-1.5ZM11 5.3c2 0 3.5 1.1 3.5 2.9 0 1.3-.7 2-1.6 2.6-.6.4-.7.6-.7 1a1.2 1.2 0 0 1-2.4 0c0-1.5.9-2.3 1.7-2.8.5-.3.6-.5.6-.8 0-.4-.4-.7-1.1-.7-.6 0-1 .2-1.4.7a1.2 1.2 0 0 1-1.9-1.5C8.5 5.8 9.6 5.3 11 5.3Zm0 8.9a1.4 1.4 0 1 1 0 2.8 1.4 1.4 0 0 1 0-2.8Z"/>',
    'puerta': '<path fill-rule="evenodd" d="M4.7 1.5a1.7 1.7 0 0 0-1.7 1.7V20.5h-.4a1 1 0 0 0 0 2h18.8a1 1 0 0 0 0-2H21V3.2a1.7 1.7 0 0 0-1.7-1.7Zm2 3h2.2v16H6.7Zm4.2 0h2.2v16h-2.2Zm4.2 0h2.2v16h-2.2Z"/>',
    'cara': '<path fill-rule="evenodd" d="M12 1.6A10.4 10.4 0 1 0 12 22.4 10.4 10.4 0 0 0 12 1.6ZM8.3 7.6a1.7 2.1 0 1 1 0 4.2 1.7 2.1 0 0 1 0-4.2Zm7.4 0a1.7 2.1 0 1 1 0 4.2 1.7 2.1 0 0 1 0-4.2ZM7 14.3h10a5.2 5.2 0 0 1-10 0Z"/>',
    'dado': '<path fill-rule="evenodd" d="M6 2h12a4 4 0 0 1 4 4v12a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V6a4 4 0 0 1 4-4Zm1.7 3.8a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8Zm8.6 8.6a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8ZM12 10.1a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8Z"/>',
    'personas': '<circle cx="8" cy="7" r="4.2"/><path d="M8 12.6c-4 0-6.8 2.5-6.8 6.2 0 1.3 1 2.2 2.2 2.2h9.2c1.2 0 2.2-.9 2.2-2.2 0-3.7-2.8-6.2-6.8-6.2Z"/>'
                '<path opacity=".62" d="M16.6 3.3a3.7 3.7 0 0 1 0 7.4 3.6 3.6 0 0 1-2.7-1.2 6 6 0 0 0-.2-5.1 3.6 3.6 0 0 1 2.9-1.1Zm.3 8.7c3.4 0 5.9 2.3 5.9 5.7 0 1.1-.8 1.9-1.9 1.9h-4.1c0-2.8-1.2-5.2-3.2-6.7a7 7 0 0 1 3.3-.9Z"/>',
}

ICONOS = {nombre: f'<svg class="ico i-{nombre}" viewBox="0 0 24 24" aria-hidden="true">{dibujo}</svg>'
          for nombre, dibujo in DIBUJOS.items()}


def icono3d_html(nombre: str, lado: int, clase: str = '') -> str:
    """Un retrato de la hoja 3D como elemento HTML de `lado` píxeles CSS."""
    if nombre not in PUESTOS:
        return f'<i class="ico3d {clase}" style="width:{lado}px;height:{lado}px;background:none"></i>'
    columna, fila = PUESTOS[nombre]
    x, y = columna * 100 / (COLUMNAS - 1), fila * 100 / (FILAS - 1)
    return (f'<i class="ico3d {clase}" style="width:{lado}px;height:{lado}px;background-size:{COLUMNAS * 100}% {FILAS * 100}%;'
            f'background-position:{x:.3f}% {y:.3f}%"></i>')


def objeto_html(id_objeto: str, escala: int = 3) -> str:
    """Objeto del juego. Cada punto de `escala` son 16 píxeles CSS."""
    return icono3d_html('obj_' + id_objeto, 16 * escala)


def cara_de(nombre: str) -> str:
    """Modelo del personaje que se llama así, o '' si no tiene retrato."""
    for persona in PRESOS:
        if persona['nombre'] == nombre:
            return persona['id']
    if nombre.startswith('Guardia '):
        apellido = nombre[8:].lower()
        for con, sin in (('á', 'a'), ('é', 'e'), ('í', 'i'), ('ó', 'o'), ('ú', 'u'), ('ñ', 'n')):
            apellido = apellido.replace(con, sin)
        return 'guardia_' + apellido
    return ''


def retrato_html(quien: str, lado: int = 104, clase: str = '') -> str:
    """Busto de un personaje: 'yo', 'jugador2'…, 'efrain', 'guardia_tapias'… Lo pinta paneles.py, con la cara de esta partida."""
    if not quien:
        return ''
    return (f'<canvas class="busto {clase}" data-retrato="{quien}" width="{PUNTOS_RETRATO}" height="{PUNTOS_RETRATO}" '
            f'style="width:{lado}px;height:{lado}px" aria-hidden="true"></canvas>')
