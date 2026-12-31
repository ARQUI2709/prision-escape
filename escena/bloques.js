// Lo que no se mueve: muros, pisos, muebles y decoración. Se funde por bloques de casillas para dibujar cientos de piezas
// con pocas órdenes; cuando cambia una pieza (una puerta, un corte en la malla) se rehace solo su bloque.
import { BufferAttribute, BufferGeometry, Mesh, Sphere, Vector3 } from '../motor/three.min.js';
import { ponerTonos } from './modelos.js';

const LADO = 8;         // casillas por bloque

export class Bloques {
  constructor(grupo, modelos, material, materialSombra, materialFantasma) {
    this.grupo = grupo;
    this.modelos = modelos;
    this.material = material;
    this.materialSombra = materialSombra;
    this.materialFantasma = materialFantasma;
    this.piezas = new Map();        // clave → {bloque, datos}
    this.bloques = new Map();       // id → {piezas: Map, malla, fantasma, sucio}
    this.faltantes = new Set();
  }

  vaciar() {
    for (const b of this.bloques.values()) this._soltar(b);
    this.piezas.clear();
    this.bloques.clear();
  }

  /** Pone, cambia o (con modelo vacío) quita la pieza `clave`. `hunde`: cuánto baja cuando le tapa la vista al jugador. */
  poner(clave, modelo, x, z, giro, hunde, cx, cz) {
    const vieja = this.piezas.get(clave);
    if (vieja) {
      vieja.bloque.piezas.delete(clave);
      vieja.bloque.sucio = true;
      this.piezas.delete(clave);
    }
    if (!modelo) return;
    if (!this.modelos.tiene(modelo)) {
      if (!this.faltantes.has(modelo)) console.warn('Falta el modelo', modelo);
      this.faltantes.add(modelo);
      return;
    }
    const id = `${Math.floor(x / LADO)},${Math.floor(z / LADO)}`;
    let bloque = this.bloques.get(id);
    if (!bloque) this.bloques.set(id, bloque = { piezas: new Map(), malla: null, fantasma: null, sucio: true });
    bloque.piezas.set(clave, { modelo, x, z, giro, hunde, cx, cz });
    bloque.sucio = true;
    this.piezas.set(clave, { bloque });
  }

  /** Rehace los bloques que cambiaron, como mucho `cupo` por llamada para no trabar un cuadro. */
  actualizar(cupo = Infinity) {
    for (const bloque of this.bloques.values()) {
      if (!bloque.sucio) continue;
      this._fundir(bloque);
      if (--cupo <= 0) return;
    }
  }

  _soltar(bloque) {
    if (!bloque.malla) return;
    this.grupo.remove(bloque.malla);
    bloque.malla.geometry.dispose();
    bloque.malla = null;
    if (!bloque.fantasma) return;
    this.grupo.remove(bloque.fantasma);
    bloque.fantasma.geometry.dispose();
    bloque.fantasma = null;
  }

  /** Mientras algún muro se desvanece o reaparece hay que dibujarlo también transparente. */
  mostrarFantasmas(si) {
    for (const { fantasma } of this.bloques.values()) if (fantasma) fantasma.visible = si;
  }

  _fundir(bloque) {
    this._soltar(bloque);
    bloque.sucio = false;
    if (!bloque.piezas.size) return;
    const { modelos } = this;
    let nv = 0, ni = 0;
    for (const { modelo } of bloque.piezas.values()) {
      const d = modelos.datos(modelo);
      nv += d.v[1];
      ni += d.i[1];
    }
    const pos = new Float32Array(nv * 3), hunde = new Float32Array(nv * 3);
    const nor = new Int8Array(nv * 4), col = new Uint8Array(nv * 4), ind = new Uint32Array(ni);
    const queBajan = [];
    let v = 0, k = 0;
    const abajo = new Vector3(Infinity, Infinity, Infinity), arriba = new Vector3(-Infinity, -Infinity, -Infinity), punto = new Vector3();
    for (const p of bloque.piezas.values()) {
      const { v: [v0, n], i: [i0, m] } = modelos.datos(p.modelo);
      const t = p.giro * Math.PI / 180, s = Math.sin(t), c = Math.cos(t), e = modelos.escala;
      for (let j = 0; j < m; j++) ind[k++] = v + modelos.ind[i0 + j];
      if (p.hunde) for (let j = k - m; j < k; j++) queBajan.push(ind[j]);
      col.set(modelos.col.subarray(v0 * 4, (v0 + n) * 4), v * 4);
      for (let j = 0; j < n; j++, v++) {
        const a = (v0 + j) * 4;
        const x = modelos.pos[a] * e, y = modelos.pos[a + 1] * e, z = modelos.pos[a + 2] * e;
        punto.set(p.x + x * c + z * s, y, p.z - x * s + z * c);
        punto.toArray(pos, v * 3);
        abajo.min(punto);
        arriba.max(punto);
        const nx = modelos.nor[a], nz = modelos.nor[a + 2];
        nor[v * 4] = Math.round(nx * c + nz * s);
        nor[v * 4 + 1] = modelos.nor[a + 1];
        nor[v * 4 + 2] = Math.round(-nx * s + nz * c);
        nor[v * 4 + 3] = modelos.nor[a + 3];
        hunde[v * 3] = p.cx;
        hunde[v * 3 + 1] = p.cz;
        hunde[v * 3 + 2] = p.hunde;
      }
    }
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(pos, 3));
    g.setAttribute('hunde', new BufferAttribute(hunde, 3));
    ponerTonos(g, nor, col);
    g.setIndex(new BufferAttribute(ind, 1));
    g.boundingSphere = new Sphere(abajo.clone().add(arriba).multiplyScalar(0.5), abajo.distanceTo(arriba) / 2);
    const malla = new Mesh(g, this.material);
    malla.customDepthMaterial = this.materialSombra;
    malla.castShadow = true;
    malla.receiveShadow = true;
    malla.matrixAutoUpdate = false;
    bloque.malla = malla;
    this.grupo.add(malla);
    if (!queBajan.length) return;
    const soloBajan = new BufferGeometry();
    for (const nombre of Object.keys(g.attributes)) soloBajan.setAttribute(nombre, g.attributes[nombre]);
    soloBajan.setIndex(new BufferAttribute(Uint32Array.from(queBajan), 1));
    soloBajan.boundingSphere = g.boundingSphere;
    bloque.fantasma = new Mesh(soloBajan, this.materialFantasma);
    bloque.fantasma.receiveShadow = true;
    bloque.fantasma.matrixAutoUpdate = bloque.fantasma.visible = false;
    this.grupo.add(bloque.fantasma);
  }
}
