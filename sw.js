// Service Worker für die BaSTi-Seite: macht die Seite offline nutzbar.
// Keine Verbindungen zu fremden Servern – es werden nur Dateien dieser Seite zwischengespeichert.
// Bei Änderungen an der Dateiliste die Versionsnummer erhöhen.
const CACHE = 'basti-v1';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png', './favicon-32.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('basti-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Seite selbst: erst Netz (max. 4 s), sonst gespeicherte Kopie. Andere Dateien: erst Kopie, sonst Netz.
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  const isPage = req.mode === 'navigate' || /\/(index\.html)?$/.test(new URL(req.url).pathname);
  if (isPage) {
    const netP = fetch(req, { cache: 'no-cache' }).then(async r => {
      if (r && r.ok) { const c = await caches.open(CACHE); await c.put('./index.html', r.clone()); }
      return r;
    });
    e.waitUntil(netP.then(() => {}, () => {}));
    const timeout = new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), 4000));
    e.respondWith(Promise.race([netP, timeout]).catch(async () =>
      (await caches.match('./index.html')) || (await caches.match('./')) || netP));
  } else {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req)));
  }
});
