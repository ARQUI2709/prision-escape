"""Modelado 3D en Python: primitivas con bordes suaves, transformaciones y color por vértice.

Unidades: 1 = una casilla. Ejes: x derecha (este), y arriba, z hacia abajo del mapa (sur).
El origen de un modelo es el centro de su casilla a ras de piso. El frente mira a +z.
Toda primitiva nace centrada en x y z, con la base en y = 0, y acepta `en=(x, y, z)` para ubicarla.
Las mallas no cambian: cada operación devuelve una nueva, y se unen con `+` o `unir(...)`.
"""
import math
from pathlib import Path

import numpy as np

from .paleta import a_rgb

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / 'recursos' / 'bungee-latin-400-normal.woff2'
ANGULO_SUAVE = 50       # las caras que se doblan menos que esto se ven continuas


class Malla:
    """Triángulos sueltos: p (n,3,3) posición, c (n,3,3) color, b (n,3) brillo propio, m (n,3) reflejo."""

    def __init__(self, p, c, b=None, m=None, angulo=None):
        self.p = np.asarray(p, dtype=np.float64).reshape(-1, 3, 3)
        n = len(self.p)
        self.c = np.broadcast_to(np.asarray(c, dtype=np.float64), (n, 3, 3)).copy()
        self.b = np.zeros((n, 3)) if b is None else np.broadcast_to(np.asarray(b, dtype=np.float64), (n, 3)).copy()
        self.m = np.zeros((n, 3)) if m is None else np.broadcast_to(np.asarray(m, dtype=np.float64), (n, 3)).copy()
        self.a = np.full(n, ANGULO_SUAVE if angulo is None else angulo, dtype=np.float64)

    def __len__(self):
        return len(self.p)

    def __add__(self, otra):
        return unir(self, otra)

    def __radd__(self, otra):
        return self if otra == 0 else unir(otra, self)

    def _con(self, **cambios):
        nueva = Malla.__new__(Malla)
        for campo in 'pcbma':
            setattr(nueva, campo, cambios.get(campo, getattr(self, campo)).copy())
        return nueva

    # --- transformaciones ---
    def mover(self, x=0.0, y=0.0, z=0.0):
        return self._con(p=self.p + np.array([x, y, z]))

    def girar(self, eje: str, grados: float, centro=(0, 0, 0)):
        """Giro alrededor de 'x', 'y' o 'z'. En 'y', +90 lleva el frente (+z) hacia +x."""
        t = math.radians(grados)
        s, k = math.sin(t), math.cos(t)
        r = {'x': [[1, 0, 0], [0, k, -s], [0, s, k]],
             'y': [[k, 0, s], [0, 1, 0], [-s, 0, k]],
             'z': [[k, -s, 0], [s, k, 0], [0, 0, 1]]}[eje]
        centro = np.array(centro, dtype=float)
        return self._con(p=(self.p - centro) @ np.array(r).T + centro)

    def escalar(self, x=1.0, y=None, z=None, centro=(0, 0, 0)):
        """Con un solo número escala parejo."""
        if y is None and z is None:
            y = z = x
        factor = np.array([x, 1 if y is None else y, 1 if z is None else z], dtype=float)
        centro = np.array(centro, dtype=float)
        p = (self.p - centro) * factor + centro
        return self._volteada(p) if np.prod(factor) < 0 else self._con(p=p)

    def _volteada(self, p):
        return self._con(p=p[:, ::-1], c=self.c[:, ::-1], b=self.b[:, ::-1], m=self.m[:, ::-1])

    def espejo(self, eje='x'):
        return self.escalar(*{'x': (-1, 1, 1), 'y': (1, -1, 1), 'z': (1, 1, -1)}[eje])

    def simetrica(self, eje='x'):
        """La malla más su reflejo."""
        return self + self.espejo(eje)

    def deformar(self, funcion):
        """`funcion(x, y, z)` recibe arreglos y devuelve los tres nuevos."""
        x, y, z = funcion(self.p[..., 0], self.p[..., 1], self.p[..., 2])
        return self._con(p=np.stack([np.broadcast_to(v, self.p.shape[:2]) for v in (x, y, z)], axis=-1))

    def afinar(self, arriba: float, abajo=1.0):
        """Escala x y z según la altura: `abajo` en la base y `arriba` en la punta."""
        y0, y1 = self.p[..., 1].min(), self.p[..., 1].max()

        def f(x, y, z):
            k = abajo + (arriba - abajo) * (y - y0) / max(1e-9, y1 - y0)
            return x * k, y, z * k
        return self.deformar(f)

    # --- color ---
    def pintar(self, color):
        return self._con(c=np.broadcast_to(a_rgb(color), self.p.shape))

    def degradado(self, abajo, arriba, y0=None, y1=None):
        """Mezcla de color según la altura."""
        y = self.p[..., 1]
        y0, y1 = y.min() if y0 is None else y0, y.max() if y1 is None else y1
        t = np.clip((y - y0) / max(1e-9, y1 - y0), 0, 1)[..., None]
        return self._con(c=np.array(a_rgb(abajo)) * (1 - t) + np.array(a_rgb(arriba)) * t)

    def manchar(self, fuerza=0.05, semilla=1):
        """Varía un poco el tono de cada cara, para que no se vea plástica."""
        azar = np.random.default_rng(semilla).uniform(-fuerza, fuerza, len(self))
        return self._con(c=np.clip(self.c + azar[:, None, None], 0, 1))

    def brillar(self, fuerza=1.0):
        """Luz propia (0 a 1): no la apaga la noche. Para bombillos, pantallas y ventanas prendidas."""
        return self._con(b=np.full_like(self.b, fuerza))

    def metal(self, fuerza=0.6):
        """Reflejo del sol (0 a 1). Metal pulido 0.6 a 1; plástico o loza 0.2 a 0.4."""
        return self._con(m=np.full_like(self.m, fuerza))

    def facetar(self):
        """Aristas marcadas: cada cara con su propia luz."""
        return self._con(a=np.zeros(len(self)))

    # --- medidas ---
    def caja_limite(self):
        return self.p.reshape(-1, 3).min(0), self.p.reshape(-1, 3).max(0)

    def subdividir(self, lado: float):
        """Parte los triángulos con aristas más largas que `lado`: hace falta para que la sombra de contacto se note."""
        malla = self
        for _ in range(12):
            p = malla.p
            largos = np.stack([np.linalg.norm(p[:, (i + 1) % 3] - p[:, i], axis=1) for i in range(3)], 1)
            peor = largos.argmax(1)
            grandes = largos.max(1) > lado
            if not grandes.any():
                break
            i = np.arange(len(p))[grandes]
            k0, k1, k2 = peor[grandes], (peor[grandes] + 1) % 3, (peor[grandes] + 2) % 3
            campos = {}
            for campo in 'pcbm':
                v = getattr(malla, campo)
                a, b, c = v[i, k0], v[i, k1], v[i, k2]
                medio = (a + b) / 2
                campos[campo] = np.concatenate([v[~grandes], np.stack([a, medio, c], 1), np.stack([medio, b, c], 1)])
            campos['a'] = np.concatenate([malla.a[~grandes], malla.a[grandes], malla.a[grandes]])
            malla = malla._con(**campos)
        return malla


def unir(*mallas) -> Malla:
    """Une mallas sueltas o listas de mallas."""
    planas = []
    for m in mallas:
        planas += [x for x in m if x is not None] if isinstance(m, (list, tuple)) else [] if m is None or m == 0 else [m]
    planas = [m for m in planas if len(m)]
    if not planas:
        return Malla(np.zeros((0, 3, 3)), np.zeros((0, 3, 3)))
    nueva = Malla.__new__(Malla)
    for campo in 'pcbma':
        setattr(nueva, campo, np.concatenate([getattr(m, campo) for m in planas]))
    return nueva


def repetir(malla: Malla, veces: int, x=0.0, y=0.0, z=0.0) -> Malla:
    """`veces` copias, cada una corrida (x, y, z) respecto a la anterior; la primera queda en su sitio."""
    return unir([malla.mover(x * i, y * i, z * i) for i in range(veces)])


def alrededor(malla: Malla, veces: int, grados=360.0) -> Malla:
    """Copias giradas en torno al eje vertical."""
    return unir([malla.girar('y', grados * i / veces) for i in range(veces)])


# ---------------------------------------------------------------- primitivas

def _de_indices(vertices, caras, color, angulo=None) -> Malla:
    v = np.asarray(vertices, dtype=float)
    return Malla(v[np.asarray(caras, dtype=int)], a_rgb(color), angulo=angulo)


def _cuadros(cuadros):
    return [t for a, b, c, d in cuadros for t in ((a, b, c), (a, c, d))]


def caja(ancho, alto, fondo, color, bisel=0.02, en=(0, 0, 0)) -> Malla:
    """Caja con las aristas biseladas. 44 triángulos; con bisel=0, 12."""
    hx, hy, hz = ancho / 2, alto / 2, fondo / 2
    r = min(bisel, hx * 0.95, hy * 0.95, hz * 0.95)
    vertices, indice, caras = [], {}, []

    def vertice(sx, sy, sz, eje):
        clave = (sx, sy, sz, eje if r > 0 else 0)
        if clave not in indice:
            indice[clave] = len(vertices)
            vertices.append((sx * (hx - (0 if eje == 0 else r)), sy * (hy - (0 if eje == 1 else r)),
                             sz * (hz - (0 if eje == 2 else r))))
        return indice[clave]

    def cuadro(puntos, normal):
        a, b, c = (np.array(vertices[i]) for i in puntos[:3])
        if np.dot(np.cross(b - a, c - a), normal) < 0:
            puntos = puntos[::-1]
        caras.extend((puntos[0], puntos[i], puntos[i + 1]) for i in range(1, len(puntos) - 1))

    lados = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for eje in range(3):
        u, v = [e for e in range(3) if e != eje]
        for s in (-1, 1):
            puntos = []
            for su, sv in lados:
                signo = [0, 0, 0]
                signo[eje], signo[u], signo[v] = s, su, sv
                puntos.append(vertice(*signo, eje))
            normal = [0, 0, 0]
            normal[eje] = s
            cuadro(puntos, normal)
        if r > 0:
            for su, sv in lados:       # las 4 aristas paralelas a este eje
                puntos = []
                for s, cara in ((-1, u), (1, u), (1, v), (-1, v)):
                    signo = [0, 0, 0]
                    signo[eje], signo[u], signo[v] = s, su, sv
                    puntos.append(vertice(*signo, cara))
                normal = [0, 0, 0]
                normal[u], normal[v] = su, sv
                cuadro(puntos, normal)
    if r > 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    cuadro([vertice(sx, sy, sz, e) for e in range(3)], (sx, sy, sz))
    return _de_indices(vertices, caras, color).mover(en[0], en[1] + hy, en[2])


def bloque(ancho, alto, fondo, color, radio=0.08, vueltas=2, en=(0, 0, 0)) -> Malla:
    """Caja de esquinas redondas: cabezas, cojines, cuerpos. 108 triángulos con vueltas=1, 300 con 2, 588 con 3."""
    mitades = np.array([ancho, alto, fondo]) / 2
    r = min(radio, *(mitades * 0.999))
    dentro = mitades - r
    k = vueltas + 1
    u = np.concatenate([np.linspace(-1, 0, k), np.linspace(0, 1, k)])
    u = np.tan(u * math.pi / 4)
    signo = np.concatenate([-np.ones(k), np.ones(k)])
    n = 2 * k
    vertices, caras = [], []
    for eje in range(3):
        a, b = (eje + 1) % 3, (eje + 2) % 3
        for s in (-1, 1):
            base = len(vertices)
            for i in range(n):
                for j in range(n):
                    d, g = np.zeros(3), np.zeros(3)
                    d[eje], d[a], d[b] = s, u[i], u[j]
                    g[eje], g[a], g[b] = s, signo[i], signo[j]
                    vertices.append(d / np.linalg.norm(d) * r + g * dentro)
            for i in range(n - 1):
                for j in range(n - 1):
                    q = [base + i * n + j, base + (i + 1) * n + j, base + (i + 1) * n + j + 1, base + i * n + j + 1]
                    caras += _cuadros([q if s > 0 else q[::-1]])
    malla = _de_indices(vertices, caras, color, 80)
    return _sin_vacios(malla).mover(en[0], en[1] + alto / 2, en[2])


def _sin_vacios(malla: Malla) -> Malla:
    area = np.linalg.norm(np.cross(malla.p[:, 1] - malla.p[:, 0], malla.p[:, 2] - malla.p[:, 0]), axis=1)
    bien = area > 1e-9
    return malla._con(**{campo: getattr(malla, campo)[bien] for campo in 'pcbma'})


def torno(perfil, color, lados=16, en=(0, 0, 0), angulo=None) -> Malla:
    """Sólido de revolución. `perfil` son puntos (radio, altura) de abajo hacia arriba; radio 0 cierra la punta."""
    vertices, caras = [], []
    for radio, alto in perfil:
        for i in range(lados):
            t = 2 * math.pi * i / lados
            vertices.append((radio * math.sin(t), alto, radio * math.cos(t)))
    for fila in range(len(perfil) - 1):
        for i in range(lados):
            j = (i + 1) % lados
            caras += _cuadros([(fila * lados + i, fila * lados + j, (fila + 1) * lados + j, (fila + 1) * lados + i)])
    return _sin_vacios(_de_indices(vertices, caras, color, angulo)).mover(*en)


def cilindro(radio, alto, color, lados=16, bisel=0.015, arriba=None, en=(0, 0, 0)) -> Malla:
    """Cilindro vertical con tapas. `arriba` es el radio de la punta, si es distinto (cono truncado; 0 = cono)."""
    punta = radio if arriba is None else arriba
    r = min(bisel, radio * 0.6, alto * 0.45)
    r2 = min(r, punta * 0.6)
    if r <= 0:
        perfil = [(0, 0), (radio, 0), (punta, alto), (0, alto)]
    else:
        perfil = [(0, 0), (radio - r, 0), (radio, r), (punta, alto - r2), (punta - r2, alto), (0, alto)]
    return torno(perfil, color, lados, en)


def esfera(radio, color, lados=12, en=(0, 0, 0), corte=0.0) -> Malla:
    """`en` es el centro. `corte` de 0 a 1 quita esa parte por abajo (0.5 = media esfera, con tapa plana)."""
    filas = max(4, lados // 2 + 1)
    perfil = []
    for i in range(filas + 1):
        t = math.pi * (corte + (1 - corte) * i / filas)
        perfil.append((radio * math.sin(t), -radio * math.cos(t)))
    if corte > 0:
        perfil.insert(0, (0, perfil[0][1]))
    return torno(perfil, color, lados, en, 80 if corte == 0 else None)


def elipsoide(rx, ry, rz, color, lados=12, en=(0, 0, 0), corte=0.0) -> Malla:
    return esfera(1, color, lados, corte=corte).escalar(rx, ry, rz).mover(*en)


def capsula(radio, alto, color, lados=10, en=(0, 0, 0)) -> Malla:
    """`alto` total, con las puntas redondas. Brazos, dedos, almohadas."""
    vueltas = max(2, lados // 4)
    abajo = [(radio * math.sin(t), radio - radio * math.cos(t)) for t in np.linspace(0, math.pi / 2, vueltas + 1)]
    arriba = [(r, alto - y) for r, y in reversed(abajo)]
    return torno(abajo + arriba, color, lados, en, 80)


def aro(radio, grueso, color, lados=16, vueltas=8, en=(0, 0, 0)) -> Malla:
    """Dona acostada (eje vertical). `grueso` es el radio del tubo; `en` es el centro."""
    vertices, caras = [], []
    for i in range(lados):
        t = 2 * math.pi * i / lados
        for j in range(vueltas):
            f = 2 * math.pi * j / vueltas
            r = radio + grueso * math.cos(f)
            vertices.append((r * math.sin(t), grueso * math.sin(f), r * math.cos(t)))
    for i in range(lados):
        for j in range(vueltas):
            a, b = ((i + 1) % lados) * vueltas, i * vueltas
            k = (j + 1) % vueltas
            caras += _cuadros([(b + j, a + j, a + k, b + k)])
    return _de_indices(vertices, caras, color, 80).mover(*en)


def tubo(puntos, radio, color, lados=8, cerrado=False) -> Malla:
    """Tubo que pasa por `puntos` (x, y, z): barandas, manijas, cables, alambre."""
    puntos = np.asarray(puntos, dtype=float)
    n = len(puntos)
    direcciones = []
    for i in range(n):
        antes = puntos[i - 1] if i or cerrado else puntos[0]
        luego = puntos[(i + 1) % n] if i < n - 1 or cerrado else puntos[-1]
        d = luego - antes
        direcciones.append(d / max(1e-9, np.linalg.norm(d)))
    ref = np.array([0, 1, 0]) if abs(direcciones[0][1]) < 0.9 else np.array([1, 0, 0])
    vertices, caras = [], []
    for punto, d in zip(puntos, direcciones):
        lado = np.cross(ref, d)
        if np.linalg.norm(lado) < 1e-3:
            lado = np.cross([0, 0, 1], d)
        lado /= np.linalg.norm(lado)
        otro = np.cross(d, lado)
        ref = otro
        for j in range(lados):
            t = 2 * math.pi * j / lados
            vertices.append(punto + (lado * math.cos(t) + otro * math.sin(t)) * radio)
    for i in range(n if cerrado else n - 1):
        a, b = i * lados, ((i + 1) % n) * lados
        for j in range(lados):
            k = (j + 1) % lados
            caras += _cuadros([(a + j, a + k, b + k, b + j)])
    if not cerrado:
        for fila, orden in ((0, -1), (n - 1, 1)):
            tapa = [fila * lados + j for j in range(lados)][::orden]
            caras += [(tapa[0], tapa[i], tapa[i + 1]) for i in range(1, lados - 1)]
    return _de_indices(vertices, caras, color)


def _area(poligono):
    x, y = np.asarray(poligono, dtype=float).T
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def extruir(contorno, fondo, color, huecos=(), bisel=0.0, en=(0, 0, 0)) -> Malla:
    """Silueta plana (x, y) con grosor `fondo` en z, centrada en z. `huecos` son contornos que se recortan."""
    import mapbox_earcut
    anillos = [np.asarray(contorno, dtype=float)] + [np.asarray(h, dtype=float) for h in huecos]
    anillos = [a if (_area(a) > 0) == (i == 0) else a[::-1] for i, a in enumerate(anillos)]
    bisel = min(bisel, fondo * 0.45)

    def tapa(anillos_xy, z, frente):
        plano = np.concatenate(anillos_xy)
        t = mapbox_earcut.triangulate_float64(plano, np.cumsum([len(a) for a in anillos_xy]).astype(np.uint32))
        t = np.asarray(t, dtype=int).reshape(-1, 3)
        v = np.column_stack([plano, np.full(len(plano), z)])[t]
        n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 2]
        malos = (n > 0) != frente
        v[malos] = v[malos][:, ::-1]
        return v

    chicos = [_encoger(a, bisel) for a in anillos] if bisel > 0 else anillos
    piezas = [tapa(chicos, fondo / 2, True), tapa(chicos, -fondo / 2, False)]
    niveles = [(chicos, fondo / 2), (anillos, fondo / 2 - bisel), (anillos, -fondo / 2 + bisel), (chicos, -fondo / 2)]
    if bisel <= 0:
        niveles = niveles[1:3]
    for (a0, z0), (a1, z1) in zip(niveles, niveles[1:]):
        for r0, r1 in zip(a0, a1):
            p0, p1 = np.column_stack([r0, np.full(len(r0), z0)]), np.column_stack([r1, np.full(len(r1), z1)])
            q0, q1 = np.roll(p0, -1, 0), np.roll(p1, -1, 0)
            piezas += [np.stack([p0, p1, q1], 1), np.stack([p0, q1, q0], 1)]
    return _sin_vacios(Malla(np.concatenate(piezas), a_rgb(color), angulo=40)).mover(*en)


def _encoger(anillo, cuanto):
    antes, luego = np.roll(anillo, 1, 0), np.roll(anillo, -1, 0)
    e0, e1 = anillo - antes, luego - anillo
    n0 = np.column_stack([-e0[:, 1], e0[:, 0]]) / np.maximum(1e-9, np.linalg.norm(e0, axis=1))[:, None]
    n1 = np.column_stack([-e1[:, 1], e1[:, 0]]) / np.maximum(1e-9, np.linalg.norm(e1, axis=1))[:, None]
    n = n0 + n1
    largo = np.maximum(0.5, np.sum(n * n0, axis=1))
    return anillo + n / largo[:, None] * cuanto


def plano(ancho, fondo, color, en=(0, 0, 0)) -> Malla:
    """Rectángulo acostado que mira hacia arriba."""
    x, z = ancho / 2, fondo / 2
    return _de_indices([(-x, 0, -z), (-x, 0, z), (x, 0, z), (x, 0, -z)], [(0, 1, 2), (0, 2, 3)], color).mover(*en)


def mancha(radio, color, puntas=9, irregular=0.25, semilla=1, en=(0, 0, 0)) -> Malla:
    """Charco o parche acostado de borde irregular."""
    azar = np.random.default_rng(semilla)
    t = np.arange(puntas) * 2 * math.pi / puntas
    r = radio * (1 + azar.uniform(-irregular, irregular, puntas))
    v = [(0, 0, 0)] + [(a * math.sin(f), 0, a * math.cos(f)) for a, f in zip(r, t)]
    return _de_indices(v, [(0, i + 1, (i + 1) % puntas + 1) for i in range(puntas)], color).mover(*en)


_fuente = None


def texto(letras: str, alto: float, color, grueso=0.02, en=(0, 0, 0)) -> Malla:
    """Letrero de pie que mira a +z, centrado en x, con la base en y = 0. `alto` es la altura de la mayúscula."""
    global _fuente
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    if _fuente is None:
        _fuente = TTFont(FUENTE)
    glifos, mapa = _fuente.getGlyphSet(), _fuente.getBestCmap()
    k = alto / _fuente['OS/2'].sCapHeight
    x, piezas = 0.0, []
    for letra in letras:
        nombre = mapa.get(ord(letra))
        if nombre is None:
            raise ValueError(f'La tipografía no tiene «{letra}»')
        pluma = DecomposingRecordingPen(glifos)
        glifos[nombre].draw(pluma)
        anillos = [a for a in _aplanar(pluma.value) if len(a) > 2 and abs(_area(a)) > 1]
        for contorno, huecos in _agrupar(anillos):
            corrido = [(np.asarray(a) + (x, 0)) * k for a in [contorno] + huecos]
            piezas.append(extruir(corrido[0], grueso, color, corrido[1:]))
        x += glifos[nombre].width
    return unir(piezas).mover(-x * k / 2, 0, 0).mover(*en)


def _aplanar(ordenes, pasos=2):
    anillos, actual = [], []
    for orden, puntos in ordenes:
        if orden == 'moveTo':
            actual = [puntos[0]]
        elif orden == 'lineTo':
            actual.append(puntos[0])
        elif orden == 'curveTo':
            p0 = np.array(actual[-1], dtype=float)
            p1, p2, p3 = (np.array(q, dtype=float) for q in puntos)
            for t in np.linspace(0, 1, pasos + 1)[1:]:
                s = 1 - t
                actual.append(tuple(s**3 * p0 + 3 * s * s * t * p1 + 3 * s * t * t * p2 + t**3 * p3))
        elif orden == 'qCurveTo':
            fuera = [np.array(q, dtype=float) for q in puntos]
            for i in range(len(fuera) - 1):
                p0, p1 = np.array(actual[-1], dtype=float), fuera[i]
                p2 = fuera[i + 1] if i == len(fuera) - 2 else (fuera[i] + fuera[i + 1]) / 2
                for t in np.linspace(0, 1, pasos + 1)[1:]:
                    s = 1 - t
                    actual.append(tuple(s * s * p0 + 2 * s * t * p1 + t * t * p2))
        elif orden in ('closePath', 'endPath'):
            limpio = [q for i, q in enumerate(actual) if np.hypot(*(np.subtract(q, actual[i - 1]))) > 0.5]
            anillos.append(limpio)
            actual = []
    return anillos


def _agrupar(anillos):
    """Empareja cada contorno con los huecos que tiene adentro."""
    def adentro(punto, anillo):
        x, y = punto
        dentro = False
        for (x0, y0), (x1, y1) in zip(anillo, anillo[1:] + anillo[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                dentro = not dentro
        return dentro
    grupos = []
    for a in sorted(anillos, key=lambda r: -abs(_area(r))):
        for contorno, huecos in grupos:
            if adentro(a[0], contorno) and not any(adentro(a[0], h) for h in huecos):
                huecos.append(a)
                break
        else:
            grupos.append((a, []))
    return grupos
