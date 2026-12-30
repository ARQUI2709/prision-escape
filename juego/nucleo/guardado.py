"""Convierte la partida en datos JSON y al revés, desconfiando de todo lo que llega."""
from math import isfinite

from juego.datos.horario import FIN_DIA, INICIO_DIA
from juego.datos.mapa_patio4 import ALTO, ANCHO, HUECO
from juego.datos.objetos import BOTIN, OBJETOS, PIEZAS_POR_DIA
from juego.datos.textos import CHARLAS, NOMBRES_RUTA
from juego.nucleo import reflectores
from juego.nucleo.azar import Azar
from juego.nucleo.guardias import ESTADOS
from juego.nucleo.jugador import SUPERFICIE, TUNEL
from juego.nucleo.mapa import LISTA_CONTENEDORES, MALLA, MUROS, dentro
from juego.nucleo.movimiento import indice
from juego.nucleo.presos import repartir
from juego.nucleo.reglas import GOLPES_HUECO
from juego.nucleo.tunel import es_borde, es_roca

VERSION = 1
MUCHO = 1000000000


# --- Guardar -------------------------------------------------------------------------------

def a_dict(p) -> dict:
    jugador = p.jugador
    return {
        'version': VERSION,
        'azar': p.azar.estado,
        'estado': p.estado,
        'resumen': dict(p.resumen) if p.resumen else None,
        'dia': p.dia,
        'minuto': p.minuto,
        'energia': p.energia,
        'pesos': p.pesos,
        'piezas_hoy': p.piezas_hoy,
        'ya_comio': p.ya_comio,
        'tiempo_en_sitio': p.tiempo_en_sitio,
        'cama_muneco': p.cama_muneco,
        'veces_atrapado': p.veces_atrapado,
        'charlas': dict(p.charlas),
        'jugador': {'x': jugador.x, 'y': jugador.y, 'dir': jugador.dir, 'capa': jugador.capa},
        'vigilancia': p.vigilancia.a_dict(),
        'guardias': [guardia.a_dict() for guardia in p.guardias],
        'presos': [preso.a_dict() for preso in p.presos],
        'bolso': [list(casilla) for casilla in p.bolso.casillas],
        'escondite': [list(casilla) for casilla in p.escondite.casillas],
        'tunel': {
            'golpes': p.tunel.golpes, 'tapado': p.tunel.tapado,
            'cavadas': [list(casilla) for casilla in p.tunel.cavadas],
        },
        'cortes': [list(corte) for corte in p.mapa.cortes],
        'por_reparar': p.mapa.por_reparar,
        'forzadas': [list(puerta) for puerta in p.mapa.forzadas],
        'esculcados': p.mapa.lista_esculcados(),
        'mazos': {nombre: list(mazo) for nombre, mazo in p.botin.mazos.items()},
        'contenidos': list(p.botin.contenidos),
        'tienda': list(p.botin.tienda),
    }


# --- Cargar --------------------------------------------------------------------------------

def cargar(p, d):
    """Llena la partida recién creada `p` con los datos `d`. ValueError si algo no cuadra."""
    try:
        _cargar(p, d)
    except ValueError:
        raise
    except Exception as error:      # datos con una forma que ninguna revisión previó
        raise ValueError(f'Partida guardada ilegible: {error}')
    return p


def _cargar(p, d):
    if not isinstance(d, dict) or d.get('version') != VERSION:
        raise ValueError('No es una partida guardada de esta versión')
    p.azar.estado = _entero(d, 'azar', 1, MUCHO * 3)
    if not Azar.estado_valido(p.azar.estado):
        raise ValueError('Dato fuera de rango: azar')
    p.estado = _opcion(d, 'estado', ('jugando', 'calabozo', 'libre'))
    p.dia = _entero(d, 'dia', 1, MUCHO)
    p.energia = _numero(d, 'energia', 0, 100)
    p.pesos = _entero(d, 'pesos', 0, MUCHO)
    p.piezas_hoy = _entero(d, 'piezas_hoy', 0, PIEZAS_POR_DIA)
    p.ya_comio = _logico(d, 'ya_comio')
    p.tiempo_en_sitio = _numero(d, 'tiempo_en_sitio', 0, MUCHO)
    p.cama_muneco = _logico(d, 'cama_muneco')
    p.veces_atrapado = _entero(d, 'veces_atrapado', 0, MUCHO)
    p.resumen = _leer_resumen(d, p.estado)
    minuto = _numero(d, 'minuto', INICIO_DIA, FIN_DIA)
    if minuto >= FIN_DIA:
        raise ValueError('Dato fuera de rango: minuto')
    p.rutina.poner(minuto)
    _leer_charlas(p, d)
    _leer_inventario(p.bolso, d, 'bolso')
    _leer_inventario(p.escondite, d, 'escondite')
    _leer_botin(p, d)
    _leer_tunel(p.tunel, _sub(d, 'tunel', dict))
    _leer_mapa_y_jugador(p, d)
    _leer_personal(p, d)
    if p.estado == 'jugando':
        p.reflectores = reflectores.posiciones(minuto)


def _leer_resumen(d: dict, estado: str):
    if estado == 'jugando':
        return None
    datos = _sub(d, 'resumen', dict)
    if estado == 'calabozo':
        perdidos = [_id_objeto(i) for i in _sub(datos, 'perdidos', list)]
        return {'motivo': _texto(datos, 'motivo'), 'perdidos': perdidos}
    return {
        'ruta': _opcion(datos, 'ruta', tuple(NOMBRES_RUTA)),
        'dias': _entero(datos, 'dias', 1, MUCHO),
        'atrapado': _entero(datos, 'atrapado', 0, MUCHO),
        'puntaje': _entero(datos, 'puntaje', 0, MUCHO),
    }


def _leer_charlas(p, d: dict):
    datos = _sub(d, 'charlas', dict)
    for quien in datos:
        if quien not in CHARLAS:
            raise ValueError('Persona desconocida')
        p.charlas[quien] = _entero(datos, quien, 0, len(CHARLAS[quien]) - 1)


def _leer_inventario(inventario, d: dict, clave: str):
    casillas = _sub(d, clave, list)
    if len(casillas) > inventario.capacidad:
        raise ValueError(f'Sobran objetos: {clave}')
    for casilla in casillas:
        if not isinstance(casilla, (list, tuple)) or len(casilla) != 2:
            raise ValueError(f'Casilla ilegible: {clave}')
        maximo = OBJETOS[_id_objeto(casilla[0])]['usos']
        usos = _valor_entero(casilla[1], clave, 1 if maximo else 0, maximo)
        inventario.recibir([casilla[0], usos])


def _leer_botin(p, d: dict):
    mazos = _sub(d, 'mazos', dict)
    for nombre in BOTIN:
        p.botin.mazos[nombre] = [_id_objeto(i) for i in _sub(mazos, nombre, list)]
    p.botin.contenidos = [_id_objeto(i) for i in _sub(d, 'contenidos', list)]
    if len(p.botin.contenidos) != len(LISTA_CONTENEDORES):
        raise ValueError('Contenedores incompletos')
    p.botin.tienda = [_id_objeto(i) for i in _sub(d, 'tienda', list)]
    for id_objeto in p.botin.tienda:
        if OBJETOS[id_objeto]['precio'] <= 0:
            raise ValueError('La tienda no vende eso')
    casillas = [contenedor[0] for contenedor in LISTA_CONTENEDORES]
    for i in _sub(d, 'esculcados', list):
        if i not in casillas:
            raise ValueError('Contenedor desconocido')
        p.mapa.marcar_esculcado(i)


def _leer_tunel(tunel, datos: dict):
    golpes = _entero(datos, 'golpes', 0, GOLPES_HUECO)
    tapado = _logico(datos, 'tapado')
    cavadas = [_casilla(casilla) for casilla in _sub(datos, 'cavadas', list)]
    abierto = golpes == GOLPES_HUECO
    if abierto != (HUECO in cavadas) or (cavadas and not abierto) or (tapado and not golpes):
        raise ValueError('El túnel no cuadra')
    for x, y in cavadas:
        if es_borde(x, y) or es_roca(x, y):
            raise ValueError('El túnel pasa por donde no se puede')
        tunel.cavar(x, y)
    tunel.golpes = golpes
    tunel.tapado = tapado


def _leer_mapa_y_jugador(p, d: dict):
    mapa = p.mapa
    for casilla in _sub(d, 'cortes', list):
        x, y = _casilla(casilla)
        if not MALLA[indice(x, y)]:
            raise ValueError('Ahí no hay malla')
        mapa.cortar(x, y)
    mapa.por_reparar = _logico(d, 'por_reparar')
    puertas = [(x, y) for x, y, _ in mapa.puertas]
    for casilla in _sub(d, 'forzadas', list):
        if _casilla(casilla) not in puertas:
            raise ValueError('Ahí no hay puerta')
        mapa.forzadas.append(_casilla(casilla))
    datos = _sub(d, 'jugador', dict)
    x, y = _posicion(datos)
    mapa.poner_puertas(not p.es_noche, x, y)
    capa = _entero(datos, 'capa', SUPERFICIE, TUNEL)
    pisable = p.tunel.es_cavada(int(x), int(y)) if capa == TUNEL else mapa.esta_libre(x, y)
    if not pisable:
        raise ValueError('El jugador está dentro de un muro')
    p.jugador.colocar(x, y)
    p.jugador.dir = _entero(datos, 'dir', 0, 3)
    p.jugador.capa = capa


def _leer_personal(p, d: dict):
    vigilancia = _sub(d, 'vigilancia', dict)
    p.vigilancia.restaurar({
        'sospecha': _numero(vigilancia, 'sospecha', 0, 100),
        'persecucion': _logico(vigilancia, 'persecucion'),
        'sin_verlo': _numero(vigilancia, 'sin_verlo', 0, 60),
        'ultimo_x': _numero(vigilancia, 'ultimo_x', 0, ANCHO - 0.01),
        'ultimo_y': _numero(vigilancia, 'ultimo_y', 0, ALTO - 0.01),
    })
    guardias = _sub(d, 'guardias', list)
    presos = _sub(d, 'presos', list)
    if len(guardias) != len(p.guardias) or len(presos) != len(p.presos):
        raise ValueError('Falta gente')
    for guardia, datos in zip(p.guardias, guardias):
        x, y = _posicion(datos)
        guardia.restaurar({
            'x': x, 'y': y, 'dir': _entero(datos, 'dir', 0, 3), 'angulo': _numero(datos, 'angulo', -10, 10),
            'estado': _opcion(datos, 'estado', ESTADOS), 'punto': _entero(datos, 'punto', 0, MUCHO),
            'pausa': _numero(datos, 'pausa', -1, 60), 'frente': _numero(datos, 'frente', -10, 10),
            'curiosidad': _numero(datos, 'curiosidad', -1, 60), 'reaccion': _numero(datos, 'reaccion', -1, 60),
            'en_ronda': _logico(datos, 'en_ronda'),
        })
    repartir(p.presos, p.momento, p.azar)
    for preso, datos in zip(p.presos, presos):
        x, y = _posicion(datos)
        preso.colocar(x, y)
        preso.dir = _entero(datos, 'dir', 0, 3)


# --- Revisiones pequeñas -------------------------------------------------------------------

def _sub(d: dict, clave: str, tipo):
    valor = d.get(clave)
    if not isinstance(valor, tipo):
        raise ValueError(f'Falta o no sirve: {clave}')
    return valor


def _numero(d: dict, clave: str, minimo: float, maximo: float) -> float:
    valor = d.get(clave)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f'No es un número: {clave}')
    if not (isfinite(valor) and minimo <= valor <= maximo):
        raise ValueError(f'Dato fuera de rango: {clave}')
    return float(valor)


def _entero(d: dict, clave: str, minimo: int, maximo: int) -> int:
    return _valor_entero(d.get(clave), clave, minimo, maximo)


def _valor_entero(valor, clave: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f'No es un entero: {clave}')
    if not minimo <= valor <= maximo:
        raise ValueError(f'Dato fuera de rango: {clave}')
    return valor


def _logico(d: dict, clave: str) -> bool:
    valor = d.get(clave)
    if not isinstance(valor, bool):
        raise ValueError(f'Debe ser verdadero o falso: {clave}')
    return valor


def _texto(d: dict, clave: str) -> str:
    return _sub(d, clave, str)


def _opcion(d: dict, clave: str, opciones: tuple) -> str:
    valor = d.get(clave)
    if not isinstance(valor, str) or valor not in opciones:
        raise ValueError(f'Valor desconocido: {clave}')
    return valor


def _id_objeto(valor) -> str:
    if not isinstance(valor, str) or valor not in OBJETOS:
        raise ValueError('Objeto desconocido')
    return valor


def _casilla(valor) -> tuple:
    if not isinstance(valor, (list, tuple)) or len(valor) != 2:
        raise ValueError('Casilla ilegible')
    x = _valor_entero(valor[0], 'x', 0, ANCHO - 1)
    y = _valor_entero(valor[1], 'y', 0, ALTO - 1)
    return x, y


def _posicion(datos) -> tuple:
    """(x, y) con decimales, fuera de los muros."""
    if not isinstance(datos, dict):
        raise ValueError('Persona ilegible')
    x = _numero(datos, 'x', 1, ANCHO - 1)
    y = _numero(datos, 'y', 1, ALTO - 1)
    if not dentro(x, y) or MUROS[indice(x, y)]:
        raise ValueError('Alguien está dentro de un muro')
    return x, y
