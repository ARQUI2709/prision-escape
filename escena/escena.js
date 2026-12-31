// La escena 3D del juego. Python decide qué hay y dónde (juego/ui/mundo.py y fondo.py); aquí solo se dibuja.
// Coordenadas del mapa: x hacia el este, y hacia el sur, en casillas. En 3D, y del mapa es z.
import {
  AdditiveBlending, BufferAttribute, BufferGeometry, Color, DoubleSide, Group, Mesh, MeshBasicMaterial, NoToneMapping,
  OrthographicCamera, PCFShadowMap, PlaneGeometry, RingGeometry, Scene, ShaderMaterial, SRGBColorSpace, Vector3, WebGLRenderer,
} from '../motor/three.min.js';
import { Reparto } from './actores.js';
import { Bloques } from './bloques.js';
import { Espejo } from './espejo.js';
import { crearLuces, crearMaterial, crearMaterialSombra, crearUniformes, ELEVACION, FOCOS, HACIA_CAMARA, HACIA_SOL } from './material.js';
import { Muros } from './muros.js';
import { MURO, Planta } from './planta.js';

const CASILLAS_VERTICAL = 9.6;          // casillas a lo ancho con el teléfono parado
const CASILLAS_HORIZONTAL = 8.6;        // y a lo alto con el teléfono acostado
const ALTURA_VERTICAL = 0.47;           // dónde queda el jugador en la pantalla, de arriba abajo
const ALTURA_HORIZONTAL = 0.56;
const RAPIDEZ_CAMARA = 7;
const SALTO = 7;                        // casillas: más lejos que esto la cámara no se desliza, aparece
const SENO = Math.sin(ELEVACION * Math.PI / 180), COSENO = Math.cos(ELEVACION * Math.PI / 180);
const RAYOS = 26;
const MEDIO_ANGULO = 50 * Math.PI / 180;
const ALTO_MARCA = 1.78;
const CALIDADES = [{ puntos: 2, sombra: 2048 }, { puntos: 1.6, sombra: 1536 }, { puntos: 1.25, sombra: 1024 }, { puntos: 1, sombra: 0 }];
const REALCE_VIVO = 0.42;               // borde claro de los personajes
const CUADROS_MEDIDOS = 90;
const LENTO = 1000 / 40;                // ms por cuadro: más lento que esto, baja la calidad

const PASTO = [0x7f / 255, 0xa6 / 255, 0x50 / 255];

const LENTE = [0.8, 2.9, 0.8];      // del centro de la torre al vidrio del reflector
// Color y opacidad del campo de visión, de día y de noche (de noche es la linterna)
const COLOR_CONO = {
  patrulla: [['#f0a01e', 0.50], ['#ffd873', 0.40]], busca: [['#f2701c', 0.58], ['#ff9a3d', 0.48]],
  persigue: [['#e02d22', 0.62], ['#ff4a35', 0.55]],
};

export class Escena {
  constructor(lienzo, modelos, cuerpos) {
    this.lienzo = lienzo;
    this.modelos = modelos;
    this.dibujo = new WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance' });
    this.dibujo.outputColorSpace = SRGBColorSpace;
    this.dibujo.toneMapping = NoToneMapping;
    this.dibujo.shadowMap.enabled = true;
    this.dibujo.shadowMap.type = PCFShadowMap;
    this.dibujo.autoClear = false;
    this.uniformes = crearUniformes();
    this.fijo = crearMaterial(this.uniformes, { hunde: true, realce: 0.05 });
    const fantasma = crearMaterial(this.uniformes, { hunde: true, fantasma: true, realce: 0.05 });
    this.muros = new Muros(this.uniformes);
    this.vivo = crearMaterial(this.uniformes, { realce: REALCE_VIVO });

    this.escena = new Scene();
    this.fondo = new Color();
    this.escena.background = this.fondo;
    this.luces = crearLuces(this.escena, this.uniformes);
    this._prepararSombras();
    this.superficie = new Group();
    this.subsuelo = new Group();
    this.subsuelo.visible = false;
    this.escena.add(this.superficie, this.subsuelo);
    const sombra = crearMaterialSombra(this.uniformes);
    this.capas = [this.superficie, this.subsuelo].map((grupo) => new Bloques(grupo, modelos, this.fijo, sombra, fantasma));
    this.cuerpos = cuerpos;
    const vestir = (opciones) => crearMaterial(this.uniformes, { realce: REALCE_VIVO, ...opciones });
    this.reparto = new Reparto(this.escena, modelos, this.vivo, cuerpos, vestir);
    this._crearConos();
    this._crearReflectores();

    this.encima = new Scene();          // marcas y ayudas: se dibujan sin que nada las tape
    crearLuces(this.encima, crearUniformes());
    this.marcas = {};
    this._crearAyudas();

    this.camara = new OrthographicCamera(-1, 1, 1, -1, 1, 200);
    this.centro = new Vector3();
    this.lista = false;                 // falso hasta el primer encuadre
    this.unidad = 40;                   // píxeles CSS por casilla
    this.ancho = this.alto = 1;
    this.altura = 0.5;
    this.zoom = 1;
    this.calidad = 0;
    this.tiempos = 0;
    this.medidos = 0;
    this.planta = null;
    this.saltar = 0;                    // para las pruebas: dibuja solo uno de cada tantos cuadros
    this.reloj = 0;
  }

  // --- Preparación ---

  _prepararSombras() {
    const { sol } = this.luces;
    sol.castShadow = true;
    sol.shadow.normalBias = 0.03;
    sol.shadow.bias = -0.0006;
    sol.shadow.camera.near = 1;
    sol.shadow.camera.far = 90;
  }

  /** Potrero alrededor del mapa. Deja libre el mapa, porque el hueco de la celda baja del nivel del piso. */
  _crearCampo(ancho, alto) {
    this.campo?.forEach((parte) => { this.superficie.remove(parte); parte.geometry.dispose(); });
    this.materialCampo ??= crearMaterial(this.uniformes, { realce: 0 });
    const lejos = 160, medio = lejos / 2;
    const partes = [[ancho / 2, -medio, ancho + lejos * 2, lejos], [ancho / 2, alto + medio, ancho + lejos * 2, lejos],
      [-medio, alto / 2, lejos, alto], [ancho + medio, alto / 2, lejos, alto]];
    this.campo = partes.map(([x, z, w, h]) => {
      const g = new PlaneGeometry(w, h).rotateX(-Math.PI / 2);
      g.setAttribute('color', new BufferAttribute(new Float32Array(12).map((_, i) => PASTO[i % 3]), 3));
      const parte = new Mesh(g, this.materialCampo);
      parte.position.set(x, 0, z);
      parte.receiveShadow = true;
      this.superficie.add(parte);
      return parte;
    });
  }

  _crearConos() {
    this.conos = [];
    this.materialCono = new ShaderMaterial({
      transparent: true, depthWrite: false, side: DoubleSide,
      vertexShader: 'attribute vec4 tono; varying vec4 vTono; void main() { vTono = tono; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'varying vec4 vTono; void main() { gl_FragColor = vTono; }',
    });
  }

  _cono(i) {
    if (!this.conos[i]) {
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(new Float32Array((RAYOS + 1) * 3), 3));
      g.setAttribute('tono', new BufferAttribute(new Float32Array((RAYOS + 1) * 4), 4));
      const caras = [];
      for (let k = 1; k < RAYOS; k++) caras.push(0, k, k + 1);
      g.setIndex(caras);
      const malla = new Mesh(g, this.materialCono);
      malla.frustumCulled = false;
      malla.position.y = 0.035;
      malla.renderOrder = 3;
      this.superficie.add(malla);
      this.conos[i] = malla;
    }
    return this.conos[i];
  }

  _crearReflectores() {
    const luz = (color, opacity) => new MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: AdditiveBlending, side: DoubleSide });
    this.reflectores = [0, 1].map(() => {
      const grupo = new Group();
      const mancha = new Mesh(new RingGeometry(0, 1, 40).rotateX(-Math.PI / 2), luz('#fff0b0', 0.20));
      const borde = new Mesh(new RingGeometry(0.95, 1, 40).rotateX(-Math.PI / 2), luz('#fff6cf', 0.75));
      mancha.position.y = 0.04;
      borde.position.y = 0.045;
      const haz = new Mesh(new BufferGeometry(), luz('#fff0b0', 0.07));
      haz.geometry.setAttribute('position', new BufferAttribute(new Float32Array(26 * 3), 3));
      const caras = [];
      for (let k = 1; k < 25; k++) caras.push(0, k, k + 1);
      haz.geometry.setIndex(caras);
      haz.frustumCulled = false;
      grupo.add(mancha, borde);
      grupo.visible = haz.visible = false;
      this.superficie.add(grupo, haz);
      return { grupo, haz };
    });
  }

  _crearAyudas() {
    const plano = (color, opacity) => new MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false, side: DoubleSide });
    // Esquinas de la casilla que se puede usar
    const g = new BufferGeometry(), v = [], c = [];
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        for (const [ax, az, bx, bz] of [[0.5, 0.5, 0.2, 0.42], [0.5, 0.5, 0.42, 0.2]]) {
          const n = v.length / 3;
          v.push(ax * sx, 0, az * sz, bx * sx, 0, az * sz, bx * sx, 0, bz * sz, ax * sx, 0, bz * sz);
          c.push(n, n + 1, n + 2, n, n + 2, n + 3);
        }
      }
    }
    g.setAttribute('position', new BufferAttribute(new Float32Array(v), 3));
    g.setIndex(c);
    this.recuadro = new Mesh(g, plano('#fff6d8', 0.9));
    this.recuadro.visible = false;
    this.recuadro.renderOrder = -1;
    // Barra de avance, de frente a la cámara
    this.barra = new Group();
    const pieza = (w, h, color, orden) => {
      const m = new Mesh(new PlaneGeometry(w, h), plano(color, 1));
      m.renderOrder = orden;
      this.barra.add(m);
      return m;
    };
    pieza(1.10, 0.21, '#2a2733', 5);
    this.avanceLleno = pieza(1, 0.11, '#f0b43a', 6);
    this.barra.visible = false;
    this.flecha = new Group();
    this.flecha.visible = false;
    if (this.modelos.tiene('flecha')) this.flecha.add(new Mesh(this.modelos.geometria('flecha'), crearMaterial(crearUniformes(), { realce: 0.2 })));
    this.encima.add(this.recuadro, this.barra, this.flecha);
    this.materialMarca = crearMaterial(crearUniformes(), { realce: 0.2 });
  }

  // --- Mapa ---

  /** Empieza un mapa nuevo. `letras`: '0' libre, '1' muro, '2' mueble por casilla. `lamparas`: "x,y,radio;…" */
  empezar(ancho, alto, letras, lamparas) {
    this.capas.forEach((capa) => capa.vaciar());
    this.reparto.vaciar();
    this.conos.forEach((cono) => { cono.visible = false; });
    this._crearCampo(ancho, alto);
    this.planta = new Planta(ancho, alto, letras);
    this.muros.empezar(ancho, alto);
    const { textura, medidas } = this.planta.mapaDeLuz(lamparas.split(/[;,]/).map(Number));
    this.uniformes.uMapaLuz.value.dispose();
    this.uniformes.uMapaLuz.value = textura;
    this.uniformes.uMapaMedidas.value.set(...medidas);
    this.lista = false;
  }

  /** Pieza fija. (x, y) es el centro en casillas; (cx, cy), la casilla que manda si se hunde. Modelo vacío: la quita. */
  poner(capa, clave, modelo, x, y, giro, hunde, cx, cy) {
    if (hunde && !clave.startsWith('cuadro:')) {        // los cuadros siguen a su muro
      const px = Math.floor(cx), py = Math.floor(cy);
      this.muros.anotar(px, py, hunde, this.planta.tipo[py * this.planta.ancho + px] !== MURO);
    }
    this.capas[capa].poner(clave, modelo, x, y, giro, hunde, cx, cy);
  }

  tapar(x, y, si) { this.planta.tapa(x, y, si); }

  /** Funde la superficie; el subsuelo espera a que alguien baje. */
  terminar() { this.capas[0].actualizar(); }

  // --- Personajes ---

  /** `rostro`: lo que devuelve `describir` en juego/nucleo/rostros.py, o vacío. */
  crearActor(i, modelo, resalta, rostro) { this.reparto.crear(i, modelo, resalta, rostro); }

  mover(i, x, y, dir, paso, moviendo, gesto, angulo) {
    this.reparto.mover(i, x, y, dir, paso, moviendo, gesto, angulo === null || angulo === undefined ? NaN : Math.PI / 2 - angulo);
    const silueta = this.reparto.actores[i]?.silueta;
    if (silueta) silueta.visible = !this.tunel && this._tapado(x, y);
  }

  /** ¿Hay un muro alto o una puerta cerrada entre (x, y) y la cámara? La malla deja ver y los muebles son bajos: esos no cuentan. */
  _tapado(x, y) {
    const { planta } = this;
    return [0.4, 0.8, 1.2, 1.6].some((d) => {
      const cx = Math.floor(x + d), cy = Math.floor(y + d);
      if (cx >= planta.ancho || cy >= planta.alto) return false;
      const i = cy * planta.ancho + cx;
      return planta.opaco[i] && !(planta.tipo[i] === MURO && this.muros.baja(cx, cy));
    });
  }

  empunar(i, nombre) { this.reparto.empunar(i, nombre); }

  /** Cama donde está acostado: altura extra del segundo piso de la litera. */
  subir(i, alto) { const a = this.reparto.actores[i]; if (a) a.alto = alto; }

  ocultar(i, si) { const a = this.reparto.actores[i]; if (a) a.oculto = si; }

  /** Campo de visión del guardia `i`, recortado por los muros. */
  vigia(i, x, y, angulo, alcance, estado, noche) {
    const malla = this._cono(i);
    const cerca = Math.abs(x - this.centro.x) + Math.abs(y - this.centro.z) < this.radio + alcance;
    malla.visible = cerca;
    if (!cerca) return;
    const pos = malla.geometry.attributes.position, tono = malla.geometry.attributes.tono;
    const [color, alfa] = (COLOR_CONO[estado] || COLOR_CONO.patrulla)[noche > 0.5 ? 1 : 0];
    const c = this.colores ??= {};
    c[color] ??= new Color(color).convertLinearToSRGB();
    const { r, g, b } = c[color];
    pos.setXYZ(0, x, 0, y);
    tono.setXYZW(0, r, g, b, alfa);
    for (let k = 0; k < RAYOS; k++) {
      const t = angulo - MEDIO_ANGULO + 2 * MEDIO_ANGULO * k / (RAYOS - 1);
      const dx = Math.cos(t), dy = Math.sin(t);
      const d = this.planta.rayo(this.planta.opaco, x, y, dx, dy, alcance);
      pos.setXYZ(k + 1, x + dx * d, 0, y + dy * d);
      tono.setXYZW(k + 1, r, g, b, alfa * (1 - 0.62 * d / alcance));
    }
    pos.needsUpdate = tono.needsUpdate = true;
  }

  // --- Luz ---

  /** `noche` y `tinte` de 0 a 1. `tunel`: se está bajo tierra. */
  luz(noche, tinte, tunel) {
    if (tunel && !this.tunel) this.capas[1].actualizar();
    this.tunel = tunel;
    this.superficie.visible = !tunel;
    this.subsuelo.visible = tunel;
    this.luces.poner(tunel ? 1 : noche, tunel ? 0 : tinte);
    this.uniformes.uLamparas.value = tunel ? 0 : 1;
    this.noche = tunel ? 1 : noche;
    if (tunel) this.fondo.set('#1c1210');
    else this.fondo.set('#8db35c').lerp(new Color('#1b2747'), noche);
    this.uniformes.uFocos.value.forEach((f) => f.set(0, 0, 0, 0));
  }

  foco(i, x, y, radio, fuerza, tono) {
    if (i >= FOCOS) return;
    this.uniformes.uFocos.value[i].set(x, y, radio, fuerza);
    this.uniformes.uFocoColor.value[i].set(tono);
  }

  /** Mancha del reflector `i`, con el haz que baja de (tx, ty). Radio 0: apagado. */
  reflector(i, x, y, radio, tx, ty) {
    const r = this.reflectores[i];
    if (!r) return;
    r.grupo.visible = r.haz.visible = radio > 0;
    if (radio <= 0) return;
    r.grupo.position.set(x, 0, y);
    r.grupo.scale.set(radio, 1, radio);
    const p = r.haz.geometry.attributes.position;
    p.setXYZ(0, tx + LENTE[0], LENTE[1], ty + LENTE[2]);
    for (let k = 0; k <= 24; k++) p.setXYZ(k + 1, x + Math.sin(k / 24 * 2 * Math.PI) * radio, 0.05, y + Math.cos(k / 24 * 2 * Math.PI) * radio);
    p.needsUpdate = true;
  }

  // --- Marcas y ayudas ---

  /** Modelo que flota en (x, alto, y). `nombre` vacío la quita. */
  marca(clave, nombre, x, y, alto) {
    let m = this.marcas[clave];
    if (!nombre || !this.modelos.tiene(nombre)) {
      if (m) m.visible = false;
      return;
    }
    if (!m) {
      m = this.marcas[clave] = new Mesh(undefined, this.materialMarca);
      this.encima.add(m);
    }
    if (m.nombre !== nombre) {
      m.nombre = nombre;
      m.geometry = this.reparto.geometria(nombre);
    }
    m.visible = true;
    m.position.set(x, alto || ALTO_MARCA, y);
  }

  destacar(x, y, si, t) {
    this.recuadro.visible = si;
    if (!si) return;
    this.recuadro.position.set(x + 0.5, 0.05, y + 0.5);
    this.recuadro.material.opacity = 0.75 + 0.22 * Math.sin(t * 5);
  }

  avance(x, y, parte) {
    this.barra.visible = parte >= 0;
    if (parte < 0) return;
    this.barra.position.set(x, 1.95, y);
    this.barra.quaternion.copy(this.camara.quaternion);
    this.avanceLleno.scale.x = Math.max(0.001, parte);
    this.avanceLleno.position.x = (parte - 1) / 2;
  }

  /** Flecha hacia la meta (x, y): encima si se ve; si no, junto al jugador y apuntando a (gx, gy). */
  guiar(si, x, y, alto, gx, gy, jx, jy, t, arriba, derecha, abajo, izquierda) {
    this.flecha.visible = false;
    if (!si) return;
    const [px, py] = this.pantalla(x, 0, y);
    const rebote = Math.abs(Math.sin(t * 4)) * 0.14;
    if (px > izquierda && px < this.ancho - derecha && py > arriba + 30 && py < this.alto - abajo) {
      if (Math.abs(x - jx) + Math.abs(y - jy) < 1.6) return;
      this.flecha.visible = true;
      this.flecha.position.set(x, alto + 0.45 + rebote, y);
      this.flecha.rotation.set(0, Math.PI / 4, -Math.PI / 2, 'YXZ');
      return;
    }
    const dx = gx - jx, dy = gy - jy, d = Math.hypot(dx, dy);
    if (d < 0.35) return;
    this.flecha.visible = true;
    this.flecha.position.set(jx + dx / d * (1.35 - rebote), 0.35, jy + dy / d * (1.35 - rebote));
    this.flecha.rotation.set(0, Math.atan2(-dy, dx), 0, 'YXZ');
  }

  // --- Cámara ---

  /** Medidas en píxeles CSS. */
  redimensionar(ancho, alto) {
    this.ancho = ancho;
    this.alto = alto;
    const vertical = alto >= ancho;
    this.unidad = (vertical ? ancho / CASILLAS_VERTICAL : alto / CASILLAS_HORIZONTAL) * this.zoom;
    this.altura = vertical ? ALTURA_VERTICAL : ALTURA_HORIZONTAL;
    const mx = ancho / this.unidad / 2, my = alto / this.unidad / 2;
    Object.assign(this.camara, { left: -mx, right: mx, top: my, bottom: -my });
    this.camara.updateProjectionMatrix();
    this.radio = (mx + my / SENO) * Math.SQRT2 + 3;     // casillas (en |x| + |y|) que alcanzan a verse
    this._aplicarCalidad();
    this.lista = false;
  }

  _aplicarCalidad() {
    const { puntos, sombra } = CALIDADES[this.calidad];
    this.dibujo.setPixelRatio(Math.min(window.devicePixelRatio || 1, puntos));
    this.dibujo.setSize(this.ancho, this.alto, false);
    this.reparto.raya.value = 2.2 * this.dibujo.getPixelRatio();
    const { sol } = this.luces;
    sol.castShadow = sombra > 0;
    if (sombra && sol.shadow.mapSize.x !== sombra) {
      sol.shadow.mapSize.set(sombra, sombra);
      sol.shadow.map?.dispose();
      sol.shadow.map = null;
    }
  }

  /** Si el teléfono no alcanza, baja la nitidez y después las sombras. */
  _medir(ms) {
    if (ms > 250) return;           // pausa o cambio de pestaña
    this.tiempos += ms;
    if (++this.medidos < CUADROS_MEDIDOS) return;
    const media = this.tiempos / this.medidos;
    this.tiempos = this.medidos = 0;
    if (media > LENTO && this.calidad < CALIDADES.length - 1) {
      this.calidad++;
      this._aplicarCalidad();
    }
  }

  soltarCamara() { this.lista = false; }

  seguir(x, y, dt) {
    // El punto del piso que queda en el centro: corrido para que el jugador quede a `altura` de la pantalla.
    const corre = (this.altura - 0.5) * this.alto / this.unidad / SENO * Math.SQRT1_2;
    const mx = x - corre, mz = y - corre;
    const { centro } = this;
    if (!this.lista || Math.abs(mx - centro.x) + Math.abs(mz - centro.z) > SALTO) {
      this.muros.actualizar(x, y, 0, true);
      centro.set(mx, 0, mz);
      this.lista = true;
    } else {
      const parte = 1 - Math.exp(-RAPIDEZ_CAMARA * dt);
      centro.x += (mx - centro.x) * parte;
      centro.z += (mz - centro.z) * parte;
    }
    this.camara.position.copy(HACIA_CAMARA).multiplyScalar(60).add(centro);
    this.camara.lookAt(centro);
    this.camara.updateMatrixWorld();
    this.muros.actualizar(x, y, dt, false);
    this.capas[0].mostrarFantasmas(this.muros.cambiando);
  }

  /** Punto del mundo → píxel CSS. */
  pantalla(x, y, z) {
    const dx = x - this.centro.x, dz = z - this.centro.z;
    return [this.ancho / 2 + (dx - dz) * Math.SQRT1_2 * this.unidad,
      this.alto / 2 + ((dx + dz) * Math.SQRT1_2 * SENO - y * COSENO) * this.unidad];
  }

  /** Distancia en casillas entre un toque (píxeles CSS) y lo que hay en (x, y): cuenta desde el piso hasta la altura de un mueble. */
  lejos(x, y, px, py) {
    const [ax, ay] = this.pantalla(x, 0, y);
    const alto = this.pantalla(x, 0.9, y)[1];
    return Math.hypot(px - ax, py - Math.max(alto, Math.min(ay, py))) / this.unidad;
  }

  // --- Personalizar ---

  /** Pone el rostro (el texto de `describir`) en el busto; vacío, lo guarda. */
  posar(rostro) {
    if (rostro) this._espejo().posar(rostro);
    else this.espejo?.vaciar();
  }

  _espejo() { return this.espejo ??= new Espejo(this.dibujo, this.modelos, this.cuerpos); }

  /** Lienzo cuadrado y sin fondo con el busto de un personaje. Borra lo que se ve: después hay que volver a dibujar el juego. */
  retrato(cuerpo, rostro) { return this._espejo().retrato(cuerpo, rostro, this); }

  /** Dibuja el busto en vez del juego, centrado en ese recuadro de la pantalla. */
  dibujarBusto(dt, giro, x, y, ancho, alto) { this.espejo.dibujar(dt, giro, x, y, ancho, alto, this); }

  // --- Cuadro ---

  _encuadrarSombra() {
    const { sol } = this.luces;
    const medio = Math.max(this.ancho, this.alto / SENO) / this.unidad / 2 + 2;
    const cam = sol.shadow.camera;
    if (cam.right !== medio) {
      cam.left = cam.bottom = -medio;
      cam.right = cam.top = medio;
      cam.updateProjectionMatrix();
    }
    // Se mueve por pasos enteros de la sombra para que los bordes no tiemblen al caminar.
    const paso = medio * 2 / Math.max(1, sol.shadow.mapSize.x) * 8;
    sol.target.position.set(Math.round(this.centro.x / paso) * paso, 0, Math.round(this.centro.z / paso) * paso);
    sol.position.copy(HACIA_SOL).multiplyScalar(40).add(sol.target.position);
    sol.target.updateMatrixWorld();
  }

  dibujar(dt, ms) {
    this.reloj++;
    this.capas[this.tunel ? 1 : 0].actualizar(3);
    this.reparto.animar(dt, this.centro.x, this.centro.z, this.radio);
    if (this.saltar && this.reloj % this.saltar) return;
    if (dt > 0) this._medir(ms);
    this._encuadrarSombra();
    this.dibujo.clear();
    this.dibujo.render(this.escena, this.camara);
    this.dibujo.clearDepth();
    this.dibujo.render(this.encima, this.camara);
  }
}
