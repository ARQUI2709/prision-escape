"""Lo que se ve encima del mundo mientras se juega: boleta del horario, medidores, botones y avisos."""
from juego.datos.horario import HORARIO
from juego.ui.iconos import ICONOS, icono3d_html
from juego.ui.navegador import escapar, por_id

ALERTA = 75             # desde aquí la sospecha late
MEDIA = 40
POCA_ENERGIA = 10
AVISOS_A_LA_VEZ = 3
DURACION_AVISO = 2600   # ms
MS_POR_LETRA = 28       # los avisos largos duran más

SELLOS = {
    'prohibido': ('mal', 'Prohibido'), 'ajena': ('mal', 'Celda ajena'), 'noche': ('mal', 'A tu celda'),
    'fuera': ('mal', 'No es aquí'), 'gracia': ('ojo', 'Ve llegando'), 'ok': ('bien', 'Donde toca'),
    'libre': ('bien', 'Sin afán'), 'tunel': ('ojo', 'Bajo tierra'),
    'calabozo': ('mal', 'Calabozo'), 'fugado': ('bien', 'Ya saliste'),
}
ZONAS_DE = {actividad: zonas for _, actividad, _, zonas, _ in HORARIO}

HTML = f'''
<div id="alarma"></div>
<div id="mando" aria-hidden="true"><i></i></div>
<div id="hud" hidden>
  <div class="boleta">
    <p class="boleta-cabeza"><b id="h-hora"></b><span id="h-dia"></span></p>
    <div class="boleta-cuerpo">
      <p class="boleta-actividad"><b id="h-actividad"></b><span id="h-sello" class="sello"></span></p>
      <p id="h-objetivo"></p>
    </div>
    <div class="plazo"><i id="h-plazo"></i></div>
  </div>
  <div class="hud-botones">
    <button type="button" data-juego="plan" aria-label="Plan de fuga y mapa">{ICONOS['mapa']}</button>
    <button type="button" data-juego="pausa" aria-label="Pausa">{ICONOS['pausa']}</button>
  </div>
  <div class="medidores">
    <div class="medidor" id="h-sospecha">{ICONOS['ojo']}<div class="barra"><i></i><span>Sospecha</span><b></b></div></div>
    <div class="medidor" id="h-energia">{ICONOS['rayo']}<div class="barra"><i></i><span>Energía</span><b></b></div></div>
    <p class="pesos" aria-label="Pesos">{icono3d_html('moneda', 26)}<b id="h-pesos"></b></p>
  </div>
  <div class="mandos">
    <div class="secundarios">
      <button type="button" class="accion" data-juego="accion" data-i="2" hidden><span></span><small></small></button>
      <button type="button" class="accion" data-juego="accion" data-i="1" hidden><span></span><small></small></button>
    </div>
    <button type="button" class="abrir-bolso" data-juego="bolso" aria-label="Bolso y fabricación">
      {ICONOS['bolso']}<b id="h-bolso"></b></button>
    <button type="button" class="accion principal" data-juego="accion" data-i="0" hidden><span></span><small></small></button>
  </div>
</div>
<div id="panel"></div>
<div id="avisos" role="status"></div>
'''


class Texto:
    """Nodo cuyo contenido solo se toca cuando cambia el valor."""

    def __init__(self, nodo):
        self.nodo = nodo
        self.valor = ''

    def poner(self, valor: str):
        if valor != self.valor:
            self.valor = valor
            self.nodo.textContent = valor


class Clase:
    """Atributo class de un nodo, escrito solo cuando cambia."""

    def __init__(self, nodo):
        self.nodo = nodo
        self.valor = str(nodo.className)

    def poner(self, valor: str):
        if valor != self.valor:
            self.valor = valor
            self.nodo.className = valor


class Barra:
    """Barra que se llena escalando su interior (no obliga a recalcular la página)."""

    def __init__(self, nodo):
        self.estilo = nodo.style
        self.valor = -1

    def poner(self, parte: float):
        paso = int(max(0.0, min(1.0, parte)) * 200)
        if paso != self.valor:
            self.valor = paso
            self.estilo.transform = 'scaleX(%s)' % (paso / 200)


class Medidor:
    def __init__(self, nodo):
        self.clase = Clase(nodo)
        self.numero = Texto(nodo.querySelector('b'))
        self.barra = Barra(nodo.querySelector('i'))

    def poner(self, valor: float, tono: str):
        self.numero.poner(str(int(valor + 0.5)))
        self.barra.poner(valor / 100)
        self.clase.poner('medidor ' + tono)


class BotonAccion:
    def __init__(self, nodo, base: str):
        self.nodo = nodo
        self.base = base
        self.clase = Clase(nodo)
        self.texto = Texto(nodo.querySelector('span'))
        self.nota = Texto(nodo.querySelector('small'))
        self.visible = False

    def poner(self, accion):
        """`accion` es un dict de Partida.acciones() o None para esconder el botón."""
        if (accion is not None) != self.visible:
            self.visible = accion is not None
            self.nodo.hidden = not self.visible
        if accion is None:
            return
        self.texto.poner(accion['texto'])
        self.nota.poner(accion['bloqueo'])
        tono = ' bloqueada' if accion['bloqueo'] else ' ilegal' if accion['ilegal'] else ''
        self.clase.poner(self.base + tono)


class Hud:
    def __init__(self):
        self.nodo = por_id('hud')
        self.visible = False
        self.hora = Texto(por_id('h-hora'))
        self.dia = Texto(por_id('h-dia'))
        self.pesos = Texto(por_id('h-pesos'))
        self.actividad = Texto(por_id('h-actividad'))
        self.sello = Texto(por_id('h-sello'))
        self.clase_sello = Clase(por_id('h-sello'))
        self.clase_hud = Clase(por_id('hud'))
        self.objetivo = Texto(por_id('h-objetivo'))
        self.plazo = Barra(por_id('h-plazo'))
        self.sospecha = Medidor(por_id('h-sospecha'))
        self.energia = Medidor(por_id('h-energia'))
        self.bolso = Texto(por_id('h-bolso'))
        self.alarma = Clase(por_id('alarma'))
        botones = self.nodo.querySelectorAll('.accion')
        self.botones = [None, None, None]
        for n in range(botones.length):
            boton = botones[n]
            self.botones[int(boton.dataset.i)] = BotonAccion(boton, str(boton.className))

    def mostrar(self, visible: bool):
        if visible != self.visible:
            self.visible = visible
            self.nodo.hidden = not visible
        if not visible:
            self.alarma.poner('')

    def actualizar(self, p, objetivo):
        self.hora.poner(p.hora_texto())
        self.dia.poner('Día %d' % p.dia)
        self.pesos.poner('$%d' % p.pesos)
        self.actividad.poner(p.actividad_nombre)
        self.objetivo.poner(objetivo['texto'] if objetivo else '')
        self.plazo.poner(p.actividad_restante)
        tono, texto = SELLOS[estado_del_sello(p)]
        self.sello.poner(texto)
        self.clase_sello.poner('sello ' + tono)
        self.bolso.poner('%d/%d' % (len(p.bolso.casillas), p.bolso.capacidad))
        self.clase_hud.poner('' if p.estado == 'jugando' else 'mirando')
        self._medir(p)

    def _medir(self, p):
        if p.persecucion or p.sospecha >= ALERTA:
            tono = 'alta'
        else:
            tono = 'media' if p.sospecha >= MEDIA else 'baja'
        if p.visto and p.situacion != 'ok':
            tono += ' visto'
        self.sospecha.poner(p.sospecha, tono)
        self.energia.poner(p.energia, 'poca' if p.energia < POCA_ENERGIA else 'energia')
        self.alarma.poner('persecucion' if p.persecucion else 'cerca' if p.sospecha >= ALERTA else '')

    def poner_acciones(self, acciones: list):
        for n in range(3):
            self.botones[n].poner(acciones[n] if n < len(acciones) else None)

    def margenes(self) -> tuple:
        """Cuánto tapa el HUD arriba, a la derecha, abajo y a la izquierda, en píxeles CSS."""
        ancho, alto = self.nodo.clientWidth, self.nodo.clientHeight
        boleta = self.nodo.querySelector('.boleta').getBoundingClientRect()
        medidores = self.nodo.querySelector('.medidores').getBoundingClientRect()
        mandos = self.nodo.querySelector('.mandos').getBoundingClientRect()
        vertical = alto >= ancho
        arriba = max(boleta.bottom, medidores.bottom) if vertical else 12
        derecha = 12 if vertical else ancho - mandos.left
        abajo = alto - mandos.bottom + 76 if vertical else 24
        izquierda = 12 if vertical else boleta.left
        return (arriba, derecha, abajo, izquierda)


def estado_del_sello(p) -> str:
    if p.estado != 'jugando':
        return 'calabozo' if p.estado == 'calabozo' else 'fugado'
    if p.jugador.capa == 1:
        return 'tunel'
    if p.situacion != 'ok':
        return p.situacion
    zonas = ZONAS_DE.get(p.actividad, ())
    if not zonas:
        return 'libre'
    return 'ok' if p.zona in zonas else 'gracia'


class Avisos:
    """Mensajes flotantes que se van solos."""

    def __init__(self):
        self.nodo = por_id('avisos')
        self.vivos = []         # [vence, texto, nodo]

    def mostrar(self, texto: str, ahora: float, tono: str = ''):
        for aviso in self.vivos:
            if aviso[1] == texto:       # repetido: se alarga en vez de amontonarse
                aviso[0] = ahora + DURACION_AVISO
                return
        dibujo = icono3d_html('campana', 38) if tono == 'campana' else ''
        self.nodo.insertAdjacentHTML('beforeend', '<p class="aviso %s">%s<span>%s</span></p>' % (tono, dibujo, escapar(texto)))
        self.vivos.append([ahora + DURACION_AVISO + len(texto) * MS_POR_LETRA, texto, self.nodo.lastElementChild])
        if len(self.vivos) > AVISOS_A_LA_VEZ:
            self._quitar(0)

    def _quitar(self, n: int):
        self.vivos.pop(n)[2].remove()

    def actualizar(self, ahora: float):
        for n in range(len(self.vivos) - 1, -1, -1):
            if self.vivos[n][0] <= ahora:
                self._quitar(n)

    def vaciar(self):
        while self.vivos:
            self._quitar(0)
