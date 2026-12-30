"""Paneles que solo existen jugando en grupo. Ninguno detiene el juego."""
from juego.datos.objetos import OBJETOS
from juego.datos.textos import ATRAPADO, NOMBRES_RUTA, VICTORIA
from juego.ui.iconos import ICONOS, JUGADORES, icono3d_html, retrato_html
from juego.ui.navegador import escapar
from juego.ui.vistas import _boton, _hoja


def _en_que_anda(persona) -> str:
    if persona.estado == 'calabozo':
        return 'en el calabozo'
    if persona.estado == 'libre':
        return 'libre'
    if persona.durmiendo:
        return 'acostado, esperando'
    return 'bajo tierra' if persona.capa == 1 else 'en la vuelta'


def _gavilla(p) -> str:
    """Quiénes juegan y en qué anda cada uno."""
    filas = [(p.yo, p.nombre, 'tú, ' + _en_que_anda(p.jugador), p.estado)]
    filas += [(otro.i, otro.nombre, _en_que_anda(otro), otro.estado) for otro in p.companeros]
    filas.sort()
    return '<ul class="gavilla">%s</ul>' % ''.join([
        f'<li class="{estado}">{retrato_html(JUGADORES[i], 52)}<b>{escapar(nombre)}</b><small>{nota}</small></li>'
        for i, nombre, nota, estado in filas])


def pausa(p, sonido: bool, sala) -> str:
    codigo = f'<p class="orden">Código de la sala: <b class="codigo-chico">{sala.codigo}</b></p>' if len(p.companeros) < 3 else ''
    pie = ('Si te vas se acaba la partida para todos, pero queda guardada y la pueden seguir otro día.' if sala.es_anfitrion
           else 'Si te vas, lo que lleves queda en el cajón de la celda.')
    cuerpo = (f'<div class="columna">{_gavilla(p)}{codigo}</div><div class="columna botonera">'
              + _boton('Seguir jugando', 'cerrar', 'fuerte')
              + _boton('Sonido: ' + ('sí' if sonido else 'no'), 'sonido') + _boton('Cómo se juega', 'ayuda')
              + _boton('Dejar la partida', 'sala:dejar', 'peligro') + f'<p class="nota-pie">{pie}</p></div>')
    return _hoja('pausa grupo', 'La gavilla', 'Ojo: el juego sigue andando', cuerpo, adorno=ICONOS['personas'])


def novedad(p, sala) -> str:
    """A quien agarraron, o ya salió, mientras los demás siguen."""
    resumen = p.resumen or {}
    if p.estado == 'libre':
        texto, titulo = VICTORIA.get(resumen.get('ruta'), ''), 'Ya saliste'
        nota, cuno = 'Falta que salgan los demás', 'Libre'
        detalle = '<p>Quédate a ver cómo les va: la fuga termina cuando salgan todos.</p>'
    else:
        llego_tarde = resumen.get('motivo') == 'llegada'
        texto = 'Llegaste con las celdas ya cerradas. Pasas la noche aquí.' if llego_tarde else ATRAPADO[(p.veces_atrapado - 1) % len(ATRAPADO)]
        titulo, nota, cuno = 'Informe de novedad', 'Sales a las 06:00, cuando amanezca', 'Calabozo'
        perdidos = [OBJETOS[uno]['nombre'] for uno in resumen.get('perdidos', []) if uno in OBJETOS]
        detalle = f'<p>Te quitaron: {escapar(", ".join(perdidos))}.</p>' if perdidos else ''
    cuerpo = (f'<div class="columna"><p class="motivo">{texto}</p>{detalle}</div>'
              f'<div class="columna">{_gavilla(p)}<div class="botonera">'
              + _boton('Mirar a los demás', 'cerrar', 'fuerte') + '</div></div>')
    return _hoja('informe grupo', titulo, nota, cuerpo, False).replace(
        '</header>', f'</header><strong class="cuno">{cuno}</strong>')


def fin_grupo(p, sala) -> str:
    r = p.resumen
    if sala.es_anfitrion:
        orden = _boton('Otra fuga con los mismos', 'sala:otra', 'fuerte')
    elif not sala.jugando:
        orden = '<p class="orden">La sala ya se cerró.</p>'
    else:
        quien = sala.jugadores[0]['nombre'] if sala.jugadores else 'el anfitrión'
        orden = f'<p class="orden">Si {escapar(quien)} arma otra, entras de una.</p>'
    cuerpo = (f'<div class="columna"><div class="parte"><figure class="testigo">{icono3d_html("perro", 104)}</figure>'
              f'<p class="motivo">Salieron todos. En el Patio 4 todavía los están contando.</p></div>{_gavilla(p)}</div>'
              f'<div class="columna botonera"><dl class="cuentas">'
              f'<div><dt>Tu ruta</dt><dd>{NOMBRES_RUTA.get(r["ruta"], "")}</dd></div>'
              f'<div><dt>Días adentro</dt><dd>{int(r["dias"])}</dd></div>'
              f'<div><dt>Veces en el calabozo</dt><dd>{int(r["atrapado"])}</dd></div></dl>'
              f'<p class="puntaje"><span>Tu puntaje</span><b>{int(r["puntaje"])}</b></p>'
              + orden + _boton('Dejar la sala', 'sala:dejar') + '</div>')
    return _hoja('salida grupo', 'Boleta de salida', 'A quien interese: ya no está ninguno', cuerpo, False).replace(
        '</header>', '</header><strong class="cuno">Libres</strong>')
