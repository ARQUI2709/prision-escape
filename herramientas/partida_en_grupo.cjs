// Juega en grupo de verdad: 4 páginas del juego unidas por WebRTC en esta máquina, usando solo la pantalla.
//   PEER_SERVIDOR=/ruta/a/node_modules/peer node herramientas/partida_en_grupo.cjs [carpeta para capturas]
// Cómo conseguir el servidor de señales: ver el comienzo de probar_sala.cjs. No sale a internet.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

if (!process.env.PEER_SERVIDOR) { console.error('Falta PEER_SERVIDOR (ver probar_sala.cjs)'); process.exit(1); }
const { PeerServer } = require(path.resolve(process.env.PEER_SERVIDOR));

const carpeta = process.argv[2];
const PUERTO = 8200 + Math.floor(Math.random() * 90);
const PUERTO_PEER = PUERTO + 300;
const NOMBRES = ['Ana', 'Beto', 'Caro', 'Dago'];
const PANTALLAS = [{ width: 390, height: 844 }, { width: 844, height: 390 }, { width: 390, height: 844 }, { width: 844, height: 390 }];
const NUNCA = 1000000;          // sin tarjeta de video, dibujar en 3D es lo más lento: solo se dibuja para las fotos
let pruebas = 0;
let fallas = 0;

function revisar(nombre, bien, detalle = '') {
  pruebas += 1;
  if (!bien) fallas += 1;
  console.log(`${bien ? '  bien ' : '  FALLA'} ${nombre}${detalle === '' ? '' : ` · ${detalle}`}`);
}

const py = (pagina, codigo) => pagina.evaluate((c) => { mp.runPython(`salida = ${c}`); return mp.globals.get('salida'); }, codigo);
const orden = (pagina, codigo) => pagina.evaluate((c) => { mp.runPython(c); }, codigo);
const tocar = (pagina, accion) => pagina.locator(`[data-accion="${accion}"]`).last().click();
const hasta = (pagina, codigo, plazo = 9000) => pagina.waitForFunction(
  (c) => { mp.runPython(`salida = bool(${c})`); return mp.globals.get('salida') === true; }, codigo, { polling: 60, timeout: plazo })
  .then(() => true, () => false);
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));

// Los que eligió cada quien; Caro no ha hecho el suyo
const ROSTROS = [[4, 5, 5, 2, 4, 0, 1, 6, 4, 0, 3, 4, 1, 0], [1, 3, 3, 0, 3, 0, 0, 5, 0, 0, 0, 0, 0, 2], null, [2, 2, 4, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 5]];

async function abrir(navegador, n, errores, marca = '') {
  const contexto = await navegador.newContext({ viewport: PANTALLAS[n], deviceScaleFactor: carpeta ? 2 : 1, hasTouch: true });
  if (ROSTROS[n]) await contexto.addInitScript((texto) => localStorage.setItem('fuga-patio-4-rostro', texto), JSON.stringify(ROSTROS[n]));
  const pagina = await contexto.newPage();
  pagina.on('pageerror', (e) => errores.push(`${NOMBRES[n]}: ${e.message}`));
  pagina.on('console', (m) => { if (m.type() === 'error') errores.push(`${NOMBRES[n]}: ${m.text()} ${m.location().url}`); });
  await pagina.route('**/pwa/arranque.js', async (r) => {
    const texto = await (await r.fetch()).text();
    await r.fulfill({ contentType: 'text/javascript', body: texto.replace('conectar(mp.', 'window.mp = mp;\n    conectar(mp.') });
  });
  pagina.quien = NOMBRES[n];
  await pagina.goto(`http://localhost:${PUERTO}/?peer=${PUERTO_PEER}${marca}`);
  await pagina.waitForFunction(() => window.mp && document.getElementById('carga').hidden, null, { timeout: 20000 });
  await orden(pagina, `app.mundo.escena.saltar = ${NUNCA}`);
  return pagina;
}

let foto = 0;
async function capturar(paginas, nombre) {
  if (!carpeta) return;
  foto += 1;
  for (const [n, pagina] of paginas.entries()) {
    await orden(pagina, 'app.mundo.escena.saltar = 0');
    await dormir(350);
    await pagina.screenshot({ path: path.join(carpeta, `${String(foto).padStart(2, "0")}-${nombre}-${pagina.quien}.png`) });
    await orden(pagina, `app.mundo.escena.saltar = ${NUNCA}`);
  }
}

async function arrastrar(pagina, dx, dy, ms) {
  const { width, height } = pagina.viewportSize();
  const [x, y] = [width * 0.2, height * 0.7];
  await pagina.mouse.move(x, y);
  await pagina.mouse.down();
  await pagina.mouse.move(x + dx, y + dy, { steps: 3 });
  await dormir(ms);
  await pagina.mouse.up();
}

async function jugar(navegador, errores) {
  const ana = await abrir(navegador, 0, errores);
  console.log('Sala');
  await tocar(ana, 'sala:abrir');
  revisar('antes de conectar se avisa de PeerJS y la IP', /IP/.test(await ana.locator('#panel').innerText())
    && await ana.evaluate(() => !window.red && !window.Peer));
  await capturar([ana], 'aviso');
  await dormir(300);
  await tocar(ana, 'sala:aceptar');
  await ana.fill('#sala-nombre', 'Ana');
  await capturar([ana], 'elegir');
  await dormir(300);
  await tocar(ana, 'sala:crear');
  revisar('la sala abre', await hasta(ana, "app.linea.sala.estado == 'esperando'"));
  const codigo = await py(ana, 'app.linea.sala.codigo');

  const paginas = [ana];
  for (let n = 1; n < 4; n += 1) {
    const enlace = n === 1;                 // Beto abre el enlace compartido; los demás escriben el código
    const pagina = await abrir(navegador, n, errores, enlace ? `#sala=${codigo}` : '');
    if (!enlace) await tocar(pagina, 'sala:abrir');
    await dormir(300);
    await tocar(pagina, 'sala:aceptar');
    await pagina.fill('#sala-nombre', NOMBRES[n]);
    if (!enlace) await pagina.fill('#sala-codigo', codigo.toLowerCase());
    await tocar(pagina, 'sala:entrar');
    revisar(`${NOMBRES[n]} entra ${enlace ? 'con el enlace' : 'con el código'}`, await hasta(pagina, "app.linea.sala.estado == 'esperando'"));
    paginas.push(pagina);
  }
  await hasta(ana, 'len(app.linea.sala.jugadores) == 4');
  await capturar(paginas, 'espera');

  console.log('Partida');
  await tocar(ana, 'sala:empezar');
  for (const [n, pagina] of paginas.entries()) {
    const bien = await hasta(pagina, 'app.en_grupo and app.partida.estado == "jugando"');
    revisar(`${NOMBRES[n]} está en la celda`, bien && await py(pagina, 'app.partida.yo') === n && await py(pagina, 'len(app.partida.companeros)') === 3);
  }
  for (const pagina of paginas) if (await py(pagina, 'app.paneles.abierto') === 'dialogo') { await dormir(300); await tocar(pagina, 'sigue'); }
  await dormir(600);
  const caras = (pagina) => py(pagina, '__import__("json").dumps(app.mundo.actores)').then(JSON.parse);
  const esperadas = JSON.stringify(ROSTROS.map((rostro) => rostro ?? 'azar'));
  for (const [n, pagina] of paginas.entries()) {
    const vistas = JSON.stringify(await caras(pagina));
    revisar(`${NOMBRES[n]} ve el rostro que eligió cada quien`, vistas === esperadas, vistas === esperadas ? '' : vistas);
  }
  await capturar(paginas, 'celda');

  const [, beto, caro, dago] = paginas;
  const lugar = (i, eje) => `app.partida.vista(${i}).jugador.${eje}`;
  const antes = await py(ana, lugar(1, 'y'));
  await arrastrar(beto, 50, -32, 700);        // hacia el norte del mapa
  await dormir(400);
  const despues = await py(ana, lugar(1, 'y'));
  const enBeto = await py(beto, 'app.partida.jugador.y');
  revisar('el joystick de Beto lo mueve en el teléfono de Ana', antes - despues > 0.5, `${antes.toFixed(2)} → ${despues.toFixed(2)}`);
  revisar('y los dos lo ven en el mismo sitio', Math.abs(enBeto - despues) < 0.1, `${(enBeto - despues).toFixed(3)} casillas`);
  const visto = await py(caro, 'app.partida.companeros[1].y');
  revisar('Caro también', Math.abs(visto - despues) < 0.2, `${(visto - despues).toFixed(3)} casillas`);

  await orden(ana, `
p = app.partida
p.vista(2).jugador.colocar(16.5, 17.5)
p.vista(2).bolso.agregar('cuchara')
p.vista(2).energia = 40.0
p.vista(2).bolso.agregar('arepa')`);
  await hasta(caro, 'len(app.partida.bolso.casillas) == 2');
  await caro.locator('[data-juego="bolso"]').dispatchEvent('pointerdown', { bubbles: true, pointerId: 5 });
  await dormir(350);
  await tocar(caro, 'elegir:1');
  await tocar(caro, 'usar:1');
  revisar('Caro usa algo del bolso y el anfitrión lo cumple', await hasta(ana, 'len(app.partida.vista(2).bolso.casillas) == 1 and app.partida.vista(2).energia > 40'));
  revisar('y su panel se pone al día solo', await caro.waitForFunction(() => document.querySelectorAll('#panel [data-accion^="elegir"]').length === 1, null, { timeout: 3000 }).then(() => true, () => false));
  await capturar([caro], 'bolso');
  await tocar(caro, 'cerrar');
  const minuto = await py(ana, 'app.partida.minuto');
  await ana.locator('[data-juego="pausa"]').dispatchEvent('pointerdown', { bubbles: true, pointerId: 5 });
  await dormir(700);
  revisar('la pausa del anfitrión no detiene a los demás', await py(ana, 'app.partida.minuto') > minuto + 1);
  await capturar([ana], 'pausa');
  await tocar(ana, 'cerrar');

  console.log('Calabozo y noche');
  await orden(ana, 'app.partida.vista(3)._atrapar()');
  revisar('a Dago lo agarran y ve la novedad', await hasta(dago, "app.paneles.abierto == 'novedad'"));
  await capturar([dago], 'novedad');
  await dormir(300);
  await tocar(dago, 'cerrar');
  revisar('y puede mirar a los demás', await hasta(dago, 'app.mundo.seguido.i != 3'));
  await orden(ana, `
p.rutina.poner(1345.0)
p._empezar_actividad()
for i in range(3):
    p.vista(i).jugador.colocar(18.5, 17.5)
    p.vista(i).dormir()`);
  revisar('se acuestan los tres y amanece', await hasta(ana, 'app.partida.dia == 2'));
  revisar('Dago vuelve a la celda', await hasta(dago, "app.partida.estado == 'jugando' and app.partida.dia == 2 and app.paneles.abierto == ''"));

  console.log('Caídas');
  await orden(ana, `
p.vista(0).jugador.colocar(20.5, 13.5)
p.vista(1).jugador.colocar(22.5, 13.5)
p.vista(2).jugador.colocar(19.5, 12.5)
p.vista(3).jugador.colocar(21.5, 14.2)`);
  await dormir(700);
  await capturar(paginas, 'pasillo');
  await beto.evaluate(() => { red.cerrar('corte'); });
  revisar('a Beto se le corta y se le avisa', await hasta(beto, "app.linea.sala.estado == 'reconectando' and app.paneles.abierto == 'sala'"));
  await capturar([beto], 'reconectando');
  revisar('vuelve solo a su puesto', await hasta(beto, "app.linea.sala.estado == 'conectada' and app.partida.yo == 1 and app.paneles.abierto == ''", 20000)
    && await py(ana, 'len(app.partida.companeros)') === 3);
  await caro.goto('about:blank');           // cierra la app: se despide y no se le guarda el puesto
  paginas.splice(2, 1);
  revisar('Caro cierra el juego y su puesto se libera', await hasta(ana, 'len(app.partida.companeros) == 2', 12000));
  revisar('Dago conserva su puesto', await hasta(dago, 'len(app.partida.companeros) == 2 and app.partida.yo == 3'));

  console.log('Fuga');
  await orden(ana, `
p.rutina.poner(700.0)
p._empezar_actividad()
p.vista(0).jugador.colocar(22.5, 42.5)`);
  revisar('Ana sale y sigue mirando', await hasta(ana, "app.paneles.abierto == 'novedad' and app.partida.estado == 'libre'"));
  await capturar([ana], 'libre');
  await orden(ana, `
p.vista(1).jugador.colocar(23.5, 42.5)
p.vista(3).jugador.colocar(24.5, 42.5)`);
  for (const [n, pagina] of [[0, ana], [1, beto], [3, dago]]) revisar(`${NOMBRES[n]} ve el final`, await hasta(pagina, "app.paneles.abierto == 'fin_grupo'"));
  await capturar(paginas, 'final');
  await dormir(300);
  await tocar(ana, 'sala:otra');
  for (const [n, pagina] of [[0, ana], [1, beto], [3, dago]]) {
    revisar(`${NOMBRES[n]} vuelve a la sala de espera`, await hasta(pagina, "app.paneles.abierto == 'sala' and app.partida is None and app.linea.sala.estado == 'esperando'"));
  }
  await dormir(300);
  await tocar(ana, 'sala:empezar');
  revisar('arranca otra', await hasta(dago, 'app.en_grupo and app.partida.yo == 2 and app.partida.dia == 1'));
  await dormir(300);
  for (const [n, pagina] of [[0, ana], [1, beto], [3, dago]]) {
    revisar(`${NOMBRES[n]} ve a Dago con su cara aunque cambió de puesto`, JSON.stringify((await caras(pagina))[2]) === JSON.stringify(ROSTROS[3]));
  }
  await dormir(300);
  await ana.locator('[data-juego="pausa"]').dispatchEvent('pointerdown', { bubbles: true, pointerId: 5 });
  await dormir(350);
  await tocar(ana, 'sala:dejar');
  revisar('el anfitrión se va y los demás se enteran', await hasta(beto, "app.linea.sala.estado == 'caida' and app.partida is None and app.paneles.abierto == 'sala'"));
  await capturar([beto], 'caida');
  revisar('la partida del grupo queda guardada aparte', await ana.evaluate(() => !!localStorage.getItem('fuga-patio-4-grupo') && !localStorage.getItem('fuga-patio-4')));
  await dormir(300);         // el panel del título, como todos, no acepta toques recién abierto (ESPERA en paneles.py)
  await tocar(ana, 'sala:abrir');
  await dormir(300);
  await tocar(ana, 'sala:crear');
  await hasta(ana, "app.linea.sala.estado == 'esperando'");
  await tocar(beto, 'sala:volver');
  await dormir(300);
  await tocar(beto, 'sala:abrir');
  await beto.fill('#sala-codigo', await py(ana, 'app.linea.sala.codigo'));
  await tocar(beto, 'sala:entrar');
  await hasta(ana, 'app.linea.sala.puede_empezar');
  await capturar([ana], 'seguir');
  const minutoGuardado = await ana.evaluate(() => JSON.parse(localStorage.getItem('fuga-patio-4-grupo')).minuto);
  await tocar(ana, 'sala:seguir');
  revisar('y se puede seguir después', await hasta(beto, 'app.en_grupo and len(app.partida.companeros) == 1')
    && Math.abs(await py(ana, 'app.partida.minuto') - minutoGuardado) < 15);
  const t = await Promise.all([ana, beto].map((p) => p.evaluate(() => mp.globals.get('app').ms)));
  console.log('  ms del último cuadro:', t.map((x) => x.toFixed(1)).join(', '));
}

(async () => {
  if (carpeta) fs.mkdirSync(carpeta, { recursive: true });
  const servidor = spawn('python3', [path.join(__dirname, 'servir.py'), String(PUERTO)], { stdio: 'ignore' });
  await new Promise((listo) => { PeerServer({ host: '127.0.0.1', port: PUERTO_PEER }, listo); });
  for (let i = 0; i < 40; i++) {
    if (await fetch(`http://localhost:${PUERTO}/archivos.json`).then((r) => r.ok, () => false)) break;
    await new Promise((r) => setTimeout(r, 150));
  }
  const navegador = await chromium.launch({ args: ['--disable-features=WebRtcHideLocalIpsWithMdns', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const errores = [];
  const limite = setTimeout(() => { console.error('Se pasó del tiempo'); servidor.kill(); process.exit(1); }, 110000);
  try {
    await jugar(navegador, errores);
  } catch (error) {
    fallas += 1;
    console.error('FALLÓ:', error.message.slice(0, 1200));
  }
  clearTimeout(limite);
  await navegador.close();
  servidor.kill();
  if (errores.length) console.error('ERRORES:', [...new Set(errores)].slice(0, 6).join('\n'));
  console.log(`${pruebas - fallas}/${pruebas} bien`);
  process.exit(fallas || errores.length ? 1 : 0);
})();
