"""Joystick virtuel (mobile / mode forcé depuis les paramètres).

Gère correctement le multi-touch : un doigt tient le stick, un second
peut appuyer ailleurs sans couper le déplacement.
"""

from __future__ import annotations

import math
import os
import sys

import pygame

from game.constants import WHITE, WINDOW_HEIGHT, WINDOW_WIDTH, YELLOW

# Identifiants de pointeur réservés (les doigts SDL utilisent 0, 1, 2…).
MOUSE_POINTER_ID = -1
# Marge pour décider si un appui démarre le stick (moitié gauche).
JOYSTICK_ZONE_RATIO = 0.48
# Hystérésis angulaire : évite les bascules gauche/droite sur les diagonales.
DIR_HYSTERESIS = 0.22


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
    """Joystick si appareil mobile détecté, ou si forcé dans les paramètres."""
    if detect_mobile():
        return True
    if isinstance(settings, dict) and settings.get("use_joystick"):
        return True
    return False


class VirtualJoystick:
    """Pad analogique 4 directions, bas-gauche (ou sous le doigt à gauche)."""

    def __init__(
        self,
        center=None,
        base_radius=68,
        knob_radius=30,
        deadzone=0.28,
    ):
        self.base_radius = int(base_radius)
        self.knob_radius = int(knob_radius)
        self.deadzone = float(deadzone)
        self.home_center = center or (88, WINDOW_HEIGHT - 88)
        self.center = self.home_center
        self.knob_pos = self.center
        self.active = False
        self.pointer_id = None
        self.direction = (0, 0)
        self._finger_owned = False

    def reset(self):
        self.active = False
        self.pointer_id = None
        self._finger_owned = False
        self.center = self.home_center
        self.knob_pos = self.center
        self.direction = (0, 0)

    def owns(self, pointer_id) -> bool:
        return self.active and self.pointer_id == pointer_id

    def owned_by_finger(self) -> bool:
        return self.active and self._finger_owned

    def hit_test(self, pos) -> bool:
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        r = self.base_radius + 28
        return dx * dx + dy * dy <= r * r

    def in_activation_zone(self, pos) -> bool:
        """Zone gauche : permet d'apparaître sous le pouce (stick dynamique)."""
        return pos[0] <= WINDOW_WIDTH * JOYSTICK_ZONE_RATIO

    def _clamp_center(self, pos):
        margin = self.base_radius + 8
        x = max(margin, min(int(WINDOW_WIDTH * JOYSTICK_ZONE_RATIO) - margin, int(pos[0])))
        y = max(margin, min(WINDOW_HEIGHT - margin, int(pos[1])))
        return (x, y)

    def start(self, pos, pointer_id=MOUSE_POINTER_ID, from_finger=False) -> bool:
        if self.active:
            # Un second doigt / clic ne vole pas le stick déjà tenu.
            return False
        if self.hit_test(pos):
            pass
        elif self.in_activation_zone(pos):
            self.center = self._clamp_center(pos)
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
        """Relâche uniquement le pointeur propriétaire (jamais un autre doigt)."""
        if not self.owns(pointer_id):
            return False
        self.reset()
        return True

    def _cardinal_from_vector(self, dx, dy, prev):
        """4 directions avec hystérésis pour un déplacement stable."""
        dist = math.hypot(dx, dy)
        if dist <= 1e-6:
            return (0, 0)
        nx, ny = dx / dist, dy / dist
        # Axes cardinaux : droite, bas, gauche, haut
        candidates = (
            ((1, 0), nx),
            ((0, 1), ny),
            ((-1, 0), -nx),
            ((0, -1), -ny),
        )
        best_dir, best_score = max(candidates, key=lambda c: c[1])
        if prev and prev != (0, 0):
            prev_score = next((s for d, s in candidates if d == prev), -1.0)
            if prev_score + DIR_HYSTERESIS >= best_score:
                return prev
        return best_dir

    def _update(self, pos):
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
            ("left", (-1, 0)),
            ("right", (1, 0)),
            ("up", (0, -1)),
            ("down", (0, 1)),
        ):
            code = controls.get(action) if isinstance(controls, dict) else None
            # Les flèches ont des codes > 512 : ne pas filtrer avec len(keys).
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

    def draw(self, screen):
        cx, cy = int(self.center[0]), int(self.center[1])
        overlay = pygame.Surface(
            (self.base_radius * 2 + 8, self.base_radius * 2 + 8), pygame.SRCALPHA
        )
        ox = self.base_radius + 4
        oy = self.base_radius + 4
        pygame.draw.circle(overlay, (20, 28, 40, 150), (ox, oy), self.base_radius)
        pygame.draw.circle(overlay, (90, 200, 255, 210), (ox, oy), self.base_radius, 3)
        for ang in (0, 90, 180, 270):
            rad = math.radians(ang)
            x1 = ox + math.cos(rad) * (self.base_radius - 20)
            y1 = oy + math.sin(rad) * (self.base_radius - 20)
            x2 = ox + math.cos(rad) * (self.base_radius - 6)
            y2 = oy + math.sin(rad) * (self.base_radius - 6)
            pygame.draw.line(overlay, (255, 255, 255, 100), (x1, y1), (x2, y2), 3)
        screen.blit(overlay, (cx - ox, cy - oy))

        kx, ky = int(self.knob_pos[0]), int(self.knob_pos[1])
        lit = self.direction != (0, 0)
        color = YELLOW if lit else (220, 230, 245)
        pygame.draw.circle(screen, (10, 12, 18), (kx + 2, ky + 3), self.knob_radius)
        pygame.draw.circle(screen, color, (kx, ky), self.knob_radius)
        pygame.draw.circle(screen, WHITE, (kx, ky), self.knob_radius, 2)


def finger_to_screen(event):
    """Convertit les coords normalisées FINGER* en pixels fenêtre."""
    return (int(event.x * WINDOW_WIDTH), int(event.y * WINDOW_HEIGHT))
