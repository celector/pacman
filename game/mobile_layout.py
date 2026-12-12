"""Layout mobile : positions / tailles du joystick et du bouton gadget."""

from __future__ import annotations

import pygame

from game.constants import WHITE, WINDOW_HEIGHT, WINDOW_WIDTH, YELLOW

DEFAULT_MOBILE_LAYOUT = {
    "joystick_x": 88,
    "joystick_y": WINDOW_HEIGHT - 88,
    "joystick_radius": 68,
    "gadget_x": WINDOW_WIDTH - 68 - 14,
    "gadget_y": WINDOW_HEIGHT - 68 - 78,
    "gadget_size": 68,
}

JOY_RADIUS_MIN = 40
JOY_RADIUS_MAX = 110
GADGET_SIZE_MIN = 48
GADGET_SIZE_MAX = 110
# Joystick : couronne extérieure = resize.
RESIZE_OUTER_RATIO = 0.28
# Marge hors du contrôle encore acceptée pour grab.
HIT_OUTSIDE_PAD = 14
# Gadget : seul le coin bas-droite redimensionne (le reste = déplacer).
GADGET_RESIZE_CORNER = 22

_preview_maze_cache = {"key": None, "surface": None}


def default_mobile_layout():
    return dict(DEFAULT_MOBILE_LAYOUT)


def normalize_mobile_layout(data):
    base = default_mobile_layout()
    if not isinstance(data, dict):
        return base
    out = dict(base)
    for key in out:
        raw = data.get(key, base[key])
        try:
            out[key] = int(raw)
        except (TypeError, ValueError):
            out[key] = base[key]
    out["joystick_radius"] = max(JOY_RADIUS_MIN, min(JOY_RADIUS_MAX, out["joystick_radius"]))
    out["gadget_size"] = max(GADGET_SIZE_MIN, min(GADGET_SIZE_MAX, out["gadget_size"]))
    r = out["joystick_radius"]
    out["joystick_x"] = max(r + 4, min(WINDOW_WIDTH - r - 4, out["joystick_x"]))
    out["joystick_y"] = max(r + 4, min(WINDOW_HEIGHT - r - 4, out["joystick_y"]))
    s = out["gadget_size"]
    out["gadget_x"] = max(4, min(WINDOW_WIDTH - s - 4, out["gadget_x"]))
    out["gadget_y"] = max(4, min(WINDOW_HEIGHT - s - 4, out["gadget_y"]))
    return out


def reset_mobile_layout(settings):
    settings["mobile_layout"] = default_mobile_layout()
    return settings


def layout_from_settings(settings):
    if not isinstance(settings, dict):
        return default_mobile_layout()
    return normalize_mobile_layout(settings.get("mobile_layout"))


def joystick_knob_radius(base_radius):
    return max(12, int(base_radius * 30 / 68))


def joystick_bounds(layout):
    layout = normalize_mobile_layout(layout)
    r = layout["joystick_radius"]
    return pygame.Rect(
        layout["joystick_x"] - r,
        layout["joystick_y"] - r,
        r * 2,
        r * 2,
    )


def gadget_bounds(layout):
    layout = normalize_mobile_layout(layout)
    s = layout["gadget_size"]
    return pygame.Rect(layout["gadget_x"], layout["gadget_y"], s, s)


def _circle_hit_kind(pos, center, radius):
    """Centre = move, couronne extérieure = resize."""
    dx = pos[0] - center[0]
    dy = pos[1] - center[1]
    dist = (dx * dx + dy * dy) ** 0.5
    if dist > radius + HIT_OUTSIDE_PAD:
        return None
    move_r = radius * (1.0 - RESIZE_OUTER_RATIO)
    if dist <= move_r:
        return "move"
    return "size"


def gadget_resize_handle_rect(gad_rect):
    """Coin bas-droite visible pour redimensionner le gadget."""
    side = max(12, min(GADGET_RESIZE_CORNER, min(gad_rect.width, gad_rect.height) // 3))
    return pygame.Rect(gad_rect.right - side, gad_rect.bottom - side, side, side)


def _gadget_hit_kind(pos, rect):
    """Presque tout le bouton = déplacer ; seul le coin = resize."""
    pad = HIT_OUTSIDE_PAD
    outer = rect.inflate(pad * 2, pad * 2)
    if not outer.collidepoint(pos):
        return None
    handle = gadget_resize_handle_rect(rect)
    # Léger élargissement du coin, sans avaler le centre du bouton.
    handle_hit = handle.inflate(4, 4)
    if handle_hit.collidepoint(pos):
        # Si on vise plutôt le centre, on déplace (priorité move).
        cx, cy = rect.center
        dist_center = (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2
        hx, hy = handle.center
        dist_handle = (pos[0] - hx) ** 2 + (pos[1] - hy) ** 2
        if dist_handle <= dist_center:
            return "size"
    return "move"


def hit_mobile_control_preview(photo_ui, mouse_pos):
    """Hit-test : gadget d'abord (petite cible), puis joystick."""
    if not photo_ui:
        return None
    # Gadget en premier : plus petit, sinon le stick vole les clics proches.
    gad = photo_ui.get("gadget_bounds")
    if gad is not None:
        kind = _gadget_hit_kind(mouse_pos, gad)
        if kind == "size":
            return "gadget_size"
        if kind == "move":
            return "gadget_move"
    joy = photo_ui.get("joy_bounds")
    if joy is not None:
        cx, cy = joy.center
        r = max(joy.width, joy.height) / 2
        kind = _circle_hit_kind(mouse_pos, (cx, cy), r)
        if kind == "size":
            return "joy_size"
        if kind == "move":
            return "joy_move"
    return None


def apply_mobile_layout_drag(layout, kind, game_pos, grab_offset):
    """Met à jour le layout pendant un drag. grab_offset = (ox, oy) en coords jeu."""
    layout = normalize_mobile_layout(layout)
    gx, gy = float(game_pos[0]), float(game_pos[1])
    ox, oy = grab_offset[0], grab_offset[1]
    if kind == "joy_move":
        layout["joystick_x"] = int(round(gx - ox))
        layout["joystick_y"] = int(round(gy - oy))
    elif kind == "gadget_move":
        layout["gadget_x"] = int(round(gx - ox))
        layout["gadget_y"] = int(round(gy - oy))
    elif kind == "joy_size":
        # ox = distance initiale, oy = rayon initial → pas de saut au clic
        dx = gx - layout["joystick_x"]
        dy = gy - layout["joystick_y"]
        dist = (dx * dx + dy * dy) ** 0.5
        start_dist = float(ox) if ox else 0.0
        start_radius = float(oy) if oy else layout["joystick_radius"]
        if start_dist > 1:
            layout["joystick_radius"] = int(round(start_radius * dist / start_dist))
        else:
            layout["joystick_radius"] = int(round(dist))
    elif kind == "gadget_size":
        span = max(gx - layout["gadget_x"], gy - layout["gadget_y"])
        start_span = float(ox) if ox else 0.0
        start_size = float(oy) if oy else layout["gadget_size"]
        if start_span > 1:
            layout["gadget_size"] = int(round(start_size * span / start_span))
        else:
            layout["gadget_size"] = int(round(span))
    return normalize_mobile_layout(layout)


def grab_offset_for(layout, kind, game_pos):
    layout = normalize_mobile_layout(layout)
    gx, gy = float(game_pos[0]), float(game_pos[1])
    if kind == "joy_move":
        return (gx - layout["joystick_x"], gy - layout["joystick_y"])
    if kind == "gadget_move":
        return (gx - layout["gadget_x"], gy - layout["gadget_y"])
    if kind == "joy_size":
        dx = gx - layout["joystick_x"]
        dy = gy - layout["joystick_y"]
        return ((dx * dx + dy * dy) ** 0.5, float(layout["joystick_radius"]))
    if kind == "gadget_size":
        span = max(gx - layout["gadget_x"], gy - layout["gadget_y"])
        return (float(span), float(layout["gadget_size"]))
    return (0.0, 0.0)


def _level1_preview_surface():
    from game.entities import MAZES, Pacman, draw_maze

    maze = MAZES[0]
    key = id(maze)
    if _preview_maze_cache["key"] != key or _preview_maze_cache["surface"] is None:
        surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        draw_maze(surf, maze)
        pac = Pacman(10, 15)
        pac.draw(surf)
        # Légère vignette pour l’aspect « photo »
        shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 35))
        surf.blit(shade, (0, 0))
        _preview_maze_cache["key"] = key
        _preview_maze_cache["surface"] = surf
    return _preview_maze_cache["surface"]


def draw_joystick_widget(screen, center, base_radius, knob_pos=None, lit=False):
    import math

    cx, cy = int(center[0]), int(center[1])
    base_radius = int(base_radius)
    knob_r = joystick_knob_radius(base_radius)
    if knob_pos is None:
        knob_pos = center
    overlay = pygame.Surface((base_radius * 2 + 8, base_radius * 2 + 8), pygame.SRCALPHA)
    ox = base_radius + 4
    oy = base_radius + 4
    pygame.draw.circle(overlay, (20, 28, 40, 150), (ox, oy), base_radius)
    pygame.draw.circle(overlay, (90, 200, 255, 210), (ox, oy), base_radius, 3)
    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        x1 = ox + math.cos(rad) * (base_radius - 20)
        y1 = oy + math.sin(rad) * (base_radius - 20)
        x2 = ox + math.cos(rad) * (base_radius - 6)
        y2 = oy + math.sin(rad) * (base_radius - 6)
        pygame.draw.line(overlay, (255, 255, 255, 100), (x1, y1), (x2, y2), 3)
    screen.blit(overlay, (cx - ox, cy - oy))
    kx, ky = int(knob_pos[0]), int(knob_pos[1])
    color = YELLOW if lit else (220, 230, 245)
    pygame.draw.circle(screen, (10, 12, 18), (kx + 2, ky + 3), knob_r)
    pygame.draw.circle(screen, color, (kx, ky), knob_r)
    pygame.draw.circle(screen, WHITE, (kx, ky), knob_r, 2)


def draw_gadget_widget(screen, rect, label="GADGET", show_resize_handle=False):
    from game.assets import get_game_font
    from game.items_ui import draw_item_icon

    pygame.draw.rect(screen, (8, 10, 14), rect.move(2, 3), border_radius=14)
    pygame.draw.rect(screen, (36, 78, 48), rect, border_radius=14)
    pygame.draw.rect(screen, YELLOW, rect, 3, border_radius=14)
    icon_rect = pygame.Rect(rect.x + 10, rect.y + 8, rect.w - 20, max(12, rect.h - 28))
    draw_item_icon(screen, "explosion", icon_rect)
    font_size = max(14, min(22, rect.h // 4))
    txt = get_game_font(font_size).render(label, True, WHITE)
    screen.blit(txt, txt.get_rect(midbottom=(rect.centerx, rect.bottom - 6)))
    if show_resize_handle:
        handle = gadget_resize_handle_rect(rect)
        pygame.draw.rect(screen, (255, 210, 40), handle, border_radius=4)
        pygame.draw.rect(screen, WHITE, handle, 1, border_radius=4)
        # Petites barres pour suggérer « resize »
        for i in range(3):
            x1 = handle.right - 5 - i * 4
            y1 = handle.bottom - 4
            x2 = handle.right - 4
            y2 = handle.bottom - 5 - i * 4
            if x1 >= handle.x and y2 >= handle.y:
                pygame.draw.line(screen, (40, 30, 0), (x1, y1), (x2, y2), 2)


def preview_panel_rect():
    """Zone photo sous la section Contrôles mobile."""
    top = 268
    margin = 16
    return pygame.Rect(margin, top, WINDOW_WIDTH - margin * 2, WINDOW_HEIGHT - top - 58)


def _fit_game_rect(area):
    """Rect letterbox (scale uniforme) pour coller le jeu dans la zone photo."""
    if area.width <= 0 or area.height <= 0:
        return pygame.Rect(area)
    scale = min(area.width / WINDOW_WIDTH, area.height / WINDOW_HEIGHT)
    w = max(1, int(round(WINDOW_WIDTH * scale)))
    h = max(1, int(round(WINDOW_HEIGHT * scale)))
    return pygame.Rect(
        area.x + (area.width - w) // 2,
        area.y + (area.height - h) // 2,
        w,
        h,
    )


def game_to_preview(preview_rect, game_pos):
    x = preview_rect.x + game_pos[0] * preview_rect.width / WINDOW_WIDTH
    y = preview_rect.y + game_pos[1] * preview_rect.height / WINDOW_HEIGHT
    return (x, y)


def preview_to_game(preview_rect, screen_pos):
    if preview_rect.width <= 0 or preview_rect.height <= 0:
        return screen_pos
    gx = (screen_pos[0] - preview_rect.x) * WINDOW_WIDTH / preview_rect.width
    gy = (screen_pos[1] - preview_rect.y) * WINDOW_HEIGHT / preview_rect.height
    return (gx, gy)


def scale_rect_to_preview(preview_rect, game_rect):
    x, y = game_to_preview(preview_rect, (game_rect.x, game_rect.y))
    # Scale uniforme (même facteur X/Y) pour des hitboxes carrées/rondes correctes
    scale = preview_rect.width / WINDOW_WIDTH
    w = game_rect.width * scale
    h = game_rect.height * scale
    return pygame.Rect(int(round(x)), int(round(y)), max(1, int(round(w))), max(1, int(round(h))))


def draw_mobile_controls_photo(screen, layout, selected=None):
    """Dessine la photo niveau 1 + contrôles éditables. Retourne infos hit."""
    _ = selected
    layout = normalize_mobile_layout(layout)
    panel = preview_panel_rect()
    pygame.draw.rect(screen, (12, 16, 28), panel, border_radius=12)
    pygame.draw.rect(screen, (80, 100, 140), panel, 2, border_radius=12)

    area = panel.inflate(-8, -8)
    inner = _fit_game_rect(area)
    photo = _level1_preview_surface()
    scaled = pygame.transform.smoothscale(photo, (inner.width, inner.height))
    screen.blit(scaled, inner.topleft)

    scale = inner.width / WINDOW_WIDTH

    # Joystick — hitbox = cercle réellement dessiné (pas un rectangle étiré)
    jx, jy = game_to_preview(inner, (layout["joystick_x"], layout["joystick_y"]))
    jr = max(16, layout["joystick_radius"] * scale)
    draw_joystick_widget(screen, (jx, jy), jr)
    joy_bounds = pygame.Rect(
        int(round(jx - jr)),
        int(round(jy - jr)),
        max(1, int(round(jr * 2))),
        max(1, int(round(jr * 2))),
    )

    # Gadget — même scale uniforme ; coin jaune = resize
    gad = scale_rect_to_preview(inner, gadget_bounds(layout))
    draw_gadget_widget(
        screen,
        gad,
        show_resize_handle=True,
    )
    if selected in ("gadget_move", "gadget_size"):
        pygame.draw.rect(screen, (255, 255, 120), gad.inflate(4, 4), 2, border_radius=16)

    return {
        "preview": panel,
        "inner": inner,
        "joy_bounds": joy_bounds,
        "gadget_bounds": gad,
    }
