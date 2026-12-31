"""Bolso, escondite, fabricación y tienda."""
from ayudas import ARRIBA, CELDA, DERECHA, dar, en_bolso, nueva, poner, poner_hora, tipos, traer_tendero
from juego.datos.objetos import OBJETOS, RECETAS

INDICES_MALOS = (-1, 99, None, 'x', 1.0, True)


def en_tienda(pesos=100):
    p = nueva()
    poner_hora(p, 1000)
    poner(p, (37, 30), ARRIBA)
    traer_tendero(p)
    p.pesos = pesos
    return p


def posicion(p, id_objeto):
    for i, articulo in enumerate(p.tienda()):
        if articulo['id'] == id_objeto:
            return i
    return -1


def test_fabricar_cada_receta():
    for resultado, ingredientes in RECETAS:
        p = nueva()
        dar(p, *ingredientes)
        assert p.fabricar(resultado) is True
        assert p.bolso.casillas == [[resultado, OBJETOS[resultado]['usos']]]
        assert 'fabricar' in tipos(p, 'sonido')


def test_fabricar_sin_un_ingrediente_no_gasta_nada():
    for resultado, ingredientes in RECETAS:
        p = nueva()
        dar(p, *ingredientes[1:])
        antes = en_bolso(p)
        assert p.fabricar(resultado) is False and en_bolso(p) == antes


def test_fabricar_id_desconocido():
    p = nueva()
    dar(p, 'cuchara', 'palo', 'cinta')
    for malo in ('cuchara', 'tanque', None, 3):
        assert p.fabricar(malo) is False
    assert len(p.bolso.casillas) == 3


def test_fabricar_con_el_bolso_lleno():
    p = nueva()
    dar(p, 'cuchara', 'palo', 'cinta', 'cinta', 'cinta', 'cinta')
    assert p.fabricar('pala') and en_bolso(p) == ['cinta', 'cinta', 'cinta', 'pala']


def test_recetas_dicen_que_falta():
    p = nueva()
    dar(p, 'cuchara', 'palo')
    receta = [r for r in p.recetas() if r['id'] == 'pala'][0]
    assert receta == {'id': 'pala', 'ingredientes': [('cuchara', True), ('palo', True), ('cinta', False)], 'posible': False}
    dar(p, 'cinta')
    assert [r['posible'] for r in p.recetas() if r['id'] == 'pala'] == [True]


def test_usar_comida_recupera_sin_pasar_de_cien():
    p = nueva()
    dar(p, 'arepa', 'tinto', 'pala')
    p.energia = 90.0
    p.usar(0)
    assert p.energia == 100 and en_bolso(p) == ['tinto', 'pala']
    p.usar(0)
    assert en_bolso(p) == ['tinto', 'pala']         # con 100 no la desperdicia
    p.energia = 10.0
    p.usar(1)
    assert en_bolso(p) == ['tinto', 'pala'] and p.energia == 10
    p.usar(0)
    assert p.energia == 28 and en_bolso(p) == ['pala']


def test_indices_invalidos_no_hacen_nada():
    p = nueva()
    poner(p, CELDA)
    dar(p, 'media')
    p.escondite.agregar('jabon')
    for malo in INDICES_MALOS:
        p.usar(malo)
        p.botar(malo)
        p.guardar(malo)
        p.sacar(malo)
        assert p.comprar(malo) is False
    assert en_bolso(p) == ['media'] and len(p.escondite.casillas) == 1


def test_botar():
    p = nueva()
    dar(p, 'media', 'jabon')
    p.botar(0)
    assert en_bolso(p) == ['jabon']


def test_guardar_y_sacar_conservan_los_usos():
    p = nueva()
    poner(p, (18, 18), DERECHA)
    dar(p, 'pala')
    p.bolso.casillas[0][1] = 5
    p.guardar(0)
    assert en_bolso(p) == [] and p.escondite.casillas == [['pala', 5]]
    p.sacar(0)
    assert p.bolso.casillas == [['pala', 5]] and p.escondite.casillas == []


def test_el_escondite_solo_sirve_de_cerca():
    p = nueva()
    dar(p, 'pala')
    p.jugador.colocar(19.5, 16.49)
    p.guardar(0)
    assert en_bolso(p) == ['pala']
    p.jugador.colocar(19.5, 16.5)
    p.guardar(0)
    assert en_bolso(p) == []


def test_limites_del_escondite_y_del_bolso():
    p = nueva()
    poner(p, (18, 18), DERECHA)
    for _ in range(10):
        assert p.escondite.agregar('media')
    assert p.escondite.lleno and not p.escondite.agregar('media')
    dar(p, 'pala')
    p.guardar(0)
    assert en_bolso(p) == ['pala']
    dar(p, 'jabon', 'jabon', 'jabon', 'jabon', 'jabon')
    p.sacar(0)
    assert len(p.bolso.casillas) == 6 and len(p.escondite.casillas) == 10


def test_gastar_uso_empieza_por_la_mas_gastada():
    p = nueva()
    dar(p, 'pala', 'pala')
    p.bolso.casillas[1][1] = 2
    assert not p.bolso.gastar_uso('pala') and p.bolso.casillas == [['pala', 12], ['pala', 1]]
    assert p.bolso.gastar_uso('pala') and p.bolso.casillas == [['pala', 12]]
    assert not p.bolso.gastar_uso('ganzua')


def test_la_tienda_siempre_tiene_cinta_y_cuatro_mas():
    for semilla in range(1, 9):
        articulos = [articulo['id'] for articulo in nueva(semilla).tienda()]
        assert articulos[0] == 'cinta' and len(articulos) == 5
        for i, id_objeto in enumerate(articulos):
            assert OBJETOS[id_objeto]['precio'] > 0 and id_objeto not in articulos[:i]


def test_comprar_con_los_pesos_exactos():
    p = en_tienda(15)
    assert p.tienda()[0] == {'id': 'cinta', 'precio': 15, 'alcanza': True}
    assert p.comprar(0) and p.pesos == 0 and en_bolso(p) == ['cinta']
    p = en_tienda(14)
    assert not p.tienda()[0]['alcanza'] and not p.comprar(0) and p.pesos == 14 and en_bolso(p) == []


def test_comprar_con_el_bolso_lleno_no_cobra():
    p = en_tienda()
    dar(p, 'media', 'media', 'media', 'media', 'media', 'media')
    assert not p.comprar(0) and p.pesos == 100


def test_no_vende_cerrada_ni_de_lejos():
    p = en_tienda()
    poner_hora(p, 1100)
    assert not p.comprar(0)
    p = en_tienda()
    poner(p, (20, 33))
    assert not p.comprar(0) and p.pesos == 100


def test_nada_funciona_en_el_calabozo():
    p = nueva()
    poner(p, (18, 18), DERECHA)
    dar(p, 'arepa')
    p.escondite.agregar('cinta')
    p.energia = 10.0
    p._atrapar()
    p.usar(0)
    p.botar(0)
    p.guardar(0)
    p.sacar(0)
    assert p.fabricar('pala') is False and p.comprar(0) is False and p.acciones() == []
    assert en_bolso(p) == ['arepa'] and p.energia == 10 and len(p.escondite.casillas) == 1
