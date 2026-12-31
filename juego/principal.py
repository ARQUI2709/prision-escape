"""Une la interfaz con la lógica. La cáscara crea Aplicacion y llama a cuadro() en cada refresco."""
import gc

from juego.datos.textos import BIENVENIDA
from juego.nucleo.partida import Partida
from juego.ui import guardado
from juego.ui.apodos import Apodos
from juego.ui.controles import Controles
from juego.ui.hud import HTML, Avisos, Hud
from juego.ui.personalizar import Personalizar
from juego.ui.mundo import Mundo
from juego.ui.navegador import es_instalable_en_ios, por_id, semilla_nueva, ventana
from juego.ui.paneles import OBLIGATORIOS, Paneles
from juego.ui.sonido import Sonido

DT_MAXIMO = 0.05                # la lógica avanza a lo sumo esto por paso
PASOS_MAXIMOS = 3               # si el teléfono se atrasa más, el juego va lento en vez de saltar
CUADROS_HUD = 6
CUADROS_ACCIONES = 4
GUARDAR_CADA = 10000            # ms
PAUSA_FINAL = 900               # ms entre que te agarran (o sales) y el panel
ALCANCE_TOQUE = 0.95            # casillas entre el toque y lo que se quiere usar
REPETIBLES = ('cavar', 'picar', 'trabajar')     # siguen solas mientras se mantiene el botón
TECLAS_ACCION = {'KeyE': 0, 'Space': 0, 'Enter': 0, 'Digit1': 0, 'Digit2': 1, 'Digit3': 2}
TECLAS_PANEL = {'KeyI': 'bolso', 'KeyM': 'plan', 'Escape': 'pausa', 'KeyP': 'pausa'}


class Aplicacion:
    def __init__(self):
        interfaz = por_id('interfaz')
        interfaz.innerHTML = HTML
        self.lienzo = por_id('lienzo')
        self.ajustes = guardado.Ajustes()
        self.record = guardado.leer_record()
        self.ofrecer_instalar = self.ajustes.aviso_instalar and es_instalable_en_ios()
        self.partida = None         # la que se está jugando: Partida, o PartidaRemota si se entró a la de otro
        self.linea = None           # EnLinea, desde que se abre la sala por primera vez
        self.guardada = None        # la que ofrece el título
        self.danada = False
        self.ahora = 0.0
        self.ultimo = 0.0
        self.ms = 16.0              # lo que tardó el último cuadro
        self.cuadros = 0
        self.guardado_en = 0.0
        self.final_en = 0.0
        self.acciones = []
        self.sostenida = ''         # acción que se repite mientras el dedo sigue en el botón
        self.dedo_accion = None
        self.quieto = False         # el mundo ya está dibujado detrás del panel
        self.sonido = Sonido(self.ajustes.sonido)
        self.mundo = Mundo(self.lienzo)
        self.mundo.mi_rostro = guardado.leer_rostro()
        self.apodos = Apodos(interfaz, self.mundo.escena)
        self.hud = Hud()
        self.avisos = Avisos()
        self.controles = Controles(self.lienzo, self._al_tocar_mundo, self._al_teclear)
        self.paneles = Paneles(self)
        self.personalizar = Personalizar(self)
        interfaz.addEventListener('pointerdown', self._al_bajar_dedo)
        interfaz.addEventListener('click', self._al_pulsar)
        ventana.addEventListener('pointerup', self._al_subir_dedo)
        ventana.addEventListener('pointercancel', self._al_soltar_accion)
        # Según la versión, iOS habilita el audio con pointerup, touchend o click: se intenta con los tres.
        ventana.addEventListener('touchend', self._al_soltar_toque)
        self.redimensionar()
        self.ir_al_titulo()
        if 'sala=' in str(ventana.location.hash):       # abrieron el enlace que les compartieron
            self.usar_sala('abrir')

    # --- Reloj ---

    def cuadro(self, t_ms: float):
        self.ms = t_ms - self.ultimo
        dt = min(self.ms / 1000, DT_MAXIMO * PASOS_MAXIMOS)
        self.ultimo = t_ms
        self.ahora = t_ms
        self.cuadros += 1
        if self.avisos.vivos:
            self.avisos.actualizar(t_ms)
        if self.linea:
            self.linea.atender(dt)
        if self.partida is None:
            if self.paneles.abierto == 'rostro':
                self.personalizar.dibujar(dt)
            return
        if self.en_grupo:
            self._avanzar(dt)
            if self.en_grupo:
                self.linea.seguir_estado()
                self.linea.cuidar_panel_abierto(self.cuadros)
        elif self.paneles.abierto:
            if not self.quieto:
                self.quieto = True
                self._dibujar(0.0)
            return
        elif self.partida.estado == 'jugando':
            self._avanzar(dt)
        elif t_ms >= self.final_en:
            self._abrir_final()
        self._refrescar_hud()
        self._dibujar(dt)

    def _avanzar(self, dt: float):
        mx, my = self.controles.vector()
        if self.en_grupo:
            self.linea.avanzar(dt, mx, my, DT_MAXIMO)
        else:
            while dt > 0:
                self.partida.actualizar(min(dt, DT_MAXIMO), mx, my)
                dt -= DT_MAXIMO
        self.atender_eventos()
        if self.sostenida and self.partida.accion_en_curso is None:
            self._repetir_accion()
        if self.ahora - self.guardado_en > GUARDAR_CADA:
            self.guardar()

    def _refrescar_hud(self):
        if self.cuadros % CUADROS_ACCIONES == 0:
            self._leer_acciones()
        if self.cuadros % CUADROS_HUD == 1:
            objetivo = self.partida.objetivo()
            self.mundo.objetivo = objetivo
            if objetivo is None and self.en_grupo:
                objetivo = {'texto': self.linea.nota()}
            self.hud.actualizar(self.partida, objetivo)

    def _leer_acciones(self):
        self.acciones = self.partida.acciones() if self.partida.estado == 'jugando' else []
        self.hud.poner_acciones(self.acciones)
        self.mundo.destacado = (self.acciones[0]['x'], self.acciones[0]['y']) if self.acciones else None

    def _dibujar(self, dt: float):
        self.mundo.dibujar(dt, self.ahora / 1000, self.ms)
        if self.en_grupo:
            self.apodos.actualizar(self.partida.companeros, self.mundo.seguido, self.ancho, self.alto, self.mundo.margenes)
        self.controles.dibujar()

    # --- Llamadas de la cáscara ---

    def pausar(self):
        """La página se oculta: guarda y deja el juego en pausa."""
        self.controles.soltar()
        self.sonido.dormir()
        if self.partida is None:
            return
        self.guardar()
        if not self.en_grupo and not self.paneles.abierto and self.partida.estado == 'jugando':
            self.paneles.abrir('pausa')

    def redimensionar(self):
        # Se mide el lienzo y no la ventana: en iOS innerHeight puede llegar atrasado al girar.
        ancho, alto = self.lienzo.clientWidth, self.lienzo.clientHeight
        self.ancho, self.alto = ancho, alto
        self.controles.soltar()
        self._soltar_accion()
        self.mundo.redimensionar(ancho, alto)
        self.mundo.margenes = self.hud.margenes()
        self.personalizar.recuadro = None
        self.quieto = False

    # --- Partida ---

    def _leer_guardada(self):
        self.guardada = None
        self.danada = False
        try:
            datos = guardado.leer_partida()
            if datos is not None:
                self.guardada = Partida.desde_dict(datos)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            print('Partida guardada ilegible:', error)
            self.danada = True

    def guardar(self):
        self.guardado_en = self.ahora
        if self.en_grupo:
            self.linea.guardar()
        elif self.partida and self.partida.estado != 'libre':
            guardado.guardar_partida(self.partida.a_dict())

    def _usar_partida(self, partida):
        self.partida = partida
        self.guardada = None
        self.final_en = 0.0
        self.guardado_en = self.ahora
        self.mundo.usar_partida(partida)
        self.apodos.vaciar()
        self.avisos.vaciar()
        gc.collect()

    def empezar_partida(self):
        guardado.borrar_partida()
        self._usar_partida(Partida.nueva(semilla_nueva()))
        self.guardar()
        self._mostrar_juego()
        self.paneles.conversar(list(BIENVENIDA))

    def continuar_partida(self):
        self._usar_partida(self.guardada)
        self._mostrar_juego()
        self.paneles.cerrar()

    def _mostrar_juego(self):
        self.hud.mostrar(True)
        self._leer_acciones()
        objetivo = self.partida.objetivo()
        self.mundo.objetivo = objetivo
        self.hud.actualizar(self.partida, objetivo)
        self.mundo.margenes = self.hud.margenes()

    def soltar_partida(self):
        self.partida = None
        self.mundo.partida = None
        self.hud.mostrar(False)
        self.apodos.vaciar()
        self.avisos.vaciar()

    def ir_al_titulo(self):
        if self.partida:
            self.guardar()
        self.soltar_partida()
        self._leer_guardada()
        self.paneles.abrir('titulo')

    def amanecer(self):
        self.partida.continuar()
        self.mundo.soltar_camara()
        self.atender_eventos()
        self.guardar()
        self.paneles.cerrar()

    # --- En grupo ---

    @property
    def en_grupo(self) -> bool:
        return self.linea is not None and self.linea.partida is not None

    def usar_sala(self, orden: str):
        if self.linea is None:
            from juego.ui.en_linea import EnLinea       # quien juega solo no la carga
            self.linea = EnLinea(self)
        if orden == 'abrir':
            self.linea.abrir()
        else:
            self.linea.pulsar(orden)

    def recibir_partida(self, partida):
        """Empieza, o se retoma, una partida en grupo."""
        self._usar_partida(partida)
        self._mostrar_juego()
        self.paneles.cerrar()

    def _abrir_final(self):
        self.avisos.vaciar()
        if self.partida.estado == 'calabozo':
            self.paneles.abrir('calabozo')
            return
        self.paneles.es_record = guardado.anotar_record(self.partida.resumen)
        self.record = guardado.leer_record() or self.partida.resumen
        guardado.borrar_partida()
        self.paneles.abrir('victoria')

    # --- Eventos del núcleo ---

    def atender_eventos(self):
        for tipo, dato in self.partida.tomar_eventos():
            if tipo == 'sonido':
                self.sonido.tocar(dato)
            elif tipo == 'mensaje':
                self.avisos.mostrar(dato, self.ahora)
            elif tipo == 'dialogo':
                self.paneles.conversar([dato])
            elif tipo == 'abrir':
                self.paneles.abrir(dato)
            elif tipo == 'actividad':
                self.avisos.mostrar('%s · %s' % (self.partida.hora_texto(), self.partida.actividad_nombre),
                                    self.ahora, 'campana')
            elif tipo == 'guardar':
                self.guardar()
            elif tipo == 'fin':
                self.final_en = self.ahora + PAUSA_FINAL
                self.guardar()

    # --- Paneles ---

    def al_abrir_panel(self):
        self.controles.activos = False
        self.controles.soltar()
        self.controles.teclas.clear()
        self._soltar_accion()
        self.quieto = False

    def al_cerrar_panel(self):
        self.controles.activos = True
        gc.collect()

    def cambiar_sonido(self):
        self.ajustes.sonido = not self.ajustes.sonido
        self.ajustes.guardar()
        self.sonido.cambiar(self.ajustes.sonido)
        self.sonido.tocar('boton')

    def ocultar_instalar(self):
        self.ofrecer_instalar = False
        self.ajustes.aviso_instalar = False
        self.ajustes.guardar()

    # --- Entrada ---

    def _al_bajar_dedo(self, evento):
        """Los botones del juego responden al apoyar el dedo: con otro dedo en el joystick iOS no manda click."""
        boton = evento.target.closest('[data-juego]')
        if boton is None:
            return
        evento.preventDefault()
        self._usar_boton(str(boton.dataset.juego), boton, evento.pointerId)

    def _al_soltar_toque(self, _evento):
        self.sonido.desbloquear()

    def _al_pulsar(self, evento):
        self.sonido.desbloquear()
        boton = evento.target.closest('[data-accion]')
        if boton is not None:
            self.paneles.pulsar(str(boton.dataset.accion))
            return
        boton = evento.target.closest('[data-juego]')
        if boton is not None and evento.detail == 0:        # teclado o lector de pantalla
            self._usar_boton(str(boton.dataset.juego), boton, None)
            self._soltar_accion()

    def _usar_boton(self, nombre: str, boton, dedo):
        if self.partida is None or self.paneles.abierto or not (self.en_grupo or self.partida.estado == 'jugando'):
            return
        if nombre != 'accion':
            self.sonido.tocar('boton')
            self.paneles.abrir(nombre)
            return
        n = int(boton.dataset.i)
        if n < len(self.acciones):
            self.dedo_accion = dedo
            self.sostenida = self.acciones[n]['id'] if self.acciones[n]['id'] in REPETIBLES else ''
            self._hacer(self.acciones[n])

    def _hacer(self, accion: dict):
        self.partida.iniciar_accion(accion['id'])       # si está bloqueada, el núcleo avisa por qué
        self.atender_eventos()
        if not self.paneles.abierto:
            self._leer_acciones()

    def _repetir_accion(self):
        for accion in self.partida.acciones():
            if accion['id'] == self.sostenida and not accion['bloqueo']:
                self._hacer(accion)
                return
        self.sostenida = ''

    def _al_subir_dedo(self, evento):
        self.sonido.desbloquear()
        if self.dedo_accion is not None and evento.pointerId == self.dedo_accion:
            self._soltar_accion()

    def _al_soltar_accion(self, evento):
        if self.dedo_accion is not None and evento.pointerId == self.dedo_accion:
            self._soltar_accion()

    def _soltar_accion(self):
        self.sostenida = ''
        self.dedo_accion = None

    def _al_tocar_mundo(self, x: float, y: float):
        """Toque corto en el mundo: si cae sobre algo que se puede usar, lo usa."""
        if self.partida is None or self.paneles.abierto:
            return
        elegida, menor = None, ALCANCE_TOQUE
        for accion in self.acciones:
            distancia = self.mundo.lejos(accion['x'], accion['y'], x, y)
            if distancia < menor:
                elegida, menor = accion, distancia
        if elegida:
            self._hacer(elegida)

    def _al_teclear(self, codigo: str) -> bool:
        """Teclas que no son de movimiento. Devuelve si la tecla se usó."""
        self.sonido.desbloquear()
        abierto = self.paneles.abierto
        if abierto:
            if abierto == 'dialogo' and codigo in ('KeyE', 'Space'):
                self.paneles.pulsar('sigue')
                return True
            if codigo in TECLAS_PANEL and abierto not in OBLIGATORIOS:
                self.paneles.cerrar()
                return True
            return False
        if self.partida is None:
            return False
        if codigo in TECLAS_PANEL:
            self.paneles.abrir(TECLAS_PANEL[codigo])
            return True
        if codigo in TECLAS_ACCION:
            n = TECLAS_ACCION[codigo]
            if n < len(self.acciones):
                self._hacer(self.acciones[n])
            return True
        return False
