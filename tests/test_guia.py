"""Flecha de objetivo y lista de pasos del plan."""
from ayudas import CUADRO, abrir_hueco, correr, dar, nueva, poner, poner_hora


def pasos(p, ruta):
    return [paso['hecho'] for plan in p.plan() if plan['ruta'] == ruta for paso in plan['pasos']]


def test_objetivo_en_cada_momento():
    casos = (
        (360, (17, 17), (18, 13)), (700, (20, 33), (34, 24)), (460, (18, 13), (12, 24)),
        (820, (12, 24), (24, 32)), (1240, (18, 13), (18, 17)), (1400, (17, 17), (16, 16)),
    )
    for minuto, casilla, destino in casos:
        p = nueva()
        p.rutina.poner(float(minuto))
        poner(p, casilla)
        o = p.objetivo()
        assert (o['x'], o['y']) == destino and o['texto'], minuto


def test_objetivo_en_el_comedor_y_el_taller():
    p = nueva()
    poner_hora(p, 470)
    poner(p, (12, 24))
    o = p.objetivo()
    assert p.mapa.caracter(o['x'], o['y']) == 'f'
    p.ya_comio = True
    assert p.objetivo() is None
    poner_hora(p, 600)
    poner(p, (38, 23))
    assert p.mapa.caracter(p.objetivo()['x'], p.objetivo()['y']) == 'b' and p.objetivo()['x'] == 38
    p.piezas_hoy = 6
    assert p.objetivo() is None


def test_objetivo_tienda_solo_si_alcanza_para_algo():
    p = nueva()
    poner_hora(p, 1000)
    poner(p, (20, 33))
    p.pesos = 200
    assert (p.objetivo()['x'], p.objetivo()['y']) == (37, 29)
    p.pesos = 0
    assert p.objetivo() is None


def test_en_el_conteo_y_en_su_sitio_no_hay_flecha():
    p = nueva()
    poner(p, (18, 13))
    assert p.objetivo() is None


def test_sin_flecha_en_persecucion():
    p = nueva()
    p.vigilancia.persecucion = True
    assert p.objetivo() is None


def test_la_guia_va_por_el_camino_y_no_por_los_muros():
    p = nueva()
    poner_hora(p, 540)
    poner(p, (17, 17))
    p.objetivo()
    correr(p, 0.5)
    o = p.objetivo()
    assert (o['x'], o['y']) == (34, 24)
    assert abs(o['guia_x'] - 17) + abs(o['guia_y'] - 17) == 5 and o['guia_y'] <= 14


def test_objetivo_bajo_tierra():
    p = nueva()
    abrir_hueco(p)
    poner_hora(p, 1400)
    poner(p, (17, 18), capa=1)
    o = p.objetivo()
    assert p.mapa.caracter(o['x'], o['y']) == '~' and o['x'] == 1
    poner(p, (1, 20), capa=1)
    assert (p.objetivo()['x'], p.objetivo()['y']) == (1, 20)
    poner_hora(p, 600)
    poner(p, (10, 20), capa=1)
    assert (p.objetivo()['x'], p.objetivo()['y']) == (17, 18)       # falta al trabajo: que suba
    p.tiempo_en_sitio = 2.0
    assert p.objetivo()['x'] == 1


def test_plan_vacio_y_forma():
    p = nueva()
    planes = p.plan()
    assert [plan['ruta'] for plan in planes] == ['tunel', 'malla']
    for plan in planes:
        assert plan['nombre'] and len(plan['pasos']) == 6
        for paso in plan['pasos']:
            assert paso['texto'] and paso['hecho'] is False


def test_plan_del_tunel_se_marca_solo():
    p = nueva()
    dar(p, 'pala')
    p.escondite.agregar('tapete')
    p.cama_muneco = True
    assert pasos(p, 'tunel') == [True, True, True, False, False, False]
    p.bolso.quitar('pala')
    abrir_hueco(p)
    p.escondite.quitar('tapete')
    assert pasos(p, 'tunel') == [False, True, True, True, False, False]
    p.tunel.cavar(1, 20)
    assert pasos(p, 'tunel') == [True, True, True, True, True, False]
    p.liberar('tunel')
    assert pasos(p, 'tunel') == [True] * 6 and not pasos(p, 'malla')[5]


def test_plan_de_la_malla_se_marca_solo():
    p = nueva()
    dar(p, 'ganzua', 'cortafrio', 'muneco')
    assert pasos(p, 'malla') == [True, True, True, False, False, False]
    poner_hora(p, 1400)
    poner(p, (18, 13))
    assert pasos(p, 'malla')[3]
    p.mapa.cortar(15, 37)
    assert pasos(p, 'malla') == [True, True, True, True, True, False]
    p.mapa.cortar(15, 41)
    assert pasos(p, 'malla') == [True] * 6
    p.rutina.poner(1799.9)
    p.actualizar(CUADRO, 0, 0)
    assert pasos(p, 'malla') == [True, True, True, False, False, False]
