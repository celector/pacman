"""Mode Fantôme : le joueur est le fantôme et chasse le Muncher."""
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

    def __init__(self):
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
        self.hint = 40
        self.retour = None
        self.rejouer = None
        self._load_maze()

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
        if cell not in (2, 3):
            return
        self.maze[y][x] = 0
        _pm().update_maze_cell_display(self.maze, x, y, False)
        if cell == 3:
            self.power = self.POWER_FRAMES
            self.player.vulnerable = True

    def _respawn_muncher(self):
        mx, my = _open_near(self.maze, 10, 15)
        if (mx, my) == (self.player.x, self.player.y):
            mx, my = _open_near(self.maze, 1, 1)
        self.muncher.x, self.muncher.y = mx, my
        self.grace = self.GRACE_FRAMES

    def _lose_life(self, text):
        self.lives -= 1
        self.power = 0
        self.player.vulnerable = False
        if self.lives <= 0:
            self.over = True
            self.over_text = text
            return
        self._load_maze()

    def _resolve_hit(self, old_player, old_muncher):
        if self.grace > 0:
            return
        same = (self.player.x, self.player.y) == (self.muncher.x, self.muncher.y)
        swapped = (
            (self.player.x, self.player.y) == old_muncher
            and (self.muncher.x, self.muncher.y) == old_player
        )
        if not same and not swapped:
            return
        if self.power > 0:
            self._lose_life("LE MUNCHER T'A MANGÉ")
            return
        self.score += 100 * self.level
        self.catches += 1
        if self.catches % 3 == 0:
            self.level += 1
            self._load_maze()
            return
        self._respawn_muncher()

    def tick(self):
        if self.over:
            return
        self.tick_i += 1
        if self.hint > 0:
            self.hint -= 1
        if self.grace > 0:
            self.grace -= 1
        if self.power > 0:
            self.power -= 1
            self.player.vulnerable = True
        else:
            self.player.vulnerable = False

        old_player = (self.player.x, self.player.y)
        old_muncher = (self.muncher.x, self.muncher.y)

        if _can_step(self.player, self.maze, self.next_dir):
            _step(self.player, self.maze, self.next_dir)
        else:
            _step(self.player, self.maze, self.player.direction)

        if self._muncher_should_move():
            step = self._choose_muncher_step((self.player.x, self.player.y))
            if step is not None:
                dx, dy = step[0] - self.muncher.x, step[1] - self.muncher.y
                if abs(dx) > 1:
                    dx = -1 if dx > 0 else 1
                if abs(dy) > 1:
                    dy = 0
                direction = (dx, dy) if (dx, dy) != (0, 0) else self.muncher.direction
                if _step(self.muncher, self.maze, direction):
                    self._eat()

        self.muncher.mouth_open = not self.muncher.mouth_open
        if self.over:
            return
        self._resolve_hit(old_player, old_muncher)
        if self.over:
            return
        if _pm().count_points(self.maze) == 0:
            self._lose_life("IL A TOUT MANGÉ")


def draw_ghost_hunt(screen, hunt):
    """Dessine la partie et mémorise les boutons."""
    p = _pm()
    screen.fill(p.BLACK)
    p.draw_maze(screen, hunt.maze)
    hunt.muncher.draw(screen)
    hunt.player.draw(screen)

    font = pygame.font.Font(None, 28)
    info = font.render(f"Prises {hunt.catches}    Vies {hunt.lives}    Niv. {hunt.level}", True, p.WHITE)
    screen.blit(info, info.get_rect(midtop=(p.WINDOW_WIDTH // 2, 8)))
    if hunt.power > 0 and not hunt.over:
        warn = pygame.font.Font(None, 36).render("FUIS !", True, (80, 160, 255))
        screen.blit(warn, warn.get_rect(midtop=(p.WINDOW_WIDTH // 2, 36)))
    elif hunt.hint > 0 and not hunt.over:
        hint = font.render("Attrape le Muncher. Pacgomme : fuis.", True, p.YELLOW)
        screen.blit(hint, hint.get_rect(midtop=(p.WINDOW_WIDTH // 2, 36)))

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
