"""Guardias: el mismo camuflado azul con gorra (`uniforme.guardia`) y cinco personas distintas, con el rostro pintado."""
from .humano import Figura
from .malla import Malla, bloque, esfera, torno, tubo, unir
from .paleta import mezclar, oscurecer
from .uniforme import CAMUFLADO, _circulo, bigote, boca, calcar, guardia, ovalo, pintar, plana, raya, redondeado, trazo

OJOS = 1.130        # altura de los ojos en `uniforme.cara`


def _pelo(color, abajo=1.03) -> Malla:
    """Pelo que asoma por debajo de la gorra: nuca y patillas."""
    return bloque(0.492, 1.27 - abajo, 0.27, color, 0.11, 1, (0, abajo, -0.095))


def tapias() -> Figura:
    """El veterano de las celdas: bigotón, canoso, barrigón y con el manojo de llaves en la correa."""
    return guardia('piel_media', 'pelo_negro', [_pelo('pelo_cano'), bigote('pelo_negro'), boca(0.06, 1.004, -0.006, grueso=0.014)],
                   ancho=1.06, barriga=0.045, grosor=1.06, llaves=True, ceja=0.25)


def bermudez() -> Figura:
    """La que manda en el comedor: moño rojo de tintura, boca pintada y un pan decomisado en el bolsillo."""
    monio = [esfera(0.105, 'pelo_rojo', 10, (0, 1.10, -0.275)),
             torno([(0.07, -0.02), (0.090, 0), (0.07, 0.02)], CAMUFLADO[0], 10).girar('x', 90).mover(0, 1.10, -0.215)]
    f = guardia(mezclar('piel_clara', 'piel_media', 0.45), 'pelo_rojo', [
        _pelo('pelo_rojo', 0.97), monio, boca(0.10, 1.018, -0.008, 'rojo', 0.024),
        esfera(0.026, 'mostaza', 6).metal(0.7).mover(0.250, 1.040, 0.012).simetrica()], pestanas=True, ceja=0.20)
    pan = unir(calcar(f.partes['torso'], plana(redondeado(0.098, 0.150, 0.690, 0.785, 0.022), 'madera_clara'), 7),
               calcar(f.partes['torso'], unir([raya(0.106, y, 0.142, y + 0.012, 'crema', 0.009) for y in (0.735, 0.758)]), 8))
    return f.sumar('torso', pan)


def quinones() -> Figura:
    """El nuevo: flaco, orejón, con la gorra grande y ladeada, y ojeras de turno doble."""
    piel = 'piel_clara'
    ojera = trazo([(0.060, OJOS - 0.044), (0.098, OJOS - 0.060), (0.136, OJOS - 0.044)], 0.018, mezclar(piel, 'morado', 0.55), 2)
    parpado = pintar([(0.056, OJOS + 0.012), (0.140, OJOS + 0.012), (0.132, OJOS + 0.040), (0.098, OJOS + 0.052), (0.064, OJOS + 0.040)],
                     oscurecer(piel, 0.10), 4)
    return guardia(piel, 'pelo_castano', [_pelo('pelo_castano'), unir(ojera, parpado).simetrica(), boca(0.07, 1.020, -0.004)],
                   ancho=0.90, grosor=0.90, talla=1.06, ladeo=-7, ceja=-0.25, orejas=1.35)


def pulido() -> Figura:
    """El del patio: gafas de aviador, pecho ancho y medallas que se compró él mismo."""
    lente = [(0.030, OJOS + 0.034), (0.165, OJOS + 0.034), (0.168, OJOS - 0.004), (0.140, OJOS - 0.046), (0.085, OJOS - 0.050), (0.042, OJOS - 0.020)]
    gafas = unir(pintar(lente, 'tinta', 3).metal(0.6), trazo([(0.060, OJOS + 0.004), (0.080, OJOS + 0.020), (0.100, OJOS + 0.022)], 0.012, 'celeste', 4),
                 tubo([(0.160, OJOS + 0.026, 0.195), (0.222, OJOS + 0.022, 0.13), (0.240, OJOS + 0.012, 0.0)], 0.012, 'mostaza', 4)).simetrica()
    puente = pintar([(-0.168, OJOS + 0.032), (0.168, OJOS + 0.032), (0.168, OJOS + 0.046), (-0.168, OJOS + 0.046)], 'mostaza', 4)
    f = guardia('piel_oscura', 'pelo_negro', [_pelo('pelo_negro', 1.06), gafas, puente, boca(0.10, 1.018, -0.010, '#3f1c18')],
                ancho=1.10, grosor=1.16, ojos=False, ceja=0.15)
    for x, cinta in ((0.095, 'rojo'), (0.150, 'verde')):
        f.sumar('torso', calcar(f.partes['torso'], plana(redondeado(x - 0.018, x + 0.018, 0.655, 0.690, 0.004), cinta), 2),
                calcar(f.partes['torso'], plana(_circulo(x, 0.640, 0.020, 12), 'mostaza'), 3).metal(0.5))
    return f


def rincon() -> Figura:
    """El de la tierra de nadie: viejo y de barba blanca."""
    barba = [(-0.185, 1.085), (-0.130, 1.050), (-0.060, 1.060), (0, 1.050), (0.060, 1.060), (0.130, 1.050), (0.185, 1.085), (0.165, 0.990),
             (0.095, 0.938), (0, 0.922), (-0.095, 0.938), (-0.165, 0.990)]
    return guardia(mezclar('piel_media', 'piel_morena', 0.4), 'pelo_cano', [
        _pelo('pelo_cano', 0.98), pintar(barba, 'pelo_cano', 2), ovalo(0, 1.012, 0.034, 0.012, '#6b2428', 4)], ancho=1.02, barriga=0.025)


MODELOS = {
    'guardia_tapias': tapias, 'guardia_bermudez': bermudez, 'guardia_quinones': quinones,
    'guardia_pulido': pulido, 'guardia_rincon': rincon,
}
