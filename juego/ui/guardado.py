"""Lo que el juego recuerda en el teléfono: partida, récord y ajustes."""
import json

import js

CLAVE_PARTIDA = 'fuga-patio-4'
CLAVE_GRUPO = 'fuga-patio-4-grupo'       # la última que se creó en línea desde este teléfono
CLAVE_RECORD = 'fuga-patio-4-record'
CLAVE_AJUSTES = 'fuga-patio-4-ajustes'

# localStorage lanza errores si está lleno o bloqueado, y Python no puede atraparlos.
_leer = js.Function.new('clave', 'try { return localStorage.getItem(clave) } catch (error) { return null }')
_escribir = js.Function.new(
    'clave', 'valor', 'try { localStorage.setItem(clave, valor); return true } catch (error) { return false }')
_borrar = js.Function.new('clave', 'try { localStorage.removeItem(clave) } catch (error) {}; return true')


def _leer_json(clave: str):
    """El contenido guardado; None si no hay. Lanza ValueError si está dañado."""
    texto = _leer(clave)
    if texto is None:
        return None
    return json.loads(texto)


def _leer_dict(clave: str) -> dict:
    try:
        datos = _leer_json(clave)
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def leer_partida(clave: str = CLAVE_PARTIDA):
    datos = _leer_json(clave)
    if datos is not None and not isinstance(datos, dict):
        raise ValueError('la partida guardada no es un diccionario')
    return datos


def guardar_partida(datos: dict, clave: str = CLAVE_PARTIDA) -> bool:
    return _escribir(clave, json.dumps(datos)) is True


def borrar_partida(clave: str = CLAVE_PARTIDA):
    _borrar(clave)


def leer_record() -> dict:
    """{'puntaje', 'dias', 'ruta'} o {} si nadie se ha fugado."""
    datos = _leer_dict(CLAVE_RECORD)
    validos = (isinstance(datos.get('puntaje'), int) and isinstance(datos.get('dias'), int)
               and isinstance(datos.get('ruta'), str))
    return datos if validos else {}


def anotar_record(resumen: dict) -> bool:
    """Guarda el resultado si supera al anterior. Devuelve si hubo récord."""
    anterior = leer_record()
    if anterior and resumen['puntaje'] <= anterior['puntaje']:
        return False
    _escribir(CLAVE_RECORD, json.dumps(
        {'puntaje': int(resumen['puntaje']), 'dias': int(resumen['dias']), 'ruta': resumen['ruta']}))
    return True


class Ajustes:
    """Preferencias que se recuerdan entre visitas."""

    def __init__(self):
        datos = _leer_dict(CLAVE_AJUSTES)
        self.sonido = datos.get('sonido') is not False
        self.aviso_instalar = datos.get('aviso_instalar') is not False
        self.red_aceptada = datos.get('red_aceptada') is True       # leyó el aviso de privacidad de jugar en línea

    def guardar(self):
        _escribir(CLAVE_AJUSTES, json.dumps({
            'sonido': self.sonido, 'aviso_instalar': self.aviso_instalar, 'red_aceptada': self.red_aceptada}))
