"""Montajes cortos para las pruebas: poner la hora, el jugador y un guardia donde haga falta."""
from math import pi

from juego.nucleo.partida import Partida

CUADRO = 0.05
ABAJO, IZQUIERDA, DERECHA, ARRIBA = 0, 1, 2, 3
ANGULOS = (pi / 2, pi, 0.0, -pi / 2)
CELDA = (17, 17)
PATIO = (20, 33)


def nueva(semilla=1, guardias=False):
    """Partida a las 06:00. Sin guardias, salvo que se pidan, para que nadie estorbe."""
    p = Partida.nueva(semilla)
    if not guardias:
        p.guardias.clear()
    p.tomar_eventos()
    return p


def poner_hora(p, minuto):
    p.rutina.poner(float(minuto))
    p._empezar_actividad()
    p.tomar_eventos()


def poner(p, casilla, direccion=ABAJO, capa=0):
    p.jugador.colocar(casilla[0] + 0.5, casilla[1] + 0.5)
    p.jugador.dir = direccion
    p.jugador.capa = capa


def un_guardia(p, x, y, direccion, n=0):
    """Deja solo al guardia `n`, en (x, y) con decimales y mirando hacia `direccion`."""
    guardia = Partida.nueva(1).guardias[n]
    p.guardias.clear()
    p.guardias.append(guardia)
    guardia.colocar(x, y)
    guardia.dir = direccion
    guardia.angulo = ANGULOS[direccion]
    return guardia


def correr(p, segundos, mx=0, my=0):
    for _ in range(int(segundos / CUADRO + 0.5)):
        p.actualizar(CUADRO, mx, my)


def dar(p, *objetos):
    for id_objeto in objetos:
        assert p.bolso.agregar(id_objeto), 'no cupo ' + id_objeto


def en_bolso(p):
    return [casilla[0] for casilla in p.bolso.casillas]


def accion(p, id_accion):
    for una in p.acciones():
        if una['id'] == id_accion:
            return una
    return None


def hacer(p, id_accion, maximo=4):
    """Inicia la acción y espera a que termine."""
    assert p.iniciar_accion(id_accion), 'no se pudo ' + id_accion + ': ' + str(p.acciones())
    for _ in range(int(maximo / CUADRO)):
        if p.accion_en_curso is None:
            return
        p.actualizar(CUADRO, 0, 0)
    assert p.accion_en_curso is None, 'no terminó ' + id_accion


def tipos(p, tipo):
    """Datos de los eventos pendientes de ese tipo."""
    return [dato for t, dato in p.tomar_eventos() if t == tipo]


def cerca(a, b, margen=0.001):
    return abs(a - b) <= margen


def abrir_hueco(p, tapado=True):
    for _ in range(3):
        p.tunel.golpear()
    p.tunel.tapado = tapado


def es_error_de_valor(funcion):
    """True si lanza ValueError; cualquier otra excepción se deja pasar para que la prueba falle."""
    try:
        funcion()
    except ValueError:
        return True
    return False
