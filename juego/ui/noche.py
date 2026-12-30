"""Luz del mundo: oscuridad con huecos de luz, y tinte de amanecer y atardecer.

Se pinta en un lienzo pequeño y se amplía suavizado: así la penumbra es barata y sin bordes.
"""
from juego.ui.fondo import MARGEN
from juego.ui.navegador import crear_lienzo

DETALLE = 8                 # píxeles de la capa de luz por casilla
OPACIDAD_NOCHE = 0.8
OPACIDAD_TUNEL = 0.86
RADIO_LUZ = 32              # tamaño del dibujo de luz que se reutiliza

# Lámparas que quedan prendidas: x, y, radio
LAMPARAS = (
    (8.5, 13, 3.6), (18.5, 13, 3.6), (27.5, 13, 3.8), (36, 13, 3.4), (27.5, 17.5, 2.6), (35, 17.5, 2.6),
    (9, 21, 3.2), (18, 21, 3.2), (27.5, 21.5, 3.2), (36, 21, 3.2), (29.5, 9.8, 3.2), (12, 24.5, 2.6),
    (35, 24.5, 2.6), (27, 28.5, 2.4),
    (3.8, 3.8, 3.4), (42.2, 3.8, 3.4), (3.8, 40.2, 3.4), (42.2, 40.2, 3.4), (22.5, 3.8, 3),
)


class Noche:
    def __init__(self):
        self.lienzo = crear_lienzo(8, 8)
        self.ctx = self.lienzo.getContext('2d')
        self.luz = self._dibujar_luz(('rgba(0,0,0,1)', 'rgba(0,0,0,.92)', 'rgba(0,0,0,.45)', 'rgba(0,0,0,0)'))
        self.foco = self._dibujar_foco()
        self.ancho = 8
        self.alto = 8

    def redimensionar(self, camara):
        self.ancho = int(camara.ancho * DETALLE / camara.lado) + 2
        self.alto = int(camara.alto * DETALLE / camara.lado) + 2
        self.lienzo.width = self.ancho
        self.lienzo.height = self.alto

    def _dibujar_luz(self, tonos: tuple):
        lienzo = crear_lienzo(RADIO_LUZ * 2, RADIO_LUZ * 2)
        ctx = lienzo.getContext('2d')
        degradado = ctx.createRadialGradient(RADIO_LUZ, RADIO_LUZ, 0, RADIO_LUZ, RADIO_LUZ, RADIO_LUZ)
        for parte, tono in zip((0, 0.35, 0.7, 1), tonos):
            degradado.addColorStop(parte, tono)
        ctx.fillStyle = degradado
        ctx.fillRect(0, 0, RADIO_LUZ * 2, RADIO_LUZ * 2)
        return lienzo

    def _dibujar_foco(self):
        """Mancha del reflector: borde marcado, porque pisarla tiene consecuencias."""
        radio = 48
        lienzo = crear_lienzo(radio * 2, radio * 2)
        ctx = lienzo.getContext('2d')
        ctx.fillStyle = 'rgba(255,244,190,.34)'
        ctx.beginPath()
        ctx.arc(radio, radio, radio - 1, 0, 6.2832)
        ctx.fill()
        ctx.strokeStyle = 'rgba(255,244,190,.85)'
        ctx.lineWidth = 3
        ctx.beginPath()
        ctx.arc(radio, radio, radio - 2, 0, 6.2832)
        ctx.stroke()
        return lienzo

    def _abrir_luz(self, camara, x: float, y: float, radio: float):
        cx = (x + MARGEN) * DETALLE - camara.x * DETALLE / camara.lado
        cy = (y + MARGEN) * DETALLE - camara.y * DETALLE / camara.lado
        r = radio * DETALLE
        if cx + r > 0 and cy + r > 0 and cx - r < self.ancho and cy - r < self.alto:
            self.ctx.drawImage(self.luz, cx - r, cy - r, r * 2, r * 2)

    def pintar(self, destino, camara, partida, en_tunel: bool):
        """Oscurece `destino` según la hora, o la penumbra del túnel."""
        jugador = partida.jugador
        fuerza = OPACIDAD_TUNEL if en_tunel else OPACIDAD_NOCHE * partida.oscuridad ** 1.6
        ctx = self.ctx
        ctx.globalCompositeOperation = 'copy'
        ctx.globalAlpha = fuerza
        ctx.fillStyle = '#0f0c14' if en_tunel else '#141a33'
        ctx.fillRect(0, 0, self.ancho, self.alto)
        ctx.globalCompositeOperation = 'destination-out'
        if en_tunel:
            ctx.globalAlpha = 1
            self._abrir_luz(camara, jugador.x, jugador.y, 4.2)
        else:
            ctx.globalAlpha = 0.62
            self._abrir_luz(camara, jugador.x, jugador.y, 3.0)
            ctx.globalAlpha = 0.55
            for guardia in partida.guardias:
                self._abrir_luz(camara, guardia.x, guardia.y, 1.8)
            ctx.globalAlpha = 0.78
            for x, y, radio in LAMPARAS:
                self._abrir_luz(camara, x, y, radio)
            ctx.globalAlpha = 1
            for x, y, radio in partida.reflectores:
                self._abrir_luz(camara, x, y, radio * 1.35)
        medida = camara.lado / DETALLE
        destino.imageSmoothingEnabled = True
        destino.drawImage(self.lienzo, 0, 0, self.ancho * medida, self.alto * medida)
        if not en_tunel:
            self._pintar_focos(destino, camara, partida.reflectores)
        destino.imageSmoothingEnabled = False

    def _pintar_focos(self, destino, camara, reflectores: list):
        lado = camara.lado
        for x, y, radio in reflectores:
            r = radio * lado
            cx = (x + MARGEN) * lado - camara.x
            cy = (y + MARGEN) * lado - camara.y
            if cx + r > 0 and cy + r > 0 and cx - r < camara.ancho and cy - r < camara.alto:
                destino.drawImage(self.foco, cx - r, cy - r, r * 2, r * 2)


def tinte_del_dia(minuto: float) -> float:
    """Fuerza (0 a 1) del tono cálido del amanecer y del atardecer."""
    if minuto < 480:
        return (480 - minuto) / 120
    if 1020 < minuto < 1260:
        return 1 - abs(minuto - 1140) / 120
    return 0.0
