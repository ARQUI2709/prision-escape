// Lo que se calcula sobre la cuadrícula del mapa: hasta dónde se ve, dónde da la luz y dónde hay sombra de contacto.
import { CanvasTexture, LinearFilter, NoColorSpace } from '../motor/three.min.js';

export const LIBRE = 0, MURO = 1, MUEBLE = 2;
const DETALLE = 8;          // puntos del mapa de luz por casilla
const BORDE = 3;            // casillas alrededor del mapa

/** Casillas del mapa. `letras`: un carácter por casilla, '0' libre, '1' muro, '2' mueble. */
export class Planta {
  constructor(ancho, alto, letras) {
    this.ancho = ancho;
    this.alto = alto;
    this.tipo = Uint8Array.from(letras, Number);
    this.opaco = this.tipo.map((t) => (t === MURO ? 1 : 0));    // cambia al abrir y cerrar puertas
  }

  tapa(x, y, si) { this.opaco[y * this.ancho + x] = si ? 1 : 0; }

  /** Distancia libre desde (x, y) hacia (dx, dy), casilla por casilla. */
  rayo(mapa, x, y, dx, dy, alcance) {
    const { ancho, alto } = this;
    let cx = Math.floor(x), cy = Math.floor(y);
    const ax = dx ? Math.abs(1 / dx) : 1e9, ay = dy ? Math.abs(1 / dy) : 1e9;
    const px = dx > 0 ? 1 : -1, py = dy > 0 ? 1 : -1;
    let tx = (dx > 0 ? cx + 1 - x : x - cx) * ax, ty = (dy > 0 ? cy + 1 - y : y - cy) * ay;
    for (;;) {
      let t;
      if (tx < ty) { t = tx; tx += ax; cx += px; } else { t = ty; ty += ay; cy += py; }
      if (t >= alcance) return alcance;
      if (cx < 0 || cy < 0 || cx >= ancho || cy >= alto || mapa[cy * ancho + cx]) return t;
    }
  }

  /** Textura vista desde arriba: rojo = luz de las lámparas, recortada por los muros; verde = sombra de contacto del piso. */
  mapaDeLuz(lamparas) {
    const w = (this.ancho + BORDE * 2) * DETALLE, h = (this.alto + BORDE * 2) * DETALLE;
    const luz = new Float32Array(w * h);
    const muros = this.tipo.map((t) => (t === MURO ? 1 : 0));
    for (let k = 0; k < lamparas.length; k += 3) {
      const [lx, ly, radio] = [lamparas[k], lamparas[k + 1], lamparas[k + 2]];
      const x0 = Math.max(0, Math.floor((lx - radio + BORDE) * DETALLE)), x1 = Math.min(w - 1, Math.ceil((lx + radio + BORDE) * DETALLE));
      const y0 = Math.max(0, Math.floor((ly - radio + BORDE) * DETALLE)), y1 = Math.min(h - 1, Math.ceil((ly + radio + BORDE) * DETALLE));
      for (let j = y0; j <= y1; j++) {
        for (let i = x0; i <= x1; i++) {
          const dx = (i + 0.5) / DETALLE - BORDE - lx, dy = (j + 0.5) / DETALLE - BORDE - ly;
          const d = Math.hypot(dx, dy);
          if (d >= radio) continue;
          // Medio paso más allá: la cara del muro que mira a la lámpara también recibe luz.
          if (d > 0.3 && this.rayo(muros, lx, ly, dx / d, dy / d, d) < d - 0.45) continue;
          const f = 1 - d / radio;
          luz[j * w + i] = Math.min(1, luz[j * w + i] + f * f * (3 - 2 * f) * 0.95);
        }
      }
    }
    const lleno = new Float32Array(w * h);
    for (let y = 0; y < this.alto; y++) {
      for (let x = 0; x < this.ancho; x++) {
        const t = this.tipo[y * this.ancho + x];
        if (!t) continue;
        const m = t === MUEBLE ? 1 : 0;         // los muebles no llenan toda la casilla
        for (let j = m; j < DETALLE - m; j++) {
          const fila = ((y + BORDE) * DETALLE + j) * w + (x + BORDE) * DETALLE;
          lleno.fill(t === MURO ? 1 : 0.75, fila + m, fila + DETALLE - m);
        }
      }
    }
    const sombra = difuminar(difuminar(lleno, w, h, 3), w, h, 3);
    const lienzo = document.createElement('canvas');
    lienzo.width = w;
    lienzo.height = h;
    const ctx = lienzo.getContext('2d');
    const imagen = ctx.createImageData(w, h);
    const suave = difuminar(luz, w, h, 1);
    for (let i = 0; i < w * h; i++) {
      imagen.data[i * 4] = suave[i] * 255;
      imagen.data[i * 4 + 1] = 255 * (1 - 0.62 * Math.min(1, sombra[i] * 1.15));
      imagen.data[i * 4 + 3] = 255;
    }
    ctx.putImageData(imagen, 0, 0);
    const textura = new CanvasTexture(lienzo);
    textura.flipY = false;
    textura.colorSpace = NoColorSpace;
    textura.minFilter = textura.magFilter = LinearFilter;
    textura.generateMipmaps = false;
    return { textura, medidas: [-BORDE, -BORDE, this.ancho + BORDE * 2, this.alto + BORDE * 2] };
  }
}

/** Promedio en cuadro de lado 2r + 1. */
function difuminar(datos, w, h, r) {
  const paso = new Float32Array(datos.length), salida = new Float32Array(datos.length);
  const lado = 2 * r + 1;
  for (let y = 0; y < h; y++) {
    let suma = 0;
    for (let x = -r; x < w; x++) {
      suma += (x + r < w ? datos[y * w + x + r] : 0) - (x - r - 1 >= 0 ? datos[y * w + x - r - 1] : 0);
      if (x >= 0) paso[y * w + x] = suma / lado;
    }
  }
  for (let x = 0; x < w; x++) {
    let suma = 0;
    for (let y = -r; y < h; y++) {
      suma += (y + r < h ? paso[(y + r) * w + x] : 0) - (y - r - 1 >= 0 ? paso[(y - r - 1) * w + x] : 0);
      if (y >= 0) salida[y * w + x] = suma / lado;
    }
  }
  return salida;
}
