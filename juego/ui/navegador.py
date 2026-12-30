"""Puente con el navegador: utilidades de DOM y datos del aparato.

Cuidado: un error de JavaScript atraviesa a Python sin que `except` lo atrape y deja el motor
inservible. Lo que puede fallar se intenta del lado de JavaScript (ver guardado.py).
Y `js.addEventListener` falla si antes se usó el de un nodo (es la misma función, y el puente
recuerda que iba atada a un objeto): los métodos globales se piden siempre a `ventana`.
"""
import json

import js

ventana = js.window
documento = js.document
reloj = js.performance


def por_id(id):
    return documento.getElementById(id)


def opciones(datos: dict):
    """Objeto de JavaScript a partir de un diccionario."""
    return js.JSON.parse(json.dumps(datos))


def crear_lienzo(ancho: int, alto: int):
    lienzo = documento.createElement('canvas')
    lienzo.width = ancho
    lienzo.height = alto
    return lienzo


def escapar(texto) -> str:
    texto = str(texto)
    for malo, bueno in (('&', '&amp;'), ('<', '&lt;'), ('>', '&gt;'), ('"', '&quot;'), ("'", '&#39;')):
        texto = texto.replace(malo, bueno)
    return texto


def cumple(consulta: str) -> bool:
    return bool(ventana.matchMedia(consulta).matches)


def movimiento_reducido() -> bool:
    return cumple('(prefers-reduced-motion: reduce)')


def es_instalable_en_ios() -> bool:
    """Verdadero en un iPhone o iPad que abrió el juego en el navegador, sin instalarlo."""
    agente = str(js.navigator.userAgent)
    es_ios = 'iPhone' in agente or 'iPad' in agente or 'iPod' in agente
    if 'Macintosh' in agente and js.navigator.maxTouchPoints > 1:
        es_ios = True       # el iPad se presenta como Mac
    instalado = getattr(js.navigator, 'standalone', False) is True or cumple('(display-mode: standalone)')
    return es_ios and not instalado


def semilla_nueva() -> int:
    return int(js.Math.random() * 1000000000) + 1
