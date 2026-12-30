"""Convierte los modelos a lo que carga el juego: sombra de contacto por vértice, normales suaves y datos compactos."""
import gzip
import hashlib
import json
import pickle
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .humano import HUESOS, Figura
from .malla import RAIZ, unir

FAMILIAS = ('escenario', 'muebles', 'decoracion', 'objetos', 'presos', 'guardias')
ESCALA = 2048               # posiciones en enteros de 16 bits: 1/2048 de casilla, hasta ±16
RAYOS = 40
ALCANCE = 0.55              # hasta dónde oscurece un objeto a otro
SOMBRA = np.array([0.40, 0.36, 0.50])       # a qué color tiende lo encerrado
CACHE = Path.home() / '.cache' / 'patio4_arte3d'


def _normales(malla):
    """Normal de cada esquina: promedio por área de las caras vecinas que se doblan menos que el ángulo de la malla."""
    p = malla.p
    cruz = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    cara = cruz / np.maximum(1e-12, np.linalg.norm(cruz, axis=1))[:, None]
    claves = np.round(p.reshape(-1, 3) * 4000).astype(np.int64)
    _, grupo = np.unique(claves, axis=0, return_inverse=True)
    grupo = grupo.reshape(-1)
    orden = np.argsort(grupo, kind='stable')
    cortes = np.flatnonzero(np.diff(grupo[orden])) + 1
    normales = np.zeros((len(grupo), 3))
    for esquinas in np.split(orden, cortes):
        caras = esquinas // 3
        n = cara[caras]
        cerca = n @ n.T >= np.cos(np.radians(np.minimum(malla.a[caras][:, None], malla.a[caras][None])) + 1e-6)
        np.fill_diagonal(cerca, True)
        suma = cerca.astype(float) @ cruz[caras]
        largo = np.linalg.norm(suma, axis=1)
        normales[esquinas] = np.where(largo[:, None] > 1e-12, suma / np.maximum(1e-12, largo)[:, None], n)
    return normales.reshape(-1, 3, 3)


def _hemisferio():
    i = np.arange(RAYOS) + 0.5
    r, t = np.sqrt(i / RAYOS), i * 2.399963
    return np.column_stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - r * r)]).astype(np.float32)


def _sombra(puntos, normales, triangulos, con_piso) -> np.ndarray:
    """Parte del cielo tapada (0 a 1) para cada punto."""
    direcciones = _hemisferio()
    ref = np.where(np.abs(normales[:, [1]]) < 0.9, [[0, 1, 0]], [[1, 0, 0]])
    u = np.cross(ref, normales)
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(normales, u)
    orden = np.lexsort(np.floor(puntos / 0.25).T)
    a = triangulos[:, 0].astype(np.float32)
    e1 = (triangulos[:, 1] - triangulos[:, 0]).astype(np.float32)
    e2 = (triangulos[:, 2] - triangulos[:, 0]).astype(np.float32)
    bajo, alto = triangulos.min(1), triangulos.max(1)
    tapado = np.zeros(len(puntos))
    for parte in np.array_split(orden, max(1, len(orden) // 24)):
        o = puntos[parte] + normales[parte] * 0.006
        cerca = np.all((bajo <= o.max(0) + ALCANCE) & (alto >= o.min(0) - ALCANCE), axis=1)
        d = (direcciones[None, :, 0:1] * u[parte][:, None] + direcciones[None, :, 1:2] * v[parte][:, None]
             + direcciones[None, :, 2:3] * normales[parte][:, None]).reshape(-1, 3).astype(np.float32)
        o = np.repeat(o, RAYOS, axis=0).astype(np.float32)
        lejos = np.full(len(o), np.inf, dtype=np.float32)
        if cerca.any():
            A, E1, E2 = a[cerca], e1[cerca], e2[cerca]
            h = np.cross(d[:, None], E2[None])
            det = np.einsum('ijk,jk->ij', h, E1)
            with np.errstate(divide='ignore', invalid='ignore'):
                f = 1 / det
                s = o[:, None] - A[None]
                uu = f * np.einsum('ijk,ijk->ij', s, h)
                q = np.cross(s, E1[None])
                vv = f * np.einsum('ijk,ik->ij', q, d)
                t = f * np.einsum('ijk,jk->ij', q, E2)
            golpe = (np.abs(det) > 1e-9) & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-4)
            lejos = np.where(golpe, t, np.inf).min(1)
        if con_piso:
            with np.errstate(divide='ignore', invalid='ignore'):
                t = np.where(d[:, 1] < -1e-4, -o[:, 1] / d[:, 1], np.inf)
            lejos = np.minimum(lejos, np.where(t > 0, t, np.inf))
        peso = np.clip(1 - lejos / ALCANCE, 0, 1) ** 0.7
        tapado[parte] = peso.reshape(-1, RAYOS).mean(1)
    return tapado


def preparar(modelo, sombra=True, con_piso=True) -> dict:
    """Arreglos listos para guardar de una Malla o una Figura."""
    if isinstance(modelo, Figura):
        partes, huesos = [], []
        for i, hueso in enumerate(HUESOS):
            partes.append(modelo.partes[hueso])
            huesos.append(np.full(len(modelo.partes[hueso]) * 3, i))
        malla, hueso = unir(partes), np.concatenate(huesos)
    else:
        malla, hueso = modelo, np.zeros(len(modelo) * 3, dtype=int)
    n = _normales(malla).reshape(-1, 3)
    p, c = malla.p.reshape(-1, 3), malla.c.reshape(-1, 3)
    datos = np.column_stack([np.round(p * ESCALA), hueso, np.round(n * 127), np.round(malla.b.reshape(-1) * 127),
                             np.round(np.clip(c, 0, 1) * 255), np.round(malla.m.reshape(-1) * 255)]).astype(np.int32)
    unicos, indices = np.unique(datos, axis=0, return_inverse=True)
    indices = indices.reshape(-1, 3)
    if sombra and len(unicos):
        normales = unicos[:, 4:7] / np.maximum(1, np.linalg.norm(unicos[:, 4:7], axis=1))[:, None]
        tapado = _sombra(unicos[:, :3] / ESCALA, normales, malla.p, con_piso)[:, None]
        fuerza = np.clip(tapado * 1.05, 0, 0.85) * (1 - unicos[:, [7]] / 127)
        unicos[:, 8:11] = np.round(unicos[:, 8:11] * (1 - fuerza + fuerza * SOMBRA))
    if len(unicos) > 65535:
        raise ValueError(f'Modelo con {len(unicos)} vértices: el máximo es 65535')
    return {'v': unicos, 'i': indices, 'figura': isinstance(modelo, Figura)}


def _construir(tarea):
    familia, nombre, sombra = tarea
    modulo = __import__(f'arte3d.{familia}', fromlist=['MODELOS'])
    modelo = modulo.MODELOS[nombre]()
    con_piso = nombre not in getattr(modulo, 'SIN_PISO', ())
    datos = modelo.partes if isinstance(modelo, Figura) else {'': modelo}
    firma = hashlib.sha256(repr((RAYOS, ALCANCE, SOMBRA.tolist(), ESCALA, sombra, con_piso, 3)).encode())
    for clave, m in datos.items():
        firma.update(clave.encode())
        for campo in 'pcbma':
            firma.update(np.round(getattr(m, campo), 7).tobytes())
    archivo = CACHE / firma.hexdigest()[:24]
    if archivo.exists():
        return nombre, pickle.loads(archivo.read_bytes())
    listo = preparar(modelo, sombra, con_piso)
    CACHE.mkdir(parents=True, exist_ok=True)
    temporal = archivo.with_suffix(f'.{id(listo)}')
    temporal.write_bytes(pickle.dumps(listo))
    temporal.replace(archivo)
    return nombre, listo


def construir(familias=FAMILIAS, nombres=None, sombra=True, procesos=2) -> dict:
    """{nombre: datos} de las familias pedidas."""
    tareas, vistos = [], {}
    for familia in familias:
        if not (Path(__file__).parent / f'{familia}.py').exists():
            continue
        modulo = __import__(f'arte3d.{familia}', fromlist=['MODELOS'])
        for nombre in modulo.MODELOS:
            if nombre in vistos:
                raise ValueError(f'«{nombre}» está repetido en {familia} y {vistos[nombre]}')
            vistos[nombre] = familia
            if nombres is None or nombre in nombres:
                tareas.append((familia, nombre, sombra))
    if len(tareas) < 4:
        return dict(map(_construir, tareas))
    with ProcessPoolExecutor(procesos) as grupo:
        return dict(grupo.map(_construir, tareas, chunksize=2))


def guardar(modelos: dict, destino: Path) -> int:
    """Escribe un solo archivo comprimido: largo del índice, índice JSON y arreglos."""
    indice, v0, i0 = {}, 0, 0
    pos, nor, col, ind = [], [], [], []
    for nombre, m in modelos.items():
        v, i = m['v'], m['i']
        p = v[:, :3] / ESCALA
        indice[nombre] = {'v': [v0, len(v)], 'i': [i0, i.size], 'figura': m['figura'],
                          'caja': [round(float(x), 3) for x in (*p.min(0), *p.max(0))]}
        v0, i0 = v0 + len(v), i0 + i.size
        pos.append(v[:, :4]); nor.append(v[:, 4:8]); col.append(v[:, 8:12]); ind.append(i.reshape(-1))
    huesos = [{'nombre': h, 'padre': list(HUESOS).index(p) if p else -1, 'pivote': q} for h, (p, q) in HUESOS.items()]
    cabeza = json.dumps({'escala': ESCALA, 'vertices': v0, 'indices': i0, 'huesos': huesos, 'modelos': indice}).encode()
    cabeza += b' ' * (-(len(cabeza) + 4) % 8)
    datos = b''.join([len(cabeza).to_bytes(4, 'little'), cabeza,
                      np.concatenate(pos).astype('<i2').tobytes(), np.concatenate(nor).astype('i1').tobytes(),
                      np.concatenate(col).astype('u1').tobytes(), np.concatenate(ind).astype('<u2').tobytes()])
    listo = gzip.compress(datos, 9, mtime=0)
    destino.write_bytes(listo)
    return len(listo)


def principal() -> None:
    """Escribe recursos/modelos.bin y la lista de nombres que consulta el juego en Python."""
    modelos = construir(procesos=4)
    peso = guardar(modelos, RAIZ / 'recursos' / 'modelos.bin')
    triangulos = sum(len(m['i']) for m in modelos.values())
    print(f'{len(modelos)} modelos · {triangulos} triángulos · {peso / 1024:.0f} KB')
