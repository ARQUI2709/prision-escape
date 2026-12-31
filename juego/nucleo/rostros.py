"""Rostros: sacarlos al azar, revisarlos y contarlos con palabras para que la escena los arme."""
from juego.datos.rostros import GORRO_GUARDIA, NOMBRES_PARTES, PARTES, PESOS, RASGOS, VARIADAS
from juego.nucleo.azar import Azar

_SOMBRERO = NOMBRES_PARTES.index('sombrero')
_MEZCLA = 7919                  # separa el azar de cada grupo de personas en una misma partida
_JUGADORES, _PRESOS, _GUARDIAS = 1, 2, 3


def es_valido(rostro) -> bool:
    if not isinstance(rostro, (list, tuple)) or len(rostro) != len(PARTES):
        return False
    for numero, parte in zip(rostro, PARTES):
        if isinstance(numero, bool) or not isinstance(numero, int) or not 0 <= numero < len(parte[1]):
            return False
    return True


def cambiar(rostro: list, parte: str, numero: int) -> list:
    """Copia de `rostro` con otra opción en esa parte."""
    nuevo = list(rostro)
    nuevo[NOMBRES_PARTES.index(parte)] = numero
    return nuevo


def al_azar(azar, rasgos: dict = None, otros: list = ()) -> list:
    """Un rostro nuevo. `rasgos` fija algunas partes, por número o por nombre de la opción. `otros`: rostros a los que no conviene parecerse."""
    rostro = []
    for nombre, opciones in PARTES:
        pesos = PESOS.get(nombre) or (1,) * len(opciones)
        numero = _sortear(azar, pesos)
        if nombre in VARIADAS:
            otro, vistos = _sortear(azar, pesos), [uno[len(rostro)] for uno in otros]
            if vistos.count(otro) < vistos.count(numero):
                numero = otro
        fija = rasgos.get(nombre) if rasgos else None
        if fija is not None:
            numero = fija if isinstance(fija, int) else opciones.index(fija)
        rostro.append(numero)
    return rostro


def _sortear(azar, pesos) -> int:
    tiro = azar.entero(sum(pesos))
    for numero, peso in enumerate(pesos):
        tiro -= peso
        if tiro < 0:
            return numero
    return len(pesos) - 1


def de_jugador(semilla: int, puesto: int) -> list:
    """El de quien no ha hecho el suyo."""
    return _varios(semilla, _JUGADORES, (None,) * (puesto + 1))[puesto]


def de_presos(semilla: int, ids: list) -> list:
    return _varios(semilla, _PRESOS, [RASGOS.get(uno) for uno in ids])


def de_guardias(semilla: int, cuantos: int) -> list:
    return _varios(semilla, _GUARDIAS, (None,) * cuantos)


def _varios(semilla: int, grupo: int, rasgos) -> list:
    azar = Azar(semilla * _MEZCLA + grupo)
    varios = []
    for uno in rasgos:
        varios.append(al_azar(azar, uno, varios))
    return varios


def describir(rostro: list, de_guardia: bool = False) -> str:
    """'piel:#f0ab89;pelo:corto;…'. Los guardias llevan siempre su gorro."""
    partes = []
    for i, parte in enumerate(PARTES):
        opcion = GORRO_GUARDIA if de_guardia and i == _SOMBRERO else parte[1][rostro[i]]
        partes.append(parte[0] + ':' + opcion)
    return ';'.join(partes)
