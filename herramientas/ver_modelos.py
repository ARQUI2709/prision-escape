"""Fotografía modelos 3D con la misma luz y cámara del juego.

Uso: python3 herramientas/ver_modelos.py FAMILIA [modelo ...] --salida foto.png [--noche] [--rapido] [--lado 260]
Cada modelo sale tres veces: por el frente, por detrás y al tamaño real del teléfono.
--rapido no calcula la sombra de contacto (sirve para probar formas).
"""
import argparse
import http.server
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from arte3d.empacar import construir, guardar
from arte3d.malla import RAIZ


def principal():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('familia')
    a.add_argument('modelos', nargs='*')
    a.add_argument('--salida', required=True)
    a.add_argument('--noche', action='store_true')
    a.add_argument('--rapido', action='store_true')
    a.add_argument('--lado', type=int, default=260)
    p = a.parse_args()
    modelos = construir((p.familia,), set(p.modelos) or None, sombra=not p.rapido)
    faltan = set(p.modelos) - set(modelos)
    if faltan or not modelos:
        sys.exit(f'No existen: {", ".join(sorted(faltan)) or p.familia}')
    with tempfile.TemporaryDirectory() as carpeta:
        guardar(modelos, Path(carpeta) / 'prueba.bin')

        class Servidor(http.server.SimpleHTTPRequestHandler):
            extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript'}

            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(RAIZ), **kwargs)

            def translate_path(self, path):
                return str(Path(carpeta) / 'prueba.bin') if path.startswith('/prueba.bin') else super().translate_path(path)

            def log_message(self, *args):
                pass

        servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        url = (f'http://127.0.0.1:{servidor.server_port}/herramientas/arte3d/visor.html'
               f'?datos=/prueba.bin&lado={p.lado}&noche={int(p.noche)}')
        codigo = subprocess.run(['node', str(Path(__file__).parent / 'arte3d/fotografiar.cjs'), url, p.salida]).returncode
        servidor.shutdown()
    for nombre, m in modelos.items():
        print(f'{nombre}: {len(m["i"])} triángulos, {len(m["v"])} vértices')
    sys.exit(codigo)


if __name__ == '__main__':
    principal()
