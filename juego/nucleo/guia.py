"""Ayuda para la persona: a dónde apunta la flecha y qué falta para cada ruta de fuga."""
from juego.datos.horario import FALTAS
from juego.datos.mapa_patio4 import ALTO, ANCHO, CAMA, CENTROS, FILAS, HUECO, TENDERA
from juego.datos.objetos import PIEZAS_POR_DIA
from juego.datos.textos import NOMBRES_RUTA, OBJETIVOS, PASOS_MALLA, PASOS_TUNEL
from juego.nucleo.jugador import TUNEL
from juego.nucleo.mapa import AFUERA, PASO_PERSONAL
from juego.nucleo.movimiento import indice
from juego.nucleo.reglas import ACTIVIDADES_TIENDA, SEGUNDOS_EN_SITIO
from juego.nucleo.rutas import LLEGO
from juego.nucleo.personaje import siguiente_casilla

_ADELANTO = 5           # cuántas casillas del camino se adelanta la guía


def _tiene_acceso(i: int) -> bool:
    return bool(PASO_PERSONAL[i - 1] or PASO_PERSONAL[i + 1] or PASO_PERSONAL[i - ANCHO] or PASO_PERSONAL[i + ANCHO])


def _alcanzables(letra: str) -> list:
    return [(x, y) for y, fila in enumerate(FILAS) for x, dibujo in enumerate(fila)
            if dibujo == letra and _tiene_acceso(y * ANCHO + x)]


_BARRAS = _alcanzables('f')
_BANCOS = _alcanzables('b')


# --- Flecha --------------------------------------------------------------------------------

def objetivo(p):
    """{'x', 'y', 'texto', 'guia_x', 'guia_y'} o None. (x, y) es la casilla de destino y la guía, un
    punto del camino unas casillas adelante, para que la flecha no apunte a través de los muros."""
    if p.estado != 'jugando' or p.persecucion:
        return None
    if p.jugador.capa == TUNEL:
        return _bajo_tierra(p)
    meta = _meta_en_superficie(p)
    if meta is None:
        return None
    (x, y), texto = meta
    guia_x, guia_y = _punto_del_camino(p, x, y)
    return {'x': x, 'y': y, 'texto': OBJETIVOS[texto], 'guia_x': guia_x, 'guia_y': guia_y}


def _bajo_tierra(p):
    x = int(p.jugador.x)
    y = int(p.jugador.y)
    if p.mapa.zona(x, y) == 'afuera':
        texto = 'salir'
    elif p.actividad in FALTAS and p.tiempo_en_sitio < SEGUNDOS_EN_SITIO:
        texto = 'subir'
        x, y = HUECO
    else:
        texto = 'cavar'
        x, y = _afuera_mas_cerca(x, y)
    return {'x': x, 'y': y, 'texto': OBJETIVOS[texto], 'guia_x': x, 'guia_y': y}


def _afuera_mas_cerca(x: int, y: int) -> tuple:
    """La casilla de afuera más próxima en línea recta."""
    izquierda = x
    while not AFUERA[y * ANCHO + izquierda]:
        izquierda -= 1
    derecha = x
    while not AFUERA[y * ANCHO + derecha]:
        derecha += 1
    arriba = y
    while not AFUERA[arriba * ANCHO + x]:
        arriba -= 1
    abajo = y
    while not AFUERA[abajo * ANCHO + x]:
        abajo += 1
    mejor = (izquierda, y)
    menor = x - izquierda
    for distancia, casilla in ((derecha - x, (derecha, y)), (y - arriba, (x, arriba)), (abajo - y, (x, abajo))):
        if distancia < menor:
            menor = distancia
            mejor = casilla
    return mejor


def _meta_en_superficie(p):
    """((x, y), clave del texto) según la actividad, o None si no hay nada que señalar."""
    zonas = p.zonas_permitidas
    if zonas and p.zona not in zonas:
        return CENTROS[zonas[0]], zonas[0]
    if p.momento == 'comida' and not p.ya_comio:
        return _mas_cerca(p, _BARRAS), 'barra'
    if p.actividad == 'trabajo' and p.piezas_hoy < PIEZAS_POR_DIA:
        return _mas_cerca(p, _BANCOS), 'banco'
    if p.actividad in ACTIVIDADES_TIENDA and p.alcanza_para_algo:
        return (TENDERA['x'], TENDERA['y']), 'chaza'
    if p.es_noche:
        return CAMA, 'cama'
    return None


def _mas_cerca(p, casillas: list) -> tuple:
    jugador = p.jugador
    mejor = casillas[0]
    menor = 1000000.0
    for casilla in casillas:
        d2 = (casilla[0] + 0.5 - jugador.x) ** 2 + (casilla[1] + 0.5 - jugador.y) ** 2
        if d2 < menor:
            menor = d2
            mejor = casilla
    return mejor


def _punto_del_camino(p, x: int, y: int) -> tuple:
    campo = p.rutas.campo(y * ANCHO + x)
    if campo is None:
        return x, y
    aqui = indice(p.jugador.x, p.jugador.y)
    for _ in range(_ADELANTO):
        siguiente = siguiente_casilla(campo, aqui)
        if siguiente < 0:
            return x, y
        aqui = siguiente
        if campo[aqui] == LLEGO:
            break
    return aqui % ANCHO, aqui // ANCHO


# --- Plan de fuga --------------------------------------------------------------------------

def plan(p) -> list:
    return [
        {'ruta': 'tunel', 'nombre': NOMBRES_RUTA['tunel'], 'pasos': _marcar(PASOS_TUNEL, _hechos_tunel(p))},
        {'ruta': 'malla', 'nombre': NOMBRES_RUTA['malla'], 'pasos': _marcar(PASOS_MALLA, _hechos_malla(p))},
    ]


def _marcar(textos: tuple, hechos: tuple) -> list:
    return [{'texto': texto, 'hecho': bool(hecho)} for texto, hecho in zip(textos, hechos)]


def _guarda(p, id_objeto: str) -> bool:
    return p.bolso.tiene(id_objeto) or p.escondite.tiene(id_objeto)


def _hechos_tunel(p) -> tuple:
    llego = False
    for x, y in p.tunel.cavadas:
        llego = llego or AFUERA[y * ANCHO + x] == 1
    return (
        _guarda(p, 'pala') or llego,
        _guarda(p, 'tapete') or p.tunel.tapado,
        _guarda(p, 'muneco') or p.cama_muneco,
        p.tunel.abierto,
        llego,
        _escapo(p, 'tunel'),
    )


def _hechos_malla(p) -> tuple:
    interior = False
    exterior = False
    for x, y in p.mapa.cortes:
        if _da_afuera(x, y):
            exterior = True
        else:
            interior = True
    fuera_de_noche = p.es_noche and p.jugador.capa != TUNEL and p.zona != 'celda_propia'
    libre = _escapo(p, 'malla')
    return (
        _guarda(p, 'ganzua'),
        _guarda(p, 'cortafrio') or exterior,
        _guarda(p, 'muneco') or p.cama_muneco,
        fuera_de_noche or libre,
        interior or exterior,
        exterior or libre,
    )


def _da_afuera(x: int, y: int) -> bool:
    i = y * ANCHO + x
    return bool(AFUERA[i - 1] or AFUERA[i + 1] or (y > 0 and AFUERA[i - ANCHO]) or (y < ALTO - 1 and AFUERA[i + ANCHO]))


def _escapo(p, ruta: str) -> bool:
    return p.resumen is not None and p.resumen.get('ruta') == ruta
