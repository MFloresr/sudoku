{% load static %}// Service worker del Sudoku. Guarda solo lo que no es de nadie (estilos, scripts, tipografías e iconos)
// para que la app abra rápido. Las páginas y las partidas llevan datos de cada persona: nunca se guardan.
const CACHE = 'sudoku-v1'
const BASE = ['{% static "css/app.css" %}', '{% static "js/alpine.min.js" %}', '{% static "js/juego.js" %}', '{% static "pwa/icon-192.png" %}', '{% static "favicon.svg" %}']

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(BASE)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((claves) => Promise.all(claves.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  const estatico = url.origin === self.location.origin ? url.pathname.startsWith('{% static "" %}') : /(?:fonts\.googleapis\.com|fonts\.gstatic\.com)$/.test(url.hostname)
  if (!estatico) return // páginas y API: siempre en vivo
  // Archivos estáticos: se sirve lo guardado y se actualiza en segundo plano
  event.respondWith(
    caches.open(CACHE).then((cache) =>
      cache.match(request).then((guardado) => {
        const red = fetch(request)
          .then((respuesta) => {
            if (respuesta.ok || respuesta.type === 'opaque') cache.put(request, respuesta.clone())
            return respuesta
          })
          .catch(() => guardado ?? Response.error())
        return guardado ?? red
      }),
    ),
  )
})
