"""Écrans du jeu. Chaque fichier dessine une famille d'écrans."""
from game.screens.draw_dispatch import draw_frame
from game.screens.maze_play import step_maze

__all__ = ["draw_frame", "step_maze"]
