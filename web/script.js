(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const brand = document.querySelector(".hero__brand");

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
})();
