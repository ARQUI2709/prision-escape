"""Partida en grupo: une la sala (red.py) con la partida y con la pantalla.

El teléfono del anfitrión corre la única Partida, reparte fotos y atiende pedidos. El de un invitado muestra una
PartidaRemota, que se arma con esas fotos. Para el resto de la interfaz, las dos se usan igual que una partida de siempre.
"""
from juego.nucleo.partida import Partida
from juego.nucleo.remota import PartidaRemota
from juego.ui import guardado, vistas_grupo
from juego.ui.navegador import semilla_nueva
from juego.ui.red import Sala, TransporteNavegador
from juego.ui.vistas_sala import PasosSala

CUADROS_REPINTAR = 8            # cada cuántos cuadros se mira si un panel abierto quedó viejo
SE_REPINTAN = ('bolso', 'escondite', 'tienda', 'pausa', 'novedad', 'fin_grupo')    # `plan` no: su mapa se dibuja aparte


class EnLinea:
    def __init__(self, app):
        self.app = app
        self.sala = Sala(TransporteNavegador())
        self.pasos = PasosSala(self.sala, app.ajustes)
        self.partida = None         # la del grupo, mientras se juega
        self.estado_visto = ''
        self.fin_visto = False
        self.revision_vista = -1    # de la lista de la sala, para saber si cambió algún rostro

    # --- Entrar y salir ---

    def abrir(self):
        self.pasos.guardada = self._dia_guardado()
        self.pasos.rostro = self.app.mundo.mi_rostro
        self.pasos.nombre = self.app.ajustes.apodo
        self.app.paneles.abrir('sala')

    def _dia_guardado(self) -> str:
        try:
            return 'día %d' % guardado.leer_partida(guardado.CLAVE_GRUPO)['dia']
        except (ValueError, KeyError, TypeError):       # no hay, o está dañada
            return ''

    def pulsar(self, orden: str):
        """Botones data-accion="sala:<orden>"."""
        if orden in ('dejar', 'otra'):
            getattr(self, '_al_' + orden)()
            return
        que_hacer = self.pasos.pulsar(orden)
        if que_hacer == 'titulo':
            self._soltar()
            self.app.ir_al_titulo()
        elif que_hacer in ('empezar', 'seguir'):
            self._empezar(que_hacer == 'seguir')
        else:
            self.app.paneles.repintar()

    def _al_dejar(self):
        """Deja la partida. Si es el anfitrión, queda guardada y se acaba la sala para todos."""
        self.guardar()
        self.sala.salir()
        self._soltar()
        self.app.ir_al_titulo()

    def _al_otra(self):
        """El anfitrión lleva a todos de vuelta a la sala de espera."""
        self.sala.volver_a_esperar()
        self._soltar()
        self.abrir()

    def _soltar(self):
        self.partida = None
        self.sala.al_entrar = self.sala.al_salir = None
        self.app.soltar_partida()

    # --- Empezar ---

    def _empezar(self, seguir: bool):
        nombres = self.sala.empezar()
        if not nombres:
            return
        partida = self._retomar(nombres) if seguir else None
        if partida is None or partida.terminada:        # terminada: solo volvieron los que ya se habían fugado
            partida = Partida.nueva(semilla_nueva(), nombres)
        self._usar(partida)
        self.sala.al_entrar = self.partida.sumar_jugador
        self.sala.al_salir = self.partida.retirar_jugador
        self.guardar()

    def _retomar(self, nombres: list):
        try:
            return Partida.retomar(guardado.leer_partida(guardado.CLAVE_GRUPO), nombres)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            print('Partida de grupo ilegible:', error)
            return None

    def _usar(self, partida):
        self.partida = partida
        self.estado_visto = partida.estado
        self.fin_visto = False
        self.app.mundo.espectador = False
        self.app.recibir_partida(partida)

    # --- Cada cuadro ---

    def atender(self, dt: float):
        """La sala, haya o no partida: quién entra, quién se cae y las fotos que llegaron."""
        sala, app = self.sala, self.app
        sala.actualizar(dt)
        if sala.revision != self.revision_vista:
            self.revision_vista = sala.revision
            app.mundo.rostros_de_sala = {jugador['i']: jugador['rostro'] for jugador in sala.jugadores}
        for aviso in sala.tomar_avisos():
            if app.paneles.abierto != 'sala':       # ahí ya se ve en la lista
                app.avisos.mostrar(aviso, app.ahora)
        if not sala.es_anfitrion:
            self._recibir_fotos()
        self._cuidar_paneles()

    def _recibir_fotos(self):
        for tipo, foto in self.sala.tomar_fotos():
            # Tras una reconexión se sigue con la misma partida: así no se vuelve a armar todo.
            if self.partida and self.partida.aplicar(foto) or tipo == 'ligera':     # la ligera no trae todo
                continue
            try:
                self._usar(PartidaRemota(foto))
            except ValueError as error:
                print('Foto ilegible:', error)

    def _cuidar_paneles(self):
        sala, paneles = self.sala, self.app.paneles
        if self.partida and not sala.jugando:       # se cayó la sala, o el anfitrión llamó a la sala de espera
            if not (self.partida.terminada and sala.estado == 'caida'):     # la boleta de salida se queda
                self._soltar()
                self.abrir()
        elif self.partida and sala.estado == 'reconectando':
            if paneles.abierto != 'sala':
                self.abrir()
        elif self.partida and paneles.abierto == 'sala':
            paneles.cerrar()
            self.estado_visto = 'jugando'       # si seguía en el calabozo o ya había salido, que lo vuelva a ver
            self.fin_visto = False
        if paneles.abierto == 'sala' and self.pasos.cambio():
            paneles.repintar()

    def avanzar(self, dt: float, mx: float, my: float, paso: float):
        """Un cuadro de juego. `paso`: lo más que la lógica avanza de una vez."""
        if self.sala.es_anfitrion:
            self._dirigir(dt, mx, my, paso)
        else:
            self._acompanar(dt, mx, my, paso)

    def _dirigir(self, dt: float, mx: float, my: float, paso: float):
        sala, partida = self.sala, self.partida
        for i, pedido in sala.tomar_pedidos():
            partida.ejecutar(i, pedido)
        mandos = sala.mandos(mx, my)
        while dt > 0:
            partida.actualizar_todos(min(dt, paso), mandos)
            dt -= paso
        for i, completa in sala.fotos_pendientes():
            vista = partida.vista(i)
            if vista:
                sala.enviar_foto(i, vista.foto(completa), completa)

    def _acompanar(self, dt: float, mx: float, my: float, paso: float):
        partida = self.partida
        self.sala.enviar_mando(mx, my)
        while dt > 0:
            partida.actualizar(min(dt, paso), mx, my)
            dt -= paso
        self.sala.enviar_pedidos(partida.tomar_pedidos())

    def seguir_estado(self):
        """Abre y cierra los paneles de quien cayó, se fugó o volvió a su celda. Nada de eso detiene a los demás."""
        app, partida = self.app, self.partida
        if app.ahora < app.final_en:
            return
        if partida.terminada:
            if not self.fin_visto:
                self.fin_visto = True
                app.mundo.espectador = False
                guardado.borrar_partida(guardado.CLAVE_GRUPO)
                app.avisos.vaciar()
                app.paneles.abrir('fin_grupo')
        elif partida.estado != self.estado_visto:
            self.estado_visto = partida.estado
            jugando = partida.estado == 'jugando'
            app.mundo.espectador = not jugando
            app.mundo.soltar_camara()
            if not jugando:
                app.paneles.abrir('novedad')
            elif app.paneles.abierto == 'novedad':
                app.paneles.cerrar()

    def cuidar_panel_abierto(self, cuadros: int):
        """El juego no se detiene: lo que se ve en un panel puede cambiar porque otro lo tomó o porque llegó una foto."""
        paneles = self.app.paneles
        if cuadros % CUADROS_REPINTAR == 0 and paneles.abierto in SE_REPINTAN and not paneles.esta_al_dia():
            paneles.repintar()

    # --- Guardar y mostrar ---

    def guardar(self):
        """Solo guarda el anfitrión, aparte de la partida de un jugador."""
        if self.partida and self.sala.es_anfitrion and not self.partida.terminada:
            guardado.guardar_partida(self.partida.a_dict(), guardado.CLAVE_GRUPO)

    def html(self, nombre: str) -> str:
        if nombre == 'sala':
            return self.pasos.html()
        if nombre == 'pausa':
            return vistas_grupo.pausa(self.partida, self.app.ajustes.sonido, self.sala)
        return getattr(vistas_grupo, nombre)(self.partida, self.sala)       # novedad, fin_grupo

    def nota(self) -> str:
        """Lo que dice la boleta cuando no hay a dónde ir."""
        partida = self.partida
        if partida.durmiendo and partida.esperando:
            return 'Falta que se acueste: ' + ', '.join(partida.esperando)
        if partida.estado == 'calabozo':
            return 'Sales a las 06:00'
        return 'Faltan los demás' if partida.estado == 'libre' else ''
