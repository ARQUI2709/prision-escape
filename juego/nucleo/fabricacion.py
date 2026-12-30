"""Recetas: qué se puede armar con lo que hay en el bolso."""
from juego.datos.objetos import RECETAS


def buscar_receta(id_objeto):
    for resultado, ingredientes in RECETAS:
        if resultado == id_objeto:
            return ingredientes
    return None


def listar_recetas(bolso) -> list:
    lista = []
    for resultado, ingredientes in RECETAS:
        estado = [(id_objeto, bolso.tiene(id_objeto)) for id_objeto in ingredientes]
        posible = True
        for _, lo_tengo in estado:
            posible = posible and lo_tengo
        lista.append({'id': resultado, 'ingredientes': estado, 'posible': posible})
    return lista


def alcanza(bolso, id_objeto) -> bool:
    ingredientes = buscar_receta(id_objeto)
    if ingredientes is None:
        return False
    for ingrediente in ingredientes:
        if not bolso.tiene(ingrediente):
            return False
    return True


def fabricar(bolso, id_objeto) -> bool:
    if not alcanza(bolso, id_objeto):
        return False
    for ingrediente in buscar_receta(id_objeto):
        bolso.quitar(ingrediente)
    return bolso.agregar(id_objeto)
