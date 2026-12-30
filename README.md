# Fuga del Patio 4

Juego de fuga en pixel art, visto desde arriba, para iPhone. Cumples la rutina de la cárcel, consigues y fabricas herramientas a escondidas y te escapas por el túnel o por la malla sin que te descubran.

Está hecho en **Python**: corre con [MicroPython](https://micropython.org) compilado a WebAssembly dentro del navegador. Es una PWA: se instala desde Safari y funciona sin conexión. No pide datos ni usa servidores; la partida queda guardada en el teléfono.

## Instalar en el iPhone
1. Abre el enlace del juego en **Safari**.
2. Toca **Compartir** → **Agregar a inicio**.
3. Ábrelo desde el ícono. La primera vez necesita conexión; después no.

La partida de Safari y la de la app instalada son independientes. Necesita iOS 16.4 o superior. Si no suena, revisa que el iPhone no esté en silencio.

## Controles
| Acción | iPhone | Teclado |
|---|---|---|
| Caminar | Pulgar en la mitad izquierda | WASD o flechas |
| Actuar | Botones de la derecha | E o espacio; 1, 2, 3 |
| Bolso y fabricación | Botón del bolso | I |
| Plan y mapa | Botón del plan | M |
| Pausa | Botón de pausa | Esc |

## Desarrollo
Requiere Python 3.10 o superior. No hay que compilar nada.

```bash
python3 herramientas/servir.py           # http://localhost:8000
python3 -m pytest -q                     # pruebas de la lógica
node herramientas/probar_micropython.mjs # las mismas pruebas en el motor del teléfono
node herramientas/partida_en_pantalla.cjs # juega partidas completas en el navegador (requiere Playwright)
python3 herramientas/generar_sprites.py  # vuelve a dibujar los gráficos (requiere Pillow)
python3 herramientas/empaquetar.py       # antes de publicar: versión y lista de archivos
```

El código está dividido en interfaz (`juego/ui`), lógica (`juego/nucleo`) y datos (`juego/datos`). El detalle está en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y las decisiones en [docs/PLAN.md](docs/PLAN.md).

## Publicar en GitHub Pages
1. Una sola vez: **Settings → Pages → Build and deployment → Deploy from a branch**, rama `main`, carpeta `/ (root)`.
2. En cada cambio: `python3 herramientas/empaquetar.py`, commit y push a `main`.

Quien ya lo tenga instalado verá «Hay una versión nueva» la próxima vez que lo abra con conexión.

## Licencias de terceros
- MicroPython: MIT (`motor/LICENSE-micropython.txt`).
- Tipografía Pixelify Sans: SIL OFL 1.1 (`recursos/LICENSE-pixelify-sans.txt`).

Gráficos, textos y personajes son originales y ficticios.
