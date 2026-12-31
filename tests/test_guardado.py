"""Guardar y cargar en momentos difíciles, y datos corruptos."""
import json

from ayudas import CUADRO, abrir_hueco, correr, dar, es_error_de_valor, nueva, poner, poner_hora
from juego.nucleo.partida import Partida


def ida_y_vuelta(p):
    return Partida.desde_dict(json.loads(json.dumps(p.a_dict())))


def con_guardias(semilla=3):
    return nueva(semilla, guardias=True)


def sin_volatiles(d):
    """Lo que debe quedar idéntico. Los presos sortean otro destino al cargar y eso mueve el azar."""
    d = dict(d)
    del d['azar']
    return d


def test_guarda_y_carga_igual():
    p = con_guardias()
    correr(p, 40)
    dar(p, 'pala', 'arepa')
    p.escondite.agregar('cinta')
    p.mapa.marcar_esculcado(12 * 46 + 25)
    q = ida_y_vuelta(p)
    assert sin_volatiles(q.a_dict()) == sin_volatiles(p.a_dict())
    assert q.mapa.esculcado(25, 12) and q.actividad == p.actividad


def test_la_partida_cargada_no_comparte_listas():
    p = con_guardias()
    dar(p, 'pala')
    d = p.a_dict()
    q = Partida.desde_dict(d)
    q.bolso.casillas[0][1] = 1
    q.botin.contenidos[0] = 'media'
    q.tunel.golpear()
    assert d['bolso'] == [['pala', 12]] and p.bolso.casillas[0][1] == 12 and d['tunel']['golpes'] == 0
    assert Partida.desde_dict(d).bolso.casillas == [['pala', 12]]


def test_a_mitad_del_tunel():
    p = con_guardias()
    poner_hora(p, 1500)
    abrir_hueco(p)
    p.cama_muneco = True
    dar(p, 'pala')
    for x in (16, 15, 14):
        p.tunel.cavar(x, 18)
    poner(p, (14, 18), 0, 1)
    p.iniciar_accion('cavar')
    correr(p, 0.5)
    q = ida_y_vuelta(p)
    assert q.jugador.capa == 1 and q.tunel.cavadas == p.tunel.cavadas and q.tunel.tapado and q.cama_muneco
    assert q.accion_en_curso is None and q.es_noche and not q.mapa.puerta_abierta(18, 15)
    assert q.iniciar_accion('cavar')
    correr(q, 1.7)
    assert q.tunel.es_cavada(14, 19)
    correr(q, 1, 1, 0)
    assert q.jugador.x > 15


def test_de_noche_en_el_patio():
    p = con_guardias()
    poner_hora(p, 1600)
    p.cama_muneco = True
    p.mapa.forzar_puerta(18, 15)
    p.mapa.cortar(15, 37)
    poner(p, (15, 37))
    correr(p, 0.1)
    q = ida_y_vuelta(p)
    assert q.mapa.puerta_abierta(18, 15) and not q.mapa.puerta_abierta(26, 28) and q.mapa.malla_cortada(15, 37)
    assert len(q.reflectores) == 2 and q.reflectores == p.reflectores
    correr(q, 0.3, 0, 1)
    assert q.jugador.y > 38


def test_en_plena_persecucion():
    p = con_guardias()
    poner_hora(p, 1050)
    poner(p, (20, 33))
    p.vigilancia.alarmar()
    correr(p, 2)
    assert p.persecucion
    q = ida_y_vuelta(p)
    assert q.persecucion and q.sospecha == 100
    assert [g.estado for g in q.guardias] == [g.estado for g in p.guardias]
    correr(q, 14)
    assert q.estado == 'calabozo' or not q.persecucion


def test_en_el_calabozo_y_libre():
    p = con_guardias()
    dar(p, 'pala')
    p._atrapar()
    q = ida_y_vuelta(p)
    assert q.estado == 'calabozo' and q.resumen == p.resumen
    q.continuar()
    assert q.dia == 2 and q.estado == 'jugando'
    p = con_guardias()
    p.liberar('malla')
    q = ida_y_vuelta(p)
    assert q.estado == 'libre' and q.resumen == p.resumen


def test_parado_en_una_puerta_que_no_ha_podido_cerrar():
    p = con_guardias()
    p.guardias[0].colocar(8.5, 13.5)
    p.rutina.poner(1274.9)
    poner(p, (18, 15))
    p.actualizar(CUADRO, 0, 0)
    q = ida_y_vuelta(p)
    assert q.mapa.puerta_abierta(18, 15)
    correr(q, 0.5, 0, 1)
    assert q.zona == 'celda_propia' and not q.mapa.puerta_abierta(18, 15)


def test_en_cualquier_momento_del_dia():
    p = con_guardias(8)
    for _ in range(36):
        correr(p, 10)
        assert sin_volatiles(ida_y_vuelta(p).a_dict()) == sin_volatiles(p.a_dict())


def test_datos_que_no_son_una_partida():
    for malo in (None, 5, 'hola', [], {}, {'version': 1}, {'version': 99}, [1, 2]):
        assert es_error_de_valor(lambda: Partida.desde_dict(malo)), malo


def _reemplazos():
    nan = float('nan')
    return (
        None, -1, 99999999999, 1.5, 'x', [], {}, True, nan, float('inf'), [None], [[1]], [['pala']], [['pala', 0]],
        [['pala', 13]], [['tanque', 1]], [[99, 99]], [[1.5, 2]], {'x': 1},
    )


def _probar(d):
    """Cargar datos dañados: o los acepta y la partida anda, o lanza ValueError. Nada más."""
    try:
        q = Partida.desde_dict(d)
    except ValueError:
        return 1
    correr(q, 0.3, 1, 0.5)
    q.acciones()
    q.objetivo()
    q.plan()
    json.dumps(q.a_dict())
    return 0


def _dañar(contenedor, clave, original, d):
    rechazadas = 0
    for malo in _reemplazos():
        contenedor[clave] = malo
        rechazadas += _probar(d)
    contenedor[clave] = original
    return rechazadas


def test_cada_campo_corrupto_da_value_error_o_se_tolera():
    p = con_guardias()
    abrir_hueco(p)
    dar(p, 'pala', 'media')
    correr(p, 5)
    d = p.a_dict()
    d['charlas'] = {'mono': 1}
    assert _probar(d) == 0
    for clave in list(d):
        original = d[clave]
        if clave != 'resumen':          # solo se lee al terminar una partida
            assert _dañar(d, clave, original, d) >= 9, clave
        del d[clave]
        assert _probar(d) == 1 or clave in ('resumen', 'rostros'), clave      # sin 'rostros' es una partida vieja
        d[clave] = original
    for clave in ('jugador', 'vigilancia', 'tunel', 'mazos', 'charlas'):
        for interna in list(d[clave]):
            assert _dañar(d[clave], interna, d[clave][interna], d) >= 9, (clave, interna)
    for clave in ('guardias', 'presos'):
        for interna in list(d[clave][0]):
            assert _dañar(d[clave][0], interna, d[clave][0][interna], d) >= 9, (clave, interna)
    assert _probar(d) == 0


def test_combinaciones_imposibles():
    def base():
        p = con_guardias()
        abrir_hueco(p)
        return p.a_dict()

    def rechaza(cambio):
        d = base()
        cambio(d)
        return _probar(d) == 1

    assert rechaza(lambda d: d['jugador'].update({'x': 5.5, 'y': 10.5}))            # dentro de un muro
    assert rechaza(lambda d: d['jugador'].update({'x': 16.5, 'y': 16.5}))           # dentro de la cama
    assert rechaza(lambda d: d['jugador'].update({'capa': 1, 'x': 14.5, 'y': 18.5}))    # tierra sin cavar
    assert rechaza(lambda d: d['tunel'].update({'golpes': 2}))                      # cavó sin abrir el hueco
    assert rechaza(lambda d: d['tunel'].update({'cavadas': []}))
    assert rechaza(lambda d: d['tunel'].update({'cavadas': [[17, 18], [12, 18]]}))  # una roca
    assert rechaza(lambda d: d.update({'cortes': [[20, 33]]}))                      # ahí no hay malla
    assert rechaza(lambda d: d.update({'forzadas': [[20, 33]]}))
    assert rechaza(lambda d: d.update({'esculcados': [18 * 46 + 19]}))              # el cajón propio
    assert rechaza(lambda d: d.update({'tienda': ['pala']}))
    assert rechaza(lambda d: d.update({'minuto': 1800}))
    assert rechaza(lambda d: d.update({'minuto': 359.9}))
    assert rechaza(lambda d: d.update({'estado': 'calabozo'}))                      # sin resumen
    assert rechaza(lambda d: d.update({'bolso': [['media', 0]] * 7}))
    assert not rechaza(lambda d: d.update({'bolso': [['media', 0]] * 6}))
