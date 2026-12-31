// Cuerpos base con texturas: recursos/cuerpos/*.glb. Se dibujan tal como vienen, con sus triángulos y sus pivotes; los huesos se
// relacionan por nombre con los del juego, porque el archivo los trae en otro orden.
import { BufferAttribute, BufferGeometry, CanvasTexture, NoColorSpace, SRGBColorSpace } from '../motor/three.min.js';
import { crearMaterial } from './material.js';

export const CUERPOS = ['humano', 'preso-juego', 'guardia-juego'];

const FIRMA_GLB = 0x46546c67;
const TIPOS = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const MEDIDAS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const PARTE_MANO = 0.6;             // del codo a la punta, desde dónde se cuenta como mano
const DELANTE = 0.07;               // lo que se empuña va un poco por delante de la mano

/** Lee un GLB de una sola malla con huesos. `nombres`: los huesos del juego, en su orden. */
export function leerGlb(datos, nombres) {
  const vista = new DataView(datos);
  if (vista.getUint32(0, true) !== FIRMA_GLB) throw new Error('No es un archivo GLB');
  const largo = vista.getUint32(12, true);
  const gltf = JSON.parse(new TextDecoder().decode(new Uint8Array(datos, 20, largo)));
  const base = 28 + largo;
  const tramo = (i) => {
    const { byteOffset = 0, byteLength, byteStride } = gltf.bufferViews[i];
    if (byteStride) throw new Error('El GLB trae los atributos intercalados');
    return [base + byteOffset, byteLength];
  };
  const leer = (i) => {
    const { bufferView, byteOffset = 0, componentType, count, type } = gltf.accessors[i];
    return new TIPOS[componentType](datos, tramo(bufferView)[0] + byteOffset, count * MEDIDAS[type]);
  };

  const padreDe = new Map(gltf.nodes.flatMap(({ children = [] }, i) => children.map((hijo) => [hijo, i])));
  const pivote = (i) => {
    if (i === undefined) return [0, 0, 0];
    const { translation = [0, 0, 0], rotation } = gltf.nodes[i];
    if (rotation) throw new Error(`«${gltf.nodes[i].name}» viene girado: los huesos deben estar en reposo`);
    return pivote(padreDe.get(i)).map((v, e) => v + translation[e]);
  };
  const { joints } = gltf.skins[0];
  const lugar = joints.map((nodo) => nombres.indexOf(gltf.nodes[nodo].name));      // número del hueso en el archivo → en el juego
  const huesos = nombres.map((nombre, k) => {
    const nodo = joints[lugar.indexOf(k)];
    if (nodo === undefined) throw new Error(`Falta el hueso «${nombre}»`);
    return { nombre, padre: nombres.indexOf(gltf.nodes[padreDe.get(nodo)]?.name), pivote: pivote(nodo) };
  });
  if (lugar.includes(-1)) throw new Error('El GLB trae huesos que el juego no conoce');

  const { attributes, indices, material } = gltf.meshes[0].primitives[0];
  const { pbrMetallicRoughness: pbr, normalTexture } = gltf.materials[material];
  const imagen = ({ index }) => {
    const { bufferView, mimeType } = gltf.images[gltf.textures[index].source];
    return new Blob([new Uint8Array(datos, ...tramo(bufferView))], { type: mimeType });
  };
  return {
    huesos,
    posicion: leer(attributes.POSITION),
    normal: leer(attributes.NORMAL),
    uv: leer(attributes.TEXCOORD_0),
    hueso: leer(attributes.JOINTS_0).map((k) => lugar[k]),
    peso: leer(attributes.WEIGHTS_0),
    indices: leer(indices),
    // `orm`: oclusión en rojo, rugosidad en verde y metal en azul
    imagenes: { color: imagen(pbr.baseColorTexture), normal: imagen(normalTexture), orm: imagen(pbr.metallicRoughnessTexture) },
  };
}

/** Centro de la mano derecha, medido desde su codo. */
export function buscarMano({ huesos, posicion, hueso, peso }) {
  const k = huesos.findIndex(({ nombre }) => nombre === 'codo_der'), codo = huesos[k].pivote;
  const eje = codo.map((v, e) => v - huesos[huesos[k].padre].pivote[e]);
  const puntos = [];
  for (let i = 0; i < posicion.length / 3; i++) {
    let parte = 0;
    for (let j = 0; j < 4; j++) if (hueso[i * 4 + j] === k) parte += peso[i * 4 + j];
    if (parte < 0.5) continue;
    const p = codo.map((v, e) => posicion[i * 3 + e] - v);
    puntos.push({ p, lejos: p[0] * eje[0] + p[1] * eje[1] + p[2] * eje[2] });
  }
  const punta = puntos.reduce((mayor, { lejos }) => Math.max(mayor, lejos), 0);
  const mano = puntos.filter(({ lejos }) => lejos >= punta * PARTE_MANO);
  const centro = [0, 1, 2].map((e) => mano.reduce((suma, { p }) => suma + p[e], 0) / mano.length);
  return [centro[0], centro[1], centro[2] + DELANTE];
}

async function textura(imagen, espacio) {
  const mapa = new CanvasTexture(await createImageBitmap(imagen, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }));
  mapa.colorSpace = espacio;
  mapa.flipY = false;               // en glTF, v = 0 es la fila de arriba
  mapa.anisotropy = 4;
  return mapa;
}

/** Descarga cada cuerpo la primera vez que se usa: pesan más que todos los demás modelos juntos. */
export class Cuerpos {
  /** `pedir(ruta)` entrega la respuesta de un archivo del juego. `nombres`: huesos en el orden de las poses. */
  constructor(pedir, nombres, uniformes, realce) {
    Object.assign(this, { pedir, nombres, uniformes, realce });
    this.listos = {};
    this.enCamino = {};
  }

  tiene(nombre) { return CUERPOS.includes(nombre); }

  cargar(nombre) {
    this.enCamino[nombre] ??= this._traer(nombre).catch((error) => {
      delete this.enCamino[nombre];             // para poder intentarlo otra vez
      throw error;
    });
    return this.enCamino[nombre];
  }

  async _traer(nombre) {
    const datos = await (await this.pedir(`recursos/cuerpos/${nombre}.glb`)).arrayBuffer();
    const glb = leerGlb(datos, this.nombres);
    const geometria = new BufferGeometry();
    geometria.setAttribute('position', new BufferAttribute(glb.posicion, 3));
    geometria.setAttribute('normal', new BufferAttribute(glb.normal, 3));
    geometria.setAttribute('uv', new BufferAttribute(glb.uv, 2));
    geometria.setAttribute('skinIndex', new BufferAttribute(glb.hueso, 4));
    geometria.setAttribute('skinWeight', new BufferAttribute(glb.peso, 4));
    geometria.setIndex(new BufferAttribute(glb.indices, 1));
    const [color, normal, orm] = await Promise.all([
      textura(glb.imagenes.color, SRGBColorSpace), textura(glb.imagenes.normal, NoColorSpace), textura(glb.imagenes.orm, NoColorSpace)]);
    const material = crearMaterial(this.uniformes, { realce: this.realce, texturas: { color, normal, orm } });
    this.listos[nombre] = { geometria, material, huesos: glb.huesos, mano: buscarMano(glb) };
    return this.listos[nombre];
  }
}
