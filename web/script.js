(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const brand = document.querySelector(".hero__brand");
  const installBtns = [
    document.getElementById("btn-install"),
    document.getElementById("btn-install-2"),
  ].filter(Boolean);
  const hint = document.getElementById("install-hint");
  let deferredPrompt = null;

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

  function showInstall(show) {
    installBtns.forEach((btn) => {
      btn.hidden = !show;
    });
  }

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredPrompt = e;
    showInstall(true);
    if (hint) {
      hint.textContent = "Tu peux installer Eaterman comme application sur cet appareil.";
    }
  });

  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    showInstall(false);
    if (hint) hint.textContent = "App installée sur cet appareil.";
  });

  async function promptInstall() {
    if (!deferredPrompt) {
      if (hint) {
        hint.textContent =
          "Sur Chrome/Edge : menu ⋮ → Installer l'application. Sur iPhone : Partager → Sur l'écran d'accueil.";
      }
      return;
    }
    deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    deferredPrompt = null;
    showInstall(false);
  }

  installBtns.forEach((btn) => btn.addEventListener("click", promptInstall));

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
})();
