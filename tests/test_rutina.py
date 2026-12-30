"""Reloj, horario, gracia, noche y luz."""
from ayudas import CUADRO, cerca, correr, nueva, poner, poner_hora, tipos
from juego.datos.horario import FIN_DIA, HORARIO, INICIO_DIA


def test_empieza_a_las_seis_en_conteo():
    p = nueva()
    assert p.dia == 1 and p.minuto == 360 and p.hora_texto() == '06:00'
    assert p.actividad == 'conteo' and p.actividad_nombre == 'Conteo'
    assert p.en_gracia and not p.es_noche and p.actividad_restante == 1


def test_un_dia_dura_seis_minutos_reales():
    p = nueva()
    for _ in range(int(359.9 / CUADRO)):
        p.actualizar(CUADRO, 0, 0)
    assert p.dia == 1
    correr(p, 0.3)
    assert p.dia == 2 and p.minuto < 361


def test_cada_actividad_empieza_en_su_minuto_exacto():
    p = nueva()
    for i, (minuto, actividad, _, _, _) in enumerate(HORARIO):
        p.rutina.poner(float(minuto))
        assert p.actividad == actividad and p.actividad_restante == 1
        if i:
            p.rutina.poner(minuto - 0.01)
            assert p.actividad == HORARIO[i - 1][1] and p.actividad_restante < 0.01


def test_la_gracia_termina_en_el_minuto_45_exacto():
    p = nueva()
    p.rutina.poner(540 + 44.99)
    assert p.en_gracia
    p.rutina.poner(585.0)
    assert not p.en_gracia


def test_es_noche_desde_que_termina_la_gracia_de_celda():
    p = nueva()
    p.rutina.poner(1274.99)
    assert not p.es_noche
    p.rutina.poner(1275.0)
    assert p.es_noche
    p.rutina.poner(1799.0)
    assert p.es_noche


def test_oscuridad_es_continua_y_va_de_cero_a_uno():
    p = nueva()
    p.rutina.poner(720.0)
    assert p.oscuridad == 0
    p.rutina.poner(1500.0)
    assert p.oscuridad == 1
    p.rutina.poner(FIN_DIA - 0.001)
    antes = p.oscuridad
    p.rutina.poner(float(INICIO_DIA))
    assert cerca(antes, p.oscuridad, 0.01)
    anterior = p.oscuridad
    for minuto in range(INICIO_DIA, FIN_DIA):
        p.rutina.poner(float(minuto))
        assert 0 <= p.oscuridad <= 1 and abs(p.oscuridad - anterior) < 0.05
        anterior = p.oscuridad


def test_hora_texto_despues_de_medianoche():
    p = nueva()
    p.rutina.poner(1440.0)
    assert p.hora_texto() == '00:00'
    p.rutina.poner(1799.9)
    assert p.hora_texto() == '05:59'


def test_cambio_de_actividad_avisa():
    p = nueva()
    p.rutina.poner(449.9)
    p.actualizar(CUADRO, 0, 0)
    eventos = p.tomar_eventos()
    assert ('actividad', 'desayuno') in eventos and ('sonido', 'campana') in eventos and ('guardar', None) in eventos


def test_amanecer_renueva_el_dia():
    p = nueva()
    p.piezas_hoy = 6
    p.energia = 50.0
    p.mapa.marcar_esculcado(12 * 46 + 25)
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.dia == 2 and p.minuto == 360 and p.piezas_hoy == 0
    assert p.energia == 65 and not p.mapa.esculcado(25, 12)
    assert p.actividad == 'conteo' and p.mapa.puerta_abierta(18, 15)


def test_amanecer_sin_dormir_no_pasa_de_cien():
    p = nueva()
    p.energia = 95.0
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.energia == 100
    assert tipos(p, 'dia') == [2]


def test_faltar_al_conteo_suma_35():
    p = nueva()
    p.rutina.poner(449.9)
    p.actualizar(CUADRO, 0, 0)
    assert cerca(p.sospecha, 35, 0.2)


def test_dos_segundos_exactos_bastan_para_el_conteo():
    for segundos, castigo in ((1.99, 35), (2.0, 0)):
        p = nueva()
        p.tiempo_en_sitio = segundos
        p.rutina.poner(449.9)
        p.actualizar(CUADRO, 0, 0)
        assert cerca(p.sospecha, castigo, 0.2)


def test_faltar_al_trabajo_suma_15_y_a_la_cena_nada():
    p = nueva()
    p.rutina.poner(719.9)
    p.actualizar(CUADRO, 0, 0)
    assert cerca(p.sospecha, 15, 0.2)
    p = nueva()
    p.rutina.poner(1169.9)
    p.actualizar(CUADRO, 0, 0)
    assert p.sospecha == 0


def test_estar_en_el_pasillo_cuenta_como_presente():
    p = nueva()
    poner(p, (18, 13))
    correr(p, 2.1)
    assert p.tiempo_en_sitio >= 2
    poner(p, (20, 33))
    antes = p.tiempo_en_sitio
    correr(p, 1)
    assert p.tiempo_en_sitio == antes


def test_bajo_el_pasillo_no_cuenta_como_presente():
    p = nueva()
    p.tunel.cavar(16, 13)
    poner(p, (16, 13), capa=1)
    correr(p, 1)
    assert p.tiempo_en_sitio == 0


def test_la_actividad_nueva_reinicia_presencia_y_comida():
    p = nueva()
    poner_hora(p, 600)
    p.ya_comio = True
    p.tiempo_en_sitio = 30.0
    p.rutina.poner(719.9)
    p.actualizar(CUADRO, 0, 0)
    assert not p.ya_comio and p.tiempo_en_sitio <= CUADRO
