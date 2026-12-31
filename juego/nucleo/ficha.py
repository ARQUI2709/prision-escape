"""La ficha de un jugador: lo suyo, la cárcel donde está y todo lo que su pantalla puede leer.

La comparten quien corre el juego (Vista, Partida) y quien solo recibe fotos (PartidaRemota), así que aquí se
consulta y se avisa, pero nada cambia el juego.
"""
from juego.datos.mapa_patio4 import CHAZA, ESCONDITE
from juego.datos.objetos import CASILLAS_BOLSO, OBJETOS, PESOS_INICIALES
from juego.datos.textos import MENSAJES
from juego.nucleo import acciones, fabricacion, guia, reglas
from juego.nucleo.inventario import Inventario
from juego.nucleo.jugador import SUPERFICIE
from juego.nucleo.presos import hay_tendero
from juego.nucleo.vigilancia import Vigilancia, calcular_situacion

MAXIMO_EVENTOS = 200


class Ficha:
    def __init__(self, carcel, jugador):
        self.carcel = carcel
        self.rutina = carcel.rutina         # atajos: son los mismos objetos para todos los jugadores
        self.mapa = carcel.mapa
        self.rutas = carcel.rutas
        self.tunel = carcel.tunel
        self.guardias = carcel.guardias
        self.presos = carcel.presos
        self.botin = carcel.botin
        self.escondite = carcel.escondite
        self.charlas = carcel.charlas
        self.jugador = jugador
        self.vigilancia = Vigilancia(carcel.guardias, jugador.i)
        self.bolso = Inventario(CASILLAS_BOLSO)
        self.resumen = None
        self.energia = 100.0
        self.pesos = PESOS_INICIALES
        self.piezas_hoy = 0
        self.ya_comio = False
        self.tiempo_en_sitio = 0.0          # segundos en la zona que tocaba durante esta actividad
        self.veces_atrapado = 0
        self.accion_en_curso = None
        self._eventos = []

    # --- Lo de la cárcel -------------------------------------------------------------------

    @property
    def dia(self) -> int:
        return self.carcel.dia

    @dia.setter
    def dia(self, valor: int):
        self.carcel.dia = valor

    @property
    def reflectores(self) -> list:
        return self.carcel.reflectores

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

    def hora_texto(self) -> str:
        return self.rutina.hora_texto()

    # --- Lo del jugador --------------------------------------------------------------------

    @property
    def yo(self) -> int:
        return self.jugador.i

    @property
    def nombre(self) -> str:
        return self.jugador.nombre

    @property
    def estado(self) -> str:
        return self.jugador.estado

    @estado.setter
    def estado(self, valor: str):
        self.jugador.estado = valor

    @property
    def durmiendo(self) -> bool:
        return self.jugador.durmiendo

    @property
    def cama_muneco(self) -> bool:
        return self.jugador.muneco

    @cama_muneco.setter
    def cama_muneco(self, valor: bool):
        self.jugador.muneco = valor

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

    # --- El grupo --------------------------------------------------------------------------

    @property
    def companeros(self) -> list:
        return [jugador for jugador in self.carcel.jugadores if jugador is not self.jugador]

    @property
    def esperando(self) -> list:
        """Nombres de los que faltan por acostarse para saltar la noche."""
        return [jugador.nombre for jugador in self.carcel.jugadores
                if jugador.estado == 'jugando' and not jugador.durmiendo]

    @property
    def terminada(self) -> bool:
        """Todos están libres."""
        for jugador in self.carcel.jugadores:
            if jugador.estado != 'libre':
                return False
        return True

    @property
    def camas(self) -> list:
        lista = []
        for jugador in self.carcel.jugadores:
            x, y, nivel = self.carcel.cama_de(jugador)
            lista.append({'x': x, 'y': y, 'nivel': nivel, 'jugador': jugador.i,
                          'muneco': jugador.muneco, 'durmiendo': jugador.durmiendo})
        return lista

    @property
    def cama(self) -> tuple:
        """(x, y) de la cabecera de su cama."""
        return self.carcel.cama_de(self.jugador)[:2]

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

    # --- Qué se puede hacer ----------------------------------------------------------------

    def acciones(self) -> list:
        return acciones.listar(self) if self.estado == 'jugando' and not self.durmiendo else []

    def _accion_posible(self, id_accion):
        """La acción ofrecida con ese id, o None. Si está bloqueada, avisa por qué."""
        elegida = None
        for accion in self.acciones():
            if accion['id'] == id_accion:
                elegida = accion
        if elegida is None or (self.accion_en_curso and self.accion_en_curso['id'] == id_accion):
            return None
        if elegida['bloqueo']:
            self.rechazar(elegida['bloqueo'])
            return None
        return elegida

    def _poner_accion(self, accion):
        """`accion` es la que empieza, o None si ya no hace nada."""
        self.accion_en_curso = accion
        self.jugador.accion = accion['id'] if accion else ''

    def recetas(self) -> list:
        return fabricacion.listar_recetas(self.bolso)

    def _puede_fabricar(self, id_objeto) -> bool:
        if self.estado != 'jugando' or fabricacion.buscar_receta(id_objeto) is None:
            return False
        return fabricacion.alcanza(self.bolso, id_objeto) or self.rechazar(MENSAJES['faltan'])

    def _puede_usar(self, i) -> bool:
        if self.estado != 'jugando' or not self.bolso.valida(i):
            return False
        objeto = OBJETOS[self.bolso.casillas[i][0]]
        if not objeto['energia']:
            return self.rechazar(MENSAJES['no_se_usa'].format(objeto['nombre']))
        return self.energia < 100 or self.rechazar(MENSAJES['sin_hambre'])

    def _puede_botar(self, i) -> bool:
        return self.estado == 'jugando' and self.bolso.valida(i)

    def _puede_guardar(self, i) -> bool:
        if not self.bolso.valida(i) or not self._junto_al_escondite():
            return False
        return not self.escondite.lleno or self.rechazar(MENSAJES['escondite_lleno'])

    def _puede_sacar(self, i) -> bool:
        if not self.escondite.valida(i) or not self._junto_al_escondite():
            return False
        return not self.bolso.lleno or self.rechazar(MENSAJES['bolso_lleno'])

    def tienda(self) -> list:
        return [{'id': i, 'precio': OBJETOS[i]['precio'], 'alcanza': self.pesos >= OBJETOS[i]['precio']}
                for i in self.botin.tienda]

    @property
    def alcanza_para_algo(self) -> bool:
        for articulo in self.tienda():
            if articulo['alcanza']:
                return True
        return False

    def _puede_comprar(self, i) -> bool:
        articulos = self.botin.tienda
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(articulos):
            return False
        if self.actividad not in reglas.ACTIVIDADES_TIENDA or not hay_tendero(self.presos):
            return False
        if not self._cerca_de(CHAZA[0], CHAZA[1], reglas.ALCANCE_TIENDA):
            return False
        if self.pesos < OBJETOS[articulos[i]]['precio']:
            return self.rechazar(MENSAJES['sin_pesos'])
        return not self.bolso.lleno or self.rechazar(MENSAJES['bolso_lleno'])

    def _junto_al_escondite(self) -> bool:
        return self._cerca_de(ESCONDITE[0], ESCONDITE[1], reglas.ALCANCE_ESCONDITE)

    def _cerca_de(self, x: int, y: int, alcance: float) -> bool:
        """En la superficie, jugando y a no más de `alcance` casillas del centro de (x, y)."""
        jugador = self.jugador
        if self.estado != 'jugando' or jugador.capa != SUPERFICIE:
            return False
        dx = jugador.x - x - 0.5
        dy = jugador.y - y - 0.5
        return dx * dx + dy * dy <= alcance * alcance

    # --- Guía ------------------------------------------------------------------------------

    def objetivo(self):
        return guia.objetivo(self)

    def plan(self) -> list:
        return guia.plan(self)


def acotar(valor, minimo: float, maximo: float) -> float:
    """Número entre los límites; lo que no sea un número cuenta como cero."""
    try:
        valor = float(valor)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if valor != valor:
        return 0.0
    return max(minimo, min(maximo, valor))
