// Lee recursos/modelos.bin (lo escribe herramientas/arte3d/empacar.py) y entrega geometrías listas para dibujar.
import { BufferAttribute, BufferGeometry, InterleavedBuffer, InterleavedBufferAttribute } from '../motor/three.min.js';

export async function leerModelos(respuesta) {
  const claro = respuesta.body.pipeThrough(new DecompressionStream('gzip'));
  return new Modelos(await new Response(claro).arrayBuffer());
}

export class Modelos {
  constructor(datos) {
    const largo = new DataView(datos).getUint32(0, true);
    const indice = JSON.parse(new TextDecoder().decode(new Uint8Array(datos, 4, largo)));
    let en = 4 + largo;
    const tomar = (Tipo, n) => {
      const arreglo = new Tipo(datos, en, n);
      en += arreglo.byteLength;
      return arreglo;
    };
    this.lista = indice.modelos;
    this.huesos = indice.huesos;
    this.escala = 1 / indice.escala;
    this.pos = tomar(Int16Array, indice.vertices * 4);      // x, y, z, hueso
    this.nor = tomar(Int8Array, indice.vertices * 4);       // normal, brillo
    this.col = tomar(Uint8Array, indice.vertices * 4);      // color, metal
    this.ind = tomar(Uint16Array, indice.indices);
  }

  tiene(nombre) { return nombre in this.lista; }

  datos(nombre) {
    const m = this.lista[nombre];
    if (!m) throw new Error(`No existe el modelo «${nombre}»`);
    return m;
  }

  /** Reparte los vértices del brazo o la pierna entre su hueso y el codo o la rodilla `k`, con un paso suave en el doblez. */
  articular(k, p, hueso, peso) {
    const { padre, pivote, doblez } = this.huesos[k], base = this.huesos[padre].pivote;
    const eje = pivote.map((v, e) => v - base[e]), largo = Math.hypot(...eje);
    for (let i = 0; i < p.length / 3; i++) {
      if (hueso[i * 4] !== padre) continue;
      let lejos = 0;                    // desde la articulación, a lo largo del hueso
      for (let e = 0; e < 3; e++) lejos += (p[i * 3 + e] - pivote[e]) * eje[e] / largo;
      const t = Math.min(1, Math.max(0, (lejos + doblez) / (2 * doblez)));
      const parte = Math.round(255 * t * t * (3 - 2 * t));
      hueso[i * 4 + 1] = k;
      peso[i * 4] = 255 - parte;
      peso[i * 4 + 1] = parte;
    }
  }

  /** Geometría de un solo modelo, con su origen en el centro de la casilla. */
  geometria(nombre) {
    const { v: [v0, n], i: [i0, ni], figura } = this.datos(nombre);
    const g = new BufferGeometry();
    const p = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      for (let k = 0; k < 3; k++) p[i * 3 + k] = this.pos[(v0 + i) * 4 + k] * this.escala;
    }
    g.setAttribute('position', new BufferAttribute(p, 3));
    ponerTonos(g, this.nor.slice(v0 * 4, (v0 + n) * 4), this.col.slice(v0 * 4, (v0 + n) * 4));
    if (figura) {
      const hueso = new Uint8Array(n * 4);
      const peso = new Uint8Array(n * 4);
      for (let i = 0; i < n; i++) {
        hueso[i * 4] = this.pos[(v0 + i) * 4 + 3];
        peso[i * 4] = 255;
      }
      this.huesos.forEach(({ doblez }, k) => { if (doblez) this.articular(k, p, hueso, peso); });
      g.setAttribute('skinIndex', new BufferAttribute(hueso, 4));
      g.setAttribute('skinWeight', new BufferAttribute(peso, 4, true));
    }
    g.setIndex(new BufferAttribute(this.ind.slice(i0, i0 + ni), 1));
    return g;
  }
}

export function ponerTonos(geometria, normales, colores) {
  const nor = new InterleavedBuffer(normales, 4);
  const col = new InterleavedBuffer(colores, 4);
  geometria.setAttribute('normal', new InterleavedBufferAttribute(nor, 3, 0, true));
  geometria.setAttribute('brillo', new InterleavedBufferAttribute(nor, 1, 3, true));
  geometria.setAttribute('color', new InterleavedBufferAttribute(col, 3, 0, true));
  geometria.setAttribute('metal', new InterleavedBufferAttribute(col, 1, 3, true));
}
