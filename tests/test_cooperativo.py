"""Las reglas de 1 a 4 jugadores en la misma cárcel (la tabla está en docs/COOPERATIVO.md)."""
import json

from ayudas import (
    ABAJO, CUADRO, DERECHA, IZQUIERDA, NOMBRES, PATIO, abrir_hueco, accion, acostar, correr_grupo, dar, en_bolso,
    es_error_de_valor, hacer_en_grupo, nuevo_grupo, poner, poner_hora, tipos, un_guardia, vaciar_eventos,
)
from bot import Grupo
from juego.datos.mapa_patio4 import CALABOZOS, HUECO, INICIOS, LITERAS
from juego.nucleo.partida import Partida
from juego.nucleo.vigilancia import mover_guardias

NOCHE = 1300
MEDIODIA = 1000


def mensajes(vista):
    return ' / '.join(tipos(vista, 'mensaje'))


def atrapar(p, i):
    p.vista(i)._atrapar()


# --- Crear el grupo ------------------------------------------------------------------------

def test_cada_jugador_tiene_su_vista():
    for cuantos in (1, 2, 3, 4):
        p = nuevo_grupo(cuantos)
        assert p.vista(0) is p
        for i in range(cuantos):
            vista = p.vista(i)
            assert vista.yo == i and vista.nombre == NOMBRES[i]
            assert [otro.i for otro in vista.companeros] == [n for n in range(cuantos) if n != i]
            assert (int(vista.jugador.x), int(vista.jugador.y)) == INICIOS[i]
            assert vista.zona == 'celda_propia' and vista.estado == 'jugando'
        assert p.vista(cuantos) is None


def test_un_jugador_solo_es_la_partida_de_siempre():
    p = Partida.nueva(3)
    assert p.yo == 0 and p.companeros == [] and p.nombre == 'Tú' and p.escondite.capacidad == 10
    assert len(p.camas) == 1 and p.camas[0]['nivel'] == 0
    assert p.a_dict()['version'] == 1


def test_pedir_una_vista_que_no_existe():
    p = nuevo_grupo(2)
    for i in (-1, 2, 9, None, '0', 1.5, True, [0]):
        assert p.vista(i) is None


def test_no_caben_mas_de_cuatro():
    p = Partida.nueva(1, ('A', 'B', 'C', 'D', 'E', 'F'))
    assert len(p.presentes) == 4 and p.sumar_jugador('G') == -1 and len(p.presentes) == 4


def test_los_nombres_se_limpian_y_no_se_repiten():
    p = Partida.nueva(1, ('  Ana\n', 'Ana', 'Un nombre larguísimo', '\u200b'))
    nombres = [p.vista(i).nombre for i in range(4)]
    assert nombres[0] == 'Ana' and nombres[1] == 'Ana 2' and nombres[3] == 'Preso 4'
    assert nombres[2] == 'Un nombre la'
    p = Partida.nueva(1, (None, 7))
    assert [p.vista(i).nombre for i in range(2)] == ['Preso 1', 'Preso 2']


# --- Celda ---------------------------------------------------------------------------------

def test_dos_jugadores_comparten_litera():
    p = nuevo_grupo(2)
    assert [(c['x'], c['y'], c['nivel'], c['jugador']) for c in p.camas] == [(16, 16, 0, 0), (16, 16, 1, 1)]
    assert not p.mapa.segunda_litera and p.mapa.esta_libre(19.5, 16.5)


def test_con_tres_hay_otra_litera_y_es_solida():
    p = nuevo_grupo(3)
    x, y = LITERAS[1]
    assert (p.camas[2]['x'], p.camas[2]['y'], p.camas[2]['nivel']) == (x, y, 0)
    assert not p.mapa.esta_libre(x + 0.5, y + 0.5) and not p.mapa.esta_libre(x + 0.5, y + 1.5)
    poner(p, (18, 16))
    correr_grupo(p, 1, ((1, 0),))
    assert p.jugador.x < x
    p.retirar_jugador(1)
    assert not p.mapa.segunda_litera and p.mapa.esta_libre(x + 0.5, y + 0.5)
    assert p.vista(2).cama == LITERAS[0]        # quedan dos: caben en una


def test_la_litera_nueva_no_atrapa_a_nadie():
    p = nuevo_grupo(2)
    poner(p, LITERAS[1])
    poner(p.vista(1), (LITERAS[1][0], LITERAS[1][1] + 1))
    p.sumar_jugador('Caro')
    for i in range(3):
        jugador = p.vista(i).jugador
        assert p.mapa.esta_libre(jugador.x, jugador.y)


# --- De cada uno y de todos ----------------------------------------------------------------

def test_cada_uno_tiene_lo_suyo():
    p = nuevo_grupo(2)
    uno, otro = p.vista(0), p.vista(1)
    dar(otro, 'pala')
    otro.pesos += 30
    otro.cansar(40)
    otro.vigilancia.sumar(50)
    assert en_bolso(uno) == [] and uno.pesos == 10 and uno.energia == 100 and uno.sospecha == 0
    poner(otro, PATIO)
    assert uno.zona == 'celda_propia' and otro.zona == 'patio'


def test_cada_uno_camina_con_su_joystick():
    p = nuevo_grupo(2)
    poner(p, PATIO)
    poner(p.vista(1), PATIO)
    correr_grupo(p, 0.5, ((1, 0), (-1, 0)))
    assert p.jugador.x > PATIO[0] + 2 and p.vista(1).jugador.x < PATIO[0] - 1
    assert p.jugador.moviendo and p.vista(1).jugador.moviendo


def test_mandos_que_no_sirven_dejan_quieto():
    p = nuevo_grupo(4)
    antes = [(p.vista(i).jugador.x, p.vista(i).jugador.y) for i in range(4)]
    for mandos in ((), (None, 'ab', (1,), 5), ((0, 0), ('x', None), (float('nan'), 0), ([], {})),
                   ((0, 0), (0, 0), (0, 0), (0, 0), (1, 1))):
        correr_grupo(p, 0.2, mandos)
    assert [(p.vista(i).jugador.x, p.vista(i).jugador.y) for i in range(4)] == antes
    poner(p.vista(1), PATIO)
    correr_grupo(p, 0.2, ((0, 0), (1e300, 0)))
    assert p.vista(1).jugador.x < PATIO[0] + 2      # a la velocidad de siempre


def test_cada_uno_come_lo_suyo():
    p = nuevo_grupo(2)
    poner_hora(p, 460)
    poner(p, (17, 24), ABAJO)
    p.cansar(60)
    p.vista(1).cansar(60)
    hacer_en_grupo(p, 0, 'comer')
    assert p.ya_comio and not p.vista(1).ya_comio and p.energia > 60 > p.vista(1).energia


def test_solo_responde_quien_falto():
    p = nuevo_grupo(2)
    poner_hora(p, 700)
    poner(p, (33, 24))
    correr_grupo(p, 2.5)
    p.rutina.poner(p.rutina.fin - 0.1)
    p.actualizar_todos(CUADRO, ())
    assert p.sospecha == 0 and p.vista(1).sospecha > 0


def test_el_botin_y_la_tienda_son_de_todos():
    p = nuevo_grupo(2)
    poner(p, (24, 12), DERECHA)
    poner(p.vista(1), (24, 12), DERECHA)
    hacer_en_grupo(p, 0, 'esculcar')
    assert len(p.bolso.casillas) == 1
    assert accion(p.vista(1), 'esculcar')['bloqueo'] and not p.vista(1).iniciar_accion('esculcar')
    assert p.vista(1).tienda()[0]['id'] == p.tienda()[0]['id']


def test_dos_esculcan_lo_mismo_y_solo_uno_lo_encuentra():
    p = nuevo_grupo(2)
    for i in (0, 1):
        poner(p.vista(i), (24, 12), DERECHA)
        assert p.vista(i).iniciar_accion('esculcar')
    correr_grupo(p, 1.5)
    assert len(p.bolso.casillas) + len(p.vista(1).bolso.casillas) == 1
    assert p.accion_en_curso is None and p.vista(1).accion_en_curso is None


def test_el_escondite_crece_con_el_grupo():
    for cuantos, capacidad in ((1, 10), (2, 14), (3, 18), (4, 22)):
        assert nuevo_grupo(cuantos).escondite.capacidad == capacidad


def test_lo_que_uno_guarda_otro_lo_saca():
    p = nuevo_grupo(2)
    dar(p, 'cinta')
    for i in (0, 1):
        poner(p.vista(i), (18, 18))
    assert p.guardar(0) and p.vista(1).sacar(0)
    assert en_bolso(p) == [] and en_bolso(p.vista(1)) == ['cinta'] and not p.escondite.casillas
    assert not p.sacar(0)       # ya no está


def test_dos_cavan_lo_mismo_y_solo_una_pala_se_gasta():
    p = nuevo_grupo(2)
    abrir_hueco(p)
    for i in (0, 1):
        vista = p.vista(i)
        dar(vista, 'pala')
        poner(vista, HUECO, ABAJO, capa=1)
        assert vista.iniciar_accion('cavar')
    correr_grupo(p, 2.5)
    assert len(p.tunel.cavadas) == 2
    assert sorted([p.bolso.casillas[0][1], p.vista(1).bolso.casillas[0][1]]) == [11, 12]
    assert sorted([p.energia > 99, p.vista(1).energia > 99]) == [False, True]


def test_entre_dos_se_pica_mas_rapido():
    p = nuevo_grupo(2)
    for i in (0, 1):
        dar(p.vista(i), 'pala')
        poner(p.vista(i), (HUECO[0] - 1, HUECO[1]), DERECHA)
        assert p.vista(i).iniciar_accion('picar')
    correr_grupo(p, 1.6)
    assert p.tunel.golpes == 2
    for i in (0, 1):
        assert p.vista(i).iniciar_accion('picar')
    correr_grupo(p, 1.6)
    assert p.tunel.golpes == 3 and p.tunel.abierto
    assert p.accion_en_curso is None and p.vista(1).accion_en_curso is None


# --- Guardias ------------------------------------------------------------------------------

def dos_en_el_patio(x0, x1, guardia_x=20.5):
    """Un guardia en el patio que mira a la derecha y dos jugadores en su misma fila."""
    p = nuevo_grupo(2, guardias=True)
    poner_hora(p, MEDIODIA)
    guardia = un_guardia(p, guardia_x, 33.5, DERECHA)
    poner(p, (x0, 33))
    poner(p.vista(1), (x1, 33))
    vaciar_eventos(p)
    return p, guardia


def test_la_sospecha_es_de_quien_la_hizo():
    p, _ = dos_en_el_patio(24, 12)
    p.vista(1).vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert p.vista(1).persecucion and not p.persecucion and p.sospecha == 0
    assert 'alerta' in tipos(p.vista(1), 'sonido') and 'alerta' not in tipos(p, 'sonido')


def test_persigue_al_que_ve_mas_cerca():
    p, guardia = dos_en_el_patio(25, 23)
    p.vigilancia.alarmar()
    p.vista(1).vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert p.visto and p.vista(1).visto and guardia.objetivo == 1


def test_solo_atrapa_al_que_alcanza():
    p, _ = dos_en_el_patio(26, 23)
    p.vigilancia.alarmar()
    p.vista(1).vigilancia.alarmar()
    for _ in range(int(4 / CUADRO)):
        if p.vista(1).estado == 'calabozo':
            break
        p.actualizar_todos(CUADRO, ((1, 0),))
    assert p.vista(1).estado == 'calabozo' and p.estado == 'jugando' and p.persecucion


def test_sigue_al_que_ve_y_no_el_rastro_del_otro():
    p, guardia = dos_en_el_patio(16, 25)
    p.vigilancia.alarmar()              # a este no lo ve: está a su espalda, más cerca
    p.vista(1).vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert not p.visto and p.vista(1).visto and guardia.objetivo == 1


def test_sin_ver_a_nadie_sigue_el_ultimo_rastro():
    p, guardia = dos_en_el_patio(16, 13)
    for i in (0, 1):
        p.vista(i).vigilancia.alarmar()
        p.vista(i).vigilancia.actualizar(CUADRO, p.vista(i).jugador, 'prohibido', [])
    guardia.empezar_a_perseguir()
    guardia.objetivo = 1                # el otro está más cerca, pero venía detrás de este
    mover_guardias(CUADRO, p.guardias, p.presentes, p.momento, p.mapa, p.rutas, p.azar)
    assert guardia.objetivo == 1


def test_perder_a_uno_no_suelta_al_otro():
    p, guardia = dos_en_el_patio(24, 12)
    p.vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert guardia.objetivo == 0
    estado = guardia.estado
    p.vista(1).vigilancia.alarmar()
    p.vista(1).vigilancia.terminar()
    assert guardia.objetivo == 0 and guardia.estado == estado and p.persecucion


def test_cuatro_perseguidos_a_la_vez():
    p = nuevo_grupo(4, guardias=True)
    poner_hora(p, MEDIODIA)
    for i in range(4):
        poner(p.vista(i), (12 + 5 * i, 33))
        p.vista(i).vigilancia.alarmar()
    correr_grupo(p, 5, ((1, 0), (0, 1), (-1, 0), (0, -1)))
    assert p.minuto > MEDIODIA


# --- Muñecos y revisiones ------------------------------------------------------------------

def pasar_ronda(p):
    """Un guardia se para frente a la celda, sin ver adentro."""
    un_guardia(p, 18.5, 13.5, IZQUIERDA)
    vaciar_eventos(p)
    p.actualizar_todos(CUADRO, ())


def test_la_ronda_alarma_por_cada_ausente_sin_muneco():
    p = nuevo_grupo(3, guardias=True)
    poner_hora(p, NOCHE)
    p.vista(1).cama_muneco = True
    poner(p.vista(1), (38, 26))
    poner(p.vista(2), (38, 26))
    pasar_ronda(p)
    assert [p.vista(i).persecucion for i in range(3)] == [False, False, True]
    assert [p.vista(i).sospecha for i in range(2)] == [0, 0]


def test_el_muneco_va_en_la_cama_propia():
    p = nuevo_grupo(3)
    poner_hora(p, NOCHE)
    dar(p, 'muneco')
    x, y = LITERAS[1]
    poner(p, (x - 1, y), DERECHA)
    assert not [a for a in p.acciones() if a['x'] == x]     # esa es de Caro
    poner(p, (17, 16), IZQUIERDA)
    hacer_en_grupo(p, 0, 'poner_muneco')
    assert [cama['muneco'] for cama in p.camas] == [True, False, False]


def test_la_requisa_castiga_al_dueno_del_muneco_y_del_hueco_a_todos():
    p = nuevo_grupo(2)
    poner_hora(p, 595)
    p.vista(1).cama_muneco = True
    correr_grupo(p, 2)
    assert p.sospecha == 0 and p.vista(1).sospecha > 0 and not p.vista(1).cama_muneco
    p = nuevo_grupo(2)
    poner_hora(p, 595)
    abrir_hueco(p, tapado=False)
    correr_grupo(p, 2)
    assert p.sospecha > 40 and p.vista(1).sospecha > 40 and not p.tunel.abierto


def test_si_descubren_el_hueco_salen_todos_los_que_estaban_dentro():
    p = nuevo_grupo(3)
    abrir_hueco(p)
    for i in (1, 2):
        poner(p.vista(i), HUECO, capa=1)
    p.descubrir_hueco()
    assert [p.vista(i).jugador.capa for i in range(3)] == [0, 0, 0] and not p.tunel.cavadas


# --- Dormir --------------------------------------------------------------------------------

def test_quien_se_acuesta_espera_a_los_demas():
    p = nuevo_grupo(3)
    poner_hora(p, NOCHE)
    vaciar_eventos(p)
    acostar(p, 1)
    assert p.vista(1).durmiendo and p.dia == 1 and p.esperando == ['Ana', 'Caro']
    assert p.vista(1).acciones() == [] and p.camas[1]['durmiendo']
    assert 'Ana, Caro' in mensajes(p.vista(1)) and 'Beto' in mensajes(p)
    minuto = p.minuto
    correr_grupo(p, 2)
    assert p.minuto > minuto and p.dia == 1 and p.vista(1).durmiendo


def test_la_noche_se_salta_cuando_todos_se_acuestan():
    p = nuevo_grupo(4)
    poner_hora(p, NOCHE)
    for i in range(4):
        p.vista(i).cansar(70)
    for i in range(4):
        assert p.dia == 1
        acostar(p, i)
    assert p.dia == 2 and p.minuto == 360 and p.esperando == list(NOMBRES)
    assert [p.vista(i).energia for i in range(4)] == [100] * 4 and not p.durmiendo


def test_moverse_es_levantarse():
    p = nuevo_grupo(2)
    poner_hora(p, NOCHE)
    acostar(p, 0)
    correr_grupo(p, 0.5)
    assert p.durmiendo
    correr_grupo(p, 0.1, ((1, 0),))
    assert not p.durmiendo and 'Ana' in p.esperando
    acostar(p, 1)
    assert p.dia == 1


def test_de_dia_o_buscado_no_se_acuesta():
    p = nuevo_grupo(2)
    poner(p, (17, 16), IZQUIERDA)
    assert not p.iniciar_accion('dormir') and not p.durmiendo
    poner_hora(p, NOCHE)
    p.vigilancia.persecucion = True
    assert not p.iniciar_accion('dormir') and not p.durmiendo


def test_solo_cuentan_los_que_siguen_en_juego():
    p = nuevo_grupo(3)
    poner_hora(p, NOCHE)
    atrapar(p, 1)
    p.vista(2).liberar('tunel')
    assert p.esperando == ['Ana']
    acostar(p, 0)
    assert p.dia == 2 and p.vista(1).estado == 'jugando' and p.vista(2).estado == 'libre'


def test_si_cae_el_que_faltaba_amanece():
    p = nuevo_grupo(2)
    poner_hora(p, NOCHE)
    acostar(p, 0)
    poner(p.vista(1), PATIO)
    atrapar(p, 1)
    p.actualizar_todos(CUADRO, ())
    assert p.dia == 2 and p.vista(1).estado == 'jugando' and p.energia == 100


def test_si_se_va_el_que_faltaba_amanece():
    p = nuevo_grupo(2)
    poner_hora(p, NOCHE)
    acostar(p, 0)
    p.retirar_jugador(1)
    p.actualizar_todos(CUADRO, ())
    assert p.dia == 2


def test_una_alarma_despierta():
    p = nuevo_grupo(2)
    poner_hora(p, NOCHE)
    acostar(p, 0)
    p.vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert p.persecucion and not p.durmiendo


# --- Calabozo ------------------------------------------------------------------------------

def test_el_atrapado_espera_y_los_demas_siguen():
    p = nuevo_grupo(2)
    poner_hora(p, MEDIODIA)
    dar(p.vista(1), 'pala', 'cinta')
    vaciar_eventos(p)
    atrapar(p, 1)
    vista = p.vista(1)
    assert vista.estado == 'calabozo' and vista.resumen['perdidos'] == ['pala'] and en_bolso(vista) == ['cinta']
    assert (int(vista.jugador.x), int(vista.jugador.y)) == CALABOZOS[1]
    assert tipos(vista, 'fin') == ['calabozo'] and 'Beto' in mensajes(p)
    vista.continuar()
    correr_grupo(p, 3, ((0, 0), (1, 0)))
    assert p.dia == 1 and vista.estado == 'calabozo' and (int(vista.jugador.x), int(vista.jugador.y)) == CALABOZOS[1]
    assert vista.acciones() == [] and not vista.usar(0) and not vista.botar(0)


def test_a_las_seis_sale_del_calabozo():
    p = nuevo_grupo(2)
    poner_hora(p, 1795)
    atrapar(p, 1)
    correr_grupo(p, 2)
    vista = p.vista(1)
    assert p.dia == 2 and vista.estado == 'jugando' and vista.zona == 'celda_propia' and vista.resumen is None
    assert vista.energia == 60 and vista.veces_atrapado == 1 and p.veces_atrapado == 0


def test_si_caen_todos_amanece_enseguida():
    p = nuevo_grupo(3)
    poner_hora(p, MEDIODIA)
    for i in range(3):
        atrapar(p, i)
    correr_grupo(p, 1)
    assert p.dia == 1
    correr_grupo(p, 1.5)
    assert p.dia == 2 and [p.vista(i).estado for i in range(3)] == ['jugando'] * 3


def test_con_todos_en_el_calabozo_se_puede_apurar():
    p = nuevo_grupo(2)
    atrapar(p, 0)
    assert not p.ejecutar(1, ['continuar'])
    atrapar(p, 1)
    assert p.ejecutar(1, ['continuar'])
    assert p.dia == 2 and p.estado == 'jugando' and p.vista(1).estado == 'jugando'


# --- Fugarse -------------------------------------------------------------------------------

def test_el_que_se_fuga_mira_y_la_partida_sigue():
    p = nuevo_grupo(2)
    vaciar_eventos(p)
    p.vista(1).liberar('tunel')
    assert p.vista(1).estado == 'libre' and p.vista(1).resumen['ruta'] == 'tunel' and not p.terminada
    assert 'Beto' in mensajes(p)
    minuto = p.minuto
    correr_grupo(p, 1)
    assert p.minuto > minuto and p.vista(1).acciones() == [] and not p.vista(1).iniciar_accion('escondite')
    p.liberar('malla')
    assert p.terminada
    minuto = p.minuto
    correr_grupo(p, 3)
    assert p.minuto == minuto and p.dia == 1


def test_el_anfitrion_se_fuga_y_los_demas_juegan():
    p = nuevo_grupo(2)
    p.liberar('malla')
    poner(p.vista(1), PATIO)
    correr_grupo(p, 0.5, ((0, 0), (1, 0)))
    assert p.vista(1).jugador.x > PATIO[0] + 1 and not p.terminada


def test_uno_libre_y_otro_en_el_calabozo_no_se_traba():
    p = nuevo_grupo(2)
    p.vista(1).liberar('tunel')
    atrapar(p, 0)
    correr_grupo(p, 3)
    assert p.dia == 2 and p.estado == 'jugando' and p.vista(1).estado == 'libre'


def test_se_puede_salir_por_la_malla_en_grupo():
    p = nuevo_grupo(2)
    poner_hora(p, NOCHE)
    p.mapa.cortar(15, 41)
    poner(p.vista(1), (15, 41))
    correr_grupo(p, 1, ((0, 0), (0, 1)))
    assert p.vista(1).estado == 'libre' and p.vista(1).resumen['ruta'] == 'malla' and p.estado == 'jugando'


# --- Irse y entrar tarde -------------------------------------------------------------------

def test_lo_del_que_se_va_queda_en_el_escondite():
    p = nuevo_grupo(3)
    dar(p.vista(1), 'pala', 'cinta')
    p.vista(1).cama_muneco = True
    vaciar_eventos(p)
    p.retirar_jugador(1)
    assert sorted([casilla[0] for casilla in p.escondite.casillas]) == ['cinta', 'muneco', 'pala']
    assert p.vista(1) is None and p.vista(2).nombre == 'Caro' and p.vista(2).yo == 2
    assert 'Beto' in mensajes(p) and 'Beto' in mensajes(p.vista(2))
    correr_grupo(p, 1, ((0, 0), (0, 0), (1, 0)))


def test_al_irse_no_se_pierde_lo_que_ya_estaba_guardado():
    p = nuevo_grupo(2, guardias=True)
    for _ in range(13):
        assert p.escondite.agregar('media')
    dar(p.vista(1), 'pala', 'tubo')
    p.retirar_jugador(1)
    assert len(p.escondite.casillas) == 14 and p.escondite.casillas[13][0] == 'pala'
    assert p.escondite.lleno and not p.escondite.agregar('jabon')
    copia = Partida.desde_dict(json.loads(json.dumps(p.a_dict())))
    assert sin_azar(copia.a_dict()) == sin_azar(p.a_dict())


def test_nadie_puede_retirar_al_anfitrion_ni_a_quien_no_esta():
    p = nuevo_grupo(2)
    for i in (0, 2, -1, None, 'x', True):
        p.retirar_jugador(i)
    assert len(p.presentes) == 2


def test_irse_en_plena_persecucion_la_termina():
    p, guardia = dos_en_el_patio(24, 23)
    p.vista(1).vigilancia.alarmar()
    p.actualizar_todos(CUADRO, ())
    assert guardia.objetivo == 1
    p.retirar_jugador(1)
    correr_grupo(p, 2)
    assert guardia.objetivo < 1 and not guardia.corriendo and not p.persecucion


def test_el_puesto_libre_es_para_el_siguiente():
    p = nuevo_grupo(4)
    p.vista(1).pesos = 99
    p.retirar_jugador(1)
    vaciar_eventos(p)
    assert p.sumar_jugador('Eva') == 1
    assert p.vista(1).nombre == 'Eva' and p.vista(1).pesos == 10 and [v.yo for v in p.presentes] == [0, 1, 2, 3]
    assert 'Eva' in mensajes(p) and 'Eva' not in mensajes(p.vista(1))
    assert p.sumar_jugador('Otra') == -1


def test_quien_entra_de_dia_aparece_en_la_celda():
    p = nuevo_grupo(1)
    poner_hora(p, 595)
    assert p.sumar_jugador('Beto') == 1
    vista = p.vista(1)
    assert vista.estado == 'jugando' and vista.zona == 'celda_propia' and en_bolso(vista) == []
    p.rutina.poner(p.rutina.fin - 0.1)
    p.actualizar_todos(CUADRO, ())
    assert vista.sospecha == 0          # la actividad ya había empezado cuando llegó


def test_quien_entra_de_noche_aparece_en_el_calabozo():
    p = nuevo_grupo(1)
    poner_hora(p, NOCHE)
    p.sumar_jugador('Beto')
    vista = p.vista(1)
    assert vista.estado == 'calabozo' and vista.resumen == {'motivo': 'llegada', 'perdidos': []}
    assert vista.veces_atrapado == 0 and vista.zona == 'calabozo'
    p.mapa.forzar_puerta(18, 15)
    p.sumar_jugador('Caro')
    assert p.vista(2).estado == 'jugando' and p.vista(2).zona == 'celda_propia'


def test_a_una_partida_terminada_no_entra_nadie():
    p = nuevo_grupo(1)
    p.liberar('tunel')
    assert p.sumar_jugador('Beto') == -1 and p.companeros == []


# --- Pedidos de los invitados --------------------------------------------------------------

def test_los_pedidos_hacen_lo_mismo_que_las_acciones():
    p = nuevo_grupo(2)
    vista = p.vista(1)
    poner(vista, (18, 18))
    dar(vista, 'arepa', 'carton', 'cinta', 'media')
    vista.cansar(50)
    assert p.ejecutar(1, ['usar', 0, 'arepa']) and vista.energia > 70
    assert p.ejecutar(1, ['fabricar', 'tapete']) and en_bolso(vista) == ['media', 'tapete']
    assert p.ejecutar(1, ['guardar', 1]) and p.escondite.casillas[0][0] == 'tapete'
    assert p.ejecutar(1, ('sacar', 0)) and p.ejecutar(1, ['botar', 0]) and en_bolso(vista) == ['tapete']
    assert p.ejecutar(1, ['iniciar_accion', 'escondite']) and tipos(vista, 'abrir') == ['escondite']
    assert vista.pedidos_atendidos == 6 and en_bolso(p) == []


def test_un_pedido_encuentra_lo_que_se_corrio_de_casilla():
    p = nuevo_grupo(2)
    vista = p.vista(1)
    poner(vista, (18, 18))
    for id_objeto in ('media', 'pala', 'jabon'):
        p.escondite.agregar(id_objeto)
    p.escondite.tomar(0)                # otro sacó la media mientras viajaba el pedido
    assert p.ejecutar(1, ['sacar', 1, 'pala']) and en_bolso(vista) == ['pala']
    assert not p.ejecutar(1, ['sacar', 0, 'pala']) and en_bolso(vista) == ['pala']


def test_pedidos_hostiles_no_hacen_nada():
    p = nuevo_grupo(2)
    dar(p.vista(1), 'arepa')
    p.vista(1).cansar(50)
    antes = json.dumps(p.a_dict())
    malos = [
        None, 5, 'usar', [], {}, [None], [['usar']], ['usar'], ['usar', None], ['usar', 'cero'], ['usar', 0.0],
        ['usar', True], ['usar', -1], ['usar', 99], ['usar', 10 ** 30], ['usar', 0, 'pala'], ['usar', 0, None],
        ['usar', 0, {}], ['usar', 0, 'arepa', 1], ['usar', [0]], ['fabricar', 0], ['fabricar', 'x' * 5000],
        ['fabricar', 'pala', 'pala'], ['fabricar', '__init__'], ['iniciar_accion', 'volar'], ['iniciar_accion', None],
        ['iniciar_accion', {}], ['comprar', -1], ['comprar', 0], ['guardar', 0], ['sacar', 0], ['botar', 7],
        ['liberar', 'tunel'], ['_atrapar'], ['a_dict'], ['__class__'], ['dormir'], ['actualizar', 1], ['dia', 5],
        ['retirar_jugador', 0], ['sumar_jugador', 'X'], ['ejecutar', 0], ['continuar', 1], ['continuar'], ['cansar', -100],
    ]
    for pedido in malos:
        assert p.ejecutar(1, pedido) is False, pedido
    for i in (2, -1, None, 'x', 1.5, [], True):
        assert p.ejecutar(i, ['usar', 0]) is False
    assert json.dumps(p.a_dict()) == antes


# --- Guardar y cargar ----------------------------------------------------------------------

def sin_azar(d):
    """Lo que debe quedar idéntico. Los presos sortean otro destino al cargar y eso mueve el azar."""
    del d['azar']
    return d


def partida_movida(cuantos=3, segundos=60):
    """Un grupo que lleva un rato haciendo de todo, con guardias."""
    p = nuevo_grupo(cuantos, guardias=True, semilla=5)
    poner_hora(p, 1180)
    abrir_hueco(p)
    for i in range(cuantos):
        dar(p.vista(i), *('pala', 'cinta', 'arepa')[:i + 1])
        p.vista(i).pesos += i
    p.escondite.agregar('muneco')
    p.vista(1).cama_muneco = True
    correr_grupo(p, segundos, ((1, 0.2), (0, 1), (-0.5, 0.5), (0, -1)))
    return p


def test_ida_y_vuelta_de_una_partida_en_grupo():
    for cuantos in (2, 3, 4):
        p = partida_movida(cuantos, 30)
        atrapar(p, 1)
        d = json.loads(json.dumps(p.a_dict()))
        assert d['version'] == 2 and len(d['jugadores']) == cuantos
        copia = Partida.desde_dict(d)
        assert sin_azar(copia.a_dict()) == sin_azar(p.a_dict())
        assert [v.nombre for v in copia.presentes] == [v.nombre for v in p.presentes]
        assert copia.escondite.capacidad == p.escondite.capacidad
        assert [cama['muneco'] for cama in copia.camas] == [cama['muneco'] for cama in p.camas]


def test_las_dos_copias_siguen_igual():
    d = json.dumps(partida_movida(3).a_dict())
    copia = Partida.desde_dict(json.loads(d))
    otra = Partida.desde_dict(json.loads(d))
    for una in (copia, otra):
        correr_grupo(una, 30, ((0, 1), (1, 0), (0, -1)))
    assert copia.a_dict() == otra.a_dict() and copia.a_dict() != json.loads(d)


def test_se_guarda_con_puestos_vacios():
    p = nuevo_grupo(4, guardias=True)
    p.retirar_jugador(1)
    copia = Partida.desde_dict(json.loads(json.dumps(p.a_dict())))
    assert copia.vista(1) is None and copia.vista(3).nombre == 'Dani' and copia.mapa.segunda_litera


def test_partidas_de_grupo_alteradas_se_rechazan():
    bueno = json.dumps(partida_movida(3, 10).a_dict())
    Partida.desde_dict(json.loads(bueno))

    def falla(cambiar):
        d = json.loads(bueno)
        cambiar(d)
        assert es_error_de_valor(lambda: Partida.desde_dict(d)), d.get('jugadores')

    falla(lambda d: d.pop('jugadores'))
    falla(lambda d: d.update({'jugadores': []}))
    falla(lambda d: d.update({'jugadores': {'0': d['jugadores'][0]}}))
    falla(lambda d: d.update({'jugadores': d['jugadores'] * 2}))
    falla(lambda d: d.update({'jugadores': d['jugadores'][1:]}))
    falla(lambda d: d.update({'jugadores': d['jugadores'][::-1]}))
    falla(lambda d: d['jugadores'].append(None))
    falla(lambda d: d.update({'version': 1}))
    falla(lambda d: d.update({'version': 3}))
    falla(lambda d: d.update({'escondite': [['media', 0]] * 23}))
    for clave, valores in (
        ('puesto', (None, 0, 4, -1, True, 1.5)), ('nombre', (None, 5, '', 'x' * 13, 'a\nb', ' a')),
        ('estado', ('volando', None)), ('energia', (-1, 101, 'mucha', True, None)), ('pesos', (-1, 1.5, None)),
        ('piezas_hoy', (7, -1)), ('ya_comio', (1, None)), ('cama_muneco', ('sí',)), ('veces_atrapado', (-1,)),
        ('bolso', (None, [['bomba', 1]], [['pala', 0]], [['pala', 13]], [['media', 0]] * 7)),
        ('jugador', (None, {}, {'x': 0, 'y': 0, 'dir': 0, 'capa': 0}, {'x': 17.5, 'y': 17.5, 'dir': 4, 'capa': 0},
                     {'x': 19.5, 'y': 16.5, 'dir': 0, 'capa': 0}, {'x': 25.5, 'y': 33.5, 'dir': 0, 'capa': 1})),
        ('vigilancia', (None, {}, {'sospecha': 200})),
    ):
        for valor in valores:
            falla(lambda d: d['jugadores'][1].update({clave: valor}))


# --- Retomar una partida guardada ----------------------------------------------------------

def guardada():
    """Ana (0), Beto (1) y Caro (2), cada uno con algo que lo distingue."""
    p = nuevo_grupo(3)
    poner_hora(p, MEDIODIA)
    p.dia = 4
    for i, id_objeto in enumerate(('pala', 'ganzua', 'tubo')):
        dar(p.vista(i), id_objeto)
        p.vista(i).pesos = 100 + i
        poner(p.vista(i), (12 + 4 * i, 33))
    return con_guardias(p)


def con_guardias(p):
    """El JSON de una partida montada sin guardias, con los de una nueva."""
    d = p.a_dict()
    d['guardias'] = Partida.nueva(1).a_dict()['guardias']
    return json.loads(json.dumps(d))


def resumir(p):
    return [(v.yo, v.nombre, en_bolso(v), v.pesos) for v in p.presentes]


def test_retomar_con_los_mismos():
    p = Partida.retomar(guardada(), ['Ana', 'Beto', 'Caro'])
    assert resumir(p) == [(0, 'Ana', ['pala'], 100), (1, 'Beto', ['ganzua'], 101), (2, 'Caro', ['tubo'], 102)]
    assert p.dia == 4 and p.minuto == MEDIODIA and p.a_dict() == Partida.desde_dict(guardada()).a_dict()


def test_retomar_en_otro_orden():
    p = Partida.retomar(guardada(), ['Ana', 'Caro', 'Beto'])
    assert resumir(p) == [(0, 'Ana', ['pala'], 100), (1, 'Caro', ['tubo'], 102), (2, 'Beto', ['ganzua'], 101)]
    assert int(p.vista(1).jugador.x) == 20 and int(p.vista(2).jugador.x) == 16
    p.guardias.clear()
    p.vista(2).vigilancia.alarmar()
    correr_grupo(p, 1, ((0, 0), (1, 0)))
    assert [v.persecucion for v in p.presentes] == [False, False, True]
    assert int(p.vista(1).jugador.x) > 22 and int(p.vista(2).jugador.x) == 16


def test_retomar_con_ausentes_y_nuevos():
    p = Partida.retomar(guardada(), ['Ana', 'Eva', 'Caro', 'Fede'])
    assert resumir(p) == [(0, 'Ana', ['pala'], 100), (1, 'Eva', [], 10), (2, 'Caro', ['tubo'], 102), (3, 'Fede', [], 10)]
    assert [casilla[0] for casilla in p.escondite.casillas] == ['ganzua'] and p.escondite.capacidad == 22
    assert p.vista(1).zona == 'celda_propia' and p.vista(1).estado == 'jugando' and p.mapa.segunda_litera


def test_retomar_un_ausente_corre_a_los_demas():
    p = Partida.retomar(guardada(), ['Ana', 'Caro'])
    assert resumir(p) == [(0, 'Ana', ['pala'], 100), (1, 'Caro', ['tubo'], 102)]
    assert p.vista(2) is None and not p.mapa.segunda_litera and p.escondite.capacidad == 14


def test_retomar_solo():
    p = Partida.retomar(guardada(), ['Ana'])
    assert resumir(p) == [(0, 'Ana', ['pala'], 100)] and p.companeros == [] and len(p.camas) == 1
    assert [casilla[0] for casilla in p.escondite.casillas] == ['ganzua', 'tubo'] and p.escondite.capacidad == 10
    correr_grupo(p, 1)


def test_retomar_con_otro_nombre_de_anfitrion():
    p = Partida.retomar(guardada(), ['Zoe', 'Ana', 'Beto'])
    # El puesto 0 es del anfitrión: esta otra Ana es nueva
    assert resumir(p) == [(0, 'Zoe', ['pala'], 100), (1, 'Ana', [], 10), (2, 'Beto', ['ganzua'], 101)]
    p = Partida.retomar(guardada(), ['Caro', 'Beto'])
    assert resumir(p) == [(0, 'Caro', ['pala'], 100), (1, 'Beto', ['ganzua'], 101)]
    assert [casilla[0] for casilla in p.escondite.casillas] == ['tubo']


def test_retomar_no_deja_avisos_viejos():
    p = Partida.retomar(guardada(), ['Ana', 'Eva', 'Beto', 'Fede'])
    assert [vista.tomar_eventos() for vista in p.presentes] == [[], [], [], []]


def test_retomar_de_noche():
    p = nuevo_grupo(3)
    poner_hora(p, NOCHE)
    atrapar(p, 2)
    p = Partida.retomar(con_guardias(p), ['Ana', 'Caro', 'Eva'])
    assert [v.estado for v in p.presentes] == ['jugando', 'calabozo', 'calabozo']
    assert [(int(p.vista(i).jugador.x), int(p.vista(i).jugador.y)) for i in (1, 2)] == [CALABOZOS[1], CALABOZOS[2]]
    assert p.vista(1).veces_atrapado == 1 and p.vista(2).resumen['motivo'] == 'llegada'


def test_retomar_cuando_solo_quedan_libres():
    p = nuevo_grupo(2)
    p.liberar('tunel')
    d = con_guardias(p)
    assert Partida.retomar(d, ['Ana']).terminada
    p = Partida.retomar(d, ['Ana', 'Eva'])
    assert p.estado == 'libre' and p.vista(1).nombre == 'Eva' and p.vista(1).estado == 'jugando' and not p.terminada


def test_retomar_una_partida_de_uno_con_companeros():
    d = json.loads(json.dumps(Partida.nueva(4).a_dict()))
    p = Partida.retomar(d, ['Ana', 'Beto'])
    assert p.a_dict()['version'] == 2 and [v.nombre for v in p.presentes] == ['Ana', 'Beto']


def test_retomar_algo_que_no_sirve():
    for d in (None, {}, [], 'x', {'version': 2}, {'version': 9}):
        assert es_error_de_valor(lambda: Partida.retomar(d, ['Ana', 'Beto']))
    d = guardada()
    d['jugadores'][1]['energia'] = 500
    assert es_error_de_valor(lambda: Partida.retomar(d, ['Ana', 'Beto']))


# --- Partidas completas --------------------------------------------------------------------

def _escapan(ruta, cuantos, semilla, dias=8):
    p = Partida.nueva(semilla, NOMBRES[:cuantos])
    assert Grupo(p, ruta).jugar(dias), (ruta, cuantos, semilla, p.dia, [v.estado for v in p.presentes])
    assert [v.resumen['ruta'] for v in p.presentes] == [ruta] * cuantos


def test_fuga_de_dos_por_el_tunel():
    _escapan('tunel', 2, 2)


def test_fuga_de_tres_por_la_malla():
    _escapan('malla', 3, 2)


def test_fuga_de_cuatro_por_el_tunel():
    _escapan('tunel', 4, 5)


def test_grupo_abandonado_nunca_falla():
    """Nadie toca los teléfonos durante cuatro días."""
    p = nuevo_grupo(4, guardias=True, semilla=6)
    for _ in range(int(4 * 360 / CUADRO)):
        p.actualizar_todos(CUADRO, ())
    assert p.dia >= 4 and len(p.presentes) == 4
