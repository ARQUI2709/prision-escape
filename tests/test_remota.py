"""Fotos y PartidaRemota: el teléfono de un invitado muestra lo mismo que tiene el anfitrión y no se fía de nada."""
import json

from ayudas import (
    ABAJO, CUADRO, DERECHA, PATIO, Enlace, abrir_hueco, acostar, correr_grupo, dar, en_bolso, es_error_de_valor,
    nuevo_grupo, poner, poner_hora, por_red, sin_vigilar, tipos,
)
from juego.datos.mapa_patio4 import HUECO
from juego.nucleo.azar import Azar
from juego.nucleo.fotos import FOTOS_REPETIDAS
from juego.nucleo.remota import PartidaRemota

NOCHE = 1300
MANDOS = ((1, 0.2), (0, 1), (-0.5, 0.5), (0, -1))


def grupo_movido(cuantos=3, segundos=20, minuto=1180):
    """Con guardias, túnel, cortes, puertas y cada uno en lo suyo."""
    p = nuevo_grupo(cuantos, guardias=True, semilla=5)
    poner_hora(p, minuto)
    abrir_hueco(p)
    p.mapa.cortar(15, 37)
    p.escondite.agregar('muneco')
    for i in range(cuantos):
        dar(p.vista(i), *('pala', 'cinta', 'arepa')[:i + 1])
        p.vista(i).pesos += i
    p.vista(1).cama_muneco = True
    correr_grupo(p, segundos, MANDOS)
    return p


def lecturas(v):
    """Todo lo que lee la interfaz y no depende de la suavidad del movimiento."""
    return {
        'yo': v.yo, 'nombre': v.nombre, 'estado': v.estado, 'dia': v.dia, 'actividad': v.actividad,
        'actividad_nombre': v.actividad_nombre, 'momento': v.momento, 'es_noche': v.es_noche,
        'pesos': v.pesos, 'piezas_hoy': v.piezas_hoy, 'ya_comio': v.ya_comio, 'veces_atrapado': v.veces_atrapado,
        'persecucion': v.persecucion, 'visto': v.visto, 'resumen': v.resumen, 'cama_muneco': v.cama_muneco,
        'durmiendo': v.durmiendo, 'esperando': v.esperando, 'terminada': v.terminada, 'camas': v.camas, 'cama': v.cama,
        'bolso': (v.bolso.capacidad, v.bolso.casillas), 'escondite': (v.escondite.capacidad, v.escondite.casillas),
        'tienda': v.tienda(), 'recetas': v.recetas(), 'plan': v.plan(), 'capa': v.jugador.capa,
        'tunel': (v.tunel.golpes, v.tunel.tapado, v.tunel.cavadas, v.tunel.abierto),
        'puertas': [(x, y, tipo, v.mapa.puerta_abierta(x, y)) for x, y, tipo in v.mapa.puertas],
        'cortes': v.mapa.cortes, 'esculcados': v.mapa.lista_esculcados(), 'litera': v.mapa.segunda_litera,
        'companeros': [(c.i, c.nombre, c.capa, c.estado, c.durmiendo, c.accion) for c in v.companeros],
        'guardias': [(g.nombre, g.estado, g.rango) for g in v.guardias], 'presos': [q.id for q in v.presos],
        'accion': v.accion_en_curso and (v.accion_en_curso['id'], v.accion_en_curso['texto'], v.accion_en_curso['x'],
                                         v.accion_en_curso['y'], v.accion_en_curso['ilegal']),
    }


def iguales(remota, vista):
    a, b = lecturas(remota), lecturas(vista)
    for nombre in sorted(a):
        assert a[nombre] == b[nombre], (nombre, a[nombre], b[nombre])
    assert abs(remota.energia - vista.energia) <= 0.1 and abs(remota.sospecha - vista.sospecha) <= 0.1
    assert 0 <= remota.minuto - vista.minuto + 0.011 < 1.02


def estan_cerca(remota, vista, margen):
    parejas = list(zip(remota.guardias + remota.presos, vista.guardias + vista.presos))
    parejas += list(zip(remota.companeros, vista.companeros))
    for una, otra in parejas:
        assert abs(una.x - otra.x) <= margen and abs(una.y - otra.y) <= margen, (una.x, una.y, otra.x, otra.y)


# --- La foto muestra lo mismo --------------------------------------------------------------

def test_la_foto_completa_lo_trae_todo():
    for cuantos in (2, 4):
        p = grupo_movido(cuantos)
        for i in range(cuantos):
            remota = PartidaRemota(por_red(p.vista(i).foto(True)))
            iguales(remota, p.vista(i))
            estan_cerca(remota, p.vista(i), 0.011)
            assert abs(remota.jugador.x - p.vista(i).jugador.x) <= 0.011
            assert [a['id'] for a in remota.acciones()] == [a['id'] for a in p.vista(i).acciones()]
            assert remota.zona == p.vista(i).zona and remota.situacion == p.vista(i).situacion
            assert remota.objetivo() == p.vista(i).objetivo()


def test_las_ligeras_mantienen_al_dia_una_partida_movida():
    p = grupo_movido(3, 5, 1000)
    remotas = [PartidaRemota(por_red(p.vista(i).foto(True))) for i in range(3)]
    azar = Azar(9)
    mandos = MANDOS
    for n in range(500):
        if n % 20 == 0:
            mandos = [(azar.decimal(-1, 1), azar.decimal(-1, 1)) for _ in range(3)]
            for vista in p.presentes:
                posibles = vista.acciones()
                if posibles:
                    vista.iniciar_accion(posibles[azar.entero(len(posibles))]['id'])
            p.vista(n // 20 % 3).botar(0)
        if n == 200:
            p.vista(2)._atrapar()
        if n == 300:
            poner_hora(p, 1795)         # amanece poco después
        p.actualizar_todos(CUADRO, mandos)
        for i, remota in enumerate(remotas):
            if n % 2 == 0:
                assert remota.aplicar(por_red(p.vista(i).foto(False)))
                iguales(remota, p.vista(i))
            remota.actualizar(CUADRO, mandos[i][0], mandos[i][1])
    assert p.dia == 2


def test_la_foto_es_pequena_y_solo_lleva_tipos_json():
    p = grupo_movido(4)
    for i in range(1, 4):
        vista = p.vista(i)
        for completa in (True, False, False):
            for n in range(12):
                vista.avisar('Un mensaje de largo normal para la pantalla, número ' + str(n), 'alerta')
            foto = vista.foto(completa)
            texto = json.dumps(foto)
            assert json.loads(texto) == foto
            assert len(texto) < (4000 if completa else 1500), len(texto)
    for _ in range(FOTOS_REPETIDAS * 12):
        p.vista(1).foto(False)
    foto = p.vista(1).foto(False)
    assert len(json.dumps(foto)) < 600 and 'bo' not in foto and 'no' not in foto     # sin novedades, solo lo que se mueve


def test_todos_los_estados_se_ven_en_la_foto():
    p = grupo_movido(4)
    poner_hora(p, NOCHE)
    p.vista(1)._atrapar()
    p.vista(2).liberar('tunel')
    p.vista(3).vigilancia.persecucion = False
    acostar(p, 3)
    remotas = [PartidaRemota(por_red(p.vista(i).foto(True))) for i in range(4)]
    for i, remota in enumerate(remotas):
        iguales(remota, p.vista(i))
    assert [c.estado for c in remotas[0].companeros] == ['calabozo', 'libre', 'jugando']
    assert remotas[1].resumen['motivo'] == 'atrapado' and remotas[2].resumen['ruta'] == 'tunel'
    assert remotas[3].durmiendo and remotas[3].acciones() == [] and remotas[3].esperando == ['Ana']


def test_entran_y_salen_companeros():
    p = nuevo_grupo(2, guardias=True)
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    p.sumar_jugador('Caro')
    assert remota.aplicar(por_red(p.vista(1).foto(False)))
    assert [c.nombre for c in remota.companeros] == ['Ana', 'Caro'] and remota.mapa.segunda_litera
    assert remota.escondite.capacidad == 18 and len(remota.camas) == 3
    p.retirar_jugador(2)
    assert remota.aplicar(por_red(p.vista(1).foto(False)))
    assert [c.nombre for c in remota.companeros] == ['Ana'] and not remota.mapa.segunda_litera
    assert p.sumar_jugador('Eva') == 2
    remota.aplicar(por_red(p.vista(1).foto(False)))
    assert remota.companeros[1].nombre == 'Eva'


# --- Fotos que no sirven -------------------------------------------------------------------

def huella(remota):
    return json.dumps([str(lecturas(remota)), remota.minuto, remota.energia, remota.sospecha,
                       [(una.x, una.y) for una in remota.guardias + remota.presos + remota.companeros + [remota.jugador]]])


def test_la_primera_foto_debe_ser_completa_y_valida():
    p = nuevo_grupo(2, guardias=True)
    assert es_error_de_valor(lambda: PartidaRemota(por_red(p.vista(1).foto(False))))
    for foto in (None, {}, [], 'hola', 5, {'v': 1}, {'v': 1, 'c': 1}):
        assert es_error_de_valor(lambda: PartidaRemota(foto))


def test_ignora_las_viejas_y_las_repetidas():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    remota = PartidaRemota(por_red(vista.foto(True)))
    vieja = por_red(vista.foto(False))
    vista.pesos = 77
    nueva = por_red(vista.foto(False))
    assert remota.aplicar(nueva) and remota.pesos == 77
    antes = huella(remota)
    assert not remota.aplicar(nueva) and not remota.aplicar(vieja) and huella(remota) == antes


def test_ignora_la_foto_de_otro_jugador():
    p = nuevo_grupo(3, guardias=True)
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    for _ in range(3):
        foto = por_red(p.vista(2).foto(True))
    assert not remota.aplicar(foto) and remota.yo == 1


def usar_todo(remota):
    """Lo que hace la interfaz en cada cuadro: con cualquier foto que se haya aceptado tiene que funcionar."""
    remota.actualizar(CUADRO, 1, 0)
    lecturas(remota)
    remota.acciones()
    remota.objetivo()
    remota.hora_texto()


def test_fotos_danadas_no_cambian_nada():
    p = grupo_movido(3, 5)
    vista = p.vista(1)
    vista.emitir('dialogo', ('Mono', 'Quiubo'))
    inicial = json.dumps(vista.foto(True))
    vista.avisar('Hola', 'alerta')
    buena = json.dumps(vista.foto(True))
    basura = (None, -1, 10 ** 12, 1.5, 'x', True, [], {}, [None], [-5, 'a'], [[1]], {'a': 1}, [10 ** 9] * 6)
    remota = None
    for clave in sorted(json.loads(buena)):
        for valor in basura + ('sin la clave',):
            if remota is None:
                remota = PartidaRemota(json.loads(inicial))
                antes = huella(remota)
            foto = json.loads(buena)
            foto[clave] = valor
            if valor == 'sin la clave':
                del foto[clave]
            if remota.aplicar(foto):        # con ese valor también era una foto posible
                assert valor is not None or clave in ('e', 're'), clave
                usar_todo(remota)
                remota = None
            else:
                assert huella(remota) == antes, (clave, valor)


def test_numeros_cambiados_dentro_de_las_listas_no_lo_tumban():
    p = grupo_movido(3, 5)
    buena = json.dumps(p.vista(1).foto(True))
    remota = PartidaRemota(json.loads(buena))
    numero = json.loads(buena)['n']
    for clave in ('j', 'g', 'p', 'y', 'k', 'bo', 'es', 'tu', 'co', 'ec', 'ti', 'no'):
        for n in range(min(8, len(json.loads(buena)[clave]))):
            for valor in (None, 'x', -1, 255, 10 ** 9, 0.5, [1], True):
                foto = json.loads(buena)
                foto[clave][n] = valor
                numero += 1
                foto['n'] = numero
                remota.aplicar(foto)
                usar_todo(remota)
    ultima = json.loads(buena)
    ultima['n'] = numero + 1
    assert remota.aplicar(ultima)
    iguales(remota, PartidaRemota(json.loads(buena)))


# --- Eventos -------------------------------------------------------------------------------

def test_cada_evento_llega_una_sola_vez_aunque_se_pierdan_fotos():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    remota = PartidaRemota(por_red(vista.foto(True)))
    azar = Azar(4)
    recibidos = []
    for n in range(300):
        if n % 3 == 0 and n < 270:
            vista.emitir('mensaje', str(n))
        foto = por_red(vista.foto(n % 60 == 59))
        for _ in range(1 + azar.entero(2)):     # a veces llega repetida
            if azar.decimal(0, 1) < 0.5:
                remota.aplicar(foto)
        recibidos += [dato for _, dato in remota.tomar_eventos()]
    assert recibidos == [str(n) for n in range(0, 270, 3)]


def test_muchos_eventos_de_golpe_caben_por_partes():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    remota = PartidaRemota(por_red(vista.foto(True)))
    for n in range(35):
        vista.emitir('mensaje', str(n))
    for _ in range(60):
        remota.aplicar(por_red(vista.foto(False)))
    assert [dato for _, dato in remota.tomar_eventos()] == [str(n) for n in range(35)]


def test_los_eventos_llegan_como_los_da_la_partida():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    remota = PartidaRemota(por_red(vista.foto(True)))
    todos = [('mensaje', 'Hola'), ('sonido', 'puerta'), ('dialogo', ('Mono', 'Quiubo')), ('abrir', 'tienda'),
             ('actividad', 'patio'), ('dia', 3), ('fin', 'calabozo')]
    for tipo, dato in todos:
        vista.emitir(tipo, dato)
    vista.emitir('guardar', None)       # este es solo del anfitrión
    remota.aplicar(por_red(vista.foto(False)))
    assert remota.tomar_eventos() == todos
    assert tipos(p, 'guardar') == [None]


def test_al_reconectar_no_se_repite_lo_ya_visto_ni_lo_viejo():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    PartidaRemota(por_red(vista.foto(True)))
    vista.avisar('Ya visto')
    vista.foto(False)
    vista.avisar('Pasó durante el corte')
    correr_grupo(p, 5)
    vista.avisar('Este se perdió también')
    remota = PartidaRemota(por_red(vista.foto(True)))
    assert remota.tomar_eventos() == []
    vista.avisar('Nuevo')
    remota.aplicar(por_red(vista.foto(False)))
    assert tipos(remota, 'mensaje') == ['Nuevo']


# --- Pedidos -------------------------------------------------------------------------------

def test_un_pedido_viaja_y_se_cumple():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    poner(vista, (18, 18), DERECHA)
    dar(vista, 'arepa', 'cinta')
    vista.cansar(50)
    enlace = Enlace(p)
    remota = enlace.remota
    assert remota.usar(0) and remota.pidiendo and en_bolso(remota) == ['arepa', 'cinta']
    enlace.correr(0.4)
    assert en_bolso(remota) == ['cinta'] and remota.energia > 75 and not remota.pidiendo
    assert remota.guardar(0)
    enlace.correr(0.4)
    assert en_bolso(remota) == [] and remota.escondite.casillas == [['cinta', 0]]
    assert remota.sacar(0)
    enlace.correr(0.4)
    assert remota.botar(0)
    enlace.correr(0.4)
    assert en_bolso(remota) == en_bolso(vista) == [] and vista.pedidos_atendidos == 4


def test_un_doble_toque_pide_una_sola_vez():
    p = nuevo_grupo(2, guardias=True)
    dar(p.vista(1), 'arepa', 'arepa', 'arepa')
    p.vista(1).cansar(90)
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    assert remota.usar(0) and not remota.usar(0) and remota.botar(1)
    assert remota.tomar_pedidos() == [['usar', 0, 'arepa'], ['botar', 1, 'arepa']] and remota.tomar_pedidos() == []


def test_lo_que_no_se_puede_se_avisa_sin_preguntar():
    p = nuevo_grupo(2, guardias=True)
    dar(p.vista(1), 'cinta')
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    assert not remota.usar(0) and not remota.fabricar('pala') and not remota.comprar(0) and not remota.sacar(0)
    assert not remota.usar(9) and not remota.botar(-1) and not remota.iniciar_accion('volar') and not remota.continuar()
    assert remota.tomar_pedidos() == [] and len(tipos(remota, 'mensaje')) == 2


def test_un_pedido_perdido_no_bloquea_los_siguientes():
    p = nuevo_grupo(2, guardias=True)
    vista = p.vista(1)
    dar(vista, 'arepa')
    vista.cansar(50)
    remota = PartidaRemota(por_red(vista.foto(True)))
    assert remota.usar(0)
    remota.tomar_pedidos()              # nunca llega
    for _ in range(40):
        remota.actualizar(CUADRO, 0, 0)
        remota.aplicar(por_red(vista.foto(False)))
    assert not remota.pidiendo and remota.usar(0)
    for pedido in remota.tomar_pedidos():
        assert p.ejecutar(1, por_red(pedido))
    remota.aplicar(por_red(vista.foto(False)))
    assert en_bolso(remota) == [] and not remota.pidiendo


def test_una_accion_larga_se_ve_de_inmediato_y_termina():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner(p.vista(1), (24, 12), DERECHA)
    enlace = Enlace(p, 0.1, 0.1)
    remota = enlace.remota
    assert remota.iniciar_accion('esculcar') and remota.accion_en_curso['id'] == 'esculcar'
    assert not remota.iniciar_accion('esculcar')
    anterior = 0
    for _ in range(int(0.85 * 60)):
        enlace.cuadro()
        assert remota.accion_en_curso and remota.accion_en_curso['progreso'] >= anterior - 0.001
        anterior = remota.accion_en_curso['progreso']
    enlace.correr(0.6)
    assert remota.accion_en_curso is None and len(remota.bolso.casillas) == 1
    assert [tipo for tipo, _ in enlace.eventos] == ['mensaje', 'sonido']


def test_cancelar_con_el_joystick_no_se_devuelve():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner_hora(p, 600)
    poner(p.vista(1), (33, 24), DERECHA)
    enlace = Enlace(p, 0.1, 0.1)
    enlace.remota.jugador.dir = ABAJO
    poner(p.vista(1), (34, 24), ABAJO)
    enlace.correr(0.5)
    assert enlace.remota.iniciar_accion('trabajar')
    enlace.correr(1)
    x = enlace.remota.jugador.x
    for _ in range(40):
        enlace.cuadro(-1, 0)
        assert enlace.remota.accion_en_curso is None
    assert enlace.remota.jugador.x < x - 2 and p.vista(1).accion_en_curso is None and p.vista(1).piezas_hoy == 0


# --- Movimiento ----------------------------------------------------------------------------

def paseo(enlace, segundos, semilla):
    """Camina con giros y paradas al azar. Devuelve la mayor separación, cuánto tardó en asentarse y el mayor paso."""
    azar = Azar(semilla)
    mayor = asentarse = paso = 0.0
    mx = my = 0
    quieto = falta = 0.0
    for _ in range(int(segundos * 60)):
        falta -= 1 / 60
        if falta <= 0:
            falta = azar.decimal(0.15, 1.3)
            quiere = azar.decimal(0, 1) < 0.7
            mx = azar.decimal(-1, 1) if quiere else 0
            my = azar.decimal(-1, 1) if quiere else 0
        x, y = enlace.remota.jugador.x, enlace.remota.jugador.y
        enlace.cuadro(mx, my)
        paso = max(paso, abs(enlace.remota.jugador.x - x), abs(enlace.remota.jugador.y - y))
        separacion = enlace.separacion()
        mayor = max(mayor, separacion)
        quieto = 0.0 if mx or my else quieto + 1 / 60
        if quieto and separacion > 0.05:
            asentarse = max(asentarse, quieto)
    return mayor, asentarse, paso


def _se_separa_poco(casilla, semilla):
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner_hora(p, 1000)
    poner(p.vista(1), casilla)
    mayor, asentarse, paso = paseo(Enlace(p), 25, semilla)
    # Lo que explica la red: 5 casillas/s × (100 ms de ida y vuelta + 83 ms entre fotos), y 0.15 más
    assert mayor <= 5 * (0.1 + 1 / 12) + 0.15, (mayor, asentarse, paso)
    assert asentarse <= 0.6, (mayor, asentarse, paso)
    assert paso <= 0.35, (mayor, asentarse, paso)       # se desliza: nunca salta


def test_caminando_entre_muros_no_se_separa_del_anfitrion():
    _se_separa_poco((17, 17), 1)
    _se_separa_poco((12, 25), 2)


def test_caminando_en_el_patio_no_se_separa_del_anfitrion():
    _se_separa_poco((22, 33), 3)
    _se_separa_poco((12, 36), 4)


def test_con_mala_red_se_vuelve_a_juntar():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner_hora(p, 1000)
    poner(p.vista(1), PATIO)
    enlace = Enlace(p, 0.15, 0.15, 0.3)
    paseo(enlace, 20, 7)
    enlace.correr(1.5)
    assert enlace.separacion() < 0.05


def test_responde_sin_esperar_al_anfitrion():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner(p.vista(1), PATIO)
    enlace = Enlace(p, 0.2, 0.2)
    enlace.correr(0.1, 1, 0)
    assert enlace.remota.jugador.x > PATIO[0] + 0.9 and enlace.remota.jugador.moviendo
    assert abs(p.vista(1).jugador.x - PATIO[0] - 0.5) < 0.01


def test_si_el_anfitrion_lo_cambia_de_sitio_aparece_alla():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner(p.vista(1), PATIO)
    enlace = Enlace(p)
    enlace.correr(0.5, 1, 0)
    p.vista(1)._atrapar()
    enlace.correr(0.3, 1, 0)
    assert enlace.remota.estado == 'calabozo' and enlace.separacion() < 0.02
    abrir_hueco(p)
    p.vista(1).estado = 'jugando'
    p.vista(1).resumen = None
    poner(p.vista(1), HUECO, capa=1)
    enlace.correr(0.3)
    assert enlace.remota.jugador.capa == 1 and enlace.separacion() < 0.02


def test_los_demas_se_mueven_sin_saltos():
    p = nuevo_grupo(2, guardias=True)
    sin_vigilar(p)
    poner(p, PATIO)
    enlace = Enlace(p)
    companero = enlace.remota.companeros[0]
    enlace.correr(0.3)
    pasos = []
    for _ in range(90):
        x = companero.x
        enlace.cuadro(0, 0, (1, 0))
        pasos.append(companero.x - x)
    assert max(pasos) < 0.12 and min(pasos) >= 0 and companero.x > PATIO[0] + 5
    assert companero.moviendo and companero.dir == DERECHA and companero.paso > 5
    enlace.correr(0.5)
    assert not companero.moviendo and abs(companero.x - p.jugador.x) < 0.02


def test_el_reloj_no_retrocede():
    p = nuevo_grupo(2, guardias=True)
    enlace = Enlace(p, 0.05, 0.05, 0.3)
    anterior = enlace.remota.minuto
    for _ in range(300):
        enlace.cuadro()
        assert enlace.remota.minuto >= anterior
        anterior = enlace.remota.minuto
    assert abs(anterior - p.minuto) < 1


def test_datos_raros_del_joystick_no_lo_tumban():
    p = nuevo_grupo(2, guardias=True)
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    for dt, mx, my in ((0.05, None, 'x'), (0.05, float('nan'), float('inf')), (None, 0, 0), (-1, 1, 1), (9, 5, -5)):
        remota.actualizar(dt, mx, my)
    assert remota.mapa.esta_libre(remota.jugador.x, remota.jugador.y)


def test_nadie_se_mueve_si_el_anfitrion_se_calla():
    """Sin fotos por un rato: los demás se detienen donde estaban y el reloj no pasa del día."""
    p = grupo_movido(3, 5)
    remota = PartidaRemota(por_red(p.vista(1).foto(True)))
    for _ in range(400):
        remota.actualizar(CUADRO, 0, 0)
    donde = [(g.x, g.y) for g in remota.guardias]
    for _ in range(4000):
        remota.actualizar(CUADRO, 0, 0)
    assert [(g.x, g.y) for g in remota.guardias] == donde and remota.minuto < 1800
