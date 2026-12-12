"""Logique, validation, persistance et communauté du mode créatif."""

import json
import os
import pygame
from datetime import datetime

from game.constants import (
    BASE_FPS,
    BLACK,
    BLUE,
    CELL_SIZE,
    DARK_BLUE,
    EXIT_PORTAL_CELL,
    GHOST_ORANGE,
    GHOST_PINK,
    GRID_HEIGHT,
    GRID_WIDTH,
    PLAYER_NAME_MAX,
    RED,
    WINDOW_WIDTH,
    YELLOW,
)
from game.assets import RETOUR_BTN_H, RETOUR_BTN_W
from game.entities import (
    Ghost,
    find_path_between,
    ghost_ai_mode_for_color,
    normalize_ghost_color,
    validate_ghost_custom_path,
)

CREATIVE_LEVEL_FILE = 'pacman_creative_level.json'

CREATIVE_PUBLISHED_FILE = 'pacman_creative_published.json'

CREATIVE_TOOLS_PANEL_W = 150

CREATIVE_LEVELS_PANEL_W = 160

CREATIVE_TOOLS_TAB_W = 28

CREATIVE_RETOUR_RECT = (10, 10, RETOUR_BTN_W, RETOUR_BTN_H)

CREATIVE_TILE_PATH = 0

CREATIVE_TILE_WALL = 1

CREATIVE_TILE_DOT = 2

CREATIVE_TILE_PACGOMME = 3

CREATIVE_TILE_EXIT = EXIT_PORTAL_CELL

CREATIVE_TOOL_GHOST_BLUE = 10

CREATIVE_TOOL_GHOST_RED = 11

CREATIVE_TOOL_GHOST_ORANGE = 12

CREATIVE_TOOL_GHOST_PINK = 13

CREATIVE_TOOL_SPAWN = 14

CREATIVE_GHOST_ORANGE = GHOST_ORANGE

CREATIVE_GHOST_PINK = GHOST_PINK

CREATIVE_GHOST_PALETTE = [BLUE, RED, CREATIVE_GHOST_ORANGE, CREATIVE_GHOST_PINK]

GHOST_MOVE_MODES = (
    ("patrol", "Patrouille"),
    ("chase", "Poursuite"),
    ("ambush", "Embuscade"),
    ("shy", "Timide"),
    ("wander", "Errance"),
)

GHOST_MOVE_MODE_IDS = tuple(m[0] for m in GHOST_MOVE_MODES)

GHOST_COLOR_NAMES = {
    BLUE: "BLEU",
    RED: "ROUGE",
    GHOST_ORANGE: "ORANGE",
    GHOST_PINK: "ROSE",
}

CREATIVE_GHOST_TOOLS = {
    CREATIVE_TOOL_GHOST_BLUE: BLUE,
    CREATIVE_TOOL_GHOST_RED: RED,
    CREATIVE_TOOL_GHOST_ORANGE: CREATIVE_GHOST_ORANGE,
    CREATIVE_TOOL_GHOST_PINK: CREATIVE_GHOST_PINK,
}

CREATIVE_TILE_COLORS = {
    CREATIVE_TILE_WALL: (90, 130, 35),       # Vert olive comme le losange
    CREATIVE_TILE_PATH: BLACK,               # Vide noir hors / dans le losange
    CREATIVE_TILE_DOT: BLACK,
    CREATIVE_TILE_PACGOMME: BLACK,
    CREATIVE_TILE_EXIT: BLACK,
}

# Couleurs de rendu en partie créative (murs verts du losange)
CREATIVE_WALL_COLOR = (90, 130, 35)
CREATIVE_FLOOR_COLOR = BLACK

def get_default_creative_maze():
    """Labyrinthe vide par défaut pour l'éditeur créatif (bordures en murs)."""
    maze = [[CREATIVE_TILE_WALL for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
    for y in range(1, GRID_HEIGHT - 1):
        for x in range(1, GRID_WIDTH - 1):
            maze[y][x] = CREATIVE_TILE_PATH
    return maze

def creative_maze_has_collectible(maze):
    """True si le niveau a au moins 1 pacoin (dot) ou 1 pacgomme."""
    if not maze:
        return False
    for row in maze:
        for cell in row:
            if cell in (CREATIVE_TILE_DOT, CREATIVE_TILE_PACGOMME):
                return True
    return False

CREATIVE_COLLECTIBLE_REQUIRED_MSG = "Il faut 1 orbe ou 1 pastille"

CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG = "Chaque etage: 1 orbe ou 1 pastille"

def validate_creative_maze(maze):
    if not maze or len(maze) != GRID_HEIGHT:
        return None
    if any(len(row) != GRID_WIDTH for row in maze):
        return None
    normalized = []
    for row in maze:
        clean_row = []
        for cell in row:
            if cell in (
                CREATIVE_TILE_PATH,
                CREATIVE_TILE_WALL,
                CREATIVE_TILE_DOT,
                CREATIVE_TILE_PACGOMME,
                CREATIVE_TILE_EXIT,
            ):
                clean_row.append(int(cell))
            else:
                clean_row.append(CREATIVE_TILE_PATH)
        normalized.append(clean_row)
    return normalized

def validate_creative_ghosts(ghosts):
    if not isinstance(ghosts, list):
        return []
    valid = []
    for ghost in ghosts:
        if not isinstance(ghost, dict):
            continue
        x, y = ghost.get('x'), ghost.get('y')
        if not isinstance(x, int) or not isinstance(y, int):
            continue
        if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
            continue
        color = ghost.get('color', list(BLUE))
        if isinstance(color, (list, tuple)) and len(color) >= 3:
            color = [int(color[0]), int(color[1]), int(color[2])]
        else:
            color = list(BLUE)
        if any(g['x'] == x and g['y'] == y for g in valid):
            continue
        mode = ghost.get('mode')
        if mode not in GHOST_MOVE_MODE_IDS:
            mode = ghost_ai_mode_for_color(color)
        entry = {'x': x, 'y': y, 'color': color, 'mode': mode}
        custom_path = validate_ghost_custom_path(ghost.get('custom_path'))
        if custom_path:
            entry['custom_path'] = [[p[0], p[1]] for p in custom_path]
            entry['mode'] = 'patrol'
        valid.append(entry)
    return valid

def validate_creative_spawn(spawn, maze=None, ghosts=None):
    """Valide le spawn Pac-Man (tuple x,y) ou None."""
    if not isinstance(spawn, (list, tuple)) or len(spawn) < 2:
        return None
    try:
        x, y = int(spawn[0]), int(spawn[1])
    except (TypeError, ValueError):
        return None
    if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
        return None
    if maze is not None and maze[y][x] == CREATIVE_TILE_WALL:
        return None
    if ghosts and any(g['x'] == x and g['y'] == y for g in ghosts):
        return None
    return (x, y)

CREATIVE_TELEPORT_COLORS = [
    (180, 70, 255),
    (0, 220, 220),
    (255, 80, 160),
    (80, 220, 80),
    (255, 140, 40),
    (100, 140, 255),
    (255, 220, 50),
    (220, 60, 60),
]

def creative_teleport_color_for_index(index):
    return CREATIVE_TELEPORT_COLORS[index % len(CREATIVE_TELEPORT_COLORS)]

def _validate_teleport_point(pos, maze=None):
    if not isinstance(pos, (list, tuple)) or len(pos) < 2:
        return None
    try:
        x, y = int(pos[0]), int(pos[1])
    except (TypeError, ValueError):
        return None
    if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
        return None
    if maze is not None and maze[y][x] == CREATIVE_TILE_WALL:
        return None
    return [x, y]

def validate_creative_teleports(teleports, maze=None):
    """Liste de paires {'a': [x,y], 'b': [x,y]|None, 'color': [r,g,b]}."""
    if not isinstance(teleports, list):
        return []
    validated = []
    used = set()
    for i, entry in enumerate(teleports):
        if not isinstance(entry, dict):
            continue
        a = _validate_teleport_point(entry.get('a'), maze)
        if a is None or tuple(a) in used:
            continue
        b = _validate_teleport_point(entry.get('b'), maze)
        if b is not None and (tuple(b) in used or tuple(b) == tuple(a)):
            b = None
        color = entry.get('color')
        if isinstance(color, (list, tuple)) and len(color) >= 3:
            try:
                color = [int(color[0]), int(color[1]), int(color[2])]
            except (TypeError, ValueError):
                color = list(creative_teleport_color_for_index(i))
        else:
            color = list(creative_teleport_color_for_index(i))
        used.add(tuple(a))
        if b is not None:
            used.add(tuple(b))
        validated.append({'a': a, 'b': b, 'color': color})
    return validated

def find_creative_teleport_at(teleports, x, y):
    for i, pair in enumerate(teleports):
        a = pair.get('a')
        b = pair.get('b')
        if a and int(a[0]) == x and int(a[1]) == y:
            return i, 'a'
        if b and int(b[0]) == x and int(b[1]) == y:
            return i, 'b'
    return None, None

def remove_creative_teleport_at(teleports, x, y):
    idx, _ = find_creative_teleport_at(teleports, x, y)
    if idx is not None:
        teleports.pop(idx)

def place_creative_teleport_point(teleports, x, y, maze):
    """Place un point: 1er d'une couleur, 2e = paire, puis nouvelle couleur, etc."""
    if maze[y][x] == CREATIVE_TILE_WALL:
        return
    idx, _ = find_creative_teleport_at(teleports, x, y)
    if idx is not None:
        teleports.pop(idx)
        return
    if teleports and teleports[-1].get('b') is None:
        a = teleports[-1]['a']
        if int(a[0]) == x and int(a[1]) == y:
            return
        teleports[-1]['b'] = [x, y]
    else:
        color = list(creative_teleport_color_for_index(len(teleports)))
        teleports.append({'a': [x, y], 'b': None, 'color': color})

def find_creative_teleport_destination(teleports, x, y):
    for pair in teleports:
        a = pair.get('a')
        b = pair.get('b')
        if not a or not b:
            continue
        if int(a[0]) == x and int(a[1]) == y:
            return int(b[0]), int(b[1])
        if int(b[0]) == x and int(b[1]) == y:
            return int(a[0]), int(a[1])
    return None

def get_world_stats_map_layout():
    preview_cell = 12
    map_w = GRID_WIDTH * preview_cell
    map_h = GRID_HEIGHT * preview_cell
    offset_x = WINDOW_WIDTH - map_w - 24
    offset_y = 70
    return preview_cell, offset_x, offset_y, map_w, map_h

def world_stats_screen_to_cell(mouse_x, mouse_y):
    preview_cell, offset_x, offset_y, map_w, map_h = get_world_stats_map_layout()
    if not (offset_x <= mouse_x < offset_x + map_w and offset_y <= mouse_y < offset_y + map_h):
        return None
    return (mouse_x - offset_x) // preview_cell, (mouse_y - offset_y) // preview_cell

def get_default_creative_gravity():
    return {'force': 0, 'interval': 10, 'axis': 'horizontal'}

def validate_creative_gravity(gravity):
    """force -3..3, interval 1..60 secondes, axis horizontal|vertical."""
    base = get_default_creative_gravity()
    if not isinstance(gravity, dict):
        return base
    try:
        force = int(gravity.get('force', 0))
    except (TypeError, ValueError):
        force = 0
    force = max(-3, min(3, force))
    try:
        interval = int(gravity.get('interval', 10))
    except (TypeError, ValueError):
        interval = 10
    interval = max(1, min(60, interval))
    axis = gravity.get('axis', 'horizontal')
    if axis not in ('horizontal', 'vertical'):
        axis = 'horizontal'
    return {'force': force, 'interval': interval, 'axis': axis}

def creative_gravity_interval_frames(gravity):
    """Convertit l'intervalle gravite (secondes) en frames de jeu."""
    gravity = validate_creative_gravity(gravity)
    return max(1, int(gravity['interval']) * BASE_FPS)

def validate_player_immortality(value):
    """Duree d'immortalite au debut: 0..60 s, -1 = infini (si > 60)."""
    if isinstance(value, str) and value.strip().upper() in ("INF", "INFINI", "INFINITE", "∞"):
        return -1
    try:
        v = int(value)
    except (TypeError, ValueError):
        return 0
    if v > 60:
        return -1
    return max(0, v)

def player_immortality_display(value):
    v = validate_player_immortality(value)
    return "INF" if v < 0 else str(v)

def player_immortality_to_frames(value):
    v = validate_player_immortality(value)
    if v < 0:
        return -1  # infini
    return v * BASE_FPS

def apply_creative_gravity_step(entity, maze, gravity):
    """Decale une entite (Pac-Man ou fantome) de 'force' cases, sans traverser les murs."""
    gravity = validate_creative_gravity(gravity)
    force = gravity['force']
    if force == 0:
        return False
    step = 1 if force > 0 else -1
    moved = False
    for _ in range(abs(force)):
        nx, ny = entity.x, entity.y
        if gravity['axis'] == 'horizontal':
            nx += step
        else:
            ny += step
        if not (0 <= nx < GRID_WIDTH and 0 <= ny < GRID_HEIGHT):
            break
        if maze[ny][nx] == CREATIVE_TILE_WALL or maze[ny][nx] == 1:
            break
        entity.x, entity.y = nx, ny
        moved = True
    return moved

def load_creative_level(account_index=None):
    key = str(account_index) if account_index is not None else 'default'
    empty = (
        get_default_creative_maze(), [], None, [], get_default_creative_gravity(),
        [], get_default_creative_gravity(), 0,
    )
    if os.path.exists(CREATIVE_LEVEL_FILE):
        try:
            with open(CREATIVE_LEVEL_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            entry = data.get(key, data.get('default'))
            if isinstance(entry, list):
                maze = validate_creative_maze(entry)
                if maze:
                    return maze, [], None, [], get_default_creative_gravity(), [], get_default_creative_gravity(), 0
            if isinstance(entry, dict):
                maze = validate_creative_maze(entry.get('maze'))
                ghosts = validate_creative_ghosts(entry.get('ghosts', []))
                spawn = validate_creative_spawn(entry.get('spawn'), maze, ghosts)
                teleports = validate_creative_teleports(entry.get('teleports', []), maze)
                gravity = validate_creative_gravity(entry.get('gravity'))
                player_teleports = validate_creative_teleports(entry.get('player_teleports', []), maze)
                player_gravity = validate_creative_gravity(entry.get('player_gravity'))
                player_immortality = validate_player_immortality(entry.get('player_immortality', 0))
                if maze:
                    return maze, ghosts, spawn, teleports, gravity, player_teleports, player_gravity, player_immortality
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            pass
    return empty

def save_creative_level(
    maze, ghosts, account_index=None, spawn=None, teleports=None, gravity=None,
    player_teleports=None, player_gravity=None, player_immortality=None,
):
    key = str(account_index) if account_index is not None else 'default'
    data = {}
    if os.path.exists(CREATIVE_LEVEL_FILE):
        try:
            with open(CREATIVE_LEVEL_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {}
        except (json.JSONDecodeError, OSError):
            data = {}
    valid_maze = validate_creative_maze(maze) or get_default_creative_maze()
    valid_ghosts = validate_creative_ghosts(ghosts)
    valid_spawn = validate_creative_spawn(spawn, valid_maze, valid_ghosts)
    prev = data.get(key) if isinstance(data.get(key), dict) else {}
    if teleports is None:
        teleports = prev.get('teleports', [])
    if gravity is None:
        gravity = prev.get('gravity')
    if player_teleports is None:
        player_teleports = prev.get('player_teleports', [])
    if player_gravity is None:
        player_gravity = prev.get('player_gravity')
    if player_immortality is None:
        player_immortality = prev.get('player_immortality', 0)
    named_levels = prev.get('named_levels', {})
    if not isinstance(named_levels, dict):
        named_levels = {}
    data[key] = {
        'maze': valid_maze,
        'ghosts': valid_ghosts,
        'spawn': list(valid_spawn) if valid_spawn else None,
        'teleports': validate_creative_teleports(teleports, valid_maze),
        'gravity': validate_creative_gravity(gravity),
        'player_teleports': validate_creative_teleports(player_teleports, valid_maze),
        'player_gravity': validate_creative_gravity(player_gravity),
        'player_immortality': validate_player_immortality(player_immortality),
        'named_levels': named_levels,
    }
    with open(CREATIVE_LEVEL_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)

CREATIVE_LEVEL_NAME_MAX = 16

def _creative_account_key(account_index=None):
    return str(account_index) if account_index is not None else 'default'

_creative_file_cache = {"sig": None, "data": None}
_published_file_cache = {"sig": None, "data": None}
_published_list_cache = {"sig": None, "entries": None}


def _json_file_sig(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def _read_creative_file():
    sig = _json_file_sig(CREATIVE_LEVEL_FILE)
    if _creative_file_cache["sig"] == sig and _creative_file_cache["data"] is not None:
        return _creative_file_cache["data"]
    if sig is None:
        data = {}
    else:
        try:
            with open(CREATIVE_LEVEL_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {}
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            data = {}
    _creative_file_cache["sig"] = sig
    _creative_file_cache["data"] = data
    return data

def sanitize_creative_level_name(name):
    if not isinstance(name, str):
        return ''
    cleaned = ''.join(ch for ch in name.strip() if ch.isprintable() and ch not in '\\/:*?"<>|')
    return cleaned[:CREATIVE_LEVEL_NAME_MAX]

def make_creative_level_payload(
    maze, ghosts, spawn=None, teleports=None, gravity=None,
    player_teleports=None, player_gravity=None, player_immortality=None,
):
    valid_maze = validate_creative_maze(maze) or get_default_creative_maze()
    valid_ghosts = validate_creative_ghosts(ghosts)
    valid_spawn = validate_creative_spawn(spawn, valid_maze, valid_ghosts)
    return {
        'maze': valid_maze,
        'ghosts': valid_ghosts,
        'spawn': list(valid_spawn) if valid_spawn else None,
        'teleports': validate_creative_teleports(teleports or [], valid_maze),
        'gravity': validate_creative_gravity(gravity),
        'player_teleports': validate_creative_teleports(player_teleports or [], valid_maze),
        'player_gravity': validate_creative_gravity(player_gravity),
        'player_immortality': validate_player_immortality(player_immortality),
    }

def parse_creative_level_payload(entry):
    if not isinstance(entry, dict):
        return None
    maze = validate_creative_maze(entry.get('maze'))
    if not maze:
        return None
    ghosts = validate_creative_ghosts(entry.get('ghosts', []))
    spawn = validate_creative_spawn(entry.get('spawn'), maze, ghosts)
    teleports = validate_creative_teleports(entry.get('teleports', []), maze)
    gravity = validate_creative_gravity(entry.get('gravity'))
    player_teleports = validate_creative_teleports(entry.get('player_teleports', []), maze)
    player_gravity = validate_creative_gravity(entry.get('player_gravity'))
    player_immortality = validate_player_immortality(entry.get('player_immortality', 0))
    return maze, ghosts, spawn, teleports, gravity, player_teleports, player_gravity, player_immortality

def extract_creative_floors_from_entry(entry):
    """Retourne la liste des étages (payloads dict) d'une map nommée."""
    if not isinstance(entry, dict):
        return []
    floors_raw = entry.get('floors')
    floors = []
    if isinstance(floors_raw, list):
        for raw in floors_raw:
            parsed = parse_creative_level_payload(raw)
            if parsed:
                floors.append(make_creative_level_payload(*parsed))
    if floors:
        return floors
    parsed = parse_creative_level_payload(entry)
    if parsed:
        return [make_creative_level_payload(*parsed)]
    return []

def default_creative_floor_payload():
    return make_creative_level_payload(
        get_default_creative_maze(), [], None, [], get_default_creative_gravity(),
        [], get_default_creative_gravity(), 0,
    )

def get_named_creative_levels(account_index=None):
    data = _read_creative_file()
    entry = data.get(_creative_account_key(account_index), data.get('default'))
    if not isinstance(entry, dict):
        return {}
    named = entry.get('named_levels', {})
    if not isinstance(named, dict):
        return {}
    cleaned = {}
    for raw_name, payload in named.items():
        name = sanitize_creative_level_name(raw_name)
        floors = extract_creative_floors_from_entry(payload)
        if name and floors:
            cleaned[name] = payload
    return cleaned

def is_community_creative_level(payload):
    return isinstance(payload, dict) and bool(payload.get("community"))

def list_named_creative_level_names(account_index=None, community=None):
    """Liste les maps. community=True → communauté, False → perso, None → toutes."""
    named = get_named_creative_levels(account_index)
    names = []
    for name, payload in named.items():
        is_com = is_community_creative_level(payload)
        if community is True and not is_com:
            continue
        if community is False and is_com:
            continue
        names.append(name)
    return names

def list_personal_creative_level_names(account_index=None):
    return list_named_creative_level_names(account_index, community=False)

def save_named_creative_level(
    name, maze, ghosts, account_index=None, spawn=None, teleports=None, gravity=None,
    player_teleports=None, player_gravity=None, player_immortality=None, floors=None,
    community=False, community_author=None, community_published_id=None,
    community_author_account=None,
):
    name = sanitize_creative_level_name(name)
    if not name:
        return False
    if floors:
        cleaned_floors = []
        for raw in floors:
            parsed = parse_creative_level_payload(raw) if isinstance(raw, dict) else None
            if parsed:
                cleaned_floors.append(make_creative_level_payload(*parsed))
        if not cleaned_floors:
            cleaned_floors = [default_creative_floor_payload()]
        first = parse_creative_level_payload(cleaned_floors[0])
        maze, ghosts, spawn, teleports, gravity, player_teleports, player_gravity, player_immortality = first
        payload = make_creative_level_payload(
            maze, ghosts, spawn, teleports, gravity,
            player_teleports, player_gravity, player_immortality,
        )
        payload['floors'] = cleaned_floors
    else:
        payload = make_creative_level_payload(
            maze, ghosts, spawn, teleports, gravity,
            player_teleports, player_gravity, player_immortality,
        )
        payload['floors'] = [dict(payload)]
    if community:
        payload["community"] = True
        if community_author:
            payload["community_author"] = str(community_author)[:PLAYER_NAME_MAX]
        if community_published_id:
            payload["community_published_id"] = str(community_published_id)
        if community_author_account:
            payload["community_author_account"] = str(community_author_account)
    save_creative_level(
        maze, ghosts, account_index, spawn, teleports, gravity,
        player_teleports, player_gravity, player_immortality,
    )
    data = _read_creative_file()
    key = _creative_account_key(account_index)
    entry = data.get(key)
    if not isinstance(entry, dict):
        entry = {}
    named = entry.get('named_levels')
    if not isinstance(named, dict):
        named = {}
    named[name] = payload
    entry['named_levels'] = named
    data[key] = entry
    with open(CREATIVE_LEVEL_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    return True

def load_named_creative_floors(name, account_index=None):
    name = sanitize_creative_level_name(name)
    named = get_named_creative_levels(account_index)
    floors = extract_creative_floors_from_entry(named.get(name))
    return floors if floors else [default_creative_floor_payload()]

def delete_named_creative_level(name, account_index=None):
    """Supprime une map nommée. True si supprimée."""
    name = sanitize_creative_level_name(name)
    if not name:
        return False
    data = _read_creative_file()
    key = _creative_account_key(account_index)
    entry = data.get(key)
    if not isinstance(entry, dict):
        return False
    named = entry.get('named_levels')
    if not isinstance(named, dict) or name not in named:
        return False
    del named[name]
    entry['named_levels'] = named
    data[key] = entry
    with open(CREATIVE_LEVEL_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    return True

def rename_named_creative_level(old_name, new_name, account_index=None):
    """Renomme une map. True si ok."""
    old_name = sanitize_creative_level_name(old_name)
    new_name = sanitize_creative_level_name(new_name)
    if not old_name or not new_name:
        return False
    if old_name == new_name:
        return True
    data = _read_creative_file()
    key = _creative_account_key(account_index)
    entry = data.get(key)
    if not isinstance(entry, dict):
        return False
    named = entry.get('named_levels')
    if not isinstance(named, dict) or old_name not in named:
        return False
    if new_name in named:
        return False
    named[new_name] = named.pop(old_name)
    entry['named_levels'] = named
    data[key] = entry
    with open(CREATIVE_LEVEL_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    return True

def _read_creative_published_file():
    sig = _json_file_sig(CREATIVE_PUBLISHED_FILE)
    if _published_file_cache["sig"] == sig and _published_file_cache["data"] is not None:
        return _published_file_cache["data"]
    if sig is None:
        data = {"maps": []}
    else:
        try:
            with open(CREATIVE_PUBLISHED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {"maps": []}
            elif not isinstance(data.get("maps"), list):
                data["maps"] = []
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            data = {"maps": []}
    _published_file_cache["sig"] = sig
    _published_file_cache["data"] = data
    return data

def _write_creative_published_file(data):
    with open(CREATIVE_PUBLISHED_FILE, "w", encoding="utf-8") as f:
        json.dump(data if isinstance(data, dict) else {"maps": []}, f, ensure_ascii=False, indent=2)
    _published_file_cache["sig"] = None
    _published_list_cache["sig"] = None

def list_published_creative_maps():
    """Liste des maps publiées (visibles par tous les comptes), plus récentes d'abord."""
    sig = _json_file_sig(CREATIVE_PUBLISHED_FILE)
    if _published_list_cache["sig"] == sig and _published_list_cache["entries"] is not None:
        return _published_list_cache["entries"]
    data = _read_creative_published_file()
    entries = []
    for raw in data.get("maps") or []:
        if not isinstance(raw, dict):
            continue
        name = sanitize_creative_level_name(raw.get("name") or raw.get("level_name"))
        floors = extract_creative_floors_from_entry(raw)
        if not name or not floors:
            continue
        likes = raw.get("likes")
        if not isinstance(likes, list):
            likes = []
        like_keys = [str(k) for k in likes if k is not None and str(k)]
        dislikes = raw.get("dislikes")
        if not isinstance(dislikes, list):
            dislikes = []
        dislike_keys = [str(k) for k in dislikes if k is not None and str(k)]
        entries.append({
            "id": str(raw.get("id") or f"{name}_{raw.get('published_at', '')}"),
            "name": name,
            "author": str(raw.get("author") or "Anonyme")[:PLAYER_NAME_MAX],
            "author_account": str(raw.get("author_account") or ""),
            "published_at": str(raw.get("published_at") or ""),
            "floors": floors,
            "likes": like_keys,
            "like_count": len(like_keys),
            "dislikes": dislike_keys,
            "dislike_count": len(dislike_keys),
            "payload": raw,
        })
    entries.sort(key=lambda e: e.get("published_at") or "", reverse=True)
    _published_list_cache["sig"] = sig
    _published_list_cache["entries"] = entries
    return entries


def downloaded_published_ids(account_index=None):
    """Ids de maps communauté déjà téléchargées, lus une seule fois."""
    ids = set()
    for payload in get_named_creative_levels(account_index).values():
        if not is_community_creative_level(payload):
            continue
        published_id = str(payload.get("community_published_id") or "")
        if published_id:
            ids.add(published_id)
    return ids

def _creative_social_lists(account_index=None):
    """Retourne (data, key, entry, follows, likes) pour le compte."""
    data = _read_creative_file()
    key = _creative_account_key(account_index)
    entry = data.get(key)
    if not isinstance(entry, dict):
        entry = {}
    follows = entry.get("community_follows")
    if not isinstance(follows, list):
        follows = []
    likes = entry.get("community_likes")
    if not isinstance(likes, list):
        likes = []
    follows = [str(x) for x in follows if x is not None and str(x)]
    likes = [str(x) for x in likes if x is not None and str(x)]
    return data, key, entry, follows, likes

def get_community_follows(account_index=None):
    return _creative_social_lists(account_index)[3]

def get_community_likes(account_index=None):
    return _creative_social_lists(account_index)[4]

def is_following_creator(account_index, author_account):
    author_account = str(author_account or "")
    if not author_account:
        return False
    return author_account in get_community_follows(account_index)

def has_downloaded_published_map(published_id, account_index=None):
    published_id = str(published_id or "")
    if not published_id:
        return False
    for payload in get_named_creative_levels(account_index).values():
        if not is_community_creative_level(payload):
            continue
        if str(payload.get("community_published_id") or "") == published_id:
            return True
    return False

def list_followed_creators(account_index=None):
    """Créateurs suivis qui ont encore au moins une map publiée."""
    follows = get_community_follows(account_index)
    if not follows:
        return []
    by_author = {}
    for entry in list_published_creative_maps():
        key = entry.get("author_account") or ""
        if key in follows and key not in by_author:
            by_author[key] = {
                "author_account": key,
                "author": entry.get("author") or "Anonyme",
            }
    # Garder l'ordre des abonnements
    result = []
    for key in follows:
        if key in by_author:
            result.append(by_author[key])
    return result

def toggle_follow_creator(account_index, author_account):
    """Abonne / désabonne. Retourne (ok, following, message)."""
    author_account = str(author_account or "")
    if not author_account:
        return False, False, "Créateur invalide"
    if author_account == _creative_account_key(account_index):
        return False, False, "Tu ne peux pas t'abonner à toi-même"
    data, key, entry, follows, _likes = _creative_social_lists(account_index)
    if author_account in follows:
        follows = [f for f in follows if f != author_account]
        following = False
        msg = "Désabonné"
    else:
        follows.append(author_account)
        following = True
        msg = "Abonné"
    entry["community_follows"] = follows
    data[key] = entry
    try:
        with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        return False, not following, "Impossible de sauvegarder"
    return True, following, msg

def toggle_like_published_map(published_id, account_index=None):
    """Like / unlike une map publiée (après téléchargement). Retourne (ok, liked, count, message)."""
    published_id = str(published_id or "")
    if not published_id:
        return False, False, 0, "Map invalide"
    account_key = _creative_account_key(account_index)
    pub = _read_creative_published_file()
    maps = pub.get("maps")
    if not isinstance(maps, list):
        return False, False, 0, "Map introuvable"
    target = None
    for raw in maps:
        if not isinstance(raw, dict):
            continue
        name = sanitize_creative_level_name(raw.get("name") or raw.get("level_name"))
        entry_id = str(raw.get("id") or f"{name}_{raw.get('published_at', '')}")
        if entry_id == published_id:
            target = raw
            break
    if target is None:
        return False, False, 0, "Map introuvable"
    likes = target.get("likes")
    if not isinstance(likes, list):
        likes = []
    likes = [str(k) for k in likes if k is not None and str(k)]
    dislikes = target.get("dislikes")
    if not isinstance(dislikes, list):
        dislikes = []
    dislikes = [str(k) for k in dislikes if k is not None and str(k)]
    if account_key in likes:
        likes = [k for k in likes if k != account_key]
        liked = False
        msg = "Like retiré"
    else:
        likes.append(account_key)
        dislikes = [k for k in dislikes if k != account_key]
        liked = True
        msg = "Map likée"
    target["likes"] = likes
    target["dislikes"] = dislikes
    try:
        _write_creative_published_file(pub)
    except OSError:
        return False, not liked, len(likes), "Impossible de liker"
    data, key, entry, _follows, my_likes = _creative_social_lists(account_index)
    if liked:
        if published_id not in my_likes:
            my_likes.append(published_id)
    else:
        my_likes = [x for x in my_likes if x != published_id]
    entry["community_likes"] = my_likes
    my_dislikes = entry.get("community_dislikes")
    if not isinstance(my_dislikes, list):
        my_dislikes = []
    if published_id in my_dislikes:
        entry["community_dislikes"] = [x for x in my_dislikes if x != published_id]
    data[key] = entry
    try:
        with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass
    return True, liked, len(likes), msg


def toggle_dislike_published_map(published_id, account_index=None):
    """Dislike / retire le dislike. Un dislike enlève le like. Retourne (ok, disliked, count, message)."""
    published_id = str(published_id or "")
    if not published_id:
        return False, False, 0, "Map invalide"
    account_key = _creative_account_key(account_index)
    pub = _read_creative_published_file()
    maps = pub.get("maps")
    if not isinstance(maps, list):
        return False, False, 0, "Map introuvable"
    target = None
    for raw in maps:
        if not isinstance(raw, dict):
            continue
        name = sanitize_creative_level_name(raw.get("name") or raw.get("level_name"))
        entry_id = str(raw.get("id") or f"{name}_{raw.get('published_at', '')}")
        if entry_id == published_id:
            target = raw
            break
    if target is None:
        return False, False, 0, "Map introuvable"
    likes = target.get("likes")
    dislikes = target.get("dislikes")
    if not isinstance(likes, list):
        likes = []
    if not isinstance(dislikes, list):
        dislikes = []
    likes = [str(k) for k in likes if k is not None and str(k)]
    dislikes = [str(k) for k in dislikes if k is not None and str(k)]
    if account_key in dislikes:
        dislikes = [k for k in dislikes if k != account_key]
        disliked = False
        msg = "Dislike retiré"
    else:
        dislikes.append(account_key)
        likes = [k for k in likes if k != account_key]
        disliked = True
        msg = "Map dislikée"
    target["likes"] = likes
    target["dislikes"] = dislikes
    try:
        _write_creative_published_file(pub)
    except OSError:
        return False, not disliked, len(dislikes), "Impossible de disliker"
    data, key, entry, _follows, my_likes = _creative_social_lists(account_index)
    my_likes = [x for x in my_likes if x != published_id]
    entry["community_likes"] = my_likes
    my_dislikes = entry.get("community_dislikes")
    if not isinstance(my_dislikes, list):
        my_dislikes = []
    my_dislikes = [str(x) for x in my_dislikes if x]
    if disliked:
        if published_id not in my_dislikes:
            my_dislikes.append(published_id)
    else:
        my_dislikes = [x for x in my_dislikes if x != published_id]
    entry["community_dislikes"] = my_dislikes
    data[key] = entry
    try:
        with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
    except OSError:
        pass
    return True, disliked, len(dislikes), msg


def add_published_map_like(published_id, account_index=None):
    """Ajoute un like sans copier la map. True si le like est nouveau."""
    published_id = str(published_id or "")
    if not published_id:
        return False
    account_key = _creative_account_key(account_index)
    pub = _read_creative_published_file()
    maps = pub.get("maps")
    if not isinstance(maps, list):
        return False
    target = None
    for raw in maps:
        if not isinstance(raw, dict):
            continue
        name = sanitize_creative_level_name(raw.get("name") or raw.get("level_name"))
        entry_id = str(raw.get("id") or f"{name}_{raw.get('published_at', '')}")
        if entry_id == published_id:
            target = raw
            break
    if target is None:
        return False
    if str(target.get("author_account") or "") == account_key:
        return False
    likes = target.get("likes")
    if not isinstance(likes, list):
        likes = []
    likes = [str(item) for item in likes if item is not None and str(item)]
    if account_key in likes:
        return False
    likes.append(account_key)
    target["likes"] = likes
    try:
        _write_creative_published_file(pub)
    except OSError:
        return False
    data, key, entry, _follows, my_likes = _creative_social_lists(account_index)
    if published_id not in my_likes:
        my_likes.append(published_id)
        entry["community_likes"] = my_likes
        data[key] = entry
        try:
            with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False)
        except OSError:
            pass
    return True


def list_community_creative_level_entries(account_index=None):
    """Maps communauté locales avec métadonnées sociales."""
    named = get_named_creative_levels(account_index)
    entries = []
    for name, payload in named.items():
        if not is_community_creative_level(payload):
            continue
        entries.append({
            "name": name,
            "published_id": str(payload.get("community_published_id") or ""),
            "author": str(payload.get("community_author") or "Anonyme")[:PLAYER_NAME_MAX],
            "author_account": str(payload.get("community_author_account") or ""),
        })
    return entries

_maze_preview_cache = {}


def render_creative_maze_preview(floors_or_maze, size=52):
    """Mini aperçu d'une map créative (Surface)."""
    cache_key = (id(floors_or_maze), size)
    cached = _maze_preview_cache.get(cache_key)
    if cached is not None:
        return cached
    maze = None
    if isinstance(floors_or_maze, list) and floors_or_maze:
        if isinstance(floors_or_maze[0], list):
            maze = floors_or_maze
        elif isinstance(floors_or_maze[0], dict):
            parsed = parse_creative_level_payload(floors_or_maze[0])
            if parsed:
                maze = parsed[0]
    elif isinstance(floors_or_maze, dict):
        parsed = parse_creative_level_payload(floors_or_maze)
        if parsed:
            maze = parsed[0]
    if maze is None:
        maze = get_default_creative_maze()
    surf = pygame.Surface((size, size))
    surf.fill((10, 10, 18))
    rows = max(1, len(maze))
    cols = max(1, len(maze[0]) if maze else 1)
    cell = max(1, min(size // cols, size // rows))
    ox = (size - cols * cell) // 2
    oy = (size - rows * cell) // 2
    for y, row in enumerate(maze):
        for x, cell_v in enumerate(row):
            try:
                v = int(cell_v)
            except (TypeError, ValueError):
                v = CREATIVE_TILE_WALL
            if v == CREATIVE_TILE_WALL:
                color = (30, 60, 160)
            elif v == CREATIVE_TILE_DOT:
                color = (40, 40, 50)
            elif v == CREATIVE_TILE_PACGOMME:
                color = (50, 40, 60)
            else:
                color = (18, 18, 28)
            pygame.draw.rect(surf, color, (ox + x * cell, oy + y * cell, cell, cell))
            if v == CREATIVE_TILE_DOT and cell >= 2:
                pygame.draw.circle(
                    surf, YELLOW,
                    (ox + x * cell + cell // 2, oy + y * cell + cell // 2),
                    max(1, cell // 5),
                )
            elif v == CREATIVE_TILE_PACGOMME and cell >= 3:
                pygame.draw.circle(
                    surf, (255, 200, 220),
                    (ox + x * cell + cell // 2, oy + y * cell + cell // 2),
                    max(1, cell // 3),
                )
    pygame.draw.rect(surf, (100, 180, 255), surf.get_rect(), 1)
    if len(_maze_preview_cache) > 120:
        _maze_preview_cache.clear()
    _maze_preview_cache[cache_key] = surf
    return surf

def get_published_map_stats(name, account_index=None):
    """Stats d'une map publiée du compte : {like_count, published_id} ou None."""
    name = sanitize_creative_level_name(name)
    if not name:
        return None
    author_key = _creative_account_key(account_index)
    for entry in list_published_creative_maps():
        if entry["name"] == name and entry.get("author_account") == author_key:
            return {
                "like_count": int(entry.get("like_count") or 0),
                "published_id": entry.get("id") or "",
            }
    return None

def count_creator_subscribers(account_index=None):
    """Nombre total d'abonnés au créateur (tous comptes qui le suivent)."""
    author_key = _creative_account_key(account_index)
    if not author_key:
        return 0
    return int(count_all_creator_subscribers().get(author_key, 0))

CREATIVE_LIKE_RANK_POINTS = 1

CREATIVE_FOLLOW_RANK_POINTS = 5

CREATIVE_DOWNLOAD_SEARCH_MAX = 24

def count_all_creator_subscribers():
    """Dict author_account -> nombre d'abonnés."""
    data = _read_creative_file()
    counts = {}
    for key, entry in data.items():
        if not isinstance(entry, dict):
            continue
        follows = entry.get("community_follows")
        if not isinstance(follows, list):
            continue
        follower = str(key)
        for raw in follows:
            author = str(raw or "")
            if not author or author == follower:
                continue
            counts[author] = counts.get(author, 0) + 1
    return counts

def published_map_rank_score(entry, subscriber_counts=None):
    """Score invisible : 1 like = 1 pt, 1 abonné du créateur = 5 pts."""
    likes = int(entry.get("like_count") or 0)
    author = str(entry.get("author_account") or "")
    if subscriber_counts is None:
        subscriber_counts = count_all_creator_subscribers()
    subs = int(subscriber_counts.get(author, 0))
    return likes * CREATIVE_LIKE_RANK_POINTS + subs * CREATIVE_FOLLOW_RANK_POINTS

def sort_published_maps_by_rank(maps):
    """Trie les maps : plus de points d'abord (score non affiché)."""
    if not maps:
        return []
    subs = count_all_creator_subscribers()
    return sorted(
        maps,
        key=lambda e: (
            -published_map_rank_score(e, subs),
            e.get("published_at") or "",
            e.get("name") or "",
        ),
    )

def filter_published_maps(maps, search_text="", filter_author=None):
    """Filtre par créateur suivi et/ou recherche nom/créateur."""
    result = list(maps or [])
    if filter_author:
        result = [e for e in result if e.get("author_account") == filter_author]
    q = (search_text or "").strip().lower()
    if q:
        result = [
            e for e in result
            if q in (e.get("name") or "").lower()
            or q in (e.get("author") or "").lower()
        ]
    return sort_published_maps_by_rank(result)

def publish_creative_map_to_catalog(name, account_index=None, author_name=None):
    """Publie une map dans le catalogue partagé (tous les comptes). Retourne (ok, message)."""
    name = sanitize_creative_level_name(name)
    if not name:
        return False, "Nom de map invalide"
    named = get_named_creative_levels(account_index)
    payload = named.get(name)
    if not isinstance(payload, dict):
        return False, "Map introuvable"
    if is_community_creative_level(payload):
        return False, "Map communauté non publiable"
    floors = extract_creative_floors_from_entry(payload)
    if not floors:
        return False, "Map invalide"
    author = sanitize_creative_level_name(author_name) if author_name else ""
    if not author:
        author = "Anonyme"
    published_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {
        "id": f"{name}_{int(datetime.now().timestamp())}",
        "name": name,
        "level_name": name,
        "author": author,
        "author_account": _creative_account_key(account_index),
        "published_at": published_at,
        "maze": floors[0].get("maze"),
        "ghosts": floors[0].get("ghosts", []),
        "spawn": floors[0].get("spawn"),
        "teleports": floors[0].get("teleports", []),
        "gravity": floors[0].get("gravity"),
        "player_teleports": floors[0].get("player_teleports", []),
        "player_gravity": floors[0].get("player_gravity"),
        "player_immortality": floors[0].get("player_immortality", 0),
        "floors": floors,
    }
    data = _read_creative_published_file()
    maps = data.get("maps")
    if not isinstance(maps, list):
        maps = []
    # Remplacer une publication précédente du même auteur + même nom
    author_key = entry["author_account"]
    maps = [
        m for m in maps
        if not (
            isinstance(m, dict)
            and sanitize_creative_level_name(m.get("name") or m.get("level_name")) == name
            and str(m.get("author_account") or "") == author_key
        )
    ]
    maps.append(entry)
    data["maps"] = maps
    try:
        _write_creative_published_file(data)
    except OSError:
        return False, "Impossible de publier"
    return True, f"Map « {name} » publiée pour tous"

def purge_community_downloads_for_publication(published_ids, name=None, author_account=None):
    """Supprime chez tous les comptes les maps communauté liées à une publication."""
    published_ids = {str(i) for i in (published_ids or []) if i}
    name = sanitize_creative_level_name(name) if name else None
    author_account = str(author_account or "")
    data = _read_creative_file()
    changed = False
    for key, entry in list(data.items()):
        if not isinstance(entry, dict):
            continue
        named = entry.get("named_levels")
        if not isinstance(named, dict):
            continue
        remove_names = []
        for level_name, payload in named.items():
            if not is_community_creative_level(payload):
                continue
            src_id = str(payload.get("community_published_id") or "")
            src_author = str(payload.get("community_author_account") or "")
            if src_id and src_id in published_ids:
                remove_names.append(level_name)
            elif (
                name
                and sanitize_creative_level_name(level_name) == name
                and author_account
                and src_author == author_account
            ):
                remove_names.append(level_name)
        if not remove_names:
            continue
        for level_name in remove_names:
            named.pop(level_name, None)
        entry["named_levels"] = named
        data[key] = entry
        changed = True
    if changed:
        with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    return changed

def unpublish_creative_map_from_catalog(name, account_index=None):
    """Retire la map du catalogue et des téléchargements communauté. Retourne (ok, message)."""
    name = sanitize_creative_level_name(name)
    if not name:
        return False, "Nom de map invalide"
    author_key = _creative_account_key(account_index)
    data = _read_creative_published_file()
    maps = data.get("maps")
    if not isinstance(maps, list):
        return False, "Map non publiée"
    kept = []
    removed_ids = []
    for raw in maps:
        if not isinstance(raw, dict):
            kept.append(raw)
            continue
        raw_name = sanitize_creative_level_name(raw.get("name") or raw.get("level_name"))
        entry_id = str(raw.get("id") or f"{raw_name}_{raw.get('published_at', '')}")
        if raw_name == name and str(raw.get("author_account") or "") == author_key:
            removed_ids.append(entry_id)
            continue
        kept.append(raw)
    if not removed_ids:
        return False, "Map non publiée"
    data["maps"] = kept
    try:
        _write_creative_published_file(data)
    except OSError:
        return False, "Impossible de dépublier"
    purge_community_downloads_for_publication(removed_ids, name=name, author_account=author_key)
    return True, f"Map « {name} » dépubliée"

def download_published_creative_map(published_id, account_index=None):
    """Télécharge une map du catalogue vers Maps de la communauté. Retourne (ok, message, name)."""
    published_id = str(published_id or "")
    for entry in list_published_creative_maps():
        if entry["id"] != published_id:
            continue
        floors = entry.get("floors") or []
        if not floors:
            return False, "Map invalide", None
        name = sanitize_creative_level_name(entry["name"]) or "map"
        existing = get_named_creative_levels(account_index)
        # Ne jamais écraser une map d'édition perso
        if name in existing and not is_community_creative_level(existing[name]):
            base = name
            suffix = 2
            while name in existing and not is_community_creative_level(existing.get(name)):
                candidate = f"{base[:max(1, CREATIVE_LEVEL_NAME_MAX - len(str(suffix)))]}{suffix}"
                name = sanitize_creative_level_name(candidate) or candidate
                suffix += 1
                if suffix > 99:
                    return False, "Nom déjà pris dans Éditer", None
        first = parse_creative_level_payload(floors[0])
        if not first:
            return False, "Map invalide", None
        maze, ghosts, spawn, teleports, gravity, player_teleports, player_gravity, player_immortality = first
        save_named_creative_level(
            name, maze, ghosts, account_index, spawn, teleports, gravity,
            player_teleports, player_gravity, player_immortality,
            floors=floors,
            community=True,
            community_author=entry.get("author"),
            community_published_id=entry["id"],
            community_author_account=entry.get("author_account"),
        )
        return True, f"Map « {name} » ajoutée à la communauté", name
        return False, "Map introuvable", None

def find_creative_ghost_index(ghosts, x, y):
    for i, ghost in enumerate(ghosts):
        if ghost['x'] == x and ghost['y'] == y:
            return i
    return None

def remove_creative_ghost_at(ghosts, x, y):
    idx = find_creative_ghost_index(ghosts, x, y)
    if idx is not None:
        ghosts.pop(idx)

def place_creative_ghost(ghosts, x, y, color):
    color_list = [int(color[0]), int(color[1]), int(color[2])]
    nc = normalize_ghost_color(color_list)
    mode = ghost_ai_mode_for_color(nc)
    for g in ghosts:
        if normalize_ghost_color(g.get('color')) == nc and g.get('mode') in GHOST_MOVE_MODE_IDS:
            mode = g['mode']
            break
    idx = find_creative_ghost_index(ghosts, x, y)
    if idx is not None:
        ghosts[idx]['color'] = color_list
        ghosts[idx]['mode'] = mode
    else:
        ghosts.append({'x': x, 'y': y, 'color': color_list, 'mode': mode})

def set_creative_ghost_mode(ghosts, index, mode):
    if mode not in GHOST_MOVE_MODE_IDS or not (0 <= index < len(ghosts)):
        return
    ghosts[index]['mode'] = mode
    ghosts[index].pop('custom_path', None)

def set_creative_ghost_custom_path(ghosts, index, path):
    if not (0 <= index < len(ghosts)):
        return
    # Rouge suit toujours le joueur
    if normalize_ghost_color(ghosts[index].get('color', BLUE)) == RED:
        ghosts[index].pop('custom_path', None)
        ghosts[index]['mode'] = 'chase'
        return
    cleaned = validate_ghost_custom_path(path)
    if cleaned:
        ghosts[index]['custom_path'] = cleaned
        ghosts[index]['mode'] = 'patrol'
    else:
        ghosts[index].pop('custom_path', None)

def append_ghost_path_cell(path, maze, x, y, start=None):
    """Ajoute une case au chemin, en reliait par BFS si besoin."""
    if maze is None or not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
        return path
    if maze[y][x] == CREATIVE_TILE_WALL:
        return path
    cell = (x, y)
    if not path:
        origin = start if start is not None else cell
        if origin != cell:
            filled = find_path_between(maze, origin, cell)
            return list(filled) if filled else [origin]
        return [cell]
    last = path[-1]
    if cell == last:
        return path
    if abs(cell[0] - last[0]) + abs(cell[1] - last[1]) == 1:
        return path + [cell]
    filled = find_path_between(maze, last, cell)
    if filled:
        return path + list(filled[1:])
    return path

def build_creative_ghosts(maze, creative_ghosts):
    ghosts = []
    for entry in creative_ghosts:
        color = normalize_ghost_color(entry['color'])
        custom_path = None if color == RED else entry.get('custom_path')
        mode = 'chase' if color == RED else entry.get('mode')
        ghost = Ghost(
            entry['x'], entry['y'], color,
            mode=mode,
            custom_path=custom_path,
        )
        if ghost.custom_path or ghost.mode == "patrol":
            ghost.set_path(maze)
        ghosts.append(ghost)
    return ghosts

def find_creative_spawn(maze, ghosts=None, spawn=None):
    """Retourne le spawn sauvegardé s'il est valide, sinon le premier sol libre."""
    valid = validate_creative_spawn(spawn, maze, ghosts)
    if valid is not None:
        return valid
    blocked = {(g['x'], g['y']) for g in (ghosts or [])}
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            if (x, y) in blocked:
                continue
            if maze[y][x] in (CREATIVE_TILE_PATH, CREATIVE_TILE_DOT, CREATIVE_TILE_PACGOMME):
                return x, y
    return 10, 15

def find_creative_exit_portal(maze):
    """Première case portail de sortie posée dans le labyrinthe, ou None."""
    if not maze:
        return None
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            if cell == CREATIVE_TILE_EXIT:
                return (x, y)
    return None

def clear_other_creative_exit_portals(maze, keep_xy):
    """Garantit un seul portail de sortie (garde keep_xy)."""
    if not maze or keep_xy is None:
        return
    kx, ky = keep_xy
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            if cell == CREATIVE_TILE_EXIT and (x, y) != (kx, ky):
                maze[y][x] = CREATIVE_TILE_PATH

def arm_creative_exit_portal(maze):
    """Retire les portails du labyrinthe (ils n'apparaissent qu'après les pastilles) et renvoie la position prévue."""
    planned = find_creative_exit_portal(maze)
    if not maze:
        return planned
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            if cell == CREATIVE_TILE_EXIT:
                maze[y][x] = CREATIVE_TILE_PATH
    return planned

def creative_screen_to_cell(mouse_x, mouse_y, tools_open=False, levels_open=False):
    if pygame.Rect(*CREATIVE_RETOUR_RECT).collidepoint(mouse_x, mouse_y):
        return None
    left_w = CREATIVE_TOOLS_TAB_W + (CREATIVE_LEVELS_PANEL_W if levels_open else 0)
    if mouse_x < left_w:
        return None
    right_w = CREATIVE_TOOLS_TAB_W + (CREATIVE_TOOLS_PANEL_W if tools_open else 0)
    if mouse_x >= WINDOW_WIDTH - right_w:
        return None
    grid_x = mouse_x // CELL_SIZE
    grid_y = mouse_y // CELL_SIZE
    if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT:
        return grid_x, grid_y
    return None
