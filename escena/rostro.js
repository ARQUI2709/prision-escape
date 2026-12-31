// Arma el rostro de un personaje: lo pintado va en una imagen que el material pone sobre la cara, y lo que tiene volumen
// (pelo, nariz, gafas, sombrero) se funde en una sola malla que cuelga del hueso de la cabeza.
import { BufferAttribute, BufferGeometry, CanvasTexture, Color, NoColorSpace } from '../motor/three.min.js';
import { ponerTonos } from './modelos.js';

// La cara se pinta como una etiqueta enrollada: x es la distancia desde el centro alrededor de la cabeza; y, la altura. En casillas.
export const MARCO = { radio: 0.17, abajo: 1.0, arriba: 1.34 };
const ANCHO = MARCO.radio * Math.PI, ALTO = MARCO.arriba - MARCO.abajo;
const BORDE = 1.265, CAIDA = 0.40;      // el plano donde terminan los sombreros: herramientas/arte3d/rostros.py
const BAJO_EL_SOMBRERO = 0.006;
const OJO_X = 0.071, OJO_Y = 1.2, BOCA_Y = 1.093;
const TENIDAS = { pelo: 'tinte', barba: 'tinte', nariz: 'piel' };
const ESPONJADOS = ['rizado', 'puntas', 'cresta', 'afro'];         // bajo un sombrero se asomarían: se cambian por pelo corto
const CON_VOLUMEN = ['pelo', 'nariz', 'barba', 'gafas', 'sombrero', 'arete', 'mascara'];
const CARETA = { y: 1.160, rx: 0.212, ry: 0.142, redondez: 0.8 };     // el contorno: herramientas/arte3d/rostros.py
// Lo que tapa cada máscara. El antifaz deja ver el resto de la cara.
const TAPADO = ['nariz', 'barba', 'gafas', 'cejas', 'marca', 'boca'];
const TAPAN = { antifaz: ['gafas'], lucha: TAPADO.filter((parte) => parte !== 'boca'), calavera: TAPADO, payaso: TAPADO, marimonda: [...TAPADO, 'arete'] };

/** 'piel:#f0ab89;pelo:corto;…' → { piel: '#f0ab89', pelo: 'corto', … }. Lo escribe juego/nucleo/rostros.py. */
export function leerRostro(texto) {
  const rostro = Object.fromEntries(texto.split(';').map((parte) => parte.split(':')));
  for (const parte of TAPAN[rostro.mascara] ?? []) rostro[parte] = 'tapada';
  return rostro;
}

// --- Pintura ---

const oscurecer = (color, cuanto) => `#${new Color(color).lerp(new Color('#2a1010'), cuanto).getHexString()}`;

function ovalo(c, x, y, rx, ry, color, giro = 0) {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(x, y, rx, ry, giro, 0, 2 * Math.PI);
  c.fill();
}

function trazo(c, puntos, grueso, color) {
  c.strokeStyle = color;
  c.lineWidth = grueso;
  c.beginPath();
  c.moveTo(puntos[0], puntos[1]);
  if (puntos.length === 6) c.quadraticCurveTo(puntos[2], puntos[3], puntos[4], puntos[5]);
  else for (let i = 2; i < puntos.length; i += 2) c.lineTo(puntos[i], puntos[i + 1]);
  c.stroke();
}

/** Dibuja lo mismo a los dos lados. */
function alosLados(c, dibujar) {
  for (const lado of [1, -1]) {
    c.save();
    c.scale(lado, 1);
    dibujar(lado);
    c.restore();
  }
}

const OJOS = { redondos: [0.025, 0.032, 0], dormidos: [0.027, 0.030, 0.36], vivos: [0.034, 0.042, 0] };      // ancho, alto, párpado

function pintarOjos(c, { ojos, iris, piel }) {
  const [rx, ry, parpado] = OJOS[ojos];
  alosLados(c, (lado) => {
    ovalo(c, OJO_X, OJO_Y, rx + 0.004, ry + 0.004, oscurecer(piel, 0.55));
    ovalo(c, OJO_X, OJO_Y, rx, ry, '#fbf7ef');
    ovalo(c, OJO_X - 0.003, OJO_Y - 0.001, rx * 0.84, ry * 0.84, oscurecer(iris, 0.55));
    ovalo(c, OJO_X - 0.003, OJO_Y - 0.001, rx * 0.74, ry * 0.75, iris);
    ovalo(c, OJO_X - 0.003, OJO_Y - 0.001, rx * 0.36, ry * 0.38, '#17141a');
    ovalo(c, OJO_X - 0.003 + lado * rx * 0.30, OJO_Y + ry * 0.36, rx * 0.21, ry * 0.19, '#ffffff');
    if (ojos === 'vivos') trazo(c, [OJO_X - rx, OJO_Y + ry * 0.45, OJO_X, OJO_Y + ry * 1.55, OJO_X + rx + 0.008, OJO_Y + ry * 0.55], 0.008, '#2a1a18');
    if (parpado) {
      c.save();
      c.beginPath();
      c.rect(OJO_X - 0.05, OJO_Y + ry * (1 - 2 * parpado), 0.1, 0.1);
      c.clip();
      ovalo(c, OJO_X, OJO_Y, rx + 0.004, ry + 0.004, oscurecer(piel, 0.18));
      c.restore();
      trazo(c, [OJO_X - rx, OJO_Y + ry * (1 - 2 * parpado), OJO_X + rx, OJO_Y + ry * (1 - 2 * parpado)], 0.006, oscurecer(piel, 0.6));
    }
  });
}

const CEJAS = { rectas: [0.010, 0.002, 0.010], gruesas: [0.018, 0.004, 0.003], arqueadas: [0.009, 0.016, 0.008] };      // grueso, arco, caída por dentro

function pintarCejas(c, { cejas, tinte, ojos }) {
  if (!CEJAS[cejas]) return;
  const [grueso, arco, dentro] = CEJAS[cejas];
  const y = OJO_Y + (ojos === 'vivos' ? 0.064 : 0.054);
  alosLados(c, () => trazo(c, [OJO_X - 0.032, y + dentro, OJO_X, y + 0.004 + arco, OJO_X + 0.034, y - 0.004], grueso, tinte));
}

const BOCAS = {
  sonrisa(c, labio) { trazo(c, [-0.042, BOCA_Y + 0.008, 0, BOCA_Y - 0.026, 0.042, BOCA_Y + 0.008], 0.009, labio); },
  seria(c, labio) { trazo(c, [-0.032, BOCA_Y - 0.002, 0.032, BOCA_Y - 0.002], 0.009, labio); },
  dientes(c, labio) {           // le falta uno
    c.beginPath();
    c.moveTo(-0.046, BOCA_Y + 0.012);
    c.quadraticCurveTo(0, BOCA_Y + 0.004, 0.046, BOCA_Y + 0.012);
    c.quadraticCurveTo(0.036, BOCA_Y - 0.030, 0, BOCA_Y - 0.030);
    c.quadraticCurveTo(-0.036, BOCA_Y - 0.030, -0.046, BOCA_Y + 0.012);
    c.fillStyle = '#4a1a1e';
    c.fill();
    c.save();
    c.clip();
    c.fillStyle = '#fbf7ef';
    for (const x of [-0.036, -0.018, 0.018]) c.fillRect(x, BOCA_Y - 0.010, 0.0165, 0.03);
    c.restore();
    c.lineWidth = 0.007;
    c.strokeStyle = labio;
    c.stroke();
  },
  mueca(c, labio) { trazo(c, [-0.034, BOCA_Y - 0.010, 0.006, BOCA_Y - 0.010, 0.040, BOCA_Y + 0.012], 0.009, labio); },
  labios(c, labio, piel) {
    const color = `#${new Color(piel).lerp(new Color('#a8323c'), 0.55).getHexString()}`;
    c.fillStyle = color;
    c.beginPath();
    c.moveTo(-0.044, BOCA_Y + 0.001);
    c.quadraticCurveTo(-0.022, BOCA_Y + 0.020, -0.010, BOCA_Y + 0.018);
    c.quadraticCurveTo(0, BOCA_Y + 0.011, 0.010, BOCA_Y + 0.018);
    c.quadraticCurveTo(0.022, BOCA_Y + 0.020, 0.044, BOCA_Y + 0.001);
    c.quadraticCurveTo(0.024, BOCA_Y - 0.026, 0, BOCA_Y - 0.026);
    c.quadraticCurveTo(-0.024, BOCA_Y - 0.026, -0.044, BOCA_Y + 0.001);
    c.fill();
    trazo(c, [-0.042, BOCA_Y + 0.001, 0, BOCA_Y - 0.006, 0.042, BOCA_Y + 0.001], 0.006, oscurecer(color, 0.6));
    ovalo(c, 0.010, BOCA_Y - 0.016, 0.010, 0.0035, `#${new Color(color).lerp(new Color('#ffffff'), 0.35).getHexString()}`);
  },
  lengua(c, labio) {
    ovalo(c, 0.012, BOCA_Y - 0.022, 0.019, 0.025, oscurecer('#ef7d86', 0.35));
    ovalo(c, 0.012, BOCA_Y - 0.021, 0.015, 0.021, '#ef7d86');
    trazo(c, [0.012, BOCA_Y - 0.008, 0.012, BOCA_Y - 0.024], 0.004, '#c9505c');
    c.fillStyle = '#4a1a1e';
    c.beginPath();
    c.moveTo(-0.044, BOCA_Y + 0.012);
    c.quadraticCurveTo(0, BOCA_Y - 0.022, 0.044, BOCA_Y + 0.012);
    c.quadraticCurveTo(0, BOCA_Y + 0.002, -0.044, BOCA_Y + 0.012);
    c.fill();
    trazo(c, [-0.044, BOCA_Y + 0.012, 0, BOCA_Y + 0.001, 0.044, BOCA_Y + 0.012], 0.008, labio);
  },
  oro(c, labio) {               // sonrisa completa con un diente de oro
    c.beginPath();
    c.moveTo(-0.050, BOCA_Y + 0.014);
    c.quadraticCurveTo(0, BOCA_Y + 0.002, 0.050, BOCA_Y + 0.014);
    c.quadraticCurveTo(0.036, BOCA_Y - 0.026, 0, BOCA_Y - 0.026);
    c.quadraticCurveTo(-0.036, BOCA_Y - 0.026, -0.050, BOCA_Y + 0.014);
    c.save();
    c.clip();
    c.fillStyle = '#fbf7ef';
    c.fillRect(-0.06, BOCA_Y - 0.04, 0.12, 0.08);
    c.fillStyle = '#f0b020';
    c.fillRect(0.012, BOCA_Y - 0.04, 0.016, 0.08);
    c.restore();
    for (const x of [-0.020, -0.004, 0.012, 0.028]) trazo(c, [x, BOCA_Y + 0.006, x, BOCA_Y - 0.018], 0.0025, '#b9a99a');
    c.beginPath();
    c.moveTo(-0.050, BOCA_Y + 0.014);
    c.quadraticCurveTo(0, BOCA_Y + 0.002, 0.050, BOCA_Y + 0.014);
    c.quadraticCurveTo(0.036, BOCA_Y - 0.026, 0, BOCA_Y - 0.026);
    c.quadraticCurveTo(-0.036, BOCA_Y - 0.026, -0.050, BOCA_Y + 0.014);
    c.lineWidth = 0.007;
    c.strokeStyle = labio;
    c.stroke();
  },
};

const BARBAS = {
  sombra(c, tinte) {
    c.globalAlpha = 0.30;
    c.fillStyle = tinte;
    c.beginPath();
    c.moveTo(-0.215, 1.20);
    c.quadraticCurveTo(-0.17, 1.13, -0.085, 1.128);
    c.quadraticCurveTo(0, 1.152, 0.085, 1.128);
    c.quadraticCurveTo(0.17, 1.13, 0.215, 1.20);
    c.lineTo(0.215, 1.0);
    c.lineTo(-0.215, 1.0);
    c.fill();
    c.globalAlpha = 1;
  },
  bigote(c, tinte) {
    alosLados(c, () => {
      c.fillStyle = tinte;
      c.beginPath();
      c.moveTo(-0.001, 1.136);
      c.quadraticCurveTo(0.030, 1.142, 0.064, 1.104);
      c.quadraticCurveTo(0.036, 1.112, -0.001, 1.116);
      c.fill();
    });
  },
  candado(c, tinte) {
    BARBAS.bigote(c, tinte);
    alosLados(c, () => trazo(c, [0.055, 1.112, 0.064, 1.070, 0.030, 1.048], 0.015, tinte));
    ovalo(c, 0, 1.047, 0.036, 0.021, tinte);
  },
};

const MARCAS = {
  pecas(c, piel) {
    alosLados(c, () => {
      for (const [x, y] of [[0.060, 1.150], [0.078, 1.158], [0.095, 1.148], [0.070, 1.138], [0.088, 1.134], [0.106, 1.160], [0.050, 1.140]]) {
        ovalo(c, x, y, 0.0042, 0.0042, oscurecer(piel, 0.42));
      }
    });
  },
  cicatriz(c, piel) {
    const color = oscurecer(piel, 0.40);
    trazo(c, [0.112, 1.168, 0.084, 1.112], 0.006, color);
    for (const t of [0.2, 0.5, 0.8]) trazo(c, [0.102 - 0.028 * t, 1.172 - 0.056 * t, 0.122 - 0.028 * t, 1.164 - 0.056 * t], 0.005, color);
  },
  lunar(c, piel) { ovalo(c, -0.066, 1.118, 0.0065, 0.0065, oscurecer(piel, 0.75)); },
};

/** El óvalo de las máscaras que cubren toda la cara. */
function careta(c, color) {
  c.fillStyle = color;
  c.beginPath();
  for (let i = 0; i <= 72; i++) {
    const a = i / 36 * Math.PI, curva = (v) => Math.sign(v) * Math.abs(v) ** CARETA.redondez;
    c.lineTo(CARETA.rx * curva(Math.cos(a)), CARETA.y + CARETA.ry * curva(Math.sin(a)));
  }
  c.fill();
}

const figura = (c, color, dibujar) => { c.fillStyle = color; c.beginPath(); dibujar(); c.fill(); };

// Van debajo de los ojos, que se ven por los huecos. El relieve (borde, elástico, narices y orejas) es un modelo.
const MASCARAS = {
  antifaz(c) {
    alosLados(c, () => figura(c, '#24222b', () => {
      c.moveTo(-0.002, 1.218);
      c.quadraticCurveTo(0.050, 1.268, 0.120, 1.246);
      c.quadraticCurveTo(0.170, 1.236, 0.235, 1.222);
      c.lineTo(0.235, 1.206);
      c.quadraticCurveTo(0.150, 1.196, 0.120, 1.166);
      c.quadraticCurveTo(0.080, 1.138, 0.040, 1.158);
      c.quadraticCurveTo(0.020, 1.176, -0.002, 1.178);
    }));
  },
  lucha(c, { piel }) {
    careta(c, '#2458b0');
    alosLados(c, () => {
      figura(c, '#f3b52f', () => {        // llamas alrededor de los ojos
        c.moveTo(0.016, 1.186);
        c.quadraticCurveTo(0.030, 1.262, 0.090, 1.250);
        c.quadraticCurveTo(0.130, 1.252, 0.172, 1.286);
        c.quadraticCurveTo(0.166, 1.240, 0.150, 1.224);
        c.quadraticCurveTo(0.172, 1.214, 0.196, 1.212);
        c.quadraticCurveTo(0.160, 1.186, 0.128, 1.172);
        c.quadraticCurveTo(0.132, 1.150, 0.146, 1.130);
        c.quadraticCurveTo(0.080, 1.136, 0.016, 1.186);
      });
      ovalo(c, OJO_X, OJO_Y, 0.044, 0.048, '#f7f1e2');
    });
    figura(c, '#d8402f', () => {          // rombo en la frente
      c.moveTo(0, 1.296);
      c.lineTo(0.026, 1.258);
      c.lineTo(0, 1.216);
      c.lineTo(-0.026, 1.258);
    });
    ovalo(c, 0, BOCA_Y - 0.004, 0.074, 0.046, '#f7f1e2');
    ovalo(c, 0, BOCA_Y - 0.004, 0.062, 0.035, piel);
  },
  calavera(c) {
    careta(c, '#f0e8d4');
    alosLados(c, () => {
      ovalo(c, OJO_X, OJO_Y - 0.002, 0.053, 0.056, '#26222b');
      ovalo(c, 0.150, 1.108, 0.026, 0.044, '#d3c6a9', 0.35);
      figura(c, '#26222b', () => {        // hueco de la nariz
        c.moveTo(0, 1.162);
        c.quadraticCurveTo(0.024, 1.140, 0.018, 1.128);
        c.quadraticCurveTo(0.008, 1.122, 0, 1.134);
      });
      trazo(c, [0.020, 1.284, 0.034, 1.270, 0.026, 1.258], 0.005, '#b9aa8a');
    });
    trazo(c, [-0.092, 1.084, 0, 1.066, 0.092, 1.084], 0.007, '#26222b');
    for (const x of [-0.072, -0.048, -0.024, 0, 0.024, 0.048, 0.072]) trazo(c, [x, 1.090, x, 1.056], 0.006, '#26222b');
  },
  payaso(c) {
    careta(c, '#fbf6ee');
    alosLados(c, () => {
      figura(c, '#2f8be0', () => {
        c.moveTo(OJO_X, 1.290);
        c.quadraticCurveTo(OJO_X + 0.036, 1.230, OJO_X + 0.044, OJO_Y);
        c.quadraticCurveTo(OJO_X + 0.030, 1.165, OJO_X, 1.128);
        c.quadraticCurveTo(OJO_X - 0.030, 1.165, OJO_X - 0.044, OJO_Y);
        c.quadraticCurveTo(OJO_X - 0.036, 1.230, OJO_X, 1.290);
      });
      ovalo(c, 0.150, 1.126, 0.026, 0.026, '#f59a8f');
    });
    figura(c, '#d8352c', () => {
      c.moveTo(-0.112, 1.112);
      c.quadraticCurveTo(0, 1.070, 0.112, 1.112);
      c.quadraticCurveTo(0.080, 1.030, 0, 1.030);
      c.quadraticCurveTo(-0.080, 1.030, -0.112, 1.112);
    });
    figura(c, '#fbf6ee', () => {
      c.moveTo(-0.074, 1.080);
      c.quadraticCurveTo(0, 1.058, 0.074, 1.080);
      c.quadraticCurveTo(0, 1.030, -0.074, 1.080);
    });
  },
  marimonda(c) {
    careta(c, '#2c9a5b');
    alosLados(c, () => {
      ovalo(c, OJO_X, OJO_Y, 0.054, 0.058, '#f4bd35');
      ovalo(c, OJO_X, OJO_Y, 0.040, 0.044, '#fbf6ee');
      for (const [x, y] of [[0.150, 1.250], [0.172, 1.170], [0.140, 1.110], [0.030, 1.274]]) ovalo(c, x, y, 0.011, 0.011, '#e2559a');
    });
    ovalo(c, 0, BOCA_Y - 0.020, 0.066, 0.036, '#d8352c');
    ovalo(c, 0, BOCA_Y - 0.020, 0.046, 0.019, '#3a1518');
  },
};

/** Las opciones que se pintan, por parte. Las demás son modelos llamados `parte_opcion`. */
export const PINTADAS = { ojos: OJOS, cejas: CEJAS, boca: BOCAS, barba: BARBAS, marca: MARCAS, mascara: MASCARAS };

/** Todo lo pintado, sobre fondo transparente. `ancho`: píxeles de la imagen. */
export function pintarCara(rostro, ancho) {
  const lienzo = document.createElement('canvas');
  lienzo.width = ancho;
  lienzo.height = Math.round(ancho * ALTO / ANCHO);
  const c = lienzo.getContext('2d');
  c.setTransform(ancho / ANCHO, 0, 0, -lienzo.height / ALTO, ancho / 2, lienzo.height * MARCO.arriba / ALTO);
  c.lineCap = c.lineJoin = 'round';
  if (rostro.barba === 'sombra') BARBAS.sombra(c, rostro.tinte);      // debajo de lo demás
  MARCAS[rostro.marca]?.(c, rostro.piel);
  MASCARAS[rostro.mascara]?.(c, rostro);
  BOCAS[rostro.boca]?.(c, oscurecer(rostro.piel, 0.62), rostro.piel);
  if (rostro.barba !== 'sombra') BARBAS[rostro.barba]?.(c, rostro.tinte);
  pintarOjos(c, rostro);
  pintarCejas(c, rostro);
  const mapa = new CanvasTexture(lienzo);
  mapa.colorSpace = NoColorSpace;       // el material la pasa a luz lineal después de quitarle la transparencia
  mapa.premultiplyAlpha = true;
  mapa.anisotropy = 4;
  return mapa;
}

// --- Volumen ---

/** Una sola geometría con las piezas del rostro, medida desde el hueso de la cabeza (`pivote`). Null si no lleva ninguna. */
export function armarPiezas(modelos, rostro, pivote) {
  const cubierto = modelos.tiene(`sombrero_${rostro.sombrero}`);
  const puesto = cubierto && ESPONJADOS.includes(rostro.pelo) ? { ...rostro, pelo: 'corto' } : rostro;
  const nombres = CON_VOLUMEN.map((parte) => [`${parte}_${puesto[parte]}`, parte]).filter(([nombre]) => modelos.tiene(nombre));
  if (!nombres.length) return null;
  const trozos = nombres.map(([nombre, parte]) => {
    const trozo = modelos.trozo(nombre);
    if (TENIDAS[parte]) tenir(trozo.col, rostro[TENIDAS[parte]]);
    if (parte === 'pelo' && cubierto) cortar(trozo);
    if (parte === 'nariz') suavizar(trozo.nor);
    return trozo;
  });
  const vertices = trozos.reduce((n, { p }) => n + p.length / 3, 0);
  const p = new Float32Array(vertices * 3), nor = new Int8Array(vertices * 4), col = new Uint8Array(vertices * 4);
  const indices = new Uint16Array(trozos.reduce((n, { ind }) => n + ind.length, 0));
  let v = 0, i = 0;
  for (const trozo of trozos) {
    trozo.p.forEach((valor, k) => { p[v * 3 + k] = valor - pivote[k % 3]; });
    nor.set(trozo.nor, v * 4);
    col.set(trozo.col, v * 4);
    trozo.ind.forEach((valor, k) => { indices[i + k] = valor + v; });
    v += trozo.p.length / 3;
    i += trozo.ind.length;
  }
  const geometria = new BufferGeometry();
  geometria.setAttribute('position', new BufferAttribute(p, 3));
  ponerTonos(geometria, nor, col);
  geometria.setIndex(new BufferAttribute(indices, 1));
  return geometria;
}

function tenir(colores, tinte) {
  const n = parseInt(tinte.slice(1), 16), rgb = [n >> 16, n >> 8 & 255, n & 255];
  for (let i = 0; i < colores.length; i++) if (i % 4 < 3) colores[i] = Math.round(colores[i] * rgb[i % 4] / 255);
}

/** La nariz mira hacia el frente más de lo que toca: así se funde con la cara, sin contorno. */
function suavizar(normales) {
  for (let i = 0; i < normales.length; i += 4) {
    const x = normales[i] * 0.5, y = normales[i + 1] * 0.5, z = normales[i + 2] * 0.5 + 64;
    const largo = 127 / Math.max(1, Math.hypot(x, y, z));
    normales.set([x * largo, y * largo, z * largo], i);
  }
}

/** Corta el pelo por el plano donde empieza el sombrero: así no lo atraviesa y el borde queda parejo. */
function cortar(trozo) {
  const datos = [[...trozo.p], [...trozo.nor], [...trozo.col]], [p, nor, col] = datos;
  const sobra = (v) => p[v * 3 + 1] - BORDE - CAIDA * p[v * 3 + 2] - BAJO_EL_SOMBRERO;     // positivo: debajo del sombrero
  const cruces = new Map();
  const cruce = (a, b) => {
    const clave = a < b ? `${a} ${b}` : `${b} ${a}`;
    if (!cruces.has(clave)) {
      const t = sobra(a) / (sobra(a) - sobra(b));
      cruces.set(clave, p.length / 3);
      for (const lista of datos) {
        const ancho = lista === p ? 3 : 4;
        for (let k = 0; k < ancho; k++) lista.push(lista[a * ancho + k] * (1 - t) + lista[b * ancho + k] * t);
      }
    }
    return cruces.get(clave);
  };
  const quedan = [];
  for (let i = 0; i < trozo.ind.length; i += 3) {
    const borde = [];
    for (let k = 0; k < 3; k++) {
      const a = trozo.ind[i + k], b = trozo.ind[i + (k + 1) % 3];
      if (sobra(a) <= 0) borde.push(a);
      if (sobra(a) <= 0 !== sobra(b) <= 0) borde.push(cruce(a, b));
    }
    for (let k = 2; k < borde.length; k++) quedan.push(borde[0], borde[k - 1], borde[k]);
  }
  Object.assign(trozo, { p, nor, col, ind: quedan });
}
