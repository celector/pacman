(() => {
  const COLS = 19;
  const ROWS = 19;
  const CELL = 22;
  const canvas = document.getElementById("game");
  const ctx = canvas.getContext("2d");
  const scoreEl = document.getElementById("score");
  const livesEl = document.getElementById("lives");
  const overlay = document.getElementById("overlay");
  const overlayTitle = document.getElementById("overlay-title");
  const overlayText = document.getElementById("overlay-text");
  const btnStart = document.getElementById("btn-start");
  const btnRestart = document.getElementById("btn-restart");
  const btnInstall = document.getElementById("btn-install");

  // 0 path, 1 wall — classique compact
  const MAZE = [
    "1111111111111111111",
    "1000000001000000001",
    "1011110101010111101",
    "1000000000000000001",
    "1010111110111101101",
    "1000100001000010001",
    "1110101110111010111",
    "1000001000001000001",
    "1011101011101011101",
    "1000001000001000001",
    "1110101110111010111",
    "1000100001000010001",
    "1010111110111101101",
    "1000000000000000001",
    "1011110101010111101",
    "1000000001000000001",
    "1011111110111111101",
    "1000000000000000001",
    "1111111111111111111",
  ].map((row) => row.split("").map(Number));

  const DIRS = {
    up: { x: 0, y: -1 },
    down: { x: 0, y: 1 },
    left: { x: -1, y: 0 },
    right: { x: 1, y: 0 },
  };

  let dots = [];
  let player;
  let ghosts;
  let score = 0;
  let lives = 3;
  let running = false;
  let mouth = 0;
  let deferredPrompt = null;
  let lastTs = 0;
  let acc = 0;
  const STEP_MS = 140;

  function walkable(x, y) {
    if (y < 0 || y >= ROWS || x < 0 || x >= COLS) return false;
    return MAZE[y][x] === 0;
  }

  function resetDots() {
    dots = [];
    for (let y = 0; y < ROWS; y += 1) {
      for (let x = 0; x < COLS; x += 1) {
        if (MAZE[y][x] === 0) {
          if ((x === 9 && y === 15) || (x === 1 && y === 1) || (x === 17 && y === 1) || (x === 1 && y === 17) || (x === 17 && y === 17)) {
            dots.push({ x, y, power: true });
          } else if (!(x === 9 && y === 9)) {
            dots.push({ x, y, power: false });
          }
        }
      }
    }
  }

  function spawn() {
    player = { x: 9, y: 15, dir: DIRS.left, next: null, power: 0 };
    ghosts = [
      { x: 9, y: 9, dir: DIRS.up, color: "#2ad4ff" },
      { x: 8, y: 9, dir: DIRS.left, color: "#ff7ab8" },
      { x: 10, y: 9, dir: DIRS.right, color: "#ff9a3c" },
      { x: 9, y: 8, dir: DIRS.up, color: "#ff4d4d" },
    ];
  }

  function showOverlay(title, text, startLabel) {
    overlay.hidden = false;
    overlayTitle.textContent = title;
    overlayText.textContent = text;
    btnStart.textContent = startLabel || "Jouer";
  }

  function hideOverlay() {
    overlay.hidden = true;
  }

  function updateHud() {
    scoreEl.textContent = String(score);
    livesEl.textContent = String(lives);
  }

  function tryTurn(entity, dir) {
    const nx = entity.x + dir.x;
    const ny = entity.y + dir.y;
    if (walkable(nx, ny)) entity.dir = dir;
  }

  function stepEntity(entity) {
    const nx = entity.x + entity.dir.x;
    const ny = entity.y + entity.dir.y;
    if (walkable(nx, ny)) {
      entity.x = nx;
      entity.y = ny;
      return;
    }
    const options = Object.values(DIRS).filter((d) => walkable(entity.x + d.x, entity.y + d.y));
    if (options.length) {
      entity.dir = options[Math.floor(Math.random() * options.length)];
      entity.x += entity.dir.x;
      entity.y += entity.dir.y;
    }
  }

  function chaseStep(ghost) {
    if (Math.random() < 0.7) {
      const dx = player.x - ghost.x;
      const dy = player.y - ghost.y;
      const preferred =
        Math.abs(dx) > Math.abs(dy)
          ? dx > 0
            ? DIRS.right
            : DIRS.left
          : dy > 0
            ? DIRS.down
            : DIRS.up;
      tryTurn(ghost, preferred);
    }
    stepEntity(ghost);
  }

  function eatDots() {
    const idx = dots.findIndex((d) => d.x === player.x && d.y === player.y);
    if (idx < 0) return;
    const dot = dots[idx];
    dots.splice(idx, 1);
    score += dot.power ? 50 : 10;
    if (dot.power) player.power = 40;
    updateHud();
    if (!dots.length) {
      running = false;
      showOverlay("Niveau clear !", `Score ${score}. Encore une partie ?`, "Rejouer");
    }
  }

  function collide() {
    for (const g of ghosts) {
      if (g.x === player.x && g.y === player.y) {
        if (player.power > 0) {
          g.x = 9;
          g.y = 9;
          score += 200;
          updateHud();
        } else {
          lives -= 1;
          updateHud();
          if (lives <= 0) {
            running = false;
            showOverlay("Game over", `Score final ${score}.`, "Rejouer");
          } else {
            spawn();
          }
        }
        return;
      }
    }
  }

  function tick() {
    mouth = (mouth + 1) % 8;
    if (player.next) {
      tryTurn(player, player.next);
      player.next = null;
    }
    stepEntity(player);
    if (player.power > 0) player.power -= 1;
    eatDots();
    ghosts.forEach(chaseStep);
    collide();
  }

  function draw() {
    ctx.fillStyle = "#04080e";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    for (let y = 0; y < ROWS; y += 1) {
      for (let x = 0; x < COLS; x += 1) {
        if (MAZE[y][x] === 1) {
          ctx.fillStyle = "#1a5cff";
          ctx.fillRect(x * CELL + 1, y * CELL + 1, CELL - 2, CELL - 2);
        }
      }
    }

    for (const d of dots) {
      ctx.fillStyle = d.power ? "#ffe600" : "#f3f0e6";
      const r = d.power ? 5 : 2.2;
      ctx.beginPath();
      ctx.arc(d.x * CELL + CELL / 2, d.y * CELL + CELL / 2, r, 0, Math.PI * 2);
      ctx.fill();
    }

    // player hexagon-ish circle with mouth
    const px = player.x * CELL + CELL / 2;
    const py = player.y * CELL + CELL / 2;
    const open = mouth < 4;
    let start = 0.25 * Math.PI;
    let end = 1.75 * Math.PI;
    if (player.dir === DIRS.right) {
      start = open ? 0.25 * Math.PI : 0.05 * Math.PI;
      end = open ? 1.75 * Math.PI : 1.95 * Math.PI;
    } else if (player.dir === DIRS.left) {
      start = open ? 1.25 * Math.PI : 1.05 * Math.PI;
      end = open ? 0.75 * Math.PI : 0.95 * Math.PI;
    } else if (player.dir === DIRS.up) {
      start = open ? 1.75 * Math.PI : 1.55 * Math.PI;
      end = open ? 1.25 * Math.PI : 1.45 * Math.PI;
    } else {
      start = open ? 0.75 * Math.PI : 0.55 * Math.PI;
      end = open ? 0.25 * Math.PI : 0.45 * Math.PI;
    }
    ctx.fillStyle = player.power > 0 ? "#fff36a" : "#ffe600";
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.arc(px, py, CELL * 0.38, start, end, false);
    ctx.closePath();
    ctx.fill();

    for (const g of ghosts) {
      const gx = g.x * CELL + CELL / 2;
      const gy = g.y * CELL + CELL / 2;
      ctx.fillStyle = player.power > 0 ? "#3a6cff" : g.color;
      ctx.beginPath();
      ctx.arc(gx, gy - 2, CELL * 0.32, Math.PI, 0);
      ctx.lineTo(gx + CELL * 0.32, gy + CELL * 0.28);
      ctx.lineTo(gx + CELL * 0.1, gy + CELL * 0.16);
      ctx.lineTo(gx, gy + CELL * 0.28);
      ctx.lineTo(gx - CELL * 0.1, gy + CELL * 0.16);
      ctx.lineTo(gx - CELL * 0.32, gy + CELL * 0.28);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = "#071018";
      ctx.beginPath();
      ctx.arc(gx - 3.5, gy - 3, 2, 0, Math.PI * 2);
      ctx.arc(gx + 3.5, gy - 3, 2, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function loop(ts) {
    if (!running) {
      draw();
      return;
    }
    if (!lastTs) lastTs = ts;
    acc += ts - lastTs;
    lastTs = ts;
    while (acc >= STEP_MS) {
      tick();
      acc -= STEP_MS;
    }
    draw();
    requestAnimationFrame(loop);
  }

  function startGame(resetScore) {
    if (resetScore) {
      score = 0;
      lives = 3;
    }
    resetDots();
    spawn();
    updateHud();
    hideOverlay();
    running = true;
    lastTs = 0;
    acc = 0;
    requestAnimationFrame(loop);
  }

  function queueDir(name) {
    const dir = DIRS[name];
    if (!dir) return;
    if (!running) return;
    player.next = dir;
    tryTurn(player, dir);
  }

  window.addEventListener("keydown", (e) => {
    const map = {
      ArrowUp: "up",
      ArrowDown: "down",
      ArrowLeft: "left",
      ArrowRight: "right",
      w: "up",
      s: "down",
      a: "left",
      d: "right",
    };
    const name = map[e.key] || map[e.key.toLowerCase()];
    if (!name) return;
    e.preventDefault();
    queueDir(name);
  });

  document.querySelectorAll(".pad [data-dir]").forEach((btn) => {
    const fire = (ev) => {
      ev.preventDefault();
      queueDir(btn.dataset.dir);
    };
    btn.addEventListener("pointerdown", fire);
  });

  let touchStart = null;
  canvas.addEventListener(
    "touchstart",
    (e) => {
      const t = e.changedTouches[0];
      touchStart = { x: t.clientX, y: t.clientY };
    },
    { passive: true }
  );
  canvas.addEventListener(
    "touchend",
    (e) => {
      if (!touchStart) return;
      const t = e.changedTouches[0];
      const dx = t.clientX - touchStart.x;
      const dy = t.clientY - touchStart.y;
      touchStart = null;
      if (Math.hypot(dx, dy) < 24) return;
      if (Math.abs(dx) > Math.abs(dy)) queueDir(dx > 0 ? "right" : "left");
      else queueDir(dy > 0 ? "down" : "up");
    },
    { passive: true }
  );

  btnStart.addEventListener("click", () => startGame(true));
  btnRestart.addEventListener("click", () => startGame(true));

  // PWA install
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredPrompt = e;
    btnInstall.hidden = false;
  });

  btnInstall.addEventListener("click", async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    deferredPrompt = null;
    btnInstall.hidden = true;
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  resetDots();
  spawn();
  updateHud();
  draw();
  showOverlay("Eaterman", "Mange les orbes. Évite les fantômes. Flèches, swipe ou pad.", "Jouer");
})();
