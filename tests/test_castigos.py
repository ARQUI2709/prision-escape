"""Requisa, ronda, calabozo, reparación de la malla y puntaje."""
from ayudas import (
    ABAJO, CELDA, CUADRO, abrir_hueco, cerca, correr, dar, en_bolso, nueva, poner, poner_hora, tipos, un_guardia,
)


def requisar(p):
    p.rutina.poner(599.9)
    p.actualizar(CUADRO, 0, 0)


def noche_con_guardia(x=9.5):
    """El guardia del pasillo camina hacia la puerta de la celda."""
    p = nueva()
    poner_hora(p, 1400)
    poner(p, CELDA)
    guardia = un_guardia(p, x, 13.5, 2)
    guardia.punto = 1           # va hacia (18, 13)
    return p, guardia


def test_requisa_rellena_el_hueco_destapado():
    for golpes in (1, 3):
        p = nueva()
        for _ in range(golpes):
            p.tunel.golpear()
        requisar(p)
        assert p.tunel.golpes == 0 and p.tunel.cavadas == [] and cerca(p.sospecha, 60, 0.2)
        assert 'alerta' in tipos(p, 'sonido')


def test_requisa_no_ve_el_hueco_tapado_ni_el_piso_intacto():
    p = nueva()
    abrir_hueco(p)
    p.tunel.cavar(16, 18)
    requisar(p)
    assert len(p.tunel.cavadas) == 2 and p.sospecha == 0 and p.tunel.tapado
    p = nueva()
    requisar(p)
    assert p.sospecha == 0


def test_requisa_se_lleva_el_muneco():
    p = nueva()
    p.cama_muneco = True
    requisar(p)
    assert not p.cama_muneco and cerca(p.sospecha, 30, 0.2)


def test_requisa_solo_a_las_diez():
    p = nueva()
    p.cama_muneco = True
    p.rutina.poner(599.7)
    p.actualizar(CUADRO, 0, 0)
    assert p.cama_muneco
    p.rutina.poner(600.0)
    p.actualizar(CUADRO, 0, 0)
    assert p.cama_muneco


def test_requisa_con_el_jugador_bajo_tierra_lo_saca_a_su_celda():
    p = nueva()
    abrir_hueco(p, tapado=False)
    p.tunel.cavar(16, 18)
    poner(p, (16, 18), capa=1)
    requisar(p)
    assert p.jugador.capa == 0 and p.zona == 'celda_propia' and p.mapa.esta_libre(p.jugador.x, p.jugador.y)


def test_ronda_con_el_jugador_en_la_celda():
    p, guardia = noche_con_guardia()
    correr(p, 6)
    assert guardia.x > 15 and p.sospecha == 0 and not p.persecucion


def test_ronda_sin_jugador_y_sin_muneco():
    p, guardia = noche_con_guardia()
    abrir_hueco(p)
    poner(p, (17, 18), capa=1)
    correr(p, 6)
    assert p.persecucion and p.sospecha == 100
    assert int(p.vigilancia.ultimo_x) == 17 and int(p.vigilancia.ultimo_y) == 16
    assert len(p.tunel.cavadas) == 1        # el tapete sí aguantó
    assert guardia.estado in ('persigue', 'busca')


def test_ronda_con_muneco_no_nota_nada():
    p, _ = noche_con_guardia()
    abrir_hueco(p)
    p.cama_muneco = True
    poner(p, (17, 18), capa=1)
    correr(p, 6)
    assert p.sospecha == 0 and p.cama_muneco


def test_ronda_ve_el_hueco_destapado_aunque_haya_muneco():
    p, _ = noche_con_guardia()
    abrir_hueco(p, tapado=False)
    p.cama_muneco = True
    correr(p, 3.5)
    assert p.tunel.golpes == 0 and p.persecucion


def test_ronda_de_dia_ve_el_hueco_pero_no_revisa_la_cama():
    p = nueva()
    poner_hora(p, 1050)
    abrir_hueco(p, tapado=False)
    poner(p, (34, 13))
    un_guardia(p, 12.5, 13.5, 2).punto = 1
    correr(p, 6)
    assert p.tunel.golpes == 0 and 40 < p.sospecha <= 60 and not p.persecucion


def test_ronda_a_tres_casillas_exactas():
    for distancia, revisa in ((3.0, True), (3.01, False)):
        p, guardia = noche_con_guardia()
        guardia.colocar(18.5, 15.5 - distancia)
        assert p.vigilancia.pasa_ronda() == revisa


def test_ronda_revisa_una_sola_vez_por_pasada():
    p, guardia = noche_con_guardia()
    guardia.colocar(17.5, 13.5)
    assert p.vigilancia.pasa_ronda() and not p.vigilancia.pasa_ronda()
    guardia.colocar(10.5, 13.5)
    assert not p.vigilancia.pasa_ronda()
    guardia.colocar(17.5, 13.5)
    assert p.vigilancia.pasa_ronda()


def test_tras_la_persecucion_la_misma_pasada_no_vuelve_a_alarmar():
    p, guardia = noche_con_guardia(17.5)
    p.vigilancia.persecucion = True
    assert not p.vigilancia.pasa_ronda()
    p.vigilancia.terminar()
    assert not p.vigilancia.pasa_ronda() and guardia.en_ronda


def test_calabozo_decomisa_lo_prohibido_y_conserva_lo_demas():
    p = nueva()
    dar(p, 'pala', 'arepa', 'ganzua', 'media')
    p.escondite.agregar('cortafrio')
    p.pesos = 77
    abrir_hueco(p)
    p.vigilancia.alarmar()
    p._atrapar()
    assert p.estado == 'calabozo' and p.resumen['perdidos'] == ['pala', 'ganzua'] and p.resumen['motivo']
    assert en_bolso(p) == ['arepa', 'media'] and p.escondite.casillas == [['cortafrio', 3]]
    assert p.pesos == 77 and p.tunel.abierto and p.sospecha == 0 and p.zona == 'calabozo'
    eventos = p.tomar_eventos()
    assert ('fin', 'calabozo') in eventos and ('sonido', 'atrapado') in eventos


def test_calabozo_con_el_hueco_abierto_pierde_el_tunel():
    p = nueva()
    abrir_hueco(p, tapado=False)
    p.tunel.cavar(16, 18)
    p._atrapar()
    assert p.tunel.golpes == 0 and p.tunel.cavadas == []


def test_calabozo_con_hueco_a_medias_no_lo_pierde_ahi():
    p = nueva()
    p.tunel.golpear()
    p._atrapar()
    assert p.tunel.golpes == 1


def test_continuar_amanece_en_la_celda():
    p = nueva(guardias=True)
    p.continuar()
    assert p.dia == 1                       # fuera del calabozo no hace nada
    poner_hora(p, 1000)
    p._atrapar()
    minuto = p.minuto
    correr(p, 1, 1, 0)
    assert p.minuto == minuto and p.estado == 'calabozo'
    p.continuar()
    assert p.estado == 'jugando' and p.dia == 2 and p.minuto == 360 and p.energia == 60
    assert p.zona == 'celda_propia' and p.resumen is None and p.veces_atrapado == 1 and not p.persecucion
    correr(p, 1)
    assert p.sospecha == 0


def test_los_cortes_se_reparan_al_amanecer():
    p = nueva()
    p.mapa.cortar(15, 37)
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.mapa.cortes == [] and cerca(p.sospecha, 20, 0.2)
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.sospecha < 20


def test_amanecer_parado_sobre_un_corte():
    p = nueva()
    p.mapa.cortar(15, 37)
    poner(p, (15, 37), ABAJO)
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.mapa.malla_cortada(15, 37)
    correr(p, 0.4, 0, -1)
    assert p.zona == 'patio' and p.mapa.cortes == []


def test_puntaje_con_piso_de_cien():
    for dia, atrapado, puntaje in ((1, 0, 2000), (4, 1, 1350), (13, 1, 100), (40, 9, 100)):
        p = nueva()
        p.dia = dia
        p.veces_atrapado = atrapado
        p.liberar('tunel')
        assert p.resumen == {'ruta': 'tunel', 'dias': dia, 'atrapado': atrapado, 'puntaje': puntaje}


def test_los_eventos_no_crecen_sin_limite():
    p = nueva()
    for _ in range(500):
        p.sonar('campana')
    assert len(p.tomar_eventos()) == 200 and p.tomar_eventos() == []
