// Juega partidas completas en el navegador usando solo la pantalla: joystick, botones y paneles.
//   node herramientas/partida_en_pantalla.cjs [tunel|malla|ambas] [carpeta para capturas]
// Decide el bot de tests/bot.py. El reloj va acelerado: cada cuadro avanza 1/30 s.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

const RAIZ = path.join(__dirname, '..');
const DIAS = 10;
const SALTAR = 150;      // sin tarjeta de video, dibujar en 3D es lo más lento: se dibuja uno de cada tantos cuadros
const PANTALLAS = { tunel: { width: 390, height: 844 }, malla: { width: 844, height: 390 } };
const [cuales = 'ambas', carpeta] = process.argv.slice(2);
const PUERTO = { ambas: 8399, tunel: 8398, malla: 8397 }[cuales];

const PUENTE = `
import js
from math import atan2, cos, pi, sin, sqrt
from juego.ui.controles import IMAN, INCLINACION, SUELTA
from tests.bot import Bot
RADIO = 54

def en_pantalla(mx, my):
    """Al revés de controles.al_mapa: hacia dónde llevar el dedo para caminar así en el mapa. Largo 1."""
    angulo = atan2(my, mx)
    recto = round(angulo / (pi / 2)) * pi / 2
    desvio = angulo - recto
    if 0.01 < abs(desvio) < SUELTA:
        real = IMAN + abs(desvio) / SUELTA * (SUELTA - IMAN)
        angulo = recto + (real if desvio > 0 else -real)
    x, y = cos(angulo) - sin(angulo), (cos(angulo) + sin(angulo)) * INCLINACION
    largo = sqrt(x * x + y * y)
    return x / largo, y / largo

class PorPantalla:
    """Se hace pasar por Partida: lee el estado real, pero toda orden pasa por la interfaz."""
    def __init__(self, app):
        self.app = app
        self.dedo = False

    def __getattr__(self, nombre):
        return getattr(self.app.partida, nombre)

    def tomar_eventos(self):
        return []

    def cuadros(self, n):
        for _ in range(n):
            js.avanzar()

    def tocar(self, selector):
        js.tocar(selector)
        self.cuadros(12)

    def cerrar(self):
        for _ in range(12):
            abierto = self.app.paneles.abierto
            if not abierto:
                return
            self.tocar('[data-accion="%s"]' % ('sigue' if abierto == 'dialogo' else 'cerrar'))
        raise Exception('No se pudo cerrar el panel ' + str(self.app.paneles.abierto))

    def soltar(self):
        if self.dedo:
            self.dedo = False
            js.dedo('pointerup', 0, 0)

    def actualizar(self, dt, mx, my):
        if self.app.paneles.abierto:
            self.cerrar()
        fuerza = sqrt(mx * mx + my * my)
        if fuerza < 0.02:
            self.soltar()
        else:
            if not self.dedo:
                self.dedo = True
                js.dedo('pointerdown', 0, 0)
            largo = (0.16 + 0.76 * min(1, fuerza)) * RADIO
            x, y = en_pantalla(mx, my)
            js.dedo('pointermove', x * largo, y * largo)
        self.cuadros(1)

    def iniciar_accion(self, id_accion):
        self.soltar()
        if self.app.paneles.abierto:
            self.cerrar()
        for _ in range(8):
            for n, accion in enumerate(self.app.acciones):
                if accion['id'] == id_accion and not accion['bloqueo']:
                    js.tocar('[data-juego="accion"][data-i="%d"]' % n)
                    return True
            self.cuadros(1)
        return False

    def en_panel(self, nombre):
        if self.app.paneles.abierto == nombre:
            return True
        self.soltar()
        self.cerrar()
        if nombre == 'bolso':
            self.tocar('[data-juego="bolso"]')
        else:
            self.iniciar_accion('escondite' if nombre == 'escondite' else 'comprar')
            self.cuadros(12)
        return self.app.paneles.abierto == nombre

    def cambio(self, panel, selectores):
        antes = str([self.bolso.casillas, self.escondite.casillas, self.pesos, self.energia])
        if not self.en_panel(panel):
            return False
        for selector in selectores:
            if not js.existe(selector):
                return False
            self.tocar(selector)
        return antes != str([self.bolso.casillas, self.escondite.casillas, self.pesos, self.energia])

    def fabricar(self, id_objeto):
        return self.cambio('bolso', ['[data-accion="fabricar:%s"]' % id_objeto])

    def usar(self, i):
        return self.cambio('bolso', ['[data-accion="elegir:%d"]' % i, '[data-accion="usar:%d"]' % i])

    def botar(self, i):
        return self.cambio('bolso', ['[data-accion="elegir:%d"]' % i] + ['[data-accion="botar:%d"]' % i] * 2)

    def guardar(self, i):
        return self.cambio('escondite', ['[data-accion="guardar:%d"]' % i])

    def sacar(self, i):
        return i >= 0 and self.cambio('escondite', ['[data-accion="sacar:%d"]' % i])

    def comprar(self, i):
        return self.cambio('tienda', ['[data-accion="comprar:%d"]' % i])

    def continuar(self):
        self.soltar()
        self.cuadros(60)
        self.tocar('[data-accion="amanecer"]')

app.mundo.escena.saltar = SALTAR
pantalla = PorPantalla(app)
bot = Bot(pantalla, RUTA)

def jugar_tramo(n):
    p = app.partida
    for _ in range(n):
        if p.estado == 'libre':
            break
        bot.cuadro()
    return '%s|%d|%s|%s|%d|%d|%d' % (p.estado, p.dia, p.hora_texto(), p.actividad, p.veces_atrapado, bot.persecuciones, p.jugador.capa)
`;

function ayudasDePagina() {
  let t = 0;
  let cuadro = null;
  window.tiempos = [];
  window.requestAnimationFrame = (f) => { cuadro = f; return 1; };
  window.avanzar = () => {
    const f = cuadro;
    if (!f) return;
    t += 1000 / 30;
    const antes = performance.now();
    f(t);
    window.tiempos.push(performance.now() - antes);
  };
  const enviar = (nodo, tipo, x, y, id) => nodo.dispatchEvent(new PointerEvent(tipo, {
    bubbles: true, cancelable: true, clientX: x, clientY: y, pointerId: id, pointerType: 'touch', isPrimary: id === 1,
  }));
  window.dedo = (tipo, dx, dy) => {
    const lienzo = document.getElementById('lienzo');
    enviar(lienzo, tipo, innerWidth * 0.22 + dx, innerHeight * 0.75 + dy, 1);
  };
  window.existe = (selector) => { const n = document.querySelector(selector); return !!n && !n.hidden && !n.disabled; };
  window.tocar = (selector) => {
    const nodo = document.querySelector(selector);
    if (!nodo || nodo.hidden || !nodo.getClientRects().length) throw new Error('No está en pantalla: ' + selector);
    nodo.scrollIntoView({ block: 'nearest' });
    const r = nodo.getBoundingClientRect();
    const [x, y] = [r.left + r.width / 2, r.top + r.height / 2];
    const encima = document.elementFromPoint(x, y);
    if (!encima || !(nodo.contains(encima) || encima.contains(nodo) && encima.closest(selector))) {
      throw new Error(`Tapado: ${selector} por ${encima && encima.outerHTML.slice(0, 80)}`);
    }
    enviar(encima, 'pointerdown', x, y, 2);
    enviar(encima, 'pointerup', x, y, 2);
    encima.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: x, clientY: y, detail: 1 }));
  };
}

async function jugar(navegador, ruta) {
  const contexto = await navegador.newContext({ viewport: PANTALLAS[ruta], deviceScaleFactor: carpeta ? 2 : 1, hasTouch: true });
  const pagina = await contexto.newPage();
  const errores = [];
  pagina.on('pageerror', (e) => errores.push(e.message));
  pagina.on('console', (m) => { if (m.type() === 'error') errores.push(m.text()); });
  await pagina.addInitScript(ayudasDePagina);
  await pagina.route('**/pwa/arranque.js', async (r) => {
    const texto = await (await r.fetch()).text();
    await r.fulfill({ contentType: 'text/javascript', body: texto.replace("conectar(mp.", "window.mp = mp;\n    conectar(mp.") });
  });
  await pagina.goto(`http://localhost:${PUERTO}/`);
  // El sondeo normal usa requestAnimationFrame, que aquí está reemplazado.
  await pagina.waitForFunction(() => window.mp && document.getElementById('carga').hidden, null, { polling: 100, timeout: 15000 });
  const bot = fs.readFileSync(path.join(RAIZ, 'tests/bot.py'), 'utf8');
  await pagina.evaluate(({ bot, codigo }) => {
    for (let i = 0; i < 10; i++) window.avanzar();
    window.tocar('[data-accion="nueva"]');
    for (let i = 0; i < 12; i++) window.avanzar();
    mp.FS.mkdir('/tests');
    mp.FS.writeFile('/tests/__init__.py', '');
    mp.FS.writeFile('/tests/bot.py', bot);
    mp.runPython(codigo);
  }, { bot, codigo: PUENTE.replace('RUTA)', `'${ruta}')`).replace('SALTAR', SALTAR) });

  let previa = '';
  let foto = 0;
  const capturar = async (nombre) => {
    if (!carpeta) return;
    await pagina.evaluate((n) => { mp.runPython('app.mundo.escena.saltar = 0'); window.avanzar(); mp.runPython(`app.mundo.escena.saltar = ${n}`); }, SALTAR);
    await pagina.screenshot({ path: path.join(carpeta, `${ruta}-${String(foto++).padStart(2, '0')}-${nombre}.png`) });
  };
  for (;;) {
    const [estado, dia, hora, actividad, atrapado, persecuciones, capa] =
      (await pagina.evaluate(() => mp.globals.get('jugar_tramo')(150))).split('|');
    const clave = `${dia}-${actividad}-${capa}-${estado}`;
    if (clave !== previa) {
      previa = clave;
      await capturar(`dia${dia}-${actividad}${capa === '1' ? '-tunel' : ''}`);
    }
    if (estado === 'libre' || Number(dia) > DIAS || errores.length) {
      await pagina.evaluate(() => { for (let i = 0; i < 60; i++) window.avanzar(); });
      await capturar('final');
      const panel = await pagina.locator('#interfaz').innerText();
      const t = await pagina.evaluate(() => window.tiempos.sort((a, b) => a - b));
      const media = t.reduce((a, b) => a + b, 0) / t.length;
      console.log(`${ruta}: ${estado} · día ${dia} ${hora} · atrapado ${atrapado} · persecuciones ${persecuciones} · ${t.length} cuadros, media ${media.toFixed(2)} ms, p99 ${t[Math.floor(t.length * 0.99)].toFixed(2)} ms`);
      console.log('  pantalla final:', panel.replace(/\s+/g, ' ').slice(-260));
      if (errores.length) console.log('  ERRORES:', errores.slice(0, 5));
      await contexto.close();
      return estado === 'libre' && !errores.length && /Libre/i.test(panel);
    }
  }
}

(async () => {
  if (carpeta) fs.mkdirSync(carpeta, { recursive: true });
  const servidor = spawn('python3', [path.join(__dirname, 'servir.py'), String(PUERTO)], { stdio: 'ignore' });
  await new Promise((r) => setTimeout(r, 1500));
  const navegador = await chromium.launch();
  let bien = true;
  try {
    for (const ruta of cuales === 'ambas' ? ['tunel', 'malla'] : [cuales]) bien = (await jugar(navegador, ruta)) && bien;
  } catch (error) {
    console.error('FALLÓ:', error.message);
    bien = false;
  } finally {
    await navegador.close();
    servidor.kill();
  }
  process.exit(bien ? 0 : 1);
})();
