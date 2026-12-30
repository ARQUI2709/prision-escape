"""Dibujo del mundo en el lienzo: fondo, personajes, conos de visión, luz, marcas y flecha guía."""
from math import atan2, cos, pi, sin

import js

from juego.datos.mapa_patio4 import CAMA, PRESOS, TENDERA
from juego.datos.sprites import ALTO_HOJA, ANCHO_HOJA, HOJA, SPRITES
from juego.ui.camara import Camara
from juego.ui.fondo import ALTO_FONDO, ANCHO_FONDO, Fondo, MARGEN
from juego.ui.navegador import crear_lienzo, movimiento_reducido, opciones
from juego.ui.noche import Noche, tinte_del_dia
from juego.ui.vision import RAYOS, Cono

PIES = 0.36                         # los pies van un poco debajo del centro de la casilla
CICLO = (0, 1, 0, 2)                # cuadros de la caminata
POSES = ('abajo', 'lado', 'lado', 'arriba')     # por dirección
IZQUIERDA = 1
CUADROS_ENTRE_REVISIONES = 6        # cada cuántos cuadros se buscan cambios en el mapa
COLOR_CONO = {
    'patrulla': 'rgba(224,165,46,.26)', 'busca': 'rgba(232,120,40,.34)', 'persigue': 'rgba(181,69,44,.42)'}
COLOR_LINTERNA = {
    'patrulla': 'rgba(255,224,140,.2)', 'busca': 'rgba(255,160,80,.3)', 'persigue': 'rgba(255,100,70,.36)'}
OSCURO = 0.5                        # desde aquí los guardias prenden la linterna
TINTA, CREMA, MOSTAZA = '#1d1b26', '#f3e6c4', '#e0a52e'
HORAS_TIENDA = ('patio', 'libre')
DISTANCIA_FLECHA = 2.4              # casillas entre el jugador y la flecha guía
MOSTRADOR = 0.42                    # Doña Chela asoma por detrás de la chaza


class Mundo:
    def __init__(self, lienzo):
        self.lienzo = lienzo
        self.ctx = lienzo.getContext('2d', opciones({'alpha': False}))
        self.dibujar_imagen = self.ctx.drawImage.bind(self.ctx)
        self.linea = self.ctx.lineTo.bind(self.ctx)
        self.camara = Camara()
        self.noche = Noche()
        self.fondo = None
        self.partida = None
        self.marcos = {}
        self.conos = []
        self.cuadros = 0
        self.destacado = None       # (x, y) en casillas de lo que se puede tocar
        self.objetivo = None        # {'x', 'y', 'texto'} hacia donde apunta la flecha
        self.margenes = (0, 0, 0, 0)    # arriba, derecha, abajo, izquierda: lo que tapa el HUD
        self.hoja = js.Image.new()
        self.hoja.onload = self._al_cargar_hoja
        self.hoja.src = HOJA

    # --- Preparación ---

    def _al_cargar_hoja(self, _evento):
        self.espejo = crear_lienzo(ANCHO_HOJA, ALTO_HOJA)
        ctx = self.espejo.getContext('2d')
        ctx.scale(-1, 1)
        ctx.drawImage(self.hoja, -ANCHO_HOJA, 0)
        for quien in ['jugador', 'guardia', TENDERA['id']] + [preso['id'] for preso in PRESOS]:
            self.marcos[quien] = self._marcos_de(quien)
        self.fondo = Fondo(self.hoja)
        if self.partida:
            self.fondo.usar_partida(self.partida)

    def _marcos_de(self, quien: str) -> list:
        """(hoja, x, y) para cada dirección y cuadro, en el índice dirección * 3 + cuadro."""
        marcos = []
        for direccion, pose in enumerate(POSES):
            for cuadro in range(3):
                x, y, ancho, _ = SPRITES['%s_%s_%d' % (quien, pose, cuadro)]
                if direccion == IZQUIERDA:
                    marcos.append((self.espejo, ANCHO_HOJA - x - ancho, y))
                else:
                    marcos.append((self.hoja, x, y))
        return marcos

    def usar_partida(self, partida):
        self.partida = partida
        self.camara.lista = False
        self.destacado = None
        self.objetivo = None
        self.conos = [Cono(i) for i in range(len(partida.guardias))]
        if self.fondo:
            self.fondo.usar_partida(partida)

    def redimensionar(self, ancho: int, alto: int):
        self.lienzo.width = ancho
        self.lienzo.height = alto
        self.ctx.imageSmoothingEnabled = False
        self.sin_vaiven = movimiento_reducido()
        self.camara.redimensionar(ancho, alto)
        self.noche.redimensionar(self.camara)
        # Trazo discontinuo que deja solo las esquinas del recuadro de una casilla.
        cuarto = self.camara.lado / 4
        self.ctx.setLineDash(js.JSON.parse('[%s,%s,%s,0]' % (cuarto, cuarto * 2, cuarto)))

    # --- Cuadro ---

    def dibujar(self, dt: float, t: float):
        p = self.partida
        if self.fondo is None or p is None:
            return
        if self.sin_vaiven:
            t = 0.0                 # flecha, marcas y resaltado quedan quietos
        self.cuadros += 1
        if self.cuadros % CUADROS_ENTRE_REVISIONES == 0:
            self.fondo.sincronizar()
        jugador = p.jugador
        en_tunel = jugador.capa == 1
        camara = self.camara
        camara.seguir(jugador.x, jugador.y, dt)
        self.ox = MARGEN * camara.lado - int(camara.x)      # origen del mapa en la pantalla
        self.oy = MARGEN * camara.lado - int(camara.y)
        self._dibujar_fondo(en_tunel)
        if self.destacado:
            self._dibujar_destacado(t)
        if en_tunel:
            self._dibujar_persona('jugador', jugador)
            self.noche.pintar(self.ctx, camara, p, True)
        else:
            es_de_dia = p.oscuridad < OSCURO
            if es_de_dia:
                self._dibujar_conos(p, COLOR_CONO)
            self._dibujar_personas(p)
            self._dibujar_luz(p)
            if not es_de_dia:       # de noche el cono es la linterna: va encima de la oscuridad
                self._dibujar_conos(p, COLOR_LINTERNA)
            self._dibujar_marcas(p, t)
        if p.accion_en_curso:
            self._dibujar_avance(p.accion_en_curso)
        if self.objetivo:
            self._dibujar_guia(jugador, t)

    def _dibujar_fondo(self, en_tunel: bool):
        camara = self.camara
        e = camara.escala
        cx, cy = int(camara.x), int(camara.y)
        if cx < 0 or cy < 0:                # pantalla más grande que el mapa
            self.ctx.fillStyle = TINTA
            self.ctx.fillRect(0, 0, camara.ancho, camara.alto)
        sx, sy = max(0, cx // e), max(0, cy // e)
        ancho = min(ANCHO_FONDO - sx, camara.ancho // e + 2)
        alto = min(ALTO_FONDO - sy, camara.alto // e + 2)
        origen = self.fondo.subsuelo if en_tunel else self.fondo.superficie
        self.dibujar_imagen(origen, sx, sy, ancho, alto, sx * e - cx, sy * e - cy, ancho * e, alto * e)

    def _dibujar_conos(self, p, colores: dict):
        ctx, lado, linea = self.ctx, self.camara.lado, self.linea
        margen = p.guardias[0].rango * lado
        for cono, guardia in zip(self.conos, p.guardias):
            x, y = self.ox + guardia.x * lado, self.oy + guardia.y * lado
            if x < -margen or y < -margen or x > self.camara.ancho + margen or y > self.camara.alto + margen:
                continue
            cono.actualizar(guardia, self.fondo.opaco)
            puntos = cono.puntos
            ctx.fillStyle = colores[guardia.estado]
            ctx.beginPath()
            ctx.moveTo(x, y)
            for i in range(0, RAYOS * 2, 2):
                linea(x + puntos[i] * lado, y + puntos[i + 1] * lado)
            ctx.fill()

    def _dibujar_personas(self, p):
        orden = [(p.jugador.y, -1)]
        n = 0
        for preso in p.presos:
            orden.append((preso.y, n))
            n += 1
        presos = n
        for guardia in p.guardias:
            orden.append((guardia.y, n))
            n += 1
        if p.actividad in HORAS_TIENDA:
            self._dibujar_tendera()
        orden.sort()
        for _, i in orden:
            if i < 0:
                self._dibujar_persona('jugador', p.jugador)
            elif i < presos:
                self._dibujar_persona(p.presos[i].id, p.presos[i])
            else:
                self._dibujar_persona('guardia', p.guardias[i - presos])

    def _dibujar_tendera(self):
        e, lado = self.camara.escala, self.camara.lado
        x, y = int(self.ox + TENDERA['x'] * lado), int(self.oy + TENDERA['y'] * lado)
        if x < -lado or y < -lado or x > self.camara.ancho or y > self.camara.alto + lado:
            return
        hoja, sx, sy = self.marcos[TENDERA['id']][0]
        self.dibujar_imagen(hoja, sx, sy, 16, 24, x, int(y + MOSTRADOR * lado) - 24 * e, lado, 24 * e)
        sx, sy, ancho, alto = SPRITES['chaza_centro']
        self.dibujar_imagen(self.hoja, sx, sy, ancho, alto, x, y, lado, lado)

    def _dibujar_persona(self, quien: str, persona):
        e, lado = self.camara.escala, self.camara.lado
        x = int(self.ox + persona.x * lado)
        y = int(self.oy + (persona.y + PIES) * lado)
        if x < -lado or y < 0 or x > self.camara.ancho + lado or y > self.camara.alto + 2 * lado:
            return
        cuadro = CICLO[int(persona.paso) % 4] if persona.moviendo else 0
        hoja, sx, sy = self.marcos[quien][persona.dir * 3 + cuadro]
        bx, by, bw, bh = SPRITES['sombra']
        self.dibujar_imagen(self.hoja, bx, by, bw, bh, x - 7 * e, y - 4 * e, bw * e, bh * e)
        self.dibujar_imagen(hoja, sx, sy, 16, 24, x - 8 * e, y - 24 * e, lado, 24 * e)

    def _dibujar_luz(self, p):
        tinte = tinte_del_dia(p.minuto)
        if tinte > 0.02:
            self.ctx.globalCompositeOperation = 'soft-light'    # calienta los colores sin velarlos
            self.ctx.globalAlpha = 0.6 * tinte
            self.ctx.fillStyle = '#ff8a2b'
            self.ctx.fillRect(0, 0, self.camara.ancho, self.camara.alto)
            self.ctx.globalAlpha = 1
            self.ctx.globalCompositeOperation = 'source-over'
        if p.oscuridad > 0.01:
            self.noche.pintar(self.ctx, self.camara, p, False)

    # --- Marcas ---

    def _sprite(self, nombre: str, x: float, y: float):
        """Sprite centrado en x, con la base en y (píxeles de pantalla)."""
        sx, sy, ancho, alto = SPRITES[nombre]
        e = self.camara.escala
        self.dibujar_imagen(self.hoja, sx, sy, ancho, alto,
                            int(x - ancho * e / 2), int(y - alto * e), ancho * e, alto * e)

    def _dibujar_marcas(self, p, t: float):
        lado = self.camara.lado
        for guardia in p.guardias:
            if guardia.estado != 'patrulla':
                marca = 'marca_exclamacion' if guardia.estado == 'persigue' else 'marca_interrogacion'
                salto = abs(sin(t * 8)) * 0.12
                self._sprite(marca, self.ox + guardia.x * lado, self.oy + (guardia.y - 1.12 - salto) * lado)
        accion = p.accion_en_curso
        if p.cama_muneco or (accion and accion['id'] == 'dormir'):
            vaiven = sin(t * 2) * 0.08
            self._sprite('marca_zzz', self.ox + (CAMA[0] + 1) * lado, self.oy + (CAMA[1] + 0.1 + vaiven) * lado)

    def _dibujar_destacado(self, t: float):
        ctx, lado = self.ctx, self.camara.lado
        x, y = self.destacado
        ctx.lineWidth = self.camara.escala
        ctx.strokeStyle = CREMA
        # Respira la opacidad y no el tamaño: el trazo de las esquinas depende de la medida.
        ctx.globalAlpha = 0.7 + 0.25 * sin(t * 5)
        ctx.strokeRect(self.ox + x * lado, self.oy + y * lado, lado, lado)
        ctx.globalAlpha = 1

    def _dibujar_avance(self, accion: dict):
        ctx, lado, e = self.ctx, self.camara.lado, self.camara.escala
        jugador = self.partida.jugador
        ancho, alto = 18 * e, 5 * e
        x = int(self.ox + jugador.x * lado - ancho / 2)
        y = int(self.oy + (jugador.y - 1.55) * lado)
        ctx.fillStyle = TINTA
        ctx.fillRect(x, y, ancho, alto)
        ctx.fillStyle = MOSTAZA
        ctx.fillRect(x + e, y + e, int((ancho - 2 * e) * min(1.0, accion['progreso'])), alto - 2 * e)

    def _dibujar_guia(self, jugador, t: float):
        """Flecha sobre el objetivo si se ve; si no, cerca del jugador y apuntando por dónde seguir."""
        camara, meta = self.camara, self.objetivo
        lado = camara.lado
        x, y = self.ox + (meta['x'] + 0.5) * lado, self.oy + (meta['y'] + 0.5) * lado
        arriba, derecha, abajo, izquierda = self.margenes
        rebote = abs(sin(t * 4)) * 3 * camara.escala
        dentro = izquierda < x < camara.ancho - derecha and arriba + lado < y < camara.alto - abajo
        if dentro:
            if abs(meta['x'] + 0.5 - jugador.x) + abs(meta['y'] + 0.5 - jugador.y) > 1.6:
                alto = 2.1 if (meta['x'], meta['y']) == (TENDERA['x'], TENDERA['y']) else 0.9
                self._flecha(x, y - lado * alto - rebote, pi / 2)
            return
        dx, dy = meta['guia_x'] + 0.5 - jugador.x, meta['guia_y'] + 0.5 - jugador.y
        if abs(dx) + abs(dy) < 0.5:
            return
        angulo = atan2(dy, dx)
        distancia = DISTANCIA_FLECHA * lado - rebote
        self._flecha(self.ox + jugador.x * lado + cos(angulo) * distancia,
                     self.oy + (jugador.y - 0.3) * lado + sin(angulo) * distancia, angulo)

    def _flecha(self, x: float, y: float, angulo: float):
        ctx, e = self.ctx, self.camara.escala
        sx, sy, ancho, alto = SPRITES['flecha']
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(angulo)
        self.dibujar_imagen(self.hoja, sx, sy, ancho, alto, -ancho * e / 2, -alto * e / 2, ancho * e, alto * e)
        ctx.restore()

    def casilla_en(self, x: float, y: float) -> tuple:
        """Coordenadas de casilla de un punto de la pantalla en píxeles físicos."""
        lado = self.camara.lado
        return ((x + int(self.camara.x)) / lado - MARGEN, (y + int(self.camara.y)) / lado - MARGEN)
