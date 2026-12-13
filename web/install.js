(() => {
  const installBtns = document.querySelectorAll("[data-install]");
  const hints = document.querySelectorAll("[data-install-hint]");
  let deferredPrompt = null;

  function isIos() {
    return /iphone|ipad|ipod/i.test(navigator.userAgent);
  }

  function isAndroid() {
    return /android/i.test(navigator.userAgent);
  }

  function isStandalone() {
    return (
      window.matchMedia("(display-mode: standalone)").matches ||
      window.navigator.standalone === true
    );
  }

  function setHint(text) {
    hints.forEach((el) => {
      el.hidden = !text;
      el.textContent = text || "";
    });
  }

  function defaultHint() {
    if (isStandalone()) {
      return "Eaterman est déjà installé sur cet appareil.";
    }
    if (isIos()) {
      return "iPhone / iPad : touche Partager ⎋ puis « Sur l'écran d'accueil ».";
    }
    if (isAndroid()) {
      return "Android : touche « Installer l'app », ou menu ⋮ → « Installer l'application » / « Ajouter à l'écran d'accueil ».";
    }
    return "PC : clique « Installer l'app ». Sinon Chrome/Edge → menu ⋮ → Installer Eaterman.";
  }

  function refreshButtons() {
    const installed = isStandalone();
    installBtns.forEach((btn) => {
      btn.hidden = false;
      btn.disabled = installed;
      btn.textContent = installed ? "Déjà installé" : "Installer l'app";
    });
    setHint(defaultHint());
  }

  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredPrompt = e;
    refreshButtons();
    setHint("Prêt : clique « Installer l'app » pour l'ajouter à cet appareil.");
  });

  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    refreshButtons();
    setHint("App installée. Tu peux la lancer depuis l'écran d'accueil ou le menu Démarrer.");
  });

  async function promptInstall(event) {
    event.preventDefault();
    if (isStandalone()) {
      setHint("Eaterman est déjà installé sur cet appareil.");
      return;
    }
    if (deferredPrompt) {
      deferredPrompt.prompt();
      const choice = await deferredPrompt.userChoice;
      deferredPrompt = null;
      if (choice && choice.outcome === "accepted") {
        setHint("Installation acceptée…");
      } else {
        setHint(defaultHint());
      }
      return;
    }
    setHint(defaultHint());
  }

  installBtns.forEach((btn) => btn.addEventListener("click", promptInstall));
  refreshButtons();

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
})();
