"""Labyrinthes, Pacman, Ghost, IA des fantômes, thèmes et mécaniques de jeu."""

import math
import pygame
import random
from collections import deque

from game.modes.ranked_bot import RANK_TIERS, get_tier_info, ghost_chase_direction

from game.constants import (
    BASE_FPS,
    BLACK,
    BLUE,
    CELL_SIZE,
    DEFAULT_GAME_CHARACTER,
    EXIT_PORTAL_CELL,
    GHOST_ORANGE,
    GHOST_PINK,
    GRID_HEIGHT,
    GRID_WIDTH,
    ITEM_LEGACY_DISPLAY_NAMES,
    ITEM_RENAME_LEGACY,
    MUNCHER_TEAL,
    ORBE_BLAST_BASE_RADIUS,
    ORBE_DESPAWN_FRAMES,
    RED,
    SHOP_CAPACITE_ITEMS,
    TOTAL_TROPHY_COUNT,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_hunter_body,
    draw_muncher_body,
    ghost_avatar_color,
    hunter_display_color,
    is_hex_player_avatar,
    is_zombie_avatar,
)
from game.assets import (
    _maze_layer_cache,
    _rebuild_maze_layer,
    get_character_by_id,
    invalidate_maze_layer_cache,
    load_character_surface,
    update_maze_cell_display,
)
from game.catalog import (
    ACCESSORY_TYPES,
    ALL_SHAPE_SKINS,
    draw_accessory_at,
    draw_shape_skin,
    resolve_shape_skin,
)

# Labyrinthe 1 : anneaux décalés (pas la topologie arcade classique)
MAZE_1 = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,2,2,2,1,2,2,2,2,2,2,2,2,2,2,1,2,2,2,3,1],
    [1,2,1,2,1,2,1,1,1,1,2,1,1,1,2,1,2,1,2,2,1],
    [1,2,1,2,2,2,2,2,2,1,2,1,2,2,2,2,2,1,1,2,1],
    [1,2,1,1,1,1,2,1,2,1,2,1,2,1,2,1,1,1,1,2,1],
    [1,2,2,2,2,1,2,1,2,2,2,2,2,1,2,1,2,2,2,2,1],
    [1,1,1,1,2,1,2,1,1,1,0,1,1,1,2,1,2,1,1,1,1],
    [1,3,2,2,2,2,2,2,2,0,0,0,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,1,2,1,1,0,1,1,2,1,1,1,1,1,2,1],
    [1,2,2,2,2,2,1,2,0,0,0,0,0,2,1,2,2,2,2,2,1],
    [1,1,1,2,1,2,1,2,1,1,1,1,1,2,1,2,1,2,1,1,1],
    [0,0,0,2,1,2,2,2,2,2,2,2,2,2,2,2,1,2,0,0,0],
    [1,1,1,2,1,1,1,2,1,2,1,2,1,2,1,1,1,2,1,1,1],
    [1,2,2,2,2,2,2,2,1,2,1,2,1,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,2,1,2,1,2,1,2,1,2,1,2,1,1,1,2,1],
    [1,2,2,2,1,2,1,2,2,2,0,2,2,2,1,2,1,2,2,2,1],
    [1,1,1,2,1,2,1,1,1,2,1,2,1,1,1,2,1,2,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,3,1],
    [1,2,1,1,1,1,2,1,1,2,1,2,1,1,2,1,1,1,1,2,1],
    [1,3,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

MAZE_2 = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,3,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,3,1],
    [1,2,1,1,1,1,1,2,1,1,1,1,1,2,1,1,1,1,1,2,1],
    [1,2,1,0,0,0,1,2,1,0,0,0,1,2,1,0,0,0,1,2,1],
    [1,2,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,1,1],
    [0,0,0,0,1,2,1,2,2,2,0,2,2,2,1,2,1,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,0,0,0,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,0,2,0,2,1,0,0,0,1,2,0,2,0,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,0,2,0,2,0,0,0,0,0,2,0,2,0,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,0,2,0,2,1,0,0,0,1,2,0,2,0,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,0,0,0,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,1,2,1,2,2,2,0,2,2,2,1,2,1,0,0,0,0],
    [1,1,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,1,2,1,1,1,1,1,2,1,1,1,1,1,2,1],
    [1,3,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,3,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

MAZE_3 = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,3,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,3,1],
    [1,2,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,2,1],
    [1,2,2,2,1,2,2,2,1,2,1,2,1,2,2,2,1,2,2,2,1],
    [1,1,1,2,1,1,1,2,1,2,1,2,1,2,1,1,1,2,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,2,1],
    [1,2,2,2,1,2,1,2,2,2,1,2,2,2,1,2,1,2,2,2,1],
    [1,1,1,2,1,2,1,1,1,0,1,0,1,1,1,2,1,2,1,1,1],
    [0,0,1,2,1,2,1,0,0,0,0,0,0,0,1,2,1,2,1,0,0],
    [1,1,1,2,1,2,1,0,1,1,1,1,1,0,1,2,1,2,1,1,1],
    [0,0,0,2,0,2,0,0,1,0,0,0,1,0,0,2,0,2,0,0,0],
    [1,1,1,2,1,2,1,0,1,1,1,1,1,0,1,2,1,2,1,1,1],
    [0,0,1,2,1,2,1,0,0,0,0,0,0,0,1,2,1,2,1,0,0],
    [1,1,1,2,1,2,1,1,1,0,1,0,1,1,1,2,1,2,1,1,1],
    [1,2,2,2,1,2,1,2,2,2,1,2,2,2,1,2,1,2,2,2,1],
    [1,2,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,2,1,1,1,2,1,1,1,1,1,2,1,1,1,2,1,1,1],
    [1,3,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,3,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

MAZE_4 = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,3,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,3,1],
    [1,2,1,1,1,2,1,1,1,1,1,1,1,1,1,2,1,1,1,2,1],
    [1,2,1,0,1,2,1,0,0,0,0,0,0,0,1,2,1,0,1,2,1],
    [1,2,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,1,1],
    [0,0,0,0,1,2,1,2,2,2,0,2,2,2,1,2,1,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,0,0,0,1,2,1,2,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,1,0,0,0,1,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,0,2,0,2,0,0,0,0,0,2,0,2,0,0,0,0,0],
    [1,1,1,1,1,2,1,2,1,1,1,1,1,2,1,2,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,1,0,0,0,1,2,2,2,2,2,2,2,1],
    [1,1,1,1,1,2,1,2,1,0,0,0,1,2,1,2,1,1,1,1,1],
    [0,0,0,0,1,2,1,2,2,2,0,2,2,2,1,2,1,0,0,0,0],
    [1,1,1,1,1,2,1,1,1,2,1,2,1,1,1,2,1,1,1,1,1],
    [1,2,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,1,1,1,2,1,1,1,1,1,2,1,1,1,1,1,2,1],
    [1,3,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,3,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

# Utiliser seulement les 4 labyrinthes de base
MAZES = []

base_mazes = [MAZE_1, MAZE_2, MAZE_3, MAZE_4]

# Ajouter les 4 labyrinthes de base
for base_maze in base_mazes:
    MAZES.append([row[:] for row in base_maze])

def find_path_between(maze, start, target):
    """Trouve un chemin accessible entre deux points en utilisant BFS (wrap des bords inclus)."""
    if start == target:
        return [start]

    queue = [(start, [start])]
    visited = {start}
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    while queue:
        (x, y), path = queue.pop(0)

        for dx, dy in directions:
            new_x = (x + dx) % GRID_WIDTH
            new_y = (y + dy) % GRID_HEIGHT

            if maze[new_y][new_x] != 1:  # Pas un mur
                if (new_x, new_y) == target:
                    return path + [(new_x, new_y)]
                if (new_x, new_y) not in visited:
                    visited.add((new_x, new_y))
                    queue.append(((new_x, new_y), path + [(new_x, new_y)]))

    return None  # Pas de chemin trouvé

class Pacman:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.direction = (0, 0)
        self.next_direction = (0, 0)
        self.prev_x = x
        self.prev_y = y
        self.mouth_open = True
        self.mouth_angle = 0

    def _animate_mouth(self):
        self.mouth_angle += 5
        if self.mouth_angle >= 360:
            self.mouth_angle = 0
        self.mouth_open = (self.mouth_angle // 30) % 2 == 0

    def update(self, maze):
        if self.next_direction != (0, 0) and self.can_move(self.next_direction, maze):
            self.direction = self.next_direction
        if self.direction != (0, 0) and self.can_move(self.direction, maze):
            old_x, old_y = self.x, self.y
            self.x += self.direction[0]
            self.y += self.direction[1]
            if self.x < 0:
                self.x = GRID_WIDTH - 1
            elif self.x >= GRID_WIDTH:
                self.x = 0
            if self.y < 0:
                self.y = GRID_HEIGHT - 1
            elif self.y >= GRID_HEIGHT:
                self.y = 0
            # Le bord ouvre un passage seulement si la case d'arrivée n'est pas un mur.
            row = maze[self.y] if 0 <= self.y < len(maze) else None
            if row is None or not (0 <= self.x < len(row)) or row[self.x] == 1:
                self.x, self.y = old_x, old_y
        self._animate_mouth()
    
    def can_move(self, direction, maze):
        if direction == (0, 0):
            return False
        new_x = self.x + direction[0]
        new_y = self.y + direction[1]
        # Hors de la grille : le mode normal décide après coup, le multi-map change de salle.
        if new_x < 0 or new_x >= GRID_WIDTH or new_y < 0 or new_y >= GRID_HEIGHT:
            return True
        if not (0 <= new_y < len(maze) and 0 <= new_x < len(maze[new_y])):
            return False
        return maze[new_y][new_x] != 1
    
    def set_direction(self, direction):
        self.next_direction = direction
    
    def draw(self, screen, invincible=False, has_crown=False, has_longue_vue=False, has_indigestion=False, is_double_longue_vue=False, is_rainbow_critique=False, has_skin_bleu=False, has_skin_orange=False, has_skin_rose=False, has_skin_rouge=False, super_vie_active=False, game_character_id=None, accessories=None, character_theme=None):
        from game.motion import render_center
        center_x, center_y = render_center(self)
        radius = CELL_SIZE // 2 - 2
        
        # Si invincible (mais pas super vie), faire clignoter (afficher seulement 50% du temps)
        # La super vie ne fait pas clignoter
        if invincible and not super_vie_active and (pygame.time.get_ticks() // 100) % 2 == 0:
            return  # Ne pas dessiner pendant le clignotement
        
        # Couleur Pac-Man : effets → skins équipés → jaune
        if is_rainbow_critique:
            time = pygame.time.get_ticks() // 30
            r = int(127.5 * (1 + math.sin(time * 0.2)))
            g = int(127.5 * (1 + math.sin(time * 0.2 + 2.09)))
            b = int(127.5 * (1 + math.sin(time * 0.2 + 4.18)))
            pacman_color = (r, g, b)
        elif has_indigestion:
            pacman_color = (0, 255, 0)
        elif has_skin_bleu:
            pacman_color = (173, 216, 230)
        elif has_skin_orange:
            pacman_color = (255, 165, 0)
        elif has_skin_rose:
            pacman_color = (255, 192, 203)
        elif has_skin_rouge:
            pacman_color = RED
        else:
            pacman_color = YELLOW
        
        char_id = game_character_id or DEFAULT_GAME_CHARACTER
        # Skins géométriques (cercle / étoile / carré / triangle / ovale)
        base_skin_id, skin_animated = resolve_shape_skin(game_character_id)
        if base_skin_id:
            skin_color = pacman_color
            for skin in ALL_SHAPE_SKINS:
                if skin["id"] == base_skin_id:
                    if not (is_rainbow_critique or has_indigestion or has_skin_bleu or has_skin_orange or has_skin_rose or has_skin_rouge):
                        skin_color = skin["color"]
                    break
            draw_shape_skin(screen, base_skin_id, center_x, center_y, radius, skin_color, animated=skin_animated)
        elif is_zombie_avatar(char_id):
            walk = pygame.time.get_ticks() / 1000.0 * 8.0
            ghost_col = pacman_color if pacman_color != YELLOW else ghost_avatar_color(char_id)
            draw_hunter_body(screen, center_x, center_y, radius, ghost_col, walk_phase=walk)
        elif is_hex_player_avatar(char_id) or char_id == DEFAULT_GAME_CHARACTER or char_id == "char_pacman":
            # Joueur = toujours hexagone jaune (pas sprite Pac-Man)
            draw_muncher_body(
                screen, center_x, center_y, radius, pacman_color,
                self.direction if self.direction != (0, 0) else (1, 0),
                self.mouth_open, BLACK,
            )
        else:
            char_size = radius * 2
            char_surf = load_character_surface(char_id, char_size)
            used_sprite = False
            if char_surf is not None and get_character_by_id(char_id):
                angle = 0
                if self.direction == (-1, 0):
                    angle = 180
                elif self.direction == (0, -1):
                    angle = 90
                elif self.direction == (0, 1):
                    angle = -90
                sprite = pygame.transform.rotate(char_surf, angle) if angle else char_surf
                if is_rainbow_critique or has_indigestion or has_skin_bleu or has_skin_orange or has_skin_rose or has_skin_rouge:
                    tinted = sprite.copy()
                    alpha = 180 if is_rainbow_critique else 90
                    tinted.fill((*pacman_color, alpha), special_flags=pygame.BLEND_RGBA_MULT)
                    sprite = tinted
                screen.blit(sprite, sprite.get_rect(center=(center_x, center_y)))
                used_sprite = True

            if not used_sprite:
                draw_muncher_body(
                    screen, center_x, center_y, radius, pacman_color,
                    self.direction if self.direction != (0, 0) else (1, 0),
                    self.mouth_open, BLACK,
                )

        # Accessoires équipés (lunette / casquette / pistolet)
        if accessories:
            for slot in ACCESSORY_TYPES:
                acc_id = accessories.get(slot)
                if acc_id:
                    draw_accessory_at(screen, acc_id, center_x, center_y, radius)

        draw_character_theme(screen, center_x, center_y, radius, character_theme, scale=0.5)
        
        # Dessiner la couronne si on en a une
        if has_crown:
            # Couleur dorée pour la couronne
            crown_color = (255, 215, 0)  # Or
            crown_y = center_y - radius - 5
            crown_width = radius + 4
            crown_height = 8
            
            # Base de la couronne (rectangle)
            pygame.draw.rect(screen, crown_color, 
                           (center_x - crown_width // 2, crown_y, crown_width, crown_height))
            
            # Pointes de la couronne (triangles)
            num_points = 5
            point_width = crown_width // num_points
            for i in range(num_points):
                point_x = center_x - crown_width // 2 + i * point_width + point_width // 2
                point_top = crown_y - 6
                point_points = [
                    (point_x, point_top),
                    (point_x - point_width // 3, crown_y),
                    (point_x + point_width // 3, crown_y)
                ]
                pygame.draw.polygon(screen, crown_color, point_points)
        
        # Dessiner la longue vue si équipée
        if has_longue_vue:
            # Selle sur Pacman (rectangle marron sur le dos)
            selle_color = (139, 69, 19)  # Marron
            selle_width = radius + 2
            selle_height = radius // 2
            selle_x = center_x - selle_width // 2
            selle_y = center_y + radius // 3
            pygame.draw.rect(screen, selle_color, (selle_x, selle_y, selle_width, selle_height))
            pygame.draw.rect(screen, BLACK, (selle_x, selle_y, selle_width, selle_height), 1)
            
            # Lanterne (cercle jaune/orange avec lumière)
            lanterne_x = center_x
            lanterne_y = center_y - radius - 8
            lanterne_radius = 6
            # Corps de la lanterne (orange)
            pygame.draw.circle(screen, (255, 165, 0), (lanterne_x, lanterne_y), lanterne_radius)
            pygame.draw.circle(screen, BLACK, (lanterne_x, lanterne_y), lanterne_radius, 1)
            # Lumière de la lanterne (jaune clair)
            pygame.draw.circle(screen, (255, 255, 200), (lanterne_x, lanterne_y), lanterne_radius - 2)
            
            # Blocs selon la direction (1 pour simple longue vue, 4 pour double longue vue)
            if is_double_longue_vue:
                # Double longue vue : blocs dans les 4 directions
                block_positions = [
                    (self.x + 1, self.y),  # Droite
                    (self.x - 1, self.y),  # Gauche
                    (self.x, self.y + 1),  # Bas
                    (self.x, self.y - 1)   # Haut
                ]
            else:
                # Simple longue vue : bloc devant selon la direction
                block_cell_x = self.x
                block_cell_y = self.y
                if self.direction == (1, 0):  # Droite
                    block_cell_x = self.x + 1
                    block_cell_y = self.y
                elif self.direction == (-1, 0):  # Gauche
                    block_cell_x = self.x - 1
                    block_cell_y = self.y
                elif self.direction == (0, -1):  # Haut
                    block_cell_x = self.x
                    block_cell_y = self.y - 1
                elif self.direction == (0, 1):  # Bas
                    block_cell_x = self.x
                    block_cell_y = self.y + 1
                else:
                    # Par défaut, devant (droite)
                    block_cell_x = self.x + 1
                    block_cell_y = self.y
                block_positions = [(block_cell_x, block_cell_y)]
            
            # Dessiner les blocs
            block_color = (128, 128, 128)  # Gris
            for block_cell_x, block_cell_y in block_positions:
                # Gérer la téléportation aux bords
                if block_cell_x < 0:
                    block_cell_x = GRID_WIDTH - 1
                elif block_cell_x >= GRID_WIDTH:
                    block_cell_x = 0
                
                # Vérifier que le bloc est dans les limites du labyrinthe
                if 0 <= block_cell_x < GRID_WIDTH and 0 <= block_cell_y < GRID_HEIGHT:
                    block_x = block_cell_x * CELL_SIZE
                    block_y = block_cell_y * CELL_SIZE
                    
                    # Dessiner le bloc (rectangle gris)
                    block_rect = pygame.Rect(block_x, block_y, CELL_SIZE, CELL_SIZE)
                    pygame.draw.rect(screen, block_color, block_rect)
                    pygame.draw.rect(screen, BLACK, block_rect, 2)

DEATH_ANIM_DURATION = 16

def start_death_animation(pacman, *, game_over_after=False):
    """Démarre l'animation de mort à la position actuelle de Pacman."""
    direction = pacman.direction if pacman.direction != (0, 0) else (1, 0)
    return {
        "x": pacman.x,
        "y": pacman.y,
        "dir": direction,
        "timer": 0,
        "duration": DEATH_ANIM_DURATION,
        "game_over_after": game_over_after,
    }

def draw_pacman_death_animation(screen, anim):
    """Animation classique : bouche qui s'ouvre puis disparition."""
    if not anim:
        return
    duration = max(1, int(anim.get("duration") or DEATH_ANIM_DURATION))
    timer = max(0, min(duration, int(anim.get("timer") or 0)))
    progress = timer / duration
    cx = int(anim["x"]) * CELL_SIZE + CELL_SIZE // 2
    cy = int(anim["y"]) * CELL_SIZE + CELL_SIZE // 2
    base_r = CELL_SIZE // 2 - 2
    dx, dy = anim.get("dir") or (1, 0)
    if dx > 0:
        facing = 0
    elif dx < 0:
        facing = math.pi
    elif dy < 0:
        facing = -math.pi / 2
    else:
        facing = math.pi / 2

    # Phase 1 : ouverture de la bouche jusqu'à disparition du disque
    open_t = min(1.0, progress / 0.72)
    half_gap = (0.35 + open_t * (math.pi - 0.35))
    radius = base_r
    if progress > 0.72:
        shrink = 1.0 - (progress - 0.72) / 0.28
        radius = max(0, int(base_r * shrink))
        half_gap = math.pi

    if radius <= 0:
        return

    color = MUNCHER_TEAL
    # Disque avec secteur manquant (bouche)
    points = [(cx, cy)]
    steps = 28
    start = facing - half_gap
    end = facing + half_gap
    # On dessine l'arc "corps" = tout sauf la bouche
    body_start = end
    body_end = start + 2 * math.pi
    for i in range(steps + 1):
        ang = body_start + (body_end - body_start) * (i / steps)
        points.append((cx + int(math.cos(ang) * radius), cy + int(math.sin(ang) * radius)))
    if len(points) >= 3:
        pygame.draw.polygon(screen, color, points)

    # Étincelles en fin d'animation
    if progress > 0.55:
        spark_t = (progress - 0.55) / 0.45
        for i in range(6):
            ang = facing + i * (math.pi / 3) + spark_t * 1.2
            dist = int(radius + 6 + spark_t * 18)
            px = cx + int(math.cos(ang) * dist)
            py = cy + int(math.sin(ang) * dist)
            pr = max(1, int(3 * (1.0 - spark_t)))
            pygame.draw.circle(screen, (255, 220, 80), (px, py), pr)

def normalize_ghost_color(color):
    """Normalise une couleur fantôme en tuple RGB exact."""
    try:
        t = (int(color[0]), int(color[1]), int(color[2]))
    except (TypeError, ValueError, IndexError):
        return BLUE
    known = (BLUE, RED, GHOST_ORANGE, GHOST_PINK)
    if t in known:
        return t
    for kc in known:
        if all(abs(t[i] - kc[i]) <= 2 for i in range(3)):
            return kc
    return t

def ghost_ai_mode_for_color(color):
    """Mode IA réel selon la couleur."""
    c = normalize_ghost_color(color)
    if c == BLUE:
        return "wander"  # patrouille fixe seulement si custom_path (créatif)
    if c == RED:
        return "chase"
    if c == GHOST_PINK:
        return "ambush"
    if c == GHOST_ORANGE:
        return "shy"
    return "wander"

def _ghost_rel_sides(direction):
    """Devant, gauche, droite selon la direction actuelle."""
    if direction == (0, 0):
        fwd = (1, 0)
    else:
        fwd = direction
    fx, fy = fwd
    left = (-fy, fx)
    right = (fy, -fx)
    return fwd, left, right

def _ghost_step_pos(x, y, direction):
    """Prochaine case en appliquant le wrap horizontal et vertical."""
    nx = x + direction[0]
    ny = y + direction[1]
    if nx < 0:
        nx = GRID_WIDTH - 1
    elif nx >= GRID_WIDTH:
        nx = 0
    if ny < 0:
        ny = GRID_HEIGHT - 1
    elif ny >= GRID_HEIGHT:
        ny = 0
    return nx, ny

def _ghost_dir_wraps(x, direction, y=None):
    """True si ce pas traverse un bord (horizontal ou vertical)."""
    nx = x + direction[0]
    if nx < 0 or nx >= GRID_WIDTH:
        return True
    if y is not None:
        ny = y + direction[1]
        if ny < 0 or ny >= GRID_HEIGHT:
            return True
    return False

def _ghost_recent_penalty(ghost, direction):
    """Pénalise les cases récemment visitées pour casser les boucles."""
    recent = getattr(ghost, "_recent_cells", None)
    if not recent:
        return 0
    nx, ny = _ghost_step_pos(ghost.x, ghost.y, direction)
    # Plus la case est récente, plus la pénalité est forte
    penalty = 0
    n = len(recent)
    for i, cell in enumerate(recent):
        if cell == (nx, ny):
            # i=0 = plus ancien, i=n-1 = plus récent
            age = (i + 1) / n
            penalty = max(penalty, int(8 * age))
    return penalty

def _ghost_choose_junction(ghost, maze, prefer_target=None):
    """
    Règles de virage :
    - regarde devant / gauche / droite
    - 1 seule issue → la prendre
    - plusieurs → aléatoire (si cible, favorise celles qui se rapprochent)
    - demi-tour seulement si devant+gauche+droite bloqués
    - si coincé (aucune case) → (0,0) ne bouge pas
    - après un TP : ne pas le reprendre ; quitter le couloir horizontal au 1er carrefour
    - évite les cases récentes pour ne pas refaire le même circuit
    """
    fwd, left, right = _ghost_rel_sides(ghost.direction)
    open_frl = [d for d in (fwd, left, right) if ghost.can_move(d, maze)]
    cooldown = getattr(ghost, "_wrap_cooldown", 0) or 0

    # Pendant le cooldown : interdire un nouveau wrap s'il existe une autre issue
    if cooldown > 0 and open_frl:
        no_wrap = [d for d in open_frl if not _ghost_dir_wraps(ghost.x, d, ghost.y)]
        if no_wrap:
            open_frl = no_wrap
        else:
            back = (-fwd[0], -fwd[1])
            if ghost.can_move(back, maze) and not _ghost_dir_wraps(ghost.x, back, ghost.y):
                return back

    # Sur le bord : préférer entrer dans la map plutôt que re-TP
    if (ghost.x in (0, GRID_WIDTH - 1) or ghost.y in (0, GRID_HEIGHT - 1)) and open_frl:
        into_map = [d for d in open_frl if not _ghost_dir_wraps(ghost.x, d, ghost.y)]
        if into_map:
            open_frl = into_map

    # Après un TP : au premier carrefour, quitter l'axe horizontal
    if cooldown > 0:
        sides = [d for d in (left, right) if d in open_frl]
        if sides:
            # Aléatoire pondéré : éviter la case récente
            weights = [1 + max(0, 6 - _ghost_recent_penalty(ghost, d)) for d in sides]
            return random.choices(sides, weights=weights, k=1)[0]

    if len(open_frl) == 1:
        return open_frl[0]
    if len(open_frl) > 1:
        if prefer_target is not None:
            tx, ty = prefer_target

            def closer(d):
                nx, ny = _ghost_step_pos(ghost.x, ghost.y, d)
                dist = abs(nx - tx) + abs(ny - ty)
                if _ghost_dir_wraps(ghost.x, d, ghost.y):
                    dist += GRID_WIDTH
                dist += _ghost_recent_penalty(ghost, d)
                return dist

            best = min(closer(d) for d in open_frl)
            # Accepter les options proches du meilleur (variation)
            good = [d for d in open_frl if closer(d) <= best + 1]
            return random.choice(good)

        # Errance : aléatoire, en évitant les cases déjà prises récemment
        weights = []
        for d in open_frl:
            w = 4.0 - _ghost_recent_penalty(ghost, d) * 0.45
            if d == fwd:
                w *= 0.85  # un peu moins de « toujours tout droit »
            weights.append(max(0.35, w))
        return random.choices(open_frl, weights=weights, k=1)[0]

    back = (-fwd[0], -fwd[1])
    if ghost.can_move(back, maze):
        if cooldown > 0 and _ghost_dir_wraps(ghost.x, back, ghost.y):
            return (0, 0)
        return back
    return (0, 0)

def _ghost_pick_dir_toward(ghost, maze, tx, ty):
    """Vers une cible avec les règles de carrefour."""
    return _ghost_choose_junction(ghost, maze, prefer_target=(tx, ty))

def _ghost_maze_walkable(maze, x, y):
    """Case praticable (pas un mur), dans les bornes."""
    if y < 0 or y >= GRID_HEIGHT or x < 0 or x >= GRID_WIDTH:
        return False
    if y >= len(maze) or x >= len(maze[y]):
        return False
    return maze[y][x] != 1

def _ghost_dir_between(ax, ay, bx, by):
    """Direction cardinale de (ax,ay) vers (bx,by), wrap horizontal inclus."""
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if _ghost_step_pos(ax, ay, d) == (bx, by):
            return d
    return None

def _ghost_bfs_next_direction(ghost, maze, tx, ty):
    """
    Premier pas du plus court chemin (BFS) vers (tx, ty).
    Ne traverse jamais les murs. Retourne None si inaccessible.
    """
    sx, sy = ghost.x, ghost.y
    if (sx, sy) == (tx, ty):
        return (0, 0)
    if not _ghost_maze_walkable(maze, tx, ty):
        return None

    q = deque([(sx, sy)])
    seen = {(sx, sy)}
    parent = {(sx, sy): None}
    found = False
    while q:
        cx, cy = q.popleft()
        if (cx, cy) == (tx, ty):
            found = True
            break
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = _ghost_step_pos(cx, cy, d)
            if not _ghost_maze_walkable(maze, nx, ny):
                continue
            if (nx, ny) in seen:
                continue
            seen.add((nx, ny))
            parent[(nx, ny)] = (cx, cy)
            q.append((nx, ny))

    if not found:
        return None

    step = (tx, ty)
    while parent[step] is not None and parent[step] != (sx, sy):
        step = parent[step]
    if parent.get(step) != (sx, sy):
        return None
    d = _ghost_dir_between(sx, sy, step[0], step[1])
    if d is None or not ghost.can_move(d, maze):
        return None
    return d

def _ghost_pick_dir_chase_shortest(ghost, maze, tx, ty):
    """Rouge : à chaque carrefour, le chemin le plus court vers le joueur."""
    d = _ghost_bfs_next_direction(ghost, maze, tx, ty)
    if d is not None and d != (0, 0):
        return d
    return _ghost_pick_dir_toward(ghost, maze, tx, ty)

PUENTEUR_RADIUS = 5

# Poids relatif du chemin le plus court vers le joueur (plus bas = plus d'évitement)
PUENTEUR_SHORTEST_PATH_WEIGHT = 0.28

def draw_puenteur_perimeter(screen, pacman_x, pacman_y, pulse=0):
    """
    Affiche le périmètre d'action de la puenteur (losange Manhattan, rayon 5).
    Remplissage semi-transparent + bordure plus marquée.
    """
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    fill_a = 38 + int(10 * abs(math.sin(pulse * 0.12)))
    edge_a = 110 + int(30 * abs(math.sin(pulse * 0.12)))
    fill_color = (90, 200, 50, fill_a)
    edge_color = (170, 255, 80, edge_a)
    for dy in range(-PUENTEUR_RADIUS, PUENTEUR_RADIUS + 1):
        for dx in range(-PUENTEUR_RADIUS, PUENTEUR_RADIUS + 1):
            dist = abs(dx) + abs(dy)
            if dist > PUENTEUR_RADIUS:
                continue
            cx = pacman_x + dx
            cy = pacman_y + dy
            if cx < 0 or cx >= GRID_WIDTH or cy < 0 or cy >= GRID_HEIGHT:
                continue
            rect = pygame.Rect(cx * CELL_SIZE, cy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            is_edge = dist == PUENTEUR_RADIUS
            pygame.draw.rect(overlay, edge_color if is_edge else fill_color, rect)
            if is_edge:
                pygame.draw.rect(overlay, (220, 255, 140, min(200, edge_a + 40)), rect, 1)
    screen.blit(overlay, (0, 0))

def _ghost_is_red(ghost):
    """Fantôme rouge (poursuite) : immunisé à la puenteur."""
    return ghost.color == RED or getattr(ghost, "mode", None) == "chase"

def _ghost_pick_dir_puenteur_avoid(ghost, maze, tx, ty):
    """
    À un carrefour : calcule le plus court chemin vers le joueur (BFS),
    puis tire une direction en donnant moins de chances à ce chemin.
    """
    fwd, left, right = _ghost_rel_sides(ghost.direction)
    open_frl = [d for d in (fwd, left, right) if ghost.can_move(d, maze)]
    cooldown = getattr(ghost, "_wrap_cooldown", 0) or 0
    if cooldown > 0 and open_frl:
        no_wrap = [d for d in open_frl if not _ghost_dir_wraps(ghost.x, d, ghost.y)]
        if no_wrap:
            open_frl = no_wrap
    if (ghost.x in (0, GRID_WIDTH - 1) or ghost.y in (0, GRID_HEIGHT - 1)) and open_frl:
        into_map = [d for d in open_frl if not _ghost_dir_wraps(ghost.x, d, ghost.y)]
        if into_map:
            open_frl = into_map

    shortest = _ghost_bfs_next_direction(ghost, maze, tx, ty)
    if len(open_frl) == 1:
        return open_frl[0]
    if len(open_frl) > 1:
        weights = []
        for d in open_frl:
            if shortest is not None and d == shortest:
                w = PUENTEUR_SHORTEST_PATH_WEIGHT
            else:
                w = 1.0
            w -= _ghost_recent_penalty(ghost, d) * 0.08
            weights.append(max(0.08, w))
        return random.choices(open_frl, weights=weights, k=1)[0]

    back = (-fwd[0], -fwd[1])
    if ghost.can_move(back, maze):
        return back
    return (0, 0)

def _ghost_pick_dir_wander(ghost, maze):
    """Errance avec les mêmes règles de carrefour."""
    return _ghost_choose_junction(ghost, maze, prefer_target=None)

def _ghost_follow_custom_path(ghost, maze):
    """Suit strictement le chemin programmé (boucle si fermé, aller-retour si ouvert)."""
    if not ghost.path:
        return _ghost_choose_junction(ghost, maze)
    n = len(ghost.path)
    pos = (ghost.x, ghost.y)
    if n == 1:
        if pos == ghost.path[0]:
            return (0, 0)
        d = _ghost_bfs_next_direction(ghost, maze, ghost.path[0][0], ghost.path[0][1])
        return d if d is not None else _ghost_choose_junction(ghost, maze, prefer_target=ghost.path[0])

    # Chemin fermé si la dernière case rejoint la première (identique ou adjacente, wrap inclus)
    is_closed = (
        ghost.path[-1] == ghost.path[0]
        or _ghost_dir_between(ghost.path[-1][0], ghost.path[-1][1], ghost.path[0][0], ghost.path[0][1]) is not None
    )
    step_dir = getattr(ghost, "_path_step", 1)
    if step_dir not in (1, -1):
        step_dir = 1
        ghost._path_step = 1

    idx = ghost.path_index % n
    if pos == ghost.path[idx]:
        if is_closed:
            idx = (idx + 1) % n
            if ghost.path[idx] == pos and n > 2:
                idx = (idx + 1) % n
        else:
            next_idx = idx + step_dir
            if next_idx >= n:
                step_dir = -1
                next_idx = n - 2
            elif next_idx < 0:
                step_dir = 1
                next_idx = 1
            ghost._path_step = step_dir
            idx = next_idx
        ghost.path_index = idx

    target = ghost.path[ghost.path_index % n]
    if target == pos:
        return (0, 0)

    # 1) Case cible adjacente (wrap horizontal et vertical inclus) : la suivre strictement
    d = _ghost_dir_between(ghost.x, ghost.y, target[0], target[1])
    if d is not None and ghost.can_move(d, maze):
        return d

    # 2) Hors du chemin ou détour nécessaire : rejoindre la cible par BFS
    d = _ghost_bfs_next_direction(ghost, maze, target[0], target[1])
    if d is not None and ghost.can_move(d, maze):
        return d

    # 3) Si la cible est bloquée (ex: mur temporaire), inverser sur un chemin ouvert
    if not is_closed and n >= 2:
        ghost._path_step = -step_dir
        alt_idx = max(0, min(n - 1, ghost.path_index + ghost._path_step))
        alt = ghost.path[alt_idx]
        d_alt = _ghost_dir_between(ghost.x, ghost.y, alt[0], alt[1])
        if d_alt is not None and ghost.can_move(d_alt, maze):
            ghost.path_index = alt_idx
            return d_alt

    return (0, 0)

def _ghost_eject_from_wall(ghost, maze):
    """Si le fantôme est dans un mur, le place sur la case libre la plus proche."""
    if ghost.y < 0 or ghost.y >= len(maze) or ghost.x < 0 or ghost.x >= len(maze[0]):
        pass
    elif maze[ghost.y][ghost.x] != 1:
        return False
    best = None
    best_d = 10**9
    for y in range(len(maze)):
        for x in range(len(maze[0])):
            if maze[y][x] == 1:
                continue
            d = abs(x - ghost.x) + abs(y - ghost.y)
            if d < best_d:
                best_d = d
                best = (x, y)
    if best is not None:
        ghost.x, ghost.y = best
        return True
    return False

class Ghost:
    def __init__(self, x, y, color, harmless=False, hits_required=1, mode=None, custom_path=None):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.color = normalize_ghost_color(color)
        self.direction = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        self.steps = 0
        self.vulnerable = False
        self.returning = False
        self.eyes = False  # État yeux seulement (après avoir été mangé)
        self.ice_slowdown = 0  # Compteur pour ralentir le fantôme sur la glace
        self.harmless = harmless  # Si True, ce fantôme ne peut pas tuer Pacman (pour l'indigestion)
        self.flee_timer = 0  # Timer pour faire fuir le fantôme (10 secondes = 100 frames à 10 FPS)
        self.immobilized_timer = 0  # Timer pour immobiliser le fantôme (10 secondes = 100 frames à 10 FPS)
        self.hits_required = hits_required  # Nombre de "coups" nécessaires pour tuer le fantôme (par défaut 1)
        self.hits_taken = 0  # Nombre de "coups" déjà reçus
        self.orbe_despawn_timer = 0  # Disparu après mort ; réapparaît sur place à 0
        self.tir_incoming = False  # Projectile Tir en approche (meurt seulement à l'impact)
        allowed_modes = ("patrol", "chase", "ambush", "shy", "wander")
        self.custom_path = validate_ghost_custom_path(custom_path)
        if self.custom_path:
            self.mode = "patrol"
        else:
            self.mode = mode if mode in allowed_modes else ghost_ai_mode_for_color(self.color)
        # Chemin prédéfini uniquement si custom_path (créatif)
        self.path = None
        self.path_index = 0
        self._path_step = 1
        self._wrap_cooldown = 0  # après un TP : pas le reprendre / quitter le couloir
        self._recent_cells = []  # mémoire courte anti-boucle
        self._step_acc = 0
        self.prev_x = x
        self.prev_y = y

    def _take_step(self):
        """Cadence des fantômes par rapport à Pacman (1 case/frame) :
        - Yeux (retour base) : 15/15 (vitesse pleine)
        - Fantôme normal : 10/15 (~67% de Pacman, fluide et esquivable)
        - Vulnérable / en fuite : 7/15 (rattrapable après une orbe)
        - Rouge / poursuite : 5/15 (1 déplacement sur 3, esquivable)
        """
        period = 15
        if self.eyes:
            rate = 15
        elif self.flee_timer > 0 or self.vulnerable:
            rate = 7
        elif self.mode == "chase" or self.color == RED:
            rate = 5
        else:
            rate = 10
        acc = getattr(self, "_step_acc", 0) + rate
        if acc >= period:
            self._step_acc = acc - period
            return True
        self._step_acc = acc
        return False
    
    def set_path(self, maze):
        """Définit le chemin prédéfini (créatif / patrouille explicite)."""
        if self.custom_path:
            self.path = list(self.custom_path)
            self.mode = "patrol"
        elif self.mode == "patrol":
            # Pas de circuit auto fixe : errance à la place
            self.mode = "wander"
            self.path = None
            return
        else:
            return
        if not self.path:
            return
        self._path_step = 1
        if (self.x, self.y) == self.path[0]:
            self.path_index = 0
            return
        min_dist = float('inf')
        closest_index = 0
        for i, (px, py) in enumerate(self.path):
            dist = abs(px - self.x) + abs(py - self.y)
            if dist < min_dist:
                min_dist = dist
                closest_index = i
        self.path_index = closest_index
        
    def _needs_junction_decision(self, maze):
        """Décide seulement si bloqué, sans direction, ou nouveau carrefour (évite les spins)."""
        if self.direction == (0, 0) or not self.can_move(self.direction, maze):
            return True
        fwd, left, right = _ghost_rel_sides(self.direction)
        at_junction = self.can_move(left, maze) or self.can_move(right, maze)
        # Après un TP : forcer une décision dès qu'un côté s'ouvre (quitter le couloir)
        if at_junction and getattr(self, "_wrap_cooldown", 0) > 0:
            pos = (self.x, self.y)
            return getattr(self, "_last_decide_pos", None) != pos
        if not at_junction:
            return False
        pos = (self.x, self.y)
        return getattr(self, "_last_decide_pos", None) != pos

    def update(self, maze, pacman_pos=None, pacman_dir=None, puenteur_active=False):
        self.steps += 1
        _ghost_eject_from_wall(self, maze)

        if not self._take_step():
            return

        # Si en mode yeux, retourner à la base (sans traverser les murs)
        if self.eyes:
            if self._needs_junction_decision(maze):
                self.direction = _ghost_pick_dir_toward(self, maze, self.start_x, self.start_y)
                self._last_decide_pos = (self.x, self.y)
            if self.x == self.start_x and self.y == self.start_y:
                self.eyes = False
                self.vulnerable = False
                self.returning = False
                self.direction = _ghost_pick_dir_wander(self, maze)
                self._last_decide_pos = (self.x, self.y)
        # Fuite (flee / vulnérable) : s'éloigner avec les règles carrefour
        elif (self.flee_timer > 0 or self.vulnerable) and pacman_pos is not None:
            if self._needs_junction_decision(maze):
                pacman_x, pacman_y = pacman_pos
                # Cible « opposée » pour favoriser l'éloignement
                fx = self.x + (self.x - pacman_x)
                fy = self.y + (self.y - pacman_y)
                self.direction = _ghost_pick_dir_toward(self, maze, fx, fy)
                self._last_decide_pos = (self.x, self.y)
        else:
            pacman_x = pacman_y = None
            if pacman_pos is not None:
                pacman_x, pacman_y = pacman_pos
            puenteur_in_range = (
                puenteur_active
                and pacman_x is not None
                and not _ghost_is_red(self)
                and abs(pacman_x - self.x) + abs(pacman_y - self.y) <= PUENTEUR_RADIUS
            )
            # Puenteur : hors rouge, rayon 5 — évite le plus court chemin vers le joueur
            if puenteur_in_range:
                if self._needs_junction_decision(maze):
                    self.direction = _ghost_pick_dir_puenteur_avoid(
                        self, maze, pacman_x, pacman_y
                    )
                    self._last_decide_pos = (self.x, self.y)
            # Bots classés : poursuite agressive de Pacman
            elif getattr(self, "ranked_chase", False) and pacman_pos is not None:
                if self._needs_junction_decision(maze):
                    agg = getattr(self, "ranked_aggression", 0.75)
                    ghost_chase_direction(self, maze, pacman_pos, agg)
                    self._last_decide_pos = (self.x, self.y)
            # Chemin créatif uniquement : suivre strictement le chemin demandé à chaque pas
            elif self.custom_path or (self.mode == "patrol" and self.path):
                if self.path is None and self.custom_path:
                    self.set_path(maze)
                if self.path:
                    self.direction = _ghost_follow_custom_path(self, maze)
                    self._last_decide_pos = (self.x, self.y)
                else:
                    if self._needs_junction_decision(maze):
                        self.direction = _ghost_pick_dir_wander(self, maze)
                        self._last_decide_pos = (self.x, self.y)
            # ROUGE / chase : à chaque intersection, BFS vers le joueur (sans murs)
            elif self.mode == "chase" and pacman_pos is not None:
                if self._needs_junction_decision(maze):
                    self.direction = _ghost_pick_dir_chase_shortest(
                        self, maze, pacman_x, pacman_y
                    )
                    self._last_decide_pos = (self.x, self.y)
            # ROSE / ambush : vise 4 cases devant le joueur
            elif self.mode == "ambush" and pacman_pos is not None:
                if self._needs_junction_decision(maze):
                    pdx, pdy = (0, 0)
                    if pacman_dir is not None and pacman_dir != (0, 0):
                        pdx, pdy = pacman_dir
                    elif getattr(self, "_last_pacman_dir", None):
                        pdx, pdy = self._last_pacman_dir
                    if pacman_dir is not None and pacman_dir != (0, 0):
                        self._last_pacman_dir = pacman_dir
                    lead = 4
                    tx = pacman_x + pdx * lead
                    ty = pacman_y + pdy * lead
                    if GRID_WIDTH > 0:
                        tx %= GRID_WIDTH
                    ty = max(0, min(GRID_HEIGHT - 1, ty))
                    self.direction = _ghost_pick_dir_toward(self, maze, tx, ty)
                    self._last_decide_pos = (self.x, self.y)
            # ORANGE / shy : poursuit si loin, erre si près
            elif self.mode == "shy" and pacman_pos is not None:
                if self._needs_junction_decision(maze):
                    dist = abs(pacman_x - self.x) + abs(pacman_y - self.y)
                    if dist > 8:
                        self.direction = _ghost_pick_dir_toward(self, maze, pacman_x, pacman_y)
                    else:
                        self.direction = _ghost_pick_dir_wander(self, maze)
                    self._last_decide_pos = (self.x, self.y)
            else:
                if self._needs_junction_decision(maze):
                    self.direction = _ghost_pick_dir_wander(self, maze)
                    self._last_decide_pos = (self.x, self.y)

        # Direction invalide → nouveau choix ; (0,0) = coincé, on reste
        if self.direction != (0, 0) and not self.can_move(self.direction, maze):
            self.direction = _ghost_choose_junction(self, maze)
            self._last_decide_pos = (self.x, self.y)
        # Cooldown TP : ne pas enchaîner un wrap même en ligne droite (hors chemin programmé)
        if (
            not self.custom_path
            and getattr(self, "_wrap_cooldown", 0) > 0
            and self.direction != (0, 0)
            and _ghost_dir_wraps(self.x, self.direction, self.y)
        ):
            self.direction = _ghost_choose_junction(self, maze)
            self._last_decide_pos = (self.x, self.y)
        if self.direction != (0, 0) and self.can_move(self.direction, maze):
            will_wrap = _ghost_dir_wraps(self.x, self.direction, self.y)
            self.x += self.direction[0]
            self.y += self.direction[1]
            if self.x < 0:
                self.x = GRID_WIDTH - 1
            elif self.x >= GRID_WIDTH:
                self.x = 0
            if self.y < 0:
                self.y = GRID_HEIGHT - 1
            elif self.y >= GRID_HEIGHT:
                self.y = 0
            if will_wrap and not self.custom_path:
                # Assez long pour traverser + ne pas enchaîner le TP opposé
                self._wrap_cooldown = max(GRID_WIDTH, GRID_HEIGHT) + 8
                self._last_decide_pos = None  # permettre un virage au 1er carrefour
            elif self._wrap_cooldown > 0:
                self._wrap_cooldown -= 1
            # Mémoire anti-boucle
            self._recent_cells.append((self.x, self.y))
            if len(self._recent_cells) > 28:
                self._recent_cells = self._recent_cells[-28:]
            # Sécurité : ne jamais rester dans un mur
            _ghost_eject_from_wall(self, maze)
    
    def can_move(self, direction, maze):
        if direction == (0, 0):
            return False
        new_x = self.x + direction[0]
        new_y = self.y + direction[1]
        
        # Téléportation horizontale et verticale aux bords
        if new_x < 0 or new_x >= GRID_WIDTH or new_y < 0 or new_y >= GRID_HEIGHT:
            wrap_x = new_x % GRID_WIDTH
            wrap_y = new_y % GRID_HEIGHT
            return maze[wrap_y][wrap_x] != 1
        
        return maze[new_y][new_x] != 1
    
    def draw(self, screen):
        if getattr(self, "orbe_despawn_timer", 0) > 0:
            return  # invisible pendant la disparition (5 s)
        from game.motion import render_center
        center_x, center_y = render_center(self)
        radius = CELL_SIZE // 2 - 2
        
        if self.eyes:
            draw_hunter_body(screen, center_x, center_y, radius, WHITE, eyes_only=True)
        else:
            ghost_color = hunter_display_color(self.color, self.vulnerable, self.returning)
            show_eyes = not self.vulnerable or self.returning
            walk = None
            if self.direction != (0, 0) and not self.vulnerable:
                walk = pygame.time.get_ticks() / 1000.0 * 8.0 + self.x * 0.7 + self.y * 0.3
            draw_hunter_body(
                screen, center_x, center_y, radius, ghost_color,
                show_eyes=show_eyes, walk_phase=walk,
            )

def draw_maze(screen, maze, ice_tiles=None, fire_tiles=None, is_adventure_mode=False, wall_color=None, floor_color=None):
    if ice_tiles is None:
        ice_tiles = {}
    if fire_tiles is None:
        fire_tiles = {}
    layer_key = (id(maze), is_adventure_mode, wall_color, floor_color)
    if _maze_layer_cache["key"] != layer_key:
        _maze_layer_cache["surface"] = _rebuild_maze_layer(maze, is_adventure_mode, wall_color, floor_color)
        _maze_layer_cache["key"] = layer_key
    screen.blit(_maze_layer_cache["surface"], (0, 0))
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            # Dessiner les cases de feu (avant la glace pour que le feu soit visible)
            if (x, y) in fire_tiles:
                # Dessiner une case de feu (rouge-orange avec effet de flammes)
                fire_color = (255, 69, 0)  # Rouge-orange
                pygame.draw.rect(screen, fire_color, rect)
                # Dessiner des flammes animées
                center_x = x * CELL_SIZE + CELL_SIZE // 2
                center_y = y * CELL_SIZE + CELL_SIZE // 2
                # Flamme principale
                flame_points = [
                    (center_x, rect.top + 2),
                    (rect.left + 3, center_y),
                    (center_x, rect.bottom - 2),
                    (rect.right - 3, center_y),
                ]
                pygame.draw.polygon(screen, (255, 140, 0), flame_points)
                # Flamme intérieure
                inner_flame_points = [
                    (center_x, rect.top + 4),
                    (rect.left + 6, center_y),
                    (center_x, rect.bottom - 4),
                    (rect.right - 6, center_y),
                ]
                pygame.draw.polygon(screen, (255, 255, 0), inner_flame_points)
            
            # Dessiner les cases de glace
            if (x, y) in ice_tiles:
                # Dessiner une case de glace (violet avec effet gelé)
                ice_color = (148, 0, 211)  # Violet
                pygame.draw.rect(screen, ice_color, rect)
                # Dessiner un motif de glace (lignes blanches)
                pygame.draw.line(screen, (255, 255, 255), 
                               (rect.left, rect.top + CELL_SIZE // 2), 
                               (rect.right, rect.top + CELL_SIZE // 2), 1)
                pygame.draw.line(screen, (255, 255, 255), 
                               (rect.left + CELL_SIZE // 2, rect.top), 
                               (rect.left + CELL_SIZE // 2, rect.bottom), 1)
                # Dessiner des petits cristaux de glace
                for i in range(3):
                    for j in range(3):
                        if (i + j) % 2 == 0:
                            crystal_x = rect.left + i * CELL_SIZE // 3 + CELL_SIZE // 6
                            crystal_y = rect.top + j * CELL_SIZE // 3 + CELL_SIZE // 6
                            pygame.draw.circle(screen, (255, 255, 255), (crystal_x, crystal_y), 2)

def count_points(maze):
    count = 0
    for row in maze:
        count += row.count(2)  # Points normaux
        count += row.count(3)  # Pacgommes
    return count

def count_pellets(maze):
    """Pastilles jaunes uniquement (cellule 2)."""
    return sum(row.count(2) for row in maze)

def maze_has_exit_portal(maze):
    return any(EXIT_PORTAL_CELL in row for row in maze)

def place_exit_portal(maze, avoid_positions=None, preferred=None):
    """Place un portail de sortie (position créative préférée, sinon loin du joueur)."""
    if not maze or maze_has_exit_portal(maze):
        return None
    if preferred is not None:
        try:
            px, py = int(preferred[0]), int(preferred[1])
        except (TypeError, ValueError, IndexError):
            px = py = None
        if (
            px is not None and py is not None
            and 0 <= py < len(maze) and 0 <= px < len(maze[0])
            and maze[py][px] != 1
        ):
            maze[py][px] = EXIT_PORTAL_CELL
            invalidate_maze_layer_cache()
            return (px, py)
    if avoid_positions is None:
        avoid_positions = [(10, 15)]
    best = None
    best_dist = -1
    for y in range(len(maze)):
        for x in range(len(maze[0])):
            if maze[y][x] == 1:
                continue
            dist = min(abs(x - ax) + abs(y - ay) for ax, ay in avoid_positions)
            if dist > best_dist:
                best_dist = dist
                best = (x, y)
    if best is None:
        return None
    x, y = best
    maze[y][x] = EXIT_PORTAL_CELL
    invalidate_maze_layer_cache()
    return best

def walkable_neighbor_count(maze, x, y):
    n = 0
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if ny < 0 or ny >= len(maze) or nx < 0 or nx >= len(maze[0]):
            continue
        if maze[ny][nx] != 1:
            n += 1
    return n

def find_ghost_respawn_cell(maze, avoid_positions=None, far_from=None, min_distance=7):
    """Case libre loin du joueur (et des autres), avec au moins 2 sorties."""
    avoid = set(avoid_positions or [])
    if far_from is not None:
        avoid.add((int(far_from[0]), int(far_from[1])))
    scored = []
    fallback = []
    for y in range(len(maze)):
        for x in range(len(maze[0])):
            if maze[y][x] == 1 or (x, y) in avoid:
                continue
            dist = 0
            if far_from is not None:
                dist = abs(x - int(far_from[0])) + abs(y - int(far_from[1]))
            fallback.append((dist, x, y))
            if walkable_neighbor_count(maze, x, y) >= 2:
                scored.append((dist, x, y))
    pool = scored or fallback
    if not pool:
        return None
    if far_from is None:
        _, x, y = random.choice(pool)
        return (x, y)
    max_d = max(d for d, _, _ in pool)
    threshold = max(int(min_distance), int(max_d * 0.55))
    far = [(x, y) for d, x, y in pool if d >= threshold]
    if not far:
        pool.sort(reverse=True)
        far = [(x, y) for _, x, y in pool[: max(3, len(pool) // 5)]]
    return random.choice(far) if far else None


def place_ghost_far_from_player(ghost, maze, pacman, other_ghosts=None):
    """Place un fantôme sur une case éloignée du joueur. Retourne True si OK."""
    avoid = []
    for g in other_ghosts or []:
        if g is ghost:
            continue
        if ghost_is_out(g):
            continue
        avoid.append((g.x, g.y))
    cell = find_ghost_respawn_cell(
        maze,
        avoid_positions=avoid,
        far_from=(pacman.x, pacman.y) if pacman is not None else None,
    )
    if cell is None:
        return False
    ghost.x, ghost.y = cell
    return True

def ghost_is_out(ghost):
    """Fantôme mort temporairement (disparu ou yeux) — ignoré pour collisions et cibles."""
    return bool(getattr(ghost, "eyes", False) or getattr(ghost, "orbe_despawn_timer", 0) > 0)

def _open_neighbors(maze, x, y):
    """Cases praticables autour, avec passage aux bords horizontal et vertical."""
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx = (x + dx) % GRID_WIDTH
        ny = (y + dy) % GRID_HEIGHT
        if maze[ny][nx] != 1:
            yield nx, ny

def _reachable_cells(maze, x, y):
    """Cases reliées à (x, y) par un chemin sans mur."""
    if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
        return set()
    if y >= len(maze) or x >= len(maze[y]) or maze[y][x] == 1:
        return set()
    seen = {(x, y)}
    queue = [(x, y)]
    head = 0
    while head < len(queue):
        cx, cy = queue[head]
        head += 1
        for nx, ny in _open_neighbors(maze, cx, cy):
            if (nx, ny) not in seen:
                seen.add((nx, ny))
                queue.append((nx, ny))
    return seen

def best_tp_destination(maze, pacman, ghosts, fire_tiles=None):
    """Case de TP la plus sûre, sur le chemin accessible, jamais sur une pacgomme."""
    reachable = _reachable_cells(maze, pacman.x, pacman.y)
    blocked = fire_tiles or {}
    threats = []
    for ghost in ghosts or []:
        if getattr(ghost, "harmless", False) or ghost_is_out(ghost):
            continue
        if getattr(ghost, "vulnerable", False):
            continue
        gx, gy = ghost.x, ghost.y
        if 0 <= gx < GRID_WIDTH and 0 <= gy < GRID_HEIGHT:
            threats.append((gx, gy))

    danger = {}
    if threats:
        queue = list(dict.fromkeys(threats))
        for pos in queue:
            danger[pos] = 0
        head = 0
        while head < len(queue):
            x, y = queue[head]
            head += 1
            base = danger[(x, y)]
            for nx, ny in _open_neighbors(maze, x, y):
                if (nx, ny) not in danger:
                    danger[(nx, ny)] = base + 1
                    queue.append((nx, ny))

    best = None
    best_dist = -1
    fallback = None
    fallback_dist = -1
    for y in range(GRID_HEIGHT):
        row = maze[y]
        for x in range(GRID_WIDTH):
            if row[x] == 1 or row[x] == 3 or (x, y) in blocked or (x, y) not in reachable:
                continue
            if (x, y) == (pacman.x, pacman.y):
                continue
            dist = danger.get((x, y), 99)
            if dist <= 0:
                continue
            if dist >= 2 and dist > best_dist:
                best_dist = dist
                best = (x, y)
            if dist > fallback_dist:
                fallback_dist = dist
                fallback = (x, y)
    return best or fallback

def despawn_ghost_at_death(ghost):
    """Disparaît 5 s puis réapparaît loin du joueur."""
    ghost.orbe_despawn_timer = ORBE_DESPAWN_FRAMES
    ghost.eyes = False
    ghost.vulnerable = False
    ghost.returning = False

def find_nearest_tir_target(pacman, ghosts):
    """Fantôme le plus proche (ignore inoffensifs, disparus, déjà visés, orange et rose)."""
    target = None
    min_dist = float("inf")
    for ghost in ghosts:
        if getattr(ghost, "harmless", False) or ghost_is_out(ghost):
            continue
        if getattr(ghost, "tir_incoming", False):
            continue
        if ghost.color == GHOST_ORANGE or ghost.color == GHOST_PINK:
            continue
        dist = abs(ghost.x - pacman.x) + abs(ghost.y - pacman.y)
        if dist < min_dist:
            min_dist = dist
            target = ghost
    return target

def push_tir_fx(tir_fx, pacman, ghost):
    """Lance un projectile vers le fantôme ; la mort n'arrive qu'à l'impact."""
    sx = pacman.x * CELL_SIZE + CELL_SIZE // 2
    sy = pacman.y * CELL_SIZE + CELL_SIZE // 2
    ex = ghost.x * CELL_SIZE + CELL_SIZE // 2
    ey = ghost.y * CELL_SIZE + CELL_SIZE // 2
    dist = abs(ghost.x - pacman.x) + abs(ghost.y - pacman.y)
    dur = max(5, min(14, dist + 3))
    ghost.tir_incoming = True
    tir_fx.append({
        "sx": sx, "sy": sy, "ex": ex, "ey": ey,
        "timer": dur, "duration": dur,
        "target": ghost,
    })

def update_tir_fx(tir_fx, ghosts):
    """Fait suivre le projectile et tue le fantôme seulement s'il est touché à l'arrivée."""
    score_gain = 0
    for fx in tir_fx[:]:
        ghost = fx.get("target")
        # Guidage : le tir suit le fantôme jusqu'à le toucher
        if ghost is not None and ghost in ghosts and not ghost_is_out(ghost):
            fx["ex"] = ghost.x * CELL_SIZE + CELL_SIZE // 2
            fx["ey"] = ghost.y * CELL_SIZE + CELL_SIZE // 2
        fx["timer"] = fx.get("timer", 0) - 1
        if fx["timer"] > 0:
            continue
        tir_fx.remove(fx)
        if ghost is not None:
            ghost.tir_incoming = False
        # Impact : ne tue que si le fantôme est encore là (le tir l'a touché)
        if ghost is not None and ghost in ghosts and not ghost_is_out(ghost):
            despawn_ghost_at_death(ghost)
            score_gain += 300
    return score_gain

def calculate_orbe_blast_radius(capacite_items):
    """Rayon de l'onde d'orbe en cases ; la capacité Orbe+ agrandit la zone (+1 case/niveau)."""
    level = capacite_items.count("pacgum") if capacite_items else 0
    return ORBE_BLAST_BASE_RADIUS + level

def orbe_blast_pixel_radius(radius):
    """Rayon du plus grand cercle de l'animation d'orbe (en pixels)."""
    return max(28, int(radius) * CELL_SIZE)

def apply_orbe_blast(ghosts, cx, cy, radius, *, is_adventure_mode=False):
    """Tue les fantômes dans le plus grand cercle de l'animation. Retourne score, couronnes, hits, positions."""
    score_gain = 0
    crowns = 0
    killed = 0
    hit_positions = []
    cx_px = cx * CELL_SIZE + CELL_SIZE // 2
    cy_px = cy * CELL_SIZE + CELL_SIZE // 2
    max_r = orbe_blast_pixel_radius(radius)
    for ghost in ghosts:
        if getattr(ghost, "harmless", False):
            continue
        if ghost_is_out(ghost):
            continue
        gx = ghost.x * CELL_SIZE + CELL_SIZE // 2
        gy = ghost.y * CELL_SIZE + CELL_SIZE // 2
        if math.hypot(gx - cx_px, gy - cy_px) > max_r:
            continue
        ghost.hits_taken = getattr(ghost, "hits_taken", 0) + 1
        if ghost.hits_taken < getattr(ghost, "hits_required", 1):
            continue
        killed += 1
        score_gain += 200
        crowns += 1
        hit_positions.append((ghost.x, ghost.y))
        despawn_ghost_at_death(ghost)
    return score_gain, crowns, killed, hit_positions

def orbe_wave_frames(radius):
    """Images pour atteindre le bord. 10 cases mettent 1,5 s à la vitesse de base."""
    cells = max(1, int(radius))
    return max(1, int(round(1.5 * BASE_FPS * cells / 10)))


def push_orbe_fx(orbe_fx, cx, cy, radius, hit_positions=None):
    """Ajoute l'onde d'orbe. Elle met 1,5 s pour parcourir 10 cases."""
    px = cx * CELL_SIZE + CELL_SIZE // 2
    py = cy * CELL_SIZE + CELL_SIZE // 2
    frames = orbe_wave_frames(radius)
    orbe_fx.append({
        "kind": "boom",
        "px": px,
        "py": py,
        "pixel_radius": orbe_blast_pixel_radius(radius),
        "timer": frames,
        "duration": frames,
        "seen": set(),
    })
    for gx, gy in hit_positions or []:
        orbe_fx.append({
            "kind": "zap",
            "px": gx * CELL_SIZE + CELL_SIZE // 2,
            "py": gy * CELL_SIZE + CELL_SIZE // 2,
            "timer": 10,
            "duration": 10,
        })


def tick_orbe_blasts(orbe_fx, ghosts):
    """Fait avancer l'onde et tue les fantômes quand elle les atteint."""
    score_gain = 0
    crowns = 0
    killed = 0
    for fx in orbe_fx[:]:
        if fx.get("kind") == "boom":
            dur = max(1, int(fx.get("duration", 1)))
            timer = int(fx.get("timer", dur))
            progress = min(1.0, (dur - timer) / float(dur))
            reach = float(fx.get("pixel_radius", 0)) * progress
            seen = fx.setdefault("seen", set())
            cx, cy = fx["px"], fx["py"]
            for ghost in list(ghosts or []):
                gid = id(ghost)
                if gid in seen or getattr(ghost, "harmless", False) or ghost_is_out(ghost):
                    continue
                gx = ghost.x * CELL_SIZE + CELL_SIZE // 2
                gy = ghost.y * CELL_SIZE + CELL_SIZE // 2
                if math.hypot(gx - cx, gy - cy) > reach:
                    continue
                seen.add(gid)
                ghost.hits_taken = getattr(ghost, "hits_taken", 0) + 1
                if ghost.hits_taken < getattr(ghost, "hits_required", 1):
                    continue
                killed += 1
                score_gain += 200
                crowns += 1
                despawn_ghost_at_death(ghost)
                orbe_fx.append({
                    "kind": "zap",
                    "px": gx,
                    "py": gy,
                    "timer": 10,
                    "duration": 10,
                })
        fx["timer"] = int(fx.get("timer", 0)) - 1
        if fx["timer"] < 0:
            orbe_fx.remove(fx)
    return score_gain, crowns, killed

def clear_maze_collectibles(maze, is_adventure_mode=False):
    """Vide pastilles/orbes (utilisé quand le portail de sortie est atteint)."""
    for y in range(len(maze)):
        for x in range(len(maze[y])):
            if maze[y][x] in (2, 3):
                maze[y][x] = 0
                update_maze_cell_display(maze, x, y, is_adventure_mode)

def get_most_common_ghost_color(ghosts, level):
    """Détermine la couleur de fantôme la plus courante dans le niveau"""
    # Compter les couleurs des fantômes normaux (pas les inoffensifs)
    color_counts = {}
    for ghost in ghosts:
        if not ghost.harmless:
            color = ghost.color
            color_counts[color] = color_counts.get(color, 0) + 1
    
    # Si on a des fantômes, retourner la couleur la plus fréquente
    if color_counts:
        return max(color_counts, key=color_counts.get)
    
    # Sinon, déterminer la couleur selon le niveau
    if level <= 6:
        return BLUE
    elif level <= 10:
        return GHOST_ORANGE
    elif level <= 14:
        return GHOST_PINK
    else:
        return RED

def start_next_level(level, is_adventure_mode=False):
    """Initialise le niveau suivant avec un labyrinthe différent"""
    # Choisir un labyrinthe différent selon le niveau (rotation entre les 100 labyrinthes)
    maze_index = (level - 1) % len(MAZES)
    selected_maze = MAZES[maze_index]
    maze = [row[:] for row in selected_maze]
    pacman = Pacman(10, 15)
    # Augmenter le nombre de fantômes selon le niveau
    # Niveaux 1-2: 1 fantôme bleu
    # Niveaux 3-4: 2 fantômes bleus
    # Niveaux 5-6: 1 fantôme bleu, 1 fantôme orange
    # Niveaux 7-8: 2 fantômes orange
    # Niveaux 9-10: 1 fantôme orange, 1 fantôme rose
    # Niveaux 11-12: 2 fantômes roses
    # Niveaux 13-14: 1 fantôme rose, 1 fantôme rouge
    # Niveaux 15-16: 2 fantômes rouges
    ghosts = []
    VIOLET = (148, 0, 211)  # Violet pour le fantôme spécial au niveau 5 en mode aventure
    
    if level <= 2:
        # Niveaux 1-2: 1 fantôme bleu
        ghosts.append(Ghost(10, 9, BLUE))
    elif level <= 4:
        # Niveaux 3-4: 2 fantômes bleus
        ghosts.append(Ghost(10, 9, BLUE))
        ghosts.append(Ghost(11, 9, BLUE))
    elif level <= 6:
        # Niveaux 5-6: 1 fantôme bleu, 1 fantôme orange
        # En mode aventure niveau 5: remplacer le fantôme orange par un fantôme violet spécial (nécessite 2 coups)
        ghosts.append(Ghost(10, 9, BLUE))
        if is_adventure_mode and level == 5:
            # Fantôme violet spécial au niveau 5 en mode aventure (nécessite 2 coups)
            ghosts.append(Ghost(11, 9, VIOLET, harmless=False, hits_required=2))
        else:
            ghosts.append(Ghost(11, 9, GHOST_ORANGE))
    elif level <= 8:
        # Niveaux 7-8: 2 fantômes orange
        num_ghosts = 2
        for i in range(num_ghosts):
            ghosts.append(Ghost(10 + i, 9, GHOST_ORANGE))
    elif level <= 10:
        # Niveaux 9-10: 1 fantôme orange, 1 fantôme rose
        num_ghosts = 2
        ghosts.append(Ghost(10, 9, GHOST_ORANGE))
        ghosts.append(Ghost(11, 9, GHOST_PINK))
    elif level <= 12:
        # Niveaux 11-12: 2 fantômes roses
        num_ghosts = 2
        for i in range(num_ghosts):
            ghosts.append(Ghost(10 + i, 9, GHOST_PINK))
    elif level <= 14:
        # Niveaux 13-14: 1 fantôme rose, 1 fantôme rouge
        num_ghosts = 2
        ghosts.append(Ghost(10, 9, GHOST_PINK))
        ghosts.append(Ghost(11, 9, RED))
    elif level <= 16:
        # Niveaux 15-16: 2 fantômes rouges
        num_ghosts = 2
        for i in range(num_ghosts):
            ghosts.append(Ghost(10 + i, 9, RED))
    else:
        # Niveaux 17+: 2 fantômes rouges (par défaut)
        num_ghosts = 2
        for i in range(num_ghosts):
            ghosts.append(Ghost(10 + i, 9, RED))
    
    # Chemins créatifs seulement
    for ghost in ghosts:
        if ghost.custom_path:
            ghost.set_path(maze)

    # Portail : spawné seulement après avoir mangé toutes les pastilles
    return maze, pacman, ghosts

def calculate_invincibilite_bonus(capacite_items, inventaire_items=None):
    """Bonus d'invincibilité selon le niveau acheté (toujours actif)."""
    invincibilite_level = capacite_items.count("invincibilité") if capacite_items else 0
    return invincibilite_level * 10  # 1 seconde = 10 frames par niveau

def strip_capacites_from_inventaire(inventaire_items):
    """Retire les capacités de l'inventaire (elles ne s'équipent plus)."""
    if not inventaire_items:
        return inventaire_items if inventaire_items is not None else {}
    for slot_name in list(inventaire_items.keys()):
        if inventaire_items[slot_name].get("type") in SHOP_CAPACITE_ITEMS:
            del inventaire_items[slot_name]
    return inventaire_items

def migrate_legacy_item_name(item_type):
    """Renomme un type d'item obsolète (ex. bon repas → puenteur)."""
    return ITEM_RENAME_LEGACY.get(item_type, item_type)

def migrate_legacy_item_list(items):
    """Renomme les items obsolètes dans une liste possédée."""
    if not items:
        return [] if items is None else items
    return [migrate_legacy_item_name(t) for t in items]

def migrate_legacy_inventaire_items(inventaire_items):
    """Renomme les types d'items obsolètes dans l'inventaire équipé."""
    if not inventaire_items:
        return inventaire_items if inventaire_items is not None else {}
    for slot_name, item_data in list(inventaire_items.items()):
        if not isinstance(item_data, dict):
            continue
        old_type = item_data.get("type")
        new_type = migrate_legacy_item_name(old_type)
        if new_type != old_type:
            item_data["type"] = new_type
            item_data["name"] = ITEM_LEGACY_DISPLAY_NAMES.get(
                new_type, str(new_type).capitalize()
            )
    return inventaire_items

def extra_life_jeton_threshold(difficulty):
    """Seuil de pacoins pour +1 vie. None = jamais (hardcore)."""
    if difficulty == "facile":
        return 100
    if difficulty == "difficile":
        return 500
    if difficulty == "hardcore":
        return None
    return 200  # moyen / défaut


def jeton_bank_threshold(difficulty):
    """Seuil pour vider les pacoins vers la poche (hardcore banke sans +vie)."""
    life_th = extra_life_jeton_threshold(difficulty)
    return 200 if life_th is None else life_th


def calculate_armor_lives_bonus(inventaire_items):
    """Calcule le bonus de vies selon les armures équipées (grosse armure et armure de fer)"""
    has_grosse_armure = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'grosse armure') or
                         ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'grosse armure') or
                         ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'grosse armure'))
    has_armure_fer = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'armure de fer') or
                      ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'armure de fer') or
                      ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'armure de fer'))
    # Chaque type d'armure donne +1 coeur ; si les deux sont équipées, cela fait donc +2 coeurs
    return (1 if has_grosse_armure else 0) + (1 if has_armure_fer else 0)

def get_equipped_gadget(inventaire_items):
    """Retourne le gadget équipé dans gadget, ou None si aucun n'est équipé"""
    if 'gadget' in inventaire_items:
        return inventaire_items['gadget']
    return None

def calculate_fire_duration(inventaire_items, base_duration=100):
    """Calcule la durée du feu selon si 'flamme' est équipé. Augmente de 50% si équipé."""
    has_flamme = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'flamme') or
                  ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'flamme') or
                  ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'flamme'))
    if has_flamme:
        return int(base_duration * 1.5)  # +50% de durée
    return base_duration

def has_objet_equipped(inventaire_items, item_type):
    """True si l'objet est dans objet0/1/2."""
    if not inventaire_items:
        return False
    return any(
        inventaire_items.get(f"objet{i}", {}).get("type") == item_type
        for i in range(3)
    )

def apply_coffre_level_rewards(inventaire_items, jeton_poche, crown_poche):
    """
    Récompenses de fin de niveau pour coffre fort / coffre au trésor.
    Retourne (jeton_poche, crown_poche).
    """
    jeton_poche = int(jeton_poche or 0)
    crown_poche = int(crown_poche or 0)
    if has_objet_equipped(inventaire_items, "coffre fort"):
        jeton_poche += 100
        crown_poche += 2
    if has_objet_equipped(inventaire_items, "coffre au trésor"):
        jeton_poche += 100
        crown_poche += 2
    return jeton_poche, crown_poche

def get_equipped_pouvoir_type(inventaire_items):
    """Type du pouvoir équipé, ou None."""
    if not inventaire_items or "pouvoir" not in inventaire_items:
        return None
    return inventaire_items["pouvoir"].get("type")

def calculate_crit_chance(pouvoir_type, pouvoir_items=None):
    """
    Chance de coup critique.
    Actif si bon goût est équipé (1% si possédé, sinon 0.5%).
    """
    if pouvoir_type != "bon goût":
        return 0.0
    pouvoir_items = pouvoir_items or []
    if "bon goût" in pouvoir_items:
        return 0.01
    return 0.005

def calculate_indigestion_chance(capacite_items=None, inventaire_items=None):
    """
    Chance d'indigestion par pacgomme mangée.
    Base 0.5% ; « pas d'indigestion » équipé divise par 2 ;
    capacité indigestion : -10% relatif par niveau.
    """
    base = 0.005
    if get_equipped_pouvoir_type(inventaire_items) == "pas d'indigestion":
        base *= 0.5
    level = capacite_items.count("indigestion") if capacite_items else 0
    reduction = max(0.0, 1.0 - level * 0.1)
    return base * reduction

def roll_coup_critique(pouvoir_type, pouvoir_items, has_piece_mythique=False):
    """
    Tire un coup critique. Retourne (triggered, pacoins_bonus).
    pacoins_bonus = 10 (20 avec pièce mythique).
    """
    chance = calculate_crit_chance(pouvoir_type, pouvoir_items)
    if chance <= 0 or random.random() >= chance:
        return False, 0
    return True, (20 if has_piece_mythique else 10)

RAINBOW_CRIT_DURATION = 40  # ~4s à 10 FPS (plus visible)

def place_pouvoir_in_inventaire(inventaire_items, item_type, item_name):
    """Équipe le pouvoir si le slot est libre, sinon grille/sac."""
    if inventaire_items is None:
        return None
    if "pouvoir" not in inventaire_items:
        inventaire_items["pouvoir"] = {"type": item_type, "name": item_name}
        return "pouvoir"
    return place_item_in_grid_or_bag(inventaire_items, item_type, item_name)

def calculate_gadget_cooldown_duration(base_cooldown, capacite_items):
    """Cooldown gadget après capacité Gadget : -1 seconde (BASE_FPS frames) par niveau."""
    gadget_level = capacite_items.count("gadget") if capacite_items else 0
    return max(0, int(base_cooldown) - gadget_level * BASE_FPS)

def calculate_vision_x_cooldown(base_cooldown, capacite_items, inventaire_items):
    """Cooldown Vision X après bonus bonne vue + infra rouge + capacité Gadget."""
    bon_vue_level = capacite_items.count("bonne vue") if capacite_items else 0
    reduction = bon_vue_level * 25  # -2,5 s par niveau
    if has_objet_equipped(inventaire_items, "infra rouge"):
        reduction += 50  # -5 s
    cd = max(0, int(base_cooldown) - reduction)
    return calculate_gadget_cooldown_duration(cd, capacite_items)

def activate_vision_x(ghosts):
    """Retire les fantômes d'indigestion (harmless). Modifie la liste in-place."""
    ghosts[:] = [g for g in ghosts if not getattr(g, "harmless", False)]
    return ghosts

def respawn_player_and_ghosts(pacman, ghosts, invincibilite_bonus=0, spawn=None):
    """Réinitialise les positions de Pacman et des fantômes après perte de vie"""
    if spawn is not None:
        sx, sy = spawn
    else:
        sx = getattr(pacman, "start_x", 10)
        sy = getattr(pacman, "start_y", 15)
    pacman = Pacman(sx, sy)
    for ghost in ghosts:
        ghost.x = ghost.start_x
        ghost.y = ghost.start_y
        ghost.vulnerable = False
        ghost.returning = False
        ghost.eyes = False
        ghost.orbe_despawn_timer = 0
        ghost.direction = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        if getattr(ghost, "custom_path", None):
            ghost.path_index = 0
            ghost._path_step = 1
            ghost._path_arrived_index = None
    return pacman, 30 + invincibilite_bonus  # Retourner aussi le timer d'invincibilité (3 secondes + bonus)

def start_game_with_difficulty(difficulty, inventaire_items, capacite_items, invincibilite_bonus, ghosts):
    """Démarre la partie selon la difficulté choisie"""
    # Supprimer le fantôme d'indigestion s'il existe
    ghosts[:] = [ghost for ghost in ghosts if not ghost.harmless]
    has_indigestion = False
    indigestion_timer = 0
    
    # Toute difficulté commence au niveau 1
    maze, pacman, ghosts = start_next_level(1)
    armor_lives_bonus_init = calculate_armor_lives_bonus(inventaire_items)
    if difficulty == "facile":
        lives = 6 + armor_lives_bonus_init
    elif difficulty == "moyen":
        lives = 5 + armor_lives_bonus_init
    elif difficulty == "difficile":
        lives = 3 + armor_lives_bonus_init
    elif difficulty == "hardcore":
        lives = 1 + armor_lives_bonus_init
    else:
        lives = 5 + armor_lives_bonus_init
    
    # Initialisations communes
    score = 0
    last_bonus_score = 0
    game_over = False
    won = False
    ice_tiles = {}
    pacman_last_pos = (pacman.x, pacman.y)
    vulnerable_timer = 0
    level_transition = False
    level_transition_timer = 0
    respawn_timer = 0
    invincibility_timer = 30 + invincibilite_bonus
    crown_timer = 0
    crown_count = 0
    jeton_count = 0
    last_ghost_time = 0
    fire_tiles = {}
    fire_active = False
    fire_timer = 0
    gadget_cooldown = 0
    mort_cooldown = 0
    bombe_cooldown = 0
    bombe_active = False
    pieges = {}
    portal1_pos = None
    portal2_pos = None
    portal_use_count = 0
    mur_pos = None
    mur_use_count = 0
    gadget_use_count = 0
    
    # Retourner toutes les variables initialisées
    return (maze, pacman, ghosts, score, lives, last_bonus_score, game_over, won,
            ice_tiles, pacman_last_pos, vulnerable_timer, level_transition, level_transition_timer,
            respawn_timer, invincibility_timer, crown_timer, crown_count, jeton_count, last_ghost_time,
            fire_tiles, fire_active, fire_timer, gadget_cooldown, mort_cooldown, bombe_cooldown,
            bombe_active, pieges, portal1_pos, portal2_pos, portal_use_count, mur_pos, mur_use_count,
            gadget_use_count, has_indigestion, indigestion_timer)

def validate_ghost_custom_path(path):
    """Chemin personnalisé : liste de cases (x, y) dans la grille."""
    if not isinstance(path, (list, tuple)) or len(path) < 2:
        return None
    cleaned = []
    for cell in path:
        if not isinstance(cell, (list, tuple)) or len(cell) < 2:
            continue
        try:
            x, y = int(cell[0]), int(cell[1])
        except (TypeError, ValueError):
            continue
        if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
            continue
        if cleaned and cleaned[-1] == (x, y):
            continue
        cleaned.append((x, y))
    if len(cleaned) < 2:
        return None
    return cleaned

THEME_NONE = "rien"

THEME_ULTIME = "ultime"

def character_theme_choices():
    """Rien, chaque rang classé, puis Ultime (tous les succès)."""
    choices = [(THEME_NONE, "Rien", (170, 170, 180))]
    for name, _lp_min, _lp_max, color, *_rest in RANK_TIERS:
        label = "Légendaire" if name == "Legendaire" else name
        choices.append((f"rank:{name}", label, color))
    choices.append((THEME_ULTIME, "Ultime", (255, 230, 120)))
    return choices

def theme_is_unlocked(theme_id, ranked_stats, trophy_count):
    if not theme_id or theme_id == THEME_NONE:
        return True
    if theme_id == THEME_ULTIME:
        return int(trophy_count or 0) >= TOTAL_TROPHY_COUNT
    if str(theme_id).startswith("rank:"):
        name = str(theme_id).split(":", 1)[1]
        order = [tier[0] for tier in RANK_TIERS]
        current = get_tier_info((ranked_stats or {}).get("lp", 0))["name"]
        try:
            return order.index(current) >= order.index(name)
        except ValueError:
            return False
    return False

def resolve_character_theme(theme_id, ranked_stats, trophy_count):
    if theme_is_unlocked(theme_id, ranked_stats, trophy_count):
        return theme_id or THEME_NONE
    return THEME_NONE

def _draw_theme_star(screen, cx, cy, size, color):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        dist = size if i % 2 == 0 else size * 0.42
        pts.append((cx + math.cos(ang) * dist, cy + math.sin(ang) * dist))
    if len(pts) >= 3:
        pygame.draw.polygon(screen, color, pts)

def _theme_rainbow(t, shift=0.0):
    return (
        int(127 + 127 * math.sin(t * 3 + shift)),
        int(127 + 127 * math.sin(t * 3 + shift + 2.09)),
        int(127 + 127 * math.sin(t * 3 + shift + 4.18)),
    )

def _theme_lighten(color, amount=80):
    return tuple(min(255, int(c) + amount) for c in color[:3])

def _theme_dark(color):
    return tuple(max(0, int(c * 0.35)) for c in color[:3])

def _theme_orbit(screen, cx, cy, dist, count, t, speed, color, size, phase=0.0):
    for i in range(count):
        ang = t * speed + phase + i * (math.tau / max(1, count))
        px = int(cx + math.cos(ang) * dist)
        py = int(cy + math.sin(ang) * dist * 0.72)
        pygame.draw.circle(screen, color, (px, py), max(1, int(size)))

def _theme_rays(screen, cx, cy, inner, outer, count, t, speed, color, width=2):
    for i in range(count):
        ang = t * speed + i * (math.tau / max(1, count))
        x1 = cx + math.cos(ang) * inner
        y1 = cy + math.sin(ang) * inner
        x2 = cx + math.cos(ang) * outer
        y2 = cy + math.sin(ang) * outer
        pygame.draw.line(screen, color, (x1, y1), (x2, y2), width)

def draw_character_theme(screen, cx, cy, radius, theme_id, scale=1.0):
    """Aura du perso : un style différent par rang, Ultime à part.

    scale < 1 réduit l'empreinte visuelle (ex. 0.5 en partie).
    """
    if not theme_id or theme_id == THEME_NONE:
        return
    t = pygame.time.get_ticks() / 1000.0
    scale = max(0.25, float(scale or 1.0))
    r = max(5, int(radius * scale))
    u = max(1, r // 7)

    if theme_id == THEME_ULTIME:
        # Comètes en huit, traînée arc-en-ciel
        for k in range(3):
            phase = t * 1.7 + k * (math.tau / 3)
            for step in range(7):
                a = phase - step * 0.18
                px = cx + math.sin(a) * (r + u * 4)
                py = cy + math.sin(a * 2) * (r * 0.55)
                pygame.draw.circle(screen, _theme_rainbow(t, k + step * 0.4), (int(px), int(py)), max(1, u - step // 3))
        return

    order = [tier[0] for tier in RANK_TIERS]
    name = str(theme_id).split(":", 1)[-1] if str(theme_id).startswith("rank:") else ""
    try:
        idx = order.index(name)
    except ValueError:
        return
    color = RANK_TIERS[idx][3]
    light = _theme_lighten(color, 90)
    bob = int(math.sin(t * 2.2) * u)

    if name == "Bronze":
        # Anneau forgé : plaques rivetées et braises
        dist = r + u * 4
        pygame.draw.circle(screen, _theme_dark(color), (int(cx), int(cy)), dist, max(4, u + 1))
        pygame.draw.circle(screen, color, (int(cx), int(cy)), dist, max(2, u // 2 + 1))
        for i in range(6):
            ang = t * 0.55 + i * (math.tau / 6)
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist
            tx, ty = -math.sin(ang), math.cos(ang)
            half = u * 2.4
            pygame.draw.line(screen, (92, 48, 18), (px - tx * half, py - ty * half), (px + tx * half, py + ty * half), max(5, u + 2))
            pygame.draw.line(screen, light, (px - tx * half, py - ty * half), (px + tx * half, py + ty * half), max(2, u))
            pygame.draw.circle(screen, (255, 214, 150), (int(px), int(py)), max(2, u // 2))
        for i in range(3):
            ang = -t * 1.5 + i * 2.1
            spark = r + u * 6
            pygame.draw.circle(screen, (255, 170, 60), (int(cx + math.cos(ang) * spark), int(cy + math.sin(ang) * spark)), max(1, u // 3 + 1))
    elif name == "Argent":
        # Anneau poli, reflet qui tourne, lune au-dessus
        ring = r + u * 3
        pygame.draw.circle(screen, (70, 72, 82), (int(cx), int(cy)), ring + u // 2, max(4, u + 1))
        pygame.draw.circle(screen, light, (int(cx), int(cy)), ring, max(2, u // 2 + 1))
        sweep = t * 2.2
        pygame.draw.arc(screen, WHITE, (cx - ring, cy - ring, ring * 2, ring * 2), sweep, sweep + 1.15, max(3, u + 1))
        hx = cx + math.cos(sweep + 0.55) * ring
        hy = cy - math.sin(sweep + 0.55) * ring
        pygame.draw.circle(screen, WHITE, (int(hx), int(hy)), max(2, u // 2 + 1))
        moon = max(7, u * 3)
        mcy = cy - r - moon - u + bob
        pygame.draw.circle(screen, (230, 232, 240), (int(cx), int(mcy)), moon)
        pygame.draw.circle(screen, (18, 14, 28), (int(cx + moon * 0.45), int(mcy - moon * 0.08)), max(2, moon - u // 2))
        pygame.draw.circle(screen, WHITE, (int(cx - moon * 0.25), int(mcy - moon * 0.28)), max(1, u // 3 + 1))
    elif name == "Or":
        # Soleil : triangles fixes qui pulsent
        reach = r + u * 5 + bob
        for i in range(10):
            ang = -math.pi / 2 + i * (math.tau / 10)
            tip = (cx + math.cos(ang) * reach, cy + math.sin(ang) * reach)
            left = (cx + math.cos(ang - 0.16) * (r + u), cy + math.sin(ang - 0.16) * (r + u))
            right = (cx + math.cos(ang + 0.16) * (r + u), cy + math.sin(ang + 0.16) * (r + u))
            pygame.draw.polygon(screen, light if i % 2 == 0 else color, (tip, left, right))
    elif name == "Diamant":
        # Gemme au-dessus, éclats sur les côtés, contour taillé
        def _gem(gx, gy, gw, gh, fill):
            pts = [(gx, gy - gh), (gx + gw, gy), (gx, gy + gh), (gx - gw, gy)]
            pygame.draw.polygon(screen, fill, pts)
            pygame.draw.polygon(screen, WHITE, pts, max(1, u // 2))
            pygame.draw.line(screen, WHITE, (gx, gy - gh * 0.35), (gx, gy + gh * 0.55), 1)
            pygame.draw.line(screen, (255, 255, 255), (gx - gw * 0.45, gy), (gx + gw * 0.45, gy), 1)

        dist = r + u * 3
        outline = [(cx, cy - dist), (cx + dist * 0.78, cy), (cx, cy + dist), (cx - dist * 0.78, cy)]
        pygame.draw.polygon(screen, _theme_dark(color), outline, max(4, u + 1))
        pygame.draw.polygon(screen, light, outline, max(2, u // 2 + 1))
        _gem(cx, cy - r - u * 5 + bob, max(6, u * 3), max(9, u * 4), light)
        for side in (-1, 1):
            _gem(
                cx + side * (r + u * 4),
                cy + math.sin(t * 2.2 + side) * u,
                max(3, u + 1), max(5, u + 2), color,
            )
    elif name == "Platine":
        # Cadre à huit pans et barre lumineuse
        dist = r + u * 4
        pts = []
        for i in range(8):
            ang = math.pi / 8 + i * (math.tau / 8)
            pts.append((cx + math.cos(ang) * dist, cy + math.sin(ang) * dist))
        pygame.draw.polygon(screen, _theme_dark(color), pts, max(4, u + 1))
        pygame.draw.polygon(screen, light, pts, max(2, u // 2 + 1))
        scan = int(t * 3) % 8
        pygame.draw.line(screen, WHITE, pts[scan], pts[(scan + 1) % 8], max(3, u))
        bar_w = dist * 1.15
        bar_h = max(4, u + 1)
        bar_y = cy - dist - u * 2 + bob
        pygame.draw.rect(screen, color, (cx - bar_w / 2, bar_y, bar_w, bar_h), border_radius=3)
        shine = (0.5 + 0.5 * math.sin(t * 3)) * (bar_w - u * 3)
        pygame.draw.rect(screen, WHITE, (cx - bar_w / 2 + shine, bar_y, max(3, u * 2), bar_h), border_radius=2)
    elif name == "Mythique":
        # Cornes courbes et cristal au milieu
        for side in (-1, 1):
            pts = []
            for i in range(8):
                k = i / 7
                px = cx + side * (r * 0.5 + math.sin(k * 1.35) * (r * 0.95))
                py = cy + r * 0.2 - k * (r + u * 3)
                pts.append((px, py))
            pygame.draw.lines(screen, _theme_dark(color), False, pts, max(7, u + 4))
            pygame.draw.lines(screen, light, False, pts, max(3, u + 1))
            tip = pts[-1]
            pygame.draw.circle(screen, (255, 220, 255), (int(tip[0]), int(tip[1])), max(2, u // 2 + 1))
        pulse = 0.85 + 0.15 * math.sin(t * 3)
        ch = max(6, u * 2.4) * pulse
        cw = ch * 0.42
        gy = cy - r - u * 2 + bob
        crystal = [(cx, gy - ch), (cx + cw, gy), (cx, gy + ch * 0.72), (cx - cw, gy)]
        pygame.draw.polygon(screen, (90, 20, 140), crystal)
        pygame.draw.polygon(screen, light, crystal, max(2, u // 2))
        pygame.draw.line(screen, (255, 230, 255), (cx, gy - ch * 0.7), (cx, gy + ch * 0.35), 1)
        for i in range(4):
            ang = t * 1.4 + i * (math.tau / 4)
            sx = cx + math.cos(ang) * (r + u * 5)
            sy = cy + math.sin(ang) * (r * 0.65)
            pygame.draw.circle(screen, light, (int(sx), int(sy)), max(2, u // 2))
    elif name == "Legendaire":
        # Ailes à plumes et flamme
        for side in (-1, 1):
            flap = math.sin(t * 4) * u
            for i, reach in enumerate((1.0, 0.75, 0.5)):
                root_x = cx + side * r * 0.45
                y0 = cy - r * 0.05 + i * u * 2.1
                tip_x = cx + side * (r + u * 6) * reach
                tip_y = y0 - u * (4 - i) - flap * (0.4 + i * 0.35)
                thick = max(4, (u + 2) * (3 - i) // 2)
                feather = [(root_x, y0 - thick * 0.3), (tip_x, tip_y), (root_x, y0 + thick)]
                pygame.draw.polygon(screen, light if i == 0 else color, feather)
                pygame.draw.polygon(screen, _theme_dark(color), feather, 1)
        fy = cy - r - u * 3 + bob
        for i, hmul in enumerate((4.2, 3.0, 1.8)):
            w = max(3, u * (2.4 - i * 0.45))
            h = u * hmul
            flame = [(cx, fy - h), (cx - w, fy + u), (cx + w, fy + u)]
            pygame.draw.polygon(screen, (255, 236, 140) if i == 2 else (255, 150, 40), flame)
            fy -= h * 0.35
    elif name == "Champion":
        # Cape qui ondule et coupe au-dessus
        sway = math.sin(t * 2.4) * u
        for side in (-1, 1):
            shoulder = (cx + side * (r + u), cy - r * 0.25)
            hem_out = (cx + side * (r + u * 5), cy + r * 0.9 + sway * side)
            hem_in = (cx + side * (r + u * 0.4), cy + r * 0.7 - sway * side)
            cape = [shoulder, hem_out, hem_in]
            pygame.draw.polygon(screen, color if side < 0 else _theme_dark(color), cape)
            pygame.draw.polygon(screen, light, cape, max(1, u // 2))
            pygame.draw.line(screen, (255, 220, 120), shoulder, hem_out, max(2, u // 2))
        cup_y = cy - r - u * 5 + bob
        bw = max(8, u * 3)
        bowl = [(cx - bw, cup_y), (cx - bw * 0.55, cup_y + u * 2.2), (cx + bw * 0.55, cup_y + u * 2.2), (cx + bw, cup_y)]
        pygame.draw.polygon(screen, (255, 214, 90), bowl)
        pygame.draw.polygon(screen, (255, 245, 190), bowl, 1)
        pygame.draw.line(screen, (255, 214, 90), (cx, cup_y + u * 2.2), (cx, cup_y + u * 4), max(2, u // 2 + 1))
        pygame.draw.line(screen, (255, 245, 190), (cx - bw * 0.7, cup_y + u * 4), (cx + bw * 0.7, cup_y + u * 4), max(3, u))
        for side in (-1, 1):
            pygame.draw.arc(
                screen, (255, 214, 90),
                (cx + side * bw * 0.55, cup_y - u, bw * 0.7, u * 3),
                math.pi * (0.2 if side > 0 else 0.8),
                math.pi * (1.2 if side > 0 else 1.8),
                max(2, u // 2),
            )
    elif name == "Maître":
        # Lotus qui respire et sceau au-dessus
        pulse = 0.86 + 0.14 * math.sin(t * 2.1)
        pygame.draw.circle(screen, _theme_dark(color), (int(cx), int(cy)), int((r + u * 3) * pulse) + 1, max(4, u + 1))
        pygame.draw.circle(screen, color, (int(cx), int(cy)), int((r + u * 3) * pulse), max(2, u // 2 + 1))
        for i in range(8):
            ang = -math.pi / 2 + i * (math.tau / 8)
            dist = (r + u * 5) * pulse
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist
            s = max(5, u + 2)
            petal = [
                (px + math.cos(ang) * s, py + math.sin(ang) * s),
                (px + math.cos(ang + 1.15) * s * 0.72, py + math.sin(ang + 1.15) * s * 0.72),
                (px + math.cos(ang - 1.15) * s * 0.72, py + math.sin(ang - 1.15) * s * 0.72),
            ]
            pygame.draw.polygon(screen, light if i % 2 == 0 else color, petal)
        seal = max(6, u * 2)
        sy = cy - r - u * 5 + bob
        pygame.draw.circle(screen, light, (int(cx), int(sy)), seal, max(2, u // 2))
        pygame.draw.circle(screen, color, (int(cx), int(sy)), max(2, seal // 3))
    else:
        # Pro : couronne à trois pointes, barres de grade, anneau
        band_w = max(18, int(r * 1.55))
        band_h = max(4, u + 2)
        band_y = int(cy - r - u * 2 + bob)
        band = pygame.Rect(int(cx - band_w / 2), band_y, band_w, band_h)
        pygame.draw.rect(screen, _theme_dark(color), band.inflate(2, 2), border_radius=2)
        pygame.draw.rect(screen, color, band, border_radius=2)
        pygame.draw.rect(screen, light, band, 1, border_radius=2)
        for i, tall in enumerate((False, True, False)):
            x = band.x + band_w * (i + 1) / 4
            h = u * (6 if tall else 4)
            peak = [(x - u * 1.4, band.y), (x, band.y - h), (x + u * 1.4, band.y)]
            pygame.draw.polygon(screen, light, peak)
            pygame.draw.polygon(screen, color, peak, 1)
        pygame.draw.circle(screen, (255, 70, 70), (int(cx), int(band.y - u * 2.4)), max(2, u // 2 + 1))
        for side in (-1, 1):
            x = cx + side * (r + u * 3)
            for j in range(3):
                y = cy - u + j * (u + 3)
                pygame.draw.line(screen, light if j == 0 else color, (x, y), (x + side * u * 3, y), max(2, u // 2 + 1))
        pygame.draw.ellipse(screen, light, (cx - r - u * 2, cy + r * 0.2, (r + u * 2) * 2, max(6, u * 2)), max(2, u // 2))

def next_bag_slot(inventaire_items):
    n = 0
    while f"bag_{n}" in inventaire_items:
        n += 1
    return f"bag_{n}"

def place_item_in_grid_or_bag(inventaire_items, item_type, item_name):
    """Place un item dans la grille, sinon dans le sac (évite perte si grille pleine)."""
    if inventaire_items is None:
        return None
    for row in range(10):
        for col in range(4):
            slot_name = f"grid_{row}_{col}"
            if slot_name not in inventaire_items:
                inventaire_items[slot_name] = {"type": item_type, "name": item_name}
                return slot_name
    slot_name = next_bag_slot(inventaire_items)
    inventaire_items[slot_name] = {"type": item_type, "name": item_name}
    return slot_name

def place_objet_in_inventaire(inventaire_items, item_type, item_name):
    """Place un objet dans objet0-2, puis grille, puis sac."""
    if inventaire_items is None:
        return None
    for i in range(3):
        slot_name = f"objet{i}"
        if slot_name not in inventaire_items:
            inventaire_items[slot_name] = {"type": item_type, "name": item_name}
            return slot_name
    return place_item_in_grid_or_bag(inventaire_items, item_type, item_name)
