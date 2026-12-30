// GENERADO por herramientas/empaquetar.py a partir de herramientas/sw.plantilla.js. No editar sw.js a mano.
const VERSION = '__VERSION__';
const ARCHIVOS = __ARCHIVOS__;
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
