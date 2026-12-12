(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const brand = document.querySelector(".hero__brand");
  const launchBtns = document.querySelectorAll("[data-launch]");
  const statusEls = document.querySelectorAll("[data-launch-status]");

  if (!reduce && brand) {
    let ticking = false;
    window.addEventListener(
      "scroll",
      () => {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(() => {
          const y = Math.min(window.scrollY, 280);
          brand.style.transform = `translateY(${y * 0.12}px)`;
          brand.style.opacity = String(1 - y / 420);
          ticking = false;
        });
      },
      { passive: true }
    );
  }

  function setStatus(text, kind) {
    statusEls.forEach((el) => {
      el.textContent = text || "";
      el.dataset.kind = kind || "";
      el.hidden = !text;
    });
  }

  function setBusy(busy) {
    launchBtns.forEach((btn) => {
      btn.disabled = busy;
      btn.setAttribute("aria-busy", busy ? "true" : "false");
      if (btn.dataset.labelIdle && btn.dataset.labelBusy) {
        btn.textContent = busy ? btn.dataset.labelBusy : btn.dataset.labelIdle;
      }
    });
  }

  async function pollUntilDone() {
    for (let i = 0; i < 90; i += 1) {
      await new Promise((r) => setTimeout(r, 800));
      try {
        const res = await fetch("/api/status", { cache: "no-store" });
        const data = await res.json();
        setStatus(data.message || "", data.status);
        if (data.status === "running") {
          setBusy(false);
          return;
        }
        if (data.status === "error" || data.status === "idle") {
          setBusy(false);
          return;
        }
      } catch {
        setStatus("Serveur injoignable. Lance serve_site.py sur le PC du jeu.", "error");
        setBusy(false);
        return;
      }
    }
    setBusy(false);
  }

  async function launchGame(event) {
    event.preventDefault();
    setBusy(true);
    setStatus("Installation des dépendances…", "installing");
    try {
      const res = await fetch("/api/launch", { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (res.status === 409) {
        setStatus(data.message || "Lancement déjà en cours…", data.status || "installing");
        await pollUntilDone();
        return;
      }
      if (!res.ok) {
        setStatus(data.message || "Impossible de lancer le jeu.", "error");
        setBusy(false);
        return;
      }
      setStatus(data.message || "Installation…", data.status || "installing");
      await pollUntilDone();
    } catch {
      setStatus(
        "Le bouton marche avec serve_site.py. Sinon : pip install -r requirements.txt puis python pacman.py",
        "error"
      );
      setBusy(false);
    }
  }

  launchBtns.forEach((btn) => {
    btn.dataset.labelIdle = btn.textContent.trim();
    btn.dataset.labelBusy = "Installation…";
    btn.addEventListener("click", launchGame);
  });
})();
