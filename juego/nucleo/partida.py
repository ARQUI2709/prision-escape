"""La partida: une todas las piezas y es lo único que usa la interfaz."""
from juego.datos.horario import FALTAS, FIN_DIA, HORA_REQUISA, INICIO_DIA, MINUTOS_POR_SEGUNDO
from juego.datos.mapa_patio4 import CALABOZO, ESCONDITE, HUECO, INICIO, TENDERA
from juego.datos.objetos import CASILLAS_BOLSO, CASILLAS_ESCONDITE, OBJETOS, PESOS_INICIALES
from juego.datos.textos import ACCIONES, MENSAJES
from juego.nucleo import acciones, fabricacion, guardado, guia, reflectores, reglas
from juego.nucleo.azar import Azar
from juego.nucleo.botin import Botin
from juego.nucleo.guardias import crear_guardias
from juego.nucleo.inventario import Inventario
from juego.nucleo.jugador import SUPERFICIE, TUNEL, Jugador
from juego.nucleo.mapa import Mapa
from juego.nucleo.presos import crear_presos, repartir
from juego.nucleo.rutas import Rutas
from juego.nucleo.rutina import INICIO_NOCHE, Rutina
from juego.nucleo.tunel import Tunel
from juego.nucleo.vigilancia import LUGAR_CELDA, Vigilancia, calcular_situacion

MAXIMO_EVENTOS = 200
SONIDO_AL_HACER = {'picar': 'cavar', 'cavar': 'cavar', 'cortar': 'cortar'}
SEGUNDOS_ENTRE_SONIDOS = 0.75


class Partida:
    def __init__(self, semilla: int = 1):
        self.azar = Azar(semilla)
        self.rutina = Rutina()
        self.mapa = Mapa()
        self.rutas = Rutas()
        self.tunel = Tunel()
        self.jugador = Jugador()
        self.guardias = crear_guardias()
        self.presos = crear_presos()
        self.vigilancia = Vigilancia(self.guardias)
        self.botin = Botin(self.azar)
        self.bolso = Inventario(CASILLAS_BOLSO)
        self.escondite = Inventario(CASILLAS_ESCONDITE)
        self.estado = 'jugando'
        self.resumen = None
        self.dia = 1
        self.energia = 100.0
        self.pesos = PESOS_INICIALES
        self.piezas_hoy = 0
        self.ya_comio = False
        self.tiempo_en_sitio = 0.0      # segundos en la zona que tocaba durante esta actividad
        self.cama_muneco = False
        self.veces_atrapado = 0
        self.charlas = {}               # siguiente frase de cada persona
        self.reflectores = []
        self.accion_en_curso = None
        self._segundos_accion = 0.0
        self._acto_notado = False
        self._eventos = []

    # --- Crear, guardar y cargar -----------------------------------------------------------

    @staticmethod
    def nueva(semilla: int):
        p = Partida(semilla)
        p.botin.renovar()
        repartir(p.presos, p.momento, p.azar)
        return p

    @staticmethod
    def desde_dict(d: dict):
        return guardado.cargar(Partida(1), d)

    def a_dict(self) -> dict:
        return guardado.a_dict(self)

    # --- Lectura ---------------------------------------------------------------------------

    @property
    def minuto(self) -> float:
        return self.rutina.minuto

    @property
    def actividad(self) -> str:
        return self.rutina.actividad

    @property
    def actividad_nombre(self) -> str:
        return self.rutina.nombre

    @property
    def actividad_restante(self) -> float:
        return self.rutina.restante

    @property
    def momento(self) -> str:
        return self.rutina.momento

    @property
    def zonas_permitidas(self) -> tuple:
        return self.rutina.zonas

    @property
    def en_gracia(self) -> bool:
        return self.rutina.en_gracia

    @property
    def es_noche(self) -> bool:
        return self.rutina.es_noche

    @property
    def oscuridad(self) -> float:
        return self.rutina.oscuridad

    @property
    def zona(self) -> str:
        return self.mapa.zona(self.jugador.x, self.jugador.y)

    @property
    def situacion(self) -> str:
        return calcular_situacion(self.rutina, self.zona, self.jugador.capa)

    @property
    def sospecha(self) -> float:
        return self.vigilancia.sospecha

    @property
    def persecucion(self) -> bool:
        return self.vigilancia.persecucion

    @property
    def visto(self) -> bool:
        return self.vigilancia.visto

    @property
    def alcanza_para_algo(self) -> bool:
        for articulo in self.tienda():
            if articulo['alcanza']:
                return True
        return False

    def hora_texto(self) -> str:
        return self.rutina.hora_texto()

    # --- Eventos ---------------------------------------------------------------------------

    def tomar_eventos(self) -> list:
        eventos = self._eventos
        self._eventos = []
        return eventos

    def emitir(self, tipo: str, dato):
        self._eventos.append((tipo, dato))
        if len(self._eventos) > MAXIMO_EVENTOS:     # nadie los está leyendo
            self._eventos.pop(0)

    def sonar(self, sonido: str):
        self.emitir('sonido', sonido)

    def avisar(self, texto: str, sonido: str = ''):
        self.emitir('mensaje', texto)
        if sonido:
            self.sonar(sonido)

    def rechazar(self, texto: str) -> bool:
        self.avisar(texto, 'error')
        return False

    # --- Cada cuadro -----------------------------------------------------------------------

    def actualizar(self, dt, mx, my):
        if self.estado != 'jugando':
            return
        dt = _acotar(dt, 0.0, reglas.DT_MAXIMO)
        if dt == 0:
            return
        self._avanzar_reloj(dt)
        self._mover_jugador(dt, _acotar(mx, -1.0, 1.0), _acotar(my, -1.0, 1.0))
        if self.estado != 'jugando':        # salió por la malla
            return
        self.rutas.procesar(self.mapa.paso_guardias)
        for preso in self.presos:
            preso.actualizar(dt, self.momento, self.presos, self.rutas, self.azar)
        self._vigilar(dt)

    def _avanzar_reloj(self, dt: float):
        rutina = self.rutina
        antes = rutina.minuto
        ahora = antes + dt * MINUTOS_POR_SEGUNDO
        if ahora >= FIN_DIA:
            self.amanecer(self.energia + reglas.ENERGIA_AMANECER)
            return
        rutina.minuto = ahora
        if antes < HORA_REQUISA <= ahora:
            self._requisar()
        if antes < INICIO_NOCHE <= ahora:
            self.mapa.poner_puertas(False, self.jugador.x, self.jugador.y)
            self.avisar(MENSAJES['cierre'], 'puerta')
        if ahora >= rutina.fin:
            self._cobrar_falta()
            rutina.poner(ahora)
            self._empezar_actividad()
        self.reflectores = reflectores.posiciones(ahora)

    def _empezar_actividad(self):
        self.ya_comio = False
        self.tiempo_en_sitio = 0.0
        self.mapa.forzadas = []
        self.mapa.poner_puertas(not self.es_noche, self.jugador.x, self.jugador.y)
        for guardia in self.guardias:
            guardia.cambiar_momento()
        repartir(self.presos, self.momento, self.azar)
        self.emitir('actividad', self.actividad)
        self.sonar('campana')
        self.emitir('guardar', None)

    def _cobrar_falta(self):
        castigo = FALTAS.get(self.actividad, 0)
        if castigo and self.tiempo_en_sitio < reglas.SEGUNDOS_EN_SITIO:
            self.vigilancia.sumar(castigo)
            self.avisar(MENSAJES['falta'].format(self.actividad_nombre), 'alerta')

    def _mover_jugador(self, dt: float, mx: float, my: float):
        quiere_moverse = mx * mx + my * my >= reglas.ZONA_MUERTA ** 2
        if self.accion_en_curso:
            if not quiere_moverse or self._segundos_accion < reglas.MARGEN_CANCELAR:
                self.jugador.moviendo = False
                self._avanzar_accion(dt)
                return
            self.accion_en_curso = None
        jugador = self.jugador
        libre = self.tunel.libre if jugador.capa == TUNEL else self.mapa.libre
        velocidad = reglas.VELOCIDAD if self.energia >= reglas.ENERGIA_CANSADO else reglas.VELOCIDAD_CANSADO
        if jugador.caminar(libre, mx, my, velocidad * dt):
            self.cansar(reglas.GASTO_CAMINAR * dt)
        if self.mapa.hay_pendientes:
            self.mapa.terminar_pendientes(jugador.x, jugador.y)
        if jugador.capa == SUPERFICIE and self.zona == 'afuera':
            self.liberar('malla')

    def _vigilar(self, dt: float):
        jugador = self.jugador
        vigilancia = self.vigilancia
        situacion = self.situacion
        if vigilancia.mirar(jugador, self.mapa.tapa_vista, self.oscuridad >= 0.5) and self.accion_en_curso:
            self._notar_acto()
        if vigilancia.pasa_ronda():
            self._rondar()
        cambio = vigilancia.actualizar(dt, jugador, situacion, self.reflectores)
        if cambio == 'empieza':
            self.avisar(MENSAJES['persecucion'], 'alerta')
        elif cambio == 'termina':
            self.rutas.dejar_de_perseguir()
            self.avisar(MENSAJES['perdido'])
        vigilancia.mover_guardias(dt, jugador, situacion, self.momento, self.mapa, self.rutas, self.azar)
        if vigilancia.lo_alcanzan(jugador):
            self._atrapar()
            return
        if jugador.capa == SUPERFICIE and self.zona in self.zonas_permitidas:
            self.tiempo_en_sitio += dt

    # --- Revisiones ------------------------------------------------------------------------

    def _requisar(self):
        """A las 10:00 revisan la celda."""
        if self.tunel.a_la_vista:
            self._descubrir_hueco()
            self.vigilancia.sumar(reglas.SOSPECHA_REQUISA_HUECO)
            self.avisar(MENSAJES['requisa_hueco'], 'alerta')
        if self.cama_muneco:
            self.cama_muneco = False
            self.vigilancia.sumar(reglas.SOSPECHA_REQUISA_MUNECO)
            self.avisar(MENSAJES['requisa_muneco'], 'alerta')

    def _rondar(self):
        """Un guardia pasó frente a la celda: siempre nota un hueco destapado y, de noche, si falta el preso."""
        en_celda = self.jugador.capa == SUPERFICIE and self.zona == 'celda_propia'
        if self.tunel.a_la_vista:
            self._descubrir_hueco()
            self.avisar(MENSAJES['ronda_hueco'], 'alerta')
            if self.es_noche:
                self.vigilancia.alarmar(LUGAR_CELDA[0], LUGAR_CELDA[1])
            else:
                self.vigilancia.sumar(reglas.SOSPECHA_REQUISA_HUECO)
        elif self.es_noche and not en_celda and not self.cama_muneco:
            self.vigilancia.alarmar(LUGAR_CELDA[0], LUGAR_CELDA[1])
            self.avisar(MENSAJES['ronda_vacia'], 'alerta')

    def _descubrir_hueco(self):
        """Rellenan el túnel; si el jugador estaba dentro, lo sacan a su celda."""
        self.tunel.rellenar()
        if self.jugador.capa == TUNEL:
            self.accion_en_curso = None
            self.jugador.capa = SUPERFICIE
            self.jugador.colocar(HUECO[0] + 0.5, HUECO[1] + 0.5)

    # --- Días y finales --------------------------------------------------------------------

    def dormir(self):
        """Salta la noche en la cama propia: la sospecha baja como si hubiera esperado despierto."""
        segundos = (FIN_DIA - self.minuto) / MINUTOS_POR_SEGUNDO
        self.vigilancia.sumar(-reglas.BAJADA_OK * segundos)
        for preso in self.presos:
            preso.ir_a_celda()
        self.amanecer(100.0)

    def amanecer(self, energia: float):
        self.dia += 1
        self.energia = max(0.0, min(100.0, energia))
        self.piezas_hoy = 0
        if self.mapa.cortes:
            self.mapa.reparar_malla(self.jugador.x, self.jugador.y)
            self.vigilancia.sumar(reglas.SOSPECHA_CORTES)
            self.avisar(MENSAJES['corte_visto'], 'alerta')
        self.mapa.renovar_contenedores()
        self.botin.renovar()
        self.reflectores = []
        self.rutina.poner(float(INICIO_DIA))
        self.emitir('dia', self.dia)
        self.avisar(MENSAJES['amanecer'].format(self.dia))
        self._empezar_actividad()

    def continuar(self):
        """Sale del calabozo: amanece el día siguiente en su celda."""
        if self.estado != 'calabozo':
            return
        self.estado = 'jugando'
        self.resumen = None
        self.jugador.colocar(INICIO[0] + 0.5, INICIO[1] + 0.5)
        for guardia in self.guardias:
            guardia.reiniciar()
        for preso in self.presos:
            preso.ir_a_celda()
        self.amanecer(reglas.ENERGIA_CALABOZO)

    def _atrapar(self):
        self.veces_atrapado += 1
        self.accion_en_curso = None
        perdidos = self.bolso.decomisar()
        if self.tunel.abierto and not self.tunel.tapado:
            self.tunel.rellenar()
        self.vigilancia.terminar(0)
        self.vigilancia.visto = False
        self.rutas.dejar_de_perseguir()
        self.jugador.capa = SUPERFICIE
        self.jugador.colocar(CALABOZO[0] + 0.5, CALABOZO[1] + 0.5)
        self.reflectores = []
        self.resumen = {'motivo': 'atrapado', 'perdidos': perdidos}
        self._terminar('calabozo', 'atrapado')

    def liberar(self, ruta: str):
        puntaje = (reglas.PUNTAJE_BASE - reglas.PUNTAJE_POR_DIA * (self.dia - 1)
                   - reglas.PUNTAJE_POR_CALABOZO * self.veces_atrapado)
        self.accion_en_curso = None
        self.resumen = {
            'ruta': ruta, 'dias': self.dia, 'atrapado': self.veces_atrapado,
            'puntaje': max(reglas.PUNTAJE_MINIMO, puntaje),
        }
        self._terminar('libre', 'victoria')

    def _terminar(self, estado: str, sonido: str):
        self.estado = estado
        self.sonar(sonido)
        self.emitir('fin', estado)
        self.emitir('guardar', None)

    def cansar(self, cuanto: float):
        """Resta energía (o la suma si es negativo), siempre entre 0 y 100."""
        self.energia = max(0.0, min(100.0, self.energia - cuanto))

    # --- Acciones --------------------------------------------------------------------------

    def acciones(self) -> list:
        return acciones.listar(self) if self.estado == 'jugando' else []

    def iniciar_accion(self, id_accion) -> bool:
        elegida = None
        for accion in self.acciones():
            if accion['id'] == id_accion:
                elegida = accion
        if elegida is None or (self.accion_en_curso and self.accion_en_curso['id'] == id_accion):
            return False
        if elegida['bloqueo']:
            return self.rechazar(elegida['bloqueo'])
        self.accion_en_curso = {
            'id': id_accion, 'texto': ACCIONES[id_accion][1], 'progreso': 0.0,
            'x': elegida['x'], 'y': elegida['y'], 'ilegal': elegida['ilegal'],
        }
        self._segundos_accion = 0.0
        self._acto_notado = False
        self.jugador.moviendo = False
        if id_accion in SONIDO_AL_HACER:
            self.sonar(SONIDO_AL_HACER[id_accion])
        if id_accion not in reglas.DURACION:
            if self.visto:
                self._notar_acto()
            self._completar_accion()
        return True

    def _avanzar_accion(self, dt: float):
        accion = self.accion_en_curso
        antes = self._segundos_accion
        self._segundos_accion = antes + dt
        accion['progreso'] = min(1.0, self._segundos_accion / reglas.DURACION[accion['id']])
        if accion['progreso'] >= 1:
            self._completar_accion()
        elif (accion['id'] in SONIDO_AL_HACER
              and int(antes / SEGUNDOS_ENTRE_SONIDOS) != int(self._segundos_accion / SEGUNDOS_ENTRE_SONIDOS)):
            self.sonar(SONIDO_AL_HACER[accion['id']])

    def _completar_accion(self):
        accion = self.accion_en_curso
        self.accion_en_curso = None
        acciones.completar(self, accion['id'], accion['x'], accion['y'])

    def _notar_acto(self):
        """Un guardia lo está viendo hacer esto."""
        accion = self.accion_en_curso
        if self._acto_notado or not accion['ilegal'] or self.persecucion:
            return
        self._acto_notado = True
        if accion['id'] in reglas.ACTOS_ILEGALES:
            self.vigilancia.alarmar()
        else:
            self.vigilancia.sumar(reglas.SOSPECHA_ESCULCAR)

    # --- Bolso, escondite, fabricación y tienda --------------------------------------------

    def recetas(self) -> list:
        return fabricacion.listar_recetas(self.bolso)

    def fabricar(self, id_objeto) -> bool:
        if self.estado != 'jugando' or fabricacion.buscar_receta(id_objeto) is None:
            return False
        if not fabricacion.fabricar(self.bolso, id_objeto):
            return self.rechazar(MENSAJES['faltan'])
        self.avisar(MENSAJES['fabricaste'].format(OBJETOS[id_objeto]['nombre']), 'fabricar')
        self.emitir('guardar', None)
        return True

    def usar(self, i) -> bool:
        if self.estado != 'jugando' or not self.bolso.valida(i):
            return False
        objeto = OBJETOS[self.bolso.casillas[i][0]]
        if not objeto['energia']:
            return self.rechazar(MENSAJES['no_se_usa'].format(objeto['nombre']))
        if self.energia >= 100:
            return self.rechazar(MENSAJES['sin_hambre'])
        self.bolso.tomar(i)
        self.cansar(-objeto['energia'])
        self.avisar(MENSAJES['repuesto'], 'comer')
        return True

    def botar(self, i) -> bool:
        if self.estado != 'jugando' or not self.bolso.valida(i):
            return False
        id_objeto = self.bolso.tomar(i)[0]
        self.avisar(MENSAJES['botaste'].format(OBJETOS[id_objeto]['nombre']))
        return True

    def guardar(self, i) -> bool:
        return self._pasar(self.bolso, self.escondite, i, 'escondite_lleno')

    def sacar(self, i) -> bool:
        return self._pasar(self.escondite, self.bolso, i, 'bolso_lleno')

    def _pasar(self, desde, hacia, i, si_lleno: str) -> bool:
        if not desde.valida(i) or not self._cerca_de(ESCONDITE[0], ESCONDITE[1], reglas.ALCANCE_ESCONDITE):
            return False
        if hacia.lleno:
            return self.rechazar(MENSAJES[si_lleno])
        hacia.recibir(desde.tomar(i))
        self.sonar('recoger')
        self.emitir('guardar', None)
        return True

    def _cerca_de(self, x: int, y: int, alcance: float) -> bool:
        """En la superficie, jugando y a no más de `alcance` casillas del centro de (x, y)."""
        jugador = self.jugador
        if self.estado != 'jugando' or jugador.capa != SUPERFICIE:
            return False
        dx = jugador.x - x - 0.5
        dy = jugador.y - y - 0.5
        return dx * dx + dy * dy <= alcance * alcance

    def tienda(self) -> list:
        return [{'id': i, 'precio': OBJETOS[i]['precio'], 'alcanza': self.pesos >= OBJETOS[i]['precio']}
                for i in self.botin.tienda]

    def comprar(self, i) -> bool:
        articulos = self.botin.tienda
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(articulos):
            return False
        if self.actividad not in reglas.ACTIVIDADES_TIENDA:
            return False
        if not self._cerca_de(TENDERA['x'], TENDERA['y'], reglas.ALCANCE_TIENDA):
            return False
        id_objeto = articulos[i]
        if self.pesos < OBJETOS[id_objeto]['precio']:
            return self.rechazar(MENSAJES['sin_pesos'])
        if not self.bolso.agregar(id_objeto):
            return self.rechazar(MENSAJES['bolso_lleno'])
        self.pesos -= OBJETOS[id_objeto]['precio']
        self.avisar(MENSAJES['compraste'].format(OBJETOS[id_objeto]['nombre']), 'moneda')
        self.emitir('guardar', None)
        return True

    # --- Guía ------------------------------------------------------------------------------

    def objetivo(self):
        return guia.objetivo(self)

    def plan(self) -> list:
        return guia.plan(self)


def _acotar(valor, minimo: float, maximo: float) -> float:
    """Número entre los límites; lo que no sea un número cuenta como cero."""
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return 0.0
    if valor != valor:
        return 0.0
    return max(minimo, min(maximo, valor))
