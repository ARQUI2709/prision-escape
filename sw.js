// GENERADO por herramientas/empaquetar.py a partir de herramientas/sw.plantilla.js. No editar sw.js a mano.
const VERSION = '704bc4c3e9ce';
const ARCHIVOS = [
  "./",
  "archivos.json",
  "juego/__init__.py",
  "juego/datos/__init__.py",
  "juego/datos/horario.py",
  "juego/datos/mapa_patio4.py",
  "juego/datos/objetos.py",
  "juego/datos/sprites.py",
  "juego/datos/textos.py",
  "juego/nucleo/__init__.py",
  "juego/nucleo/acciones.py",
  "juego/nucleo/azar.py",
  "juego/nucleo/botin.py",
  "juego/nucleo/fabricacion.py",
  "juego/nucleo/guardado.py",
  "juego/nucleo/guardias.py",
  "juego/nucleo/guia.py",
  "juego/nucleo/inventario.py",
  "juego/nucleo/jugador.py",
  "juego/nucleo/mapa.py",
  "juego/nucleo/movimiento.py",
  "juego/nucleo/partida.py",
  "juego/nucleo/personaje.py",
  "juego/nucleo/presos.py",
  "juego/nucleo/reflectores.py",
  "juego/nucleo/reglas.py",
  "juego/nucleo/rutas.py",
  "juego/nucleo/rutina.py",
  "juego/nucleo/tunel.py",
  "juego/nucleo/vigilancia.py",
  "juego/principal.py",
  "juego/ui/__init__.py",
  "juego/ui/camara.py",
  "juego/ui/controles.py",
  "juego/ui/fondo.py",
  "juego/ui/guardado.py",
  "juego/ui/hud.py",
  "juego/ui/iconos.py",
  "juego/ui/mundo.py",
  "juego/ui/navegador.py",
  "juego/ui/noche.py",
  "juego/ui/paneles.py",
  "juego/ui/plano.py",
  "juego/ui/sonido.py",
  "juego/ui/vision.py",
  "juego/ui/vistas.py",
  "manifest.webmanifest",
  "motor/micropython.js",
  "motor/micropython.wasm",
  "pwa/arranque.js",
  "pwa/cascara.css",
  "pwa/estilo.css",
  "recursos/iconos/icono-180.png",
  "recursos/iconos/icono-192.png",
  "recursos/iconos/icono-32.png",
  "recursos/iconos/icono-512-maskable.png",
  "recursos/iconos/icono-512.png",
  "recursos/pixelify-sans-latin-400-normal.woff2",
  "recursos/pixelify-sans-latin-700-normal.woff2",
  "recursos/portada.png",
  "recursos/sprites.png"
];
const PREFIJO = 'fuga-patio-4-';
const CACHE = PREFIJO + VERSION;

self.addEventListener('install', (evento) => {
  // 'reload' evita guardar copias viejas del caché HTTP. Si falla un archivo, no se instala nada a medias.
  const peticiones = ARCHIVOS.map((ruta) => new Request(ruta, { cache: 'reload' }));
  evento.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(peticiones)));
});

self.addEventListener('activate', (evento) => {
  evento.waitUntil((async () => {
    const claves = await caches.keys();
    await Promise.all(claves.filter((c) => c.startsWith(PREFIJO) && c !== CACHE).map((c) => caches.delete(c)));
    await self.clients.claim();
  })());
});

self.addEventListener('message', (evento) => {
  if (evento.data === 'activar') self.skipWaiting();
});

self.addEventListener('fetch', (evento) => {
  const { request } = evento;
  if (request.method !== 'GET' || !request.url.startsWith(self.registration.scope)) return;
  evento.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const buscada = request.mode === 'navigate' ? './' : request;
    return (await cache.match(buscada, { ignoreSearch: true })) || fetch(request);
  })());
});
