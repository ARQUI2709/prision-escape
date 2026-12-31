// Fotografías del juego de verdad, en el lugar y la hora que se pidan.
//   node herramientas/foto_juego.cjs carpeta "nombre|x|y|minuto|ancho|alto|codigo Python opcional" …
// `app` y `p` (la partida) están disponibles en el código. Ejemplo: "celda|18.5|17.5|700|390|844|p.tunel.golpes = 3"
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const [carpeta, ...tomas] = process.argv.slice(2);
const PUERTO = 8300 + Math.floor(Math.random() * 90);

const PREPARAR = `
from juego.nucleo.partida import Partida
app._usar_partida(Partida.nueva(7))
app._mostrar_juego()
app.paneles.cerrar()
reloj_foto = [1000.0]
def cuadros(n):
    for _ in range(n):
        reloj_foto[0] += 33
        app.cuadro(reloj_foto[0])
def tomar(x, y, minuto, codigo):
    p = app.partida
    p.rutina.poner(float(minuto))
    p._empezar_actividad()
    if p.momento == 'noche':
        for preso in p.presos:
            preso.ir_a_celda()
    exec(codigo, {'app': app, 'p': p})
    p.jugador.colocar(x, y)
    app.mundo.soltar_camara()
    app.mundo.escena.saltar = 1000000
    cuadros(45)
    p.jugador.colocar(x, y)
    p.vigilancia.sospecha = 0
    app.mundo.escena.saltar = 0
    app.redimensionar()
    cuadros(1)
`;

(async () => {
  fs.mkdirSync(carpeta, { recursive: true });
  const servidor = spawn('python3', [path.join(__dirname, 'servir.py'), String(PUERTO)], { stdio: 'ignore' });
  const navegador = await chromium.launch();
  const errores = [];
  try {
    for (let i = 0; i < 40; i++) {
      if (await fetch(`http://localhost:${PUERTO}/archivos.json`).then((r) => r.ok, () => false)) break;
      await new Promise((r) => setTimeout(r, 150));
    }
    const pagina = await navegador.newPage({ deviceScaleFactor: 2, hasTouch: true });
    pagina.on('pageerror', (e) => errores.push(e.message));
    pagina.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) errores.push(m.text()); });
    // El reloj de cuadros queda en manos de esta herramienta.
    await pagina.route('**/pwa/arranque.js', async (r) => {
      const texto = await (await r.fetch()).text();
      await r.fulfill({ contentType: 'text/javascript', body: texto.replace('conectar(mp.', 'window.mp = mp;\n    0 && conectar(mp.') });
    });
    await pagina.goto(`http://localhost:${PUERTO}/`);
    await pagina.waitForFunction(() => (window.mp && document.getElementById('carga').hidden) || !document.getElementById('carga-boton').hidden, null, { timeout: 20000 });
    if (errores.length) throw new Error('El juego no abrió');
    await pagina.evaluate((codigo) => window.mp.runPython(codigo), PREPARAR);
    for (const toma of tomas) {
      const [nombre, x, y, minuto, ancho = 390, alto = 844, codigo = 'pass'] = toma.split('|');
      await pagina.setViewportSize({ width: Number(ancho), height: Number(alto) });
      const ms = await pagina.evaluate(async ({ x, y, minuto, codigo }) => {
        const { cuerpos } = mp.globals.get('app').mundo.escena;
        const listos = Object.keys(cuerpos.listos).length;
        let t = performance.now();
        mp.globals.get('tomar')(x, y, minuto, codigo);
        let ms = performance.now() - t;
        await Promise.all(Object.values(cuerpos.enCamino));
        if (Object.keys(cuerpos.listos).length > listos) {      // estrena un cuerpo con texturas: se repite, ya descargado
          t = performance.now();
          mp.globals.get('tomar')(x, y, minuto, codigo);
          ms = performance.now() - t;
        }
        return ms;
      }, { x: Number(x), y: Number(y), minuto: Number(minuto), codigo });
      await pagina.screenshot({ path: path.join(carpeta, `${nombre}.png`) });
      console.log(nombre, Math.round(ms), 'ms');
    }
  } catch (error) { errores.push(error.stack); } finally {
    await navegador.close();
    servidor.kill();
  }
  if (errores.length) { console.error([...new Set(errores)].join('\n').slice(0, 3000)); process.exit(1); }
})();
