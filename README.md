# Fuga del Patio 4

Juego de fuga en 3D isométrico para iPhone, para uno o hasta cuatro jugadores. Cumples la rutina de la cárcel, consigues y fabricas herramientas a escondidas y te escapas por el túnel o por la malla sin que te descubran.

Está hecho en **Python**: corre con [MicroPython](https://micropython.org) compilado a WebAssembly dentro del navegador, y dibuja con [three.js](https://threejs.org). Es una PWA: se instala desde Safari y, para jugar solo, funciona sin conexión. La partida queda guardada en el teléfono.

## Jugar en grupo
1. Uno toca **Fuga en grupo** → **Crear una sala** y comparte el código de 4 letras o el enlace.
2. Los demás tocan **Fuga en grupo** y escriben el código.
3. Quien creó la sala da la orden de empezar. Si alguien se cae, se le guarda el puesto un minuto.

Todos necesitan conexión y la misma versión del juego. Si quien creó la sala se va, la partida se acaba para todos, pero queda guardada en su teléfono para seguirla otro día.

**Privacidad:** jugando solo no se envía nada. En grupo, los teléfonos se encuentran por [PeerJS](https://peerjs.com), un servicio público y gratuito: ese servicio y los demás jugadores pueden ver tu dirección IP. El juego lo avisa antes de conectarse por primera vez.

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
python3 herramientas/generar_modelos.py  # vuelve a armar los modelos 3D (requiere NumPy)
node herramientas/probar_cuerpos.mjs     # revisa los cuerpos con texturas y las piezas de los rostros
node herramientas/probar_personalizar.cjs # la pantalla «Personalizar» y los retratos (requiere Playwright)
node herramientas/partida_en_pantalla.cjs # juega partidas completas en el navegador (requiere Playwright)
node herramientas/probar_sala.cjs        # salas en línea, sin salir de esta máquina (requiere el paquete `peer`)
node herramientas/partida_en_grupo.cjs   # cuatro teléfonos jugando juntos (lo mismo)
python3 herramientas/generar_iconos.py   # íconos de objetos, portada e íconos de la app (requiere Playwright y Pillow)
python3 herramientas/empaquetar.py       # antes de publicar: versión y lista de archivos
```

`python3 herramientas/ver_modelos.py` fotografía modelos sueltos y `node herramientas/foto_juego.cjs`, el juego en el punto y la hora que se le pidan. Cómo se modela: [docs/ARTE3D.md](docs/ARTE3D.md). Cómo funciona el grupo: [docs/COOPERATIVO.md](docs/COOPERATIVO.md).

El código está dividido en interfaz (`juego/ui`), lógica (`juego/nucleo`) y datos (`juego/datos`). El detalle está en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y las decisiones en [docs/PLAN.md](docs/PLAN.md).

## Publicar en GitHub Pages
1. Una sola vez: **Settings → Pages → Build and deployment → Deploy from a branch**, rama `main`, carpeta `/ (root)`.
2. En cada cambio: `python3 herramientas/empaquetar.py`, commit y push a `main`.

Quien ya lo tenga instalado verá «Hay una versión nueva» la próxima vez que lo abra con conexión.

## Licencias de terceros
- MicroPython: MIT (`motor/LICENSE-micropython.txt`).
- three.js: MIT (`motor/LICENSE-three.txt`).
- PeerJS: MIT (`motor/LICENSE-peerjs.txt`).
- Tipografías Bungee y Rubik: SIL OFL 1.1 (`recursos/LICENSE-bungee.txt`, `recursos/LICENSE-rubik.txt`).

Gráficos, textos y personajes son originales y ficticios.
