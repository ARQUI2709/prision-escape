"""Movimiento, colisión, ayuda en esquinas, energía y entradas raras del joystick."""
from ayudas import ABAJO, ARRIBA, CUADRO, DERECHA, IZQUIERDA, cerca, correr, nueva, poner, poner_hora
from juego.nucleo.movimiento import MEDIO_CUERPO


def en_patio(x=12, y=33):
    p = nueva()
    poner_hora(p, 1000)
    poner(p, (x, y))
    return p


def test_velocidad_a_fondo_es_cinco():
    p = en_patio()
    correr(p, 1, 1, 0)
    assert cerca(p.jugador.x, 17.5) and cerca(p.jugador.y, 33.5)
    assert p.jugador.dir == DERECHA and p.jugador.moviendo


def test_la_diagonal_no_es_mas_rapida():
    p = en_patio()
    correr(p, 0.4, 1, 1)
    recorrido = ((p.jugador.x - 12.5) ** 2 + (p.jugador.y - 33.5) ** 2) ** 0.5
    assert cerca(recorrido, 2.0)


def test_medio_joystick_es_media_velocidad():
    p = en_patio()
    correr(p, 1, -0.5, 0)
    assert cerca(p.jugador.x, 10.0) and p.jugador.dir == IZQUIERDA


def test_zona_muerta_no_mueve():
    p = en_patio()
    correr(p, 1, 0.14, 0)
    assert p.jugador.x == 12.5 and not p.jugador.moviendo
    correr(p, 0.05, 0.15, 0)
    assert p.jugador.x > 12.5


def test_cansado_por_debajo_de_diez_y_no_en_diez_exacto():
    p = en_patio()
    p.energia = 10.0
    p.actualizar(CUADRO, 1, 0)
    assert cerca(p.jugador.x - 12.5, 5.0 * CUADRO)
    p = en_patio()
    p.energia = 9.99
    p.actualizar(CUADRO, 1, 0)
    assert cerca(p.jugador.x - 12.5, 3.4 * CUADRO)


def test_caminar_gasta_energia_y_estar_quieto_no():
    p = en_patio()
    correr(p, 2, 1, 0)
    assert cerca(p.energia, 99.8)
    correr(p, 2)
    assert cerca(p.energia, 99.8)


def test_la_energia_no_baja_de_cero():
    p = en_patio()
    p.energia = 0.001
    correr(p, 1, 1, 0)
    assert p.energia == 0


def test_choca_con_el_muro_y_no_lo_atraviesa():
    p = nueva()
    poner(p, (17, 17))
    correr(p, 2, 1, 0)
    assert p.jugador.x < 20 - MEDIO_CUERPO and p.jugador.x > 19.6
    correr(p, 2, 0.7, 0.7)
    assert p.zona == 'celda_propia'


def test_no_atraviesa_muros_en_ninguna_direccion():
    """Paseo largo en todas las direcciones: el centro nunca queda en una casilla sólida."""
    p = nueva(9)
    poner_hora(p, 1000)
    direcciones = ((1, 0.3), (0.2, -1), (-1, -0.6), (0.4, 1), (1, 1), (-1, 0.1), (-0.3, -1), (1, -1), (-0.7, 1))
    for vuelta in range(400):
        mx, my = direcciones[(vuelta * 7 + vuelta // 5) % len(direcciones)]
        for _ in range(9):
            p.actualizar(CUADRO, mx, my)
        assert p.mapa.esta_libre(p.jugador.x, p.jugador.y), (p.jugador.x, p.jugador.y)
        assert p.estado == 'jugando'


def test_se_acomoda_para_entrar_por_la_puerta():
    """Sube pegado al muro, con el centro corrido de la puerta (18, 15): se desliza y entra."""
    for x in (17.75, 18.05, 18.95, 19.25):
        p = nueva()
        p.jugador.colocar(x, 16.5)
        correr(p, 0.7, 0, -1)
        assert p.zona == 'pasillo', x


def test_no_se_acomoda_si_el_hueco_esta_lejos():
    p = nueva()
    p.jugador.colocar(17.5, 16.5)
    correr(p, 1, 0, -1)
    assert p.zona == 'celda_propia' and cerca(p.jugador.x, 17.5)


def test_empujar_de_lado_manda_sobre_la_ayuda():
    p = nueva()
    p.jugador.colocar(19.2, 16.5)
    correr(p, 0.3, 0.6, -0.8)
    assert p.jugador.x > 19.2


def test_entra_en_diagonal_por_una_puerta():
    p = nueva()
    p.jugador.colocar(17.4, 16.4)
    correr(p, 1.5, 0.7, -0.7)
    assert p.zona == 'pasillo'


def test_mira_al_eje_dominante():
    p = en_patio()
    for mx, my, esperado in ((0, 1, ABAJO), (-1, 0, IZQUIERDA), (1, 0.2, DERECHA), (0.2, -1, ARRIBA)):
        p.actualizar(CUADRO, mx, my)
        assert p.jugador.dir == esperado


def test_mira_contra_la_pared_aunque_no_avance():
    p = nueva()
    poner(p, (17, 16), ABAJO)
    correr(p, 0.2, 0, -1)
    assert p.jugador.dir == ARRIBA


def test_en_el_tunel_solo_camina_por_lo_cavado():
    p = nueva()
    p.tunel.cavar(17, 18)
    p.tunel.cavar(16, 18)
    poner(p, (17, 18), capa=1)
    correr(p, 1, -1, 0)
    assert int(p.jugador.x) == 16
    correr(p, 1, 0, 1)
    assert int(p.jugador.y) == 18
    correr(p, 1, 1, 0)
    assert int(p.jugador.x) == 17 and p.jugador.x < 18


def test_dt_negativo_nan_o_enorme():
    p = en_patio()
    for dt in (-1, 0, float('nan'), None, 'hola'):
        p.actualizar(dt, 1, 0)
        assert p.jugador.x == 12.5 and p.minuto == 1000
    p.actualizar(99, 1, 0)
    assert cerca(p.jugador.x, 12.75) and cerca(p.minuto, 1000.2)


def test_joystick_fuera_de_rango_o_ilegible():
    p = en_patio()
    p.actualizar(CUADRO, 500, 0)
    assert cerca(p.jugador.x, 12.75)
    x = p.jugador.x
    for malo in (float('nan'), None, 'x', [1]):
        p.actualizar(CUADRO, malo, malo)
        assert p.jugador.x == x
    p.actualizar(CUADRO, float('-inf'), 0)
    assert cerca(p.jugador.x, x - 0.25)


def test_paso_crece_con_la_distancia():
    p = en_patio()
    correr(p, 1, 1, 0)
    assert cerca(p.jugador.paso, 10, 0.01)
