// Corre las pruebas dentro de MicroPython y mide cuánto tarda la lógica por cuadro.
// Uso: node herramientas/probar_micropython.mjs [--solo-tiempos | --solo-pruebas] [filtro]
// Las pruebas se reparten en varios procesos; los tiempos se miden después, con la máquina libre.
import { spawn } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { dirname, join, relative, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..');
const HEAP = 8 * 1024 * 1024;       // lo mismo que pide pwa/arranque.js
const META_MEDIA_MS = 1;
const META_MAXIMO_MS = 6;
const CUADROS_POR_DIA = 360 * 60 + 60;

const { loadMicroPython } = await import(pathToFileURL(join(RAIZ, 'motor', 'micropython.js')).href);
const argumentos = process.argv.slice(2);
const filtro = argumentos.find((a) => !a.startsWith('--')) ?? '';
const PARTES = Math.max(1, Math.min(4, availableParallelism() - 1));
const parte = Number(argumentos.find((a) => a.startsWith('--parte='))?.slice(8) ?? -1);       // la pone repartir()

function buscarPython(carpeta) {
  return readdirSync(carpeta, { withFileTypes: true }).flatMap((entrada) => {
    const ruta = join(carpeta, entrada.name);
    if (entrada.isDirectory()) return entrada.name === '__pycache__' ? [] : buscarPython(ruta);
    return entrada.name.endsWith('.py') ? [ruta] : [];
  });
}

async function iniciar() {
  const mp = await loadMicroPython({
    url: join(RAIZ, 'motor', 'micropython.wasm'), heapsize: HEAP, linebuffer: true,
    stdout: (linea) => console.log(linea),
  });
  for (const archivo of [...buscarPython(join(RAIZ, 'juego')), ...buscarPython(join(RAIZ, 'tests'))]) {
    const partes = relative(RAIZ, archivo).split(sep);
    partes.slice(0, -1).reduce((base, parte) => {
      const carpeta = `${base}/${parte}`;
      if (!mp.FS.analyzePath(carpeta).exists) mp.FS.mkdir(carpeta);
      return carpeta;
    }, '');
    mp.FS.writeFile('/' + partes.join('/'), readFileSync(archivo));
  }
  mp.runPython("import sys\nif '/' not in sys.path: sys.path.insert(0, '/')\nif '/tests' not in sys.path: sys.path.insert(0, '/tests')");
  return mp;
}

// Cada prueba se llama por separado desde JS, como los cuadros del juego: así la memoria se libera entre una y otra.
async function correrParte() {
  const mp = await iniciar();
  let superadas = 0;
  let total = 0;
  let turno = 0;
  const modulos = readdirSync(join(RAIZ, 'tests')).filter((n) => /^test_.*\.py$/.test(n)).map((n) => n.slice(0, -3)).sort();
  mp.runPython(`
import sys
def _pruebas(modulo):
    m = __import__(modulo)
    return ' '.join(sorted([n for n in dir(m) if n.startswith('test_') and callable(getattr(m, n))]))
def _correr(modulo, prueba):
    try:
        getattr(sys.modules[modulo], prueba)()
        return True
    except Exception as error:
        print('FALLA', modulo + '.' + prueba)
        sys.print_exception(error, sys.stdout)
        return False
`);
  const listar = mp.globals.get('_pruebas');
  const correr = mp.globals.get('_correr');
  for (const modulo of modulos) {
    let nombres = [];
    try {
      nombres = listar(modulo).split(' ').filter((n) => n && `${modulo}.${n}`.includes(filtro));
    } catch (error) {
      if (parte) continue;      // que lo cuente una sola parte
      total += 1;
      console.log(`FALLA al importar ${modulo}: ${error.message}`);
    }
    for (const nombre of nombres) {
      turno += 1;
      if (turno % PARTES !== parte) continue;
      const inicio = performance.now();
      total += 1;
      if (correr(modulo, nombre)) superadas += 1;
      const ms = performance.now() - inicio;
      if (ms > 3000) console.log(`  ${modulo}.${nombre}: ${(ms / 1000).toFixed(1)} s`);
    }
  }
  console.log(`CUENTA ${superadas} ${total}`);
}

async function correrPruebas() {
  const cuentas = await Promise.all(Array.from({ length: PARTES }, (_, n) => new Promise((listo) => {
    const hijo = spawn(process.execPath, [fileURLToPath(import.meta.url), `--parte=${n}`, filtro], { stdio: ['ignore', 'pipe', 'inherit'] });
    let texto = '';
    hijo.stdout.on('data', (dato) => { texto += dato; });
    hijo.on('close', (codigo) => {
      const cuenta = texto.match(/^CUENTA (\d+) (\d+)$/m);
      process.stdout.write(texto.replace(/^CUENTA .*\n/m, ''));
      if (!cuenta) console.log(`FALLA: la parte ${n} se cerró con código ${codigo}`);
      listo(cuenta ? [Number(cuenta[1]), Number(cuenta[2])] : [0, 1]);
    });
  })));
  const [superadas, total] = cuentas.reduce(([a, b], [c, d]) => [a + c, b + d], [0, 0]);
  console.log(`MicroPython: ${superadas}/${total} pruebas superadas`);
  return superadas === total && total > 0;
}

function resumir(nombre, tiempos) {
  const orden = Float64Array.from(tiempos).sort();
  const media = tiempos.reduce((a, b) => a + b, 0) / tiempos.length;
  const maximo = orden[orden.length - 1];
  const p99 = orden[Math.floor(orden.length * 0.99)];
  const lentos = tiempos.filter((ms) => ms > META_MAXIMO_MS).length;
  console.log(`${nombre}: media ${media.toFixed(3)} ms · p99 ${p99.toFixed(2)} ms · máximo ${maximo.toFixed(2)} ms`
    + ` · ${lentos} de ${tiempos.length} cuadros por encima de ${META_MAXIMO_MS} ms`);
  return media < META_MEDIA_MS && lentos <= tiempos.length / 1000;
}

async function medirTiempos() {
  const mp = await iniciar();
  mp.runPython(`
from juego.nucleo.partida import Partida
from math import sin, cos
p = Partida.nueva(11)
n = 0
def cuadro():
    global n
    n += 1
    if p.estado != 'jugando':
        p.continuar()
    p.actualizar(1 / 60, sin(n / 90), cos(n / 140))
def persecucion():
    global p
    p = Partida.nueva(5)
    p.jugador.colocar(20.5, 32.5)
def cuadro_persecucion():
    global n
    n += 1
    if p.estado != 'jugando':
        p.continuar()
        p.jugador.colocar(20.5, 32.5)
    if not p.persecucion:
        p.vigilancia.alarmar()
    p.actualizar(1 / 60, sin(n / 40), cos(n / 60))
def consultas():
    p.acciones()
    p.objetivo()
    p.situacion
    p.zona
    p.oscuridad
    p.actividad_restante
def dia():
    return p.dia
def plan():
    p.plan()
`);
  const medir = (funcion, veces) => {
    const tiempos = [];
    for (let i = 0; i < veces; i += 1) {
      const inicio = performance.now();
      funcion();
      tiempos.push(performance.now() - inicio);
    }
    return tiempos;
  };
  const { globals } = mp;
  let bien = resumir('actualizar, un día completo', medir(globals.get('cuadro'), CUADROS_POR_DIA));
  console.log(`  (la simulación llegó al día ${globals.get('dia')()})`);
  bien = resumir('acciones() + objetivo() + lecturas', medir(globals.get('consultas'), 3000)) && bien;
  resumir('plan()', medir(globals.get('plan'), 500));
  globals.get('persecucion')();
  bien = resumir('actualizar, siempre en persecución', medir(globals.get('cuadro_persecucion'), 6000)) && bien;
  return bien;
}

if (parte >= 0) {
  await correrParte();
  process.exit(0);
}
let bien = true;
if (!argumentos.includes('--solo-tiempos')) bien = await correrPruebas() && bien;
if (!argumentos.includes('--solo-pruebas')) bien = await medirTiempos() && bien;
process.exit(bien ? 0 : 1);
