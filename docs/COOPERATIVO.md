# Modo cooperativo: contrato

De 1 a 4 presos, cada uno en su teléfono, en la misma cárcel. Uno crea la sala y los demás entran con un código de 4 letras.

## Principios
- **Manda el anfitrión.** Su teléfono corre la única `Partida`. Los invitados mandan su joystick y sus pedidos, y reciben fotos del estado.
- **Un jugador = lo de siempre.** Con un solo jugador `Partida` se comporta igual que en la v1: misma API y mismas pruebas.
- **La interfaz no distingue.** Dibuja y opera una *vista*: la misma API de lectura y acciones que documenta `ARQUITECTURA.md`.
  La cumplen `Partida` (un jugador), `Partida.vista(i)` (anfitrión) y `PartidaRemota` (invitado).
- **Nada de lo que llega es de fiar.** Todo mensaje se valida (tipo, tamaño, rango, lista de nombres permitidos) y nunca lanza ni traba el juego.

## Reglas
| Tema | Regla |
|---|---|
| Celda | Todos comparten `celda_propia`. La cama pasa a ser litera; con 3 o 4 jugadores hay una segunda litera en (19, 16)–(19, 17), que es sólida |
| De cada uno | Posición, energía, sospecha, persecución, situación, bolso, pesos, piezas del día, comida, faltas, acción en curso, veces atrapado, estado |
| De todos | Reloj, mapa, puertas, cortes, túnel, guardias, presos, botín, tienda y escondite (4 casillas más por cada jugador extra) |
| Guardias | Cada uno mira a todos los jugadores. Un guardia persigue a uno a la vez: el que ve más cerca, o el último rastro que siguió |
| Muñecos | Uno por cama. De noche, la ronda alarma por cada jugador ausente que no tenga muñeco en la suya |
| Dormir | Quien se acuesta espera. La noche se salta cuando todos los que siguen `'jugando'` están acostados. Moverse es levantarse |
| Calabozo | El atrapado pierde lo prohibido y espera ahí hasta las 06:00; los demás siguen. Si no queda nadie `'jugando'` y alguien está en el calabozo, amanece enseguida |
| Salir | El que se fuga queda `'libre'` y mira a los demás. La partida termina cuando todos están libres |
| Pausa | No hay: los paneles no detienen el juego |
| Irse | Lo que llevaba pasa al escondite hasta donde quepa. Si se va el anfitrión, se acaba la sala; su partida queda guardada |
| Entrar tarde | Se puede, si hay cupo: aparece en la celda, o en el calabozo si es de noche y la puerta está cerrada, con el bolso vacío |

## API del núcleo
```python
Partida.nueva(semilla, nombres=('Tú',))         # 1 a 4 nombres
p.vista(i) -> Vista                             # API completa de lectura y acciones, para el jugador i
p.sumar_jugador(nombre) -> int                  # índice, o -1 si no cabe
p.retirar_jugador(i)
p.actualizar_todos(dt, mandos)                  # mandos: lista de (mx, my), uno por jugador
p.ejecutar(i, pedido) -> bool                   # pedido de un invitado, sin confiar en él: ['iniciar_accion', 'comer'], ['comprar', 2]…
p.terminada -> bool
```
Además de lo de `ARQUITECTURA.md`, toda vista tiene:
| Atributo | Significado |
|---|---|
| `yo` | índice del jugador |
| `companeros` | lista de objetos con `i, nombre, x, y, dir, moviendo, paso, capa, estado, durmiendo, accion` (id de la acción en curso o `''`) |
| `durmiendo` | está acostado esperando a los demás |
| `esperando` | nombres de los que faltan por acostarse |
| `camas` | lista de `{'x', 'y', 'nivel' (0 abajo, 1 arriba), 'jugador': i, 'muneco': bool, 'durmiendo': bool}`; con un solo jugador, una cama en nivel 0 |

### Fotos
```python
vista.foto(completa: bool) -> dict      # solo tipos JSON. La ligera lleva lo que cambia seguido y las novedades; la completa, todo
r = PartidaRemota(foto_completa)        # en juego/nucleo/remota.py
r.aplicar(foto)                         # completa o ligera; ignora las viejas (llevan número) y las que no son válidas
r.actualizar(dt, mx, my)                # suaviza posiciones entre fotos; mueve al jugador propio de inmediato y corrige sin saltos
r.tomar_pedidos() -> list               # lo que la interfaz pidió con iniciar_accion, usar, comprar…; se manda al anfitrión
```
En `PartidaRemota` las acciones devuelven `True` si se pudo pedir; el resultado llega en la siguiente foto y en sus eventos.
Metas: foto ligera < 1.5 KB, 12 por segundo; construirla < 1 ms en el servidor de desarrollo; una foto completa al entrar y cada 5 s.

## Red
`pwa/red.js` envuelve PeerJS (WebRTC) y entrega mensajes de texto por cola; ningún error de JavaScript cruza hacia Python.
`juego/ui/red.py` lleva la sala (`Sala`): quién está, mandos, fotos, pedidos, reconexión. `juego/ui/vistas_sala.py` arma los paneles.

**Privacidad.** Este modo es opcional y nada se conecta hasta que la persona lo pide. Antes de la primera conexión se le avisa: se usa el servicio
público PeerJS para encontrarse, y ese servicio y los demás jugadores pueden ver su dirección IP. No se usan otros terceros: nada de STUN de Google.
El apodo se escribe en «Personalizar» o al entrar a la sala, máximo 12 caracteres; queda en el teléfono de su dueño y sale ya escrito la próxima vez. Ni el apodo ni el rostro salen de la sala, y los demás teléfonos no los guardan.

**Rostros.** El que hizo cada persona viaja como 14 números en el saludo (`hola`) y en la lista de la sala (`sala`), y se revisa con `es_valido`.
Quien no ha hecho el suyo manda `null`: sale de la semilla de la partida y su puesto, así que todos lo ven igual. `Mundo` vuelve a armar al
jugador si su rostro llega después que él o si en su puesto se sienta otra persona.

## Unión con el juego
`juego/ui/en_linea.py` (`EnLinea`) une la sala con `Aplicacion`. Se importa la primera vez que alguien abre «Fuga en grupo»; quien juega solo no la carga.

| Momento | Anfitrión | Invitado |
|---|---|---|
| Cada cuadro | `ejecutar` los pedidos, `actualizar_todos` con los mandos, `enviar_foto` a quien le toque | `enviar_mando`, `actualizar`, `enviar_pedidos` |
| Llega una foto | — | la `'nueva'` crea la `PartidaRemota`; las demás se le aplican. Tras reconectar se sigue con la misma |
| Alguien entra o se va | `sumar_jugador` / `retirar_jugador`, a través de `sala.al_entrar` y `sala.al_salir` | lo cuenta la foto |
| Guardar | cada 10 s y al ocultar la app, en `fuga-patio-4-grupo` | no guarda |

- **Paneles:** ninguno detiene el juego. Los que muestran algo que otro puede cambiar se repintan solos si quedaron viejos (`cuidar_panel_abierto`).
- **Calabozo o libre:** la cámara, la luz y el nivel (superficie o túnel) siguen al primer compañero que esté `'jugando'` (`Mundo.espectador`).
- **Apodos:** `juego/ui/apodos.py` los pone sobre cada compañero; si está fuera de la pantalla, en el borde más cercano.
- **Seguir otro día:** `Partida.retomar(d, nombres)` reparte lo guardado entre quienes estén en la sala, por apodo.

## Pruebas
- `tests/test_red.py`: la sala con un transporte de mentira, incluidos mensajes dañados y pérdida de paquetes.
- `herramientas/probar_sala.cjs`: `red.js` y PeerJS de verdad entre 4 páginas, con un servidor de señales local.
- `herramientas/partida_en_grupo.cjs`: el juego completo en 4 páginas, usando la pantalla: entrar, jugar, caer, volver, fugarse y arrancar otra.

Ninguna toca el servicio público de PeerJS: eso se prueba con dos teléfonos, uno en wifi y otro en datos.
