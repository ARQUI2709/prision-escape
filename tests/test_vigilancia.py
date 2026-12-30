"""Visión, situación, sospecha, persecución y captura."""
from math import cos, pi, sin

from ayudas import (
    ABAJO, ARRIBA, CUADRO, DERECHA, IZQUIERDA, abrir_hueco, cerca, correr, nueva, poner, poner_hora, tipos, un_guardia,
)
from juego.datos.mapa_patio4 import TENDERA
from juego.nucleo.partida import Partida


def escena(minuto, casilla, x, y, direccion):
    """Un guardia en (x, y) y el jugador en `casilla` a esa hora."""
    p = nueva()
    poner_hora(p, minuto)
    poner(p, casilla)
    guardia = un_guardia(p, x, y, direccion)
    return p, guardia


# --- visión ---

def test_ve_al_frente_hasta_seis_y_medio_exactos():
    for distancia, lo_ve in ((6.5, True), (6.51, False), (3.0, True)):
        p, _ = escena(1000, (20, 33), 20.5 - distancia, 33.5, DERECHA)
        p.actualizar(CUADRO, 0, 0)
        assert p.visto == lo_ve, distancia


def test_de_noche_ve_hasta_cinco():
    for distancia, lo_ve in ((5.0, True), (5.01, False)):
        p, guardia = escena(1400, (18, 17), 18.5, 17.5 - distancia, ABAJO)
        p.mapa.forzar_puerta(18, 15)
        p.actualizar(CUADRO, 0, 0)
        assert p.visto == lo_ve and guardia.rango == 5.0


def test_el_alcance_cambia_con_media_oscuridad_exacta():
    p, guardia = escena(1155, (20, 33), 8.5, 13.5, DERECHA)
    p.rutina.poner(1154.7)
    p.actualizar(CUADRO, 0, 0)
    assert p.oscuridad < 0.5 and guardia.rango == 6.5
    p.actualizar(CUADRO, 0, 0)
    assert p.oscuridad >= 0.5 and guardia.rango == 5.0


def test_ve_dentro_de_cincuenta_grados_a_cada_lado():
    for grados, lo_ve in ((49, True), (51, False), (-49, True), (-51, False), (180, False)):
        a = grados * pi / 180
        p, _ = escena(1000, (20, 33), 20.5 - 3 * cos(a), 33.5 - 3 * sin(a), DERECHA)
        p.actualizar(CUADRO, 0, 0)
        assert p.visto == lo_ve, grados


def test_muy_cerca_lo_nota_de_espaldas():
    for distancia, lo_ve in ((1.199, True), (1.201, False)):
        p, _ = escena(1000, (20, 33), 20.5 + distancia, 33.5, DERECHA)
        p.actualizar(CUADRO, 0, 0)
        assert p.visto == lo_ve, distancia


def test_no_ve_a_traves_de_muros_ni_puertas_cerradas():
    p, _ = escena(700, (20, 16), 20.5, 13.5, ABAJO)
    p.actualizar(CUADRO, 0, 0)
    assert not p.visto
    p, _ = escena(1400, (18, 17), 18.5, 13.5, ABAJO)
    p.actualizar(CUADRO, 0, 0)
    assert not p.visto


def test_no_ve_a_quien_esta_en_el_tunel():
    p, _ = escena(1400, (18, 17), 18.5, 15.5, ABAJO)
    p.tunel.cavar(18, 17)
    p.cama_muneco = True
    poner(p, (18, 17), capa=1)
    p.actualizar(CUADRO, 0, 0)
    assert not p.visto and p.sospecha == 0


# --- situación ---

def test_situaciones_segun_lugar_y_hora():
    p = nueva()
    casos = (
        (700, (34, 24), 'ok'), (700, (20, 33), 'fuera'), (700, (8, 17), 'ajena'), (700, (20, 24), 'prohibido'),
        (700, (28, 9), 'prohibido'), (700, (4, 20), 'prohibido'), (700, (36, 9), 'prohibido'),
        (1050, (20, 33), 'ok'), (1050, (18, 17), 'ok'), (1050, (8, 17), 'ajena'), (1050, (4, 20), 'prohibido'),
        (1400, (18, 17), 'ok'), (1400, (18, 13), 'noche'), (1400, (4, 20), 'noche'), (1400, (8, 17), 'noche'),
    )
    for minuto, casilla, esperada in casos:
        p.rutina.poner(float(minuto))
        poner(p, casilla)
        assert p.situacion == esperada, (minuto, casilla, p.situacion)


def test_la_gracia_perdona_fuera_pero_no_prohibido_ni_ajena():
    p = nueva()
    for minuto, casilla, esperada in (
            (584.9, (20, 33), 'ok'), (585, (20, 33), 'fuera'), (550, (20, 24), 'prohibido'), (550, (8, 17), 'ajena'),
            (1274.9, (18, 13), 'ok'), (1275, (18, 13), 'noche')):
        p.rutina.poner(float(minuto))
        poner(p, casilla)
        assert p.situacion == esperada, (minuto, casilla)


def test_situacion_en_el_tunel():
    p = nueva()
    poner(p, (4, 20), capa=1)
    for minuto, esperada in ((550, 'ok'), (700, 'fuera'), (1050, 'ok'), (1400, 'fuera')):
        p.rutina.poner(float(minuto))
        assert p.situacion == esperada, minuto


# --- sospecha ---

def test_sospecha_por_segundo_en_cada_situacion():
    casos = (
        (700, (20, 33), 17.5, 33.5, 16), (700, (8, 17), 8.5, 13.5, 14), (700, (4, 25), 4.5, 22.5, 45),
        (1400, (12, 34), 9.5, 34.5, 90),
    )
    for minuto, casilla, x, y, ritmo in casos:
        p, _ = escena(minuto, casilla, x, y, ABAJO if x == casilla[0] + 0.5 else DERECHA)
        p.cama_muneco = True
        p.actualizar(CUADRO, 0, 0)
        assert p.visto and cerca(p.sospecha, ritmo * CUADRO), (casilla, p.sospecha)


def test_dos_guardias_no_duplican_la_sospecha():
    p, _ = escena(700, (20, 33), 17.5, 33.5, DERECHA)
    otro = Partida.nueva(1).guardias[1]
    otro.colocar(23.5, 33.5)
    otro.angulo = pi
    p.guardias.append(otro)
    p.actualizar(CUADRO, 0, 0)
    assert cerca(p.sospecha, 16 * CUADRO)


def test_donde_toca_baja_aunque_lo_vean():
    p, _ = escena(1050, (20, 33), 17.5, 33.5, DERECHA)
    p.vigilancia.sospecha = 50.0
    p.actualizar(CUADRO, 0, 0)
    assert p.visto and cerca(p.sospecha, 50 - 2.5 * CUADRO)


def test_escondido_donde_no_toca_baja_despacio():
    p = nueva()
    poner_hora(p, 700)
    poner(p, (20, 33))
    p.vigilancia.sospecha = 50.0
    p.actualizar(CUADRO, 0, 0)
    assert cerca(p.sospecha, 50 - 0.8 * CUADRO)


def test_la_sospecha_no_baja_de_cero():
    p = nueva()
    correr(p, 1)
    assert p.sospecha == 0


def test_el_reflector_delata_solo_de_noche_y_en_la_superficie():
    p = nueva()
    poner_hora(p, 1400)
    p.cama_muneco = True
    p.actualizar(CUADRO, 0, 0)
    x, y, radio = p.reflectores[0]
    assert radio == 2.0 and len(p.reflectores) == 2
    p.jugador.colocar(x, y)
    p.actualizar(CUADRO, 0, 0)
    assert cerca(p.sospecha, 90 * CUADRO) and not p.visto
    p.vigilancia.sospecha = 0.0
    p.tunel.cavar(int(x), int(y))
    p.jugador.capa = 1
    p.actualizar(CUADRO, 0, 0)
    assert p.sospecha == 0
    p.rutina.poner(1000.0)
    p.actualizar(CUADRO, 0, 0)
    assert p.reflectores == []


def test_borde_exacto_del_reflector():
    from juego.nucleo.reflectores import ilumina
    assert ilumina([(10.5, 31.5, 2.0)], 12.5, 31.5)
    assert not ilumina([(10.5, 31.5, 2.0)], 12.51, 31.5)


def test_un_guardia_se_queda_mirando_a_quien_no_deberia_estar():
    p, guardia = escena(700, (20, 33), 16.5, 33.5, DERECHA)
    correr(p, 1)
    assert guardia.estado == 'busca' and guardia.x == 16.5
    poner(p, (34, 24))
    correr(p, 1.2)
    assert guardia.estado == 'patrulla'


# --- persecución ---

def test_empieza_con_cien_exactos_y_no_con_menos():
    p, guardia = escena(1050, (20, 33), 12.5, 33.5, IZQUIERDA)
    p.vigilancia.sospecha = 99.9
    p.actualizar(CUADRO, 0, 0)
    assert not p.persecucion
    p.vigilancia.sospecha = 100.0
    p.actualizar(CUADRO, 0, 0)
    assert p.persecucion and guardia.estado == 'persigue'
    assert 'alerta' in tipos(p, 'sonido')


def test_solo_acuden_los_que_estan_a_menos_de_dieciseis():
    for x, estado in ((20.5 - 15.9, 'persigue'), (20.5 + 16.1, 'patrulla')):
        p, guardia = escena(1050, (20, 33), x, 33.5, IZQUIERDA)
        p.vigilancia.alarmar()
        p.actualizar(CUADRO, 0, 0)
        assert p.persecucion and guardia.estado == estado, x


def test_siete_segundos_sin_verlo_y_la_sospecha_queda_en_60():
    p = nueva()
    poner_hora(p, 1050)
    p.vigilancia.alarmar()
    p.actualizar(CUADRO, 0, 0)
    correr(p, 6.9)
    assert p.persecucion and p.sospecha == 100
    correr(p, 0.2)
    assert not p.persecucion and cerca(p.sospecha, 60, 0.6)


def test_si_lo_ven_vuelve_a_contar():
    p, guardia = escena(1050, (20, 33), 14.5, 33.5, DERECHA)
    p.vigilancia.alarmar()
    p.actualizar(CUADRO, 0, 0)
    p.vigilancia.sin_verlo = 6.0
    p.actualizar(CUADRO, 0, 0)
    assert p.vigilancia.sin_verlo == 0 and guardia.lo_ve


def test_velocidad_de_patrulla_y_de_persecucion():
    p, guardia = escena(1050, (7, 9), 8.5, 13.5, DERECHA)
    guardia.punto = 1                       # camina hacia (30, 13)
    correr(p, 1)                            # mientras calcula la ruta
    x = guardia.x
    correr(p, 2)
    assert cerca(guardia.x - x, 4.8, 0.01) and guardia.estado == 'patrulla'
    p, guardia = escena(1050, (30, 33), 18.5, 33.5, DERECHA)
    p.vigilancia.alarmar()
    correr(p, 0.8)
    assert guardia.x == 18.5                # primero grita
    correr(p, 0.2)
    x = guardia.x
    correr(p, 1)
    assert cerca(guardia.x - x, 4.5, 0.01)


def test_pausa_mirando_a_los_lados():
    p, guardia = escena(1050, (7, 9), 9.5, 13.5, IZQUIERDA)
    while guardia._pausa <= 0:
        p.actualizar(CUADRO, 0, 0)
    assert (int(guardia.x), int(guardia.y)) == (8, 13)
    menor = mayor = abs(guardia.angulo)
    cuadros = 0
    while guardia._pausa > 0:
        p.actualizar(CUADRO, 0, 0)
        cuadros += 1
        menor = min(menor, abs(guardia.angulo))
        mayor = max(mayor, abs(guardia.angulo))
    assert 1.1 <= cuadros * CUADRO <= 2.05 and mayor - menor > 0.8


def test_lo_alcanza_y_va_al_calabozo():
    p, _ = escena(1050, (20, 33), 15.5, 33.5, DERECHA)
    p.vigilancia.alarmar()
    correr(p, 4)
    assert p.estado == 'calabozo' and p.veces_atrapado == 1


def test_reacciona_antes_de_atrapar():
    p, _ = escena(1050, (20, 33), 20.0, 33.5, DERECHA)
    p.vigilancia.alarmar()
    correr(p, 0.6)
    assert p.estado == 'jugando'
    correr(p, 0.5)
    assert p.estado == 'calabozo'


def test_distancia_de_captura_exacta():
    for distancia, atrapa in ((0.75, False), (0.74, True)):
        p, guardia = escena(1050, (20, 33), 20.5 - distancia, 33.5, DERECHA)
        p.vigilancia.persecucion = True
        guardia.estado = 'persigue'
        assert p.vigilancia.lo_alcanzan(p.jugador) == atrapa
        p.jugador.capa = 1
        assert not p.vigilancia.lo_alcanzan(p.jugador)


def test_un_guardia_en_patrulla_no_atrapa():
    p, guardia = escena(1050, (20, 33), 20.4, 33.5, DERECHA)
    p.vigilancia.persecucion = True
    assert guardia.estado == 'patrulla' and not p.vigilancia.lo_alcanzan(p.jugador)


def test_meterse_al_tunel_despista():
    p, guardia = escena(1050, (17, 18), 18.5, 13.5, ABAJO)
    abrir_hueco(p)
    p.vigilancia.alarmar()
    correr(p, 0.3)
    assert p.persecucion and p.iniciar_accion('bajar')
    correr(p, 7.3)
    assert p.estado == 'jugando' and not p.persecucion and guardia.estado == 'patrulla'


def test_persiguen_por_los_cortes_de_la_malla():
    p, _ = escena(1400, (15, 39), 15.5, 34.5, ABAJO)
    p.cama_muneco = True
    p.mapa.cortar(15, 37)
    p.vigilancia.alarmar()
    correr(p, 5)
    assert p.estado == 'calabozo'


def test_los_perseguidores_rodean_los_muebles():
    """Nadie se queda trabado: alcanzan a un jugador quieto detrás de mesas, bancos y esquinas."""
    for casilla, x, y in (((12, 27), 12.5, 23.5), ((34, 26), 34.5, 23.5), ((8, 27), 9.5, 23.5),
                          ((18, 17), 23.5, 13.5), ((35, 17), 27.5, 13.5), ((38, 36), 30.5, 31.5)):
        p, guardia = escena(1050, casilla, x, y, ABAJO)
        p.vigilancia.alarmar()
        for _ in range(int(7 / CUADRO)):
            p.vigilancia.sin_verlo = 0.0        # que no se rinda: aquí solo importa el camino
            p.actualizar(CUADRO, 0, 0)
        assert p.estado == 'calabozo', (casilla, guardia.x, guardia.y, guardia.estado)


def test_los_guardias_recorren_todos_sus_puntos():
    """Un día entero: nadie se queda trabado. Hay momentos tan cortos que no alcanzan a dar la vuelta."""
    p = nueva(4, guardias=True)
    pendientes = {}
    for i, guardia in enumerate(p.guardias):
        for momento, puntos in guardia._datos['patrulla'].items():
            for punto in puntos:
                pendientes[(i, momento, punto)] = True
    for _ in range(int(359 / CUADRO)):
        p.actualizar(CUADRO, 0, 0)
        for i, guardia in enumerate(p.guardias):
            momento = p.momento if p.momento in guardia._datos['patrulla'] else 'siempre'
            clave = (i, momento, (int(guardia.x), int(guardia.y)))
            if clave in pendientes:
                del pendientes[clave]
            assert p.mapa.paso_guardias[int(guardia.y) * 46 + int(guardia.x)]
    assert p.estado == 'jugando' and len(pendientes) <= 8, pendientes
    for i, momento, _ in pendientes:
        assert momento in ('comida', 'libre', 'conteo') and i != 4, pendientes


def test_los_presos_llegan_a_su_puesto():
    p = nueva(2)
    for minuto, puesto in ((445, 'conteo'), (535, 'comedor'), (700, 'taller'), (1500, 'celda')):
        while p.minuto < minuto:
            p.actualizar(CUADRO, 0, 0)
        for preso in p.presos:
            x, y = preso._datos[puesto]
            assert (int(preso.x), int(preso.y)) == (x, y), (minuto, preso.id, preso.x, preso.y)
            assert not preso.moviendo
    assert TENDERA['id'] not in [preso.id for preso in p.presos]
    assert ARRIBA == 3
