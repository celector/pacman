"""Joystick virtuel (mode Mobile depuis l'écran des comptes).

Gère correctement le multi-touch : un doigt tient le stick, un second
peut appuyer ailleurs sans couper le déplacement.
"""

from __future__ import annotations

import math
import os
import sys

import pygame

from game.constants import WINDOW_HEIGHT, WINDOW_WIDTH
from game.mobile_layout import draw_joystick_widget, joystick_knob_radius, layout_from_settings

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
    """Joystick uniquement si le mode Mobile est activé (bascule écran comptes)."""
    return bool(isinstance(settings, dict) and settings.get("use_joystick"))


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

    def apply_layout(self, layout_or_settings):
        """Applique le layout mobile (dict layout ou settings complets)."""
        if isinstance(layout_or_settings, dict) and "joystick_x" in layout_or_settings:
            layout = layout_or_settings
        else:
            layout = layout_from_settings(layout_or_settings)
        self.base_radius = int(layout["joystick_radius"])
        self.knob_radius = joystick_knob_radius(self.base_radius)
        self.home_center = (int(layout["joystick_x"]), int(layout["joystick_y"]))
        if not self.active:
            self.center = self.home_center
            self.knob_pos = self.center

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
        """Zone du côté du stick (home) pour apparaître sous le pouce."""
        if self.home_center[0] <= WINDOW_WIDTH * 0.5:
            return pos[0] <= max(WINDOW_WIDTH * JOYSTICK_ZONE_RATIO, self.home_center[0] + self.base_radius * 2)
        return pos[0] >= min(WINDOW_WIDTH * (1 - JOYSTICK_ZONE_RATIO), self.home_center[0] - self.base_radius * 2)

    def _clamp_center(self, pos):
        margin = self.base_radius + 8
        if self.home_center[0] <= WINDOW_WIDTH * 0.5:
            x_max = max(margin + 1, int(max(WINDOW_WIDTH * JOYSTICK_ZONE_RATIO, self.home_center[0] + self.base_radius * 2)) - margin)
            x = max(margin, min(x_max, int(pos[0])))
        else:
            x_min = min(WINDOW_WIDTH - margin - 1, int(min(WINDOW_WIDTH * (1 - JOYSTICK_ZONE_RATIO), self.home_center[0] - self.base_radius * 2)) + margin)
            x = max(x_min, min(WINDOW_WIDTH - margin, int(pos[0])))
        y = max(margin, min(WINDOW_HEIGHT - margin, int(pos[1])))
        return (x, y)

    def start(self, pos, pointer_id=MOUSE_POINTER_ID, from_finger=False) -> bool:
        if self.active:
            # Un second doigt / clic ne vole pas le stick déjà tenu.
            return False
        # Prendre le stick existant : ne pas le coller sous le doigt / la souris
        hdx = pos[0] - self.home_center[0]
        hdy = pos[1] - self.home_center[1]
        near_home = hdx * hdx + hdy * hdy <= (self.base_radius + 28) ** 2
        if near_home or self.hit_test(pos):
            self.center = self.home_center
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
        lit = self.direction != (0, 0)
        draw_joystick_widget(screen, self.center, self.base_radius, self.knob_pos, lit=lit)


def finger_to_screen(event):
    """Convertit les coords normalisées FINGER* en pixels fenêtre."""
    return (int(event.x * WINDOW_WIDTH), int(event.y * WINDOW_HEIGHT))

