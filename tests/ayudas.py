"""Montajes cortos para las pruebas: poner la hora, el jugador y un guardia donde haga falta."""
import json
from math import pi, sqrt

from juego.datos.mapa_patio4 import CHAZA, TENDERO
from juego.nucleo.azar import Azar
from juego.nucleo.partida import Partida
from juego.nucleo.remota import PartidaRemota

CUADRO = 0.05
ABAJO, IZQUIERDA, DERECHA, ARRIBA = 0, 1, 2, 3
ANGULOS = (pi / 2, pi, 0.0, -pi / 2)
CELDA = (17, 17)
PATIO = (20, 33)


def nueva(semilla=1, guardias=False):
    """Partida a las 06:00. Sin guardias, salvo que se pidan, para que nadie estorbe."""
    p = Partida.nueva(semilla)
    if not guardias:
        p.guardias.clear()
    p.tomar_eventos()
    return p


def poner_hora(p, minuto):
    p.rutina.poner(float(minuto))
    p._empezar_actividad()
    p.tomar_eventos()


def poner(p, casilla, direccion=ABAJO, capa=0):
    p.jugador.colocar(casilla[0] + 0.5, casilla[1] + 0.5)
    p.jugador.dir = direccion
    p.jugador.capa = capa


def un_guardia(p, x, y, direccion, n=0):
    """Deja solo al guardia `n`, en (x, y) con decimales y mirando hacia `direccion`."""
    guardia = Partida.nueva(1).guardias[n]
    p.guardias.clear()
    p.guardias.append(guardia)
    guardia.colocar(x, y)
    guardia.dir = direccion
    guardia.angulo = ANGULOS[direccion]
    return guardia


def traer_tendero(p):
    for preso in p.presos:
        if preso.id == TENDERO:
            preso.colocar(CHAZA[0] + 0.5, CHAZA[1] + 0.5)


def correr(p, segundos, mx=0, my=0):
    for _ in range(int(segundos / CUADRO + 0.5)):
        p.actualizar(CUADRO, mx, my)


def dar(p, *objetos):
    for id_objeto in objetos:
        assert p.bolso.agregar(id_objeto), 'no cupo ' + id_objeto


def en_bolso(p):
    return [casilla[0] for casilla in p.bolso.casillas]


def accion(p, id_accion):
    for una in p.acciones():
        if una['id'] == id_accion:
            return una
    return None


def hacer(p, id_accion, maximo=4):
    """Inicia la acción y espera a que termine."""
    assert p.iniciar_accion(id_accion), 'no se pudo ' + id_accion + ': ' + str(p.acciones())
    for _ in range(int(maximo / CUADRO)):
        if p.accion_en_curso is None:
            return
        p.actualizar(CUADRO, 0, 0)
    assert p.accion_en_curso is None, 'no terminó ' + id_accion


def tipos(p, tipo):
    """Datos de los eventos pendientes de ese tipo."""
    return [dato for t, dato in p.tomar_eventos() if t == tipo]


def cerca(a, b, margen=0.001):
    return abs(a - b) <= margen


def abrir_hueco(p, tapado=True):
    for _ in range(3):
        p.tunel.golpear()
    p.tunel.tapado = tapado


def es_error_de_valor(funcion):
    """True si lanza ValueError; cualquier otra excepción se deja pasar para que la prueba falle."""
    try:
        funcion()
    except ValueError:
        return True
    return False


# --- En grupo ---

NOMBRES = ('Ana', 'Beto', 'Caro', 'Dani')


def nuevo_grupo(cuantos, guardias=False, semilla=1):
    p = Partida.nueva(semilla, NOMBRES[:cuantos])
    if not guardias:
        p.guardias.clear()
    return p


def correr_grupo(p, segundos, mandos=()):
    for _ in range(int(segundos / CUADRO + 0.5)):
        p.actualizar_todos(CUADRO, mandos)


def hacer_en_grupo(p, i, id_accion, maximo=4):
    """El jugador `i` hace la acción; los demás siguen quietos."""
    vista = p.vista(i)
    assert vista.iniciar_accion(id_accion), 'no se pudo ' + id_accion + ': ' + str(vista.acciones())
    for _ in range(int(maximo / CUADRO)):
        if vista.accion_en_curso is None:
            return
        p.actualizar_todos(CUADRO, ())
    assert vista.accion_en_curso is None, 'no terminó ' + id_accion


def acostar(p, i):
    """Lo lleva junto a su cama y lo acuesta."""
    x, y = p.vista(i).cama
    poner(p.vista(i), (x + (1 if x < 18 else -1), y), IZQUIERDA if x < 18 else DERECHA)
    assert p.vista(i).iniciar_accion('dormir'), (i, p.vista(i).acciones())


def vaciar_eventos(p):
    for i in range(4):
        if p.vista(i):
            p.vista(i).tomar_eventos()


# --- Por red ---

PASO_RED = 1 / 60


def por_red(dato):
    """Como llega al otro teléfono: pasado por JSON."""
    return json.loads(json.dumps(dato))


class Enlace:
    """Un anfitrión y un invitado (el jugador 1) con el ritmo de juego/ui/red.py: 20 mandos y 12 fotos por segundo.

    Los mandos y las fotos ligeras se pueden perder; los pedidos y las completas no.
    """

    def __init__(self, partida, ida=0.05, vuelta=0.05, perdida=0.0, semilla=1):
        self.p = partida
        self.vista = partida.vista(1)
        self.remota = PartidaRemota(por_red(self.vista.foto(True)))
        self.ida = ida
        self.vuelta = vuelta
        self.perdida = perdida
        self.azar = Azar(semilla)
        self.reloj = 0.0
        self.mando = (0, 0)
        self._subida = []           # [cuándo llega, qué es, contenido]
        self._bajada = []
        self._mando_en = self._foto_en = 0.0
        self._completa_en = 5.0
        self.eventos = []           # todos los que ha visto el invitado

    def cuadro(self, mx=0, my=0, mando_anfitrion=(0, 0)):
        self.reloj += PASO_RED
        self._mandar(mx, my)
        for tipo, contenido in self._llegaron(self._subida):
            if tipo == 'mando':
                self.mando = contenido
            else:
                self.p.ejecutar(1, contenido)
        self.p.actualizar_todos(PASO_RED, (mando_anfitrion, self.mando))
        self._fotografiar()
        for _, foto in self._llegaron(self._bajada):
            self.remota.aplicar(foto)
        self.remota.actualizar(PASO_RED, mx, my)
        self.eventos += self.remota.tomar_eventos()

    def correr(self, segundos, mx=0, my=0):
        for _ in range(int(segundos / PASO_RED + 0.5)):
            self.cuadro(mx, my)

    def _mandar(self, mx, my):
        if self.reloj >= self._mando_en:
            self._mando_en = self.reloj + 0.049
            if not self._se_pierde():
                self._subida.append([self.reloj + self.ida, 'mando', (round(mx * 100) / 100, round(my * 100) / 100)])
        for pedido in self.remota.tomar_pedidos():
            self._subida.append([self.reloj + self.ida, 'pedido', por_red(pedido)])

    def _fotografiar(self):
        if self.reloj < self._foto_en:
            return
        self._foto_en = self.reloj + 1 / 12
        completa = self.reloj >= self._completa_en
        if completa:
            self._completa_en = self.reloj + 5
        foto = por_red(self.vista.foto(completa))
        if completa or not self._se_pierde():
            self._bajada.append([self.reloj + self.vuelta, 'foto', foto])

    def _se_pierde(self):
        return self.azar.decimal(0, 1) < self.perdida

    def _llegaron(self, viaje):
        listos = [uno[1:] for uno in viaje if uno[0] <= self.reloj]
        viaje[:] = [uno for uno in viaje if uno[0] > self.reloj]
        return listos

    def separacion(self):
        """Casillas entre donde el invitado se ve y donde el anfitrión lo tiene."""
        dx = self.remota.jugador.x - self.vista.jugador.x
        dy = self.remota.jugador.y - self.vista.jugador.y
        return sqrt(dx * dx + dy * dy)


def sin_vigilar(p):
    """Los guardias caminan en su sitio, pero no miran ni persiguen: para probar otra cosa con calma."""
    p._vigilar = lambda dt, jugando: None
    return p
