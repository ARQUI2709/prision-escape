"""Convierte la partida en datos JSON y al revés, desconfiando de todo lo que llega.

Hay dos versiones. La 1 es la de un jugador: sus datos van sueltos. La 2 es la cooperativa: lo de cada jugador va en
la lista 'jugadores', con los mismos campos.
"""
from juego.datos.horario import FIN_DIA, INICIO_DIA
from juego.datos.mapa_patio4 import ALTO, ANCHO, HUECO, JUGADORES_MAXIMOS
from juego.datos.objetos import BOTIN, CASILLAS_ESCONDITE, OBJETOS, PIEZAS_POR_DIA
from juego.datos.textos import CHARLAS, NOMBRE_SOLO, NOMBRES_RUTA
from juego.nucleo import reflectores
from juego.nucleo.azar import Azar
from juego.nucleo.carcel import SEMILLAS_ROSTROS
from juego.nucleo.guardias import ESTADOS
from juego.nucleo.jugador import SUPERFICIE, TUNEL
from juego.nucleo.mapa import LISTA_CONTENEDORES, MALLA
from juego.nucleo.movimiento import indice
from juego.nucleo.presos import repartir
from juego.nucleo.reglas import CASILLAS_POR_COMPANERO, GOLPES_HUECO
from juego.nucleo.revisar import (
    MUCHO, casilla, entero, id_objeto, limpiar_nombre, logico, numero, opcion, posicion, sub, texto, valor_entero,
)
from juego.nucleo.tunel import es_borde, es_roca

VIEJA_TENDERA = 'chela'         # atendía la chaza hasta la 2.2.0; sale en partidas guardadas
SOLITARIA = 1
COOPERATIVA = 2
ESTADOS_JUGADOR = ('jugando', 'calabozo', 'libre')
ESCONDITE_MAXIMO = CASILLAS_ESCONDITE + CASILLAS_POR_COMPANERO * (JUGADORES_MAXIMOS - 1)


# --- Guardar -------------------------------------------------------------------------------

def a_dict(p) -> dict:
    d = {
        'version': SOLITARIA if _es_solitaria(p) else COOPERATIVA,
        'azar': p.azar.estado,
        'rostros': p.carcel.semilla_rostros,
        'dia': p.dia,
        'minuto': p.minuto,
        'charlas': dict(p.charlas),
        'guardias': [guardia.a_dict() for guardia in p.guardias],
        'presos': [preso.a_dict() for preso in p.presos],
        'escondite': [list(una) for una in p.escondite.casillas],
        'tunel': {
            'golpes': p.tunel.golpes, 'tapado': p.tunel.tapado,
            'cavadas': [list(una) for una in p.tunel.cavadas],
        },
        'cortes': [list(corte) for corte in p.mapa.cortes],
        'por_reparar': p.mapa.por_reparar,
        'forzadas': [list(puerta) for puerta in p.mapa.forzadas],
        'esculcados': p.mapa.lista_esculcados(),
        'mazos': {nombre: list(mazo) for nombre, mazo in p.botin.mazos.items()},
        'contenidos': list(p.botin.contenidos),
        'tienda': list(p.botin.tienda),
    }
    if d['version'] == SOLITARIA:
        d.update(_jugador_a_dict(p))
    else:
        d['jugadores'] = []
        for vista in p.presentes:
            datos = _jugador_a_dict(vista)
            datos['puesto'] = vista.yo
            datos['nombre'] = vista.nombre
            d['jugadores'].append(datos)
    return d


def _es_solitaria(p) -> bool:
    """Quien quedó solo tras jugar en grupo puede tener más de lo que cabe en la versión 1."""
    return len(p.presentes) == 1 and p.nombre == NOMBRE_SOLO and len(p.escondite.casillas) <= CASILLAS_ESCONDITE


def _jugador_a_dict(vista) -> dict:
    jugador = vista.jugador
    return {
        'estado': vista.estado,
        'resumen': dict(vista.resumen) if vista.resumen else None,
        'energia': vista.energia,
        'pesos': vista.pesos,
        'piezas_hoy': vista.piezas_hoy,
        'ya_comio': vista.ya_comio,
        'tiempo_en_sitio': vista.tiempo_en_sitio,
        'cama_muneco': vista.cama_muneco,
        'veces_atrapado': vista.veces_atrapado,
        'jugador': {'x': jugador.x, 'y': jugador.y, 'dir': jugador.dir, 'capa': jugador.capa},
        'vigilancia': vista.vigilancia.a_dict(),
        'bolso': [list(una) for una in vista.bolso.casillas],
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
    if not isinstance(d, dict) or d.get('version') not in (SOLITARIA, COOPERATIVA):
        raise ValueError('No es una partida guardada de esta versión')
    datos_de = _sentar_jugadores(p, d) if d['version'] == COOPERATIVA else [d]
    _leer_reloj(p, d)
    _leer_charlas(p, d)
    p.escondite.capacidad = CASILLAS_ESCONDITE if d['version'] == SOLITARIA else ESCONDITE_MAXIMO
    leer_inventario(p.escondite, d, 'escondite')
    _leer_botin(p, d)
    _leer_tunel(p.tunel, sub(d, 'tunel', dict))
    _leer_mapa(p, d)
    for vista, datos in zip(p.presentes, datos_de):
        _leer_jugador(vista, datos)
    cuerpos = [numero(sub(datos, 'jugador', dict), eje, 0, ANCHO) for datos in datos_de for eje in ('x', 'y')]
    p.mapa.poner_puertas(not p.es_noche, *cuerpos)
    for vista, datos in zip(p.presentes, datos_de):
        _ubicar(vista, sub(datos, 'jugador', dict))
    _leer_personal(p, d)
    p.acomodar()
    for vista in p.presentes:
        if vista.estado == 'jugando':
            p.carcel.reflectores = reflectores.posiciones(p.minuto)


def _sentar_jugadores(p, d: dict) -> list:
    """Crea la vista de cada jugador, sin llenarla, y devuelve los datos de cada uno."""
    lista = sub(d, 'jugadores', list)
    if not 1 <= len(lista) <= JUGADORES_MAXIMOS:
        raise ValueError('Jugadores de más o de menos')
    puestos = []
    for datos in lista:
        if not isinstance(datos, dict):
            raise ValueError('Jugador ilegible')
        puesto = entero(datos, 'puesto', 0, JUGADORES_MAXIMOS - 1)
        nombre = texto(datos, 'nombre')
        if limpiar_nombre(nombre, puesto) != nombre:
            raise ValueError('Nombre ilegible')
        if puestos and puesto <= puestos[-1] or not puestos and puesto != 0:
            raise ValueError('Los puestos no cuadran')
        puestos.append(puesto)
        if puesto == 0:
            p.jugador.nombre = nombre
        else:
            p.sentar(puesto, nombre)
    return lista


def _leer_reloj(p, d: dict):
    p.azar.estado = entero(d, 'azar', 1, MUCHO * 3)
    if not Azar.estado_valido(p.azar.estado):
        raise ValueError('Dato fuera de rango: azar')
    if 'rostros' in d:              # las guardadas antes de la 0.3.0 no lo traen: les tocan las caras de Partida(1)
        p.carcel.semilla_rostros = entero(d, 'rostros', 0, SEMILLAS_ROSTROS - 1)
    p.dia = entero(d, 'dia', 1, MUCHO)
    minuto = numero(d, 'minuto', INICIO_DIA, FIN_DIA)
    if minuto >= FIN_DIA:
        raise ValueError('Dato fuera de rango: minuto')
    p.rutina.poner(minuto)


def _leer_jugador(vista, d: dict):
    vista.estado = opcion(d, 'estado', ESTADOS_JUGADOR)
    vista.resumen = leer_resumen(d, vista.estado)
    vista.energia = numero(d, 'energia', 0, 100)
    vista.pesos = entero(d, 'pesos', 0, MUCHO)
    vista.piezas_hoy = entero(d, 'piezas_hoy', 0, PIEZAS_POR_DIA)
    vista.ya_comio = logico(d, 'ya_comio')
    vista.tiempo_en_sitio = numero(d, 'tiempo_en_sitio', 0, MUCHO)
    vista.cama_muneco = logico(d, 'cama_muneco')
    vista.veces_atrapado = entero(d, 'veces_atrapado', 0, MUCHO)
    leer_inventario(vista.bolso, d, 'bolso')
    vigilancia = sub(d, 'vigilancia', dict)
    vista.vigilancia.restaurar({
        'sospecha': numero(vigilancia, 'sospecha', 0, 100),
        'persecucion': logico(vigilancia, 'persecucion'),
        'sin_verlo': numero(vigilancia, 'sin_verlo', 0, 60),
        'ultimo_x': numero(vigilancia, 'ultimo_x', 0, ANCHO - 0.01),
        'ultimo_y': numero(vigilancia, 'ultimo_y', 0, ALTO - 0.01),
    })


def _ubicar(vista, datos: dict):
    x, y = posicion(datos)
    capa = entero(datos, 'capa', SUPERFICIE, TUNEL)
    pisable = vista.tunel.es_cavada(int(x), int(y)) if capa == TUNEL else vista.mapa.esta_libre(x, y)
    if not pisable:
        raise ValueError('El jugador está dentro de un muro')
    vista.jugador.colocar(x, y)
    vista.jugador.dir = entero(datos, 'dir', 0, 3)
    vista.jugador.capa = capa


def leer_resumen(d: dict, estado: str):
    if estado == 'jugando':
        return None
    datos = sub(d, 'resumen', dict)
    if estado == 'calabozo':
        perdidos = [id_objeto(i) for i in sub(datos, 'perdidos', list)]
        return {'motivo': texto(datos, 'motivo'), 'perdidos': perdidos}
    return {
        'ruta': opcion(datos, 'ruta', tuple(NOMBRES_RUTA)),
        'dias': entero(datos, 'dias', 1, MUCHO),
        'atrapado': entero(datos, 'atrapado', 0, MUCHO),
        'puntaje': entero(datos, 'puntaje', 0, MUCHO),
    }


def _leer_charlas(p, d: dict):
    datos = sub(d, 'charlas', dict)
    for quien in datos:
        if quien == VIEJA_TENDERA:
            continue
        if quien not in CHARLAS:
            raise ValueError('Persona desconocida')
        p.charlas[quien] = entero(datos, quien, 0, len(CHARLAS[quien]) - 1)


def leer_inventario(inventario, d: dict, clave: str):
    casillas = sub(d, clave, list)
    if len(casillas) > inventario.capacidad:
        raise ValueError(f'Sobran objetos: {clave}')
    for una in casillas:
        if not isinstance(una, (list, tuple)) or len(una) != 2:
            raise ValueError(f'Casilla ilegible: {clave}')
        maximo = OBJETOS[id_objeto(una[0])]['usos']
        inventario.recibir([una[0], valor_entero(una[1], clave, 1 if maximo else 0, maximo)])


def _leer_botin(p, d: dict):
    mazos = sub(d, 'mazos', dict)
    for nombre in BOTIN:
        p.botin.mazos[nombre] = [id_objeto(i) for i in sub(mazos, nombre, list)]
    p.botin.contenidos = [id_objeto(i) for i in sub(d, 'contenidos', list)]
    if len(p.botin.contenidos) != len(LISTA_CONTENEDORES):
        raise ValueError('Contenedores incompletos')
    p.botin.tienda = leer_tienda(sub(d, 'tienda', list))
    leer_esculcados(p.mapa, sub(d, 'esculcados', list))


def leer_tienda(lista: list) -> list:
    tienda = [id_objeto(i) for i in lista]
    for articulo in tienda:
        if OBJETOS[articulo]['precio'] <= 0:
            raise ValueError('La tienda no vende eso')
    return tienda


def leer_esculcados(mapa, lista: list):
    casillas = [contenedor[0] for contenedor in LISTA_CONTENEDORES]
    for i in lista:
        if i not in casillas:
            raise ValueError('Contenedor desconocido')
        mapa.marcar_esculcado(i)


def _leer_tunel(tunel, datos: dict):
    golpes = entero(datos, 'golpes', 0, GOLPES_HUECO)
    tapado = logico(datos, 'tapado')
    cavadas = [casilla(una) for una in sub(datos, 'cavadas', list)]
    revisar_tunel(golpes, tapado, cavadas)
    tunel.poner(golpes, tapado, cavadas)


def revisar_tunel(golpes: int, tapado: bool, cavadas: list):
    abierto = golpes == GOLPES_HUECO
    if abierto != (HUECO in cavadas) or (cavadas and not abierto) or (tapado and not golpes):
        raise ValueError('El túnel no cuadra')
    for x, y in cavadas:
        if es_borde(x, y) or es_roca(x, y):
            raise ValueError('El túnel pasa por donde no se puede')


def _leer_mapa(p, d: dict):
    mapa = p.mapa
    for una in sub(d, 'cortes', list):
        x, y = casilla(una)
        if not MALLA[indice(x, y)]:
            raise ValueError('Ahí no hay malla')
        mapa.cortar(x, y)
    mapa.por_reparar = logico(d, 'por_reparar')
    puertas = [(x, y) for x, y, _ in mapa.puertas]
    for una in sub(d, 'forzadas', list):
        if casilla(una) not in puertas:
            raise ValueError('Ahí no hay puerta')
        mapa.forzadas.append(casilla(una))


def _leer_personal(p, d: dict):
    guardias = sub(d, 'guardias', list)
    presos = sub(d, 'presos', list)
    if len(guardias) != len(p.guardias) or len(presos) != len(p.presos):
        raise ValueError('Falta gente')
    for guardia, datos in zip(p.guardias, guardias):
        x, y = posicion(datos)
        guardia.restaurar({
            'x': x, 'y': y, 'dir': entero(datos, 'dir', 0, 3), 'angulo': numero(datos, 'angulo', -10, 10),
            'estado': opcion(datos, 'estado', ESTADOS), 'punto': entero(datos, 'punto', 0, MUCHO),
            'pausa': numero(datos, 'pausa', -1, 60), 'frente': numero(datos, 'frente', -10, 10),
            'curiosidad': numero(datos, 'curiosidad', -1, 60), 'reaccion': numero(datos, 'reaccion', -1, 60),
            'en_ronda': logico(datos, 'en_ronda'),
        })
    repartir(p.presos, p.momento, p.azar)
    for preso, datos in zip(p.presos, presos):
        x, y = posicion(datos)
        preso.colocar(x, y)
        preso.dir = entero(datos, 'dir', 0, 3)
