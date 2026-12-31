"""Colores del juego en 3D. Usa estos nombres; si necesitas otro tono, `mezclar` o un '#rrggbb' cercano."""

PALETA = {
    # neutros
    'tinta': '#2a2733', 'carbon': '#3d3a47', 'gris_oscuro': '#5c5967', 'gris': '#8a8790', 'gris_claro': '#b5b1ae',
    'hueso': '#e9dfc8', 'crema': '#f3e6c4', 'blanco': '#fbf6ea',
    # construcción
    'concreto': '#a9a399', 'concreto_claro': '#c4beb2', 'concreto_oscuro': '#7d776f',
    'pared': '#ecdcb6', 'zocalo': '#3f9489', 'tope_muro': '#4b4658', 'ladrillo': '#b5533a', 'ladrillo_oscuro': '#8a3b2d',
    'asfalto': '#56535c', 'arena': '#cdbb93', 'pasto': '#7fa650', 'pasto_oscuro': '#5e8a42', 'pasto_seco': '#a9a45c',
    'tierra': '#6b4632', 'tierra_oscura': '#4a2f25', 'tierra_clara': '#a87a50',
    # metales y madera
    'acero': '#9aa3ad', 'acero_claro': '#c9d0d6', 'acero_oscuro': '#646c78', 'oxido': '#a0592f', 'cobre': '#c77b45',
    'madera': '#a26a40', 'madera_clara': '#cc9860', 'madera_oscura': '#6e452d',
    # acentos
    'mostaza': '#e8ab34', 'amarillo': '#f8d364', 'naranja': '#e8793a', 'rojo': '#cf4936', 'rojo_oscuro': '#8f2f2b',
    'verde': '#5f9a4a', 'verde_oscuro': '#3b6b3a', 'agua': '#4fa99c', 'agua_oscuro': '#2b6f6c',
    'azul_guardia': '#2f4482', 'azul_oscuro': '#1f2c57', 'azul': '#4a72b8', 'celeste': '#93bfe0',
    'morado': '#7a5a9a', 'rosado': '#e79aa0',
    # piel y pelo
    'piel_clara': '#f4c39a', 'piel_media': '#d99a6c', 'piel_morena': '#a96e47', 'piel_oscura': '#74462e',
    'pelo_negro': '#2b2529', 'pelo_castano': '#5a3826', 'pelo_mono': '#e6b95a', 'pelo_rojo': '#c65a2a', 'pelo_cano': '#d8d3cb',
    # luz (con brillo > 0)
    'luz_calida': '#ffd98a', 'luz_fria': '#cfe6ff', 'luz_roja': '#ff5a45', 'luz_verde': '#7dff9a',
}


def a_rgb(color) -> tuple:
    """Nombre de la paleta, '#rrggbb' o terna 0-1 → terna 0-1."""
    if isinstance(color, str):
        texto = PALETA.get(color, color)
        if not texto.startswith('#'):
            raise KeyError(f'Color desconocido: {color}')
        return tuple(int(texto[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(float(c) for c in color)


def mezclar(a, b, parte: float) -> tuple:
    """Entre `a` (0) y `b` (1)."""
    a, b = a_rgb(a), a_rgb(b)
    return tuple(x + (y - x) * parte for x, y in zip(a, b))


def aclarar(color, parte=0.15) -> tuple:
    return mezclar(color, (1, 1, 1), parte)


def oscurecer(color, parte=0.15) -> tuple:
    return mezclar(color, (0.08, 0.06, 0.12), parte)
