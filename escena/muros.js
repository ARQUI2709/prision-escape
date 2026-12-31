// Qué muros se quitan de en medio para que se vea al jugador: los de un cuadro que va de su casilla hacia abajo en la
// pantalla. Cada casilla está alta o baja, nunca a media altura: el cambio es un desvanecido corto.
// La tarjeta gráfica lee el estado de cada casilla en una textura (ver HUNDIR en material.js).
import { DataTexture } from '../motor/three.min.js';

const DESVANECE = 0.16;                 // segundos
const CUADRO = 4;                       // casillas por lado: la del jugador y las que siguen hacia el este y el sur
const HOLGURA = 0.2;                    // cuánto hay que entrar en otra casilla para que el cuadro se corra: así no parpadea en el borde

export class Muros {
  constructor(uniformes) {
    this.uniformes = uniformes;
    this.empezar(1, 1);
  }

  empezar(ancho, alto) {
    this.ancho = ancho;
    this.casillas = new Map();          // índice → { x, y, baja, parte }
    this.x = this.y = 0;                // esquina del cuadro
    this.cambiando = false;
    this.uniformes.uMuros.value.dispose();
    this.textura = this.uniformes.uMuros.value = new DataTexture(new Uint8Array(ancho * alto * 4), ancho, alto);
    this.textura.needsUpdate = true;
  }

  /** La casilla (x, y) tiene un muro que se puede quitar. */
  anotar(x, y) {
    const i = y * this.ancho + x;
    if (!this.casillas.has(i)) this.casillas.set(i, { x, y, baja: false, parte: 0 });
  }

  baja(x, y) { return Boolean(this.casillas.get(y * this.ancho + x)?.baja); }

  /** `deUna`: sin desvanecido, cuando la cámara aparece en otro lugar. */
  actualizar(jx, jy, dt, deUna) {
    const { data } = this.textura.image;
    let cambio = false;
    const correr = (esquina, j) => (deUna || j < esquina - HOLGURA || j > esquina + 1 + HOLGURA ? Math.floor(j) : esquina);
    this.x = correr(this.x, jx);
    this.y = correr(this.y, jy);
    this.cambiando = false;
    for (const [i, c] of this.casillas) {
      c.baja = c.x >= this.x && c.x < this.x + CUADRO && c.y >= this.y && c.y < this.y + CUADRO;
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
