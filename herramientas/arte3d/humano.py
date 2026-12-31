"""Huesos de los personajes. Los cuerpos están en los .glb de esta carpeta, que traen el lugar de cada pivote."""

# hueso: padre. El orden es parte del formato: escena/actores.js y escena/material.js lo usan.
HUESOS = {
    'cadera': None,
    'torso': 'cadera',
    'cabeza': 'torso',
    'brazo_izq': 'torso',
    'brazo_der': 'torso',
    'pierna_izq': 'cadera',
    'pierna_der': 'cadera',
    'codo_izq': 'brazo_izq',
    'codo_der': 'brazo_der',
    'rodilla_izq': 'pierna_izq',
    'rodilla_der': 'pierna_der',
}
