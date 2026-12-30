"""Mapa, zonas, puertas, malla, contenedores, línea de vista y campos de ruta."""
from ayudas import CELDA, CUADRO, correr, nueva, poner, poner_hora
from juego.datos.mapa_patio4 import ANCHO, CENTROS, GUARDIAS, PRESOS, PUNTOS_LIBRE, PUNTOS_PATIO, ROCAS
from juego.datos.objetos import BOTIN, OBJETOS, RECETAS
from juego.nucleo.mapa import LISTA_CONTENEDORES, PASO_PERSONAL, Mapa
from juego.nucleo.movimiento import linea_despejada
from juego.nucleo.reglas import CASILLAS_POR_CUADRO
from juego.nucleo.rutas import LLEGO, Rutas


def test_caracter_dentro_y_fuera():
    m = Mapa()
    assert m.caracter(2, 3) == 'M' and m.caracter(17, 18) == 'H'
    assert m.caracter(-1, 0) == '~' and m.caracter(0, 45) == '~' and m.caracter(46, 0) == '~'


def test_zonas_con_prioridad_y_fuera_del_mapa():
    m = Mapa()
    assert m.zona(18, 17) == 'celda_propia' and m.zona(18, 15) == 'celda_propia'
    assert m.zona(8, 17) == 'celda_ajena' and m.zona(20, 33) == 'patio'
    assert m.zona(4, 20) == 'tierra' and m.zona(5, 33) == 'tierra'
    assert m.zona(0, 0) == 'afuera' and m.zona(-5, 3) == 'afuera' and m.zona(20, 99) == 'afuera'


def test_puertas_de_dia_y_de_noche():
    m = Mapa()
    assert m.puerta_abierta(18, 15) and m.puerta_abierta(26, 28) and not m.puerta_abierta(29, 11)
    m.poner_puertas(False)
    assert not m.puerta_abierta(18, 15) and not m.puerta_abierta(26, 28)
    assert not m.puerta_abierta(18, 16) and not m.puerta_abierta(-1, 99)


def test_puerta_cerrada_tapa_paso_y_vista():
    m = Mapa()
    i = 15 * ANCHO + 18
    assert m.libre[i] and not m.tapa_vista[i]
    m.poner_puertas(False)
    assert not m.libre[i] and m.tapa_vista[i]


def test_la_puerta_no_se_cierra_encima_del_jugador():
    p = nueva()
    p.rutina.poner(1274.9)
    poner(p, (18, 15))
    p.actualizar(CUADRO, 0, 0)
    assert p.es_noche and p.mapa.puerta_abierta(18, 15)
    correr(p, 0.6, 0, -1)
    assert p.zona == 'pasillo' and not p.mapa.puerta_abierta(18, 15)


def test_medio_cuerpo_en_la_puerta_tambien_la_detiene():
    p = nueva()
    p.rutina.poner(1274.9)
    p.jugador.colocar(18.5, 16.25)
    p.actualizar(CUADRO, 0, 0)
    assert p.mapa.puerta_abierta(18, 15)
    p.jugador.colocar(18.5, 16.31)
    p.actualizar(CUADRO, 0, 0)
    assert not p.mapa.puerta_abierta(18, 15)


def test_puerta_forzada_dura_hasta_la_siguiente_actividad():
    p = nueva()
    poner_hora(p, 900)
    p.mapa.forzar_puerta(29, 11)
    assert p.mapa.puerta_abierta(29, 11)
    p.rutina.poner(989.9)
    p.actualizar(CUADRO, 0, 0)
    assert not p.mapa.puerta_abierta(29, 11)


def test_el_corte_se_repara_salvo_debajo_del_jugador():
    m = Mapa()
    m.cortar(15, 37)
    m.cortar(20, 37)
    assert m.malla_cortada(15, 37) and m.cortes == [(15, 37), (20, 37)]
    m.reparar_malla(15.5, 37.5)
    assert m.malla_cortada(15, 37) and not m.malla_cortada(20, 37) and m.hay_pendientes
    m.terminar_pendientes(15.5, 38.5)
    assert not m.malla_cortada(15, 37) and not m.hay_pendientes and not m.libre[37 * ANCHO + 15]


def test_linea_de_vista():
    m = Mapa()
    assert linea_despejada(m.tapa_vista, 8.5, 13.5, 30.5, 13.5)
    assert linea_despejada(m.tapa_vista, 18.5, 13.5, 18.5, 17.5)
    assert not linea_despejada(m.tapa_vista, 20.5, 13.5, 20.5, 17.5)
    assert linea_despejada(m.tapa_vista, 18.5, 17.5, 18.5, 17.5)
    m.poner_puertas(False)
    assert not linea_despejada(m.tapa_vista, 18.5, 13.5, 18.5, 17.5)


def test_la_malla_no_tapa_la_vista():
    m = Mapa()
    assert linea_despejada(m.tapa_vista, 15.5, 36.5, 15.5, 39.5)


def test_datos_coherentes():
    for _, letra, zona in LISTA_CONTENEDORES:
        assert ('caneca' if letra == 'r' else zona) in BOTIN
    for resultado, ingredientes in RECETAS:
        assert resultado in OBJETOS
        for ingrediente in ingredientes:
            assert ingrediente in OBJETOS
    for mazo in BOTIN.values():
        for id_objeto in mazo:
            assert id_objeto in OBJETOS
    for x, y in CENTROS.values():
        assert PASO_PERSONAL[y * ANCHO + x]
    assert (17, 18) not in ROCAS


def test_todos_los_ingredientes_se_consiguen():
    encontrables = []
    for _, letra, zona in LISTA_CONTENEDORES:
        encontrables.extend(BOTIN['caneca' if letra == 'r' else zona])
    for _, ingredientes in RECETAS:
        for ingrediente in ingredientes:
            assert ingrediente in encontrables, ingrediente


def test_el_mazo_no_repite_hasta_agotarse():
    p = nueva(3)
    mazo = p.botin.mazos['cocina'] = []
    assert mazo == []
    salidos = [p.botin._robar('cocina') for _ in range(len(BOTIN['cocina']))]
    assert sorted(salidos) == sorted(BOTIN['cocina'])


def test_cada_contenedor_tiene_un_objeto_al_dia():
    p = nueva(5)
    assert len(p.botin.contenidos) == len(LISTA_CONTENEDORES)
    for i, _, _ in LISTA_CONTENEDORES:
        assert p.botin.contenido(i) in OBJETOS
    assert p.botin.contenido(18 * ANCHO + 19) == ''      # el cajón propio no se esculca


def _calcular(rutas, destino):
    m = Mapa()
    for _ in range(20):
        campo = rutas.campo(destino)
        if campo:
            return campo
        rutas.procesar(m.paso_guardias)
        assert rutas.casillas_gastadas <= CASILLAS_POR_CUADRO
    raise AssertionError('no terminó')


def test_campo_de_ruta_incremental_y_en_cache():
    rutas = Rutas()
    destino = 33 * ANCHO + 20
    campo = _calcular(rutas, destino)
    assert campo[destino] == LLEGO and campo[17 * ANCHO + 18]
    assert rutas.campo(destino) is campo


def test_todos_los_puestos_se_alcanzan():
    rutas = Rutas()
    desde = 13 * ANCHO + 18
    puestos = list(PUNTOS_PATIO) + list(PUNTOS_LIBRE)
    for preso in PRESOS:
        puestos.extend([preso['celda'], preso['conteo'], preso['comedor'], preso['taller']])
    for guardia in GUARDIAS:
        for puntos in guardia['patrulla'].values():
            puestos.extend(puntos)
    for x, y in puestos:
        assert _calcular(rutas, y * ANCHO + x)[desde], (x, y)


def test_dos_busquedas_no_pasan_del_presupuesto():
    m = Mapa()
    rutas = Rutas()
    for destino in (33 * ANCHO + 20, 13 * ANCHO + 10, 24 * ANCHO + 12):
        rutas.campo(destino)
    for i in range(30):
        rutas.perseguir(17 * ANCHO + 16 + i % 3)
        rutas.procesar(m.paso_guardias)
        assert rutas.casillas_gastadas <= CASILLAS_POR_CUADRO
    assert rutas.campo_persecucion and rutas.campo(33 * ANCHO + 20)
    assert CELDA == (17, 17)
