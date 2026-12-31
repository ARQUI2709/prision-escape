// Revisa que los cuerpos con texturas lleguen completos al juego (esqueleto, pivotes, pesos, triángulos e imágenes)
// y que cada opción de los rostros tenga su pieza o su dibujo.
// Uso: node herramientas/probar_cuerpos.mjs
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { buscarMano, CUERPOS, leerGlb } from '../escena/cuerpos.js';
import { leerModelos } from '../escena/modelos.js';
import { armarPiezas, PINTADAS } from '../escena/rostro.js';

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

// --- Rostros: el catálogo está en juego/datos/rostros.py ---
const catalogo = Object.fromEntries([...leer('juego/datos/rostros.py').toString().matchAll(/^    \('(\w+)', \(([^)]*)\)\)/gm)]
  .map(([, parte, opciones]) => [parte, opciones.match(/\w+/g)]));
revisar('se leyó el catálogo', Object.keys(catalogo).length === 11);
const piezas = await leerModelos(new Response(leer('recursos/modelos.bin')));
const NADA = ['calvo', 'ninguna', 'ninguno'];
for (const [parte, opciones] of Object.entries(catalogo)) {
  for (const opcion of opciones) {
    revisar(`rostro: ${parte} ${opcion}`, NADA.includes(opcion) || (parte === 'mascara'
      ? Boolean(PINTADAS.mascara[opcion]) && piezas.tiene(`mascara_${opcion}`)          // dibujo y relieve
      : Boolean(PINTADAS[parte]?.[opcion]) !== piezas.tiene(`${parte}_${opcion}`)));
  }
}
const liso = { piel: '#ffffff', tinte: '#ffffff', nariz: 'nada', barba: 'ninguna', gafas: 'ninguna', arete: 'ninguno' };
const alturas = (rostro) => armarPiezas(piezas, { ...liso, ...rostro }, [0, 0, 0]).getAttribute('position').array;
for (const sombrero of [...catalogo.sombrero.slice(1), 'guardia']) {
  const solo = alturas({ pelo: 'calvo', sombrero }).length;
  for (const pelo of catalogo.pelo.slice(1)) {
    const p = alturas({ pelo, sombrero }), delPelo = p.length - solo;      // el pelo va primero
    const usados = armarPiezas(piezas, { ...liso, pelo, sombrero }, [0, 0, 0]).index.array.filter((v) => v < delPelo / 3);
    revisar(`rostro: el pelo ${pelo} no atraviesa el sombrero ${sombrero}`, usados.length > 0 && usados.every((v) => p[v * 3 + 1] < 1.272 + 0.40 * p[v * 3 + 2]));
  }
}
console.log(`${bien}/${bien + mal} superadas`);
process.exit(mal ? 1 : 0);
