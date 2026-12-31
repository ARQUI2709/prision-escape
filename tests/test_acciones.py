"""Acciones: qué se ofrece en cada sitio, qué cuesta y qué deja."""
from ayudas import (
    ABAJO, ARRIBA, CUADRO, DERECHA, IZQUIERDA, abrir_hueco, accion, cerca, correr, dar, en_bolso, hacer, nueva, poner,
    poner_hora, tipos, un_guardia,
)
from juego.datos.objetos import OBJETOS
from juego.nucleo.acciones import _EFECTOS
from juego.datos.textos import ACCIONES

NOCHE = 1400


def de_noche(casilla, direccion=ABAJO, capa=0):
    p = nueva()
    poner_hora(p, NOCHE)
    p.cama_muneco = True
    poner(p, casilla, direccion, capa)
    return p


# --- forma de la lista ---

def test_todas_las_acciones_tienen_texto_corto_y_efecto():
    assert sorted(ACCIONES) == sorted(_EFECTOS) and len(ACCIONES) == 18
    for texto, _ in ACCIONES.values():
        assert 0 < len(texto) <= 14, texto


def test_forma_del_contrato_y_maximo_tres():
    p = nueva()
    for x in range(7, 40):
        for y in (13, 17, 21, 24, 26, 30, 35):
            if p.mapa.esta_libre(x, y):
                poner(p, (x, y))
                lista = p.acciones()
                ids = [una['id'] for una in lista]
                assert len(lista) <= 3 and len(ids) == len([i for n, i in enumerate(ids) if i not in ids[:n]])
                for una in lista:
                    assert sorted(una) == ['bloqueo', 'id', 'ilegal', 'texto', 'x', 'y']


def test_prioriza_lo_que_mira_y_deja_lo_bloqueado_al_final():
    p = nueva()
    poner(p, (18, 18), DERECHA)
    assert p.acciones()[0]['id'] == 'escondite'
    dar(p, 'pala')
    poner(p, (18, 18), IZQUIERDA)
    assert p.acciones()[0]['id'] == 'picar' and p.acciones()[1]['id'] == 'escondite'
    p.bolso.quitar('pala')
    assert p.acciones()[0]['id'] == 'escondite' and accion(p, 'picar')['bloqueo'] == 'Necesitas una pala'


def test_id_desconocido_o_no_ofrecido():
    p = nueva()
    for malo in ('volar', '', None, 5, 'cortar'):
        assert p.iniciar_accion(malo) is False
    assert p.accion_en_curso is None and p.tomar_eventos() == []


def test_accion_bloqueada_avisa_por_que():
    p = nueva()
    poner(p, (17, 17), ABAJO)
    assert p.iniciar_accion('picar') is False
    assert p.tomar_eventos() == [('mensaje', 'Necesitas una pala'), ('sonido', 'error')]


# --- esculcar ---

def test_esculcar_tarda_y_da_el_objeto():
    p = nueva()
    poner(p, (25, 13), ARRIBA)
    esperado = p.botin.contenido(12 * 46 + 25)
    una = accion(p, 'esculcar')
    assert (una['x'], una['y']) == (25, 12) and not una['ilegal'] and una['bloqueo'] == ''
    assert p.iniciar_accion('esculcar')
    correr(p, 0.85)
    assert p.accion_en_curso['progreso'] < 1 and en_bolso(p) == []
    correr(p, 0.1)
    assert p.accion_en_curso is None and en_bolso(p) == [esperado] and p.mapa.esculcado(25, 12)
    assert accion(p, 'esculcar')['bloqueo'] and not p.iniciar_accion('esculcar')


def test_esculcar_con_el_bolso_lleno_deja_el_objeto():
    p = nueva()
    dar(p, 'media', 'media', 'media', 'media', 'media', 'media')
    poner(p, (25, 13), ARRIBA)
    p.tomar_eventos()
    hacer(p, 'esculcar')
    assert not p.mapa.esculcado(25, 12) and len(p.bolso.casillas) == 6
    assert 'error' in tipos(p, 'sonido')
    p.bolso.tomar(0)
    hacer(p, 'esculcar')
    assert p.mapa.esculcado(25, 12) and len(p.bolso.casillas) == 6


def test_moverse_cancela_la_accion():
    p = nueva()
    poner(p, (25, 13), ARRIBA)
    p.iniciar_accion('esculcar')
    correr(p, 0.5)
    correr(p, 0.1, 0, 1)
    assert p.accion_en_curso is None and p.jugador.y > 13.5
    correr(p, 1)
    assert en_bolso(p) == []


def test_soltar_tarde_el_joystick_no_cancela():
    p = nueva()
    poner(p, (25, 13), ARRIBA)
    p.iniciar_accion('esculcar')
    correr(p, 0.2, 0, 1)
    assert p.accion_en_curso and p.jugador.y == 13.5
    correr(p, 1)
    assert len(en_bolso(p)) == 1


def test_esculcar_a_la_vista_en_zona_ajena_suma_30_una_vez():
    p = nueva()
    poner_hora(p, 1000)
    poner(p, (8, 18), DERECHA)
    un_guardia(p, 8.5, 13.5, ABAJO)
    assert accion(p, 'esculcar')['ilegal']
    p.iniciar_accion('esculcar')
    correr(p, 0.5)
    assert cerca(p.sospecha, 30 + 14 * 0.5, 0.1)


def test_esculcar_a_la_vista_en_zona_permitida_no_suma():
    p = nueva()
    poner(p, (25, 13), ARRIBA)
    un_guardia(p, 21.5, 13.5, DERECHA)
    hacer(p, 'esculcar')
    assert p.sospecha == 0


# --- cama ---

def test_dormir_solo_de_noche():
    p = nueva()
    poner_hora(p, 1250)
    poner(p, (17, 17), IZQUIERDA)
    assert accion(p, 'dormir')['bloqueo'] and not p.iniciar_accion('dormir')
    poner_hora(p, 1275)
    p.energia = 4.0
    assert p.iniciar_accion('dormir')
    assert p.dia == 2 and p.minuto == 360 and p.energia == 100
    assert 'dormir' in tipos(p, 'sonido')


def test_no_duerme_con_el_hueco_a_la_vista_ni_perseguido():
    p = de_noche((17, 17), IZQUIERDA)
    p.cama_muneco = False
    abrir_hueco(p, tapado=False)
    assert accion(p, 'dormir')['bloqueo']
    p.tunel.tapado = True
    assert not accion(p, 'dormir')['bloqueo']
    p.vigilancia.persecucion = True
    assert accion(p, 'dormir')['bloqueo']


def test_dormir_baja_la_sospecha_como_la_noche_completa():
    p = de_noche((17, 17), IZQUIERDA)
    p.cama_muneco = False
    p.vigilancia.sospecha = 99.0
    p.iniciar_accion('dormir')
    assert p.sospecha == 0


def test_poner_y_quitar_muneco():
    p = de_noche((17, 17), IZQUIERDA)
    p.cama_muneco = False
    assert accion(p, 'poner_muneco')['bloqueo'] == 'Necesitas un muñeco'
    dar(p, 'muneco')
    assert p.iniciar_accion('poner_muneco') and p.cama_muneco and en_bolso(p) == []
    assert accion(p, 'dormir') is None
    dar(p, 'media', 'media', 'media', 'media', 'media', 'media')
    assert not p.iniciar_accion('quitar_muneco') and p.cama_muneco
    p.bolso.tomar(0)
    assert p.iniciar_accion('quitar_muneco') and not p.cama_muneco and 'muneco' in en_bolso(p)


# --- comida, trabajo y charla ---

def test_comer_una_vez_por_comida():
    p = nueva()
    poner(p, (17, 24), ARRIBA)
    assert not p.iniciar_accion('comer')
    poner_hora(p, 460)
    p.energia = 50.0
    assert p.iniciar_accion('comer') and p.energia == 85
    assert not p.iniciar_accion('comer') and p.energia == 85
    poner_hora(p, 720)
    assert p.iniciar_accion('comer') and p.energia == 100


def test_trabajar_paga_cansa_y_tiene_cuota():
    p = nueva()
    poner_hora(p, 600)
    poner(p, (34, 24), ABAJO)
    p.vigilancia.sospecha = 90.0
    for pieza in range(1, 6):
        hacer(p, 'trabajar')
        assert p.piezas_hoy == pieza and p.pesos == 10 + 6 * pieza
    assert cerca(p.energia, 85)
    antes = p.sospecha
    hacer(p, 'trabajar')
    assert p.piezas_hoy == 6 and antes - p.sospecha > 15
    assert not p.iniciar_accion('trabajar') and p.pesos == 46


def test_trabajar_con_tres_de_energia_exactos():
    p = nueva()
    poner_hora(p, 600)
    poner(p, (34, 24), ABAJO)
    p.energia = 2.99
    assert not p.iniciar_accion('trabajar')
    p.energia = 3.0
    hacer(p, 'trabajar')
    assert p.energia == 0
    poner_hora(p, 1000)
    p.energia = 50.0
    assert accion(p, 'trabajar')['bloqueo']


def test_hablar_rota_las_frases():
    p = nueva()
    preso = p.presos[0]
    poner(p, (int(preso.x) + 1, int(preso.y)), IZQUIERDA)
    preso.espera = 99.0
    frases = []
    for _ in range(5):
        assert p.iniciar_accion('hablar')
        frases.append(tipos(p, 'dialogo')[0])
    assert frases[0][0] == 'Don Efraín' and frases[0] == frases[4] and frases[0] != frases[1]


def test_hablar_solo_de_cerca():
    p = nueva()
    preso = p.presos[0]
    for distancia, puede in ((1.5, True), (1.51, False)):
        p.jugador.colocar(preso.x, preso.y + distancia)
        assert (accion(p, 'hablar') is not None) == puede


def test_chucho_atiende_la_chaza_en_patio_y_libre():
    p = nueva()
    poner(p, (37, 30), ARRIBA)
    assert accion(p, 'hablar') is None and accion(p, 'comprar')['bloqueo'] == 'Vuelve en patio o tiempo libre'
    for minuto in (810, 990):
        poner_hora(p, minuto)
        for preso in p.presos:
            preso.colocar(7.5, 9.5)
        p.pesos = 100
        assert accion(p, 'comprar')['bloqueo'] == 'Chucho ya viene' and not p.comprar(0)
        for _ in range(1200):                   # 60 s
            p.actualizar(CUADRO, 0, 0)
            if not accion(p, 'comprar')['bloqueo']:
                break
        p.tomar_eventos()
        assert p.iniciar_accion('hablar') and tipos(p, 'dialogo')[0][0] == 'Chucho'
        assert p.iniciar_accion('comprar') and ('abrir', 'tienda') in p.tomar_eventos()
        assert p.comprar(0)


# --- puertas y malla ---

def test_ganzua_abre_y_se_gasta():
    p = de_noche((18, 16), ARRIBA)
    assert accion(p, 'ganzua')['bloqueo'] == 'Necesitas una ganzúa' and accion(p, 'ganzua')['ilegal']
    dar(p, 'ganzua')
    hacer(p, 'ganzua')
    assert p.mapa.puerta_abierta(18, 15) and p.bolso.casillas[0] == ['ganzua', 3]
    assert accion(p, 'ganzua') is None


def test_la_ganzua_desaparece_en_su_ultimo_uso():
    p = de_noche((18, 16), ARRIBA)
    dar(p, 'ganzua')
    p.bolso.casillas[0][1] = 1
    hacer(p, 'ganzua')
    assert en_bolso(p) == [] and p.mapa.puerta_abierta(18, 15)


def test_cortar_malla_cuesta_seis_y_solo_de_noche():
    p = de_noche((15, 36), ABAJO)
    assert accion(p, 'cortar')['bloqueo'] == 'Necesitas un cortafrío'
    dar(p, 'cortafrio')
    p.energia = 5.99
    assert accion(p, 'cortar')['bloqueo']
    p.energia = 6.0
    p.rutina.poner(1000.0)
    assert 'torres' in accion(p, 'cortar')['bloqueo']
    p.rutina.poner(float(NOCHE))
    assert p.iniciar_accion('cortar')
    correr(p, 2.9)
    assert not p.mapa.malla_cortada(15, 37)
    correr(p, 0.2)
    assert p.mapa.malla_cortada(15, 37) and p.energia == 0 and p.bolso.casillas[0] == ['cortafrio', 2]


def test_acto_ilegal_a_la_vista_dispara_la_persecucion():
    p = de_noche((15, 36), ABAJO)
    dar(p, 'cortafrio')
    p.iniciar_accion('cortar')
    un_guardia(p, 11.5, 36.5, DERECHA)
    p.actualizar(CUADRO, 0, 0)
    assert p.sospecha == 100 and p.persecucion


def test_picar_a_la_vista_de_dia_tambien():
    p = nueva()
    dar(p, 'pala')
    poner(p, (18, 18), IZQUIERDA)
    un_guardia(p, 18.5, 14.5, ABAJO)
    p.iniciar_accion('picar')
    p.actualizar(CUADRO, 0, 0)
    assert p.persecucion


# --- hueco y túnel ---

def test_picar_tres_golpes():
    p = nueva()
    dar(p, 'pala')
    poner(p, (17, 17), ABAJO)
    for golpe in (1, 2, 3):
        hacer(p, 'picar')
        assert p.tunel.golpes == golpe and p.bolso.casillas[0] == ['pala', 12 - golpe]
        assert cerca(p.energia, 100 - 3 * golpe)
    assert p.tunel.abierto and p.tunel.cavadas == [(17, 18)] and accion(p, 'picar') is None
    assert accion(p, 'bajar') and accion(p, 'tapar')['bloqueo'] == 'Necesitas un tapete'


def test_picar_con_tres_de_energia_exactos():
    p = nueva()
    dar(p, 'pala')
    poner(p, (17, 17), ABAJO)
    p.energia = 2.9
    assert not p.iniciar_accion('picar')
    p.energia = 3.0
    hacer(p, 'picar')
    assert p.energia == 0 and p.tunel.golpes == 1


def test_primer_golpe_sin_tapete_advierte():
    p = nueva()
    dar(p, 'pala')
    poner(p, (17, 17), ABAJO)
    p.tomar_eventos()
    hacer(p, 'picar')
    assert [m for m in tipos(p, 'mensaje') if 'tapete' in m]


def test_tapar_y_destapar_devuelve_el_tapete():
    p = nueva()
    abrir_hueco(p, tapado=False)
    poner(p, (17, 17), ABAJO)
    dar(p, 'tapete')
    assert p.iniciar_accion('tapar') and p.tunel.tapado and en_bolso(p) == []
    assert p.iniciar_accion('destapar') and not p.tunel.tapado and en_bolso(p) == ['tapete']


def test_no_se_pica_ni_se_tapa_un_piso_intacto():
    p = nueva()
    dar(p, 'tapete')
    poner(p, (17, 17), ABAJO)
    assert accion(p, 'tapar') is None and accion(p, 'bajar') is None and not p.tunel.a_la_vista


def test_bajar_y_subir_con_el_tapete_puesto():
    p = nueva()
    abrir_hueco(p)
    poner(p, (17, 17), ABAJO)
    assert p.iniciar_accion('bajar')
    assert p.jugador.capa == 1 and (p.jugador.x, p.jugador.y) == (17.5, 18.5) and p.tunel.tapado
    assert p.iniciar_accion('subir') and p.jugador.capa == 0


def test_cavar_con_cinco_de_energia_exactos():
    p = nueva()
    abrir_hueco(p)
    dar(p, 'pala')
    poner(p, (17, 18), IZQUIERDA, 1)
    p.energia = 4.99
    assert accion(p, 'cavar')['bloqueo']
    p.energia = 5.0
    una = accion(p, 'cavar')
    assert (una['x'], una['y']) == (16, 18) and not una['bloqueo'] and not una['ilegal']
    hacer(p, 'cavar')
    assert p.tunel.es_cavada(16, 18) and p.energia == 0 and p.bolso.casillas[0] == ['pala', 11]


def test_no_cava_sin_pala_ni_en_roca_ni_en_el_borde():
    p = nueva()
    abrir_hueco(p)
    poner(p, (17, 18), IZQUIERDA, 1)
    assert accion(p, 'cavar')['bloqueo'] == 'Necesitas una pala'
    dar(p, 'pala')
    p.tunel.cavar(13, 18)
    poner(p, (13, 18), IZQUIERDA, 1)
    assert 'roca' in accion(p, 'cavar')['bloqueo']
    p.tunel.cavar(1, 20)
    poner(p, (1, 20), IZQUIERDA, 1)
    assert accion(p, 'cavar')['bloqueo'] and not p.iniciar_accion('cavar')


def test_la_pala_se_gasta_en_el_uso_doce():
    p = nueva()
    abrir_hueco(p)
    dar(p, 'pala')
    p.bolso.casillas[0][1] = 1
    poner(p, (17, 18), IZQUIERDA, 1)
    hacer(p, 'cavar')
    assert en_bolso(p) == [] and OBJETOS['pala']['usos'] == 12


def test_salir_por_el_tunel_solo_bajo_afuera():
    p = nueva()
    p.tunel.cavar(2, 20)
    p.tunel.cavar(1, 20)
    poner(p, (2, 20), IZQUIERDA, 1)
    assert accion(p, 'salir') is None
    poner(p, (1, 20), IZQUIERDA, 1)
    assert p.acciones()[0]['id'] == 'salir' and p.iniciar_accion('salir')
    assert p.estado == 'libre' and p.resumen['ruta'] == 'tunel'


def test_salir_por_la_malla_al_pisar_afuera():
    p = de_noche((15, 41))
    p.mapa.cortar(15, 41)
    p.actualizar(CUADRO, 0, 0)
    assert p.estado == 'jugando'
    correr(p, 0.2, 0, 1)
    assert p.estado == 'libre' and p.resumen == {'ruta': 'malla', 'dias': 1, 'atrapado': 0, 'puntaje': 2000}
    eventos = p.tomar_eventos()
    assert ('fin', 'libre') in eventos and ('sonido', 'victoria') in eventos
    assert p.acciones() == [] and p.objetivo() is None
    minuto = p.minuto
    correr(p, 1, 1, 0)
    assert p.minuto == minuto
