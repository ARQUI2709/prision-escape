"""La sala del modo cooperativo sobre una red falsa: retrasos, pérdidas, caídas y gente con malas intenciones."""
import json
import sys

from juego.datos.rostros import PARTES
from juego.ui.red import (CADA_COMPLETA, LETRAS, MOTIVOS, RESERVA, Sala, codigo_al_azar, es_pedido, limpiar_codigo,
                          limpiar_nombre, nombre_unico)

PASO = 1 / 30
CERO = [0] * len(PARTES)


class Azar:
    def __init__(self, semilla=7):
        self.n = semilla

    def entero(self, tope):
        self.n = (self.n * 1103515245 + 12345) % 2147483648
        return (self.n >> 8) % tope


class RedFalsa:
    """Lo que en la vida real hacen PeerJS y pwa/red.js."""

    def __init__(self, retraso=0.05, pierde=0):
        self.retraso = retraso
        self.pierde = pierde        # de cada 100 mensajes rápidos; los demás además se desordenan
        self.azar = Azar()
        self.ahora = 0.0
        self.salas = {}
        self.en_camino = []

    def mandar(self, enlace, destino, linea, rapido=False):
        espera = self.retraso
        if rapido:
            if self.azar.entero(100) < self.pierde:
                return
            if self.pierde:
                espera = self.retraso * (50 + self.azar.entero(400)) / 100
        self.en_camino.append((self.ahora + espera, enlace, destino, linea))

    def pasar(self, dt):
        self.ahora += dt
        quedan = []
        for paquete in self.en_camino:
            llega, enlace, destino, linea = paquete
            if llega > self.ahora:
                quedan.append(paquete)
            elif enlace is None or not enlace.muda:
                destino.cola.append(linea)
        self.en_camino = quedan


class Enlace:
    def __init__(self, anfitrion, n, invitado):
        self.lados = ((anfitrion, n), (invitado, 1))
        self.muda = False

    def otro(self, transporte):
        return self.lados[1] if self.lados[0][0] is transporte else self.lados[0]


class TransporteFalso:
    def __init__(self, red, ficha='', version='v1'):
        self.red = red
        self.mi_ficha = ficha
        self.mi_version = version
        self.cola = []
        self.enlaces = {}
        self.codigo = ''
        self.siguiente = 0
        self.enviados = []          # (mensaje, rapido)
        self.cifras = ['0123456789ab', '0123456789ab', 'fedcba987654']
        self.carga = 'lista'

    def preparar(self):
        return self.carga

    def azar(self):
        return self.cifras.pop() if len(self.cifras) > 1 else self.cifras[0]

    def ficha(self):
        return self.mi_ficha

    def version(self):
        return self.mi_version

    def abrir(self, codigo):
        if codigo in self.red.salas:
            self.cola.append('s0 falla ocupado')
            return True
        self.codigo = codigo
        self.red.salas[codigo] = self
        self.cola.append('s0 abierta ' + codigo)
        return True

    def unirse(self, codigo):
        self._cortar_todo('corte')
        self.cola = []
        anfitrion = self.red.salas.get(codigo)
        if anfitrion is None:
            self.cola.append('s0 falla no_existe')
            return True
        anfitrion.siguiente += 1
        enlace = Enlace(anfitrion, anfitrion.siguiente, self)
        anfitrion.enlaces[anfitrion.siguiente] = enlace
        self.enlaces[1] = enlace
        self.red.mandar(None, self, 's1 entro ')
        self.red.mandar(None, anfitrion, 's%d entro ' % anfitrion.siguiente)
        return True

    def enviar(self, conexion, texto, rapido):
        self.enviados.append((texto, rapido))
        enlace = self.enlaces.get(conexion)
        if enlace is None:
            return False
        destino, n = enlace.otro(self)
        self.red.mandar(enlace, destino, 'm%d %s' % (n, texto), rapido)
        return True

    def leer(self):
        return self.cola.pop(0) if self.cola else ''

    def sacar(self, conexion, motivo):
        enlace = self.enlaces.pop(conexion, None)
        if enlace is None:
            return False
        destino, n = enlace.otro(self)
        if destino.enlaces.pop(n, None):
            self.red.mandar(None if motivo != 'corte' else enlace, destino, 's%d salio %s' % (n, motivo))
        return True

    def _cortar_todo(self, motivo):
        for conexion in list(self.enlaces):
            self.sacar(conexion, motivo)

    def cerrar(self, motivo):
        self._cortar_todo(motivo)
        self.red.salas.pop(self.codigo, None)
        self.cola = []
        return True

    def se_cae(self):
        """Se corta la conexión y los dos lados se enteran."""
        for conexion, enlace in list(self.enlaces.items()):
            destino, n = enlace.otro(self)
            destino.enlaces.pop(n, None)
            destino.cola.append('s%d salio corte' % n)
            self.cola.append('s%d salio corte' % conexion)
        self.enlaces = {}


class PartidaDoble:
    """Lo que Sala necesita de Partida: los puestos vacíos se vuelven a usar."""

    def __init__(self, nombres):
        self.nombres = list(nombres) + [''] * (4 - len(nombres))
        self.salieron = []

    def sumar_jugador(self, nombre):
        if '' not in self.nombres:
            return -1
        i = self.nombres.index('')
        self.nombres[i] = nombre
        return i

    def retirar_jugador(self, i):
        self.nombres[i] = ''
        self.salieron.append(i)


def crear(red, nombre='Ana', rostro=None, **otros):
    sala = Sala(TransporteFalso(red, 'ficha-de-' + nombre, **otros))
    sala.crear(nombre, rostro)
    return sala


def unir(red, codigo, nombre, rostro=None, **otros):
    sala = Sala(TransporteFalso(red, 'ficha-de-' + nombre, **otros))
    assert sala.unirse(codigo, nombre, rostro)
    return sala


def correr(red, salas, segundos, en_cada_paso=None):
    for _ in range(int(segundos / PASO + 0.5)):
        red.pasar(PASO)
        for sala in salas:
            sala.actualizar(PASO)
        if en_cada_paso:
            en_cada_paso()


def montar(cuantos, red=None, jugando=True):
    """Una sala con `cuantos` jugadores. Devuelve (red, salas, partida)."""
    red = red or RedFalsa()
    salas = [crear(red)]
    correr(red, salas, 0.2)
    for nombre in ('Beto', 'Caro', 'Dani')[:cuantos - 1]:
        salas.append(unir(red, salas[0].codigo, nombre))
        correr(red, salas, 0.5)
    partida = None
    if jugando:
        partida = PartidaDoble(salas[0].empezar())
        salas[0].al_entrar = partida.sumar_jugador
        salas[0].al_salir = partida.retirar_jugador
        correr(red, salas, 0.3)
    return red, salas, partida


def nombres(sala):
    return [jugador['nombre'] for jugador in sala.jugadores]


def listos(sala):
    return [jugador['listo'] for jugador in sala.jugadores]


def mensajes(sala, tipo):
    """Los que mandó esa sala, de ese tipo."""
    todos = [(json.loads(texto), rapido) for texto, rapido in sala.transporte.enviados]
    return [(mensaje, rapido) for mensaje, rapido in todos if mensaje[0] == tipo]


# --- Códigos y nombres ---

def test_el_codigo_se_entiende_como_lo_escriban():
    assert len(LETRAS) == 16 and not [letra for letra in 'IOLQÑVNAEU' if letra in LETRAS]
    assert codigo_al_azar('0123abcdef') == LETRAS[:4] and codigo_al_azar('ffff') == LETRAS[15] * 4
    assert limpiar_codigo(' bc-d f ') == 'BCDF' and limpiar_codigo('BCDFGH') == 'BCDF'
    assert limpiar_codigo('vnrt') == 'BMRT'
    assert limpiar_codigo('') == '' and limpiar_codigo('áé12<b>') == 'B'


def test_nombres_limpios_y_sin_repetir():
    assert limpiar_nombre('  La   Ñata ') == 'La Ñata' and limpiar_nombre('José 🦜') == 'José 🦜'
    assert limpiar_nombre('abcdefghijklmnop') == 'abcdefghijkl'
    assert limpiar_nombre('a\u202eb\u200bc\nd\x00') == 'abcd'
    for malo in ('', '   ', '\u202e', None, 5, ['x'], '\ud800', '\u0301'):
        assert limpiar_nombre(malo) == 'Preso'
    assert nombre_unico('Ana', ['Beto']) == 'Ana' and nombre_unico('Ana', ['Ana', 'Ana 2']) == 'Ana 3'
    largo = nombre_unico('abcdefghijkl', ['abcdefghijkl'])
    assert largo == 'abcdefghij 2' and len(largo) == 12


def test_unirse_sin_codigo_completo_no_llama():
    sala = Sala(TransporteFalso(RedFalsa()))
    assert not sala.unirse('BC', 'Beto') and sala.estado == 'cerrada'


# --- Entrar ---

def test_cuatro_en_la_sala_y_a_jugar():
    red, salas, _ = montar(4, jugando=False)
    ana = salas[0]
    assert ana.estado == 'esperando' and ana.es_anfitrion and len(ana.codigo) == 4
    for i, sala in enumerate(salas):
        assert sala.estado == 'esperando' and sala.yo == i, (sala.estado, sala.yo)
        assert nombres(sala) == ['Ana', 'Beto', 'Caro', 'Dani'] and listos(sala) == [True] * 4
    assert not salas[1].puede_empezar and salas[1].empezar() == []
    assert ana.puede_empezar and ana.empezar() == ['Ana', 'Beto', 'Caro', 'Dani']
    correr(red, salas, 0.2)
    assert [sala.estado for sala in salas] == ['conectada'] * 4 and salas[2].jugando


def test_solo_no_se_empieza():
    red, salas, _ = montar(1, jugando=False)
    assert salas[0].estado == 'esperando' and not salas[0].puede_empezar and salas[0].empezar() == []


def test_codigo_ocupado_prueba_con_otro():
    red = RedFalsa()
    una = crear(red)
    correr(red, [una], 0.1)
    otra = crear(red, 'Eva')
    correr(red, [otra], 0.2)
    assert una.codigo == codigo_al_azar('fedc') and otra.codigo == codigo_al_azar('0123')
    assert otra.estado == 'esperando'
    tercera = crear(red, 'Leo')
    correr(red, [tercera], 1)
    assert tercera.estado == 'caida' and tercera.causa == 'ocupado' and tercera.motivo


def test_los_indices_quedan_seguidos_al_empezar():
    red, salas, _ = montar(4, jugando=False)
    salas[1].salir()
    correr(red, salas, 0.3)
    assert nombres(salas[0]) == ['Ana', 'Caro', 'Dani']
    assert salas[0].empezar() == ['Ana', 'Caro', 'Dani']
    correr(red, salas, 0.3)
    assert (salas[2].yo, salas[3].yo) == (1, 2) and salas[1].estado == 'cerrada'
    assert salas[3].tomar_avisos()[-1] == 'Beto se fue'


def test_codigo_que_no_existe():
    red = RedFalsa()
    sala = unir(red, 'BCDF', 'Beto')
    correr(red, [sala], 1)
    assert sala.estado == 'caida' and sala.causa == 'no_existe' and 'código' in sala.motivo


def test_versiones_distintas():
    red, salas, _ = montar(1, jugando=False)
    beto = unir(red, salas[0].codigo, 'Beto', version='v2')
    correr(red, [salas[0], beto], 1)
    assert beto.estado == 'caida' and beto.causa == 'version' and nombres(salas[0]) == ['Ana']


def test_el_quinto_no_cabe():
    red, salas, _ = montar(4, jugando=False)
    eva = unir(red, salas[0].codigo, 'Eva')
    correr(red, salas + [eva], 1)
    assert eva.causa == 'llena' and len(salas[0].jugadores) == 4


def test_nombre_repetido():
    red, salas, _ = montar(1, jugando=False)
    otra = Sala(TransporteFalso(red, 'otra-ficha'))
    otra.unirse(salas[0].codigo, 'Ana')
    correr(red, [salas[0], otra], 0.5)
    assert nombres(salas[0]) == ['Ana', 'Ana 2'] and nombres(otra) == ['Ana', 'Ana 2'] and otra.yo == 1


def test_entrar_con_la_partida_andando():
    red, salas, partida = montar(2)
    caro = unir(red, salas[0].codigo, 'Caro')
    correr(red, salas + [caro], 0.5)
    assert partida.nombres == ['Ana', 'Beto', 'Caro', ''] and caro.yo == 2 and caro.estado == 'conectada'
    assert salas[1].tomar_avisos() == [] and caro.tomar_avisos() == []      # de esto avisa la partida
    assert len(salas[0].mandos(0, 0)) == 3
    salas[0].al_entrar = lambda nombre: -1
    dani = unir(red, salas[0].codigo, 'Dani')
    correr(red, salas + [caro, dani], 0.5)
    assert dani.causa == 'llena' and len(salas[0].jugadores) == 3


def test_sin_internet():
    red = RedFalsa()
    for motivo in ('carga', 'servicio', 'navegador', 'sin_camino', 'inventado'):
        sala = Sala(TransporteFalso(red))
        sala.unirse('BCDF', 'Beto')
        if motivo == 'carga':
            sala.transporte.carga = 'falla'
        else:
            sala.transporte.unirse = lambda codigo: sala.transporte.cola.append('s0 falla ' + motivo)
        correr(red, [sala], 0.2)
        assert sala.estado == 'caida' and sala.motivo == MOTIVOS[motivo if motivo in MOTIVOS else 'perdido']
        sala.salir()
        assert sala.estado == 'cerrada' and sala.motivo == ''


def test_mientras_carga_se_puede_salir():
    sala = Sala(TransporteFalso(RedFalsa()))
    sala.transporte.carga = 'cargando'
    sala.crear('Ana')
    sala.actualizar(PASO)
    assert sala.estado == 'creando'
    sala.salir()
    sala.actualizar(PASO)
    assert sala.estado == 'cerrada' and not sala.transporte.enviados


def test_nadie_abre_la_reja():
    red, salas, _ = montar(1, jugando=False)
    beto = unir(red, salas[0].codigo, 'Beto')
    correr(red, [beto], 9)      # el teléfono de Ana está dormido
    assert beto.estado == 'caida' and beto.causa == 'mudo'


# --- Mandos y pedidos ---

def test_mandos_solo_cuando_hacen_falta():
    red, salas, _ = montar(2)
    ana, beto = salas
    beto.transporte.enviados.clear()
    correr(red, salas, 5, lambda: beto.enviar_mando(0, 0))
    quietos = len(mensajes(beto, 'm'))
    assert 8 <= quietos <= 12, quietos
    vueltas = [0]

    def moverse():
        vueltas[0] += 1
        beto.enviar_mando((vueltas[0] % 100) / 100, 0.5)
    beto.transporte.enviados.clear()
    correr(red, salas, 5, moverse)
    movidos = mensajes(beto, 'm')
    assert 60 <= len(movidos) <= 101 and all([rapido for _, rapido in movidos]), len(movidos)


def test_mandos_llegan_y_caducan():
    red, salas, _ = montar(3)
    ana, beto, caro = salas
    correr(red, salas, 0.5, lambda: beto.enviar_mando(1, 1))
    mandos = ana.mandos(0.25, 0)
    assert mandos[0] == (0.25, 0) and mandos[2] == (0, 0) and len(mandos) == 3
    assert abs(mandos[1][0] - 0.7071) < 0.001 and abs(mandos[1][1] - 0.7071) < 0.001     # nunca más de 1 de largo
    correr(red, salas, 1.2)     # Beto sigue ahí, pero sus mandos dejaron de llegar
    assert ana.mandos(0, 0) == [(0, 0)] * 3 and listos(ana) == [True] * 3


def test_soltar_el_joystick_se_nota_aunque_se_pierda_un_paquete():
    red, salas, _ = montar(2)
    ana, beto = salas
    correr(red, salas, 0.5, lambda: beto.enviar_mando(1, 0))
    red.pierde = 100
    beto.enviar_mando(0, 0)
    correr(red, salas, PASO)
    red.pierde = 0
    correr(red, salas, 0.2, lambda: beto.enviar_mando(0, 0))
    assert ana.mandos(0, 0)[1] == (0, 0)


def test_pedidos_llegan_todos_y_en_orden():
    red, salas, _ = montar(3, RedFalsa(pierde=60))
    ana, beto, caro = salas
    beto.enviar_pedidos([['iniciar_accion', 'comer'], ('comprar', 2)])
    caro.enviar_pedidos([['usar', 0]])
    correr(red, salas, 0.3)
    assert ana.tomar_pedidos() == [(1, ['iniciar_accion', 'comer']), (1, ['comprar', 2]), (2, ['usar', 0])]
    assert ana.tomar_pedidos() == [] and beto.tomar_pedidos() == []


def test_pedidos_en_avalancha():
    red, salas, _ = montar(2)
    beto = salas[1]
    correr(red, salas, 3, lambda: beto.enviar_pedidos([['usar', 0]] * 5))
    assert len(salas[0].tomar_pedidos()) <= 40
    assert es_pedido(['usar', 0]) and es_pedido(['continuar'])
    for malo in (None, [], 'usar', [1], ['x' * 30], ['usar', [0]], ['usar', {}], ['usar', None], ['a', 1, 2, 3, 4],
                 ['usar', 1e12], ['usar', float('nan')], ['usar', float('inf')], ['usar', 'x' * 30]):
        assert not es_pedido(malo), malo


# --- Fotos ---

class Fotos:
    """Hace de anfitrión e invitados: arma fotos con un número y guarda cómo llegan."""

    def __init__(self, salas):
        self.salas = salas
        self.armadas = 0
        self.recibidas = [[] for _ in salas]

    def paso(self):
        for i, completa in self.salas[0].fotos_pendientes():
            self.armadas += 1
            self.salas[0].enviar_foto(i, {'n': self.armadas, 'para': i}, completa)
        for sala, recibidas in zip(self.salas, self.recibidas):
            recibidas += sala.tomar_fotos()


def test_doce_fotos_por_segundo_y_una_completa_cada_cinco():
    red, salas, _ = montar(2)
    fotos = Fotos(salas)
    fotos.paso()
    correr(red, salas, 10, fotos.paso)
    recibidas = fotos.recibidas[1]
    tipos = [tipo for tipo, _ in recibidas]
    assert 115 <= len(recibidas) <= 125, len(recibidas)
    assert tipos[0] == 'nueva' and tipos.count('nueva') == 1 and tipos.count('completa') == 1, tipos.count('completa')
    assert CADA_COMPLETA == 5


def test_las_ligeras_no_adelantan_a_la_completa():
    red, salas, _ = montar(2)
    fotos = Fotos(salas)
    correr(red, salas, 1.5, fotos.paso)
    ligeras = [rapido for _, rapido in mensajes(salas[0], 'f')]
    assert ligeras[:4] == [False] * 4 and ligeras[-4:] == [True] * 4
    assert [rapido for _, rapido in mensajes(salas[0], 'c')] == [False]


def test_con_media_red_perdida_las_fotos_llegan_en_orden():
    red, salas, _ = montar(4, RedFalsa(retraso=0.08, pierde=50))
    fotos = Fotos(salas)
    correr(red, salas, 12, fotos.paso)
    for i in (1, 2, 3):
        numeros = [foto['n'] for _, foto in fotos.recibidas[i]]
        tipos = [tipo for tipo, _ in fotos.recibidas[i]]
        assert numeros == sorted(numeros) and len(numeros) > 45, len(numeros)
        assert tipos[0] == 'nueva' and tipos.count('completa') == 2
        assert not [foto for _, foto in fotos.recibidas[i] if foto['para'] != i]    # a cada uno las suyas


def test_nadie_lee_las_fotos():
    red, salas, _ = montar(2)
    fotos = Fotos([salas[0]])
    correr(red, salas, 3, fotos.paso)
    guardadas = salas[1].tomar_fotos()
    assert len(guardadas) <= 6 and guardadas[0][0] == 'nueva' and guardadas[-1][1]['n'] >= fotos.armadas - 2


# --- Caídas ---

def test_se_cae_y_vuelve_a_su_puesto():
    red, salas, partida = montar(3)
    ana, beto, caro = salas
    beto.transporte.se_cae()
    correr(red, salas, 0.2)
    assert beto.estado == 'reconectando' and listos(ana) == [True, False, True] and listos(caro) == [True, False, True]
    assert ana.mandos(0, 0)[1] == (0, 0)
    fotos = Fotos(salas)
    correr(red, salas, 2, fotos.paso)
    assert beto.estado == 'conectada' and beto.yo == 1 and listos(ana) == [True] * 3
    assert fotos.recibidas[1][0][0] == 'nueva'
    assert partida.nombres == ['Ana', 'Beto', 'Caro', ''] and not partida.salieron
    assert caro.tomar_avisos() == ['Beto se cayó. Le guardamos el puesto', 'Beto volvió']
    assert beto.tomar_avisos() == ['Caro entró a la sala']


def test_silencio_sin_aviso_de_corte():
    red, salas, _ = montar(2)
    ana, beto = salas
    list(beto.transporte.enlaces.values())[0].muda = True
    correr(red, salas, 4)
    assert beto.estado == 'reconectando' and ana.estado == 'conectada'
    correr(red, salas, 6)
    assert beto.estado == 'conectada' and listos(ana) == [True, True] and beto.yo == 1


def test_un_silencio_corto_se_perdona():
    red, salas, _ = montar(2)
    enlace = list(salas[1].transporte.enlaces.values())[0]
    enlace.muda = True
    correr(red, salas, 4)
    enlace.muda = False
    correr(red, salas, 1.2)
    assert salas[1].estado == 'conectada' and list(salas[1].transporte.enlaces.values())[0] is enlace


def test_el_puesto_se_guarda_un_minuto():
    red, salas, partida = montar(3)
    ana, beto, caro = salas
    beto.transporte.se_cae()
    correr(red, [ana, caro], RESERVA - 2)
    assert len(ana.jugadores) == 3 and not partida.salieron
    correr(red, [ana, caro], 4)
    assert nombres(ana) == nombres(caro) == ['Ana', 'Caro'] and partida.salieron == [1]
    assert len(ana.mandos(0, 0)) == 3
    correr(red, salas, 2)       # vuelve tarde: entra como nuevo
    assert beto.estado == 'conectada' and beto.yo == 1 and partida.nombres == ['Ana', 'Beto', 'Caro', '']
    assert caro.tomar_avisos() == ['Beto se cayó. Le guardamos el puesto']


def test_la_app_dormida_no_cuenta_como_silencio():
    red, salas, _ = montar(2)
    for sala in salas:
        sala.actualizar(3600)
        sala.actualizar(-5)
    correr(red, salas, 1)
    assert [sala.estado for sala in salas] == ['conectada'] * 2 and listos(salas[0]) == [True, True]


def test_salida_limpia_de_un_invitado():
    red, salas, partida = montar(3)
    salas[1].salir()
    correr(red, salas, 0.3)
    assert partida.salieron == [1] and nombres(salas[2]) == ['Ana', 'Caro']
    assert salas[1].estado == 'cerrada'


def test_si_se_va_el_anfitrion_se_acaba():
    red, salas, _ = montar(3)
    salas[0].salir()
    correr(red, salas, 0.3)
    assert salas[0].estado == 'cerrada'
    assert [sala.causa for sala in salas[1:]] == ['fin', 'fin'] and salas[1].estado == 'caida'


def test_si_el_anfitrion_desaparece_se_espera_un_minuto():
    red, salas, _ = montar(2)
    ana, beto = salas
    ana.transporte.se_cae()
    red.salas.clear()
    correr(red, [beto], RESERVA - 5)
    assert beto.estado == 'reconectando'
    correr(red, [beto], 10)
    assert beto.estado == 'caida' and beto.causa == 'perdido'


def test_dos_pestanas_del_mismo_telefono():
    red, salas, _ = montar(2)
    ana, beto = salas
    copia = unir(red, ana.codigo, 'Beto')
    correr(red, salas + [copia], 5)
    assert beto.estado == 'caida' and beto.causa == 'otro' and copia.estado == 'conectada' and copia.yo == 1
    assert len(ana.jugadores) == 2


def test_otra_partida_en_la_misma_sala():
    red, salas, _ = montar(2)
    ana, beto = salas
    fotos = Fotos(salas)
    correr(red, salas, 1, fotos.paso)
    ana.volver_a_esperar()
    correr(red, salas, 0.3, fotos.paso)
    assert beto.estado == ana.estado == 'esperando' and not ana.jugando
    assert ana.empezar() == ['Ana', 'Beto']
    fotos.recibidas[1].clear()
    correr(red, salas, 1, fotos.paso)
    assert beto.estado == 'conectada' and fotos.recibidas[1][0][0] == 'nueva'


def test_sin_servicio_de_encuentro_la_sala_sigue():
    red, salas, _ = montar(2)
    antes = salas[0].revision
    salas[0].transporte.cola.append('s0 senal no')
    correr(red, salas, 0.1)
    assert not salas[0].buscable and salas[0].revision > antes and salas[0].estado == 'conectada'
    salas[0].transporte.cola.append('s0 senal si')
    correr(red, salas, 0.1)
    assert salas[0].buscable


# --- Rostros ---

def rostros_de(sala):
    return [jugador['rostro'] for jugador in sala.jugadores]


def test_todos_ven_el_rostro_de_todos():
    ultimo = [len(opciones) - 1 for _, opciones in PARTES]
    red = RedFalsa()
    ana = crear(red, rostro=CERO)
    correr(red, [ana], 0.2)
    beto = unir(red, ana.codigo, 'Beto', ultimo)
    caro = unir(red, ana.codigo, 'Caro')            # no ha hecho el suyo
    salas = [ana, beto, caro]
    correr(red, salas, 0.5)
    assert [rostros_de(sala) for sala in salas] == [[CERO, ultimo, None]] * 3
    ana.empezar()
    correr(red, salas, 0.3)
    dani = unir(red, ana.codigo, 'Dani', CERO)      # llega con la partida andando
    correr(red, salas + [dani], 0.5)
    assert [rostros_de(sala) for sala in salas + [dani]] == [[CERO, ultimo, None, CERO]] * 4


def test_el_rostro_sigue_a_su_duenio():
    """Al irse alguien los puestos se corren al empezar otra; y quien vuelve de una caída conserva el suyo."""
    otro = [1] * len(PARTES)
    red = RedFalsa()
    ana = crear(red)
    correr(red, [ana], 0.2)
    beto = unir(red, ana.codigo, 'Beto', CERO)
    correr(red, [ana, beto], 0.3)
    caro = unir(red, ana.codigo, 'Caro', otro)
    correr(red, [ana, beto, caro], 0.3)
    beto.salir()
    correr(red, [ana, caro], 0.3)
    ana.empezar()
    correr(red, [ana, caro], 0.3)
    assert caro.yo == 1 and rostros_de(ana) == rostros_de(caro) == [None, otro]
    caro.transporte.cola.append('s1 salio corte')
    correr(red, [ana, caro], 5)
    assert caro.estado == 'conectada' and rostros_de(ana) == rostros_de(caro) == [None, otro]


def test_un_rostro_malo_se_descarta_sin_sacar_a_nadie():
    for malo in ([99] * len(PARTES), [0], 'x', {}, [None] * len(PARTES), [True] * len(PARTES)):
        red = RedFalsa()
        ana = crear(red)
        correr(red, [ana], 0.2)
        beto = unir(red, ana.codigo, 'Beto', malo)
        correr(red, [ana, beto], 0.5)
        assert beto.estado == 'esperando' and rostros_de(ana) == rostros_de(beto) == [None, None]


# --- Mala intención ---

HOSTILES = (
    '', ' ', 'null', '{}', '[]', '[[]]', '[null]', '[1]', '5', '"m"', 'nan', '{"m":1}', '[' * 1500, '[' * 700 + ']' * 700,
    '["m"]', '["m",1,2]', '["m","1",0,0]', '["m",1,1e999,0]', '["m",1,-101,0]', '["m",true,0,0]',
    '["m",1,0.5,0]', '["m",-1,0,0]', '["m",99999999999999999999,0,0]', '["m",1,null,null]',
    '["p"]', '["p",[]]', '["p",null]', '["p","comer"]', '["p",[["x"]]]', '["p",[1,2]]', '["p",{"a":1}]',
    '["hola"]', '["hola",1,2,3]', '["hola",1,true]', '["hola",-1,true]', '["hola",1,"si"]', '["hola",[],{},null]',
    '["sala"]', '["sala",5]', '["sala",[]]', '["sala",[1]]', '["sala",[[0]]]', '["sala",[[0,1,2]]]',
    '["sala",[[0,"a",true],[1,"b",true],[2,"c",true],[3,"d",true],[4,"e",true]]]', '["sala",{"0":1}]', '["sala",[[0,"a",true]]]',
    '["hola","v1","Eva","ficha-larga"]', '["hola","v1","Eva","ficha-larga",null,1]',
    '["f"]', '["f",1]', '["f",1,[]]', '["f","1",{}]', '["f",-5,{}]', '["f",1e400,{}]', '["c",1,null]', '["c",1,"foto"]',
    '["s",1,2,3]', '["borrar",1]', '["__class__",1]', '["al_suceso"]',
    '\x00\x01', '["m",1,2,3,4', '["\\ud800"]', 'x' * 100000, '["p",["usar",' + '9' * 1500 + ']]',
)


def _atacar(red, victima, conexion, antes):
    """Mensajes torcidos y los mismos revueltos a la fuerza."""
    azar = Azar(99)
    for texto in HOSTILES:
        victima.transporte.cola.append('m%d %s' % (conexion, texto))
    base = ['["m",5,10,10]', '["p",["usar",1]]', '["s"]', '["f",9000,{"n":1,"j":5}]', '["c",9000,[["x",1]]]']
    simbolos = '[]{}",:0-9.eE nulltrue\\u\u202eñ'
    for _ in range(300):
        letras = list(base[azar.entero(len(base))])
        for _ in range(1 + azar.entero(4)):
            letras[azar.entero(len(letras))] = simbolos[azar.entero(len(simbolos))]
        victima.transporte.cola.append('m%d %s' % (conexion, ''.join(letras)))
    correr(red, [victima], 1)
    victima.tomar_pedidos()
    victima.tomar_fotos()
    assert (victima.estado, nombres(victima), victima.yo) == antes, (victima.estado, nombres(victima), victima.yo)


def test_un_invitado_hostil_no_dana_al_anfitrion():
    red, salas, partida = montar(3)
    ana = salas[0]
    antes = (ana.estado, nombres(ana), ana.yo)
    _atacar(red, ana, 1, antes)
    _atacar(red, ana, 77, antes)        # conexión que nadie conoce
    for mx, my in ana.mandos(0, 0):
        assert mx * mx + my * my <= 1.0001
    assert partida.nombres == ['Ana', 'Beto', 'Caro', ''] and not partida.salieron


def test_un_anfitrion_hostil_no_dana_al_invitado():
    red, salas, _ = montar(2)
    beto = salas[1]
    _atacar(red, beto, 1, (beto.estado, nombres(beto), beto.yo))


def test_quien_no_saluda_se_va():
    red, salas, _ = montar(1, jugando=False)
    ana = salas[0]
    ana.transporte.cola += ['s50 entro ', 'm50 ["p",["usar",1]]', 'm50 ["m",1,100,0]', 's51 entro ',
                            'm51 ["hola","v1","<img src=x onerror=alert(1)>\\u202e","corta",null]']
    correr(red, salas, 1)
    assert nombres(ana) == ['Ana'] and ana.tomar_pedidos() == []
    sacados = []
    ana.transporte.sacar = lambda conexion, motivo: sacados.append((conexion, motivo))
    correr(red, salas, 9)
    assert sacados == [(50, 'corte')]


def test_saludos_repetidos_no_ocupan_mas_puestos():
    red, salas, _ = montar(2, jugando=False)
    for n in range(5):
        salas[0].transporte.cola.append('m1 ["hola","v1","Otro %d","ficha-nueva-%d",null]' % (n, n))
    correr(red, salas, 0.5)
    assert nombres(salas[0]) == ['Ana', 'Beto']


def test_nombres_hostiles_en_la_lista():
    red, salas, _ = montar(2, jugando=False)
    beto = salas[1]
    beto.transporte.cola.append('m1 ["sala",[[0,"\\u202e\\u200b",true,null],[1,"%s",false,[99]]]]' % ('z' * 900))
    correr(red, [beto], 0.1)
    assert nombres(beto) == ['Preso', 'z' * 12]


# --- Paneles ---

class CampoFalso:
    value = ''


class NavegadorFalso:
    """Lo poco de `js` que usan las vistas. En Python no existe, y en Node no tiene ventana."""

    def __init__(self):
        self.window = self.document = self.performance = self.navigator = self.location = self
        self.campos = {'sala-nombre': CampoFalso(), 'sala-codigo': CampoFalso()}
        self.hash = '#sala=bcdf'
        self.origin = 'https://ejemplo.co'
        self.pathname = '/fuga/'

    def getElementById(self, id):
        return self.campos.get(id)

    def scrollTo(self, x, y):
        pass


class AjustesFalsos:
    apodo = ''

    def guardar(self):
        self.guardados = True


cargadas = []


def cargar_vistas():
    """Las vistas con el navegador falso, como recién abierto. El `js` falso no queda a la vista de otras pruebas."""
    if not cargadas:
        antes = list(sys.modules)
        navegador = sys.modules['js'] = NavegadorFalso()
        from juego.ui import vistas_sala
        cargadas.extend((vistas_sala, navegador))
        for nombre in [nombre for nombre in sys.modules if nombre not in antes]:
            del sys.modules[nombre]
    cargadas[1].__init__()
    return cargadas


def test_los_nombres_ajenos_salen_escapados():
    vistas, _ = cargar_vistas()
    red, salas, _ = montar(1, jugando=False)
    malo = unir(red, salas[0].codigo, '<i onx="1">')
    correr(red, salas + [malo], 0.5)
    assert nombres(salas[0]) == ['Ana', '<i onx="1">']
    for sala in (salas[0], malo):
        html = vistas.espera(sala, True, '')
        assert '<i onx' not in html and '&lt;i onx=&quot;1&quot;&gt;' in html
    assert '"><b' not in vistas.elegir('"><b>', '"><b', '<b>', '<b>') and '&lt;b&gt;' in vistas.caida('<b>')


def test_pasos_de_los_paneles():
    vistas, navegador = cargar_vistas()
    red = RedFalsa()
    ajustes = AjustesFalsos()
    sala = Sala(TransporteFalso(red, 'ficha-de-Ana'))
    pasos = vistas.PasosSala(sala, ajustes)
    assert 'dirección IP' in pasos.html() and 'PeerJS' in pasos.html() and not red.salas
    assert pasos.pulsar('volver') == 'titulo' and pasos.pulsar('aceptar') == ''
    assert ajustes.red_aceptada and ajustes.guardados
    assert 'value="BCDF"' in pasos.html()       # el código venía en el enlace
    assert pasos.pulsar('crear') == '' and sala.estado == 'cerrada' and 'apodo' in pasos.html()
    navegador.campos['sala-nombre'].value = ' Ana '
    navegador.campos['sala-codigo'].value = 'x1'
    pasos.pulsar('entrar')
    assert sala.estado == 'cerrada' and '4 letras' in pasos.html() and 'value="X"' in pasos.html()
    pasos.pulsar('crear')
    assert sala.estado == 'creando' and pasos.cambio() and ajustes.apodo == 'Ana'     # la próxima vez ya sale escrito
    correr(red, [sala], 0.2)
    html = pasos.html()
    assert not pasos.cambio() and '<b>%s</b>' % sala.codigo[0] in html and 'disabled' in html and 'compartir"' not in html
    assert pasos.pulsar('empezar') == '' and pasos.pulsar('seguir') == ''
    beto = unir(red, sala.codigo, 'Beto')
    correr(red, [sala, beto], 0.5)
    assert pasos.cambio() and 'disabled' not in pasos.html() and 'empezar' not in vistas.espera(beto, True, '')
    assert 'sala:seguir' not in pasos.html()
    pasos.guardada = 'día 3'
    assert 'Seguir la del día 3' in pasos.html() and 'Empezar de cero' in pasos.html()
    assert 'sala:seguir' not in vistas.espera(beto, True, '', 'día 3') and pasos.pulsar('seguir') == 'seguir'
    assert pasos.pulsar('empezar') == 'empezar' and pasos.pulsar('volver') == 'titulo' and sala.estado == 'cerrada'
    correr(red, [beto], 0.2)
    assert beto.motivo in vistas.PasosSala(beto, ajustes).html()
    assert vistas.enlace_de('BCDF') == 'https://ejemplo.co/fuga/#sala=BCDF'
