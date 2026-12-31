// La pantalla «Personalizar» de punta a punta, como la usa una persona: armar, girar, guardar, reabrir y jugar con esa cara.
//   node herramientas/probar_personalizar.cjs [carpeta para las capturas]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const carpeta = process.argv[2];
const PUERTO = 8400 + Math.floor(Math.random() * 90);
const CLAVE = 'fuga-patio-4-rostro';
const TAMANOS = { parado: [390, 844], bajito: [375, 553], angosto: [320, 568], acostado: [844, 390], acostado_bajito: [667, 331] };
const MINIMO = 36;              // píxeles CSS por lado de un botón
let fallas = 0, total = 0;

function revisar(que, bien, detalle = '') {
  total++;
  if (!bien) fallas++;
  if (!bien) console.log('FALLA', que, detalle);
}

(async () => {
  if (carpeta) fs.mkdirSync(carpeta, { recursive: true });
  const servidor = spawn('python', [path.join(__dirname, 'servir.py'), String(PUERTO)], { stdio: 'ignore' });
  const navegador = await chromium.launch({ args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });       // sin tarjeta de video cada cuadro tarda 150 ms
  try {
    for (let i = 0; i < 100; i++) {
      if (await fetch(`http://localhost:${PUERTO}/archivos.json`).then((r) => r.ok, () => false)) break;
      await new Promise((r) => setTimeout(r, 150));
    }
    const contexto = await navegador.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: carpeta ? 2 : 1 });
    const pagina = await contexto.newPage();
    const errores = [];
    pagina.on('pageerror', (e) => errores.push(e.message));
    pagina.on('console', (m) => { if (m.type() === 'error') errores.push(m.text()); });
    await pagina.route('**/pwa/arranque.js', async (r) => {
      const texto = await (await r.fetch()).text();
      await r.fulfill({ contentType: 'text/javascript', body: texto.replace('conectar(mp.', 'window.mp = mp;\n    conectar(mp.') });
    });
    const abrir = async () => {
      await pagina.goto(`http://localhost:${PUERTO}/`);
      await pagina.reload();
      await pagina.waitForFunction(() => window.mp && document.getElementById('carga').hidden, null, { timeout: 30000 });
      await pagina.waitForTimeout(350);
    };
    const tocar = async (accion) => { await pagina.click(`[data-accion="${accion}"]`, { timeout: 4000 }); await pagina.waitForTimeout(330); };
    const py = (codigo) => pagina.evaluate((c) => { mp.runPython(`import json\n_r = json.dumps(${c})`); return JSON.parse(mp.globals.get('_r')); }, codigo);
    const guardado = () => pagina.evaluate((clave) => JSON.parse(localStorage.getItem(clave)), CLAVE);
    const foto = async (nombre) => { if (carpeta) await pagina.screenshot({ path: path.join(carpeta, `${nombre}.png`) }); };

    await abrir();
    await foto('titulo');
    await tocar('rostro:abrir');
    await tocar('rostro:cerrar');
    revisar('sin cambios se cierra sin preguntar', await pagina.isVisible('.portada'));
    revisar('y no guarda nada', await guardado() === null);

    await tocar('rostro:abrir');
    const pestanas = await pagina.locator('.pestanas button').count();
    revisar('hay una pestaña por parte', pestanas === 12, pestanas);
    const partes = await py('[[n, len(o)] for n, o in __import__("juego.datos.rostros", None, None, ["PARTES"]).PARTES]');
    const vistas = new Set();
    for (let i = 0; i < pestanas; i++) {
      await tocar(`rostro:pestana:${i}`);
      const acciones = await pagina.locator('.opciones button').evaluateAll((l) => l.map((b) => b.dataset.accion));
      for (const accion of acciones) {
        const [, , parte, n] = accion.split(':');
        vistas.add(`${parte}:${n}`);
      }
      await tocar(acciones[acciones.length - 1]);
      const [, , parte, n] = acciones[acciones.length - 1].split(':');
      const puesto = partes.findIndex(([nombre]) => nombre === parte);
      revisar(`se puede escoger ${parte}`, (await py('app.personalizar.rostro'))[puesto] === Number(n));
      const marcados = await pagina.locator('.opciones button[aria-pressed=true]').count();
      revisar(`queda marcada una opción por grupo en ${parte}`, marcados === await pagina.locator('.formas, .colores').count(), marcados);
    }
    const opciones = partes.reduce((n, [, cuantas]) => n + cuantas, 0);
    revisar('todas las opciones del catálogo tienen botón', vistas.size === opciones, `${vistas.size} de ${opciones}`);

    for (const [nombre, [ancho, alto]] of Object.entries(TAMANOS)) {
      await pagina.setViewportSize({ width: ancho, height: alto });
      await pagina.waitForTimeout(400);
      for (const n of [0, 1, 5]) {
        await tocar(`rostro:pestana:${n}`);
        const malos = await pagina.evaluate((minimo) => {
          const caja = document.querySelector('.opciones').getBoundingClientRect();
          return [...document.querySelectorAll('.espejo button, .apodo')].filter((b) => {
            const r = b.getBoundingClientRect(), dentro = b.closest('.opciones');
            return r.height < minimo || r.width < minimo || r.bottom > innerHeight || r.right > innerWidth || r.top < 0
              || b.scrollWidth > b.clientWidth + 1 || dentro && r.bottom > caja.bottom + 5;
          }).map((b) => b.textContent || b.getAttribute('aria-label'));
        }, MINIMO);
        revisar(`${nombre}: los botones caben (pestaña ${n})`, !malos.length, malos.join(', '));
      }
      const busto = await pagina.locator('#busto').boundingBox();
      revisar(`${nombre}: el busto se ve`, busto.height > 150 && busto.width > 200, JSON.stringify(busto));
      await foto(`rostro_${nombre}`);
    }
    await pagina.setViewportSize({ width: 390, height: 844 });
    await pagina.waitForTimeout(300);

    const b = await pagina.locator('#busto').boundingBox();
    await pagina.mouse.move(b.x + 200, b.y + 200);
    await pagina.mouse.down();
    await pagina.mouse.move(b.x + 270, b.y + 200, { steps: 5 });
    await pagina.mouse.up();
    await pagina.mouse.move(b.x + 100, b.y + 200);
    const giro = await py('app.personalizar.giro');
    revisar('la cabeza gira con el dedo y para al soltarlo', Math.abs(giro - 70 * 0.012) < 0.05, giro);
    await pagina.waitForTimeout(400);
    await foto('rostro_girado');

    const antes = await py('app.personalizar.rostro');
    await tocar('rostro:azar');
    revisar('«Al azar» cambia el rostro', JSON.stringify(antes) !== JSON.stringify(await py('app.personalizar.rostro')));
    await tocar('rostro:cerrar');
    revisar('con cambios pregunta antes de salir', await pagina.isVisible('[data-accion="rostro:salir"]'));
    await foto('rostro_pregunta');
    await tocar('rostro:seguir');
    await tocar('rostro:cerrar');
    await tocar('rostro:salir');
    revisar('salir sin guardar no guarda', await guardado() === null && await pagina.isVisible('.portada'));

    await tocar('rostro:abrir');
    await tocar('rostro:pestana:5');
    await tocar('rostro:poner:boca:6');
    await tocar('rostro:pestana:9');
    await tocar('rostro:poner:sombrero:2');
    await tocar('rostro:pestana:11');
    await tocar('rostro:poner:mascara:2');
    await foto('mascara');
    await pagina.fill('#apodo', '  La  <b>Pulga ');
    await tocar('rostro:pestana:0');
    revisar('el apodo sobrevive al cambiar de pestaña, sin colarse como HTML', await pagina.inputValue('#apodo') === 'La <b>Pul' && !await pagina.locator('.apodo b').count(), await pagina.inputValue('#apodo'));
    await pagina.fill('#apodo', 'La Pulga');
    const mio = await py('app.personalizar.rostro');
    await tocar('rostro:guardar');
    revisar('guardar vuelve al título', await pagina.isVisible('.portada'));
    await abrir();
    revisar('sigue ahí al cerrar y abrir', JSON.stringify(await guardado()) === JSON.stringify(mio));
    await tocar('rostro:abrir');
    revisar('la pantalla abre con el guardado', JSON.stringify(await py('app.personalizar.rostro')) === JSON.stringify(mio));
    revisar('y con el apodo', await pagina.inputValue('#apodo') === 'La Pulga', await pagina.inputValue('#apodo'));
    await pagina.fill('#apodo', 'Otro');
    await tocar('rostro:cerrar');
    revisar('cambiar solo el apodo también pregunta', await pagina.isVisible('[data-accion="rostro:salir"]'));
    await tocar('rostro:salir');
    revisar('y salir no lo guarda', await py('app.ajustes.apodo') === 'La Pulga');
    await tocar('nueva');
    await pagina.waitForTimeout(500);
    const puesto = () => pagina.evaluate(() => {
      const { actores } = mp.globals.get('app').mundo.escena.reparto;
      return Boolean(actores[0]?.siluetaPiezas);
    });
    revisar('la partida empieza con el jugador armado', await puesto());
    revisar('y con ese rostro', JSON.stringify(await py('app.mundo.mi_rostro')) === JSON.stringify(mio));
    for (let i = 0; i < 6 && await pagina.locator('[data-accion="sigue"].boton').count(); i++) await tocar('sigue');
    await pagina.waitForTimeout(400);
    await foto('en_el_juego');
    const retrato = async (panel) => {
      const inicio = Date.now();
      await pagina.evaluate((p) => { mp.runPython(`app.paneles.dialogos.clear()\napp.paneles.abrir('${p}')`); }, panel);
      const tarda = Date.now() - inicio;
      return pagina.evaluate((ms) => [...document.querySelectorAll('[data-retrato]')].map((l) => {
        const { data } = l.getContext('2d').getImageData(0, 0, l.width, l.height);
        let lleno = 0;
        for (let i = 3; i < data.length; i += 4) lleno += data[i] > 250;
        return { quien: l.dataset.retrato, cubre: lleno / (l.width * l.height), esquina: data[3], ms };
      }), tarda);
    };
    for (const [panel, cuantos] of [['pausa', 1], ['tienda', 1], ['ayuda', 2]]) {
      const caras = await retrato(panel);
      await pagina.waitForTimeout(400);
      revisar(`${panel}: retratos pintados y sin fondo`, caras.length === cuantos && caras.every((c) => c.cubre > 0.2 && c.cubre < 0.8 && c.esquina === 0), JSON.stringify(caras));
      if (carpeta) console.log(`  ${panel}: ${caras[0]?.ms} ms`);
      await foto(`retrato_${panel}`);
    }

    await pagina.evaluate(([clave, viejo]) => localStorage.setItem(clave, JSON.stringify(viejo)), [CLAVE, mio.slice(0, 13)]);
    await abrir();
    revisar('un rostro de antes de las máscaras se conserva', JSON.stringify(await py('app.mundo.mi_rostro')) === JSON.stringify([...mio.slice(0, 13), 0]));
    for (const malo of ['[1,2]', '{no', '[99,0,0,0,0,0,0,0,0,0,0,0,0]']) {
      await pagina.evaluate(([clave, texto]) => localStorage.setItem(clave, texto), [CLAVE, malo]);
      await abrir();
      revisar(`dañado (${malo}): el juego abre y sale otro al azar`, await py('app.mundo.mi_rostro') === null);
    }
    await tocar('rostro:abrir');
    await pagina.evaluate(() => { Storage.prototype.setItem = () => { throw new Error('lleno'); }; });
    await tocar('rostro:azar');
    await tocar('rostro:guardar');
    revisar('si el teléfono no deja guardar, avisa', await pagina.isVisible('.espejo .alerta'));
    await foto('rostro_sin_espacio');
    revisar('sin errores en la consola', !errores.length, errores.slice(0, 3).join(' | '));
  } catch (error) {
    revisar('termina', false, error.stack);
  } finally {
    await navegador.close();
    servidor.kill();
  }
  console.log(`${total - fallas}/${total} superadas`);
  process.exit(fallas ? 1 : 0);
})();
