// Luz y material de todo lo que se ve en 3D. Lo comparten el juego y el visor de modelos, para que se vean igual.
import {
  BackSide, CanvasTexture, Color, DirectionalLight, DoubleSide, HemisphereLight, LinearFilter, MeshDepthMaterial, MeshLambertMaterial,
  NoColorSpace, RGBADepthPacking, Vector2, Vector3, Vector4,
} from '../motor/three.min.js';
import { MARCO } from './rostro.js';

export const FOCOS = 10;        // luces que se mueven: linternas, jugador y reflectores
export const ELEVACION = 40;    // grados de la cámara sobre el piso
export const HACIA_CAMARA = new Vector3(
  Math.cos(ELEVACION * Math.PI / 180) * Math.SQRT1_2, Math.sin(ELEVACION * Math.PI / 180),
  Math.cos(ELEVACION * Math.PI / 180) * Math.SQRT1_2);
export const HACIA_SOL = new Vector3(-0.42, 1, 0.58).normalize();

const PIEL_DE_LA_TEXTURA = '#f0ab89';
const HUESO_CABEZA = '2.0';     // en el orden de HUESOS de herramientas/arte3d/humano.py

const DIA = {
  sol: new Color('#fff0d6'), fuerzaSol: 2.35, cielo: new Color('#dfe9ff'), suelo: new Color('#c9b094'), fuerzaCielo: 2.15,
};
const NOCHE = {
  sol: new Color('#8fa6ff'), fuerzaSol: 0.42, cielo: new Color('#5a6cc0'), suelo: new Color('#33305a'), fuerzaCielo: 0.62,
};

export function crearUniformes() {
  const blanco = document.createElement('canvas');
  blanco.width = blanco.height = 1;
  const c = blanco.getContext('2d');
  c.fillStyle = '#00ff00';          // rojo: lámparas; verde: sombra de contacto en el piso
  c.fillRect(0, 0, 1, 1);
  const mapa = new CanvasTexture(blanco);
  mapa.colorSpace = NoColorSpace;
  mapa.minFilter = mapa.magFilter = LinearFilter;
  mapa.generateMipmaps = false;
  return {
    uNoche: { value: 0 },
    uLamparas: { value: 1 },        // 0 bajo tierra: ahí no llegan las de la cárcel
    uMapaLuz: { value: mapa },
    uMapaMedidas: { value: new Vector4(0, 0, 1, 1) },       // origen x, z y tamaño en casillas
    uFocos: { value: Array.from({ length: FOCOS }, () => new Vector4()) },      // x, z, radio, fuerza
    uFocoColor: { value: Array.from({ length: FOCOS }, () => new Color('#ffdca0')) },
    uJugador: { value: new Vector3(0, 0, 0) },              // x, z, 1 = los muros de adelante bajan
    uPantalla: { value: new Vector2(1, 1) },
  };
}

const HUNDIR = /* glsl */`
  attribute vec3 hunde;             // centro de la casilla (x, z) y cuánto baja
  uniform vec3 uJugador;
  // Las franjas de paso son angostas: así cada casilla está arriba o abajo, con el corte limpio.
  float hundido(vec2 centro) {
    vec2 d = centro - uJugador.xy;
    float frente = (d.x + d.y) * 0.7071, lado = abs(d.x - d.y) * 0.7071;
    return uJugador.z * smoothstep(0.05, 0.40, frente) * (1.0 - smoothstep(5.6, 6.0, frente))
      * (1.0 - smoothstep(4.6, 5.0, lado));
  }`;
const APLICAR_HUNDIR = 'transformed.y -= hunde.z * hundido(hunde.xy);';

const VERTICE = /* glsl */`
  varying vec3 vMundo;
  varying vec3 vNormalMundo;`;
const VERTICE_TONOS = /* glsl */`
  attribute float brillo;
  attribute float metal;
  varying vec2 vDatos;`;

const FRAGMENTO = /* glsl */`
  varying vec3 vMundo;
  varying vec3 vNormalMundo;
  uniform float uNoche;
  uniform float uLamparas;
  uniform sampler2D uMapaLuz;
  uniform vec4 uMapaMedidas;
  uniform vec4 uFocos[${FOCOS}];
  uniform vec3 uFocoColor[${FOCOS}];
  uniform vec3 uHaciaCamara;
  uniform vec3 uHaciaSol;
  uniform float uRealce;`;

// De dónde salen la normal, el brillo propio, el metal y el reflejo: de los vértices o de las texturas
const DE_VERTICES = /* glsl */`
  vec3 nMundo = normalize(vNormalMundo);
  float brilla = vDatos.x, metalico = vDatos.y, reflejo = vDatos.y, agudeza = 36.0;`;
const DE_TEXTURAS = /* glsl */`
  vec3 nMundo = inverseTransformDirection(normal, viewMatrix);
  vec4 orm = texture2D(aoMap, vAoMapUv);
  float pulido = 1.0 - orm.g;
  float brilla = 0.0, metalico = orm.b, reflejo = max(orm.b, pulido * pulido), agudeza = mix(6.0, 60.0, pulido);`;

const LUCES = /* glsl */`
  vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
  vec4 mapaLuz = texture2D(uMapaLuz, (vMundo.xz - uMapaMedidas.xy) / uMapaMedidas.zw);
  outgoingLight *= mix(1.0, mapaLuz.g, 1.0 - smoothstep(0.02, 0.10, vMundo.y));
  vec3 propia = diffuseColor.rgb;
  vec3 artificial = vec3(1.0, 0.76, 0.44) * mapaLuz.r * uNoche * uLamparas * (0.55 + 0.45 * max(nMundo.y, 0.0)) * 1.25;
  for (int i = 0; i < ${FOCOS}; i++) {
    vec4 foco = uFocos[i];
    float lejos = distance(vMundo.xz, foco.xy) / max(foco.z, 0.001);
    artificial += uFocoColor[i] * foco.w * (1.0 - smoothstep(0.15, 1.0, lejos)) * (0.6 + 0.4 * max(nMundo.y, 0.0));
  }
  outgoingLight += propia * artificial;
  vec3 medio = normalize(uHaciaSol + uHaciaCamara);
  float destello = pow(max(dot(nMundo, medio), 0.0), agudeza) * reflejo;
  outgoingLight += destello * mix(0.55, 0.18, uNoche) + propia * metalico * 0.10;
  float contorno = pow(1.0 - max(dot(nMundo, uHaciaCamara), 0.0), 3.0);
  outgoingLight += contorno * uRealce * mix(vec3(0.34, 0.33, 0.30), vec3(0.16, 0.20, 0.38), uNoche);
  outgoingLight = mix(outgoingLight, propia * 1.25, brilla * mix(0.55, 1.0, uNoche));`;

// Tiñe la piel y pone encima el rostro pintado. La piel de los cuerpos se reconoce por su color: ninguna tela tiene esa mezcla.
const VERTICE_ROSTRO = /* glsl */`
  varying vec3 vReposo;
  varying float vCabeza;`;
const UBICAR_ROSTRO = /* glsl */`
  vReposo = position;
  vCabeza = dot(vec4(equal(skinIndex, vec4(${HUESO_CABEZA}))), skinWeight);`;
const FRAGMENTO_ROSTRO = /* glsl */`
  varying vec3 vReposo;
  varying float vCabeza;
  uniform vec3 uPiel;
  uniform sampler2D uRostro;`;
const PONER_ROSTRO = /* glsl */`
  float verdor = diffuseColor.g / max(diffuseColor.r, 0.001);
  float esPiel = smoothstep(0.32, 0.38, verdor) * (1.0 - smoothstep(0.53, 0.59, verdor)) * smoothstep(0.10, 0.25, diffuseColor.r);
  diffuseColor.rgb *= mix(vec3(1.0), uPiel, esPiel);
  vec2 enCara = vec2(atan(vReposo.x, vReposo.z) / 3.14159265 + 0.5, (vReposo.y - ${MARCO.abajo.toFixed(3)}) / ${(MARCO.arriba - MARCO.abajo).toFixed(3)});
  vec4 pintura = texture2D(uRostro, enCara);
  float cubre = pintura.a * step(0.5, vCabeza) * step(0.02, vReposo.z);
  diffuseColor.rgb = mix(diffuseColor.rgb, pow(pintura.rgb / max(pintura.a, 0.004), vec3(2.2)), cubre);`;

function materialConTexturas({ color, normal, orm }) {
  const material = new MeshLambertMaterial({ map: color, normalMap: normal, aoMap: orm, side: DoubleSide, shadowSide: BackSide });
  material.normalScale.set(1, -1);      // el verde del mapa apunta hacia arriba de la imagen, y v crece hacia abajo
  return material;
}

function ponerRostro(shader, { piel, pintura }) {
  const { r, g, b } = new Color(piel), base = new Color(PIEL_DE_LA_TEXTURA);
  shader.uniforms.uPiel = { value: new Vector3(r / base.r, g / base.g, b / base.b) };
  shader.uniforms.uRostro = { value: pintura };
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\n${VERTICE_ROSTRO}`)
    .replace('#include <begin_vertex>', `${UBICAR_ROSTRO}\n#include <begin_vertex>`);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\n${FRAGMENTO_ROSTRO}`)
    .replace('#include <map_fragment>', `#include <map_fragment>\n${PONER_ROSTRO}`);
}

/**
 * Material con color por vértice o, con `texturas` ({ color, normal, orm }), con imágenes.
 * `hunde`: baja lo que tapa al jugador. `realce`: borde claro que separa a los personajes.
 * `rostro` ({ piel, pintura }), solo con texturas: color de la piel e imagen de `pintarCara`.
 */
export function crearMaterial(uniformes, { hunde = false, realce = 0.12, texturas = null, rostro = null } = {}) {
  const material = texturas ? materialConTexturas(texturas) : new MeshLambertMaterial({ vertexColors: true });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniformes, {
      uHaciaCamara: { value: HACIA_CAMARA }, uHaciaSol: { value: HACIA_SOL }, uRealce: { value: realce },
    });
    if (rostro) ponerRostro(shader, rostro);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${VERTICE}\n${texturas ? '' : VERTICE_TONOS}\n${hunde ? HUNDIR : ''}`)
      .replace('#include <color_vertex>', texturas ? '' : '#include <color_vertex>\n vColor.rgb = pow(vColor.rgb, vec3(2.2)); vDatos = vec2(brillo, metal);')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${hunde ? APLICAR_HUNDIR : ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>
        vMundo = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vNormalMundo = mat3(modelMatrix) * objectNormal;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAGMENTO}\n${texturas ? '' : 'varying vec2 vDatos;'}`)
      .replace(/vec3 outgoingLight = [^;]+;/, `${texturas ? DE_TEXTURAS : DE_VERTICES}\n${LUCES}`);
  };
  material.customProgramCacheKey = () => `patio4-${hunde}-${Boolean(texturas)}-${Boolean(rostro)}`;
  return material;
}

/** Para que la sombra de un muro baje con él. */
export function crearMaterialSombra(uniformes) {
  const material = new MeshDepthMaterial({ depthPacking: RGBADepthPacking });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniformes);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${HUNDIR}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${APLICAR_HUNDIR}`);
  };
  return material;
}

/** Sol y cielo. `poner(noche, tinte)`: noche de 0 a 1; tinte de 0 a 1 es la luz naranja del amanecer y el atardecer. */
export function crearLuces(escena, uniformes) {
  const sol = new DirectionalLight(DIA.sol, DIA.fuerzaSol);
  const cielo = new HemisphereLight(DIA.cielo, DIA.suelo, DIA.fuerzaCielo);
  const naranja = new Color('#ff9a52');
  sol.position.copy(HACIA_SOL).multiplyScalar(40);
  escena.add(sol, sol.target, cielo);
  return {
    sol,
    cielo,
    poner(noche, tinte = 0) {
      const mezcla = (a, b) => a + (b - a) * noche;
      sol.color.copy(DIA.sol).lerp(naranja, tinte * 0.55).lerp(NOCHE.sol, noche);
      sol.intensity = mezcla(DIA.fuerzaSol, NOCHE.fuerzaSol);
      cielo.color.copy(DIA.cielo).lerp(naranja, tinte * 0.18).lerp(NOCHE.cielo, noche);
      cielo.groundColor.copy(DIA.suelo).lerp(NOCHE.suelo, noche);
      cielo.intensity = mezcla(DIA.fuerzaCielo, NOCHE.fuerzaCielo);
      uniformes.uNoche.value = noche;
    },
  };
}
