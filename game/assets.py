"""Polices, caches de rendu, badges de profil, scan d'images et bouton retour."""

import math
import os
import pygame

from game.constants import (
    BLACK,
    CELL_SIZE,
    DARK_BLUE,
    DEFAULT_GAME_CHARACTER,
    EXIT_PORTAL_CELL,
    GRID_HEIGHT,
    GRID_WIDTH,
    RED,
    UI_SCALE,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_hunter_body,
    draw_muncher_body,
    ghost_avatar_color,
    is_hex_player_avatar,
    is_zombie_avatar,
)

def draw_profile_zombie_animated(screen, cx, cy, circle_radius, color=None, avatar_key=None):
    """Fantôme animé centré dans le badge de profil (couleur selon l'avatar)."""
    if color is None:
        color = ghost_avatar_color(avatar_key) if avatar_key else RED
    phase = pygame.time.get_ticks() / 1000.0 * 7.0
    diam = circle_radius * 2
    surf = pygame.Surface((diam, diam), pygame.SRCALPHA)
    z_r = max(10, int(circle_radius * 0.55))
    draw_hunter_body(surf, circle_radius, int(circle_radius * 1.05), z_r, color, walk_phase=phase)
    surf.blit(_get_circle_mask(circle_radius), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(surf, (cx - circle_radius, cy - circle_radius))

def draw_profile_hex_animated(screen, cx, cy, circle_radius, color=None):
    """Hexagone jaune animé (bouche) pour les avatars joueur."""
    if color is None:
        color = YELLOW
    mouth = (pygame.time.get_ticks() // 200) % 2 == 0
    diam = circle_radius * 2
    surf = pygame.Surface((diam, diam), pygame.SRCALPHA)
    draw_muncher_body(
        surf, circle_radius, circle_radius, max(10, int(circle_radius * 0.72)),
        color, (1, 0), mouth, (0, 0, 0, 0),
    )
    surf.blit(_get_circle_mask(circle_radius), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(surf, (cx - circle_radius, cy - circle_radius))

# Configuration des images de font / avatar
FONT_DIR = os.path.join("avatar_et_font", "font")

AVATAR_DIR = os.path.join("avatar_et_font", "avatar")

FONT_IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.webp')

FONT_IMAGE_EXCLUDE = {
    "avatar.png",
    "avatar_muncher.png",
    "avatar_zombie.png",
    "avatar.jpg",
    "avatar.jpeg",
    "char_pr.png",
}

LEGACY_FONT_MAPPINGS = {
    "font1": ["font tout bleu.png", "font_tout_bleu.png", "font.png"],
    "font2": ["font_arc_en_ciel.png"],  # ancien id — le fichier "font arc en ciel.png" est un avatar
    "font3": ["tout pleins de couleur.png", "carré carré.png"]
}

FONT_GRID_IMAGE_SIZE = 80 * UI_SCALE

FONT_GRID_SPACING = 90 * UI_SCALE

FONT_GRID_START_Y = 120 * UI_SCALE

# Fonts déblocables : toujours en dernière ligne du menu Font
UNLOCKABLE_FONT_BASENAMES = (
    "font_08_espace_etoiles.png",
    "font_09_energie_power.png",
    "font_12_cosmos_violet.png",
    "font_18_lave.png",
    "font_22_eclair.png",
)

UNLOCKABLE_FONT_ORDER = {name: i for i, name in enumerate(UNLOCKABLE_FONT_BASENAMES)}

# Conditions + texte au survol (ordre = dernière ligne du menu Font)
UNLOCKABLE_FONT_HINTS = {
    "font_08_espace_etoiles.png": "Pour débloquer : avoir 20 abonnés",
    "font_09_energie_power.png": "Pour débloquer : avoir 50 likes sur 1 map",
    "font_12_cosmos_violet.png": "Pour débloquer : avoir 30 abonnés et 60 likes",
    "font_18_lave.png": "Pour débloquer : avoir 200 likes sur toutes tes maps",
    "font_22_eclair.png": "Pour débloquer : avoir 100 abonnés et 1000 likes",
}

# Avatars déblocables : toujours en dernière ligne du menu Avatar
UNLOCKABLE_AVATAR_BASENAMES = (
    "avatar_15_etoile.png",
    "avatar_26_etoile_or.png",
    "avatar_28_bouclier_vert.png",
    "avatar_56_coeur_rouge.png",
    "avatar_57_lune_argent.png",
    "avatar_58_triangle_rouge.png",
    "avatar_60_spirale_turbo.png",
)

UNLOCKABLE_AVATAR_ORDER = {name: i for i, name in enumerate(UNLOCKABLE_AVATAR_BASENAMES)}

# Conditions + texte au survol (ordre = dernière ligne du menu Avatar)
UNLOCKABLE_AVATAR_HINTS = {
    "avatar_15_etoile.png": "Pour débloquer : avoir 20 abonnés",
    "avatar_26_etoile_or.png": "Pour débloquer : avoir 50 likes sur 1 map",
    "avatar_28_bouclier_vert.png": "Pour débloquer : avoir 30 abonnés et 60 likes",
    "avatar_56_coeur_rouge.png": "Pour débloquer : avoir 40 abonnés",
    "avatar_57_lune_argent.png": "Pour débloquer : avoir 80 likes sur 1 map",
    "avatar_58_triangle_rouge.png": "Pour débloquer : avoir 50 abonnés et 100 likes",
    "avatar_60_spirale_turbo.png": "Pour débloquer : avoir 100 abonnés et 500 likes",
}

# Caches assets (évite recharger disque / recréer des surfaces à chaque frame)
_image_cache = {}

_character_surface_cache = {}

_font_grid_surface_cache = {}

_font_files_cache = None

_character_roster_cache = None

_font_cache = {}

_profile_badge_cache = {}

_circle_mask_cache = {}

_maze_layer_cache = {"key": None, "surface": None}

_CACHE_LIMIT = 64

def get_game_font(size):
    if size not in _font_cache:
        _font_cache[size] = pygame.font.Font(None, size)
    return _font_cache[size]


def draw_arcade_menu_button(
    screen,
    rect,
    label,
    *,
    fill,
    accent,
    font_size=42,
    radius=14,
    mouse_pos=None,
    pulse=False,
    icon=None,
    accent_bar=None,
):
    """Bouton arcade néon : ombre, halo, dégradé, bordure, reflet, label.

    accent_bar : barre verticale gauche. Par défaut uniquement s'il y a un label
    (évite le trait fantôme sur les cartes/panneaux sans texte).
    """
    if mouse_pos is None:
        mouse_pos = pygame.mouse.get_pos()
    hovered = bool(mouse_pos and rect.collidepoint(mouse_pos))
    now = pygame.time.get_ticks() / 1000.0
    breath = 0.55 + 0.45 * math.sin(now * (4.2 if pulse else 1.6) + rect.y * 0.01)
    if hovered:
        breath = 0.85 + 0.15 * math.sin(now * 6.0)
    if accent_bar is None:
        accent_bar = bool(label) and icon != "burger"

    shadow = rect.move(0, 4)
    pygame.draw.rect(screen, (0, 0, 0), shadow, border_radius=radius)

    glow_a = int((70 if hovered else 42) + 28 * breath)
    glow = pygame.Surface((rect.w + 28, rect.h + 28), pygame.SRCALPHA)
    pygame.draw.rect(
        glow,
        (*accent, glow_a),
        glow.get_rect().inflate(-6, -6),
        border_radius=radius + 4,
    )
    pygame.draw.rect(
        glow,
        (*accent, glow_a // 2),
        glow.get_rect().inflate(-2, -2),
        border_radius=radius + 6,
        width=3,
    )
    screen.blit(glow, glow.get_rect(center=rect.center))

    body = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    top = tuple(min(255, c + (38 if hovered else 18)) for c in fill)
    bot = tuple(max(0, c - 28) for c in fill)
    for y in range(rect.h):
        k = y / max(1, rect.h - 1)
        col = tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3))
        pygame.draw.line(body, (*col, 245), (0, y), (rect.w, y))
    mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(body, rect.topleft)

    sheen = pygame.Surface((rect.w, max(8, rect.h // 2)), pygame.SRCALPHA)
    for y in range(sheen.get_height()):
        a = int(70 * (1.0 - y / max(1, sheen.get_height())) ** 1.4)
        pygame.draw.line(sheen, (255, 255, 255, a), (8, y), (rect.w - 8, y))
    screen.blit(sheen, (rect.x, rect.y + 2))

    sweep_x = int((now * 90 + rect.y * 0.3) % (rect.w + 80)) - 40
    sweep_layer = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    for x in range(36):
        a = int(50 * (1.0 - abs(x - 18) / 18.0) ** 1.5)
        sx = sweep_x + x
        if 0 <= sx < rect.w:
            pygame.draw.line(sweep_layer, (255, 255, 255, a), (sx, 4), (sx, rect.h - 4))
    round_mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(round_mask, (255, 255, 255, 255), round_mask.get_rect(), border_radius=radius)
    sweep_layer.blit(round_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(sweep_layer, rect.topleft)

    border_col = tuple(min(255, c + (40 if hovered else 0)) for c in accent)
    pygame.draw.rect(screen, border_col, rect, 3, border_radius=radius)
    inner = rect.inflate(-8, -8)
    if inner.w > 20 and inner.h > 16:
        pygame.draw.rect(screen, border_col, inner, 1, border_radius=max(6, radius - 4))
        pygame.draw.line(
            screen, (255, 255, 255),
            (inner.left + 6, inner.top + 1),
            (inner.right - 6, inner.top + 1),
            1,
        )

    text_col = (255, 255, 255) if not hovered else (255, 252, 230)
    if accent_bar:
        pad = max(4, rect.h // 10)
        pygame.draw.rect(
            screen,
            border_col,
            (rect.x + pad, rect.y + pad, max(3, rect.h // 14), rect.h - 2 * pad),
            border_radius=2,
        )

    if icon == "burger":
        for dy in (-8, 0, 8):
            pygame.draw.line(
                screen, text_col,
                (rect.centerx - 10, rect.centery + dy),
                (rect.centerx + 10, rect.centery + dy),
                3,
            )
    elif label:
        font = get_game_font(font_size)
        text = font.render(label, True, text_col)
        shadow_t = font.render(label, True, (0, 10, 30))
        screen.blit(shadow_t, text.get_rect(center=(rect.centerx + 1, rect.centery + 1)))
        screen.blit(text, text.get_rect(center=rect.center))
    return rect


def draw_heart(screen, x, y, size=16, color=None):
    """Dessine un vrai cœur (la police par défaut affiche ♥ comme un rectangle)."""
    if color is None:
        color = RED
    # Deux lobes + pointe
    r = max(3, size // 3)
    pygame.draw.circle(screen, color, (x - r, y - r // 2), r)
    pygame.draw.circle(screen, color, (x + r, y - r // 2), r)
    points = [
        (x - 2 * r, y - r // 2),
        (x + 2 * r, y - r // 2),
        (x, y + 2 * r),
    ]
    pygame.draw.polygon(screen, color, points)

def draw_lives_hearts(screen, lives, x=10, y=130, size=16, gap=6, color=None):
    """Affiche les vies comme une rangée de cœurs dessinés."""
    if color is None:
        color = RED
    for i in range(max(0, int(lives))):
        cx = x + size // 2 + i * (size + gap)
        cy = y + size // 2
        draw_heart(screen, cx, cy, size=size, color=color)

def render_fitted_name(name, color, max_width, max_size=40, min_size=14, chars_per_line=10):
    """Rend un pseudo : lignes de 10 caractères, taille adaptée à la largeur réelle du texte."""
    name = name or ""
    if not name:
        return get_game_font(max_size).render("", True, color)
    lines = [name[i:i + chars_per_line] for i in range(0, len(name), chars_per_line)] or [""]
    size = max_size
    while size >= min_size:
        font = get_game_font(size)
        line_surfs = [font.render(line, True, color) for line in lines]
        width = max((s.get_width() for s in line_surfs), default=1)
        line_h = max((s.get_height() for s in line_surfs), default=size)
        if width <= max_width or size == min_size:
            height = line_h * len(line_surfs)
            surf = pygame.Surface((max(1, width), max(1, height)), pygame.SRCALPHA)
            for i, ls in enumerate(line_surfs):
                surf.blit(ls, ((width - ls.get_width()) // 2, i * line_h))
            return surf
        size -= 1
    return get_game_font(min_size).render(name, True, color)


def render_fitted_label(text, color, max_width, max_height=None, max_size=32, min_size=12):
    """Texte d'un bouton : réduit la police pour tenir dans la largeur (et hauteur)."""
    text = text or ""
    if not text:
        return get_game_font(max_size).render("", True, color)
    size = max_size
    while size >= min_size:
        surf = get_game_font(size).render(text, True, color)
        too_wide = surf.get_width() > max_width
        too_tall = max_height is not None and surf.get_height() > max_height
        if (not too_wide and not too_tall) or size == min_size:
            return surf
        size -= 1
    return get_game_font(min_size).render(text, True, color)

def _trim_cache(cache_dict, limit=_CACHE_LIMIT):
    if len(cache_dict) > limit:
        cache_dict.clear()

def _get_circle_mask(radius):
    if radius not in _circle_mask_cache:
        hi = max(1, radius * 4)
        hi_mask = pygame.Surface((hi * 2, hi * 2), pygame.SRCALPHA)
        pygame.draw.circle(hi_mask, (255, 255, 255, 255), (hi, hi), hi)
        _circle_mask_cache[radius] = pygame.transform.smoothscale(hi_mask, (radius * 2, radius * 2))
    return _circle_mask_cache[radius]

def _get_profile_badge_surface(selected_font, selected_avatar, circle_radius):
    """Fond du badge (font). Hex / fantômes animés dessinés à part."""
    font_key = normalize_font_selection(selected_font) or ""
    avatar_key = selected_avatar or ""
    animated = is_zombie_avatar(selected_avatar) or is_hex_player_avatar(selected_avatar)
    cache_avatar = "" if animated else avatar_key
    cache_key = (font_key, cache_avatar, circle_radius)
    if cache_key in _profile_badge_cache:
        return _profile_badge_cache[cache_key]
    diameter = circle_radius * 2
    circle_surface = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
    font_image = load_font_surface(selected_font)
    if font_image:
        font_texture = pygame.transform.smoothscale(font_image, (diameter, diameter))
        circle_surface.blit(font_texture, (0, 0))
        circle_surface.blit(_get_circle_mask(circle_radius), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    else:
        pygame.draw.circle(circle_surface, YELLOW, (circle_radius, circle_radius), circle_radius)
    if selected_avatar and not animated:
        avatar_image = load_character_surface(selected_avatar, int(circle_radius * 1.6))
        if avatar_image:
            circle_surface.blit(
                avatar_image,
                (circle_radius - avatar_image.get_width() // 2, circle_radius - avatar_image.get_height() // 2),
            )
    _trim_cache(_profile_badge_cache)
    _profile_badge_cache[cache_key] = circle_surface
    return circle_surface

def _draw_profile_badge_ring(screen, cx, cy, circle_radius, border_color=WHITE, border_width=2):
    """Contour néon du badge : halo doux + double anneau + perles."""
    selected = border_width >= 4 or border_color[:3] == YELLOW[:3] or (
        isinstance(border_color, tuple) and len(border_color) >= 3 and border_color[0] > 220 and border_color[1] > 180 and border_color[2] < 80
    )
    now = pygame.time.get_ticks() / 1000.0
    breath = 0.55 + 0.45 * math.sin(now * (3.6 if selected else 1.8) + cx * 0.02)

    if selected:
        accent = (255, 214, 70)
        rim = (255, 248, 190)
        glow_rgb = (255, 200, 60)
    else:
        # Teinte cyan légère même si on passe du blanc
        accent = (170, 230, 255) if border_color == WHITE else border_color
        rim = (255, 255, 255)
        glow_rgb = (80, 190, 255)

    r = int(circle_radius)
    pad = 18
    size = r * 2 + pad * 2
    ring = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = size // 2

    # Halo externe
    glow_a = int((55 if selected else 32) + 30 * breath)
    for i in range(5):
        a = max(6, glow_a - i * 10)
        pygame.draw.circle(ring, (*glow_rgb, a), (ox, oy), r + 4 + i * 2, 2)

    # Anneau extérieur épais
    outer_w = 4 if selected else 3
    pygame.draw.circle(ring, (*accent, 220), (ox, oy), r + 1, outer_w)
    # Anneau intérieur clair (pas de filet noir qui assombrit le centre)
    pygame.draw.circle(ring, (*rim, 200), (ox, oy), max(4, r - 3), 2 if selected else 1)

    # Perles lumineuses qui tournent (sélection = plus marquées)
    bead_n = 6 if selected else 4
    for i in range(bead_n):
        ang = now * (1.4 if selected else 0.7) + i * (math.pi * 2 / bead_n)
        bx = ox + int(math.cos(ang) * (r + 1))
        by = oy + int(math.sin(ang) * (r + 1))
        ba = int(160 + 70 * breath)
        pygame.draw.circle(ring, (*rim, ba), (bx, by), 2 if selected else 1)

    screen.blit(ring, (cx - ox, cy - oy))


def blit_profile_badge(screen, cx, cy, circle_radius, selected_font, selected_avatar, border_color=WHITE, border_width=2):
    """Badge profil + hexagone / fantôme animé si besoin."""
    badge = _get_profile_badge_surface(selected_font, selected_avatar, circle_radius)
    screen.blit(badge, (cx - circle_radius, cy - circle_radius))
    if is_hex_player_avatar(selected_avatar):
        draw_profile_hex_animated(screen, cx, cy, circle_radius)
    elif is_zombie_avatar(selected_avatar):
        draw_profile_zombie_animated(
            screen, cx, cy, circle_radius, avatar_key=selected_avatar
        )
    _draw_profile_badge_ring(screen, cx, cy, circle_radius, border_color, border_width)

def invalidate_maze_layer_cache():
    _maze_layer_cache["key"] = None
    _maze_layer_cache["surface"] = None

def _paint_maze_cell(surface, maze, x, y, is_adventure_mode, wall_color=None, floor_color=None):
    rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
    cell = maze[y][x]
    wall = wall_color if wall_color is not None else DARK_BLUE
    floor = floor_color if floor_color is not None else BLACK
    if cell == 1:
        pygame.draw.rect(surface, wall, rect)
    elif cell == 2 and not is_adventure_mode:
        pygame.draw.rect(surface, floor, rect)
        pygame.draw.circle(surface, YELLOW, rect.center, 2)
    elif cell == 3:
        pygame.draw.rect(surface, floor, rect)
        pygame.draw.circle(surface, YELLOW, rect.center, 6)
    elif cell == EXIT_PORTAL_CELL:
        pygame.draw.rect(surface, floor, rect)
        cx, cy = rect.center
        pygame.draw.circle(surface, (40, 220, 255), (cx, cy), 10, 2)
        pygame.draw.circle(surface, (120, 255, 255), (cx, cy), 5)
        pygame.draw.polygon(
            surface,
            (80, 200, 255),
            [
                (cx, cy - 8),
                (cx + 7, cy - 2),
                (cx + 4, cy + 7),
                (cx - 4, cy + 7),
                (cx - 7, cy - 2),
            ],
            1,
        )
    else:
        pygame.draw.rect(surface, floor, rect)

def update_maze_cell_display(maze, x, y, is_adventure_mode=False, wall_color=None, floor_color=None):
    key = _maze_layer_cache.get("key")
    if key is None or key[0] != id(maze):
        return
    surface = _maze_layer_cache["surface"]
    if surface is None:
        return
    # Reprendre les couleurs du calque en cache si non fournies
    if wall_color is None and len(key) >= 3:
        wall_color = key[2]
    if floor_color is None and len(key) >= 4:
        floor_color = key[3]
    _paint_maze_cell(surface, maze, x, y, is_adventure_mode, wall_color, floor_color)

def _rebuild_maze_layer(maze, is_adventure_mode, wall_color=None, floor_color=None):
    surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    surface.fill(BLACK)
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            _paint_maze_cell(surface, maze, x, y, is_adventure_mode, wall_color, floor_color)
    return surface

def _load_image_cached(path):
    if path not in _image_cache:
        try:
            _image_cache[path] = pygame.image.load(path).convert_alpha()
        except Exception:
            _image_cache[path] = None
    return _image_cache[path]

def _is_achromatic_black(c, threshold=40):
    """Noir / gris très sombre (disque de fond), pas un violet/bleu foncé saturé."""
    r, g, b, a = c[0], c[1], c[2], c[3]
    if a == 0:
        return False
    mx = max(r, g, b)
    mn = min(r, g, b)
    return mx <= threshold and (mx - mn) <= 18


def _make_edge_black_transparent(surface, threshold=28):
    """Supprime fond noir + disque noir au centre, en gardant les teintes sombres colorées."""
    if surface is None:
        return None
    w, h = surface.get_size()
    if w <= 0 or h <= 0:
        return surface.copy()
    # Si l'avatar possède déjà un fond transparent propre (alpha=0 sur les bords), on le garde tel quel
    border_pts = (
        (0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
        (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2),
    )
    if all(surface.get_at(pt)[3] == 0 for pt in border_pts):
        # Même avec bords OK : enlever un éventuel disque noir opaque au centre
        surf = surface.copy()
        changed = False
        for y in range(h):
            for x in range(w):
                c = surf.get_at((x, y))
                if _is_achromatic_black(c, threshold=48):
                    surf.set_at((x, y), (0, 0, 0, 0))
                    changed = True
        return surf if changed else surface
    surf = surface.copy()

    # Disque / fond noir (opaque ou semi-transparent), y compris au centre
    for y in range(h):
        for x in range(w):
            c = surf.get_at((x, y))
            if _is_achromatic_black(c, threshold=48):
                surf.set_at((x, y), (0, 0, 0, 0))
            elif 1 <= c[3] < 250 and max(c[0], c[1], c[2]) <= 70 and (max(c[0], c[1], c[2]) - min(c[0], c[1], c[2])) <= 22:
                surf.set_at((x, y), (0, 0, 0, 0))

    def is_bg(x, y):
        c = surf.get_at((x, y))
        return c[3] > 0 and c[0] <= threshold and c[1] <= threshold and c[2] <= threshold and (
            max(c[0], c[1], c[2]) - min(c[0], c[1], c[2])
        ) <= 18

    stack = []
    for x in range(w):
        stack.append((x, 0))
        stack.append((x, h - 1))
    for y in range(h):
        stack.append((0, y))
        stack.append((w - 1, y))
    seen = set()
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h):
            continue
        seen.add((x, y))
        if not is_bg(x, y):
            continue
        surf.set_at((x, y), (0, 0, 0, 0))
        stack.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return surf

def _is_image_filename(name):
    return bool(name) and name.lower().endswith(FONT_IMAGE_EXTENSIONS)

def resolve_asset_path(name, preferred_dirs=None):
    """Résout un chemin d'image (dossier avatar/font, racine, ou chemin déjà valide)."""
    if not name:
        return None
    if os.path.isfile(name):
        return name
    base = os.path.basename(name)
    dirs = preferred_dirs if preferred_dirs is not None else (AVATAR_DIR, FONT_DIR, ".")
    for folder in dirs:
        candidate = os.path.join(folder, base)
        if os.path.isfile(candidate):
            return candidate
    return None

def _scan_image_dir(folder):
    """Liste triée des chemins d'images dans un dossier."""
    if not os.path.isdir(folder):
        return []
    files = []
    for entry in sorted(os.listdir(folder), key=lambda s: s.lower()):
        if not _is_image_filename(entry):
            continue
        path = os.path.join(folder, entry)
        if os.path.isfile(path):
            files.append(path)
    return files

def _scan_font_image_files():
    """Liste triée des images de font (dossier font/)."""
    files = _scan_image_dir(FONT_DIR)
    # Exclure seulement les assets hors-font (pas les thèmes font_XX)
    blocked_font = ("pastille", "cerise", "image-")
    files = [p for p in files if not any(b in os.path.basename(p).lower() for b in blocked_font)]
    if files:
        return files
    # Compatibilité : anciennes images à la racine
    font_files = []
    for entry in sorted(os.listdir(".")):
        entry_path = os.path.join(".", entry)
        if not os.path.isfile(entry_path):
            continue
        entry_lower = entry.lower()
        if not entry_lower.endswith(FONT_IMAGE_EXTENSIONS):
            continue
        if entry_lower in FONT_IMAGE_EXCLUDE or entry_lower.startswith("avatar"):
            continue
        font_files.append(entry)
    return font_files

def _scan_avatar_image_files():
    """Liste triée des images d'avatar (dossier avatar/)."""
    files = _scan_image_dir(AVATAR_DIR)
    # Remettre les avatars ; exclure seulement memes / assets parasites
    blocked = (
        "pastille", "cerise", "67", "image-", "super_67", "fatome_epee", "le_super",
        "avatar_muncher", "preview.webp", "char_pr", "avatar pacman",
    )
    return [
        p for p in files
        if not any(b in os.path.basename(p).lower() for b in blocked)
    ]

def _avatar_paths(*names):
    """Chemins candidats pour un avatar (dossier avatar puis racine)."""
    paths = []
    for name in names:
        if not name:
            continue
        paths.append(os.path.join(AVATAR_DIR, name))
        paths.append(name)
    return paths

def _font_paths(*names):
    """Chemins candidats pour une font (dossier font puis racine)."""
    paths = []
    for name in names:
        if not name:
            continue
        paths.append(os.path.join(FONT_DIR, name))
        paths.append(name)
    return paths

def get_account_game_character(accounts, account_index):
    """Personnage utilisé en partie : Muncher."""
    return DEFAULT_GAME_CHARACTER

def get_character_roster():
    """Personnages jouables en partie."""
    global _character_roster_cache
    if _character_roster_cache is not None:
        return _character_roster_cache
    roster = [
        {"id": "char_pacman", "name": "Hex", "paths": (), "color": (255, 255, 0)},
        {"id": "avatar1", "name": "Fantôme", "paths": _avatar_paths("avatar_zombie.png", "avatar.png"), "color": (255, 0, 0)},
        {"id": "char_bleu", "name": "Bleu", "paths": _font_paths("font tout bleu.png"), "color": (0, 120, 255)},
        {"id": "char_arcenciel", "name": "Arc-en-ciel", "paths": _avatar_paths("font arc en ciel.png"), "color": (255, 0, 255)},
        {"id": "char_couleurs", "name": "Couleurs", "paths": _font_paths("tout pleins de couleur.png"), "color": (200, 50, 200)},
        {"id": "char_carres", "name": "Carrés", "paths": _font_paths("plein de carré.png"), "color": (100, 200, 100)},
    ]
    _character_roster_cache = roster
    return roster

_character_lookup_cache = {}

def get_character_by_id(character_id):
    if not character_id:
        return None
    if character_id not in _character_lookup_cache:
        for character in get_character_roster():
            if character["id"] == character_id:
                _character_lookup_cache[character_id] = character
                break
        else:
            _character_lookup_cache[character_id] = None
    return _character_lookup_cache[character_id]

def load_character_surface(character_id, size):
    """Charge l'image d'un personnage (mis en cache par id + taille)."""
    if not character_id:
        return None
    cache_key = (character_id, size)
    if cache_key in _character_surface_cache:
        return _character_surface_cache[cache_key]
    character = get_character_by_id(character_id)
    paths = list(character["paths"]) if character else []
    # Sélection directe d'un fichier du dossier avatar/
    resolved = resolve_asset_path(character_id, preferred_dirs=(AVATAR_DIR, FONT_DIR, "."))
    if resolved and resolved not in paths:
        paths.insert(0, resolved)
    for path in paths:
        if path and os.path.exists(path):
            image = _load_image_cached(path)
            if image is not None:
                cleaned_key = ("cleaned", path)
                if cleaned_key not in _character_surface_cache:
                    _character_surface_cache[cleaned_key] = _make_edge_black_transparent(image)
                cleaned = _character_surface_cache[cleaned_key]
                surface = pygame.transform.smoothscale(cleaned, (size, size))
                _character_surface_cache[cache_key] = surface
                return surface
    if not character:
        _character_surface_cache[cache_key] = None
        return None
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surface, character["color"], (size // 2, size // 2), size // 2 - 2)
    pygame.draw.circle(surface, WHITE, (size // 2, size // 2), size // 2 - 2, 2)
    font = pygame.font.Font(None, max(22, size // 3))
    letter = font.render(character["name"][:1].upper(), True, WHITE)
    surface.blit(letter, letter.get_rect(center=(size // 2, size // 2)))
    _trim_cache(_character_surface_cache)
    _character_surface_cache[cache_key] = surface
    return surface

_font_normalize_cache = {}

def normalize_font_selection(font_key):
    """Normalise le nom de font en tenant compte des anciennes valeurs."""
    if not font_key:
        return None
    cached = _font_normalize_cache.get(font_key)
    if cached is not None:
        return cached
    if font_key in LEGACY_FONT_MAPPINGS:
        for candidate in LEGACY_FONT_MAPPINGS[font_key]:
            resolved = resolve_asset_path(candidate, preferred_dirs=(FONT_DIR, "."))
            if resolved:
                _font_normalize_cache[font_key] = resolved
                return resolved
        fallback = os.path.join(FONT_DIR, LEGACY_FONT_MAPPINGS[font_key][0])
        _font_normalize_cache[font_key] = fallback
        return fallback
    resolved = resolve_asset_path(font_key, preferred_dirs=(FONT_DIR, "."))
    result = resolved or font_key
    _font_normalize_cache[font_key] = result
    return result

def _font_file_basename(font_path):
    return os.path.basename(font_path or "").lower()

def is_unlockable_font(font_path):
    """True si la font fait partie des fonts à débloquer (dernière ligne)."""
    return _font_file_basename(font_path) in UNLOCKABLE_FONT_ORDER

def _avatar_file_basename(avatar_path):
    return os.path.basename(avatar_path or "").lower()

def is_unlockable_avatar(avatar_path):
    """True si l'avatar fait partie des avatars à débloquer (dernière ligne)."""
    return _avatar_file_basename(avatar_path) in UNLOCKABLE_AVATAR_ORDER

def get_available_font_images():
    """Retourne la liste triée des images du dossier font/."""
    global _font_files_cache
    if _font_files_cache is None:
        _font_files_cache = _scan_font_image_files()
    return _font_files_cache

def _layout_font_row(rects, row_files, current_y, small_size, spacing):
    """Ajoute une ligne centrée de fonts à rects. Retourne le y suivant."""
    row_count = len(row_files)
    if row_count <= 0:
        return current_y
    row_total_width = row_count * small_size + max(0, row_count - 1) * (spacing - small_size)
    row_start_x = max(10, (WINDOW_WIDTH - row_total_width) // 2)
    for col, font_file in enumerate(row_files):
        rect = pygame.Rect(row_start_x + col * spacing, current_y, small_size, small_size)
        rects.append((rect, font_file))
    return current_y + spacing

def build_font_option_rects(font_files, small_size=FONT_GRID_IMAGE_SIZE, spacing=FONT_GRID_SPACING, start_y=FONT_GRID_START_Y):
    """Construit les rectangles (5 par ligne). Les fonts déblocables sont sur la dernière ligne."""
    free_files = [f for f in font_files if not is_unlockable_font(f)]
    locked_files = [f for f in font_files if is_unlockable_font(f)]
    locked_files.sort(key=lambda f: UNLOCKABLE_FONT_ORDER.get(_font_file_basename(f), 999))

    rects = []
    items_per_row = 5
    current_y = start_y
    idx = 0
    while idx < len(free_files):
        current_y = _layout_font_row(
            rects, free_files[idx:idx + items_per_row], current_y, small_size, spacing
        )
        idx += items_per_row
    # Dernière ligne dédiée aux fonts déblocables (même si la ligne libre est incomplète)
    idx = 0
    while idx < len(locked_files):
        current_y = _layout_font_row(
            rects, locked_files[idx:idx + items_per_row], current_y, small_size, spacing
        )
        idx += items_per_row
    return rects

def load_font_surface(font_key):
    """Charge la surface correspondant à la font sélectionnée (cache)."""
    font_path = normalize_font_selection(font_key)
    if font_path and os.path.exists(font_path):
        return _load_image_cached(font_path)
    return None

def _is_avatar_asset(path):
    """Vrai avatar, pas un fichier du dossier « avatar_et_font/font »."""
    norm = str(path or "").replace("\\", "/").lower()
    if "/avatar/" in f"/{norm}":
        return True
    return norm.rsplit("/", 1)[-1].startswith("avatar")

def _get_font_grid_surface(font_file, size=FONT_GRID_IMAGE_SIZE):
    cache_key = (font_file, size)
    if cache_key not in _font_grid_surface_cache:
        image = _load_image_cached(font_file)
        if image is not None:
            if image.get_width() != size or image.get_height() != size:
                image = pygame.transform.smoothscale(image, (size, size))
            # Le détourage pixel par pixel ne doit pas tourner sur les fonds 1024²
            if _is_avatar_asset(font_file):
                image = _make_edge_black_transparent(image)
            _font_grid_surface_cache[cache_key] = image
            if image.get_width() == size:
                _image_cache.pop(font_file, None)
        else:
            _font_grid_surface_cache[cache_key] = None
    return _font_grid_surface_cache[cache_key]

RETOUR_BTN_W = 128 * UI_SCALE

RETOUR_BTN_H = 42 * UI_SCALE

def make_retour_button_rect(x=10, y=10, *, right=False, width=None, height=None):
    """Rect du bouton retour (coin haut-gauche, ou haut-droite si right=True)."""
    width = RETOUR_BTN_W if width is None else width
    height = RETOUR_BTN_H if height is None else height
    if right:
        return pygame.Rect(WINDOW_WIDTH - width - 10, y, width, height)
    return pygame.Rect(x, y, width, height)

def draw_retour_button(screen, rect=None, mouse_pos=None, *, right=False, x=10, y=10, label="< RETOUR"):
    """
    Bouton retour néon cyan : halo, plaque navy, double bordure, chevron.
    Retourne le Rect cliquable.
    """
    if rect is None:
        rect = make_retour_button_rect(x, y, right=right)
    if mouse_pos is None:
        mouse_pos = pygame.mouse.get_pos()
    hovered = bool(mouse_pos and rect.collidepoint(mouse_pos))
    now = pygame.time.get_ticks() / 1000.0
    breath = 0.55 + 0.45 * math.sin(now * (5.5 if hovered else 1.8) + rect.y * 0.02)

    fill = (42, 62, 96) if hovered else (14, 18, 36)
    border = (255, 228, 90) if hovered else (70, 240, 255)
    text_col = (255, 252, 230) if hovered else (235, 250, 255)
    radius = 9 if rect.h < 34 else 12

    # Ombre
    pygame.draw.rect(screen, (0, 2, 8), rect.move(2, 3), border_radius=radius)

    # Halo néon externe
    glow_a = int((72 if hovered else 44) + 22 * breath)
    glow = pygame.Surface((rect.w + 22, rect.h + 22), pygame.SRCALPHA)
    pygame.draw.rect(
        glow, (*border, glow_a),
        glow.get_rect().inflate(-4, -4),
        border_radius=radius + 4,
    )
    pygame.draw.rect(
        glow, (*border, max(16, glow_a // 2)),
        glow.get_rect(),
        border_radius=radius + 6,
        width=2,
    )
    screen.blit(glow, (rect.x - 11, rect.y - 11))

    # Corps + reflet
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    sheen = pygame.Surface((max(4, rect.w - 6), max(6, rect.h // 2)), pygame.SRCALPHA)
    for row in range(sheen.get_height()):
        a = int((58 if hovered else 38) * (1.0 - row / max(1, sheen.get_height())) ** 1.35)
        pygame.draw.line(sheen, (255, 255, 255, a), (0, row), (sheen.get_width(), row))
    screen.blit(sheen, (rect.x + 3, rect.y + 2))

    # Double bordure néon
    pygame.draw.rect(screen, border, rect, 3 if hovered else 2, border_radius=radius)
    inner = rect.inflate(-7, -7)
    if inner.w > 18 and inner.h > 14:
        pygame.draw.rect(screen, border, inner, 1, border_radius=max(5, radius - 4))

    # Chevron + label (chevron dessiné, texte sans le préfixe "<")
    cx = rect.x + (12 if rect.w < 100 else 16)
    cy = rect.centery
    arm = max(5, rect.h // 5)
    pygame.draw.lines(
        screen, border, False,
        [(cx + arm // 2 + 1, cy - arm), (cx - arm // 2, cy), (cx + arm // 2 + 1, cy + arm)],
        3,
    )
    text_label = label.lstrip()
    if text_label.startswith("<"):
        text_label = text_label[1:].lstrip()
    font_size = 20 if rect.h < 34 else 26
    text_x = rect.x + (26 if rect.w < 100 else 34)
    max_w = max(12, rect.right - text_x - 8)
    text = render_fitted_label(
        text_label or "RETOUR", text_col, max_w, max_height=max(10, rect.h - 8), max_size=font_size, min_size=12
    )
    screen.blit(text, text.get_rect(midleft=(text_x, rect.centery)))
    return rect

def mouse_wheel_scroll_delta(event):
    """Positif = molette vers le bas (voir le contenu plus bas)."""
    if event.type == pygame.MOUSEWHEEL:
        dy = -int(event.y)
        if getattr(event, "flipped", False):
            dy = -dy
        if dy == 0:
            precise = getattr(event, "precise_y", 0) or 0
            if precise < 0:
                dy = 1
            elif precise > 0:
                dy = -1
        return dy
    if event.type == pygame.MOUSEBUTTONDOWN:
        if event.button == 4:
            return -1
        if event.button == 5:
            return 1
    return 0
