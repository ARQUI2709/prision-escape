"""Sonidos sintetizados con WebAudio: no hay archivos de audio."""
import js

VOLUMEN = 0.32

# Cada sonido es una lista de golpes. Tono: ('t', cuándo, forma, de Hz, a Hz, duración, volumen).
# Ruido: ('r', cuándo, filtro, Hz, duración, volumen).
SONIDOS = {
    'recoger': (('t', 0, 'square', 520, 520, 0.06, 0.35), ('t', 0.06, 'square', 780, 780, 0.09, 0.35)),
    'error': (('t', 0, 'square', 190, 170, 0.1, 0.4), ('t', 0.13, 'square', 140, 120, 0.16, 0.4)),
    'campana': (
        ('t', 0, 'sine', 1244, 1240, 0.9, 0.6), ('t', 0, 'sine', 2489, 2480, 0.5, 0.25),
        ('t', 0, 'triangle', 3322, 3310, 0.25, 0.16), ('t', 0.28, 'sine', 1244, 1240, 1.2, 0.6),
        ('t', 0.28, 'sine', 2489, 2480, 0.6, 0.25), ('t', 0.28, 'triangle', 3322, 3310, 0.25, 0.16)),
    'alerta': (
        ('t', 0, 'sawtooth', 620, 930, 0.16, 0.34), ('t', 0.18, 'sawtooth', 620, 930, 0.16, 0.34),
        ('t', 0.36, 'sawtooth', 620, 930, 0.2, 0.34)),
    'cavar': (('r', 0, 'lowpass', 900, 0.16, 0.9), ('t', 0, 'triangle', 130, 60, 0.12, 0.6),
              ('r', 0.14, 'lowpass', 420, 0.2, 0.5)),
    'cortar': (('r', 0, 'highpass', 3200, 0.05, 0.5), ('t', 0.01, 'square', 2100, 900, 0.07, 0.3),
               ('t', 0.08, 'triangle', 1500, 1480, 0.3, 0.25)),
    'fabricar': (('t', 0, 'triangle', 330, 330, 0.07, 0.6), ('r', 0.07, 'bandpass', 1800, 0.05, 0.5),
                 ('t', 0.12, 'triangle', 494, 494, 0.08, 0.6), ('t', 0.2, 'triangle', 659, 659, 0.18, 0.6)),
    'moneda': (('t', 0, 'square', 988, 988, 0.06, 0.3), ('t', 0.06, 'square', 1319, 1319, 0.24, 0.3)),
    'comer': (('r', 0, 'bandpass', 1100, 0.07, 0.8), ('r', 0.14, 'bandpass', 900, 0.07, 0.8),
              ('r', 0.28, 'bandpass', 1200, 0.09, 0.8)),
    'puerta': (('r', 0, 'lowpass', 700, 0.08, 0.9), ('t', 0, 'square', 95, 70, 0.12, 0.5),
               ('t', 0.09, 'triangle', 1650, 1600, 0.2, 0.16)),
    'atrapado': (('t', 0, 'sawtooth', 392, 370, 0.18, 0.4), ('t', 0.2, 'sawtooth', 330, 311, 0.18, 0.4),
                 ('t', 0.4, 'sawtooth', 262, 120, 0.6, 0.45), ('r', 0.42, 'lowpass', 300, 0.35, 0.9)),
    'victoria': (
        ('t', 0, 'square', 523, 523, 0.12, 0.3), ('t', 0.13, 'square', 659, 659, 0.12, 0.3),
        ('t', 0.26, 'square', 784, 784, 0.12, 0.3), ('t', 0.39, 'square', 1047, 1047, 0.5, 0.3),
        ('t', 0.39, 'triangle', 523, 523, 0.6, 0.6), ('t', 0.39, 'triangle', 330, 330, 0.6, 0.4)),
    'dormir': (('t', 0, 'sine', 440, 392, 0.3, 0.5), ('t', 0.3, 'sine', 330, 294, 0.3, 0.5),
               ('t', 0.6, 'sine', 262, 220, 0.7, 0.5)),
    'boton': (('t', 0, 'square', 440, 330, 0.035, 0.22),),
}
MUESTRAS_RUIDO = 6000
FRECUENCIA_RUIDO = 12000


class Sonido:
    def __init__(self, activo: bool):
        self.activo = activo
        self.audio = None
        self.salida = None
        self.ruido = None

    def desbloquear(self):
        """iOS solo deja sonar si el audio nace, o se reanuda, dentro de un toque."""
        if not self.activo:
            return
        if self.audio is None:
            self._crear()
        elif self.audio.state != 'running':
            self.audio.resume()

    def _crear(self):
        clase = getattr(js, 'AudioContext', None) or getattr(js, 'webkitAudioContext', None)
        if clase is None:
            self.activo = False
            return
        sesion = getattr(js.navigator, 'audioSession', None)
        if sesion:
            sesion.type = 'ambient'     # respeta el interruptor de silencio y no corta la música
        self.audio = clase.new()
        self.audio.resume()
        self.salida = self.audio.createGain()
        self.salida.gain.value = VOLUMEN
        self.salida.connect(self.audio.destination)
        self.ruido = self.audio.createBuffer(1, MUESTRAS_RUIDO, FRECUENCIA_RUIDO)
        muestras = self.ruido.getChannelData(0)
        azar = 12345
        for i in range(MUESTRAS_RUIDO):
            azar = (azar * 1103 + 12345) % 65536
            muestras[i] = azar / 32768 - 1

    def cambiar(self, activo: bool):
        self.activo = activo
        if activo:
            self.desbloquear()

    def dormir(self):
        """Suelta el audio mientras la app está oculta."""
        if self.audio and self.audio.state == 'running':
            self.audio.suspend()

    def tocar(self, nombre: str):
        if not self.activo or self.audio is None or self.audio.state != 'running':
            return
        ahora = self.audio.currentTime + 0.01
        for golpe in SONIDOS.get(nombre, ()):
            if golpe[0] == 't':
                self._tono(ahora + golpe[1], golpe[2], golpe[3], golpe[4], golpe[5], golpe[6])
            else:
                self._golpe_de_ruido(ahora + golpe[1], golpe[2], golpe[3], golpe[4], golpe[5])

    def _volumen(self, inicio: float, duracion: float, volumen: float):
        nodo = self.audio.createGain()
        nodo.gain.setValueAtTime(volumen, inicio)
        nodo.gain.exponentialRampToValueAtTime(0.001, inicio + duracion)
        nodo.connect(self.salida)
        return nodo

    def _tono(self, inicio, forma, desde, hasta, duracion, volumen):
        fuente = self.audio.createOscillator()
        fuente.type = forma
        fuente.frequency.setValueAtTime(desde, inicio)
        fuente.frequency.exponentialRampToValueAtTime(hasta, inicio + duracion)
        fuente.connect(self._volumen(inicio, duracion, volumen))
        fuente.start(inicio)
        fuente.stop(inicio + duracion + 0.02)

    def _golpe_de_ruido(self, inicio, filtro, frecuencia, duracion, volumen):
        fuente = self.audio.createBufferSource()
        fuente.buffer = self.ruido
        fuente.loop = True
        paso = self.audio.createBiquadFilter()
        paso.type = filtro
        paso.frequency.value = frecuencia
        fuente.connect(paso)
        paso.connect(self._volumen(inicio, duracion, volumen))
        fuente.start(inicio)
        fuente.stop(inicio + duracion + 0.02)
