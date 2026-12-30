"""Acciones del jugador: cuáles ofrece el lugar donde está y qué pasa al completarlas.

Una acción es un dict {'id', 'texto', 'x', 'y', 'ilegal', 'bloqueo'}; (x, y) es la casilla afectada.
"""
from juego.datos.mapa_patio4 import ESCONDITE, HUECO, TENDERA
from juego.datos.objetos import OBJETOS, PAGO_PIEZA, PIEZAS_POR_DIA
from juego.datos.textos import ACCIONES, BLOQUEOS, CHARLAS, MENSAJES
from juego.nucleo.jugador import SUPERFICIE, TUNEL
from juego.nucleo.mapa import ZONAS_AJENAS
from juego.nucleo.movimiento import DIR_X, DIR_Y, indice
from juego.nucleo.reglas import (
    ACTIVIDADES_TIENDA, ACTOS_ILEGALES, ALCANCE_HABLAR, ALIVIO_CUOTA, ENERGIA_COMIDA, GASTO_CAVAR, GASTO_CORTAR,
    GASTO_PICAR, GASTO_TRABAJAR, MAXIMO_ACCIONES, ZONAS_PROHIBIDAS,
)
from juego.nucleo.tunel import es_borde, es_roca


def _crear(id_accion: str, x: int, y: int, bloqueo: str = '', ilegal: bool = False) -> dict:
    return {
        'id': id_accion, 'texto': ACCIONES[id_accion][0], 'x': x, 'y': y,
        'ilegal': ilegal or id_accion in ACTOS_ILEGALES, 'bloqueo': BLOQUEOS[bloqueo] if bloqueo else '',
    }


# --- Qué se puede hacer aquí ---------------------------------------------------------------

def listar(p) -> list:
    """Hasta 3 acciones: primero lo que tiene al frente, luego a los lados y luego bajo los pies.

    Las bloqueadas van al final, y nunca hay dos con el mismo id.
    """
    jugador = p.jugador
    x = int(jugador.x)
    y = int(jugador.y)
    candidatas = []
    if jugador.capa == TUNEL:
        _bajo_tierra(p, x, y, jugador.dir, candidatas)
    else:
        for direccion in (jugador.dir, (jugador.dir + 1) % 4, (jugador.dir + 2) % 4, (jugador.dir + 3) % 4):
            _en_casilla(p, x + DIR_X[direccion], y + DIR_Y[direccion], candidatas)
        _en_casilla(p, x, y, candidatas)
        _conversar(p, candidatas)
    return _ordenar(candidatas)


def _ordenar(candidatas: list) -> list:
    elegidas = []
    vistas = []
    for con_bloqueo in (False, True):
        for accion in candidatas:
            if bool(accion['bloqueo']) == con_bloqueo and accion['id'] not in vistas:
                vistas.append(accion['id'])
                elegidas.append(accion)
    return elegidas[:MAXIMO_ACCIONES]


def _en_casilla(p, x: int, y: int, lista: list):
    funcion = _SEGUN_DIBUJO.get(p.mapa.caracter(x, y))
    if funcion:
        funcion(p, x, y, lista)


def _contenedor(p, x: int, y: int, lista: list):
    if (x, y) == ESCONDITE:
        lista.append(_crear('escondite', x, y))
        return
    zona = p.mapa.zona(x, y)
    ilegal = zona in ZONAS_AJENAS or zona in ZONAS_PROHIBIDAS
    lista.append(_crear('esculcar', x, y, 'vacio' if p.mapa.esculcado(x, y) else '', ilegal))


def _cama(p, x: int, y: int, lista: list):
    cx, cy = p.cama
    if x != cx or y not in (cy, cy + 1):
        return
    if p.cama_muneco:
        lista.append(_crear('quitar_muneco', cx, cy, 'bolso_lleno' if p.bolso.lleno else ''))
        return
    bloqueo = ''
    if not p.es_noche:
        bloqueo = 'no_es_noche'
    elif p.persecucion:
        bloqueo = 'buscado'
    elif p.tunel.a_la_vista:
        bloqueo = 'hueco_abierto'
    lista.append(_crear('dormir', cx, cy, bloqueo))
    lista.append(_crear('poner_muneco', cx, cy, '' if p.bolso.tiene('muneco') else 'muneco'))


def _hueco(p, x: int, y: int, lista: list):
    tunel = p.tunel
    if tunel.abierto:
        lista.append(_crear('bajar', x, y))
    elif not tunel.tapado:
        lista.append(_crear('picar', x, y, _falta(p, 'pala', GASTO_PICAR)))
    if tunel.tapado:
        lista.append(_crear('destapar', x, y, 'bolso_lleno' if p.bolso.lleno else ''))
    elif tunel.golpes:
        lista.append(_crear('tapar', x, y, '' if p.bolso.tiene('tapete') else 'tapete'))


def _puerta(p, x: int, y: int, lista: list):
    if not p.mapa.puerta_abierta(x, y):
        lista.append(_crear('ganzua', x, y, _falta(p, 'ganzua', 0)))


def _malla(p, x: int, y: int, lista: list):
    if not p.mapa.malla_cortada(x, y):
        lista.append(_crear('cortar', x, y, _falta(p, 'cortafrio', GASTO_CORTAR) or ('' if p.es_noche else 'torres')))


def _barra(p, x: int, y: int, lista: list):
    bloqueo = ''
    if p.momento != 'comida':
        bloqueo = 'no_hay_comida'
    elif p.ya_comio:
        bloqueo = 'ya_comiste'
    lista.append(_crear('comer', x, y, bloqueo))


def _banco(p, x: int, y: int, lista: list):
    bloqueo = ''
    if p.actividad != 'trabajo':
        bloqueo = 'no_hay_trabajo'
    elif p.piezas_hoy >= PIEZAS_POR_DIA:
        bloqueo = 'cuota'
    elif p.energia < GASTO_TRABAJAR:
        bloqueo = 'cansado'
    lista.append(_crear('trabajar', x, y, bloqueo))


def _chaza(p, x: int, y: int, lista: list):
    abierta = p.actividad in ACTIVIDADES_TIENDA
    lista.append(_crear('comprar', x, y, '' if abierta else 'tienda_cerrada'))


def _falta(p, herramienta: str, gasto: int) -> str:
    if not p.bolso.tiene(herramienta):
        return herramienta
    return 'cansado' if p.energia < gasto else ''


def _conversar(p, lista: list):
    persona = interlocutor(p)
    if persona:
        lista.append(_crear('hablar', int(persona[1]), int(persona[2])))


def interlocutor(p):
    """(id, x, y, nombre, preso) de la persona más cercana con quien hablar, o None."""
    jugador = p.jugador
    elegido = None
    menor = ALCANCE_HABLAR ** 2
    for preso in p.presos:
        d2 = (preso.x - jugador.x) ** 2 + (preso.y - jugador.y) ** 2
        if d2 <= menor:
            menor = d2
            elegido = (preso.id, preso.x, preso.y, preso.nombre, preso)
    if elegido is None and p.actividad in ACTIVIDADES_TIENDA:
        x, y = TENDERA['x'], TENDERA['y']
        if abs(jugador.x - x - 0.5) < 2 and abs(jugador.y - y - 0.5) < ALCANCE_HABLAR:
            elegido = (TENDERA['id'], x, y, TENDERA['nombre'], None)
    return elegido


def _bajo_tierra(p, x: int, y: int, direccion: int, lista: list):
    if p.mapa.zona(x, y) == 'afuera':
        lista.append(_crear('salir', x, y))
    fx = x + DIR_X[direccion]
    fy = y + DIR_Y[direccion]
    if not p.tunel.es_cavada(fx, fy):
        if es_borde(fx, fy):
            bloqueo = 'borde'
        elif es_roca(fx, fy):
            bloqueo = 'roca'
        else:
            bloqueo = _falta(p, 'pala', GASTO_CAVAR)
        lista.append(_crear('cavar', fx, fy, bloqueo))
    if (x, y) == HUECO:
        lista.append(_crear('subir', x, y))


_SEGUN_DIBUJO = {
    'c': _cama, 'C': _cama, 'H': _hueco, '=': _malla, 'f': _barra, 'b': _banco, 'z': _chaza,
    'D': _puerta, 'P': _puerta, 'G': _puerta,
    'k': _contenedor, 'a': _contenedor, 'r': _contenedor, 'q': _contenedor, 'n': _contenedor,
    't': _contenedor, 'e': _contenedor,
}


# --- Qué pasa al completarlas --------------------------------------------------------------

def completar(p, id_accion: str, x: int, y: int):
    _EFECTOS[id_accion](p, x, y)


def ya_la_hizo_otro(p, accion: dict) -> bool:
    """Lo que estaba haciendo ya no hace falta: un compañero terminó primero."""
    x = accion['x']
    y = accion['y']
    if accion['id'] == 'cavar':
        return p.tunel.es_cavada(x, y)
    if accion['id'] == 'picar':
        return p.tunel.abierto or p.tunel.tapado
    if accion['id'] == 'cortar':
        return p.mapa.malla_cortada(x, y)
    if accion['id'] == 'ganzua':
        return p.mapa.puerta_abierta(x, y)
    return accion['id'] == 'esculcar' and p.mapa.esculcado(x, y)


def _esculcar(p, x: int, y: int):
    i = indice(x, y)
    id_objeto = p.botin.contenido(i)
    if not id_objeto or p.mapa.esculcado(x, y):
        return
    nombre = OBJETOS[id_objeto]['nombre']
    if not p.bolso.agregar(id_objeto):
        p.rechazar(MENSAJES['no_cabe'].format(nombre))
        return
    p.mapa.marcar_esculcado(i)
    p.avisar(MENSAJES['encontraste'].format(nombre), 'recoger')


def _abrir_escondite(p, x: int, y: int):
    p.emitir('abrir', 'escondite')


def _abrir_tienda(p, x: int, y: int):
    p.emitir('abrir', 'tienda')


def _dormir(p, x: int, y: int):
    p.sonar('dormir')
    p.dormir()


def _poner_muneco(p, x: int, y: int):
    p.bolso.quitar('muneco')
    p.cama_muneco = True
    p.avisar(MENSAJES['muneco'], 'recoger')
    p.emitir('guardar', None)


def _quitar_muneco(p, x: int, y: int):
    p.bolso.agregar('muneco')
    p.cama_muneco = False
    p.sonar('recoger')
    p.emitir('guardar', None)


def _comer(p, x: int, y: int):
    p.ya_comio = True
    p.cansar(-ENERGIA_COMIDA)
    p.avisar(MENSAJES['comiste'], 'comer')


def _trabajar(p, x: int, y: int):
    p.piezas_hoy += 1
    p.pesos += PAGO_PIEZA
    p.cansar(GASTO_TRABAJAR)
    p.avisar(MENSAJES['pago'].format(p.piezas_hoy, PIEZAS_POR_DIA, PAGO_PIEZA), 'moneda')
    if p.piezas_hoy == PIEZAS_POR_DIA:
        p.vigilancia.sumar(-ALIVIO_CUOTA)
        p.avisar(MENSAJES['cuota'])


def _hablar(p, x: int, y: int):
    persona = interlocutor(p)
    if persona is None:
        return
    id_persona, _, _, nombre, preso = persona
    frases = CHARLAS[id_persona]
    turno = p.charlas.get(id_persona, 0)
    p.charlas[id_persona] = (turno + 1) % len(frases)
    if preso:
        preso.atender(p.jugador)
    p.emitir('dialogo', (nombre, frases[turno]))


def _ganzua(p, x: int, y: int):
    p.mapa.forzar_puerta(x, y)
    p.sonar('puerta')
    _gastar_herramienta(p, 'ganzua')


def _cortar(p, x: int, y: int):
    p.mapa.cortar(x, y)
    p.cansar(GASTO_CORTAR)
    p.sonar('cortar')
    _gastar_herramienta(p, 'cortafrio')
    p.emitir('guardar', None)


def _picar(p, x: int, y: int):
    p.tunel.golpear()
    p.cansar(GASTO_PICAR)
    _gastar_herramienta(p, 'pala')
    if p.tunel.abierto:
        p.avisar(MENSAJES['hueco_listo'], 'cavar')
    elif p.tunel.golpes == 1 and not (p.bolso.tiene('tapete') or p.escondite.tiene('tapete')):
        p.avisar(MENSAJES['sin_tapete'])
    p.emitir('guardar', None)


def _tapar(p, x: int, y: int):
    p.bolso.quitar('tapete')
    p.tunel.tapado = True
    p.avisar(MENSAJES['tapado'], 'recoger')
    p.emitir('guardar', None)


def _destapar(p, x: int, y: int):
    p.bolso.agregar('tapete')
    p.tunel.tapado = False
    p.sonar('recoger')


def _bajar(p, x: int, y: int):
    p.jugador.capa = TUNEL
    p.jugador.colocar(HUECO[0] + 0.5, HUECO[1] + 0.5)
    p.sonar('puerta')


def _subir(p, x: int, y: int):
    p.jugador.capa = SUPERFICIE
    p.jugador.colocar(HUECO[0] + 0.5, HUECO[1] + 0.5)
    p.sonar('puerta')
    p.emitir('guardar', None)


def _cavar(p, x: int, y: int):
    p.tunel.cavar(x, y)
    p.cansar(GASTO_CAVAR)
    _gastar_herramienta(p, 'pala')
    if p.mapa.zona(x, y) == 'afuera':
        p.avisar(MENSAJES['luz'])
    p.emitir('guardar', None)


def _salir(p, x: int, y: int):
    p.liberar('tunel')


def _gastar_herramienta(p, id_objeto: str):
    if p.bolso.gastar_uso(id_objeto):
        p.avisar(MENSAJES['se_gasto'].format(OBJETOS[id_objeto]['nombre']))


_EFECTOS = {
    'esculcar': _esculcar, 'escondite': _abrir_escondite, 'dormir': _dormir, 'poner_muneco': _poner_muneco,
    'quitar_muneco': _quitar_muneco, 'comer': _comer, 'trabajar': _trabajar, 'hablar': _hablar,
    'comprar': _abrir_tienda, 'ganzua': _ganzua, 'cortar': _cortar, 'picar': _picar, 'tapar': _tapar,
    'destapar': _destapar, 'bajar': _bajar, 'subir': _subir, 'cavar': _cavar, 'salir': _salir,
}
