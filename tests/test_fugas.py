"""Partidas completas jugadas por el bot, solo con la API pública: el juego se puede ganar."""
from ayudas import CUADRO, correr, nueva, poner, poner_hora
from bot import Bot
from juego.nucleo.partida import Partida

DIAS_MAXIMOS = 8


def _escapa(ruta, semilla):
    p = Partida.nueva(semilla)
    bot = Bot(p, ruta)
    assert bot.jugar(DIAS_MAXIMOS), (ruta, semilla, p.dia, p.veces_atrapado)
    assert p.resumen['ruta'] == ruta and p.resumen['dias'] == p.dia >= 2
    return p


def test_fuga_por_el_tunel_semilla_1():
    _escapa('tunel', 1)


def test_fuga_por_el_tunel_semilla_2():
    _escapa('tunel', 2)


def test_fuga_por_el_tunel_semilla_3():
    _escapa('tunel', 3)


def test_fuga_por_la_malla_semilla_1():
    _escapa('malla', 1)


def test_fuga_por_la_malla_semilla_2():
    _escapa('malla', 2)


def test_fuga_por_la_malla_semilla_3():
    _escapa('malla', 3)


def test_la_misma_semilla_y_las_mismas_teclas_dan_la_misma_partida():
    a = Partida.nueva(77)
    b = Partida.nueva(77)
    for p in (a, b):
        correr(p, 20, 0.3, -1)
        correr(p, 20, 1, 0.2)
    assert a.a_dict() == b.a_dict()
    assert Partida.nueva(78).botin.contenidos != a.botin.contenidos


def test_la_persecucion_se_puede_evadir():
    """El bot huye de guardias que arrancan a unas 9 casillas: se les pierde bastantes veces."""
    evadidas = 0
    casos = 0
    for semilla in range(1, 5):
        for casilla in ((12, 33), (35, 33), (20, 13)):
            p = nueva(semilla, guardias=True)
            poner_hora(p, 1000)
            poner(p, casilla)
            for guardia in p.guardias:
                guardia.colocar(24.5, 13.5 if casilla[1] == 33 else 20.5)
            p.guardias[3].colocar(casilla[0] + (9.5 if casilla[0] < 24 else -8.5), casilla[1] + 0.5)
            p.vigilancia.alarmar()
            p.actualizar(CUADRO, 0, 0)
            bot = Bot(p, 'malla')
            for _ in range(30 * 60):
                if p.estado != 'jugando' or not p.persecucion:
                    break
                bot.cuadro()
            casos += 1
            evadidas += 1 if p.estado == 'jugando' and not p.persecucion else 0
    assert evadidas * 3 >= casos, (evadidas, casos)


def test_partida_abandonada_nunca_falla():
    """Nadie toca el teléfono durante cinco días: el juego sigue andando."""
    p = nueva(6, guardias=True)
    for _ in range(int(5 * 360 / CUADRO)):
        p.actualizar(CUADRO, 0, 0)
        if p.estado == 'calabozo':
            p.continuar()
    assert p.dia >= 5 and 0 <= p.sospecha <= 100
