"""Entrada del jugador: joystick flotante, toques sobre el mundo y teclado."""
from math import sqrt

from juego.ui.navegador import crear_lienzo, documento, opciones, reloj, ventana

RADIO = 54                  # recorrido del joystick, en píxeles CSS
RADIO_PERILLA = 25
ZONA_MUERTA = 0.16
TOQUE_CORTO = 280           # ms: menos que esto y sin moverse es un toque, no un arrastre
MOVIMIENTO_TOQUE = 9        # píxeles CSS
DIAGONAL = 0.7071

TECLAS_MOVER = {
    'KeyW': (0, -1), 'ArrowUp': (0, -1), 'KeyS': (0, 1), 'ArrowDown': (0, 1),
    'KeyA': (-1, 0), 'ArrowLeft': (-1, 0), 'KeyD': (1, 0), 'ArrowRight': (1, 0),
}


class Controles:
    """`al_tocar(x, y)` recibe toques cortos sobre el mundo; `al_teclear(codigo)`, las demás teclas."""

    def __init__(self, lienzo, al_tocar, al_teclear):
        self.al_tocar = al_tocar
        self.al_teclear = al_teclear
        self.activos = False        # falso mientras hay un panel abierto
        self.puntero = None
        self.base = (0.0, 0.0)
        self.perilla = (0.0, 0.0)
        self.inicio = (0.0, 0.0, 0.0)
        self.arrastro = False
        self.teclas = {}
        self.escala = 1
        self.dibujo = None
        lienzo.addEventListener('pointerdown', self._al_bajar)
        ventana.addEventListener('pointermove', self._al_mover)
        ventana.addEventListener('pointerup', self._al_subir)
        ventana.addEventListener('pointercancel', self._al_cancelar)
        ventana.addEventListener('blur', self._al_perder_foco)
        ventana.addEventListener('keydown', self._al_bajar_tecla)
        ventana.addEventListener('keyup', self._al_subir_tecla)
        # Sin esto iOS muestra la lupa, selecciona texto o amplía con doble toque.
        lienzo.addEventListener('touchstart', self._evitar, opciones({'passive': False}))
        documento.addEventListener('contextmenu', self._evitar)
        documento.addEventListener('gesturestart', self._evitar)

    def _evitar(self, evento):
        evento.preventDefault()

    # --- Joystick ---

    def _al_bajar(self, evento):
        x, y = evento.clientX, evento.clientY
        if not self.activos:
            return
        if self.puntero is None and x < ventana.innerWidth / 2:
            self.puntero = evento.pointerId
            self.base = (x, y)
            self.perilla = (0.0, 0.0)
            self.arrastro = False
            self.inicio = (x, y, reloj.now())
        else:
            self.al_tocar(x, y)

    def _al_mover(self, evento):
        if self.puntero is None or evento.pointerId != self.puntero:
            return
        x, y = evento.clientX, evento.clientY
        dx, dy = x - self.base[0], y - self.base[1]
        distancia = sqrt(dx * dx + dy * dy)
        if distancia > MOVIMIENTO_TOQUE:
            self.arrastro = True
        if distancia > RADIO:       # la base acompaña al pulgar: no hay que volver al centro
            sobra = (distancia - RADIO) / distancia
            self.base = (self.base[0] + dx * sobra, self.base[1] + dy * sobra)
            dx, dy = x - self.base[0], y - self.base[1]
        self.perilla = (dx / RADIO, dy / RADIO)

    def _al_subir(self, evento):
        if self.puntero is None or evento.pointerId != self.puntero:
            return
        x, y, t = self.inicio
        fue_toque = not self.arrastro and reloj.now() - t < TOQUE_CORTO
        self.soltar()
        if fue_toque and self.activos:
            self.al_tocar(x, y)

    def _al_cancelar(self, evento):
        if self.puntero is not None and evento.pointerId == self.puntero:
            self.soltar()

    def soltar(self):
        self.puntero = None
        self.perilla = (0.0, 0.0)

    # --- Teclado ---

    def _al_perder_foco(self, _evento):
        self.teclas.clear()
        self.soltar()

    def _al_bajar_tecla(self, evento):
        if evento.metaKey or evento.ctrlKey or evento.altKey:
            return
        codigo = evento.code
        if codigo in TECLAS_MOVER:
            if self.activos:
                self.teclas[codigo] = True
                evento.preventDefault()
        elif not evento.repeat:
            if self.al_teclear(codigo):
                evento.preventDefault()

    def _al_subir_tecla(self, evento):
        self.teclas.pop(evento.code, None)

    # --- Lectura ---

    def vector(self) -> tuple:
        """Dirección pedida, con cada eje en [-1, 1]."""
        if self.puntero is not None:
            x, y = self.perilla
            fuerza = sqrt(x * x + y * y)
            if fuerza < ZONA_MUERTA:
                return (0.0, 0.0)
            util = min(1.0, (fuerza - ZONA_MUERTA) / (0.92 - ZONA_MUERTA))
            return (x / fuerza * util, y / fuerza * util)
        if not self.teclas:
            return (0.0, 0.0)
        x = y = 0
        for codigo in self.teclas:
            dx, dy = TECLAS_MOVER[codigo]
            x += dx
            y += dy
        x, y = max(-1, min(1, x)), max(-1, min(1, y))
        if x and y:
            return (x * DIAGONAL, y * DIAGONAL)
        return (float(x), float(y))

    # --- Dibujo ---

    def redimensionar(self, escala: float):
        """`escala` = píxeles físicos por píxel CSS."""
        self.escala = escala
        self.soltar()
        radio, perilla = int(RADIO * escala), int(RADIO_PERILLA * escala)
        self.dibujo = (radio, perilla, _disco(radio, 'rgba(29,27,38,.34)', 'rgba(243,230,196,.6)', 2 * escala),
                       _disco(perilla, 'rgba(243,230,196,.88)', '#1d1b26', 2 * escala))

    def dibujar(self, ctx):
        if self.puntero is None or self.dibujo is None:
            return
        radio, perilla, aro, boton = self.dibujo
        x, y = self.base[0] * self.escala, self.base[1] * self.escala
        ctx.drawImage(aro, x - radio, y - radio)
        ctx.drawImage(boton, x + self.perilla[0] * radio - perilla, y + self.perilla[1] * radio - perilla)


def _disco(radio: int, relleno: str, borde: str, grosor: float):
    lienzo = crear_lienzo(radio * 2, radio * 2)
    ctx = lienzo.getContext('2d')
    ctx.fillStyle = relleno
    ctx.strokeStyle = borde
    ctx.lineWidth = grosor
    ctx.beginPath()
    ctx.arc(radio, radio, radio - grosor, 0, 6.2832)
    ctx.fill()
    ctx.stroke()
    return lienzo
