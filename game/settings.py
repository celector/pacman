"""Paramètres globaux : volume et touches de jeu.

Le volume (musique et effets) est le même pour tous les comptes de cet
ordinateur, et il est enregistré à part pour survivre à un redémarrage.
"""
import json
import os
import platform
import sys
import uuid

import pygame

from game.paths import user_data_dir

LEGACY_SETTINGS_FILE = "pacman_settings.json"
SOUND_FILE_NAME = "pacman_sound.json"
_BROWSER_SOUND_KEY = "eaterman.sound"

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
    "device_id": "",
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
    use_joystick = bool(data.get("use_joystick", DEFAULT_SETTINGS["use_joystick"]))
    from game.mobile_layout import normalize_mobile_layout
    mobile_layout = normalize_mobile_layout(data.get("mobile_layout"))
    device_id = data.get("device_id", "")
    if not isinstance(device_id, str):
        device_id = ""
    device_id = device_id.strip()
    return {
        "music_volume": music_volume,
        "sfx_volume": sfx_volume,
        "controls": controls,
        "use_joystick": use_joystick,
        "mobile_layout": mobile_layout,
        "device_id": device_id,
    }


def current_device_id():
    """Identifiant stable de cette machine, pour ne pas réutiliser les réglages d'un autre PC."""
    system = platform.system() or sys.platform or ""
    host = platform.node() or ""
    guid = ""
    if system == "Windows":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography"
            ) as key:
                value, _ = winreg.QueryValueEx(key, "MachineGuid")
            if isinstance(value, str):
                guid = value.strip()
        except OSError:
            guid = ""
    if not guid:
        node = uuid.getnode()
        # Bit multicast : identifiant tiré au hasard, inutile d'une session à l'autre.
        if not (node & (1 << 40)):
            guid = f"{node:012x}"
    return f"{system}|{host}|{guid}"


def resolve_settings_for_device(settings, device_id=None):
    """Garde les touches et le mode sur le même PC. Repart de zéro sur un autre.

    Le volume n'est pas décidé ici : il vient du fichier son de cet ordinateur.
    """
    if not isinstance(settings, dict):
        settings = _normalize_settings({})
    current = device_id or current_device_id()
    saved = settings.get("device_id") or ""
    if saved and saved != current:
        from game.joystick_ui import detect_mobile
        settings = _normalize_settings({})
        settings["use_joystick"] = detect_mobile()
    settings["device_id"] = current
    return settings


def settings_path():
    """Réglages de cet ordinateur, à côté des comptes."""
    return os.path.join(user_data_dir(), "pacman_settings.json")


def sound_path():
    """Volume de cet ordinateur, commun à tous les comptes."""
    return os.path.join(user_data_dir(), SOUND_FILE_NAME)


def _clamp_volume(value, default):
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return default


def _volumes_from(data):
    if not isinstance(data, dict):
        return None
    if "music_volume" not in data and "sfx_volume" not in data:
        return None
    return (
        _clamp_volume(data.get("music_volume"), DEFAULT_SETTINGS["music_volume"]),
        _clamp_volume(data.get("sfx_volume"), DEFAULT_SETTINGS["sfx_volume"]),
    )


def _browser_storage():
    if sys.platform not in ("emscripten", "wasi"):
        return None
    window = getattr(platform, "window", None)
    if window is None:
        return None
    try:
        return window.localStorage
    except Exception:
        return None


def _read_browser_sound():
    storage = _browser_storage()
    if storage is None:
        return None
    try:
        raw = storage.getItem(_BROWSER_SOUND_KEY)
    except Exception:
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _write_browser_sound(payload):
    storage = _browser_storage()
    if storage is None:
        return
    try:
        storage.setItem(_BROWSER_SOUND_KEY, json.dumps(payload))
    except Exception:
        pass


def read_saved_sound():
    """Volume déjà enregistré sur cet ordinateur, ou None."""
    path = sound_path()
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                found = _volumes_from(json.load(f))
            if found is not None:
                return found
        except (OSError, json.JSONDecodeError, TypeError):
            pass
    return _volumes_from(_read_browser_sound())


def write_saved_sound(music_volume, sfx_volume):
    """Enregistre le volume pour tout le jeu sur cet ordinateur."""
    payload = {
        "music_volume": _clamp_volume(music_volume, DEFAULT_SETTINGS["music_volume"]),
        "sfx_volume": _clamp_volume(sfx_volume, DEFAULT_SETTINGS["sfx_volume"]),
    }
    try:
        _write_json_atomic(sound_path(), payload)
    except OSError:
        pass
    _write_browser_sound(payload)
    return payload


def _write_json_atomic(path, data):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


def _read_settings_file(path):
    with open(path, encoding="utf-8") as f:
        return _normalize_settings(json.load(f))


def _apply_saved_sound(settings, kept_from_this_pc=None):
    """Pose le volume global de cet ordinateur sur les réglages."""
    saved = read_saved_sound()
    if saved is not None:
        settings["music_volume"], settings["sfx_volume"] = saved
    elif kept_from_this_pc is not None:
        settings["music_volume"], settings["sfx_volume"] = kept_from_this_pc
    write_saved_sound(settings["music_volume"], settings["sfx_volume"])
    return settings


def load_settings():
    primary = settings_path()
    path = primary if os.path.isfile(primary) else LEGACY_SETTINGS_FILE
    from_this_pc = path == primary and os.path.isfile(path)
    if os.path.isfile(path):
        try:
            settings = _read_settings_file(path)
        except (OSError, json.JSONDecodeError, TypeError):
            settings = _normalize_settings({})
    else:
        settings = _normalize_settings({})
    kept_sound = (settings["music_volume"], settings["sfx_volume"]) if from_this_pc else None
    settings = resolve_settings_for_device(settings)
    settings = _apply_saved_sound(settings, kept_sound)
    if path != primary or read_saved_sound() is None:
        save_settings(settings)
    return settings


def save_settings(settings):
    normalized = _normalize_settings(settings)
    if not normalized.get("device_id"):
        normalized["device_id"] = current_device_id()
        if isinstance(settings, dict):
            settings["device_id"] = normalized["device_id"]
    try:
        _write_json_atomic(settings_path(), normalized)
    except OSError:
        pass
    write_saved_sound(normalized["music_volume"], normalized["sfx_volume"])
    if isinstance(settings, dict):
        settings["music_volume"] = normalized["music_volume"]
        settings["sfx_volume"] = normalized["sfx_volume"]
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
