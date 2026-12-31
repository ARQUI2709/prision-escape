// Bustos con su propia luz: el de «Personalizar», frente al muro donde toman la foto de reseña, y los retratos de los paneles.
import {
  CanvasTexture, Color, Mesh, MeshBasicMaterial, OrthographicCamera, PlaneGeometry, Scene, SRGBColorSpace, Vector3,
} from '../motor/three.min.js';
import { Reparto } from './actores.js';
import { crearLuces, crearMaterial, crearUniformes, HACIA_CAMARA } from './material.js';

const CUERPO = 'preso-juego';
const CENTRO = 1.23;                    // altura del centro de la cara, en casillas
const ANCHO_BUSTO = 0.92, ALTO_BUSTO = 0.86;        // lo que debe caber alrededor de ese centro
const DE_FRENTE = Math.PI / 4;          // giro con el que mira a la cámara
const INCLINACION = 0.13;               // la cámara queda un poco por encima
const MURO = { ancho: 9, alto: 4.5, puntos: 228, fondo: '#b9cbc6', raya: '#8fa5a1', numero: '#7b9490' };
const RETRATO = { puntos: 256, centro: 1.27, ancho: 0.88, giro: 0.32 };
const RETRATOS_GUARDADOS = 40;
const TALLA = 170, ALTURA_TALLA = 1.38; // a qué altura del muro va el 170

export class Espejo {
  constructor(dibujo, modelos, cuerpos) {
    this.dibujo = dibujo;
    this.uniformes = crearUniformes();
    this.escena = new Scene();
    this.escena.background = new Color(MURO.fondo);
    crearLuces(this.escena, this.uniformes);
    const vestir = (opciones) => crearMaterial(this.uniformes, { realce: 0.12, ...opciones });
    this.reparto = new Reparto(this.escena, modelos, vestir({}), cuerpos, vestir);
    this.camara = new OrthographicCamera(-1, 1, 1, -1, 0.1, 30);
    const lado = new Vector3(HACIA_CAMARA.x, 0, HACIA_CAMARA.z).normalize();
    this.camara.position.copy(lado).multiplyScalar(6).setY(CENTRO + 6 * Math.tan(INCLINACION));
    this.camara.lookAt(0, CENTRO, 0);
    this._crearMuro(lado);
    this.retratos = new Map();
  }

  /** Con regla de estatura. */
  _crearMuro(lado) {
    const { ancho, alto, puntos, fondo, raya, numero } = MURO;
    const lienzo = document.createElement('canvas');
    lienzo.width = ancho * puntos;
    lienzo.height = alto * puntos;
    const c = lienzo.getContext('2d');
    c.fillStyle = fondo;
    c.fillRect(0, 0, lienzo.width, lienzo.height);
    c.font = `700 ${puntos * 0.045}px sans-serif`;
    c.textAlign = 'center';
    for (let cm = TALLA - 200; cm < TALLA + 200; cm += 5) {
      const y = lienzo.height / 2 - ((cm - TALLA) / 100 + ALTURA_TALLA - CENTRO) * puntos;
      const larga = cm % 10 === 0;
      c.fillStyle = raya;
      c.fillRect(0, y, lienzo.width, puntos * (larga ? 0.012 : 0.005));
      c.fillStyle = numero;
      if (larga) for (const x of [-0.39, 0.39]) c.fillText(cm, lienzo.width / 2 + x * puntos, y - puntos * 0.012);
    }
    const mapa = new CanvasTexture(lienzo);
    mapa.colorSpace = SRGBColorSpace;
    const muro = this.muro = new Mesh(new PlaneGeometry(ancho, alto), new MeshBasicMaterial({ map: mapa }));
    muro.position.copy(lado).multiplyScalar(-2).setY(CENTRO - 2 * Math.tan(INCLINACION));
    muro.quaternion.copy(this.camara.quaternion);
    this.escena.add(muro);
  }

  posar(rostro) { this.reparto.crear(0, CUERPO, '', rostro); }

  /** `giro` en radianes. El busto se centra en el recuadro (x, y, ancho, alto) de una pantalla de `total` píxeles CSS. */
  dibujar(dt, giro, x, y, ancho, alto, total) {
    this.reparto.mover(0, 0, 0, 0, 0, false, 'quieto', DE_FRENTE + giro);
    this.reparto.animar(dt, 0, 0, 9);
    const unidad = Math.max(1, Math.min(ancho / ANCHO_BUSTO, alto / ALTO_BUSTO));
    const cx = x + ancho / 2, cy = y + alto / 2;
    Object.assign(this.camara, {
      left: -cx / unidad, right: (total.ancho - cx) / unidad, top: cy / unidad, bottom: (cy - total.alto) / unidad,
    });
    this.camara.updateProjectionMatrix();
    this.dibujo.clear();
    this.dibujo.render(this.escena, this.camara);
  }

  /** Limpia el lienzo: si no hay partida, nadie más vuelve a pintarlo. */
  vaciar() {
    this.reparto.vaciar();
    this.dibujo.clear();
  }

  /** Lienzo con el retrato de un personaje, sin fondo. Usa el lienzo del juego un instante: hay que volver a dibujarlo después. */
  retrato(cuerpo, rostro, total) {
    const clave = `${cuerpo} ${rostro}`;
    if (!this.retratos.has(clave)) {
      if (this.retratos.size >= RETRATOS_GUARDADOS) this.retratos.delete(this.retratos.keys().next().value);
      this.retratos.set(clave, this._retratar(cuerpo, rostro, total));
    }
    return this.retratos.get(clave);
  }

  _retratar(cuerpo, rostro, total) {
    const { puntos, centro, ancho, giro } = RETRATO, { dibujo, reparto, camara, escena } = this;
    const visible = reparto.actores[0]?.cuerpo;
    if (visible) visible.visible = false;
    reparto.crear(1, cuerpo, '', rostro);
    reparto.mover(1, 0, 0, 0, 0, false, 'quieto', DE_FRENTE + giro);
    reparto.actores[1].reloj = 0;
    reparto.animar(0, 0, 0, 9);
    if (visible) visible.visible = false;
    const medio = ancho / 2, sube = centro - CENTRO;
    Object.assign(camara, { left: -medio, right: medio, top: medio + sube, bottom: sube - medio });
    camara.updateProjectionMatrix();
    const lado = puntos / dibujo.getPixelRatio(), fondo = escena.background;
    const lienzo = document.createElement('canvas');
    lienzo.width = lienzo.height = puntos;
    const c = lienzo.getContext('2d', { willReadFrequently: true });
    this.muro.visible = false;
    dibujo.setViewport(0, 0, lado, lado);
    dibujo.setScissor(0, 0, lado, lado);
    dibujo.setScissorTest(true);
    // El lienzo del juego no tiene transparencia: se saca de comparar el mismo busto sobre negro y sobre blanco.
    const [negro, blanco] = ['#000000', '#ffffff'].map((color) => {
      escena.background = new Color(color);
      dibujo.clear();
      dibujo.render(escena, camara);
      c.drawImage(dibujo.domElement, 0, dibujo.domElement.height - puntos, puntos, puntos, 0, 0, puntos, puntos);
      return c.getImageData(0, 0, puntos, puntos);
    });
    for (let i = 0; i < negro.data.length; i += 4) {
      const cubre = 255 - (blanco.data[i + 1] - negro.data[i + 1]);
      for (let k = 0; k < 3; k++) negro.data[i + k] = cubre > 0 ? Math.min(255, negro.data[i + k] * 255 / cubre) : 0;
      negro.data[i + 3] = cubre;
    }
    c.putImageData(negro, 0, 0);
    escena.background = fondo;
    this.muro.visible = true;
    reparto.quitar(reparto.actores[1]);
    reparto.actores[1] = undefined;
    dibujo.setScissorTest(false);
    dibujo.setViewport(0, 0, total.ancho, total.alto);
    dibujo.clear();
    return lienzo;
  }
}
