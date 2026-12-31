// Salas en línea: envuelve PeerJS (WebRTC) y lo entrega todo por una cola de textos.
// Lo importa juego/ui/red.py cuando alguien acepta jugar en línea; PeerJS se carga con la primera sala.
//
// Python solo ve globalThis.red. Un error de JavaScript lo atraviesa y deja inservible a MicroPython:
// por eso cada función va envuelta en `aPrueba` y los fallos llegan como sucesos.
//
// Cada conexión lleva dos canales sobre el mismo enlace:
//   seguro   el de PeerJS, con orden y reenvío: saludos, pedidos y fotos completas.
//   rápido   sin orden ni reenvío: mandos y fotos ligeras. En un solo canal, un paquete perdido frena todo
//            lo que viene detrás hasta que se reenvía (0.4 s o más); aquí la foto siguiente llega a los 83 ms
//            y reemplaza a la perdida. PeerJS no sabe pedir maxRetransmits: 0, así que se abre aparte.
//
// leer() devuelve '' o un texto: 'm<conexión> <mensaje>' o 's<conexión> <suceso> <dato>'. Sucesos:
//   abierta           la sala ya se puede buscar
//   entro             conexión lista en los dos sentidos (para un invitado, la 1 es el anfitrión)
//   salio <motivo>    'corte' si se perdió; otra palabra si se despidió o lo sacaron
//   falla <motivo>    la sesión terminó: navegador, carga, servicio, ocupado, no_existe, sin_camino
//   senal si|no       el anfitrión recuperó o perdió el servicio de encuentro (los que ya entraron siguen)

const PREFIJO = 'fuga-patio-4-';
const ADIOS = '!adios';
const LOCALES = ['localhost', '127.0.0.1', '[::1]'];
const CLAVE_FICHA = 'fuga-patio-4-ficha';

const MAXIMO_CONEXIONES = 8;            // 3 invitados y unos cuantos que apenas llegan
const TAMANO_MAXIMO = 60000;            // bytes; todos los navegadores aceptan 64 KB por mensaje
const TAMANO_DE_INVITADO = 2000;        // caracteres: mandos y pedidos son cortos
const TAMANO_RAPIDO = 8000;             // más grande que esto va por el canal seguro
const MENSAJES_POR_SEGUNDO = 80;
const LETRAS_POR_SEGUNDO = { anfitrion: 32000, invitado: 300000 };
const NUMERO_ENORME = /\d{40}/;         // leerlo le toma a Python un tiempo que crece con el cuadrado del largo
const RAPIDOS_EN_COLA = 3;              // si nadie lee, solo sirven los últimos
const COLA_MAXIMA = 400;
const ATASCO_RAPIDO = 16000;            // bytes sin salir: mandar más solo agregaría retraso
const ATASCO_SEGURO = 500000;

const ESPERA_SERVICIO = 12000;
const ESPERA_ENLACE = 15000;
const ESPERA_ADIOS = 300;               // para que la despedida alcance a salir
const REINTENTOS = [500, 1000, 2000, 4000, 8000];
const OCULTO_LARGO = 5000;              // tras este tiempo en segundo plano, el teléfono pudo cortar el servicio

let sesion = null;                      // una a la vez
let cola = [];
let version = '';
let ficha = '';

// --- Cola ---

function anunciar(suceso, id = 0, dato = '') {
  cola.push({ id, texto: `s${id} ${suceso} ${dato}` });
}

function encolar(conexion, texto, rapido) {
  const { id } = conexion;
  if (rapido) {
    const viejos = cola.filter((m) => m.rapido && m.id === id);
    if (viejos.length >= RAPIDOS_EN_COLA) cola.splice(cola.indexOf(viejos[0]), 1);
  } else if (cola.length >= COLA_MAXIMA) {
    return;
  }
  cola.push({ id, rapido, texto: `m${id} ${texto}` });
}

// --- Conexiones ---

function adoptar(s, enlace) {
  const c = { id: s.siguiente, enlace, rapido: null, abierta: false, despedida: false, desde: 0, mensajes: 0, letras: 0, plazo: 0 };
  s.siguiente += 1;
  s.conexiones.set(c.id, c);
  c.plazo = setTimeout(() => soltar(s, c, 'corte'), ESPERA_ENLACE);
  enlace.on('open', () => {
    if (c.abierta || !vigente(s, c)) return;
    c.abierta = true;
    clearTimeout(c.plazo);
    anunciar('entro', c.id);
  });
  enlace.on('data', (texto) => recibir(s, c, texto, false));
  enlace.on('close', () => soltar(s, c, 'corte'));
  enlace.on('error', () => soltar(s, c, 'corte'));
  abrirRapido(s, c);
  return c;
}

function abrirRapido(s, c) {
  try {
    // `negotiated`: los dos lados lo crean igual y no se avisa al otro, así PeerJS no lo confunde con el suyo.
    c.rapido = c.enlace.peerConnection.createDataChannel('rapido', { negotiated: true, id: 100, ordered: false, maxRetransmits: 0 });
    c.rapido.onmessage = (evento) => recibir(s, c, evento.data, true);
  } catch (error) {
    console.warn('Sin canal rápido, todo irá por el seguro:', error);
  }
}

function vigente(s, c) {
  return s === sesion && s.conexiones.get(c.id) === c;
}

function soltar(s, c, motivo) {
  if (!s.conexiones.delete(c.id)) return;
  clearTimeout(c.plazo);
  try { c.enlace.close(); } catch (error) { console.warn(error); }
  if (s !== sesion) return;
  if (c.abierta) anunciar('salio', c.id, motivo);
  if (s.rol === 'invitado') {
    if (c.abierta) terminar(motivo);
    else fallar(s, 'sin_camino');
  }
}

function recibir(s, c, texto, rapido) {
  if (!vigente(s, c) || c.despedida || typeof texto !== 'string') return;
  if (texto.startsWith(ADIOS)) {
    const motivo = texto.slice(ADIOS.length + 1);
    soltar(s, c, /^[a-z_]{1,12}$/.test(motivo) ? motivo : 'adios');
    return;
  }
  const maximo = s.rol === 'anfitrion' ? TAMANO_DE_INVITADO : TAMANO_MAXIMO;
  if (texto.length > maximo || seExcede(s, c, texto.length) || NUMERO_ENORME.test(texto)) return;
  encolar(c, texto, rapido);
}

function seExcede(s, c, largo) {
  const ahora = performance.now();
  if (ahora - c.desde >= 1000) Object.assign(c, { desde: ahora, mensajes: 0, letras: 0 });
  c.mensajes += 1;
  c.letras += largo;
  return c.mensajes > MENSAJES_POR_SEGUNDO || c.letras > LETRAS_POR_SEGUNDO[s.rol];
}

function pesaDemasiado(texto) {
  if (texto.length * 3 <= TAMANO_MAXIMO) return false;
  return new TextEncoder().encode(texto).length > TAMANO_MAXIMO;
}

function mandar(c, texto, rapido) {
  if (!c.abierta || c.despedida) return false;
  if (rapido && c.rapido?.readyState === 'open' && texto.length <= TAMANO_RAPIDO) {
    if (c.rapido.bufferedAmount > ATASCO_RAPIDO) return false;
    c.rapido.send(texto);
    return true;
  }
  const canal = c.enlace.dataChannel;
  if (!canal || canal.bufferedAmount > (rapido ? ATASCO_RAPIDO : ATASCO_SEGURO)) return false;
  c.enlace.send(texto);
  return true;
}

function despedir(c, motivo) {
  try { if (c.abierta) c.enlace.send(`${ADIOS} ${motivo}`); } catch (error) { console.warn(error); }
  c.despedida = true;
}

// --- Sesión ---

const cargar = {
  async peer() {
    if (!globalThis.Peer) await import('../motor/peerjs.min.js');
  },
  async version() {
    // VERSION_JUEGO la puede dejar la cáscara: es la que está corriendo. La del archivo puede ser más nueva.
    version ||= String(globalThis.VERSION_JUEGO
      ?? (await (await fetch(new URL('../archivos.json', import.meta.url))).json()).version);
  },
};

function opcionesDePeer() {
  const puerto = new URLSearchParams(location.search).get('peer');
  if (puerto && LOCALES.includes(location.hostname)) {
    return { host: location.hostname, port: Number(puerto), path: '/', secure: false, config: { iceServers: [] } };
  }
  // PeerJS trae de fábrica un STUN de Google: se quedan solo sus propios servidores.
  const propios = globalThis.peerjs.util.defaultConfig.iceServers
    .filter(({ urls }) => [urls].flat().every((url) => /^(stun|turns?):[\w-]+\.turn\.peerjs\.com:\d+$/.test(url)));
  return { config: { iceServers: propios } };
}

function abrirSesion(rol, codigo) {
  if (!/^[A-Z]{4}$/.test(codigo)) return false;
  terminar('corte');      // quien vuelve a llamar no se está yendo: el anfitrión le guarda el puesto
  cola = [];
  const s = { rol, codigo, peer: null, conexiones: new Map(), siguiente: 1, lista: false, plazo: 0, vez: 0 };
  sesion = s;
  conectar(s).catch((error) => { console.warn('No se pudo abrir la sesión:', error); fallar(s, 'carga'); });
  return true;
}

async function conectar(s) {
  if (typeof RTCPeerConnection !== 'function') { fallar(s, 'navegador'); return; }
  await Promise.all([cargar.peer(), cargar.version()]);
  if (s !== sesion) return;
  const id = PREFIJO + (s.rol === 'anfitrion' ? s.codigo : `invitado-${alAzar()}`);
  const peer = new globalThis.Peer(id, { debug: 0, ...opcionesDePeer() });
  s.peer = peer;
  s.plazo = setTimeout(() => fallar(s, 'servicio'), ESPERA_SERVICIO);
  peer.on('open', () => alAbrir(s));
  peer.on('call', (llamada) => llamada.close());
  peer.on('connection', (enlace) => alLlegar(s, enlace));
  peer.on('disconnected', () => alPerderServicio(s));
  peer.on('error', (error) => alFallarPeer(s, error.type));
}

function alAbrir(s) {
  if (s !== sesion) return;
  clearTimeout(s.plazo);
  s.vez = 0;
  if (s.lista) { anunciar('senal', 0, 'si'); return; }
  s.lista = true;
  if (s.rol === 'anfitrion') anunciar('abierta', 0, s.codigo);
  else adoptar(s, s.peer.connect(PREFIJO + s.codigo, { serialization: 'raw', reliable: true, label: 'seguro' }));
}

function alLlegar(s, enlace) {
  const sirve = s === sesion && s.rol === 'anfitrion' && s.conexiones.size < MAXIMO_CONEXIONES
    && enlace.serialization === 'raw' && enlace.reliable;
  if (sirve) adoptar(s, enlace);
  else enlace.close();
}

function alFallarPeer(s, tipo) {
  if (s !== sesion) return;
  if (tipo === 'browser-incompatible') fallar(s, 'navegador');
  else if (tipo === 'unavailable-id' && !s.lista) fallar(s, 'ocupado');
  else if (tipo === 'peer-unavailable' && s.rol === 'invitado' && !estaUnida(s)) fallar(s, 'no_existe');
  else if (!s.lista) fallar(s, 'servicio');
}

// El anfitrión vuelve a registrarse para que alguien pueda entrar tarde o regresar. Al invitado ya no le hace falta.
function alPerderServicio(s) {
  if (s !== sesion) return;
  if (!s.lista) { fallar(s, 'servicio'); return; }
  if (s.rol !== 'anfitrion') return;
  if (s.vez === 0) anunciar('senal', 0, 'no');
  clearTimeout(s.plazo);
  s.plazo = setTimeout(() => volverAlServicio(s), REINTENTOS[Math.min(s.vez, REINTENTOS.length - 1)]);
  s.vez += 1;
}

function volverAlServicio(s) {
  if (s !== sesion || !s.peer.disconnected || s.peer.destroyed) return;
  try { s.peer.reconnect(); } catch (error) { console.warn(error); }
  // Si el servicio aún nos creía conectados, no manda la confirmación: basta con que no se caiga.
  clearTimeout(s.plazo);
  s.plazo = setTimeout(() => { if (!s.peer.disconnected && s.vez) alAbrir(s); }, 3000);
}

function fallar(s, motivo) {
  if (s !== sesion) return;
  terminar('corte');
  anunciar('falla', 0, motivo);
}

function terminar(motivo) {
  const s = sesion;
  if (!s) return;
  sesion = null;
  clearTimeout(s.plazo);
  for (const c of s.conexiones.values()) { clearTimeout(c.plazo); despedir(c, motivo); }
  if (!s.peer) return;
  s.peer.disconnect();        // que nadie más la encuentre
  setTimeout(() => s.peer.destroy(), s.conexiones.size ? ESPERA_ADIOS : 0);
}

function estaUnida(s) {
  return [...s.conexiones.values()].some((c) => c.abierta);
}

function alAzar() {
  return Array.from(crypto.getRandomValues(new Uint8Array(12)), (n) => n.toString(16).padStart(2, '0')).join('');
}

// --- Compartir ---

function copiar(texto) {
  const caja = document.createElement('textarea');
  caja.value = texto;
  caja.style.cssText = 'position:fixed;top:0;opacity:0;font-size:16px;-webkit-user-select:text;user-select:text';
  document.body.append(caja);
  caja.select();
  const copio = document.execCommand('copy');
  caja.remove();
  if (!copio) navigator.clipboard?.writeText(texto).catch(() => {});
  return copio;
}

// --- Lo que ve Python ---

function aPrueba(funcion, siFalla) {
  return (...datos) => {
    try {
      return funcion(...datos);
    } catch (error) {
      console.warn('red:', error);
      return siFalla;
    }
  };
}

globalThis.red = {
  abrir: aPrueba((codigo) => abrirSesion('anfitrion', codigo), false),
  unirse: aPrueba((codigo) => abrirSesion('invitado', codigo), false),
  // conexion 0 = todas. `rapido`: puede perderse. Devuelve si salió hacia alguien.
  enviar: aPrueba((conexion, texto, rapido) => {
    if (!sesion || typeof texto !== 'string') return false;
    if (pesaDemasiado(texto)) { console.warn(`red: mensaje de ${texto.length} letras, no cabe`); return false; }
    const destinos = [...sesion.conexiones.values()].filter((c) => conexion === 0 || c.id === conexion);
    return destinos.map((c) => aPrueba(mandar, false)(c, texto, rapido === true)).includes(true);
  }, false),
  leer: aPrueba(() => cola.shift()?.texto ?? '', ''),
  sacar: aPrueba((conexion, motivo) => {
    const s = sesion;
    const c = s?.conexiones.get(conexion);
    if (!c) return false;
    despedir(c, motivo);
    setTimeout(() => soltar(s, c, motivo), ESPERA_ADIOS);
    return true;
  }, false),
  cerrar: aPrueba((motivo) => { terminar(motivo); cola = []; return true; }, false),
  estado: aPrueba(() => {
    if (!sesion) return 'cerrada';
    if (sesion.rol === 'anfitrion') return sesion.lista ? 'abierta' : 'abriendo';
    return estaUnida(sesion) ? 'unida' : 'uniendo';
  }, 'cerrada'),
  // La de archivos.json. Vacía hasta que se abre o se une a una sala.
  version: aPrueba(() => version, ''),
  // 24 cifras hexadecimales nuevas cada vez.
  azar: aPrueba(alAzar, ''),
  // Identifica a este teléfono ante el anfitrión para devolverle su puesto. Dura lo que dure la pestaña.
  ficha: aPrueba(() => {
    if (!ficha) {
      const guardada = aPrueba(() => sessionStorage.getItem(CLAVE_FICHA), null)();
      ficha = /^[0-9a-f]{24}$/.test(guardada) ? guardada : alAzar();
      aPrueba(() => sessionStorage.setItem(CLAVE_FICHA, ficha))();
    }
    return ficha;
  }, ''),
  // 'menu' si se abrió el menú de compartir del teléfono, 'copia' si quedó copiado, '' si no se pudo.
  compartir: aPrueba((texto, enlace) => {
    if (!navigator.share) return copiar(`${texto} ${enlace}`) ? 'copia' : '';
    navigator.share({ text: texto, url: enlace }).catch(() => {});
    return 'menu';
  }, ''),
  copiar: aPrueba((texto) => (copiar(texto) ? 'copia' : ''), ''),
};

// Al cerrar la pestaña o la app se avisa a los demás, para que no esperen a alguien que no vuelve.
addEventListener('pagehide', aPrueba(() => terminar('adios')));

let ocultaDesde = 0;
document.addEventListener('visibilitychange', aPrueba(() => {
  if (document.hidden) { ocultaDesde = performance.now(); return; }
  const s = sesion;
  if (!s?.lista || s.rol !== 'anfitrion') return;
  // El teléfono corta el servicio al dormir la app (por ejemplo, mientras se manda el código) y a veces no avisa.
  if (performance.now() - ocultaDesde > OCULTO_LARGO && !s.peer.disconnected) s.peer.disconnect();
  volverAlServicio(s);
}));
addEventListener('online', aPrueba(() => { if (sesion?.lista && sesion.rol === 'anfitrion') volverAlServicio(sesion); }));
