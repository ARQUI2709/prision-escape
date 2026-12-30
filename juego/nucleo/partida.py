"""La partida: la cárcel andando con 1 a 4 jugadores.

Partida es también la Vista del jugador 0 (el anfitrión): con un solo jugador es todo lo que usa la interfaz.
Los puestos son fijos: si alguien se va, los demás conservan su número y el suyo queda para el próximo que llegue.
"""
from juego.datos.horario import FALTAS, FIN_DIA, HORA_REQUISA, INICIO_DIA, MINUTOS_POR_SEGUNDO
from juego.datos.mapa_patio4 import JUGADORES_MAXIMOS, PUERTA_CELDA
from juego.datos.objetos import OBJETOS
from juego.datos.textos import MENSAJES, NOMBRE_SOLO
from juego.nucleo import guardado, reflectores, reglas
from juego.nucleo.carcel import Carcel
from juego.nucleo.ficha import acotar
from juego.nucleo.jugador import SUPERFICIE, TUNEL
from juego.nucleo.presos import repartir
from juego.nucleo.revisar import limpiar_nombre
from juego.nucleo.rutina import INICIO_NOCHE
from juego.nucleo.vigilancia import LUGAR_CELDA, mover_guardias
from juego.nucleo.vista import Vista

QUIETO = (0.0, 0.0)
# Lo que puede pedir un invitado: nombre del método y tipo de su único dato (None si no lleva)
PEDIDOS = {
    'iniciar_accion': str, 'fabricar': str, 'usar': int, 'botar': int, 'guardar': int, 'sacar': int, 'comprar': int,
    'continuar': None,
}
MAXIMO_TEXTO = 20


class Partida(Vista):
    def __init__(self, semilla: int = 1, nombre: str = NOMBRE_SOLO):
        Vista.__init__(self, self, Carcel(semilla), 0, nombre)
        self.azar = self.carcel.azar
        self.presentes = [self]             # una Vista por jugador, por orden de puesto
        self._sin_nadie = 0.0               # segundos desde que nadie está en juego
        self.acomodar()

    # --- Crear, guardar y cargar -----------------------------------------------------------

    @staticmethod
    def nueva(semilla: int, nombres=(NOMBRE_SOLO,)):
        """De 1 a 4 nombres; el primero es el del anfitrión."""
        p = Partida(semilla, limpiar_nombre(nombres[0], 0))
        for i, nombre in enumerate(nombres[1:JUGADORES_MAXIMOS]):
            p.sentar(i + 1, limpiar_nombre(nombre, i + 1))
        p.botin.renovar()
        repartir(p.presos, p.momento, p.azar)
        return p

    @staticmethod
    def desde_dict(d: dict):
        return guardado.cargar(Partida(1), d)

    @staticmethod
    def retomar(d: dict, nombres: list):
        """Una partida guardada con el grupo de hoy: quien está en nombres[i] queda en el puesto i.

        ValueError si `d` no sirve. El anfitrión (0) sigue con lo del puesto 0 aunque cambie de nombre. Los demás
        recuperan lo suyo si su nombre es el mismo; los nuevos entran como en sumar_jugador, y lo de quien no vino
        queda en el escondite.
        """
        p = Partida.desde_dict(d)
        p._reunir([limpiar_nombre(nombre, i) for i, nombre in enumerate(nombres[:JUGADORES_MAXIMOS])])
        return p

    def a_dict(self) -> dict:
        return guardado.a_dict(self)

    # --- El grupo --------------------------------------------------------------------------

    def vista(self, i):
        """La vista del jugador `i`, o None si ese puesto está vacío."""
        for vista in self.presentes:
            if vista.yo == i and not isinstance(i, bool):
                return vista
        return None

    def sumar_jugador(self, nombre) -> int:
        """Entra alguien nuevo: en la celda, o en el calabozo si ya la cerraron. Devuelve su puesto, o -1."""
        i = 0
        while self.vista(i):
            i += 1
        if i >= JUGADORES_MAXIMOS or self.terminada:
            return -1
        self._contar_a_otros(self._recibir(i, limpiar_nombre(nombre, i)), MENSAJES['otro_llego'])
        return i

    def _recibir(self, i: int, nombre: str):
        """Entra a una partida que ya empezó."""
        vista = self.sentar(i, nombre)
        vista.tiempo_en_sitio = float(reglas.SEGUNDOS_EN_SITIO)     # no le cobran la falta de lo que ya empezó
        if self.es_noche and not self.mapa.puerta_abierta(PUERTA_CELDA[0], PUERTA_CELDA[1]):
            vista.encerrar('llegada', [])
        return vista

    def sentar(self, i: int, nombre: str):
        """Crea la vista de un jugador nuevo en el puesto `i`, en su celda y con lo de quien empieza."""
        vista = Vista(self, self.carcel, i, self._nombre_libre(nombre))
        self.presentes.append(vista)
        self.presentes.sort(key=_por_puesto)
        self.acomodar()
        return vista

    def retirar_jugador(self, i):
        """Se va un invitado: lo que llevaba queda en el escondite hasta donde quepa. El anfitrión no puede irse."""
        vista = self.vista(i)
        if vista is None or vista is self:
            return
        vista.vigilancia.dejar_de_mirar()
        self.rutas.dejar_de_perseguir(i)
        for casilla in vista.bolso.casillas:
            self.escondite.recibir(casilla)
        if vista.cama_muneco:
            self.escondite.agregar('muneco')
        self.presentes.remove(vista)
        self.acomodar()
        self._contar_a_otros(vista, MENSAJES['otro_se_fue'])
        self.emitir('guardar', None)

    def _reunir(self, nombres: list):
        """Deja en los puestos 0, 1, 2… a los de `nombres`, en ese orden y sin avisarle a nadie."""
        vienen = [self]                     # la vista guardada de cada uno, o None si es nuevo
        for nombre in nombres[1:]:
            suyas = [vista for vista in self.presentes if vista.nombre == nombre and vista not in vienen]
            vienen.append(suyas[0] if suyas else None)
        for vista in list(self.presentes):
            if vista not in vienen:
                self.retirar_jugador(vista.yo)
        self.presentes = [self]
        if nombres:
            self.jugador.nombre = nombres[0]
        for i in range(1, len(vienen)):
            if vienen[i] is None:
                self._recibir(i, nombres[i])
            else:
                vienen[i].cambiar_puesto(i, self._nombre_libre(nombres[i]))
                self.presentes.append(vienen[i])
        self.acomodar()
        for vista in self.presentes:
            vista.tomar_eventos()

    def acomodar(self):
        self.carcel.acomodar([vista.jugador for vista in self.presentes])

    def _nombre_libre(self, nombre: str) -> str:
        """Dos personas con el mismo nombre no se distinguen: la segunda lleva número."""
        usados = [vista.nombre for vista in self.presentes]
        libre = nombre
        numero = 2
        while libre in usados:
            libre = f'{nombre[:reglas.LARGO_NOMBRE - 2]} {numero}'
            numero += 1
        return libre

    def _contar_a_otros(self, vista, texto: str):
        for otra in self.presentes:
            if otra is not vista:
                otra.avisar(texto.format(vista.nombre))

    def _jugando(self) -> list:
        return [vista for vista in self.presentes if vista.jugador.estado == 'jugando']

    def _cuerpos(self) -> list:
        """Posiciones x, y, x, y… de los que siguen en juego: ni puertas ni mallas se cierran sobre ellos."""
        cuerpos = []
        for vista in self._jugando():
            cuerpos.append(vista.jugador.x)
            cuerpos.append(vista.jugador.y)
        return cuerpos

    # --- Pedidos de los invitados ----------------------------------------------------------

    def ejecutar(self, i, pedido) -> bool:
        """Hace lo que pide el jugador `i`: [nombre], [nombre, dato] o [nombre, casilla, id del objeto que espera ahí].

        El pedido viene de otro teléfono: si algo no es exactamente como debe ser, no hace nada.
        """
        vista = self.vista(i)
        if vista is None:
            return False
        vista.pedidos_atendidos += 1
        if not isinstance(pedido, (list, tuple)) or not pedido or not isinstance(pedido[0], str):
            return False
        nombre = pedido[0]
        if nombre not in PEDIDOS:
            return False
        tipo = PEDIDOS[nombre]
        if tipo is None:
            return len(pedido) == 1 and _continuar(vista)
        if len(pedido) not in (2, 3) or isinstance(pedido[1], bool) or not isinstance(pedido[1], tipo):
            return False
        dato = pedido[1]
        if tipo is str:
            if len(pedido) == 3 or len(dato) > MAXIMO_TEXTO:
                return False
        elif len(pedido) == 3:
            dato = _ubicar(_lista_de(vista, nombre), dato, pedido[2])
        return bool(getattr(vista, nombre)(dato))

    # --- Cada cuadro -----------------------------------------------------------------------

    def actualizar(self, dt, mx, my):
        """Avanza la partida moviendo solo al jugador 0."""
        self.actualizar_todos(dt, ((mx, my),))

    def actualizar_todos(self, dt, mandos):
        """Avanza un cuadro. `mandos` trae el joystick (mx, my) de cada puesto; el que falte está quieto."""
        dt = acotar(dt, 0.0, reglas.DT_MAXIMO)
        if dt == 0:
            return
        self.carcel.segundos += dt
        jugando = self._jugando()
        if not jugando:
            self._esperar_amanecer(dt)
            return
        if jugando[0].durmiendo and self._saltar_noche():       # el que faltaba cayó, se fugó o se fue
            return
        self._avanzar_reloj(dt)
        self._mover_jugadores(dt, mandos)
        jugando = self._jugando()
        if not jugando:             # el último salió por la malla
            return
        self.rutas.procesar(self.mapa.paso_guardias)
        for preso in self.presos:
            preso.actualizar(dt, self.momento, self.presos, self.rutas, self.azar)
        self._vigilar(dt, jugando)

    def _avanzar_reloj(self, dt: float):
        rutina = self.rutina
        antes = rutina.minuto
        ahora = antes + dt * MINUTOS_POR_SEGUNDO
        if ahora >= FIN_DIA:
            self._amanecer()
            return
        rutina.minuto = ahora
        if antes < HORA_REQUISA <= ahora:
            self._requisar()
        if antes < INICIO_NOCHE <= ahora:
            self.mapa.poner_puertas(False, *self._cuerpos())
            self._avisar_a_todos(MENSAJES['cierre'], 'puerta')
        if ahora >= rutina.fin:
            self._cobrar_faltas()
            rutina.poner(ahora)
            self._empezar_actividad()
        self.carcel.reflectores = reflectores.posiciones(ahora)

    def _empezar_actividad(self):
        self.mapa.forzadas = []
        self.mapa.poner_puertas(not self.es_noche, *self._cuerpos())
        for guardia in self.guardias:
            guardia.cambiar_momento()
        repartir(self.presos, self.momento, self.azar)
        for vista in self.presentes:
            vista.ya_comio = False
            vista.tiempo_en_sitio = 0.0
            vista.emitir('actividad', self.actividad)
            vista.sonar('campana')
        self.emitir('guardar', None)

    def _cobrar_faltas(self):
        castigo = FALTAS.get(self.actividad, 0)
        if not castigo:
            return
        for vista in self._jugando():
            if vista.tiempo_en_sitio < reglas.SEGUNDOS_EN_SITIO:
                vista.vigilancia.sumar(castigo)
                vista.avisar(MENSAJES['falta'].format(self.actividad_nombre), 'alerta')

    def _mover_jugadores(self, dt: float, mandos):
        jugando = self._jugando()
        for vista in jugando:
            mx, my = _mando(mandos, vista.yo)
            vista.mover(dt, mx, my)
        if self.mapa.hay_pendientes:
            self.mapa.terminar_pendientes(*self._cuerpos())
        for vista in jugando:
            if vista.jugador.capa == SUPERFICIE and vista.zona == 'afuera':
                vista.liberar('malla')

    def soltar_repetidas(self):
        """Alguien terminó una acción: los que hacían lo mismo en el mismo sitio ya no tienen que seguir."""
        if len(self.presentes) > 1:
            for vista in self.presentes:
                vista.soltar_repetida()

    def _vigilar(self, dt: float, jugando: list):
        oscuro = self.oscuridad >= 0.5
        en_ronda = []
        for vista in jugando:
            vigilancia = vista.vigilancia
            vigilancia.situacion = vista.situacion
            if vigilancia.mirar(vista.jugador, self.mapa.tapa_vista, oscuro) and vista.accion_en_curso:
                vista.notar_acto()
            if vigilancia.pasa_ronda():
                en_ronda.append(vista)
        if en_ronda:
            self._rondar(en_ronda, jugando)
        for vista in jugando:
            cambio = vista.vigilancia.actualizar(dt, vista.jugador, vista.vigilancia.situacion, self.reflectores)
            if cambio == 'empieza':
                vista.jugador.durmiendo = False
                vista.avisar(MENSAJES['persecucion'], 'alerta')
            elif cambio == 'termina':
                self.rutas.dejar_de_perseguir(vista.yo)
                vista.avisar(MENSAJES['perdido'])
        mover_guardias(dt, self.guardias, jugando, self.momento, self.mapa, self.rutas, self.azar)
        for vista in jugando:
            jugador = vista.jugador
            if vista.vigilancia.lo_alcanzan(jugador):
                vista._atrapar()
            elif jugador.capa == SUPERFICIE and vista.zona in self.zonas_permitidas:
                vista.tiempo_en_sitio += dt

    def _avisar_a_todos(self, texto: str, sonido: str = ''):
        for vista in self.presentes:
            vista.avisar(texto, sonido)

    # --- Revisiones ------------------------------------------------------------------------

    def _requisar(self):
        """A las 10:00 revisan la celda: del hueco responden todos; del muñeco, su dueño."""
        if self.tunel.a_la_vista:
            self.descubrir_hueco()
            for vista in self._jugando():
                vista.vigilancia.sumar(reglas.SOSPECHA_REQUISA_HUECO)
                vista.avisar(MENSAJES['requisa_hueco'], 'alerta')
        for vista in self.presentes:
            if vista.cama_muneco:
                vista.cama_muneco = False
                if vista.estado == 'jugando':
                    vista.vigilancia.sumar(reglas.SOSPECHA_REQUISA_MUNECO)
                vista.avisar(MENSAJES['requisa_muneco'], 'alerta')

    def _rondar(self, revisados: list, jugando: list):
        """Un guardia pasó frente a la celda: siempre nota un hueco destapado y, de noche, qué camas están vacías."""
        if self.tunel.a_la_vista:
            self.descubrir_hueco()
            for vista in jugando:
                vista.avisar(MENSAJES['ronda_hueco'], 'alerta')
                if vista.persecucion:
                    continue
                if self.es_noche:
                    vista.vigilancia.alarmar(LUGAR_CELDA[0], LUGAR_CELDA[1])
                else:
                    vista.vigilancia.sumar(reglas.SOSPECHA_REQUISA_HUECO)
        elif self.es_noche:
            for vista in revisados:
                en_celda = vista.jugador.capa == SUPERFICIE and vista.zona == 'celda_propia'
                if not en_celda and not vista.cama_muneco:
                    vista.vigilancia.alarmar(LUGAR_CELDA[0], LUGAR_CELDA[1])
                    vista.avisar(MENSAJES['ronda_vacia'], 'alerta')

    def descubrir_hueco(self):
        """Rellenan el túnel; a quien estaba dentro lo sacan a la celda."""
        self.tunel.rellenar()
        for vista in self.presentes:
            if vista.jugador.capa == TUNEL and vista.estado == 'jugando':
                vista.sacar_del_tunel()

    # --- Noche y amanecer ------------------------------------------------------------------

    def al_acostarse(self, vista):
        """Si ya nadie falta, salta la noche; si no, avisa a quién se espera."""
        if self._saltar_noche():
            return
        vista.avisar(MENSAJES['acostado'].format(', '.join(self.esperando)))
        self._contar_a_otros(vista, MENSAJES['otro_acostado'])

    def _saltar_noche(self) -> bool:
        """Con todos acostados, la sospecha baja como si hubieran esperado despiertos."""
        jugando = self._jugando()
        if not jugando or self.esperando:
            return False
        segundos = (FIN_DIA - self.minuto) / MINUTOS_POR_SEGUNDO
        for vista in jugando:
            vista.vigilancia.sumar(-reglas.BAJADA_OK * segundos)
        for preso in self.presos:
            preso.ir_a_celda()
        self._amanecer()
        return True

    def _amanecer(self):
        self.dia += 1
        self._sin_nadie = 0.0
        for vista in self.presentes:
            if vista.estado != 'libre':
                vista.despertar()
        if self.mapa.cortes:
            self.mapa.reparar_malla(*self._cuerpos())
            for vista in self._jugando():
                vista.vigilancia.sumar(reglas.SOSPECHA_CORTES)
                vista.avisar(MENSAJES['corte_visto'], 'alerta')
        self.mapa.renovar_contenedores()
        self.botin.renovar()
        self.carcel.reflectores = []
        self.rutina.poner(float(INICIO_DIA))
        for vista in self.presentes:
            vista.emitir('dia', self.dia)
            vista.avisar(MENSAJES['amanecer'].format(self.dia))
        self._empezar_actividad()

    def adelantar_amanecer(self):
        """Nadie está en juego: amanece de una vez y los del calabozo vuelven a su celda."""
        if self._jugando() or self.terminada:
            return
        for guardia in self.guardias:
            guardia.reiniciar()
        for preso in self.presos:
            preso.ir_a_celda()
        self._amanecer()

    def _esperar_amanecer(self, dt: float):
        """En grupo amanece solo tras un respiro; quien juega solo sale cuando quiera, con continuar()."""
        if len(self.presentes) == 1 or self.terminada:
            return
        self._sin_nadie += dt
        if self._sin_nadie >= reglas.PAUSA_SIN_NADIE:
            self.adelantar_amanecer()

    def al_salir_del_juego(self, vista, texto: str):
        """Atraparon a alguien o se fugó; el resto sigue."""
        if self._jugando():
            vista.vigilancia.dejar_de_mirar()
            self.rutas.dejar_de_perseguir(vista.yo)
        elif vista.estado == 'calabozo':
            self.carcel.reflectores = []
        self._contar_a_otros(vista, texto)


# --- Datos que llegan de afuera ------------------------------------------------------------

def _por_puesto(vista) -> int:
    return vista.yo


def _mando(mandos, i: int) -> tuple:
    """El joystick del jugador `i`, dentro de sus límites."""
    if i >= len(mandos) or not isinstance(mandos[i], (list, tuple)) or len(mandos[i]) != 2:
        return QUIETO
    return acotar(mandos[i][0], -1.0, 1.0), acotar(mandos[i][1], -1.0, 1.0)


def _continuar(vista) -> bool:
    antes = vista.estado
    vista.continuar()
    return vista.estado != antes


def _lista_de(vista, nombre: str) -> list:
    """Ids de la lista a la que se refiere el número de un pedido."""
    if nombre == 'comprar':
        return vista.botin.tienda
    inventario = vista.escondite if nombre == 'sacar' else vista.bolso
    return [casilla[0] for casilla in inventario.casillas]


def _ubicar(ids: list, i: int, esperado) -> int:
    """Dónde está ahora lo que el invitado vio en la casilla `i`: otro pudo sacar algo antes y correr la lista."""
    if 0 <= i < len(ids) and ids[i] == esperado:
        return i
    if isinstance(esperado, str) and esperado in OBJETOS and esperado in ids:
        return ids.index(esperado)
    return -1
