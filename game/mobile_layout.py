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
HANDLE_SIZE = 18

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


def resize_handle_rect(bounds):
    return pygame.Rect(
        bounds.right - HANDLE_SIZE + 2,
        bounds.bottom - HANDLE_SIZE + 2,
        HANDLE_SIZE,
        HANDLE_SIZE,
    )


def hit_mobile_control(layout, game_pos):
    """Retourne 'joy_size'|'gadget_size'|'joy_move'|'gadget_move'|None."""
    layout = normalize_mobile_layout(layout)
    joy = joystick_bounds(layout)
    gad = gadget_bounds(layout)
    if resize_handle_rect(joy).collidepoint(game_pos):
        return "joy_size"
    if resize_handle_rect(gad).collidepoint(game_pos):
        return "gadget_size"
    cx, cy = layout["joystick_x"], layout["joystick_y"]
    dx = game_pos[0] - cx
    dy = game_pos[1] - cy
    if dx * dx + dy * dy <= (layout["joystick_radius"] + 8) ** 2:
        return "joy_move"
    if gad.collidepoint(game_pos):
        return "gadget_move"
    return None


def hit_mobile_control_preview(photo_ui, mouse_pos):
    """Hit-test en coords écran sur la photo de preview."""
    if not photo_ui:
        return None
    if photo_ui.get("joy_handle") and photo_ui["joy_handle"].collidepoint(mouse_pos):
        return "joy_size"
    if photo_ui.get("gadget_handle") and photo_ui["gadget_handle"].collidepoint(mouse_pos):
        return "gadget_size"
    joy = photo_ui.get("joy_bounds")
    if joy is not None:
        cx, cy = joy.center
        r = max(joy.width, joy.height) / 2 + 4
        dx, dy = mouse_pos[0] - cx, mouse_pos[1] - cy
        if dx * dx + dy * dy <= r * r:
            return "joy_move"
    gad = photo_ui.get("gadget_bounds")
    if gad is not None and gad.collidepoint(mouse_pos):
        return "gadget_move"
    return None


def apply_mobile_layout_drag(layout, kind, game_pos, grab_offset):
    """Met à jour le layout pendant un drag. grab_offset = (ox, oy) en coords jeu."""
    layout = normalize_mobile_layout(layout)
    gx, gy = int(game_pos[0]), int(game_pos[1])
    ox, oy = grab_offset
    if kind == "joy_move":
        layout["joystick_x"] = gx - ox
        layout["joystick_y"] = gy - oy
    elif kind == "gadget_move":
        layout["gadget_x"] = gx - ox
        layout["gadget_y"] = gy - oy
    elif kind == "joy_size":
        # Distance depuis le centre → rayon
        dx = gx - layout["joystick_x"]
        dy = gy - layout["joystick_y"]
        layout["joystick_radius"] = int(max(abs(dx), abs(dy), (dx * dx + dy * dy) ** 0.5))
    elif kind == "gadget_size":
        layout["gadget_size"] = max(gx - layout["gadget_x"], gy - layout["gadget_y"])
    return normalize_mobile_layout(layout)


def grab_offset_for(layout, kind, game_pos):
    layout = normalize_mobile_layout(layout)
    if kind == "joy_move":
        return (game_pos[0] - layout["joystick_x"], game_pos[1] - layout["joystick_y"])
    if kind == "gadget_move":
        return (game_pos[0] - layout["gadget_x"], game_pos[1] - layout["gadget_y"])
    return (0, 0)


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


def draw_gadget_widget(screen, rect, label="GADGET"):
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


def _draw_resize_handle(screen, bounds):
    handle = resize_handle_rect(bounds)
    pygame.draw.rect(screen, (255, 210, 70), handle, border_radius=3)
    pygame.draw.rect(screen, WHITE, handle, 1, border_radius=3)
    # Petites rainures
    for i in range(3):
        x = handle.right - 5 - i * 4
        y = handle.bottom - 5
        pygame.draw.line(screen, (40, 40, 40), (x, handle.centery - 2), (handle.right - 4, y - i * 4), 2)
    return handle


def preview_panel_rect():
    """Zone photo sous la section Contrôles mobile."""
    top = 268
    margin = 16
    return pygame.Rect(margin, top, WINDOW_WIDTH - margin * 2, WINDOW_HEIGHT - top - 58)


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
    w = game_rect.width * preview_rect.width / WINDOW_WIDTH
    h = game_rect.height * preview_rect.height / WINDOW_HEIGHT
    return pygame.Rect(int(x), int(y), max(1, int(w)), max(1, int(h)))


def draw_mobile_controls_photo(screen, layout, selected=None):
    """Dessine la photo niveau 1 + contrôles éditables. Retourne infos hit."""
    layout = normalize_mobile_layout(layout)
    panel = preview_panel_rect()
    pygame.draw.rect(screen, (12, 16, 28), panel, border_radius=12)
    pygame.draw.rect(screen, (180, 200, 255), panel, 2, border_radius=12)

    inner = panel.inflate(-8, -8)
    photo = _level1_preview_surface()
    scaled = pygame.transform.smoothscale(photo, (inner.width, inner.height))
    screen.blit(scaled, inner.topleft)

    # Joystick
    jx, jy = game_to_preview(inner, (layout["joystick_x"], layout["joystick_y"]))
    jr = layout["joystick_radius"] * inner.width / WINDOW_WIDTH
    draw_joystick_widget(screen, (jx, jy), max(16, jr))
    joy_bounds = scale_rect_to_preview(inner, joystick_bounds(layout))
    if selected in ("joy_move", "joy_size"):
        pygame.draw.rect(screen, YELLOW, joy_bounds.inflate(6, 6), 2, border_radius=8)
    joy_handle = _draw_resize_handle(screen, joy_bounds)

    # Gadget
    gad = scale_rect_to_preview(inner, gadget_bounds(layout))
    draw_gadget_widget(screen, gad)
    if selected in ("gadget_move", "gadget_size"):
        pygame.draw.rect(screen, YELLOW, gad.inflate(6, 6), 2, border_radius=8)
    gad_handle = _draw_resize_handle(screen, gad)

    return {
        "preview": panel,
        "inner": inner,
        "joy_bounds": joy_bounds,
        "gadget_bounds": gad,
        "joy_handle": joy_handle,
        "gadget_handle": gad_handle,
    }
