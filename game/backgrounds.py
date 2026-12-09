"""Fonds animés des écrans du jeu."""

import math
import pygame

from game.constants import (
    BLUE,
    GHOST_ORANGE,
    GHOST_PINK,
    MUNCHER_TEAL,
    RED,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    draw_hunter_body,
    draw_muncher_body,
)
from game.assets import get_game_font

def draw_exceptional_boutique_background(screen, t):
    """Fond unique de la boutique d'échange — devises qui s'échangent, centre rempli."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Dégradé violet / change
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        pulse = 0.5 + 0.5 * math.sin(t * 0.5 + k * 2.6)
        r = int(22 + 40 * k + 15 * pulse)
        g = int(4 + 12 * k)
        b = int(40 + 70 * k + 20 * pulse)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Grand symbole d'échange au centre (deux flèches circulaires)
    exchange = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(3):
        radius = 90 + i * 28
        start = t * 1.2 + i * 0.4
        pygame.draw.arc(
            exchange, (200, 100, 255, 45 - i * 8),
            (cx - radius, cy - radius + 40, radius * 2, radius * 2),
            start, start + 2.2, 6,
        )
        pygame.draw.arc(
            exchange, (255, 200, 80, 40 - i * 8),
            (cx - radius, cy - radius + 40, radius * 2, radius * 2),
            start + math.pi, start + math.pi + 2.2, 6,
        )
    screen.blit(exchange, (0, 0))

    # Trois devises en orbite (pacoins rose, couronnes or, gemmes cyan)
    currency_defs = (
        ("coin", (255, 160, 190)),
        ("crown", (255, 210, 50)),
        ("gem", (0, 240, 255)),
    )
    for i in range(15):
        kind, color = currency_defs[i % 3]
        ang = t * 0.75 + i * (math.pi * 2 / 15)
        dist = 70 + (i % 3) * 30 + 6 * math.sin(t * 2 + i)
        x = cx + int(math.cos(ang) * dist)
        y = cy + 40 + int(math.sin(ang) * dist * 0.75)
        if kind == "coin":
            pygame.draw.circle(screen, color, (x, y), 9)
            pygame.draw.circle(screen, WHITE, (x, y), 9, 1)
        elif kind == "crown":
            pts = [
                (x - 10, y + 6), (x - 10, y), (x - 5, y + 3),
                (x, y - 8), (x + 5, y + 3), (x + 10, y), (x + 10, y + 6),
            ]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, WHITE, pts, 1)
        else:
            diamond = ((x, y - 10), (x + 8, y), (x, y + 10), (x - 8, y))
            pygame.draw.polygon(screen, color, diamond)
            pygame.draw.polygon(screen, WHITE, diamond, 1)

    # Flèches d'échange animées (gauche ↔ droite) derrière les boutons
    for row in range(3):
        y = 350 + row * 80 + 30
        if y > WINDOW_HEIGHT - 20:
            continue
        phase = t * 2.5 + row
        # Flèche vers la droite
        x1 = cx - 160 + int(math.sin(phase) * 8)
        pygame.draw.polygon(screen, (100, 255, 140), (
            (x1, y), (x1 - 20, y - 10), (x1 - 20, y - 4),
            (x1 - 45, y - 4), (x1 - 45, y + 4), (x1 - 20, y + 4), (x1 - 20, y + 10),
        ))
        # Flèche vers la gauche
        x2 = cx + 160 - int(math.sin(phase) * 8)
        pygame.draw.polygon(screen, (255, 180, 80), (
            (x2, y), (x2 + 20, y - 10), (x2 + 20, y - 4),
            (x2 + 45, y - 4), (x2 + 45, y + 4), (x2 + 20, y + 4), (x2 + 20, y + 10),
        ))

    # Colonnes de diamants violet sur les bords
    for i in range(10):
        for sx in (40, WINDOW_WIDTH - 40):
            y = int(70 + i * 55 + math.sin(t * 1.2 + i + sx) * 6)
            diamond = ((sx, y - 11), (sx + 9, y), (sx, y + 11), (sx - 9, y))
            col = (180, 80, 255) if i % 2 == 0 else (220, 140, 255)
            pygame.draw.polygon(screen, col, diamond)
            pygame.draw.polygon(screen, (255, 220, 255), diamond, 1)

    # Pluie de petites gemmes
    for i in range(30):
        px = (i * 49 + int(t * 25)) % WINDOW_WIDTH
        py = int((i * 61 + t * (40 + i % 5) * 6) % (WINDOW_HEIGHT + 20)) - 10
        s = 2 + i % 2
        col = (200, 100, 255) if i % 3 else (255, 215, 80)
        pygame.draw.circle(screen, col, (px, py), s)

    # Voile central léger (lisibilité)
    veil = pygame.Surface((420, 360), pygame.SRCALPHA)
    veil.fill((30, 0, 50, 45))
    screen.blit(veil, (cx - 210, 150))

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 16 + i * 12),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

def draw_exceptional_shop_background(screen, t):
    """Fond unique du magasin — étal / pièces / étiquettes, centre rempli."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Dégradé ambre / boutique
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        pulse = 0.5 + 0.5 * math.sin(t * 0.55 + k * 2.4)
        r = int(28 + 50 * k + 18 * pulse)
        g = int(14 + 28 * k)
        b = int(4 + 10 * k)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Rideau / auvent en haut
    for i in range(14):
        x = i * (WINDOW_WIDTH // 13)
        fold = int(10 * math.sin(t * 1.5 + i * 0.6))
        color = (180, 40, 40) if i % 2 == 0 else (220, 180, 50)
        pygame.draw.rect(screen, color, (x, 0, WINDOW_WIDTH // 13 + 2, 48 + fold))
    pygame.draw.line(screen, (255, 210, 80), (0, 52), (WINDOW_WIDTH, 52), 3)

    # Grand comptoir watermark au centre
    stall = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    # Plateau
    pygame.draw.rect(stall, (120, 70, 25, 50), (cx - 130, 180, 260, 320), border_radius=8)
    pygame.draw.rect(stall, (180, 120, 50, 40), (cx - 140, 170, 280, 28), border_radius=6)
    # Étagères
    for i in range(4):
        y = 220 + i * 70
        pygame.draw.line(stall, (200, 140, 60, 55), (cx - 110, y), (cx + 110, y), 3)
    screen.blit(stall, (0, 0))

    # Anneaux dorés autour de la zone boutons
    for i in range(4):
        radius = 75 + i * 36 + int(8 * math.sin(t * 1.3 + i))
        start = t * (0.8 + i * 0.12) + i
        pygame.draw.arc(
            screen, (255, 200, 60),
            (cx - radius, 320 - radius, radius * 2, radius * 2),
            start, start + 1.7, 3,
        )

    # Orbite centrale : pièces + étiquettes prix
    for i in range(16):
        ang = t * 0.9 + i * (math.pi * 2 / 16)
        dist = 60 + (i % 3) * 26 + 5 * math.sin(t * 2 + i)
        x = cx + int(math.cos(ang) * dist)
        y = 320 + int(math.sin(ang) * dist * 0.8)
        if i % 2 == 0:
            r = 8
            pygame.draw.circle(screen, (255, 200, 50), (x, y), r)
            pygame.draw.circle(screen, (255, 240, 150), (x, y), r, 2)
            pygame.draw.circle(screen, (180, 120, 20), (x, y), 3, 1)
        else:
            # Mini étiquette
            tag = pygame.Rect(x - 12, y - 7, 24, 14)
            pygame.draw.rect(screen, (255, 245, 200), tag, border_radius=2)
            pygame.draw.rect(screen, (200, 150, 40), tag, 1, border_radius=2)
            pygame.draw.circle(screen, (180, 100, 40), (x - 12, y), 2)

    # Couleurs catégories magasin (gadgets / pouvoir / objet / capacité)
    cat_colors = (
        (40, 100, 255), (255, 0, 255), (0, 220, 80), (255, 165, 0),
        (40, 100, 255), (255, 215, 0),
    )
    button_ys = (200 + 25, 260 + 25, 320 + 25, 380 + 25, 440 + 25, 500 + 25)
    for i, (col, by) in enumerate(zip(cat_colors, button_ys)):
        if by > WINDOW_HEIGHT - 30:
            continue
        pulse = 0.7 + 0.3 * math.sin(t * 2 + i)
        glow = pygame.Surface((80, 80), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*col, int(40 * pulse)), (40, 40), int(28 * pulse))
        screen.blit(glow, (cx - 200, by - 40))
        screen.blit(glow, (cx + 120, by - 40))

    # Pièces qui tombent sur les côtés
    for i in range(22):
        side = -1 if i % 2 == 0 else 1
        px = (30 if side < 0 else WINDOW_WIDTH - 30) + int(math.sin(t + i) * 4)
        py = int((i * 40 + t * (50 + i % 4) * 8) % (WINDOW_HEIGHT + 30)) - 15
        r = 7 + i % 3
        pygame.draw.circle(screen, (255, 195, 50), (px, py), r)
        pygame.draw.circle(screen, (255, 230, 120), (px, py), r, 1)

    # Petites balises « SOLDE » flottantes sur les bords
    sale_spots = ((55, 90), (WINDOW_WIDTH - 55, 90), (55, WINDOW_HEIGHT - 55), (WINDOW_WIDTH - 55, WINDOW_HEIGHT - 55))
    for i, (bx, by) in enumerate(sale_spots):
        x = int(bx + math.sin(t * 1.2 + i) * 4)
        y = int(by + math.cos(t + i) * 4)
        rect = pygame.Rect(x - 22, y - 10, 44, 20)
        pygame.draw.rect(screen, (220, 40, 40), rect, border_radius=3)
        pygame.draw.rect(screen, (255, 220, 80), rect, 1, border_radius=3)

    # Étincelles
    for i in range(36):
        px = (i * 51 + int(t * 18)) % WINDOW_WIDTH
        py = int((i * 67 + t * 40) % (WINDOW_HEIGHT + 20)) - 10
        c = 200 + (i * 9) % 55
        pygame.draw.circle(screen, (c, c - 40, 40), (px, py), 1 + i % 2)

    # Voile léger derrière la colonne de boutons
    veil = pygame.Surface((180, 380), pygame.SRCALPHA)
    veil.fill((40, 20, 0, 40))
    screen.blit(veil, (cx - 90, 180))

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 16 + i * 12),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

def draw_exceptional_poche_background(screen, t):
    """Fond unique de la poche — devises partout, centre rempli mais texte lisible."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Dégradé émeraude / trésor
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        pulse = 0.5 + 0.5 * math.sin(t * 0.5 + k * 2.2)
        r = int(4 + 10 * k)
        g = int(18 + 45 * k + 12 * pulse)
        b = int(16 + 30 * k)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Grand sac / poche watermark au centre
    bag = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    bag_y = 250
    # Corps du sac
    pygame.draw.ellipse(bag, (40, 90, 60, 55), (cx - 110, bag_y - 20, 220, 180))
    pygame.draw.ellipse(bag, (60, 130, 80, 40), (cx - 90, bag_y - 50, 180, 70))
    # Ouverture
    pygame.draw.ellipse(bag, (20, 50, 35, 70), (cx - 70, bag_y - 55, 140, 40))
    # Coutures
    for i in range(5):
        sx = cx - 60 + i * 30
        pygame.draw.line(bag, (80, 160, 100, 50), (sx, bag_y + 20), (sx, bag_y + 120), 2)
    screen.blit(bag, (0, 0))

    # Anneaux de richesse autour du centre
    for i in range(4):
        radius = 70 + i * 38 + int(8 * math.sin(t * 1.4 + i))
        color = ((255, 200, 60), (255, 150, 180), (0, 230, 230), (200, 120, 255))[i]
        start = t * (0.7 + i * 0.15) + i
        pygame.draw.arc(
            screen, color,
            (cx - radius, 260 - radius, radius * 2, radius * 2),
            start, start + 1.8, 3,
        )

    # Orbite centrale : pacoins / gemmes / mini-couronnes (remplit le vide)
    for i in range(18):
        ang = t * 0.85 + i * (math.pi * 2 / 18)
        dist = 55 + (i % 3) * 28 + 6 * math.sin(t * 2 + i)
        x = cx + int(math.cos(ang) * dist)
        y = 260 + int(math.sin(ang) * dist * 0.75)
        kind = i % 3
        if kind == 0:
            r = 7
            pygame.draw.circle(screen, (255, 160, 190), (x, y), r)
            pygame.draw.circle(screen, (255, 220, 235), (x, y), r, 1)
        elif kind == 1:
            diamond = ((x, y - 8), (x + 6, y), (x, y + 8), (x - 6, y))
            color = (0, 240, 240) if i % 2 else (210, 110, 255)
            pygame.draw.polygon(screen, color, diamond)
        else:
            pts = [
                (x - 8, y + 5), (x - 8, y - 1), (x - 4, y + 2),
                (x, y - 7), (x + 4, y + 2), (x + 8, y - 1), (x + 8, y + 5),
            ]
            pygame.draw.polygon(screen, (255, 210, 60), pts)

    # Tas de pièces derrière les compteurs (halo)
    for i in range(12):
        ang = i * (math.pi * 2 / 12) + t * 0.3
        x = cx + int(math.cos(ang) * 28)
        y = 250 + int(math.sin(ang) * 12)
        pygame.draw.circle(screen, (255, 200, 70), (x, y), 6)
        pygame.draw.circle(screen, (255, 230, 140), (x, y), 6, 1)

    # Léger voile pour lisibilité du texte (après les effets centraux)
    panel = pygame.Surface((300, 200), pygame.SRCALPHA)
    panel.fill((0, 15, 12, 45))
    screen.blit(panel, (cx - 150, 170))

    # Pacoins sur les bords
    for i in range(14):
        side = -1 if i % 2 == 0 else 1
        base_x = 40 if side < 0 else WINDOW_WIDTH - 40
        base_y = 90 + (i // 2) * 75
        x = int(base_x + math.sin(t * 1.1 + i) * 5)
        y = int(base_y + math.cos(t * 1.3 + i * 0.7) * 6)
        r = 9 + (i % 3)
        pygame.draw.circle(screen, (255, 150, 180), (x, y), r)
        pygame.draw.circle(screen, (255, 210, 230), (x, y), r, 2)

    # Couronnes coins
    crown_spots = (
        (70, 55), (WINDOW_WIDTH - 70, 55),
        (55, WINDOW_HEIGHT - 70), (WINDOW_WIDTH - 55, WINDOW_HEIGHT - 70),
    )
    for i, (bx, by) in enumerate(crown_spots):
        x = int(bx + math.sin(t * 0.9 + i) * 4)
        y = int(by + math.cos(t * 1.1 + i) * 4)
        pts = [
            (x - 14, y + 8), (x - 14, y - 2), (x - 7, y + 4),
            (x, y - 10), (x + 7, y + 4), (x + 14, y - 2), (x + 14, y + 8),
        ]
        pygame.draw.polygon(screen, (255, 200, 50), pts)
        pygame.draw.polygon(screen, (255, 240, 150), pts, 1)
        pygame.draw.circle(screen, (255, 80, 80), (x, y - 2), 2)

    # Gemmes bords
    gem_spots = (
        (42, 200), (42, 380),
        (WINDOW_WIDTH - 42, 220), (WINDOW_WIDTH - 42, 400),
        (160, WINDOW_HEIGHT - 40), (WINDOW_WIDTH - 160, WINDOW_HEIGHT - 40),
    )
    for i, (bx, by) in enumerate(gem_spots):
        x = int(bx + math.sin(t * 1.2 + i) * 5)
        y = int(by + math.cos(t * 1.0 + i * 0.9) * 5)
        color = (0, 255, 255) if i % 2 == 0 else (200, 100, 255)
        diamond = ((x, y - 12), (x + 9, y), (x, y + 12), (x - 9, y))
        pygame.draw.polygon(screen, color, diamond)
        pygame.draw.polygon(screen, WHITE, diamond, 1)

    # Étincelles
    for i in range(40):
        px = (i * 47 + int(t * 22)) % WINDOW_WIDTH
        py = int((i * 59 + t * (35 + i % 5) * 7) % (WINDOW_HEIGHT + 20)) - 10
        bright = 180 + (i * 11) % 75
        pygame.draw.circle(screen, (bright, bright - 30, 60), (px, py), 1 + i % 2)

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 16 + i * 12),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

def draw_exceptional_inventory_background(screen, t):
    """Fond unique de l'inventaire — style coffre / emplacements (pas une copie des autres menus)."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Dégradé bleu-ardoise (thème inventaire)
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        pulse = 0.5 + 0.5 * math.sin(t * 0.45 + k * 2.5)
        r = int(6 + 12 * k)
        g = int(10 + 22 * k + 8 * pulse)
        b = int(28 + 55 * k + 15 * pulse)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Grille d'emplacements qui pulse doucement (Minecraft-like)
    cell = 36
    offset = int((t * 12) % cell)
    for gx in range(-cell + offset, WINDOW_WIDTH + cell, cell):
        for gy in range(-cell + (offset // 2), WINDOW_HEIGHT + cell, cell):
            # Cases plus visibles sur les bords, plus discrètes au centre (là où est la grille UI)
            dist_c = abs(gx - cx) + abs(gy - cy)
            alpha_boost = 1.0 if dist_c > 180 else 0.35
            shade = int((35 + 25 * abs(math.sin(t + gx * 0.02 + gy * 0.02))) * alpha_boost)
            pygame.draw.rect(screen, (shade, shade + 8, shade + 28), (gx, gy, 24, 24), 1)

    # Coffres flottants sur les bords seulement (ne passent jamais au centre)
    chest_spots = (
        (48, 120), (48, 260), (48, 400),
        (WINDOW_WIDTH - 48, 140), (WINDOW_WIDTH - 48, 280),
        (WINDOW_WIDTH - 48, 420), (WINDOW_WIDTH // 2, WINDOW_HEIGHT - 42),
    )
    for i, (base_x, base_y) in enumerate(chest_spots):
        bx = int(base_x + math.sin(t * 0.9 + i * 1.1) * 6)
        by = int(base_y + math.cos(t * 1.05 + i * 0.8) * 5)
        w, h = 44, 28
        body = (139, 90, 43)
        lid = (180, 120, 55)
        lock = (255, 210, 60)
        pygame.draw.rect(screen, body, (bx - w // 2, by, w, h), border_radius=3)
        pygame.draw.rect(screen, lid, (bx - w // 2 - 2, by - 10, w + 4, 12), border_radius=3)
        pygame.draw.rect(screen, lock, (bx - 4, by + 6, 8, 10), border_radius=1)
        pygame.draw.rect(screen, (255, 255, 255), (bx - w // 2, by, w, h), 1, border_radius=3)

    # Étincelles de rareté (vert / bleu / violet / or)
    rarity_colors = (
        (0, 255, 100),     # rare
        (60, 140, 255),    # super rare
        (180, 60, 255),    # épique
        (255, 215, 40),    # légendaire
    )
    for i in range(40):
        color = rarity_colors[i % 4]
        px = (i * 53 + int(t * (25 + i % 5) * 6)) % (WINDOW_WIDTH + 20) - 10
        py = int((i * 71 + t * (30 + i % 6) * 8) % (WINDOW_HEIGHT + 20)) - 10
        # Petites croix / sparkles
        s = 2 + (i % 3)
        pygame.draw.line(screen, color, (px - s, py), (px + s, py), 1)
        pygame.draw.line(screen, color, (px, py - s), (px, py + s), 1)
        if i % 5 == 0:
            pygame.draw.circle(screen, color, (px, py), 2)

    # Icônes d'équipement stylisées qui flottent (épée, bouclier, potion)
    for i in range(5):
        ang = t * 0.55 + i * 1.25
        x = int(50 + (WINDOW_WIDTH - 100) * ((i + 0.5) / 5) + math.sin(ang) * 10)
        y = int(WINDOW_HEIGHT - 55 + math.cos(ang * 1.3) * 8)
        kind = i % 3
        if kind == 0:
            # Épée
            pygame.draw.line(screen, (200, 200, 220), (x - 8, y + 10), (x + 10, y - 12), 3)
            pygame.draw.line(screen, (180, 140, 60), (x - 4, y + 2), (x + 4, y - 2), 3)
        elif kind == 1:
            # Bouclier
            pts = ((x, y - 12), (x + 10, y - 4), (x + 8, y + 10), (x, y + 14), (x - 8, y + 10), (x - 10, y - 4))
            pygame.draw.polygon(screen, (70, 120, 200), pts)
            pygame.draw.polygon(screen, (200, 220, 255), pts, 1)
        else:
            # Potion
            pygame.draw.rect(screen, (180, 60, 200), (x - 5, y - 2, 10, 14), border_radius=3)
            pygame.draw.rect(screen, (220, 220, 240), (x - 3, y - 10, 6, 8), border_radius=2)
            pygame.draw.circle(screen, (255, 180, 255), (x, y + 4), 3)

    # Halo doux derrière la zone centrale (lisibilité grille)
    glow = pygame.Surface((220, 420), pygame.SRCALPHA)
    glow.fill((20, 30, 70, 50))
    screen.blit(glow, (cx - 110, 90))

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 16 + i * 12),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

_REWARDS_BG_BASE_CACHE = None

def _get_rewards_bg_base():
    """Base pré-rendue (dégradé émeraude profond, motif salle du trésor, halos et vignette)."""
    global _REWARDS_BG_BASE_CACHE
    if _REWARDS_BG_BASE_CACHE is not None:
        return _REWARDS_BG_BASE_CACHE

    surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    cx = WINDOW_WIDTH // 2

    # Dégradé émeraude velouté : nuit forêt → émeraude royal → sapin sombre
    top = (4, 24, 18)
    mid = (9, 54, 34)
    bot = (3, 18, 13)
    for y in range(WINDOW_HEIGHT):
        k = y / max(1, WINDOW_HEIGHT - 1)
        if k < 0.48:
            t_k = k / 0.48
            col = tuple(int(top[i] + (mid[i] - top[i]) * t_k) for i in range(3))
        else:
            t_k = (k - 0.48) / 0.52
            col = tuple(int(mid[i] + (bot[i] - mid[i]) * t_k) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (WINDOW_WIDTH, y))

    # Motif géométrique losanges art-déco subtil (texture salle aux trésors)
    pattern = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    step = 42
    for gx in range(-step, WINDOW_WIDTH + step, step):
        for gy in range(-step, WINDOW_HEIGHT + step, step):
            ox = gx + ((gy // step) % 2) * (step // 2)
            pts = (
                (ox, gy - 14),
                (ox + 14, gy),
                (ox, gy + 14),
                (ox - 14, gy),
            )
            pygame.draw.polygon(pattern, (95, 235, 160, 15), pts, 1)
            pygame.draw.circle(pattern, (255, 220, 115, 24), (ox, gy - 14), 1)
    surf.blit(pattern, (0, 0))

    # Halos radiaux chauds (derrière le coffre du jour et la bande basse)
    glow = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for r in range(250, 18, -14):
        alpha = int(14 * (1.0 - r / 260.0))
        pygame.draw.circle(glow, (255, 210, 90, alpha), (cx, 134), r)
    for r in range(220, 18, -14):
        alpha = int(11 * (1.0 - r / 230.0))
        pygame.draw.circle(glow, (40, 230, 150, alpha), (cx, 446), r)
    surf.blit(glow, (0, 0))

    # Vignette douce sur les bords pour le contraste de l'UI
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(7):
        inset_x = i * 12
        inset_y = i * 12
        alpha = max(6, 56 - i * 8)
        pygame.draw.rect(
            vignette,
            (0, 8, 5, alpha),
            (inset_x, inset_y, WINDOW_WIDTH - inset_x * 2, WINDOW_HEIGHT - inset_y * 2),
            12,
        )
    surf.blit(vignette, (0, 0))

    _REWARDS_BG_BASE_CACHE = surf
    return surf

def _draw_rewards_chest(screen, cx, cy, scale=1.0, body=(22, 115, 68), lid=(36, 158, 92), trim=(255, 206, 70), glow=(80, 255, 160)):
    """Coffre au trésor détaillé avec aura, couvercle bombé, ferrures dorées et serrure."""
    w = int(46 * scale)
    h = int(28 * scale)
    lid_h = int(15 * scale)
    surf_w = w * 3
    surf_h = (h + lid_h) * 3
    s = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
    ox, oy = surf_w // 2, surf_h // 2 + int(4 * scale)

    # Aura radiale douce derrière le coffre
    max_r = int(w * 1.05)
    for step_i in range(8, 0, -1):
        r = int(max_r * (step_i / 8.0))
        a = int(11 * (1.0 - step_i / 9.5))
        pygame.draw.circle(s, (*glow, a), (ox, oy - int(2 * scale)), r)

    # Ombre douce sous le coffre
    pygame.draw.ellipse(s, (0, 12, 8, 125), (ox - w // 2 - 2, oy + h // 2 - 2, w + 4, int(10 * scale)))

    # Corps du coffre
    body_rect = pygame.Rect(ox - w // 2, oy - h // 2 + int(3 * scale), w, h)
    pygame.draw.rect(s, body, body_rect, border_radius=max(3, int(5 * scale)))
    # Ombre basse sur le corps
    shade_rect = pygame.Rect(body_rect.x + 2, body_rect.centery + 2, body_rect.width - 4, body_rect.height // 2 - 2)
    pygame.draw.rect(s, (max(0, body[0] - 18), max(0, body[1] - 35), max(0, body[2] - 25)), shade_rect, border_radius=max(2, int(3 * scale)))

    # Couvercle bombé
    lid_rect = pygame.Rect(ox - w // 2 - 2, body_rect.top - lid_h + int(4 * scale), w + 4, lid_h)
    pygame.draw.rect(s, lid, lid_rect, border_radius=max(4, int(7 * scale)))
    # Reflet brillant sur le couvercle
    gloss_rect = pygame.Rect(lid_rect.x + 5, lid_rect.y + 2, lid_rect.width - 10, max(3, lid_h // 3))
    pygame.draw.rect(s, (min(255, lid[0] + 65), min(255, lid[1] + 65), min(255, lid[2] + 65), 140), gloss_rect, border_radius=3)

    # Ferrures verticales dorées
    band_w = max(3, int(5 * scale))
    for bx in (body_rect.left + int(7 * scale), body_rect.right - int(7 * scale) - band_w):
        pygame.draw.rect(s, trim, (bx, lid_rect.top + 1, band_w, lid_rect.height + body_rect.height - int(4 * scale)), border_radius=2)

    # Bande horizontale dorée entre couvercle et corps
    sep_h = max(3, int(4 * scale))
    pygame.draw.rect(s, trim, (lid_rect.left, body_rect.top - 1, lid_rect.width, sep_h), border_radius=2)

    # Contours nets
    pygame.draw.rect(s, (255, 240, 170), body_rect, 1, border_radius=max(3, int(5 * scale)))
    pygame.draw.rect(s, (255, 245, 190), lid_rect, 1, border_radius=max(4, int(7 * scale)))

    # Serrure centrale dorée et brillante
    lock_w = max(7, int(10 * scale))
    lock_h = max(9, int(12 * scale))
    lock_rect = pygame.Rect(ox - lock_w // 2, body_rect.top - int(2 * scale), lock_w, lock_h)
    pygame.draw.rect(s, (165, 108, 18), lock_rect.inflate(2, 2), border_radius=3)
    pygame.draw.rect(s, (255, 224, 96), lock_rect, border_radius=2)
    pygame.draw.circle(s, (60, 34, 8), (ox, lock_rect.centery + 1), max(1, int(2 * scale)))

    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))

def _draw_rewards_gem(screen, cx, cy, r=14, col=(35, 225, 245), light=(190, 252, 255)):
    """Gemme à facettes avec aura lumineuse."""
    size = r * 4
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = size // 2
    for step_i in range(6, 0, -1):
        gr = int(r * (0.75 + step_i * 0.22))
        ga = int(14 * (1.0 - step_i / 7.0))
        pygame.draw.circle(s, (*col, ga), (ox, oy), gr)
    outer = ((ox, oy - r), (ox + int(r * 0.8), oy - int(r * 0.15)), (ox, oy + r), (ox - int(r * 0.8), oy - int(r * 0.15)))
    top_facet = ((ox, oy - r), (ox + int(r * 0.45), oy - int(r * 0.18)), (ox, oy + int(r * 0.1)), (ox - int(r * 0.45), oy - int(r * 0.18)))
    pygame.draw.polygon(s, col, outer)
    pygame.draw.polygon(s, light, top_facet)
    pygame.draw.polygon(s, (235, 255, 255), outer, 1)
    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))

def _draw_rewards_crown(screen, cx, cy, scale=1.0):
    """Couronne dorée avec joyaux et halo."""
    w = int(34 * scale)
    h = int(24 * scale)
    size = max(w, h) * 3
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = size // 2
    for step_i in range(6, 0, -1):
        gr = int(w * (0.45 + step_i * 0.11))
        ga = int(12 * (1.0 - step_i / 7.0))
        pygame.draw.circle(s, (255, 210, 70, ga), (ox, oy), gr)
    pts = (
        (ox - w // 2, oy + h // 2),
        (ox - w // 2 - int(2 * scale), oy - int(h * 0.15)),
        (ox - int(w * 0.22), oy + int(h * 0.08)),
        (ox, oy - h // 2),
        (ox + int(w * 0.22), oy + int(h * 0.08)),
        (ox + w // 2 + int(2 * scale), oy - int(h * 0.15)),
        (ox + w // 2, oy + h // 2),
    )
    pygame.draw.polygon(s, (255, 206, 54), pts)
    pygame.draw.polygon(s, (255, 245, 185), pts, 2)
    pygame.draw.rect(s, (215, 148, 22), (ox - w // 2, oy + h // 2 - max(3, int(5 * scale)), w, max(3, int(5 * scale))), border_radius=2)
    pygame.draw.circle(s, (240, 65, 95), (ox, oy + int(h * 0.16)), max(2, int(3 * scale)))
    pygame.draw.circle(s, (55, 235, 170), (ox - int(w * 0.28), oy + int(h * 0.22)), max(2, int(2.2 * scale)))
    pygame.draw.circle(s, (55, 235, 170), (ox + int(w * 0.28), oy + int(h * 0.22)), max(2, int(2.2 * scale)))
    screen.blit(s, s.get_rect(center=(int(cx), int(cy))))

def _draw_rewards_sparkle(screen, x, y, size, color):
    """Étoile scintillante à 4 branches."""
    if size < 2:
        return
    pts = (
        (x, y - size),
        (x + max(1, size // 4), y - max(1, size // 4)),
        (x + size, y),
        (x + max(1, size // 4), y + max(1, size // 4)),
        (x, y + size),
        (x - max(1, size // 4), y + max(1, size // 4)),
        (x - size, y),
        (x - max(1, size // 4), y - max(1, size // 4)),
    )
    pygame.draw.polygon(screen, color, pts)

def draw_exceptional_rewards_background(screen, t):
    """Fond salle aux trésors pour l'écran Récompenses : rayons dorés, coffres en relief et poussière d'or."""
    cx = WINDOW_WIDTH // 2
    screen.blit(_get_rewards_bg_base(), (0, 0))

    # Faisceaux lumineux tournants (god-rays) en deux couches derrière le coffre du jour
    ray_cx, ray_cy = cx, 134
    rays = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    num_rays = 12
    spread = 0.11
    for i in range(num_rays):
        ang = t * 0.14 + i * (math.pi * 2 / num_rays)
        col_long = (255, 215, 95, 11) if i % 2 == 0 else (90, 255, 170, 8)
        col_near = (255, 224, 120, 14) if i % 2 == 0 else (110, 255, 185, 10)
        for ray_len, col in ((470, col_long), (245, col_near)):
            p1 = (ray_cx + math.cos(ang - spread) * ray_len, ray_cy + math.sin(ang - spread) * ray_len)
            p2 = (ray_cx + math.cos(ang + spread) * ray_len, ray_cy + math.sin(ang + spread) * ray_len)
            pygame.draw.polygon(rays, col, ((ray_cx, ray_cy), p1, p2))

    # Anneau lumineux doux qui respire derrière le coffre du jour
    pulse_r = int(170 + 10 * math.sin(t * 1.8))
    pygame.draw.circle(rays, (255, 215, 95, 24), (ray_cx, ray_cy), pulse_r, 2)
    pygame.draw.circle(rays, (90, 255, 170, 18), (ray_cx, ray_cy), pulse_r + 22, 1)

    # Arche dorée élégante dans la bande libre sous les paliers (entre y=400 et y=490)
    arc_pts = []
    for k in range(25):
        frac = k / 24.0
        ax = int(58 + frac * (WINDOW_WIDTH - 116))
        ay = int(448 - math.sin(frac * math.pi) * 20 + math.sin(t * 1.4 + frac * 4.0) * 2.5)
        arc_pts.append((ax, ay))
    pygame.draw.lines(rays, (255, 215, 100, 48), False, arc_pts, 2)
    pygame.draw.lines(rays, (95, 255, 175, 26), False, [(x, y + 4) for x, y in arc_pts], 1)
    screen.blit(rays, (0, 0))

    # Coffres flottants dans les espaces dégagés (flancs du coffre du jour + bande basse)
    _draw_rewards_chest(
        screen, 84, 152 + math.sin(t * 1.35) * 6,
        scale=1.05, body=(20, 118, 70), lid=(42, 172, 104), trim=(255, 210, 74), glow=(70, 255, 160),
    )
    _draw_rewards_chest(
        screen, WINDOW_WIDTH - 84, 152 + math.sin(t * 1.35 + 1.9) * 6,
        scale=1.05, body=(68, 44, 128), lid=(114, 72, 196), trim=(255, 210, 74), glow=(195, 130, 255),
    )
    _draw_rewards_chest(
        screen, cx, 446 + math.sin(t * 1.2 + 0.9) * 4,
        scale=1.18, body=(148, 36, 48), lid=(208, 56, 68), trim=(255, 214, 78), glow=(255, 195, 75),
    )

    # Trésors latéraux dans les espaces libres (bande basse et flancs de la 2e rangée)
    _draw_rewards_gem(screen, 118, 444 + math.sin(t * 1.6 + 0.4) * 5, r=14, col=(35, 225, 245), light=(195, 252, 255))
    _draw_rewards_crown(screen, WINDOW_WIDTH - 118, 444 + math.sin(t * 1.5 + 2.3) * 5, scale=1.05)
    _draw_rewards_gem(screen, 48, 368 + math.sin(t * 1.7 + 1.2) * 4, r=10, col=(65, 235, 145), light=(205, 255, 225))
    _draw_rewards_gem(screen, WINDOW_WIDTH - 48, 368 + math.sin(t * 1.7 + 3.1) * 4, r=10, col=(255, 130, 195), light=(255, 225, 242))

    # Poussière d'or montante douce
    for i in range(28):
        speed = 16 + (i % 5) * 6
        px = int((i * 59 + math.sin(t * 0.9 + i) * 14) % WINDOW_WIDTH)
        py = int((WINDOW_HEIGHT - ((i * 47 + t * speed) % (WINDOW_HEIGHT + 24))) + 12)
        twinkle = 0.55 + 0.45 * math.sin(t * 3.0 + i * 1.3)
        if i % 3 == 0:
            col = (int(255 * twinkle), int(225 * twinkle), int(115 * twinkle))
        elif i % 3 == 1:
            col = (int(110 * twinkle), int(255 * twinkle), int(175 * twinkle))
        else:
            col = (int(255 * twinkle), int(245 * twinkle), int(195 * twinkle))
        pygame.draw.circle(screen, col, (px, py), 1 + (i % 2))

    # Étoiles scintillantes (sparkles) autour des trésors
    sparkle_spots = (
        (54, 108, 0.0), (118, 190, 1.1), (WINDOW_WIDTH - 54, 112, 2.2), (WINDOW_WIDTH - 118, 192, 3.0),
        (185, 434, 0.7), (WINDOW_WIDTH - 185, 434, 1.8), (cx - 48, 460, 2.6), (cx + 48, 428, 3.8),
        (26, 230, 1.5), (WINDOW_WIDTH - 26, 230, 2.9),
    )
    for sx, sy, phase in sparkle_spots:
        amp = 0.5 + 0.5 * math.sin(t * 2.6 + phase)
        if amp > 0.25:
            sz = int(3 + amp * 5)
            col = (255, 238, 150) if phase < 2.0 else (165, 255, 205)
            _draw_rewards_sparkle(screen, sx, sy, sz, col)

def draw_exceptional_play_menu_background(screen, t):
    """Fond unique du menu modes (après JEU) — différent du menu principal."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Dégradé vertical noir → indigo (pas le rouge du menu principal)
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        wave = 0.5 + 0.5 * math.sin(t * 0.5 + k * 4)
        r = int(6 + 10 * wave)
        g = int(8 + 28 * k)
        b = int(30 + 90 * k + 20 * wave)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Grille perspective (sol type arcade / tunnel)
    horizon = int(WINDOW_HEIGHT * 0.38)
    pygame.draw.rect(screen, (8, 12, 40), (0, horizon, WINDOW_WIDTH, WINDOW_HEIGHT - horizon))
    vanishing_x = cx + int(math.sin(t * 0.4) * 20)
    for i in range(14):
        y = horizon + int((i / 13.0) ** 1.6 * (WINDOW_HEIGHT - horizon))
        shade = 30 + i * 8
        pygame.draw.line(screen, (20, 40, min(255, shade + 40)), (0, y), (WINDOW_WIDTH, y), 1)
    for i in range(-10, 11):
        x0 = vanishing_x + i * 8
        x1 = cx + i * 70
        pygame.draw.line(
            screen, (40, 70, 140),
            (x0, horizon), (x1, WINDOW_HEIGHT), 1,
        )

    # Portails / modes : cercles flottants derrière les boutons
    portal_colors = (
        (40, 100, 255),   # classique
        (180, 60, 255),   # classé
        (0, 200, 150),    # créatif
        (255, 150, 40),   # concours
    )
    portal_ys = (170 + 29, 245 + 29, 320 + 29, 395 + 29)
    for i, (color, py) in enumerate(zip(portal_colors, portal_ys)):
        pulse = 0.7 + 0.3 * math.sin(t * 2.2 + i)
        radius = int(36 + 6 * pulse)
        # Glow
        glow = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*color, 35), (radius * 2, radius * 2), radius * 2)
        pygame.draw.circle(glow, (*color, 90), (radius * 2, radius * 2), radius)
        screen.blit(glow, (cx - radius * 2 - 160, py - radius * 2))
        # Anneau tournant
        for a in range(3):
            start = t * (1.5 + i * 0.2) + a * 2.1
            pygame.draw.arc(
                screen, color,
                (cx - 160 - radius, py - radius, radius * 2, radius * 2),
                start, start + 1.2, 3,
            )

    # Pluie de points qui tombent (pas d'orbites comme le menu principal)
    for i in range(55):
        speed = 40 + (i % 7) * 18
        px = (i * 37 + int(t * 15)) % WINDOW_WIDTH
        py = int((i * 53 + t * speed) % (WINDOW_HEIGHT + 40)) - 20
        size = 2 + (i % 3)
        bright = 180 + (i * 13) % 75
        pygame.draw.circle(screen, (bright, bright - 40, 80), (px, py), size)

    # Fantômes qui traversent horizontalement à différentes hauteurs (pas une poursuite)
    ghost_rows = (
        (130, RED, 55),
        (WINDOW_HEIGHT - 100, BLUE, -70),
        (WINDOW_HEIGHT // 2 + 20, GHOST_ORANGE, 40),
    )
    for gy, gcolor, speed in ghost_rows:
        gx = int((t * speed) % (WINDOW_WIDTH + 60)) - 30
        if speed < 0:
            gx = WINDOW_WIDTH - gx
        _draw_bg_ghost(screen, gx, gy + int(math.sin(t * 2 + gy) * 6), gcolor)

    # Petit Muncher qui zigzague en bas
    zig_x = int(WINDOW_WIDTH * (0.5 + 0.4 * math.sin(t * 1.1)))
    zig_y = WINDOW_HEIGHT - 48 + int(math.sin(t * 3.5) * 6)
    facing = 1 if math.cos(t * 1.1) >= 0 else -1
    draw_muncher_body(
        screen, zig_x, zig_y, 14, MUNCHER_TEAL, (facing, 0),
        abs(math.sin(t * 12)) > 0.3, (8, 8, 24),
    )

    # Éclairs / traits d'énergie latéraux
    for i in range(6):
        side = -1 if i % 2 == 0 else 1
        x = cx + side * (180 + i * 12)
        y0 = int(80 + (i * 90 + t * 80) % (WINDOW_HEIGHT - 120))
        pygame.draw.line(
            screen, (100, 180, 255),
            (x, y0), (x + side * 25, y0 + 40), 2,
        )

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 16 + i * 12),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

def draw_exceptional_main_menu_background(screen, t):
    """Font d'écran exceptionnel du menu principal — 100% dessiné (pas d'images)."""
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2

    # Ciel arcade profond animé
    for y in range(0, WINDOW_HEIGHT, 2):
        k = y / max(1, WINDOW_HEIGHT - 1)
        pulse = 0.5 + 0.5 * math.sin(t * 0.55 + k * 3.2)
        r = int(4 + 18 * k + 10 * pulse)
        g = int(2 + 8 * (1 - k))
        b = int(18 + 70 * k + 25 * pulse)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Léger voile central sous les effets (lisibilité sans trou vide)
    veil = pygame.Surface((280, 320), pygame.SRCALPHA)
    veil.fill((0, 0, 30, 40))
    screen.blit(veil, (cx - 140, cy - 160))

    # Grand Muncher watermark au centre
    big_r = 118 + int(8 * math.sin(t * 1.3))
    pac_layer = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    mouth_open = 0.4 + 0.2 * abs(math.sin(t * 6))
    rx, ry = int(big_r * 1.1), int(big_r * 0.85)
    pygame.draw.ellipse(pac_layer, (40, 220, 200, 45), (cx - rx, cy - ry, rx * 2, ry * 2))
    mouth = [
        (cx, cy),
        (cx + rx, cy - int(ry * mouth_open)),
        (cx + rx, cy + int(ry * mouth_open)),
    ]
    pygame.draw.polygon(pac_layer, (6, 6, 22, 70), mouth)
    pygame.draw.circle(pac_layer, (20, 20, 40, 90), (cx + 18, cy - 40), 10)
    screen.blit(pac_layer, (0, 0))

    # Anneaux néon autour du centre
    for i in range(5):
        radius = 70 + i * 34 + int(10 * math.sin(t * 1.4 + i))
        hue = t * 50 + i * 55
        r = int(100 + 120 * abs(math.sin(math.radians(hue))))
        g = int(80 + 100 * abs(math.sin(math.radians(hue + 90))))
        b = int(160 + 80 * abs(math.sin(math.radians(hue + 180))))
        start = t * (0.8 + i * 0.15) + i * 0.4
        pygame.draw.arc(
            screen, (r, g, b),
            (cx - radius, cy - radius, radius * 2, radius * 2),
            start, start + 2.0, 3,
        )

    # Carrés / gemmes qui orbitent dans le centre
    palette = (
        (255, 70, 90), (80, 200, 255), (255, 210, 60),
        (160, 90, 255), (70, 230, 160), (255, 140, 40),
    )
    for i in range(16):
        ang = t * (0.7 + (i % 3) * 0.15) + i * (math.pi * 2 / 16)
        dist = 95 + (i % 4) * 28 + 8 * math.sin(t * 2 + i)
        x = cx + int(math.cos(ang) * dist)
        y = cy + int(math.sin(ang) * dist * 0.85)
        size = 10 + (i % 4) * 4
        color = palette[i % len(palette)]
        rot = t * 40 + i * 25
        rad = math.radians(rot)
        half = size / 2
        pts = []
        for dx, dy in ((-half, -half), (half, -half), (half, half), (-half, half)):
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)
            pts.append((x + int(rx), y + int(ry)))
        pygame.draw.polygon(screen, color, pts)
        pygame.draw.polygon(screen, (255, 255, 255), pts, 1)

    # Points / pacgommes qui tournent près du centre
    for i in range(24):
        ang = -t * 1.1 + i * (math.pi * 2 / 24)
        dist = 55 + 12 * math.sin(t * 3 + i)
        x = cx + int(math.cos(ang) * dist)
        y = cy + int(math.sin(ang) * dist)
        big = i % 6 == 0
        pygame.draw.circle(screen, (255, 230, 100), (x, y), 7 if big else 3)

    # Halo doré doux
    halo = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(12, 0, -1):
        radius = int(60 + i * 14 + 6 * math.sin(t * 1.2))
        a = max(0, 12 - i)
        pygame.draw.circle(halo, (40, 200, 180, a), (cx, cy), radius)
    screen.blit(halo, (0, 0))

    # Couloirs de labyrinthe neon (style arcade)
    maze_blue = (20, 40, int(160 + 60 * math.sin(t)))
    maze_glow = (60, 120, 255)
    lane_y = [88, WINDOW_HEIGHT - 70]
    for ly in lane_y:
        pygame.draw.line(screen, maze_blue, (20, ly), (WINDOW_WIDTH - 20, ly), 6)
        pygame.draw.line(screen, maze_glow, (20, ly), (WINDOW_WIDTH - 20, ly), 2)
    for lx in (28, WINDOW_WIDTH - 28):
        pygame.draw.line(screen, maze_blue, (lx, 40), (lx, WINDOW_HEIGHT - 40), 5)
        pygame.draw.line(screen, maze_glow, (lx, 40), (lx, WINDOW_HEIGHT - 40), 1)

    # Points qui défilent dans les couloirs
    for row_i, ly in enumerate(lane_y):
        for i in range(22):
            px = int((i * 38 + t * (70 if row_i == 0 else -55)) % (WINDOW_WIDTH - 40)) + 20
            big = ((i + row_i) % 8 == 0)
            r = 8 if big else 3
            col = (255, 240, 120) if big else (255, 210, 60)
            pygame.draw.circle(screen, col, (px, ly), r)
            if big:
                pygame.draw.circle(screen, (255, 255, 200), (px, ly), r + 3, 1)

    # Poursuite : Muncher + fantômes sur la piste du haut
    chase_y = lane_y[0]
    pac_x = int((t * 110) % (WINDOW_WIDTH + 80)) - 40
    mouth_open = abs(math.sin(t * 10)) > 0.3
    draw_muncher_body(screen, pac_x, chase_y, 16, MUNCHER_TEAL, (1, 0), mouth_open, (4, 4, 16))
    ghost_cols = (RED, BLUE, GHOST_ORANGE, GHOST_PINK)
    for i, gc in enumerate(ghost_cols):
        gx = pac_x - 45 - i * 38
        if gx < -20:
            gx += WINDOW_WIDTH + 120
        _draw_bg_ghost(screen, gx, chase_y, gc)

    # Étoiles partout (y compris centre, plus discrètes)
    for i in range(56):
        sx = (i * 73 + int(t * 12)) % WINDOW_WIDTH
        sy = (i * 97 + int(math.sin(t + i) * 4)) % WINDOW_HEIGHT
        twinkle = 0.4 + 0.6 * abs(math.sin(t * 3 + i * 0.7))
        near_center = abs(sx - cx) < 130 and abs(sy - cy) < 150
        size = 1 + int((1 if near_center else 2) * twinkle)
        c = int((120 if near_center else 160) + 95 * twinkle)
        pygame.draw.circle(screen, (c, c, min(255, c + 40)), (sx, sy), size)

    # Logo ORBERUSH procédural en haut
    _draw_procedural_pacman_logo(screen, cx, 40, t)

    # Vignette
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(6):
        pygame.draw.rect(
            vignette, (0, 0, 0, 18 + i * 14),
            (i * 14, i * 12, WINDOW_WIDTH - i * 28, WINDOW_HEIGHT - i * 24),
            14,
        )
    screen.blit(vignette, (0, 0))

def _draw_procedural_pacman_logo(screen, cx, y, t):
    """Titre ORBERUSH stylé, dessiné sans police image."""
    # Halo sous le titre
    glow = pygame.Surface((340, 70), pygame.SRCALPHA)
    pulse = 0.6 + 0.4 * math.sin(t * 2.2)
    pygame.draw.ellipse(glow, (40, 220, 200, int(50 * pulse)), (0, 10, 340, 50))
    screen.blit(glow, (cx - 170, y - 28))

    # Muncher icône à gauche du titre
    icon_x = cx - 148
    draw_muncher_body(screen, icon_x, y, 18, MUNCHER_TEAL, (1, 0), True, (8, 8, 24))

    # Lettres en blocs néon
    font = pygame.font.SysFont("segoeuiblack", 42, bold=True)
    if font is None:
        font = pygame.font.Font(None, 54)
    label = "ORBERUSH"
    # Ombre
    shadow = font.render(label, True, (40, 10, 80))
    screen.blit(shadow, shadow.get_rect(center=(cx + 18 + 3, y + 3)))
    # Dégradé simulé : 2 couches
    main = font.render(label, True, (80, 240, 220))
    edge = font.render(label, True, (30, 160, 180))
    rect = main.get_rect(center=(cx + 18, y))
    screen.blit(edge, (rect.x, rect.y + 2))
    screen.blit(main, rect)
    # Soulignement animé
    w = main.get_width()
    dash = int((t * 80) % max(1, w + 40))
    pygame.draw.line(
        screen, (80, 180, 255),
        (cx + 18 - w // 2, y + 26),
        (cx + 18 - w // 2 + min(w, dash), y + 26),
        3,
    )

def draw_animated_screen_font_background(screen, t):
    """Fond d'écran du menu comptes : entièrement dessiné (aucune image font)."""
    # Dégradé animé sombre → violet / bleu nuit
    for y in range(0, WINDOW_HEIGHT, 2):
        wave = 0.5 + 0.5 * math.sin(t * 0.4 + y * 0.015)
        r = int(8 + 22 * wave)
        g = int(4 + 10 * (1.0 - wave))
        b = int(28 + 55 * wave)
        pygame.draw.line(screen, (r, g, b), (0, y), (WINDOW_WIDTH, y), 2)

    # Grille de néon qui pulse
    grid_alpha_pulse = 0.55 + 0.45 * math.sin(t * 1.1)
    grid_color = (
        int(40 + 50 * grid_alpha_pulse),
        int(20 + 30 * grid_alpha_pulse),
        int(90 + 80 * grid_alpha_pulse),
    )
    spacing = 36
    offset = int((t * 18) % spacing)
    for x in range(-spacing + offset, WINDOW_WIDTH + spacing, spacing):
        pygame.draw.line(screen, grid_color, (x, 0), (x, WINDOW_HEIGHT), 1)
    for y in range(-spacing + offset, WINDOW_HEIGHT + spacing, spacing):
        pygame.draw.line(screen, grid_color, (0, y), (WINDOW_WIDTH, y), 1)

    # Anneaux concentriques tournants
    cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2
    for i in range(6):
        radius = 70 + i * 48 + int(math.sin(t * 0.9 + i) * 10)
        hue = (t * 40 + i * 50) % 360
        # Approximation RGB à partir d'un angle
        r = int(120 + 100 * math.sin(math.radians(hue)))
        g = int(80 + 90 * math.sin(math.radians(hue + 120)))
        b = int(160 + 80 * math.sin(math.radians(hue + 240)))
        start = t * (0.6 + i * 0.12) + i
        pygame.draw.arc(
            screen, (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))),
            (cx - radius, cy - radius, radius * 2, radius * 2),
            start, start + 1.8, 3,
        )

    # Carrés flottants générés (style "font" sans image)
    palette = (
        (255, 70, 90), (80, 200, 255), (255, 210, 60),
        (160, 90, 255), (70, 230, 160), (255, 140, 40),
    )
    for i in range(18):
        color = palette[i % len(palette)]
        size = 18 + (i % 5) * 10
        speed = 0.35 + (i % 4) * 0.1
        phase = i * 1.3
        x = int((0.5 + 0.45 * math.sin(t * speed + phase)) * WINDOW_WIDTH)
        y = int((0.5 + 0.4 * math.cos(t * speed * 0.85 + phase * 1.2)) * WINDOW_HEIGHT)
        angle = t * (25 + i * 5) + i * 20
        # Carré tourné via polygone
        rad = math.radians(angle)
        half = size / 2
        pts = []
        for dx, dy in ((-half, -half), (half, -half), (half, half), (-half, half)):
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)
            pts.append((x + int(rx), y + int(ry)))
        pygame.draw.polygon(screen, color, pts)
        pygame.draw.polygon(screen, (255, 255, 255), pts, 1)

    # Particules / points style pacgommes
    for i in range(40):
        px = (i * 89 + int(t * (30 + i % 6) * 10)) % (WINDOW_WIDTH + 30) - 15
        py = int((i * 47 + math.sin(t * 1.8 + i) * 14) % WINDOW_HEIGHT)
        big = (i % 7 == 0)
        radius = 7 if big else 3
        color = (255, 230, 90) if big else (255, 200, 60)
        pygame.draw.circle(screen, color, (px, py), radius)

    # Fantômes en orbite + Pac-Man
    orbit = t * 0.7
    ghost_colors = (RED, BLUE, GHOST_ORANGE, GHOST_PINK)
    for i, gcolor in enumerate(ghost_colors):
        ang = orbit + i * (math.pi / 2)
        gx = cx + int(math.cos(ang) * (WINDOW_WIDTH * 0.36))
        gy = cy + int(math.sin(ang) * (WINDOW_HEIGHT * 0.30))
        _draw_bg_ghost(screen, gx, gy, gcolor)
    px = cx + int(math.cos(orbit * 1.3) * (WINDOW_WIDTH * 0.18))
    py = 64 + int(math.sin(t * 2.0) * 10)
    _draw_bg_pacman(screen, px, py, 22)

    # Vignette pour lisibilité des comptes
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(7):
        a = 20 + i * 16
        pygame.draw.rect(
            vignette, (0, 0, 0, a),
            (i * 12, i * 10, WINDOW_WIDTH - i * 24, WINDOW_HEIGHT - i * 20),
            12,
        )
    screen.blit(vignette, (0, 0))

def _draw_music_note(screen, x, y, scale, color):
    """Note de musique simple (tête + hampe + crochet)."""
    hw, hh = int(11 * scale), int(8 * scale)
    stem_h = int(22 * scale)
    head = pygame.Rect(int(x), int(y), hw, hh)
    pygame.draw.ellipse(screen, color, head)
    stem_x = head.right - 1
    pygame.draw.line(screen, color, (stem_x, head.centery), (stem_x, head.centery - stem_h), max(2, int(2 * scale)))
    flag_top = (stem_x, head.centery - stem_h)
    pygame.draw.lines(
        screen, color, False,
        [flag_top, (stem_x + int(8 * scale), flag_top[1] + int(6 * scale)),
         (stem_x + int(3 * scale), flag_top[1] + int(12 * scale))],
        max(2, int(2 * scale)),
    )

_BG_THEMES = {
    "menu": ((6, 6, 18), (0, 16, 52), (0, 55, 175), (70, 140, 255)),
    "start": ((12, 6, 22), (32, 8, 48), (150, 70, 200), (230, 160, 255)),
    "shop": ((18, 10, 2), (52, 28, 6), (180, 110, 20), (255, 200, 70)),
    "boutique": ((18, 4, 28), (48, 8, 70), (160, 50, 200), (230, 140, 255)),
    "poche": ((4, 16, 14), (6, 42, 32), (20, 160, 110), (80, 230, 170)),
    "inventory": ((8, 10, 24), (14, 22, 50), (70, 100, 190), (140, 180, 255)),
    "pass": ((22, 10, 0), (55, 26, 4), (220, 100, 0), (255, 180, 60)),
    "music": ((8, 6, 22), (14, 8, 46), (0, 50, 150), (40, 120, 220)),
    "creative": ((2, 18, 16), (4, 40, 34), (0, 170, 140), (70, 255, 210)),
    "ranked": ((16, 4, 28), (40, 8, 58), (150, 50, 220), (220, 140, 255)),
    "trophy": ((18, 14, 2), (42, 32, 4), (200, 160, 20), (255, 220, 80)),
    "settings": ((10, 12, 16), (22, 26, 34), (90, 100, 120), (170, 185, 205)),
    "tutorial": ((4, 10, 24), (8, 28, 62), (0, 100, 200), (80, 180, 255)),
    "rewards": ((4, 24, 18), (8, 52, 34), (20, 195, 110), (255, 215, 95)),
    "perso": ((22, 8, 16), (50, 14, 36), (200, 70, 140), (255, 150, 200)),
    "play": ((20, 6, 6), (48, 10, 12), (190, 40, 40), (255, 110, 80)),
}

_PAGE_BG_GRADIENTS = {}

def _get_page_bg_gradient(theme):
    surf = _PAGE_BG_GRADIENTS.get(theme)
    if surf is not None:
        return surf
    top, bot, _, _ = _BG_THEMES.get(theme, _BG_THEMES["menu"])
    surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    for i in range(0, WINDOW_HEIGHT, 8):
        k = i / max(1, WINDOW_HEIGHT)
        col = (
            int(top[0] + (bot[0] - top[0]) * k),
            int(top[1] + (bot[1] - top[1]) * k),
            int(top[2] + (bot[2] - top[2]) * k),
        )
        pygame.draw.rect(surf, col, (0, i, WINDOW_WIDTH, 8))
    _PAGE_BG_GRADIENTS[theme] = surf
    return surf

def _draw_bg_star(screen, x, y, radius, color):
    pts = []
    for i in range(5):
        a = (i * 2 * math.pi / 5) - math.pi / 2
        pts.append((x + int(radius * math.cos(a)), y + int(radius * math.sin(a))))
        a += math.pi / 5
        pts.append((x + int(radius * 0.4 * math.cos(a)), y + int(radius * 0.4 * math.sin(a))))
    pygame.draw.polygon(screen, color, pts)

def _draw_bg_ghost(screen, x, y, color):
    draw_hunter_body(screen, x, y, 14, color)

def _draw_bg_pacman(screen, x, y, radius=18):
    draw_muncher_body(screen, x, y, radius, MUNCHER_TEAL, (1, 0), True, (6, 6, 18))

def _draw_page_background(screen, theme="menu", playing=False):
    """Fond décoratif selon le type de page."""
    t = pygame.time.get_ticks() / 1000.0
    theme = theme if theme in _BG_THEMES else "menu"
    _, _, frame, frame2 = _BG_THEMES[theme]
    screen.blit(_get_page_bg_gradient(theme), (0, 0))

    if theme == "menu":
        draw_exceptional_main_menu_background(screen, t)
    elif theme == "start":
        draw_animated_screen_font_background(screen, t)
    elif theme == "shop":
        draw_exceptional_shop_background(screen, t)
    elif theme == "boutique":
        draw_exceptional_boutique_background(screen, t)
    elif theme == "poche":
        draw_exceptional_poche_background(screen, t)
    elif theme == "inventory":
        draw_exceptional_inventory_background(screen, t)
    elif theme == "pass":
        for i in range(9):
            x = 40 + (i * 71) % (WINDOW_WIDTH - 70)
            y = int(60 + (i * 67) % (WINDOW_HEIGHT - 100) + math.sin(t + i) * 6)
            _draw_bg_star(screen, x, y, 10 + (i % 3) * 3, (255, 150, 40) if i % 2 else (255, 210, 80))
    elif theme == "music":
        cx, cy = WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 24
        ring_speed = 70 if playing else 48
        for i in range(7):
            radius = int((t * ring_speed + i * 46) % 340) + 12
            shade = max(22, 78 - radius // 6)
            pygame.draw.circle(screen, (shade, 24, min(120, shade + 36)), (cx, cy), radius, 2)

        def draw_vinyl(vx, vy, radius, spin):
            pygame.draw.circle(screen, (14, 14, 22), (vx, vy), radius)
            pygame.draw.circle(screen, (32, 32, 48), (vx, vy), radius, 2)
            for r in range(14, radius - 4, 6):
                pygame.draw.circle(screen, (40, 40, 62), (vx, vy), r, 1)
            pygame.draw.circle(screen, (170, 55, 95), (vx, vy), max(10, radius // 5))
            pygame.draw.circle(screen, (230, 190, 80), (vx, vy), 4)
            pygame.draw.arc(
                screen, (90, 90, 130),
                (vx - radius + 6, vy - radius + 6, (radius - 6) * 2, (radius - 6) * 2),
                spin, spin + 1.15, 2,
            )

        spin = t * (2.4 if playing else 0.45)
        draw_vinyl(58, WINDOW_HEIGHT - 78, 64, spin)
        draw_vinyl(WINDOW_WIDTH - 52, 78, 48, -spin * 0.8)
        note_specs = (
            (70, 150, 1.15, 0.85, (88, 130, 210)),
            (160, 430, 0.9, 1.15, (150, 95, 200)),
            (WINDOW_WIDTH - 120, 210, 1.05, 0.7, (90, 190, 210)),
            (WINDOW_WIDTH - 90, 470, 0.8, 1.35, (210, 150, 90)),
            (40, 300, 0.7, 0.95, (180, 110, 160)),
            (WINDOW_WIDTH // 2 - 40, WINDOW_HEIGHT - 90, 1.0, 1.05, (110, 200, 150)),
            (WINDOW_WIDTH // 2 + 90, 130, 0.75, 1.2, (220, 200, 90)),
        )
        for ox, oy, scale, speed, color in note_specs:
            _draw_music_note(screen, ox + math.sin(t * speed) * 14, oy + math.cos(t * speed * 0.8) * 18, scale, color)
        n_bars = 26
        bar_w, gap = 12, 8
        total = n_bars * (bar_w + gap) - gap
        x0 = (WINDOW_WIDTH - total) // 2
        amp = 42 if playing else 16
        eq_speed = 4.4 if playing else 1.3
        for i in range(n_bars):
            phase = t * eq_speed + i * 0.42
            height = 7 + (math.sin(phase) * 0.5 + 0.5) * amp
            height += (math.sin(phase * 0.33 + i * 0.7) * 0.5 + 0.5) * (12 if playing else 6)
            mix = i / max(1, n_bars - 1)
            color = (int(50 + mix * 40), int(140 + mix * 80) if playing else 90, int(220 - mix * 80))
            pygame.draw.rect(screen, color, (x0 + i * (bar_w + gap), WINDOW_HEIGHT - 8 - height, bar_w, height), border_radius=3)
    elif theme == "creative":
        for x in range(20, WINDOW_WIDTH, 30):
            pygame.draw.line(screen, (10, 50, 44), (x, 20), (x, WINDOW_HEIGHT - 20), 1)
        for y in range(20, WINDOW_HEIGHT, 30):
            pygame.draw.line(screen, (10, 50, 44), (20, y), (WINDOW_WIDTH - 20, y), 1)
        pygame.draw.circle(screen, (0, 200, 160), (WINDOW_WIDTH - 48, WINDOW_HEIGHT - 52), 10, 2)
    elif theme == "ranked":
        for i in range(6):
            y = int(80 + i * 85 + math.sin(t * 1.4 + i) * 8)
            pygame.draw.polygon(screen, (90, 30, 140), ((20, y), (48, y - 16), (48, y + 16)))
            pygame.draw.polygon(screen, (90, 30, 140), ((WINDOW_WIDTH - 20, y), (WINDOW_WIDTH - 48, y - 16), (WINDOW_WIDTH - 48, y + 16)))
    elif theme == "trophy":
        for i in range(8):
            x = 36 + (i * 80) % (WINDOW_WIDTH - 60)
            y = int(70 + (i * 55) % (WINDOW_HEIGHT - 110) + math.sin(t * 0.7 + i) * 5)
            _draw_bg_star(screen, x, y, 12, (230, 190, 50))
    elif theme == "settings":
        for i, (sx, sy) in enumerate(((70, 120), (WINDOW_WIDTH - 70, 180), (90, WINDOW_HEIGHT - 90))):
            ang = t * (0.6 if i % 2 == 0 else -0.5)
            pygame.draw.circle(screen, (70, 80, 95), (sx, sy), 22, 3)
            for k in range(6):
                a = ang + k * math.pi / 3
                pygame.draw.line(screen, (90, 100, 120), (sx, sy), (sx + int(math.cos(a) * 28), sy + int(math.sin(a) * 28)), 3)
    elif theme == "tutorial":
        for i in range(12):
            x = 40 + (i * 55) % (WINDOW_WIDTH - 70)
            y = int(90 + (i * 41) % (WINDOW_HEIGHT - 140) + math.sin(t + i) * 4)
            pygame.draw.circle(screen, (40, 90, 170), (x, y), 11, 2)
            q = get_game_font(18).render("?", True, (120, 180, 255))
            screen.blit(q, q.get_rect(center=(x, y)))
    elif theme == "rewards":
        draw_exceptional_rewards_background(screen, t)
    elif theme == "perso":
        for i, col in enumerate(((255, 80, 80), (80, 180, 255), (255, 160, 200), (255, 140, 40))):
            x = 70 + i * 160
            y = int(WINDOW_HEIGHT - 80 + math.sin(t + i) * 8)
            pygame.draw.circle(screen, col, (x % (WINDOW_WIDTH - 40), y), 16)
            pygame.draw.circle(screen, WHITE, (x % (WINDOW_WIDTH - 40), y), 16, 2)
    elif theme == "play":
        draw_exceptional_play_menu_background(screen, t)

    pygame.draw.rect(screen, frame, screen.get_rect().inflate(-6, -6), 4, border_radius=14)
    pygame.draw.rect(screen, frame2, screen.get_rect().inflate(-14, -14), 2, border_radius=12)

def _draw_music_listener_background(screen, playing=False):
    """Fond du menu musique (vinyles, notes, égaliseur)."""
    _draw_page_background(screen, "music", playing=playing)
