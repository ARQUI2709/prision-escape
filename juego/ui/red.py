"""Sala del modo cooperativo: quién está, qué se mandan los teléfonos y qué pasa cuando alguien se cae.

La lógica no conoce el navegador: recibe un transporte que lleva y trae textos (TransporteNavegador, o uno falso
en las pruebas). Nada de lo que llega es de fiar: lo que no sirve se descarta en silencio.

Mensajes: listas JSON con el tipo primero. Los rápidos pueden perderse o desordenarse; los demás llegan todos y en orden.
  invitado → anfitrión   ['hola', versión, nombre, ficha, rostro]   ['p', pedido]   rápido: ['m', n, mx, my]
  anfitrión → invitado   ['hola', i, jugando]   ['sala', [[i, nombre, listo, rostro], …]]
                         ['c', n, foto completa]   rápido: ['f', n, foto ligera]
  los dos                ['s'] sigo aquí, si no hubo nada más que decir en un segundo

`rostro` son los números que eligió cada quien, o null si no ha hecho el suyo: entonces sale de la semilla de la partida.
`n` es un número que solo crece: con él se descarta lo que llega tarde. Las novedades de una foto ligera perdida no se
reponen aquí: juego/nucleo/fotos.py las repite en las siguientes.
"""
import json
from math import sqrt

from juego.nucleo.rostros import es_valido

JUGADORES = 4
LETRAS = 'BCDFGHJKMPRSTXYZ'     # sin vocales (no forman palabras) ni las que se confunden al dictarlas; son 16
PARECIDAS = {'V': 'B', 'N': 'M'}    # se oyen igual que una que sí está
LARGO_CODIGO = 4
LARGO_NOMBRE = 12
SIN_NOMBRE = 'Preso'

DT_MAXIMO = 0.25                # si la app estuvo dormida, ese tiempo no cuenta como silencio de los demás
MENSAJES_POR_CUADRO = 40
CADA_FOTO = 1 / 12
CADA_COMPLETA = 5.0
DESFASE = 0.028                 # entre invitados, para no armar varias fotos en el mismo cuadro
CADA_MANDO = 0.049              # 20 por segundo
CADA_RESPALDO = 0.5
CADA_LATIDO = 1.0
MANDO_VIEJO = 1.0               # sin mandos nuevos, el preso se queda quieto
TRAS_COMPLETA = 0.5             # las ligeras que siguen a una completa van detrás de ella, por el canal seguro
ESPERA_SALUDO = 8.0
ESPERA_LLAMADA = 40.0           # el transporte avisa antes; esto es por si no lo hace
SILENCIO_AVISO = 3.0            # el invitado muestra «reconectando»
SILENCIO_CORTE = 7.0            # y vuelve a llamar
SILENCIO_INVITADO = 8.0         # el anfitrión lo da por caído
RESERVA = 60.0                  # lo que se le guarda el puesto a un caído
REINTENTO = 1.5
INTENTOS_CODIGO = 6
LLAMADAS = 2                    # cuántas veces se busca una sala que no aparece

TEXTO_DE_INVITADO = 2000
LARGO_PEDIDO = 24
DATOS_PEDIDO = 3
PEDIDOS_POR_SEGUNDO = 20
PEDIDOS_EN_ESPERA = 40
FOTOS_EN_ESPERA = 6
NUMERO_MAXIMO = 1000000000
QUIETO = (0.0, 0.0)
COMPACTO = (',', ':')

MOTIVOS = {
    'navegador': 'Este navegador no deja conectar teléfonos entre sí. Prueba con Safari o Chrome al día.',
    'carga': 'No se pudo descargar lo que hace falta para jugar en línea. Revisa tu internet.',
    'servicio': 'El servicio que junta los teléfonos no contesta. Revisa tu internet y vuelve a intentar.',
    'ocupado': 'No encontramos un código libre. Intenta otra vez.',
    'no_existe': 'No hay ninguna sala con ese código. Revisa las letras y que quien la creó tenga el juego abierto.',
    'sin_camino': 'La sala existe, pero los teléfonos no logran conectarse. Prueben los dos en la misma wifi o con datos.',
    'mudo': 'La sala existe, pero nadie abre la reja. Pídele a quien la creó que deje el juego en pantalla.',
    'llena': 'No hay cupo: ya son cuatro, o la fuga ya terminó.',
    'version': 'Tienen versiones distintas del juego. Cierren y abran el juego con internet; si aparece «Hay una versión '
               'nueva», tóquenlo y vuelvan a intentar.',
    'otro': 'Entraste a esta sala desde otra pestaña, y ahí sigue tu puesto.',
    'fin': 'Quien creó la sala se fue y se llevó la partida.',
    'perdido': 'Se perdió la conexión con la sala y no volvió.',
}


# --- Lo que llega, revisado ---

def limpiar_codigo(texto) -> str:
    """Las letras útiles de lo que se escribió, en mayúsculas; máximo las del código."""
    letras = [PARECIDAS.get(letra, letra) for letra in str(texto).upper()]
    return ''.join([letra for letra in letras if letra in LETRAS])[:LARGO_CODIGO]


def codigo_al_azar(cifras: str) -> str:
    """Código a partir de cifras hexadecimales: hay una letra para cada una."""
    return ''.join([LETRAS[int(cifra, 16)] for cifra in cifras[:LARGO_CODIGO]])


def _se_puede_escribir(letra: str) -> bool:
    """Letras latinas, cifras, signos y emojis. Quedan fuera las invisibles y las que voltean el texto."""
    n = ord(letra)
    return 32 <= n <= 126 or 161 <= n <= 591 and n != 173 or 0x1F300 <= n <= 0x1FAFF


def limpiar_nombre(nombre) -> str:
    if not isinstance(nombre, str):
        return SIN_NOMBRE
    limpio = ''.join([letra for letra in nombre[:100] if _se_puede_escribir(letra)])
    return ' '.join(limpio.split())[:LARGO_NOMBRE].strip() or SIN_NOMBRE


def nombre_unico(nombre: str, otros: list) -> str:
    unico, n = nombre, 2
    while unico in otros:
        unico = '%s %d' % (nombre[:LARGO_NOMBRE - 2].strip(), n)
        n += 1
    return unico


def limpiar_rostro(rostro):
    """None si no sirve: esa persona sale con uno al azar."""
    return rostro if es_valido(rostro) else None


def leer_mensaje(texto: str):
    """La lista que trae el mensaje, con un texto de primero; None si no sirve."""
    try:
        mensaje = json.loads(texto)
    except Exception:       # según el motor: ValueError, TypeError por claves raras, RecursionError…
        return None
    bueno = isinstance(mensaje, list) and mensaje and isinstance(mensaje[0], str)
    return mensaje if bueno else None


def es_entero(dato, minimo: int, maximo: int) -> bool:
    return isinstance(dato, int) and not isinstance(dato, bool) and minimo <= dato <= maximo


def _es_dato_simple(dato) -> bool:
    if isinstance(dato, str):
        return len(dato) <= LARGO_PEDIDO
    return isinstance(dato, bool) or isinstance(dato, (int, float)) and -NUMERO_MAXIMO <= dato <= NUMERO_MAXIMO


def es_pedido(pedido) -> bool:
    """Forma correcta: ['nombre', dato, …]. Si el pedido tiene sentido lo decide Partida.ejecutar."""
    if not isinstance(pedido, list) or not 1 <= len(pedido) <= 1 + DATOS_PEDIDO:
        return False
    return isinstance(pedido[0], str) and all([_es_dato_simple(dato) for dato in pedido])


def _leer_vector(mx: int, my: int) -> tuple:
    largo = sqrt(mx * mx + my * my)
    escala = 100 if largo <= 100 else largo
    return (mx / escala, my / escala)


# --- Anfitrión ---

class _Puesto:
    """Lo que el anfitrión sabe de cada jugador."""

    def __init__(self, i: int, nombre: str, ficha: str = '', rostro=None):
        self.i = i
        self.rostro = rostro
        self.nombre = nombre
        self.ficha = ficha          # secreto con el que recupera el puesto
        self.conexion = 0           # 0: caído
        self.caido_en = 0.0
        self.foto_n = 0             # sigue de largo entre partidas
        self.pedidos = []
        self.sentar(0, 0.0)

    def sentar(self, conexion: int, ahora: float):
        self.conexion = conexion
        self.oido = self.dicho = ahora
        self.mando = QUIETO
        self.mando_n = -1
        self.mando_en = ahora
        self.pedidos_desde = ahora
        self.pedidos_cuantos = 0
        self.pedir_completa(ahora)

    def pedir_completa(self, ahora: float):
        self.foto_en = ahora + self.i * DESFASE
        self.completa_en = ahora
        self.seguro_hasta = 0.0


class _Anfitrion:
    def __init__(self, sala, nombre: str, rostro):
        self.sala = sala
        self.puestos = [_Puesto(0, nombre, '', rostro)]
        self.nuevas = {}            # conexiones que todavía no saludan: cuándo llegaron
        self.intentos = 0
        self.total = 1              # jugadores que ha tenido la partida, para el largo de mandos()

    def arrancar(self):
        self.intentos += 1
        transporte = self.sala.transporte
        self.sala.codigo = codigo_al_azar(transporte.azar())
        transporte.abrir(self.sala.codigo)

    # Lo que llega

    def al_suceso(self, conexion: int, suceso: str, dato: str):
        if suceso == 'abierta':
            self._publicar()
            self.sala.cambiar('esperando')
        elif suceso == 'senal':
            self.sala.buscable = dato == 'si'
            self.sala.revision += 1
        elif suceso == 'entro':
            self.nuevas[conexion] = self.sala.reloj
        elif suceso == 'salio':
            self._al_salir(conexion, dato)
        elif suceso == 'falla':
            if dato == 'ocupado' and self.intentos < INTENTOS_CODIGO:
                self.arrancar()
            else:
                self.sala.caer(dato)

    def al_mensaje(self, conexion: int, texto: str):
        if len(texto) > TEXTO_DE_INVITADO:
            return
        mensaje = leer_mensaje(texto)
        if mensaje is None:
            return
        tipo = mensaje[0]
        puesto = self._puesto_de(conexion)
        if puesto is None:
            if tipo == 'hola' and conexion in self.nuevas:
                self._saludar(conexion, mensaje)
            return
        puesto.oido = self.sala.reloj
        if tipo == 'm':
            self._leer_mando(puesto, mensaje)
        elif tipo == 'p':
            self._leer_pedido(puesto, mensaje)

    def _leer_mando(self, puesto, mensaje: list):
        if len(mensaje) != 4:
            return
        _, n, mx, my = mensaje
        bueno = es_entero(n, 0, NUMERO_MAXIMO) and es_entero(mx, -100, 100) and es_entero(my, -100, 100)
        if bueno and n > puesto.mando_n:
            puesto.mando_n = n
            puesto.mando_en = self.sala.reloj
            puesto.mando = _leer_vector(mx, my)

    def _leer_pedido(self, puesto, mensaje: list):
        ahora = self.sala.reloj
        if ahora - puesto.pedidos_desde >= 1:
            puesto.pedidos_desde = ahora
            puesto.pedidos_cuantos = 0
        puesto.pedidos_cuantos += 1
        sobra = puesto.pedidos_cuantos > PEDIDOS_POR_SEGUNDO or len(puesto.pedidos) >= PEDIDOS_EN_ESPERA
        if self.sala.jugando and not sobra and len(mensaje) == 2 and es_pedido(mensaje[1]):
            puesto.pedidos.append(mensaje[1])

    # Entrar y salir

    def _saludar(self, conexion: int, mensaje: list):
        del self.nuevas[conexion]
        bueno = len(mensaje) == 5 and all([isinstance(dato, str) for dato in mensaje[:4]]) and 8 <= len(mensaje[3]) <= 64
        if not bueno or mensaje[1] != self.sala.transporte.version():
            self.sala.transporte.sacar(conexion, 'version')
            return
        puesto = self._recuperar_puesto(mensaje[3]) or self._dar_puesto(mensaje[2], mensaje[3])
        if puesto is None:
            self.sala.transporte.sacar(conexion, 'llena')
            return
        puesto.rostro = limpiar_rostro(mensaje[4])
        puesto.sentar(conexion, self.sala.reloj)
        self._recibir(puesto)
        self._publicar()

    def _recuperar_puesto(self, ficha: str):
        for puesto in self.puestos[1:]:
            if puesto.ficha == ficha:
                if puesto.conexion:         # el mismo teléfono entró otra vez sin que se notara la caída
                    self.sala.transporte.sacar(puesto.conexion, 'otro')
                return puesto
        return None

    def _dar_puesto(self, nombre: str, ficha: str):
        if len(self.puestos) >= JUGADORES:
            return None
        nombre = nombre_unico(limpiar_nombre(nombre), [puesto.nombre for puesto in self.puestos])
        if self.sala.jugando and self.sala.al_entrar:
            i = self.sala.al_entrar(nombre)
        else:
            ocupados = [puesto.i for puesto in self.puestos]
            i = [n for n in range(JUGADORES) if n not in ocupados][0]
        if i < 0:
            return None
        puesto = _Puesto(i, nombre, ficha)
        self.puestos.append(puesto)
        self.total = max(self.total, i + 1)
        return puesto

    def _recibir(self, puesto):
        self._decir(puesto, ['hola', puesto.i, self.sala.jugando])

    def _al_salir(self, conexion: int, motivo: str):
        self.nuevas.pop(conexion, None)
        puesto = self._puesto_de(conexion)
        if puesto is None:
            return
        if motivo == 'corte':
            self._reservar(puesto)
        else:
            self._retirar(puesto)

    def _reservar(self, puesto):
        """Se cayó: queda quieto y se le guarda el puesto un rato."""
        puesto.sentar(0, self.sala.reloj)
        puesto.caido_en = self.sala.reloj
        self._publicar()

    def _retirar(self, puesto):
        self.puestos.remove(puesto)
        if self.sala.jugando and self.sala.al_salir:
            self.sala.al_salir(puesto.i)
        self._publicar()

    def _publicar(self):
        """Cuenta a todos quién está."""
        lista = sorted([[p.i, p.nombre, p.i == 0 or p.conexion > 0, p.rostro] for p in self.puestos], key=lambda uno: uno[0])
        self.sala.poner_jugadores(lista)
        for puesto in self.puestos[1:]:
            self._decir(puesto, ['sala', lista])

    def cuidar(self):
        ahora = self.sala.reloj
        for conexion in [c for c in self.nuevas if ahora - self.nuevas[c] > ESPERA_SALUDO]:
            del self.nuevas[conexion]
            self.sala.transporte.sacar(conexion, 'corte')
        for puesto in self.puestos[1:]:
            if not puesto.conexion:
                if ahora - puesto.caido_en > RESERVA:
                    self._retirar(puesto)
            elif ahora - puesto.oido > SILENCIO_INVITADO:
                self.sala.transporte.sacar(puesto.conexion, 'corte')
                self._reservar(puesto)
            elif ahora - puesto.dicho > CADA_LATIDO:
                self._decir(puesto, ['s'])

    # Partida

    def cambiar_fase(self, jugando: bool):
        """Empieza la partida o vuelve a la sala de espera. Al empezar, los índices quedan seguidos."""
        self.sala.jugando = jugando
        if jugando:
            self.puestos.sort(key=lambda puesto: puesto.i)
            for i, puesto in enumerate(self.puestos):
                puesto.i = i
            self.total = len(self.puestos)
        for puesto in self.puestos[1:]:
            puesto.pedidos.clear()
            puesto.pedir_completa(self.sala.reloj)
            self._recibir(puesto)
        self._publicar()

    def mandos(self, mx: float, my: float) -> list:
        mandos = [QUIETO] * self.total
        mandos[0] = (mx, my)
        for puesto in self.puestos[1:]:
            if puesto.conexion and self.sala.reloj - puesto.mando_en < MANDO_VIEJO:
                mandos[puesto.i] = puesto.mando
        return mandos

    def tomar_pedidos(self) -> list:
        pedidos = []
        for puesto in self.puestos[1:]:
            if puesto.pedidos:
                pedidos += [(puesto.i, pedido) for pedido in puesto.pedidos]
                puesto.pedidos.clear()
        return pedidos

    def fotos_pendientes(self) -> list:
        ahora = self.sala.reloj
        pendientes = []
        for puesto in self.puestos[1:]:
            if not puesto.conexion or ahora < puesto.foto_en:
                continue
            puesto.foto_en = max(puesto.foto_en + CADA_FOTO, ahora)
            completa = ahora >= puesto.completa_en
            if completa:
                puesto.completa_en = ahora + CADA_COMPLETA
            pendientes.append((puesto.i, completa))
        return pendientes

    def enviar_foto(self, i: int, foto: dict, completa: bool) -> bool:
        puestos = [puesto for puesto in self.puestos[1:] if puesto.i == i and puesto.conexion]
        if not puestos:
            return False
        puesto = puestos[0]
        puesto.foto_n += 1
        if completa:
            puesto.seguro_hasta = self.sala.reloj + TRAS_COMPLETA
            return self._decir(puesto, ['c', puesto.foto_n, foto])
        # Por el canal rápido, una ligera podría adelantar a la completa, que pesa más, y volverla vieja.
        return self._decir(puesto, ['f', puesto.foto_n, foto], self.sala.reloj >= puesto.seguro_hasta)

    def _puesto_de(self, conexion: int):
        for puesto in self.puestos:
            if conexion and puesto.conexion == conexion:
                return puesto
        return None

    def _decir(self, puesto, mensaje: list, rapido: bool = False) -> bool:
        if not puesto.conexion:
            return False
        puesto.dicho = self.sala.reloj
        return self.sala.transporte.enviar(puesto.conexion, json.dumps(mensaje, separators=COMPACTO), rapido) is True


# --- Invitado ---

class _Invitado:
    def __init__(self, sala, nombre: str, rostro):
        self.sala = sala
        self.nombre = nombre
        self.rostro = rostro
        self.fase = 'pausa'         # 'llamando', 'saludando', 'dentro', 'pausa' (antes de volver a llamar)
        self.desde = 0.0            # cuándo empezó la fase; en 'pausa', cuándo termina
        self.conexion = 0
        self.llamadas = 0
        self.estuvo = False         # ya fue recibido alguna vez
        self.caido_en = -1.0        # desde cuándo no se oye al anfitrión; -1 si todo va bien
        self.oido = self.dicho = 0.0
        self.mando = (0, 0)
        self.mando_n = 0
        self.mando_en = 0.0
        self.repetir = 0
        self.fotos = []             # [(tipo, foto)]
        self.foto_n = -1
        self.falta_completa = True

    def arrancar(self):
        self.llamadas += 1
        self.conexion = 0
        self._pasar_a('llamando')
        self.sala.transporte.unirse(self.sala.codigo)

    def _pasar_a(self, fase: str, espera: float = 0.0):
        self.fase = fase
        self.desde = self.sala.reloj + espera

    # Lo que llega

    def al_suceso(self, conexion: int, suceso: str, dato: str):
        if suceso == 'entro':
            self.conexion = conexion
            self.foto_n = -1
            self._pasar_a('saludando')
            transporte = self.sala.transporte
            self._decir(['hola', transporte.version(), self.nombre, transporte.ficha(), self.rostro])
        elif suceso == 'falla':
            self._no_se_pudo(dato)
        elif suceso == 'salio' and conexion == self.conexion:
            if dato == 'corte':
                self._perder_enlace()
            else:
                self.sala.caer(dato if dato in MOTIVOS else 'fin')

    def al_mensaje(self, conexion: int, texto: str):
        if conexion != self.conexion:
            return
        mensaje = leer_mensaje(texto)
        if mensaje is None:
            return
        tipo = mensaje[0]
        if tipo == 'hola':
            self._leer_bienvenida(mensaje)
        if self.fase != 'dentro':
            return
        self.oido = self.sala.reloj
        if self.caido_en >= 0:
            self._volver()
        if tipo == 'sala' and len(mensaje) == 2:
            self._leer_lista(mensaje[1])
        elif tipo in ('f', 'c') and len(mensaje) == 3 and es_entero(mensaje[1], 0, NUMERO_MAXIMO):
            self._leer_foto(tipo == 'c', mensaje[1], mensaje[2])

    def _leer_bienvenida(self, mensaje: list):
        """Llega al entrar, al empezar la partida y al volver a la sala de espera."""
        if len(mensaje) != 3 or not es_entero(mensaje[1], 1, 63) or not isinstance(mensaje[2], bool):
            return
        self.sala.yo = mensaje[1]
        self.sala.jugando = mensaje[2]
        self.estuvo = True
        self.fotos = []
        self.falta_completa = True
        self._pasar_a('dentro')
        self._volver()

    def _leer_lista(self, lista):
        if not isinstance(lista, list) or not 1 <= len(lista) <= JUGADORES:
            return
        for uno in lista:
            if not (isinstance(uno, list) and len(uno) == 4 and es_entero(uno[0], 0, 63)
                    and isinstance(uno[1], str) and isinstance(uno[2], bool)):
                return
        self.sala.poner_jugadores([[i, limpiar_nombre(nombre), listo, limpiar_rostro(rostro)] for i, nombre, listo, rostro in lista])

    def _leer_foto(self, completa: bool, n: int, foto):
        if n <= self.foto_n or not isinstance(foto, dict) or (self.falta_completa and not completa):
            return
        self.foto_n = n
        tipo = 'nueva' if self.falta_completa else 'completa' if completa else 'ligera'
        self.falta_completa = False
        if len(self.fotos) >= FOTOS_EN_ESPERA:
            self.fotos.pop(1)
        self.fotos.append((tipo, foto))

    # Caídas

    def _no_se_pudo(self, motivo: str):
        """La llamada no llegó a nada."""
        if self.estuvo:
            self._pasar_a('pausa', REINTENTO)
        elif motivo == 'no_existe' and self.llamadas < LLAMADAS:
            self.arrancar()
        else:
            self.sala.caer(motivo)

    def _perder_enlace(self):
        if not self.estuvo:
            self.sala.caer('sin_camino')
            return
        self._notar_silencio(self.sala.reloj)
        self._pasar_a('pausa', REINTENTO / 3)

    def _notar_silencio(self, desde: float):
        if self.caido_en < 0:
            self.caido_en = desde
            self.sala.cambiar('reconectando')

    def _volver(self):
        self.caido_en = -1.0
        self.sala.cambiar('conectada' if self.sala.jugando else 'esperando')

    def cuidar(self):
        ahora = self.sala.reloj
        lleva = ahora - self.desde
        if self.caido_en >= 0 and ahora - self.caido_en > RESERVA:
            self.sala.caer('perdido')
        elif self.fase == 'pausa':
            if lleva >= 0:
                self.arrancar()
        elif self.fase == 'dentro':
            self._cuidar_silencio(ahora)
        elif lleva > (ESPERA_SALUDO if self.fase == 'saludando' else ESPERA_LLAMADA):
            self.sala.transporte.cerrar('corte')
            self._no_se_pudo('mudo' if self.fase == 'saludando' else 'sin_camino')

    def _cuidar_silencio(self, ahora: float):
        silencio = ahora - self.oido
        if silencio > SILENCIO_CORTE:
            self._perder_enlace()
        elif silencio > SILENCIO_AVISO:
            self._notar_silencio(self.oido)
        if ahora - self.dicho > CADA_LATIDO:
            self._decir(['s'])

    # Partida

    def tomar_fotos(self) -> list:
        fotos = self.fotos
        if fotos:
            self.fotos = []
        return fotos

    def enviar_mando(self, mx: float, my: float):
        espera = self.sala.reloj - self.mando_en
        if self.fase != 'dentro' or espera < CADA_MANDO:
            return
        mando = (round(max(-1, min(1, mx)) * 100), round(max(-1, min(1, my)) * 100))
        if mando != self.mando:
            self.repetir = 1            # se manda dos veces: si se pierde el de soltar, seguiría caminando
        elif self.repetir:
            self.repetir -= 1
        elif espera < CADA_RESPALDO:
            return
        self.mando = mando
        self.mando_en = self.sala.reloj
        self.mando_n += 1
        self._decir(['m', self.mando_n, mando[0], mando[1]], True)

    def enviar_pedido(self, pedido) -> bool:
        return self.fase == 'dentro' and self._decir(['p', list(pedido)])

    def _decir(self, mensaje: list, rapido: bool = False) -> bool:
        self.dicho = self.sala.reloj
        return self.sala.transporte.enviar(self.conexion, json.dumps(mensaje, separators=COMPACTO), rapido) is True


# --- Lo que usa la interfaz ---

class Sala:
    """Estados:
    cerrada        no hay sala
    creando        pidiendo un código (anfitrión)
    uniendo        buscando la sala (invitado)
    esperando      dentro de la sala, antes de empezar
    conectada      partida en curso
    reconectando   el invitado dejó de oír al anfitrión y lo está llamando; conserva su puesto
    caida          se acabó: `causa` es una clave de MOTIVOS y `motivo` el texto para mostrar
    """

    def __init__(self, transporte):
        self.transporte = transporte
        self.al_entrar = None       # Partida.sumar_jugador: (nombre) -> índice o -1. Alguien entra con la partida andando
        self.al_salir = None        # Partida.retirar_jugador: (índice)
        self.revision = 0           # cambia cuando hay algo nuevo que mostrar
        self.reloj = 0.0
        self._vaciar()

    def _vaciar(self):
        self.estado = 'cerrada'
        self.causa = ''
        self.codigo = ''
        self.es_anfitrion = False
        self.yo = 0
        self.jugando = False
        self.buscable = True        # False: quien quiera entrar no puede encontrar la sala por ahora
        self.jugadores = []         # [{'i', 'nombre', 'listo', 'rostro'}]; `listo` es False mientras está caído
        self._avisos = []
        self._rol = None
        self._por_arrancar = False

    # --- Abrir y cerrar ---

    def crear(self, nombre: str, rostro=None):
        self.salir()
        self.es_anfitrion = True
        self._preparar(_Anfitrion(self, limpiar_nombre(nombre), rostro), 'creando')

    def unirse(self, codigo: str, nombre: str, rostro=None) -> bool:
        """False si al código le faltan letras."""
        self.salir()
        codigo = limpiar_codigo(codigo)
        if len(codigo) < LARGO_CODIGO:
            return False
        self.codigo = codigo
        self._preparar(_Invitado(self, limpiar_nombre(nombre), rostro), 'uniendo')
        return True

    def _preparar(self, rol, estado: str):
        self._rol = rol
        self._por_arrancar = True
        self.cambiar(estado)

    def salir(self):
        """Se despide y deja todo como al principio. Si es el anfitrión, se acaba la sala para todos."""
        if self._rol:
            self.transporte.cerrar('fin' if self.es_anfitrion else 'adios')
        self._vaciar()
        self.revision += 1

    def caer(self, causa: str):
        self.salir()
        self.causa = causa if causa in MOTIVOS else 'perdido'
        self.cambiar('caida')

    @property
    def motivo(self) -> str:
        return MOTIVOS.get(self.causa, '')

    def cambiar(self, estado: str):
        if estado != self.estado:
            self.estado = estado
            self.revision += 1

    # --- Cada cuadro ---

    def actualizar(self, dt: float):
        """Lee lo que llegó y atiende silencios, reintentos y puestos guardados. Va en cada cuadro, haya o no partida."""
        if self._rol is None:
            return
        self.reloj += max(0.0, min(dt, DT_MAXIMO))
        if self._por_arrancar:
            self._arrancar()
            return
        self._leer()
        if self._rol:
            self._rol.cuidar()

    def _arrancar(self):
        listo = self.transporte.preparar()
        if listo == 'falla':
            self.caer('carga')
        elif listo == 'lista':
            self._por_arrancar = False
            self._rol.arrancar()

    def _leer(self):
        rol = self._rol
        for _ in range(MENSAJES_POR_CUADRO):
            linea = self.transporte.leer()
            if not linea or self._rol is not rol:
                return
            corte = linea.find(' ')
            conexion, cuerpo = int(linea[1:corte]), linea[corte + 1:]
            if linea[0] == 'm':
                rol.al_mensaje(conexion, cuerpo)
            else:
                suceso, _, dato = cuerpo.partition(' ')
                rol.al_suceso(conexion, suceso, dato)

    def poner_jugadores(self, lista: list):
        """Recibe [[i, nombre, listo, rostro], …]. Los nombres no se repiten dentro de la sala."""
        antes = {jugador['nombre']: jugador['listo'] for jugador in self.jugadores}
        self.jugadores = [{'i': i, 'nombre': nombre, 'listo': listo, 'rostro': rostro} for i, nombre, listo, rostro in lista]
        self.revision += 1
        if antes:
            self._avisar_cambios(antes)

    def _avisar_cambios(self, antes: dict):
        """Con la partida en curso, de quién entra o se va avisa la partida; de las caídas, solo la sala sabe."""
        for jugador in self.jugadores:
            nombre, listo = jugador['nombre'], jugador['listo']
            estaba = antes.pop(nombre, None)
            if jugador['i'] == self.yo or estaba is listo:
                continue
            if estaba is not None:
                self._avisos.append(nombre + (' volvió' if listo else ' se cayó. Le guardamos el puesto'))
            elif not self.jugando:
                self._avisos.append(nombre + ' entró a la sala')
        if not self.jugando:
            self._avisos += [nombre + ' se fue' for nombre in antes]

    def tomar_avisos(self) -> list:
        """Textos cortos para mostrar. Llevan nombres que escribieron otros: se muestran con escapar."""
        avisos = self._avisos
        if avisos:
            self._avisos = []
        return avisos

    # --- Partida: anfitrión ---

    @property
    def puede_empezar(self) -> bool:
        return self.es_anfitrion and self.estado == 'esperando' and len(self.jugadores) > 1

    def empezar(self) -> list:
        """Arranca para todos. Devuelve los nombres en el orden de sus índices, para Partida.nueva; [] si no se puede."""
        if not self.puede_empezar:
            return []
        self._rol.cambiar_fase(True)
        self.cambiar('conectada')
        return [jugador['nombre'] for jugador in self.jugadores]

    def volver_a_esperar(self):
        """Terminó la partida: todos regresan a la sala de espera, para jugar otra."""
        if self.es_anfitrion and self.jugando:
            self._rol.cambiar_fase(False)
            self.cambiar('esperando')

    def mandos(self, mx: float, my: float) -> list:
        """Para Partida.actualizar_todos: el del anfitrión, que se pasa aquí, y el último de cada invitado."""
        return self._rol.mandos(mx, my) if self.es_anfitrion else [(mx, my)]

    def tomar_pedidos(self) -> list:
        """[(i, pedido), …] para Partida.ejecutar. Vienen con la forma correcta, pero sin confirmar que se puedan hacer."""
        return self._rol.tomar_pedidos() if self.es_anfitrion else []

    def fotos_pendientes(self) -> list:
        """[(i, completa), …]: a quién le toca foto en este cuadro. Preguntar cuenta como hecho."""
        return self._rol.fotos_pendientes() if self.es_anfitrion and self.jugando else []

    def enviar_foto(self, i: int, foto: dict, completa: bool) -> bool:
        return self.es_anfitrion and self._rol.enviar_foto(i, foto, completa)

    # --- Partida: invitado ---

    def tomar_fotos(self) -> list:
        """[(tipo, foto), …] en orden. 'nueva' abre cada partida o reconexión: con ella se crea PartidaRemota.
        A esa misma se le aplican después las 'completa' y las 'ligera'."""
        return [] if self.es_anfitrion or not self._rol else self._rol.tomar_fotos()

    def enviar_mando(self, mx: float, my: float):
        """Se puede llamar en cada cuadro: manda solo lo necesario."""
        if self._rol and not self.es_anfitrion:
            self._rol.enviar_mando(mx, my)

    def enviar_pedidos(self, pedidos: list):
        if self._rol and not self.es_anfitrion:
            for pedido in pedidos:
                self._rol.enviar_pedido(pedido)


# --- Transporte del navegador ---

IMPORTAR = '''
globalThis.fallaRed = false;
import(new URL(ruta, document.baseURI).href).catch((error) => { console.warn(error); globalThis.fallaRed = true; });
'''
FUNCIONES = ('abrir', 'unirse', 'enviar', 'leer', 'sacar', 'cerrar', 'version', 'azar', 'ficha', 'compartir', 'copiar')


class TransporteNavegador:
    """Las funciones de globalThis.red (pwa/red.js). No descarga nada hasta la primera llamada a preparar()."""

    def __init__(self):
        self.js = None
        self.lista = False
        self.intentos = 0

    def preparar(self) -> str:
        """'cargando', 'lista' o 'falla'. Tras una falla, la siguiente llamada vuelve a intentar."""
        if self.lista:
            return 'lista'
        if self.js is None:
            import js
            self.js = js
            self.intentos += 1      # el navegador recuerda la dirección que falló: se pide con otra
            js.Function.new('ruta', IMPORTAR)('pwa/red.js?intento=%d' % self.intentos)
            return 'cargando'
        red = getattr(self.js, 'red', None)
        if red is not None:
            for nombre in FUNCIONES:
                setattr(self, nombre, getattr(red, nombre))
            self.lista = True
            return 'lista'
        if self.js.fallaRed is True:
            self.js = None
            return 'falla'
        return 'cargando'

    def cerrar(self, _motivo):
        """Todavía no se ha cargado nada: no hay de qué despedirse."""
