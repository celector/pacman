"""Arène classée : labyrinthe, fantômes rouges assignés, zones colorées, survie."""
import math
import random
from collections import deque

import pygame

from game.sfx import play_sfx

from game.modes.ranked_bot import (
    get_tier_info,
    normalize_ranked_stats,
    difficulty_from_lp,
    clamp_lp_loss,
    wall_break_divisor,
    _level_index_for_lp,
    _DIVISION_COUNT,
)

ARENA_W = 21
ARENA_H = 21
ARENA_CELL = 30
ARENA_FPS = 10
MATCH_DURATION_FRAMES = 75 * ARENA_FPS  # 75 s

CLASSIC_MAZE = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 3, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 3, 1],
    [1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1],
    [1, 2, 1, 0, 1, 2, 1, 0, 1, 2, 1, 2, 1, 0, 1, 2, 1, 0, 1, 2, 1],
    [1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1],
    [1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1],
    [1, 2, 1, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 2, 1, 2, 1, 1, 1, 2, 1],
    [1, 2, 2, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 1],
    [1, 1, 1, 1, 1, 2, 1, 1, 1, 0, 1, 0, 1, 1, 1, 2, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2, 1, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 2, 1, 0, 1, 1, 1, 1, 1, 0, 1, 2, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 0, 2, 0, 0, 1, 0, 0, 0, 1, 0, 0, 2, 0, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 2, 1, 0, 1, 1, 1, 1, 1, 0, 1, 2, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 1, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2, 1, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 2, 1, 0, 1, 1, 1, 1, 1, 0, 1, 2, 1, 1, 1, 1, 1],
    [1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1],
    [1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1, 2, 1, 1, 1, 2, 1, 1, 1, 2, 1],
    [1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 0, 2, 2, 2, 2, 2, 1, 2, 2, 2, 1],
    [1, 1, 2, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 2, 1, 2, 1, 1, 2, 1, 1],
    [1, 3, 2, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 3, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
]

FIGHTER_SPAWNS = [(1, 1), (19, 1), (1, 19), (19, 19)]
GHOST_SPAWNS = [(10, 9), (11, 9), (9, 9), (10, 8)]
RED_GHOST = (255, 0, 0)
SURVIVAL_POINTS_PER_FRAME = 1
# Vitesse des fantômes rouges : 0,37× celle du Muncher
GHOST_SPEED_MULT = 0.37

PLACEMENT_PACOINS = [0, 0, 0, 0]
PLACEMENT_CROWNS = [0, 0, 0, 0]

BOT_PAC_COLORS = [(100, 200, 255), (255, 120, 180), (120, 255, 160)]
BOT_NAMES_SHORT = ["Bot Alpha", "Bot Sigma", "Bot Omega"]

# Mythique = 6e rang (index 5) → Mythique 2 = niveau 5*3+1
MYTHIQUE_TIER_INDEX = 5
MYTHIQUE_2_LEVEL = MYTHIQUE_TIER_INDEX * _DIVISION_COUNT + 1

ZONE_PALETTE = [
    ("VERT", (40, 200, 80)),
    ("ROSE", (255, 100, 180)),
    ("ORANGE", (255, 160, 40)),
    ("VIOLET", (180, 80, 255)),
    ("CYAN", (40, 220, 220)),
]

ZONE_PHASE_IDLE = "idle"
ZONE_PHASE_GO = "go"
ZONE_PHASE_FALL = "fall"
ZONE_PHASE_RESTORE = "restore"
ZONE_IDLE_FRAMES = 2 * ARENA_FPS
ZONE_RESTORE_FRAMES = 1 * ARENA_FPS
FALL_ANIM_MS = 750  # durée visuelle de la chute des cases


def zone_timings(fall_count, zone_speed=1.0):
    """go = rejoindre la zone ; fall = rester dedans. Accélère après 3 et 5 chutes + LP."""
    if fall_count >= 5:
        go_f, fall_f = int(3.2 * ARENA_FPS), int(1.5 * ARENA_FPS)
    elif fall_count >= 3:
        go_f, fall_f = int(3.8 * ARENA_FPS), int(1.8 * ARENA_FPS)
    else:
        go_f, fall_f = 5 * ARENA_FPS, 3 * ARENA_FPS
    speed = max(1.0, float(zone_speed))
    go_f = max(int(2.5 * ARENA_FPS), int(go_f / speed))
    fall_f = max(ARENA_FPS, int(fall_f / speed))
    return go_f, fall_f


# % de cases CHEMIN (murs exclus) qui restent safe ; ensuite on reste à 10 %
ZONE_SAFE_RATIOS = (0.50, 0.35, 0.20, 0.10)


def zone_safe_ratio(fall_count):
    """Fraction des cases chemin (pas les murs) qui doivent être safe."""
    idx = max(0, min(int(fall_count), len(ZONE_SAFE_RATIOS) - 1))
    return ZONE_SAFE_RATIOS[idx]


def zone_count_for_round(fall_count):
    """1er tour : 2 zones ; dès le tour suivant : 3 zones."""
    return 2 if fall_count <= 0 else 3


def arena_cell_size(window_width, window_height):
    del window_width, window_height
    return ARENA_CELL


def arena_pixel_size(window_width, window_height):
    cell = arena_cell_size(window_width, window_height)
    return ARENA_W * cell, ARENA_H * cell, cell


def _wrap_x(x):
    if x < 0:
        return ARENA_W - 1
    if x >= ARENA_W:
        return 0
    return x


def _grid_dist(x1, y1, x2, y2):
    dx = min(abs(x2 - x1), ARENA_W - abs(x2 - x1))
    return dx + abs(y2 - y1)


def copy_classic_maze():
    maze = [row[:] for row in CLASSIC_MAZE]
    for y, row in enumerate(maze):
        for x, cell in enumerate(row):
            if cell in (2, 3):
                maze[y][x] = 0
    return maze


def _is_walkable(maze, x, y, blocked=None):
    if not (0 <= x < ARENA_W and 0 <= y < ARENA_H and maze[y][x] != 1):
        return False
    if blocked and (x, y) in blocked:
        return False
    return True


def _move_target(x, y, dx, dy):
    nx, ny = x + dx, y + dy
    if ny < 0 or ny >= ARENA_H:
        return None
    if nx < 0:
        nx = ARENA_W - 1
    elif nx >= ARENA_W:
        nx = 0
    return nx, ny


def _can_move_from(x, y, direction, maze, blocked=None):
    nxt = _move_target(x, y, direction[0], direction[1])
    return nxt is not None and _is_walkable(maze, nxt[0], nxt[1], blocked)


def _dir_between(ax, ay, bx, by):
    if bx == _wrap_x(ax + 1) and by == ay:
        return (1, 0)
    if bx == _wrap_x(ax - 1) and by == ay:
        return (-1, 0)
    if by == ay + 1:
        return (0, 1)
    if by == ay - 1:
        return (0, -1)
    return None


def _maze_neighbors(maze, cx, cy, blocked=None):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nxt = _move_target(cx, cy, dx, dy)
        if nxt and _is_walkable(maze, nxt[0], nxt[1], blocked):
            yield nxt


def _bfs_next_direction(maze, sx, sy, tx, ty, blocked=None):
    if (sx, sy) == (tx, ty):
        return None
    if not _is_walkable(maze, tx, ty, blocked):
        return None
    q = deque([(sx, sy)])
    seen = {(sx, sy)}
    parent = {(sx, sy): None}
    while q:
        cx, cy = q.popleft()
        if (cx, cy) == (tx, ty):
            step = (cx, cy)
            while parent[step] is not None and parent[step] != (sx, sy):
                step = parent[step]
            if parent[step] == (sx, sy):
                return _dir_between(sx, sy, step[0], step[1])
            return None
        for nx, ny in _maze_neighbors(maze, cx, cy, blocked):
            if (nx, ny) not in seen:
                seen.add((nx, ny))
                parent[(nx, ny)] = (cx, cy)
                q.append((nx, ny))
    return None


def _random_valid_direction(x, y, maze, blocked=None):
    opts = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if _can_move_from(x, y, d, maze, blocked)]
    return random.choice(opts) if opts else None


def _walkable_cells(maze, blocked=None):
    return [
        (x, y)
        for y in range(ARENA_H)
        for x in range(ARENA_W)
        if _is_walkable(maze, x, y, blocked)
    ]


def _grow_safe_region(cells, maze, target_count, blocked=None, start=None):
    """Fait grandir une zone safe connectée jusqu'à ~target_count cases."""
    cell_set = set(cells)
    if not cell_set or target_count <= 0:
        return set()
    target_count = max(1, min(target_count, len(cell_set)))
    if start not in cell_set:
        start = random.choice(cells)
    safe = {start}
    frontier = deque([start])
    while frontier and len(safe) < target_count:
        cx, cy = frontier.popleft()
        neighs = list(_maze_neighbors(maze, cx, cy, blocked))
        random.shuffle(neighs)
        for nx, ny in neighs:
            if (nx, ny) in cell_set and (nx, ny) not in safe:
                safe.add((nx, ny))
                frontier.append((nx, ny))
                if len(safe) >= target_count:
                    break
    # Si le labyrinthe est trop découpé, compléter avec les cases les plus proches
    if len(safe) < target_count:
        remaining = [c for c in cells if c not in safe]
        remaining.sort(
            key=lambda c: min(_grid_dist(c[0], c[1], sx, sy) for sx, sy in safe)
        )
        for c in remaining:
            safe.add(c)
            if len(safe) >= target_count:
                break
    return safe


def generate_color_zones(maze, n_zones, blocked=None, safe_ratio=0.5):
    """Chemins colorés, murs inchangés. La couleur safe couvre safe_ratio des chemins.

    Deux zones peuvent partager une couleur (deux îlots safe, ou deux dangers identiques).
    """
    path_cells = _walkable_cells(maze, blocked)
    if not path_cells:
        return {}, None, set()
    n_zones = max(2, min(int(n_zones), len(path_cells)))
    ratio = max(0.10, min(0.95, float(safe_ratio)))
    target = max(1, min(len(path_cells) - 1, int(round(len(path_cells) * ratio))))

    safe_color = random.choice(ZONE_PALETTE)
    other_colors = [c for c in ZONE_PALETTE if c[0] != safe_color[0]] or list(ZONE_PALETTE)

    # Parfois la couleur annoncée forme deux zones séparées
    two_safe = target >= 8 and random.random() < 0.5
    if two_safe:
        t1 = max(1, target // 2)
        safe_cells = _grow_safe_region(path_cells, maze, t1, blocked)
        remain = [c for c in path_cells if c not in safe_cells]
        if remain:
            far = max(
                remain,
                key=lambda c: min(_grid_dist(c[0], c[1], sx, sy) for sx, sy in safe_cells),
            )
            safe_cells |= _grow_safe_region(remain, maze, target - len(safe_cells), blocked, start=far)
    else:
        safe_cells = _grow_safe_region(path_cells, maze, target, blocked)

    # Le reste du chemin : plusieurs zones, couleurs tirées avec remise
    n_danger = max(1, n_zones - (2 if two_safe else 1))
    danger_colors = []
    for _ in range(n_danger):
        if danger_colors and random.random() < 0.5:
            danger_colors.append(random.choice(danger_colors))
        else:
            danger_colors.append(random.choice(other_colors))

    danger_cells = [c for c in path_cells if c not in safe_cells]
    cell_zone = {c: safe_color for c in safe_cells}
    if danger_cells and danger_colors:
        n_d = min(len(danger_colors), len(danger_cells))
        seeds = random.sample(danger_cells, n_d)
        for x, y in danger_cells:
            best = min(
                range(n_d),
                key=lambda i: abs(seeds[i][0] - x) + abs(seeds[i][1] - y),
            )
            cell_zone[(x, y)] = danger_colors[best]
    elif danger_cells:
        fallback = other_colors[0]
        for c in danger_cells:
            cell_zone[c] = fallback

    return cell_zone, safe_color, safe_cells


# Probabilité de casse selon le nb de côtés en contact avec la lave
WALL_BREAK_CHANCE = {1: 0.10, 2: 0.25, 3: 0.50, 4: 0.90}


def break_walls_after_lava(maze, fallen_cells, fall_count=0, lp=0):
    """Au retour du sol : un mur adjacent à la lave peut disparaître (1→10%, 2→25%, 3→50%, 4→90%).

    Dès Or ces chances sont /2, dès Légendaire /5.
    """
    del fall_count  # conservé pour compatibilité d'appel
    divisor = max(1, wall_break_divisor(lp))
    broken = []
    for y in range(1, ARENA_H - 1):
        for x in range(1, ARENA_W - 1):
            if maze[y][x] != 1:
                continue
            neigh = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            lava_sides = sum(1 for n in neigh if n in fallen_cells)
            chance = WALL_BREAK_CHANCE.get(lava_sides)
            if chance and random.random() < chance / divisor:
                maze[y][x] = 0
                broken.append((x, y))
    if broken:
        # draw_maze met le labyrinthe en cache : rafraîchir les cases cassées
        try:
            from game.assets import update_maze_cell_display
            for x, y in broken:
                update_maze_cell_display(maze, x, y)
        except Exception:
            try:
                from game.assets import invalidate_maze_layer_cache
                invalidate_maze_layer_cache()
            except Exception:
                pass
    return broken


def _look_ahead_target(maze, x, y, direction, steps=4, blocked=None):
    if not direction or direction == (0, 0):
        return x, y
    cx, cy = x, y
    last = (x, y)
    for _ in range(steps):
        nxt = _move_target(cx, cy, direction[0], direction[1])
        if nxt is None or not _is_walkable(maze, nxt[0], nxt[1], blocked):
            break
        last = nxt
        cx, cy = nxt
    return last


class ArenaFighter:
    def __init__(self, x, y, name, color, is_player=False, is_bot=False, theme=None):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.direction = (0, 0)
        self.next_direction = (0, 0)
        self.name = name
        self.color = color
        self.is_player = is_player
        self.is_bot = is_bot
        self.theme = theme
        self.score = 0
        self.alive = True
        self.mouth_open = True
        self.mouth_angle = 0
        self.invincible_timer = 0

    def set_direction(self, direction):
        self.next_direction = direction

    def can_move(self, direction, maze, blocked=None):
        if not self.alive:
            return False
        return _can_move_from(self.x, self.y, direction, maze, blocked)

    def update(self, maze, blocked=None):
        if not self.alive:
            return
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
        if self.can_move(self.next_direction, maze, blocked):
            self.direction = self.next_direction
        nxt = _move_target(self.x, self.y, self.direction[0], self.direction[1])
        if nxt and self.can_move(self.direction, maze, blocked):
            self.x, self.y = nxt
        if not _is_walkable(maze, self.x, self.y, blocked):
            for nx, ny in _maze_neighbors(maze, self.x, self.y, blocked):
                self.x, self.y = nx, ny
                break
        self.mouth_angle = (self.mouth_angle + 5) % 360
        self.mouth_open = (self.mouth_angle // 30) % 2 == 0

    def _draw_at(self, screen, offset_x, offset_y, cell):
        if not self.alive:
            return
        from game.constants import _hexagon_points as hexagon_points
        from game.entities import draw_character_theme as draw_theme, draw_muncher_body

        cx = offset_x + self.x * cell + cell // 2
        cy = offset_y + self.y * cell + cell // 2
        radius = cell // 2 - 2
        if self.invincible_timer > 0 and (pygame.time.get_ticks() // 100) % 2 == 0:
            return
        direction = self.direction if self.direction != (0, 0) else (1, 0)
        if self.is_player:
            pygame.draw.polygon(screen, (255, 255, 255), hexagon_points(cx, cy, radius + 2), 2)
        draw_muncher_body(
            screen, cx, cy, radius, self.color, direction, self.mouth_open, (0, 0, 0),
        )
        if self.is_player and self.theme and self.theme != "rien":
            draw_theme(screen, cx, cy, radius, self.theme, scale=0.5)

    def draw(self, screen, offset_x, offset_y, cell):
        aw = ARENA_W * cell
        self._draw_at(screen, offset_x, offset_y, cell)
        if self.x <= 1:
            self._draw_at(screen, offset_x + aw, offset_y, cell)
        if self.x >= ARENA_W - 2:
            self._draw_at(screen, offset_x - aw, offset_y, cell)

    def eliminate(self):
        if self.alive:
            play_sfx("arena_ko", min_interval_ms=90)
        self.alive = False
        self.direction = (0, 0)
        self.next_direction = (0, 0)


def _nearest_safe_cell(maze, x, y, safe_cells, blocked=None):
    """Case sûre la plus proche (BFS), sinon Manhattan."""
    if not safe_cells:
        return None
    if (x, y) in safe_cells:
        return (x, y)
    q = deque([(x, y)])
    seen = {(x, y)}
    while q:
        cx, cy = q.popleft()
        for nx, ny in _maze_neighbors(maze, cx, cy, blocked):
            if (nx, ny) in seen:
                continue
            if (nx, ny) in safe_cells:
                return (nx, ny)
            seen.add((nx, ny))
            q.append((nx, ny))
    return min(safe_cells, key=lambda c: _grid_dist(x, y, c[0], c[1]))


def bot_choose_direction(fighter, maze, ghosts, blocked=None, safe_cells=None, zone_phase=None, bot_skill=0.5):
    """Fuir le fantôme ; en phase go/fall, prioriser fortement la zone sûre."""
    skill = max(0.0, min(1.0, float(bot_skill)))
    zone_active = zone_phase in (ZONE_PHASE_GO, ZONE_PHASE_FALL) and bool(safe_cells)
    in_safe = zone_active and (fighter.x, fighter.y) in safe_cells

    # Hors zone pendant l'alerte : courir vers la zone (priorité absolue)
    if zone_active and not in_safe:
        # Très rare erreur (sinon ils meurent hors zone)
        if random.random() > 0.92 + 0.08 * skill:
            d = _random_valid_direction(fighter.x, fighter.y, maze, blocked)
            if d:
                fighter.set_direction(d)
                return
        target = _nearest_safe_cell(maze, fighter.x, fighter.y, safe_cells, blocked)
        if target:
            d = _bfs_next_direction(maze, fighter.x, fighter.y, target[0], target[1], blocked)
            if d:
                fighter.set_direction(d)
                return
        # Fallback : pas qui réduit la distance Manhattan à la zone
        best_d, best_dist = None, 10**9
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if not _can_move_from(fighter.x, fighter.y, d, maze, blocked):
                continue
            nxt = _move_target(fighter.x, fighter.y, d[0], d[1])
            if not nxt:
                continue
            dist = min(_grid_dist(nxt[0], nxt[1], c[0], c[1]) for c in safe_cells)
            if dist < best_dist:
                best_dist = dist
                best_d = d
        if best_d:
            fighter.set_direction(best_d)
            return

    # Hors alerte zone : parfois erreur si skill bas
    if not zone_active and random.random() > 0.35 + 0.65 * skill:
        d = _random_valid_direction(fighter.x, fighter.y, maze, blocked)
        if d:
            fighter.set_direction(d)
            return

    assigned = [g for g in ghosts if getattr(g, "target_fighter", None) is fighter]
    threats = assigned or list(ghosts)
    if not threats:
        # Déjà en zone : rester dedans ; sinon flâner
        if zone_active and in_safe:
            opts = [
                d for d in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if _can_move_from(fighter.x, fighter.y, d, maze, blocked)
                and _move_target(fighter.x, fighter.y, d[0], d[1]) in safe_cells
            ]
            if opts:
                fighter.set_direction(random.choice(opts))
                return
        d = _random_valid_direction(fighter.x, fighter.y, maze, blocked)
        if d:
            fighter.set_direction(d)
        return

    ghost = min(threats, key=lambda g: _grid_dist(g.x, g.y, fighter.x, fighter.y))
    best_dir = None
    best_score = -10**9
    opposite = (-fighter.direction[0], -fighter.direction[1]) if fighter.direction != (0, 0) else None
    look = 2 + int(3 * skill)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if not _can_move_from(fighter.x, fighter.y, d, maze, blocked):
            continue
        nxt = _move_target(fighter.x, fighter.y, d[0], d[1])
        if not nxt:
            continue
        dist = _grid_dist(nxt[0], nxt[1], ghost.x, ghost.y)
        g_ahead = _look_ahead_target(maze, ghost.x, ghost.y, ghost.direction, look, blocked)
        dist_ahead = _grid_dist(nxt[0], nxt[1], g_ahead[0], g_ahead[1])
        score = dist * 3 + dist_ahead * 2
        if opposite is not None and d == opposite:
            score -= 2
        score += sum(1 for _ in _maze_neighbors(maze, nxt[0], nxt[1], blocked))
        if zone_active:
            if nxt in safe_cells:
                # Rester dans la zone > fuir un peu le fantôme
                score += 40 + int(30 * skill)
            else:
                # Ne pas sortir de la zone pendant fall/go
                score -= 80
        if score > best_score:
            best_score = score
            best_dir = d
    if best_dir:
        fighter.set_direction(best_dir)
    else:
        d = _random_valid_direction(fighter.x, fighter.y, maze, blocked)
        if d:
            fighter.set_direction(d)


class ArenaGhost:
    def __init__(self, x, y, color, target_fighter, ambush_steps=3, chase_accuracy=0.75):
        self.x = x
        self.y = y
        self.color = color
        self.target_fighter = target_fighter
        self.ambush_steps = max(1, int(ambush_steps))
        self.chase_accuracy = max(0.2, min(1.0, float(chase_accuracy)))
        self.direction = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        self._stuck = 0
        self._last_pos = None

    def can_move(self, direction, maze, blocked=None):
        return _can_move_from(self.x, self.y, direction, maze, blocked)

    def _chase_target(self, maze, blocked=None):
        t = self.target_fighter
        if t is None or not t.alive:
            return None
        # Parfois mauvais choix si LP bas (chase_accuracy faible)
        if random.random() > self.chase_accuracy:
            return _random_valid_direction(self.x, self.y, maze, blocked)
        direct = _bfs_next_direction(maze, self.x, self.y, t.x, t.y, blocked)
        if self._stuck < 2 and t.direction != (0, 0):
            aim = _look_ahead_target(
                maze, t.x, t.y, t.direction, steps=self.ambush_steps, blocked=blocked,
            )
            ambush = _bfs_next_direction(maze, self.x, self.y, aim[0], aim[1], blocked)
            if ambush:
                return ambush
        return direct

    def update(self, maze, blocked=None):
        prev = (self.x, self.y)
        d = self._chase_target(maze, blocked)
        if d and self.can_move(d, maze, blocked):
            self.direction = d
        elif not self.can_move(self.direction, maze, blocked):
            alt = _random_valid_direction(self.x, self.y, maze, blocked)
            if alt:
                self.direction = alt

        nxt = _move_target(self.x, self.y, self.direction[0], self.direction[1])
        if nxt and self.can_move(self.direction, maze, blocked):
            self.x, self.y = nxt
        else:
            # Déblocage : essayer les 4 directions cardinale (pas de diagonale)
            opts = [
                dd for dd in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if self.can_move(dd, maze, blocked)
            ]
            if opts:
                # Préférer se rapprocher de la cible
                t = self.target_fighter
                if t is not None and t.alive:
                    opts.sort(
                        key=lambda dd: _grid_dist(
                            _move_target(self.x, self.y, dd[0], dd[1])[0],
                            _move_target(self.x, self.y, dd[0], dd[1])[1],
                            t.x, t.y,
                        )
                    )
                self.direction = opts[0]
                nxt = _move_target(self.x, self.y, self.direction[0], self.direction[1])
                if nxt:
                    self.x, self.y = nxt

        if (self.x, self.y) == prev:
            self._stuck += 1
            if self._stuck >= 2:
                alt = _random_valid_direction(self.x, self.y, maze, blocked)
                if alt:
                    self.direction = alt
        else:
            self._stuck = 0
        self._last_pos = (self.x, self.y)

    def _draw_chase_flag(self, screen, cx, cy, r):
        """Petit drapeau centré au sommet de la tête du fantôme."""
        pole_x = cx
        pole_top = cy - r - 12
        pole_bot = cy - r + 1
        pygame.draw.line(screen, (240, 240, 240), (pole_x, pole_bot), (pole_x, pole_top), 2)
        # Drapeau triangulaire jaune (bouge légèrement), ancré au mât central
        wave = math.sin(pygame.time.get_ticks() / 180.0 + self.x * 0.4) * 2
        flag = [
            (pole_x, pole_top),
            (pole_x + 12 + int(wave), pole_top + 5),
            (pole_x, pole_top + 10),
        ]
        pygame.draw.polygon(screen, (255, 220, 40), flag)
        pygame.draw.polygon(screen, (255, 255, 255), flag, 1)

    def _draw_at(self, screen, offset_x, offset_y, cell):
        from game.entities import draw_hunter_body

        cx = offset_x + self.x * cell + cell // 2
        cy = offset_y + self.y * cell + cell // 2
        r = cell // 2 - 2
        walk = None
        if self.direction != (0, 0):
            walk = pygame.time.get_ticks() / 1000.0 * 8.0 + self.x * 0.7 + self.y * 0.3
        draw_hunter_body(screen, cx, cy, r, self.color, walk_phase=walk)
        t = self.target_fighter
        if t is not None and getattr(t, "is_player", False) and getattr(t, "alive", True):
            self._draw_chase_flag(screen, cx, cy, r)

    def draw(self, screen, offset_x, offset_y, cell):
        aw = ARENA_W * cell
        self._draw_at(screen, offset_x, offset_y, cell)
        if self.x <= 1:
            self._draw_at(screen, offset_x + aw, offset_y, cell)
        if self.x >= ARENA_W - 2:
            self._draw_at(screen, offset_x - aw, offset_y, cell)


class ArenaMatch:
    def __init__(self, player_lp, pacman_class=None, wins=0, win_streak=0, character_theme=None):
        del pacman_class
        self.maze = copy_classic_maze()
        self.fighters = [
            ArenaFighter(FIGHTER_SPAWNS[0][0], FIGHTER_SPAWNS[0][1], "Vous", (255, 255, 0), is_player=True, theme=character_theme)
        ]
        for i, name in enumerate(BOT_NAMES_SHORT):
            x, y = FIGHTER_SPAWNS[i + 1]
            self.fighters.append(ArenaFighter(x, y, name, BOT_PAC_COLORS[i], is_bot=True))
        self.player_lp = player_lp
        self.wins = max(0, int(wins or 0))
        self.win_streak = max(0, int(win_streak or 0))
        self.diff = difficulty_from_lp(player_lp, wins=self.wins, win_streak=self.win_streak)
        self.aggression = get_tier_info(player_lp)["aggression"]
        ambush = self.diff["ambush_steps"]
        accuracy = self.diff["chase_accuracy"]
        self.ghosts = []
        for i, fighter in enumerate(self.fighters):
            gx, gy = GHOST_SPAWNS[i % len(GHOST_SPAWNS)]
            self.ghosts.append(ArenaGhost(gx, gy, RED_GHOST, fighter, ambush, accuracy))
        # Fantômes en plus sur le joueur si rang / victoires élevés
        player = self.fighters[0]
        for j in range(self.diff["player_extra_ghosts"]):
            gx, gy = GHOST_SPAWNS[(j + 1) % len(GHOST_SPAWNS)]
            self.ghosts.append(ArenaGhost(gx, gy, (220, 40, 40), player, ambush + 1, min(1.0, accuracy + 0.08)))
        self.timer = MATCH_DURATION_FRAMES
        self.finished = False
        self._ghost_move_accum = 0.0

        # Système de zones
        self.zone_phase = ZONE_PHASE_IDLE
        self.zone_timer = ZONE_IDLE_FRAMES
        self.fall_count = 0
        self.cell_zone = {}
        self.safe_info = None  # (name, rgb)
        self.safe_cells = set()
        self.fallen_cells = set()
        self.fall_anim_start = None  # ticks pygame au début de la chute
        self.fall_anim_cells = []  # (x, y, delay 0-1, drift_x)

    def arena_offset(self, window_width, window_height):
        del window_width, window_height
        return 0, 0

    def _living_fighters(self):
        return [f for f in self.fighters if f.alive]

    def _blocked(self):
        # Pas de mur invisible : la lave est accessible (mais mortelle)
        return None

    def _player_at_least_mythique_2(self):
        return _level_index_for_lp(self.player_lp) >= MYTHIQUE_2_LEVEL

    def _clone_ghost_on_player(self, ghost, player):
        """Duplique un fantôme : l'original + le clone suivent le joueur."""
        ghost.target_fighter = player
        clone = ArenaGhost(
            ghost.x,
            ghost.y,
            ghost.color,
            player,
            ghost.ambush_steps,
            ghost.chase_accuracy,
        )
        clone.direction = ghost.direction
        self.ghosts.append(clone)

    def _reassign_orphaned_ghosts(self):
        """À la mort d'un joueur : son fantôme est réassigné (plafonné pour rester jouable)."""
        player = next((f for f in self.fighters if f.is_player), None)
        living_opps = [f for f in self.fighters if f.alive and not f.is_player]
        high = self._player_at_least_mythique_2()
        max_player_ghosts = 3
        player_ghosts = sum(1 for g in self.ghosts if g.target_fighter is player)
        p_us = 0.35 if high else 0.15
        p_opp = 0.25 if high else 0.20

        orphans = [
            g for g in self.ghosts
            if g.target_fighter is None or not g.target_fighter.alive
        ]
        to_remove = []
        for ghost in orphans:
            weights = []
            if player is not None and player.alive and player_ghosts < max_player_ghosts:
                weights.append((p_us, "player", player))
            for opp in living_opps:
                weights.append((p_opp, "opp", opp))
            assigned = sum(w for w, _, _ in weights)
            remain = max(0.0, 1.0 - assigned)
            if remain > 0:
                weights.append((remain, "disappear", None))
            if not weights:
                to_remove.append(ghost)
                continue
            total = sum(w for w, _, _ in weights)
            roll = random.random() * total
            acc = 0.0
            chosen = weights[-1]
            for item in weights:
                acc += item[0]
                if roll <= acc:
                    chosen = item
                    break
            kind, target = chosen[1], chosen[2]
            if kind == "disappear":
                to_remove.append(ghost)
            else:
                ghost.target_fighter = target
                if kind == "player":
                    player_ghosts += 1
        for ghost in to_remove:
            if ghost in self.ghosts:
                self.ghosts.remove(ghost)

    def _start_zone_round(self):
        n = zone_count_for_round(self.fall_count)
        ratio = zone_safe_ratio(self.fall_count)
        self.cell_zone, self.safe_info, self.safe_cells = generate_color_zones(
            self.maze, n, safe_ratio=ratio,
        )
        self.fallen_cells = set()
        go_f, _fall_f = zone_timings(self.fall_count, self.diff["zone_speed"])
        self.zone_phase = ZONE_PHASE_GO
        self.zone_timer = go_f
        play_sfx("lava_warning", min_interval_ms=200)

    def _begin_fall(self):
        # Tout sauf les cases de la bonne couleur tombe
        play_sfx("lava_fall", min_interval_ms=200)
        walkable = set(_walkable_cells(self.maze))
        self.fallen_cells = walkable - self.safe_cells
        _, fall_f = zone_timings(self.fall_count, self.diff["zone_speed"])
        self.zone_phase = ZONE_PHASE_FALL
        self.zone_timer = fall_f
        # Préparer l'animation de chute (cascade + dérive)
        self.fall_anim_start = pygame.time.get_ticks()
        self.fall_anim_cells = []
        for x, y in self.fallen_cells:
            self.fall_anim_cells.append((
                x, y,
                random.random() * 0.4,
                random.uniform(-10, 10),
            ))
        # Mort instantanée si déjà dans la lave (pas de mur : on peut y accéder)
        for f in self.fighters:
            if f.alive and (f.x, f.y) in self.fallen_cells and f.invincible_timer <= 0:
                f.eliminate()

    def _tick_zones(self):
        self.zone_timer -= 1
        if self.zone_timer > 0:
            return
        if self.zone_phase == ZONE_PHASE_IDLE:
            self._start_zone_round()
        elif self.zone_phase == ZONE_PHASE_GO:
            self._begin_fall()
        elif self.zone_phase == ZONE_PHASE_FALL:
            # Le sol revient : la lave peut emporter des murs
            break_walls_after_lava(self.maze, self.fallen_cells, self.fall_count, self.player_lp)
            self.fall_count += 1
            self.fallen_cells = set()
            self.fall_anim_start = None
            self.fall_anim_cells = []
            self.zone_phase = ZONE_PHASE_RESTORE
            self.zone_timer = ZONE_RESTORE_FRAMES
            self.cell_zone = {}
            self.safe_info = None
            self.safe_cells = set()
        elif self.zone_phase == ZONE_PHASE_RESTORE:
            self.zone_phase = ZONE_PHASE_IDLE
            self.zone_timer = ZONE_IDLE_FRAMES

    def _check_collisions(self, old_fighter_pos=None, ghost_paths=None):
        # Uniquement le fantôme assigné tue sa cible (pas les autres rouges)
        for ghost in self.ghosts:
            f = ghost.target_fighter
            if f is None or not f.alive or f.invincible_timer > 0:
                continue
            f_pos = (f.x, f.y)
            hit = f.x == ghost.x and f.y == ghost.y
            if not hit and ghost_paths is not None:
                path = ghost_paths.get(id(ghost), ())
                old_f = old_fighter_pos.get(id(f)) if old_fighter_pos else None
                for i in range(len(path) - 1):
                    g_prev, g_next = path[i], path[i + 1]
                    if g_next == f_pos or (old_f is not None and g_prev == f_pos and g_next == old_f):
                        hit = True
                        break
            if hit:
                f.eliminate()
        # Lave : accessible (pas de collision mur) mais mort instantanée
        if self.zone_phase == ZONE_PHASE_FALL:
            for f in self.fighters:
                if f.alive and (f.x, f.y) in self.fallen_cells and f.invincible_timer <= 0:
                    f.eliminate()

    def tick(self):
        if self.finished:
            return True
        self.timer -= 1
        self._tick_zones()
        blocked = self._blocked()

        old_fighter_pos = {id(f): (f.x, f.y) for f in self.fighters}
        ghost_paths = {id(g): [(g.x, g.y)] for g in self.ghosts}

        # Fantômes : plus vite avec les LP du joueur
        self._ghost_move_accum += self.diff["ghost_speed"]
        ghost_steps = int(self._ghost_move_accum)
        self._ghost_move_accum -= ghost_steps
        for _ in range(ghost_steps):
            for g in self.ghosts:
                g.update(self.maze, blocked)
                ghost_paths[id(g)].append((g.x, g.y))

        for f in self.fighters:
            if f.is_bot and f.alive:
                bot_choose_direction(
                    f, self.maze, self.ghosts, blocked,
                    safe_cells=self.safe_cells, zone_phase=self.zone_phase,
                    bot_skill=self.diff["bot_skill"],
                )
            if f.alive:
                f.update(self.maze, blocked)
                f.score += SURVIVAL_POINTS_PER_FRAME

        self._check_collisions(old_fighter_pos=old_fighter_pos, ghost_paths=ghost_paths)
        self._reassign_orphaned_ghosts()

        living = self._living_fighters()
        player = next((f for f in self.fighters if f.is_player), None)
        if player is not None and not player.alive:
            self.finished = True
        elif self.timer <= 0:
            self.finished = True
        elif len(living) <= 1 and self.timer < MATCH_DURATION_FRAMES - 30:
            self.finished = True
        return self.finished

    def get_rankings(self):
        ranked = sorted(self.fighters, key=lambda f: (-int(f.alive), -f.score, f.name))
        return [
            {
                "rank": i + 1,
                "name": f.name,
                "score": f.score,
                "alive": f.alive,
                "is_player": f.is_player,
                "color": f.color,
            }
            for i, f in enumerate(ranked)
        ]


def compute_arena_lp_delta(old_lp, placement_index, survival_frames):
    """
    LP selon la place et le temps de survie.
    1er et 2e gagnent des LP. 3e et 4e en perdent : la survie réduit la perte, elle ne l'annule pas.
    """
    place_bases = [70, 35, -24, -40]
    idx = max(0, min(placement_index, len(place_bases) - 1))
    place_base = place_bases[idx]
    survival_sec = max(0.0, survival_frames / float(ARENA_FPS))
    max_sec = MATCH_DURATION_FRAMES / float(ARENA_FPS)
    time_ratio = min(1.0, survival_sec / max_sec) if max_sec else 0.0

    if place_base >= 0:
        time_scale = 0.35 + 0.75 * time_ratio
        lp_scale = max(0.45, 1.0 - old_lp / 3200.0)
        delta = place_base * time_scale * lp_scale + survival_sec
    else:
        time_scale = 1.0 - 0.5 * time_ratio
        lp_scale = min(1.35, 1.0 + max(0, old_lp) / 4000.0)
        delta = min(-1, place_base * time_scale * lp_scale)
    return int(round(delta))


def apply_arena_placement(stats, placement_index, survival_frames=0, total=4):
    del total
    stats = normalize_ranked_stats(stats)
    old_lp = stats["lp"]
    old_label = get_tier_info(old_lp)["label"]
    idx = min(placement_index, 3)
    lp_delta = compute_arena_lp_delta(old_lp, idx, survival_frames)
    if lp_delta < 0:
        new_lp = clamp_lp_loss(old_lp, old_lp + lp_delta)
        lp_delta = new_lp - old_lp
        stats["lp"] = new_lp
    else:
        stats["lp"] = max(0, old_lp + lp_delta)
    if placement_index == 0:
        stats["wins"] += 1
        stats["win_streak"] += 1
        stats["best_streak"] = max(stats["best_streak"], stats["win_streak"])
    else:
        stats["losses"] += 1
        stats["win_streak"] = 0
    new_label = get_tier_info(stats["lp"])["label"]
    return {
        "stats": stats,
        "won": placement_index == 0,
        "placement": placement_index + 1,
        "lp_change": lp_delta,
        "old_lp": old_lp,
        "new_lp": stats["lp"],
        "old_tier": old_label,
        "new_tier": new_label,
        "tier_color": get_tier_info(stats["lp"])["color"],
        "promoted": stats["lp"] > old_lp and new_label != old_label,
        "demoted": stats["lp"] < old_lp and new_label != old_label,
        "pacoins_reward": PLACEMENT_PACOINS[idx],
        "crowns_reward": PLACEMENT_CROWNS[idx],
        "is_arena": True,
    }


def build_result_from_match(match, stats):
    rankings = match.get_rankings()
    player_row = next(r for r in rankings if r["is_player"])
    player_place = player_row["rank"] - 1
    result = apply_arena_placement(stats, player_place, survival_frames=player_row["score"])
    result["player_score"] = player_row["score"]
    result["player_alive"] = player_row["alive"]
    result["time_up"] = match.timer <= 0
    return result


def _ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _draw_lava_pit(overlay, base_x, base_y, cell, t, intensity=1.0):
    """Case transformée en lave bouillonnante."""
    pulse = 0.5 + 0.5 * math.sin(t * 6.0 + base_x * 0.08 + base_y * 0.11)
    deep = (120, 20, 0, int(210 * intensity))
    mid = (220, 70, 10, int(200 * intensity))
    hot = (255, 170, 40, int((160 + 60 * pulse) * intensity))
    pygame.draw.rect(overlay, deep, (base_x, base_y, cell, cell))
    inset = max(2, cell // 6)
    pygame.draw.rect(overlay, mid, (base_x + inset, base_y + inset, cell - inset * 2, cell - inset * 2))
    # Bulles / remous
    for i in range(3):
        bx = base_x + 4 + int((i * 9 + t * (20 + i * 7) + base_x) % max(1, cell - 10))
        by = base_y + 4 + int((i * 7 + t * (14 + i * 5) + base_y) % max(1, cell - 10))
        br = 2 + (i % 2)
        pygame.draw.circle(overlay, hot, (bx, by), br)
    # Bordure magma
    pygame.draw.rect(overlay, (255, 100, 20, int(140 * intensity)), (base_x, base_y, cell, cell), 2)


def _draw_zones(screen, match, cell):
    if match.zone_phase not in (ZONE_PHASE_GO, ZONE_PHASE_FALL):
        return
    w, h = ARENA_W * cell, ARENA_H * cell
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    now = pygame.time.get_ticks()
    t = now / 1000.0
    anim_start = match.fall_anim_start
    falling = match.zone_phase == ZONE_PHASE_FALL

    # Toute la carte est teintée ; la couleur annoncée reste plus lisible
    safe_name = match.safe_info[0] if match.safe_info else None
    pulse = 0.55 + 0.45 * math.sin(t * 5.0)
    for (x, y), (name, rgb) in match.cell_zone.items():
        if falling and (x, y) in match.fallen_cells:
            continue
        is_safe = name == safe_name
        if is_safe:
            a = int(150 + 55 * pulse)
            fill = (min(255, rgb[0] + 40), min(255, rgb[1] + 40), min(255, rgb[2] + 40), a)
            pygame.draw.rect(overlay, fill, (x * cell, y * cell, cell, cell))
            border = (min(255, rgb[0] + 80), min(255, rgb[1] + 80), min(255, rgb[2] + 80), 220)
            pygame.draw.rect(overlay, border, (x * cell, y * cell, cell, cell), 3)
        else:
            fill = (rgb[0], rgb[1], rgb[2], 120)
            pygame.draw.rect(overlay, fill, (x * cell, y * cell, cell, cell))

    # Animation : les mauvaises cases fondent en lave
    if falling and match.fall_anim_cells:
        if anim_start is not None:
            flash_t = (now - anim_start) / 200.0
            if flash_t < 1.0:
                flash_a = int(110 * (1.0 - flash_t))
                overlay.fill((255, 80, 20, flash_a))

        for x, y, delay, drift in match.fall_anim_cells:
            rgb = match.cell_zone.get((x, y), ("", (80, 80, 100)))[1]
            base_x = x * cell
            base_y = y * cell
            if anim_start is None:
                _draw_lava_pit(overlay, base_x, base_y, cell, t)
                continue
            raw = (now - anim_start) / float(FALL_ANIM_MS) - delay
            if raw < 0:
                # Sol qui chauffe / fissure avant de fondre
                heat = min(1.0, (-raw) / max(0.05, delay + 0.08))
                shake = int(2 + 3 * heat)
                ox = random.randint(-shake, shake)
                oy = random.randint(-shake, shake)
                blend = (
                    int(rgb[0] * (1 - heat) + 255 * heat),
                    int(rgb[1] * (1 - heat) + 90 * heat),
                    int(rgb[2] * (1 - heat) + 20 * heat),
                    110,
                )
                pygame.draw.rect(overlay, blend, (base_x + ox, base_y + oy, cell, cell))
                crack = (255, int(120 + 100 * heat), 40, int(100 + 100 * heat))
                pygame.draw.line(
                    overlay, crack,
                    (base_x + 3, base_y + cell // 3),
                    (base_x + cell - 3, base_y + 2 * cell // 3), 2,
                )
                pygame.draw.line(
                    overlay, crack,
                    (base_x + cell // 4, base_y + 2),
                    (base_x + 3 * cell // 4, base_y + cell - 2), 1,
                )
                continue
            if raw >= 1.0:
                _draw_lava_pit(overlay, base_x, base_y, cell, t)
                continue
            # Fonte : la case s'effondre dans un puits de lave
            p = _ease_out_cubic(raw)
            fall_y = int(p * p * (cell * 3 + 24))
            fall_x = int(drift * p * 0.5)
            # Lave qui remplit la case
            _draw_lava_pit(overlay, base_x, base_y, cell, t, intensity=min(1.0, p * 1.3))
            # Morceau de sol qui tombe / fond
            alpha = max(0, int(210 * (1.0 - p)))
            scale = max(0.3, 1.0 - 0.6 * p)
            sw = max(4, int(cell * scale))
            sh = max(4, int(cell * scale))
            screen_x = base_x + (cell - sw) // 2 + fall_x
            screen_y = base_y + fall_y
            if alpha > 0 and -cell < screen_y < h + cell:
                melt = (
                    int(rgb[0] * (1 - p) + 255 * p),
                    int(rgb[1] * (1 - p) + 100 * p),
                    int(rgb[2] * (1 - p) + 30 * p),
                    alpha,
                )
                pygame.draw.rect(overlay, melt, (screen_x, screen_y, sw, sh))
                pygame.draw.rect(overlay, (255, 200, 80, max(0, alpha // 2)), (screen_x, screen_y, sw, sh), 1)
                # Étincelles / gouttes de lave
                for i in range(2):
                    px = base_x + cell // 2 + int(drift * 0.3) + (i * 7 - 3)
                    py = screen_y + sh // 2 + int(p * 10) + i * 4
                    pa = max(0, int(180 * (1.0 - p)))
                    if pa > 0:
                        pygame.draw.circle(overlay, (255, 160 + i * 30, 40, pa), (px, py), 2 + i)

    screen.blit(overlay, (0, 0))


def draw_arena_game(screen, match, window_width, window_height, colors):
    from game.entities import draw_maze

    screen.fill(colors["BLACK"])
    draw_maze(screen, match.maze)
    cell = ARENA_CELL
    _draw_zones(screen, match, cell)

    for g in match.ghosts:
        g.draw(screen, 0, 0, cell)
    for f in match.fighters:
        f.draw(screen, 0, 0, cell)

    font = pygame.font.Font(None, 28)
    font_sm = pygame.font.Font(None, 22)
    font_zone = pygame.font.Font(None, 42)

    secs = max(0, match.timer // ARENA_FPS)
    timer_surf = font.render(f"Temps : {secs}s", True, colors["YELLOW"])
    screen.blit(timer_surf, (10, 12))

    # Mot zone + compte à rebours
    if match.zone_phase == ZONE_PHASE_GO and match.safe_info:
        name, rgb = match.safe_info
        label = font_zone.render(f"ZONE {name}", True, rgb)
        screen.blit(label, label.get_rect(center=(window_width // 2, 22)))
        cd = max(1, (match.zone_timer + ARENA_FPS - 1) // ARENA_FPS)
        cd_s = font.render(f"{cd}", True, colors["WHITE"])
        screen.blit(cd_s, cd_s.get_rect(center=(window_width // 2, 52)))
    elif match.zone_phase == ZONE_PHASE_FALL and match.safe_info:
        name, rgb = match.safe_info
        label = font_zone.render(f"RESTE EN ZONE {name}", True, rgb)
        screen.blit(label, label.get_rect(center=(window_width // 2, 22)))
        cd = max(1, (match.zone_timer + ARENA_FPS - 1) // ARENA_FPS)
        cd_s = font.render(f"{cd}", True, (255, 80, 80))
        screen.blit(cd_s, cd_s.get_rect(center=(window_width // 2, 52)))
    else:
        tier = get_tier_info(match.player_lp)
        tier_surf = font_sm.render(f"Arène - {tier['label']}", True, tier["color"])
        screen.blit(tier_surf, (window_width // 2 - tier_surf.get_width() // 2, 12))

    y_hud = window_height - 58
    for i, f in enumerate(match.fighters):
        surv_s = f.score // ARENA_FPS
        if not f.alive:
            col = (120, 120, 120)
            txt = f"{f.name}: KO ({surv_s}s)"
        else:
            col = f.color
            txt = f"{f.name}: {surv_s}s"
        s = font_sm.render(txt, True, col)
        screen.blit(s, (10 + (i % 2) * (window_width // 2 - 10), y_hud + (i // 2) * 22))

    retour = pygame.Rect(window_width - 110, 10, 100, 40)
    pygame.draw.rect(screen, colors["RED"], retour)
    pygame.draw.rect(screen, colors["WHITE"], retour, 2)
    rt = font.render("RETOUR", True, colors["WHITE"])
    screen.blit(rt, rt.get_rect(center=retour.center))
    return retour


def draw_arena_result(screen, result, window_width, window_height, colors):
    from game.backgrounds import _draw_page_background
    _draw_page_background(screen, "ranked")
    font_title = pygame.font.Font(None, 64)
    font = pygame.font.Font(None, 36)
    font_sm = pygame.font.Font(None, 28)

    place = result.get("placement", 4)
    place_label = ["1er", "2e", "3e", "4e"][place - 1] if 1 <= place <= 4 else f"{place}e"
    title = font_title.render(place_label, True, colors["YELLOW"])
    screen.blit(title, title.get_rect(center=(window_width // 2, 120)))

    surv_s = int(result.get("player_score", 0)) // ARENA_FPS
    score_line = font.render(f"Survie : {surv_s}s", True, colors["WHITE"])
    screen.blit(score_line, score_line.get_rect(center=(window_width // 2, 180)))

    sign = "+" if result.get("lp_change", 0) >= 0 else ""
    lp_line = font_sm.render(
        f"{sign}{result.get('lp_change', 0)} LP",
        True, result.get("tier_color", colors["WHITE"]),
    )
    screen.blit(lp_line, lp_line.get_rect(center=(window_width // 2, 230)))
    tier_line = font_sm.render(str(result.get("new_tier", "")), True, result.get("tier_color", colors["WHITE"]))
    screen.blit(tier_line, tier_line.get_rect(center=(window_width // 2, 265)))
    if result.get("demoted"):
        dem = font_sm.render("Rétrogradation", True, (255, 140, 0))
        screen.blit(dem, dem.get_rect(center=(window_width // 2, 300)))
    elif result.get("promoted"):
        promo = font_sm.render("Promotion", True, colors["YELLOW"])
        screen.blit(promo, promo.get_rect(center=(window_width // 2, 300)))

    btn = pygame.Rect(window_width // 2 - 100, window_height - 70, 200, 48)
    pygame.draw.rect(screen, (70, 70, 140), btn)
    pygame.draw.rect(screen, colors["WHITE"], btn, 2)
    ct = font_sm.render("CONTINUER", True, colors["WHITE"])
    screen.blit(ct, ct.get_rect(center=btn.center))
    return {"continue": btn}
