"""Joystick / D-pad virtuel (mode Mobile).

Multi-touch : un doigt tient le pad, un second peut appuyer ailleurs
sans couper le déplacement. Les 4 directions (haut, bas, gauche, droite)
sont des zones larges + stick analogique au centre.
"""

from __future__ import annotations

import math
import os
import sys

import pygame

from game.constants import WHITE, WINDOW_HEIGHT, WINDOW_WIDTH, YELLOW

# Identifiants de pointeur réservés (les doigts SDL utilisent 0, 1, 2…).
MOUSE_POINTER_ID = -1
# Moitié gauche : le pad peut apparaître sous le pouce.
JOYSTICK_ZONE_RATIO = 0.52
# Hystérésis angulaire pour le stick analogique.
DIR_HYSTERESIS = 0.18


def detect_mobile() -> bool:
    """True sur Android, iOS, Emscripten/tactile, ou si SDL signale un écran tactile."""
    if hasattr(sys, "getandroidapilevel"):
        return True
    if sys.platform in ("emscripten", "wasm", "ios"):
        return True
    if os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_ROOT"):
        return True
    if os.environ.get("PACMAN_FORCE_MOBILE", "").strip() in ("1", "true", "yes"):
        return True
    try:
        if pygame.touch.get_num_devices() > 0:
            return True
    except (AttributeError, pygame.error):
        pass
    return False


def should_use_joystick(settings) -> bool:
    """Joystick uniquement si le mode Mobile est activé (bascule écran comptes)."""
    return bool(isinstance(settings, dict) and settings.get("use_joystick"))


class VirtualJoystick:
    """D-pad 4 directions (haut/bas/gauche/droite) + stick analogique central."""

    DIR_UP = (0, -1)
    DIR_DOWN = (0, 1)
    DIR_LEFT = (-1, 0)
    DIR_RIGHT = (1, 0)

    def __init__(
        self,
        center=None,
        base_radius=72,
        knob_radius=28,
        deadzone=0.22,
        pad_size=52,
    ):
        self.base_radius = int(base_radius)
        self.knob_radius = int(knob_radius)
        self.deadzone = float(deadzone)
        self.pad_size = int(pad_size)
        self.home_center = center or (110, WINDOW_HEIGHT - 120)
        self.center = self.home_center
        self.knob_pos = self.center
        self.active = False
        self.pointer_id = None
        self.direction = (0, 0)
        self._finger_owned = False
        self._pad_rects = {}
        self._rebuild_pads()

    def _rebuild_pads(self):
        cx, cy = int(self.center[0]), int(self.center[1])
        s = self.pad_size
        gap = self.base_radius - 4
        self._pad_rects = {
            self.DIR_UP: pygame.Rect(cx - s // 2, cy - gap - s, s, s),
            self.DIR_DOWN: pygame.Rect(cx - s // 2, cy + gap, s, s),
            self.DIR_LEFT: pygame.Rect(cx - gap - s, cy - s // 2, s, s),
            self.DIR_RIGHT: pygame.Rect(cx + gap, cy - s // 2, s, s),
        }

    def reset(self):
        self.active = False
        self.pointer_id = None
        self._finger_owned = False
        self.center = self.home_center
        self.knob_pos = self.center
        self.direction = (0, 0)
        self._rebuild_pads()

    def owns(self, pointer_id) -> bool:
        return self.active and self.pointer_id == pointer_id

    def owned_by_finger(self) -> bool:
        return self.active and self._finger_owned

    def hit_test(self, pos) -> bool:
        if any(r.collidepoint(pos) for r in self._pad_rects.values()):
            return True
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        r = self.base_radius + self.pad_size + 8
        return dx * dx + dy * dy <= r * r

    def in_activation_zone(self, pos) -> bool:
        return pos[0] <= WINDOW_WIDTH * JOYSTICK_ZONE_RATIO

    def _clamp_center(self, pos):
        margin = self.base_radius + self.pad_size + 10
        x = max(margin, min(int(WINDOW_WIDTH * JOYSTICK_ZONE_RATIO) - 8, int(pos[0])))
        y = max(margin, min(WINDOW_HEIGHT - margin, int(pos[1])))
        return (x, y)

    def _direction_from_pads(self, pos):
        """Priorité aux boutons Haut/Bas/Gauche/Droite si le doigt est dessus."""
        for direction, rect in self._pad_rects.items():
            if rect.inflate(10, 10).collidepoint(pos):
                return direction
        return None

    def start(self, pos, pointer_id=MOUSE_POINTER_ID, from_finger=False) -> bool:
        if self.active:
            return False
        if self.hit_test(pos):
            pass
        elif self.in_activation_zone(pos):
            self.center = self._clamp_center(pos)
            self._rebuild_pads()
        else:
            return False
        self.active = True
        self.pointer_id = pointer_id
        self._finger_owned = bool(from_finger)
        self._update(pos)
        return True

    def move(self, pos, pointer_id=MOUSE_POINTER_ID) -> bool:
        if not self.owns(pointer_id):
            return False
        self._update(pos)
        return True

    def end(self, pointer_id=MOUSE_POINTER_ID) -> bool:
        if not self.owns(pointer_id):
            return False
        self.reset()
        return True

    def _cardinal_from_vector(self, dx, dy, prev):
        dist = math.hypot(dx, dy)
        if dist <= 1e-6:
            return (0, 0)
        nx, ny = dx / dist, dy / dist
        candidates = (
            (self.DIR_RIGHT, nx),
            (self.DIR_DOWN, ny),
            (self.DIR_LEFT, -nx),
            (self.DIR_UP, -ny),
        )
        best_dir, best_score = max(candidates, key=lambda c: c[1])
        if prev and prev != (0, 0):
            prev_score = next((s for d, s in candidates if d == prev), -1.0)
            if prev_score + DIR_HYSTERESIS >= best_score:
                return prev
        return best_dir

    def _update(self, pos):
        pad_dir = self._direction_from_pads(pos)
        if pad_dir is not None:
            self.direction = pad_dir
            max_r = float(self.base_radius - 6)
            self.knob_pos = (
                self.center[0] + pad_dir[0] * max_r,
                self.center[1] + pad_dir[1] * max_r,
            )
            return

        dx = float(pos[0] - self.center[0])
        dy = float(pos[1] - self.center[1])
        dist = math.hypot(dx, dy)
        max_r = float(self.base_radius - 6)
        if dist > max_r > 0:
            scale = max_r / dist
            dx *= scale
            dy *= scale
            dist = max_r
        self.knob_pos = (self.center[0] + dx, self.center[1] + dy)
        if dist < self.deadzone * self.base_radius:
            self.direction = (0, 0)
            return
        self.direction = self._cardinal_from_vector(dx, dy, self.direction)

    def get_direction(self):
        if self.direction == (0, 0):
            return None
        return self.direction

    def set_from_direction(self, dx, dy):
        """Place le stick selon une direction clavier (ex. droite → (1, 0))."""
        if self.active:
            return
        dx = int(dx or 0)
        dy = int(dy or 0)
        if dx == 0 and dy == 0:
            self.knob_pos = self.center
            self.direction = (0, 0)
            return
        if abs(dx) >= abs(dy):
            dx, dy = (1 if dx > 0 else -1, 0)
        else:
            dx, dy = (0, 1 if dy > 0 else -1)
        max_r = float(self.base_radius - 6)
        self.direction = (dx, dy)
        self.knob_pos = (self.center[0] + dx * max_r, self.center[1] + dy * max_r)

    def sync_from_keys(self, controls):
        """Suit les touches de déplacement tant qu'on ne tient pas le stick."""
        if self.active:
            return
        keys = pygame.key.get_pressed()
        dx = dy = 0
        for action, delta in (
            ("left", self.DIR_LEFT),
            ("right", self.DIR_RIGHT),
            ("up", self.DIR_UP),
            ("down", self.DIR_DOWN),
        ):
            code = controls.get(action) if isinstance(controls, dict) else None
            if not isinstance(code, int):
                continue
            try:
                pressed = bool(keys[code])
            except (IndexError, TypeError, KeyError):
                pressed = False
            if pressed:
                dx += delta[0]
                dy += delta[1]
        self.set_from_direction(dx, dy)

    def _draw_pad_button(self, screen, rect, direction, lit):
        fill = (255, 220, 40, 220) if lit else (30, 40, 55, 170)
        border = YELLOW if lit else (120, 190, 255)
        surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(surf, fill, surf.get_rect(), border_radius=10)
        pygame.draw.rect(surf, (*border, 230), surf.get_rect(), 2, border_radius=10)
        cx, cy = rect.width // 2, rect.height // 2
        dx, dy = direction
        tip = (cx + dx * 14, cy + dy * 14)
        left = (cx - dy * 10 - dx * 6, cy + dx * 10 - dy * 6)
        right = (cx + dy * 10 - dx * 6, cy - dx * 10 - dy * 6)
        pygame.draw.polygon(surf, WHITE if lit else (230, 240, 255), [tip, left, right])
        screen.blit(surf, rect.topleft)

    def draw(self, screen):
        cx, cy = int(self.center[0]), int(self.center[1])
        overlay = pygame.Surface(
            (self.base_radius * 2 + 8, self.base_radius * 2 + 8), pygame.SRCALPHA
        )
        ox = self.base_radius + 4
        oy = self.base_radius + 4
        pygame.draw.circle(overlay, (20, 28, 40, 140), (ox, oy), self.base_radius)
        pygame.draw.circle(overlay, (90, 200, 255, 180), (ox, oy), self.base_radius, 2)
        screen.blit(overlay, (cx - ox, cy - oy))

        for direction, rect in self._pad_rects.items():
            self._draw_pad_button(screen, rect, direction, self.direction == direction)

        kx, ky = int(self.knob_pos[0]), int(self.knob_pos[1])
        lit = self.direction != (0, 0)
        color = YELLOW if lit else (220, 230, 245)
        pygame.draw.circle(screen, (10, 12, 18), (kx + 2, ky + 3), self.knob_radius)
        pygame.draw.circle(screen, color, (kx, ky), self.knob_radius)
        pygame.draw.circle(screen, WHITE, (kx, ky), self.knob_radius, 2)


def finger_to_screen(event):
    """Convertit les coords normalisées FINGER* en pixels fenêtre."""
    return (int(event.x * WINDOW_WIDTH), int(event.y * WINDOW_HEIGHT))
