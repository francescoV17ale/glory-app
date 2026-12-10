/* Glory · Attività tecniche — service worker (funzionamento offline)
   Quando pubblichi una nuova versione: aumenta il numero qui sotto, VER in index.html e "ver" in version.json (tutti uguali). */
const CACHE = "glory-v132";
const FILES = ["./", "index.html", "shared.js", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "pdf.min.mjs", "pdf.worker.min.mjs"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(k => Promise.all(k.filter(x => x !== CACHE && (x.startsWith("glory-v") || x === "glory-share")).map(x => caches.delete(x))))
      .then(() => self.clients.claim())
  );
});

/* Risponde subito dalla copia salvata e intanto scarica l'eventuale versione nuova. */
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  /* «Condividi» è stato tolto: un APK vecchio può ancora mandare qui un file; lo ignoriamo e apriamo l'app */
  if (e.request.method === "POST" && u.pathname.endsWith("/share-target")) {
    e.respondWith(Response.redirect(new URL("./", self.registration.scope).href, 303));
    return;
  }
  if (e.request.method !== "GET") return;
  if (u.origin !== location.origin) return;
  if (e.request.cache === "no-store" || u.pathname.endsWith("version.json")) return; // controllo aggiornamenti: sempre dalla rete
  /* aperta dall'estensione o dal tasto del CRM (?ext=1): prima la versione dalla rete, così è sempre aggiornata */
  if (e.request.mode === "navigate" && u.searchParams.has("ext")) {
    e.respondWith(caches.open(CACHE).then(c => fetch(e.request, { cache: "no-store" })
      .then(r => { if (r && r.ok) { c.put("index.html", r.clone()); return r; } return c.match("index.html").then(h => h || r); })
      .catch(() => c.match("index.html"))));
    return;
  }
  e.respondWith(
    caches.open(CACHE).then(c =>
      c.match(e.request, { ignoreSearch: true }).then(hit => {
        const net = fetch(e.request)
          .then(r => { if (r && r.ok) { c.put(e.request, r.clone()); return r; } return hit || (e.request.mode === "navigate" ? c.match("index.html").then(h => h || r) : r); })
          .catch(() => hit || (e.request.mode === "navigate" ? c.match("index.html") : undefined));
        return hit || net;
      })
    )
  );
});
