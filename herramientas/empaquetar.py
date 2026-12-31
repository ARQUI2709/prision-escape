"""Genera archivos.json y sw.js con la lista de archivos y una versión calculada del contenido.

Correr siempre antes de publicar:  python3 herramientas/empaquetar.py
Con --revisar no escribe nada: sale con error si lo generado está desactualizado.
"""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SUELTOS = ('index.html', 'manifest.webmanifest')
CARPETAS = {
    'pwa': ('.js', '.css'),
    'motor': ('.js', '.wasm'),
    'escena': ('.js',),
    'juego': ('.py',),
    'recursos': ('.png', '.webp', '.woff2', '.bin', '.glb'),
}


def listar_archivos() -> list:
    rutas = [RAIZ / nombre for nombre in SUELTOS]
    for carpeta, extensiones in CARPETAS.items():
        rutas += [r for r in (RAIZ / carpeta).rglob('*') if r.is_file() and r.suffix in extensiones]
    return sorted(r.relative_to(RAIZ).as_posix() for r in rutas)


def calcular_version(rutas: list) -> str:
    suma = hashlib.sha256((RAIZ / 'herramientas/sw.plantilla.js').read_bytes())
    for ruta in rutas:
        suma.update(ruta.encode() + b'\0' + (RAIZ / ruta).read_bytes())
    return suma.hexdigest()[:12]


def generar() -> dict:
    rutas = listar_archivos()
    version = calcular_version(rutas)
    python = [r for r in rutas if r.endswith('.py')]
    archivos = json.dumps({'version': version, 'python': python}, indent=1) + '\n'
    en_cache = ['./', 'archivos.json'] + [r for r in rutas if r != 'index.html']
    plantilla = (RAIZ / 'herramientas/sw.plantilla.js').read_text(encoding='utf-8')
    sw = plantilla.replace('__VERSION__', version).replace('__ARCHIVOS__', json.dumps(en_cache, indent=2))
    return {'archivos.json': archivos, 'sw.js': sw}


def principal() -> int:
    salidas = generar()
    if '--revisar' in sys.argv:
        viejos = [n for n, t in salidas.items()
                  if not (RAIZ / n).exists() or (RAIZ / n).read_text(encoding='utf-8') != t]
        if viejos:
            print('Desactualizado:', ', '.join(viejos), '→ corre python3 herramientas/empaquetar.py')
        return 1 if viejos else 0
    for nombre, texto in salidas.items():
        (RAIZ / nombre).write_text(texto, encoding='utf-8')
    peso = sum((RAIZ / r).stat().st_size for r in listar_archivos())
    print(f"Versión {json.loads(salidas['archivos.json'])['version']} · {len(listar_archivos())} archivos · {peso / 1024:.0f} KB")
    return 0


if __name__ == '__main__':
    sys.exit(principal())
