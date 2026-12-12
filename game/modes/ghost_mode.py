"""Mode Fantôme : le joueur est le fantôme, l'IA est le Muncher.

Les gadgets, pouvoirs et objets suivent les règles du jeu classique.
L'IA a son propre équipement, qui dépend de la difficulté et du niveau.
"""
import math
import random
from collections import deque

import pygame

from game.sfx import play_ghost_eat_sfx, play_pellet_sfx, play_sfx


DIFF_LIVES = {"facile": 5, "moyen": 2, "difficile": 1, "hardcore": 1}
FLEE_RADIUS = {"facile": 3, "moyen": 5, "difficile": 6, "hardcore": 7}
AI_LADDER = ["feu", "tp", "piège", "tir", "bombe téléguidée", "explosion", "mort"]
AI_START = {"facile": 0, "moyen": 1, "difficile": 2, "hardcore": 3}
AI_CAP = {"facile": 2, "moyen": 3, "difficile": 5, "hardcore": 6}
AI_POWER = {
    "facile": "longue vue",
    "moyen": "glace",
    "difficile": "double longue vue",
    "hardcore": "puenteur",
}
AI_OBJECTS = {
    "facile": [],
    "moyen": ["flamme"],
    "difficile": ["givre", "flamme"],
    "hardcore": ["flamme", "givre"],
}
AI_CAPS = {
    "facile": [],
    "moyen": [],
    "difficile": ["lunette", "piquant"],
    "hardcore": ["pacgum", "piquant"],
}
SKIN_SAVE = {
    "skin bleu": 1.0,
    "skin orange": 0.85,
    "skin rose": 0.75,
    "skin rouge": 0.5,
}


def _pm():
    import pacman
    return pacman


def _neighbors(maze, x, y):
    return list(_pm()._open_neighbors(maze, x, y))


def _distances(maze, origin):
    dist = {origin: 0}
    queue = deque([origin])
    while queue:
        cell = queue.popleft()
        base = dist[cell]
        for nxt in _neighbors(maze, cell[0], cell[1]):
            if nxt not in dist:
                dist[nxt] = base + 1
                queue.append(nxt)
    return dist


def _first_step(maze, start, target, dist=None):
    if start == target:
        return None
    if dist is None:
        dist = _distances(maze, target)
    if start not in dist:
        return None
    best = None
    best_d = dist[start]
    for nxt in _neighbors(maze, start[0], start[1]):
        d = dist.get(nxt, 10**9)
        if d < best_d:
            best_d = d
            best = nxt
    return best


def _open_near(maze, x, y):
    p = _pm()
    if 0 <= y < p.GRID_HEIGHT and 0 <= x < p.GRID_WIDTH and maze[y][x] != 1:
        return x, y
    for radius in range(1, max(p.GRID_WIDTH, p.GRID_HEIGHT)):
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if 0 <= ny < p.GRID_HEIGHT and 0 <= nx < p.GRID_WIDTH and maze[ny][nx] != 1:
                    return nx, ny
    return x, y


def _can_step(actor, maze, direction):
    if direction == (0, 0):
        return False
    p = _pm()
    nx = actor.x + direction[0]
    ny = actor.y + direction[1]
    if nx < 0:
        nx = p.GRID_WIDTH - 1
    elif nx >= p.GRID_WIDTH:
        nx = 0
    if ny < 0 or ny >= p.GRID_HEIGHT:
        return False
    return maze[ny][nx] != 1


def _step(actor, maze, direction):
    p = _pm()
    if not _can_step(actor, maze, direction):
        return False
    actor.direction = direction
    actor.x += direction[0]
    actor.y += direction[1]
    if actor.x < 0:
        actor.x = p.GRID_WIDTH - 1
    elif actor.x >= p.GRID_WIDTH:
        actor.x = 0
    if actor.y < 0:
        actor.y = 0
    elif actor.y >= p.GRID_HEIGHT:
        actor.y = p.GRID_HEIGHT - 1
    return True


def _dir_between(origin, dest):
    if dest is None:
        return None
    dx = dest[0] - origin[0]
    dy = dest[1] - origin[1]
    if abs(dx) > 1:
        dx = -1 if dx > 0 else 1
    if abs(dy) > 1:
        dy = -1 if dy > 0 else 1
    if dx and dy:
        dy = 0
    if (dx, dy) == (0, 0):
        return None
    return (dx, dy)


class GhostHunt:
    """Une partie : le fantôme chasse le Muncher, et l'IA joue avec un vrai sac."""

    GRACE_FRAMES = 12

    def __init__(self, game_character=None, accessories=None, theme=None, inventaire=None, capacite=None, difficulty="moyen"):
        self.level = 1
        self.score = 0
        self.crowns = 0
        self.catches = 0
        self.difficulty = difficulty if difficulty in DIFF_LIVES else "moyen"
        self.over = False
        self.over_text = ""
        self.grace = 0
        self.tick_i = 0
        self.next_dir = (0, 0)
        self.hint = 50
        self.retour = None
        self.rejouer = None
        self.game_character = game_character
        self.accessories = accessories or {}
        self.theme = theme
        self.inventaire = inventaire or {}
        self.capacite = list(capacite or [])
        self.lives = DIFF_LIVES[self.difficulty] + _pm().calculate_armor_lives_bonus(self.inventaire)
        gadget = _pm().get_equipped_gadget(self.inventaire)
        if isinstance(gadget, dict):
            self.gadget = gadget.get("type")
        else:
            self.gadget = gadget
        self.gadget_cd = 0
        self.gadget_cd_max = 1
        self.gadget_uses = 0
        self.ai_cd = 140
        self.ai_cd_max = 1
        self.ai_gadget = None
        self.ai_power = None
        self.ai_objets = []
        self.ai_cap = []
        self.ai_inv = {}
        self.stun = 0
        self.player_lock = 0
        self.shield = 0
        self.player_flee = 0
        self.muncher_flee = 0
        self.indigestion = 0
        self.notice = ""
        self.notice_t = 0
        self.fire = {}
        self.ice = {}
        self.traps = {}
        self.walls = []
        self.shots = []
        self.pending_strikes = []
        self.bombe = None
        self.portal1 = None
        self.portal2 = None
        self.portal_n = 0
        self.trail = {"player": None, "ai": None}
        self.decoy = None
        self.orbe_fx = []
        self._ice_n = {"player": 0, "muncher": 0}
        self._halt = False
        self._load_maze()

    def _has(self, kind):
        if kind in self.capacite:
            return True
        p = _pm()
        if p.has_objet_equipped(self.inventaire, kind):
            return True
        pouvoir = self.inventaire.get("pouvoir") or {}
        return isinstance(pouvoir, dict) and pouvoir.get("type") == kind

    def _ai_has(self, kind):
        if self.ai_power == kind:
            return True
        if kind in self.ai_objets:
            return True
        return kind in self.ai_cap

    def _bag(self, owner):
        if owner == "player":
            return self.inventaire, self.capacite
        return self.ai_inv, self.ai_cap

    def _sync_ai(self):
        diff = self.difficulty
        idx = AI_START[diff] + (self.level - 1) // 2
        idx = min(AI_CAP[diff], idx, len(AI_LADDER) - 1)
        self.ai_gadget = AI_LADDER[idx]
        self.ai_power = AI_POWER[diff]
        self.ai_objets = list(AI_OBJECTS[diff])
        self.ai_cap = list(AI_CAPS[diff])
        self.ai_inv = {
            "pouvoir": {"type": self.ai_power, "name": self.ai_power},
            "gadget": {"type": self.ai_gadget, "name": self.ai_gadget},
        }
        for i, obj in enumerate(self.ai_objets):
            self.ai_inv[f"objet{i}"] = {"type": obj, "name": obj}

    def _notice(self, text):
        self.notice = text
        self.notice_t = 25

    def _load_maze(self):
        p = _pm()
        src = p.MAZES[(self.level - 1) % len(p.MAZES)]
        self.maze = [row[:] for row in src]
        gx, gy = _open_near(self.maze, 10, 9)
        mx, my = _open_near(self.maze, 10, 15)
        if (gx, gy) == (mx, my):
            mx, my = _open_near(self.maze, 1, 1)
        self.player = p.Ghost(gx, gy, p.RED)
        self.player.direction = (0, 0)
        self.player.vulnerable = False
        self.muncher = p.Pacman(mx, my)
        self.muncher.direction = (0, -1)
        self.grace = self.GRACE_FRAMES
        self.next_dir = (0, 0)
        self.fire = {}
        self.ice = {}
        self.traps = {}
        self.walls = []
        self.shots = []
        self.pending_strikes = []
        self.bombe = None
        self.portal1 = None
        self.portal2 = None
        self.portal_n = 0
        self.trail = {"player": None, "ai": None}
        self.decoy = None
        self.indigestion = 0
        self.stun = 0
        self.player_lock = 0
        self.player_flee = 0
        self.muncher_flee = 0
        self.shield = 0
        self.orbe_fx = []
        self._sync_ai()
        p.invalidate_maze_layer_cache()

    def _respawn_muncher(self):
        mx, my = _open_near(self.maze, 10, 15)
        if (mx, my) == (self.player.x, self.player.y):
            mx, my = _open_near(self.maze, 1, 1)
        self.muncher.x, self.muncher.y = mx, my
        self.grace = self.GRACE_FRAMES

    def _respawn_positions(self):
        """Même labyrinthe : seuls les deux personnages reviennent au départ."""
        gx, gy = _open_near(self.maze, 10, 9)
        mx, my = _open_near(self.maze, 10, 15)
        if (gx, gy) == (mx, my):
            mx, my = _open_near(self.maze, 1, 1)
        self.player.x, self.player.y = gx, gy
        self.player.direction = (0, 0)
        self.player.vulnerable = False
        self.next_dir = (0, 0)
        self.muncher.x, self.muncher.y = mx, my
        self.muncher.direction = (0, -1)
        self.shield = 0
        self.player_lock = 0
        self.player_flee = 0
        self.stun = 0
        self.shots = []
        self.pending_strikes = []
        self.bombe = None
        self.grace = self.GRACE_FRAMES

    def _lose_life(self, text):
        self._halt = True
        self.shots.clear()
        self.pending_strikes.clear()
        self.lives -= 1
        play_sfx("arena_ko", min_interval_ms=150)
        if self.lives <= 0:
            self.over = True
            self.over_text = text
            self.bombe = None
            return
        self._respawn_positions()
        self.gadget_cd = 0
        self.gadget_cd_max = 1
        self.ai_cd = max(self.ai_cd, 80)

    def _on_level_up(self):
        self.level += 1
        play_sfx("level_up")
        p = _pm()
        jetons, crowns = p.apply_coffre_level_rewards(self.inventaire, 0, 0)
        self.score += jetons
        self.crowns += crowns
        if jetons or crowns:
            self._notice(f"COFFRE +{jetons}")
        self._load_maze()

    def queue(self, move):
        if self.over or not move:
            return
        if self.bombe and self.bombe["owner"] == "player":
            self._nudge_bomb(move)
            return
        self.next_dir = move

    def _nudge_bomb(self, move):
        p = _pm()
        x = self.bombe["x"] + move[0]
        y = self.bombe["y"] + move[1]
        if x < 0:
            x = p.GRID_WIDTH - 1
        elif x >= p.GRID_WIDTH:
            x = 0
        if y < 0 or y >= p.GRID_HEIGHT:
            return
        if self.maze[y][x] != 1:
            self.bombe["x"], self.bombe["y"] = x, y

    def _manhattan(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _muncher_should_move(self):
        if self.difficulty == "facile":
            return self.tick_i % 2 == 0
        if self.difficulty == "moyen":
            return self.tick_i % 5 not in (0, 2)
        if self.difficulty == "difficile":
            return self.tick_i % 4 != 0
        return self.tick_i % 5 != 0

    def _away_step(self, actor, threat):
        pos = (actor.x, actor.y)
        danger = _distances(self.maze, threat)
        best = None
        best_d = danger.get(pos, 0)
        for nxt in _neighbors(self.maze, pos[0], pos[1]):
            d = danger.get(nxt, 0)
            if d > best_d:
                best_d = d
                best = nxt
        return best

    def _choose_muncher_step(self, hunter):
        pos = (self.muncher.x, self.muncher.y)
        if self.muncher_flee > 0 or self._manhattan(pos, hunter) <= FLEE_RADIUS[self.difficulty]:
            return self._away_step(self.muncher, hunter)
        if self._has("puenteur") and self._manhattan(pos, hunter) <= 5 and random.random() < 0.45:
            options = _neighbors(self.maze, pos[0], pos[1])
            return random.choice(options) if options else None
        target = self._nearest_food(pos)
        if target is None:
            return None
        return _first_step(self.maze, pos, target)

    def _nearest_food(self, start):
        best = None
        best_d = 10**9
        dist = _distances(self.maze, start)
        p = _pm()
        for y in range(p.GRID_HEIGHT):
            row = self.maze[y]
            for x in range(p.GRID_WIDTH):
                if row[x] not in (2, 3):
                    continue
                d = dist.get((x, y), 10**9)
                if row[x] == 3:
                    d -= 4
                if d < best_d:
                    best_d = d
                    best = (x, y)
        return best

    def _slowed(self, who):
        actor = self.player if who == "player" else self.muncher
        info = self.ice.get((actor.x, actor.y))
        if not info or info[1] == who:
            self._ice_n[who] = 0
            return False
        owner = info[1]
        if owner == "player":
            hard = self._has("glace") and self._has("givre")
        else:
            hard = self._ai_has("glace") and self._ai_has("givre")
        thresh = 5 if hard else 3
        self._ice_n[who] += 1
        if self._ice_n[who] >= thresh:
            self._ice_n[who] = 0
            return False
        return True

    def _move_player(self):
        """La touche choisie gagne toujours. Le feu ralentit, il ne vole pas la direction."""
        if self.player_lock > 0 or self._slowed("player"):
            return
        if self.player_flee > 0 and self.tick_i % 3 != 0:
            return
        direction = self.next_dir
        if not _can_step(self.player, self.maze, direction):
            direction = self.player.direction
        _step(self.player, self.maze, direction)

    def _move_muncher(self):
        if self.stun > 0 or not self._muncher_should_move() or self._slowed("muncher"):
            return
        step = self._choose_muncher_step((self.player.x, self.player.y))
        direction = _dir_between((self.muncher.x, self.muncher.y), step)
        if direction:
            _step(self.muncher, self.maze, direction)

    def _wrap(self, x, y):
        p = _pm()
        if x < 0:
            x = p.GRID_WIDTH - 1
        elif x >= p.GRID_WIDTH:
            x = 0
        if y < 0:
            y = p.GRID_HEIGHT - 1
        elif y >= p.GRID_HEIGHT:
            y = 0
        return x, y

    def _eat_cell(self, x, y):
        p = _pm()
        if not (0 <= y < p.GRID_HEIGHT and 0 <= x < p.GRID_WIDTH):
            return
        cell = self.maze[y][x]
        if cell not in (2, 3):
            return
        self.maze[y][x] = 0
        p.update_maze_cell_display(self.maze, x, y, False)
        if cell == 3:
            play_sfx("orbe_blast", min_interval_ms=100)
            self._blast(x, y, hit_player=True, hit_muncher=False)
        else:
            play_pellet_sfx()

    def _eat(self):
        self._eat_cell(self.muncher.x, self.muncher.y)
        if self._halt or self.over:
            return
        if not (self._ai_has("longue vue") or self._ai_has("double longue vue")):
            return
        reach = 1 + self.ai_cap.count("lunette")
        if self._ai_has("double longue vue"):
            deltas = []
            for d in range(1, reach + 1):
                deltas.extend(((d, 0), (-d, 0), (0, d), (0, -d)))
        elif self.muncher.direction != (0, 0):
            dx, dy = self.muncher.direction
            deltas = [(dx * d, dy * d) for d in range(1, reach + 1)]
        else:
            return
        for dx, dy in deltas:
            x, y = self._wrap(self.muncher.x + dx, self.muncher.y + dy)
            self._eat_cell(x, y)
            if self._halt or self.over:
                return

    def _fx_at(self, cx, cy, radius, hits=None):
        _pm().push_orbe_fx(self.orbe_fx, cx, cy, radius, hits or [])

    def _blast(self, cx, cy, hit_player=True, hit_muncher=False):
        p = _pm()
        cap = self.capacite if hit_muncher and not hit_player else self.ai_cap
        radius = p.calculate_orbe_blast_radius(cap)
        self._fx_at(cx, cy, radius, [])
        for fx in reversed(self.orbe_fx):
            if fx.get("kind") == "boom":
                fx["wave_player"] = bool(hit_player)
                fx["wave_muncher"] = bool(hit_muncher)
                fx["wave_done"] = set()
                break

    def resolve_orbe_wave(self, fx):
        """Touche le joueur ou le chasseur quand l'onde arrive sur lui."""
        if fx.get("kind") != "boom":
            return
        if not fx.get("wave_player") and not fx.get("wave_muncher"):
            return
        p = _pm()
        dur = max(1, int(fx.get("duration", 1)))
        timer = int(fx.get("timer", dur))
        progress = min(1.0, (dur - timer) / float(dur))
        reach = float(fx.get("pixel_radius", 0)) * progress
        done = fx.setdefault("wave_done", set())
        cx, cy = fx["px"], fx["py"]
        if fx.get("wave_player") and "player" not in done and self.shield <= 0 and self.grace <= 0:
            gx = self.player.x * p.CELL_SIZE + p.CELL_SIZE // 2
            gy = self.player.y * p.CELL_SIZE + p.CELL_SIZE // 2
            if math.hypot(gx - cx, gy - cy) <= reach:
                done.add("player")
                self._hurt("L'ORBE T'A TOUCHÉ")
        if fx.get("wave_muncher") and "muncher" not in done:
            mx = self.muncher.x * p.CELL_SIZE + p.CELL_SIZE // 2
            my = self.muncher.y * p.CELL_SIZE + p.CELL_SIZE // 2
            if math.hypot(mx - cx, my - cy) <= reach:
                done.add("muncher")
                self._catch(gadget=True)

    def _hurt(self, text):
        if self.over or self.grace > 0 or self.shield > 0:
            return False
        if self._skin_save():
            self._notice("SKIN")
            play_sfx("skin_dodge", min_interval_ms=300)
            return False
        self._lose_life(text)
        return True

    def _skin_save(self):
        kind = _pm().get_equipped_pouvoir_type(self.inventaire)
        chance = SKIN_SAVE.get(kind)
        if not chance:
            return False
        return random.random() < chance

    def _catch(self, gadget=False, gain=None):
        if self.over:
            return
        if not gadget and (self.indigestion > 0 or self.grace > 0):
            return
        if gain is None:
            gain = 300 if gadget else 100 * self.level
        crowns = 0 if gadget else 1
        if self._has("pièce mythique"):
            gain *= 2
        p = _pm()
        kind = p.get_equipped_pouvoir_type(self.inventaire)
        crit, bonus = p.roll_coup_critique(
            kind,
            ["bon goût"] if kind == "bon goût" else [],
            self._has("pièce mythique"),
        )
        if crit:
            gain += bonus
            self._notice("CRITIQUE")
            play_sfx("critique", min_interval_ms=140)
        play_ghost_eat_sfx()
        self.score += gain
        self.crowns += crowns
        self.catches += 1
        self.shots.clear()
        self._halt = True
        if self.catches % 3 == 0:
            self._on_level_up()
        else:
            self._respawn_muncher()
        if not gadget:
            self._roll_indigestion()

    def _roll_indigestion(self):
        if self.indigestion > 0:
            return
        p = _pm()
        if random.random() >= p.calculate_indigestion_chance(self.capacite, self.inventaire):
            return
        self.score = max(0, self.score - 10)
        self.indigestion = 600
        self._spawn_decoy()
        self._notice("INDIGESTION")

    def _spawn_decoy(self):
        p = _pm()
        for _ in range(40):
            dx = random.randint(-5, 5)
            dy = random.randint(-5, 5)
            if abs(dx) + abs(dy) < 2:
                continue
            x = min(p.GRID_WIDTH - 1, max(0, self.player.x + dx))
            y = min(p.GRID_HEIGHT - 1, max(0, self.player.y + dy))
            if self.maze[y][x] != 1:
                self.decoy = p.Ghost(x, y, (80, 220, 120), harmless=True)
                return
        self.decoy = p.Ghost(self.player.x, self.player.y, (80, 220, 120), harmless=True)

    def _hunt_cell(self):
        dist = _distances(self.maze, (self.player.x, self.player.y))
        best = None
        best_d = 10**9
        for nxt in _neighbors(self.maze, self.muncher.x, self.muncher.y):
            x, y = nxt
            if self.maze[y][x] == 3 or nxt not in dist:
                continue
            if dist[nxt] < best_d:
                best_d = dist[nxt]
                best = nxt
        return best

    def _tp(self, owner):
        p = _pm()
        if owner == "ai":
            dest = p.best_tp_destination(self.maze, self.muncher, [self.player], self.fire)
        elif self.player_flee > 0:
            dest = p.best_tp_destination(self.maze, self.player, [self.muncher], self.fire)
        else:
            dest = self._hunt_cell()
            if dest is None:
                dest = p.best_tp_destination(self.maze, self.player, [self.muncher], self.fire)
        if dest is None:
            return False
        actor = self.muncher if owner == "ai" else self.player
        actor.x, actor.y = dest
        self._notice("TP")
        return True

    def _strike(self, owner, text):
        if owner == "player":
            self._fx_at(self.muncher.x, self.muncher.y, 2, [(self.muncher.x, self.muncher.y)])
            self._notice("EXPLOSION" if text.startswith("L'EXPLOSION") else "MORT")
            self._catch(gadget=True)
        else:
            # Frappe télégraphée sur la case actuelle du joueur : esquivable en bougeant
            self.pending_strikes.append({
                "x": self.player.x,
                "y": self.player.y,
                "timer": 14,
                "duration": 14,
                "radius": 1,
                "text": text,
            })
            self._notice("ESQUIVE !" if text.startswith("L'EXPLOSION") else "DANGER !")
        return True

    def _launch_shot(self, owner):
        p = _pm()
        src = self.player if owner == "player" else self.muncher
        dst = self.muncher if owner == "player" else self.player
        dist = abs(src.x - dst.x) + abs(src.y - dst.y)
        dur = max(8, min(15, dist + 4)) if owner == "ai" else max(5, min(14, dist + 3))
        self.shots.append({
            "sx": src.x * p.CELL_SIZE + p.CELL_SIZE // 2,
            "sy": src.y * p.CELL_SIZE + p.CELL_SIZE // 2,
            "ex": dst.x * p.CELL_SIZE + p.CELL_SIZE // 2,
            "ey": dst.y * p.CELL_SIZE + p.CELL_SIZE // 2,
            "tx": dst.x,
            "ty": dst.y,
            "timer": dur,
            "duration": dur,
            "owner": owner,
        })
        self._notice("TIR")
        return True

    def _arm_bomb(self, owner):
        if self.bombe:
            return False
        actor = self.player if owner == "player" else self.muncher
        fuse = 60 if owner == "ai" else 100
        self.bombe = {"x": actor.x, "y": actor.y, "t": fuse, "owner": owner}
        if owner == "player":
            self.player.direction = (0, 0)
            self.next_dir = (0, 0)
        self._notice("BOMBE")
        return True

    def _arm_trail(self, owner, kind):
        inv, _cap = self._bag(owner)
        dur = _pm().calculate_fire_duration(inv, 100)
        self.trail[owner] = {"kind": kind, "t": dur}
        if kind == "lave":
            actor = self.player if owner == "player" else self.muncher
            self._add_fire(actor.x, actor.y, owner)
        self._notice("LAVE" if kind == "lave" else "FEU")
        return True

    def _add_fire(self, x, y, owner):
        if self.maze[y][x] == 1:
            return
        inv, _cap = self._bag(owner)
        self.fire[(x, y)] = (_pm().calculate_fire_duration(inv, 100), owner)

    def _add_ice(self, x, y, owner):
        if self.maze[y][x] == 1:
            return
        _inv, cap = self._bag(owner)
        self.ice[(x, y)] = (30 + cap.count("gel") * 10, owner)

    def _arm_trap(self, owner):
        actor = self.player if owner == "player" else self.muncher
        if self.maze[actor.y][actor.x] == 1:
            return False
        self.traps[(actor.x, actor.y)] = owner
        self._notice("PIÈGE")
        return True

    def _arm_portal(self, owner):
        actor = self.player if owner == "player" else self.muncher
        if self.maze[actor.y][actor.x] == 1:
            return False
        pos = (actor.x, actor.y)
        if self.portal_n == 0:
            self.portal1 = pos
            self.portal2 = None
            self.portal_n = 1
            self._notice("PORTAIL 1")
        elif self.portal_n == 1:
            self.portal2 = pos
            self.portal_n = 2
            self._notice("PORTAIL 2")
        else:
            self.portal1 = None
            self.portal2 = None
            self.portal_n = 0
            self._notice("PORTAILS FERMÉS")
        return True

    def _shove(self, actor):
        for direction in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if _can_step(actor, self.maze, direction):
                _step(actor, self.maze, direction)
                return

    def _arm_wall(self, owner):
        actor = self.player if owner == "player" else self.muncher
        inv, _cap = self._bag(owner)
        limit = 2 if _pm().has_objet_equipped(inv, "bric") else 1
        mine = [wall for wall in self.walls if wall[2] == owner]
        p = _pm()
        if len(mine) >= limit:
            for x, y, _who in mine:
                if 0 <= y < p.GRID_HEIGHT and 0 <= x < p.GRID_WIDTH and self.maze[y][x] == 1:
                    self.maze[y][x] = 0
                    p.update_maze_cell_display(self.maze, x, y, False)
            self.walls = [wall for wall in self.walls if wall[2] != owner]
            p.invalidate_maze_layer_cache()
            self._notice("MURS RETIRÉS")
            return True
        x, y = actor.x, actor.y
        if self.maze[y][x] == 1:
            return False
        self.maze[y][x] = 1
        self.walls.append((x, y, owner))
        p.update_maze_cell_display(self.maze, x, y, False)
        p.invalidate_maze_layer_cache()
        self._shove(actor)
        self._notice("MUR")
        return True

    def _cast(self, kind, owner):
        _sfx_map = {
            "tp": "portal_enter",
            "explosion": "explosion",
            "mort": "ghost_death_instant",
            "tir": "laser_shot",
            "bombe téléguidée": "bomb_arm",
            "feu": "fire_whoosh",
            "lave": "fire_whoosh",
            "piège": "trap_place",
            "portail": "portal_appear",
            "mur": "wall_place",
            "vision x": "vision_x",
            "pacgum": "orbe_blast",
        }
        res = self._cast_inner(kind, owner)
        if res and kind in _sfx_map:
            play_sfx(_sfx_map[kind], min_interval_ms=100)
        return res

    def _cast_inner(self, kind, owner):
        if kind == "tp":
            return self._tp(owner)
        if kind == "explosion":
            return self._strike(owner, "L'EXPLOSION T'A TOUCHÉ")
        if kind == "mort":
            return self._strike(owner, "LA MORT T'A TOUCHÉ")
        if kind == "tir":
            return self._launch_shot(owner)
        if kind == "bombe téléguidée":
            return self._arm_bomb(owner)
        if kind in ("feu", "lave"):
            return self._arm_trail(owner, kind)
        if kind == "piège":
            return self._arm_trap(owner)
        if kind == "portail":
            return self._arm_portal(owner)
        if kind == "mur":
            return self._arm_wall(owner)
        if kind == "vision x":
            self.decoy = None
            self.indigestion = 0
            self._notice("VISION X")
            return True
        if kind == "invincibilité" and owner == "player":
            self.shield = 100
            self.player_flee = 0
            self._notice("INVINCIBLE")
            return True
        if kind == "pacgum":
            actor = self.player if owner == "player" else self.muncher
            self._blast(actor.x, actor.y, hit_player=(owner == "ai"), hit_muncher=(owner == "player"))
            self._notice("PACGOMME")
            return True
        if kind == "givre":
            actor = self.player if owner == "player" else self.muncher
            self._add_ice(actor.x, actor.y, owner)
            self._notice("GIVRE")
            return True
        return False

    def use_gadget(self):
        if self.over or not self.gadget or self.gadget_cd > 0:
            return
        if self.bombe and self.bombe["owner"] == "player":
            return
        if not self._cast(self.gadget, "player"):
            return
        self.gadget_uses += 1
        self._start_cd("player")

    def _start_cd(self, owner):
        p = _pm()
        inv, cap = self._bag(owner)
        kind = self.gadget if owner == "player" else self.ai_gadget
        if owner == "player" and self._has("double gadget") and self.gadget_uses % 2 == 1:
            self.gadget_cd = 0
            self.gadget_cd_max = 1
            return
        if kind == "vision x":
            cd = p.calculate_vision_x_cooldown(60 * p.BASE_FPS, cap, inv)
        else:
            base = 600 if kind in ("mort", "bombe téléguidée") else 250
            cd = p.calculate_gadget_cooldown_duration(base, cap)
        if owner == "player":
            self.gadget_cd = cd
            self.gadget_cd_max = max(1, cd)
        else:
            cd = int(cd * 1.3)
            self.ai_cd = cd
            self.ai_cd_max = max(1, cd)

    def _ai_wants(self, kind):
        dist = self._manhattan((self.player.x, self.player.y), (self.muncher.x, self.muncher.y))
        if kind == "explosion":
            return dist <= 10 and not self.pending_strikes
        if kind == "mort":
            return dist <= 8 and not self.pending_strikes
        if kind in ("portail", "mur"):
            return True
        if kind == "tir":
            return dist <= 10
        if kind == "tp":
            return dist <= 6
        if kind == "piège":
            return (self.muncher.x, self.muncher.y) not in self.traps
        if kind in ("feu", "lave"):
            return self.trail.get("ai") is None
        if kind == "bombe téléguidée":
            return self.bombe is None and dist <= 10
        if kind == "vision x":
            return self.decoy is not None or self.indigestion > 0
        return False

    def _ai_act(self):
        if self.ai_cd > 0 or self.over or not self.ai_gadget or self.bombe:
            return
        if not self._ai_wants(self.ai_gadget):
            return
        if self._cast(self.ai_gadget, "ai"):
            self._start_cd("ai")

    def _drop_trail(self, owner, old):
        trail = self.trail.get(owner)
        actor = self.player if owner == "player" else self.muncher
        if trail and trail["t"] > 0:
            if trail["kind"] == "lave":
                self._add_fire(actor.x, actor.y, owner)
            elif (actor.x, actor.y) != old:
                self._add_fire(old[0], old[1], owner)

    def _drop_ice(self, owner, old):
        actor = self.player if owner == "player" else self.muncher
        has_glace = self._has("glace") if owner == "player" else self._ai_has("glace")
        if has_glace and (actor.x, actor.y) != old:
            self._add_ice(old[0], old[1], owner)

    def _check_fire(self, who):
        actor = self.player if who == "player" else self.muncher
        info = self.fire.get((actor.x, actor.y))
        if not info or info[1] == who:
            return
        inv, _cap = self._bag(info[1])
        dur = _pm().calculate_fire_duration(inv, 100)
        if who == "player":
            self.player_flee = dur
        else:
            self.muncher_flee = dur

    def _warp(self, actor, old):
        if self.portal1 is None or self.portal2 is None:
            return
        pos = (actor.x, actor.y)
        if pos == old:
            return
        if pos == self.portal1:
            actor.x, actor.y = self.portal2
        elif pos == self.portal2:
            actor.x, actor.y = self.portal1

    def _traps(self):
        pos = (self.muncher.x, self.muncher.y)
        if self.traps.get(pos) == "player":
            _inv, cap = self._bag("player")
            self.stun = 100 + cap.count("piquant") * 10
            del self.traps[pos]
            self._notice("PIÈGE")
        pos = (self.player.x, self.player.y)
        if self.traps.get(pos) == "ai":
            _inv, cap = self._bag("ai")
            self.player_lock = 100 + cap.count("piquant") * 10
            del self.traps[pos]
            self._notice("PIÈGE")

    def _in_bomb(self, actor, bomb, radius):
        p = _pm()
        dx = abs(actor.x - bomb["x"])
        dy = abs(actor.y - bomb["y"])
        if dx > p.GRID_WIDTH // 2:
            dx = p.GRID_WIDTH - dx
        if dy > p.GRID_HEIGHT // 2:
            dy = p.GRID_HEIGHT - dy
        return dx <= radius and dy <= radius

    def _explode_bomb(self):
        bomb = self.bombe
        self.bombe = None
        if not bomb:
            return
        play_sfx("explosion", min_interval_ms=120)
        owner = bomb["owner"]
        _inv, cap = self._bag(owner)
        radius = 1 if owner == "ai" else (1 + cap.count("bonbe"))
        p = _pm()
        self._fx_at(bomb["x"], bomb["y"], radius + 1)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                x, y = self._wrap(bomb["x"] + dx, bomb["y"] + dy)
                if self.maze[y][x] == 1:
                    self.maze[y][x] = 0
                    p.update_maze_cell_display(self.maze, x, y, False)
        p.invalidate_maze_layer_cache()
        if owner == "player":
            if self._in_bomb(self.muncher, bomb, radius):
                self._catch(gadget=True)
        elif self._in_bomb(self.player, bomb, radius):
            self._hurt("LA BOMBE T'A TOUCHÉ")

    def _tick_bombe(self):
        if not self.bombe:
            return
        self.bombe["t"] -= 1
        if self.bombe["owner"] == "ai" and self.tick_i % 2 == 0:
            step = _first_step(self.maze, (self.bombe["x"], self.bombe["y"]), (self.player.x, self.player.y))
            if step is not None and self.maze[step[1]][step[0]] != 1:
                self.bombe["x"], self.bombe["y"] = step
        if self.bombe and self.bombe["t"] <= 0:
            self._explode_bomb()

    def _tick_shots(self):
        p = _pm()
        for fx in self.shots[:]:
            if fx["owner"] == "player":
                tx, ty = self.muncher.x, self.muncher.y
                fx["ex"] = tx * p.CELL_SIZE + p.CELL_SIZE // 2
                fx["ey"] = ty * p.CELL_SIZE + p.CELL_SIZE // 2
            fx["timer"] -= 1
            if fx["timer"] > 0:
                continue
            self.shots.remove(fx)
            if fx["owner"] == "player":
                self._catch(gadget=True)
            elif (self.player.x, self.player.y) == (fx.get("tx"), fx.get("ty")):
                self._hurt("LE TIR T'A TOUCHÉ")
            if self._halt or self.over:
                return

    def _tick_pending_strikes(self):
        for strike in self.pending_strikes[:]:
            strike["timer"] -= 1
            if strike["timer"] > 0:
                continue
            self.pending_strikes.remove(strike)
            sx, sy = strike["x"], strike["y"]
            rad = strike.get("radius", 1)
            hit = self._manhattan((self.player.x, self.player.y), (sx, sy)) <= rad
            self._fx_at(sx, sy, rad + 1, [(self.player.x, self.player.y)] if hit else [])
            if hit:
                self._hurt(strike["text"])
            if self._halt or self.over:
                return

    def _longue_vue_cells(self):
        if self._has("double longue vue"):
            reach = 1 + self.capacite.count("lunette")
            deltas = []
            for d in range(1, reach + 1):
                deltas.extend(((d, 0), (-d, 0), (0, d), (0, -d)))
        elif self._has("longue vue"):
            direction = self.player.direction if self.player.direction != (0, 0) else self.next_dir
            if direction == (0, 0):
                return []
            reach = 1 + self.capacite.count("lunette")
            deltas = [(direction[0] * d, direction[1] * d) for d in range(1, reach + 1)]
        else:
            return []
        cells = []
        for dx, dy in deltas:
            cells.append(self._wrap(self.player.x + dx, self.player.y + dy))
        return cells

    def _resolve_hit(self, old_player, old_muncher):
        if self.grace > 0 or self.indigestion > 0:
            return
        pos_m = (self.muncher.x, self.muncher.y)
        pos_p = (self.player.x, self.player.y)
        same = pos_p == pos_m
        swapped = pos_p == old_muncher and pos_m == old_player
        ranged = pos_m in self._longue_vue_cells()
        if same or swapped or ranged:
            self._catch(gadget=False)

    def _decay(self):
        if self.hint > 0:
            self.hint -= 1
        if self.grace > 0:
            self.grace -= 1
        if self.gadget_cd > 0:
            self.gadget_cd -= 1
        if self.ai_cd > 0:
            self.ai_cd -= 1
        if self.stun > 0:
            self.stun -= 1
        if self.player_lock > 0:
            self.player_lock -= 1
        if self.shield > 0:
            self.shield -= 1
        if self.player_flee > 0:
            self.player_flee -= 1
        if self.muncher_flee > 0:
            self.muncher_flee -= 1
        if self.notice_t > 0:
            self.notice_t -= 1
        if self.indigestion > 0:
            self.indigestion -= 1
            if self.indigestion <= 0:
                self.decoy = None
        for store in (self.fire, self.ice):
            dead = []
            for key, (timer, owner) in store.items():
                timer -= 1
                if timer <= 0:
                    dead.append(key)
                else:
                    store[key] = (timer, owner)
            for key in dead:
                del store[key]
        for owner, trail in self.trail.items():
            if trail:
                trail["t"] -= 1
                if trail["t"] <= 0:
                    self.trail[owner] = None

    def tick(self):
        if self.over:
            return
        self._halt = False
        self.tick_i += 1
        self._decay()
        old_player = (self.player.x, self.player.y)
        old_muncher = (self.muncher.x, self.muncher.y)
        player_bomb = self.bombe and self.bombe["owner"] == "player"
        if player_bomb:
            self._tick_bombe()
        else:
            self._move_player()
            self._resolve_hit(old_player, old_muncher)
        if self._halt or self.over:
            return
        if self.bombe and self.bombe["owner"] == "ai":
            self._tick_bombe()
        else:
            self._move_muncher()
            self._resolve_hit(old_player, old_muncher)
        if self._halt or self.over:
            return
        self._drop_trail("player", old_player)
        self._drop_trail("ai", old_muncher)
        self._drop_ice("player", old_player)
        self._drop_ice("ai", old_muncher)
        self._warp(self.player, old_player)
        self._warp(self.muncher, old_muncher)
        self._resolve_hit(old_player, old_muncher)
        if self._halt or self.over:
            return
        self._check_fire("player")
        self._check_fire("muncher")
        self._traps()
        if (self.muncher.x, self.muncher.y) != old_muncher and not self._halt:
            self._eat()
        if self._halt or self.over:
            return
        self._tick_shots()
        if self._halt or self.over:
            return
        self._tick_pending_strikes()
        if self._halt or self.over:
            return
        self._ai_act()
        if self._halt or self.over:
            return
        self.muncher.mouth_open = not self.muncher.mouth_open
        if self.decoy is not None and self.tick_i % 2 == 0:
            options = _neighbors(self.maze, self.decoy.x, self.decoy.y)
            if options:
                self.decoy.x, self.decoy.y = random.choice(options)
        if self._halt or self.over:
            return
        if _pm().count_points(self.maze) == 0:
            self._on_level_up()


def _loadout_types(hunt):
    found = []
    if hunt.gadget:
        found.append(hunt.gadget)
    pouvoir = (hunt.inventaire or {}).get("pouvoir") or {}
    if isinstance(pouvoir, dict) and pouvoir.get("type"):
        found.append(pouvoir["type"])
    for key in ("objet0", "objet1", "objet2"):
        obj = (hunt.inventaire or {}).get(key) or {}
        if isinstance(obj, dict) and obj.get("type"):
            found.append(obj["type"])
    return found


def _draw_cooldown_circle(screen, cx, cy, radius, current, maximum):
    if maximum <= 0 or current <= 0:
        pygame.draw.circle(screen, (0, 255, 0), (cx, cy), radius)
        pygame.draw.circle(screen, (0, 200, 0), (cx, cy), radius, 2)
        return
    pygame.draw.circle(screen, (80, 80, 80), (cx, cy), radius)
    done = 1.0 - (current / maximum)
    if done > 0:
        span = 360 * done
        steps = max(30, int(span))
        points = [(cx, cy)]
        for i in range(steps + 1):
            ang = math.radians(-90 + i * span / steps)
            points.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
        if len(points) > 2:
            pygame.draw.polygon(screen, (0, 180, 0), points)
    pygame.draw.circle(screen, (60, 60, 60), (cx, cy), radius, 2)


def _draw_loadout(screen, hunt, p):
    types = _loadout_types(hunt)
    if not types:
        return
    cx = p.WINDOW_WIDTH // 2
    cy = p.WINDOW_HEIGHT - 30
    _draw_cooldown_circle(screen, cx, cy, 20, hunt.gadget_cd, hunt.gadget_cd_max)
    if hunt.gadget:
        p.draw_item_icon(screen, hunt.gadget, pygame.Rect(cx - 14, cy - 14, 28, 28))
    others = [kind for kind in types if kind != hunt.gadget]
    gap = 36
    start = cx - (len(others) - 1) * gap // 2 if others else cx
    for i, kind in enumerate(others):
        rect = pygame.Rect(start + i * gap - 12, cy - 52, 24, 24)
        pygame.draw.rect(screen, (20, 20, 30), rect, border_radius=4)
        p.draw_item_icon(screen, kind, rect)


def _cell_center(p, x, y):
    return (x * p.CELL_SIZE + p.CELL_SIZE // 2, y * p.CELL_SIZE + p.CELL_SIZE // 2)


def draw_ghost_hunt(screen, hunt):
    """Dessine la partie et mémorise les boutons."""
    p = _pm()
    screen.fill(p.BLACK)
    p.draw_maze(screen, hunt.maze)
    for (x, y), _info in hunt.ice.items():
        rect = pygame.Rect(x * p.CELL_SIZE, y * p.CELL_SIZE, p.CELL_SIZE, p.CELL_SIZE)
        pygame.draw.rect(screen, (170, 220, 255), rect)
    for (x, y), _info in hunt.fire.items():
        rect = pygame.Rect(x * p.CELL_SIZE, y * p.CELL_SIZE, p.CELL_SIZE, p.CELL_SIZE)
        pygame.draw.rect(screen, (255, 90, 20), rect)
    for (x, y) in hunt.traps:
        pygame.draw.circle(screen, (180, 40, 200), _cell_center(p, x, y), 6)
    if hunt.portal1:
        pygame.draw.circle(screen, (0, 220, 255), _cell_center(p, *hunt.portal1), 10, 3)
    if hunt.portal2:
        pygame.draw.circle(screen, (80, 120, 255), _cell_center(p, *hunt.portal2), 10, 3)
    hunt.muncher.draw(screen)
    if hunt.decoy is not None:
        hunt.decoy.draw(screen)
    hunt.player.draw(screen)
    pcx, pcy = _cell_center(p, hunt.player.x, hunt.player.y)
    pr = p.CELL_SIZE // 2 - 2
    if hunt.accessories:
        for slot in p.ACCESSORY_TYPES:
            acc_id = hunt.accessories.get(slot)
            if acc_id:
                p.draw_accessory_at(screen, acc_id, pcx, pcy, pr)
    p.draw_character_theme(screen, pcx, pcy, pr, hunt.theme, scale=0.5)
    if hunt.indigestion > 0:
        pygame.draw.circle(screen, (40, 220, 80), (pcx, pcy), pr + 3, 2)
    if hunt.shield > 0:
        pygame.draw.circle(screen, (255, 255, 255), (pcx, pcy), pr + 4, 2)
    if hunt.bombe:
        bx, by = _cell_center(p, hunt.bombe["x"], hunt.bombe["y"])
        pygame.draw.circle(screen, (20, 20, 20), (bx, by), 8)
        pygame.draw.circle(screen, (255, 140, 40), (bx, by), 8, 2)
        pygame.draw.line(screen, (255, 180, 60), (bx, by - 8), (bx, by - 14), 2)
    for strike in hunt.pending_strikes:
        scx, scy = _cell_center(p, strike["x"], strike["y"])
        dur = max(1, strike.get("duration", 14))
        prog = 1.0 - (strike["timer"] / dur)
        warn_r = int((strike.get("radius", 1) + 0.6) * p.CELL_SIZE)
        pygame.draw.circle(screen, (255, 60, 60), (scx, scy), warn_r, 3)
        inner_r = max(4, int(warn_r * prog))
        pygame.draw.circle(screen, (255, 170, 60), (scx, scy), inner_r, 2)
    for fx in hunt.shots:
        if fx.get("owner") == "ai":
            pygame.draw.circle(screen, (255, 70, 70), (int(fx["ex"]), int(fx["ey"])), p.CELL_SIZE // 2, 2)
        p.draw_tir_shot(screen, fx)
    for fx in hunt.orbe_fx[:]:
        if fx.get("kind") == "zap":
            p.draw_lightning_bolt(screen, fx)
        else:
            p.draw_orbe_explosion(screen, fx)
        hunt.resolve_orbe_wave(fx)
        fx["timer"] = fx.get("timer", 0) - 1
        if fx["timer"] < 0:
            hunt.orbe_fx.remove(fx)

    _draw_loadout(screen, hunt, p)
    banner = None
    if hunt.player_flee > 0 and not hunt.over:
        banner = ("FEU", (255, 120, 40))
    elif hunt.player_lock > 0 and not hunt.over:
        banner = ("IMMOBILISÉ", (200, 80, 220))
    elif hunt.bombe and hunt.bombe.get("owner") == "player" and not hunt.over:
        banner = ("DIRIGE LA BOMBE", (255, 170, 40))
    elif hunt.notice_t > 0 and not hunt.over:
        banner = (hunt.notice, p.YELLOW)
    if banner:
        font = pygame.font.Font(None, 24)
        text = font.render(banner[0], True, banner[1])
        screen.blit(text, text.get_rect(midtop=(p.WINDOW_WIDTH // 2, 8)))

    hunt.retour = p.draw_retour_button(screen)
    hunt.rejouer = None
    if hunt.over:
        shade = pygame.Surface((p.WINDOW_WIDTH, p.WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        title = pygame.font.Font(None, 48).render(hunt.over_text, True, p.YELLOW)
        screen.blit(title, title.get_rect(center=(p.WINDOW_WIDTH // 2, p.WINDOW_HEIGHT // 2 - 70)))
        score = pygame.font.Font(None, 36).render(
            f"Score {hunt.score}    {hunt.crowns} couronnes",
            True,
            p.WHITE,
        )
        screen.blit(score, score.get_rect(center=(p.WINDOW_WIDTH // 2, p.WINDOW_HEIGHT // 2 - 24)))
        rect = pygame.Rect(p.WINDOW_WIDTH // 2 - 110, p.WINDOW_HEIGHT // 2 + 20, 220, 52)
        pygame.draw.rect(screen, (190, 30, 50), rect, border_radius=8)
        pygame.draw.rect(screen, p.WHITE, rect, 2, border_radius=8)
        label = pygame.font.Font(None, 36).render("REJOUER", True, p.WHITE)
        screen.blit(label, label.get_rect(center=rect.center))
        hunt.rejouer = rect
        hunt.retour = p.draw_retour_button(screen)
