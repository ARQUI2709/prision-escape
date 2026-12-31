"""Pantalla «Personalizar»: se arma la cara con una pestaña por parte, se gira con el dedo, y con el apodo queda guardada en el teléfono."""
from juego.datos.rostros import LETREROS, NOMBRES_COLORES, NOMBRES_PARTES, PARTES
from juego.nucleo import rostros
from juego.nucleo.azar import Azar
from juego.nucleo.reglas import LARGO_NOMBRE
from juego.ui import guardado
from juego.ui.iconos import ICONOS
from juego.ui.navegador import escapar, por_id, semilla_nueva
from juego.ui.vistas import CAMPO, _boton

# (letrero, partes que se escogen ahí, lo que se quita mientras tanto porque las tapa)
PESTANAS = (
    ('Piel', ('piel',), ()), ('Pelo', ('pelo', 'tinte'), ('sombrero',)), ('Ojos', ('ojos', 'iris'), ('gafas', 'mascara')),
    ('Cejas', ('cejas',), ('gafas', 'mascara')), ('Nariz', ('nariz',), ('mascara',)), ('Boca', ('boca',), ('mascara',)),
    ('Barba', ('barba',), ('mascara',)), ('Marcas', ('marca',), ('mascara',)), ('Gafas', ('gafas',), ('mascara',)),
    ('Gorro', ('sombrero',), ()), ('Arete', ('arete',), ('mascara',)), ('Máscara', ('mascara',), ()),
)
RADIANES_POR_PIXEL = 0.012


class Personalizar:
    def __init__(self, app):
        self.app = app
        self.escena = app.mundo.escena
        self.rostro = []
        self.apodo = ''             # el de las partidas en grupo
        self.pestana = 0
        self.giro = 0.0
        self.tocado = False         # hay cambios sin guardar
        self.confirmando = False
        self.problema = ''
        self.recuadro = None        # dónde va el busto, en píxeles CSS; None: hay que medirlo
        self.dedo = None            # [id, última x] del que está girando la cabeza
        panel = app.paneles.nodo
        panel.addEventListener('pointerdown', self._al_bajar)
        panel.addEventListener('pointermove', self._al_mover)
        panel.addEventListener('pointerup', self._al_subir)
        panel.addEventListener('pointercancel', self._al_subir)

    # --- Botones ---

    def pulsar(self, dato: str):
        orden, _, numero = dato.partition(':')
        self.problema = ''
        self._leer_apodo()
        getattr(self, '_al_' + orden)(numero)

    def _leer_apodo(self):
        campo = por_id('apodo')
        if campo:
            apodo = ' '.join(str(campo.value).split())[:LARGO_NOMBRE]
            self.tocado = self.tocado or apodo != self.apodo
            self.apodo = apodo

    def _al_abrir(self, _dato):
        self.apodo = self.app.ajustes.apodo
        self.rostro = guardado.leer_rostro() or self.app.mundo.mi_rostro or rostros.al_azar(Azar(semilla_nueva()))
        self.pestana = 0
        self.giro = 0.0
        self.tocado = self.confirmando = False
        self.dedo = None
        self._posar()
        self.app.paneles.abrir('rostro')
        self.recuadro = None

    def _al_pestana(self, dato):
        self.pestana = int(dato)
        self._cambiar(self.rostro)

    def _al_poner(self, dato):
        parte, _, numero = dato.partition(':')
        self.tocado = True
        self._cambiar(rostros.cambiar(self.rostro, parte, int(numero)))

    def _al_azar(self, _dato):
        self.tocado = True
        self._cambiar(rostros.al_azar(Azar(semilla_nueva()), None, [self.rostro]))

    def _al_guardar(self, _dato):
        self.app.mundo.mi_rostro = self.rostro      # aunque el teléfono no lo recuerde, sirve hasta cerrar el juego
        self.tocado = self.confirmando = False
        self.app.ajustes.apodo = self.apodo
        self.app.ajustes.guardar()
        if guardado.guardar_rostro(self.rostro):
            self._al_salir('')
            return
        self.problema = 'El teléfono no dejó guardarlo. Lo tendrás hasta que cierres el juego.'
        self._pintar()

    def _al_cerrar(self, _dato):
        if self.tocado:
            self.confirmando = True
            self._pintar()
        else:
            self._al_salir('')

    def _al_seguir(self, _dato):
        self.confirmando = False
        self._pintar()

    def _al_salir(self, _dato):
        self.escena.posar('')
        self.app.ir_al_titulo()

    # --- Busto ---

    def _cambiar(self, rostro: list):
        self.rostro = rostro
        self._posar()
        self._pintar()

    def _posar(self):
        visible = self.rostro
        for estorbo in PESTANAS[self.pestana][2]:
            visible = rostros.cambiar(visible, estorbo, 0)
        self.escena.posar(rostros.describir(visible))

    def _pintar(self):
        self.app.paneles.repintar()
        self.recuadro = None

    def dibujar(self, dt: float):
        if self.recuadro is None:
            r = por_id('busto').getBoundingClientRect()
            self.recuadro = (r.left, r.top, r.width, r.height)
        self.escena.dibujarBusto(dt, self.giro, *self.recuadro)

    def _al_bajar(self, evento):
        if self.app.paneles.abierto == 'rostro' and str(evento.target.id) == 'busto':
            self.dedo = [evento.pointerId, evento.clientX]

    def _al_mover(self, evento):
        if self.dedo and evento.pointerId == self.dedo[0]:
            self.giro += (evento.clientX - self.dedo[1]) * RADIANES_POR_PIXEL
            self.dedo[1] = evento.clientX

    def _al_subir(self, evento):
        if self.dedo and evento.pointerId == self.dedo[0]:
            self.dedo = None

    # --- HTML ---

    def html(self) -> str:
        cuerpo = self._pregunta() if self.confirmando else self._opciones()
        return ('<section class="espejo" role="dialog" aria-modal="true" aria-label="Personalizar" tabindex="-1"><div class="foto">'
                '<header><h2>Personalizar</h2><button type="button" class="cerrar" data-accion="rostro:cerrar" aria-label="Cerrar">'
                f'{ICONOS["cerrar"]}</button></header><div id="busto"></div>'
                f'<label class="apodo"><span>Apodo</span><input id="apodo" {CAMPO} autocapitalize="words" enterkeyhint="done" '
                f'maxlength="{LARGO_NOMBRE}" placeholder="Escríbelo" value="{escapar(self.apodo)}"></label></div><div class="tocador">{cuerpo}</div></section>')

    def _pregunta(self) -> str:
        return ('<div class="botonera"><p>¿Guardas los cambios?</p>' + _boton('Guardar', 'rostro:guardar', 'fuerte')
                + _boton('Salir sin guardar', 'rostro:salir') + _boton('Seguir cambiándolo', 'rostro:seguir') + '</div>')

    def _opciones(self) -> str:
        pestanas = ''.join([f'<button type="button" data-accion="rostro:pestana:{i}" aria-pressed="{_si(i == self.pestana)}">{una[0]}</button>'
                            for i, una in enumerate(PESTANAS)])
        grupos = ''.join([self._grupo(parte) for parte in PESTANAS[self.pestana][1]])
        alerta = f'<p class="alerta" role="alert">{self.problema}</p>' if self.problema else ''
        return (f'<div class="pestanas" role="group" aria-label="Partes de la cara">{pestanas}</div><div class="opciones">{alerta}{grupos}</div>'
                '<div class="fila">' + _boton(ICONOS['dado'] + 'Al azar', 'rostro:azar') + _boton('Guardar', 'rostro:guardar', 'fuerte') + '</div>')

    def _grupo(self, parte: str) -> str:
        i = NOMBRES_PARTES.index(parte)
        opciones = PARTES[i][1]
        es_color = opciones[0].startswith('#')
        botones = []
        for numero, opcion in enumerate(opciones):
            comun = f'<button type="button" data-accion="rostro:poner:{parte}:{numero}" aria-pressed="{_si(numero == self.rostro[i])}"'
            if es_color:
                botones.append(f'{comun} style="--color:{opcion}" aria-label="{NOMBRES_COLORES[opcion]}"></button>')
            else:
                botones.append(f'{comun}>{LETREROS.get(opcion) or opcion[0].upper() + opcion[1:]}</button>')
        return f'<div class="{"colores" if es_color else "formas"}">{"".join(botones)}</div>'


def _si(verdad: bool) -> str:
    return 'true' if verdad else 'false'
