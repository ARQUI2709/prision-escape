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
    this.pos = tomar(Int16Array, indice.vertices * 4);      // x, y, z y un relleno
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

  /** Copia de los datos de un modelo, para fundirlo con otros. */
  trozo(nombre) {
    const { v: [v0, n], i: [i0, ni] } = this.datos(nombre);
    const p = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = this.pos[(v0 + i) * 4 + k] * this.escala;
    return { p, nor: this.nor.slice(v0 * 4, (v0 + n) * 4), col: this.col.slice(v0 * 4, (v0 + n) * 4), ind: this.ind.slice(i0, i0 + ni) };
  }

  /** Geometría de un solo modelo, con su origen en el centro de la casilla. */
  geometria(nombre) {
    const { p, nor, col, ind } = this.trozo(nombre), g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(p, 3));
    ponerTonos(g, nor, col);
    g.setIndex(new BufferAttribute(ind, 1));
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
