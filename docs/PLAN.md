# Fuga del Patio 4 — Plan de desarrollo

Estado: Nivel 4/11 en curso (1–3 aprobados) · Última actualización: 2026-12-29

## 1. Misión
- **Problema:** tener un juego de fuga con estrategia y planeación que se pueda jugar en el iPhone en ratos cortos, sin instalar nada desde una tienda.
- **Para quién:** el dueño del proyecto y sus amigos, que lo reciben por un enlace.
- **Dónde lo usa:** iPhone, instalado desde Safari a la pantalla de inicio; en vertical y en horizontal; con o sin conexión. Un jugador por teléfono.
- **Cómo debe funcionar:** se ve desde arriba. El jugador cumple la rutina diaria de la cárcel, consigue y fabrica objetos a escondidas y se fuga sin que lo descubran.
- **Ambiente:** cárcel latinoamericana ficticia, con humor y jerga local. Nombre, personajes, textos y gráficos originales.
- **Alcance de la v1:**
  - 1 cárcel completa.
  - Rutina diaria: conteo, comida, trabajo, patio y celda.
  - Guardias con campo de visión y nivel de sospecha.
  - Inventario y fabricación de objetos.
  - 2 rutas de fuga.
  - Guardado automático en el teléfono.
- **Fuera de alcance (v1):** varias cárceles, multijugador, cuentas, tabla de puntajes en línea, compras, anuncios, App Store.
- **Privacidad:** no pide ni envía datos personales; la partida queda solo en el teléfono.
- **Terminado cuando:**
  1. Se instala desde Safari y abre a pantalla completa.
  2. Funciona en modo avión después de la primera carga.
  3. Se puede ganar por cada una de las 2 rutas de fuga.
  4. Al girar el teléfono la interfaz se adapta y no se pierde la partida.
  5. Al cerrar y volver a abrir, la partida continúa donde iba.
  6. Se juega fluido (30 cuadros por segundo o más) en un iPhone real.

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
- **Ruta 1 — El túnel:** pala, tapete y muñeco; se cava desde la celda por debajo del muro.
- **Ruta 2 — La malla:** ganzúa, cortafrío y muñeco; se cruza el patio de noche esquivando los reflectores.
- **Al ser atrapado:** calabozo. Se pierde lo prohibido que se lleva encima; se conserva lo escondido y el túnel tapado.
- **Ritmo:** un día dura 6 minutos reales; una fuga toma entre 3 y 6 días.

## 3. Arquitectura
Detalle completo y contrato entre capas en [`ARQUITECTURA.md`](ARQUITECTURA.md).
- **Stack:** Python con MicroPython (WebAssembly) + canvas 2D + HTML para HUD y paneles.
- **Por qué MicroPython y no Pyodide:** medido en navegador con la CPU frenada 4×, arranca en 0,1 s contra 6,4 s y pesa 0,23 MB contra 6,3 MB.
- **Despliegue:** GitHub Pages desde la rama `main`, carpeta raíz. Gratis para repositorios públicos.
- **Datos:** la partida vive en `localStorage` de cada teléfono. No hay servidor ni credenciales.
- **Límites:** GitHub Pages permite 1 GB por sitio y 100 GB de tráfico al mes; el juego pesa menos de 1 MB.

## 5. Modelo de datos
| Entidad | Campos principales | Dónde |
|---|---|---|
| Partida | dia, minuto, sospecha, energia, pesos, estado | `nucleo/partida.py` |
| Personaje | x, y, dir, paso | `nucleo/` |
| Inventario | casillas `[id, usos]`, capacidad | `nucleo/inventario.py` |
| Túnel | golpes, tapado, cavadas | `nucleo/tunel.py` |
| Objeto | nombre, desc, prohibido, usos, precio, energia | `datos/objetos.py` |
| Actividad | inicio, id, nombre, zonas, momento | `datos/horario.py` |

## 6. Reglas y validaciones
Tabla completa con casos límite en [`ARQUITECTURA.md`](ARQUITECTURA.md#reglas-del-juego).

## Registro de decisiones
- 2026-12-29 — Lógica del juego en Python dentro del navegador — es el lenguaje pedido, e iOS no ejecuta Python de forma nativa.
- 2026-12-29 — Una cárcel completa como v1 — permite jugar de principio a fin antes de crecer.
- 2026-12-29 — Vertical y horizontal — pedido expreso; obliga a diseñar y probar dos interfaces.
- 2026-12-29 — Ambiente latinoamericano ficticio — identidad propia frente a otros juegos del género.
- 2026-12-29 — Rutas de fuga: túnel y malla — una premia la paciencia y la otra el sigilo.
- 2026-12-29 — MicroPython en lugar de Pyodide — arranque casi instantáneo y descarga 27 veces menor.
- 2026-12-29 — Se publica desde `main` — autorizado crear la rama cuando la v1 esté probada.
- 2026-12-29 — Nombre: «Fuga del Patio 4».
