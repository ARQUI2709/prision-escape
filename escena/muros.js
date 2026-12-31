// Qué muros se quitan de en medio para que se vea al jugador. Cada casilla está alta o baja, nunca a media altura: el cambio
// es un desvanecido corto. La tarjeta gráfica lee el estado de cada casilla en una textura (ver HUNDIR en material.js).
import { DataTexture } from '../motor/three.min.js';
import { ELEVACION } from './material.js';

const DESVANECE = 0.16;                 // segundos
const TAPA = 1 / Math.tan(ELEVACION * Math.PI / 180);   // casillas que tapa detrás de sí un muro, por cada una de altura
const FONDO = 1.1, LADO = 1.7;          // cuánto se despeja de más: detrás del muro y a cada lado del jugador
const CERCA_MURO = 0.45;                // desde dónde empieza a tapar el centro de la casilla
const CERCA_PUERTA = -0.6;              // el marco va en la cara de adelante: tapa aun parado en el umbral
const HOLGURA = 0.5;                    // para volver a aparecer debe quedar más lejos: así no parpadea en el límite

export class Muros {
  constructor(uniformes) {
    this.uniformes = uniformes;
    this.empezar(1, 1);
  }

  empezar(ancho, alto) {
    this.ancho = ancho;
    this.casillas = new Map();          // índice → { x, y, alto, cerca, baja, parte }
    this.cambiando = false;
    this.uniformes.uMuros.value.dispose();
    this.textura = this.uniformes.uMuros.value = new DataTexture(new Uint8Array(ancho * alto * 4), ancho, alto);
    this.textura.needsUpdate = true;
  }

  /** La casilla (x, y) tiene algo que baja `alto`. */
  anotar(x, y, alto, esPuerta) {
    const i = y * this.ancho + x, ya = this.casillas.get(i);
    if (ya) ya.alto = Math.max(ya.alto, alto);
    else this.casillas.set(i, { x: x + 0.5, y: y + 0.5, alto, cerca: esPuerta ? CERCA_PUERTA : CERCA_MURO, baja: false, parte: 0 });
  }

  baja(x, y) { return Boolean(this.casillas.get(y * this.ancho + x)?.baja); }

  /** `deUna`: sin desvanecido, cuando la cámara aparece en otro lugar. */
  actualizar(jx, jy, dt, deUna) {
    const { data } = this.textura.image;
    let cambio = false;
    this.cambiando = false;
    for (const [i, c] of this.casillas) {
      const dx = c.x - jx, dy = c.y - jy, holgura = c.baja ? HOLGURA : 0;
      const frente = (dx + dy) * Math.SQRT1_2, lado = Math.abs(dx - dy) * Math.SQRT1_2;
      c.baja = frente > c.cerca - holgura && frente < c.alto * TAPA + FONDO + holgura && lado < LADO + holgura;
      const meta = c.baja ? 1 : 0;
      if (c.parte === meta) continue;
      const paso = deUna ? 1 : dt / DESVANECE;
      c.parte = c.baja ? Math.min(1, c.parte + paso) : Math.max(0, c.parte - paso);
      if (c.parte !== meta) this.cambiando = true;
      data[i * 4] = Math.round(c.parte * 255);
      cambio = true;
    }
    if (cambio) this.textura.needsUpdate = true;
  }
}
