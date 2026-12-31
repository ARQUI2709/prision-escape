# Arquitectura y contrato entre capas

El juego es Python que corre con **MicroPython (WebAssembly)** dentro del navegador. El mundo se dibuja en 3D con **three.js**.
Tres capas, en una sola dirección: `ui` → `nucleo` → `datos`. `nucleo` nunca importa `js` ni nada de `ui`.
`escena/` y `pwa/red.js` son piezas de la interfaz escritas en JavaScript: no conocen las reglas, solo obedecen a `juego/ui`.

```
index.html, sw.js, manifest.webmanifest, pwa/   cáscara PWA (mínimo JS)
motor/                                          MicroPython, three.js recortado y PeerJS
escena/                                         escena 3D: modelos, muros que bajan, luz, personajes, conos
juego/principal.py                              une interfaz y lógica (clase Aplicacion)
juego/ui/        Interfaz: qué va en la escena, HUD, controles, paneles, sala, sonido, guardado en localStorage
juego/nucleo/    Lógica: Python puro, sin navegador
juego/datos/     Datos: mapa, horario, objetos, textos, dónde va cada decoración, posición de cada ícono (generado)
recursos/        modelos.bin, iconos3d.webp y portada (generados), íconos de la app, tipografías
herramientas/    scripts que generan recursos y prueban; arte3d/ son los modelos, en Python
tests/           pruebas (pytest y también dentro de MicroPython)
```

## Reglas para que corra en MicroPython
- Prohibido: `dataclasses`, `typing`, `enum`, `pathlib`, `abc`, `random`, `match`, decoradores raros, herencia múltiple, `str.removeprefix`, `f'{x=}'`, conjuntos/diccionarios con **tuplas como clave en código que corre cada cuadro** (el hash de tuplas es muy lento). Usa índice entero `i = y * ANCHO + x`.
- Sí: clases simples, f-strings normales, `math`, `json`, anotaciones simples (`x: int`, `-> list`), propiedades.
- Cada cuadro tiene 16 ms y el teléfono es unas 3 veces más lento que este servidor: no crear miles de objetos por cuadro, no recorrer el mapa entero por cuadro, búsquedas de camino **incrementales** (máximo ~400 casillas por cuadro) y en caché.
- Todo en español y en `snake_case`; clases en `PascalCase`. Funciones que hacen una sola cosa. Comentarios solo donde aclaren un porqué.

## Unidades
Posiciones en casillas con decimales; el centro de la casilla (3, 4) es (3.5, 4.5). `y` crece hacia abajo. Tiempo real en segundos (`dt`), tiempo de juego en minutos. Direcciones: `0` abajo, `1` izquierda, `2` derecha, `3` arriba.

## API del núcleo: `juego.nucleo.partida.Partida`

```python
Partida.nueva(semilla: int) -> Partida      # en grupo: nueva(semilla, nombres). Ver COOPERATIVO.md
Partida.desde_dict(d: dict) -> Partida      # lanza ValueError si los datos no son válidos
p.a_dict() -> dict                          # solo tipos JSON
p.actualizar(dt, mx, my)                    # mx, my en [-1, 1]: joystick analógico. dt se recorta a 0.05
```

### Estado de lectura
| Atributo | Tipo | Significado |
|---|---|---|
| `estado` | str | `'jugando'`, `'calabozo'`, `'libre'`. Fuera de `'jugando'`, `actualizar` no hace nada |
| `dia`, `minuto` | int, float | día desde 1; reloj 360–1800 |
| `hora_texto()` | str | `'06:00'` |
| `actividad`, `actividad_nombre` | str | id y nombre del horario vigente |
| `actividad_restante` | float | 1 → 0 |
| `en_gracia` | bool | todavía hay tiempo para llegar |
| `es_noche` | bool | entre que cierran las celdas (1230 + GRACIA) y las 06:00 |
| `oscuridad` | float | 0 (día) a 1 (noche cerrada), con transición suave al amanecer y al anochecer |
| `situacion` | str | `'ok'`, `'fuera'`, `'ajena'`, `'prohibido'`, `'noche'`. En el túnel: `'ok'` durante la gracia y en tiempo libre, `'fuera'` si toca estar en otra parte (nadie lo ve, pero se nota la falta) |
| `zona` | str | id de la zona donde está el jugador (bajo tierra, la que tiene encima) |
| `sospecha`, `energia` | float | 0–100 |
| `persecucion` | bool | los guardias corretean al jugador |
| `visto` | bool | algún guardia lo ve en este instante |
| `pesos`, `piezas_hoy` | int | |
| `jugador` | Jugador | `x, y, dir, moviendo, paso, capa` (`capa` 0 = superficie, 1 = túnel) |
| `guardias` | list | `x, y, dir, angulo (rad; 0 = derecha, crece hacia abajo como en el canvas), moviendo, paso, estado ('patrulla','busca','persigue'), nombre, rango` |
| `presos` | list | `x, y, dir, moviendo, paso, id, nombre`. Chucho (`TENDERO` en los datos) atiende la chaza |
| `mapa` | Mapa | `caracter(x, y)`, `puerta_abierta(x, y)`, `malla_cortada(x, y)`, `cortes` (lista de `(x, y)`), `puertas` (lista de `(x, y, tipo)`), `esculcado(x, y)` |
| `tunel` | Tunel | `golpes` 0–3, `abierto`, `tapado`, `cavadas` (lista de `(x, y)`), `es_cavada(x, y)` |
| `cama_muneco` | bool | hay muñeco en la cama |
| `reflectores` | list | `(x, y, radio)`; vacía de día |
| `accion_en_curso` | None o dict | `{'id','texto','progreso' (0–1),'x','y','ilegal'}`; solo existe en las acciones que tardan |
| `bolso`, `escondite` | Inventario | `casillas`: lista de `[id_objeto, usos_restantes]`; `capacidad` |
| `veces_atrapado` | int | |
| `resumen` | None o dict | al terminar en `'calabozo'`: `{'motivo','perdidos':[ids]}`; en `'libre'`: `{'ruta','dias','atrapado','puntaje'}` |

`paso` es un número que crece con la distancia recorrida: la interfaz anima con `int(paso) % 4`.

### Acciones del jugador
```python
p.acciones() -> list          # máximo 3, la más útil primero
# cada una: {'id','texto','x','y','ilegal': bool,'bloqueo': '' o por qué no se puede ('Necesitas una pala')}
# (x, y) es la casilla afectada, en enteros. Las bloqueadas van al final y no hay dos con el mismo id
p.iniciar_accion(id) -> bool  # moverse cancela la acción en curso; si está bloqueada, avisa por qué y devuelve False
p.fabricar(id_objeto) -> bool ; p.recetas() -> [{'id','ingredientes':[(id, lo_tengo)],'posible'}]
p.usar(i) ; p.botar(i)        # casilla del bolso -> bool
p.guardar(i) ; p.sacar(i)     # bolso → escondite ; escondite → bolso -> bool (a 2 casillas del cajón o menos)
p.tienda() -> [{'id','precio','alcanza'}] ; p.comprar(i) -> bool   # junto a la chaza; lo que vende no se agota en el día
p.continuar()                 # sale del calabozo: amanece el día siguiente
```
Los índices, ids y números que no sirven no hacen nada: devuelven `False` o cuentan como cero, nunca lanzan.

Ids de acción: `esculcar`, `escondite`, `dormir`, `poner_muneco`, `quitar_muneco`, `comer`, `trabajar`, `hablar`, `comprar`, `ganzua`, `cortar`, `picar` (abrir el hueco), `tapar`, `destapar`, `bajar`, `subir`, `cavar`, `salir`.

### Guía y plan
```python
p.objetivo() -> None o {'x','y','texto','guia_x','guia_y'}   # (x, y): casilla de destino, en enteros
        # (guia_x, guia_y): punto del camino 5 casillas adelante; una flecha hacia ahí no atraviesa muros
p.plan() -> [{'ruta':'tunel','nombre':str,'pasos':[{'texto','hecho'}]}, {'ruta':'malla',...}]
```

### Eventos
`p.tomar_eventos()` devuelve y vacía una lista de `(tipo, dato)` (si nadie la lee, conserva los últimos 200):
| tipo | dato |
|---|---|
| `mensaje` | texto corto para un aviso flotante |
| `dialogo` | `(nombre, texto)` |
| `sonido` | `recoger`, `error`, `campana`, `alerta`, `cavar`, `cortar`, `fabricar`, `moneda`, `comer`, `puerta`, `atrapado`, `victoria`, `dormir` |
| `abrir` | `'escondite'` o `'tienda'`: abrir ese panel |
| `actividad` | id de la nueva actividad |
| `dia` | número del día que empieza |
| `guardar` | None: buen momento para guardar |
| `fin` | `'calabozo'` o `'libre'` |

## Reglas del juego
| Regla | Valor y caso límite |
|---|---|
| Velocidad del jugador | 5.0 casillas/s con joystick a fondo; 3.4 si `energia < 10` (con 10 exacto, normal) |
| Guardias | patrulla 2.4, persecución 4.5 casillas/s; pausa de 1.2 a 2 s en cada punto mirando a los lados. Si ven al jugador donde no debe estar se detienen a mirarlo (`'busca'`) hasta 1 s después de perderlo de vista |
| Visión | alcance 6.5 (5.0 si `oscuridad >= 0.5`), medio ángulo 50°, línea de vista; a menos de 1.2 lo notan aunque estén de espaldas (si hay línea de vista). No ven a quien está en el túnel |
| Sospecha por segundo si lo ven | `fuera` +16, `ajena` +14, `prohibido` +45, `noche` +90, `ok` 0 |
| Bajada de sospecha | −2.5/s en situación `ok` y sin ser perseguido; −0.8/s si no lo ven en otra situación |
| `situacion` | `ok` durante la gracia, salvo `prohibido` (guardias, cocina, tierra, calabozo, afuera) y `ajena`, que valen siempre. La gracia cubre los primeros `GRACIA` minutos (en `GRACIA` exacto ya terminó) |
| `noche` | es de noche y está fuera de `celda_propia` en la superficie |
| Reflector | pisar la luz de noche: +90/s |
| Acto ilegal a la vista | `picar`, `cortar`, `ganzua`, `bajar`: sospecha a 100. Esculcar en zona ajena o prohibida: +30, una vez por intento |
| Cancelar | mover el joystick cancela la acción pasados 0.25 s; antes se ignora, para no perderla por soltar tarde el dedo. Las que no tienen tiempo en esta tabla son inmediatas |
| Persecución | empieza con `sospecha >= 100`; persiguen los guardias a menos de 16 casillas, que tardan 0.8 s en reaccionar y mientras tanto no atrapan. Corren a donde lo vieron por última vez (más 0.3 s de intuición) y ahí deambulan buscándolo; si nadie lo ve durante 7 s termina y la sospecha queda en 60 (pisar la luz de un reflector cuenta como que lo vieron). En la zona `tierra`/`patio` también aplica |
| Captura | un guardia que persigue a menos de 0.75 casillas en la misma capa |
| Al ser atrapado | pierde los objetos prohibidos del bolso, sospecha 0, `estado='calabozo'`. `continuar()` → día siguiente 06:00, en su celda, energía 60. Conserva escondite, pesos y túnel si estaba tapado; si el hueco estaba abierto y destapado, el túnel se pierde entero |
| Requisa 10:00 | hueco con `golpes > 0` y sin tapar → se rellena el túnel (golpes 0, cavadas vacías) y sospecha +60. Muñeco en la cama → decomisado, sospecha +30. Si el jugador estaba en el túnel que rellenan, lo sacan a su celda |
| Ronda | un guardia a ≤ 3 casillas de la puerta de la celda. De día solo nota un hueco sin tapar → igual que la requisa. De noche: si el jugador no está en `celda_propia` (superficie) y no hay muñeco → sospecha 100 y lo buscan en la celda; si el hueco está sin tapar → igual que la requisa pero con sospecha 100. Se revisa una vez por pasada, no en cada cuadro |
| Conteo y trabajo | si estuvo menos de 2 s en su sitio en toda la actividad → `FALTAS` |
| Puertas | celdas (`D`) y patio (`P`) abiertas de día y cerradas con llave de noche; `G` siempre cerradas. Presos y guardias las atraviesan. Con `ganzua` (2.5 s, 1 uso) queda abierta hasta el siguiente cambio de actividad. El jugador nunca queda atrapado dentro de una puerta que se cierra |
| Hueco | `picar`: 3 golpes de 1.5 s, 1 uso de pala y 3 de energía cada uno, solo en `HUECO`. Con 3 queda abierto. `tapar` requiere `tapete` (se queda puesto; `destapar` lo devuelve al bolso). Bajar y subir se puede con el tapete puesto |
| Cavar | en el túnel, casilla del frente sin cavar y que no sea roca ni borde del mapa: 1.6 s, 1 uso de pala, 5 de energía. Con menos de 5 de energía no se puede; con 5 exactos sí |
| Salir por el túnel | estar en una casilla cavada bajo `afuera` → acción `salir` → `estado='libre'`, ruta `tunel` |
| Cortar malla | solo de noche (`es_noche`): de día la vigilan las torres y la acción sale bloqueada. 3 s, 1 uso de cortafrío, 6 de energía. Los cortes se reparan a las 06:00 con sospecha +20 |
| Salir por la malla | pisar una casilla `afuera` en la superficie → `estado='libre'`, ruta `malla` |
| Comer | en la barra (`f`) durante una comida, una vez por comida: +35 de energía |
| Trabajar | en un banco (`b`) durante `trabajo`: 3 s, −3 de energía, + `PAGO_PIEZA`; máximo `PIEZAS_POR_DIA`. La sexta pieza baja la sospecha 15 |
| Dormir | en la cama propia de noche, sin persecución, sin el hueco a la vista y sin el muñeco puesto: salta a las 06:00 y energía 100. La sospecha baja 2.5 por cada segundo saltado. Amanecer sin dormir: energía +15 |
| Esculcar | 0.9 s. Cada contenedor tiene 1 objeto al día. Con el bolso lleno, avisa y el objeto se queda |
| Tienda | Chucho atiende en `patio` y `libre`, cuando ya llegó al puesto; el resto del tiempo está cerrada |
| Energía | baja 0.10/s caminando y lo que cuesta cada acción; nada más. `usar` comida con 100 no la gasta. Entre 0 y 100 siempre |
| Fin del día | en 1800 → día + 1, minuto 360, botín y tienda nuevos, puertas abiertas |
| Puntaje | `max(100, 2000 - 150 * (dias - 1) - 200 * atrapado)` |

## Escena 3D
Los modelos se escriben en Python (`herramientas/arte3d/`, contrato en [`ARTE3D.md`](ARTE3D.md)) y `herramientas/generar_modelos.py` los empaca en `recursos/modelos.bin`: vértices de 16 bits, normal, color, brillo propio y metal, comprimidos con gzip. El color va en cada vértice, con la sombra de contacto ya calculada. Solo tienen texturas los cuerpos de los personajes, en `recursos/cuerpos/`.

| Pieza | Qué hace |
|---|---|
| `juego/ui/fondo.py` | Traduce el mapa a piezas: qué modelo va en cada casilla, con qué giro y cuánto baja si tapa al jugador. Después solo cambia lo que cambió (puertas, cortes, hueco, túnel, camas) |
| `juego/ui/mundo.py` | En cada cuadro le cuenta a la escena dónde está cada quien, qué gesto hace, con qué luz y qué marcas lleva |
| `escena/escena.js` | Cámara, luces, conos de visión, reflectores, ayudas y calidad. Es la única puerta: `juego/ui` no usa three.js directamente |
| `escena/bloques.js` | Funde las piezas fijas en bloques de 8×8 casillas: el mapa entero son unas pocas llamadas de dibujo |
| `escena/cuerpos.js` | Lee los cuerpos con texturas (GLB): huesos por nombre, pivotes del archivo, color, normales y rugosidad |
| `escena/actores.js` | Personajes con 11 huesos y poses calculadas (caminar, cavar, comer, dormir, correr…), herramienta en la mano y silueta detrás de los muros |
| `escena/rostro.js` | Pinta la cara de cada personaje y arma sus piezas con volumen (pelo, gafas, sombrero, máscara) a partir de lo que describe `juego/nucleo/rostros.py` |
| `escena/espejo.js` | Los bustos: el que gira en «Personalizar» y los retratos de los paneles, que se dibujan una vez y se guardan en memoria |
| `escena/planta.js` | Lo que se calcula sobre la cuadrícula: hasta dónde llega la vista y el mapa de luz de las lámparas |
| `escena/material.js` | Luz y sombreado, compartidos con el visor de modelos |

- **Cámara:** ortográfica, a 45° y con 40° de elevación, desde el sureste. Una casilla mide 1; x va al este y z al sur (la `y` del mapa); la altura es la `y` de three.js.
- **Controles:** el joystick apunta en la pantalla y `controles.al_mapa` lo gira al mapa. Si el dedo va a menos de 10° de un corredor, el jugador camina derecho.
- **Muros:** solo se quitan los que le tapan la vista al jugador, y vuelven cuando se aleja (`escena/muros.js`). Cada casilla está alta o baja, nunca a media altura: cambia con un desvanecido corto. Las puertas abiertas se quitan igual; las cerradas se quedan, para que se vean.
- **Noche:** las lámparas se calculan una sola vez, recortadas por los muros. Lo que se mueve (linternas, reflectores, jugador) usa hasta 10 focos.
- **Calidad:** si el promedio de 90 cuadros no alcanza, baja la nitidez y después las sombras.
- **Unidades en pantalla:** píxeles CSS en todas las funciones de la escena.
- **three.js recortado:** `herramientas/three.entrada.js` dice qué partes se incluyen y cómo volver a generarlo.

## Aplicación y cáscara
`pwa/arranque.js` carga MicroPython, copia los `.py` y hace: `from juego.principal import Aplicacion; app = Aplicacion()`. Luego llama desde JS `app.cuadro(t_ms)` en cada `requestAnimationFrame`, `app.pausar()` cuando la página se oculta y `app.redimensionar()` al cambiar de tamaño u orientación. `Aplicacion` avisa que está lista con la primera llamada a `cuadro`.

`pwa/arranque.js` también descarga `recursos/modelos.bin` y define `crearEscena(lienzo)`, que usa `mundo.py`.

`index.html` aporta dos nodos: `<canvas id="lienzo">` (mundo) y `<div id="interfaz">` (HUD y paneles en HTML). La hoja `pwa/estilo.css` es de la interfaz.
