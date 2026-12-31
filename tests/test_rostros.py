"""Rostros: catálogo, azar con semilla, rasgos fijos y lo que viaja o se guarda."""
from juego.datos.mapa_patio4 import PRESOS
from juego.datos.rostros import GORRO_GUARDIA, LETREROS, NOMBRES_COLORES, NOMBRES_PARTES, PARTES, PESOS, RASGOS
from juego.nucleo import rostros
from juego.nucleo.partida import Partida
from juego.nucleo.remota import PartidaRemota

IDS = [preso['id'] for preso in PRESOS]


def opcion(rostro, parte):
    i = NOMBRES_PARTES.index(parte)
    return PARTES[i][1][rostro[i]]


def test_catalogo_completo():
    for nombre, opciones in PARTES:
        assert len(opciones) >= 2 and len(set(opciones)) == len(opciones), nombre
        assert nombre not in PESOS or len(PESOS[nombre]) == len(opciones), nombre
        assert GORRO_GUARDIA not in opciones
    for quien, rasgos in RASGOS.items():
        assert quien in IDS
        for parte, valor in rasgos.items():
            opciones = PARTES[NOMBRES_PARTES.index(parte)][1]
            assert 0 <= valor < len(opciones) if isinstance(valor, int) else valor in opciones


def test_validar_en_los_bordes():
    primero = [0] * len(PARTES)
    ultimo = [len(opciones) - 1 for _, opciones in PARTES]
    assert rostros.es_valido(primero) and rostros.es_valido(ultimo)
    for i in range(len(PARTES)):
        for malo in (-1, len(PARTES[i][1]), True, '0', 1.0, None):
            assert not rostros.es_valido(primero[:i] + [malo] + primero[i + 1:]), (i, malo)
    for malo in (None, [], primero[1:], primero + [0], 'x' * len(PARTES), {}):
        assert not rostros.es_valido(malo)


def test_cambiar_no_toca_el_original():
    rostro = [0] * len(PARTES)
    otro = rostros.cambiar(rostro, 'boca', 6)
    assert opcion(otro, 'boca') == 'oro' and rostro == [0] * len(PARTES)
    assert [i for i in range(len(PARTES)) if otro[i] != rostro[i]] == [NOMBRES_PARTES.index('boca')]


def test_letreros_de_opciones_que_existen():
    todas = [opcion for _, opciones in PARTES for opcion in opciones]
    assert all([uno in todas for uno in LETREROS])
    colores = [uno for uno in todas if uno.startswith('#')]
    assert sorted(colores) == sorted(NOMBRES_COLORES)


def test_las_mascaras_solo_salen_si_se_escogen():
    for semilla in range(60):
        for rostro in rostros.de_presos(semilla, IDS) + rostros.de_guardias(semilla, 5) + [rostros.de_jugador(semilla, 0)]:
            assert opcion(rostro, 'mascara') == 'ninguna'


def test_misma_semilla_mismas_caras():
    for semilla in (0, 1, 7, 999999):
        presos = rostros.de_presos(semilla, IDS)
        assert presos == rostros.de_presos(semilla, IDS)
        assert rostros.de_guardias(semilla, 5) == rostros.de_guardias(semilla, 5)
        for rostro in presos + rostros.de_guardias(semilla, 5) + [rostros.de_jugador(semilla, i) for i in range(4)]:
            assert rostros.es_valido(rostro)
    assert rostros.de_presos(1, IDS) != rostros.de_presos(2, IDS)
    assert rostros.de_guardias(1, 5) != rostros.de_guardias(2, 5)


def test_cada_preso_conserva_su_rasgo():
    for semilla in range(60):
        for quien, rostro in zip(IDS, rostros.de_presos(semilla, IDS)):
            for parte, valor in RASGOS.get(quien, {}).items():
                i = NOMBRES_PARTES.index(parte)
                assert rostro[i] == valor if isinstance(valor, int) else opcion(rostro, parte) == valor


def test_el_azar_usa_todas_las_opciones():
    vistas = [set() for _ in PARTES]
    for semilla in range(150):
        for rostro in rostros.de_guardias(semilla, 5):
            for i, numero in enumerate(rostro):
                vistas[i].add(numero)
    for vista, (nombre, opciones) in zip(vistas, PARTES):
        assert vista == set([n for n in range(len(opciones)) if PESOS.get(nombre, (1,) * len(opciones))[n]]), nombre


def test_en_un_grupo_casi_no_se_repite_el_pelo():
    i = NOMBRES_PARTES.index('pelo')
    repetidos = 0
    for semilla in range(300):
        pelos = [rostro[i] for rostro in rostros.de_presos(semilla, IDS)]
        repetidos += max([pelos.count(uno) for uno in pelos]) > len(pelos) // 2
    assert repetidos < 15, repetidos


def test_los_guardias_siempre_llevan_gorro():
    for semilla in range(40):
        for rostro in rostros.de_guardias(semilla, 5):
            assert ';sombrero:guardia;' in rostros.describir(rostro, True)
            assert 'guardia' not in rostros.describir(rostro)


def test_las_caras_siguen_al_continuar():
    p = Partida.nueva(4321)
    d = p.a_dict()
    assert d['rostros'] == 4321 and Partida.desde_dict(d).carcel.semilla_rostros == 4321
    del d['rostros']                                # guardada antes de que hubiera rostros
    assert Partida.desde_dict(d).carcel.semilla_rostros == 1
    for malo in (-1, 1000000, 'x', None, 1.5):
        d['rostros'] = malo
        try:
            Partida.desde_dict(d)
        except ValueError:
            continue
        assert False, malo


def test_partida_con_dona_chela_sigue_sirviendo():
    d = Partida.nueva(1).a_dict()
    d['charlas'] = {'chela': 0, 'chucho': 1}
    assert Partida.desde_dict(d).charlas == {'chucho': 1}


def test_el_invitado_ve_las_mismas_caras():
    p = Partida.nueva(77, ('Ana', 'Beto'))
    assert PartidaRemota(p.vista(1).foto(True)).carcel.semilla_rostros == 77
