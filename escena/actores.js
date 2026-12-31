// Personajes: esqueleto, poses y animación. Un actor es una malla con huesos que comparte geometría con los de su mismo modelo.
import {
  Bone, CustomBlending, Group, GreaterDepth, Mesh, MeshBasicMaterial, OneMinusSrcAlphaFactor, Skeleton, SkinnedMesh, SrcAlphaFactor,
  Vector3,
} from '../motor/three.min.js';
import { armarPiezas, leerRostro, pintarCara } from './rostro.js';

// El orden es el de HUESOS en herramientas/arte3d/humano.py.
const [CADERA, TORSO, CABEZA, BRAZO_I, BRAZO_D, PIERNA_I, PIERNA_D, CODO_I, CODO_D, RODILLA_I, RODILLA_D] = Array(11).keys();
const MIRADA = [0, -Math.PI / 2, Math.PI / 2, Math.PI];     // giro de cada dirección: abajo, izquierda, derecha, arriba
const RAPIDEZ_GIRO = 14;
const RAPIDEZ_POSE = 14;
const ALTO_CAMA = 0.42;
const QUIETO = 0.0004;
const TAMANO_EN_MANO = 0.62;
const ANCHO_PINTURA = 384;              // píxeles de la imagen de cada rostro

// Cada pose llena `r` (giros x, y, z por hueso) y puede bajar, inclinar o acostar el cuerpo entero.
const POSES = {
  quieto(r, a) {
    const s = Math.sin(a.reloj * 2.1);
    r.y = s * 0.006;
    r.poner(TORSO, 0.02 + s * 0.012, 0, 0);
    r.poner(CABEZA, -s * 0.015, Math.sin(a.reloj * 0.7) * 0.12, 0);
    r.poner(BRAZO_I, 0.08, 0, s * 0.02);
    r.poner(BRAZO_D, 0.08, 0, -s * 0.02);
    r.doblar(0.30 + s * 0.03, 0.30 + s * 0.03, 0.03, 0.03);
  },
  caminar(r, a) {
    const f = a.paso * Math.PI / 2, s = Math.sin(f), c = Math.cos(f), v = a.prisa, corre = (v - 1) / 0.35;
    r.y = Math.abs(c) * 0.045 * v;
    r.z = s * 0.03;
    r.poner(CADERA, 0, s * 0.10, 0);
    r.poner(TORSO, 0.06 + 0.12 * corre, -s * 0.18, 0);
    r.poner(CABEZA, -0.05, s * 0.08, 0);
    r.poner(PIERNA_I, -s * 0.66 * v - 0.08, 0, 0);
    r.poner(PIERNA_D, s * 0.66 * v - 0.08, 0, 0);
    r.poner(BRAZO_I, s * 0.55 * v + 0.10, 0, 0);
    r.poner(BRAZO_D, -s * 0.55 * v + 0.10, 0, 0);
    // la rodilla se recoge mientras la pierna va hacia adelante; el codo, cuando el brazo sube
    r.doblar(0.45 + 0.70 * corre + Math.max(0, -s) * 0.40, 0.45 + 0.70 * corre + Math.max(0, s) * 0.40,
      0.10 + Math.max(0, c) * (0.80 + 0.45 * corre), 0.10 + Math.max(0, -c) * (0.80 + 0.45 * corre));
  },
  alerta(r, a) {
    r.poner(TORSO, 0.14, 0, 0);
    r.poner(CABEZA, 0.04, Math.sin(a.reloj * 5) * 0.12, 0);
    r.poner(BRAZO_I, 0.15, 0, 0.18);
    r.poner(BRAZO_D, -0.95, 0, 0.05);
    r.doblar(0.70, 0.40, 0.12, 0.12);
  },
  golpear(r, a) {         // banco de trabajo, picar el piso
    const g = Math.pow(Math.abs(Math.sin(a.reloj * 5.2)), 0.6);
    r.poner(TORSO, 0.22 + g * 0.16, 0.12, 0);
    r.poner(CABEZA, 0.22, 0, 0);
    r.poner(BRAZO_I, -0.55, 0, -0.1);
    r.poner(BRAZO_D, -0.45 - (1 - g) * 1.25, 0, 0.1);
    r.doblar(0.65, 0.20 + (1 - g) * 1.20, 0.10, 0.10);
  },
  cavar(r, a) {
    const g = Math.sin(a.reloj * 6);
    r.y = -0.07;
    r.poner(TORSO, 0.55 + g * 0.16, g * 0.15, 0);
    r.poner(CABEZA, -0.15, 0, 0);
    r.poner(BRAZO_I, -0.80 - g * 0.3, 0, -0.35);
    r.poner(BRAZO_D, -0.70 - g * 0.3, 0, 0.35);
    r.poner(PIERNA_I, -0.75, 0, 0);
    r.poner(PIERNA_D, 0.15, 0, 0);
    r.doblar(0.60 - g * 0.35, 0.60 - g * 0.35, 0.85, 0.40);
  },
  esculcar(r, a) {
    const g = Math.sin(a.reloj * 13);
    r.y = -0.035;
    r.poner(TORSO, 0.42, 0, 0);
    r.poner(CABEZA, 0.10, g * 0.12, 0);
    r.poner(BRAZO_I, -0.70 + g * 0.2, 0, -0.25);
    r.poner(BRAZO_D, -0.70 - g * 0.2, 0, 0.25);
    r.poner(PIERNA_I, -0.30, 0, 0);
    r.poner(PIERNA_D, -0.30, 0, 0);
    r.doblar(0.80 + g * 0.3, 0.80 - g * 0.3, 0.55, 0.55);
  },
  comer(r, a) {
    const g = Math.max(0, Math.sin(a.reloj * 7));
    r.poner(TORSO, 0.08, 0, 0);
    r.poner(CABEZA, 0.12 - g * 0.1, 0, 0);
    r.poner(BRAZO_I, -0.25, 0, -0.15);
    r.poner(BRAZO_D, -0.55 - g * 0.35, 0, 0.35);
    r.doblar(0.80, 0.70 + g * 1.10, 0.03, 0.03);
  },
  dormir(r, a) {
    r.acostado = 1;
    r.y = Math.sin(a.reloj * 1.6) * 0.012;
    r.poner(BRAZO_I, 0.05, 0, 0);
    r.poner(BRAZO_D, 0.05, 0, 0);
    r.doblar(0.25, 0.25, 0, 0);
  },
  rendido(r, a) {
    const g = Math.sin(a.reloj * 9) * 0.05;
    r.poner(TORSO, -0.06, 0, g);
    r.poner(CABEZA, 0.18, 0, -g);
    r.poner(BRAZO_I, -0.1, 0, 1.35);
    r.poner(BRAZO_D, -0.1, 0, -1.35);
    r.doblar(0, 0, 0.10, 0.10);
    r.poner(CODO_I, 0, 0, 1.25);
    r.poner(CODO_D, 0, 0, -1.25);
  },
  festejar(r, a) {
    const s = Math.abs(Math.sin(a.reloj * 6));
    r.y = s * 0.22;
    r.poner(CABEZA, -0.15, 0, 0);
    r.poner(PIERNA_I, -s * 0.45, 0, s * 0.18);
    r.poner(PIERNA_D, -s * 0.10, 0, -s * 0.18);
    r.poner(BRAZO_I, 0, 0, 1.75 + s * 0.4);
    r.poner(BRAZO_D, 0, 0, -1.75 - s * 0.4);
    r.doblar(0, 0, s * 0.95, s * 0.75);
    r.poner(CODO_I, 0, 0, 0.75 - s * 0.5);
    r.poner(CODO_D, 0, 0, -0.75 + s * 0.5);
  },
};

class Postura {
  constructor(huesos) {
    this.giros = new Float32Array(huesos * 3);
    this.limpiar();
  }

  limpiar() {
    this.giros.fill(0);
    this.y = 0;
    this.z = 0;
    this.acostado = 0;
  }

  poner(hueso, x, y, z) {
    this.giros[hueso * 3] = x;
    this.giros[hueso * 3 + 1] = y;
    this.giros[hueso * 3 + 2] = z;
  }

  /** Codos (doblan hacia adelante) y rodillas (hacia atrás), en radianes. */
  doblar(codoI, codoD, rodillaI, rodillaD) {
    this.poner(CODO_I, -codoI, 0, 0);
    this.poner(CODO_D, -codoD, 0, 0);
    this.poner(RODILLA_I, rodillaI, 0, 0);
    this.poner(RODILLA_D, rodillaD, 0, 0);
  }

  acercar(meta, parte) {
    for (let i = 0; i < this.giros.length; i++) this.giros[i] += (meta.giros[i] - this.giros[i]) * parte;
    this.y += (meta.y - this.y) * parte;
    this.z += (meta.z - this.z) * parte;
    this.acostado += (meta.acostado - this.acostado) * parte;
  }
}

/** A rayas, para que se lea como «detrás del muro» y no como parte de la ropa. `raya`: ancho en píxeles de la pantalla. */
function materialSilueta(color, raya) {
  const material = new MeshBasicMaterial({
    color, opacity: 0.7, depthFunc: GreaterDepth, depthWrite: false,
    blending: CustomBlending, blendSrc: SrcAlphaFactor, blendDst: OneMinusSrcAlphaFactor,
  });
  material.onBeforeCompile = (programa) => {
    programa.uniforms.uRaya = raya;
    programa.fragmentShader = `uniform float uRaya;\n${programa.fragmentShader}`.replace('void main() {', `void main() {
      if (mod(gl_FragCoord.x + gl_FragCoord.y, uRaya * 2.0) < uRaya) discard;`);
  };
  return material;
}

export class Reparto {
  /** `material`: el de lo que llevan en la mano. `cuerpos`: los de los personajes; `vestir` les crea el material. Las siluetas se ven cuando un muro tapa a alguien importante. */
  constructor(grupo, modelos, material, cuerpos, vestir) {
    this.grupo = grupo;
    this.modelos = modelos;
    this.cuerpos = cuerpos;
    this.vestir = vestir;
    this.materialPiezas = vestir({ realce: 0.08 });       // con más, el borde del pelo se ve gris sobre la piel
    this.pedidos = [];                  // cuerpo que está descargando cada personaje
    this.material = material;
    this.geometrias = {};
    this.raya = { value: 3 };
    this.siluetas = { jugador: materialSilueta('#f8d364', this.raya), guardia: materialSilueta('#ff6a4d', this.raya) };
    this.actores = [];
    this.meta = new Postura(modelos.huesos.length);
  }

  vaciar() {
    for (const actor of this.actores) if (actor) this.quitar(actor);
    this.actores = [];
    this.pedidos = [];
  }

  quitar(actor) {
    this.grupo.remove(actor.cuerpo);
    if (actor.mano) this.grupo.remove(actor.mano);
    actor.esqueleto.dispose();
    actor.propios.forEach((recurso) => recurso.dispose());
  }

  geometria(nombre) {
    this.geometrias[nombre] ??= this.modelos.geometria(nombre);
    return this.geometrias[nombre];
  }

  /** Crea o cambia al personaje `i`. `resalta`: '', 'jugador' o 'guardia'. */
  crear(i, modelo, resalta, rostro = '') {
    if (this.actores[i]) this.quitar(this.actores[i]);
    this.actores[i] = this.pedidos[i] = undefined;
    if (this.cuerpos.listos[modelo]) this._encarnar(i, modelo, resalta, rostro);
    else this._esperar(i, modelo, resalta, rostro);
  }

  /** El personaje aparece cuando termina de bajar su cuerpo, si para entonces nadie lo cambió. */
  _esperar(i, modelo, resalta, rostro) {
    const pedido = this.pedidos[i] = { modelo };
    this.cuerpos.cargar(modelo).then(() => {
      if (this.pedidos[i] !== pedido) return;
      this.pedidos[i] = undefined;
      this._encarnar(i, modelo, resalta, rostro);
    }).catch((error) => console.error(`No se pudo cargar el cuerpo «${modelo}»`, error));
  }

  /** Cada quien tiene su material, por la piel y la cara; la geometría y las texturas son de todos. */
  _encarnar(i, modelo, resalta, texto) {
    const { geometria, texturas, huesos, mano } = this.cuerpos.listos[modelo];
    const rostro = texto ? leerRostro(texto) : null;
    const pintura = rostro && pintarCara(rostro, ANCHO_PINTURA);
    const material = this.vestir({ texturas, rostro: rostro && { piel: rostro.piel, pintura } });
    this._armar(i, modelo, resalta, { geometria, material, huesos, mano });
    const actor = this.actores[i];
    actor.propios.push(material);
    if (!rostro) return;
    actor.propios.push(pintura);
    const piezas = armarPiezas(this.modelos, rostro, huesos[CABEZA].pivote);
    if (piezas) this._ponerPiezas(actor, piezas, resalta);
  }

  _ponerPiezas(actor, geometria, resalta) {
    const piezas = new Mesh(geometria, this.materialPiezas);
    piezas.castShadow = piezas.receiveShadow = true;
    piezas.frustumCulled = false;
    piezas.renderOrder = 2;
    actor.huesos[CABEZA].add(piezas);
    actor.propios.push(geometria);
    if (!resalta) return;
    const sombra = new Mesh(geometria, this.siluetas[resalta]);
    sombra.frustumCulled = false;
    sombra.renderOrder = 1;
    actor.huesos[CABEZA].add(sombra);
    actor.siluetaPiezas = sombra;
  }

  _armar(i, modelo, resalta, { geometria, material, huesos: esqueletoBase, mano }) {
    const huesos = esqueletoBase.map(({ pivote, padre }) => {
      const hueso = new Bone();
      const base = padre < 0 ? [0, 0, 0] : esqueletoBase[padre].pivote;
      hueso.position.set(pivote[0] - base[0], pivote[1] - base[1], pivote[2] - base[2]);
      return hueso;
    });
    esqueletoBase.forEach(({ padre }, k) => { if (padre >= 0) huesos[padre].add(huesos[k]); });
    const cuerpo = new Group();
    const eje = new Group();            // gira y se acuesta; `cuerpo` solo se mueve
    cuerpo.add(eje);
    const malla = new SkinnedMesh(geometria, material);
    malla.add(huesos[0]);
    const esqueleto = new Skeleton(huesos);
    malla.bind(esqueleto);
    malla.castShadow = true;
    malla.receiveShadow = true;
    malla.frustumCulled = false;
    malla.renderOrder = 2;
    eje.add(malla);
    let silueta = null;
    if (resalta) {
      const sombra = new SkinnedMesh(malla.geometry, this.siluetas[resalta]);
      sombra.bind(esqueleto, malla.bindMatrix);
      sombra.frustumCulled = false;
      sombra.renderOrder = 1;
      sombra.visible = false;
      eje.add(sombra);
      silueta = sombra;
    }
    this.grupo.add(cuerpo);
    this.actores[i] = {
      silueta, siluetaPiezas: null, propios: [], mano: null, agarre: new Vector3(...mano), cuerpo, eje, huesos, esqueleto, modelo, postura: new Postura(huesos.length),
      caderaY: huesos[0].position.y, caderaZ: huesos[0].position.z, giro: 0, meta: 0, x: 0, z: 0, paso: 0, prisa: 1, gesto: 'quieto', reloj: i * 1.7, nuevo: true,
    };
  }

  /** Estado de este cuadro. `mira`: giro en radianes, o NaN para mirar hacia donde camina. */
  mover(i, x, z, dir, paso, moviendo, gesto, mira) {
    const a = this.actores[i];
    if (!a) return;
    const dx = x - a.x, dz = z - a.z;
    const salto = dx * dx + dz * dz;
    if (!Number.isNaN(mira)) a.meta = mira;
    else if (moviendo && salto > QUIETO * QUIETO && salto < 1) a.meta = Math.atan2(dx, dz);
    else if (a.nuevo || a.dir !== dir) a.meta = MIRADA[dir];
    if (a.nuevo) a.giro = a.meta;
    a.dir = dir;
    a.x = x;
    a.z = z;
    a.paso = paso;
    a.gesto = POSES[gesto] ? gesto : 'quieto';
    a.prisa = gesto === 'correr' ? 1.35 : 1;
    if (gesto === 'correr') a.gesto = 'caminar';
    a.nuevo = false;
  }

  /** Objeto que se ve en la mano derecha del personaje `i`; vacío, ninguno. */
  empunar(i, nombre) {
    const a = this.actores[i];
    if (!a || a.enMano === nombre) return;
    a.enMano = nombre;
    if (nombre && this.modelos.tiene(nombre)) {
      if (!a.mano) {
        a.mano = new Mesh(undefined, this.material);
        a.mano.scale.setScalar(TAMANO_EN_MANO);
        a.mano.renderOrder = 2;
        this.grupo.add(a.mano);
      }
      a.mano.geometry = this.geometria(nombre);
    } else a.enMano = '';
    if (a.mano) a.mano.visible = Boolean(a.enMano);
  }

  /** Solo gasta en los que están cerca del centro de la pantalla. */
  animar(dt, cx, cz, radio) {
    for (const a of this.actores) {
      if (!a) continue;
      const cerca = Math.abs(a.x - cx) + Math.abs(a.z - cz) < radio;
      a.cuerpo.visible = cerca && !a.oculto;
      if (a.mano) a.mano.visible = a.cuerpo.visible && Boolean(a.enMano);
      if (!a.cuerpo.visible) continue;
      if (a.siluetaPiezas) a.siluetaPiezas.visible = a.silueta.visible;
      a.reloj += dt;
      let falta = (a.meta - a.giro) % (2 * Math.PI);
      if (falta > Math.PI) falta -= 2 * Math.PI;
      if (falta < -Math.PI) falta += 2 * Math.PI;
      a.giro += falta * (1 - Math.exp(-RAPIDEZ_GIRO * dt));
      this.meta.limpiar();
      POSES[a.gesto](this.meta, a);
      a.postura.acercar(this.meta, a.posado ? 1 - Math.exp(-RAPIDEZ_POSE * dt) : 1);
      a.posado = true;
      const { giros, y, z, acostado } = a.postura;
      for (let h = 0; h < a.huesos.length; h++) a.huesos[h].rotation.set(giros[h * 3], giros[h * 3 + 1], giros[h * 3 + 2]);
      a.huesos[0].position.y = a.caderaY + y;
      a.huesos[0].position.z = a.caderaZ + z;
      a.cuerpo.position.set(a.x, (a.alto || 0) + acostado * ALTO_CAMA, a.z);
      a.eje.rotation.set(-acostado * Math.PI / 2, a.giro * (1 - acostado), 0);
      a.eje.position.z = acostado * 0.95;           // al acostarse, la cabeza queda en la cabecera
      if (a.enMano) {                               // siempre de frente a la cámara, como están modelados
        a.cuerpo.updateWorldMatrix(true, true);
        a.mano.position.copy(a.agarre).applyMatrix4(a.huesos[CODO_D].matrixWorld);
        a.mano.position.y -= 0.12;
      }
    }
  }
}
