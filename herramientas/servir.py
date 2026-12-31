"""Servidor local de desarrollo:  python3 herramientas/servir.py [puerto]

Regenera la lista de archivos y sirve la carpeta sin caché. Agrega ?sw a la dirección para probar el modo sin conexión.
"""
import http.server
import sys
from pathlib import Path

import empaquetar

RAIZ = Path(__file__).resolve().parent.parent


class Servidor(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.wasm': 'application/wasm', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(RAIZ), **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


class Oficina(http.server.ThreadingHTTPServer):
    request_queue_size = 128        # el juego pide unos 90 archivos a la vez, y con los 5 de siempre rechaza algunos


if __name__ == '__main__':
    sys.argv, puerto = sys.argv[:1], int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    empaquetar.principal()
    print(f'Abre http://localhost:{puerto}')
    Oficina(('', puerto), Servidor).serve_forever()
