"""Raretés, descriptions, icônes d'objets, inventaire, vente, poche et boutique."""

import math
import pygame

from game.constants import (
    BLACK,
    BLUE,
    CAPACITE_MAX_LEVEL,
    DEFAULT_GAME_CHARACTER,
    MUNCHER_TEAL,
    ORBE_BLAST_BASE_RADIUS,
    RED,
    SHOP_CAPACITE_ITEMS,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_hunter_body,
    draw_muncher_body,
)
from game.assets import draw_retour_button, get_game_font
from game.backgrounds import _draw_page_background
from game.catalog import (
    ACCESSORY_TYPES,
    SHAPE_SKIN_BY_ID,
    draw_accessory_at,
    draw_shape_skin,
    resolve_shape_skin,
)
from game.entities import draw_character_theme, get_equipped_gadget, strip_capacites_from_inventaire
from game.market_data import build_vente_entries, capacite_display_name, get_vente_sell_prices


def game_gadget_button_rect(layout=None):
    """Zone du bouton gadget en partie (layout mobile ou défaut bas-droite)."""
    if layout is None:
        from game.mobile_layout import default_mobile_layout
        layout = default_mobile_layout()
    else:
        from game.mobile_layout import normalize_mobile_layout
        layout = normalize_mobile_layout(layout)
    size = int(layout["gadget_size"])
    return pygame.Rect(int(layout["gadget_x"]), int(layout["gadget_y"]), size, size)


def draw_game_gadget_button(
    screen,
    inventaire_items,
    *,
    gadget_cooldown=0,
    mort_cooldown=0,
    bombe_cooldown=0,
    gadget_cooldown_max=250,
    mort_cooldown_max=250,
    bombe_cooldown_max=250,
    mouse_pos=None,
    layout=None,
):
    """Bouton gadget en bas à droite si un gadget est équipé. Retourne le Rect ou None."""
    gadget = get_equipped_gadget(inventaire_items)
    if not gadget:
        return None
    rect = game_gadget_button_rect(layout)
    if mouse_pos is None:
        mouse_pos = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse_pos)

    gtype = gadget.get("type")
    if gtype == "mort":
        current_cd, max_cd = mort_cooldown, mort_cooldown_max or 250
    elif gtype == "bombe téléguidée":
        current_cd, max_cd = bombe_cooldown, bombe_cooldown_max or 250
    else:
        current_cd, max_cd = gadget_cooldown, gadget_cooldown_max or 250
    ready = current_cd <= 0

    fill = (36, 78, 48) if ready else (32, 34, 44)
    if hovered and ready:
        fill = (48, 110, 62)
    border = YELLOW if ready else (110, 120, 140)
    pygame.draw.rect(screen, (8, 10, 14), rect.move(2, 3), border_radius=14)
    pygame.draw.rect(screen, fill, rect, border_radius=14)
    pygame.draw.rect(screen, border, rect, 3, border_radius=14)

    icon_rect = pygame.Rect(rect.x + 10, rect.y + 8, rect.w - 20, rect.h - 28)
    draw_item_icon(screen, gtype, icon_rect)

    label = get_game_font(18).render("GADGET", True, WHITE if ready else (160, 165, 175))
    screen.blit(label, label.get_rect(midbottom=(rect.centerx, rect.bottom - 6)))

    if not ready and max_cd > 0:
        pct = max(0.0, min(1.0, 1.0 - (current_cd / max_cd)))
        overlay = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(overlay, (10, 12, 18, 150), overlay.get_rect(), border_radius=14)
        screen.blit(overlay, rect.topleft)
        # Anneau de recharge
        cx, cy = rect.center
        radius = 22
        pygame.draw.circle(screen, (50, 55, 65), (cx, cy - 4), radius, 3)
        if pct > 0:
            start = -math.pi / 2
            end = start + (2 * math.pi * pct)
            pts = [(cx, cy - 4)]
            steps = max(8, int(36 * pct))
            for i in range(steps + 1):
                a = start + (end - start) * (i / steps)
                pts.append((cx + radius * math.cos(a), (cy - 4) + radius * math.sin(a)))
            if len(pts) > 2:
                pygame.draw.polygon(screen, (0, 200, 90), pts)
        secs = max(1, (current_cd + 9) // 10)
        cd_txt = get_game_font(22).render(str(secs), True, WHITE)
        screen.blit(cd_txt, cd_txt.get_rect(center=(cx, cy - 4)))

    return rect

def get_item_rarity(item_type):
    """Retourne la rareté d'un objet et sa couleur
    Retourne: (rareté_nom, couleur) où couleur est (R, G, B)
    Vert = Rare, Bleu = Super rare, Violet = Épique, Jaune = Légendaire
    """
    # Définir la rareté de chaque objet
    rarity_map = {
        # Légendaire (Jaune) - Tous les objets avec bouton jaune
        'skin bleu': ('Légendaire', YELLOW),
        'skin orange': ('Légendaire', YELLOW),
        'skin rose': ('Légendaire', YELLOW),
        'skin rouge': ('Légendaire', YELLOW),
        'double longue vue': ('Super rare', BLUE),
        'mort': ('Légendaire', YELLOW),
        'pièce mythique': ('Légendaire', YELLOW),
        'gadget': ('Légendaire', YELLOW),
        'lunette': ('Légendaire', YELLOW),
        
        # Épique (Violet) - Tous les objets avec bouton violet
        'bombe téléguidée': ('Rare', (0, 255, 0)),
        'glace': ('Épique', (148, 0, 211)),
        'bon goût': ('Épique', (148, 0, 211)),
        'pas d\'indigestion': ('Épique', (148, 0, 211)),
        'puenteur': ('Épique', (148, 0, 211)),
        'explosion': ('Épique', (128, 0, 128)),
        'vision x': ('Épique', (128, 0, 128)),
        'feu': ('Épique', (128, 0, 128)),
        'tp': ('Épique', (128, 0, 128)),
        'pacgum': ('Épique', (128, 0, 128)),
        'invincibilité': ('Épique', (128, 0, 128)),
        'givre': ('Épique', (128, 0, 128)),
        'double gadget': ('Épique', (128, 0, 128)),
        
        # Super rare (Bleu) - Tous les objets avec bouton bleu
        'grosse armure': ('Super rare', BLUE),
        'armure de fer': ('Super rare', BLUE),
        'indigestion': ('Super rare', BLUE),
        'portail': ('Super rare', BLUE),
        'mur': ('Super rare', BLUE),
        'lave': ('Super rare', BLUE),
        'flamme': ('Super rare', BLUE),
        'bric': ('Super rare', BLUE),
        
        # Rare (Vert) - Tous les objets avec bouton vert
        'longue vue': ('Rare', (0, 255, 0)),
        'tir': ('Rare', (0, 255, 0)),
        'piège': ('Rare', (0, 255, 0)),
        'bon marché': ('Rare', (0, 255, 0)),
        'piquant': ('Rare', (0, 255, 0)),
        'bonbe': ('Rare', (0, 255, 0)),
        'bonne vue': ('Rare', (0, 255, 0)),
        'gel': ('Rare', (0, 255, 0)),
        'infra rouge': ('Rare', (0, 255, 0)),
        'coffre fort': ('Rare', (0, 255, 0)),
        'coffre au trésor': ('Rare', (0, 255, 0)),
    }
    
    return rarity_map.get(item_type, ('Commun', WHITE))

def get_item_description(item_type, capacite_items=None):
    """Description automatique d'un objet (survol magasin / inventaire)."""
    if not item_type:
        return None
    if capacite_items is None:
        capacite_items = []
    level = capacite_items.count(item_type)
    static = {
        'longue vue': "Longue-vue : Permet de collecter les points et pacgommes devant vous. Vous pouvez manger les fantômes vulnérables devant vous. Vous êtes protégé des fantômes devant vous.",
        'double longue vue': "Double longue-vue : Permet de collecter les points et pacgommes dans les 4 directions (haut, bas, gauche, droite). Vous pouvez manger les fantômes vulnérables dans les 4 directions. Vous êtes protégé des fantômes dans les 4 directions (mais pas sur votre case).",
        'puenteur': "Puenteur: Dans un rayon de 5 cases, les fantômes (sauf rouge) ont moins de chances de prendre le chemin le plus court vers toi.",
        'bon goût': "Bon goût: Équipe-le pour des coups critiques (1% si possédé, sinon 0.5%). +10 pacoins et arc-en-ciel.",
        'pas d\'indigestion': "Pas d'indigestion: Équipé, divise par 2 la chance d'avoir une indigestion.",
        'glace': "Glace: Crée de la glace derrière vous quand vous vous déplacez. Ralentit les fantômes et disparaît après 3 secondes.",
        'skin bleu': "Skin bleu: Vous traversez les fantômes bleus sans mourir. Vous ne pouvez pas être tué par les fantômes bleus.",
        'skin orange': "Skin orange: Vous avez 85% de chance de ne pas mourir si vous touchez un fantôme orange.",
        'skin rose': "Skin rose: Vous avez 75% de chance de ne pas mourir si vous touchez un fantôme rose.",
        'skin rouge': "Skin rouge: Vous avez 50% de chance de ne pas mourir si vous touchez un fantôme rouge.",
        'explosion': "Explosion: Clic gauche pour activer. Tue tous les fantômes. Pas de couronnes. Recharge: 25 secondes.",
        'vision x': "Vision X : Clic gauche pour activer. Fait disparaître les fantômes d'indigestion. Recharge : 1 minute (réduite par Bonne vue / Infrarouge).",
        'feu': "Feu: Clic gauche pour activer. Place du feu derrière le Muncher. Les fantômes qui marchent dessus fuient 10s. Recharge: 25 secondes.",
        'tir': "Tir: Clic gauche pour activer. Tire vers le fantôme le plus proche (traverse les murs, pas orange/rose). Le fantôme ne meurt que si le projectile le touche. Pas de couronnes. Recharge: 25 secondes.",
        'mort': "Mort: Clic gauche pour activer. Tue définitivement le fantôme le plus proche. Recharge: 1 minute.",
        'bombe téléguidée': "Bombe Téléguidée: Clic gauche pour activer. Contrôlez la bombe 10s, puis explosion (murs + fantômes). Recharge: 1 minute.",
        'piège': "Piège: Clic gauche pour poser un piège. Immobilise un fantôme 10s (pas orange/rose). Recharge: 25 secondes.",
        'tp': "TP: Clic gauche pour activer. Téléporte le Muncher sur un chemin accessible, le plus loin possible des fantômes et du feu. Jamais sur une pacgomme. Recharge : 25 secondes.",
        'portail': "Portail: Utilisez le clic gauche de la souris pour activer. 1ère utilisation : pose un portail à votre position. 2ème utilisation : pose un deuxième portail. Si vous entrez dans un portail, vous ressortez par l'autre. 3ème utilisation : enlève les portails. Temps de recharge de 25 secondes entre chaque utilisation.",
        'mur': "Mur: Utilisez le clic gauche de la souris pour activer. 1ère utilisation : crée un mur à votre position (si ce n'est pas déjà un mur). 2ème utilisation : enlève le mur créé. Temps de recharge de 25 secondes entre chaque utilisation.",
        'pièce mythique': "Pièce mythique: Une pièce légendaire aux pouvoirs mystiques. Double les pièces gagnées quand équipée.",
        'grosse armure': "Grosse armure: Une armure robuste qui vous protège. +1 vie quand équipée (et +2 vies si équipée avec l'armure de fer).",
        'armure de fer': "Armure de fer: Une armure robuste qui vous protège. +1 vie quand équipée (et +2 vies si équipée avec la grosse armure).",
        'flamme': "Flamme : Augmente la durée d'activation du feu de 50% quand équipée.",
        'givre': "Givre : Diminue encore plus la vitesse de déplacement des fantômes sur la glace si équipé avec le pouvoir 'glace'.",
        'infra rouge': "Infrarouge : Diminue le temps de rechargement de Vision X si équipé.",
        'bric': "Brique : Si équipé avec le gadget 'mur', permet de poser 2 murs (1ère et 2ème utilisation) puis de les enlever (3ème utilisation).",
        'coffre fort': "Coffre-fort : Si équipé, +100 pacoins et +2 couronnes à chaque niveau gagné.",
        'coffre au trésor': "Coffre au trésor: Si équipé, +100 pacoins et +2 couronnes à chaque niveau gagné.",
        'double gadget': "Double gadget: Alterne une utilisation sans recharge puis une avec recharge.",
        'lave': "Lave: Clic gauche pour activer. Place de la lave sous le Muncher. Les fantômes fuient 10s. Recharge: 25 secondes.",
    }
    if item_type in static:
        return static[item_type]
    # Capacités : toujours actives dès l'achat
    lv_txt = f" Niveau actuel : {level}." if level > 0 else " (toujours active une fois achetée)."
    if item_type == 'bon marché':
        return (
            "Bon marché: Baisse le prix de tous les articles du magasin "
            f"(-5 pacoins par niveau"
            + (f", donc -{level * 5} maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'gadget':
        return (
            "Gadget: Tes gadgets se rechargent plus vite "
            f"(-1 seconde de recharge par niveau"
            + (f", donc -{level}s maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'pacgum':
        return (
            "Orbe+: Agrandit la zone où l'orbe tue les fantômes "
            f"(+1 case par niveau, base {ORBE_BLAST_BASE_RADIUS}"
            + (f", donc rayon {ORBE_BLAST_BASE_RADIUS + level} maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'indigestion':
        return (
            "Indigestion: Réduit tes chances d'avoir une indigestion "
            f"(-10% par niveau"
            + (f", donc -{level * 10}% maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'gel':
        return (
            "Gel: Si tu as le pouvoir Glace, la glace dure plus longtemps "
            f"(+1 seconde par niveau"
            + (f", donc +{level}s maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'lunette':
        return (
            "Lunettes : Si tu as Longue-vue ou Double longue-vue, tu agis plus loin "
            f"(+1 case de portée par niveau"
            + (f", donc +{level} case(s) maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'invincibilité':
        return (
            "Invincibilité: Au début d'un niveau ou après une mort, tu restes invincible plus longtemps "
            f"(+1 seconde par niveau"
            + (f", donc +{level}s maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'piquant':
        return (
            "Piquant: Les fantômes pris dans un piège restent bloqués plus longtemps "
            f"(+1 seconde par niveau"
            + (f", donc +{level}s maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'bonne vue':
        return (
            "Bonne vue: Le gadget Vision X se recharge plus vite "
            f"(-2,5 secondes par niveau"
            + (f", donc -{level * 2.5:g}s maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    if item_type == 'bonbe':
        return (
            "Bombe : L'explosion de la bombe téléguidée est plus grande "
            f"(+1 case de rayon par niveau"
            + (f", donc +{level} case(s) maintenant" if level > 0 else "")
            + ")." + lv_txt
        )
    return None

def draw_rarity_tooltip(screen, mouse_pos, item_type):
    """Affiche la rareté à côté de la souris (vert rare, bleu super rare, jaune légendaire, violet épique)."""
    if not item_type or mouse_pos is None:
        return
    rarity_name, rarity_color = get_item_rarity(item_type)
    font_tip = pygame.font.Font(None, 26)
    tip_text = font_tip.render(rarity_name, True, rarity_color)
    pad_x, pad_y = 8, 5
    tip_w = tip_text.get_width() + pad_x * 2
    tip_h = tip_text.get_height() + pad_y * 2
    tip_x = mouse_pos[0] + 18
    tip_y = mouse_pos[1] + 18
    if tip_x + tip_w > WINDOW_WIDTH - 4:
        tip_x = mouse_pos[0] - tip_w - 12
    if tip_y + tip_h > WINDOW_HEIGHT - 4:
        tip_y = mouse_pos[1] - tip_h - 12
    tip_rect = pygame.Rect(tip_x, tip_y, tip_w, tip_h)
    pygame.draw.rect(screen, (15, 15, 20), tip_rect)
    pygame.draw.rect(screen, rarity_color, tip_rect, 2)
    screen.blit(tip_text, (tip_x + pad_x, tip_y + pad_y))

def draw_item_icon(screen, item_type, slot_rect):
    """Dessine l'icône d'un item d'inventaire dans slot_rect (pas d'emoji Unicode)."""
    if not item_type or slot_rect is None:
        return
    if item_type == 'puenteur':
        # Nuage de puanteur (vert nauséabond + vagues)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery
        pygame.draw.circle(screen, (90, 160, 40), (center_x, center_y + 2), 11)
        pygame.draw.circle(screen, (60, 120, 30), (center_x, center_y + 2), 11, 2)
        pygame.draw.circle(screen, (140, 200, 70), (center_x - 5, center_y - 2), 6)
        pygame.draw.circle(screen, (140, 200, 70), (center_x + 5, center_y - 1), 5)
        # Vagues d'odeur
        for i, dy in enumerate((-10, -13, -16)):
            y = center_y + dy
            pygame.draw.arc(
                screen, (180, 230, 90),
                (center_x - 7 + i, y - 3, 12 - i * 2, 8),
                0.2, 2.9, 2,
            )
    elif item_type == 'bon goût':
        # Dessiner un Pacman miniature avec un symbole de goût (étoile)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Pacman (cercle jaune avec bouche)
        pacman_radius = 10
        pacman_x = center_x - 5
        pacman_y = center_y

        # Dessiner le cercle de Pacman
        pygame.draw.circle(screen, MUNCHER_TEAL, (pacman_x, pacman_y), pacman_radius)

        # Dessiner la bouche de Pacman (triangle noir)
        mouth_points = [
            (pacman_x, pacman_y),
            (pacman_x + pacman_radius, pacman_y - pacman_radius // 2),
            (pacman_x + pacman_radius, pacman_y + pacman_radius // 2)
        ]
        pygame.draw.polygon(screen, BLACK, mouth_points)

        # Symbole de goût (étoile rose) à droite de Pacman
        star_x = center_x + 8
        star_y = center_y
        star_size = 6

        # Dessiner une étoile (5 branches)
        star_points = []
        for i in range(5):
            angle = (i * 2 * math.pi / 5) - math.pi / 2
            # Point extérieur
            outer_x = star_x + star_size * math.cos(angle)
            outer_y = star_y + star_size * math.sin(angle)
            star_points.append((outer_x, outer_y))
            # Point intérieur
            inner_angle = angle + math.pi / 5
            inner_x = star_x + (star_size * 0.4) * math.cos(inner_angle)
            inner_y = star_y + (star_size * 0.4) * math.sin(inner_angle)
            star_points.append((inner_x, inner_y))

        pygame.draw.polygon(screen, (148, 0, 211), star_points)  # Violet
    elif item_type == 'pas d\'indigestion':
        # Dessiner un Pacman miniature avec un symbole de protection (bouclier)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Pacman (cercle jaune avec bouche)
        pacman_radius = 10
        pacman_x = center_x - 5
        pacman_y = center_y

        # Dessiner le cercle de Pacman
        pygame.draw.circle(screen, MUNCHER_TEAL, (pacman_x, pacman_y), pacman_radius)

        # Dessiner la bouche de Pacman (triangle noir)
        mouth_points = [
            (pacman_x, pacman_y),
            (pacman_x + pacman_radius, pacman_y - pacman_radius // 2),
            (pacman_x + pacman_radius, pacman_y + pacman_radius // 2)
        ]
        pygame.draw.polygon(screen, BLACK, mouth_points)

        # Bouclier bleu à droite de Pacman
        shield_x = center_x + 8
        shield_y = center_y
        shield_width = 8
        shield_height = 10

        # Dessiner un bouclier (forme de losange/écu)
        shield_points = [
            (shield_x, shield_y - shield_height // 2),  # Haut
            (shield_x + shield_width // 2, shield_y),  # Droite
            (shield_x, shield_y + shield_height // 2),  # Bas
            (shield_x - shield_width // 2, shield_y)   # Gauche
        ]
        pygame.draw.polygon(screen, (148, 0, 211), shield_points)  # Violet
        pygame.draw.polygon(screen, WHITE, shield_points, 1)  # Bordure blanche
    elif item_type == 'longue vue' or item_type == 'double longue vue':
        # Dessiner un Pacman miniature avec une torche devant lui (et derrière pour double longue vue)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Pacman (cercle jaune avec bouche)
        pacman_radius = 10
        # Position de Pacman : au centre pour double longue vue, à gauche pour simple
        if item_type == 'double longue vue':
            pacman_x = center_x  # Pacman au centre pour double longue vue
        else:
            pacman_x = center_x - 5  # Pacman à gauche pour simple longue vue
        pacman_y = center_y

        # Variables pour les torches
        stick_width = 2
        stick_height = 8

        # Pour la double longue vue, dessiner d'abord la torche derrière
        if item_type == 'double longue vue':
            # Torche derrière Pacman (à gauche)
            torch_x_back = pacman_x - 12  # Torche à gauche de Pacman (derrière)
            torch_y_back = center_y
            stick_rect_back = pygame.Rect(torch_x_back - stick_width // 2, torch_y_back - stick_height // 2, stick_width, stick_height)
            pygame.draw.rect(screen, (139, 69, 19), stick_rect_back)  # Marron
            flame_x_back = torch_x_back
            flame_y_back = torch_y_back - stick_height // 2 - 2
            flame_points_back = [
                (flame_x_back, flame_y_back - 4),
                (flame_x_back - 3, flame_y_back),
                (flame_x_back, flame_y_back + 2),
                (flame_x_back + 3, flame_y_back)
            ]
            pygame.draw.polygon(screen, (255, 165, 0), flame_points_back)
            inner_flame_points_back = [
                (flame_x_back, flame_y_back - 2),
                (flame_x_back - 1, flame_y_back),
                (flame_x_back, flame_y_back + 1),
                (flame_x_back + 1, flame_y_back)
            ]
            pygame.draw.polygon(screen, (255, 255, 200), inner_flame_points_back)

        # Dessiner le cercle de Pacman
        pygame.draw.circle(screen, MUNCHER_TEAL, (pacman_x, pacman_y), pacman_radius)

        # Dessiner la bouche de Pacman (triangle noir)
        mouth_points = [
            (pacman_x, pacman_y),
            (pacman_x + pacman_radius, pacman_y - pacman_radius // 2),
            (pacman_x + pacman_radius, pacman_y + pacman_radius // 2)
        ]
        pygame.draw.polygon(screen, BLACK, mouth_points)

        # Torche devant Pacman (bâton + flamme)
        if item_type == 'double longue vue':
            torch_x = pacman_x + 12  # Torche à droite de Pacman (devant) pour double longue vue
        else:
            torch_x = center_x + 5  # Torche à droite pour simple longue vue
        torch_y = center_y

        # Bâton de la torche (rectangle marron)
        stick_rect = pygame.Rect(torch_x - stick_width // 2, torch_y - stick_height // 2, stick_width, stick_height)
        pygame.draw.rect(screen, (139, 69, 19), stick_rect)  # Marron

        # Flamme de la torche (triangle orange/jaune)
        flame_x = torch_x
        flame_y = torch_y - stick_height // 2 - 2
        flame_points = [
            (flame_x, flame_y - 4),  # Pointe de la flamme
            (flame_x - 3, flame_y),  # Gauche
            (flame_x, flame_y + 2),  # Bas
            (flame_x + 3, flame_y)   # Droite
        ]
        # Flamme extérieure (orange)
        pygame.draw.polygon(screen, (255, 165, 0), flame_points)
        # Flamme intérieure (jaune clair)
        inner_flame_points = [
            (flame_x, flame_y - 2),
            (flame_x - 1, flame_y),
            (flame_x, flame_y + 1),
            (flame_x + 1, flame_y)
        ]
        pygame.draw.polygon(screen, (255, 255, 200), inner_flame_points)
    elif item_type == 'glace':
        # Dessiner une case de glace (bleu avec motif gelé)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery
        ice_color = BLUE
        pygame.draw.circle(screen, ice_color, (center_x, center_y), 12)
        pygame.draw.circle(screen, (100, 180, 255), (center_x, center_y), 12, 2)

        # Dessiner des lignes blanches pour l'effet de glace
        pygame.draw.line(screen, (255, 255, 255),
                       (center_x - 8, center_y),
                       (center_x + 8, center_y), 2)
        pygame.draw.line(screen, (255, 255, 255),
                       (center_x, center_y - 8),
                       (center_x, center_y + 8), 2)

        # Dessiner de petits cristaux de glace
        for ox, oy in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
            pygame.draw.circle(screen, (255, 255, 255), (center_x + ox, center_y + oy), 2)
    elif item_type == 'skin bleu':
        draw_muncher_body(
            screen, slot_rect.centerx, slot_rect.centery, 10,
            (173, 216, 230), (1, 0), True, BLACK,
        )
    elif item_type == 'skin orange':
        draw_muncher_body(
            screen, slot_rect.centerx, slot_rect.centery, 10,
            (255, 165, 0), (1, 0), True, BLACK,
        )
    elif item_type == 'skin rose':
        draw_muncher_body(
            screen, slot_rect.centerx, slot_rect.centery, 10,
            (255, 192, 203), (1, 0), True, BLACK,
        )
    elif item_type == 'skin rouge':
        draw_muncher_body(
            screen, slot_rect.centerx, slot_rect.centery, 10,
            RED, (1, 0), True, BLACK,
        )
    elif item_type == 'lave':
        # Dessiner de la lave (cercle rouge foncé avec effet de bulle)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal de la lave (rouge foncé/orange foncé)
        lave_radius = 12
        pygame.draw.circle(screen, (200, 50, 0), (center_x, center_y), lave_radius)  # Rouge foncé
        pygame.draw.circle(screen, (255, 100, 0), (center_x, center_y), lave_radius - 2)  # Orange foncé intérieur

        # Dessiner quelques bulles de lave (petits cercles)
        bubble_positions = [
            (center_x - 3, center_y - 3),
            (center_x + 3, center_y - 2),
            (center_x - 2, center_y + 3),
            (center_x + 2, center_y + 2),
        ]
        for bubble_x, bubble_y in bubble_positions:
            pygame.draw.circle(screen, (255, 150, 50), (bubble_x, bubble_y), 2)  # Orange clair pour les bulles
    elif item_type == 'feu':
        # Dessiner du feu (flamme rouge-orange)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal du feu (rouge-orange)
        feu_radius = 12
        pygame.draw.circle(screen, (255, 69, 0), (center_x, center_y), feu_radius)  # Rouge-orange
        pygame.draw.circle(screen, (255, 140, 0), (center_x, center_y), feu_radius - 3)  # Orange intérieur

        # Dessiner des flammes (petites formes triangulaires)
        flame_positions = [
            (center_x - 4, center_y - 4),
            (center_x + 4, center_y - 3),
            (center_x - 3, center_y + 4),
            (center_x + 3, center_y + 3),
        ]
        for flame_x, flame_y in flame_positions:
            # Petite flamme (triangle pointant vers le haut)
            flame_points = [
                (flame_x, flame_y - 3),
                (flame_x - 2, flame_y + 2),
                (flame_x + 2, flame_y + 2),
            ]
            pygame.draw.polygon(screen, (255, 200, 0), flame_points)  # Jaune-orange pour les flammes
    elif item_type == 'explosion':
        # Dessiner une explosion (étoile/cercle avec rayons)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle central de l'explosion (rouge/orange)
        explosion_radius = 12
        pygame.draw.circle(screen, (255, 100, 0), (center_x, center_y), explosion_radius)  # Rouge-orange
        pygame.draw.circle(screen, (255, 200, 0), (center_x, center_y), explosion_radius - 3)  # Jaune-orange intérieur

        # Rayons de l'explosion (lignes partant du centre)
        num_rays = 8
        ray_length = explosion_radius + 4
        for i in range(num_rays):
            angle = (i * 2 * math.pi / num_rays) - math.pi / 2
            start_x = center_x + (explosion_radius - 2) * math.cos(angle)
            start_y = center_y + (explosion_radius - 2) * math.sin(angle)
            end_x = center_x + ray_length * math.cos(angle)
            end_y = center_y + ray_length * math.sin(angle)
            pygame.draw.line(screen, (255, 0, 0), (start_x, start_y), (end_x, end_y), 2)  # Rouge vif pour les rayons

        # Points d'explosion autour (petites particules)
        for offset_angle in [0, math.pi/2, math.pi, 3*math.pi/2]:
            part_x = center_x + (explosion_radius + 2) * math.cos(offset_angle)
            part_y = center_y + (explosion_radius + 2) * math.sin(offset_angle)
            pygame.draw.circle(screen, (255, 255, 0), (int(part_x), int(part_y)), 2)  # Jaune pour les particules
    elif item_type == 'tir':
        # Dessiner un projectile/tir (flèche ou balle)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal (orange/rouge)
        bullet_radius = 10
        pygame.draw.circle(screen, (255, 140, 0), (center_x, center_y), bullet_radius)  # Orange foncé
        pygame.draw.circle(screen, (255, 200, 0), (center_x, center_y), bullet_radius - 3)  # Jaune-orange intérieur

        # Flèche pointant vers la droite (direction du tir)
        arrow_length = 8
        arrow_start_x = center_x + bullet_radius - 2
        arrow_start_y = center_y
        arrow_end_x = center_x + bullet_radius + arrow_length
        arrow_end_y = center_y

        # Ligne principale de la flèche
        pygame.draw.line(screen, (255, 100, 0), (arrow_start_x, arrow_start_y), (arrow_end_x, arrow_end_y), 3)

        # Pointe de la flèche (triangle)
        arrow_tip_size = 4
        arrow_tip_points = [
            (arrow_end_x, arrow_end_y),  # Pointe
            (arrow_end_x - arrow_tip_size, arrow_end_y - arrow_tip_size // 2),  # Haut
            (arrow_end_x - arrow_tip_size, arrow_end_y + arrow_tip_size // 2)   # Bas
        ]
        pygame.draw.polygon(screen, (255, 100, 0), arrow_tip_points)
    elif item_type == 'vision x':
        # Dessiner une vision X (lunettes ou yeux avec X)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Lunettes/yeux (cercles)
        eye_radius = 8
        eye_spacing = 6
        left_eye_x = center_x - eye_spacing
        right_eye_x = center_x + eye_spacing

        # Cercles des yeux (violet foncé)
        pygame.draw.circle(screen, (138, 43, 226), (left_eye_x, center_y), eye_radius)
        pygame.draw.circle(screen, (138, 43, 226), (right_eye_x, center_y), eye_radius)
        pygame.draw.circle(screen, (160, 80, 255), (left_eye_x, center_y), eye_radius - 2)  # Violet clair intérieur
        pygame.draw.circle(screen, (160, 80, 255), (right_eye_x, center_y), eye_radius - 2)

        # X au centre (lignes diagonales)
        x_size = 6
        # Ligne diagonale de haut-gauche à bas-droite
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x - x_size, center_y - x_size), 
                       (center_x + x_size, center_y + x_size), 2)
        # Ligne diagonale de haut-droite à bas-gauche
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x + x_size, center_y - x_size), 
                       (center_x - x_size, center_y + x_size), 2)
    elif item_type == 'mort':
        # Dessiner une faucheuse ou symbole de mort (tête de mort)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Tête de mort (cercle)
        skull_radius = 12
        pygame.draw.circle(screen, (200, 200, 200), (center_x, center_y), skull_radius)  # Gris clair
        pygame.draw.circle(screen, (255, 255, 255), (center_x, center_y), skull_radius - 2)  # Blanc

        # Orbites des yeux (cercles noirs)
        eye_radius = 3
        eye_offset_y = -3
        pygame.draw.circle(screen, BLACK, (center_x - 4, center_y + eye_offset_y), eye_radius)
        pygame.draw.circle(screen, BLACK, (center_x + 4, center_y + eye_offset_y), eye_radius)

        # Nez (triangle inversé)
        nose_points = [
            (center_x, center_y + 2),
            (center_x - 2, center_y + 5),
            (center_x + 2, center_y + 5)
        ]
        pygame.draw.polygon(screen, BLACK, nose_points)

        # Bouche (arc ou ligne)
        mouth_start = (center_x - 4, center_y + 6)
        mouth_end = (center_x + 4, center_y + 6)
        # Dessiner un arc pour la bouche (sourire de mort)
        for i in range(5):
            x = center_x - 3 + i
            y = center_y + 7 + (i % 2)
            pygame.draw.circle(screen, BLACK, (x, y), 1)
    elif item_type == 'bombe téléguidée':
        # Dessiner une bombe (cercle noir avec mèche)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Corps de la bombe (cercle noir)
        bombe_radius = 10
        pygame.draw.circle(screen, BLACK, (center_x, center_y), bombe_radius)

        # Reflet sur la bombe (petit cercle blanc)
        pygame.draw.circle(screen, (100, 100, 100), (center_x - 3, center_y - 3), 3)

        # Mèche (ligne brune/rouge)
        mèche_start = (center_x, center_y - bombe_radius)
        mèche_end = (center_x, center_y - bombe_radius - 5)
        pygame.draw.line(screen, (139, 69, 19), mèche_start, mèche_end, 2)  # Brun

        # Flamme sur la mèche (petit triangle orange/rouge)
        flame_points = [
            (center_x, center_y - bombe_radius - 5),
            (center_x - 2, center_y - bombe_radius - 8),
            (center_x + 2, center_y - bombe_radius - 8)
        ]
        pygame.draw.polygon(screen, (255, 140, 0), flame_points)  # Orange
    elif item_type == 'piège':
        # Dessiner un piège (cercle avec dents ou crocs)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal (brun/marron)
        piege_radius = 10
        pygame.draw.circle(screen, (139, 69, 19), (center_x, center_y), piege_radius)  # Brun
        pygame.draw.circle(screen, (101, 50, 14), (center_x, center_y), piege_radius - 2)  # Brun foncé

        # Dents/crocs autour du piège (triangles)
        num_teeth = 8
        for i in range(num_teeth):
            angle = (2 * math.pi * i) / num_teeth
            tooth_x = center_x + (piege_radius - 1) * math.cos(angle)
            tooth_y = center_y + (piege_radius - 1) * math.sin(angle)
            # Triangle pointant vers l'extérieur
            outer_x = center_x + (piege_radius + 3) * math.cos(angle)
            outer_y = center_y + (piege_radius + 3) * math.sin(angle)
            # Points du triangle
            tooth_points = [
                (tooth_x, tooth_y),
                (outer_x, outer_y),
                (center_x + (piege_radius - 1) * math.cos(angle + 2 * math.pi / num_teeth),
                 center_y + (piege_radius - 1) * math.sin(angle + 2 * math.pi / num_teeth))
            ]
            pygame.draw.polygon(screen, (80, 40, 10), tooth_points)  # Brun très foncé
    elif item_type == 'tp':
        # Dessiner un symbole de téléportation (cercle violet avec flèches)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal (violet)
        tp_radius = 12
        pygame.draw.circle(screen, (128, 0, 128), (center_x, center_y), tp_radius)  # Violet
        pygame.draw.circle(screen, (160, 32, 160), (center_x, center_y), tp_radius - 2)  # Violet clair

        # Flèches de téléportation (4 flèches pointant vers l'extérieur)
        arrow_length = 6
        for i in range(4):
            angle = (2 * math.pi * i) / 4
            # Ligne de la flèche
            start_x = center_x + (tp_radius - 2) * math.cos(angle)
            start_y = center_y + (tp_radius - 2) * math.sin(angle)
            end_x = center_x + (tp_radius + arrow_length) * math.cos(angle)
            end_y = center_y + (tp_radius + arrow_length) * math.sin(angle)
            pygame.draw.line(screen, WHITE, (start_x, start_y), (end_x, end_y), 2)
            # Pointe de la flèche (triangle)
            arrow_angle1 = angle + 2.5
            arrow_angle2 = angle - 2.5
            arrow_tip_x = end_x
            arrow_tip_y = end_y
            arrow_side1_x = end_x - 4 * math.cos(arrow_angle1)
            arrow_side1_y = end_y - 4 * math.sin(arrow_angle1)
            arrow_side2_x = end_x - 4 * math.cos(arrow_angle2)
            arrow_side2_y = end_y - 4 * math.sin(arrow_angle2)
            pygame.draw.polygon(screen, WHITE, [(arrow_tip_x, arrow_tip_y), (arrow_side1_x, arrow_side1_y), (arrow_side2_x, arrow_side2_y)])
    elif item_type == 'portail':
        # Dessiner un portail (cercle bleu avec effet de vortex)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle principal (bleu)
        portal_radius = 12
        pygame.draw.circle(screen, (0, 100, 200), (center_x, center_y), portal_radius)  # Bleu
        pygame.draw.circle(screen, (50, 150, 255), (center_x, center_y), portal_radius - 2)  # Bleu clair

        # Effet de vortex (cercles concentriques)
        for i in range(3):
            inner_radius = portal_radius - 4 - i * 2
            if inner_radius > 2:
                pygame.draw.circle(screen, (100, 200, 255), (center_x, center_y), inner_radius, 1)

        # Lignes de connexion (simuler un portail)
        for i in range(4):
            angle = (2 * math.pi * i) / 4 + math.pi / 4
            start_x = center_x + (portal_radius - 3) * math.cos(angle)
            start_y = center_y + (portal_radius - 3) * math.sin(angle)
            end_x = center_x + (portal_radius + 2) * math.cos(angle)
            end_y = center_y + (portal_radius + 2) * math.sin(angle)
            pygame.draw.line(screen, (150, 220, 255), (start_x, start_y), (end_x, end_y), 1)
    elif item_type == 'mur':
        # Dessiner un mur (rectangle gris avec briques)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Rectangle principal (gris)
        wall_width = 20
        wall_height = 15
        wall_rect = pygame.Rect(center_x - wall_width // 2, center_y - wall_height // 2, wall_width, wall_height)
        pygame.draw.rect(screen, (100, 100, 100), wall_rect)  # Gris
        pygame.draw.rect(screen, (80, 80, 80), wall_rect, 2)  # Bordure gris foncé

        # Lignes de briques (horizontal)
        for i in range(2):
            y_line = center_y - wall_height // 2 + (i + 1) * (wall_height // 3)
            pygame.draw.line(screen, (70, 70, 70), (center_x - wall_width // 2, y_line), (center_x + wall_width // 2, y_line), 1)

        # Lignes de briques (vertical, décalées)
        for i in range(3):
            x_line = center_x - wall_width // 2 + i * (wall_width // 3)
            if i % 2 == 0:  # Lignes verticales sur les briques paires
                pygame.draw.line(screen, (70, 70, 70), (x_line, center_y - wall_height // 2), (x_line, center_y + wall_height // 2), 1)
    elif item_type == 'bon marché':
        # Dessiner une pièce de monnaie (cercle jaune/orange avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la pièce (jaune-orange)
        coin_radius = 12
        pygame.draw.circle(screen, (255, 200, 0), (center_x, center_y), coin_radius)
        pygame.draw.circle(screen, (255, 220, 100), (center_x, center_y), coin_radius - 2)

        # Symbole $ ou € au centre (simplifié en ligne)
        font_coin = pygame.font.Font(None, 16)
        coin_symbol = font_coin.render("$", True, (200, 150, 0))
        coin_symbol_rect = coin_symbol.get_rect(center=(center_x, center_y))
        screen.blit(coin_symbol, coin_symbol_rect)
    elif item_type == 'gadget':
        # Dessiner un gadget (cercle bleu avec symbole d'éclair)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle du gadget (bleu)
        gadget_radius = 12
        pygame.draw.circle(screen, (100, 150, 255), (center_x, center_y), gadget_radius)
        pygame.draw.circle(screen, (150, 200, 255), (center_x, center_y), gadget_radius - 2)

        # Éclair dessiné (la police affiche ⚡ comme un rectangle)
        bolt = [
            (center_x - 3, center_y - 9),
            (center_x + 4, center_y - 1),
            (center_x + 0, center_y - 1),
            (center_x + 3, center_y + 9),
            (center_x - 4, center_y + 1),
            (center_x + 0, center_y + 1),
        ]
        pygame.draw.polygon(screen, (255, 255, 0), bolt)
        pygame.draw.polygon(screen, (255, 200, 0), bolt, 1)
    elif item_type == 'pacgum':
        # Dessiner une pacgomme (cercle jaune avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la pacgomme (jaune)
        pacgum_radius = 12
        pygame.draw.circle(screen, YELLOW, (center_x, center_y), pacgum_radius)
        pygame.draw.circle(screen, (255, 255, 200), (center_x, center_y), pacgum_radius - 2)

        # Symbole "P" au centre
        font_pacgum = pygame.font.Font(None, 18)
        pacgum_symbol = font_pacgum.render("P", True, (200, 150, 0))  # Jaune foncé
        pacgum_symbol_rect = pacgum_symbol.get_rect(center=(center_x, center_y))
        screen.blit(pacgum_symbol, pacgum_symbol_rect)
    elif item_type == 'indigestion':
        # Dessiner une capacité indigestion (cercle vert avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité indigestion (vert clair)
        indigestion_radius = 12
        pygame.draw.circle(screen, (0, 255, 100), (center_x, center_y), indigestion_radius)
        pygame.draw.circle(screen, (100, 255, 150), (center_x, center_y), indigestion_radius - 2)

        # Symbole "I" au centre
        font_indigestion = pygame.font.Font(None, 18)
        indigestion_symbol = font_indigestion.render("I", True, (0, 200, 0))  # Vert foncé
        indigestion_symbol_rect = indigestion_symbol.get_rect(center=(center_x, center_y))
        screen.blit(indigestion_symbol, indigestion_symbol_rect)
    elif item_type == 'gel':
        # Dessiner une capacité gel (cercle bleu moyen avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité gel (bleu moyen)
        gel_radius = 12
        pygame.draw.circle(screen, (100, 150, 255), (center_x, center_y), gel_radius)
        pygame.draw.circle(screen, (150, 200, 255), (center_x, center_y), gel_radius - 2)

        # Symbole flocon de neige au centre
        # Dessiner un flocon de neige simple
        flake_size = 6
        # Ligne verticale
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x, center_y - flake_size), 
                       (center_x, center_y + flake_size), 2)
        # Ligne horizontale
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x - flake_size, center_y), 
                       (center_x + flake_size, center_y), 2)
        # Lignes diagonales
        diag_size = 4
        # Diagonale haut-gauche vers bas-droite
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x - diag_size, center_y - diag_size), 
                       (center_x + diag_size, center_y + diag_size), 1)
        # Diagonale haut-droite vers bas-gauche
        pygame.draw.line(screen, (255, 255, 255), 
                       (center_x + diag_size, center_y - diag_size), 
                       (center_x - diag_size, center_y + diag_size), 1)
    elif item_type == 'lunette':
        # Dessiner une capacité lunette (cercle bleu très clair avec symbole de lunettes)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité lunette (bleu très clair)
        lunette_radius = 12
        pygame.draw.circle(screen, (200, 200, 255), (center_x, center_y), lunette_radius)
        pygame.draw.circle(screen, (230, 230, 255), (center_x, center_y), lunette_radius - 2)

        # Dessiner des lunettes simples (deux cercles avec une barre)
        # Cercle gauche
        pygame.draw.circle(screen, (100, 100, 150), (center_x - 4, center_y), 4, 2)
        # Cercle droit
        pygame.draw.circle(screen, (100, 100, 150), (center_x + 4, center_y), 4, 2)
        # Barre entre les deux cercles
        pygame.draw.line(screen, (100, 100, 150), 
                       (center_x - 4, center_y), 
                       (center_x + 4, center_y), 2)
    elif item_type == 'invincibilité':
        # Dessiner une capacité invincibilité (cercle doré avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité invincibilité (doré)
        invincibilite_radius = 12
        pygame.draw.circle(screen, (255, 215, 0), (center_x, center_y), invincibilite_radius)
        pygame.draw.circle(screen, (255, 235, 100), (center_x, center_y), invincibilite_radius - 2)

        # Bouclier dessiné (la police affiche 🛡 comme un rectangle)
        shield = [
            (center_x, center_y - 9),
            (center_x + 8, center_y - 4),
            (center_x + 7, center_y + 3),
            (center_x, center_y + 9),
            (center_x - 7, center_y + 3),
            (center_x - 8, center_y - 4),
        ]
        pygame.draw.polygon(screen, (200, 150, 0), shield)
        pygame.draw.polygon(screen, (120, 90, 0), shield, 1)
        pygame.draw.circle(screen, (255, 235, 150), (center_x, center_y), 3)
    elif item_type == 'piquant':
        # Dessiner une capacité piquant (cercle rose/rouge avec épines)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité piquant (rose/rouge foncé)
        piquant_radius = 12
        pygame.draw.circle(screen, (255, 0, 100), (center_x, center_y), piquant_radius)
        pygame.draw.circle(screen, (200, 0, 80), (center_x, center_y), piquant_radius - 2)

        # Dessiner des épines autour du cercle (triangles pointus)
        num_spikes = 8
        for i in range(num_spikes):
            angle = (i * 2 * math.pi / num_spikes) - math.pi / 2
            spike_x = center_x + (piquant_radius - 1) * math.cos(angle)
            spike_y = center_y + (piquant_radius - 1) * math.sin(angle)
            outer_x = center_x + (piquant_radius + 3) * math.cos(angle)
            outer_y = center_y + (piquant_radius + 3) * math.sin(angle)
            # Triangle pour l'épine
            spike_points = [
                (spike_x, spike_y),
                (outer_x, outer_y),
                (center_x + (piquant_radius - 1) * math.cos(angle + 2 * math.pi / num_spikes),
                 center_y + (piquant_radius - 1) * math.sin(angle + 2 * math.pi / num_spikes))
            ]
            pygame.draw.polygon(screen, (150, 0, 60), spike_points)
    elif item_type == 'bonne vue':
        # Dessiner une capacité bonne vue (cercle bleu clair avec lunettes/yeux améliorés)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité bonne vue (bleu clair)
        bonne_vue_radius = 12
        pygame.draw.circle(screen, (0, 150, 255), (center_x, center_y), bonne_vue_radius)
        pygame.draw.circle(screen, (100, 200, 255), (center_x, center_y), bonne_vue_radius - 2)

        # Dessiner des lunettes (deux cercles pour les verres + pont)
        # Verre gauche
        left_eye_x = center_x - 4
        left_eye_y = center_y
        pygame.draw.circle(screen, (200, 230, 255), (left_eye_x, left_eye_y), 4)
        pygame.draw.circle(screen, (0, 100, 200), (left_eye_x, left_eye_y), 4, 1)
        # Verre droit
        right_eye_x = center_x + 4
        right_eye_y = center_y
        pygame.draw.circle(screen, (200, 230, 255), (right_eye_x, right_eye_y), 4)
        pygame.draw.circle(screen, (0, 100, 200), (right_eye_x, right_eye_y), 4, 1)
        # Pont entre les verres
        pygame.draw.line(screen, (0, 100, 200), (left_eye_x + 3, center_y), (right_eye_x - 3, center_y), 2)
        # Pupilles dans les verres
        pygame.draw.circle(screen, (0, 50, 150), (left_eye_x, left_eye_y), 2)
        pygame.draw.circle(screen, (0, 50, 150), (right_eye_x, right_eye_y), 2)
    elif item_type == 'bonbe':
        # Dessiner une capacité bonbe (cercle rouge foncé avec symbole d'explosion)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité bonbe (rouge foncé)
        bonbe_radius = 12
        pygame.draw.circle(screen, (150, 0, 0), (center_x, center_y), bonbe_radius)
        pygame.draw.circle(screen, (200, 50, 50), (center_x, center_y), bonbe_radius - 2)

        # Dessiner un symbole d'explosion au centre (étoile à 4 branches)
        star_size = 6
        star_points = []
        for i in range(8):
            angle = (i * 2 * math.pi / 8) - math.pi / 2
            if i % 2 == 0:
                # Point extérieur
                outer_x = center_x + star_size * math.cos(angle)
                outer_y = center_y + star_size * math.sin(angle)
                star_points.append((outer_x, outer_y))
            else:
                # Point intérieur
                inner_x = center_x + (star_size * 0.5) * math.cos(angle)
                inner_y = center_y + (star_size * 0.5) * math.sin(angle)
                star_points.append((inner_x, inner_y))
        pygame.draw.polygon(screen, (255, 100, 0), star_points)  # Orange pour l'explosion
    elif item_type == 'glace':
        # Dessiner une capacité glace (cercle violet avec symbole)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la capacité glace (violet)
        glace_radius = 12
        pygame.draw.circle(screen, (148, 0, 211), (center_x, center_y), glace_radius)
        pygame.draw.circle(screen, (170, 20, 230), (center_x, center_y), glace_radius - 2)

        # Symbole "G" au centre
        font_glace = pygame.font.Font(None, 18)
        glace_symbol = font_glace.render("G", True, (101, 67, 33))  # Marron foncé
        glace_symbol_rect = glace_symbol.get_rect(center=(center_x, center_y))
        screen.blit(glace_symbol, glace_symbol_rect)
    elif item_type == 'pièce mythique':
        # Dessiner une pièce mythique (cercle violet avec étoile)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Cercle de la pièce (violet sombre e clair)
        coin_radius = 14
        pygame.draw.circle(screen, (138, 43, 226), (center_x, center_y), coin_radius)  # Violet sombre (bleu-violet)
        pygame.draw.circle(screen, (186, 85, 211), (center_x, center_y), coin_radius - 2)  # Violet moyen
        pygame.draw.circle(screen, (147, 112, 219), (center_x, center_y), coin_radius - 4)  # Violet clair (intérieur)
        pygame.draw.circle(screen, (75, 0, 130), (center_x, center_y), coin_radius, 2)  # Bordure violette très sombre

        # Effet de texture avec des cercles supplémentaires pour donner de la profondeur
        pygame.draw.circle(screen, (221, 160, 221), (center_x - 3, center_y - 3), 4)  # Reflet violet clair
        pygame.draw.circle(screen, (148, 0, 211), (center_x + 3, center_y + 3), 3)  # Ombre violette sombre

        # Étoile au centre (symbole mythique)
        star_size = 8
        star_points = []
        for i in range(5):
            angle = (i * 2 * math.pi / 5) - math.pi / 2
            # Point extérieur
            outer_x = center_x + star_size * math.cos(angle)
            outer_y = center_y + star_size * math.sin(angle)
            star_points.append((outer_x, outer_y))
            # Point intérieur
            inner_angle = angle + math.pi / 5
            inner_x = center_x + (star_size * 0.4) * math.cos(inner_angle)
            inner_y = center_y + (star_size * 0.4) * math.sin(inner_angle)
            star_points.append((inner_x, inner_y))
        pygame.draw.polygon(screen, (255, 240, 255), star_points)  # Blanc violet très clair pour l'étoile
    elif item_type == 'grosse armure':
        # Dessiner une grosse armure (bouclier/armure)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Bouclier principal (forme d'écu)
        shield_width = 20
        shield_height = 24
        shield_points = [
            (center_x, center_y - shield_height // 2),  # Haut (pointe)
            (center_x + shield_width // 2, center_y - shield_height // 4),  # Haut droite
            (center_x + shield_width // 2, center_y + shield_height // 4),  # Bas droite
            (center_x, center_y + shield_height // 2),  # Bas (pointe)
            (center_x - shield_width // 2, center_y + shield_height // 4),  # Bas gauche
            (center_x - shield_width // 2, center_y - shield_height // 4)   # Haut gauche
        ]
        # Couleur de l'armure (gris métallique/marron)
        pygame.draw.polygon(screen, (139, 69, 19), shield_points)  # Marron (couleur d'armure)
        pygame.draw.polygon(screen, (101, 67, 33), shield_points, 2)  # Bordure marron foncé

        # Lignes de renforcement (croix)
        pygame.draw.line(screen, (101, 67, 33), (center_x, center_y - shield_height // 2), (center_x, center_y + shield_height // 2), 2)  # Ligne verticale
        pygame.draw.line(screen, (101, 67, 33), (center_x - shield_width // 3, center_y), (center_x + shield_width // 3, center_y), 2)  # Ligne horizontale
    elif item_type == 'armure de fer':
        # Dessiner une armure de fer (bouclier/armure grise)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Bouclier principal (forme d'écu)
        shield_width = 20
        shield_height = 24
        shield_points = [
            (center_x, center_y - shield_height // 2),  # Haut (pointe)
            (center_x + shield_width // 2, center_y - shield_height // 4),  # Haut droite
            (center_x + shield_width // 2, center_y + shield_height // 4),  # Bas droite
            (center_x, center_y + shield_height // 2),  # Bas (pointe)
            (center_x - shield_width // 2, center_y + shield_height // 4),  # Bas gauche
            (center_x - shield_width // 2, center_y - shield_height // 4)   # Haut gauche
        ]
        # Couleur de l'armure de fer (gris métallique)
        pygame.draw.polygon(screen, (105, 105, 105), shield_points)  # Gris (couleur de fer)
        pygame.draw.polygon(screen, (70, 70, 70), shield_points, 2)  # Bordure gris foncé

        # Lignes de renforcement (croix)
        pygame.draw.line(screen, (70, 70, 70), (center_x, center_y - shield_height // 2), (center_x, center_y + shield_height // 2), 2)  # Ligne verticale
        pygame.draw.line(screen, (70, 70, 70), (center_x - shield_width // 3, center_y), (center_x + shield_width // 3, center_y), 2)  # Ligne horizontale

        # Bosses/rivets (cercles)
        for offset_x, offset_y in [(-shield_width // 4, -shield_height // 4), (shield_width // 4, -shield_height // 4), 
                                   (-shield_width // 4, shield_height // 4), (shield_width // 4, shield_height // 4)]:
            pygame.draw.circle(screen, (200, 150, 100), (center_x + offset_x, center_y + offset_y), 2)  # Rivets dorés
    elif item_type == 'flamme':
        # Dessiner une flamme (feu orange-rouge)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Flamme principale (forme de flamme avec plusieurs couches)
        flame_points = [
            (center_x, center_y - 12),  # Pointe haute
            (center_x + 6, center_y - 4),  # Droite haute
            (center_x + 8, center_y + 4),  # Droite milieu
            (center_x + 4, center_y + 8),  # Droite bas
            (center_x, center_y + 10),  # Bas
            (center_x - 4, center_y + 8),  # Gauche bas
            (center_x - 8, center_y + 4),  # Gauche milieu
            (center_x - 6, center_y - 4)   # Gauche haute
        ]
        # Couche extérieure (rouge foncé)
        pygame.draw.polygon(screen, (200, 50, 0), flame_points)  # Rouge foncé
        # Couche intérieure (orange)
        inner_flame_points = [
            (center_x, center_y - 8),
            (center_x + 4, center_y - 2),
            (center_x + 5, center_y + 2),
            (center_x + 2, center_y + 5),
            (center_x, center_y + 6),
            (center_x - 2, center_y + 5),
            (center_x - 5, center_y + 2),
            (center_x - 4, center_y - 2)
        ]
        pygame.draw.polygon(screen, (255, 140, 0), inner_flame_points)  # Orange
        # Coeur de la flamme (jaune)
        pygame.draw.circle(screen, (255, 255, 0), (center_x, center_y), 3)  # Jaune
    elif item_type == 'givre':
        # Dessiner du givre (cristaux de glace bleu clair/blanc)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery
        pygame.draw.circle(screen, (180, 210, 255), (center_x, center_y), 12)
        pygame.draw.circle(screen, (140, 180, 255), (center_x, center_y), 12, 2)

        # Dessiner des cristaux de glace (étoiles/hexagones)
        # Cristal principal au centre
        crystal_size = 8
        crystal_points = [
            (center_x, center_y - crystal_size),  # Haut
            (center_x + crystal_size * 0.866, center_y - crystal_size * 0.5),  # Haut droite
            (center_x + crystal_size * 0.866, center_y + crystal_size * 0.5),  # Bas droite
            (center_x, center_y + crystal_size),  # Bas
            (center_x - crystal_size * 0.866, center_y + crystal_size * 0.5),  # Bas gauche
            (center_x - crystal_size * 0.866, center_y - crystal_size * 0.5)   # Haut gauche
        ]
        pygame.draw.polygon(screen, (255, 255, 255), crystal_points)  # Blanc
        pygame.draw.polygon(screen, (180, 200, 255), crystal_points, 2)  # Bordure bleu clair

        # Petits cristaux autour
        for offset_x, offset_y in [(-6, -6), (6, -6), (-6, 6), (6, 6)]:
            small_crystal_size = 4
            small_crystal_points = [
                (center_x + offset_x, center_y + offset_y - small_crystal_size),
                (center_x + offset_x + small_crystal_size * 0.866, center_y + offset_y - small_crystal_size * 0.5),
                (center_x + offset_x + small_crystal_size * 0.866, center_y + offset_y + small_crystal_size * 0.5),
                (center_x + offset_x, center_y + offset_y + small_crystal_size),
                (center_x + offset_x - small_crystal_size * 0.866, center_y + offset_y + small_crystal_size * 0.5),
                (center_x + offset_x - small_crystal_size * 0.866, center_y + offset_y - small_crystal_size * 0.5)
            ]
            pygame.draw.polygon(screen, (240, 245, 255), small_crystal_points)  # Blanc très clair
    elif item_type == 'bric':
        # Dessiner une brique (rectangle marron avec lignes)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Dessiner une brique (rectangle avec lignes horizontales)
        brick_width = 24
        brick_height = 12
        brick_rect = pygame.Rect(center_x - brick_width // 2, center_y - brick_height // 2, brick_width, brick_height)
        pygame.draw.rect(screen, (160, 82, 45), brick_rect)  # Marron plus clair
        pygame.draw.rect(screen, (101, 67, 33), brick_rect, 2)  # Bordure marron foncé

        # Lignes horizontales pour l'effet de brique
        pygame.draw.line(screen, (101, 67, 33), (brick_rect.left, center_y - 2), (brick_rect.right, center_y - 2), 1)
        pygame.draw.line(screen, (101, 67, 33), (brick_rect.left, center_y + 2), (brick_rect.right, center_y + 2), 1)
    elif item_type == 'infra rouge':
        # Dessiner un infra rouge (cristal rouge)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Dessiner un cristal rouge au centre
        crystal_size = 10
        crystal_points = [
            (center_x, center_y - crystal_size),  # Haut
            (center_x + crystal_size * 0.866, center_y - crystal_size * 0.5),  # Haut droite
            (center_x + crystal_size * 0.866, center_y + crystal_size * 0.5),  # Bas droite
            (center_x, center_y + crystal_size),  # Bas
            (center_x - crystal_size * 0.866, center_y + crystal_size * 0.5),  # Bas gauche
            (center_x - crystal_size * 0.866, center_y - crystal_size * 0.5)   # Haut gauche
        ]
        pygame.draw.polygon(screen, (200, 0, 0), crystal_points)  # Rouge foncé
        pygame.draw.polygon(screen, (255, 100, 100), crystal_points, 2)  # Bordure rouge clair

        # Ligne centrale (reflet)
        pygame.draw.line(screen, (255, 150, 150), (center_x, center_y - crystal_size), (center_x, center_y + crystal_size), 2)
    elif item_type == 'coffre fort':
        # Dessiner un coffre fort (coffre doré avec serrure)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Dessiner un coffre (rectangle avec couvercle)
        chest_width = 28
        chest_height = 18
        chest_rect = pygame.Rect(center_x - chest_width // 2, center_y - chest_height // 2, chest_width, chest_height)
        pygame.draw.rect(screen, (218, 165, 32), chest_rect)  # Or plus clair
        pygame.draw.rect(screen, (139, 101, 8), chest_rect, 2)  # Bordure or foncé

        # Couvercle (ligne horizontale en haut)
        pygame.draw.line(screen, (139, 101, 8), (chest_rect.left, chest_rect.top), (chest_rect.right, chest_rect.top), 3)

        # Serrure (cercle au centre)
        pygame.draw.circle(screen, (139, 101, 8), (center_x, center_y), 4)  # Serrure
        pygame.draw.circle(screen, (184, 134, 11), (center_x, center_y), 2)  # Intérieur de la serrure
    elif item_type == 'coffre au trésor':
        # Dessiner un coffre au trésor (coffre doré brillant avec trésor)
        center_x = slot_rect.centerx
        center_y = slot_rect.centery

        # Dessiner un coffre (rectangle avec couvercle)
        chest_width = 28
        chest_height = 18
        chest_rect = pygame.Rect(center_x - chest_width // 2, center_y - chest_height // 2, chest_width, chest_height)
        pygame.draw.rect(screen, (255, 223, 0), chest_rect)  # Or plus brillant
        pygame.draw.rect(screen, (184, 134, 11), chest_rect, 2)  # Bordure or foncé

        # Couvercle (ligne horizontale en haut)
        pygame.draw.line(screen, (184, 134, 11), (chest_rect.left, chest_rect.top), (chest_rect.right, chest_rect.top), 3)

        # Serrure (cercle au centre)
        pygame.draw.circle(screen, (139, 101, 8), (center_x, center_y), 4)  # Serrure
        pygame.draw.circle(screen, (255, 215, 0), (center_x, center_y), 2)  # Intérieur de la serrure

        # Étoiles/étincelles autour (effet de trésor)
        for offset_x, offset_y in [(-10, -8), (10, -8), (-10, 8), (10, 8)]:
            pygame.draw.circle(screen, (255, 255, 0), (center_x + offset_x, center_y + offset_y), 2)  # Petites étoiles jaunes
    elif item_type == 'double gadget':
        center_x = slot_rect.centerx
        center_y = slot_rect.centery
        for ox in (-8, 8):
            pygame.draw.circle(screen, (128, 0, 128), (center_x + ox, center_y), 9)
            pygame.draw.circle(screen, WHITE, (center_x + ox, center_y), 9, 1)
            bolt = [
                (center_x + ox - 2, center_y - 6),
                (center_x + ox + 3, center_y - 1),
                (center_x + ox + 0, center_y - 1),
                (center_x + ox + 2, center_y + 6),
                (center_x + ox - 3, center_y + 1),
                (center_x + ox + 0, center_y + 1),
            ]
            pygame.draw.polygon(screen, (255, 255, 0), bolt)

def draw_inventaire(screen, crown_poche=0, jeton_poche=0, pouvoir_items=None, inventaire_items=None, item_description=None, mouse_pos=None, show_start_button=False, difficulty=None, capacite_items=None, game_character=None, show_difficulty=True, preview_ghost=False, character_theme=None, equipped_accessories=None):
    """Dessine l'écran de l'inventaire (style Minecraft)"""
    if pouvoir_items is None:
        pouvoir_items = []
    if inventaire_items is None:
        inventaire_items = {}
    if capacite_items is None:
        capacite_items = []
    strip_capacites_from_inventaire(inventaire_items)
    if not game_character:
        game_character = DEFAULT_GAME_CHARACTER
    
    _draw_page_background(screen, "inventory")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("INVENTAIRE", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 50))
    screen.blit(title_text, title_rect)
    
    # Grille d'inventaire (4x10 = 40 emplacements, style Minecraft)
    slot_size = 40
    slot_spacing = 5
    grid_cols = 4
    grid_rows = 10
    grid_start_x = (WINDOW_WIDTH - (grid_cols * (slot_size + slot_spacing) - slot_spacing)) // 2
    grid_start_y = 100
    
    # Case pour le pouvoir en haut à gauche
    pouvoir_slot_size = 50
    pouvoir_slot_x = 20
    pouvoir_slot_y = 80
    pouvoir_slot_rect = pygame.Rect(pouvoir_slot_x, pouvoir_slot_y, pouvoir_slot_size, pouvoir_slot_size)
    
    # Couleur des emplacements
    slot_color = (139, 139, 139)  # Gris foncé
    slot_border = (200, 200, 200)  # Gris clair
    
    # Dessiner la case du pouvoir
    pygame.draw.rect(screen, slot_color, pouvoir_slot_rect)
    pygame.draw.rect(screen, slot_border, pouvoir_slot_rect, 2)
    
    # Définir font_item pour l'utiliser plus tard
    font_item = pygame.font.Font(None, 20)
    
    # Texte "POUVOIR" au-dessus de la case
    font_label = pygame.font.Font(None, 24)
    pouvoir_label = font_label.render("POUVOIR", True, WHITE)
    pouvoir_label_rect = pouvoir_label.get_rect(center=(pouvoir_slot_x + pouvoir_slot_size // 2, pouvoir_slot_y - 15))
    screen.blit(pouvoir_label, pouvoir_label_rect)
    
    # Texte "GADGET" en dessous de la case pouvoir
    gadget_label = font_label.render("GADGET", True, WHITE)
    gadget_label_rect = gadget_label.get_rect(center=(pouvoir_slot_x + pouvoir_slot_size // 2, pouvoir_slot_y + pouvoir_slot_size + 15))
    screen.blit(gadget_label, gadget_label_rect)
    
    # Une case en dessous du texte "GADGET"
    gadget_slot_size = 50
    gadget_slot_x = pouvoir_slot_x
    gadget_slot_y = pouvoir_slot_y + pouvoir_slot_size + 30  # En dessous du texte "GADGET"
    gadget_slot_rect = pygame.Rect(gadget_slot_x, gadget_slot_y, gadget_slot_size, gadget_slot_size)
    pygame.draw.rect(screen, slot_color, gadget_slot_rect)
    pygame.draw.rect(screen, slot_border, gadget_slot_rect, 2)
    
    # Perso en bas à gauche : hexagone (même avec skin orange / bleu / etc.)
    pacman_size = 120
    pacman_center_x = pacman_size // 2 + 20
    pacman_center_y = WINDOW_HEIGHT - pacman_size // 2 - 24
    pacman_radius = pacman_size // 2 - 4
    preview_color = MUNCHER_TEAL
    pouvoir = (inventaire_items or {}).get("pouvoir") or {}
    pouvoir_type = pouvoir.get("type")
    if pouvoir_type == "skin bleu":
        preview_color = (173, 216, 230)
    elif pouvoir_type == "skin orange":
        preview_color = (255, 165, 0)
    elif pouvoir_type == "skin rose":
        preview_color = (255, 192, 203)
    elif pouvoir_type == "skin rouge":
        preview_color = RED
    base_skin_id, skin_animated = resolve_shape_skin(game_character)
    if preview_ghost:
        walk = pygame.time.get_ticks() / 1000.0 * 8.0
        draw_hunter_body(screen, pacman_center_x, pacman_center_y, pacman_radius, RED, walk_phase=walk)
        if equipped_accessories:
            for slot in ACCESSORY_TYPES:
                acc_id = equipped_accessories.get(slot)
                if acc_id:
                    draw_accessory_at(screen, acc_id, pacman_center_x, pacman_center_y, pacman_radius)
        draw_character_theme(screen, pacman_center_x, pacman_center_y, pacman_radius, character_theme, scale=0.5)
    elif base_skin_id:
        draw_shape_skin(
            screen, base_skin_id, pacman_center_x, pacman_center_y, pacman_radius,
            preview_color if preview_color != MUNCHER_TEAL else (
                (SHAPE_SKIN_BY_ID.get(base_skin_id) or {}).get("color") or preview_color
            ),
            animated=skin_animated,
        )
    else:
        # Hexagone de base (pas de cercle / sprite rond)
        draw_muncher_body(
            screen, pacman_center_x, pacman_center_y, pacman_radius,
            preview_color, (1, 0), True, BLACK,
        )
   
    # Trois cases collées à côté de la case pouvoir (verticalement)
    objet_slot_size = 50
    objet_slot_x = pouvoir_slot_x + pouvoir_slot_size + 30  # Plus à droite que la case pouvoir
    objet_slot_start_y = pouvoir_slot_y  # Même hauteur que la case pouvoir
    
    # Texte "OBJET" au-dessus des trois cases
    objet_label = font_label.render("OBJET", True, WHITE)
    objet_label_rect = objet_label.get_rect(center=(objet_slot_x + objet_slot_size // 2, objet_slot_start_y - 15))
    screen.blit(objet_label, objet_label_rect)
    
    # Créer une liste pour stocker les rectangles des cases d'objets
    objet_slot_rects = []
    # Dessiner les trois cases d'objets collées verticalement
    for i in range(3):
        objet_slot_y = objet_slot_start_y + i * objet_slot_size  # Pas d'espacement, elles se touchent
        objet_slot_rect = pygame.Rect(objet_slot_x, objet_slot_y, objet_slot_size, objet_slot_size)
        objet_slot_rects.append(objet_slot_rect)
        pygame.draw.rect(screen, slot_color, objet_slot_rect)
        pygame.draw.rect(screen, slot_border, objet_slot_rect, 2)
    
    # Créer une liste pour stocker les rectangles de la grille
    grid_slot_rects = []
    # Dessiner la grille d'inventaire
    for row in range(grid_rows):
        for col in range(grid_cols):
            slot_x = grid_start_x + col * (slot_size + slot_spacing)
            slot_y = grid_start_y + row * (slot_size + slot_spacing)
            slot_rect = pygame.Rect(slot_x, slot_y, slot_size, slot_size)
            grid_slot_rects.append((row, col, slot_rect))
            pygame.draw.rect(screen, slot_color, slot_rect)
            pygame.draw.rect(screen, slot_border, slot_rect, 2)
    
    # Afficher les items dans l'inventaire
    font = pygame.font.Font(None, 24)
    
    # Bouton retour et/ou commencer
    font_button = pygame.font.Font(None, 36)
    # Toujours afficher le bouton retour
    retour_button = draw_retour_button(screen)
    
    # Afficher aussi le bouton "Commencer" si show_start_button est True
    difficulty_button = None
    if show_start_button:
        if show_difficulty:
            difficulty_names = {
                "facile": "FACILE",
                "moyen": "NORMAL",
                "difficile": "DIFFICILE",
                "hardcore": "HARDCORE",
            }
            difficulty_colors = {
                "facile": (0, 200, 0),
                "moyen": (200, 200, 0),
                "difficile": (200, 0, 0),
                "hardcore": (128, 0, 128),
            }
            difficulty_button = pygame.Rect(WINDOW_WIDTH - 150, 10, 140, 40)
            diff_color = difficulty_colors.get(difficulty, (90, 90, 140))
            pygame.draw.rect(screen, diff_color, difficulty_button)
            pygame.draw.rect(screen, WHITE, difficulty_button, 2)
            font_diff = pygame.font.Font(None, 26)
            diff_label = difficulty_names.get(difficulty, "DIFFICULTÉ")
            diff_text = font_diff.render(diff_label, True, WHITE)
            screen.blit(diff_text, diff_text.get_rect(center=difficulty_button.center))
        # Afficher un bouton "Commencer" à droite en bas
        start_button = pygame.Rect(WINDOW_WIDTH - 150, WINDOW_HEIGHT - 60, 140, 50)
        pygame.draw.rect(screen, (0, 255, 0), start_button)  # Vert
        pygame.draw.rect(screen, WHITE, start_button, 2)
        # Utiliser une police plus petite pour le bouton "Commencer"
        font_start = pygame.font.Font(None, 28)
        start_text = font_start.render("COMMENCER", True, WHITE)
        start_text_rect = start_text.get_rect(center=start_button.center)
        screen.blit(start_text, start_text_rect)
        start_button_for_slots = start_button
    else:
        start_button_for_slots = None
    
    # Créer un dictionnaire avec tous les rectangles des slots pour le drag and drop
    slots = {
        'pouvoir': pouvoir_slot_rect,
        'gadget': gadget_slot_rect,
    }
    if retour_button:
        slots['retour'] = retour_button
    if start_button_for_slots:
        slots['commencer'] = start_button_for_slots
    # Ajouter les cases d'objets
    for i, rect in enumerate(objet_slot_rects):
        slots[f'objet{i}'] = rect
    # Ajouter la grille d'inventaire
    for row, col, rect in grid_slot_rects:
        slots[f'grid_{row}_{col}'] = rect
    
    # Afficher les items dans les slots selon inventaire_items
    for slot_name, item_data in inventaire_items.items():
        if slot_name in slots:
            draw_item_icon(screen, item_data.get('type'), slots[slot_name])

    # Panneau capacités (toujours actives, lecture seule)
    capacite_panel_rects = {}
    owned_capacites = []
    for item_type in sorted(SHOP_CAPACITE_ITEMS):
        level = capacite_items.count(item_type)
        if level > 0:
            owned_capacites.append((item_type, level))
    capacite_panel_x = grid_start_x + grid_cols * (slot_size + slot_spacing) + 20
    capacite_panel_y = grid_start_y
    capacite_row_h = 36
    capacite_panel_w = max(160, WINDOW_WIDTH - capacite_panel_x - 15)
    font_cap_title = pygame.font.Font(None, 26)
    font_cap_name = pygame.font.Font(None, 20)
    cap_title = font_cap_title.render("CAPACITÉS", True, YELLOW)
    screen.blit(cap_title, (capacite_panel_x, capacite_panel_y - 22))
    hint = pygame.font.Font(None, 16).render("(toujours actives)", True, (180, 180, 180))
    screen.blit(hint, (capacite_panel_x, capacite_panel_y - 6))
    if owned_capacites:
        for i, (item_type, level) in enumerate(owned_capacites):
            row_y = capacite_panel_y + 14 + i * capacite_row_h
            row_rect = pygame.Rect(capacite_panel_x, row_y, capacite_panel_w, capacite_row_h - 4)
            capacite_panel_rects[item_type] = row_rect
            slots[f'capview_{item_type}'] = row_rect
            pygame.draw.rect(screen, (45, 55, 45), row_rect)
            pygame.draw.rect(screen, (140, 180, 140), row_rect, 1)
            icon_rect = pygame.Rect(row_rect.x + 4, row_rect.y + 2, 28, 28)
            pygame.draw.rect(screen, slot_color, icon_rect)
            pygame.draw.rect(screen, slot_border, icon_rect, 1)
            draw_item_icon(screen, item_type, icon_rect)
            max_lv = CAPACITE_MAX_LEVEL.get(item_type, 10)
            label = f"{capacite_display_name(item_type)} Nv.{level}/{max_lv}"
            name_surf = font_cap_name.render(label, True, WHITE)
            screen.blit(name_surf, (icon_rect.right + 6, row_rect.centery - name_surf.get_height() // 2))
    else:
        empty = font_cap_name.render("Aucune", True, (140, 140, 140))
        screen.blit(empty, (capacite_panel_x, capacite_panel_y + 18))

    # Afficher le nom de l'objet au-dessus de l'objet si la souris passe dessus
    hovered_item_name = None
    hovered_item_type = None
    hovered_slot_rect = None
    if mouse_pos is not None:
        mouse_x, mouse_y = mouse_pos
        # Vérifier si la souris est sur un objet
        for slot_name, item_data in inventaire_items.items():
            if slot_name in slots:
                slot_rect = slots[slot_name]
                if slot_rect.collidepoint(mouse_x, mouse_y):
                    # Obtenir le nom de l'objet
                    item_type = item_data.get('type', '')
                    hovered_item_type = item_type
                    hovered_slot_rect = slot_rect
                    # Mapper les types aux noms affichés
                    item_names = {
                        'longue vue': 'Longue-vue',
                        'double longue vue': 'Double longue-vue',
                        'puenteur': 'Puenteur',
                        'bon goût': 'Bon goût',
                        'pas d\'indigestion': 'Pas d\'indigestion',
                        'glace': 'Glace',
                        'skin bleu': 'Skin bleu',
                        'skin orange': 'Skin orange',
                        'skin rose': 'Skin rose',
                        'skin rouge': 'Skin rouge',
                        'bon marché': 'Bon marché',
                        'gadget': 'Gadget',
                        'pacgum': 'Orbe+',
                        'indigestion': 'Indigestion',
                        'lave': 'Lave',
                        'feu': 'Feu',
                        'flamme': 'Flamme',
                        'givre': 'Givre',
                        'infra rouge': 'Infrarouge',
                        'bric': 'Brique',
                        'coffre fort': 'Coffre-fort',
                        'coffre au trésor': 'Coffre au trésor',
                        'grosse armure': 'Grosse armure',
                        'armure de fer': 'Armure de fer',
                        'double gadget': 'Double gadget'
                    }
                    hovered_item_name = item_names.get(item_type, item_type.capitalize())
                    if not item_description:
                        item_description = get_item_description(item_type, capacite_items)
                    break
        if hovered_item_type is None:
            for item_type, row_rect in capacite_panel_rects.items():
                if row_rect.collidepoint(mouse_x, mouse_y):
                    level = capacite_items.count(item_type)
                    hovered_item_type = item_type
                    hovered_slot_rect = row_rect
                    hovered_item_name = f"{capacite_display_name(item_type)} Nv.{level}"
                    if not item_description:
                        item_description = get_item_description(item_type, capacite_items)
                    break
    
    # Afficher le nom de l'objet au-dessus de l'objet
    if hovered_item_name and hovered_slot_rect is not None:
        font_name = pygame.font.Font(None, 24)
        name_text = font_name.render(hovered_item_name, True, YELLOW)
        name_text_rect = name_text.get_rect(center=(hovered_slot_rect.centerx, hovered_slot_rect.top - 15))
        padding = 5
        bg_rect = pygame.Rect(
            name_text_rect.x - padding,
            name_text_rect.y - padding,
            name_text_rect.width + padding * 2,
            name_text_rect.height + padding * 2
        )
        pygame.draw.rect(screen, BLACK, bg_rect)
        pygame.draw.rect(screen, WHITE, bg_rect, 1)
        screen.blit(name_text, name_text_rect)
    
    # Afficher la description de l'item si elle existe ou si on survole un objet
    if item_description or (hovered_item_type and mouse_pos):
        # Zone de description en bas de l'écran
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)
        
        # Afficher la rareté si on survole un objet (même si item_description existe)
        if hovered_item_type:
            rarity_name, rarity_color = get_item_rarity(hovered_item_type)
            font_rarity = pygame.font.Font(None, 28)
            rarity_text = font_rarity.render(f"Rareté: {rarity_name}", True, rarity_color)
            rarity_text_rect = rarity_text.get_rect(x=20, y=desc_y + 10)
            screen.blit(rarity_text, rarity_text_rect)
        
        # Afficher le texte de description si elle existe
        if item_description:
            font_desc = pygame.font.Font(None, 24)
            # Diviser le texte en lignes si nécessaire
            words = item_description.split(' ')
            lines = []
            current_line = ""
            for word in words:
                test_line = current_line + word + " " if current_line else word + " "
                text_width = font_desc.size(test_line)[0]
                if text_width > WINDOW_WIDTH - 40:
                    if current_line:
                        lines.append(current_line)
                    current_line = word + " "
                else:
                    current_line = test_line
            if current_line:
                lines.append(current_line)
            
            # Afficher les lignes (limiter à 3 lignes maximum si rareté affichée, sinon 4)
            max_lines = min(len(lines), 3 if hovered_item_type else 4)
            start_y = desc_y + 40 if hovered_item_type else desc_y + 10
            for i in range(max_lines):
                desc_text = font_desc.render(lines[i], True, WHITE)
                screen.blit(desc_text, (20, start_y + i * 25))
    
    return retour_button, slots, start_button_for_slots if show_start_button else None, difficulty_button

def draw_vente(screen, inventaire_items=None, jeton_poche=0, crown_poche=0, scroll_offset=0, capacite_items=None, bon_marche_ameliore=False):
    """Dessine l'écran de vente"""
    if inventaire_items is None:
        inventaire_items = {}
    if capacite_items is None:
        capacite_items = []
    
    # Calculer le niveau total de "bon marché" (nombre total d'achats)
    bon_marche_level = capacite_items.count("bon marché")
    
    # Réduction de prix : 5 par niveau (niveau 1 = 5, niveau 2 = 10, etc.)
    # Si amélioré avec couronnes, double la réduction
    price_reduction = bon_marche_level * 5
    if bon_marche_ameliore and bon_marche_level > 0:
        price_reduction *= 2
    
    _draw_page_background(screen, "shop")
    
    # Titre
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("VENTE", True, (255, 140, 0))  # Orange
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 50))
    screen.blit(title_text, title_rect)
    
    # Afficher les pacoins et couronnes disponibles
    font_info = pygame.font.Font(None, 36)
    pacoin_text = font_info.render(f"Pacoins: {jeton_poche}", True, WHITE)
    screen.blit(pacoin_text, (WINDOW_WIDTH//2 - 100, 100))
    crown_text = font_info.render(f"Couronnes: {crown_poche}", True, WHITE)
    screen.blit(crown_text, (WINDOW_WIDTH//2 - 100, 130))
    
    # Bouton retour
    font_button = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    # Instructions
    font_instructions = pygame.font.Font(None, 24)
    instructions_text = font_instructions.render(
        "Cliquez pour vendre — capacités : 1 niveau à la fois", True, WHITE
    )
    instructions_rect = instructions_text.get_rect(center=(WINDOW_WIDTH//2, 180))
    screen.blit(instructions_text, instructions_rect)

    sell_prices = get_vente_sell_prices(capacite_items, bon_marche_ameliore)
    
    # Afficher inventaire + capacités (1 niveau vendable à la fois)
    font_item = pygame.font.Font(None, 18)
    font_price = pygame.font.Font(None, 16)
    start_y = 220
    item_height = 35
    item_spacing = 3
    items_per_column = 12
    column_width = WINDOW_WIDTH // 2 - 20
    column_x1 = 20
    column_x2 = WINDOW_WIDTH // 2 + 10

    sell_entries = build_vente_entries(inventaire_items, capacite_items)
    item_rects = {}

    for idx, entry in enumerate(sell_entries):
        item_type = entry["type"]
        item_name = entry["name"]

        if idx < items_per_column:
            x_pos = column_x1
            y_pos = start_y + idx * (item_height + item_spacing) - scroll_offset
        else:
            x_pos = column_x2
            y_pos = start_y + (idx - items_per_column) * (item_height + item_spacing) - scroll_offset

        visible_area_top = 180
        visible_area_bottom = WINDOW_HEIGHT
        item_rect = pygame.Rect(x_pos, y_pos, column_width - 40, item_height)
        item_rects[entry["key"]] = item_rect

        if y_pos + item_height >= visible_area_top and y_pos <= visible_area_bottom:
            bg = (50, 70, 50) if entry["kind"] == "capacite" else (60, 60, 60)
            pygame.draw.rect(screen, bg, item_rect)
            pygame.draw.rect(screen, WHITE, item_rect, 2)
            name_text = font_item.render(item_name, True, WHITE)
            screen.blit(name_text, (item_rect.x + 5, item_rect.y + 3))
            if item_type in sell_prices:
                pacoins_price, crowns_price = sell_prices[item_type]
                if entry["kind"] == "capacite":
                    prefix = "Vendre 1 niv.:"
                else:
                    prefix = "Vendre:"
                if crowns_price > 0:
                    price_label = f"{prefix} {pacoins_price}p, {crowns_price}c"
                else:
                    price_label = f"{prefix} {pacoins_price} pacoins"
                price_text = font_price.render(price_label, True, BLACK)
            else:
                price_text = font_price.render("Vendre: 0 pacoins", True, (128, 128, 128))
            screen.blit(price_text, (item_rect.x + 5, item_rect.y + 18))
    
    return retour_button, item_rects, sell_prices

def draw_poche(screen, crown_poche=0, jeton_poche=0, gemme_poche=0):
    """Dessine l'écran de la poche"""
    _draw_page_background(screen, "poche")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("POCHE", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les compteurs
    font = pygame.font.Font(None, 48)
    y_offset = 200
    spacing = 60
    
    # Afficher le compteur de couronnes dans la poche
    crown_count_text = font.render(f"Couronnes: {crown_poche}", True, (255, 215, 0))  # Or
    crown_rect = crown_count_text.get_rect(center=(WINDOW_WIDTH//2, y_offset))
    screen.blit(crown_count_text, crown_rect)
    
    # Afficher le compteur de jetons dans la poche
    jeton_count_text = font.render(f"Jetons: {jeton_poche}", True, (255, 192, 203))  # Rose
    jeton_rect = jeton_count_text.get_rect(center=(WINDOW_WIDTH//2, y_offset + spacing))
    screen.blit(jeton_count_text, jeton_rect)
    
    # Afficher le compteur de gemmes dans la poche
    gemme_count_text = font.render(f"Gemmes: {gemme_poche}", True, (0, 255, 255))  # Cyan
    gemme_rect = gemme_count_text.get_rect(center=(WINDOW_WIDTH//2, y_offset + spacing * 2))
    screen.blit(gemme_count_text, gemme_rect)
    
    # Bouton retour
    font_button = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    return retour_button

def draw_exchange_arrow(screen, cx, cy, color=WHITE, size=14):
    """Flèche d'échange dessinée (évite le glyphe Unicode → qui devient un rectangle)."""
    tip = size
    pygame.draw.polygon(screen, color, (
        (cx + tip, cy),
        (cx - tip // 2, cy - tip // 2 - 2),
        (cx - tip // 2, cy - 3),
        (cx - tip, cy - 3),
        (cx - tip, cy + 3),
        (cx - tip // 2, cy + 3),
        (cx - tip // 2, cy + tip // 2 + 2),
    ))

def draw_exchange_button(screen, rect, left_label, right_label, fill=(0, 200, 0), text_color=WHITE):
    """Bouton d'échange : texte gauche + flèche dessinée + texte droite."""
    pygame.draw.rect(screen, fill, rect)
    pygame.draw.rect(screen, WHITE, rect, 2)
    font = pygame.font.Font(None, 32)
    left = font.render(left_label, True, text_color)
    right = font.render(right_label, True, text_color)
    gap = 28
    total_w = left.get_width() + gap + right.get_width()
    x0 = rect.centerx - total_w // 2
    y = rect.centery
    screen.blit(left, left.get_rect(midleft=(x0, y)))
    draw_exchange_arrow(screen, x0 + left.get_width() + gap // 2, y, text_color, size=12)
    screen.blit(right, right.get_rect(midleft=(x0 + left.get_width() + gap, y)))

def draw_boutique(screen, jeton_poche=0, crown_poche=0, gemme_poche=0):
    """Dessine le menu de la boutique pour échanger des devises"""
    _draw_page_background(screen, "boutique")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("BOUTIQUE", True, (255, 215, 0))  # Or
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les devises disponibles
    font_currency = pygame.font.Font(None, 36)
    currency_y = 180
    spacing = 40
    
    pacoins_text = font_currency.render(f"Pacoins: {jeton_poche}", True, (255, 192, 203))  # Rose
    pacoins_rect = pacoins_text.get_rect(center=(WINDOW_WIDTH//2, currency_y))
    screen.blit(pacoins_text, pacoins_rect)
    
    couronnes_text = font_currency.render(f"Couronnes: {crown_poche}", True, (255, 215, 0))  # Or
    couronnes_rect = couronnes_text.get_rect(center=(WINDOW_WIDTH//2, currency_y + spacing))
    screen.blit(couronnes_text, couronnes_rect)
    
    gemmes_text = font_currency.render(f"Gemmes: {gemme_poche}", True, (0, 255, 255))  # Cyan
    gemmes_rect = gemmes_text.get_rect(center=(WINDOW_WIDTH//2, currency_y + spacing * 2))
    screen.blit(gemmes_text, gemmes_rect)
    
    # Boutons d'échange
    button_width = 400
    button_height = 60
    button_spacing = 80
    start_y = 350
    
    # Échange 1: 500 pacoins -> 1 couronne
    exchange1_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
    draw_exchange_button(screen, exchange1_button, "500 Pacoins", "1 Couronne")
    
    # Échange 2: 1 couronne -> 500 pacoins
    exchange2_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
    draw_exchange_button(screen, exchange2_button, "1 Couronne", "500 Pacoins")
    
    # Échange 3: 10 gemmes -> 10 couronnes
    exchange3_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
    draw_exchange_button(screen, exchange3_button, "10 Gemmes", "10 Couronnes")
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    return retour_button, exchange1_button, exchange2_button, exchange3_button
