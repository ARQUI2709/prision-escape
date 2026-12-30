// Prueba pwa/red.js con teléfonos de verdad: 4 páginas de Chromium unidas por WebRTC en esta máquina.
//   PEER_SERVIDOR=/ruta/a/node_modules/peer node herramientas/probar_sala.cjs
//
// Requiere Playwright y el servidor de señales de PeerJS, que no es dependencia del proyecto. Para tenerlo:
//   mkdir -p /tmp/peer && cd /tmp/peer && npm install peer
//   PEER_SERVIDOR=/tmp/peer/node_modules/peer node <proyecto>/herramientas/probar_sala.cjs
//
// No sale a internet. Termina con código 1 si algo falla. La lógica de la sala (juego/ui/red.py) se prueba en tests/test_red.py.
const http = require('http');
const fs = require('fs');
const path = require('path');

const RAIZ = path.join(__dirname, '..');
const LIMITE = 55000;
const TIPOS = { '.js': 'text/javascript', '.json': 'application/json', '.html': 'text/html' };
const PAGINA = '<!DOCTYPE html><meta charset="utf-8"><title>Prueba</title><body>';
const REDES = '--disable-features=WebRtcHideLocalIpsWithMdns';     // si no, Chromium esconde la IP local tras un nombre mDNS

if (!process.env.PEER_SERVIDOR) {
  console.error('Falta PEER_SERVIDOR: la carpeta del paquete `peer`. Cómo instalarlo está al comienzo de este archivo.');
  process.exit(1);
}
const { chromium } = require('playwright');
const { PeerServer } = require(path.resolve(process.env.PEER_SERVIDOR));

let pruebas = 0;
let fallas = 0;

function revisar(nombre, bien, detalle = '') {
  pruebas += 1;
  if (!bien) fallas += 1;
  console.log(`${bien ? '  bien ' : '  FALLA'} ${nombre}${detalle === '' ? '' : ` · ${detalle}`}`);
}

function servirArchivos() {
  const servidor = http.createServer((pedido, respuesta) => {
    const ruta = new URL(pedido.url, 'http://x').pathname;
    const archivo = path.join(RAIZ, path.normalize(ruta));
    if (ruta === '/') { respuesta.setHeader('Content-Type', 'text/html'); respuesta.end(PAGINA); return; }
    if (!fs.existsSync(archivo)) { respuesta.statusCode = 404; respuesta.end(); return; }
    respuesta.setHeader('Content-Type', TIPOS[path.extname(archivo)] ?? 'application/octet-stream');
    fs.createReadStream(archivo).pipe(respuesta);
  });
  return new Promise((listo) => servidor.listen(0, '127.0.0.1', () => listo(servidor)));
}

const servirSenales = () => new Promise((listo) => { PeerServer({ host: '127.0.0.1', port: 0 }, listo); });

// Corre en la página antes que nada: guarda las conexiones y sus canales, para poder cortarlas, y junta lo que entrega red.leer().
function prepararPagina() {
  window.enlaces = [];
  const Original = window.RTCPeerConnection;
  window.RTCPeerConnection = class extends Original {
    constructor(...datos) { super(...datos); this.canales = []; window.enlaces.push(this); }

    createDataChannel(...datos) {
      const canal = super.createDataChannel(...datos);
      this.canales.push(canal);
      return canal;
    }
  };
  window.recibido = [];
  window.vaciar = () => {
    for (let linea = red.leer(); linea; linea = red.leer()) window.recibido.push(linea);
    return window.recibido;
  };
  window.esperar = async (inicio, plazo = 12000) => {
    const desde = performance.now();
    while (performance.now() - desde < plazo) {
      const linea = window.vaciar().find((l) => l.startsWith(inicio));
      if (linea) return { linea, ms: Math.round(performance.now() - desde) };
      await new Promise((r) => setTimeout(r, 5));
    }
    throw new Error(`No llegó «${inicio}». Hay: ${window.recibido.slice(-5).map((l) => l.slice(0, 60)).join(' | ')}`);
  };
  window.olvidar = () => { window.vaciar(); window.recibido = []; };
}

async function abrirPagina(navegador, direccion, errores) {
  const pagina = await (await navegador.newContext()).newPage();
  pagina.on('pageerror', (error) => errores.push(error.message));
  await pagina.addInitScript(prepararPagina);
  await pagina.goto(direccion);
  await pagina.evaluate(() => import('/pwa/red.js').then(() => null));
  return pagina;
}

const esperar = (pagina, inicio) => pagina.evaluate((i) => window.esperar(i), inicio);
const hacer = (pagina, funcion, ...datos) => pagina.evaluate(([f, d]) => window.red[f](...d), [funcion, datos]);
async function medir(pagina, inicio, accion) {
  const antes = Date.now();
  await accion();
  await esperar(pagina, inicio);
  return `${Date.now() - antes} ms`;
}
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));

async function probarEntrada(ana, invitados) {
  console.log('Entrar');
  revisar('nada se conecta al cargar', await ana.evaluate(() => !window.Peer && red.estado() === 'cerrada' && red.version() === ''));
  revisar('código mal escrito no abre', !(await hacer(ana, 'abrir', 'x')) && !(await hacer(ana, 'unirse', null)));
  await hacer(ana, 'abrir', 'BCDF');
  revisar('sala abierta', true, `${(await esperar(ana, 's0 abierta BCDF')).ms} ms`);
  const [beto] = invitados;
  await hacer(beto, 'abrir', 'BCDF');
  await esperar(beto, 's0 falla ocupado');
  revisar('código ocupado se nota', await hacer(beto, 'estado') === 'cerrada');
  await beto.evaluate(() => window.olvidar());
  for (const [n, invitado] of invitados.entries()) {
    await hacer(invitado, 'unirse', 'BCDF');
    const { ms } = await esperar(invitado, 's1 entro');
    await esperar(ana, `s${n + 1} entro`);
    revisar(`entra el invitado ${n + 1}`, await hacer(invitado, 'estado') === 'unida', `${ms} ms`);
  }
}

async function probarMensajes(ana, invitados) {
  console.log('Mensajes');
  const [beto, caro] = invitados;
  await ana.evaluate(() => { for (let n = 0; n < 40; n += 1) red.enviar(0, `["seguro",${n},"ñandú 🦜"]`, false); });
  for (const [n, invitado] of invitados.entries()) {
    await esperar(invitado, 'm1 ["seguro",39');
    const numeros = await invitado.evaluate(() => window.recibido.filter((l) => l.includes('seguro')).map((l) => JSON.parse(l.slice(3))));
    revisar(`el invitado ${n + 1} recibe todo y en orden`, numeros.length === 40 && numeros.every((m, i) => m[1] === i && m[2] === 'ñandú 🦜'));
  }

  // Ida y vuelta por el canal rápido, al ritmo de los mandos.
  const vueltas = await Promise.all([beto.evaluate(async () => {
    const tiempos = [];
    for (let n = 0; n < 30; n += 1) {
      const antes = performance.now();
      red.enviar(1, `["ida",${n}]`, true);
      await window.esperar(`m1 ["vuelta",${n}]`, 500).then(() => tiempos.push(performance.now() - antes), () => {});
      await new Promise((r) => setTimeout(r, 25));
    }
    return tiempos.sort((a, b) => a - b);
  }), ana.evaluate(async () => {
    const hasta = performance.now() + 3000;
    let vistos = 0;
    while (performance.now() < hasta && vistos < 30) {
      for (let linea = red.leer(); linea; linea = red.leer()) {
        if (linea.startsWith('m1 ["ida"')) { red.enviar(1, linea.slice(3).replace('ida', 'vuelta'), true); vistos += 1; }
      }
      await new Promise((r) => setTimeout(r, 2));
    }
  })]);
  const tiempos = vueltas[0];
  revisar('canal rápido, ida y vuelta', tiempos.length >= 28, `mediana ${tiempos[tiempos.length >> 1]?.toFixed(1)} ms, ${tiempos.length} de 30`);
  revisar('el canal rápido no reintenta ni ordena', await beto.evaluate(() => {
    const canal = window.enlaces.at(-1).canales.find((c) => c.label === 'rapido');
    return canal.readyState === 'open' && canal.maxRetransmits === 0 && !canal.ordered;
  }));
  await dormir(1000);

  revisar('foto completa de 55 KB pasa', await hacer(ana, 'enviar', 1, `["c","${'x'.repeat(55000)}"]`, false)
    && (await esperar(beto, 'm1 ["c"')).linea.length > 55000);
  revisar('más de 60 KB no sale', !(await hacer(ana, 'enviar', 1, 'x'.repeat(60001), false)) && !(await hacer(ana, 'enviar', 1, 'ñ'.repeat(30001), false)));
  revisar('a quien no existe no se le manda', !(await hacer(ana, 'enviar', 99, 'hola', false)) && !(await hacer(ana, 'enviar', 1, 5, false)));

  await ana.evaluate(() => window.olvidar());
  await caro.evaluate(() => {
    red.enviar(1, `["largo","${'x'.repeat(2500)}"]`, false);
    red.enviar(1, `["cifras",${'9'.repeat(500)}]`, false);
    for (let n = 0; n < 500; n += 1) red.enviar(1, `["diluvio",${n}]`, false);
  });
  await dormir(500);
  const llego = await ana.evaluate(() => window.vaciar());
  revisar('el anfitrión descarta lo que se pasa', llego.length > 50 && llego.length <= 80 && !llego.some((l) => /largo|cifras/.test(l)), `pasaron ${llego.length} de 502`);
  await ana.evaluate(() => { for (let n = 0; n < 40; n += 1) red.enviar(1, `["f",${n}]`, true); });
  await dormir(300);
  const fotos = (await beto.evaluate(() => window.vaciar())).filter((l) => l.startsWith('m1 ["f"'));
  revisar('si nadie lee, quedan las últimas fotos', fotos.length > 0 && fotos.length <= 3, fotos.join(' '));
}

async function probarCaidas(ana, invitados) {
  console.log('Caídas');
  const [beto, caro, dani] = invitados;
  await ana.evaluate(() => window.olvidar());
  await caro.evaluate(() => window.olvidar());
  revisar('el anfitrión nota el corte', true, await medir(ana, 's2 salio corte',
    () => caro.evaluate(() => window.enlaces.forEach((enlace) => enlace.close()))));
  await hacer(caro, 'unirse', 'BCDF');
  const { ms } = await esperar(caro, 's1 entro');
  await esperar(ana, 's4 entro');
  await hacer(caro, 'enviar', 1, '["volvi"]', false);
  await esperar(ana, 'm4 ["volvi"]');
  revisar('el que se cayó vuelve', true, `${ms} ms`);

  revisar('cerrar la página se nota', true, await medir(ana, 's3 salio adios', () => dani.goto('about:blank')));
  await hacer(ana, 'sacar', 1, 'llena');
  await esperar(beto, 's1 salio llena');
  revisar('sacar a alguien le dice por qué', await hacer(beto, 'estado') === 'cerrada');
  revisar('se va el anfitrión', true, await medir(caro, 's1 salio fin', () => hacer(ana, 'cerrar', 'fin')));
  await hacer(beto, 'unirse', 'BCDF');
  const busqueda = await esperar(beto, 's0 falla no_existe');
  revisar('la sala cerrada ya no existe', await hacer(ana, 'estado') === 'cerrada', `${busqueda.ms} ms`);
}

// Fuera de pruebas: qué se le pide a PeerJS, sin llegar a conectarse.
async function probarConfiguracion(pagina) {
  console.log('Configuración pública');
  const { opciones, id } = await pagina.evaluate(async () => {
    await import('/motor/peerjs.min.js');
    // Al cargar, PeerJS ensaya una conexión con su configuración de fábrica, que nombra a Google.
    window.ensayos = window.enlaces.map((enlace) => [enlace.iceGatheringState, enlace.localDescription]);
    let datos;
    window.Peer = class { constructor(id, opciones) { datos = { id, opciones }; } on() {} destroy() {} };
    red.abrir('BCDF');
    while (!datos) await new Promise((r) => setTimeout(r, 10));
    red.cerrar('fin');
    return datos;
  });
  const servidores = opciones.config.iceServers.flatMap((s) => s.urls);
  revisar('solo servidores de PeerJS', servidores.length > 0 && servidores.every((url) => /\.turn\.peerjs\.com:/.test(url)), servidores.join(' '));
  revisar('el ensayo de PeerJS no llama a nadie', await pagina.evaluate(() => window.ensayos.every(([busca, oferta]) => busca === 'new' && !oferta)));
  revisar('?peer no sirve fuera de localhost', opciones.host === undefined && opciones.port === undefined);
  revisar('id con prefijo propio', id === 'fuga-patio-4-BCDF');
}

(async () => {
  const inicio = Date.now();
  const alarma = setTimeout(() => { console.error('FALLA: se pasó de tiempo'); process.exit(1); }, LIMITE);
  const [archivos, senales] = await Promise.all([servirArchivos(), servirSenales()]);
  const puerto = archivos.address().port;
  const direccion = `http://127.0.0.1:${puerto}/?peer=${senales.address().port}`;
  const navegador = await chromium.launch({ args: [REDES, '--host-resolver-rules=MAP juego.ejemplo 127.0.0.1'] });
  const errores = [];
  try {
    const [ana, ...invitados] = await Promise.all([1, 2, 3, 4].map(() => abrirPagina(navegador, direccion, errores)));
    await probarEntrada(ana, invitados);
    await probarMensajes(ana, invitados);
    await probarCaidas(ana, invitados);
    await probarConfiguracion(await abrirPagina(navegador, `http://juego.ejemplo:${puerto}/?peer=9`, errores));
    revisar('sin errores de JavaScript sueltos', errores.length === 0, errores.slice(0, 3).join(' | '));
  } catch (error) {
    revisar('la prueba llegó al final', false, error.message);
  } finally {
    await navegador.close();
  }
  clearTimeout(alarma);
  console.log(`Sala: ${pruebas - fallas}/${pruebas} revisiones superadas en ${((Date.now() - inicio) / 1000).toFixed(1)} s`);
  process.exit(fallas ? 1 : 0);
})();
