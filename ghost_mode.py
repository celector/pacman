"""Mode Fantôme : le joueur est le fantôme et chasse le Muncher."""
import math
import random
from collections import deque

import pygame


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


class GhostHunt:
    """Une partie : attraper le Muncher, fuir quand il a mangé une pacgomme."""

    LIVES = 3
    POWER_FRAMES = 80
    GRACE_FRAMES = 12

    def __init__(self, game_character=None, accessories=None, theme=None, inventaire=None, capacite=None):
        self.level = 1
        self.score = 0
        self.catches = 0
        self.lives = self.LIVES
        self.over = False
        self.over_text = ""
        self.power = 0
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
        gadget = _pm().get_equipped_gadget(self.inventaire)
        if isinstance(gadget, dict):
            self.gadget = gadget.get("type")
        else:
            self.gadget = gadget
        self.gadget_cd = 0
        self.gadget_cd_max = 1
        self.gadget_uses = 0
        self.stun = 0
        self.shield = 0
        self.fire = set()
        self.ice = set()
        self.ai_tp = 0
        self.orbe_fx = []
        self._load_maze()

    def _has(self, kind):
        if kind in self.capacite:
            return True
        p = _pm()
        if p.has_objet_equipped(self.inventaire, kind):
            return True
        pouvoir = self.inventaire.get("pouvoir") or {}
        return isinstance(pouvoir, dict) and pouvoir.get("type") == kind

    def ai_names(self):
        """Ce que l'IA débloque quand le niveau monte."""
        names = []
        if self.level >= 2:
            names.append("longue vue")
        if self.level >= 3:
            names.append("tp")
        if self.level >= 4:
            names.append("pacgomme")
        if self.level >= 5:
            names.append("glace")
        if self.level >= 6:
            names.append("feu")
        return names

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
        self.power = 0
        self.grace = self.GRACE_FRAMES
        self.next_dir = (0, 0)
        p.invalidate_maze_layer_cache()
        self.orbe_fx = []

    def queue(self, move):
        if not self.over and move:
            self.next_dir = move

    def _muncher_should_move(self):
        if self.level <= 1:
            return self.tick_i % 4 != 0
        if self.level == 2:
            return self.tick_i % 6 != 0
        return True

    def _choose_muncher_step(self, hunter):
        pos = (self.muncher.x, self.muncher.y)
        danger = _distances(self.maze, hunter)
        here = danger.get(pos, 99)
        if self.power > 0:
            step = _first_step(self.maze, pos, hunter, danger)
            return step
        if here <= 7:
            best = None
            best_key = None
            for nxt in _neighbors(self.maze, pos[0], pos[1]):
                key = (danger.get(nxt, 0),)
                if best_key is None or key > best_key:
                    best_key = key
                    best = nxt
            return best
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

    def _eat(self):
        x, y = self.muncher.x, self.muncher.y
        cell = self.maze[y][x]
        if cell in (2, 3):
            self.maze[y][x] = 0
            _pm().update_maze_cell_display(self.maze, x, y, False)
        if cell == 3:
            self._blast(x, y)
        if self.level >= 2 and self.muncher.direction != (0, 0):
            fx = self.muncher.x + self.muncher.direction[0]
            fy = self.muncher.y + self.muncher.direction[1]
            p = _pm()
            if fx < 0:
                fx = p.GRID_WIDTH - 1
            elif fx >= p.GRID_WIDTH:
                fx = 0
            if 0 <= fy < p.GRID_HEIGHT and self.maze[fy][fx] in (2, 3):
                front = self.maze[fy][fx]
                self.maze[fy][fx] = 0
                p.update_maze_cell_display(self.maze, fx, fy, False)
                if front == 3:
                    self._blast(fx, fy)

    def _blast(self, cx, cy):
        """Même explosion d'orbe que dans le jeu classique."""
        p = _pm()
        radius = p.ORBE_BLAST_BASE_RADIUS + (1 if self.level >= 4 else 0)
        max_r = p.orbe_blast_pixel_radius(radius)
        cx_px = cx * p.CELL_SIZE + p.CELL_SIZE // 2
        cy_px = cy * p.CELL_SIZE + p.CELL_SIZE // 2
        gx = self.player.x * p.CELL_SIZE + p.CELL_SIZE // 2
        gy = self.player.y * p.CELL_SIZE + p.CELL_SIZE // 2
        hit = []
        if self.shield <= 0 and self.grace <= 0:
            if math.hypot(gx - cx_px, gy - cy_px) <= max_r:
                hit.append((self.player.x, self.player.y))
        p.push_orbe_fx(self.orbe_fx, cx, cy, radius, hit)
        if hit and not self.over:
            self._lose_life("L'ORBE T'A TOUCHÉ")

    def _respawn_muncher(self):
        mx, my = _open_near(self.maze, 10, 15)
        if (mx, my) == (self.player.x, self.player.y):
            mx, my = _open_near(self.maze, 1, 1)
        self.muncher.x, self.muncher.y = mx, my
        self.grace = self.GRACE_FRAMES

    def _respawn_positions(self):
        """Même labyrinthe, mêmes pastilles : seuls les deux personnages reviennent au départ."""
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
        self.power = 0
        self.shield = 0
        self.grace = self.GRACE_FRAMES

    def _lose_life(self, text):
        self.lives -= 1
        self.power = 0
        self.player.vulnerable = False
        if self.lives <= 0:
            self.over = True
            self.over_text = text
            return
        self._respawn_positions()

    def _safe_cell_away(self, origin):
        dist = _distances(self.maze, origin)
        best = None
        best_d = -1
        for cell, d in dist.items():
            if cell in self.fire:
                continue
            if d > best_d:
                best_d = d
                best = cell
        return best

    def use_gadget(self):
        """Clic : le gadget équipé, comme dans les autres modes."""
        if self.over or not self.gadget or self.gadget_cd > 0:
            return
        kind = self.gadget
        if kind == "tp":
            if self.power > 0 and self.shield <= 0:
                dest = self._safe_cell_away((self.muncher.x, self.muncher.y))
            else:
                dest = _first_step(self.maze, (self.player.x, self.player.y), (self.muncher.x, self.muncher.y))
                if dest is None:
                    dest = self._safe_cell_away((self.player.x, self.player.y))
            if dest is not None:
                self.player.x, self.player.y = dest
        elif kind in ("explosion", "mort", "bombe téléguidée", "tir"):
            if self.power <= 0 or self.shield > 0:
                dist = abs(self.player.x - self.muncher.x) + abs(self.player.y - self.muncher.y)
                if dist <= 8:
                    self.score += 100 * self.level
                    self.catches += 1
                    self._after_catch()
                else:
                    self.stun = 25
            else:
                self.shield = 40
        elif kind in ("feu", "lave"):
            self.fire.add((self.player.x, self.player.y))
        elif kind == "invincibilité":
            self.shield = 80
            self.power = 0
            self.player.vulnerable = False
        elif kind in ("piège", "givre"):
            self.stun = 40 if kind == "piège" else 25
        elif kind == "pacgum":
            self.power = 0
            self.player.vulnerable = False
        else:
            self.stun = 20
        self.gadget_uses += 1
        self._start_cooldown()

    def _start_cooldown(self):
        """Même recharge que le jeu classique, réduite par la capacité Gadget."""
        p = _pm()
        if self._has("double gadget") and self.gadget_uses % 2 == 1:
            self.gadget_cd = 0
            self.gadget_cd_max = 1
            return
        kind = self.gadget
        if kind == "vision x":
            cd = p.calculate_vision_x_cooldown(250, self.capacite, self.inventaire)
        else:
            base = 600 if kind in ("mort", "bombe téléguidée") else 250
            cd = p.calculate_gadget_cooldown_duration(base, self.capacite)
        self.gadget_cd = cd
        self.gadget_cd_max = max(1, cd)

    def _after_catch(self):
        if self.catches % 3 == 0:
            self.level += 1
            self._load_maze()
            return
        self._respawn_muncher()

    def _resolve_hit(self, old_player, old_muncher):
        if self.grace > 0:
            return
        same = (self.player.x, self.player.y) == (self.muncher.x, self.muncher.y)
        swapped = (
            (self.player.x, self.player.y) == old_muncher
            and (self.muncher.x, self.muncher.y) == old_player
        )
        close = (
            self._has("longue vue")
            and self.power <= 0
            and abs(self.player.x - self.muncher.x) + abs(self.player.y - self.muncher.y) <= 1
        )
        if not same and not swapped and not close:
            return
        if self.power > 0 and self.shield <= 0 and (same or swapped):
            self._lose_life("LE MUNCHER T'A MANGÉ")
            return
        self.score += 100 * self.level
        self.catches += 1
        self._after_catch()

    def tick(self):
        if self.over:
            return
        self.tick_i += 1
        if self.hint > 0:
            self.hint -= 1
        if self.grace > 0:
            self.grace -= 1
        if self.gadget_cd > 0:
            self.gadget_cd -= 1
        if self.stun > 0:
            self.stun -= 1
        if self.shield > 0:
            self.shield -= 1
        if self.ai_tp > 0:
            self.ai_tp -= 1
        if self.power > 0 and self.shield <= 0:
            self.power -= 1
            self.player.vulnerable = True
        else:
            if self.shield > 0:
                self.power = 0
            self.player.vulnerable = False

        old_player = (self.player.x, self.player.y)
        old_muncher = (self.muncher.x, self.muncher.y)
        slowed = (self.player.x, self.player.y) in self.ice and not (self._has("glace") or self._has("givre"))
        if not (slowed and self.tick_i % 2 == 0):
            if _can_step(self.player, self.maze, self.next_dir):
                _step(self.player, self.maze, self.next_dir)
            else:
                _step(self.player, self.maze, self.player.direction)

        if self.stun <= 0 and self._muncher_should_move():
            hunted = abs(self.player.x - self.muncher.x) + abs(self.player.y - self.muncher.y) <= 2
            if self.level >= 3 and self.ai_tp <= 0 and self.power <= 0 and hunted:
                dest = self._safe_cell_away((self.player.x, self.player.y))
                if dest is not None:
                    if self.level >= 5:
                        self.ice.add((self.muncher.x, self.muncher.y))
                    self.muncher.x, self.muncher.y = dest
                    self.ai_tp = 60
            else:
                step = self._choose_muncher_step((self.player.x, self.player.y))
                if step is not None and step not in self.fire:
                    dx, dy = step[0] - self.muncher.x, step[1] - self.muncher.y
                    if abs(dx) > 1:
                        dx = -1 if dx > 0 else 1
                    if abs(dy) > 1:
                        dy = 0
                    direction = (dx, dy) if (dx, dy) != (0, 0) else self.muncher.direction
                    if self.level >= 5:
                        self.ice.add((self.muncher.x, self.muncher.y))
                    if _step(self.muncher, self.maze, direction):
                        self._eat()
                        if self.level >= 6 and self.tick_i % 25 == 0:
                            self.fire.add((self.muncher.x, self.muncher.y))

        self.muncher.mouth_open = not self.muncher.mouth_open
        if self.over:
            return
        self._resolve_hit(old_player, old_muncher)
        if self.over:
            return
        if _pm().count_points(self.maze) == 0:
            self.level += 1
            self._load_maze()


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
    """Cercle de recharge du gadget, plus les icônes équipées."""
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


def draw_ghost_hunt(screen, hunt):
    """Dessine la partie et mémorise les boutons."""
    p = _pm()
    screen.fill(p.BLACK)
    p.draw_maze(screen, hunt.maze)
    for x, y in hunt.ice:
        rect = pygame.Rect(x * p.CELL_SIZE, y * p.CELL_SIZE, p.CELL_SIZE, p.CELL_SIZE)
        pygame.draw.rect(screen, (170, 220, 255), rect)
    for x, y in hunt.fire:
        rect = pygame.Rect(x * p.CELL_SIZE, y * p.CELL_SIZE, p.CELL_SIZE, p.CELL_SIZE)
        pygame.draw.rect(screen, (255, 90, 20), rect)
    hunt.muncher.draw(screen)
    hunt.player.draw(screen)
    pcx = hunt.player.x * p.CELL_SIZE + p.CELL_SIZE // 2
    pcy = hunt.player.y * p.CELL_SIZE + p.CELL_SIZE // 2
    pr = p.CELL_SIZE // 2 - 2
    if hunt.accessories:
        for slot in p.ACCESSORY_TYPES:
            acc_id = hunt.accessories.get(slot)
            if acc_id:
                p.draw_accessory_at(screen, acc_id, pcx, pcy, pr)
    p.draw_character_theme(screen, pcx, pcy, pr, hunt.theme)
    for fx in hunt.orbe_fx[:]:
        if fx.get("kind") == "zap":
            p.draw_lightning_bolt(screen, fx)
        else:
            p.draw_orbe_explosion(screen, fx)
        fx["timer"] = fx.get("timer", 0) - 1
        if fx["timer"] <= 0:
            hunt.orbe_fx.remove(fx)

    font = pygame.font.Font(None, 26)
    info = font.render(f"Prises {hunt.catches}    Vies {hunt.lives}    Niv. {hunt.level}", True, p.WHITE)
    screen.blit(info, info.get_rect(midtop=(p.WINDOW_WIDTH // 2, 8)))
    kit = "IA : " + (", ".join(hunt.ai_names()) if hunt.ai_names() else "course")
    sub = pygame.font.Font(None, 22).render(kit, True, (220, 220, 230))
    screen.blit(sub, sub.get_rect(midtop=(p.WINDOW_WIDTH // 2, 30)))
    _draw_loadout(screen, hunt, p)
    if hunt.power > 0 and not hunt.over:
        warn = pygame.font.Font(None, 36).render("FUIS !", True, (80, 160, 255))
        screen.blit(warn, warn.get_rect(midtop=(p.WINDOW_WIDTH // 2, 52)))
    elif hunt.hint > 0 and not hunt.over:
        hint = font.render("Attrape-le. Clic = gadget. Pacgomme : explosion.", True, p.YELLOW)
        screen.blit(hint, hint.get_rect(midtop=(p.WINDOW_WIDTH // 2, 52)))

    hunt.retour = p.draw_retour_button(screen)
    hunt.rejouer = None
    if hunt.over:
        shade = pygame.Surface((p.WINDOW_WIDTH, p.WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        title = pygame.font.Font(None, 48).render(hunt.over_text, True, p.YELLOW)
        screen.blit(title, title.get_rect(center=(p.WINDOW_WIDTH // 2, p.WINDOW_HEIGHT // 2 - 70)))
        score = pygame.font.Font(None, 36).render(f"Score {hunt.score}", True, p.WHITE)
        screen.blit(score, score.get_rect(center=(p.WINDOW_WIDTH // 2, p.WINDOW_HEIGHT // 2 - 24)))
        rect = pygame.Rect(p.WINDOW_WIDTH // 2 - 110, p.WINDOW_HEIGHT // 2 + 20, 220, 52)
        pygame.draw.rect(screen, (190, 30, 50), rect, border_radius=8)
        pygame.draw.rect(screen, p.WHITE, rect, 2, border_radius=8)
        label = pygame.font.Font(None, 36).render("REJOUER", True, p.WHITE)
        screen.blit(label, label.get_rect(center=rect.center))
        hunt.rejouer = rect
        hunt.retour = p.draw_retour_button(screen)
