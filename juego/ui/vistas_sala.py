"""Paneles para jugar en línea: aviso de privacidad, crear o entrar, sala de espera, reconexión y caída.

Los botones llevan data-accion="sala:<orden>". Qué panel toca y qué hace cada orden está en PasosSala.
"""
from juego.ui.iconos import ICONOS
from juego.ui.navegador import escapar, por_id, ventana
from juego.ui.red import JUGADORES, LARGO_CODIGO, LARGO_NOMBRE, limpiar_codigo
from juego.ui.vistas import CAMPO, _boton, _hoja

MARCA_ENLACE = '#sala='         # va después de #: el navegador no se lo manda a ningún servidor


def _alerta(texto: str) -> str:
    return f'<p class="alerta" role="alert">{escapar(texto)}</p>' if texto else ''


def aviso() -> str:
    cuerpo = ('<div class="columna letra-menuda"><p>Para encontrarse, los teléfonos usan <b>PeerJS</b>, un servicio público '
              'y gratuito. Ese servicio y los demás jugadores pueden ver tu <b>dirección IP</b>.</p>'
              '<ul><li>Si los teléfonos no logran conectarse directo, la partida pasa cifrada por los servidores de PeerJS.</li>'
              '<li>Tu apodo y tu rostro solo los ven los de la sala. Se guardan en tu teléfono y en ningún otro.</li>'
              '<li>Nada se conecta hasta que crees una sala o entres a una.</li></ul></div>'
              '<div class="columna botonera">' + _boton('Entendido, sigamos', 'sala:aceptar', 'fuerte')
              + _boton('Mejor juego solo', 'sala:volver') + '</div>')
    return _hoja('sala letra', 'Antes de conectarte', 'Letra menuda, pero corta', cuerpo, False)


def elegir(nombre: str, codigo: str, error_nombre: str = '', error_codigo: str = '') -> str:
    cuerpo = (f'<div class="columna"><label class="campo"><span>Tu apodo aquí adentro</span>'
              f'<input id="sala-nombre" {CAMPO} autocapitalize="words" enterkeyhint="done" maxlength="{LARGO_NOMBRE}" '
              f'value="{escapar(nombre)}"></label>{_alerta(error_nombre)}'
              + _boton('Crear una sala', 'sala:crear', 'fuerte')
              + '</div><form class="columna" onsubmit="return false">'
              f'<label class="campo"><span>¿Te pasaron un código?</span>'
              f'<input id="sala-codigo" class="codigo" {CAMPO} autocapitalize="off" '
              f'enterkeyhint="go" maxlength="{LARGO_CODIGO * 2}" value="{escapar(codigo)}" '
              f'aria-label="Código de {LARGO_CODIGO} letras"></label>{_alerta(error_codigo)}'
              '<button type="submit" class="boton" data-accion="sala:entrar">Entrar a la sala</button></form>'
              '<p class="nota-pie">Se conectan por PeerJS: los demás pueden ver tu IP.'
              '<button type="button" class="enlace" data-accion="sala:volver">Volver al título</button></p>')
    return _hoja('sala elegir', 'Fuga en grupo', 'De 2 a 4, cada uno en su teléfono', cuerpo, False)


def conectando(sala) -> str:
    texto = 'Pidiendo un código…' if sala.es_anfitrion else f'Buscando la sala <b>{escapar(sala.codigo)}</b>…'
    cuerpo = (f'<div class="columna"><p class="motivo">{texto}</p><div class="llamando" aria-hidden="true"><i></i></div></div>'
              '<div class="columna botonera">' + _boton('Cancelar', 'sala:salir') + '</div>')
    return _hoja('sala conectando', 'Llamando', 'Un momento, que contestan', cuerpo, False)


def _placa(jugador, puesto: int, yo: int) -> str:
    if jugador is None:
        return f'<li class="vacia"><b>{puesto}</b><span>Puesto libre</span></li>'
    detalles = [texto for texto, va in (('tú', jugador['i'] == yo), ('creó la sala', jugador['i'] == 0),
                                        ('se cayó, ya vuelve', not jugador['listo'])) if va]
    return (f'<li class="{"" if jugador["listo"] else "caida"}"><b>{puesto}</b><span>{escapar(jugador["nombre"])}</span>'
            f'<small>{", ".join(detalles)}</small></li>')


def _orden_de_empezar(sala, guardada: str) -> str:
    if not sala.es_anfitrion:
        quien = sala.jugadores[0]['nombre'] if sala.jugadores else 'el anfitrión'
        return f'<p class="orden">Esperando a que {escapar(quien)} dé la orden…</p>'
    if not sala.puede_empezar:
        return _boton('Falta al menos un compinche', 'sala:empezar', 'fuerte', False)
    if not guardada:
        return _boton('Empezar la fuga', 'sala:empezar', 'fuerte')
    return (_boton(f'Seguir la del {escapar(guardada)}', 'sala:seguir', 'fuerte')
            + _boton('Empezar de cero', 'sala:empezar'))


def espera(sala, con_menu: bool, nota: str, guardada: str = '') -> str:
    letras = ''.join([f'<b>{letra}</b>' for letra in sala.codigo])
    compartir = _boton('Compartir ' + ICONOS['compartir'], 'sala:compartir', 'fuerte') if con_menu else ''
    deletreado = ' '.join(sala.codigo)
    copiar = _boton(nota or 'Copiar', 'sala:copiar')
    salir = _boton('Salir de la sala', 'sala:salir')
    problema = '' if sala.buscable else _alerta('Se cortó el servicio que junta los teléfonos: por ahora nadie más puede entrar. Reintentando…')
    presentes = sala.jugadores + [None] * (JUGADORES - len(sala.jugadores))
    placas = ''.join([_placa(jugador, n + 1, sala.yo) for n, jugador in enumerate(presentes)])
    cuerpo = (f'<div class="columna"><p class="codigo" role="img" aria-label="Código: {deletreado}">{letras}</p>'
              f'<div class="fila">{compartir}{copiar}</div>{problema}</div>'
              f'<div class="columna"><ol class="placas">{placas}</ol><div class="botonera">{_orden_de_empezar(sala, guardada)}{salir}</div></div>')
    return _hoja('sala espera', 'Sala de espera', 'Pásales este código a tus compinches', cuerpo, False)


def reconexion() -> str:
    cuerpo = ('<div class="columna"><p class="motivo">Dejamos de oír a quien creó la sala. Lo estamos llamando y tu puesto '
              'se guarda un minuto.</p><div class="llamando" aria-hidden="true"><i></i></div></div>'
              '<div class="columna botonera">' + _boton('Dejar la partida', 'sala:volver') + '</div>')
    return _hoja('sala conectando', 'Se cayó la llamada', 'No cuelgues', cuerpo, False)


def caida(motivo: str) -> str:
    cuerpo = (f'<div class="columna"><p class="motivo">{escapar(motivo)}</p></div><div class="columna botonera">'
              + _boton('Intentar otra vez', 'sala:salir', 'fuerte') + _boton('Volver al título', 'sala:volver') + '</div>')
    return _hoja('sala fin', 'Se acabó la visita', 'Novedad en la línea', cuerpo, False)


class PasosSala:
    """Decide qué panel mostrar según la sala y atiende sus botones. No sabe nada de la partida."""

    def __init__(self, sala, ajustes):
        self.sala = sala
        self.ajustes = ajustes      # usa `red_aceptada`: si la persona ya leyó el aviso de privacidad
        self.nombre = ''
        self.rostro = None          # el que hizo la persona de este teléfono, si hizo. Lo pone quien integra
        self.codigo = codigo_del_enlace()
        self.error_nombre = ''
        self.error_codigo = ''
        self.nota = ''              # lo que dice el botón de copiar después de usarlo
        self.guardada = ''          # la fuga en grupo de otro día, si la hay: 'día 3'. La pone quien integra
        self.pintada = -1

    def html(self) -> str:
        sala = self.sala
        self.pintada = sala.revision
        if sala.estado == 'cerrada':
            aceptada = getattr(self.ajustes, 'red_aceptada', False)
            if not aceptada:
                return aviso()
            return elegir(self.nombre, self.codigo, self.error_nombre, self.error_codigo)
        if sala.estado in ('creando', 'uniendo'):
            return conectando(sala)
        if sala.estado == 'reconectando':
            return reconexion()
        if sala.estado == 'caida':
            return caida(sala.motivo)
        return espera(sala, getattr(ventana.navigator, 'share', None) is not None, self.nota, self.guardada)

    def cambio(self) -> bool:
        """Si lo que está en pantalla quedó viejo. No repinta mientras se escribe: ahí la sala está cerrada."""
        return self.pintada != self.sala.revision

    def pulsar(self, orden: str) -> str:
        """Devuelve lo que debe hacer la aplicación: 'titulo', 'empezar', 'seguir' o '' (solo volver a pintar)."""
        self.error_nombre = ''
        self.error_codigo = ''
        self.nota = ''
        ventana.scrollTo(0, 0)
        return getattr(self, '_al_' + orden)() or ''

    def _al_aceptar(self):
        self.ajustes.red_aceptada = True
        self.ajustes.guardar()

    def _al_volver(self):
        self.sala.salir()
        return 'titulo'

    def _al_salir(self):
        self.sala.salir()

    def _leer_campos(self) -> bool:
        self.nombre = ' '.join(_escrito('sala-nombre').split())
        self.codigo = limpiar_codigo(_escrito('sala-codigo'))
        if not self.nombre:
            self.error_nombre = 'Ponte un apodo, aunque sea falso.'
        elif self.nombre != self.ajustes.apodo:     # con el mismo se recupera lo propio al retomar una partida
            self.ajustes.apodo = self.nombre
            self.ajustes.guardar()
        return bool(self.nombre)

    def _al_crear(self):
        if self._leer_campos():
            self.sala.crear(self.nombre, self.rostro)

    def _al_entrar(self):
        if self._leer_campos() and not self.sala.unirse(self.codigo, self.nombre, self.rostro):
            self.error_codigo = f'El código tiene {LARGO_CODIGO} letras y ahí no están todas.'

    def _al_empezar(self):
        return 'empezar' if self.sala.puede_empezar else ''

    def _al_seguir(self):
        return 'seguir' if self.sala.puede_empezar else ''

    def _al_compartir(self):
        texto = f'Te espero en el Patio 4. El código de la sala es {self.sala.codigo}:'
        if self.sala.transporte.compartir(texto, enlace_de(self.sala.codigo)) == 'copia':
            self.nota = 'Copiado'

    def _al_copiar(self):
        copiado = self.sala.transporte.copiar(self.sala.codigo) == 'copia'
        self.nota = 'Copiado' if copiado else 'Mejor díctalo'


def _escrito(id: str) -> str:
    campo = por_id(id)
    return str(campo.value) if campo else ''


def enlace_de(codigo: str) -> str:
    return str(ventana.location.origin) + str(ventana.location.pathname) + MARCA_ENLACE + codigo


def codigo_del_enlace() -> str:
    """El código con el que abrieron el juego desde un enlace compartido, o ''."""
    marca = str(ventana.location.hash)
    return limpiar_codigo(marca[len(MARCA_ENLACE):]) if marca.startswith(MARCA_ENLACE) else ''
