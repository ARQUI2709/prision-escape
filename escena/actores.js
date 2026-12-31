// Personajes: esqueleto, poses y animación. Un actor es una malla con huesos que comparte geometría con los de su mismo modelo.
import {
  Bone, CustomBlending, Group, GreaterDepth, Mesh, MeshBasicMaterial, OneMinusSrcAlphaFactor, Skeleton, SkinnedMesh, SrcAlphaFactor,
  Vector3,
} from '../motor/three.min.js';

const [CADERA, TORSO, CABEZA, BRAZO_I, BRAZO_D, PIERNA_I, PIERNA_D] = [0, 1, 2, 3, 4, 5, 6];
const MIRADA = [0, -Math.PI / 2, Math.PI / 2, Math.PI];     // giro de cada dirección: abajo, izquierda, derecha, arriba
const RAPIDEZ_GIRO = 14;
const RAPIDEZ_POSE = 14;
const ALTO_CAMA = 0.42;
const QUIETO = 0.0004;
const MANO = new Vector3(0, -0.40, 0.03);      // desde el hombro derecho
const TAMANO_EN_MANO = 0.62;

// Cada pose llena `r` (giros x, y, z por hueso) y puede bajar, inclinar o acostar el cuerpo entero.
const POSES = {
  quieto(r, a) {
    const s = Math.sin(a.reloj * 2.1);
    r.y = s * 0.006;
    r.poner(TORSO, 0.02 + s * 0.012, 0, 0);
    r.poner(CABEZA, -s * 0.015, Math.sin(a.reloj * 0.7) * 0.12, 0);
    r.poner(BRAZO_I, 0.04, 0, 0.07 + s * 0.02);
    r.poner(BRAZO_D, 0.04, 0, -0.07 - s * 0.02);
  },
  caminar(r, a) {
    const f = a.paso * Math.PI / 2, s = Math.sin(f), v = a.prisa;
    r.y = Math.abs(Math.cos(f)) * 0.045 * v;
    r.z = s * 0.03;
    r.poner(CADERA, 0, s * 0.10, 0);
    r.poner(TORSO, 0.06 + 0.10 * (v - 1), -s * 0.18, 0);
    r.poner(CABEZA, -0.05, s * 0.08, 0);
    r.poner(PIERNA_I, -s * 0.72 * v, 0, 0);
    r.poner(PIERNA_D, s * 0.72 * v, 0, 0);
    r.poner(BRAZO_I, s * 0.62 * v, 0, 0.08);
    r.poner(BRAZO_D, -s * 0.62 * v, 0, -0.08);
  },
  alerta(r, a) {
    r.poner(TORSO, 0.14, 0, 0);
    r.poner(CABEZA, 0.04, Math.sin(a.reloj * 5) * 0.12, 0);
    r.poner(BRAZO_I, 0.15, 0, 0.25);
    r.poner(BRAZO_D, -1.25, 0, -0.05);
  },
  golpear(r, a) {         // banco de trabajo, picar el piso
    const g = Math.pow(Math.abs(Math.sin(a.reloj * 5.2)), 0.6);
    r.poner(TORSO, 0.22 + g * 0.16, 0.12, 0);
    r.poner(CABEZA, 0.22, 0, 0);
    r.poner(BRAZO_I, -0.85, 0, 0.1);
    r.poner(BRAZO_D, -0.55 - (1 - g) * 1.7, 0, -0.1);
  },
  cavar(r, a) {
    const g = Math.sin(a.reloj * 6);
    r.y = -0.07;
    r.poner(TORSO, 0.55 + g * 0.16, g * 0.15, 0);
    r.poner(CABEZA, -0.15, 0, 0);
    r.poner(BRAZO_I, -1.15 - g * 0.4, 0, -0.2);
    r.poner(BRAZO_D, -1.05 - g * 0.4, 0, 0.2);
    r.poner(PIERNA_I, -0.45, 0, 0);
    r.poner(PIERNA_D, 0.35, 0, 0);
  },
  esculcar(r, a) {
    const g = Math.sin(a.reloj * 13);
    r.y = -0.03;
    r.poner(TORSO, 0.42, 0, 0);
    r.poner(CABEZA, 0.10, g * 0.12, 0);
    r.poner(BRAZO_I, -1.15 + g * 0.3, 0, -0.1);
    r.poner(BRAZO_D, -1.15 - g * 0.3, 0, 0.1);
  },
  comer(r, a) {
    const g = Math.max(0, Math.sin(a.reloj * 7));
    r.poner(TORSO, 0.08, 0, 0);
    r.poner(CABEZA, 0.12 - g * 0.1, 0, 0);
    r.poner(BRAZO_I, -0.5, 0, -0.1);
    r.poner(BRAZO_D, -1.1 - g * 1.0, 0, 0.35);
  },
  dormir(r, a) {
    r.acostado = 1;
    r.y = Math.sin(a.reloj * 1.6) * 0.012;
    r.poner(BRAZO_I, 0.05, 0, 0.08);
    r.poner(BRAZO_D, 0.05, 0, -0.08);
  },
  rendido(r, a) {
    const g = Math.sin(a.reloj * 9) * 0.05;
    r.poner(TORSO, -0.06, 0, g);
    r.poner(CABEZA, 0.18, 0, -g);
    r.poner(BRAZO_I, -0.2, 0, 2.6);
    r.poner(BRAZO_D, -0.2, 0, -2.6);
  },
  festejar(r, a) {
    const s = Math.abs(Math.sin(a.reloj * 6));
    r.y = s * 0.22;
    r.poner(CABEZA, -0.15, 0, 0);
    r.poner(BRAZO_I, 0, 0, 2.2 + s * 0.5);
    r.poner(BRAZO_D, 0, 0, -2.2 - s * 0.5);
    r.poner(PIERNA_I, 0, 0, s * 0.25);
    r.poner(PIERNA_D, 0, 0, -s * 0.25);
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
  /** `material`: el de los personajes. Las siluetas se ven cuando un muro tapa a alguien importante. */
  constructor(grupo, modelos, material) {
    this.grupo = grupo;
    this.modelos = modelos;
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
  }

  quitar(actor) {
    this.grupo.remove(actor.cuerpo);
    if (actor.mano) this.grupo.remove(actor.mano);
    actor.esqueleto.dispose();
  }

  geometria(nombre) {
    this.geometrias[nombre] ??= this.modelos.geometria(nombre);
    return this.geometrias[nombre];
  }

  /** Crea o cambia al personaje `i`. `resalta`: '', 'jugador' o 'guardia'. */
  crear(i, modelo, resalta) {
    if (this.actores[i]) this.quitar(this.actores[i]);
    const huesos = this.modelos.huesos.map(({ pivote, padre }) => {
      const hueso = new Bone();
      const base = padre < 0 ? [0, 0, 0] : this.modelos.huesos[padre].pivote;
      hueso.position.set(pivote[0] - base[0], pivote[1] - base[1], pivote[2] - base[2]);
      return hueso;
    });
    this.modelos.huesos.forEach(({ padre }, k) => { if (padre >= 0) huesos[padre].add(huesos[k]); });
    const cuerpo = new Group();
    const eje = new Group();            // gira y se acuesta; `cuerpo` solo se mueve
    cuerpo.add(eje);
    const malla = new SkinnedMesh(this.geometria(modelo), this.material);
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
      silueta, mano: null, cuerpo, eje, huesos, esqueleto, modelo, postura: new Postura(huesos.length),
      caderaY: huesos[0].position.y, giro: 0, meta: 0, x: 0, z: 0, paso: 0, prisa: 1, gesto: 'quieto', reloj: i * 1.7, nuevo: true,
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
      a.huesos[0].position.z = z;
      a.cuerpo.position.set(a.x, (a.alto || 0) + acostado * ALTO_CAMA, a.z);
      a.eje.rotation.set(-acostado * Math.PI / 2, a.giro * (1 - acostado), 0);
      a.eje.position.z = acostado * 0.95;           // al acostarse, la cabeza queda en la cabecera
      if (a.enMano) {                               // siempre de frente a la cámara, como están modelados
        a.cuerpo.updateWorldMatrix(true, true);
        a.mano.position.copy(MANO).applyMatrix4(a.huesos[BRAZO_D].matrixWorld);
        a.mano.position.y -= 0.12;
      }
    }
  }
}
