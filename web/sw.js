const CACHE = "eaterman-v4";
const ASSETS = [
  "./",
  "./index.html",
  "./installer.html",
  "./play.html",
  "./play/index.html",
  "./styles.css",
  "./script.js",
  "./install.js",
  "./notify.js",
  "./manifest.webmanifest",
  "./assets/icon-192.png",
  "./assets/icon-512.png",
  "./assets/apple-touch-icon.png",
  "./assets/eaterman-hero.jpg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  // Toujours réseau pour le fil de notifications
  if (url.pathname.endsWith("/notifications.json")) {
    event.respondWith(
      fetch(event.request)
        .then((response) => response)
        .catch(() => caches.match(event.request))
    );
    return;
  }
  event.respondWith(
    caches.match(event.request).then((cached) => {
      const fetched = fetch(event.request)
        .then((response) => {
          if (response && response.ok && response.type === "basic") {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put(event.request, copy));
          }
          return response;
        })
        .catch(() => cached);
      return cached || fetched;
    })
  );
});

self.addEventListener("message", (event) => {
  const data = event.data || {};
  if (data.type !== "SHOW_NOTIFICATION") return;
  const title = data.title || "Eaterman";
  const options = data.options || {};
  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const target = (event.notification.data && event.notification.data.url) || "./play/index.html";
  const abs = new URL(target, self.location.href).href;
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      for (const client of list) {
        if ("focus" in client) {
          client.navigate(abs);
          return client.focus();
        }
      }
      if (clients.openWindow) return clients.openWindow(abs);
      return undefined;
    })
  );
});

self.addEventListener("push", (event) => {
  let payload = { title: "Eaterman", body: "Nouvelle annonce Eaterman.", url: "./play/index.html" };
  try {
    if (event.data) {
      const parsed = event.data.json();
      payload = { ...payload, ...parsed };
    }
  } catch {
    try {
      payload.body = event.data ? event.data.text() : payload.body;
    } catch {
      /* ignore */
    }
  }
  event.waitUntil(
    self.registration.showNotification(payload.title || "Eaterman", {
      body: payload.body || "",
      icon: "./assets/icon-192.png",
      badge: "./assets/icon-192.png",
      tag: payload.tag || "eaterman-push",
      data: { url: payload.url || "./play/index.html", id: payload.id || "" },
    })
  );
});
