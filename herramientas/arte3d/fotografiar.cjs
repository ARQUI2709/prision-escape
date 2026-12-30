// Abre el visor en un navegador sin ventana y guarda la foto. Lo llama herramientas/ver_modelos.py.
const { chromium } = require('playwright');
const [url, salida] = process.argv.slice(2);
(async () => {
  const navegador = await chromium.launch();
  const pagina = await navegador.newPage({ viewport: { width: 1600, height: 900 } });
  const errores = [];
  pagina.on('pageerror', (e) => errores.push(e.message));
  pagina.on('console', (m) => { if (m.type() === 'error') errores.push(m.text()); });
  await pagina.goto(url);
  await pagina.waitForFunction(() => document.title === 'listo', null, { timeout: 60000 }).catch(() => errores.push('El visor no terminó'));
  if (!errores.length) await (await pagina.$('body')).screenshot({ path: salida });
  await navegador.close();
  if (errores.length) { console.error(errores.join('\n').slice(0, 3000)); process.exit(1); }
})();
