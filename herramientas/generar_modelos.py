"""Construye todos los modelos 3D del juego en recursos/modelos.bin y copia los cuerpos con texturas a recursos/cuerpos/.

Uso: python3 herramientas/generar_modelos.py    (requiere numpy, fonttools, brotli y mapbox_earcut)
Con --parcial se salta las familias que estén a medio hacer. Con --cuerpos solo copia los cuerpos con texturas.
Los modelos están en herramientas/arte3d/, un archivo por familia. Para verlos: herramientas/ver_modelos.py
"""
import sys

from arte3d.empacar import copiar_cuerpos, principal

if __name__ == '__main__':
    if '--cuerpos' in sys.argv:
        copiar_cuerpos()
    else:
        principal(parcial='--parcial' in sys.argv)
