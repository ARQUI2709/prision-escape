"""Qué pieza 3D va en cada casilla: muros, pisos, puertas, muebles, decoración y subsuelo.

Aquí solo se decide; quien dibuja es escena/. Cada pieza tiene una clave, y ponerla otra vez la reemplaza.
"""
from juego.datos.mapa_patio4 import ALTO, ANCHO, CAMA, CHAZA, ESCONDITE, FILAS, HUECO, ROCAS, TAPAN_VISTA, ZONAS

SUPERFICIE, SUBSUELO = 0, 1
MUROS = '#M'
PUERTAS = {'D': 'puerta_celda', 'P': 'puerta_patio', 'G': 'puerta_guardias'}
MUEBLES = {
    'w': 'sanitario', 'k': 'cajon', 'r': 'caneca', 'm': 'mesa', 'h': 'banca', 'q': 'bandejas', 'f': 'barra',
    'o': 'estufa', 'n': 'alacena', 'b': 'banco_trabajo', 't': 'caja_herramientas', 'l': 'lavadora', 'e': 'estante',
    'd': 'ducha', 'a': 'archivador', 's': 'escritorio', 'p': 'pesas', 'j': 'banca_patio',
}
EMPALMAN = 'mhfbsj'             # tienen punta izquierda, centro y punta derecha
CONTRA_PARED = 'wkqontleads'    # el respaldo va contra el muro vecino
PISO_ZONA = {
    'celda_propia': 'celda', 'celda_ajena': 'celda', 'calabozo': 'celda', 'guardias': 'guardias', 'pasillo': 'pasillo',
    'transito': 'pasillo', 'lavanderia': 'lavanderia', 'comedor': 'comedor', 'cocina': 'cocina', 'taller': 'taller',
    'patio': 'patio',
}
PISOS_LIBRES = ('celda', 'taller', 'tierra', 'afuera', 'patio')
# Cuánto baja cada muro cuando le tapa la vista al jugador
CADA_PUNTAL = 3
HUNDE_MURO, HUNDE_EXTERIOR, HUNDE_TORRE = 1.02, 1.82, 5.0
CUELGA = 0.38                       # lo que cuelga del muro baja esto de más, para que no asome en el piso
HUNDE_PUERTA = 1.4                  # desaparece entera, pero solo abierta: cerrada hay que verla
TORRES = ((2.0, 3.0), (44.0, 3.0), (2.0, 42.0), (44.0, 42.0))
LUZ_REFLECTOR = ((2.0, 42.0), (44.0, 42.0))     # de qué torre sale cada reflector
# Lámparas que quedan prendidas: x, y, radio
LAMPARAS = (
    (8.5, 13, 3.8), (18.5, 13, 3.8), (27.5, 13, 4.0), (36, 13, 3.6), (27.5, 17.5, 2.8), (35, 17.5, 3.0),
    (9, 21, 3.4), (18, 21, 3.4), (27.5, 21.5, 3.4), (36, 21, 3.4), (29.5, 9.8, 3.6), (12, 24.5, 3.4),
    (35, 24.5, 3.4), (27, 28.5, 2.6),
    (45.0, 13.5, 3.4),      # faroles del portón
    (3.8, 3.8, 3.4), (42.2, 3.8, 3.4), (3.8, 40.2, 3.4), (42.2, 40.2, 3.4), (22.5, 3.8, 3),
)
VECINOS = ((0, -1, 1), (1, 0, 2), (0, 1, 4), (-1, 0, 8))        # dx, dy y su número en las variantes de muro y malla
RESPALDOS = ((0, -1, 0), (-1, 0, 90), (1, 0, 270), (0, 1, 180))    # muro vecino → giro del mueble


def caracter(x: int, y: int) -> str:
    if 0 <= x < ANCHO and 0 <= y < ALTO:
        return FILAS[y][x]
    return '~'


def _pisos_por_casilla() -> list:
    pisos = ['tierra'] * (ANCHO * ALTO)
    for zona, x0, y0, x1, y1 in reversed(ZONAS):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                pisos[y * ANCHO + x] = PISO_ZONA[zona]
    for y in range(ALTO):
        for x in range(ANCHO):
            if FILAS[y][x] == '~':
                pisos[y * ANCHO + x] = 'afuera'
    return pisos


def _con_detalle(x: int, y: int) -> int:
    """1 en unas pocas casillas, siempre las mismas: allí el piso tiene grieta, mancha o mata."""
    return 1 if (x * 73 + y * 151 + x * y * 7) % 23 < 4 else 0


def _giro_piso(piso: str, x: int, y: int) -> int:
    """Gira las casillas para que las grietas y las matas no se repitan. Las baldosas de cuadros solo dan media vuelta."""
    return (x * 31 + y * 17 + x * y * 5) % 4 * 90 if piso in PISOS_LIBRES else (x * 13 + y * 7) % 2 * 180


def _letras_planta() -> str:
    letras = []
    for fila in FILAS:
        for letra in fila:
            letras.append('1' if letra in TAPAN_VISTA else '2' if letra in MUEBLES or letra in 'cCz' else '0')
    return ''.join(letras)


def _lados(x: int, y: int, letras: str, si_esta: bool) -> int:
    """Suma los lados cuyo vecino está (o no) entre `letras`."""
    suma = 0
    for dx, dy, valor in VECINOS:
        if (caracter(x + dx, y + dy) in letras) == si_esta:
            suma += valor
    return suma


class Fondo:
    def __init__(self, escena):
        self.escena = escena
        self.pisos = _pisos_por_casilla()
        self.rocas = bytearray(ANCHO * ALTO)
        for x, y in ROCAS:
            self.rocas[y * ANCHO + x] = 1
        self.partida = None
        self.puertas = []

    # --- Cambios de la partida ---

    def usar_partida(self, partida):
        """Arma todo desde cero para una partida distinta."""
        self.partida = partida
        self.puertas = [(x, y) for x, y, _ in partida.mapa.puertas]
        self.escena.empezar(ANCHO, ALTO, _letras_planta(), ';'.join(['%s,%s,%s' % lampara for lampara in LAMPARAS]))
        self._recordar_estado()
        for y in range(ALTO):
            for x in range(ANCHO):
                self._armar_casilla(x, y)
                self._armar_subsuelo(x, y)
        for x, y in self.cavadas:
            self._armar_puntal(x, y)
        self._armar_camas()
        self._armar_adornos()
        for i, (x, y) in enumerate(self.puertas):
            self.escena.tapar(x, y, not self.abiertas[i])
        self.escena.terminar()

    def _recordar_estado(self):
        p = self.partida
        self.abiertas = [bool(p.mapa.puerta_abierta(x, y)) for x, y in self.puertas]
        self.cortes = list(p.mapa.cortes)
        self.cavadas = list(p.tunel.cavadas)
        self.hueco = self._modelo_hueco()
        self.camas = self._estado_camas()

    def _modelo_hueco(self) -> str:
        tunel = self.partida.tunel
        return 'hueco_tapado' if tunel.tapado else 'hueco_%d' % tunel.golpes

    def _estado_camas(self) -> list:
        """[x, y, niveles, muñeco abajo, muñeco arriba] de cada mueble de la celda propia."""
        muebles = []
        for cama in self.partida.camas:
            mueble = None
            for otro in muebles:
                if otro[0] == cama['x'] and otro[1] == cama['y']:
                    mueble = otro
            if mueble is None:
                mueble = [cama['x'], cama['y'], 1, False, False]
                muebles.append(mueble)
            mueble[2] = max(mueble[2], cama['nivel'] + 1)
            mueble[3 + cama['nivel']] = bool(cama['muneco'])
        return muebles

    def sincronizar(self):
        """Cambia solo las piezas distintas a la última vez."""
        p = self.partida
        for i, (x, y) in enumerate(self.puertas):
            abierta = bool(p.mapa.puerta_abierta(x, y))
            if abierta != self.abiertas[i]:
                self.abiertas[i] = abierta
                self.escena.tapar(x, y, not abierta)
                self._armar_puerta(x, y)
        if p.mapa.cortes != self.cortes:
            cambios = set(p.mapa.cortes) ^ set(self.cortes)
            self.cortes = list(p.mapa.cortes)
            for x, y in cambios:
                self._armar_malla(x, y)
        camas = self._estado_camas()
        if camas != self.camas:
            viejas, self.camas = self.camas, camas
            for vieja in viejas:
                self._poner('cama', vieja[0], vieja[1], '')
            self._armar_camas()
        hueco = self._modelo_hueco()
        if hueco != self.hueco:
            self.hueco = hueco
            self._poner('piso', HUECO[0], HUECO[1], hueco)
        if p.tunel.cavadas != self.cavadas:
            cambios = set(p.tunel.cavadas) ^ set(self.cavadas)
            self.cavadas = list(p.tunel.cavadas)
            for x, y in cambios:
                self._armar_subsuelo(x, y)
                for vx, vy in ((x, y), (x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)):
                    self._armar_puntal(vx, vy)

    # --- Piezas ---

    def _poner(self, clave: str, x: int, y: int, modelo: str, giro: int = 0, hunde: float = 0, capa: int = SUPERFICIE):
        self.escena.poner(capa, '%s:%d,%d' % (clave, x, y), modelo, x + 0.5, y + 0.5, giro, hunde, x + 0.5, y + 0.5)

    def _armar_casilla(self, x: int, y: int):
        letra = FILAS[y][x]
        if letra in MUROS:
            exterior = letra == 'M'
            self._poner('muro', x, y, '%s_%d' % ('muro_ext' if exterior else 'muro', _lados(x, y, MUROS, False)),
                        0, HUNDE_EXTERIOR if exterior else HUNDE_MURO)
            return
        if letra == 'H':
            self._poner('piso', x, y, self.hueco)
            return
        piso = self.pisos[y * ANCHO + x]
        self._poner('piso', x, y, 'piso_%s_%d' % (piso, _con_detalle(x, y)), _giro_piso(piso, x, y))
        if letra == '=':
            self._armar_malla(x, y)
        elif letra in PUERTAS:
            self._armar_puerta(x, y)
        elif letra in MUEBLES:
            self._armar_mueble(letra, x, y)
        elif letra == 'c' and (x, y) != CAMA:
            self._poner('mueble', x, y, 'cama')
        elif letra == 'z' and (x, y) == CHAZA:
            self._poner('mueble', x, y, 'chaza')

    def _armar_mueble(self, letra: str, x: int, y: int):
        modelo, giro = MUEBLES[letra], 0
        if (x, y) == ESCONDITE:
            modelo = 'cajon_propio'
        if letra in EMPALMAN:
            antes, despues = caracter(x - 1, y) == letra, caracter(x + 1, y) == letra
            modelo += '_centro' if antes and despues else '_der' if antes else '_izq'
        elif letra in CONTRA_PARED:
            for dx, dy, grados in RESPALDOS:
                if caracter(x + dx, y + dy) in MUROS:
                    giro = grados
                    break
        self._poner('mueble', x, y, modelo, giro)

    def _armar_puerta(self, x: int, y: int):
        modelo, hunde = PUERTAS[FILAS[y][x]], 0
        if self.partida.mapa.puerta_abierta(x, y):
            modelo, hunde = modelo + '_abierta', HUNDE_PUERTA
        vertical = caracter(x, y - 1) in MUROS and caracter(x, y + 1) in MUROS
        self._poner('puerta', x, y, modelo, 90 if vertical else 0, hunde)

    def _armar_malla(self, x: int, y: int):
        sigue = _lados(x, y, '=M', True)
        if self.partida.mapa.malla_cortada(x, y):
            self._poner('malla', x, y, 'malla_cortada', 90 if sigue & 5 == 5 else 0)
        else:
            self._poner('malla', x, y, 'malla_%d' % sigue)

    def _armar_camas(self):
        for x, y, niveles, abajo, arriba in self.camas:
            if niveles == 1:
                modelo = 'cama_muneco' if abajo else 'cama'
            elif abajo or arriba:
                modelo = 'litera_muneco_' + ('ambos' if abajo and arriba else 'abajo' if abajo else 'arriba')
            else:
                modelo = 'litera'
            self._poner('cama', x, y, modelo)

    def _armar_adornos(self):
        for i, (x, y) in enumerate(TORRES):
            self.escena.poner(SUPERFICIE, 'torre:%d' % i, 'torre', x, y, 0, HUNDE_TORRE, x, y)
        try:
            from juego.datos.decoracion import DE_AFUERA, DE_MURO, DE_PISO
        except ImportError:
            return
        for i, (modelo, x, y, giro) in enumerate(DE_PISO + DE_AFUERA):
            self.escena.poner(SUPERFICIE, 'adorno:%d' % i, modelo, x + 0.5, y + 0.5, giro, 0, x, y)
        for i, (modelo, x, y, giro) in enumerate(DE_MURO):
            hunde = CUELGA + (HUNDE_EXTERIOR if caracter(int(x + 0.5), int(y + 0.5)) == 'M' else HUNDE_MURO)
            en_x, en_y = (x + 0.5, y + 1) if giro == 0 else (x + 1, y + 0.5)
            self.escena.poner(SUPERFICIE, 'cuadro:%d' % i, modelo, en_x, en_y, giro, hunde, int(x + 0.5) + 0.5, int(y + 0.5) + 0.5)

    def _armar_subsuelo(self, x: int, y: int):
        """Bloques de tierra; encima, la planta de la cárcel dibujada para no perderse."""
        cavada = self.partida.tunel.es_cavada(x, y)
        if (x, y) == HUECO:
            modelo = 'tunel_escalera'
        elif cavada:
            modelo = 'tunel_%d' % _con_detalle(x + 9, y + 5)
        elif self.rocas[y * ANCHO + x]:
            modelo = 'tierra_roca'
        else:
            modelo = 'tierra_%d' % _con_detalle(x + 9, y + 5)
        self._poner('suelo', x, y, modelo, 0, 0, SUBSUELO)
        letra = FILAS[y][x]
        plano = 'plano_muro' if letra in MUROS else 'plano_malla' if letra == '=' else 'plano_puerta' if letra in PUERTAS else ''
        if plano:
            self._poner('plano', x, y, '' if cavada else plano, 0, 0, SUBSUELO)

    def _armar_puntal(self, x: int, y: int):
        """Marco de madera cada tanto, solo en tramos rectos: en una esquina taparía el paso."""
        es = self.partida.tunel.es_cavada
        derecho, bajando = es(x - 1, y) and es(x + 1, y), es(x, y - 1) and es(x, y + 1)
        cabe = es(x, y) and (x, y) != HUECO and derecho != bajando and (x + 2 * y) % CADA_PUNTAL == 0
        self._poner('puntal', x, y, 'puntal' if cabe else '', 0 if derecho else 90, 0, SUBSUELO)
