"""Sac de valeurs partagé entre la boucle et un écran."""


class ScreenFrame:
    pass


class MazeStepDone(Exception):
    """Le coup de labyrinthe s'arrête ici (étage créatif suivant)."""
