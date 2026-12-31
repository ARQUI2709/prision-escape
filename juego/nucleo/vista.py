"""El juego de un jugador: camina, actúa y responde por lo suyo. Lo que afecta a todos lo hace la Partida."""
from juego.datos.mapa_patio4 import CALABOZOS, HUECO
from juego.datos.objetos import OBJETOS
from juego.datos.textos import ACCIONES, MENSAJES
from juego.nucleo import acciones, fabricacion, reglas
from juego.nucleo.ficha import Ficha
from juego.nucleo.jugador import SUPERFICIE, TUNEL, Jugador

SONIDO_AL_HACER = {'picar': 'cavar', 'cavar': 'cavar', 'cortar': 'cortar'}
SEGUNDOS_ENTRE_SONIDOS = 0.75


class Vista(Ficha):
    def __init__(self, partida, carcel, i: int, nombre: str):
        Ficha.__init__(self, carcel, Jugador(i, nombre))
        self.partida = partida
        self.mando = (0.0, 0.0)             # el joystick de este cuadro
        self.pedidos_atendidos = 0          # se cuentan en las fotos para que el invitado sepa cuáles llegaron
        self._segundos_accion = 0.0
        self._acto_notado = False
        self._fotografo = None

    def foto(self, completa: bool) -> dict:
        """Lo que este jugador necesita saber, en tipos JSON. Se lleva los eventos pendientes."""
        if self._fotografo is None:
            from juego.nucleo.fotos import Fotografo        # quien juega solo no lo carga
            self._fotografo = Fotografo(self)
        return self._fotografo.tomar(completa)

    def emitir(self, tipo: str, dato):
        if tipo == 'guardar' and self.partida is not self:      # la partida la guarda el anfitrión
            self.partida.emitir(tipo, dato)
        else:
            Ficha.emitir(self, tipo, dato)

    def cambiar_puesto(self, i: int, nombre: str):
        """Solo al retomar una partida guardada, antes del primer cuadro: después, los guardias ya lo conocen por su número."""
        self.jugador.i = i
        self.jugador.nombre = nombre
        self.vigilancia.poner_puesto(i)
        if self.estado == 'calabozo':
            self.jugador.colocar(CALABOZOS[i][0] + 0.5, CALABOZOS[i][1] + 0.5)

    # --- Moverse ---------------------------------------------------------------------------

    def mover(self, dt: float, mx: float, my: float):
        """Camina, o sigue con lo que está haciendo. El joystick lo interrumpe pasado un instante."""
        self.mando = (mx, my)
        jugador = self.jugador
        if self.accion_en_curso or jugador.durmiendo:
            quiere_moverse = mx * mx + my * my >= reglas.ZONA_MUERTA ** 2
            if not quiere_moverse or self._segundos_accion < reglas.MARGEN_CANCELAR:
                jugador.moviendo = False
                self._seguir_haciendo(dt)
                return
            jugador.durmiendo = False
            self._poner_accion(None)
        libre = self.tunel.libre if jugador.capa == TUNEL else self.mapa.libre
        velocidad = reglas.VELOCIDAD if self.energia >= reglas.ENERGIA_CANSADO else reglas.VELOCIDAD_CANSADO
        if jugador.caminar(libre, mx, my, velocidad * dt):
            self.cansar(reglas.GASTO_CAMINAR * dt)

    def cansar(self, cuanto: float):
        """Resta energía (o la suma si es negativo), siempre entre 0 y 100."""
        self.energia = max(0.0, min(100.0, self.energia - cuanto))

    # --- Días y finales --------------------------------------------------------------------

    def dormir(self):
        """Se acuesta. La noche se salta cuando todos los que siguen en juego están acostados."""
        self.jugador.durmiendo = True
        self._segundos_accion = 0.0
        self.partida.al_acostarse(self)

    def despertar(self):
        """Empieza el día: sale del calabozo, o recupera energía según cómo pasó la noche."""
        if self.estado == 'calabozo':
            self.estado = 'jugando'
            self.resumen = None
            self.jugador.ir_a_celda()
            self.energia = reglas.ENERGIA_CALABOZO
        elif self.durmiendo:
            self.energia = 100.0
        else:
            self.cansar(-reglas.ENERGIA_AMANECER)
        self.jugador.durmiendo = False
        self.piezas_hoy = 0

    def continuar(self):
        """Sale del calabozo: amanece el día siguiente en su celda. Si alguien sigue jugando, le toca esperar."""
        if self.estado == 'calabozo':
            self.partida.adelantar_amanecer()

    def _atrapar(self):
        self.veces_atrapado += 1
        self._poner_accion(None)
        perdidos = self.bolso.decomisar()
        if self.tunel.abierto and not self.tunel.tapado:
            self.partida.descubrir_hueco()
        self.encerrar('atrapado', perdidos)
        self._terminar('atrapado')
        self.partida.al_salir_del_juego(self, MENSAJES['otro_atrapado'])

    def encerrar(self, motivo: str, perdidos: list):
        """Queda en el calabozo hasta que amanezca."""
        self.estado = 'calabozo'
        self.vigilancia.dejar_de_mirar()
        self.rutas.dejar_de_perseguir(self.yo)
        self.jugador.capa = SUPERFICIE
        self.jugador.durmiendo = False
        self.jugador.colocar(CALABOZOS[self.yo][0] + 0.5, CALABOZOS[self.yo][1] + 0.5)
        self.resumen = {'motivo': motivo, 'perdidos': perdidos}

    def liberar(self, ruta: str):
        puntaje = (reglas.PUNTAJE_BASE - reglas.PUNTAJE_POR_DIA * (self.dia - 1)
                   - reglas.PUNTAJE_POR_CALABOZO * self.veces_atrapado)
        self._poner_accion(None)
        self.resumen = {
            'ruta': ruta, 'dias': self.dia, 'atrapado': self.veces_atrapado,
            'puntaje': max(reglas.PUNTAJE_MINIMO, puntaje),
        }
        self.estado = 'libre'
        self._terminar('victoria')
        self.partida.al_salir_del_juego(self, MENSAJES['otro_libre'])

    def _terminar(self, sonido: str):
        self.sonar(sonido)
        self.emitir('fin', self.estado)
        self.emitir('guardar', None)

    # --- Acciones --------------------------------------------------------------------------

    def iniciar_accion(self, id_accion) -> bool:
        elegida = self._accion_posible(id_accion)
        if elegida is None:
            return False
        self._poner_accion({
            'id': id_accion, 'texto': ACCIONES[id_accion][1], 'progreso': 0.0,
            'x': elegida['x'], 'y': elegida['y'], 'ilegal': elegida['ilegal'],
        })
        self._segundos_accion = 0.0
        self._acto_notado = False
        self.jugador.moviendo = False
        if id_accion in SONIDO_AL_HACER:
            self.sonar(SONIDO_AL_HACER[id_accion])
        if id_accion not in reglas.DURACION:
            if self.visto:
                self.notar_acto()
            self._completar_accion()
        return True

    def _seguir_haciendo(self, dt: float):
        antes = self._segundos_accion
        self._segundos_accion = antes + dt
        accion = self.accion_en_curso
        if accion is None:                  # acostado: nada que completar
            return
        accion['progreso'] = min(1.0, self._segundos_accion / reglas.DURACION[accion['id']])
        if accion['progreso'] >= 1:
            self._completar_accion()
        elif (accion['id'] in SONIDO_AL_HACER
              and int(antes / SEGUNDOS_ENTRE_SONIDOS) != int(self._segundos_accion / SEGUNDOS_ENTRE_SONIDOS)):
            self.sonar(SONIDO_AL_HACER[accion['id']])

    def _completar_accion(self):
        accion = self.accion_en_curso
        self._poner_accion(None)
        acciones.completar(self, accion['id'], accion['x'], accion['y'])
        self.partida.soltar_repetidas()

    def soltar_repetida(self):
        """Deja lo que hacía, sin gastar la herramienta, si un compañero ya lo terminó."""
        if self.accion_en_curso and acciones.ya_la_hizo_otro(self, self.accion_en_curso):
            self._poner_accion(None)

    def sacar_del_tunel(self):
        self._poner_accion(None)
        self.jugador.capa = SUPERFICIE
        self.jugador.colocar(HUECO[0] + 0.5, HUECO[1] + 0.5)

    def notar_acto(self):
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

    def fabricar(self, id_objeto) -> bool:
        if not self._puede_fabricar(id_objeto):
            return False
        fabricacion.fabricar(self.bolso, id_objeto)
        self.avisar(MENSAJES['fabricaste'].format(OBJETOS[id_objeto]['nombre']), 'fabricar')
        self.emitir('guardar', None)
        return True

    def usar(self, i) -> bool:
        if not self._puede_usar(i):
            return False
        self.cansar(-OBJETOS[self.bolso.tomar(i)[0]]['energia'])
        self.avisar(MENSAJES['repuesto'], 'comer')
        return True

    def botar(self, i) -> bool:
        if not self._puede_botar(i):
            return False
        id_objeto = self.bolso.tomar(i)[0]
        self.avisar(MENSAJES['botaste'].format(OBJETOS[id_objeto]['nombre']))
        return True

    def guardar(self, i) -> bool:
        return self._puede_guardar(i) and self._pasar(self.bolso, self.escondite, i)

    def sacar(self, i) -> bool:
        return self._puede_sacar(i) and self._pasar(self.escondite, self.bolso, i)

    def _pasar(self, desde, hacia, i: int) -> bool:
        hacia.recibir(desde.tomar(i))
        self.sonar('recoger')
        self.emitir('guardar', None)
        return True

    def comprar(self, i) -> bool:
        if not self._puede_comprar(i):
            return False
        id_objeto = self.botin.tienda[i]
        self.bolso.agregar(id_objeto)
        self.pesos -= OBJETOS[id_objeto]['precio']
        self.avisar(MENSAJES['compraste'].format(OBJETOS[id_objeto]['nombre']), 'moneda')
        self.emitir('guardar', None)
        return True
