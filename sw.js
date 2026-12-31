// GENERADO por herramientas/empaquetar.py a partir de herramientas/sw.plantilla.js. No editar sw.js a mano.
const VERSION = 'bac13a354236';
const ARCHIVOS = [
  "./",
  "archivos.json",
  "escena/actores.js",
  "escena/bloques.js",
  "escena/cuerpos.js",
  "escena/escena.js",
  "escena/espejo.js",
  "escena/material.js",
  "escena/modelos.js",
  "escena/muros.js",
  "escena/planta.js",
  "escena/rostro.js",
  "juego/__init__.py",
  "juego/datos/__init__.py",
  "juego/datos/decoracion.py",
  "juego/datos/horario.py",
  "juego/datos/iconos3d.py",
  "juego/datos/mapa_patio4.py",
  "juego/datos/objetos.py",
  "juego/datos/rostros.py",
  "juego/datos/textos.py",
  "juego/nucleo/__init__.py",
  "juego/nucleo/acciones.py",
  "juego/nucleo/azar.py",
  "juego/nucleo/botin.py",
  "juego/nucleo/carcel.py",
  "juego/nucleo/fabricacion.py",
  "juego/nucleo/ficha.py",
  "juego/nucleo/fotos.py",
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
  "juego/nucleo/remota.py",
  "juego/nucleo/revisar.py",
  "juego/nucleo/rostros.py",
  "juego/nucleo/rutas.py",
  "juego/nucleo/rutina.py",
  "juego/nucleo/suavizado.py",
  "juego/nucleo/tunel.py",
  "juego/nucleo/vigilancia.py",
  "juego/nucleo/vista.py",
  "juego/principal.py",
  "juego/ui/__init__.py",
  "juego/ui/apodos.py",
  "juego/ui/controles.py",
  "juego/ui/en_linea.py",
  "juego/ui/fondo.py",
  "juego/ui/guardado.py",
  "juego/ui/hud.py",
  "juego/ui/iconos.py",
  "juego/ui/mundo.py",
  "juego/ui/navegador.py",
  "juego/ui/paneles.py",
  "juego/ui/personalizar.py",
  "juego/ui/plano.py",
  "juego/ui/red.py",
  "juego/ui/sonido.py",
  "juego/ui/vistas.py",
  "juego/ui/vistas_grupo.py",
  "juego/ui/vistas_sala.py",
  "manifest.webmanifest",
  "motor/micropython.js",
  "motor/micropython.wasm",
  "motor/peerjs.min.js",
  "motor/three.min.js",
  "pwa/arranque.js",
  "pwa/cascara.css",
  "pwa/estilo.css",
  "pwa/red.js",
  "pwa/sala.css",
  "recursos/bungee-latin-400-normal.woff2",
  "recursos/cuerpos/guardia-juego.glb",
  "recursos/cuerpos/humano.glb",
  "recursos/cuerpos/preso-juego.glb",
  "recursos/iconos/icono-180.png",
  "recursos/iconos/icono-192.png",
  "recursos/iconos/icono-32.png",
  "recursos/iconos/icono-512-maskable.png",
  "recursos/iconos/icono-512.png",
  "recursos/iconos3d.webp",
  "recursos/modelos.bin",
  "recursos/papel.png",
  "recursos/portada.webp",
  "recursos/rubik-latin-500-normal.woff2",
  "recursos/rubik-latin-700-normal.woff2",
  "recursos/tinta.webp"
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
