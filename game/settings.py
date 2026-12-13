"""Paramètres globaux : volume et touches de jeu."""
import json
import os

import pygame

SETTINGS_FILE = "pacman_settings.json"

# Codes SDL2 (valides desktop + web ; pygame.K_* peut manquer au chargement wasm)
_KEY_UP = int(getattr(pygame, "K_UP", 1073741906))
_KEY_DOWN = int(getattr(pygame, "K_DOWN", 1073741905))
_KEY_LEFT = int(getattr(pygame, "K_LEFT", 1073741904))
_KEY_RIGHT = int(getattr(pygame, "K_RIGHT", 1073741903))
_KEY_ESCAPE = int(getattr(pygame, "K_ESCAPE", 27))

DEFAULT_CONTROLS = {
    "up": _KEY_UP,
    "down": _KEY_DOWN,
    "left": _KEY_LEFT,
    "right": _KEY_RIGHT,
}

DEFAULT_SETTINGS = {
    "music_volume": 0.48,
    "sfx_volume": 0.6,
    "controls": DEFAULT_CONTROLS.copy(),
    "use_joystick": False,
    "mobile_layout": None,
}

CONTROL_LABELS = {
    "up": "Haut",
    "down": "Bas",
    "left": "Gauche",
    "right": "Droite",
}

CONTROL_ORDER = ("up", "down", "left", "right")

FORBIDDEN_BIND_KEYS = {
    _KEY_ESCAPE,
}


def _normalize_settings(data):
    if not isinstance(data, dict):
        data = {}
    music_volume = data.get("music_volume", DEFAULT_SETTINGS["music_volume"])
    sfx_volume = data.get("sfx_volume", DEFAULT_SETTINGS["sfx_volume"])
    try:
        music_volume = max(0.0, min(1.0, float(music_volume)))
    except (TypeError, ValueError):
        music_volume = DEFAULT_SETTINGS["music_volume"]
    try:
        sfx_volume = max(0.0, min(1.0, float(sfx_volume)))
    except (TypeError, ValueError):
        sfx_volume = DEFAULT_SETTINGS["sfx_volume"]
    controls = DEFAULT_CONTROLS.copy()
    raw_controls = data.get("controls", {})
    if isinstance(raw_controls, dict):
        for name in CONTROL_ORDER:
            key = raw_controls.get(name)
            if isinstance(key, int) and key > 0:
                controls[name] = key
    # Valeur lue du fichier (peut être écrasée au lancement par detect_mobile)
    use_joystick = bool(data.get("use_joystick", DEFAULT_SETTINGS["use_joystick"]))
    from game.mobile_layout import normalize_mobile_layout
    mobile_layout = normalize_mobile_layout(data.get("mobile_layout"))
    return {
        "music_volume": music_volume,
        "sfx_volume": sfx_volume,
        "controls": controls,
        "use_joystick": use_joystick,
        "mobile_layout": mobile_layout,
    }


def apply_launch_device_mode(settings):
    """Au lancement : Mobile sur téléphone/tactile, PC sinon."""
    from game.joystick_ui import detect_mobile
    if not isinstance(settings, dict):
        settings = _normalize_settings({})
    settings["use_joystick"] = detect_mobile()
    return settings


def load_settings():
    if os.path.isfile(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                settings = _normalize_settings(json.load(f))
        except (OSError, json.JSONDecodeError, TypeError):
            settings = _normalize_settings({})
    else:
        settings = _normalize_settings({})
    # Toujours le bon mode pour l'appareil dès le démarrage
    apply_launch_device_mode(settings)
    return settings


def save_settings(settings):
    normalized = _normalize_settings(settings)
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(normalized, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
    return normalized


def reset_controls(settings):
    settings["controls"] = DEFAULT_CONTROLS.copy()
    if settings.get("use_joystick"):
        from game.mobile_layout import reset_mobile_layout
        reset_mobile_layout(settings)
    return settings


def key_display_name(key_code):
    if not isinstance(key_code, int):
        return "?"
    try:
        name = pygame.key.name(key_code)
        if not name:
            return "?"
        special = {
            "up": "Flèche haut",
            "down": "Flèche bas",
            "left": "Flèche gauche",
            "right": "Flèche droite",
            "return": "Entrée",
            "space": "Espace",
        }
        return special.get(name.lower(), name.upper())
    except Exception:
        return "?"


def movement_from_key(key_code, controls):
    """Retourne (dx, dy) ou None si la touche n'est pas un déplacement."""
    if key_code == controls.get("up"):
        return (0, -1)
    if key_code == controls.get("down"):
        return (0, 1)
    if key_code == controls.get("left"):
        return (-1, 0)
    if key_code == controls.get("right"):
        return (1, 0)
    return None


def can_bind_key(key_code):
    if key_code in FORBIDDEN_BIND_KEYS:
        return False
    blocked = (
        getattr(pygame, "K_LSHIFT", 1073742049),
        getattr(pygame, "K_RSHIFT", 1073742053),
        getattr(pygame, "K_LCTRL", 1073742048),
        getattr(pygame, "K_RCTRL", 1073742052),
        getattr(pygame, "K_LALT", 1073742050),
        getattr(pygame, "K_RALT", 1073742054),
        getattr(pygame, "K_TAB", 9),
    )
    if key_code in blocked:
        return False
    return True


def apply_control_preset(settings, preset):
    if preset == "zqsd":
        settings["controls"] = {
            "up": int(getattr(pygame, "K_z", ord("z"))),
            "down": int(getattr(pygame, "K_s", ord("s"))),
            "left": int(getattr(pygame, "K_q", ord("q"))),
            "right": int(getattr(pygame, "K_d", ord("d"))),
        }
    else:
        settings["controls"] = DEFAULT_CONTROLS.copy()
    return settings


def toggle_mobile_mode(settings):
    """Bascule mode Mobile (joystick) ↔ PC (clavier)."""
    settings["use_joystick"] = not bool(settings.get("use_joystick"))
    return settings


def bind_control(settings, action, key_code):
    if action not in CONTROL_ORDER or not can_bind_key(key_code):
        return False
    for other in CONTROL_ORDER:
        if other != action and settings["controls"].get(other) == key_code:
            return False
    settings["controls"][action] = int(key_code)
    return True
