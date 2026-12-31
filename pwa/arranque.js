// Cáscara mínima: carga MicroPython, copia el juego y mueve el reloj de cuadros.
import { Cuerpos } from '../escena/cuerpos.js';
import { Escena } from '../escena/escena.js';
import { leerModelos } from '../escena/modelos.js';
import { loadMicroPython } from '../motor/micropython.js';

const $ = (id) => document.getElementById(id);
const raiz = new URL('../', import.meta.url);
const CUERPOS_DE_LA_PARTIDA = ['preso-juego', 'guardia-juego'];

function avance(parte, texto) {
  $('carga-avance').style.width = Math.round(parte * 100) + '%';
  if (texto) $('carga-texto').textContent = texto;
}

function mostrarError(texto, detalle) {
  console.error(texto, detalle);
  $('carga').hidden = false;
  $('carga-barra').hidden = true;
  $('carga-texto').textContent = texto;
  $('carga-boton').hidden = false;
  $('carga-boton').onclick = () => location.reload();
}

async function pedir(ruta, version) {
  const url = new URL(ruta, raiz);
  url.searchParams.set('v', version);
  const respuesta = await fetch(url);
  if (!respuesta.ok) throw new Error(`${ruta}: ${respuesta.status}`);
  return respuesta;
}

async function copiarJuego(mp, { version, python }) {
  let listos = 0;
  await Promise.all(python.map(async (ruta) => {
    const codigo = await (await pedir(ruta, version)).text();
    const partes = ruta.split('/').slice(0, -1);
    partes.reduce((base, parte) => {
      const carpeta = `${base}/${parte}`;
      if (!mp.FS.analyzePath(carpeta).exists) mp.FS.mkdir(carpeta);
      return carpeta;
    }, '');
    mp.FS.writeFile('/' + ruta, codigo);
    listos += 1;
    avance(0.25 + 0.6 * listos / python.length);
  }));
}

// Instalada en el iPhone, la página puede medir de menos justo lo que ocupa la barra de estado. La regla
// `.instalada` de estilo.css hace que iOS la agrande; mientras tanto, el juego ya usa el alto real de la pantalla.
const FALTANTE_MAXIMO = 70;
function ajustarAlto() {
  if (navigator.standalone !== true) return;
  const vertical = matchMedia('(orientation: portrait)').matches;
  // En iOS, screen no cambia al girar.
  const lados = [screen.width, screen.height].sort((a, b) => a - b);
  const [ancho, alto] = vertical ? lados : [lados[1], lados[0]];
  const falta = alto - innerHeight;
  const estilo = document.documentElement.style;
  if (innerWidth === ancho && falta > 0 && falta <= FALTANTE_MAXIMO) estilo.setProperty('--alto', alto + 'px');
  else estilo.removeProperty('--alto');
}

function prepararPantalla() {
  document.documentElement.classList.toggle('instalada', navigator.standalone === true);
  // anchor-name llegó a Safari con iOS 26, la versión que difumina bajo la barra de estado.
  const difumina = navigator.standalone === true && CSS.supports('anchor-name: --a');
  document.documentElement.classList.toggle('barra-difusa', difumina);
  ajustarAlto();
  addEventListener('resize', ajustarAlto);
}

function conectar(app) {
  // Se guardan los métodos una sola vez: pedirlos en cada cuadro crearía referencias nuevas.
  const cuadro = app.cuadro;
  const pausar = app.pausar;
  const redimensionar = app.redimensionar;
  let vivo = true;

  const fallar = (error) => {
    if (!vivo) return;
    vivo = false;
    mostrarError('El juego se trabó. Tu partida quedó guardada hasta hace unos segundos.', error);
  };
  const proteger = (accion) => () => {
    if (!vivo) return;
    try { accion(); } catch (error) { fallar(error); }
  };
  const bucle = (t) => {
    if (!vivo) return;
    try { cuadro(t); } catch (error) { fallar(error); return; }
    requestAnimationFrame(bucle);
  };

  const alCambiarTamano = proteger(() => { ajustarAlto(); redimensionar(); });
  // iOS informa el tamaño nuevo un poco después de girar.
  const alGirar = () => { alCambiarTamano(); setTimeout(alCambiarTamano, 120); setTimeout(alCambiarTamano, 450); };
  addEventListener('resize', alCambiarTamano);
  addEventListener('orientationchange', alGirar);
  const alOcultar = proteger(() => pausar());
  document.addEventListener('visibilitychange', () => { if (document.hidden) alOcultar(); });
  addEventListener('pagehide', alOcultar);
  requestAnimationFrame(bucle);
}

async function registrarServicio() {
  if (!('serviceWorker' in navigator)) return;
  const local = ['localhost', '127.0.0.1'].includes(location.hostname);
  if (local && !new URLSearchParams(location.search).has('sw')) return;
  try {
    const registro = await navigator.serviceWorker.register(new URL('sw.js', raiz), { updateViaCache: 'none' });
    const ofrecer = (nuevo) => {
      if (!navigator.serviceWorker.controller) return;
      const boton = $('actualizar');
      boton.hidden = false;
      boton.onclick = () => {
        boton.disabled = true;
        navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), { once: true });
        nuevo.postMessage('activar');
      };
    };
    if (registro.waiting) ofrecer(registro.waiting);
    registro.addEventListener('updatefound', () => {
      const nuevo = registro.installing;
      nuevo.addEventListener('statechange', () => { if (nuevo.state === 'installed') ofrecer(nuevo); });
    });
    // Una app instalada puede pasar días abierta: al volver, busca versión nueva.
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) registro.update().catch(() => {});
    });
  } catch (error) {
    console.warn('Sin modo sin conexión:', error);
  }
}

async function arrancar() {
  let paso = 'No se pudo descargar el juego. Revisa la conexión e intenta de nuevo.';
  try {
    avance(0.05);
    const lista = await (await fetch(new URL('archivos.json', raiz), { cache: 'no-cache' })).json();
    globalThis.VERSION_JUEGO = lista.version;       // la que está corriendo: en grupo todos deben tener la misma
    const modelos = pedir('recursos/modelos.bin', lista.version).then(leerModelos);
    const cuerpos = modelos.then(async ({ huesos }) => {
      const todos = new Cuerpos((ruta) => pedir(ruta, lista.version), huesos.map(({ nombre }) => nombre));
      await Promise.all(CUERPOS_DE_LA_PARTIDA.map((nombre) => todos.cargar(nombre)));
      return todos;
    });
    cuerpos.catch(() => {});        // si falla, se avisa más abajo, donde se espera
    const mp = await loadMicroPython({
      url: new URL(`motor/micropython.wasm?v=${lista.version}`, raiz).href,
      heapsize: 8 * 1024 * 1024,
      linebuffer: true,
      stdout: (linea) => console.log(linea),
    });
    avance(0.25, 'Repartiendo uniformes…');
    await copiarJuego(mp, lista);
    const [losModelos, losCuerpos] = await Promise.all([modelos, cuerpos]);
    globalThis.crearEscena = (lienzo) => new Escena(lienzo, losModelos, losCuerpos);
    avance(0.9, 'Tocando la campana…');
    paso = 'El juego no pudo arrancar.';
    mp.runPython("import sys\nsys.path.insert(0, '/')\nfrom juego.principal import Aplicacion\napp = Aplicacion()");
    conectar(mp.globals.get('app'));
    avance(1);
    $('carga').hidden = true;
    navigator.storage?.persist?.().catch(() => {});
    registrarServicio();
  } catch (error) {
    mostrarError(paso, error);
  }
}

prepararPantalla();
arrancar();
