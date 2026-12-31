"""Retrata en 3D los íconos de la interfaz, la portada y los íconos de la app.

Uso: python3 herramientas/generar_iconos.py [--solo iconos|portada|app|texturas]
Usa recursos/modelos.bin (correr antes herramientas/generar_modelos.py) y Playwright; tarda menos de un minuto.
Escribe recursos/iconos3d.webp y juego/datos/iconos3d.py, recursos/portada.webp, recursos/iconos/
y las texturas recursos/papel.png y tinta.webp.
Si falta un modelo, avisa, deja su puesto vacío y sigue. Las escenas están en herramientas/arte3d/iconos.html.
"""
import argparse
import http.server
import io
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from juego.datos.objetos import OBJETOS  # noqa: E402

CELDA = 160
LADO_PORTADA = 1700
COLUMNAS = 7
OBJETOS_3D = [f'obj_{id_objeto}' for id_objeto in OBJETOS] + ['moneda', 'campana']
PERSONAS = ['jugador', 'jugador2', 'jugador3', 'jugador4', 'efrain', 'mono', 'pecas', 'muela', 'nato', 'chucho', 'tuto',
            'chela', 'guardia_tapias', 'guardia_bermudez', 'guardia_quinones', 'guardia_pulido', 'guardia_rincon']
ADORNOS = ['cajon_propio', 'perro']         # acompañan a un panel


def fotografiar(consulta: str) -> dict:
    """Abre iconos.html con esa consulta y devuelve {nombre: imagen}."""
    fotos = {}

    class Servidor(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript'}

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(RAIZ), **kwargs)

        def do_POST(self):
            datos = self.rfile.read(int(self.headers['Content-Length']))
            fotos[self.path.rsplit('/', 1)[-1]] = Image.open(io.BytesIO(datos)).convert('RGBA')
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args):
            pass

    servidor = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Servidor)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    url = (f'http://127.0.0.1:{servidor.server_port}/herramientas/arte3d/iconos.html'
           f'?datos=/recursos/modelos.bin&{consulta}')
    with tempfile.TemporaryDirectory() as carpeta:
        orden = ['node', str(RAIZ / 'herramientas/arte3d/fotografiar.cjs'), url, str(Path(carpeta) / 'pagina.png')]
        codigo = subprocess.run(orden).returncode
    servidor.shutdown()
    if codigo:
        sys.exit('El retrato falló')
    return fotos


def achicar(foto, lado: int):
    """Reduce sin que el color de lo transparente ensucie los bordes."""
    return foto.convert('RGBa').resize((lado, lado), Image.LANCZOS).convert('RGBA')


def con_sombra(foto):
    """Sombra suave hacia abajo, para que el objeto se vea puesto sobre el papel."""
    alfa = foto.getchannel('A')
    corrida = ImageChops.offset(alfa, 0, 5).filter(ImageFilter.GaussianBlur(4)).point(lambda a: int(a * 0.34))
    lienzo = Image.new('RGBA', foto.size, (42, 30, 46, 0))
    lienzo.putalpha(corrida)
    return Image.alpha_composite(lienzo, foto)


def _ruido(azar, lado: int, grano: int):
    """Manchas suaves que se repiten sin costura, de 0 a 1."""
    puntos = azar.random((grano, grano))
    mosaico = Image.fromarray((np.tile(puntos, (3, 3)) * 255).astype('uint8')).resize((lado * 3, lado * 3), Image.BICUBIC)
    return np.asarray(mosaico.crop((lado, lado, lado * 2, lado * 2)), dtype=float) / 255


def generar_texturas() -> None:
    """Fibra del papel y tinta gastada de los sellos: dos mosaicos pequeños y casi transparentes."""
    azar = np.random.default_rng(4)
    lado = 256
    papel = Image.new('RGBA', (lado, lado), (140, 98, 44, 0))
    trazo = ImageDraw.Draw(papel)
    for _ in range(330):
        x, y, giro, largo = azar.random(4) * (lado, lado, 6.28, 9)
        dx, dy, fuerza = np.cos(giro) * (largo + 2), np.sin(giro) * (largo + 2), int(azar.integers(14, 44))
        for cx, cy in ((0, 0), (-lado, 0), (0, -lado), (-lado, -lado)):         # lo que se sale entra por el otro lado
            trazo.line((x + cx, y + cy, x + cx + dx, y + cy + dy), fill=(140, 98, 44, fuerza))
    papel.quantize(16, method=Image.Quantize.FASTOCTREE).save(RAIZ / 'recursos/papel.png', optimize=True)
    gasto = 0.55 * _ruido(azar, lado, 90) + 0.45 * _ruido(azar, lado, 14)
    tinta = np.zeros((lado, lado, 4), 'uint8')
    tinta[..., 3] = 255 * np.clip((gasto - 0.2) * 7, 0.45, 1)
    Image.fromarray(tinta).save(RAIZ / 'recursos/tinta.webp', quality=40, alpha_quality=50, method=6)
    print('Texturas:', ', '.join(f'{n} {(RAIZ / "recursos" / n).stat().st_size / 1024:.1f} KB' for n in ('papel.png', 'tinta.webp')))


def generar_iconos() -> None:
    nombres = OBJETOS_3D + PERSONAS + ADORNOS
    fotos = fotografiar('retratos=' + ','.join(nombres))
    faltan = [n for n in nombres if n not in fotos]
    if faltan:
        print('Faltan modelos (quedan sin ícono):', ', '.join(faltan))
    filas = -(-len(nombres) // COLUMNAS)
    hoja = Image.new('RGBA', (COLUMNAS * CELDA, filas * CELDA))
    puestos = {}
    for n, nombre in enumerate(nombres):
        if nombre in fotos:
            columna, fila = n % COLUMNAS, n // COLUMNAS
            foto = achicar(fotos[nombre], CELDA)
            hoja.paste(foto if nombre in PERSONAS else con_sombra(foto), (columna * CELDA, fila * CELDA))
            puestos[nombre] = (columna, fila)
    destino = RAIZ / 'recursos/iconos3d.webp'
    hoja.save(destino, quality=84, alpha_quality=90, method=6)
    lineas = ['"""GENERADO por herramientas/generar_iconos.py. No editar a mano."""',
              "HOJA = 'recursos/iconos3d.webp'", f'CELDA = {CELDA}', f'COLUMNAS, FILAS = {COLUMNAS}, {filas}',
              '# nombre: (columna, fila)', 'PUESTOS = {']
    lineas += [f"    '{nombre}': {puesto}," for nombre, puesto in puestos.items()]
    (RAIZ / 'juego/datos/iconos3d.py').write_text('\n'.join(lineas) + '\n}\n', encoding='utf-8')
    print(f'{len(puestos)} íconos · {destino.stat().st_size / 1024:.0f} KB')


def generar_portada() -> None:
    """Escena de la portada: cuadrada, con lo importante en el centro para que se pueda recortar parada o acostada."""
    foto = fotografiar(f'portada={LADO_PORTADA * 3 // 2}')['portada'].convert('RGB').resize((LADO_PORTADA,) * 2, Image.LANCZOS)
    destino = RAIZ / 'recursos/portada.webp'
    foto.save(destino, quality=80, method=6)
    print(f'Portada: {destino.stat().st_size / 1024:.0f} KB')


def generar_app() -> None:
    """Íconos para la pantalla de inicio. El `maskable` lleva margen porque Android lo recorta."""
    fotos = fotografiar('app=1&lado=1024')
    pesos = []
    for nombre, lado, foto in (('icono-32', 32, 'app'), ('icono-180', 180, 'app'), ('icono-192', 192, 'app'),
                               ('icono-512', 512, 'app'), ('icono-512-maskable', 512, 'app-maskable')):
        destino = RAIZ / f'recursos/iconos/{nombre}.png'
        icono = fotos[foto].convert('RGB')
        if lado == 32:
            icono = icono.crop((70, 150, 954, 1024 + 10)).resize((lado, lado), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.6, 60, 0))
        else:
            icono = icono.resize((lado, lado), Image.LANCZOS)
        icono.save(destino, optimize=True)
        pesos.append(f'{nombre} {destino.stat().st_size / 1024:.0f} KB')
    print('App:', ', '.join(pesos))


def principal() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--solo', choices=('iconos', 'portada', 'app', 'texturas'))
    pedido = a.parse_args().solo
    if pedido in (None, 'iconos'):
        generar_iconos()
    if pedido in (None, 'portada'):
        generar_portada()
    if pedido in (None, 'app'):
        generar_app()
    if pedido in (None, 'texturas'):
        generar_texturas()


if __name__ == '__main__':
    principal()
