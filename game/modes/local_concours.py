"""Concours local : recherche d'un 2e joueur, puis partie à deux."""
import json
import math
import os
import random
import socket
import tempfile
import time
import uuid
from collections import deque

import pygame

from game.backgrounds import _draw_page_background
from game.sfx import play_ghost_eat_sfx, play_pellet_sfx, play_sfx

MAGIC = "ORBERUSH_LOCAL_v1"
UDP_PORT = 27182
HEARTBEAT_DIR = os.path.join(tempfile.gettempdir(), "orberush_concours")
PEER_TTL = 2.8
CELL = 30
GRID_W = 21
GRID_H = 21
RESPAWN_SECONDS = 3.0
INVULN_SECONDS = 2.0
POWER_SECONDS = 6.0
MODE_EQUIPE = "equipe"
MODE_CONCOURS = "concours"
EQUIPE_LIVES = 2
CONCOURS_LIVES = 3
ELIMINATED_UNTIL = 1e12

YELLOW = (40, 220, 200)
CYAN = (80, 220, 255)
BLUE = (33, 33, 255)
ORANGE = (255, 170, 50)
PINK = (95, 115, 145)
RED = (255, 40, 40)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PATH = (0, 0, 20)

_FONTS = {}
_DRAW_MUNCHER = None
_DRAW_HUNTER = None
_END_OVERLAY = None
_RETOUR_TEXT = None


def _font(size):
    font = _FONTS.get(size)
    if font is None:
        font = pygame.font.Font(None, size)
        _FONTS[size] = font
    return font


def _muncher_drawer():
    global _DRAW_MUNCHER
    if _DRAW_MUNCHER is None:
        from game.entities import draw_muncher_body
        _DRAW_MUNCHER = draw_muncher_body
    return _DRAW_MUNCHER


def _hunter_drawer():
    global _DRAW_HUNTER
    if _DRAW_HUNTER is None:
        from game.entities import draw_hunter_body
        _DRAW_HUNTER = draw_hunter_body
    return _DRAW_HUNTER


class LocalConcoursSearcher:
    def __init__(self):
        self.instance_id = uuid.uuid4().hex[:12]
        self.player_name = "Muncher"
        self.sock = None
        self.peer = None
        self.chosen_mode = None
        self.peer_mode = None
        self.match = None
        self._last_broadcast = 0.0
        self._last_heartbeat = 0.0
        self._last_full_maze = 0.0
        self._file_path = os.path.join(HEARTBEAT_DIR, f"{self.instance_id}.json")

    def start(self, player_name=""):
        self.stop()
        self.instance_id = uuid.uuid4().hex[:12]
        self.player_name = (player_name or "Muncher").strip() or "Muncher"
        self.peer = None
        self.chosen_mode = None
        self.peer_mode = None
        self.match = None
        self._file_path = os.path.join(HEARTBEAT_DIR, f"{self.instance_id}.json")
        self._last_broadcast = 0.0
        self._last_heartbeat = 0.0
        self._last_full_maze = 0.0
        os.makedirs(HEARTBEAT_DIR, exist_ok=True)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except OSError:
            pass
        self.sock.setblocking(False)
        try:
            self.sock.bind(("", UDP_PORT))
        except OSError:
            try:
                self.sock.bind(("127.0.0.1", 0))
            except OSError:
                self.sock.close()
                self.sock = None
        self._write_heartbeat()
        self._broadcast()

    def stop(self):
        self.peer = None
        self.chosen_mode = None
        self.peer_mode = None
        self.match = None
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        try:
            if os.path.isfile(self._file_path):
                os.remove(self._file_path)
        except OSError:
            pass

    def choose_mode(self, mode):
        self.chosen_mode = mode
        self._send({"type": "mode", "mode": mode})
        self._write_heartbeat()
        self._broadcast()

    def both_ready(self):
        return bool(self.peer and self.chosen_mode and self.chosen_mode == self.peer_mode)

    def is_host(self):
        if not self.peer:
            return True
        return self.instance_id < self.peer["id"]

    def start_match(self, maze_template):
        host = self.is_host()
        my_slot = 0 if host else 1
        names = [self.player_name, self.peer.get("name") or "Muncher"]
        if not host:
            names = [self.peer.get("name") or "Muncher", self.player_name]
        self._last_full_maze = 0.0
        self.match = LocalConcoursMatch(maze_template, self.chosen_mode, host, my_slot, names)
        self._send({"type": "start", "mode": self.chosen_mode})
        return self.match

    def send_input(self, direction):
        if direction is None:
            return
        dx, dy = direction
        if self.match is not None:
            self.match.set_local_dir(dx, dy)
        self._send({"type": "input", "dx": dx, "dy": dy})

    def tick(self):
        now = time.time()
        in_match = self.match is not None
        if not in_match:
            if now - self._last_heartbeat >= 0.35:
                self._write_heartbeat()
                self._last_heartbeat = now
            if now - self._last_broadcast >= 0.4:
                self._broadcast()
                self._last_broadcast = now
            self._recv_udp()
            file_peer = self._scan_files(now)
            if self.peer is None and file_peer is not None:
                self.peer = file_peer
                if file_peer.get("mode"):
                    self.peer_mode = file_peer["mode"]
            if self.peer and now - self.peer.get("seen", now) > PEER_TTL:
                self.peer = None
                self.peer_mode = None
            return self.peer

        self._recv_udp()
        if self.peer and not self.peer.get("addr") and now - self._last_broadcast >= 1.0:
            self._broadcast()
            self._last_broadcast = now
        if self.match.is_host:
            self.match.tick(now)
            self._send_state(now)
        return self.peer

    def _match_targets(self):
        addr = (self.peer or {}).get("addr")
        if addr:
            return [addr]
        return [("127.0.0.1", UDP_PORT)]

    def _send_state(self, now):
        full_maze = now - self._last_full_maze >= 1.0
        if full_maze:
            self._last_full_maze = now
        self._send(
            {"type": "state", "state": self.match.snapshot(full_maze)},
            self._match_targets(),
        )

    def _base_msg(self):
        return {
            "magic": MAGIC,
            "id": self.instance_id,
            "name": self.player_name,
            "pid": os.getpid(),
            "ts": time.time(),
            "mode": self.chosen_mode,
        }

    def _payload(self):
        msg = self._base_msg()
        msg["type"] = "hello"
        return json.dumps(msg, ensure_ascii=False).encode("utf-8")

    def _send(self, extra, targets=None):
        if self.sock is None:
            return
        msg = self._base_msg()
        msg.update(extra)
        data = json.dumps(msg, ensure_ascii=False).encode("utf-8")
        if targets is None:
            targets = [("255.255.255.255", UDP_PORT), ("127.0.0.1", UDP_PORT)]
            addr = (self.peer or {}).get("addr")
            if addr:
                targets.append(addr)
        for target in targets:
            try:
                self.sock.sendto(data, target)
            except OSError:
                pass

    def _write_heartbeat(self):
        try:
            os.makedirs(HEARTBEAT_DIR, exist_ok=True)
            with open(self._file_path, "w", encoding="utf-8") as f:
                f.write(self._payload().decode("utf-8"))
        except OSError:
            pass

    def _broadcast(self):
        self._send({"type": "hello"})

    def _handle_msg(self, info, addr=None):
        if not isinstance(info, dict) or info.get("magic") != MAGIC:
            return
        other_id = str(info.get("id") or "")
        if not other_id or other_id == self.instance_id:
            return
        msg_type = info.get("type") or "hello"
        if msg_type in ("hello", "mode", "start"):
            self.peer = {
                "id": other_id,
                "name": str(info.get("name") or "Muncher"),
                "addr": addr,
                "seen": time.time(),
                "mode": info.get("mode"),
            }
            if info.get("mode"):
                self.peer_mode = info.get("mode")
        elif msg_type == "input" and self.match is not None:
            self.match.set_remote_dir(int(info.get("dx") or 0), int(info.get("dy") or 0))
        elif msg_type == "state" and self.match is not None and not self.match.is_host:
            self.match.apply_snapshot(info.get("state") or {})

    def _recv_udp(self):
        if self.sock is None:
            return
        for _ in range(24):
            try:
                data, addr = self.sock.recvfrom(8192)
            except BlockingIOError:
                break
            except OSError:
                break
            try:
                info = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
                continue
            self._handle_msg(info, addr)

    def _scan_files(self, now):
        found = None
        try:
            names = os.listdir(HEARTBEAT_DIR)
        except OSError:
            return None
        for name in names:
            path = os.path.join(HEARTBEAT_DIR, name)
            if path == self._file_path or not name.endswith(".json"):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    info = json.load(f)
            except (OSError, json.JSONDecodeError, TypeError):
                continue
            ts = float(info.get("ts") or 0)
            if now - ts > PEER_TTL:
                try:
                    os.remove(path)
                except OSError:
                    pass
                continue
            if str(info.get("id") or "") == self.instance_id:
                continue
            found = {
                "id": str(info.get("id") or ""),
                "name": str(info.get("name") or "Muncher"),
                "addr": None,
                "seen": now,
                "mode": info.get("mode"),
            }
            if info.get("mode"):
                self.peer_mode = info.get("mode")
            break
        return found


class LocalConcoursMatch:
    def __init__(self, maze_template, mode, is_host, my_slot, names):
        self.maze = [row[:] for row in maze_template]
        self.mode = mode
        self.is_host = is_host
        self.my_slot = my_slot
        self.won = False
        self.lost = False
        self.team_lives = EQUIPE_LIVES
        start_lives = EQUIPE_LIVES if mode == MODE_EQUIPE else CONCOURS_LIVES
        spawns = _find_spawns(self.maze)
        self.players = []
        colors = (YELLOW, CYAN)
        for i in range(2):
            sx, sy = spawns[i]
            self.players.append({
                "x": sx, "y": sy, "sx": sx, "sy": sy,
                "dx": 0, "dy": 0, "ndx": 0, "ndy": 0,
                "score": 0, "pellets": 0, "lives": start_lives,
                "dead_until": 0.0, "invuln_until": 0.0,
                "name": names[i] if i < len(names) else f"J{i+1}",
                "color": colors[i],
            })
        self.ghosts = []
        # Rôles distincts : un chasseur par joueur + un embusqueur agressif
        ghost_specs = (
            (10, 9, BLUE, "chase0"),
            (11, 9, ORANGE, "chase1"),
            (9, 9, PINK, "ambush"),
        )
        for gx, gy, color, role in ghost_specs:
            if _can_walk(self.maze, gx, gy):
                self.ghosts.append({
                    "x": gx, "y": gy, "sx": gx, "sy": gy,
                    "dx": 0, "dy": -1, "color": color, "role": role,
                })
        if not self.ghosts:
            gx, gy = _first_walkable(self.maze)
            self.ghosts.append({
                "x": gx, "y": gy, "sx": gx, "sy": gy,
                "dx": 1, "dy": 0, "color": BLUE, "role": "chase0",
            })
        self.vulnerable_until = 0.0
        self._board = None
        self._eaten = []

    def set_local_dir(self, dx, dy):
        p = self.players[self.my_slot]
        p["ndx"], p["ndy"] = dx, dy

    def set_remote_dir(self, dx, dy):
        other = 1 - self.my_slot
        p = self.players[other]
        p["ndx"], p["ndy"] = dx, dy

    def tick(self, now):
        if self.won or self.lost:
            return
        for p in self.players:
            if p["lives"] <= 0:
                continue
            if now < p["dead_until"]:
                continue
            if p["dead_until"] and now >= p["dead_until"]:
                p["x"], p["y"] = p["sx"], p["sy"]
                p["dx"] = p["dy"] = 0
                p["invuln_until"] = now + INVULN_SECONDS
                p["dead_until"] = 0.0
            old_p_pos = (p["x"], p["y"])
            _move_actor(p, self.maze)
            p["_prev_pos"] = old_p_pos
            cell = self.maze[p["y"]][p["x"]]
            if cell == 2 or cell == 3:
                self.maze[p["y"]][p["x"]] = 0
                self._eaten.append((p["x"], p["y"]))
                self._erase_cell(p["x"], p["y"])
                p["score"] += 50 if cell == 3 else 10
                p["pellets"] += 1
                if cell == 3:
                    self.vulnerable_until = now + POWER_SECONDS
                    play_sfx("orbe_blast", min_interval_ms=100)
                else:
                    play_pellet_sfx()
        living = [p for p in self.players if p["lives"] > 0 and now >= p["dead_until"]]
        vuln = now < self.vulnerable_until
        for g in self.ghosts:
            old_g_pos = (g["x"], g["y"])
            target, lead = _ghost_hunt_target(g, living, self.players)
            if vuln and target:
                _flee_ghost(g, self.maze, target)
            else:
                _chase_ghost(g, self.maze, target, lead=lead)
            for p in living:
                if p["lives"] <= 0 or now < p["dead_until"]:
                    continue
                same = g["x"] == p["x"] and g["y"] == p["y"]
                swapped = (p["x"], p["y"]) == old_g_pos and (g["x"], g["y"]) == p.get("_prev_pos")
                if same or swapped:
                    if now < p["invuln_until"]:
                        continue
                    if vuln:
                        p["score"] += 200
                        g["x"], g["y"] = g["sx"], g["sy"]
                        play_ghost_eat_sfx()
                    else:
                        self._kill_player(p, now)
        self._check_end()

    def _kill_player(self, player, now):
        play_sfx("arena_ko", min_interval_ms=150)
        player["dx"] = player["dy"] = 0
        player["x"], player["y"] = player["sx"], player["sy"]
        if self.mode == MODE_EQUIPE:
            self.team_lives = max(0, self.team_lives - 1)
            if self.team_lives <= 0:
                player["lives"] = 0
                player["dead_until"] = now + ELIMINATED_UNTIL
                self.lost = True
            else:
                player["dead_until"] = now + RESPAWN_SECONDS
        else:
            player["lives"] = max(0, player["lives"] - 1)
            if player["lives"] <= 0:
                player["dead_until"] = now + ELIMINATED_UNTIL
            else:
                player["dead_until"] = now + RESPAWN_SECONDS

    def _check_end(self):
        if self.lost:
            return
        maze_empty = _remaining_points(self.maze) == 0
        if self.mode == MODE_EQUIPE:
            if maze_empty:
                self.won = True
            return
        both_out = all(p["lives"] <= 0 for p in self.players)
        if maze_empty or both_out:
            self.won = True

    def board_surface(self):
        if self._board is not None:
            return self._board
        board = pygame.Surface((GRID_W * CELL, GRID_H * CELL))
        board.fill(PATH)
        maze = self.maze
        for y in range(min(GRID_H, len(maze))):
            row = maze[y]
            for x in range(min(GRID_W, len(row))):
                cell = row[x]
                if cell == 1:
                    rect = pygame.Rect(x * CELL, y * CELL, CELL, CELL)
                    pygame.draw.rect(board, (0, 0, 180), rect)
                    pygame.draw.rect(board, (0, 0, 110), rect, 1)
                elif cell == 2:
                    pygame.draw.circle(board, (255, 200, 120), (x * CELL + CELL // 2, y * CELL + CELL // 2), 3)
                elif cell == 3:
                    pygame.draw.circle(board, (255, 220, 180), (x * CELL + CELL // 2, y * CELL + CELL // 2), 8)
        self._board = board
        return board

    def _erase_cell(self, x, y):
        if self._board is None:
            return
        pygame.draw.rect(self._board, PATH, (x * CELL, y * CELL, CELL, CELL))

    def snapshot(self, full_maze=False):
        state = {
            "players": [
                {k: p[k] for k in (
                    "x", "y", "dx", "dy", "score", "pellets", "lives",
                    "dead_until", "invuln_until", "name",
                )}
                for p in self.players
            ],
            "ghosts": [{k: g[k] for k in ("x", "y", "color")} for g in self.ghosts],
            "vulnerable_until": self.vulnerable_until,
            "won": self.won,
            "lost": self.lost,
            "team_lives": self.team_lives,
            "mode": self.mode,
        }
        if full_maze:
            state["maze"] = self.maze
            self._eaten.clear()
        elif self._eaten:
            state["eaten"] = self._eaten
            self._eaten = []
        return state

    def apply_snapshot(self, state):
        if not state:
            return
        maze = state.get("maze")
        if maze:
            if maze != self.maze:
                self.maze = maze
                self._board = None
        else:
            for pos in state.get("eaten") or []:
                if not isinstance(pos, (list, tuple)) or len(pos) < 2:
                    continue
                x, y = int(pos[0]), int(pos[1])
                if 0 <= y < len(self.maze) and 0 <= x < len(self.maze[y]):
                    self.maze[y][x] = 0
                    self._erase_cell(x, y)
        for i, pdata in enumerate(state.get("players") or []):
            if i < len(self.players):
                self.players[i].update(pdata)
        ghosts = state.get("ghosts")
        if ghosts:
            self.ghosts = ghosts
        self.vulnerable_until = float(state.get("vulnerable_until") or 0)
        self.won = bool(state.get("won"))
        self.lost = bool(state.get("lost"))
        if "team_lives" in state:
            self.team_lives = int(state.get("team_lives") or 0)


def _can_walk(maze, x, y):
    if x < 0 or x >= GRID_W:
        return True
    if y < 0 or y >= GRID_H:
        return False
    return maze[y][x] != 1


def _first_walkable(maze):
    for y in range(GRID_H):
        for x in range(GRID_W):
            if maze[y][x] != 1:
                return x, y
    return 1, 1


def _find_spawns(maze):
    preferred = [(10, 15), (8, 15), (12, 15), (10, 14), (9, 15)]
    found = []
    for x, y in preferred:
        if 0 <= y < GRID_H and 0 <= x < GRID_W and maze[y][x] != 1:
            found.append((x, y))
        if len(found) == 2:
            return found
    for y in range(GRID_H - 1, -1, -1):
        for x in range(GRID_W):
            if maze[y][x] != 1 and (x, y) not in found:
                found.append((x, y))
            if len(found) == 2:
                return found
    a = _first_walkable(maze)
    return [a, a]


def _move_actor(p, maze):
    ndx, ndy = p["ndx"], p["ndy"]
    if (ndx or ndy) and _can_walk(maze, p["x"] + ndx, p["y"] + ndy):
        p["dx"], p["dy"] = ndx, ndy
    nx, ny = p["x"] + p["dx"], p["y"] + p["dy"]
    if nx < 0:
        p["x"] = GRID_W - 1
        return
    if nx >= GRID_W:
        p["x"] = 0
        return
    if _can_walk(maze, nx, ny):
        p["x"], p["y"] = nx, ny


def _wrap_x(x):
    if x < 0:
        return GRID_W - 1
    if x >= GRID_W:
        return 0
    return x


def _step_cell(x, y, dx, dy):
    nx, ny = x + dx, y + dy
    if ny < 0 or ny >= GRID_H:
        return None
    return _wrap_x(nx), ny


def _ghost_open_dirs(g, maze, allow_reverse=False):
    """Directions praticables, en évitant le demi-tour sauf si c'est la seule option."""
    cur = (g.get("dx", 0), g.get("dy", 0))
    reverse = (-cur[0], -cur[1]) if cur != (0, 0) else None
    opts = []
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if not allow_reverse and reverse is not None and d == reverse:
            continue
        nxt = _step_cell(g["x"], g["y"], d[0], d[1])
        if nxt is None:
            continue
        if _can_walk(maze, nxt[0], nxt[1]):
            opts.append(d)
    if not opts and reverse is not None:
        nxt = _step_cell(g["x"], g["y"], reverse[0], reverse[1])
        if nxt is not None and _can_walk(maze, nxt[0], nxt[1]):
            opts.append(reverse)
    return opts


def _dir_between(ax, ay, bx, by):
    if bx == _wrap_x(ax + 1) and by == ay:
        return (1, 0)
    if bx == _wrap_x(ax - 1) and by == ay:
        return (-1, 0)
    if by == ay + 1 and bx == ax:
        return (0, 1)
    if by == ay - 1 and bx == ax:
        return (0, -1)
    return None


def _bfs_next_direction(maze, sx, sy, tx, ty):
    """Premier pas du plus court chemin (BFS) vers la cible, avec wrap horizontal."""
    if (sx, sy) == (tx, ty):
        return None
    if not _can_walk(maze, tx, ty) or tx < 0 or tx >= GRID_W or ty < 0 or ty >= GRID_H:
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
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = _step_cell(cx, cy, dx, dy)
            if nxt is None or nxt in seen:
                continue
            nx, ny = nxt
            if not _can_walk(maze, nx, ny):
                continue
            seen.add(nxt)
            parent[nxt] = (cx, cy)
            q.append(nxt)
    return None


def _look_ahead(maze, x, y, dx, dy, steps=4):
    """Case devant le joueur le long de son déplacement (pour embuscade)."""
    cx, cy = x, y
    if dx == 0 and dy == 0:
        return cx, cy
    for _ in range(max(1, int(steps))):
        nxt = _step_cell(cx, cy, dx, dy)
        if nxt is None or not _can_walk(maze, nxt[0], nxt[1]):
            break
        cx, cy = nxt
    return cx, cy


def _ghost_hunt_target(ghost, living, all_players):
    """Choisit la cible et l'avance d'embuscade selon le rôle du fantôme."""
    if not living:
        return None, 0
    role = ghost.get("role") or "chase0"
    if role == "chase0" and len(all_players) > 0 and all_players[0] in living:
        return all_players[0], 0
    if role == "chase1" and len(all_players) > 1 and all_players[1] in living:
        return all_players[1], 0
    if role == "ambush":
        return _nearest(ghost, living), 4
    # Repli : poursuivre le plus proche
    return _nearest(ghost, living), 1 if role == "ambush" else 0


def _apply_ghost_step(g, maze, dx, dy):
    if dx == 0 and dy == 0:
        return
    nxt = _step_cell(g["x"], g["y"], dx, dy)
    if nxt is None:
        return
    nx, ny = nxt
    if not _can_walk(maze, nx, ny):
        return
    g["x"], g["y"] = nx, ny
    g["dx"], g["dy"] = dx, dy


def _chase_ghost(g, maze, target, lead=0):
    """Poursuite agressive : BFS vers la cible (éventuellement devant elle)."""
    if target is None:
        opts = _ghost_open_dirs(g, maze)
        if opts:
            _apply_ghost_step(g, maze, *random.choice(opts))
        return

    tx, ty = int(target["x"]), int(target["y"])
    if lead > 0:
        pdx = int(target.get("dx") or 0)
        pdy = int(target.get("dy") or 0)
        if pdx or pdy:
            tx, ty = _look_ahead(maze, tx, ty, pdx, pdy, steps=lead)

    want = _bfs_next_direction(maze, g["x"], g["y"], tx, ty)
    opts = _ghost_open_dirs(g, maze)
    if want in opts:
        _apply_ghost_step(g, maze, *want)
        return
    if want is not None:
        # BFS veut un demi-tour : l'accepter seulement si rien d'autre
        rev_opts = _ghost_open_dirs(g, maze, allow_reverse=True)
        if want in rev_opts and len(opts) == 0:
            _apply_ghost_step(g, maze, *want)
            return
    if opts:
        # Continuer tout droit si possible, sinon se rapprocher de la cible
        cur = (g.get("dx", 0), g.get("dy", 0))
        if cur in opts:
            _apply_ghost_step(g, maze, *cur)
            return

        def _dist_after(d):
            nxt = _step_cell(g["x"], g["y"], d[0], d[1])
            if nxt is None:
                return 10 ** 9
            return abs(nxt[0] - tx) + abs(nxt[1] - ty)

        opts.sort(key=_dist_after)
        _apply_ghost_step(g, maze, *opts[0])
        return
    # Dernier recours : demi-tour
    rev_opts = _ghost_open_dirs(g, maze, allow_reverse=True)
    if rev_opts:
        _apply_ghost_step(g, maze, *rev_opts[0])


def _flee_ghost(g, maze, target):
    """Fuit via BFS vers le point opposé au joueur."""
    fx = max(0, min(GRID_W - 1, g["x"] * 2 - target["x"]))
    fy = max(0, min(GRID_H - 1, g["y"] * 2 - target["y"]))
    # Chercher une case praticable autour du point opposé
    if not _can_walk(maze, fx, fy):
        best = None
        best_d = 10 ** 9
        for y in range(GRID_H):
            for x in range(GRID_W):
                if not _can_walk(maze, x, y):
                    continue
                d = abs(x - fx) + abs(y - fy)
                if d < best_d:
                    best_d = d
                    best = (x, y)
        if best is not None:
            fx, fy = best
    fake = {"x": fx, "y": fy, "dx": 0, "dy": 0}
    _chase_ghost(g, maze, fake, lead=0)


def _nearest(g, players):
    best = None
    best_d = 10 ** 9
    for p in players:
        dx = min(abs(p["x"] - g["x"]), GRID_W - abs(p["x"] - g["x"]))
        d = dx + abs(p["y"] - g["y"])
        if d < best_d:
            best_d = d
            best = p
    return best


def _remaining_points(maze):
    return sum(row.count(2) + row.count(3) for row in maze)


def draw_local_concours_search(screen, window_width, window_height, elapsed_ms, peer=None, chosen_mode=None, peer_mode=None):
    t = elapsed_ms / 1000.0
    _draw_page_background(screen, "play")
    if not peer:
        # Ondes radar subtiles pendant la recherche d'un 2e joueur
        radar = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
        rcx, rcy = window_width // 2, window_height // 2
        for i in range(4):
            r = int(((t * 80 + i * 68) % 270) + 20)
            a = int(90 * max(0.0, 1.0 - r / 290.0))
            pygame.draw.circle(radar, (95, 225, 255, a), (rcx, rcy), r, 2)
        screen.blit(radar, (0, 0))

    retour_button = pygame.Rect(10, 10, 100, 40)
    pygame.draw.rect(screen, (200, 0, 0), retour_button)
    pygame.draw.rect(screen, WHITE, retour_button, 2)
    font_retour = _font(36)
    retour_text = font_retour.render("RETOUR", True, WHITE)
    screen.blit(retour_text, retour_text.get_rect(center=retour_button.center))

    font_title = _font(48)
    title = font_title.render("CONCOURS LOCAL", True, YELLOW)
    screen.blit(title, title.get_rect(center=(window_width // 2, 58)))

    equipe_button = None
    concours_button = None
    if peer:
        font_ok = _font(30)
        ok = font_ok.render(f"2e joueur trouvé : {peer.get('name', 'Joueur')}", True, (80, 255, 120))
        screen.blit(ok, ok.get_rect(center=(window_width // 2, 100)))

        font_btn = _font(32)
        bw, bh = 300, 56
        cx = window_width // 2 - bw // 2
        equipe_button = pygame.Rect(cx, 230, bw, bh)
        concours_button = pygame.Rect(cx, 330, bw, bh)
        for rect, label, mode in (
            (equipe_button, "1  ÉQUIPE", MODE_EQUIPE),
            (concours_button, "2  CONCOURS", MODE_CONCOURS),
        ):
            selected = chosen_mode == mode
            if selected:
                color = (40, 140, 70)
            elif mode == MODE_EQUIPE:
                color = (40, 80, 160)
            else:
                color = (160, 90, 20)
            pygame.draw.rect(screen, color, rect, border_radius=8)
            pygame.draw.rect(screen, YELLOW if selected else WHITE, rect, 3, border_radius=8)
            text = font_btn.render(label, True, WHITE)
            screen.blit(text, text.get_rect(center=rect.center))

        font_rule = _font(22)
        equipe_rule = font_rule.render("2 vies — 2 morts = perdu", True, (180, 190, 220))
        concours_rule = font_rule.render("3 vies — le plus de P gagne", True, (220, 190, 150))
        screen.blit(equipe_rule, equipe_rule.get_rect(center=(window_width // 2, 298)))
        screen.blit(concours_rule, concours_rule.get_rect(center=(window_width // 2, 398)))

        font_hint = _font(24)
        if chosen_mode and peer_mode and chosen_mode != peer_mode:
            hint = "L'autre joueur a choisi un autre mode..."
        elif chosen_mode:
            hint = "En attente que l'autre joueur choisisse le même mode..."
        else:
            hint = "Choisissez un mode. Même map que le solo, à 2."
        hint_s = font_hint.render(hint, True, (180, 180, 190))
        screen.blit(hint_s, hint_s.get_rect(center=(window_width // 2, 450)))
    else:
        cx, cy = window_width // 2, window_height // 2 - 20
        _draw_loading_muncher(screen, cx, cy, 54, t, 0.35 + 0.32 * abs(math.sin(t * 8)))
        dots = int(t * 2.4) % 4
        font_status = _font(32)
        status = font_status.render("Recherche d'un 2e joueur lancée" + "." * dots, True, (230, 230, 230))
        screen.blit(status, status.get_rect(center=(window_width // 2, cy + 100)))
        bar_w, bar_h = 280, 14
        bar = pygame.Rect(window_width // 2 - bar_w // 2, cy + 170, bar_w, bar_h)
        pygame.draw.rect(screen, (40, 40, 50), bar, border_radius=7)
        fill_w = int((0.15 + 0.7 * ((t * 0.55) % 1.0)) * (bar_w - 4))
        pygame.draw.rect(screen, YELLOW, pygame.Rect(bar.x + 2, bar.y + 2, max(8, fill_w), bar_h - 4), border_radius=6)

    return {"retour": retour_button, "equipe": equipe_button, "concours": concours_button}


def draw_local_match(screen, match, now=None):
    global _END_OVERLAY, _RETOUR_TEXT
    now = now or time.time()
    screen.fill(PATH)
    screen.blit(match.board_surface(), (0, 0))
    vuln = now < match.vulnerable_until

    for g in match.ghosts:
        _draw_ghost(screen, g["x"], g["y"], BLUE if vuln else tuple(g.get("color") or BLUE))

    for p in match.players:
        remaining = p["dead_until"] - now
        if p.get("lives", 1) <= 0:
            continue
        if remaining > 0:
            _draw_respawn_timer(screen, p, remaining)
            continue
        invuln = now < p["invuln_until"]
        if invuln and int(now * 8) % 2 == 0:
            continue
        _draw_pac(screen, p["x"], p["y"], p["dx"], p["dy"], p["color"])

    font = _font(28)
    if match.mode == MODE_CONCOURS:
        y = 8
        for i, p in enumerate(match.players):
            lives = max(0, int(p.get("lives", 0)))
            line = f"{p['name']}: {int(p.get('pellets', 0))} P   {lives} vie{'s' if lives != 1 else ''}"
            color = YELLOW if i == 0 else CYAN
            screen.blit(font.render(line, True, color), (8, y))
            y += 26
    else:
        total = match.players[0]["score"] + match.players[1]["score"]
        lives = max(0, int(getattr(match, "team_lives", 0)))
        screen.blit(font.render(f"Équipe: {total}   {lives} vie{'s' if lives != 1 else ''}", True, YELLOW), (8, 8))
        names = f"{match.players[0]['name']}  +  {match.players[1]['name']}"
        screen.blit(_font(22).render(names, True, WHITE), (8, 34))

    retour = pygame.Rect(GRID_W * CELL - 108, 6, 100, 34)
    pygame.draw.rect(screen, RED, retour)
    pygame.draw.rect(screen, WHITE, retour, 2)
    if _RETOUR_TEXT is None:
        _RETOUR_TEXT = _font(28).render("RETOUR", True, WHITE)
    rt = _RETOUR_TEXT
    screen.blit(rt, rt.get_rect(center=retour.center))

    if match.lost or match.won:
        if _END_OVERLAY is None:
            _END_OVERLAY = pygame.Surface((GRID_W * CELL, 70), pygame.SRCALPHA)
            _END_OVERLAY.fill((0, 0, 0, 180))
        screen.blit(_END_OVERLAY, (0, GRID_H * CELL // 2 - 35))
        if match.lost:
            msg = "Défaite : 2 morts"
            color = RED
        elif match.mode == MODE_CONCOURS:
            a, b = int(match.players[0].get("pellets", 0)), int(match.players[1].get("pellets", 0))
            if a == b:
                msg = f"Égalité ! {a} P"
            else:
                winner = match.players[0] if a > b else match.players[1]
                msg = f"Gagnant : {winner['name']}  ({max(a, b)} P)"
            color = YELLOW
        else:
            msg = "Victoire d'équipe !"
            color = YELLOW
        ms = _font(42).render(msg, True, color)
        screen.blit(ms, ms.get_rect(center=(GRID_W * CELL // 2, GRID_H * CELL // 2)))
    return retour


def _draw_pac(screen, x, y, dx, dy, color):
    draw_muncher_body = _muncher_drawer()
    cx = x * CELL + CELL // 2
    cy = y * CELL + CELL // 2
    radius = CELL // 2 - 2
    direction = (dx, dy) if (dx, dy) != (0, 0) else (1, 0)
    draw_muncher_body(screen, cx, cy, radius, color, direction, True, BLACK)


def _draw_ghost(screen, x, y, color):
    """Même fantôme que dans les autres modes."""
    draw_hunter_body = _hunter_drawer()
    cx = x * CELL + CELL // 2
    cy = y * CELL + CELL // 2
    r = CELL // 2 - 2
    walk = pygame.time.get_ticks() / 1000.0 * 8.0 + x * 0.7 + y * 0.3
    draw_hunter_body(screen, cx, cy, r, color, walk_phase=walk)


def _draw_respawn_timer(screen, player, remaining):
    cx = player["sx"] * CELL + CELL // 2
    cy = player["sy"] * CELL + CELL // 2
    pygame.draw.circle(screen, (60, 60, 80), (cx, cy), 12, 2)
    txt = _font(26).render(str(int(math.ceil(remaining))), True, player["color"])
    screen.blit(txt, txt.get_rect(center=(cx, cy)))


def _draw_loading_muncher(screen, x, y, radius, t, mouth):
    draw_muncher_body = _muncher_drawer()
    mouth_open = abs(math.sin(t * 8)) > 0.3 if mouth is None else bool(mouth)
    draw_muncher_body(screen, x, y, radius, (40, 220, 200), (1, 0), mouth_open, (12, 8, 18))
