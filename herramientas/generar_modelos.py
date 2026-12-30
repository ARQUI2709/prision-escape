"""Construye todos los modelos 3D del juego en recursos/modelos.bin.

Uso: python3 herramientas/generar_modelos.py    (requiere numpy, fonttools, brotli y mapbox_earcut)
Los modelos están en herramientas/arte3d/, un archivo por familia. Para verlos: herramientas/ver_modelos.py
"""
from arte3d.empacar import principal

if __name__ == '__main__':
    principal()
