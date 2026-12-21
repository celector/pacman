"""Cadence de la partie et affichage lisse entre deux cases.

La logique reste à 10 coups par seconde (un peu plus vite selon le niveau).
L'image, elle, peut se dessiner plus souvent : le personnage glisse d'une case
à la suivante au lieu de sauter.
"""
from game.constants import BASE_FPS, CELL_SIZE

_ALPHA = 1.0
_MAX_LOGIC_FPS = 15


def logic_step_ms(level):
    """Durée d'un coup de logique. Le niveau accélère le déplacement, pas l'image."""
    try:
        lvl = max(1, int(level))
    except (TypeError, ValueError):
        lvl = 1
    fps = min(BASE_FPS + (lvl - 1), _MAX_LOGIC_FPS)
    return max(1, int(round(1000 / fps)))


def set_frame_alpha(alpha):
    global _ALPHA
    try:
        _ALPHA = max(0.0, min(1.0, float(alpha)))
    except (TypeError, ValueError):
        _ALPHA = 1.0


def remember_motion(obj):
    """Mémorise la case de départ du coup, pour le glissé de l'image."""
    if obj is None:
        return
    obj.prev_x = getattr(obj, "x", 0)
    obj.prev_y = getattr(obj, "y", 0)


def render_cell(obj):
    x = float(getattr(obj, "x", 0))
    y = float(getattr(obj, "y", 0))
    px = float(getattr(obj, "prev_x", x))
    py = float(getattr(obj, "prev_y", y))
    # Téléportation, mort, nouveau niveau : on n'étire pas le dessin à travers le labyrinthe.
    if abs(x - px) > 1.01 or abs(y - py) > 1.01:
        return x, y
    return px + (x - px) * _ALPHA, py + (y - py) * _ALPHA


def render_center(obj, cell_size=None):
    cell = CELL_SIZE if cell_size is None else cell_size
    rx, ry = render_cell(obj)
    return int(round(rx * cell + cell / 2)), int(round(ry * cell + cell / 2))
