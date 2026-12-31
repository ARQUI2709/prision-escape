# Fuga del Patio 4 — Plan de desarrollo

Estado: v2 en nivel 10/11 · falta probar en teléfonos reales · Rostros (v0.3): niveles 1–3 aprobados, pantalla «Personalizar» y rostros en grupo aprobados; apodo y retratos aprobados; portada e íconos rehechos con la cara que escogió David · Última actualización: 2026-12-31

## 1. Misión
- **Problema:** tener un juego de fuga con estrategia y planeación que se pueda jugar en el iPhone en ratos cortos, sin instalar nada desde una tienda.
- **Para quién:** el dueño del proyecto y sus amigos, que lo reciben por un enlace.
- **Dónde lo usa:** iPhone, instalado desde Safari a la pantalla de inicio; en vertical y en horizontal; con o sin conexión. Un jugador por teléfono; en grupo, hasta 4 teléfonos con conexión.
- **Cómo debe funcionar:** se ve en 3D isométrico. El jugador cumple la rutina diaria de la cárcel, consigue y fabrica objetos a escondidas y se fuga sin que lo descubran.
- **Ambiente:** cárcel latinoamericana ficticia, con humor y jerga local. Nombre, personajes, textos y gráficos originales.
- **Alcance de la v1:**
  - 1 cárcel completa.
  - Rutina diaria: conteo, comida, trabajo, patio y celda.
  - Guardias con campo de visión y nivel de sospecha.
  - Inventario y fabricación de objetos.
  - 2 rutas de fuga.
  - Guardado automático en el teléfono.
- **Alcance de la v2:**
  - Estética 3D isométrica en lugar de pixel art: presos, guardias, escenarios, muebles, decoraciones, objetos e interfaz.
  - Cooperativo de 2 a 4, cada uno en su teléfono, con un código de sala de 4 letras.
- **Fuera de alcance:** varias cárceles, competitivo, chat, servidor propio, cuentas, tabla de puntajes en línea, compras, anuncios, App Store.
- **Privacidad:** solo, no envía nada; la partida queda en el teléfono. En grupo se conecta por PeerJS, un servicio público de terceros: ese servicio y los demás jugadores pueden ver la dirección IP, y así se avisa antes de la primera conexión. El apodo solo llega a la sala.
- **Terminado cuando:**
  1. Se instala desde Safari y abre a pantalla completa.
  2. Funciona en modo avión después de la primera carga.
  3. Se puede ganar por cada una de las 2 rutas de fuga.
  4. Al girar el teléfono la interfaz se adapta y no se pierde la partida.
  5. Al cerrar y volver a abrir, la partida continúa donde iba.
  6. Se juega fluido (30 cuadros por segundo o más) en un iPhone real.
  7. Cuatro teléfonos entran con un código, se fugan juntos, y quien se cae vuelve a su puesto.

### Rostros (v0.3, aprobado el 2026-12-31)
- **Misión:** cada jugador tiene su cara y cada partida trae presos y guardias distintos; todo en el teléfono y sin conexión.
- **Fuera de alcance:** fotos reales, cambiar uniforme o cuerpo, compartir rostros fuera de la sala.
- **Terminado cuando:** (1) el rostro se conserva al cerrar y abrir; (2) una partida guardada muestra las mismas caras; (3) ninguna combinación atraviesa la cabeza ni se sale del gorro; (4) todos los guardias llevan gorro.
- **Avance:** hecho: generador, 25 piezas (cinco son máscaras: solo salen si se escogen), cuerpos nuevos en el juego, chaza de Chucho y pantalla «Personalizar» con su guardado (`herramientas/probar_personalizar.cjs`). En grupo, los demás ven el rostro de cada quien. Los retratos de diálogos, tienda, pausa, calabozo, gavilla, ayuda y mapa muestran esas mismas caras. Portada e íconos rehechos y modelos viejos retirados. Falta: probar en teléfonos reales.

## 2. Diseño (flujo)
```mermaid
flowchart TD
  T[Título] --> G{¿Hay partida guardada?}
  G -- Sí --> C[Continuar]
  G -- No --> B[Bienvenida de Don Efraín] --> D
  C --> D[Día: conteo, comidas, trabajo, patio, celda]
  D --> S{¿Estás donde toca?}
  S -- Sí --> OK[La sospecha baja · trabajas, compras, fabricas] --> F
  S -- No --> V{¿Te ve un guardia?}
  V -- No --> F
  V -- Sí --> M{¿Sospecha al máximo?}
  M -- No --> F
  M -- Sí --> P[Persecución] --> A{¿Te alcanzan?}
  A -- Sí --> K[Calabozo: pierdes lo prohibido] --> D
  A -- No --> F
  F{¿Completaste una ruta?} -- No --> D
  F -- Sí --> L[¡Libre! Días, ruta y puntaje]
```
- **Pantallas:** título, juego, bolso y fabricación, escondite, tienda, diálogo, plan y mapa, pausa, calabozo, victoria.
- **Pantallas en grupo:** aviso de conexión, apodo y código, sala de espera, gavilla (pausa que no detiene), novedad, boleta de grupo, reconectando y sala cerrada.
- **Ruta 1 — El túnel:** pala, tapete y muñeco; se cava desde la celda por debajo del muro.
- **Ruta 2 — La malla:** ganzúa, cortafrío y muñeco; se cruza el patio de noche esquivando los reflectores.
- **Al ser atrapado:** calabozo. Se pierde lo prohibido que se lleva encima; se conserva lo escondido y el túnel tapado.
- **Ritmo:** un día dura 6 minutos reales; una fuga toma entre 3 y 6 días.

### Jugar en grupo
```mermaid
flowchart TD
  T[Título: Fuga en grupo] --> A{¿Ya aceptó el aviso de PeerJS y la IP?}
  A -- No --> V[Aviso] -- Entendido --> E
  V -- Mejor juego solo --> T
  A -- Sí --> E[Apodo]
  E -- Crear --> C[Código de 4 letras] --> S[Sala de espera]
  E -- Entrar --> X{¿Existe y tiene cupo?}
  X -- No --> N[Dice por qué] --> E
  X -- Sí --> S
  S --> J[Juegan en la misma cárcel]
  J --> R{¿Se cortó?}
  R -- Un invitado --> G[Se le guarda el puesto 60 s] --> J
  R -- El anfitrión se fue --> F[Se cierra la sala; queda guardada en su teléfono]
  J --> L{¿Salieron todos?}
  L -- No --> M[El que salió o cayó mira a los demás] --> J
  L -- Sí --> B[Boleta de grupo] --> S
```

**Personalizar:** Título → Personalizar (cabeza 3D que gira con el dedo, una pestaña por parte, «al azar») → ¿Guardar? → teléfono. Nueva partida → ¿hay un rostro guardado y válido? sí: se usa · no: sale al azar. La semilla de la partida genera presos y guardias.

## 3. Arquitectura
**Rostros:** el catálogo, el azar y la validación viven en Python (`juego/datos/rostros.py`, `juego/nucleo/rostros.py`); `escena/rostro.js` los dibuja. Las máscaras llevan dibujo y relieve, y tapan lo que cubren. Van pintados ojos, cejas, boca, marcas y barba corta; con volumen, nariz, pelo, barba larga, gafas, sombreros y aretes.

Detalle completo y contrato entre capas en [`ARQUITECTURA.md`](ARQUITECTURA.md).
- **Stack:** Python con MicroPython (WebAssembly) + three.js para la escena 3D + HTML para HUD y paneles + PeerJS (WebRTC) para jugar en grupo.
- **Arte:** los modelos se escriben como código en Python y se empacan en un solo archivo. Guía en [`ARTE3D.md`](ARTE3D.md).
- **Cooperativo:** el teléfono de quien crea la sala corre la única partida; los demás mandan su joystick y reciben fotos del estado. Contrato en [`COOPERATIVO.md`](COOPERATIVO.md).
- **Por qué MicroPython y no Pyodide:** medido en navegador con la CPU frenada 4×, arranca en 0,1 s contra 6,4 s y pesa 0,23 MB contra 6,3 MB.
- **Despliegue:** GitHub Pages desde la rama `main`, carpeta raíz. Gratis para repositorios públicos.
- **Datos:** la partida vive en `localStorage` de cada teléfono; la de grupo, aparte, en el de quien creó la sala. No hay servidor propio ni credenciales.
- **Límites:** GitHub Pages permite 1 GB por sitio y 100 GB de tráfico al mes; el juego pesa 9,3 MB; la mitad (4,7 MB) son los tres cuerpos base con texturas.

## 5. Modelo de datos
| Entidad | Campos principales | Dónde |
|---|---|---|
| Partida | dia, minuto, sospecha, energia, pesos, estado | `nucleo/partida.py` |
| Personaje | x, y, dir, paso | `nucleo/` |
| Inventario | casillas `[id, usos]`, capacidad | `nucleo/inventario.py` |
| Túnel | golpes, tapado, cavadas | `nucleo/tunel.py` |
| Objeto | nombre, desc, prohibido, usos, precio, energia | `datos/objetos.py` |
| Actividad | inicio, id, nombre, zonas, momento | `datos/horario.py` |

- **Rostro:** 14 números, uno por parte. El propio va en `localStorage`, clave `fuga-patio-4-rostro`. El apodo va con los ajustes, y sale ya escrito en la sala. Los rostros de presos y guardias no se guardan: salen de la clave `rostros` de la partida (la semilla).

## 6. Reglas y validaciones
- Un rostro dañado se descarta y sale otro al azar. Las opciones nuevas del catálogo van siempre al final. Todo guardia lleva gorro.
Tabla completa con casos límite en [`ARQUITECTURA.md`](ARQUITECTURA.md#reglas-del-juego).

## 7. Procesos repetitivos
- Bucle de cuadros: la lógica avanza como máximo 0,05 s por paso y 3 pasos por cuadro; si el teléfono se atrasa, el juego va más lento en vez de saltar.
- Rutas de guardias y presos: búsqueda incremental, máximo ~400 casillas por cuadro, con resultados en caché.
- Guardado automático: cada 10 s, en cada cambio de actividad y al ocultar la app.

## 8. Funciones principales
Ver la API en [`ARQUITECTURA.md`](ARQUITECTURA.md#api-del-núcleo-juegonucleopartidapartida).

## 9. Integración (recorrido punta a punta)
- `herramientas/partida_en_pantalla.cjs` juega partidas completas usando solo joystick, botones y paneles. Ganó por ambas rutas, sin errores.
- `herramientas/partida_en_grupo.cjs` une 4 páginas del juego: entran por enlace y por código, juegan, uno cae al calabozo, a otro se le corta y vuelve, otro se va, se fugan, arrancan otra y retoman una guardada.

## 10. Pruebas — 675/675 superadas
| Qué | Resultado |
|---|---|
| Reglas de la lógica, cooperativo, fotos, red y rostros, dentro de MicroPython | 358/358 |
| Cuerpos con texturas y piezas de los rostros | 176/176 |
| «Personalizar», apodo y retratos, usando la pantalla | 70/70 |
| Partida completa en pantalla: túnel (vertical) y malla (horizontal) | Ganadas las dos |
| Red con PeerJS entre 4 páginas, servidor de señales local | 28/28 |
| Partida en grupo en 4 páginas, usando la pantalla | 41/41 |
| Costo de dibujar los 17 personajes a la vez, 2.1.0 frente a 2.0.1 (Intel UHD 630) | 10,8 ms frente a 10,1 ms por cuadro (mediana de 3 tandas) |
| Equilibrio en grupo: 2, 3 y 4 jugadores, 16 semillas por ruta | Ganadas 94 de 96; túnel 3–4 días, malla casi siempre 2–6 |
| Corrimiento del invitado con 100 ms de ida y vuelta | Máximo 1,04 casillas; se corrige en 0,32 s |
| Sin conexión en subcarpeta, con partida guardada | Bien; el modo en grupo avisa que no hay internet |
| Pedidos a otros sitios jugando solo | Ninguno |
| Tiempo de Python por cuadro | Media 0,3–0,9 ms con uno; 0,6 ms de lógica con cuatro; el límite para 60 fps es 16 ms |

**Sin verificar:** Safari en un iPhone real (fluidez del 3D, sonido, instalación, segundo plano) y el servicio público de PeerJS en redes de verdad. Solo se probó en Chromium y con un servidor de señales local.

## 11. Entrega y mantenimiento
- **URL prevista:** https://arqui2709.github.io/prision-escape/ (requiere activar Pages, ver README).
- **Versión:** 0.3.3, candidata hasta probarla en un iPhone y en grupo con dos teléfonos, uno en wifi y otro en datos.
- **Respaldos:** el código está en GitHub. La partida vive solo en el teléfono; borrar los datos de Safari o desinstalar la app la elimina.
- **Revisión periódica:** probar tras cada versión mayor de iOS. MicroPython, three.js, PeerJS y las tipografías están copiados en el repositorio. Lo único que depende de un tercero es encontrarse en grupo: si el servicio público de PeerJS cambia o cierra, ese modo deja de funcionar y el de un jugador sigue igual.

## Registro de decisiones
- 2026-12-31 — La versión pasa de 2.2.0 a 0.3.0 — pedido expreso: el juego aún no se ha publicado. Las anteriores conservan su número.
- 2026-12-29 — Lógica del juego en Python dentro del navegador — es el lenguaje pedido, e iOS no ejecuta Python de forma nativa.
- 2026-12-29 — Una cárcel completa como v1 — permite jugar de principio a fin antes de crecer.
- 2026-12-29 — Vertical y horizontal — pedido expreso; obliga a diseñar y probar dos interfaces.
- 2026-12-29 — Ambiente latinoamericano ficticio — identidad propia frente a otros juegos del género.
- 2026-12-29 — Rutas de fuga: túnel y malla — una premia la paciencia y la otra el sigilo.
- 2026-12-29 — MicroPython en lugar de Pyodide — arranque casi instantáneo y descarga 27 veces menor.
- 2026-12-29 — Se publica desde `main` — autorizado crear la rama cuando la v1 esté probada.
- 2026-12-29 — Nombre: «Fuga del Patio 4».
- 2026-12-30 — La malla solo se corta de noche y los guardias persiguen a 4,5 en vez de 4,7 — equilibrio: de día la fuga era trivial y de cerca casi nadie escapaba.
- 2026-12-30 — 3D real con three.js en lugar de pixel art — pedido expreso; permite sombras, luz de noche y muros que bajan para no tapar al preso. three.js va recortado para que pese menos.
- 2026-12-30 — Modelos escritos como código, no hechos en un programa de modelado — son originales, pesan poco y se corrigen con un cambio de texto.
- 2026-12-30 — Cooperativo de hasta 4 y no competitivo — aprobado; aprovecha la misma cárcel y las mismas rutas.
- 2026-12-30 — Código corto con PeerJS — aprobado sabiendo que ese servicio ve la IP. Se le quitó el servidor STUN de Google que trae de fábrica, para no sumar otro tercero.
- 2026-12-30 — En grupo nada pausa el juego — pausar el de uno detendría el de todos.
- 2026-12-30 — Si se va quien creó la sala, se acaba para todos — pasarle la partida a otro teléfono en caliente es complejo y frágil; a cambio, queda guardada y se puede seguir otro día.
- 2026-12-30 — La puerta del fondo del pasillo se deja como atajo — premia explorar con la ganzúa.
- 2026-12-30 — En el iPhone instalado, el alto sale de `screen` cuando a la página le falta solo la barra de estado, y en iOS 26 el HUD baja 24 px — una captura real mostró una franja vacía abajo y el HUD difuminado; falta confirmarlo en el teléfono.
- 2026-12-30 — Presos y guardias con el cuerpo y los uniformes de una imagen de referencia — pedido expreso: caqui con naranja igual para todos los presos y jugadores, camuflado azul con gorra para los guardias.
- 2026-12-30 — Rostros y detalles de la ropa pintados sobre el cuerpo — en relieve se veían extraños.
- 2026-12-30 — Codos y rodillas articulados — las animaciones se veían robóticas. El límite por personaje sube de 5000 a 7000 triángulos.
- 2026-12-31 — Tres cuerpos base en GLB con texturas y sin límite de triángulos — pedido expreso; los personajes actuales siguen con color por vértice. Los pivotes salen del archivo, no de `humano.py`.
- 2026-12-31 — `preso-juego` y `guardia-juego` reemplazan a los personajes anteriores, con rostro generado — aprobado. Los rasgos ligados al apodo (las pecas de Pecas, el pelo rubio de El Mono) no cambian.
- 2026-12-31 — Chucho atiende la chaza en lugar de Doña Chela — pedido expreso; es un preso más, así que hay que esperar a que llegue al puesto.
- 2026-12-31 — En grupo, los demás ven tu rostro — aprobado; a la sala solo viajan 14 números.
- 2026-12-31 — En el iPhone instalado, el documento mide lo que la pantalla y el HUD baja 44 px en vez de 24 — el teléfono mostró que agrandar solo el juego no quita la franja, porque iOS recorta lo que pasa del borde de la página. Se conserva `black-translucent`: quitarlo obligaría a reinstalar y se podría perder la partida. Falta confirmarlo en el teléfono.
- 2026-12-31 — Solo se quitan los muros que tapan al jugador, sin movimiento visible — pedido expreso. Las puertas abiertas que lo tapan también desaparecen; las cerradas se quedan, porque hay que saber que están ahí.
- 2026-12-31 — Los muros que se quitan forman un cuadro de 4 × 4 casillas del jugador hacia abajo, y las puertas nunca desaparecen — pedido expreso; reemplaza la regla anterior.
