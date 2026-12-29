# Prision Escape — Plan de desarrollo

Estado: Nivel 1/11 aprobado · Última actualización: 2026-12-29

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

## Registro de decisiones
- 2026-12-29 — Lógica del juego en Python dentro del navegador — es el lenguaje pedido, e iOS no ejecuta Python de forma nativa.
- 2026-12-29 — Una cárcel completa como v1 — permite jugar de principio a fin antes de crecer.
- 2026-12-29 — Vertical y horizontal — pedido expreso; obliga a diseñar y probar dos interfaces.
- 2026-12-29 — Ambiente latinoamericano ficticio — identidad propia frente a otros juegos del género.
