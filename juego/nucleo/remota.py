"""La partida vista desde el teléfono de un invitado: la arma con fotos y manda pedidos en vez de actuar.

Se usa igual que una Partida. Aquí no se decide nada del juego: lo que se adelanta (caminar, el avance de una acción)
es para que responda de inmediato, y la siguiente foto manda.
"""
from juego.datos.horario import FIN_DIA, MINUTOS_POR_SEGUNDO
from juego.datos.textos import ACCIONES
from juego.nucleo import fotos, reflectores, reglas
from juego.nucleo.carcel import Carcel
from juego.nucleo.ficha import Ficha, acotar
from juego.nucleo.jugador import SUPERFICIE, TUNEL, Jugador
from juego.nucleo.suavizado import Adelantado, Seguidor

INTERVALO = 0.083               # segundos entre fotos mientras no se haya medido
HOLGURA = 1.2                   # se camina un poco más lento de lo medido: así no se detiene entre foto y foto
ADELANTO_MAXIMO = 1.0           # minutos que el reloj de aquí puede ir por delante del de la foto
ESPERA_RESPUESTA = 1.5          # segundos tras los que un pedido se da por perdido
PEDIDOS_EN_CAMINO = 12
SEGUNDOS_CANCELADA = 0.6        # tras cancelar una acción, las fotos viejas todavía la traen
SEGUNDOS_QUIETO = 0.6           # quieto este tiempo, mira a donde diga la foto
DESFASE_ACCION = 0.35           # diferencia de avance que ya no es retraso de la red


class PartidaRemota(Ficha):
    def __init__(self, foto_completa):
        """ValueError si la foto no es completa o no es válida."""
        foto = fotos.leer(foto_completa)
        if not foto['completa']:
            raise ValueError('La primera foto debe ser completa')
        Ficha.__init__(self, Carcel(), Jugador(foto['yo']))
        self._numero = 0                    # de la última foto aplicada
        self._propio = Adelantado(self.jugador)
        self._seguidores = [Seguidor(persona) for persona in self.guardias + self.presos]
        self._de_companeros = {}            # puesto: Seguidor
        self._intervalo = INTERVALO
        self._desde_foto = INTERVALO
        self._siguiente_evento = foto['eventos_nuevos']
        self._pedidos = []                  # por mandar
        self._en_camino = []                # [pedido, número, segundos esperando]
        self._numero_pedido = foto['atendidos']
        self._segundos_accion = 0.0
        self._cancelada = 0.0
        self._quieto = SEGUNDOS_QUIETO
        self._poner(foto)

    # --- Fotos -----------------------------------------------------------------------------

    def aplicar(self, foto) -> bool:
        """Se pone al día con una foto. False si es vieja, repetida, de otro jugador o no es válida."""
        try:
            foto = fotos.leer(foto)
        except ValueError:
            return False
        if foto['numero'] <= self._numero or foto['yo'] != self.yo:
            return False
        self._medir_intervalo(foto['numero'] - self._numero)
        self._poner(foto)
        return True

    def _medir_intervalo(self, cuantas: int):
        medido = max(0.03, min(0.3, self._desde_foto / cuantas))
        self._intervalo += (medido - self._intervalo) * 0.2

    def _poner(self, foto: dict):
        primera = self._numero == 0
        self._numero = foto['numero']
        self._desde_foto = 0.0
        self._poner_jugadores(foto['jugadores'], foto.get('nombres'))
        self._poner_mapa(foto)
        self._poner_reloj(foto)
        self._poner_personal(foto)
        self._poner_lo_mio(foto, primera)
        self._descontar_pedidos(foto['atendidos'])
        self._poner_avance(foto['accion'])
        self._recibir_eventos(foto)

    def _poner_jugadores(self, lista: list, nombres):
        """Actualiza a los compañeros. Al propio solo le toma lo que no se adelanta aquí."""
        actuales = {jugador.i: jugador for jugador in self.carcel.jugadores}
        jugadores = []
        for datos in lista:
            i = datos['i']
            if i == self.yo:
                jugador = self.jugador
            else:
                jugador = actuales.get(i)
                if jugador is None:
                    jugador = self._recibir_companero(i, datos)
                self._mover_companero(jugador, datos)
                jugador.accion = datos['accion']
                jugador.estado = datos['estado']
            jugador.durmiendo = datos['durmiendo']
            jugador.muneco = datos['muneco']
            jugadores.append(jugador)
        if nombres is not None:
            for jugador, nombre in zip(jugadores, nombres):
                jugador.nombre = nombre
        if jugadores != self.carcel.jugadores:
            self.carcel.acomodar(jugadores)

    def _recibir_companero(self, i: int, datos: dict):
        jugador = Jugador(i, f'Preso {i + 1}')
        jugador.colocar(datos['x'], datos['y'])
        jugador.capa = datos['capa']
        self._de_companeros[i] = Seguidor(jugador)
        return jugador

    def _mover_companero(self, jugador, datos: dict):
        if jugador.capa != datos['capa']:           # bajó o subió por el hueco: no se arrastra hasta allá
            jugador.capa = datos['capa']
            jugador.colocar(datos['x'], datos['y'])
        self._apuntar(self._de_companeros[jugador.i], datos)

    def _apuntar(self, seguidor, datos: dict):
        seguidor.apuntar(datos['x'], datos['y'], datos['dir'], datos['moviendo'], self._intervalo * HOLGURA)

    def _poner_mapa(self, foto: dict):
        """Las secciones que traiga la foto; las demás siguen como estaban."""
        mapa = self.mapa
        if 'puertas' in foto:
            mapa.abiertas = foto['puertas']
        if 'cortes' in foto and foto['cortes'] != mapa.cortes:
            mapa.reparar_malla()
            for x, y in foto['cortes']:
                mapa.cortar(x, y)
        if 'esculcados' in foto:
            mapa.renovar_contenedores()
            for i in foto['esculcados']:
                mapa.marcar_esculcado(i)
        if 'tunel' in foto:
            self.tunel.poner(*foto['tunel'])
        if 'rostros' in foto:
            self.carcel.semilla_rostros = foto['rostros']
        if 'tienda' in foto:
            self.botin.tienda = foto['tienda']
        if 'bolso' in foto:
            self.bolso.casillas = foto['bolso']
        if 'escondite' in foto:
            self.escondite.capacidad, self.escondite.casillas = foto['escondite']

    def _poner_reloj(self, foto: dict):
        """El reloj de aquí sigue solo; se corrige si se atrasa o se adelanta demasiado."""
        adelanto = self.minuto - foto['minuto']
        if self.dia != foto['dia'] or not 0 <= adelanto <= ADELANTO_MAXIMO:
            self.dia = foto['dia']
            self.rutina.poner(foto['minuto'])
        rango = reglas.RANGO_OSCURO if self.oscuridad >= 0.5 else reglas.RANGO_DIA
        for guardia in self.guardias:
            guardia.rango = rango

    def _poner_personal(self, foto: dict):
        personas = foto['guardias'] + foto['presos']
        for seguidor, datos in zip(self._seguidores, personas):
            self._apuntar(seguidor, datos)
        for n, datos in enumerate(foto['guardias']):
            self._seguidores[n].girar_a(datos['angulo'])
            self.guardias[n].estado = datos['estado']

    def _poner_lo_mio(self, foto: dict, primera: bool):
        self.energia = foto['energia']
        self.pesos = foto['pesos']
        self.piezas_hoy = foto['piezas_hoy']
        self.ya_comio = foto['ya_comio']
        self.tiempo_en_sitio = float(reglas.SEGUNDOS_EN_SITIO) if foto['cumplio'] else 0.0
        self.veces_atrapado = foto['veces_atrapado']
        if 'resumen' in foto:
            self.resumen = foto['resumen']
        self.vigilancia.sospecha = foto['sospecha']
        self.vigilancia.persecucion = foto['persecucion']
        self.vigilancia.visto = foto['visto']
        jugador = self.jugador
        mio = foto['mio']
        if primera or jugador.capa != mio['capa'] or jugador.estado != mio['estado']:
            jugador.estado = mio['estado']
            jugador.capa = mio['capa']
            jugador.dir = mio['dir']
            self._propio.colocar(mio['x'], mio['y'])
            self._poner_accion(None)
        else:
            self._propio.comparar(mio['x'], mio['y'], foto['mando'], foto['segundos'], self._suelo())
            if self._quieto >= SEGUNDOS_QUIETO:
                jugador.dir = mio['dir']

    def _poner_avance(self, accion):
        """La acción en curso según el anfitrión, si no hay una recién pedida o recién cancelada aquí."""
        if accion is None:
            self._cancelada = 0.0
        if self._cancelada > 0 or self._espera_accion():
            return
        actual = self.accion_en_curso
        if accion is None:
            if actual:
                self._poner_accion(None)
            return
        misma = actual and actual['id'] == accion['id'] and actual['x'] == accion['x'] and actual['y'] == accion['y']
        if misma and abs(actual['progreso'] - accion['progreso']) < DESFASE_ACCION:
            return
        accion['texto'] = ACCIONES[accion['id']][1]
        self._segundos_accion = accion['progreso'] * reglas.DURACION.get(accion['id'], 0)
        self._poner_accion(accion)

    def _recibir_eventos(self, foto: dict):
        """Cada evento una sola vez: van numerados y en varias fotos seguidas."""
        numero = foto['primer_evento']
        for tipo, dato in foto['eventos']:
            if numero >= self._siguiente_evento:
                self.emitir(tipo, dato)
                self._siguiente_evento = numero + 1
            numero += 1

    # --- Cada cuadro -----------------------------------------------------------------------

    def actualizar(self, dt, mx, my):
        dt = acotar(dt, 0.0, reglas.DT_MAXIMO)
        if dt == 0:
            return
        self._desde_foto += dt
        self._cancelada -= dt
        self._avanzar_reloj(dt)
        self._mover_propio(dt, acotar(mx, -1.0, 1.0), acotar(my, -1.0, 1.0))
        for seguidor in self._seguidores:
            seguidor.avanzar(dt)
        for jugador in self.companeros:
            self._de_companeros[jugador.i].avanzar(dt)
        self.rutas.procesar(self.mapa.paso_guardias)        # para la flecha que guía
        self._olvidar_pedidos(dt)

    def _avanzar_reloj(self, dt: float):
        for jugador in self.carcel.jugadores:
            if jugador.estado == 'jugando':         # sin nadie en juego, el reloj del anfitrión no anda
                minuto = min(FIN_DIA - 0.01, self.minuto + dt * MINUTOS_POR_SEGUNDO)
                self.rutina.poner(minuto)
                self.carcel.reflectores = reflectores.posiciones(minuto)
                return

    def _mover_propio(self, dt: float, mx: float, my: float):
        quiere_moverse = mx * mx + my * my >= reglas.ZONA_MUERTA ** 2
        self._quieto = 0.0 if quiere_moverse else self._quieto + dt
        velocidad = 0.0
        if self._puede_caminar(dt, quiere_moverse):
            velocidad = reglas.VELOCIDAD if self.energia >= reglas.ENERGIA_CANSADO else reglas.VELOCIDAD_CANSADO
        self._propio.avanzar(dt, mx, my, velocidad, self._suelo())

    def _suelo(self):
        return self.tunel.libre if self.jugador.capa == TUNEL else self.mapa.libre

    def _puede_caminar(self, dt: float, quiere_moverse: bool) -> bool:
        jugador = self.jugador
        if jugador.estado != 'jugando' or jugador.durmiendo:
            return False
        if self.accion_en_curso:
            if not quiere_moverse or self._segundos_accion < reglas.MARGEN_CANCELAR:
                self._avanzar_accion(dt)
                return False
            self._poner_accion(None)
            self._cancelada = SEGUNDOS_CANCELADA
        # Ya pisó afuera: que el anfitrión diga si se fugó
        return jugador.capa != SUPERFICIE or self.zona != 'afuera'

    def _avanzar_accion(self, dt: float):
        self._segundos_accion += dt
        accion = self.accion_en_curso
        if accion['id'] in reglas.DURACION:
            accion['progreso'] = min(1.0, self._segundos_accion / reglas.DURACION[accion['id']])

    # --- Pedidos ---------------------------------------------------------------------------

    def tomar_pedidos(self) -> list:
        """Los pedidos por mandar al anfitrión, en orden. Los vacía."""
        pedidos = self._pedidos
        self._pedidos = []
        return pedidos

    def _pedir(self, *pedido) -> bool:
        """Lo manda, salvo que uno igual siga sin respuesta: un doble toque no debe hacerlo dos veces."""
        pedido = list(pedido)
        if len(self._en_camino) >= PEDIDOS_EN_CAMINO or pedido in [uno[0] for uno in self._en_camino]:
            return False
        self._numero_pedido += 1
        self._en_camino.append([pedido, self._numero_pedido, 0.0])
        self._pedidos.append(pedido)
        return True

    @property
    def pidiendo(self) -> bool:
        """Hay algo pedido que el anfitrión no ha contestado."""
        return len(self._en_camino) > 0

    def _espera_accion(self) -> bool:
        for uno in self._en_camino:
            if uno[0][0] == 'iniciar_accion':
                return True
        return False

    def _descontar_pedidos(self, atendidos: int):
        self._atendidos = atendidos
        self._en_camino = [uno for uno in self._en_camino if uno[1] > atendidos]

    def _olvidar_pedidos(self, dt: float):
        for uno in self._en_camino:
            uno[2] += dt
        if self._en_camino and self._en_camino[0][2] > ESPERA_RESPUESTA:
            self._en_camino.pop(0)
            if not self._en_camino:         # alguno se perdió: la cuenta vuelve a partir de la del anfitrión
                self._numero_pedido = self._atendidos

    def iniciar_accion(self, id_accion) -> bool:
        elegida = self._accion_posible(id_accion)
        if elegida is None or not self._pedir('iniciar_accion', id_accion):
            return False
        self.jugador.moviendo = False
        if id_accion in reglas.DURACION:
            self._segundos_accion = 0.0
            self._cancelada = 0.0
            self._poner_accion({
                'id': id_accion, 'texto': ACCIONES[id_accion][1], 'progreso': 0.0,
                'x': elegida['x'], 'y': elegida['y'], 'ilegal': elegida['ilegal'],
            })
        return True

    def fabricar(self, id_objeto) -> bool:
        return self._puede_fabricar(id_objeto) and self._pedir('fabricar', id_objeto)

    # Los que llevan número de casilla mandan también qué se vio ahí: la lista pudo cambiar en el camino
    def usar(self, i) -> bool:
        return self._puede_usar(i) and self._pedir('usar', i, self.bolso.casillas[i][0])

    def botar(self, i) -> bool:
        return self._puede_botar(i) and self._pedir('botar', i, self.bolso.casillas[i][0])

    def guardar(self, i) -> bool:
        return self._puede_guardar(i) and self._pedir('guardar', i, self.bolso.casillas[i][0])

    def sacar(self, i) -> bool:
        return self._puede_sacar(i) and self._pedir('sacar', i, self.escondite.casillas[i][0])

    def comprar(self, i) -> bool:
        return self._puede_comprar(i) and self._pedir('comprar', i, self.botin.tienda[i])

    def continuar(self) -> bool:
        return self.estado == 'calabozo' and self._pedir('continuar')
