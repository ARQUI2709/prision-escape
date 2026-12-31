# Arte 3D: contrato y guía de estilo

El juego se ve en **3D isométrico**: modelos de verdad, con luz, sombras y noche. Los modelos se escriben en Python en
`herramientas/arte3d/` (un archivo por familia), se compactan en `recursos/modelos.bin` y los dibuja `escena/` con three.js.
Todo es forma + color por vértice, sin texturas, salvo los tres [cuerpos base](#cuerpos-base-con-texturas).

```
herramientas/arte3d/malla.py      primitivas y transformaciones (léelo entero antes de modelar)
herramientas/arte3d/paleta.py     colores con nombre
herramientas/arte3d/humano.py     esqueleto de los personajes
herramientas/arte3d/uniforme.py   cuerpo, rostro pintado y uniformes de presos y guardias
herramientas/arte3d/{escenario,muebles,decoracion,objetos,presos,guardias}.py   una familia por archivo
herramientas/ver_modelos.py       fotografía modelos con la luz y la cámara del juego
herramientas/generar_modelos.py   construye recursos/modelos.bin
```

## Formato de una familia
```python
"""Muebles."""
from .malla import caja, cilindro, unir

def sanitario():
    return unir(...)            # una Malla (o una Figura en presos y guardias)

MODELOS = {'sanitario': sanitario}      # nombre: función sin argumentos
SIN_PISO = ('reloj_pared',)             # opcional: modelos que cuelgan (no les toca la sombra del piso)
```
Variantes por parámetro: `MODELOS.update({f'muro_{m}': partial(muro, m) for m in range(16)})`.

## Espacio
- 1 unidad = 1 casilla = más o menos 1 metro. **x** = este, **y** = arriba, **z** = sur. Origen: centro de la casilla, a ras de piso.
- El frente de todo modelo mira a **+z** (sur). La cámara está al **sureste** y a 40° de altura: ve la cara de arriba, la sur (a la
  izquierda en pantalla) y la este (a la derecha). El juego gira los muebles de a 90°, así que las cuatro caras deben verse bien.
- Alturas: personaje 1.5 · muro interior 1.3 · muro exterior 2.1 · mesa 0.55 · asiento 0.32 · mueble alto máximo 1.25.
- Lo que ocupa una casilla cabe en ±0.48 (deja aire), salvo lo que empalma con la casilla vecina, que llega justo a ±0.5.

## Estilo
Juguete de vinilo bien hecho: volúmenes simples y llenos, aristas redondeadas, colores planos y cálidos, un detalle con humor por
modelo. Cárcel latinoamericana vivida, no estéril: pintura crema con zócalo verde agua, óxido, remiendos, calcomanías.
- **Se lee pequeño.** En el teléfono una casilla mide unos 38 puntos. Primero la silueta y el contraste; después el detalle. Exagera lo
  que identifica al objeto (el lente de la lavadora, las perillas de la estufa). Nada más delgado que 0.03.
- **Nada de píxeles ni cubos crudos.** Usa `caja` con bisel, `bloque`, `capsula`, `torno`. Curvas de 10 a 16 lados.
- Color: 3 o 4 por modelo, de `paleta.py`. Los pisos y muros son claros y apagados; muebles, medios; personajes y objetos
  interactivos, saturados. Usa `degradado` y `manchar(0.03)` con moderación para quitar lo plástico.
- `metal(0.6)` en lo metálico, `brillar()` en lo que da luz de noche. Nada más brilla.
- Todo original: sin marcas ni personajes conocidos. Sin contenido sexual ni violencia explícita.

## Presupuesto (triángulos)
| Familia | Máximo por modelo |
|---|---|
| Pisos | 60 |
| Muros, mallas | 250 (hay cientos en pantalla) |
| Muebles, decoración pequeña | 1500 |
| Decoración grande (bus, casa, torre) | 3500 |
| Objetos | 1500 |
| Personajes | 7000 (no aplica a los cuerpos base con texturas) |

## Cómo revisar
```bash
python3 herramientas/ver_modelos.py muebles sanitario cajon --salida /ruta/foto.png --rapido   # probar forma
python3 herramientas/ver_modelos.py muebles sanitario cajon --salida /ruta/foto.png            # con sombra de contacto
```
Cada modelo sale por el frente, por detrás y al tamaño real del teléfono. **Mira la foto (herramienta Read) y corrige** hasta que
quede bien; el tamaño real manda. Pide solo los modelos que estás tocando y no corras dos fotos a la vez.

## Lista de modelos

### escenario
| Nombre | Qué es |
|---|---|
| `piso_{z}_0`, `piso_{z}_1` | Piso de 1×1 (de −0.5 a 0.5, cara de arriba en y = 0, sin lados), liso y con detalle. `z`: `celda` (cemento gastado), `pasillo` (baldosa crema), `comedor`, `cocina` (baldosa blanca), `taller` (cemento con aceite), `lavanderia` (baldosa verde agua), `guardias` (azulado), `patio` (cemento con pasto en las grietas), `tierra` (pasto seco), `afuera` (pasto verde) |
| `muro_{m}`, `muro_ext_{m}` | Muro de 1×1×1.3 (exterior 1×1×2.1, ladrillo). `m` (0–15) suma los lados **abiertos**: 1 norte, 2 este, 4 sur, 8 oeste. En los lados abiertos van la pintura crema, el zócalo y el borde de arriba; los cerrados pegan con otro muro y son lisos. Las cuatro caras existen siempre: el juego hunde muros sueltos |
| `puerta_celda`, `puerta_patio`, `puerta_guardias` y `…_abierta` | A lo largo de x (se cruza de norte a sur). Reja de barrotes, portón, puerta metálica con ventanilla. Marco incluido, hasta 1.3. Abierta: la hoja recogida contra el marco, con el paso libre de −0.35 a 0.35 |
| `malla_{m}`, `malla_cortada` | Cerca de rombos de alambre con poste, de 1.5 y alambre de púas. `m` suma hacia dónde **sigue**: 1 norte, 2 este, 4 sur, 8 oeste. `malla_cortada` va a lo largo de x, con un hueco por donde cabe una persona |
| `torre` | Torre de vigilancia de 2×2 y 4 de alto, con reflector |
| `hueco_0` … `hueco_3`, `hueco_tapado` | Casilla de piso de la celda: floja, picada, más picada, hueco abierto (con fondo hasta y = −0.6 y escalera), tapada con cartón. Llevan su propio piso |
| `tierra_0`, `tierra_1`, `tierra_roca` | Bloque de subsuelo de 1×1×0.8 sin cavar, visto en corte desde arriba |
| `tunel_0`, `tunel_1`, `tunel_escalera` | Piso de túnel cavado; el último, con la escalera y la luz que cae del hueco |
| `puntal` | Marco de madera que sostiene el túnel (se cruza de norte a sur) |

### muebles
`cama` y `cama_muneco` (ocupan 1×2: cabecera en el origen, pies hacia +z), `litera` y `litera_muneco_{abajo,arriba,ambos}` (igual, con dos
pisos, alto máximo 1.35), `sanitario`, `cajon`, `cajon_propio` (se distingue: es el escondite del jugador), `caneca`,
`mesa_{izq,centro,der}`, `banca_{izq,centro,der}`, `barra_{izq,centro,der}` (la barra de servir comida), `bandejas`, `estufa`, `alacena`,
`banco_trabajo_{izq,der}`, `caja_herramientas` (sobre un cajón o mesita), `lavadora`, `estante`, `ducha`, `archivador`,
`escritorio_{izq,der}`, `chaza` (la tienda de Doña Chela: 3×1 centrada, con toldo a rayas; ella asoma por detrás y se tiene que ver, así que
el toldo va alto y atrás, o a los lados), `pesas`, `banca_patio_{izq,der}`.
Los que terminan en `_izq`, `_centro`, `_der` empalman en x (`izq` es el del oeste, −x).

### decoracion
La lista la propone quien la hace. Se ubica en `juego/datos/decoracion.py`:
```python
DECORACION = (('ventana', 8, 7, 0), ...)     # (modelo, x, y, giro)  x, y en casillas, con decimales si hace falta; giro 0, 90, 180, 270
```
- **De muro** (posters, ventanas, relojes, letreros, lámparas): el modelo mira a +z y se apoya en el plano z = 0 con y desde el piso. Se ubica con
  (x, y) de la casilla del **muro** y el giro dice por cuál cara: 0 sur, 90 este, 180 norte, 270 oeste; el juego lo pega a esa cara y lo hunde
  con el muro. Solo caras sur y este (las que ve la cámara), y solo si la casilla de al lado no es muro.
- **De piso** (líneas de la cancha, charcos, tapetes, hojas): planas, entre y = 0.004 y 0.03, sobre casillas que se pisan.
- **De afuera** (árboles, casas del barrio en la ladera, bus, camino, perro callejero): solo sobre casillas `~` o fuera del mapa (hasta 14 casillas más allá).
- Nada que parezca sólido va en una casilla por donde se camina, ni tapa puertas, ni confunde con lo que se puede usar.

### objetos
`obj_{id}` para cada id de `OBJETOS` (`juego/datos/objetos.py`): llenan un cubo de unos 0.8, con la pose que mejor los muestra desde la cámara
(son el ícono del bolso y lo que se ve en la mano). `marca_exclamacion`, `marca_interrogacion`, `marca_zzz` (flotan sobre la cabeza; alto 0.5,
gruesas, legibles desde el sureste), `flecha` (apunta a +x, acostada, largo 0.6, gruesa), `moneda`, `campana`.

### presos
`jugador`, `jugador2`, `jugador3`, `jugador4` (mismo uniforme caqui con naranja que los demás presos; los distinguen el pelo, los accesorios y el rostro),
`efrain`, `mono`, `pecas`, `muela`, `nato`, `chucho`, `tuto`, `chela` (la tendera, no es presa).

### guardias
`guardia_tapias`, `guardia_bermudez`, `guardia_quinones`, `guardia_pulido`, `guardia_rincon`: mismo camuflado azul con gorra, cinco personas distintas.

Presos y guardias devuelven una `Figura` de `humano.py`: mismas medidas y pivotes, para que caminen con la misma animación.
- **Detalles pintados, no pegados.** Rostro, solapas, bolsillos, botones, correa y medallas son figuras planas: `pintar` las lleva a la
  cara y `calcar` a cualquier superficie. Solo tiene volumen el cuerpo, el pelo, lo que va en la cabeza y lo que cuelga o se lleva en la mano.
- **Codos y rodillas.** El brazo y la pierna se modelan enteros; `escena/modelos.js` reparte sus vértices según `DOBLEZ`. Cerca de la
  articulación hacen falta varios anillos (cada 0.025 a 0.04) para que doble en curva.
- El pelo se modela a la medida de `CABEZA`; `uniforme` lo angosta junto con la cabeza.

## Cuerpos base con texturas
`humano` (12.094 triángulos), `preso-juego` (12.691) y `guardia-juego` (14.815) vienen hechos en Blender: `herramientas/arte3d/*.glb`.
Son cuerpos sin rostro ni pelo, y todavía ningún personaje del juego los usa.
- **Se usan tal como vienen.** `generar_modelos.py --cuerpos` los copia a `recursos/cuerpos/` sin tocarlos: no se pasan a color por vértice
  ni se les quitan triángulos.
- **El esqueleto manda desde el archivo.** Los tres comparten pivotes, que no son los de `humano.py`. `escena/cuerpos.js` los lee del GLB y
  relaciona los huesos por nombre, porque vienen en otro orden. Los nombres deben ser los de `HUESOS`.
- **Texturas:** color (2048), normales (1024) y una tercera con oclusión en rojo, rugosidad en verde y metal en azul (1024). Reciben la misma
  luz, noche y sombras que los demás.
- **Usarlos:** `escena.crearActor(i, 'preso-juego', '')`. Cada cuerpo se descarga la primera vez que se pide y el personaje aparece al llegar.
- **Agregar otro:** el `.glb` en `herramientas/arte3d/` y su nombre en `CUERPOS`, en `empacar.py` y en `escena/cuerpos.js`. Se revisa con
  `node herramientas/probar_cuerpos.mjs`.
