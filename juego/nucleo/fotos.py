"""Fotos: el estado de la partida en pocos números, para los teléfonos invitados.

El Fotografo las arma en el anfitrión; leer() las revisa en el invitado, sin fiarse de nada. Una foto ligera lleva lo
que cambia seguido y las novedades de hace un momento; la completa, todo. Son diccionarios de tipos JSON:

  v versión del formato · n número de la foto · c 1 si es completa · yo puesto de quien la recibe
  d día · m minuto × 100 · q cuántos pedidos suyos se han atendido
  j jugadores: puesto, x, y, señas, acción      g guardias: x, y, señas, ángulo      p presos: x, y, señas
  y lo mío: energía × 10, sospecha × 10, señas, pesos, piezas de hoy, veces atrapado
  k joystick con el que me tiene caminando, × 100 · t segundos × 1000 que lleva andando el anfitrión
  a acción en curso: id, progreso × 100, x, y, ilegal (vacía si no hay)
  e eventos: número del primero, número del primero que no había ido en otra foto y los eventos [tipo, dato]
  Secciones, solo si cambiaron: bo bolso · es escondite · tu túnel · pu puertas · co cortes · ec esculcados
  · ti tienda · ro semilla de los rostros · no nombres · re resumen

Las posiciones van en centésimas de casilla, cortadas y no redondeadas: así nadie cambia de casilla.
Las señas juntan varios datos pequeños en un número, por bits.
"""
from juego.datos.horario import FIN_DIA, HORARIO, INICIO_DIA
from juego.datos.mapa_patio4 import ALTO, ANCHO, GUARDIAS, JUGADORES_MAXIMOS, PRESOS
from juego.datos.objetos import CASILLAS_BOLSO, OBJETOS, PIEZAS_POR_DIA
from juego.datos.textos import ACCIONES
from juego.nucleo.carcel import SEMILLAS_ROSTROS
from juego.nucleo.guardado import ESCONDITE_MAXIMO, ESTADOS_JUGADOR, leer_resumen, leer_tienda, revisar_tunel
from juego.nucleo.guardias import ESTADOS
from juego.nucleo.mapa import LISTA_CONTENEDORES, LISTA_PUERTAS, MALLA
from juego.nucleo.reglas import GOLPES_HUECO, SEGUNDOS_EN_SITIO
from juego.nucleo.revisar import MUCHO, entero, limpiar_nombre, sub, valor_entero

VERSION = 1
FOTOS_REPETIDAS = 12            # en cuántas ligeras seguidas va cada novedad (1 s): perder unas cuantas no importa
EVENTOS_POR_FOTO = 10
EVENTOS_GUARDADOS = 40          # para la siguiente foto completa
SEGUNDOS_SIN_FOTOS = 3.0        # tras un corte así de largo, lo que pasó entretanto ya no es noticia
LARGO_TEXTO = 300

# Ordenados: MicroPython no conserva el orden de los diccionarios, y así un número significa lo mismo en los dos teléfonos
IDS_OBJETO = sorted(OBJETOS)
IDS_ACCION = sorted(ACCIONES)
IDS_ACTIVIDAD = [fila[1] for fila in HORARIO]
SONIDOS = (
    'recoger', 'error', 'campana', 'alerta', 'cavar', 'cortar', 'fabricar', 'moneda', 'comer', 'puerta', 'atrapado',
    'victoria', 'dormir',
)

_POR_JUGADOR = 5
_POR_GUARDIA = 4
_POR_PRESO = 3
_X_MAXIMA = (ANCHO - 1) * 100 - 1
_Y_MAXIMA = (ALTO - 1) * 100 - 1
_CASILLAS = ANCHO * ALTO
_CONTENEDORES = [contenedor[0] for contenedor in LISTA_CONTENEDORES]


# --- Tomar (anfitrión) ---------------------------------------------------------------------

class Fotografo:
    """Arma las fotos de un jugador y recuerda qué novedades ha mandado y cuántas veces."""

    def __init__(self, vista):
        self.vista = vista
        self._numero = 0
        self._secciones = {}        # último valor de cada una
        self._faltan = {}           # en cuántas ligeras más debe ir
        self._eventos = []          # [evento, veces en ligeras, veces en completas]
        self._primero = 0           # número del primer evento de la lista
        self._sin_mandar = 0        # número del primero que no ha ido en ninguna foto
        self._ultima = None         # cuándo tomó la anterior, en segundos de la cárcel

    def tomar(self, completa: bool) -> dict:
        vista = self.vista
        self._numero += 1
        ahora = vista.carcel.segundos
        if self._ultima is not None and ahora - self._ultima > SEGUNDOS_SIN_FOTOS:
            vista.tomar_eventos()
        self._ultima = ahora
        foto = {
            'v': VERSION, 'n': self._numero, 'c': 1 if completa else 0, 'yo': vista.yo, 'd': vista.dia,
            'm': int(vista.minuto * 100), 'q': vista.pedidos_atendidos, 'j': _ver_jugadores(vista),
            'g': _ver_guardias(vista), 'p': _ver_presos(vista), 'y': _ver_mio(vista), 'a': _ver_accion(vista),
            'k': [round(vista.mando[0] * 100), round(vista.mando[1] * 100)], 't': int(ahora * 1000),
        }
        self._poner_secciones(foto, completa)
        self._poner_eventos(foto, completa)
        return foto

    def _poner_secciones(self, foto: dict, completa: bool):
        for clave, ver in _SECCIONES:
            valor = ver(self.vista)
            if clave not in self._secciones or self._secciones[clave] != valor:
                self._secciones[clave] = valor
                self._faltan[clave] = FOTOS_REPETIDAS
            if completa or self._faltan[clave] > 0:
                foto[clave] = valor
            if not completa and self._faltan[clave] > 0:
                self._faltan[clave] -= 1

    def _poner_eventos(self, foto: dict, completa: bool):
        for tipo, dato in self.vista.tomar_eventos():
            if tipo != 'guardar':       # guardar es cosa del anfitrión
                self._eventos.append([[tipo, list(dato) if isinstance(dato, tuple) else dato], 0, 0])
        self._olvidar_eventos()
        veces = 2 if completa else 1
        numero = self._primero
        van = []
        for evento in self._eventos:
            if completa or (evento[1] < FOTOS_REPETIDAS and len(van) < EVENTOS_POR_FOTO):
                van.append(evento[0])
                evento[veces] += 1
            elif not van:
                numero += 1
        if van:
            foto['e'] = [numero, max(numero, self._sin_mandar)] + van
            self._sin_mandar = max(self._sin_mandar, numero + len(van))

    def _olvidar_eventos(self):
        eventos = self._eventos
        while eventos and (len(eventos) > EVENTOS_GUARDADOS
                           or (eventos[0][1] >= FOTOS_REPETIDAS and eventos[0][2] > 0)):
            eventos.pop(0)
            self._primero += 1


def _ver_jugadores(vista) -> list:
    lista = []
    for jugador in vista.carcel.jugadores:
        lista.append(jugador.i)
        lista.append(int(jugador.x * 100))
        lista.append(int(jugador.y * 100))
        lista.append(jugador.dir | jugador.moviendo << 2 | jugador.capa << 3 | jugador.durmiendo << 4
                     | jugador.muneco << 5 | ESTADOS_JUGADOR.index(jugador.estado) << 6)
        lista.append(IDS_ACCION.index(jugador.accion) if jugador.accion else -1)
    return lista


def _ver_guardias(vista) -> list:
    lista = []
    for guardia in vista.guardias:
        lista.append(int(guardia.x * 100))
        lista.append(int(guardia.y * 100))
        lista.append(guardia.dir | guardia.moviendo << 2 | ESTADOS.index(guardia.estado) << 3)
        lista.append(int(guardia.angulo * 100))
    return lista


def _ver_presos(vista) -> list:
    lista = []
    for preso in vista.presos:
        lista.append(int(preso.x * 100))
        lista.append(int(preso.y * 100))
        lista.append(preso.dir | preso.moviendo << 2)
    return lista


def _ver_mio(vista) -> list:
    # Se redondea hacia abajo: con 4.99 de energía no se puede cavar y el invitado no debe ver 5
    cumplio = vista.tiempo_en_sitio >= SEGUNDOS_EN_SITIO
    return [
        int(vista.energia * 10), int(vista.sospecha * 10),
        vista.visto | vista.persecucion << 1 | vista.ya_comio << 2 | cumplio << 3,
        vista.pesos, vista.piezas_hoy, vista.veces_atrapado,
    ]


def _ver_accion(vista) -> list:
    accion = vista.accion_en_curso
    if not accion:
        return []
    return [IDS_ACCION.index(accion['id']), int(accion['progreso'] * 100), accion['x'], accion['y'], int(accion['ilegal'])]


def _ver_casillas(inventario) -> list:
    lista = []
    for id_objeto, usos in inventario.casillas:
        lista.append(IDS_OBJETO.index(id_objeto))
        lista.append(usos)
    return lista


def _ver_tunel(vista) -> list:
    tunel = vista.tunel
    return [tunel.golpes, int(tunel.tapado)] + [y * ANCHO + x for x, y in tunel.cavadas]


_SECCIONES = (
    ('bo', lambda vista: _ver_casillas(vista.bolso)),
    ('es', lambda vista: [vista.escondite.capacidad] + _ver_casillas(vista.escondite)),
    ('tu', _ver_tunel),
    ('pu', lambda vista: vista.mapa.abiertas),
    ('co', lambda vista: [y * ANCHO + x for x, y in vista.mapa.cortes]),
    ('ec', lambda vista: vista.mapa.lista_esculcados()),
    ('ti', lambda vista: [IDS_OBJETO.index(id_objeto) for id_objeto in vista.botin.tienda]),
    ('ro', lambda vista: vista.carcel.semilla_rostros),
    ('no', lambda vista: [jugador.nombre for jugador in vista.carcel.jugadores]),
    ('re', lambda vista: vista.resumen),
)


# --- Leer (invitado) -----------------------------------------------------------------------

def leer(foto) -> dict:
    """La foto revisada y desempacada, con nombres completos. ValueError si no es una foto válida."""
    try:
        return _leer(foto)
    except ValueError:
        raise
    except Exception as error:      # datos con una forma que ninguna revisión previó
        raise ValueError(f'Foto ilegible: {error}')


def _leer(foto) -> dict:
    if not isinstance(foto, dict) or foto.get('v') != VERSION:
        raise ValueError('No es una foto de esta versión')
    datos = {
        'numero': entero(foto, 'n', 1, MUCHO),
        'completa': entero(foto, 'c', 0, 1) == 1,
        'yo': entero(foto, 'yo', 0, JUGADORES_MAXIMOS - 1),
        'dia': entero(foto, 'd', 1, MUCHO),
        'minuto': entero(foto, 'm', INICIO_DIA * 100, FIN_DIA * 100 - 1) / 100,
        'atendidos': entero(foto, 'q', 0, MUCHO),
        'jugadores': _leer_jugadores(sub(foto, 'j', list)),
        'guardias': _leer_guardias(sub(foto, 'g', list)),
        'presos': _leer_presos(sub(foto, 'p', list)),
        'accion': _leer_accion(sub(foto, 'a', list)),
        'mando': _leer_mando(sub(foto, 'k', list)),
        'segundos': entero(foto, 't', 0, MUCHO) / 1000,
    }
    _leer_mio(datos, sub(foto, 'y', list))
    _leer_eventos(datos, foto.get('e'))
    mio = [jugador for jugador in datos['jugadores'] if jugador['i'] == datos['yo']]
    if not mio:
        raise ValueError('No estoy en la foto')
    datos['mio'] = mio[0]
    for clave, (nombre, funcion) in _LECTORES.items():
        if clave in foto or datos['completa']:
            datos[nombre] = funcion(foto, datos)
    return datos


def _tramos(lista: list, largo: int, cuantos: int) -> list:
    """Parte una lista plana en `cuantos` grupos de `largo` números."""
    if len(lista) != largo * cuantos:
        raise ValueError('Lista incompleta')
    return [lista[n:n + largo] for n in range(0, len(lista), largo)]


def _leer_persona(tramo: list) -> dict:
    x = valor_entero(tramo[0], 'x', 100, _X_MAXIMA)
    y = valor_entero(tramo[1], 'y', 100, _Y_MAXIMA)
    senas = valor_entero(tramo[2], 'señas', 0, 255)
    return {'x': x / 100, 'y': y / 100, 'dir': senas & 3, 'moviendo': senas & 4 != 0, 'senas': senas}


def _leer_jugadores(lista: list) -> list:
    cuantos = len(lista) // _POR_JUGADOR
    if not 1 <= cuantos <= JUGADORES_MAXIMOS:
        raise ValueError('Jugadores de más o de menos')
    jugadores = []
    anterior = -1
    for tramo in _tramos(lista, _POR_JUGADOR, cuantos):
        jugador = _leer_persona(tramo[1:])
        senas = jugador['senas']
        jugador['i'] = anterior = valor_entero(tramo[0], 'puesto', anterior + 1, JUGADORES_MAXIMOS - 1)
        jugador['capa'] = senas >> 3 & 1
        jugador['durmiendo'] = senas & 16 != 0
        jugador['muneco'] = senas & 32 != 0
        jugador['estado'] = _de_lista(ESTADOS_JUGADOR, senas >> 6)
        accion = valor_entero(tramo[4], 'acción', -1, len(IDS_ACCION) - 1)
        jugador['accion'] = IDS_ACCION[accion] if accion >= 0 else ''
        jugadores.append(jugador)
    return jugadores


def _leer_guardias(lista: list) -> list:
    guardias = []
    for tramo in _tramos(lista, _POR_GUARDIA, len(GUARDIAS)):
        guardia = _leer_persona(tramo)
        guardia['estado'] = _de_lista(ESTADOS, guardia['senas'] >> 3)
        guardia['angulo'] = valor_entero(tramo[3], 'ángulo', -1000, 1000) / 100
        guardias.append(guardia)
    return guardias


def _leer_presos(lista: list) -> list:
    return [_leer_persona(tramo) for tramo in _tramos(lista, _POR_PRESO, len(PRESOS))]


def _leer_mio(datos: dict, lista: list):
    if len(lista) != 6:
        raise ValueError('Lista incompleta')
    senas = valor_entero(lista[2], 'señas', 0, 15)
    datos['energia'] = valor_entero(lista[0], 'energía', 0, 1000) / 10
    datos['sospecha'] = valor_entero(lista[1], 'sospecha', 0, 1000) / 10
    datos['visto'] = senas & 1 != 0
    datos['persecucion'] = senas & 2 != 0
    datos['ya_comio'] = senas & 4 != 0
    datos['cumplio'] = senas & 8 != 0
    datos['pesos'] = valor_entero(lista[3], 'pesos', 0, MUCHO)
    datos['piezas_hoy'] = valor_entero(lista[4], 'piezas', 0, PIEZAS_POR_DIA)
    datos['veces_atrapado'] = valor_entero(lista[5], 'atrapado', 0, MUCHO)


def _leer_accion(lista: list):
    if not lista:
        return None
    if len(lista) != 5:
        raise ValueError('Lista incompleta')
    return {
        'id': _de_lista(IDS_ACCION, lista[0]), 'progreso': valor_entero(lista[1], 'progreso', 0, 100) / 100,
        'x': valor_entero(lista[2], 'x', 0, ANCHO - 1), 'y': valor_entero(lista[3], 'y', 0, ALTO - 1),
        'ilegal': valor_entero(lista[4], 'ilegal', 0, 1) == 1,
    }


def _leer_mando(lista: list) -> tuple:
    if len(lista) != 2:
        raise ValueError('Lista incompleta')
    return valor_entero(lista[0], 'mx', -100, 100), valor_entero(lista[1], 'my', -100, 100)


def _leer_eventos(datos: dict, lista):
    datos['primer_evento'] = datos['eventos_nuevos'] = 0
    datos['eventos'] = []
    if lista is None:
        return
    if not isinstance(lista, list) or not 3 <= len(lista) <= EVENTOS_GUARDADOS + 2:
        raise ValueError('Eventos ilegibles')
    datos['primer_evento'] = valor_entero(lista[0], 'primer evento', 0, MUCHO)
    datos['eventos_nuevos'] = valor_entero(lista[1], 'eventos nuevos', 0, MUCHO)
    datos['eventos'] = [_leer_evento(evento) for evento in lista[2:]]


def _leer_evento(evento) -> tuple:
    if not isinstance(evento, list) or len(evento) != 2 or not isinstance(evento[0], str):
        raise ValueError('Evento ilegible')
    tipo, dato = evento
    if tipo == 'mensaje':
        return tipo, _texto_corto(dato)
    if tipo == 'dialogo':
        if not isinstance(dato, list) or len(dato) != 2:
            raise ValueError('Diálogo ilegible')
        return tipo, (_texto_corto(dato[0]), _texto_corto(dato[1]))
    if tipo == 'dia':
        return tipo, valor_entero(dato, 'día', 1, MUCHO)
    if tipo in _DATOS_EVENTO and isinstance(dato, str) and dato in _DATOS_EVENTO[tipo]:
        return tipo, dato
    raise ValueError('Evento desconocido')


_DATOS_EVENTO = {
    'sonido': SONIDOS, 'abrir': ('escondite', 'tienda'), 'actividad': IDS_ACTIVIDAD, 'fin': ('calabozo', 'libre'),
}


def _texto_corto(valor) -> str:
    if not isinstance(valor, str) or len(valor) > LARGO_TEXTO:
        raise ValueError('Texto ilegible')
    return valor


def _de_lista(opciones, n):
    return opciones[valor_entero(n, 'opción', 0, len(opciones) - 1)]


# --- Secciones ---

def _leer_casillas(lista: list, maximo: int) -> list:
    if len(lista) % 2 or len(lista) > maximo * 2:
        raise ValueError('Casillas de más')
    casillas = []
    for n in range(0, len(lista), 2):
        id_objeto = _de_lista(IDS_OBJETO, lista[n])
        usos = OBJETOS[id_objeto]['usos']
        casillas.append([id_objeto, valor_entero(lista[n + 1], 'usos', 1 if usos else 0, usos)])
    return casillas


def _leer_bolso(foto: dict, _datos) -> list:
    return _leer_casillas(sub(foto, 'bo', list), CASILLAS_BOLSO)


def _leer_escondite(foto: dict, _datos) -> tuple:
    lista = sub(foto, 'es', list)
    capacidad = valor_entero(lista[0] if lista else None, 'capacidad', 0, ESCONDITE_MAXIMO)
    return capacidad, _leer_casillas(lista[1:], capacidad)


def _leer_tunel(foto: dict, _datos) -> tuple:
    lista = sub(foto, 'tu', list)
    if not 2 <= len(lista) <= _CASILLAS:
        raise ValueError('Túnel ilegible')
    golpes = valor_entero(lista[0], 'golpes', 0, GOLPES_HUECO)
    tapado = valor_entero(lista[1], 'tapado', 0, 1) == 1
    cavadas = _leer_lugares(lista[2:])
    revisar_tunel(golpes, tapado, cavadas)
    return golpes, tapado, cavadas


def _leer_lugares(lista: list) -> list:
    """Casillas (x, y) a partir de sus índices."""
    indices = [valor_entero(i, 'casilla', 0, _CASILLAS - 1) for i in lista]
    return [(i % ANCHO, i // ANCHO) for i in indices]


def _leer_puertas(foto: dict, _datos) -> int:
    return entero(foto, 'pu', 0, (1 << len(LISTA_PUERTAS)) - 1)


def _leer_cortes(foto: dict, _datos) -> list:
    lista = sub(foto, 'co', list)
    cortes = _leer_lugares(lista)
    for i in lista:
        if not MALLA[i]:
            raise ValueError('Ahí no hay malla')
    return cortes


def _leer_esculcados(foto: dict, _datos) -> list:
    lista = sub(foto, 'ec', list)
    for i in lista:
        if i not in _CONTENEDORES:
            raise ValueError('Contenedor desconocido')
    return lista


def _leer_tienda(foto: dict, _datos) -> list:
    return leer_tienda([_de_lista(IDS_OBJETO, n) for n in sub(foto, 'ti', list)])


def _leer_rostros(foto: dict, _datos) -> int:
    return entero(foto, 'ro', 0, SEMILLAS_ROSTROS - 1)


def _leer_nombres(foto: dict, datos: dict) -> list:
    nombres = sub(foto, 'no', list)
    if len(nombres) != len(datos['jugadores']):
        raise ValueError('Nombres de más o de menos')
    return [limpiar_nombre(nombre, n) for n, nombre in enumerate(nombres)]


def _leer_resumen(foto: dict, datos: dict):
    return leer_resumen({'resumen': foto.get('re')}, datos['mio']['estado'])


_LECTORES = {
    'bo': ('bolso', _leer_bolso), 'es': ('escondite', _leer_escondite), 'tu': ('tunel', _leer_tunel),
    'pu': ('puertas', _leer_puertas), 'co': ('cortes', _leer_cortes), 'ec': ('esculcados', _leer_esculcados),
    'ti': ('tienda', _leer_tienda), 'ro': ('rostros', _leer_rostros), 'no': ('nombres', _leer_nombres), 're': ('resumen', _leer_resumen),
}
