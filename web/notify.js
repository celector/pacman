(() => {
  const FEED_URL = "./notifications.json";
  const SEEN_KEY = "eaterman_notif_seen_v1";
  const POLL_MS = 5 * 60 * 1000;
  const btns = document.querySelectorAll("[data-notify]");
  const hints = document.querySelectorAll("[data-notify-hint]");

  function supported() {
    return "Notification" in window && "serviceWorker" in navigator;
  }

  function setHint(text, kind) {
    hints.forEach((el) => {
      el.hidden = !text;
      el.textContent = text || "";
      if (kind) el.dataset.kind = kind;
      else delete el.dataset.kind;
    });
  }

  function loadSeen() {
    try {
      const raw = localStorage.getItem(SEEN_KEY);
      const data = raw ? JSON.parse(raw) : [];
      return new Set(Array.isArray(data) ? data : []);
    } catch {
      return new Set();
    }
  }

  function saveSeen(seen) {
    localStorage.setItem(SEEN_KEY, JSON.stringify([...seen]));
  }

  function refreshButtons() {
    if (!supported()) {
      btns.forEach((btn) => {
        btn.hidden = false;
        btn.disabled = true;
        btn.textContent = "Notifs indisponibles";
      });
      setHint("Ce navigateur ne gère pas les notifications web.", "error");
      return;
    }
    const perm = Notification.permission;
    btns.forEach((btn) => {
      btn.hidden = false;
      btn.disabled = perm === "denied";
      if (perm === "granted") btn.textContent = "Notifs activées";
      else if (perm === "denied") btn.textContent = "Notifs bloquées";
      else btn.textContent = "Activer les notifs";
    });
    if (perm === "granted") {
      setHint("Tu recevras les annonces Eaterman sur cet appareil.");
    } else if (perm === "denied") {
      setHint("Autorise les notifications dans les réglages du navigateur.", "error");
    } else {
      setHint("Active les notifs pour être prévenu des nouveautés.");
    }
  }

  async function getRegistration() {
    return navigator.serviceWorker.ready;
  }

  async function showViaWorker(item) {
    const reg = await getRegistration();
    const payload = {
      title: item.title || "Eaterman",
      options: {
        body: item.body || "",
        icon: "./assets/icon-192.png",
        badge: "./assets/icon-192.png",
        tag: item.tag || item.id || "eaterman",
        renotify: true,
        data: { url: item.url || "./play/index.html", id: item.id || "" },
      },
    };
    if (reg.active) {
      reg.active.postMessage({ type: "SHOW_NOTIFICATION", ...payload });
      return;
    }
    await reg.showNotification(payload.title, payload.options);
  }

  async function fetchFeed() {
    const res = await fetch(`${FEED_URL}?t=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) throw new Error("feed");
    return res.json();
  }

  async function deliverNew(options = {}) {
    if (!supported() || Notification.permission !== "granted") return 0;
    const feed = await fetchFeed();
    const items = Array.isArray(feed.items) ? feed.items : [];
    const seen = loadSeen();
    let sent = 0;
    for (const item of items) {
      if (!item || !item.id || seen.has(item.id)) continue;
      await showViaWorker(item);
      seen.add(item.id);
      sent += 1;
      if (options.oneShot) break;
    }
    saveSeen(seen);
    return sent;
  }

  async function enableNotifications(event) {
    if (event) event.preventDefault();
    if (!supported()) {
      refreshButtons();
      return;
    }
    if (Notification.permission === "denied") {
      refreshButtons();
      return;
    }
    let perm = Notification.permission;
    if (perm !== "granted") {
      perm = await Notification.requestPermission();
    }
    refreshButtons();
    if (perm !== "granted") {
      setHint("Permission refusée — reactive-la dans le navigateur.", "error");
      return;
    }
    try {
      await navigator.serviceWorker.register("./sw.js");
      const sent = await deliverNew();
      if (sent > 0) {
        setHint(`${sent} notification${sent > 1 ? "s" : ""} envoyée${sent > 1 ? "s" : ""}.`);
      } else {
        setHint("Notifs activées. Rien de nouveau pour l'instant.");
      }
    } catch {
      setHint("Impossible d'envoyer la notification.", "error");
    }
  }

  btns.forEach((btn) => btn.addEventListener("click", enableNotifications));
  refreshButtons();

  if (supported() && Notification.permission === "granted") {
    deliverNew().catch(() => {});
    setInterval(() => {
      deliverNew().catch(() => {});
    }, POLL_MS);
  }
})();
