"""HTML de cada panel. Aquí solo se arma texto; lo que hace cada botón está en paneles.py.

Los botones llevan data-accion="nombre" o data-accion="nombre:dato".
"""
from juego.datos.mapa_patio4 import PRESOS, TENDERA
from juego.datos.objetos import OBJETOS
from juego.datos.textos import ATRAPADO, LEMA, NOMBRES_RUTA, VICTORIA
from juego.ui.iconos import ICONOS, objeto_html, sprite_html
from juego.ui.navegador import escapar
from juego.ui.plano import ALTO_PLANO, ANCHO_PLANO

ALTO_RETRATO = 15       # del personaje solo se muestra la cabeza


def _boton(texto: str, accion: str, clase: str = '', activo: bool = True) -> str:
    return '<button type="button" class="boton %s" data-accion="%s"%s>%s</button>' % (
        clase, accion, '' if activo else ' disabled', texto)


def _hoja(clase: str, titulo: str, nota: str, cuerpo: str, cerrable: bool = True) -> str:
    cerrar = ('<button type="button" class="cerrar" data-accion="cerrar" aria-label="Cerrar">%s</button>'
              % ICONOS['cerrar']) if cerrable else ''
    return (f'<section class="hoja {clase}" role="dialog" aria-modal="true" aria-label="{escapar(titulo)}" tabindex="-1">'
            f'<header><h2>{escapar(titulo)}</h2><p>{nota}</p>{cerrar}</header>'
            f'<div class="cuerpo">{cuerpo}</div></section>')


# --- Objetos ---

def _ficha(casilla: list, accion: str, elegida: bool = False) -> str:
    id_objeto, usos = casilla
    objeto = OBJETOS[id_objeto]
    clase = 'ficha' + (' prohibida' if objeto['prohibido'] else '') + (' elegida' if elegida else '')
    gasto = f'<b>×{int(usos)}</b>' if objeto['usos'] else ''
    aviso = ' (prohibido)' if objeto['prohibido'] else ''
    return (f'<button type="button" class="{clase}" data-accion="{accion}" aria-label="{objeto["nombre"]}{aviso}">'
            f'{objeto_html(id_objeto)}<span>{objeto["nombre"]}</span>{gasto}</button>')


def _rejilla(inventario, accion: str, clase: str, elegida: int = -1) -> str:
    fichas = [_ficha(casilla, f'{accion}:{i}', i == elegida) for i, casilla in enumerate(inventario.casillas)]
    vacias = ['<i class="ficha vacia"></i>'] * (inventario.capacidad - len(fichas))
    return f'<div class="rejilla {clase}">{"".join(fichas + vacias)}</div>'


LEYENDA = '<p class="leyenda"><i></i> Prohibido: si te agarran, lo pierdes.</p>'


def _detalle(p, elegida: int, botando: bool) -> str:
    if not 0 <= elegida < len(p.bolso.casillas):
        texto = 'Toca un objeto para ver qué es.' if p.bolso.casillas else 'Vacío. Esculca cajones y canecas.'
        clase = 'detalle' if p.bolso.casillas else 'detalle vacio'
        return f'<div class="{clase}"><p>{texto}</p></div>'
    id_objeto, usos = p.bolso.casillas[elegida]
    objeto = OBJETOS[id_objeto]
    notas = []
    if objeto['usos']:
        notas.append('Le queda 1 uso' if usos == 1 else f'Le quedan {int(usos)} usos')
    if objeto['energia']:
        notas.append(f'+{objeto["energia"]} de energía')
    if objeto['prohibido']:
        notas.append('Prohibido')
    nota = f'<p class="notas">{" · ".join(notas)}</p>' if notas else ''
    usar = _boton('Usar', f'usar:{elegida}', 'fuerte') if objeto['energia'] else ''
    botar = _boton('¿Seguro? Botar', f'botar:{elegida}', 'peligro') if botando else _boton('Botar', f'botar:{elegida}')
    return (f'<div class="detalle"><h3>{objeto["nombre"]}</h3><p>{objeto["desc"]}</p>{nota}'
            f'<div class="fila">{usar}{botar}</div></div>')


def _receta(receta: dict) -> str:
    objeto = OBJETOS[receta['id']]
    partes = ''.join(
        f'<li class="{"tengo" if lo_tengo else "falta"}">{objeto_html(id_objeto, 2)}<span>{OBJETOS[id_objeto]["nombre"]}'
        f'</span>{ICONOS["chulo"] if lo_tengo else ""}</li>' for id_objeto, lo_tengo in receta['ingredientes'])
    boton = _boton('Armar', 'fabricar:' + receta['id'], 'fuerte', receta['posible'])
    return (f'<article class="receta{" lista" if receta["posible"] else ""}">{objeto_html(receta["id"])}'
            f'<div><h3>{objeto["nombre"]}</h3><p>{objeto["desc"]}</p></div>{boton}<ul>{partes}</ul></article>')


def bolso(p, elegida: int, botando: bool) -> str:
    recetas = ''.join([_receta(receta) for receta in p.recetas()])
    cuerpo = (f'<div class="columna">{_rejilla(p.bolso, "elegir", "de-tres", elegida)}'
              f'{_detalle(p, elegida, botando)}{LEYENDA}</div>'
              f'<div class="columna"><h3 class="rotulo">Para armar</h3>{recetas}</div>')
    return _hoja('bolso', 'Bolso', f'{len(p.bolso.casillas)} de {p.bolso.capacidad} puestos ocupados', cuerpo)


def escondite(p) -> str:
    cuerpo = (f'<div class="columna"><h3 class="rotulo">En el bolso <small>toca para guardar</small></h3>'
              f'{_rejilla(p.bolso, "guardar", "de-tres")}</div>'
              f'<div class="columna"><h3 class="rotulo">En el cajón <small>toca para sacar</small></h3>'
              f'{_rejilla(p.escondite, "sacar", "de-cuatro")}{LEYENDA}</div>')
    return _hoja('escondite', 'Tu cajón', 'Lo que guardas aquí no te lo quitan', cuerpo)


def tienda(p) -> str:
    filas = []
    for i, articulo in enumerate(p.tienda()):
        objeto = OBJETOS[articulo['id']]
        energia = f' <b>+{objeto["energia"]} de energía.</b>' if objeto['energia'] else ''
        boton = _boton('$%d' % articulo['precio'], 'comprar:%d' % i, 'precio', articulo['alcanza'])
        filas.append(f'<li>{objeto_html(articulo["id"])}<div><h3>{objeto["nombre"]}</h3>'
                     f'<p>{objeto["desc"]}{energia}</p></div>{boton}</li>')
    lista = f'<ul class="surtido">{"".join(filas)}</ul>' if filas else '<p>Se acabó todo por hoy. Mañana hay más.</p>'
    lleno = len(p.bolso.casillas) >= p.bolso.capacidad
    aviso = '<p class="alerta">Tienes el bolso lleno: no te cabe nada más.</p>' if lleno else ''
    cuerpo = f'<div class="columna">{aviso}{lista}</div>'
    return _hoja('tienda', 'Chaza de Doña Chela', f'Fiado no hay. Tienes <b>${int(p.pesos)}</b>', cuerpo)


# --- Plan, pausa y ayuda ---

def _ruta(ruta: dict) -> str:
    pasos = ''.join([f'<li class="{"hecho" if paso["hecho"] else ""}"><i>{ICONOS["chulo"] if paso["hecho"] else ""}</i>'
                     f'<span>{escapar(paso["texto"])}</span></li>' for paso in ruta['pasos']])
    hechos = sum([1 for paso in ruta['pasos'] if paso['hecho']])
    return (f'<article class="ruta"><h3>{escapar(ruta["nombre"])} <small>{hechos} de {len(ruta["pasos"])}</small></h3>'
            f'<ol>{pasos}</ol></article>')


def plan(p) -> str:
    rutas = ''.join([_ruta(ruta) for ruta in p.plan()])
    cuerpo = (f'<div class="columna mapa"><canvas id="plano" width="{ANCHO_PLANO}" height="{ALTO_PLANO}" '
              f'role="img" aria-label="Mapa de la cárcel con tu posición"></canvas>'
              f'<p class="leyenda-mapa"><i class="pasa"></i> Puerta <i class="cerrada"></i> Con llave '
              f'<i class="hueco"></i> Hueco y túnel</p></div>'
              f'<div class="columna">{rutas}</div>')
    return _hoja('plan', 'El plan', 'Cualquiera de las dos rutas sirve', cuerpo)


def pausa(p, sonido: bool) -> str:
    interruptor = (f'<button type="button" class="boton interruptor" role="switch" aria-checked="{"true" if sonido else "false"}" '
                   f'data-accion="sonido"><span>Sonido</span><b>{"Sí" if sonido else "No"}</b></button>')
    cuerpo = ('<div class="columna botonera">' + _boton('Seguir jugando', 'cerrar', 'fuerte') + interruptor
              + _boton('Cómo se juega', 'ayuda') + _boton('Volver al título', 'titulo')
              + '<p class="nota-pie">La partida se guarda sola en este teléfono.</p></div>')
    return _hoja('pausa', 'Pausa', f'Día {p.dia}, {p.hora_texto()} · {escapar(p.actividad_nombre)}', cuerpo)


AYUDA = (
    ('Muévete', 'Apoya el pulgar en la mitad izquierda de la pantalla y arrastra. Los botones de la derecha cambian según lo que tengas cerca.'),
    ('Cumple el horario', 'La boleta de arriba dice qué toca y cuánto falta. La flecha amarilla te lleva.'),
    ('Cuida la sospecha', 'Sube cuando un guardia te ve donde no debes. Si llega a 100 te corretean; si te alcanzan, vas al calabozo y pierdes lo prohibido.'),
    ('Consigue y arma', 'Esculca cajones y canecas, trabaja en el taller y compra donde Doña Chela. En el bolso armas las herramientas.'),
    ('Esconde', 'Guarda lo prohibido en el cajón de tu celda. Tapa el hueco antes de las 10:00, que pasa la requisa.'),
    ('Sal de noche con cuidado', 'Deja un muñeco en la cama, esquiva los reflectores y mira hacia dónde apuntan los conos de luz.'),
)


def ayuda() -> str:
    puntos = ''.join([f'<li><h3>{titulo}</h3><p>{texto}</p></li>' for titulo, texto in AYUDA])
    return _hoja('ayuda', 'Cómo se juega', 'Manual del recién llegado', f'<ol class="manual">{puntos}</ol>')


# --- Diálogo ---

def _retrato(nombre: str) -> str:
    quien = 'guardia' if nombre.startswith('Guardia') else ''
    for persona in list(PRESOS) + [TENDERA]:
        if persona['nombre'] == nombre:
            quien = persona['id']
    return f'<div class="retrato">{sprite_html(quien + "_abajo_0", 5, ALTO_RETRATO)}</div>' if quien else ''


def dialogo(nombre: str, texto: str, quedan: int) -> str:
    seguir = 'Sigue' if quedan else 'Listo'
    return (f'<section class="hoja dialogo" role="dialog" aria-modal="true" aria-label="{escapar(nombre)}" tabindex="-1" '
            f'data-accion="sigue">{_retrato(nombre)}<div class="habla"><h2>{escapar(nombre)}</h2><p>{escapar(texto)}</p></div>'
            f'{_boton(seguir, "sigue", "fuerte")}</section>')


# --- Título y finales ---

def _instalar() -> str:
    return (f'<aside class="instalar"><p><b>Ponlo en tu inicio.</b> En Safari toca Compartir {ICONOS["compartir"]} '
            f'y luego «Agregar a inicio». Así abre a pantalla completa y sin internet.</p>'
            f'<button type="button" class="cerrar" data-accion="ocultar_instalar" aria-label="Cerrar aviso">'
            f'{ICONOS["cerrar"]}</button></aside>')


def _confirmar_nueva(guardada) -> str:
    return (f'<div class="menu confirmar"><p>Se borra tu partida del <b>día {guardada.dia}</b>. ¿Empezar de cero?</p>'
            + _boton('Sí, borrar y empezar', 'empezar', 'peligro') + _boton('No, dejarla', 'titulo') + '</div>')


def titulo(guardada, danada: bool, record: dict, sonido: bool, instalar: bool, confirmando: bool) -> str:
    if confirmando:
        menu = _confirmar_nueva(guardada)
    else:
        menu = '<div class="menu con-guardada">' if guardada else '<div class="menu">'
        if guardada:
            menu += _boton(f'Continuar <small>Día {guardada.dia}, {guardada.hora_texto()}</small>', 'continuar', 'fuerte')
        if danada:
            menu += '<p class="alerta">Tu partida guardada está dañada y no se pudo abrir. Toca empezar de nuevo.</p>'
        menu += _boton('Nueva partida', 'nueva', '' if guardada else 'fuerte')
        menu += ('<div class="fila">' + _boton('Cómo se juega', 'ayuda', 'chico')
                 + _boton('Sonido: ' + ('sí' if sonido else 'no'), 'sonido', 'chico') + '</div></div>')
    marca = ''
    if record:
        dias = 'un día' if record['dias'] == 1 else f'{int(record["dias"])} días'
        ruta = NOMBRES_RUTA.get(record['ruta'], '')
        marca = f'<p class="record">Récord: <b>{int(record["puntaje"])}</b> · {escapar(ruta)}, {dias}</p>'
    return (f'<section class="portada"><div class="vitrina"><img src="recursos/portada.png" width="240" height="160" alt=""></div>'
            f'<div class="entrada"><h1><span>Fuga del</span> <b>Patio 4</b></h1><p class="lema">{LEMA}</p>'
            f'{menu}{marca}{_instalar() if instalar else ""}</div></section>')


def calabozo(p) -> str:
    resumen = p.resumen or {}
    perdidos = [id_objeto for id_objeto in resumen.get('perdidos', []) if id_objeto in OBJETOS]
    if perdidos:
        fichas = ''.join([f'<li>{objeto_html(id_objeto, 2)}<span>{OBJETOS[id_objeto]["nombre"]}</span></li>'
                          for id_objeto in perdidos])
        decomiso = f'<h3 class="rotulo">Decomisado</h3><ul class="perdidos">{fichas}</ul>'
    else:
        decomiso = '<h3 class="rotulo">Decomisado</h3><p>Nada. Al menos ibas limpio.</p>'
    motivo = ATRAPADO[(p.veces_atrapado - 1) % len(ATRAPADO)]
    cuerpo = (f'<div class="columna"><p class="motivo">{motivo}</p>{decomiso}</div>'
              f'<div class="columna botonera"><p>Conservas tus pesos y lo que tengas en el cajón.</p>'
              + _boton('Pasar la noche', 'amanecer', 'fuerte') + '</div>')
    return _hoja('informe', 'Informe de novedad', f'Día {p.dia} · Interno del Patio 4', cuerpo, False).replace(
        '</header>', '</header><strong class="cuno">Calabozo</strong>')


def victoria(p, es_record: bool, record: dict) -> str:
    r = p.resumen
    dias, atrapado = int(r['dias']), int(r['atrapado'])
    mejor = ('<p class="nuevo-record">¡Nuevo récord!</p>' if es_record
             else f'<p class="record">Tu récord: <b>{int(record.get("puntaje", 0))}</b></p>')
    cuerpo = (f'<div class="columna"><p class="motivo">{VICTORIA.get(r["ruta"], "")}</p><dl class="cuentas">'
              f'<div><dt>Ruta</dt><dd>{NOMBRES_RUTA.get(r["ruta"], "")}</dd></div>'
              f'<div><dt>Días adentro</dt><dd>{dias}</dd></div>'
              f'<div><dt>Veces en el calabozo</dt><dd>{atrapado}</dd></div></dl></div>'
              f'<div class="columna botonera"><p class="puntaje"><span>Puntaje</span><b>{int(r["puntaje"])}</b></p>{mejor}'
              + _boton('Jugar otra vez', 'empezar', 'fuerte') + _boton('Volver al título', 'titulo') + '</div>')
    return _hoja('salida', 'Boleta de salida', 'A quien interese: ya no está', cuerpo, False).replace(
        '</header>', '</header><strong class="cuno">Libre</strong>')
