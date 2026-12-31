// Revisa que los cuerpos con texturas lleguen completos al juego: esqueleto, pivotes, pesos, triángulos e imágenes.
// Uso: node herramientas/probar_cuerpos.mjs
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { buscarMano, CUERPOS, leerGlb } from '../escena/cuerpos.js';

const leer = (ruta) => readFileSync(new URL(`../${ruta}`, import.meta.url));
const suelto = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
const modelos = gunzipSync(leer('recursos/modelos.bin'));
const { huesos } = JSON.parse(modelos.subarray(4, 4 + modelos.readUInt32LE(0)).toString());
const nombres = huesos.map(({ nombre }) => nombre);
let bien = 0, mal = 0;
const revisar = (que, si) => { if (si) bien++; else { mal++; console.error('MAL:', que); } };

for (const cuerpo of CUERPOS) {
  const archivo = leer(`recursos/cuerpos/${cuerpo}.glb`);
  revisar(`${cuerpo}: igual al original`, archivo.equals(leer(`herramientas/arte3d/${cuerpo}.glb`)));
  const datos = suelto(archivo);
  const largo = archivo.readUInt32LE(12);
  const gltf = JSON.parse(archivo.subarray(20, 20 + largo).toString());
  const glb = leerGlb(datos, nombres);
  const { joints, inverseBindMatrices } = gltf.skins[0];
  const inicio = 28 + largo + (gltf.bufferViews[gltf.accessors[inverseBindMatrices].bufferView].byteOffset || 0);
  const inversas = new Float32Array(datos, inicio, joints.length * 16);

  glb.huesos.forEach(({ nombre, padre, pivote }, k) => {
    revisar(`${cuerpo}: ${nombre} cuelga del mismo hueso`, nombre === nombres[k] && padre === huesos[k].padre);
    // La malla se amarró a los huesos en -traslación de su matriz inversa: ahí tiene que estar el pivote.
    const j = joints.findIndex((nodo) => gltf.nodes[nodo].name === nombre);
    revisar(`${cuerpo}: pivote de ${nombre}`, pivote.every((v, e) => Math.abs(v + inversas[j * 16 + 12 + e]) < 1e-4));
  });

  // Cada vértice sigue amarrado al hueso con el mismo nombre que en el archivo.
  const { attributes, indices } = gltf.meshes[0].primitives[0];
  const crudo = new Uint8Array(datos, 28 + largo + (gltf.bufferViews[gltf.accessors[attributes.JOINTS_0].bufferView].byteOffset || 0), glb.hueso.length);
  revisar(`${cuerpo}: vértices por nombre de hueso`, glb.hueso.every((k, i) => nombres[k] === gltf.nodes[joints[crudo[i]]].name));
  let pesos = true;
  for (let i = 0; i < glb.peso.length; i += 4) pesos &&= Math.abs(glb.peso[i] + glb.peso[i + 1] + glb.peso[i + 2] + glb.peso[i + 3] - 1) < 1e-3;
  revisar(`${cuerpo}: los pesos suman 1`, pesos);
  revisar(`${cuerpo}: todos los triángulos`, glb.indices.length === gltf.accessors[indices].count);
  revisar(`${cuerpo}: índices dentro de la malla`, glb.indices.every((i) => i < glb.posicion.length / 3));
  revisar(`${cuerpo}: tres imágenes`, Object.values(glb.imagenes).every(({ size, type }) => size > 0 && type.startsWith('image/')));
  const mano = buscarMano(glb);
  revisar(`${cuerpo}: la mano queda bajo el codo`, mano[1] < -0.05 && mano[1] > -0.3 && mano[0] < 0);
  console.log(`${cuerpo}: ${glb.indices.length / 3} triángulos, ${glb.posicion.length / 3} vértices, mano ${mano.map((v) => v.toFixed(3)).join(' ')}`);
}

const falla = (que, accion) => { try { accion(); revisar(que, false); } catch { revisar(que, true); } };
const uno = suelto(leer(`recursos/cuerpos/${CUERPOS[0]}.glb`));
falla('rechaza lo que no es GLB', () => leerGlb(new ArrayBuffer(32), nombres));
falla('avisa si falta un hueso', () => leerGlb(uno, [...nombres, 'cola']));
falla('avisa si sobra un hueso', () => leerGlb(uno, nombres.slice(0, -1)));
console.log(`${bien}/${bien + mal} superadas`);
process.exit(mal ? 1 : 0);
