"""Fonds animés haute qualité des écrans du jeu (bases atmosphériques pré-rendues + halos lumineux)."""

import math
import pygame

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    np = None
    _HAS_NUMPY = False

from game.constants import (
    BLUE,
    GAME_TITLE,
    GHOST_ORANGE,
    GHOST_PINK,
    MAX_ACCOUNTS_PER_PC,
    MUNCHER_TEAL,
    RED,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    draw_hunter_body,
    draw_muncher_body,
)
from game.assets import get_game_font

# ——— Palettes et caches ———

_BG_THEMES = {
    "menu": ((5, 8, 24), (10, 22, 62), (0, 125, 255), (90, 215, 255)),
    "start": ((10, 6, 28), (28, 10, 56), (165, 80, 235), (120, 235, 255)),
    "shop": ((22, 10, 4), (58, 28, 8), (225, 145, 35), (255, 220, 100)),
    "boutique": ((18, 5, 30), (54, 12, 82), (195, 75, 240), (255, 185, 255)),
    "poche": ((3, 18, 15), (8, 50, 38), (30, 195, 130), (140, 255, 200)),
    "inventory": ((7, 11, 26), (16, 28, 62), (80, 140, 240), (155, 210, 255)),
    "pass": ((24, 11, 3), (62, 26, 6), (245, 135, 25), (255, 220, 95)),
    "music": ((7, 6, 26), (18, 12, 58), (55, 145, 255), (210, 110, 255)),
    "creative": ((2, 16, 28), (6, 42, 58), (0, 230, 200), (130, 255, 240)),
    "ranked": ((18, 5, 30), (48, 10, 68), (185, 65, 245), (255, 195, 90)),
    "trophy": ((20, 14, 4), (52, 36, 8), (225, 175, 35), (255, 235, 125)),
    "settings": ((10, 14, 22), (24, 32, 48), (95, 135, 180), (175, 215, 245)),
    "tutorial": ((4, 12, 28), (10, 36, 78), (30, 155, 255), (130, 225, 255)),
    "rewards": ((4, 24, 18), (9, 54, 34), (25, 205, 120), (255, 218, 98)),
    "defis": ((3, 18, 14), (8, 48, 32), (50, 220, 150), (120, 190, 255)),
    "perso": ((18, 4, 28), (72, 18, 68), (255, 70, 180), (120, 230, 255)),
    "play": ((10, 6, 24), (36, 10, 48), (235, 65, 95), (90, 200, 255)),
}

_PAGE_BG_GRADIENTS = {}
_THEME_BASE_CACHE = {}
_GLOW_CACHE = {}
_REWARDS_BG_BASE_CACHE = None

# Configuration des bases atmosphériques pré-rendues (dégradé 3 tons + nébuleuse + lumières + motif)
_THEME_SPECS = {
    "menu": {
        "stops": ((1, 3, 16), (6, 16, 48), (2, 6, 22)),
        "nebula": (55, 140, 255),
        "glows": (
            (0.50, 0.40, 0.62, (25, 200, 255), 0.48),
            (0.12, 0.16, 0.44, (130, 50, 255), 0.34),
            (0.88, 0.22, 0.40, (0, 170, 255), 0.30),
            (0.50, 0.86, 0.40, (40, 240, 210), 0.22),
            (0.78, 0.72, 0.36, (255, 90, 180), 0.14),
        ),
        "pattern": "hex", "pat_col": (100, 210, 255, 22), "vig": 0.55,
    },
    "start": {
        "stops": ((8, 5, 24), (22, 10, 52), (6, 8, 28)),
        "nebula": (140, 65, 215),
        "glows": ((0.50, 0.26, 0.46, (85, 210, 245), 0.24), (0.20, 0.72, 0.42, (195, 70, 220), 0.26), (0.82, 0.62, 0.38, (70, 110, 255), 0.24)),
        "pattern": "waves", "pat_col": (160, 120, 255, 16), "vig": 0.50,
    },
    "shop": {
        "stops": ((26, 10, 5), (56, 26, 9), (18, 8, 4)),
        "nebula": (210, 125, 30),
        "glows": ((0.50, 0.24, 0.48, (255, 195, 70), 0.32), (0.16, 0.74, 0.36, (220, 85, 35), 0.22), (0.84, 0.74, 0.36, (255, 175, 45), 0.22)),
        "pattern": "artdeco", "pat_col": (255, 205, 95, 16), "vig": 0.46,
    },
    "boutique": {
        "stops": ((20, 5, 32), (52, 12, 78), (14, 4, 26)),
        "nebula": (190, 70, 230),
        "glows": ((0.50, 0.52, 0.48, (195, 85, 255), 0.30), (0.22, 0.20, 0.34, (255, 185, 75), 0.20), (0.82, 0.80, 0.36, (0, 210, 255), 0.20)),
        "pattern": "waves", "pat_col": (220, 130, 255, 17), "vig": 0.46,
    },
    "poche": {
        "stops": ((2, 12, 10), (8, 48, 36), (4, 22, 18)),
        "nebula": (28, 215, 150),
        "glows": (
            (0.50, 0.36, 0.58, (255, 210, 80), 0.38),
            (0.14, 0.70, 0.42, (20, 240, 175), 0.30),
            (0.86, 0.72, 0.40, (55, 255, 160), 0.28),
            (0.50, 0.88, 0.36, (90, 255, 210), 0.18),
            (0.22, 0.22, 0.34, (255, 180, 60), 0.16),
        ),
        "pattern": "artdeco", "pat_col": (120, 255, 190, 20), "vig": 0.52,
    },
    "inventory": {
        "stops": ((6, 10, 24), (15, 28, 58), (6, 10, 26)),
        "nebula": (60, 125, 225),
        "glows": ((0.50, 0.46, 0.48, (70, 145, 245), 0.26), (0.14, 0.20, 0.34, (130, 80, 235), 0.18), (0.86, 0.82, 0.36, (40, 215, 215), 0.20)),
        "pattern": "circuit", "pat_col": (115, 175, 255, 17), "vig": 0.48,
    },
    "pass": {
        "stops": ((28, 10, 4), (66, 26, 7), (18, 7, 4)),
        "nebula": (240, 120, 25),
        "glows": ((0.50, 0.16, 0.54, (255, 205, 70), 0.38), (0.18, 0.68, 0.38, (255, 95, 30), 0.24), (0.82, 0.68, 0.38, (255, 170, 45), 0.24)),
        "pattern": "artdeco", "pat_col": (255, 195, 85, 18), "vig": 0.44,
    },
    "music": {
        "stops": ((7, 6, 26), (20, 12, 60), (6, 8, 28)),
        "nebula": (95, 65, 220),
        "glows": ((0.22, 0.24, 0.42, (0, 195, 255), 0.26), (0.78, 0.28, 0.42, (220, 65, 195), 0.26), (0.50, 0.86, 0.48, (65, 140, 255), 0.30)),
        "pattern": "waves", "pat_col": (110, 175, 255, 17), "vig": 0.45,
    },
    "creative": {
        "stops": ((2, 14, 26), (6, 44, 60), (3, 18, 28)),
        "nebula": (10, 210, 195),
        "glows": (
            (0.50, 0.34, 0.52, (0, 235, 210), 0.30),
            (0.16, 0.78, 0.40, (55, 150, 255), 0.24),
            (0.86, 0.20, 0.38, (90, 255, 175), 0.22),
            (0.78, 0.72, 0.34, (255, 120, 210), 0.14),
        ),
        "pattern": "blueprint", "pat_col": (70, 245, 220, 22), "vig": 0.40,
    },
    "ranked": {
        "stops": ((18, 4, 30), (46, 10, 68), (12, 4, 24)),
        "nebula": (175, 45, 225),
        "glows": ((0.50, 0.26, 0.50, (215, 70, 255), 0.32), (0.16, 0.72, 0.38, (255, 170, 50), 0.22), (0.84, 0.72, 0.38, (255, 65, 135), 0.22)),
        "pattern": "hex", "pat_col": (215, 130, 255, 17), "vig": 0.48,
    },
    "trophy": {
        "stops": ((20, 14, 5), (54, 36, 10), (14, 10, 4)),
        "nebula": (225, 170, 35),
        "glows": ((0.50, 0.16, 0.54, (255, 225, 95), 0.36), (0.20, 0.76, 0.38, (210, 135, 30), 0.22), (0.80, 0.76, 0.38, (255, 200, 70), 0.22)),
        "pattern": "artdeco", "pat_col": (255, 220, 110, 18), "vig": 0.46,
    },
    "settings": {
        "stops": ((6, 10, 20), (18, 28, 48), (5, 9, 18)),
        "nebula": (110, 165, 230),
        "glows": (
            (0.50, 0.28, 0.52, (100, 190, 255), 0.36),
            (0.14, 0.78, 0.40, (70, 130, 210), 0.26),
            (0.88, 0.24, 0.38, (140, 200, 255), 0.26),
            (0.50, 0.82, 0.34, (180, 160, 255), 0.16),
        ),
        "pattern": "hex", "pat_col": (120, 180, 235, 12), "vig": 0.50,
    },
    "tutorial": {
        "stops": ((4, 12, 28), (10, 38, 82), (4, 14, 34)),
        "nebula": (40, 155, 245),
        "glows": ((0.50, 0.30, 0.50, (55, 185, 255), 0.30), (0.18, 0.78, 0.36, (40, 230, 210), 0.22), (0.84, 0.72, 0.36, (110, 120, 255), 0.22)),
        "pattern": "circuit", "pat_col": (115, 205, 255, 18), "vig": 0.44,
    },
    "rewards": {
        "stops": ((2, 16, 12), (8, 48, 30), (4, 22, 16)),
        "nebula": (28, 200, 120),
        "glows": (
            (0.50, 0.16, 0.50, (255, 215, 85), 0.40),
            (0.18, 0.62, 0.40, (40, 230, 150), 0.28),
            (0.82, 0.62, 0.40, (255, 170, 55), 0.26),
            (0.50, 0.88, 0.34, (90, 255, 190), 0.18),
        ),
        "pattern": "artdeco", "pat_col": (110, 240, 170, 15), "vig": 0.50,
    },
    "defis": {
        "stops": ((2, 14, 10), (6, 42, 28), (3, 18, 14)),
        "nebula": (40, 200, 130),
        "glows": (
            (0.50, 0.22, 0.52, (70, 230, 160), 0.38),
            (0.16, 0.68, 0.40, (90, 170, 255), 0.24),
            (0.84, 0.66, 0.38, (180, 100, 255), 0.22),
            (0.50, 0.90, 0.32, (255, 210, 80), 0.14),
        ),
        "pattern": "circuit", "pat_col": (90, 230, 160, 16), "vig": 0.50,
    },
    "perso": {
        "stops": ((14, 2, 24), (68, 12, 62), (10, 4, 28)),
        "nebula": (255, 70, 180),
        "glows": (
            (0.50, 0.18, 0.55, (255, 90, 190), 0.42),
            (0.16, 0.40, 0.42, (80, 190, 255), 0.32),
            (0.84, 0.42, 0.42, (255, 170, 70), 0.28),
            (0.50, 0.86, 0.40, (180, 90, 255), 0.24),
        ),
        "pattern": "hex", "pat_col": (255, 130, 210, 22), "vig": 0.48,
    },
    "play": {
        "stops": ((4, 2, 18), (28, 8, 52), (8, 4, 30)),
        "nebula": (200, 50, 160),
        "glows": (
            (0.50, 0.34, 0.58, (255, 70, 140), 0.42),
            (0.18, 0.18, 0.40, (70, 140, 255), 0.30),
            (0.84, 0.20, 0.40, (190, 70, 255), 0.28),
            (0.50, 0.72, 0.36, (255, 160, 80), 0.18),
        ),
        "pattern": "hex", "pat_col": (150, 120, 255, 18), "vig": 0.50,
    },
}


# ——— Primitives de rendu haute qualité (halos additifs, bases NumPy, motifs) ———

def _get_glow_sprite(color, radius):
    """Halo radial gaussien pré-rendu (lissé, utilisé pour de vrais effets de bloom néon)."""
    r = max(8, int(radius))
    # Quantifie légèrement pour réutiliser le cache au maximum
    rq = ((r + 3) // 4) * 4
    key = (int(color[0]), int(color[1]), int(color[2]), rq)
    surf = _GLOW_CACHE.get(key)
    if surf is not None:
        return surf
    size = rq * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    if _HAS_NUMPY:
        ys, xs = np.mgrid[-rq:rq, -rq:rq]
        dist = np.sqrt(xs * xs + ys * ys) / float(rq)
        falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.35
        rgba = np.zeros((size, size, 4), dtype=np.uint8)
        rgba[:, :, 0] = key[0]
        rgba[:, :, 1] = key[1]
        rgba[:, :, 2] = key[2]
        rgba[:, :, 3] = np.clip(falloff * 255.0, 0, 255).astype(np.uint8)
        # pygame.surfarray attend (w, h, 4)
        buf = np.transpose(rgba, (1, 0, 2)).copy()
        surf = pygame.image.frombuffer(buf.tobytes(), (size, size), "RGBA").convert_alpha()
    else:
        for step in range(rq, 2, -max(2, rq // 12)):
            f = (1.0 - step / float(rq)) ** 2.0
            pygame.draw.circle(surf, (key[0], key[1], key[2], int(200 * f)), (rq, rq), step)
    if len(_GLOW_CACHE) > 220:
        _GLOW_CACHE.clear()
    _GLOW_CACHE[key] = surf
    return surf


def _blit_glow(screen, cx, cy, color, radius, alpha=120):
    """Dessine un vrai halo lumineux centré en (cx, cy)."""
    spr = _get_glow_sprite(color, radius)
    if alpha < 255:
        spr = spr.copy()
        spr.set_alpha(max(0, min(255, int(alpha))))
    screen.blit(spr, spr.get_rect(center=(int(cx), int(cy))))


def _draw_pattern_overlay(surf, kind, color):
    """Dessine une texture architecturale subtile sur la base pré-rendue."""
    w, h = surf.get_size()
    pat = pygame.Surface((w, h), pygame.SRCALPHA)
    r, g, b, a = color
    if kind == "hex":
        rad = 26
        dx = int(rad * 1.5)
        dy = int(rad * math.sqrt(3))
        for col_i, x in enumerate(range(-rad, w + rad * 2, dx)):
            y_off = (dy // 2) if (col_i % 2) else 0
            for y in range(-dy + y_off, h + dy, dy):
                pts = [
                    (x + int(rad * math.cos(math.radians(60 * k))),
                     y + int(rad * math.sin(math.radians(60 * k))))
                    for k in range(6)
                ]
                pygame.draw.polygon(pat, (r, g, b, a), pts, 1)
    elif kind == "artdeco":
        step = 44
        for gx in range(-step, w + step, step):
            for gy in range(-step, h + step, step):
                ox = gx + ((gy // step) % 2) * (step // 2)
                pts = ((ox, gy - 15), (ox + 15, gy), (ox, gy + 15), (ox - 15, gy))
                pygame.draw.polygon(pat, (r, g, b, a), pts, 1)
                pygame.draw.circle(pat, (r, g, b, min(255, a + 12)), (ox, gy - 15), 1)
    elif kind == "blueprint":
        minor = 24
        major = 96
        for x in range(0, w, minor):
            is_maj = (x % major == 0)
            pygame.draw.line(pat, (r, g, b, a + (14 if is_maj else -4)), (x, 0), (x, h), 1)
        for y in range(0, h, minor):
            is_maj = (y % major == 0)
            pygame.draw.line(pat, (r, g, b, a + (14 if is_maj else -4)), (0, y), (w, y), 1)
        for x in range(major, w, major):
            for y in range(major, h, major):
                pygame.draw.line(pat, (r, g, b, min(255, a + 28)), (x - 5, y), (x + 5, y), 1)
                pygame.draw.line(pat, (r, g, b, min(255, a + 28)), (x, y - 5), (x, y + 5), 1)
    elif kind == "circuit":
        step = 56
        for x in range(28, w, step):
            for y in range(28, h, step):
                pygame.draw.circle(pat, (r, g, b, min(255, a + 10)), (x, y), 2)
                if (x + y) % (step * 2) == 0:
                    pygame.draw.lines(pat, (r, g, b, a), False, [(x, y), (x + 22, y), (x + 34, y + 12), (x + step, y + 12)], 1)
                else:
                    pygame.draw.line(pat, (r, g, b, max(6, a - 4)), (x, y), (x, y + step // 2), 1)
    elif kind == "waves":
        for row in range(12):
            base_y = int(30 + row * (h / 11.5))
            pts = []
            for x in range(0, w + 16, 16):
                y = base_y + int(math.sin(x * 0.014 + row * 0.85) * 14 + math.cos(x * 0.007 - row * 0.4) * 8)
                pts.append((x, y))
            pygame.draw.lines(pat, (r, g, b, a), False, pts, 1)
    surf.blit(pat, (0, 0))


def _get_rich_base(theme):
    """Base atmosphérique HD pré-rendue avec NumPy (dégradé 3 tons + nébuleuse + lumières + motif + vignette)."""
    theme = theme if theme in _THEME_SPECS else "menu"
    cached = _THEME_BASE_CACHE.get(theme)
    if cached is not None:
        return cached

    spec = _THEME_SPECS[theme]
    w, h = WINDOW_WIDTH, WINDOW_HEIGHT

    if _HAS_NUMPY:
        top, mid, bot = [np.array(c, dtype=np.float32) for c in spec["stops"]]
        y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

        # Dégradé velouté 3 points + subtile variation diagonale
        diag = np.clip(y * 0.88 + x * 0.12, 0.0, 1.0)
        upper = np.clip(diag / 0.48, 0.0, 1.0)[:, :, None]
        lower = np.clip((diag - 0.48) / 0.52, 0.0, 1.0)[:, :, None]
        img = np.where(
            diag[:, :, None] < 0.48,
            top * (1.0 - upper) + mid * upper,
            mid * (1.0 - lower) + bot * lower,
        )

        # Nébuleuse atmosphérique douce multi-octaves (évite tout fond plat)
        seed_phase = sum(ord(ch) for ch in theme) * 0.37
        neb = (
            0.50 * np.sin(x * 5.2 + y * 3.8 + seed_phase)
            + 0.30 * np.cos(x * 8.4 - y * 6.2 + seed_phase * 1.7)
            + 0.20 * np.sin((x + y) * 11.5 - seed_phase)
        )
        neb = np.clip((neb + 1.0) * 0.5, 0.0, 1.0) ** 1.8
        neb_col = np.array(spec["nebula"], dtype=np.float32)
        img += neb[:, :, None] * neb_col * 0.14

        # Halos de lumière ambiante radiaux
        for gx, gy, rad, col, strength in spec["glows"]:
            dx = (x - gx)
            dy = (y - gy)
            dist = np.sqrt(dx * dx + dy * dy) / max(0.08, rad)
            fall = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1
            img += fall[:, :, None] * np.array(col, dtype=np.float32) * strength

        # Vignette radiale cinématographique (renforce le contraste central)
        vx = (x - 0.5) * 2.0
        vy = (y - 0.5) * 2.0
        v_dist = np.sqrt(vx * vx + vy * vy)
        v_mask = 1.0 - spec["vig"] * np.clip((v_dist - 0.52) / 0.92, 0.0, 1.0) ** 1.7
        img *= v_mask[:, :, None]

        rgb = np.clip(img, 0, 255).astype(np.uint8)
        surf = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))
    else:
        surf = pygame.Surface((w, h))
        top, mid, bot = spec["stops"]
        for row in range(0, h, 2):
            k = row / max(1, h - 1)
            if k < 0.5:
                u = k * 2.0
                col = tuple(int(top[i] + (mid[i] - top[i]) * u) for i in range(3))
            else:
                u = (k - 0.5) * 2.0
                col = tuple(int(mid[i] + (bot[i] - mid[i]) * u) for i in range(3))
            pygame.draw.line(surf, col, (0, row), (w, row), 2)

    _draw_pattern_overlay(surf, spec["pattern"], spec["pat_col"])

    # Faisceau de lumière douce sur la tranche haute (finition verre/arcade)
    top_sheen = pygame.Surface((w, 60), pygame.SRCALPHA)
    for row in range(60):
        a = int(22 * (1.0 - row / 60.0) ** 2)
        pygame.draw.line(top_sheen, (255, 255, 255, a), (0, row), (w, row))
    surf.blit(top_sheen, (0, 0))

    _THEME_BASE_CACHE[theme] = surf
    return surf


def _get_page_bg_gradient(theme):
    """Compatibilité : retourne la base pré-rendue du thème."""
    surf = _PAGE_BG_GRADIENTS.get(theme)
    if surf is not None:
        return surf
    surf = _get_rich_base(theme)
    _PAGE_BG_GRADIENTS[theme] = surf
    return surf


def _get_rewards_bg_base():
    """Base pré-rendue haute qualité pour l'écran Récompenses."""
    global _REWARDS_BG_BASE_CACHE
    if _REWARDS_BG_BASE_CACHE is not None:
        return _REWARDS_BG_BASE_CACHE
    _REWARDS_BG_BASE_CACHE = _get_rich_base("rewards")
    return _REWARDS_BG_BASE_CACHE


def _draw_neon_arc(surface, color, center, radius, start, end, width=3, glow_alpha=55):
    """Arc néon en 2 couches (halo externe doux + cœur lumineux)."""
    cx, cy = int(center[0]), int(center[1])
    r = max(4, int(radius))
    rect = (cx - r, cy - r, r * 2, r * 2)
    pygame.draw.arc(surface, (*color, glow_alpha), rect, start, end, width + 5)
    pygame.draw.arc(surface, (*color, min(255, glow_alpha + 110)), rect, start, end, width)


def _draw_god_rays(screen, cx, cy, t, count, col_a, col_b, length=460, spread=0.10, speed=0.14):
    """Faisceaux lumineux volumétriques rotatifs."""
    rays = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(count):
        ang = t * speed + i * (math.pi * 2 / count)
        col = col_a if i % 2 == 0 else col_b
        p1 = (cx + math.cos(ang - spread) * length, cy + math.sin(ang - spread) * length)
        p2 = (cx + math.cos(ang + spread) * length, cy + math.sin(ang + spread) * length)
        pygame.draw.polygon(rays, col, ((cx, cy), p1, p2))
    screen.blit(rays, (0, 0))


def _draw_crystal_diamond(screen, cx, cy, rx, ry, col, highlight=WHITE, alpha=210):
    """Diamant / cristal à facettes translucide avec reflet."""
    w, h = rx * 2 + 8, ry * 2 + 8
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    ox, oy = w // 2, h // 2
    outer = ((ox, oy - ry), (ox + rx, oy), (ox, oy + ry), (ox - rx, oy))
    top_f = ((ox, oy - ry), (ox + int(rx * 0.55), oy - int(ry * 0.12)), (ox, oy + int(ry * 0.15)), (ox - int(rx * 0.55), oy - int(ry * 0.12)))
    pygame.draw.polygon(s, (*col, alpha), outer)
    pygame.draw.polygon(s, (*highlight, min(255, int(alpha * 0.55))), top_f)
    pygame.draw.polygon(s, (*highlight, min(255, alpha + 30)), outer, 1)
    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))


def _draw_cogwheel(screen, cx, cy, outer_r, teeth, angle, color, rim_color):
    """Roue dentée mécanique précise (dents trapézoïdales, rayons internes et moyeu)."""
    pts = []
    inner_r = outer_r * 0.78
    step = (math.pi * 2) / teeth
    for i in range(teeth):
        a0 = angle + i * step
        a1 = a0 + step * 0.18
        a2 = a0 + step * 0.42
        a3 = a0 + step * 0.60
        pts.append((cx + int(math.cos(a0) * inner_r), cy + int(math.sin(a0) * inner_r)))
        pts.append((cx + int(math.cos(a1) * outer_r), cy + int(math.sin(a1) * outer_r)))
        pts.append((cx + int(math.cos(a2) * outer_r), cy + int(math.sin(a2) * outer_r)))
        pts.append((cx + int(math.cos(a3) * inner_r), cy + int(math.sin(a3) * inner_r)))
    layer = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.polygon(layer, (*color, 95), pts)
    pygame.draw.polygon(layer, (*rim_color, 175), pts, 2)
    pygame.draw.circle(layer, (*color, 45), (int(cx), int(cy)), int(inner_r * 0.76))
    pygame.draw.circle(layer, (*rim_color, 160), (int(cx), int(cy)), int(inner_r * 0.72), 2)
    # 4 rayons internes
    for k in range(4):
        a = angle + k * (math.pi / 2)
        pygame.draw.line(
            layer, (*rim_color, 130),
            (cx + int(math.cos(a) * inner_r * 0.24), cy + int(math.sin(a) * inner_r * 0.24)),
            (cx + int(math.cos(a) * inner_r * 0.72), cy + int(math.sin(a) * inner_r * 0.72)),
            3,
        )
    pygame.draw.circle(layer, (*rim_color, 195), (int(cx), int(cy)), max(5, int(inner_r * 0.26)), 2)
    pygame.draw.circle(layer, (14, 20, 32, 220), (int(cx), int(cy)), max(3, int(inner_r * 0.16)))
    screen.blit(layer, (0, 0))


# ——— Icônes décoratives partagées ———

def _draw_bg_star(screen, x, y, radius, color):
    pts = []
    for i in range(5):
        a = (i * 2 * math.pi / 5) - math.pi / 2
        pts.append((x + int(radius * math.cos(a)), y + int(radius * math.sin(a))))
        a += math.pi / 5
        pts.append((x + int(radius * 0.42 * math.cos(a)), y + int(radius * 0.42 * math.sin(a))))
    pygame.draw.polygon(screen, color, pts)


def _draw_bg_ghost(screen, x, y, color):
    _blit_glow(screen, x, y, color, 26, alpha=58)
    draw_hunter_body(screen, x, y, 14, color)


def _draw_bg_pacman(screen, x, y, radius=18):
    _blit_glow(screen, x, y, MUNCHER_TEAL, int(radius * 1.9), alpha=65)
    draw_muncher_body(screen, x, y, radius, MUNCHER_TEAL, (1, 0), True, (6, 6, 18))


def _draw_menu_tp_portal(screen, x, y, t, *, hot=0.0):
    """Portail de téléportation (bas du menu) : anneaux tournants + flash si hot."""
    pulse = 0.55 + 0.45 * math.sin(t * 4.2)
    heat = max(0.0, min(1.0, float(hot)))
    base = (90, 210, 255) if heat < 0.4 else (160, 255, 220)
    if heat > 0.7:
        base = (255, 240, 120)
    r = int(16 + 6 * pulse + 10 * heat)
    _blit_glow(screen, x, y, base, r + 14, alpha=int(70 + 90 * heat))
    for i in range(3):
        rr = r - i * 4
        if rr <= 2:
            continue
        ang = t * (2.4 + i * 0.7) + i
        pts = []
        for k in range(14):
            a = ang + k * (math.pi * 2 / 14)
            px = x + math.cos(a) * rr
            py = y + math.sin(a) * rr * 1.25
            pts.append((int(px), int(py)))
        pygame.draw.lines(screen, base, True, pts, 2 if i == 0 else 1)
    pygame.draw.circle(screen, (20, 30, 50), (int(x), int(y)), max(3, int(5 + 4 * heat)))
    pygame.draw.circle(screen, base, (int(x), int(y)), max(2, int(3 + 3 * heat)), 1)
    if heat > 0.35:
        for i in range(6):
            a = t * 8 + i * (math.pi / 3)
            sx = int(x + math.cos(a) * (10 + 8 * heat))
            sy = int(y + math.sin(a) * (12 + 8 * heat))
            pygame.draw.circle(screen, (255, 255, 200), (sx, sy), 1 + (i % 2))


def _draw_menu_bottom_chase(screen, t, chase_y=None):
    """Pac-Man coursé par des fantômes en bas ; TP à droite → ressort à gauche."""
    if chase_y is None:
        chase_y = WINDOW_HEIGHT - 56
    # Les corps sont centrés sur la piste : on les remonte pour qu'ils posent dessus
    actor_y = chase_y - 48
    tp_left = 34
    tp_right = WINDOW_WIDTH - 34
    span = max(1, tp_right - tp_left)
    speed = 92.0

    # Position le long du corridor (0 = sortie gauche, span = entrée droite)
    pac_along = (t * speed) % span
    near_exit = max(0.0, 1.0 - pac_along / 28.0)
    near_enter = max(0.0, 1.0 - (span - pac_along) / 28.0)

    _draw_menu_tp_portal(screen, tp_left, actor_y, t, hot=near_exit)
    _draw_menu_tp_portal(screen, tp_right, actor_y, t + 0.9, hot=near_enter)

    def _actor_x(along):
        return tp_left + (along % span)

    def _fade(along):
        # Disparaît dans le portail de droite, réapparaît à gauche
        d_right = span - (along % span)
        d_left = along % span
        if d_right < 22:
            return max(0.15, d_right / 22.0)
        if d_left < 18:
            return max(0.2, d_left / 18.0)
        return 1.0

    pac_x = _actor_x(pac_along)
    pac_fade = _fade(pac_along)
    if pac_fade > 0.12:
        mouth = abs(math.sin(t * 11)) > 0.32
        rad = max(8, int(15 * (0.65 + 0.35 * pac_fade)))
        _blit_glow(screen, pac_x, actor_y, MUNCHER_TEAL, 28, alpha=int(50 + 40 * pac_fade))
        draw_muncher_body(
            screen, pac_x, actor_y, rad, MUNCHER_TEAL, (1, 0), mouth, (6, 10, 28)
        )

    for i, gc in enumerate((RED, BLUE, GHOST_ORANGE, GHOST_PINK)):
        # Fantômes derrière Pac-Man, même TP
        along = (pac_along - 40 - i * 34) % span
        gx = _actor_x(along)
        fade = _fade(along)
        if fade <= 0.12:
            continue
        _blit_glow(screen, gx, actor_y, gc, 22, alpha=int(40 + 40 * fade))
        draw_hunter_body(screen, gx, actor_y, max(8, int(13 * (0.7 + 0.3 * fade))), gc)

    # Flash TP quand quelqu'un traverse
    if near_enter > 0.55:
        _blit_glow(screen, tp_right, actor_y, (255, 250, 160), 36, alpha=int(80 * near_enter))
    if near_exit > 0.55:
        _blit_glow(screen, tp_left, actor_y, (160, 255, 230), 32, alpha=int(70 * near_exit))


def _draw_music_note(screen, x, y, scale, color):
    """Note de musique lumineuse (halo + tête inclinée + hampe + crochet)."""
    _blit_glow(screen, x + 6 * scale, y - 4 * scale, color, int(22 * scale), alpha=52)
    hw, hh = int(12 * scale), int(8 * scale)
    stem_h = int(24 * scale)
    head = pygame.Rect(int(x), int(y), hw, hh)
    pygame.draw.ellipse(screen, color, head)
    pygame.draw.ellipse(screen, WHITE, head.inflate(-4, -3), 1)
    stem_x = head.right - 1
    w_line = max(2, int(2.4 * scale))
    pygame.draw.line(screen, color, (stem_x, head.centery), (stem_x, head.centery - stem_h), w_line)
    flag_top = (stem_x, head.centery - stem_h)
    pygame.draw.lines(
        screen, color, False,
        [flag_top, (stem_x + int(9 * scale), flag_top[1] + int(6 * scale)),
         (stem_x + int(4 * scale), flag_top[1] + int(13 * scale))],
        w_line,
    )


def _draw_rewards_chest(screen, cx, cy, scale=1.0, body=(22, 115, 68), lid=(36, 158, 92), trim=(255, 206, 70), glow=(80, 255, 160)):
    """Coffre au trésor détaillé avec aura lumineuse, couvercle bombé, ferrures dorées et serrure."""
    _blit_glow(screen, cx, cy, glow, int(48 * scale), alpha=85)
    w = int(46 * scale)
    h = int(28 * scale)
    lid_h = int(15 * scale)
    surf_w = w * 3
    surf_h = (h + lid_h) * 3
    s = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
    ox, oy = surf_w // 2, surf_h // 2 + int(4 * scale)

    pygame.draw.ellipse(s, (0, 10, 8, 130), (ox - w // 2 - 2, oy + h // 2 - 2, w + 4, int(10 * scale)))

    body_rect = pygame.Rect(ox - w // 2, oy - h // 2 + int(3 * scale), w, h)
    pygame.draw.rect(s, body, body_rect, border_radius=max(3, int(5 * scale)))
    shade_rect = pygame.Rect(body_rect.x + 2, body_rect.centery + 2, body_rect.width - 4, body_rect.height // 2 - 2)
    pygame.draw.rect(s, (max(0, body[0] - 18), max(0, body[1] - 35), max(0, body[2] - 25)), shade_rect, border_radius=max(2, int(3 * scale)))

    lid_rect = pygame.Rect(ox - w // 2 - 2, body_rect.top - lid_h + int(4 * scale), w + 4, lid_h)
    pygame.draw.rect(s, lid, lid_rect, border_radius=max(4, int(7 * scale)))
    gloss_rect = pygame.Rect(lid_rect.x + 5, lid_rect.y + 2, lid_rect.width - 10, max(3, lid_h // 3))
    pygame.draw.rect(s, (min(255, lid[0] + 65), min(255, lid[1] + 65), min(255, lid[2] + 65), 145), gloss_rect, border_radius=3)

    band_w = max(3, int(5 * scale))
    for bx in (body_rect.left + int(7 * scale), body_rect.right - int(7 * scale) - band_w):
        pygame.draw.rect(s, trim, (bx, lid_rect.top + 1, band_w, lid_rect.height + body_rect.height - int(4 * scale)), border_radius=2)

    sep_h = max(3, int(4 * scale))
    pygame.draw.rect(s, trim, (lid_rect.left, body_rect.top - 1, lid_rect.width, sep_h), border_radius=2)

    pygame.draw.rect(s, (255, 240, 170), body_rect, 1, border_radius=max(3, int(5 * scale)))
    pygame.draw.rect(s, (255, 245, 190), lid_rect, 1, border_radius=max(4, int(7 * scale)))

    lock_w = max(7, int(10 * scale))
    lock_h = max(9, int(12 * scale))
    lock_rect = pygame.Rect(ox - lock_w // 2, body_rect.top - int(2 * scale), lock_w, lock_h)
    pygame.draw.rect(s, (165, 108, 18), lock_rect.inflate(2, 2), border_radius=3)
    pygame.draw.rect(s, (255, 224, 96), lock_rect, border_radius=2)
    pygame.draw.circle(s, (60, 34, 8), (ox, lock_rect.centery + 1), max(1, int(2 * scale)))

    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))


def _draw_rewards_gem(screen, cx, cy, r=14, col=(35, 225, 245), light=(190, 252, 255)):
    """Gemme à facettes avec aura lumineuse."""
    _blit_glow(screen, cx, cy, col, int(r * 2.5), alpha=95)
    size = r * 3 + 4
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = size // 2
    outer = ((ox, oy - r), (ox + int(r * 0.8), oy - int(r * 0.15)), (ox, oy + r), (ox - int(r * 0.8), oy - int(r * 0.15)))
    top_facet = ((ox, oy - r), (ox + int(r * 0.45), oy - int(r * 0.18)), (ox, oy + int(r * 0.1)), (ox - int(r * 0.45), oy - int(r * 0.18)))
    pygame.draw.polygon(s, col, outer)
    pygame.draw.polygon(s, light, top_facet)
    pygame.draw.polygon(s, (235, 255, 255), outer, 1)
    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))


def _draw_rewards_crown(screen, cx, cy, scale=1.0):
    """Couronne dorée avec joyaux et halo."""
    _blit_glow(screen, cx, cy, (255, 208, 65), int(34 * scale), alpha=85)
    w = int(34 * scale)
    h = int(24 * scale)
    size = max(w, h) * 2 + 8
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = size // 2
    pts = (
        (ox - w // 2, oy + h // 2),
        (ox - w // 2 - int(2 * scale), oy - int(h * 0.15)),
        (ox - int(w * 0.22), oy + int(h * 0.08)),
        (ox, oy - h // 2),
        (ox + int(w * 0.22), oy + int(h * 0.08)),
        (ox + w // 2 + int(2 * scale), oy - int(h * 0.15)),
        (ox + w // 2, oy + h // 2),
    )
    pygame.draw.polygon(s, (255, 206, 54), pts)
    pygame.draw.polygon(s, (255, 245, 185), pts, 2)
    pygame.draw.rect(s, (215, 148, 22), (ox - w // 2, oy + h // 2 - max(3, int(5 * scale)), w, max(3, int(5 * scale))), border_radius=2)
    pygame.draw.circle(s, (240, 65, 95), (ox, oy + int(h * 0.16)), max(2, int(3 * scale)))
    pygame.draw.circle(s, (55, 235, 170), (ox - int(w * 0.28), oy + int(h * 0.22)), max(2, int(2.2 * scale)))
    pygame.draw.circle(s, (55, 235, 170), (ox + int(w * 0.28), oy + int(h * 0.22)), max(2, int(2.2 * scale)))
    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))


def _draw_rewards_sparkle(screen, x, y, size, color):
    """Étoile scintillante à 4 branches."""
    if size < 2:
        return
    pts = (
        (x, y - size),
        (x + max(1, size // 4), y - max(1, size // 4)),
        (x + size, y),
        (x + max(1, size // 4), y + max(1, size // 4)),
        (x, y + size),
        (x - max(1, size // 4), y + max(1, size // 4)),
        (x - size, y),
        (x - max(1, size // 4), y - max(1, size // 4)),
    )
    pygame.draw.polygon(screen, color, pts)


def _draw_procedural_pacman_logo(screen, cx, y, t):
    """Titre Eaterman néon premium avec halo, emblème lumineux et soulignement laser."""
    pulse = 0.72 + 0.28 * math.sin(t * 2.4)
    _blit_glow(screen, cx + 10, y, (30, 215, 235), 140, alpha=int(62 * pulse))
    _blit_glow(screen, cx - 146, y, (255, 215, 60), 42, alpha=int(95 * pulse))

    # Muncher icône à gauche du titre
    icon_x = cx - 148
    draw_muncher_body(screen, icon_x, y, 18, MUNCHER_TEAL, (1, 0), abs(math.sin(t * 6.0)) > 0.25, (8, 10, 28))

    font = pygame.font.SysFont("segoeuiblack", 42, bold=True)
    if font is None:
        font = pygame.font.Font(None, 54)
    label = GAME_TITLE.upper()
    shadow = font.render(label, True, (18, 6, 46))
    screen.blit(shadow, shadow.get_rect(center=(cx + 21, y + 3)))
    edge = font.render(label, True, (20, 140, 200))
    main = font.render(label, True, (115, 250, 240))
    rect = main.get_rect(center=(cx + 18, y))
    screen.blit(edge, (rect.x, rect.y + 2))
    screen.blit(main, rect)

    # Soulignement néon pulsant avec point lumineux voyageur
    w = main.get_width()
    x0 = cx + 18 - w // 2
    x1 = x0 + w
    pygame.draw.line(screen, (35, 130, 215), (x0, y + 26), (x1, y + 26), 2)
    comet_x = x0 + int(((t * 0.45) % 1.0) * w)
    _blit_glow(screen, comet_x, y + 26, (130, 245, 255), 18, alpha=140)
    pygame.draw.line(screen, (150, 250, 255), (max(x0, comet_x - 24), y + 26), (min(x1, comet_x + 24), y + 26), 3)


def _draw_game_brand(screen, t, *, y=None, compact=True):
    """Marque Eaterman discrète (tous les écrans hors logo héros du menu)."""
    label = GAME_TITLE
    if compact:
        font = get_game_font(22)
        cy = WINDOW_HEIGHT - 18 if y is None else y
        pulse = 0.75 + 0.25 * math.sin(t * 2.2)
        main = font.render(label, True, (120, 230, 245))
        rect = main.get_rect(center=(WINDOW_WIDTH // 2, cy))
        glow = font.render(label, True, (30, 120, 180))
        screen.blit(glow, glow.get_rect(center=(rect.centerx, rect.centery + 1)))
        screen.blit(main, rect)
        pygame.draw.circle(
            screen,
            (int(80 + 40 * pulse), int(220 * pulse), int(230 * pulse)),
            (rect.left - 10, rect.centery),
            3,
        )
    else:
        _draw_procedural_pacman_logo(screen, WINDOW_WIDTH // 2, y if y is not None else 40, t)


# ——— 16 Fonds thématiques exceptionnels ———

_MENU_BASE_VERSION = "v3"


def draw_exceptional_main_menu_background(screen, t):
    """Menu principal — cathédrale arcade (aurore, vortex, scène, poursuite TP)."""
    cache_key = f"menu:{_MENU_BASE_VERSION}"
    if cache_key not in _THEME_BASE_CACHE:
        _THEME_BASE_CACHE.pop("menu", None)
        _PAGE_BG_GRADIENTS.pop("menu", None)

    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 8
    lane_bot = WINDOW_HEIGHT - 56
    fx = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)

    base = _get_rich_base("menu")
    _THEME_BASE_CACHE[cache_key] = True
    screen.blit(base, (0, 0))

    # Nébuleuses dérivantes (profondeur)
    for i, (bx, by, rad, col, spd) in enumerate((
        (0.22, 0.28, 140, (40, 120, 255), 0.18),
        (0.78, 0.34, 160, (120, 50, 220), -0.14),
        (0.48, 0.72, 180, (0, 180, 200), 0.11),
        (0.12, 0.68, 110, (255, 60, 160), -0.09),
        (0.88, 0.70, 120, (60, 220, 180), 0.13),
    )):
        nx = int(WINDOW_WIDTH * (bx + 0.04 * math.sin(t * spd + i)))
        ny = int(WINDOW_HEIGHT * (by + 0.03 * math.cos(t * spd * 0.8 + i * 0.7)))
        _blit_glow(screen, nx, ny, col, rad, alpha=38 + i * 4)

    # Aurore en rubans pleins (profondeur derrière les boutons)
    ribbon_defs = (
        (95, (40, 210, 255, 26), 0.95, 0.011, 30, 52),
        (165, (120, 80, 255, 22), -0.78, 0.009, 36, 58),
        (250, (0, 230, 200, 18), 0.62, 0.013, 26, 46),
        (340, (200, 70, 255, 16), -0.48, 0.008, 32, 50),
        (430, (70, 170, 255, 14), 0.40, 0.010, 24, 40),
        (520, (255, 90, 180, 12), -0.32, 0.012, 22, 36),
    )
    for base_y, col, spd, freq, amp, thick in ribbon_defs:
        top_pts, bot_pts = [], []
        for x in range(0, WINDOW_WIDTH + 24, 20):
            y1 = base_y + int(
                math.sin(x * freq + t * spd) * amp
                + math.cos(x * freq * 0.55 - t * spd * 0.7) * (amp * 0.45)
            )
            top_pts.append((x, y1))
            bot_pts.append((x, y1 + thick))
        pygame.draw.polygon(fx, col, top_pts + bot_pts[::-1])
        pygame.draw.lines(
            fx,
            (min(255, col[0] + 70), min(255, col[1] + 70), min(255, col[2] + 40), min(255, col[3] * 4)),
            False,
            top_pts,
            2,
        )

    # Onde hexagonale qui pulse depuis le centre
    hex_wave = (t * 55) % 320
    for ring in range(3):
        r = hex_wave + ring * 70
        a = max(0, int(55 - ring * 14 - (hex_wave / 320) * 40))
        if a < 8:
            continue
        pts = [
            (
                cx + int(r * math.cos(math.radians(60 * k + t * 8))),
                cy + int(r * 0.78 * math.sin(math.radians(60 * k + t * 8))),
            )
            for k in range(6)
        ]
        pygame.draw.polygon(fx, (80, 200, 255, a), pts, 2)

    # Faisceaux volumétriques
    _draw_god_rays(
        screen, cx, cy - 30, t, 16,
        (35, 200, 255, 16), (140, 60, 255, 12),
        length=520, spread=0.12, speed=0.11,
    )

    # Vortex / puits d'énergie
    pulse = 0.5 + 0.5 * math.sin(t * 1.85)
    _blit_glow(screen, cx, cy, (20, 220, 255), int(210 + 30 * pulse), alpha=80)
    _blit_glow(screen, cx, cy, (110, 50, 255), int(140 + 20 * pulse), alpha=55)
    _blit_glow(screen, cx, cy, (255, 200, 80), int(70 + 10 * pulse), alpha=28)
    for i in range(7):
        r = int(42 + i * 30 + 8 * math.sin(t * 2.1 + i))
        a = max(8, 78 - i * 10)
        pygame.draw.circle(fx, (50, 210, 255, a), (cx, cy), r, 2 if i < 3 else 1)

    # Spirale aspirée vers le centre
    for i in range(36):
        life = (t * 0.22 + i / 36.0) % 1.0
        ang = t * 1.6 + i * 0.55 + life * 4.5
        dist = 40 + (1.0 - life) * 240
        sx = cx + int(math.cos(ang) * dist)
        sy = cy + int(math.sin(ang) * dist * 0.82)
        if abs(sx - cx) < 70 and abs(sy - cy) < 100 and life > 0.55:
            continue
        a = int(200 * life * (1.0 - abs(life - 0.55) * 0.6))
        col = ((90, 230, 255), (190, 120, 255), (255, 210, 100), (80, 255, 200))[i % 4]
        pygame.draw.circle(fx, (*col, max(20, a)), (sx, sy), 1 + (i % 4 == 0))

    # Anneaux holographiques elliptiques (profondeur)
    ring_specs = (
        (95, 0.78, (60, 245, 255), 0.78, 2.5),
        (138, 0.74, (110, 150, 255), -0.58, 2.2),
        (182, 0.70, (195, 90, 255), 0.40, 1.9),
        (228, 0.66, (40, 230, 255), -0.30, 1.6),
        (278, 0.62, (120, 255, 210), 0.20, 1.35),
    )
    for idx, (rad, squash, col, spd, arc_len) in enumerate(ring_specs):
        r = rad + int(8 * math.sin(t * 1.35 + idx))
        box = r * 2 + 10
        ellipse = pygame.Surface((box, int(box * squash) + 10), pygame.SRCALPHA)
        ecx, ecy = box // 2, ellipse.get_height() // 2
        st = t * spd + idx * 1.1
        _draw_neon_arc(ellipse, col, (ecx, ecy), r - 2, st, st + arc_len, width=3 if idx < 2 else 2, glow_alpha=50)
        _draw_neon_arc(
            ellipse, col, (ecx, ecy), r - 2,
            st + math.pi, st + math.pi + arc_len * 0.72,
            width=2, glow_alpha=36,
        )
        bead = st + arc_len * 0.45
        bx = ecx + int(math.cos(bead) * (r - 2))
        by = ecy - int(math.sin(bead) * (r - 2))
        pygame.draw.circle(ellipse, (*col, 230), (bx, by), 4)
        pygame.draw.circle(ellipse, (255, 255, 255, 220), (bx, by), 1)
        screen.blit(ellipse, ellipse.get_rect(center=(cx, cy + 6)))

    # Piliers latéraux d'énergie
    for side, x0 in ((-1, 14), (1, WINDOW_WIDTH - 36)):
        sway = int(math.sin(t * 1.15 + side) * 4)
        px = x0 + sway
        for layer, (w, a) in enumerate(((26, 16), (12, 38), (3, 130))):
            pygame.draw.rect(
                fx,
                (70 + layer * 45, 160 + layer * 28, 255, a),
                (px + (26 - w) // 2, 48, w, WINDOW_HEIGHT - 96),
                border_radius=7,
            )
        for i in range(8):
            py = int((i * 86 + t * (55 + i % 3 * 18) * (-side)) % (WINDOW_HEIGHT - 80)) + 50
            pygame.draw.circle(fx, (160, 235, 255, 160), (px + 13, py), 2)
            _blit_glow(screen, px + 13, py, (120, 220, 255), 14, alpha=70)

    # Fragments de labyrinthe flottants (ADN Pac-Man)
    maze_col = (70, 160, 255, 55)
    for i in range(7):
        mx = int((i * 97 + t * (12 + i % 3)) % (WINDOW_WIDTH + 80)) - 40
        my = int(110 + (i * 73) % 380 + 10 * math.sin(t * 0.9 + i))
        if abs(mx - cx) < 110 and 140 < my < 460:
            continue
        s = 16 + (i % 3) * 4
        # Mur en L
        pts_a = [(mx, my), (mx + s, my), (mx + s, my + 5), (mx + 5, my + 5), (mx + 5, my + s), (mx, my + s)]
        pygame.draw.polygon(fx, maze_col, pts_a, 2)
        if i % 2 == 0:
            pygame.draw.circle(fx, (255, 220, 90, 90), (mx + s + 10, my + 8), 2)

    # Orbes en orbite large
    orb_colors = ((80, 235, 255), (255, 220, 80), (195, 110, 255), (70, 255, 180), (255, 140, 200))
    for i in range(18):
        ang = t * (0.46 if i % 2 == 0 else -0.36) + i * (math.pi * 2 / 18)
        dist = 220 + (i % 4) * 30 + 10 * math.sin(t * 2.1 + i)
        ox = cx + int(math.cos(ang) * dist)
        oy = cy + int(math.sin(ang) * dist * 0.84)
        if abs(ox - cx) < 95 and abs(oy - cy) < 135:
            continue
        col = orb_colors[i % len(orb_colors)]
        trail = 3 if i % 3 == 0 else 1
        for k in range(trail):
            tx = ox - int(math.cos(ang) * k * 7)
            ty = oy - int(math.sin(ang) * k * 6)
            pygame.draw.circle(fx, (*col, 120 - k * 35), (tx, ty), max(1, 3 - k))
        _blit_glow(screen, ox, oy, col, 24, alpha=90)
        pygame.draw.circle(screen, col, (ox, oy), 3 + (i % 2))
        pygame.draw.circle(screen, WHITE, (ox, oy), 1)

    # Étoiles filantes
    for i in range(5):
        life = (t * (0.18 + i * 0.03) + i * 0.37) % 1.0
        if life < 0.55:
            continue
        u = (life - 0.55) / 0.45
        sx = int((-40 + i * 140 + u * (WINDOW_WIDTH + 120)) % (WINDOW_WIDTH + 80)) - 20
        sy = int(40 + i * 95 + u * 90)
        length = int(28 + 40 * (1.0 - abs(u - 0.5) * 2))
        a = int(180 * (1.0 - abs(u - 0.5) * 1.6))
        pygame.draw.line(fx, (200, 240, 255, max(20, a)), (sx, sy), (sx - length, sy + length // 3), 2)
        pygame.draw.circle(fx, (255, 255, 255, max(30, a)), (sx, sy), 2)

    screen.blit(fx, (0, 0))

    # Scène / podium sous la piste basse
    stage = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(40):
        a = int(50 * (1.0 - i / 40.0) ** 1.5)
        pygame.draw.ellipse(
            stage,
            (50, 130, 255, a),
            (cx - 250 - i, lane_bot - 16 - i // 3, 500 + i * 2, 40 + i // 2),
            2,
        )
    pygame.draw.ellipse(stage, (90, 190, 255, 50), (cx - 220, lane_bot - 12, 440, 30))
    pygame.draw.ellipse(stage, (170, 235, 255, 85), (cx - 170, lane_bot - 4, 340, 16), 2)
    # Brume au sol
    for i in range(18):
        a = int(22 * (1.0 - i / 18.0))
        pygame.draw.ellipse(
            stage,
            (80, 180, 255, a),
            (cx - 180 + i * 2, lane_bot + 6 + i, 360 - i * 4, 12),
        )
    screen.blit(stage, (0, 0))

    # Étincelles montantes depuis la scène
    spark = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(40):
        life = (t * (0.38 + (i % 6) * 0.06) + i * 0.37) % 1.0
        sx = int((i * 89 + t * 22) % (WINDOW_WIDTH - 36)) + 18
        sy = int(lane_bot - life * 200)
        a = int(190 * (1.0 - life) ** 1.35)
        col = ((120, 230, 255), (255, 210, 90), (190, 120, 255), (90, 255, 200), (255, 140, 200))[i % 5]
        pygame.draw.circle(spark, (*col, a), (sx, sy), 1 + (i % 4 == 0))
        if i % 7 == 0 and life < 0.4:
            pygame.draw.line(spark, (*col, a // 2), (sx, sy + 6), (sx, sy), 1)
    screen.blit(spark, (0, 0))

    # Poursuite en bas : Pac-Man + fantômes, TP (inchangé)
    _draw_menu_bottom_chase(screen, t, chase_y=lane_bot)

    # Champ d'étoiles parallaxe + scintillements
    for i in range(80):
        depth = 0.35 + (i % 6) * 0.16
        sx = (i * 61 + int(t * (3 + depth * 12))) % WINDOW_WIDTH
        sy = (i * 83 + int(math.sin(t * 0.65 + i) * (2 + depth * 1.5))) % WINDOW_HEIGHT
        if abs(sx - cx) < 105 and 145 < sy < 470:
            continue
        tw = 0.28 + 0.72 * abs(math.sin(t * 2.7 + i * 0.82))
        if i % 7 == 0 and tw > 0.58:
            _draw_rewards_sparkle(screen, sx, sy, int(3 + tw * 4), (160, 240, 255))
        elif i % 11 == 0 and tw > 0.7:
            _draw_bg_star(screen, sx, sy, 3 + int(tw * 2), (200, 230, 255))
        else:
            c = int(115 + 135 * tw)
            pygame.draw.circle(
                screen,
                (c, min(255, c + 25), 255),
                (sx, sy),
                1 if depth < 0.75 else 2,
            )

    # Vignette douce animée (renforce le centre)
    vig = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    edge_a = int(55 + 18 * math.sin(t * 0.7))
    for i in range(28):
        a = int(edge_a * (i / 28.0) ** 1.6)
        pygame.draw.rect(vig, (0, 0, 12, a), (i, i, WINDOW_WIDTH - i * 2, WINDOW_HEIGHT - i * 2), 1)
    screen.blit(vig, (0, 0))

    _draw_procedural_pacman_logo(screen, cx, 40, t)


def _start_menu_content_bottom_max():
    """Y du bas du contenu avec 50 comptes (grille pleine, sans bouton +)."""
    margin_x = 12
    usable = max(120, WINDOW_WIDTH - margin_x * 2)
    cols = max(1, usable // 110)
    slot_w = usable // cols
    circle_radius = max(26, min(50, (slot_w - 18) // 2))
    start_y = 80
    row_h = circle_radius * 2 + 72
    rows = max(1, (MAX_ACCOUNTS_PER_PC + cols - 1) // cols)
    # Même formule que _start_menu_metrics(..., include_plus=False)
    return start_y + rows * row_h + 20 + 68


def _draw_start_bottom_lane(screen, t, shift=0, content_bottom=None):
    """Piste arcade tout en bas de la grille (50 comptes), suit le scroll."""
    bottom = int(content_bottom) if content_bottom is not None else _start_menu_content_bottom_max()
    lane_y = bottom - int(shift)
    # Hors écran : rien à dessiner
    if lane_y < -40 or lane_y > WINDOW_HEIGHT + 60:
        return
    lanes = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)

    # Halo de sol
    for i in range(28):
        a = int(40 * (1.0 - i / 28.0) ** 1.5)
        pygame.draw.ellipse(
            lanes,
            (70, 120, 255, a),
            (20 - i, lane_y - 10 - i // 2, WINDOW_WIDTH - 40 + i * 2, 28 + i),
        )

    # Double rail néon
    pygame.draw.line(lanes, (40, 90, 220, 70), (28, lane_y), (WINDOW_WIDTH - 28, lane_y), 12)
    pygame.draw.line(lanes, (90, 200, 255, 180), (28, lane_y), (WINDOW_WIDTH - 28, lane_y), 2)
    pygame.draw.line(lanes, (170, 100, 255, 90), (28, lane_y + 10), (WINDOW_WIDTH - 28, lane_y + 10), 6)
    pygame.draw.line(lanes, (210, 150, 255, 140), (28, lane_y + 10), (WINDOW_WIDTH - 28, lane_y + 10), 1)

    # Petits piliers / bornes aux extrémités
    for bx in (36, WINDOW_WIDTH - 36):
        pygame.draw.rect(lanes, (80, 160, 255, 90), (bx - 8, lane_y - 22, 16, 34), border_radius=4)
        pygame.draw.rect(lanes, (160, 230, 255, 180), (bx - 4, lane_y - 18, 8, 26), border_radius=3)
        _blit_glow(screen, bx, lane_y - 8, (120, 220, 255), 22, alpha=90)

    screen.blit(lanes, (0, 0))

    # Pastilles et super-orbes qui défilent sur la piste
    for i in range(20):
        px = int((i * 38 + t * 72) % (WINDOW_WIDTH - 64)) + 32
        big = i % 5 == 0
        if big:
            _blit_glow(screen, px, lane_y, (255, 230, 100), 18, alpha=120)
            pygame.draw.circle(screen, (255, 240, 150), (px, lane_y), 6)
            pygame.draw.circle(screen, WHITE, (px, lane_y), 3)
        else:
            pygame.draw.circle(screen, (255, 215, 95), (px, lane_y), 3)

    # Cristaux posés sur la piste basse
    for i, col in enumerate(((90, 230, 255), (210, 120, 255), (255, 190, 100), (100, 250, 190))):
        cx = 70 + i * ((WINDOW_WIDTH - 140) // 3)
        bob = int(math.sin(t * 2.2 + i * 1.3) * 4)
        _blit_glow(screen, cx, lane_y - 26 + bob, col, 18, alpha=70)
        _draw_crystal_diamond(screen, cx, lane_y - 26 + bob, 6, 10, col, alpha=200)

    # Poursuite Pac-Man / fantômes (même vitesse de scroll)
    _draw_menu_bottom_chase(screen, t, chase_y=lane_y)


def draw_animated_screen_font_background(screen, t, scroll_offset=0, content_bottom=None):
    """Écran Comptes — Portail cosmique qui défile avec la liste des profils."""
    try:
        scroll = max(0, float(scroll_offset or 0))
    except (TypeError, ValueError):
        scroll = 0.0
    # Même vitesse que la liste des comptes
    shift = int(scroll)
    if content_bottom is None:
        content_bottom = _start_menu_content_bottom_max()
    cx = WINDOW_WIDTH // 2
    cy = WINDOW_HEIGHT // 2 - shift

    base = _get_rich_base("start")
    bh = base.get_height()
    base_y = -(shift % max(1, bh))
    screen.blit(base, (0, base_y))
    if base_y + bh < WINDOW_HEIGHT:
        screen.blit(base, (0, base_y + bh))
    if base_y > 0:
        screen.blit(base, (0, base_y - bh))

    _draw_god_rays(
        screen, cx, 36 - shift, t, 12,
        (40, 170, 255, 10), (160, 70, 255, 8),
        length=520, spread=0.09, speed=0.08,
    )

    pulse = 0.55 + 0.45 * math.sin(t * 1.35)
    _blit_glow(screen, cx, cy - 20, (70, 210, 255), int(210 + 18 * pulse), alpha=58)
    _blit_glow(screen, cx, cy + 40, (170, 80, 255), int(160 + 12 * pulse), alpha=42)
    _blit_glow(screen, cx, 70 - shift, (255, 190, 90), 110, alpha=48)

    aurora = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT + 220), pygame.SRCALPHA)
    ribbon_defs = (
        (78, (50, 230, 255, 28), 0.85, 0.010, 34, 56),
        (150, (130, 90, 255, 24), -0.70, 0.008, 40, 62),
        (240, (255, 90, 200, 18), 0.55, 0.012, 28, 48),
        (360, (70, 160, 255, 16), -0.45, 0.009, 32, 52),
        (500, (210, 120, 255, 14), 0.40, 0.011, 24, 44),
        (640, (90, 200, 255, 12), -0.35, 0.010, 26, 40),
    )
    for base_y_r, col, spd, freq, amp, thick in ribbon_defs:
        top_pts = []
        bot_pts = []
        for x in range(0, WINDOW_WIDTH + 20, 20):
            y1 = base_y_r + int(
                math.sin(x * freq + t * spd) * amp
                + math.cos(x * freq * 0.55 - t * spd * 0.7) * (amp * 0.45)
            )
            top_pts.append((x, y1))
            bot_pts.append((x, y1 + thick))
        pygame.draw.polygon(aurora, col, top_pts + bot_pts[::-1])
        edge = (col[0], col[1], col[2], min(255, col[3] * 4))
        pygame.draw.lines(aurora, edge, False, top_pts, 2)
    screen.blit(aurora, (0, -shift))

    pillars = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 18), (1, WINDOW_WIDTH - 38)):
        sway = int(math.sin(t * 1.1 + side) * 5)
        px = x0 + sway
        for layer, (w, a) in enumerate(((28, 18), (14, 40), (4, 120))):
            pygame.draw.rect(
                pillars,
                (90 + layer * 40, 170 + layer * 25, 255, a),
                (px + (28 - w) // 2, 0, w, WINDOW_HEIGHT),
                border_radius=8,
            )
        for i in range(10):
            py = int((i * 78 + t * (70 + i % 3 * 20) * (-side) - shift) % (WINDOW_HEIGHT + 40)) - 20
            _blit_glow(screen, px + 14, py, (140, 230, 255), 16, alpha=90)
            pygame.draw.circle(screen, (200, 245, 255), (px + 14, py), 2)
    screen.blit(pillars, (0, 0))

    ring_specs = (
        (100, 0.78, (80, 235, 255), 0.55, 2.4),
        (148, 0.72, (175, 100, 255), -0.40, 2.0),
        (198, 0.68, (255, 120, 210), 0.28, 1.7),
        (250, 0.64, (90, 180, 255), -0.20, 1.4),
    )
    for idx, (rad, squash, col, spd, arc_len) in enumerate(ring_specs):
        r = rad + int(7 * math.sin(t * 1.2 + idx))
        box = r * 2 + 8
        ellipse = pygame.Surface((box, int(box * squash) + 8), pygame.SRCALPHA)
        ecx, ecy = box // 2, ellipse.get_height() // 2
        st = t * spd + idx * 1.25
        _draw_neon_arc(ellipse, col, (ecx, ecy), r - 2, st, st + arc_len, width=2, glow_alpha=36)
        _draw_neon_arc(
            ellipse, col, (ecx, ecy), r - 2,
            st + math.pi, st + math.pi + arc_len * 0.7,
            width=2, glow_alpha=26,
        )
        screen.blit(ellipse, ellipse.get_rect(center=(cx, cy + 8)))

    stage = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT + 160), pygame.SRCALPHA)
    stage_y = WINDOW_HEIGHT // 2 + 118
    for i in range(36):
        a = int(55 * (1.0 - i / 36.0) ** 1.4)
        pygame.draw.ellipse(
            stage,
            (70, 140, 255, a),
            (cx - 220 - i, stage_y - 18 - i // 3, 440 + i * 2, 42 + i // 2),
            2,
        )
    pygame.draw.ellipse(stage, (120, 210, 255, 55), (cx - 200, stage_y - 14, 400, 34))
    pygame.draw.ellipse(stage, (180, 240, 255, 90), (cx - 160, stage_y - 6, 320, 18), 2)
    for i in range(20):
        a = int(28 * (1.0 - i / 20.0))
        pygame.draw.ellipse(
            stage,
            (90, 180, 255, a),
            (cx - 150 + i, stage_y + 10 + i * 2, 300 - i * 2, 10),
        )
    screen.blit(stage, (0, -shift))

    for i in range(16):
        ang = t * 0.55 + i * (math.pi * 2 / 16)
        px = cx + int(math.cos(ang) * 190)
        py = stage_y - shift + int(math.sin(ang) * 12)
        if i % 4 == 0:
            _blit_glow(screen, px, py, (255, 225, 100), 18, alpha=120)
            pygame.draw.circle(screen, (255, 240, 150), (px, py), 5)
            pygame.draw.circle(screen, WHITE, (px, py), 2)
        else:
            pygame.draw.circle(screen, (255, 215, 100), (px, py), 3)

    crystal_cols = ((90, 230, 255), (200, 110, 255), (255, 195, 95), (90, 250, 190), (255, 130, 200))
    for i in range(14):
        ang = t * 0.22 + i * (math.pi * 2 / 14)
        rx = WINDOW_WIDTH * (0.40 + 0.03 * (i % 3))
        ry = WINDOW_HEIGHT * (0.38 + 0.02 * ((i + 1) % 3))
        x = cx + int(math.cos(ang) * rx)
        y = cy + int(math.sin(ang * 1.05 + 0.4) * ry)
        col = crystal_cols[i % len(crystal_cols)]
        _blit_glow(screen, x, y, col, 20, alpha=60)
        _draw_crystal_diamond(screen, x, y, 6 + i % 4, 10 + i % 5, col, alpha=190)

    orbit = t * 0.42
    for i, gcolor in enumerate((RED, BLUE, GHOST_ORANGE, GHOST_PINK)):
        ang = orbit + i * (math.pi / 2)
        gx = cx + int(math.cos(ang) * (WINDOW_WIDTH * 0.42))
        gy = cy + int(math.sin(ang) * (WINDOW_HEIGHT * 0.38))
        _blit_glow(screen, gx, gy, gcolor, 26, alpha=70)
        _draw_bg_ghost(screen, gx, gy, gcolor)
    mx = cx + int(math.cos(orbit + 0.7) * (WINDOW_WIDTH * 0.36))
    my = cy + int(math.sin(orbit + 0.7) * (WINDOW_HEIGHT * 0.32))
    _blit_glow(screen, mx, my, MUNCHER_TEAL, 28, alpha=80)
    _draw_bg_pacman(screen, mx, my, radius=16)

    trails = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(7):
        prog = ((t * (0.18 + i * 0.03) + i * 0.37) % 1.4) - 0.2
        if prog < 0 or prog > 1:
            continue
        x0 = int(-40 + prog * (WINDOW_WIDTH + 80) + math.sin(i) * 40)
        y0 = int(40 + (i * 73 - shift) % (WINDOW_HEIGHT - 80) + math.sin(t + i) * 10)
        length = 48 + (i % 3) * 16
        col = ((120, 230, 255), (210, 120, 255), (255, 200, 120))[i % 3]
        for k in range(length // 3):
            a = int(140 * (1.0 - k / max(1, length // 3)))
            pygame.draw.circle(trails, (*col, a), (x0 - k * 3, y0 + k), 2 if k < 3 else 1)
        pygame.draw.circle(trails, (*col, 220), (x0, y0), 3)
    screen.blit(trails, (0, 0))

    for i in range(64):
        depth = 1 + (i % 3)
        sx = (i * 67 + int(t * (8 + depth * 4 + i % 5))) % WINDOW_WIDTH
        sy = (i * 89 + int(math.sin(t * 0.9 + i) * (3 + depth)) - shift) % WINDOW_HEIGHT
        tw = 0.35 + 0.65 * abs(math.sin(t * (2.0 + depth * 0.3) + i * 0.7))
        if i % 8 == 0 and tw > 0.65:
            _draw_rewards_sparkle(screen, sx, sy, int(2 + tw * 5), (210, 235, 255))
        else:
            c = int(120 + 120 * tw)
            pygame.draw.circle(
                screen,
                (c, min(255, c + 20), 255),
                (sx, sy),
                1 if depth < 3 else 2,
            )

    veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.ellipse(veil, (8, 6, 22, 55), (cx - 250, cy - 160, 500, 320))
    screen.blit(veil, (0, 0))

    # Bas : piste tout en bas de la grille 50 comptes (même scroll)
    _draw_start_bottom_lane(screen, t, shift=shift, content_bottom=content_bottom)

    _draw_procedural_pacman_logo(screen, cx, 42 - shift, t)


_PLAY_BASE_VERSION = "v2"


def draw_exceptional_play_menu_background(screen, t):
    """Menu Modes — synthwave riche (ciel, horizon, grille 3D, sans ronds latéraux)."""
    cache_key = f"play:{_PLAY_BASE_VERSION}"
    if cache_key not in _THEME_BASE_CACHE:
        _THEME_BASE_CACHE.pop("play", None)
        _PAGE_BG_GRADIENTS.pop("play", None)
    screen.blit(_get_rich_base("play"), (0, 0))
    _THEME_BASE_CACHE[cache_key] = True

    cx = WINDOW_WIDTH // 2
    horizon = int(WINDOW_HEIGHT * 0.36)

    # Nébuleuses hautes
    for i, (bx, by, rad, col, spd) in enumerate((
        (0.22, 0.16, 130, (120, 60, 255), 0.14),
        (0.78, 0.14, 140, (255, 60, 140), -0.11),
        (0.50, 0.08, 160, (60, 140, 255), 0.09),
    )):
        nx = int(WINDOW_WIDTH * (bx + 0.03 * math.sin(t * spd + i)))
        ny = int(horizon * (by + 0.04 * math.cos(t * spd * 0.8 + i)) + 20)
        _blit_glow(screen, nx, ny, col, rad, alpha=40 + i * 6)

    # Aurore au-dessus de l'horizon
    aurora = pygame.Surface((WINDOW_WIDTH, horizon + 40), pygame.SRCALPHA)
    for band, (base_y, col, spd, freq, amp, thick) in enumerate((
        (40, (255, 80, 160, 22), 0.7, 0.012, 16, 28),
        (70, (140, 90, 255, 18), -0.55, 0.009, 20, 32),
        (100, (70, 180, 255, 14), 0.45, 0.011, 14, 26),
    )):
        top_pts, bot_pts = [], []
        for x in range(0, WINDOW_WIDTH + 24, 20):
            y1 = base_y + int(
                math.sin(x * freq + t * spd) * amp
                + math.cos(x * freq * 0.5 - t * spd * 0.6) * (amp * 0.4)
            )
            top_pts.append((x, y1))
            bot_pts.append((x, y1 + thick))
        pygame.draw.polygon(aurora, col, top_pts + bot_pts[::-1])
    screen.blit(aurora, (0, 0))

    # Soleil / halo d'horizon
    _blit_glow(screen, cx, horizon, (255, 70, 140), 230, alpha=120)
    _blit_glow(screen, cx, horizon - 12, (255, 200, 100), 110, alpha=90)
    _draw_god_rays(
        screen, cx, horizon - 8, t, 14,
        (255, 90, 160, 14), (120, 80, 255, 10),
        length=420, spread=0.12, speed=0.10,
    )

    # Sol perspective 3D synthwave
    grid = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(grid, (10, 4, 28, 185), (0, horizon, WINDOW_WIDTH, WINDOW_HEIGHT - horizon))
    vanishing_x = cx + int(math.sin(t * 0.45) * 16)

    scroll = (t * 0.95) % 1.0
    for i in range(18):
        frac = ((i + scroll) / 18.0) ** 2.05
        y = horizon + int(frac * (WINDOW_HEIGHT - horizon))
        alpha = int(40 + 160 * frac)
        col = (int(100 + 140 * frac), int(55 + 80 * frac), 255, alpha)
        pygame.draw.line(grid, col, (0, y), (WINDOW_WIDTH, y), 1 if frac < 0.5 else 2)

    for i in range(-12, 13):
        x0 = vanishing_x + i * 8
        x1 = cx + i * 78
        a = 70 + (10 if abs(i) % 3 == 0 else 0)
        pygame.draw.line(grid, (150, 80, 255, a), (x0, horizon), (x1, WINDOW_HEIGHT), 1)

    # Double ligne d'horizon
    pygame.draw.line(grid, (255, 90, 180, 120), (0, horizon - 2), (WINDOW_WIDTH, horizon - 2), 4)
    pygame.draw.line(grid, (255, 200, 230, 230), (0, horizon), (WINDOW_WIDTH, horizon), 2)
    # Reflet sous l'horizon
    for i in range(12):
        a = int(40 * (1.0 - i / 12.0))
        pygame.draw.line(
            grid, (255, 120, 190, a),
            (40 + i * 2, horizon + 4 + i * 2),
            (WINDOW_WIDTH - 40 - i * 2, horizon + 4 + i * 2),
            1,
        )
    screen.blit(grid, (0, 0))

    # Piliers d'énergie latéraux (pas de ronds)
    pillars = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 18), (1, WINDOW_WIDTH - 40)):
        sway = int(math.sin(t * 1.2 + side) * 3)
        px = x0 + sway
        for layer, (w, a) in enumerate(((24, 18), (10, 45), (3, 140))):
            pygame.draw.rect(
                pillars,
                (160 + layer * 30, 70 + layer * 40, 255, a),
                (px + (24 - w) // 2, horizon - 20, w, WINDOW_HEIGHT - horizon + 10),
                border_radius=6,
            )
        for i in range(7):
            py = int((i * 70 + t * (50 + i % 3 * 15) * (-side)) % (WINDOW_HEIGHT - horizon - 20)) + horizon
            pygame.draw.circle(pillars, (200, 160, 255, 170), (px + 12, py), 2)
    screen.blit(pillars, (0, 0))

    # Étoiles ciel + étincelles
    for i in range(52):
        sx = (i * 57 + int(t * (5 + i % 4))) % WINDOW_WIDTH
        sy = (i * 41 + int(math.sin(t * 0.8 + i) * 3)) % max(40, horizon - 8)
        tw = 0.35 + 0.65 * abs(math.sin(t * 2.5 + i))
        if i % 8 == 0 and tw > 0.6:
            _draw_rewards_sparkle(screen, sx, sy, int(2 + tw * 3), (255, 180, 220))
        else:
            pygame.draw.circle(screen, (int(190 * tw), int(200 * tw), 255), (sx, sy), 1 + (i % 3 == 0))

    for i in range(28):
        px = (i * 59 + int(math.sin(t + i) * 12)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 47 + t * (26 + i % 5 * 6)) % (WINDOW_HEIGHT - horizon)))
        col = (255, 130, 195) if i % 2 == 0 else (95, 220, 255)
        pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))

    # Muncher qui patrouille sur la grille
    zig_x = int(WINDOW_WIDTH * (0.5 + 0.36 * math.sin(t * 0.95)))
    zig_y = WINDOW_HEIGHT - 44 + int(math.sin(t * 3.0) * 4)
    facing = 1 if math.cos(t * 0.95) >= 0 else -1
    _blit_glow(screen, zig_x, zig_y, MUNCHER_TEAL, 28, alpha=80)
    draw_muncher_body(screen, zig_x, zig_y, 14, MUNCHER_TEAL, (facing, 0), abs(math.sin(t * 11)) > 0.3, (12, 8, 28))


def draw_exceptional_shop_background(screen, t):
    """Magasin — Bazar doré, auvent, colonnes, lanternes et pièces."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    screen.blit(_get_rich_base("shop"), (0, 0))
    pulse = 0.55 + 0.45 * math.sin(t * 1.4)
    _blit_glow(screen, cx, 90, (255, 190, 70), int(150 + 18 * pulse), alpha=65)
    _draw_god_rays(screen, cx, 70, t, 14, (255, 205, 80, 12), (255, 145, 45, 9), length=520, spread=0.10, speed=0.09)

    # Auvent festonné
    awning = pygame.Surface((WINDOW_WIDTH, 76), pygame.SRCALPHA)
    scallops = 12
    sw = WINDOW_WIDTH // scallops
    for i in range(scallops + 1):
        x = i * sw
        col_top = (155, 32, 36, 215) if i % 2 == 0 else (195, 140, 32, 215)
        col_hi = (210, 62, 58, 130) if i % 2 == 0 else (245, 198, 72, 130)
        pygame.draw.rect(awning, col_top, (x, 0, sw + 1, 34))
        pygame.draw.circle(awning, col_top, (x + sw // 2, 34), sw // 2 + 1)
        pygame.draw.line(awning, col_hi, (x + 4, 4), (x + 4, 34), 2)
        pygame.draw.arc(awning, (255, 224, 115, 180), (x, 34 - sw // 2, sw, sw), math.pi, math.pi * 2, 2)
        pygame.draw.circle(awning, (255, 228, 120, 220), (x, 42), 3)
    screen.blit(awning, (0, 0))

    # Colonnes de bazar
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for x0, ca, cb in ((8, (180, 90, 30), (255, 200, 80)), (WINDOW_WIDTH - 22, (180, 90, 30), (255, 200, 80))):
        pygame.draw.rect(cols, (*ca, 40), (x0, 70, 14, WINDOW_HEIGHT - 110), border_radius=5)
        pygame.draw.rect(cols, (*cb, 130), (x0 + 4, 70, 5, WINDOW_HEIGHT - 110), border_radius=3)
        for i in range(5):
            py = int((i * 100 + t * 35) % (WINDOW_HEIGHT - 120)) + 70
            _blit_glow(screen, x0 + 7, py, cb, 14, alpha=80)
    screen.blit(cols, (0, 0))

    # Lanternes
    for lx in (56, WINDOW_WIDTH - 56):
        sway = int(math.sin(t * 1.4 + lx * 0.01) * 3)
        ly = 84
        pygame.draw.line(screen, (215, 165, 65), (lx, 44), (lx + sway, ly - 12), 2)
        _blit_glow(screen, lx + sway, ly, (255, 195, 65), 44, alpha=110)
        pygame.draw.ellipse(screen, (255, 175, 45), (lx + sway - 11, ly - 13, 22, 26))
        pygame.draw.ellipse(screen, (255, 240, 170), (lx + sway - 6, ly - 8, 12, 16))
        pygame.draw.rect(screen, (150, 90, 20), (lx + sway - 7, ly - 16, 14, 4), border_radius=2)
        pygame.draw.rect(screen, (150, 90, 20), (lx + sway - 6, ly + 12, 12, 4), border_radius=2)

    # Anneaux dorés
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(4):
        r = 110 + i * 48 + int(6 * math.sin(t * 1.1 + i))
        st = t * (0.45 if i % 2 == 0 else -0.35) + i * 1.1
        _draw_neon_arc(rings, (255, 200, 75), (cx, 330), r, st, st + 2.0, width=2, glow_alpha=36)
    screen.blit(rings, (0, 0))

    cat_colors = ((60, 145, 255), (235, 75, 255), (45, 230, 115), (255, 175, 45), (255, 220, 80))
    for i, col in enumerate(cat_colors):
        by = 200 + i * 70
        p = 0.72 + 0.28 * math.sin(t * 1.9 + i * 0.9)
        _blit_glow(screen, 82, by, col, 64, alpha=int(58 * p))
        _blit_glow(screen, WINDOW_WIDTH - 82, by, col, 64, alpha=int(58 * p))

    for i in range(12):
        side = -1 if i % 2 == 0 else 1
        bx = 44 if side < 0 else WINDOW_WIDTH - 44
        py = int((i * 62 + t * (26 + (i % 3) * 8)) % (WINDOW_HEIGHT - 80)) + 64
        px = int(bx + math.sin(t * 1.3 + i) * 7)
        if i % 3 == 0:
            _draw_rewards_gem(screen, px, py, r=9, col=(55, 225, 255), light=(205, 252, 255))
        else:
            _blit_glow(screen, px, py, (255, 205, 65), 18, alpha=65)
            pygame.draw.circle(screen, (255, 200, 52), (px, py), 7)
            pygame.draw.circle(screen, (255, 242, 165), (px, py), 7, 1)
            pygame.draw.circle(screen, (195, 130, 20), (px, py), 3, 1)

    for i in range(40):
        px = (i * 51 + int(math.sin(t * 0.9 + i) * 14)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 57 + t * (20 + i % 4 * 6)) % (WINDOW_HEIGHT + 20)))
        tw = 0.5 + 0.5 * math.sin(t * 3.0 + i)
        if i % 5 == 0 and tw > 0.65:
            _draw_rewards_sparkle(screen, px, py, int(3 + tw * 4), (255, 238, 155))
        else:
            pygame.draw.circle(screen, (255, int(195 + 45 * tw), int(75 + 55 * tw)), (px, py), 1 + (i % 2))


def draw_exceptional_boutique_background(screen, t):
    """Boutique d'échange — Salon améthyste, anneaux d'échange néon et gemmes en orbite."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    screen.blit(_get_rich_base("boutique"), (0, 0))

    _draw_god_rays(screen, cx, cy + 20, t, 10, (205, 95, 255, 10), (255, 200, 85, 7), length=440, spread=0.11, speed=-0.11)

    # Grands anneaux d'échange lumineux (magenta ↔ or ↔ cyan)
    exchange = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((210, 105, 255), (255, 205, 85), (55, 230, 255))):
        r = 105 + i * 40 + int(5 * math.sin(t * 1.4 + i))
        st = t * (0.65 if i % 2 == 0 else -0.50) + i * 0.9
        _draw_neon_arc(exchange, col, (cx, cy + 24), r, st, st + 2.3, width=3, glow_alpha=44)
        _draw_neon_arc(exchange, col, (cx, cy + 24), r, st + math.pi, st + math.pi + 1.8, width=2, glow_alpha=32)
    screen.blit(exchange, (0, 0))

    # Devises élégantes en orbite (pacoins rose, couronnes or, gemmes cyan)
    for i in range(12):
        ang = t * 0.52 + i * (math.pi * 2 / 12)
        dist = 155 + (i % 3) * 32 + 5 * math.sin(t * 1.8 + i)
        x = cx + int(math.cos(ang) * dist)
        y = cy + 24 + int(math.sin(ang) * dist * 0.80)
        kind = i % 3
        if kind == 0:
            _blit_glow(screen, x, y, (255, 130, 190), 20, alpha=70)
            pygame.draw.circle(screen, (255, 145, 195), (x, y), 8)
            pygame.draw.circle(screen, (255, 230, 245), (x, y), 8, 1)
        elif kind == 1:
            _draw_rewards_crown(screen, x, y, scale=0.62)
        else:
            _draw_rewards_gem(screen, x, y, r=9, col=(35, 230, 255), light=(205, 252, 255))

    # Cristaux améthyste flottants le long des colonnes latérales
    for i in range(6):
        for sx in (38, WINDOW_WIDTH - 38):
            y = int(85 + i * 86 + math.sin(t * 1.1 + i + sx * 0.02) * 7)
            col = (195, 95, 255) if i % 2 == 0 else (240, 150, 255)
            _blit_glow(screen, sx, y, col, 20, alpha=60)
            _draw_crystal_diamond(screen, sx, y, 8, 13, col, alpha=195)

    # Poussière de cristal montante
    for i in range(30):
        px = (i * 49 + int(math.sin(t * 0.8 + i) * 12)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 57 + t * (22 + i % 4 * 6)) % (WINDOW_HEIGHT + 20)))
        col = (225, 145, 255) if i % 3 else (255, 220, 110)
        if i % 6 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


_POCHE_BASE_VERSION = "v2"


def draw_exceptional_poche_background(screen, t):
    """Poche — chambre forte émeraude : voûte d'or, devises en orbite, coffres et pluie de trésor."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    cache_key = f"poche:{_POCHE_BASE_VERSION}"
    if cache_key not in _THEME_BASE_CACHE:
        _THEME_BASE_CACHE.pop("poche", None)
    screen.blit(_get_rich_base("poche"), (0, 0))
    _THEME_BASE_CACHE[cache_key] = True

    pulse = 0.55 + 0.45 * math.sin(t * 1.55)
    _blit_glow(screen, cx, 230, (255, 215, 90), int(150 + 28 * pulse), alpha=58)
    _blit_glow(screen, cx, 270, (40, 230, 160), 130, alpha=42)
    _draw_god_rays(
        screen, cx, 210, t, 16,
        (255, 220, 95, 14), (50, 255, 175, 10),
        length=520, spread=0.10, speed=0.10,
    )

    # Cadre de chambre forte (bords, hors zone texte centrale)
    vault = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(vault, (80, 230, 170, 40), (10, 10, WINDOW_WIDTH - 20, WINDOW_HEIGHT - 20), 2, border_radius=14)
    pygame.draw.rect(vault, (255, 210, 90, 28), (18, 18, WINDOW_WIDTH - 36, WINDOW_HEIGHT - 36), 1, border_radius=12)
    for px, py in (
        (26, 26), (WINDOW_WIDTH - 26, 26),
        (26, WINDOW_HEIGHT - 26), (WINDOW_WIDTH - 26, WINDOW_HEIGHT - 26),
    ):
        pygame.draw.circle(vault, (255, 220, 110, 150), (px, py), 4)
        pygame.draw.circle(vault, (180, 255, 210, 180), (px, py), 1)
    screen.blit(vault, (0, 0))

    # Anneaux de richesse autour des compteurs
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((255, 210, 75), (70, 250, 180), (0, 235, 255), (255, 150, 200), (255, 230, 120))):
        r = 88 + i * 38 + int(7 * math.sin(t * 1.25 + i * 0.9))
        st = t * (0.55 if i % 2 == 0 else -0.45) + i * 0.95
        _draw_neon_arc(rings, col, (cx, 265), r, st, st + 2.0, width=2, glow_alpha=42)
        _draw_neon_arc(rings, col, (cx, 265), r, st + math.pi, st + math.pi + 1.55, width=1, glow_alpha=28)
    screen.blit(rings, (0, 0))

    # Devises en orbite lente (pacoins / couronnes / gemmes)
    for i in range(14):
        ang = t * 0.48 + i * (math.pi * 2 / 14)
        dist = 168 + (i % 3) * 28 + 6 * math.sin(t * 1.7 + i)
        x = cx + int(math.cos(ang) * dist)
        y = 265 + int(math.sin(ang) * dist * 0.72)
        kind = i % 3
        if kind == 0:
            _blit_glow(screen, x, y, (255, 140, 190), 18, alpha=65)
            pygame.draw.circle(screen, (255, 155, 200), (x, y), 7)
            pygame.draw.circle(screen, (255, 235, 245), (x, y), 7, 1)
        elif kind == 1:
            _draw_rewards_crown(screen, x, y, scale=0.58)
        else:
            _draw_rewards_gem(screen, x, y, r=8, col=(40, 235, 255), light=(210, 252, 255))

    # Couronnes hautes + coffres bas
    _draw_rewards_crown(screen, 70, 70 + math.sin(t * 1.35) * 6, scale=1.05)
    _draw_rewards_crown(screen, WINDOW_WIDTH - 70, 70 + math.sin(t * 1.35 + 2.0) * 6, scale=1.05)
    _draw_rewards_chest(screen, 76, WINDOW_HEIGHT - 88 + math.sin(t * 1.15 + 0.7) * 5, scale=0.98)
    _draw_rewards_chest(
        screen, WINDOW_WIDTH - 76, WINDOW_HEIGHT - 88 + math.sin(t * 1.15 + 2.4) * 5,
        scale=0.98, body=(28, 92, 130), lid=(48, 140, 190), trim=(255, 215, 80), glow=(80, 230, 255),
    )

    # Gemmes latérales
    for i, (gx, gy, col) in enumerate((
        (44, 220, (0, 245, 255)), (44, 360, (255, 150, 200)),
        (WINDOW_WIDTH - 44, 220, (210, 120, 255)), (WINDOW_WIDTH - 44, 360, (90, 255, 170)),
        (44, 500, (255, 220, 90)), (WINDOW_WIDTH - 44, 500, (120, 255, 210)),
    )):
        _draw_rewards_gem(screen, gx, gy + math.sin(t * 1.55 + i) * 6, r=12, col=col)

    # Pluie de trésor (or + émeraude + rose)
    for i in range(42):
        px = (i * 47 + int(math.sin(t * 0.9 + i) * 14)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 53 + t * (24 + i % 6 * 5)) % (WINDOW_HEIGHT + 28)))
        palette = ((255, 230, 115), (110, 255, 190), (255, 170, 210), (90, 240, 255))
        col = palette[i % 4]
        if i % 4 == 0:
            _draw_rewards_sparkle(screen, px, py, 5, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def draw_exceptional_inventory_background(screen, t):
    """Inventaire — Armurerie cyber-holographique avec balayage scanner et coffres lumineux."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    screen.blit(_get_rich_base("inventory"), (0, 0))

    # Faisceau scanner holographique doux qui balaie verticalement
    scan_y = int(((t * 68) % (WINDOW_HEIGHT + 120)) - 60)
    scan = pygame.Surface((WINDOW_WIDTH, 76), pygame.SRCALPHA)
    for row in range(76):
        dist = abs(row - 38) / 38.0
        a = int(34 * (1.0 - dist) ** 2.2)
        pygame.draw.line(scan, (85, 190, 255, a), (0, row), (WINDOW_WIDTH, row))
    pygame.draw.line(scan, (160, 230, 255, 95), (0, 38), (WINDOW_WIDTH, 38), 1)
    screen.blit(scan, (0, scan_y - 38))

    # Conduits holographiques latéraux reliant les emplacements de coffres
    conduits = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for sx in (56, WINDOW_WIDTH - 56):
        pygame.draw.line(conduits, (75, 165, 255, 65), (sx, 90), (sx, WINDOW_HEIGHT - 85), 2)
        for gy in (150, 330, 495):
            pts = [(sx + int(math.cos(math.radians(60 * k)) * 34), gy + int(math.sin(math.radians(60 * k)) * 34)) for k in range(6)]
            pygame.draw.polygon(conduits, (85, 175, 255, 45), pts, 1)
    # Emblème de grille technique discret au centre
    for col_i in range(4):
        for row_i in range(3):
            rx = 165 + col_i * 100
            ry = 175 + row_i * 110
            pulse = 0.4 + 0.6 * math.sin(t * 1.4 + col_i * 0.7 + row_i * 0.9)
            pygame.draw.rect(conduits, (90, 170, 255, int(14 + 14 * pulse)), (rx - 30, ry - 30, 60, 60), 1, border_radius=8)
    screen.blit(conduits, (0, 0))

    # Coffres stylisés sur les flancs (jamais sur la grille centrale)
    chest_spots = (
        (56, 150, (32, 76, 138), (55, 118, 198), (95, 195, 255)),
        (56, 330, (82, 46, 138), (128, 76, 205), (195, 130, 255)),
        (WINDOW_WIDTH - 56, 150, (24, 115, 78), (44, 168, 115), (90, 255, 180)),
        (WINDOW_WIDTH - 56, 330, (145, 88, 28), (198, 128, 46), (255, 210, 85)),
    )
    for i, (bx, by, body, lid, glow) in enumerate(chest_spots):
        _draw_rewards_chest(
            screen, bx, by + math.sin(t * 1.15 + i * 1.4) * 5,
            scale=0.82, body=body, lid=lid, trim=(255, 215, 85), glow=glow,
        )

    # Particules de rareté lumineuses (rare / super rare / épique / légendaire)
    rarity_colors = ((60, 245, 135), (80, 175, 255), (195, 95, 255), (255, 215, 70))
    for i in range(34):
        col = rarity_colors[i % 4]
        px = (i * 57 + int(math.sin(t * 0.9 + i) * 10)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 63 + t * (20 + i % 5 * 6)) % (WINDOW_HEIGHT + 24)))
        if i % 4 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


_DEFIS_BASE_VERSION = "v2"


def draw_exceptional_defis_background(screen, t):
    """Défis du jour — salle de missions cyber : grille, anneaux, cibles et étincelles."""
    cx = WINDOW_WIDTH // 2
    cache_key = f"defis:{_DEFIS_BASE_VERSION}"
    if cache_key not in _THEME_BASE_CACHE:
        _THEME_BASE_CACHE.pop("defis", None)
    screen.blit(_get_rich_base("defis"), (0, 0))
    _THEME_BASE_CACHE[cache_key] = True

    pulse = 0.55 + 0.45 * math.sin(t * 1.55)
    _blit_glow(screen, cx, 110, (70, 230, 160), int(150 + 26 * pulse), alpha=52)
    _blit_glow(screen, cx, 170, (100, 170, 255), 120, alpha=34)
    _blit_glow(screen, cx, 220, (180, 100, 255), 90, alpha=24)
    _draw_god_rays(
        screen, cx, 80, t, 14,
        (80, 240, 170, 12), (110, 180, 255, 9),
        length=500, spread=0.10, speed=0.10,
    )

    # Grille radiale / radar derrière les cartes
    radar = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(1, 6):
        r = 70 + i * 55
        a = max(10, 34 - i * 4)
        pygame.draw.circle(radar, (90, 220, 160, a), (cx, 300), r, 1)
    sweep = t * 0.9
    for k in range(10):
        ang = sweep + k * 0.035
        x2 = cx + int(math.cos(ang) * 320)
        y2 = 300 + int(math.sin(ang) * 320)
        pygame.draw.line(radar, (110, 230, 180, max(0, 28 - k * 2)), (cx, 300), (x2, y2), 2)
    screen.blit(radar, (0, 0))

    # Anneaux néon autour de la zone cartes
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((70, 230, 160), (100, 180, 255), (190, 110, 255), (255, 210, 90))):
        r = 95 + i * 42 + int(6 * math.sin(t * 1.2 + i))
        st = t * (0.50 if i % 2 == 0 else -0.42) + i * 1.05
        _draw_neon_arc(rings, col, (cx, 300), r, st, st + 2.05, width=2, glow_alpha=38)
    screen.blit(rings, (0, 0))

    # Cibles décoratives sur les flancs
    for i, sx in enumerate((42, WINDOW_WIDTH - 42)):
        for j in range(4):
            y = 130 + j * 115 + int(math.sin(t * 1.25 + j + i) * 5)
            col = (80, 230, 170) if j % 2 == 0 else (150, 140, 255)
            _blit_glow(screen, sx, y, col, 16, alpha=50)
            pygame.draw.circle(screen, col, (sx, y), 9, 2)
            if (i + j + int(t * 0.7)) % 3 == 0:
                pygame.draw.circle(screen, col, (sx, y), 3)

    # Étincelles
    for i in range(40):
        px = (i * 53 + int(math.sin(t + i) * 10)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 61 + t * (18 + i % 5 * 5)) % (WINDOW_HEIGHT + 24)))
        col = (120, 240, 180) if i % 3 else ((170, 190, 255) if i % 2 else (230, 170, 255))
        if i % 5 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def draw_exceptional_rewards_background(screen, t):
    """Salle au trésor : voûte dorée, colonnes, coffres, gemmes et pluie d'or."""
    cx = WINDOW_WIDTH // 2
    screen.blit(_get_rewards_bg_base(), (0, 0))

    # Voûte de lumière au-dessus du coffre du jour
    ray_cx, ray_cy = cx, 120
    _draw_god_rays(
        screen, ray_cx, ray_cy, t, 16,
        (255, 220, 95, 14), (70, 255, 170, 10),
        length=520, spread=0.10, speed=0.12,
    )
    pulse = 0.55 + 0.45 * math.sin(t * 1.7)
    _blit_glow(screen, ray_cx, ray_cy, (255, 215, 90), int(150 + 20 * pulse), alpha=70)
    _blit_glow(screen, ray_cx, ray_cy + 40, (60, 230, 150), 110, alpha=40)

    # Anneaux d'or autour de la zone d'ouverture
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, (rad, col, spd, arc) in enumerate((
        (95, (255, 215, 90), 0.55, 2.2),
        (130, (90, 255, 170), -0.40, 1.9),
        (168, (255, 180, 70), 0.28, 1.6),
    )):
        r = rad + int(6 * math.sin(t * 1.4 + i))
        st = t * spd + i * 1.3
        _draw_neon_arc(rings, col, (ray_cx, ray_cy + 10), r, st, st + arc, width=2, glow_alpha=38)
        _draw_neon_arc(rings, col, (ray_cx, ray_cy + 10), r, st + math.pi, st + math.pi + arc * 0.7, width=2, glow_alpha=26)
    screen.blit(rings, (0, 0))

    # Colonnes de coffre-fort sur les côtés
    pillars = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 22), (1, WINDOW_WIDTH - 42)):
        sway = int(math.sin(t * 1.0 + side) * 3)
        px = x0 + sway
        for layer, (w, a) in enumerate(((26, 22), (12, 50), (4, 130))):
            pygame.draw.rect(
                pillars,
                (40 + layer * 50, 160 + layer * 30, 90 + layer * 20, a),
                (px + (26 - w) // 2, 50, w, WINDOW_HEIGHT - 100),
                border_radius=6,
            )
        for i in range(7):
            py = int((i * 90 + t * 55 * (-side)) % (WINDOW_HEIGHT - 80)) + 40
            _blit_glow(screen, px + 13, py, (255, 220, 100), 14, alpha=80)
            pygame.draw.circle(screen, (255, 240, 160), (px + 13, py), 2)
    screen.blit(pillars, (0, 0))

    # Coffres flottants (flancs + bas)
    _draw_rewards_chest(
        screen, 78, 148 + math.sin(t * 1.35) * 7,
        scale=1.12, body=(18, 122, 72), lid=(40, 178, 108), trim=(255, 214, 78), glow=(70, 255, 165),
    )
    _draw_rewards_chest(
        screen, WINDOW_WIDTH - 78, 148 + math.sin(t * 1.35 + 1.9) * 7,
        scale=1.12, body=(72, 42, 132), lid=(118, 74, 205), trim=(255, 214, 78), glow=(200, 130, 255),
    )
    _draw_rewards_chest(
        screen, cx, WINDOW_HEIGHT - 78 + math.sin(t * 1.15 + 0.8) * 5,
        scale=1.28, body=(150, 34, 48), lid=(215, 55, 70), trim=(255, 218, 82), glow=(255, 195, 80),
    )

    # Couronnes et gemmes en orbite basse
    _draw_rewards_crown(screen, 96, WINDOW_HEIGHT - 118 + math.sin(t * 1.5) * 6, scale=1.08)
    _draw_rewards_crown(screen, WINDOW_WIDTH - 96, WINDOW_HEIGHT - 118 + math.sin(t * 1.5 + 2.0) * 6, scale=1.08)
    _draw_rewards_gem(screen, 52, 320 + math.sin(t * 1.7) * 5, r=12, col=(40, 230, 250), light=(200, 252, 255))
    _draw_rewards_gem(screen, WINDOW_WIDTH - 52, 320 + math.sin(t * 1.7 + 1.4) * 5, r=12, col=(255, 130, 200), light=(255, 225, 245))
    _draw_rewards_gem(screen, 140, WINDOW_HEIGHT - 70 + math.sin(t * 1.8 + 0.5) * 4, r=11, col=(70, 240, 150), light=(210, 255, 225))
    _draw_rewards_gem(screen, WINDOW_WIDTH - 140, WINDOW_HEIGHT - 70 + math.sin(t * 1.8 + 2.2) * 4, r=11, col=(255, 200, 70), light=(255, 245, 190))

    # Arche dorée en bas (estrade de butin)
    arc = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    arc_pts = []
    for k in range(32):
        frac = k / 31.0
        ax = int(40 + frac * (WINDOW_WIDTH - 80))
        ay = int(
            WINDOW_HEIGHT - 92
            - math.sin(frac * math.pi) * 28
            + math.sin(t * 1.5 + frac * 5.0) * 3
        )
        arc_pts.append((ax, ay))
    pygame.draw.lines(arc, (255, 220, 100, 70), False, arc_pts, 3)
    pygame.draw.lines(arc, (90, 255, 175, 40), False, [(x, y + 5) for x, y in arc_pts], 2)
    for i in range(18):
        a = int(45 * (1.0 - i / 18.0))
        pygame.draw.ellipse(
            arc,
            (50, 160, 100, a),
            (cx - 210 - i, WINDOW_HEIGHT - 70 - i // 2, 420 + i * 2, 36 + i // 2),
            1,
        )
    screen.blit(arc, (0, 0))

    # Pastilles d'or qui circulent sur l'arche
    for i in range(14):
        frac = ((t * 0.12 + i / 14.0) % 1.0)
        idx = min(len(arc_pts) - 1, int(frac * (len(arc_pts) - 1)))
        px, py = arc_pts[idx]
        if i % 4 == 0:
            _blit_glow(screen, px, py, (255, 225, 100), 16, alpha=110)
            pygame.draw.circle(screen, (255, 240, 150), (px, py), 5)
            pygame.draw.circle(screen, WHITE, (px, py), 2)
        else:
            pygame.draw.circle(screen, (255, 215, 95), (px, py), 3)

    # Pluie de poussière d'or / émeraude
    for i in range(48):
        speed = 18 + (i % 6) * 7
        px = int((i * 53 + math.sin(t * 0.9 + i) * 16) % WINDOW_WIDTH)
        py = int((WINDOW_HEIGHT - ((i * 41 + t * speed) % (WINDOW_HEIGHT + 30))) + 10)
        twinkle = 0.5 + 0.5 * math.sin(t * 3.2 + i * 1.2)
        if i % 3 == 0:
            col = (int(255 * twinkle), int(225 * twinkle), int(110 * twinkle))
        elif i % 3 == 1:
            col = (int(100 * twinkle), int(255 * twinkle), int(170 * twinkle))
        else:
            col = (int(255 * twinkle), int(245 * twinkle), int(200 * twinkle))
        if i % 7 == 0 and twinkle > 0.7:
            _draw_rewards_sparkle(screen, px, py, int(3 + twinkle * 4), col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))

    # Étincelles fixes animées autour du cadre
    sparkle_spots = (
        (48, 96, 0.0), (110, 178, 1.0), (WINDOW_WIDTH - 48, 100, 2.1),
        (WINDOW_WIDTH - 110, 180, 2.9), (170, WINDOW_HEIGHT - 100, 0.6),
        (WINDOW_WIDTH - 170, WINDOW_HEIGHT - 100, 1.7), (cx - 60, WINDOW_HEIGHT - 55, 2.5),
        (cx + 60, WINDOW_HEIGHT - 85, 3.6), (30, 250, 1.4), (WINDOW_WIDTH - 30, 250, 2.8),
        (cx - 150, 200, 0.9), (cx + 150, 200, 3.2),
    )
    for sx, sy, phase in sparkle_spots:
        amp = 0.5 + 0.5 * math.sin(t * 2.8 + phase)
        if amp > 0.22:
            sz = int(3 + amp * 6)
            col = (255, 238, 150) if phase < 2.0 else (160, 255, 200)
            _draw_rewards_sparkle(screen, sx, sy, sz, col)

    # Voile doux derrière le panneau central (lisibilité)
    veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.ellipse(veil, (4, 18, 12, 50), (cx - 240, 40, 480, 220))
    screen.blit(veil, (0, 0))


def _draw_pass_background(screen, t):
    """Passe de combat — Temple solaire, colonnes, anneaux et pluie de braises."""
    cx = WINDOW_WIDTH // 2
    pulse = 0.55 + 0.45 * math.sin(t * 1.6)
    _blit_glow(screen, cx, 90, (255, 200, 70), int(160 + 20 * pulse), alpha=75)
    _draw_god_rays(screen, cx, 78, t, 16, (255, 210, 75, 14), (255, 120, 35, 10), length=560, spread=0.09, speed=0.12)

    # Arche solaire + anneaux
    solar = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    _draw_neon_arc(solar, (255, 205, 75), (cx, 82), 145, 0.25, math.pi - 0.25, width=3, glow_alpha=48)
    _draw_neon_arc(solar, (255, 155, 50), (cx, 82), 175, 0.35, math.pi - 0.35, width=2, glow_alpha=34)
    for i, (rad, col, spd) in enumerate(((110, (255, 210, 80), 0.5), (150, (255, 150, 50), -0.35), (190, (255, 220, 120), 0.25))):
        st = t * spd + i
        _draw_neon_arc(solar, col, (cx, 200), rad, st, st + 2.0, width=2, glow_alpha=36)
    screen.blit(solar, (0, 0))

    # Colonnes de temple
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 28), (1, WINDOW_WIDTH - 48)):
        for layer, (w, a) in enumerate(((24, 28), (10, 70), (3, 150))):
            pygame.draw.rect(cols, (180 + layer * 25, 110 + layer * 30, 30, a), (x0 + (24 - w) // 2, 60, w, WINDOW_HEIGHT - 120), border_radius=5)
        for i in range(6):
            py = int((i * 100 + t * 40 * (-side)) % (WINDOW_HEIGHT - 100)) + 50
            _blit_glow(screen, x0 + 12, py, (255, 200, 80), 14, alpha=85)
    screen.blit(cols, (0, 0))

    # Chevrons d'ascension
    chev = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(9):
        y = int(WINDOW_HEIGHT - ((i * 78 + t * 42) % (WINDOW_HEIGHT + 40)))
        a = max(16, min(120, int(40 + 55 * (1.0 - abs(y - WINDOW_HEIGHT * 0.5) / (WINDOW_HEIGHT * 0.55)))))
        for sx in (48, WINDOW_WIDTH - 48):
            pygame.draw.lines(chev, (255, 200, 70, a), False, ((sx - 16, y + 12), (sx, y - 8), (sx + 16, y + 12)), 3)
    screen.blit(chev, (0, 0))

    # Étoiles / couronnes latérales
    for i in range(10):
        x = 56 if i % 2 == 0 else WINDOW_WIDTH - 56
        y = int(90 + (i // 2) * 105 + math.sin(t * 1.2 + i) * 7)
        if i % 3 == 0:
            _draw_rewards_crown(screen, x, y, scale=0.72)
        else:
            _blit_glow(screen, x, y, (255, 200, 55), 22, alpha=70)
            _draw_bg_star(screen, x, y, 10 + (i % 2) * 3, (255, 220, 85))

    # Braises
    for i in range(48):
        px = (i * 49 + int(math.sin(t * 1.1 + i) * 14)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 43 + t * (26 + i % 5 * 7)) % (WINDOW_HEIGHT + 20)))
        col = (255, 225, 105) if i % 2 == 0 else (255, 145, 45)
        if i % 6 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, (255, 240, 165))
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def _draw_music_background(screen, t, playing=False):
    """Menu Musique — Studio néon, colonnes, vinyles, ondes et égaliseur."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 12
    pulse = 0.55 + 0.45 * math.sin(t * (2.4 if playing else 1.4))
    _blit_glow(screen, cx, cy, (120, 80, 255), int(150 + 20 * pulse), alpha=50)
    _blit_glow(screen, cx, cy - 40, (60, 180, 255), int(120 + 16 * pulse), alpha=40)
    _draw_god_rays(
        screen, cx, 70, t, 14,
        (90, 180, 255, 12), (200, 90, 255, 9),
        length=520, spread=0.10, speed=0.12 if playing else 0.07,
    )

    # Colonnes de studio
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 22), (1, WINDOW_WIDTH - 42)):
        for layer, (w, a) in enumerate(((22, 24), (9, 55), (3, 130))):
            pygame.draw.rect(
                cols, (80 + layer * 25, 60 + layer * 20, 160 + layer * 25, a),
                (x0 + (22 - w) // 2, 50, w, WINDOW_HEIGHT - 100), border_radius=5,
            )
        for i in range(6):
            py = int((i * 95 + t * (55 if playing else 28) * (-side)) % (WINDOW_HEIGHT - 90)) + 45
            _blit_glow(screen, x0 + 11, py, (90, 200, 255) if i % 2 else (220, 100, 255), 14, alpha=85)
    screen.blit(cols, (0, 0))

    # Ondes concentriques
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    ring_speed = 90 if playing else 40
    for i in range(9):
        radius = int((t * ring_speed + i * 48) % 380) + 14
        fade = max(0.0, 1.0 - radius / 400.0)
        col = (60, 195, 255) if i % 2 == 0 else (205, 95, 255)
        pygame.draw.circle(rings, (*col, int(75 * fade)), (cx, cy), radius, 2)
        if i % 3 == 0:
            st = t * (0.5 if i % 2 == 0 else -0.4) + i
            _draw_neon_arc(rings, col, (cx, cy), radius, st, st + 1.8, width=2, glow_alpha=int(40 * fade))
    screen.blit(rings, (0, 0))

    # Ondes sinusoïdales
    wave_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    amp_w = 28 if playing else 12
    for col, spd, freq in (
        ((60, 210, 255, 70), 3.8, 0.022),
        ((215, 95, 255, 58), -3.0, 0.017),
        ((100, 255, 220, 40), 2.2, 0.028),
    ):
        pts = []
        for x in range(0, WINDOW_WIDTH + 12, 12):
            env = math.sin(math.pi * (x / WINDOW_WIDTH))
            y = cy + int(math.sin(x * freq + t * spd) * amp_w * env)
            pts.append((x, y))
        pygame.draw.lines(wave_surf, col, False, pts, 2)
    screen.blit(wave_surf, (0, 0))

    def draw_vinyl(vx, vy, radius, spin, accent):
        _blit_glow(screen, vx, vy, accent, int(radius * 1.7), alpha=75 if playing else 40)
        pygame.draw.circle(screen, (14, 14, 24), (vx, vy), radius)
        pygame.draw.circle(screen, (55, 65, 95), (vx, vy), radius, 2)
        for r in range(14, radius - 5, 5):
            pygame.draw.circle(screen, (36, 40, 64), (vx, vy), r, 1)
        sheen = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
        oc = radius + 4
        for off in (0.0, math.pi):
            pygame.draw.arc(
                sheen, (180, 220, 255, 80),
                (6, 6, radius * 2 - 4, radius * 2 - 4),
                spin + off, spin + off + 0.7, 5,
            )
        screen.blit(sheen, (vx - oc, vy - oc))
        pygame.draw.circle(screen, accent, (vx, vy), max(11, radius // 4))
        pygame.draw.circle(screen, (255, 225, 115), (vx, vy), max(4, radius // 11))
        pygame.draw.circle(screen, (16, 16, 26), (vx, vy), 2)

    spin = t * (2.8 if playing else 0.5)
    draw_vinyl(62, WINDOW_HEIGHT - 92, 58, spin, (210, 65, 130))
    draw_vinyl(WINDOW_WIDTH - 58, 86, 48, -spin * 0.85, (45, 185, 235))
    draw_vinyl(58, 100, 36, -spin * 1.1, (160, 90, 255))

    note_specs = (
        (68, 150, 1.10, 0.85, (90, 185, 255)),
        (145, 430, 0.90, 1.10, (195, 110, 255)),
        (WINDOW_WIDTH - 115, 210, 1.05, 0.75, (85, 230, 235)),
        (WINDOW_WIDTH - 86, 455, 0.85, 1.25, (255, 165, 105)),
        (44, 305, 0.78, 0.95, (235, 115, 195)),
        (WINDOW_WIDTH - 70, 320, 0.95, 1.05, (140, 220, 255)),
        (90, 520, 0.80, 0.88, (255, 140, 220)),
    )
    for ox, oy, scale, speed, color in note_specs:
        _draw_music_note(
            screen,
            ox + math.sin(t * speed) * 12,
            oy + math.cos(t * speed * 0.8) * 16,
            scale, color,
        )

    # Égaliseur
    n_bars = 32
    bar_w, gap = 11, 6
    total = n_bars * (bar_w + gap) - gap
    x0 = (WINDOW_WIDTH - total) // 2
    amp = 58 if playing else 20
    eq_speed = 5.0 if playing else 1.5
    base_y = WINDOW_HEIGHT - 16
    eq_layer = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(n_bars):
        phase = t * eq_speed + i * 0.42
        h_val = 8 + (math.sin(phase) * 0.5 + 0.5) * amp
        h_val += (math.sin(phase * 0.37 + i * 0.73) * 0.5 + 0.5) * (18 if playing else 6)
        h_int = int(h_val)
        mix = i / max(1, n_bars - 1)
        col = (int(45 + mix * 185), int(215 - mix * 95), int(255 - mix * 35))
        bx = x0 + i * (bar_w + gap)
        pygame.draw.rect(eq_layer, (*col, 55), (bx - 2, base_y - h_int - 2, bar_w + 4, h_int + 4), border_radius=4)
        pygame.draw.rect(eq_layer, (*col, 225), (bx, base_y - h_int, bar_w, h_int), border_radius=3)
        pygame.draw.rect(eq_layer, (235, 250, 255, 240), (bx, base_y - h_int - 5, bar_w, 3), border_radius=1)
        ref_h = max(3, h_int // 4)
        pygame.draw.rect(eq_layer, (*col, 45), (bx, base_y + 2, bar_w, min(12, ref_h)), border_radius=2)
    screen.blit(eq_layer, (0, 0))

    # Particules musicales
    for i in range(36):
        px = (i * 53 + int(math.sin(t * 1.1 + i) * 12)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 47 + t * (22 + i % 4 * 6)) % (WINDOW_HEIGHT + 20)))
        col = (120, 200, 255) if i % 3 else (220, 120, 255)
        if i % 5 == 0:
            _draw_rewards_sparkle(screen, px, py, 3, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def _draw_creative_maze_tile(surface, x, y, size, color, filled=False, alpha=160):
    """Petite case de labyrinthe holographique (mur ou chemin)."""
    rect = pygame.Rect(int(x), int(y), int(size), int(size))
    if filled:
        pygame.draw.rect(surface, (*color, alpha), rect, border_radius=2)
        pygame.draw.rect(surface, (*color, min(255, alpha + 50)), rect, 1, border_radius=2)
    else:
        pygame.draw.rect(surface, (*color, max(30, alpha // 3)), rect, border_radius=2)
        pygame.draw.rect(surface, (*color, alpha), rect, 1, border_radius=2)


def _draw_creative_pencil(screen, x, y, angle, scale=1.0):
    """Crayon d'architecte turquoise en perspective."""
    s = max(0.55, float(scale))
    layer = pygame.Surface((42, 14), pygame.SRCALPHA)
    pygame.draw.polygon(layer, (40, 210, 190, 220), ((2, 7), (10, 2), (34, 2), (38, 7), (34, 12), (10, 12)))
    pygame.draw.polygon(layer, (255, 230, 140, 230), ((34, 2), (40, 7), (34, 12)))
    pygame.draw.polygon(layer, (30, 40, 55, 240), ((38, 5), (41, 7), (38, 9)))
    pygame.draw.line(layer, (180, 255, 240, 180), (12, 4), (30, 4), 1)
    rotated = pygame.transform.rotozoom(layer, -math.degrees(angle), s)
    screen.blit(rotated, rotated.get_rect(center=(int(x), int(y))))


def _draw_creative_background(screen, t):
    """Mode Créatif — Atelier blueprint holographique : grille vivante, outils et scan."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    teal = (0, 235, 210)
    azure = (55, 170, 255)
    mint = (95, 255, 185)
    magenta = (255, 110, 210)

    # Halo central + rayons d'atelier
    _blit_glow(screen, cx, cy - 20, teal, 210, alpha=70)
    _blit_glow(screen, cx - 160, cy + 80, azure, 120, alpha=48)
    _blit_glow(screen, cx + 170, cy + 40, mint, 110, alpha=42)
    _draw_god_rays(screen, cx, 90, t, 10, (0, 230, 210, 10), (70, 160, 255, 7), length=500, spread=0.09, speed=0.11)

    # Planche holographique en bas (laisse le centre libre pour les boutons)
    board = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    cell = 18
    cols, rows = 13, 7
    ox = cx - (cols * cell) // 2
    oy = WINDOW_HEIGHT - rows * cell - 78
    pulse = 0.55 + 0.45 * math.sin(t * 1.4)
    for gy in range(rows):
        for gx in range(cols):
            # Motif de labyrinthe procédural qui « s'écrit » avec le temps
            seed = (gx * 17 + gy * 31) % 7
            phase = (t * 0.55 + gx * 0.18 + gy * 0.22) % (math.pi * 2)
            build = 0.5 + 0.5 * math.sin(phase)
            is_wall = seed in (0, 2, 5) or (gx in (0, cols - 1) or gy in (0, rows - 1))
            if gx == cols // 2 and gy == rows // 2:
                is_wall = False
            alpha = int((35 + 70 * build) * (0.70 + 0.30 * pulse))
            col = azure if (gx + gy + int(t)) % 5 == 0 else teal
            _draw_creative_maze_tile(
                board, ox + gx * cell, oy + gy * cell, cell - 2,
                col, filled=is_wall and build > 0.35, alpha=alpha,
            )
    # Cadre de la planche à dessin
    frame_rect = pygame.Rect(ox - 10, oy - 10, cols * cell + 20, rows * cell + 20)
    pygame.draw.rect(board, (70, 255, 230, 35), frame_rect, border_radius=10)
    pygame.draw.rect(board, (120, 255, 240, 110), frame_rect, 2, border_radius=10)
    # Coins lumineux
    for px, py in (
        (frame_rect.left, frame_rect.top),
        (frame_rect.right, frame_rect.top),
        (frame_rect.left, frame_rect.bottom),
        (frame_rect.right, frame_rect.bottom),
    ):
        pygame.draw.circle(board, (160, 255, 245, 180), (px, py), 3)
    screen.blit(board, (0, 0))

    # Scanners croisés (horizontal + vertical)
    scan = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    scan_x = int(((t * 95) % (WINDOW_WIDTH + 160)) - 80)
    for col_x in range(70):
        d = abs(col_x - 35) / 35.0
        a = int(34 * (1.0 - d) ** 2.1)
        pygame.draw.line(scan, (40, 250, 220, a), (scan_x - 35 + col_x, 0), (scan_x - 35 + col_x, WINDOW_HEIGHT))
    pygame.draw.line(scan, (170, 255, 245, 100), (scan_x, 0), (scan_x, WINDOW_HEIGHT), 1)
    scan_y = int(((t * 70) % (WINDOW_HEIGHT + 140)) - 70)
    for row_y in range(54):
        d = abs(row_y - 27) / 27.0
        a = int(26 * (1.0 - d) ** 2.1)
        pygame.draw.line(scan, (70, 180, 255, a), (0, scan_y - 27 + row_y), (WINDOW_WIDTH, scan_y - 27 + row_y))
    pygame.draw.line(scan, (150, 220, 255, 80), (0, scan_y), (WINDOW_WIDTH, scan_y), 1)
    screen.blit(scan, (0, 0))

    # Compas d'architecte multi-anneaux (centré un peu plus haut pour dégager les menus)
    compass_y = cy - 36
    draft = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, (r, col) in enumerate(((100, teal), (148, azure), (198, mint), (248, magenta))):
        st = t * (0.32 if i % 2 == 0 else -0.26) + i * 1.15
        _draw_neon_arc(draft, col, (cx, compass_y), r, st, st + 1.7, width=2, glow_alpha=26)
        _draw_neon_arc(draft, col, (cx, compass_y), r, st + math.pi, st + math.pi + 1.1, width=1, glow_alpha=18)
    # Aiguilles du compas
    needle = t * 0.55
    for ang, length, col in ((needle, 130, teal), (needle + math.pi * 0.55, 95, azure)):
        ex = cx + int(math.cos(ang) * length)
        ey = compass_y + int(math.sin(ang) * length)
        pygame.draw.line(draft, (*col, 140), (cx, compass_y), (ex, ey), 2)
        pygame.draw.circle(draft, (*col, 190), (ex, ey), 3)
    pygame.draw.circle(draft, (180, 255, 245, 200), (cx, compass_y), 5)
    screen.blit(draft, (0, 0))

    # Règles graduées (gauche, bas, haut)
    ruler = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for y in range(36, WINDOW_HEIGHT - 36, 14):
        tick = 14 if (y % 56 == 0) else 6
        a = 120 if tick > 10 else 70
        pygame.draw.line(ruler, (90, 250, 225, a), (12, y), (12 + tick, y), 1)
        pygame.draw.line(ruler, (90, 250, 225, a), (WINDOW_WIDTH - 12, y), (WINDOW_WIDTH - 12 - tick, y), 1)
    for x in range(36, WINDOW_WIDTH - 36, 14):
        tick = 14 if (x % 56 == 0) else 6
        a = 120 if tick > 10 else 70
        pygame.draw.line(ruler, (90, 250, 225, a), (x, WINDOW_HEIGHT - 12), (x, WINDOW_HEIGHT - 12 - tick), 1)
        pygame.draw.line(ruler, (70, 190, 255, a // 2), (x, 12), (x, 12 + tick), 1)
    screen.blit(ruler, (0, 0))

    # Tuiles / briques flottantes qui rejoignent la planche
    for i in range(14):
        progress = ((t * 0.18 + i * 0.11) % 1.0)
        side = -1 if i % 2 == 0 else 1
        start_x = 28 if side < 0 else WINDOW_WIDTH - 28
        start_y = 90 + (i * 37) % (WINDOW_HEIGHT - 160)
        end_x = ox + (i % cols) * cell + cell // 2
        end_y = oy + ((i * 3) % rows) * cell + cell // 2
        ease = progress * progress * (3 - 2 * progress)
        px = int(start_x + (end_x - start_x) * ease)
        py = int(start_y + (end_y - start_y) * ease + math.sin(t * 2 + i) * 4)
        sz = int(10 + 8 * (1.0 - ease))
        col = mint if i % 3 == 0 else (azure if i % 2 == 0 else teal)
        _blit_glow(screen, px, py, col, sz + 10, alpha=int(55 * (1.0 - ease * 0.5)))
        tile = pygame.Surface((sz + 4, sz + 4), pygame.SRCALPHA)
        _draw_creative_maze_tile(tile, 2, 2, sz, col, filled=True, alpha=int(140 + 80 * (1 - ease)))
        screen.blit(tile, tile.get_rect(center=(px, py)))

    # Outils flottants : crayons + diamants de sélection
    for i, (bx, by) in enumerate(((58, 150), (WINDOW_WIDTH - 58, 175), (70, WINDOW_HEIGHT - 140), (WINDOW_WIDTH - 66, WINDOW_HEIGHT - 125))):
        ang = t * (0.55 if i % 2 == 0 else -0.48) + i
        y = by + int(math.sin(t * 1.15 + i) * 8)
        _blit_glow(screen, bx, y, teal if i % 2 == 0 else azure, 36, alpha=55)
        if i % 2 == 0:
            _draw_creative_pencil(screen, bx, y, ang * 0.35, scale=0.95)
        else:
            # Carré de sélection holographique
            sel = pygame.Surface((34, 34), pygame.SRCALPHA)
            pygame.draw.rect(sel, (80, 240, 220, 40), (4, 4, 26, 26), border_radius=3)
            pygame.draw.rect(sel, (120, 255, 240, 200), (4, 4, 26, 26), 2, border_radius=3)
            for corner in ((4, 4), (22, 4), (4, 22), (22, 22)):
                pygame.draw.rect(sel, (200, 255, 250, 230), (*corner, 8, 2))
                pygame.draw.rect(sel, (200, 255, 250, 230), (*corner, 2, 8))
            rot = pygame.transform.rotate(sel, math.degrees(ang * 0.2))
            screen.blit(rot, rot.get_rect(center=(bx, y)))

    # Silhouettes Muncher / fantôme en mode « brouillon » sur les flancs
    draft_y = cy + int(math.sin(t * 0.9) * 10)
    _blit_glow(screen, 78, draft_y, MUNCHER_TEAL, 34, alpha=60)
    draw_muncher_body(
        screen, 78, draft_y, 14, MUNCHER_TEAL,
        (1 if math.cos(t * 0.9) >= 0 else -1, 0),
        abs(math.sin(t * 10)) > 0.35, (4, 18, 24),
    )
    ghost_x = WINDOW_WIDTH - 78
    ghost_col = (55, 170, 255) if int(t * 0.7) % 2 == 0 else (255, 120, 200)
    _blit_glow(screen, ghost_x, draft_y + 8, ghost_col, 34, alpha=55)
    draw_hunter_body(screen, ghost_x, draft_y + 8, 14, ghost_col, walk_phase=t * 7)

    # Hexagones wireframe d'angle
    for i, (bx, by, rad) in enumerate((
        (48, 95, 18), (WINDOW_WIDTH - 50, 105, 22),
        (52, WINDOW_HEIGHT - 85, 20), (WINDOW_WIDTH - 52, WINDOW_HEIGHT - 78, 17),
    )):
        ang = t * (0.50 if i % 2 == 0 else -0.42) + i
        y = by + int(math.sin(t * 1.2 + i) * 6)
        pts = [
            (bx + int(math.cos(ang + k * math.pi / 3) * rad),
             y + int(math.sin(ang + k * math.pi / 3) * rad))
            for k in range(6)
        ]
        _blit_glow(screen, bx, y, mint if i % 2 else teal, rad * 2, alpha=45)
        pygame.draw.polygon(screen, (110, 255, 230), pts, 2)

    # Particules / étincelles d'atelier
    for i in range(36):
        px = (i * 57 + int(math.sin(t * 0.85 + i) * 14)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 49 + t * (20 + i % 4 * 6)) % (WINDOW_HEIGHT + 24)))
        col = teal if i % 3 == 0 else (azure if i % 3 == 1 else mint)
        if i % 6 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def _draw_ranked_background(screen, t):
    """Classé — Arène améthyste, colonnes, anneaux et braises de combat."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    pulse = 0.55 + 0.45 * math.sin(t * 1.8)
    _blit_glow(screen, cx, cy, (200, 80, 255), int(170 + 18 * pulse), alpha=60)
    _draw_god_rays(screen, cx, 110, t, 14, (200, 75, 255, 12), (255, 185, 65, 9), length=520, spread=0.10, speed=0.13)

    # Colonnes d'arène
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 24), (1, WINDOW_WIDTH - 44)):
        for layer, (w, a) in enumerate(((26, 24), (12, 55), (4, 140))):
            pygame.draw.rect(cols, (140 + layer * 30, 50 + layer * 20, 200 + layer * 15, a), (x0 + (26 - w) // 2, 55, w, WINDOW_HEIGHT - 110), border_radius=6)
        for i in range(7):
            py = int((i * 88 + t * 50 * (-side)) % (WINDOW_HEIGHT - 90)) + 45
            _blit_glow(screen, x0 + 13, py, (255, 190, 80) if i % 2 else (220, 120, 255), 14, alpha=90)
    screen.blit(cols, (0, 0))

    # Chevrons de rang
    chev = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(8):
        y = int(WINDOW_HEIGHT - ((i * 88 + t * 48) % (WINDOW_HEIGHT + 60)))
        a = max(20, min(140, int(130 - abs(y - WINDOW_HEIGHT * 0.5) * 0.35)))
        col = (210, 95, 255, a) if i % 2 == 0 else (255, 195, 75, a)
        for sx in (52, WINDOW_WIDTH - 52):
            pygame.draw.lines(chev, col, False, ((sx - 18, y + 12), (sx, y - 8), (sx + 18, y + 12)), 3)
    screen.blit(chev, (0, 0))

    # Anneaux d'arène
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((210, 85, 255), (255, 185, 70), (255, 120, 200))):
        r = 120 + i * 46 + int(6 * math.sin(t * 1.8 + i))
        st = t * (0.55 if i % 2 == 0 else -0.42) + i * 0.8
        _draw_neon_arc(rings, col, (cx, cy), r, st, st + 2.3, width=2, glow_alpha=40)
        _draw_neon_arc(rings, col, (cx, cy), r, st + math.pi, st + math.pi + 1.6, width=2, glow_alpha=28)
    screen.blit(rings, (0, 0))

    # Estrade basse
    stage = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(24):
        a = int(40 * (1.0 - i / 24.0))
        pygame.draw.ellipse(stage, (160, 70, 220, a), (cx - 200 - i, WINDOW_HEIGHT - 70 - i // 2, 400 + i * 2, 40 + i // 2), 1)
    screen.blit(stage, (0, 0))

    for i in range(44):
        px = (i * 55 + int(math.sin(t * 1.2 + i) * 16)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 47 + t * (26 + i % 5 * 7)) % (WINDOW_HEIGHT + 24)))
        col = (225, 125, 255) if i % 3 else (255, 210, 85)
        if i % 6 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def _draw_trophy_background(screen, t):
    """Trophées — Panthéon doré, colonnes, couronnes, anneaux et pluie d'or."""
    cx = WINDOW_WIDTH // 2
    pulse = 0.55 + 0.45 * math.sin(t * 1.5)
    _blit_glow(screen, cx, 100, (255, 210, 80), int(160 + 22 * pulse), alpha=78)
    _blit_glow(screen, cx, WINDOW_HEIGHT // 2, (255, 180, 50), int(120 + 14 * pulse), alpha=40)
    _draw_god_rays(screen, cx, 72, t, 18, (255, 225, 105, 15), (255, 180, 55, 10), length=560, spread=0.09, speed=0.10)

    # Colonnes de panthéon
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for side, x0 in ((-1, 26), (1, WINDOW_WIDTH - 46)):
        for layer, (w, a) in enumerate(((26, 28), (12, 70), (4, 150))):
            pygame.draw.rect(cols, (170 + layer * 28, 130 + layer * 25, 40, a), (x0 + (26 - w) // 2, 55, w, WINDOW_HEIGHT - 110), border_radius=5)
        for i in range(6):
            py = int((i * 95 + t * 40 * (-side)) % (WINDOW_HEIGHT - 100)) + 50
            _blit_glow(screen, x0 + 13, py, (255, 210, 80), 14, alpha=85)
    screen.blit(cols, (0, 0))

    # Couronnes et étoiles
    _draw_rewards_crown(screen, 70, 100 + math.sin(t * 1.2) * 6, scale=1.05)
    _draw_rewards_crown(screen, WINDOW_WIDTH - 70, 100 + math.sin(t * 1.2 + 2.0) * 6, scale=1.05)
    _draw_rewards_crown(screen, 70, WINDOW_HEIGHT - 90 + math.sin(t * 1.1 + 1.0) * 5, scale=0.95)
    _draw_rewards_crown(screen, WINDOW_WIDTH - 70, WINDOW_HEIGHT - 90 + math.sin(t * 1.1 + 2.5) * 5, scale=0.95)

    for i in range(14):
        sx = 50 if i % 2 == 0 else WINDOW_WIDTH - 50
        sy = int(165 + (i // 2) * 62 + math.sin(t * 1.15 + i) * 6)
        _blit_glow(screen, sx, sy, (255, 215, 70), 20, alpha=70)
        _draw_bg_star(screen, sx, sy, 9 + (i % 2) * 3, (255, 228, 105))

    # Anneaux d'honneur
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((255, 215, 80), (255, 180, 60), (255, 240, 140))):
        r = 120 + i * 48 + int(6 * math.sin(t * 1.4 + i))
        st = t * (0.42 if i % 2 == 0 else -0.34) + i * 0.7
        _draw_neon_arc(rings, col, (cx, WINDOW_HEIGHT // 2), r, st, st + 2.2, width=2, glow_alpha=38)
        _draw_neon_arc(rings, col, (cx, WINDOW_HEIGHT // 2), r, st + math.pi, st + math.pi + 1.5, width=2, glow_alpha=28)
    screen.blit(rings, (0, 0))

    for i in range(52):
        px = (i * 49 + int(math.sin(t * 0.9 + i) * 12)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 53 + t * (20 + i % 4 * 6)) % (WINDOW_HEIGHT + 24)))
        tw = 0.5 + 0.5 * math.sin(t * 2.8 + i)
        if i % 5 == 0 and tw > 0.6:
            _draw_rewards_sparkle(screen, px, py, int(3 + tw * 4), (255, 245, 175))
        else:
            pygame.draw.circle(screen, (255, int(205 + 40 * tw), int(85 + 65 * tw)), (px, py), 1 + (i % 2))


_SETTINGS_BASE_VERSION = "v3"


def _draw_settings_background(screen, t):
    """Paramètres — salle de contrôle cyber (aurore, engrenages, scan, grille vive)."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    pulse = 0.55 + 0.45 * math.sin(t * 1.5)
    fx = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)

    # Nébuleuses froides
    for i, (bx, by, rad, col, spd) in enumerate((
        (0.28, 0.30, 150, (70, 140, 230), 0.16),
        (0.74, 0.36, 160, (120, 100, 220), -0.12),
        (0.50, 0.78, 170, (60, 180, 220), 0.10),
    )):
        nx = int(WINDOW_WIDTH * (bx + 0.03 * math.sin(t * spd + i)))
        ny = int(WINDOW_HEIGHT * (by + 0.025 * math.cos(t * spd * 0.9 + i)))
        _blit_glow(screen, nx, ny, col, rad, alpha=36 + i * 4)

    # Rubans techniques (aurore bleue)
    for band, (base_y, col, spd, freq, amp, thick) in enumerate((
        (110, (70, 180, 255, 22), 0.70, 0.010, 22, 40),
        (200, (120, 110, 255, 18), -0.55, 0.008, 28, 46),
        (340, (60, 210, 230, 14), 0.42, 0.012, 20, 36),
        (470, (150, 140, 255, 12), -0.35, 0.009, 24, 34),
    )):
        top_pts, bot_pts = [], []
        for x in range(0, WINDOW_WIDTH + 24, 20):
            y1 = base_y + int(
                math.sin(x * freq + t * spd) * amp
                + math.cos(x * freq * 0.55 - t * spd * 0.7) * (amp * 0.4)
            )
            top_pts.append((x, y1))
            bot_pts.append((x, y1 + thick))
        pygame.draw.polygon(fx, col, top_pts + bot_pts[::-1])

    _blit_glow(screen, cx, cy, (90, 170, 240), int(160 + 22 * pulse), alpha=55)
    _draw_god_rays(
        screen, cx, 70, t, 12,
        (90, 180, 255, 12), (160, 140, 255, 8),
        length=500, spread=0.11, speed=0.09,
    )

    screen.blit(fx, (0, 0))

    # Engrenages (coins + latéraux, hors zone UI centrale)
    _draw_cogwheel(screen, 58, 110, 48, 10, t * 0.48, (45, 70, 110), (140, 195, 245))
    _draw_cogwheel(screen, 112, 168, 32, 8, -t * 0.58 + 0.3, (35, 58, 95), (120, 175, 225))
    _draw_cogwheel(screen, WINDOW_WIDTH - 60, WINDOW_HEIGHT - 98, 54, 12, -t * 0.40, (45, 70, 110), (140, 195, 245))
    _draw_cogwheel(screen, WINDOW_WIDTH - 124, WINDOW_HEIGHT - 50, 34, 8, t * 0.60 + 0.2, (35, 58, 95), (120, 175, 225))
    _draw_cogwheel(screen, WINDOW_WIDTH - 54, 112, 38, 8, t * 0.44, (40, 64, 100), (130, 185, 235))
    _draw_cogwheel(screen, 64, WINDOW_HEIGHT - 86, 40, 9, -t * 0.42, (40, 64, 100), (130, 185, 235))

    # Anneaux holographiques elliptiques
    for idx, (rad, squash, col, spd, arc_len) in enumerate((
        (120, 0.72, (90, 190, 255), 0.42, 2.2),
        (175, 0.68, (160, 140, 255), -0.32, 1.9),
        (230, 0.64, (100, 220, 240), 0.22, 1.6),
    )):
        r = rad + int(6 * math.sin(t * 1.3 + idx))
        box = r * 2 + 10
        ellipse = pygame.Surface((box, int(box * squash) + 10), pygame.SRCALPHA)
        ecx, ecy = box // 2, ellipse.get_height() // 2
        st = t * spd + idx * 1.2
        _draw_neon_arc(ellipse, col, (ecx, ecy), r - 2, st, st + arc_len, width=2, glow_alpha=38)
        _draw_neon_arc(
            ellipse, col, (ecx, ecy), r - 2,
            st + math.pi, st + math.pi + arc_len * 0.7,
            width=2, glow_alpha=28,
        )
        screen.blit(ellipse, ellipse.get_rect(center=(cx, cy + 10)))

    # Particules / étincelles froides
    for i in range(48):
        px = (i * 59 + int(t * (7 + i % 5))) % WINDOW_WIDTH
        py = (i * 51 + int(math.sin(t * 0.95 + i) * 7)) % WINDOW_HEIGHT
        if 80 < px < WINDOW_WIDTH - 80 and 90 < py < WINDOW_HEIGHT - 80:
            continue
        tw = 0.35 + 0.65 * abs(math.sin(t * 2.5 + i))
        if i % 6 == 0 and tw > 0.6:
            _draw_rewards_sparkle(screen, px, py, int(2 + tw * 3), (170, 220, 255))
        else:
            pygame.draw.circle(screen, (int(130 * tw), int(185 * tw), 240), (px, py), 1 + (i % 3 == 0))


def _draw_tutorial_background(screen, t):
    """Tutoriel — Académie cyber-azur avec constellations lumineuses et nœuds de guidage."""
    base_nodes = (
        (68, 92), (185, 62), (448, 72), (558, 108),
        (54, 245), (576, 252),
        (72, 415), (552, 428),
        (172, 556), (455, 548),
    )
    nodes = [
        (
            int(bx + math.sin(t * 0.75 + i * 1.1) * 10),
            int(by + math.cos(t * 0.65 + i * 1.4) * 10),
        )
        for i, (bx, by) in enumerate(base_nodes)
    ]

    # Anneaux holographiques doux au centre
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    holo = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, r in enumerate((120, 185, 248)):
        st = t * (0.30 if i % 2 == 0 else -0.24) + i * 1.3
        _draw_neon_arc(holo, (75, 200, 255), (cx, cy), r, st, st + 1.9, width=2, glow_alpha=28)
    screen.blit(holo, (0, 0))

    net = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            d = math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1])
            if d < 235:
                a = int(68 * (1.0 - d / 235.0))
                pygame.draw.line(net, (95, 205, 255, a), nodes[i], nodes[j], 1)
    screen.blit(net, (0, 0))

    font_q = get_game_font(18)
    for i, (x, y) in enumerate(nodes):
        _blit_glow(screen, x, y, (50, 195, 255), 24, alpha=68)
        pygame.draw.circle(screen, (18, 58, 122), (x, y), 12)
        pygame.draw.circle(screen, (125, 225, 255), (x, y), 12, 2)
        q = font_q.render("?", True, (205, 245, 255))
        screen.blit(q, q.get_rect(center=(x, y)))

    for i in range(24):
        px = (i * 67 + int(t * 10)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 53 + t * (16 + i % 4 * 5)) % (WINDOW_HEIGHT + 20)))
        pygame.draw.circle(screen, (140, 225, 255), (px, py), 1 + (i % 2))


def _draw_perso_background(screen, t):
    """Profil — galerie magenta, projecteurs, colonnes, anneaux et cristaux."""
    cx = WINDOW_WIDTH // 2
    pulse = 0.55 + 0.45 * math.sin(t * 1.45)

    _blit_glow(screen, cx, 60, (255, 60, 160), int(220 + 28 * pulse), alpha=88)
    _blit_glow(screen, 30, WINDOW_HEIGHT // 2, (120, 50, 200), 140, alpha=62)
    _blit_glow(screen, WINDOW_WIDTH - 30, WINDOW_HEIGHT // 2, (255, 90, 140), 140, alpha=58)
    _blit_glow(screen, cx, WINDOW_HEIGHT - 30, (160, 40, 220), 190, alpha=70)
    _draw_god_rays(
        screen, cx, 10, t, 14,
        (255, 70, 160, 22), (160, 60, 255, 16),
        length=540, spread=0.11, speed=0.12,
    )

    # Projecteurs croisés
    spots = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    sway = math.sin(t * 0.55) * 55
    pygame.draw.polygon(
        spots, (255, 70, 160, 22),
        ((0, 0), (int(210 + sway), WINDOW_HEIGHT), (int(400 + sway), WINDOW_HEIGHT)),
    )
    pygame.draw.polygon(
        spots, (140, 60, 255, 20),
        (
            (WINDOW_WIDTH, 0),
            (int(WINDOW_WIDTH - 400 - sway), WINDOW_HEIGHT),
            (int(WINDOW_WIDTH - 210 - sway), WINDOW_HEIGHT),
        ),
    )
    screen.blit(spots, (0, 0))

    # Colonnes
    cols = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for x0, col_a, col_b in (
        (4, (255, 60, 160), (255, 150, 70)),
        (WINDOW_WIDTH - 18, (200, 70, 255), (255, 90, 160)),
    ):
        pygame.draw.rect(cols, (*col_a, 55), (x0, 50, 14, WINDOW_HEIGHT - 90), border_radius=6)
        pygame.draw.rect(cols, (*col_b, 160), (x0 + 4, 50, 5, WINDOW_HEIGHT - 90), border_radius=3)
        for i in range(5):
            py = int((i * 110 + t * 40) % (WINDOW_HEIGHT - 100)) + 50
            _blit_glow(screen, x0 + 7, py, col_b if i % 2 else col_a, 16, alpha=80)
    screen.blit(cols, (0, 0))

    # Anneaux holographiques
    rings = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i, col in enumerate(((255, 70, 160), (180, 60, 255), (255, 140, 70))):
        r = 115 + i * 48 + int(8 * math.sin(t * 1.5 + i))
        st = t * (0.48 if i % 2 == 0 else -0.38) + i
        _draw_neon_arc(rings, col, (cx, WINDOW_HEIGHT // 2 - 20), r, st, st + 2.1, width=2, glow_alpha=40)
        _draw_neon_arc(rings, col, (cx, WINDOW_HEIGHT + 8), r + 20, st + 1.0, st + 3.0, width=3, glow_alpha=48)
    screen.blit(rings, (0, 0))

    # Cristaux
    bokeh_cols = ((255, 70, 160), (180, 70, 255), (255, 140, 70), (220, 60, 200))
    perim_spots = (
        (32, 86), (WINDOW_WIDTH - 32, 90),
        (26, 245), (WINDOW_WIDTH - 26, 255),
        (32, 420), (WINDOW_WIDTH - 32, 430),
        (44, 555), (WINDOW_WIDTH - 44, 560),
        (145, 54), (WINDOW_WIDTH - 145, 56),
        (70, 160), (WINDOW_WIDTH - 70, 170),
    )
    for i, (bx, by) in enumerate(perim_spots):
        col = bokeh_cols[i % len(bokeh_cols)]
        hi = tuple(min(255, c + 55) for c in col)
        px = int(bx + math.sin(t * 0.85 + i) * 9)
        py = int(by + math.cos(t * 0.7 + i * 1.15) * 9)
        _blit_glow(screen, px, py, col, 24 + (i % 3) * 5, alpha=82)
        _draw_crystal_diamond(screen, px, py, 7, 11, col, highlight=hi, alpha=200)

    for i in range(40):
        px = (i * 59 + int(math.sin(t * 1.0 + i) * 10)) % WINDOW_WIDTH
        py = int(WINDOW_HEIGHT - ((i * 47 + t * (16 + i % 4 * 5)) % (WINDOW_HEIGHT + 20)))
        col = (255, 90, 170) if i % 2 == 0 else (200, 80, 255)
        if i % 6 == 0:
            _draw_rewards_sparkle(screen, px, py, 3, col)
        else:
            pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))


def _draw_luxury_frame(screen, frame, frame2):
    """Cadre biseauté néon discret + équerres lumineuses aux 4 coins."""
    w, h = screen.get_size()
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(overlay, (*frame, 130), (4, 4, w - 8, h - 8), 2, border_radius=14)
    pygame.draw.rect(overlay, (*frame2, 70), (10, 10, w - 20, h - 20), 1, border_radius=11)

    # Équerres lumineuses aux 4 coins
    cl = 22
    m = 8
    corners = (
        ((m, m + cl), (m, m), (m + cl, m)),
        ((w - m - cl, m), (w - m, m), (w - m, m + cl)),
        ((m, h - m - cl), (m, h - m), (m + cl, h - m)),
        ((w - m - cl, h - m), (w - m, h - m), (w - m, h - m - cl)),
    )
    for pts in corners:
        pygame.draw.lines(overlay, (*frame2, 210), False, pts, 3)
    screen.blit(overlay, (0, 0))


def _draw_page_background(screen, theme="menu", playing=False, scroll_offset=0, content_bottom=None):
    """Fond décoratif animé haute qualité selon le type de page."""
    t = pygame.time.get_ticks() / 1000.0
    theme = theme if theme in _BG_THEMES else "menu"
    _, _, frame, frame2 = _BG_THEMES[theme]

    if theme == "menu":
        draw_exceptional_main_menu_background(screen, t)
    elif theme == "start":
        draw_animated_screen_font_background(
            screen, t, scroll_offset=scroll_offset, content_bottom=content_bottom
        )
    elif theme == "shop":
        draw_exceptional_shop_background(screen, t)
    elif theme == "boutique":
        draw_exceptional_boutique_background(screen, t)
    elif theme == "poche":
        draw_exceptional_poche_background(screen, t)
    elif theme == "inventory":
        draw_exceptional_inventory_background(screen, t)
    elif theme == "rewards":
        draw_exceptional_rewards_background(screen, t)
    elif theme == "defis":
        draw_exceptional_defis_background(screen, t)
    elif theme == "play":
        draw_exceptional_play_menu_background(screen, t)
    else:
        if theme == "settings":
            cache_key = f"settings:{_SETTINGS_BASE_VERSION}"
            if cache_key not in _THEME_BASE_CACHE:
                _THEME_BASE_CACHE.pop("settings", None)
                _PAGE_BG_GRADIENTS.pop("settings", None)
        screen.blit(_get_rich_base(theme), (0, 0))
        if theme == "settings":
            _THEME_BASE_CACHE[f"settings:{_SETTINGS_BASE_VERSION}"] = True
        if theme == "pass":
            _draw_pass_background(screen, t)
        elif theme == "music":
            _draw_music_background(screen, t, playing=playing)
        elif theme == "creative":
            _draw_creative_background(screen, t)
        elif theme == "ranked":
            _draw_ranked_background(screen, t)
        elif theme == "trophy":
            _draw_trophy_background(screen, t)
        elif theme == "settings":
            _draw_settings_background(screen, t)
        elif theme == "tutorial":
            _draw_tutorial_background(screen, t)
        elif theme == "perso":
            _draw_perso_background(screen, t)

    _draw_luxury_frame(screen, frame, frame2)


def redraw_page_frame(screen, theme="menu"):
    """Replace le cadre néon par-dessus le contenu (scroll des comptes, etc.)."""
    theme = theme if theme in _BG_THEMES else "menu"
    _, _, frame, frame2 = _BG_THEMES[theme]
    _draw_luxury_frame(screen, frame, frame2)


def _draw_music_listener_background(screen, playing=False):
    """Fond du menu musique (vinyles, notes, égaliseur lumineux)."""
    _draw_page_background(screen, "music", playing=playing)


_LIGHT_GALLERY_BASE = None
_SKIN_BG_BASE_CACHE = {}


def _get_skin_bg_base(w, h, active_tab="skin"):
    """Base pré-rendue luxueuse pour l'écran Skin (dégradé 3 tons + halos + losanges + vignette)."""
    key = (w, h, active_tab)
    if key in _SKIN_BG_BASE_CACHE:
        return _SKIN_BG_BASE_CACHE[key]

    palettes = {
        "skin": {
            "stops": ((18, 8, 34), (42, 14, 68), (11, 7, 26)),
            "nebula": (195, 70, 215),
            "glows": (
                (0.50, 0.24, 0.50, (235, 95, 205), 0.30),
                (0.16, 0.60, 0.40, (105, 95, 255), 0.24),
                (0.86, 0.72, 0.42, (255, 185, 75), 0.22),
            ),
            "pat_col": (235, 155, 255, 17),
        },
        "accessoire": {
            "stops": ((7, 14, 34), (16, 38, 76), (8, 12, 28)),
            "nebula": (55, 150, 240),
            "glows": (
                (0.50, 0.22, 0.50, (75, 190, 255), 0.30),
                (0.15, 0.65, 0.40, (95, 110, 245), 0.22),
                (0.85, 0.72, 0.42, (255, 195, 80), 0.20),
            ),
            "pat_col": (135, 205, 255, 17),
        },
        "vente": {
            "stops": ((24, 13, 6), (56, 28, 10), (16, 9, 6)),
            "nebula": (225, 135, 35),
            "glows": (
                (0.50, 0.24, 0.50, (255, 185, 65), 0.30),
                (0.16, 0.70, 0.40, (235, 105, 45), 0.22),
                (0.84, 0.68, 0.40, (255, 215, 95), 0.22),
            ),
            "pat_col": (255, 205, 110, 17),
        },
    }
    spec = palettes.get(active_tab, palettes["skin"])

    if _HAS_NUMPY:
        y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        c0, c1, c2 = [np.array(c, dtype=np.float32) for c in spec["stops"]]
        mid_m = np.clip(y * 2.0, 0.0, 1.0)[:, :, None]
        bot_m = np.clip((y - 0.5) * 2.0, 0.0, 1.0)[:, :, None]
        img = np.where(y[:, :, None] < 0.5, c0 * (1.0 - mid_m) + c1 * mid_m, c1 * (1.0 - bot_m) + c2 * bot_m)
        # Nébuleuse douce multi-ondes
        neb = (
            0.5
            + 0.28 * np.sin(x * 5.2 + y * 3.1)
            + 0.22 * np.cos(x * 3.6 - y * 4.8 + 0.9)
        )
        neb = np.clip((neb - 0.32) / 0.68, 0.0, 1.0) ** 1.7
        img = img + np.array(spec["nebula"], dtype=np.float32) * (neb[:, :, None] * 0.16)
        # Halos lumineux atmosphériques
        for gx, gy, rad, col, st in spec["glows"]:
            d = np.sqrt((x - gx) ** 2 + (y - gy) ** 2) / rad
            f = np.clip(1.0 - d, 0.0, 1.0) ** 2.1
            img = img + np.array(col, dtype=np.float32) * (f[:, :, None] * st)
        # Vignette cinématique douce
        vx = (x - 0.5) * 1.85
        vy = (y - 0.5) * 1.85
        vig = np.clip(1.0 - (vx * vx + vy * vy) * 0.24, 0.52, 1.0)
        img = img * vig[:, :, None]
        rgb = np.clip(img, 0, 255).astype(np.uint8)
        base = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))
    else:
        base = pygame.Surface((w, h))
        base.fill(spec["stops"][1])

    _draw_pattern_overlay(base, "artdeco", spec["pat_col"])
    _SKIN_BG_BASE_CACHE[key] = base
    return base


def draw_exceptional_skin_background(screen, active_tab="skin"):
    """Fond galerie cosmique — projecteurs, colonnes, anneaux et cristaux."""
    w, h = screen.get_size()
    screen.blit(_get_skin_bg_base(w, h, active_tab), (0, 0))
    t = pygame.time.get_ticks() / 1000.0
    cx = w // 2

    accents = {
        "skin": ((235, 95, 205), (120, 210, 255), (255, 215, 105)),
        "accessoire": ((75, 185, 255), (135, 245, 220), (255, 215, 105)),
        "vente": ((255, 175, 55), (255, 225, 125), (255, 120, 65)),
    }
    c_main, c_sec, c_gold = accents.get(active_tab, accents["skin"])
    pulse = 0.55 + 0.45 * math.sin(t * 1.5)
    _blit_glow(screen, cx, 70, c_main, int(160 + 20 * pulse), alpha=70)
    _draw_god_rays(
        screen, cx, 40, t, 12,
        (*c_main, 12), (*c_sec, 8),
        length=500, spread=0.10, speed=0.11,
    )

    beams = pygame.Surface((w, h), pygame.SRCALPHA)
    for idx, bx_ratio in enumerate((0.18, 0.50, 0.82)):
        sway = math.sin(t * (0.45 + idx * 0.12) + idx * 1.9) * 58
        top_x = int(w * bx_ratio)
        bot_x = int(top_x + sway)
        spread = 88 + idx * 10
        col = c_main if idx == 1 else c_sec
        pts = (
            (top_x - 16, 0),
            (top_x + 16, 0),
            (bot_x + spread, h),
            (bot_x - spread, h),
        )
        pygame.draw.polygon(beams, (*col, 16), pts)
    screen.blit(beams, (0, 0))

    # Colonnes de galerie
    cols = pygame.Surface((w, h), pygame.SRCALPHA)
    for x0, ca, cb in ((6, c_main, c_gold), (w - 20, c_sec, c_main)):
        pygame.draw.rect(cols, (*ca, 40), (x0, 55, 14, h - 100), border_radius=5)
        pygame.draw.rect(cols, (*cb, 130), (x0 + 4, 55, 5, h - 100), border_radius=3)
        for i in range(5):
            py = int((i * 100 + t * 35) % (h - 100)) + 50
            _blit_glow(screen, x0 + 7, py, cb if i % 2 else ca, 14, alpha=75)
    screen.blit(cols, (0, 0))

    for bx, by, rad, col, alpha in (
        (w * 0.18 + math.sin(t * 0.7) * 28, h * 0.30 + math.cos(t * 0.6) * 18, 118, c_main, 85),
        (w * 0.82 + math.cos(t * 0.65) * 26, h * 0.34 + math.sin(t * 0.55) * 18, 112, c_sec, 80),
        (w * 0.50 + math.sin(t * 0.5) * 34, h * 0.82 + math.cos(t * 0.5) * 14, 130, c_gold, 75),
    ):
        _blit_glow(screen, bx, by, col, rad, alpha=alpha)

    # Anneaux
    rings = pygame.Surface((w, h), pygame.SRCALPHA)
    for i, col in enumerate((c_main, c_sec, c_gold)):
        r = 120 + i * 46 + int(6 * math.sin(t * 1.4 + i))
        st = t * (0.45 if i % 2 == 0 else -0.35) + i
        _draw_neon_arc(rings, col, (cx, h // 2 + 20), r, st, st + 2.0, width=2, glow_alpha=36)
    screen.blit(rings, (0, 0))

    for i in range(12):
        px = int((i * 73 + math.sin(t * 0.65 + i * 1.3) * 18) % (w - 30) + 15)
        py = int(h - ((i * 67 + t * (12 + (i % 3) * 5)) % (h + 24)))
        col = c_gold if i % 3 == 0 else (c_main if i % 2 == 0 else c_sec)
        _draw_crystal_diamond(screen, px, py, 6, 10, col, alpha=95)

    for i in range(36):
        px = int((i * 53 + math.sin(t * 0.9 + i) * 12) % w)
        py = int(h - ((i * 47 + t * (16 + (i % 4) * 5)) % (h + 16)))
        if i % 5 == 0:
            _draw_rewards_sparkle(screen, px, py, 4, c_gold)
        else:
            c_dot = c_sec if i % 2 == 0 else c_main
            pygame.draw.circle(screen, c_dot, (px, py), 1 + (i % 2))

    _draw_luxury_frame(screen, c_main, c_gold)


def draw_light_gallery_background(screen, active_tab="skin"):
    """Fond studio clair perlé/pastel pour les menus Skin/Accessoire/Vente (texte noir lisible)."""
    global _LIGHT_GALLERY_BASE
    w, h = screen.get_size()
    if _LIGHT_GALLERY_BASE is None or _LIGHT_GALLERY_BASE.get_size() != (w, h):
        if _HAS_NUMPY:
            y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
            top = np.array((250, 248, 255), dtype=np.float32)
            bot = np.array((235, 240, 252), dtype=np.float32)
            img = top * (1.0 - y[:, :, None]) + bot * y[:, :, None]
            # Doux halos pastel dans les coins
            for gx, gy, rad, col, st in (
                (0.14, 0.28, 0.45, (255, 205, 235), 0.20),
                (0.86, 0.35, 0.45, (195, 230, 255), 0.22),
                (0.50, 0.90, 0.50, (255, 232, 195), 0.18),
            ):
                d = np.sqrt((x - gx) ** 2 + (y - gy) ** 2) / rad
                f = np.clip(1.0 - d, 0.0, 1.0) ** 2.0
                img = img * (1.0 - f[:, :, None] * st) + np.array(col, dtype=np.float32) * (f[:, :, None] * st)
            rgb = np.clip(img, 0, 255).astype(np.uint8)
            base = pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))
        else:
            base = pygame.Surface((w, h))
            base.fill((245, 247, 254))
        _draw_pattern_overlay(base, "waves", (150, 165, 215, 24))
        _LIGHT_GALLERY_BASE = base

    screen.blit(_LIGHT_GALLERY_BASE, (0, 0))
    t = pygame.time.get_ticks() / 1000.0
    accent = (225, 130, 205) if active_tab == "skin" else ((105, 175, 240) if active_tab == "accessoire" else (255, 190, 85))
    # Douces bulles pastel flottantes très subtiles
    bubbles = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(10):
        bx = int(35 + (i * 89 + math.sin(t * 0.5 + i) * 14) % (w - 70))
        by = int(120 + (i * 71 + math.cos(t * 0.45 + i * 1.2) * 12) % (h - 150))
        rad = 14 + (i % 3) * 8
        pygame.draw.circle(bubbles, (*accent, 22), (bx, by), rad)
        pygame.draw.circle(bubbles, (*accent, 42), (bx, by), rad, 1)
    screen.blit(bubbles, (0, 0))

