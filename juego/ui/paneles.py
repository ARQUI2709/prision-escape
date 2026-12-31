"""Paneles: cuál está abierto y qué hace cada uno de sus botones. Pausan el juego, salvo en grupo."""
from juego.ui import vistas
from juego.ui.navegador import por_id
from juego.ui.plano import dibujar_plano

ESPERA = 260        # ms sin aceptar toques al abrir: el toque que abrió no debe caer en un botón
OBLIGATORIOS = ('titulo', 'calabozo', 'victoria', 'dialogo', 'sala', 'fin_grupo', 'rostro')    # no se cierran con Esc ni tocando fuera
EN_GRUPO = ('sala', 'novedad', 'fin_grupo')     # los arma en_linea.py


class Paneles:
    def __init__(self, app):
        self.app = app
        self.nodo = por_id('panel')
        self.abierto = ''
        self.pintado = ''           # el HTML que está puesto
        self.desde = 0.0
        self.volver_a = ''          # panel al que regresa la ayuda
        self.elegida = -1           # casilla del bolso que se está mirando
        self.botando = False
        self.confirmando = False
        self.es_record = False
        self.dialogos = []
        self.despues = ''           # panel que espera a que termine la conversación

    # --- Abrir y cerrar ---

    def abrir(self, nombre: str):
        if self.dialogos and nombre != 'dialogo':
            self.despues = nombre
            return
        self.abierto = nombre
        self.desde = self.app.ahora
        self.elegida = -1
        self.botando = False
        self.app.al_abrir_panel()
        self.nodo.className = 'abierto ' + nombre
        self._pintar()
        self.nodo.firstElementChild.focus()

    def cerrar(self):
        if not self.abierto:
            return
        if self.abierto == 'ayuda' and self.volver_a:
            self.abrir(self.volver_a)
            return
        self.abierto = ''
        self.nodo.className = ''
        self.nodo.innerHTML = ''
        self.app.al_cerrar_panel()

    def conversar(self, dialogos: list):
        """Muestra diálogos (nombre, texto) uno por uno."""
        self.dialogos += dialogos
        if self.abierto != 'dialogo':
            self.abrir('dialogo')

    def _pintar(self):
        self.pintado = self._html()
        self.nodo.innerHTML = self.pintado
        if self.abierto == 'plan':
            dibujar_plano(por_id('plano'), self.app.partida, self.app.mundo.retrato)
        huecos = self.nodo.querySelectorAll('[data-retrato]')
        for i in range(huecos.length):
            retrato = self.app.mundo.retrato(str(huecos[i].dataset.retrato))
            huecos[i].getContext('2d').drawImage(retrato, 0, 0)
        if huecos.length or self.abierto == 'plan':
            self.app.quieto = False         # los retratos se toman en el lienzo del juego: hay que volver a dibujarlo

    def esta_al_dia(self) -> bool:
        return self._html() == self.pintado

    def repintar(self):
        """Actualiza el contenido sin perder el desplazamiento."""
        cuerpo = self.nodo.querySelector('.cuerpo')
        arriba = cuerpo.scrollTop if cuerpo else 0
        self.nodo.classList.add('quieto')       # sin animación de entrada
        self._pintar()
        cuerpo = self.nodo.querySelector('.cuerpo')
        if cuerpo and arriba:
            cuerpo.scrollTop = arriba

    def _html(self) -> str:
        app = self.app
        p = app.partida
        nombre = self.abierto
        if nombre in EN_GRUPO or nombre == 'pausa' and app.en_grupo:
            return app.linea.html(nombre)
        if nombre == 'titulo':
            return vistas.titulo(app.guardada, app.danada, app.record, app.ajustes.sonido,
                                 app.ofrecer_instalar, self.confirmando)
        if nombre == 'rostro':
            return app.personalizar.html()
        if nombre == 'dialogo':
            return vistas.dialogo(self.dialogos[0][0], self.dialogos[0][1], len(self.dialogos) - 1)
        if nombre == 'bolso':
            return vistas.bolso(p, self.elegida, self.botando)
        if nombre == 'pausa':
            return vistas.pausa(p, app.ajustes.sonido)
        if nombre == 'ayuda':
            return vistas.ayuda()
        if nombre == 'victoria':
            return vistas.victoria(p, self.es_record, app.record)
        return getattr(vistas, nombre)(p)       # escondite, tienda, plan, calabozo

    # --- Botones ---

    def pulsar(self, accion: str):
        if self.app.ahora - self.desde < ESPERA:
            return
        nombre, _, dato = accion.partition(':')
        getattr(self, '_al_' + nombre)(dato)

    def _al_cerrar(self, _dato):
        self.app.sonido.tocar('boton')
        self.cerrar()

    def _al_sigue(self, _dato):
        self.app.sonido.tocar('boton')
        self.dialogos.pop(0)
        if self.dialogos:
            self.abrir('dialogo')
        elif self.despues:
            siguiente, self.despues = self.despues, ''
            self.abrir(siguiente)
        else:
            self.cerrar()

    def _al_elegir(self, dato):
        self.elegida = -1 if self.elegida == int(dato) else int(dato)
        self.botando = False
        self.repintar()

    def _al_usar(self, dato):
        self.app.partida.usar(int(dato))
        self.elegida = -1
        self._tras_accion()

    def _al_botar(self, dato):
        if self.botando:
            self.app.partida.botar(int(dato))
            self.elegida = -1
        self.botando = not self.botando
        self._tras_accion()

    def _al_fabricar(self, dato):
        self.app.partida.fabricar(dato)
        self.elegida = -1
        self.botando = False
        self._tras_accion()

    def _al_guardar(self, dato):
        self.app.partida.guardar(int(dato))
        self._tras_accion()

    def _al_sacar(self, dato):
        self.app.partida.sacar(int(dato))
        self._tras_accion()

    def _al_comprar(self, dato):
        self.app.partida.comprar(int(dato))
        self._tras_accion()

    def _tras_accion(self):
        abierto = self.abierto
        self.app.atender_eventos()
        if self.abierto == abierto:
            self.repintar()

    def _al_sonido(self, _dato):
        self.app.cambiar_sonido()
        self.repintar()

    def _al_ayuda(self, _dato):
        self.volver_a = self.abierto
        self.abrir('ayuda')

    def _al_ocultar_instalar(self, _dato):
        self.app.ocultar_instalar()
        self.repintar()

    def _al_titulo(self, _dato):
        self.confirmando = False
        self.app.ir_al_titulo()

    def _al_continuar(self, _dato):
        self.app.continuar_partida()

    def _al_nueva(self, _dato):
        if self.app.guardada:
            self.confirmando = True
            self.repintar()
        else:
            self.app.empezar_partida()

    def _al_empezar(self, _dato):
        self.confirmando = False
        self.app.empezar_partida()

    def _al_amanecer(self, _dato):
        self.app.amanecer()

    def _al_rostro(self, dato):
        self.app.sonido.tocar('boton')
        self.app.personalizar.pulsar(dato)

    def _al_sala(self, dato):
        self.app.sonido.tocar('boton')
        self.app.usar_sala(dato)
