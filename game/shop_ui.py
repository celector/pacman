"""Menu principal, modes de jeu, passe de combat, magasins et difficulté."""

import pygame
from game.daily_quests import draw_daily_quests_menu_button

from game.constants import (
    BLACK,
    BLUE,
    CAPACITE_MAX_LEVEL,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WIN_LEVEL_BY_DIFFICULTY,
    YELLOW,
)
from game.assets import draw_retour_button, get_game_font
from game.backgrounds import _draw_page_background
from game.items_ui import draw_rarity_tooltip, get_item_description, get_item_rarity
from game.rewards_save import (
    STREAK_MILESTONES,
    battle_pass_season_label,
    can_claim_daily_reward,
    draw_prize_star,
    has_claimable_streak_reward,
)

# Classique est gratuit. Les autres modes se débloquent une fois par compte.
MODE_UNLOCKS = {
    "fantome": {"key": "ghost_mode_unlocked", "pacoins": 1000, "crowns": 10, "label": "fantôme"},
    "classe": {"key": "ranked_mode_unlocked", "pacoins": 500, "crowns": 5, "label": "classé"},
    "creatif": {"key": "creative_mode_unlocked", "pacoins": 750, "crowns": 8, "label": "créatif"},
    "concours": {"key": "concours_mode_unlocked", "pacoins": 400, "crowns": 3, "label": "concours local"},
}

GHOST_MODE_UNLOCK_PACOINS = MODE_UNLOCKS["fantome"]["pacoins"]

GHOST_MODE_UNLOCK_CROWNS = MODE_UNLOCKS["fantome"]["crowns"]

def is_play_mode_unlocked(accounts, account_index, mode_key):
    """True si le mode est gratuit ou déjà payé sur ce compte."""
    info = MODE_UNLOCKS.get(mode_key)
    if info is None:
        return True
    if not accounts or account_index is None:
        return False
    if not (0 <= account_index < len(accounts)):
        return False
    return bool(accounts[account_index].get(info["key"]))

def is_ghost_mode_unlocked(accounts, account_index):
    """True si ce compte a déjà payé le mode fantôme."""
    return is_play_mode_unlocked(accounts, account_index, "fantome")

def purchase_play_mode(accounts, account_index, mode_key, pacoins, crowns):
    """Achète le mode s'il le faut. Retourne ouvert, pacoins, couronnes, message, couleur."""
    info = MODE_UNLOCKS.get(mode_key)
    if info is None or is_play_mode_unlocked(accounts, account_index, mode_key):
        return True, pacoins, crowns, None, None
    need_p = info["pacoins"]
    need_c = info["crowns"]
    if account_index is None or pacoins < need_p or crowns < need_c:
        return False, pacoins, crowns, f"Il faut {need_p} pacoins et {need_c} couronnes", (220, 60, 60)
    accounts[account_index][info["key"]] = True
    return True, pacoins - need_p, crowns - need_c, f"Mode {info['label']} débloqué", (255, 210, 60)

def unlock_all_play_modes(accounts, account_index):
    """Débloque tous les modes de jeu sur ce compte. Retourne True si au moins un mode a été débloqué."""
    if not accounts or account_index is None or not (0 <= account_index < len(accounts)):
        return False
    changed = False
    account = accounts[account_index]
    for info in MODE_UNLOCKS.values():
        if not account.get(info["key"]):
            account[info["key"]] = True
            changed = True
    return changed

def draw_play_mode_menu(screen, unlocked_modes=None, affordable_modes=None):
    """Choix du mode de jeu avant l'inventaire."""
    unlocked_modes = unlocked_modes or set()
    affordable_modes = affordable_modes or set()
    _draw_page_background(screen, "play")
    retour_button = draw_retour_button(screen)

    font_title = pygame.font.Font(None, 52)
    title = font_title.render("CHOISIR UN MODE", True, YELLOW)
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 90)))

    font_btn = pygame.font.Font(None, 36)
    bw, bh = 320, 54
    gap = 12
    labels = (
        ("classique", "JOUER", BLUE),
        ("fantome", "FANTÔME", (190, 30, 50)),
        ("classe", "CLASSÉ", (180, 50, 220)),
        ("creatif", "CRÉATIF", (0, 180, 140)),
        ("concours", "CONCOURS LOCAL", (200, 120, 20)),
    )
    cx = WINDOW_WIDTH // 2 - bw // 2
    y = 140
    buttons = {}
    for key, label, color in labels:
        info = MODE_UNLOCKS.get(key)
        locked = info is not None and key not in unlocked_modes
        if locked:
            continue
        rect = pygame.Rect(cx, y, bw, bh)
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, WHITE, rect, 3)
        text = font_btn.render(label, True, WHITE)
        screen.blit(text, text.get_rect(center=rect.center))
        buttons[key] = rect
        y += rect.height + gap

    if any(key not in unlocked_modes for key in MODE_UNLOCKS):
        unlock_rect = pygame.Rect(cx, y + 14, bw, bh)
        pygame.draw.rect(screen, (205, 145, 20), unlock_rect, border_radius=8)
        pygame.draw.rect(screen, (255, 235, 130), unlock_rect, 3, border_radius=8)
        font_unlock = pygame.font.Font(None, 28)
        unlock_text = font_unlock.render("DÉBLOQUER TOUS LES MODES", True, WHITE)
        screen.blit(unlock_text, unlock_text.get_rect(center=unlock_rect.center))
        buttons["unlock_all"] = unlock_rect

    return {"retour": retour_button, **buttons}

OVERFLOW_ITEMS = (
    ("parametres", "Paramètres"),
    ("musique", "Musique"),
    ("perso", "Perso"),
    ("skin", "Skin"),
    ("trophees", "Arbre des trophées"),
    ("compte", "Changer de compte"),
)

def _overflow_layout():
    item_h = 44
    panel = pygame.Rect(WINDOW_WIDTH - 216, 52, 206, 16 + len(OVERFLOW_ITEMS) * item_h)
    rects = {"panel": panel}
    for i, (key, _) in enumerate(OVERFLOW_ITEMS):
        rects[key] = pygame.Rect(panel.x + 8, panel.y + 8 + i * item_h, panel.width - 16, 40)
    return rects

def draw_menu(screen, difficulty=None, last_daily_reward_date='', login_streak=0, streak_claimed_milestones=None, overflow_open=False, daily_quests_claimable=0):
    """Dessine le menu principal"""
    if streak_claimed_milestones is None:
        streak_claimed_milestones = []
    _draw_page_background(screen, "menu")

    font_tutoriel = pygame.font.Font(None, 28)

    # Bouton Récompenses (jour + série)
    rewards_button = pygame.Rect(10, 10, 170, 40)
    claimed = streak_claimed_milestones or []
    streak_claimable = has_claimable_streak_reward(login_streak, claimed)
    if can_claim_daily_reward(last_daily_reward_date):
        rewards_color = (0, 180, 100)
    elif streak_claimable:
        rewards_color = (255, 140, 0)
    else:
        rewards_color = (70, 90, 80)
    pygame.draw.rect(screen, rewards_color, rewards_button)
    pygame.draw.rect(screen, WHITE, rewards_button, 3)
    rewards_text = font_tutoriel.render("RÉCOMPENSES", True, WHITE)
    screen.blit(rewards_text, rewards_text.get_rect(center=rewards_button.center))

    # Bouton trois traits (menu) en haut à droite
    more_button = pygame.Rect(WINDOW_WIDTH - 46, 8, 36, 40)
    pygame.draw.rect(screen, (70, 70, 95) if not overflow_open else (110, 110, 150), more_button)
    pygame.draw.rect(screen, WHITE, more_button, 2)
    for dy in (-8, 0, 8):
        pygame.draw.line(
            screen, WHITE,
            (more_button.centerx - 10, more_button.centery + dy),
            (more_button.centerx + 10, more_button.centery + dy),
            3,
        )
    
    
    # Boutons centraux
    font_button = pygame.font.Font(None, 48)
    button_height = 72
    button_width = 260
    button_gap = 14
    button_spacing = button_height + button_gap
    menu_button_count = 4  # JEU, Magasin, Inventaire, Poche
    total_height = button_height + (menu_button_count - 1) * button_spacing
    start_y = (WINDOW_HEIGHT - total_height) // 2
    
    # Bouton Jeu
    jeu_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
    pygame.draw.rect(screen, BLUE, jeu_button)
    pygame.draw.rect(screen, WHITE, jeu_button, 3)
    jeu_text = font_button.render("JEU", True, WHITE)
    jeu_text_rect = jeu_text.get_rect(center=jeu_button.center)
    screen.blit(jeu_text, jeu_text_rect)
    
    # Bouton Magasin
    magasin_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
    pygame.draw.rect(screen, BLUE, magasin_button)
    pygame.draw.rect(screen, WHITE, magasin_button, 3)
    magasin_text = font_button.render("MAGASIN", True, WHITE)
    magasin_text_rect = magasin_text.get_rect(center=magasin_button.center)
    screen.blit(magasin_text, magasin_text_rect)
    
    # Bouton Inventaire
    inventaire_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
    pygame.draw.rect(screen, BLUE, inventaire_button)
    pygame.draw.rect(screen, WHITE, inventaire_button, 3)
    inventaire_text = font_button.render("INVENTAIRE", True, WHITE)
    inventaire_text_rect = inventaire_text.get_rect(center=inventaire_button.center)
    screen.blit(inventaire_text, inventaire_text_rect)
    
    # Bouton Poche
    poche_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
    pygame.draw.rect(screen, BLUE, poche_button)
    pygame.draw.rect(screen, WHITE, poche_button, 3)
    poche_text = font_button.render("POCHE", True, WHITE)
    poche_text_rect = poche_text.get_rect(center=poche_button.center)
    screen.blit(poche_text, poche_text_rect)
    
    # Bouton Passe de combat (bas à gauche)
    passe_combat_button = pygame.Rect(10, WINDOW_HEIGHT - 10 - 40, 140, 40)
    pygame.draw.rect(screen, (200, 100, 0), passe_combat_button)  # Orange
    pygame.draw.rect(screen, WHITE, passe_combat_button, 3)
    font_passe = get_game_font(32)
    passe_combat_text = font_passe.render("PASSE", True, WHITE)
    passe_combat_text_rect = passe_combat_text.get_rect(center=passe_combat_button.center)
    screen.blit(passe_combat_text, passe_combat_text_rect)

    # Bouton Défis du jour (bas à droite)
    defis_button = draw_daily_quests_menu_button(screen, WINDOW_WIDTH, WINDOW_HEIGHT, daily_quests_claimable)

    overflow_rects = {}
    if overflow_open:
        overflow_rects = _overflow_layout()
        panel = overflow_rects["panel"]
        pygame.draw.rect(screen, (28, 28, 40), panel)
        pygame.draw.rect(screen, WHITE, panel, 2)
        font_over = get_game_font(26)
        for key, label in OVERFLOW_ITEMS:
            item = overflow_rects[key]
            pygame.draw.rect(screen, (70, 70, 110), item)
            pygame.draw.rect(screen, WHITE, item, 1)
            text = font_over.render(label, True, WHITE)
            screen.blit(text, text.get_rect(center=item.center))
    
    return jeu_button, magasin_button, poche_button, inventaire_button, passe_combat_button, rewards_button, more_button, overflow_rects, defis_button

PASS_REWARD_COLOR_LOCKED = (100, 100, 100)

PASS_REWARD_COLOR_CLAIMABLE = (255, 140, 0)

PASS_REWARD_COLOR_CLAIMED = (45, 50, 55)

def battle_pass_reward_state(level, battle_pass_level, claimed_rewards, used_stars, *, available=True):
    """État d'une case du passe : locked | claimable | claimed."""
    if not available:
        return "locked"
    if level in (claimed_rewards or []) or level in (used_stars or []):
        return "claimed"
    if level <= battle_pass_level:
        return "claimable"
    return "locked"

def pass_reward_fill_color(state):
    if state == "claimable":
        return PASS_REWARD_COLOR_CLAIMABLE
    if state == "claimed":
        return PASS_REWARD_COLOR_CLAIMED
    return PASS_REWARD_COLOR_LOCKED

def draw_pass_reward_checkmark(screen, rect):
    """Coche verte style déjà récupéré."""
    cx, cy = rect.centerx, rect.centery
    s = max(10, rect.width // 4)
    points = [
        (cx - s, cy),
        (cx - s // 3, cy + s // 2 + 2),
        (cx + s, cy - s // 2),
    ]
    pygame.draw.lines(screen, (40, 220, 80), False, points, 4)

def draw_passe_menu(screen, battle_pass_level=1, battle_pass_xp=0, battle_pass_xp_needed=100, claimed_rewards=None, jeton_poche=0, crown_poche=0, gemme_poche=0, used_stars=None, scroll_offset=0):
    """Dessine le menu de la passe de combat (style Brawl Stars)"""
    if claimed_rewards is None:
        claimed_rewards = []
    if used_stars is None:
        used_stars = []
    MAX_BATTLE_PASS_LEVEL = 30  # Niveau maximum avant de recommencer
    # Niveaux avec récompenses en pacoins
    REWARD_LEVELS_PACOINS = {
        1: 300, 5: 300, 7: 300, 9: 300, 11: 300, 15: 300, 18: 300, 22: 300, 25: 300, 28: 1000, 29: 300
    }
    # Niveaux avec récompenses en couronnes
    REWARD_LEVELS_CROWNS = {
        2: 5, 6: 5, 13: 5, 20: 5, 27: 5
    }
    # Niveaux avec récompenses en gemmes
    REWARD_LEVELS_GEMS = {
        3: 10, 12: 10, 17: 10, 21: 10, 26: 10
    }
    _draw_page_background(screen, "pass")
    
    # Titre
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("PASSE DE COMBAT", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 50))
    screen.blit(title_text, title_rect)
    season_text = get_game_font(24).render(
        f"Saison {battle_pass_season_label()} — reset le 1er du mois", True, (200, 180, 120)
    )
    screen.blit(season_text, season_text.get_rect(center=(WINDOW_WIDTH // 2, 82)))
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    
    # Barre de progression (style Brawl Stars)
    progress_y = 120
    progress_width = WINDOW_WIDTH - 100
    progress_height = 40
    progress_x = (WINDOW_WIDTH - progress_width) // 2
    
    # Fond de la barre de progression (gris)
    progress_bg = pygame.Rect(progress_x, progress_y, progress_width, progress_height)
    pygame.draw.rect(screen, (50, 50, 50), progress_bg)
    pygame.draw.rect(screen, WHITE, progress_bg, 2)
    
    # Barre de progression remplie (orange/jaune)
    progress_percent = min(battle_pass_xp / battle_pass_xp_needed, 1.0) if battle_pass_xp_needed > 0 else 0
    progress_filled_width = int(progress_width * progress_percent)
    if progress_filled_width > 0:
        progress_filled = pygame.Rect(progress_x, progress_y, progress_filled_width, progress_height)
        pygame.draw.rect(screen, (255, 200, 0), progress_filled)
    
    # Texte du niveau et XP
    font_progress = pygame.font.Font(None, 32)
    progress_text = f"Niveau {battle_pass_level} - {battle_pass_xp}/{battle_pass_xp_needed} XP"
    progress_text_surface = font_progress.render(progress_text, True, WHITE)
    progress_text_rect = progress_text_surface.get_rect(center=(WINDOW_WIDTH//2, progress_y + progress_height//2))
    screen.blit(progress_text_surface, progress_text_rect)
    
    # Afficher les pacoins, couronnes et gemmes disponibles
    font_currency = pygame.font.Font(None, 28)
    pacoins_text = font_currency.render(f"OrbeCoins: {jeton_poche}", True, YELLOW)
    pacoins_rect = pacoins_text.get_rect(center=(WINDOW_WIDTH//2 - 150, progress_y + progress_height + 25))
    screen.blit(pacoins_text, pacoins_rect)
    
    crowns_text = font_currency.render(f"Couronnes: {crown_poche}", True, (255, 215, 0))
    crowns_rect = crowns_text.get_rect(center=(WINDOW_WIDTH//2, progress_y + progress_height + 25))
    screen.blit(crowns_text, crowns_rect)
    
    gems_text = font_currency.render(f"Gemmes: {gemme_poche}", True, (0, 255, 255))
    gems_rect = gems_text.get_rect(center=(WINDOW_WIDTH//2 + 150, progress_y + progress_height + 25))
    screen.blit(gems_text, gems_rect)
    
    # Zone des récompenses (niveaux de la passe)
    rewards_start_y = progress_y + progress_height + 30
    rewards_area_height = WINDOW_HEIGHT - rewards_start_y - 60
    rewards_area = pygame.Rect(50, rewards_start_y, WINDOW_WIDTH - 100, rewards_area_height)
    pygame.draw.rect(screen, (30, 30, 30), rewards_area)
    pygame.draw.rect(screen, WHITE, rewards_area, 2)
    
    # Afficher quelques niveaux de récompenses (style Brawl Stars)
    font_reward = pygame.font.Font(None, 20)
    reward_item_size = 45
    reward_spacing = 55
    rewards_per_row = 10
    start_reward_x = rewards_area.x + 10
    start_reward_y = rewards_area.y + 10
    
    # Calculer le niveau effectif (boucle après le niveau 30)
    effective_level = ((battle_pass_level - 1) % MAX_BATTLE_PASS_LEVEL) + 1
    
    # Liste pour stocker les rectangles des récompenses (pour les clics)
    reward_rects = []
    
    # Afficher les récompenses pour les niveaux 1-30 avec défilement
    for level in range(1, MAX_BATTLE_PASS_LEVEL + 1):
        row = (level - 1) // rewards_per_row
        col = (level - 1) % rewards_per_row
        reward_x = start_reward_x + col * reward_spacing
        reward_y = start_reward_y + row * reward_spacing - scroll_offset
        
        # Ne dessiner que les récompenses visibles dans la zone
        if reward_y + reward_item_size < rewards_area.y:
            continue  # Trop haut, ne pas dessiner
        if reward_y > rewards_area.y + rewards_area.height:
            continue  # Trop bas, ne pas dessiner
        
        # Calculer le niveau équivalent dans le cycle actuel
        # Si on est au niveau 31, on est au niveau 1 du nouveau cycle
        cycle_number = (battle_pass_level - 1) // MAX_BATTLE_PASS_LEVEL
        level_in_current_cycle = level
        
        # Couleur selon l'état : gris = verrouillé, orange = récupérable, sombre + coche = déjà pris
        reward_state = battle_pass_reward_state(level, battle_pass_level, claimed_rewards, used_stars)
        reward_color = pass_reward_fill_color(reward_state)
        
        # Rectangle pour la récompense
        reward_rect = pygame.Rect(reward_x, reward_y, reward_item_size, reward_item_size)
        pygame.draw.rect(screen, reward_color, reward_rect)
        pygame.draw.rect(screen, WHITE, reward_rect, 2)
        
        # Numéro du niveau (seulement si ce n'est pas une case avec étoile)
        STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
        if level not in STAR_LEVELS:
            level_text = font_reward.render(str(level), True, WHITE)
            level_text_rect = level_text.get_rect(center=(reward_rect.centerx, reward_rect.centery - 10))
            screen.blit(level_text, level_text_rect)
        
        # Afficher l'icône de récompense si c'est un niveau avec récompense (mais pas si c'est une case avec étoile)
        if level not in STAR_LEVELS:
            if level in REWARD_LEVELS_PACOINS:
                reward_amount = REWARD_LEVELS_PACOINS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, YELLOW)
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "pacoins" en dessous
                font_pacoins_small = pygame.font.Font(None, 14)
                pacoins_text = font_pacoins_small.render("pacoins", True, YELLOW)
                pacoins_rect = pacoins_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(pacoins_text, pacoins_rect)
            elif level in REWARD_LEVELS_CROWNS:
                reward_amount = REWARD_LEVELS_CROWNS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, (255, 215, 0))  # Or pour les couronnes
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "couronnes" en dessous
                font_crowns_small = pygame.font.Font(None, 14)
                crowns_text = font_crowns_small.render("couronnes", True, (255, 215, 0))
                crowns_rect = crowns_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(crowns_text, crowns_rect)
            elif level in REWARD_LEVELS_GEMS:
                reward_amount = REWARD_LEVELS_GEMS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, (0, 255, 255))  # Cyan pour les gemmes
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "gemmes" en dessous
                font_gems_small = pygame.font.Font(None, 14)
                gems_text = font_gems_small.render("gemmes", True, (0, 255, 255))
                gems_rect = gems_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(gems_text, gems_rect)
        
        # Afficher une étoile cliquable sur les cases 4, 8, 10, 14, 16, 19, 23, 24, 30
        star_rect = None
        STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
        if level in STAR_LEVELS:
            # Dessiner une grande étoile qui remplit toute la case
            star_rect = reward_rect  # L'étoile remplit toute la case
            star_size = reward_item_size  # Utiliser la taille de la case
            
            center_x, center_y = reward_rect.centerx, reward_rect.centery
            if reward_state == "claimed":
                star_fill = (90, 90, 100)
            elif reward_state == "claimable":
                star_fill = (255, 210, 40) if level == 30 else (255, 170, 40)
            else:
                star_fill = (110, 110, 120)
            draw_prize_star(screen, center_x, center_y, star_size // 2 - 6, star_fill)

        if reward_state == "claimed":
            draw_pass_reward_checkmark(screen, reward_rect)
        
        # Stocker le rectangle pour les clics (récompense et étoile si présente)
        reward_rects.append(("reward", reward_rect, level))
        # Stocker l'étoile seulement si le niveau est atteint (acheté) et qu'elle n'a pas été utilisée
        if star_rect and reward_state == "claimable":
            reward_rects.append(("star", star_rect, level))
    
    # Flèche vers la droite pour aller au pass +
    arrow_button = pygame.Rect(WINDOW_WIDTH - 110, WINDOW_HEIGHT // 2 - 50 + 100, 100, 100)
    pygame.draw.rect(screen, (100, 100, 100), arrow_button)
    pygame.draw.rect(screen, WHITE, arrow_button, 2)
    # Dessiner une flèche vers la droite (pointe à droite) - 100 pixels
    arrow_points = [
        (arrow_button.centerx + 30, arrow_button.centery),  # Pointe de la flèche (droite)
        (arrow_button.centerx - 10, arrow_button.centery - 30),  # Haut gauche
        (arrow_button.centerx - 10, arrow_button.centery - 10),  # Milieu gauche haut
        (arrow_button.centerx - 30, arrow_button.centery - 10),  # Extrémité gauche haut
        (arrow_button.centerx - 30, arrow_button.centery + 10),  # Extrémité gauche bas
        (arrow_button.centerx - 10, arrow_button.centery + 10),  # Milieu gauche bas
        (arrow_button.centerx - 10, arrow_button.centery + 30)  # Bas gauche
    ]
    pygame.draw.polygon(screen, WHITE, arrow_points)
    
    return retour_button, reward_rects, arrow_button

def draw_passe_plus_menu(screen, battle_pass_level=1, battle_pass_xp=0, battle_pass_xp_needed=100, claimed_rewards=None, jeton_poche=0, crown_poche=0, gemme_poche=0, used_stars=None, scroll_offset=0, pass_plus_purchased=False):
    """Dessine le menu du passe de combat + (premium) - mêmes récompenses que le pass normal"""
    if claimed_rewards is None:
        claimed_rewards = []
    if used_stars is None:
        used_stars = []
    PASS_PLUS_PRICE = 100  # Prix du pass + en gemmes
    MAX_BATTLE_PASS_LEVEL = 30  # Niveau maximum avant de recommencer
    # Niveaux avec récompenses en pacoins
    REWARD_LEVELS_PACOINS = {
        1: 300, 5: 300, 7: 300, 9: 300, 11: 300, 15: 300, 18: 300, 22: 300, 25: 300, 28: 1000, 29: 300
    }
    # Niveaux avec récompenses en couronnes
    REWARD_LEVELS_CROWNS = {
        2: 5, 6: 5, 13: 5, 20: 5, 27: 5
    }
    # Niveaux avec récompenses en gemmes
    REWARD_LEVELS_GEMS = {
        3: 10, 12: 10, 17: 10, 21: 10, 26: 10
    }
    _draw_page_background(screen, "pass")
    
    # Titre
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("PASSE DE COMBAT +", True, (255, 215, 0))  # Or
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 50))
    screen.blit(title_text, title_rect)
    season_text = get_game_font(24).render(
        f"Saison {battle_pass_season_label()} — reset le 1er du mois", True, (200, 180, 120)
    )
    screen.blit(season_text, season_text.get_rect(center=(WINDOW_WIDTH // 2, 82)))
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    
    # Barre de progression (style Brawl Stars)
    progress_y = 120
    progress_width = WINDOW_WIDTH - 100
    progress_height = 40
    progress_x = (WINDOW_WIDTH - progress_width) // 2
    
    # Fond de la barre de progression (gris)
    progress_bg = pygame.Rect(progress_x, progress_y, progress_width, progress_height)
    pygame.draw.rect(screen, (50, 50, 50), progress_bg)
    pygame.draw.rect(screen, WHITE, progress_bg, 2)
    
    # Barre de progression remplie (orange/jaune)
    progress_percent = min(battle_pass_xp / battle_pass_xp_needed, 1.0) if battle_pass_xp_needed > 0 else 0
    progress_filled_width = int(progress_width * progress_percent)
    if progress_filled_width > 0:
        progress_filled = pygame.Rect(progress_x, progress_y, progress_filled_width, progress_height)
        pygame.draw.rect(screen, (255, 200, 0), progress_filled)
    
    # Texte du niveau et XP
    font_progress = pygame.font.Font(None, 32)
    progress_text = f"Niveau {battle_pass_level} - {battle_pass_xp}/{battle_pass_xp_needed} XP"
    progress_text_surface = font_progress.render(progress_text, True, WHITE)
    progress_text_rect = progress_text_surface.get_rect(center=(WINDOW_WIDTH//2, progress_y + progress_height//2))
    screen.blit(progress_text_surface, progress_text_rect)
    
    # Afficher les pacoins, couronnes et gemmes disponibles
    font_currency = pygame.font.Font(None, 28)
    pacoins_text = font_currency.render(f"OrbeCoins: {jeton_poche}", True, YELLOW)
    pacoins_rect = pacoins_text.get_rect(center=(WINDOW_WIDTH//2 - 150, progress_y + progress_height + 25))
    screen.blit(pacoins_text, pacoins_rect)
    
    crowns_text = font_currency.render(f"Couronnes: {crown_poche}", True, (255, 215, 0))
    crowns_rect = crowns_text.get_rect(center=(WINDOW_WIDTH//2, progress_y + progress_height + 25))
    screen.blit(crowns_text, crowns_rect)
    
    gems_text = font_currency.render(f"Gemmes: {gemme_poche}", True, (0, 255, 255))
    gems_rect = gems_text.get_rect(center=(WINDOW_WIDTH//2 + 150, progress_y + progress_height + 25))
    screen.blit(gems_text, gems_rect)
    
    # Zone des récompenses (niveaux de la passe)
    rewards_start_y = progress_y + progress_height + 30
    rewards_area_height = WINDOW_HEIGHT - rewards_start_y - 60
    rewards_area = pygame.Rect(50, rewards_start_y, WINDOW_WIDTH - 100, rewards_area_height)
    pygame.draw.rect(screen, (30, 30, 30), rewards_area)
    pygame.draw.rect(screen, WHITE, rewards_area, 2)
    
    # Afficher quelques niveaux de récompenses (style Brawl Stars)
    font_reward = pygame.font.Font(None, 20)
    reward_item_size = 45
    reward_spacing = 55
    rewards_per_row = 10
    start_reward_x = rewards_area.x + 10
    start_reward_y = rewards_area.y + 10
    
    # Calculer le niveau effectif (boucle après le niveau 30)
    effective_level = ((battle_pass_level - 1) % MAX_BATTLE_PASS_LEVEL) + 1
    
    # Liste pour stocker les rectangles des récompenses (pour les clics)
    reward_rects = []
    
    # Afficher les récompenses pour les niveaux 1-30 avec défilement
    for level in range(1, MAX_BATTLE_PASS_LEVEL + 1):
        row = (level - 1) // rewards_per_row
        col = (level - 1) % rewards_per_row
        reward_x = start_reward_x + col * reward_spacing
        reward_y = start_reward_y + row * reward_spacing - scroll_offset
        
        # Ne dessiner que les récompenses visibles dans la zone
        if reward_y + reward_item_size < rewards_area.y:
            continue  # Trop haut, ne pas dessiner
        if reward_y > rewards_area.y + rewards_area.height:
            continue  # Trop bas, ne pas dessiner
        
        # Calculer le niveau équivalent dans le cycle actuel
        # Si on est au niveau 31, on est au niveau 1 du nouveau cycle
        cycle_number = (battle_pass_level - 1) // MAX_BATTLE_PASS_LEVEL
        level_in_current_cycle = level
        
        # Couleur selon l'état : gris = verrouillé / pass+ non acheté, orange = récupérable, coche = déjà pris
        reward_state = battle_pass_reward_state(
            level, battle_pass_level, claimed_rewards, used_stars, available=pass_plus_purchased
        )
        reward_color = pass_reward_fill_color(reward_state)
        
        # Rectangle pour la récompense
        reward_rect = pygame.Rect(reward_x, reward_y, reward_item_size, reward_item_size)
        pygame.draw.rect(screen, reward_color, reward_rect)
        pygame.draw.rect(screen, WHITE, reward_rect, 2)
        
        # Numéro du niveau (seulement si ce n'est pas une case avec étoile)
        STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
        if level not in STAR_LEVELS:
            level_text = font_reward.render(str(level), True, WHITE)
            level_text_rect = level_text.get_rect(center=(reward_rect.centerx, reward_rect.centery - 10))
            screen.blit(level_text, level_text_rect)
        
        # Afficher l'icône de récompense si c'est un niveau avec récompense (mais pas si c'est une case avec étoile)
        if level not in STAR_LEVELS:
            if level in REWARD_LEVELS_PACOINS:
                reward_amount = REWARD_LEVELS_PACOINS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, YELLOW)
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "pacoins" en dessous
                font_pacoins_small = pygame.font.Font(None, 14)
                pacoins_text = font_pacoins_small.render("pacoins", True, YELLOW)
                pacoins_rect = pacoins_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(pacoins_text, pacoins_rect)
            elif level in REWARD_LEVELS_CROWNS:
                reward_amount = REWARD_LEVELS_CROWNS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, (255, 215, 0))  # Or pour les couronnes
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "couronnes" en dessous
                font_crowns_small = pygame.font.Font(None, 14)
                crowns_text = font_crowns_small.render("couronnes", True, (255, 215, 0))
                crowns_rect = crowns_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(crowns_text, crowns_rect)
            elif level in REWARD_LEVELS_GEMS:
                reward_amount = REWARD_LEVELS_GEMS[level]
                reward_icon_text = font_reward.render(str(reward_amount), True, (0, 255, 255))  # Cyan pour les gemmes
                reward_icon_rect = reward_icon_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 1))
                screen.blit(reward_icon_text, reward_icon_rect)
                # Afficher "gemmes" en dessous
                font_gems_small = pygame.font.Font(None, 14)
                gems_text = font_gems_small.render("gemmes", True, (0, 255, 255))
                gems_rect = gems_text.get_rect(center=(reward_rect.centerx, reward_rect.centery + 12))
                screen.blit(gems_text, gems_rect)
        
        # Afficher une étoile cliquable sur les cases 4, 8, 10, 14, 16, 19, 23, 24, 30
        star_rect = None
        STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
        if level in STAR_LEVELS:
            # Dessiner une grande étoile qui remplit toute la case
            star_rect = reward_rect  # L'étoile remplit toute la case
            star_size = reward_item_size  # Utiliser la taille de la case
            
            # Dessiner une étoile simple avec des lignes (5 branches) qui remplit la case
            import math
            star_points = []
            center_x, center_y = reward_rect.centerx, reward_rect.centery
            outer_radius = star_size // 2 - 5  # Laisser un peu de marge
            inner_radius = outer_radius * 0.4  # Ratio pour l'étoile
            
            for i in range(10):  # 10 points pour 5 branches
                angle = (i * math.pi / 5) - (math.pi / 2)
                if i % 2 == 0:
                    # Point extérieur
                    radius = outer_radius
                else:
                    # Point intérieur
                    radius = inner_radius
                x = center_x + radius * math.cos(angle)
                y = center_y + radius * math.sin(angle)
                star_points.append((int(x), int(y)))
            
            if reward_state == "claimed":
                pygame.draw.polygon(screen, (70, 70, 80), star_points)
                pygame.draw.polygon(screen, (120, 120, 130), star_points, 2)
            elif reward_state == "claimable":
                if level == 30:
                    pygame.draw.polygon(screen, (255, 215, 0), star_points)
                    pygame.draw.polygon(screen, (255, 255, 0), star_points, 2)
                else:
                    pygame.draw.polygon(screen, (255, 180, 40), star_points)
                    pygame.draw.polygon(screen, (255, 220, 100), star_points, 2)
            else:
                pygame.draw.polygon(screen, (50, 50, 50) if not pass_plus_purchased else (100, 100, 100), star_points)
                pygame.draw.polygon(screen, (100, 100, 100) if not pass_plus_purchased else (150, 150, 150), star_points, 2)

        if reward_state == "claimed":
            draw_pass_reward_checkmark(screen, reward_rect)
        
        # Stocker le rectangle pour les clics (récompense et étoile si présente)
        reward_rects.append(("reward", reward_rect, level))
        # Stocker l'étoile seulement si le niveau est atteint (acheté) et qu'elle n'a pas été utilisée
        if star_rect and reward_state == "claimable":
            reward_rects.append(("star", star_rect, level))
    
    # Bouton pour acheter le pass + (si non acheté)
    buy_pass_plus_button = None
    if not pass_plus_purchased:
        buy_pass_plus_button = pygame.Rect(WINDOW_WIDTH // 2 - 150, WINDOW_HEIGHT - 60, 300, 50)
        pygame.draw.rect(screen, (255, 215, 0), buy_pass_plus_button)  # Or
        pygame.draw.rect(screen, WHITE, buy_pass_plus_button, 3)
        font_buy = pygame.font.Font(None, 36)
        buy_text = font_buy.render(f"ACHETER PASS + ({PASS_PLUS_PRICE} gemmes)", True, BLACK)
        buy_text_rect = buy_text.get_rect(center=buy_pass_plus_button.center)
        screen.blit(buy_text, buy_text_rect)
    
    # Bouton pour gagner 100 XP (en bas à droite, seulement si le pass + est acheté)
    gain_xp_button = None
    if pass_plus_purchased:
        gain_xp_button = pygame.Rect(WINDOW_WIDTH - 200, WINDOW_HEIGHT - 60, 180, 50)
        pygame.draw.rect(screen, (0, 200, 0), gain_xp_button)  # Vert
        pygame.draw.rect(screen, WHITE, gain_xp_button, 3)
        font_gain_xp = pygame.font.Font(None, 32)
        gain_xp_text = font_gain_xp.render("+100 XP", True, WHITE)
        gain_xp_text_rect = gain_xp_text.get_rect(center=gain_xp_button.center)
        screen.blit(gain_xp_text, gain_xp_text_rect)
    
    # Flèche vers la gauche pour revenir au pass normal
    arrow_left_button = pygame.Rect(10, WINDOW_HEIGHT // 2 - 50 + 100, 100, 100)
    pygame.draw.rect(screen, (100, 100, 100), arrow_left_button)
    pygame.draw.rect(screen, WHITE, arrow_left_button, 2)
    # Dessiner une flèche vers la gauche (pointe à gauche) - 100 pixels
    arrow_left_points = [
        (arrow_left_button.centerx - 30, arrow_left_button.centery),  # Pointe de la flèche (gauche)
        (arrow_left_button.centerx + 10, arrow_left_button.centery - 30),  # Haut droite
        (arrow_left_button.centerx + 10, arrow_left_button.centery - 10),  # Milieu droite haut
        (arrow_left_button.centerx + 30, arrow_left_button.centery - 10),  # Extrémité droite haut
        (arrow_left_button.centerx + 30, arrow_left_button.centery + 10),  # Extrémité droite bas
        (arrow_left_button.centerx + 10, arrow_left_button.centery + 10),  # Milieu droite bas
        (arrow_left_button.centerx + 10, arrow_left_button.centery + 30)  # Bas droite
    ]
    pygame.draw.polygon(screen, WHITE, arrow_left_points)
    
    return retour_button, gain_xp_button, reward_rects, arrow_left_button, buy_pass_plus_button

def draw_shop(screen):
    """Dessine l'écran du magasin"""
    _draw_page_background(screen, "shop")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("MAGASIN", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Boutons du magasin
    font_button = pygame.font.Font(None, 36)
    button_width = 150
    button_height = 50
    button_spacing = 60
    start_y = 200
    
    # Bouton GADGET
    gadget_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
    pygame.draw.rect(screen, BLUE, gadget_button)
    pygame.draw.rect(screen, WHITE, gadget_button, 2)
    gadget_text = font_button.render("GADGET", True, BLACK)
    gadget_text_rect = gadget_text.get_rect(center=gadget_button.center)
    screen.blit(gadget_text, gadget_text_rect)
    
    # Bouton POUVOIR
    pouvoir_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
    pygame.draw.rect(screen, (255, 0, 255), pouvoir_button)  # Magenta
    pygame.draw.rect(screen, WHITE, pouvoir_button, 2)
    pouvoir_text = font_button.render("POUVOIR", True, BLACK)
    pouvoir_text_rect = pouvoir_text.get_rect(center=pouvoir_button.center)
    screen.blit(pouvoir_text, pouvoir_text_rect)
    
    # Bouton OBJET
    objet_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
    pygame.draw.rect(screen, (0, 255, 0), objet_button)  # Vert
    pygame.draw.rect(screen, WHITE, objet_button, 2)
    objet_text = font_button.render("OBJET", True, BLACK)
    objet_text_rect = objet_text.get_rect(center=objet_button.center)
    screen.blit(objet_text, objet_text_rect)
    
    # Bouton CAPACITE
    capacite_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
    pygame.draw.rect(screen, (255, 165, 0), capacite_button)  # Orange
    pygame.draw.rect(screen, WHITE, capacite_button, 2)
    capacite_text = font_button.render("CAPACITÉ", True, BLACK)
    capacite_text_rect = capacite_text.get_rect(center=capacite_button.center)
    screen.blit(capacite_text, capacite_text_rect)

    # Bouton VENTE
    vente_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 4, button_width, button_height)
    pygame.draw.rect(screen, BLUE, vente_button)
    pygame.draw.rect(screen, WHITE, vente_button, 2)
    vente_text = font_button.render("VENTE", True, BLACK)
    screen.blit(vente_text, vente_text.get_rect(center=vente_button.center))

    # Bouton BOUTIQUE
    boutique_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 5, button_width, button_height)
    pygame.draw.rect(screen, (255, 215, 0), boutique_button)
    pygame.draw.rect(screen, WHITE, boutique_button, 2)
    boutique_text = font_button.render("BOUTIQUE", True, BLACK)
    screen.blit(boutique_text, boutique_text.get_rect(center=boutique_button.center))
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    return retour_button, gadget_button, pouvoir_button, objet_button, capacite_button, vente_button, boutique_button

def draw_shop_pouvoir(screen, jeton_poche=0, pouvoir_items=None, crown_poche=0, item_description=None, level=1, inventaire_items=None, bon_marche_ameliore=False, capacite_items=None):
    """Dessine l'écran des items de pouvoir"""
    if pouvoir_items is None:
        pouvoir_items = []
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
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("POUVOIR", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les pacoins et couronnes disponibles
    font_info = pygame.font.Font(None, 36)
    pacoin_text = font_info.render(f"OrbeCoins: {jeton_poche}", True, WHITE)
    screen.blit(pacoin_text, (WINDOW_WIDTH//2 - 100, 150))
    crown_text = font_info.render(f"Couronnes: {crown_poche}", True, WHITE)
    screen.blit(crown_text, (WINDOW_WIDTH//2 - 100, 180))
    
    # Item "Longue-vue"
    item_y = 220
    item_height = 55
    item_spacing = 65
    
    # Bouton "Longue-vue" (aligné à gauche)
    button_width = 200  # Largeur réduite
    button_x = 20  # Aligné à gauche avec marge de 20
    button_x_right = WINDOW_WIDTH - button_width - 20  # Aligné à droite avec marge de 20
    longue_vue_button = pygame.Rect(button_x, item_y, button_width, item_height)
    # Mettre la longue vue en vert dans le magasin
    pygame.draw.rect(screen, (0, 255, 0), longue_vue_button)  # Vert vif
    pygame.draw.rect(screen, WHITE, longue_vue_button, 2)
    
    font_item = pygame.font.Font(None, 28)  # Police réduite pour que le texte rentre
    longue_vue_count = pouvoir_items.count("longue vue")
    longue_vue_name = f"Longue-vue x{longue_vue_count}" if longue_vue_count > 0 else "Longue-vue"
    longue_vue_text = font_item.render(longue_vue_name, True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if longue_vue_text.get_width() > button_width - 10:
        longue_vue_name_short = f"L.vue x{longue_vue_count}" if longue_vue_count > 0 else "Longue-vue"
        longue_vue_text = font_item.render(longue_vue_name_short, True, BLACK)
    longue_vue_text_rect = longue_vue_text.get_rect(center=(longue_vue_button.centerx, longue_vue_button.centery - 10))
    screen.blit(longue_vue_text, longue_vue_text_rect)
    
    font_price = pygame.font.Font(None, 20)  # Police réduite pour le prix
    longue_vue_price = max(0, 1000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    price_text = font_price.render(f"Prix: {longue_vue_price} pacoins", True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if price_text.get_width() > button_width - 10:
        price_text = font_price.render(f"{longue_vue_price} pacoins", True, BLACK)
    price_text_rect = price_text.get_rect(center=(longue_vue_button.centerx, longue_vue_button.centery + 10))
    screen.blit(price_text, price_text_rect)
    
    # Vérifier si déjà acheté
    if "longue vue" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(longue_vue_button.centerx, longue_vue_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Double longue-vue"
    double_longue_vue_y = item_y + item_spacing
    
    # Bouton "Double longue-vue" (aligné à droite)
    double_longue_vue_button = pygame.Rect(button_x, double_longue_vue_y, button_width, item_height)
    pygame.draw.rect(screen, BLUE, double_longue_vue_button)
    pygame.draw.rect(screen, WHITE, double_longue_vue_button, 2)
    
    double_longue_vue_count = pouvoir_items.count("double longue vue")
    double_longue_vue_name = f"Double longue-vue x{double_longue_vue_count}" if double_longue_vue_count > 0 else "Double longue-vue"
    double_longue_vue_text = font_item.render(double_longue_vue_name, True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if double_longue_vue_text.get_width() > button_width - 10:
        double_longue_vue_name_short = f"D.l.vue x{double_longue_vue_count}" if double_longue_vue_count > 0 else "Double l.vue"
        double_longue_vue_text = font_item.render(double_longue_vue_name_short, True, BLACK)
    double_longue_vue_text_rect = double_longue_vue_text.get_rect(center=(double_longue_vue_button.centerx, double_longue_vue_button.centery - 10))
    screen.blit(double_longue_vue_text, double_longue_vue_text_rect)
    
    double_longue_vue_price = max(0, 4000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    double_longue_vue_price_text = font_price.render(f"Prix: {double_longue_vue_price} pacoins", True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if double_longue_vue_price_text.get_width() > button_width - 10:
        double_longue_vue_price_text = font_price.render(f"{double_longue_vue_price} pacoins", True, BLACK)
    double_longue_vue_price_text_rect = double_longue_vue_price_text.get_rect(center=(double_longue_vue_button.centerx, double_longue_vue_button.centery + 10))
    screen.blit(double_longue_vue_price_text, double_longue_vue_price_text_rect)
    
    # Vérifier si déjà acheté
    if "double longue vue" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(double_longue_vue_button.centerx, double_longue_vue_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Puenteur"
    puenteur_y = double_longue_vue_y + item_spacing
    
    # Bouton "Puenteur" (aligné à droite)
    puenteur_button = pygame.Rect(button_x, puenteur_y, button_width, item_height)
    pygame.draw.rect(screen, (148, 0, 211), puenteur_button)  # Violet
    pygame.draw.rect(screen, WHITE, puenteur_button, 2)
    
    puenteur_count = pouvoir_items.count("puenteur")
    puenteur_name = f"Puenteur x{puenteur_count}" if puenteur_count > 0 else "Puenteur"
    puenteur_text = font_item.render(puenteur_name, True, BLACK)
    puenteur_text_rect = puenteur_text.get_rect(center=(puenteur_button.centerx, puenteur_button.centery - 10))
    screen.blit(puenteur_text, puenteur_text_rect)
    
    puenteur_price = max(0, 2000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    puenteur_price_text = font_price.render(f"Prix: {puenteur_price} pacoins", True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if puenteur_price_text.get_width() > button_width - 10:
        puenteur_price_text = font_price.render(f"{puenteur_price} pacoins", True, BLACK)
    puenteur_price_text_rect = puenteur_price_text.get_rect(center=(puenteur_button.centerx, puenteur_button.centery + 10))
    screen.blit(puenteur_price_text, puenteur_price_text_rect)
    
    # Vérifier si déjà acheté
    if "puenteur" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(puenteur_button.centerx, puenteur_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Bon goût"
    bon_gout_y = puenteur_y + item_spacing
    
    # Bouton "Bon goût" (aligné à droite)
    bon_gout_button = pygame.Rect(button_x, bon_gout_y, button_width, item_height)
    pygame.draw.rect(screen, (148, 0, 211), bon_gout_button)  # Violet
    pygame.draw.rect(screen, WHITE, bon_gout_button, 2)
    
    bon_gout_count = pouvoir_items.count("bon goût")
    bon_gout_name = f"Bon goût x{bon_gout_count}" if bon_gout_count > 0 else "Bon goût"
    bon_gout_text = font_item.render(bon_gout_name, True, BLACK)
    bon_gout_text_rect = bon_gout_text.get_rect(center=(bon_gout_button.centerx, bon_gout_button.centery - 10))
    screen.blit(bon_gout_text, bon_gout_text_rect)
    
    bon_gout_price = max(0, 3000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bon_gout_price_text = font_price.render(f"Prix: {bon_gout_price} pacoins", True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if bon_gout_price_text.get_width() > button_width - 10:
        bon_gout_price_text = font_price.render(f"{bon_gout_price} pacoins", True, BLACK)
    bon_gout_price_text_rect = bon_gout_price_text.get_rect(center=(bon_gout_button.centerx, bon_gout_button.centery + 10))
    screen.blit(bon_gout_price_text, bon_gout_price_text_rect)
    
    # Vérifier si déjà acheté
    if "bon goût" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(bon_gout_button.centerx, bon_gout_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Pas d'indigestion"
    pas_indigestion_y = bon_gout_y + item_spacing
    
    # Bouton "Pas d'indigestion" (aligné à droite)
    pas_indigestion_button = pygame.Rect(button_x, pas_indigestion_y, button_width, item_height)
    pygame.draw.rect(screen, (148, 0, 211), pas_indigestion_button)  # Violet
    pygame.draw.rect(screen, WHITE, pas_indigestion_button, 2)
    
    pas_indigestion_count = pouvoir_items.count("pas d'indigestion")
    pas_indigestion_name = f"Pas d'indigestion x{pas_indigestion_count}" if pas_indigestion_count > 0 else "Pas d'indigestion"
    pas_indigestion_text = font_item.render(pas_indigestion_name, True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if pas_indigestion_text.get_width() > button_width - 10:
        pas_indigestion_name_short = f"Pas indigestion x{pas_indigestion_count}" if pas_indigestion_count > 0 else "Pas indigestion"
        pas_indigestion_text = font_item.render(pas_indigestion_name_short, True, BLACK)
    pas_indigestion_text_rect = pas_indigestion_text.get_rect(center=(pas_indigestion_button.centerx, pas_indigestion_button.centery - 10))
    screen.blit(pas_indigestion_text, pas_indigestion_text_rect)
    
    pas_indigestion_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    pas_indigestion_price_text = font_price.render(f"Prix: {pas_indigestion_price} pacoins", True, BLACK)
    # Vérifier que le texte ne dépasse pas
    if pas_indigestion_price_text.get_width() > button_width - 10:
        pas_indigestion_price_text = font_price.render(f"{pas_indigestion_price} pacoins", True, BLACK)
    pas_indigestion_price_text_rect = pas_indigestion_price_text.get_rect(center=(pas_indigestion_button.centerx, pas_indigestion_button.centery + 10))
    screen.blit(pas_indigestion_price_text, pas_indigestion_price_text_rect)
    
    # Vérifier si déjà acheté
    if "pas d'indigestion" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(pas_indigestion_button.centerx, pas_indigestion_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    # Item "Skin bleu" (en haut à droite)
    skin_bleu_y = item_y  # Même niveau que "Longue vue"
    
    # Bouton "Skin bleu" (aligné à droite)
    skin_bleu_button = pygame.Rect(button_x_right, skin_bleu_y, button_width, item_height)
    pygame.draw.rect(screen, YELLOW, skin_bleu_button)  # Jaune
    pygame.draw.rect(screen, WHITE, skin_bleu_button, 2)
    
    skin_bleu_count = pouvoir_items.count("skin bleu")
    skin_bleu_name = f"Skin bleu x{skin_bleu_count}" if skin_bleu_count > 0 else "Skin bleu"
    skin_bleu_text = font_item.render(skin_bleu_name, True, BLACK)
    skin_bleu_text_rect = skin_bleu_text.get_rect(center=(skin_bleu_button.centerx, skin_bleu_button.centery - 10))
    screen.blit(skin_bleu_text, skin_bleu_text_rect)
    
    skin_bleu_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    skin_bleu_price_text = font_price.render(f"{skin_bleu_price} pacoins et 1000 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if skin_bleu_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        skin_bleu_price_text1 = font_price.render(f"{skin_bleu_price} pacoins", True, BLACK)
        skin_bleu_price_text2 = font_price.render("1000 couronnes", True, BLACK)
        skin_bleu_price_text_rect1 = skin_bleu_price_text1.get_rect(center=(skin_bleu_button.centerx, skin_bleu_button.centery + 5))
        skin_bleu_price_text_rect2 = skin_bleu_price_text2.get_rect(center=(skin_bleu_button.centerx, skin_bleu_button.centery + 15))
        screen.blit(skin_bleu_price_text1, skin_bleu_price_text_rect1)
        screen.blit(skin_bleu_price_text2, skin_bleu_price_text_rect2)
    else:
        skin_bleu_price_text_rect = skin_bleu_price_text.get_rect(center=(skin_bleu_button.centerx, skin_bleu_button.centery + 10))
        screen.blit(skin_bleu_price_text, skin_bleu_price_text_rect)
    
    # Vérifier si déjà acheté
    if "skin bleu" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(skin_bleu_button.centerx, skin_bleu_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Skin orange" (juste en dessous de "Skin bleu")
    skin_orange_y = skin_bleu_y + item_spacing
    
    # Bouton "Skin orange" (aligné à droite)
    skin_orange_button = pygame.Rect(button_x_right, skin_orange_y, button_width, item_height)
    pygame.draw.rect(screen, YELLOW, skin_orange_button)  # Jaune
    pygame.draw.rect(screen, WHITE, skin_orange_button, 2)
    
    skin_orange_count = pouvoir_items.count("skin orange")
    skin_orange_name = f"Skin orange x{skin_orange_count}" if skin_orange_count > 0 else "Skin orange"
    skin_orange_text = font_item.render(skin_orange_name, True, BLACK)
    skin_orange_text_rect = skin_orange_text.get_rect(center=(skin_orange_button.centerx, skin_orange_button.centery - 10))
    screen.blit(skin_orange_text, skin_orange_text_rect)
    
    skin_orange_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    skin_orange_price_text = font_price.render(f"{skin_orange_price} pacoins et 1000 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if skin_orange_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        skin_orange_price_text1 = font_price.render(f"{skin_orange_price} pacoins", True, BLACK)
        skin_orange_price_text2 = font_price.render("1000 couronnes", True, BLACK)
        skin_orange_price_text_rect1 = skin_orange_price_text1.get_rect(center=(skin_orange_button.centerx, skin_orange_button.centery + 5))
        skin_orange_price_text_rect2 = skin_orange_price_text2.get_rect(center=(skin_orange_button.centerx, skin_orange_button.centery + 15))
        screen.blit(skin_orange_price_text1, skin_orange_price_text_rect1)
        screen.blit(skin_orange_price_text2, skin_orange_price_text_rect2)
    else:
        skin_orange_price_text_rect = skin_orange_price_text.get_rect(center=(skin_orange_button.centerx, skin_orange_button.centery + 10))
        screen.blit(skin_orange_price_text, skin_orange_price_text_rect)
    
    # Vérifier si déjà acheté
    if "skin orange" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(skin_orange_button.centerx, skin_orange_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Glace" (en dessous de "Skin orange")
    glace_y = skin_orange_y + item_spacing
    
    # Bouton "Glace" (aligné à droite)
    glace_button = pygame.Rect(button_x_right, glace_y, button_width, item_height)
    pygame.draw.rect(screen, (148, 0, 211), glace_button)  # Violet
    pygame.draw.rect(screen, WHITE, glace_button, 2)
    
    glace_count = pouvoir_items.count("glace")
    glace_name = f"Glace x{glace_count}" if glace_count > 0 else "Glace"
    glace_text = font_item.render(glace_name, True, BLACK)
    glace_text_rect = glace_text.get_rect(center=(glace_button.centerx, glace_button.centery - 10))
    screen.blit(glace_text, glace_text_rect)
    
    glace_price = max(0, 3000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    glace_price_text = font_price.render(f"Prix: {glace_price} pacoins et 100 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if glace_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        glace_price_text1 = font_price.render(f"{glace_price} pacoins", True, BLACK)
        glace_price_text2 = font_price.render("100 couronnes", True, BLACK)
        glace_price_text_rect1 = glace_price_text1.get_rect(center=(glace_button.centerx, glace_button.centery + 5))
        glace_price_text_rect2 = glace_price_text2.get_rect(center=(glace_button.centerx, glace_button.centery + 15))
        screen.blit(glace_price_text1, glace_price_text_rect1)
        screen.blit(glace_price_text2, glace_price_text_rect2)
    else:
        glace_price_text_rect = glace_price_text.get_rect(center=(glace_button.centerx, glace_button.centery + 10))
        screen.blit(glace_price_text, glace_price_text_rect)
    
    # Vérifier si déjà acheté
    if "glace" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(glace_button.centerx, glace_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Skin rose" (en dessous de "Glace")
    skin_rose_y = glace_y + item_spacing
    
    # Bouton "Skin rose" (aligné à droite)
    skin_rose_button = pygame.Rect(button_x_right, skin_rose_y, button_width, item_height)
    pygame.draw.rect(screen, YELLOW, skin_rose_button)  # Jaune
    pygame.draw.rect(screen, WHITE, skin_rose_button, 2)
    
    skin_rose_count = pouvoir_items.count("skin rose")
    skin_rose_name = f"Skin rose x{skin_rose_count}" if skin_rose_count > 0 else "Skin rose"
    skin_rose_text = font_item.render(skin_rose_name, True, BLACK)
    skin_rose_text_rect = skin_rose_text.get_rect(center=(skin_rose_button.centerx, skin_rose_button.centery - 10))
    screen.blit(skin_rose_text, skin_rose_text_rect)
    
    skin_rose_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    skin_rose_price_text = font_price.render(f"{skin_rose_price} pacoins et 1000 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if skin_rose_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        skin_rose_price_text1 = font_price.render(f"{skin_rose_price} pacoins", True, BLACK)
        skin_rose_price_text2 = font_price.render("1000 couronnes", True, BLACK)
        skin_rose_price_text_rect1 = skin_rose_price_text1.get_rect(center=(skin_rose_button.centerx, skin_rose_button.centery + 5))
        skin_rose_price_text_rect2 = skin_rose_price_text2.get_rect(center=(skin_rose_button.centerx, skin_rose_button.centery + 15))
        screen.blit(skin_rose_price_text1, skin_rose_price_text_rect1)
        screen.blit(skin_rose_price_text2, skin_rose_price_text_rect2)
    else:
        skin_rose_price_text_rect = skin_rose_price_text.get_rect(center=(skin_rose_button.centerx, skin_rose_button.centery + 10))
        screen.blit(skin_rose_price_text, skin_rose_price_text_rect)
    
    # Vérifier si déjà acheté
    if "skin rose" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(skin_rose_button.centerx, skin_rose_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Skin rouge" (en dessous de "Skin rose")
    skin_rouge_y = skin_rose_y + item_spacing
    
    # Bouton "Skin rouge" (aligné à droite)
    skin_rouge_button = pygame.Rect(button_x_right, skin_rouge_y, button_width, item_height)
    pygame.draw.rect(screen, YELLOW, skin_rouge_button)  # Jaune
    pygame.draw.rect(screen, WHITE, skin_rouge_button, 2)
    
    skin_rouge_count = pouvoir_items.count("skin rouge")
    skin_rouge_name = f"Skin rouge x{skin_rouge_count}" if skin_rouge_count > 0 else "Skin rouge"
    skin_rouge_text = font_item.render(skin_rouge_name, True, BLACK)
    skin_rouge_text_rect = skin_rouge_text.get_rect(center=(skin_rouge_button.centerx, skin_rouge_button.centery - 10))
    screen.blit(skin_rouge_text, skin_rouge_text_rect)
    
    skin_rouge_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    skin_rouge_price_text = font_price.render(f"{skin_rouge_price} pacoins et 1000 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if skin_rouge_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        skin_rouge_price_text1 = font_price.render(f"{skin_rouge_price} pacoins", True, BLACK)
        skin_rouge_price_text2 = font_price.render("1000 couronnes", True, BLACK)
        skin_rouge_price_text_rect1 = skin_rouge_price_text1.get_rect(center=(skin_rouge_button.centerx, skin_rouge_button.centery + 5))
        skin_rouge_price_text_rect2 = skin_rouge_price_text2.get_rect(center=(skin_rouge_button.centerx, skin_rouge_button.centery + 15))
        screen.blit(skin_rouge_price_text1, skin_rouge_price_text_rect1)
        screen.blit(skin_rouge_price_text2, skin_rouge_price_text_rect2)
    else:
        skin_rouge_price_text_rect = skin_rouge_price_text.get_rect(center=(skin_rouge_button.centerx, skin_rouge_button.centery + 10))
        screen.blit(skin_rouge_price_text, skin_rouge_price_text_rect)
    
    # Vérifier si déjà acheté
    if "skin rouge" in pouvoir_items:
        font_owned = pygame.font.Font(None, 18)  # Police réduite
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        # Vérifier que le texte ne dépasse pas
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(skin_rouge_button.centerx, skin_rouge_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Détecter quel item est survolé pour afficher sa rareté
    mouse_pos = pygame.mouse.get_pos()
    hovered_item_type = None
    if longue_vue_button.collidepoint(mouse_pos):
        hovered_item_type = 'longue vue'
    elif double_longue_vue_button.collidepoint(mouse_pos):
        hovered_item_type = 'double longue vue'
    elif puenteur_button.collidepoint(mouse_pos):
        hovered_item_type = 'puenteur'
    elif bon_gout_button.collidepoint(mouse_pos):
        hovered_item_type = 'bon goût'
    elif pas_indigestion_button.collidepoint(mouse_pos):
        hovered_item_type = 'pas d\'indigestion'
    elif glace_button.collidepoint(mouse_pos):
        hovered_item_type = 'glace'
    elif skin_bleu_button.collidepoint(mouse_pos):
        hovered_item_type = 'skin bleu'
    elif skin_orange_button.collidepoint(mouse_pos):
        hovered_item_type = 'skin orange'
    elif skin_rose_button.collidepoint(mouse_pos):
        hovered_item_type = 'skin rose'
    elif skin_rouge_button.collidepoint(mouse_pos):
        hovered_item_type = 'skin rouge'
    if hovered_item_type:
        item_description = get_item_description(hovered_item_type, capacite_items)
    
    # Afficher la description de l'item si elle existe ou si on survole un objet
    if item_description or hovered_item_type:
        # Zone de description en bas de l'écran
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)
        
        # Afficher la rareté si on survole un objet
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
    
    draw_rarity_tooltip(screen, mouse_pos, hovered_item_type)
    return retour_button, longue_vue_button, double_longue_vue_button, puenteur_button, bon_gout_button, pas_indigestion_button, glace_button, skin_bleu_button, skin_orange_button, skin_rose_button, skin_rouge_button

def draw_shop_gadget(screen, jeton_poche=0, gadget_items=None, crown_poche=0, item_description=None, level=1, inventaire_items=None, bon_marche_ameliore=False, capacite_items=None):
    """Dessine l'écran des items de gadget"""
    if gadget_items is None:
        gadget_items = []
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
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("GADGET", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les pacoins et couronnes disponibles
    font_info = pygame.font.Font(None, 36)
    pacoin_text = font_info.render(f"OrbeCoins: {jeton_poche}", True, WHITE)
    screen.blit(pacoin_text, (WINDOW_WIDTH//2 - 100, 150))
    crown_text = font_info.render(f"Couronnes: {crown_poche}", True, WHITE)
    screen.blit(crown_text, (WINDOW_WIDTH//2 - 100, 180))
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    # Item "Explosion"
    item_y = 220
    item_height = 55
    item_spacing = 65
    button_width = 200
    button_x = 20
    button_x_right = WINDOW_WIDTH - button_width - 20
    
    # Polices pour les items et prix
    font_item = pygame.font.Font(None, 28)
    font_price = pygame.font.Font(None, 20)
    
    # Bouton "Explosion" (aligné à gauche)
    explosion_button = pygame.Rect(button_x, item_y, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), explosion_button)  # Violet
    pygame.draw.rect(screen, WHITE, explosion_button, 2)
    
    explosion_count = gadget_items.count("explosion")
    explosion_name = f"Explosion x{explosion_count}" if explosion_count > 0 else "Explosion"
    explosion_text = font_item.render(explosion_name, True, BLACK)
    explosion_text_rect = explosion_text.get_rect(center=(explosion_button.centerx, explosion_button.centery - 10))
    screen.blit(explosion_text, explosion_text_rect)
    
    explosion_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    explosion_price_text = font_price.render(f"Prix: {explosion_price} pacoins", True, BLACK)
    explosion_price_text_rect = explosion_price_text.get_rect(center=(explosion_button.centerx, explosion_button.centery + 10))
    screen.blit(explosion_price_text, explosion_price_text_rect)
    
    # Vérifier si déjà acheté
    if "explosion" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(explosion_button.centerx, explosion_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Bouton "Vision X" (aligné à gauche, en dessous de Explosion)
    vision_x_button = pygame.Rect(button_x, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), vision_x_button)  # Violet
    pygame.draw.rect(screen, WHITE, vision_x_button, 2)
    
    vision_x_count = gadget_items.count("vision x")
    vision_x_name = f"Vision X x{vision_x_count}" if vision_x_count > 0 else "Vision X"
    vision_x_text = font_item.render(vision_x_name, True, BLACK)
    vision_x_text_rect = vision_x_text.get_rect(center=(vision_x_button.centerx, vision_x_button.centery - 10))
    screen.blit(vision_x_text, vision_x_text_rect)
    
    vision_x_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    vision_x_price_text = font_price.render(f"Prix: {vision_x_price} pacoins", True, BLACK)
    vision_x_price_text_rect = vision_x_price_text.get_rect(center=(vision_x_button.centerx, vision_x_button.centery + 10))
    screen.blit(vision_x_price_text, vision_x_price_text_rect)
    
    # Vérifier si déjà acheté
    if "vision x" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(vision_x_button.centerx, vision_x_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Gestion du survol pour afficher la description
    mouse_pos = pygame.mouse.get_pos()
    hovered_item_type = None
    if explosion_button.collidepoint(mouse_pos):
        item_description = get_item_description("explosion")
        hovered_item_type = 'explosion'
    elif vision_x_button.collidepoint(mouse_pos):
        item_description = get_item_description("vision x")
        hovered_item_type = 'vision x'
    
    # Bouton "Feu" (aligné à droite, même niveau que Explosion)
    feu_button = pygame.Rect(button_x_right, item_y, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), feu_button)  # Violet
    pygame.draw.rect(screen, WHITE, feu_button, 2)
    
    feu_count = gadget_items.count("feu")
    feu_name = f"Feu x{feu_count}" if feu_count > 0 else "Feu"
    feu_text = font_item.render(feu_name, True, BLACK)
    feu_text_rect = feu_text.get_rect(center=(feu_button.centerx, feu_button.centery - 10))
    screen.blit(feu_text, feu_text_rect)
    
    feu_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    feu_price_text = font_price.render(f"Prix: {feu_price} pacoins", True, BLACK)
    feu_price_text_rect = feu_price_text.get_rect(center=(feu_button.centerx, feu_button.centery + 10))
    screen.blit(feu_price_text, feu_price_text_rect)
    
    # Vérifier si déjà acheté
    if "feu" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(feu_button.centerx, feu_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "feu"
    if feu_button.collidepoint(mouse_pos):
        item_description = get_item_description("feu")
        hovered_item_type = 'feu'
    
    # Bouton "Tir" (aligné à droite, en dessous de Feu)
    tir_button = pygame.Rect(button_x_right, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), tir_button)  # Vert
    pygame.draw.rect(screen, WHITE, tir_button, 2)
    
    tir_count = gadget_items.count("tir")
    tir_name = f"Tir x{tir_count}" if tir_count > 0 else "Tir"
    tir_text = font_item.render(tir_name, True, BLACK)
    tir_text_rect = tir_text.get_rect(center=(tir_button.centerx, tir_button.centery - 10))
    screen.blit(tir_text, tir_text_rect)
    
    tir_price = max(0, 1000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    tir_price_text = font_price.render(f"Prix: {tir_price} pacoins", True, BLACK)
    tir_price_text_rect = tir_price_text.get_rect(center=(tir_button.centerx, tir_button.centery + 10))
    screen.blit(tir_price_text, tir_price_text_rect)
    
    # Vérifier si déjà acheté
    if "tir" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(tir_button.centerx, tir_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "tir"
    if tir_button.collidepoint(mouse_pos):
        item_description = get_item_description("tir")
        hovered_item_type = 'tir'
    
    # Bouton "Mort" (aligné à droite, en dessous de Tir)
    mort_button = pygame.Rect(button_x_right, item_y + item_spacing * 2, button_width, item_height)
    pygame.draw.rect(screen, (255, 255, 0), mort_button)  # Jaune
    pygame.draw.rect(screen, WHITE, mort_button, 2)
    
    mort_count = gadget_items.count("mort")
    mort_name = f"Mort x{mort_count}" if mort_count > 0 else "Mort"
    mort_text = font_item.render(mort_name, True, BLACK)
    mort_text_rect = mort_text.get_rect(center=(mort_button.centerx, mort_button.centery - 10))
    screen.blit(mort_text, mort_text_rect)
    
    mort_price = max(0, 15000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    mort_price_text = font_price.render(f"Prix: {mort_price} pacoins", True, BLACK)
    mort_price_text_rect = mort_price_text.get_rect(center=(mort_button.centerx, mort_button.centery + 10))
    screen.blit(mort_price_text, mort_price_text_rect)
    
    # Vérifier si déjà acheté
    if "mort" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(mort_button.centerx, mort_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "mort"
    if mort_button.collidepoint(mouse_pos):
        item_description = get_item_description("mort")
        hovered_item_type = 'mort'
    
    # Bouton "Bombe Téléguidée" (aligné à gauche, en dessous de Vision X)
    bombe_button = pygame.Rect(button_x, item_y + item_spacing * 2, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), bombe_button)  # Vert
    pygame.draw.rect(screen, WHITE, bombe_button, 2)
    
    bombe_count = gadget_items.count("bombe téléguidée")
    bombe_name = f"Bombe Téléguidée x{bombe_count}" if bombe_count > 0 else "Bombe Téléguidée"
    bombe_text = font_item.render(bombe_name, True, BLACK)
    bombe_text_rect = bombe_text.get_rect(center=(bombe_button.centerx, bombe_button.centery - 10))
    screen.blit(bombe_text, bombe_text_rect)
    
    bombe_price = max(0, 20000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bombe_price_text = font_price.render(f"Prix: {bombe_price} pacoins", True, BLACK)
    bombe_price_text_rect = bombe_price_text.get_rect(center=(bombe_button.centerx, bombe_button.centery + 10))
    screen.blit(bombe_price_text, bombe_price_text_rect)
    
    # Vérifier si déjà acheté
    if "bombe téléguidée" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(bombe_button.centerx, bombe_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "bombe téléguidée"
    if bombe_button.collidepoint(mouse_pos):
        item_description = get_item_description("bombe téléguidée")
        hovered_item_type = 'bombe téléguidée'
    
    # Bouton "Piège" (aligné à droite, en dessous de Mort)
    piege_button = pygame.Rect(button_x_right, item_y + item_spacing * 3, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), piege_button)  # Vert
    pygame.draw.rect(screen, WHITE, piege_button, 2)
    
    piege_count = gadget_items.count("piège")
    piege_name = f"Piège x{piege_count}" if piege_count > 0 else "Piège"
    piege_text = font_item.render(piege_name, True, BLACK)
    piege_text_rect = piege_text.get_rect(center=(piege_button.centerx, piege_button.centery - 10))
    screen.blit(piege_text, piege_text_rect)
    
    piege_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    piege_price_text = font_price.render(f"Prix: {piege_price} pacoins", True, BLACK)
    piege_price_text_rect = piege_price_text.get_rect(center=(piege_button.centerx, piege_button.centery + 10))
    screen.blit(piege_price_text, piege_price_text_rect)
    
    # Vérifier si déjà acheté
    if "piège" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(piege_button.centerx, piege_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "piège"
    if piege_button.collidepoint(mouse_pos):
        item_description = get_item_description("piège")
        hovered_item_type = 'piège'
    
    # Bouton "TP" (aligné à gauche, en dessous de Bombe Téléguidée)
    tp_button = pygame.Rect(button_x, item_y + item_spacing * 3, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), tp_button)  # Violet
    pygame.draw.rect(screen, WHITE, tp_button, 2)
    
    tp_count = gadget_items.count("tp")
    tp_name = f"TP x{tp_count}" if tp_count > 0 else "TP"
    tp_text = font_item.render(tp_name, True, BLACK)
    tp_text_rect = tp_text.get_rect(center=(tp_button.centerx, tp_button.centery - 10))
    screen.blit(tp_text, tp_text_rect)
    
    tp_price = max(0, 3000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    tp_price_text = font_price.render(f"Prix: {tp_price} pacoins", True, BLACK)
    tp_price_text_rect = tp_price_text.get_rect(center=(tp_button.centerx, tp_button.centery + 10))
    screen.blit(tp_price_text, tp_price_text_rect)
    
    # Vérifier si déjà acheté
    if "tp" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(tp_button.centerx, tp_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "tp"
    if tp_button.collidepoint(mouse_pos):
        item_description = get_item_description("tp")
        hovered_item_type = 'tp'
    
    # Bouton "Portail" (aligné à droite, en dessous de Piège)
    portail_button = pygame.Rect(button_x_right, item_y + item_spacing * 4, button_width, item_height)
    pygame.draw.rect(screen, (0, 100, 200), portail_button)  # Bleu
    pygame.draw.rect(screen, WHITE, portail_button, 2)
    
    portail_count = gadget_items.count("portail")
    portail_name = f"Portail x{portail_count}" if portail_count > 0 else "Portail"
    portail_text = font_item.render(portail_name, True, BLACK)
    portail_text_rect = portail_text.get_rect(center=(portail_button.centerx, portail_button.centery - 10))
    screen.blit(portail_text, portail_text_rect)
    
    portail_price = max(0, 4000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    portail_price_text = font_price.render(f"Prix: {portail_price} pacoins", True, BLACK)
    portail_price_text_rect = portail_price_text.get_rect(center=(portail_button.centerx, portail_button.centery + 10))
    screen.blit(portail_price_text, portail_price_text_rect)
    
    # Vérifier si déjà acheté
    if "portail" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(portail_button.centerx, portail_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "portail"
    if portail_button.collidepoint(mouse_pos):
        item_description = get_item_description("portail")
        hovered_item_type = 'portail'
    
    # Bouton "Mur" (aligné à gauche, en dessous de Portail)
    mur_button = pygame.Rect(button_x, item_y + item_spacing * 4, button_width, item_height)
    pygame.draw.rect(screen, (0, 100, 200), mur_button)  # Bleu
    pygame.draw.rect(screen, WHITE, mur_button, 2)
    
    mur_count = gadget_items.count("mur")
    mur_name = f"Mur x{mur_count}" if mur_count > 0 else "Mur"
    mur_text = font_item.render(mur_name, True, BLACK)
    mur_text_rect = mur_text.get_rect(center=(mur_button.centerx, mur_button.centery - 10))
    screen.blit(mur_text, mur_text_rect)
    
    mur_price = max(0, 2500 - price_reduction)  # Prix réduit si "bon marché" est équipé
    mur_price_text = font_price.render(f"Prix: {mur_price} pacoins", True, BLACK)
    mur_price_text_rect = mur_price_text.get_rect(center=(mur_button.centerx, mur_button.centery + 10))
    screen.blit(mur_price_text, mur_price_text_rect)
    
    # Vérifier si déjà acheté
    if "mur" in gadget_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(mur_button.centerx, mur_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Mettre à jour la description pour "mur"
    if mur_button.collidepoint(mouse_pos):
        item_description = get_item_description("mur")
        hovered_item_type = 'mur'
    
    # Afficher la description de l'item si elle existe ou si on survole un objet
    if item_description or hovered_item_type:
        # Zone de description en bas de l'écran
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)
        
        # Afficher la rareté si on survole un objet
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
    
    draw_rarity_tooltip(screen, mouse_pos, hovered_item_type)
    return retour_button, explosion_button, vision_x_button, feu_button, tir_button, mort_button, bombe_button, piege_button, tp_button, portail_button, mur_button

def draw_shop_capacite(screen, jeton_poche=0, capacite_items=None, crown_poche=0, item_description=None, bon_marche_ameliore=False):
    """Dessine l'écran des items de capacité"""
    if capacite_items is None:
        capacite_items = []
    
    # Calculer la réduction de prix selon le niveau de "bon marché"
    bon_marche_level = capacite_items.count("bon marché")
    price_reduction = bon_marche_level * 5
    if bon_marche_ameliore and bon_marche_level > 0:
        price_reduction *= 2
    
    _draw_page_background(screen, "shop")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("CAPACITÉ", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les pacoins et couronnes disponibles
    font_info = pygame.font.Font(None, 36)
    pacoin_text = font_info.render(f"OrbeCoins: {jeton_poche}", True, WHITE)
    screen.blit(pacoin_text, (WINDOW_WIDTH//2 - 100, 150))
    crown_text = font_info.render(f"Couronnes: {crown_poche}", True, WHITE)
    screen.blit(crown_text, (WINDOW_WIDTH//2 - 100, 180))
    
    # Item "Bon marché"
    item_y = 220
    item_height = 55
    item_spacing = 65
    button_width = 200
    button_x = 20
    button_x_right = WINDOW_WIDTH - button_width - 20
    
    # Bouton "Bon marché" (aligné à gauche)
    bon_marche_button = pygame.Rect(button_x, item_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), bon_marche_button)  # Vert
    pygame.draw.rect(screen, WHITE, bon_marche_button, 2)
    
    font_item = pygame.font.Font(None, 28)
    bon_marche_count = capacite_items.count("bon marché")
    bon_marche_name = f"Bon marché x{bon_marche_count}" if bon_marche_count > 0 else "Bon marché"
    bon_marche_text = font_item.render(bon_marche_name, True, BLACK)
    bon_marche_text_rect = bon_marche_text.get_rect(center=(bon_marche_button.centerx, bon_marche_button.centery - 10))
    screen.blit(bon_marche_text, bon_marche_text_rect)
    
    font_price = pygame.font.Font(None, 20)
    bon_marche_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bon_marche_price_text = font_price.render(f"Prix: {bon_marche_price} pacoins", True, BLACK)
    bon_marche_price_text_rect = bon_marche_price_text.get_rect(center=(bon_marche_button.centerx, bon_marche_button.centery + 10))
    screen.blit(bon_marche_price_text, bon_marche_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    bon_marche_level = capacite_items.count("bon marché")
    if bon_marche_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {bon_marche_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{bon_marche_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(bon_marche_button.centerx, bon_marche_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if bon_marche_level >= CAPACITE_MAX_LEVEL.get("bon marché", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(bon_marche_button.centerx, bon_marche_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Gadget" (aligné à droite)
    gadget_button = pygame.Rect(button_x_right, item_y, button_width, item_height)
    pygame.draw.rect(screen, (255, 255, 0), gadget_button)  # Jaune
    pygame.draw.rect(screen, WHITE, gadget_button, 2)
    
    gadget_count = capacite_items.count("gadget")
    gadget_name = f"Gadget x{gadget_count}" if gadget_count > 0 else "Gadget"
    gadget_text = font_item.render(gadget_name, True, BLACK)
    gadget_text_rect = gadget_text.get_rect(center=(gadget_button.centerx, gadget_button.centery - 10))
    screen.blit(gadget_text, gadget_text_rect)
    
    gadget_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    gadget_price_text = font_price.render(f"{gadget_price} pacoins et 1000 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if gadget_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        gadget_price_text1 = font_price.render(f"{gadget_price} pacoins", True, BLACK)
        gadget_price_text2 = font_price.render("1000 couronnes", True, BLACK)
        gadget_price_text_rect1 = gadget_price_text1.get_rect(center=(gadget_button.centerx, gadget_button.centery + 5))
        gadget_price_text_rect2 = gadget_price_text2.get_rect(center=(gadget_button.centerx, gadget_button.centery + 15))
        screen.blit(gadget_price_text1, gadget_price_text_rect1)
        screen.blit(gadget_price_text2, gadget_price_text_rect2)
    else:
        gadget_price_text_rect = gadget_price_text.get_rect(center=(gadget_button.centerx, gadget_button.centery + 10))
        screen.blit(gadget_price_text, gadget_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    gadget_level = capacite_items.count("gadget")
    if gadget_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {gadget_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{gadget_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(gadget_button.centerx, gadget_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if gadget_level >= CAPACITE_MAX_LEVEL.get("gadget", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(gadget_button.centerx, gadget_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Piquant" (aligné à droite, en dessous de "Gadget")
    piquant_button = pygame.Rect(button_x_right, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), piquant_button)  # Vert
    pygame.draw.rect(screen, WHITE, piquant_button, 2)
    
    piquant_count = capacite_items.count("piquant")
    piquant_name = f"Piquant x{piquant_count}" if piquant_count > 0 else "Piquant"
    piquant_text = font_item.render(piquant_name, True, BLACK)
    piquant_text_rect = piquant_text.get_rect(center=(piquant_button.centerx, piquant_button.centery - 10))
    screen.blit(piquant_text, piquant_text_rect)
    
    piquant_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    piquant_price_text = font_price.render(f"Prix: {piquant_price} pacoins", True, BLACK)
    piquant_price_text_rect = piquant_price_text.get_rect(center=(piquant_button.centerx, piquant_button.centery + 10))
    screen.blit(piquant_price_text, piquant_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    piquant_level = capacite_items.count("piquant")
    if piquant_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {piquant_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{piquant_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(piquant_button.centerx, piquant_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if piquant_level >= CAPACITE_MAX_LEVEL.get("piquant", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(piquant_button.centerx, piquant_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Orbe+" (aligné à gauche, en dessous de "Bon marché")
    pacgum_button = pygame.Rect(button_x, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), pacgum_button)  # Violet
    pygame.draw.rect(screen, WHITE, pacgum_button, 2)
    
    pacgum_count = capacite_items.count("pacgum")
    pacgum_name = f"Orbe+ x{pacgum_count}" if pacgum_count > 0 else "Orbe+"
    pacgum_text = font_item.render(pacgum_name, True, BLACK)
    pacgum_text_rect = pacgum_text.get_rect(center=(pacgum_button.centerx, pacgum_button.centery - 10))
    screen.blit(pacgum_text, pacgum_text_rect)
    
    pacgum_price_text = font_price.render("Prix: 4000 pacoins", True, BLACK)
    pacgum_price_text_rect = pacgum_price_text.get_rect(center=(pacgum_button.centerx, pacgum_button.centery + 10))
    screen.blit(pacgum_price_text, pacgum_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    pacgum_level = capacite_items.count("pacgum")
    if pacgum_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {pacgum_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{pacgum_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(pacgum_button.centerx, pacgum_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if pacgum_level >= CAPACITE_MAX_LEVEL.get("pacgum", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(pacgum_button.centerx, pacgum_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Bombe" (aligné à gauche, en dessous de "Orbe+")
    bonbe_button = pygame.Rect(button_x, item_y + item_spacing * 2, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), bonbe_button)  # Vert
    pygame.draw.rect(screen, WHITE, bonbe_button, 2)
    
    bonbe_count = capacite_items.count("bonbe")
    bonbe_name = f"Bombe x{bonbe_count}" if bonbe_count > 0 else "Bombe"
    bonbe_text = font_item.render(bonbe_name, True, BLACK)
    bonbe_text_rect = bonbe_text.get_rect(center=(bonbe_button.centerx, bonbe_button.centery - 10))
    screen.blit(bonbe_text, bonbe_text_rect)
    
    bonbe_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bonbe_price_text = font_price.render(f"Prix: {bonbe_price} pacoins", True, BLACK)
    bonbe_price_text_rect = bonbe_price_text.get_rect(center=(bonbe_button.centerx, bonbe_button.centery + 10))
    screen.blit(bonbe_price_text, bonbe_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    bonbe_level = capacite_items.count("bonbe")
    if bonbe_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {bonbe_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{bonbe_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(bonbe_button.centerx, bonbe_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 3 est atteinte
    if bonbe_level >= CAPACITE_MAX_LEVEL.get("bonbe", 3):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(bonbe_button.centerx, bonbe_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Indigestion" (aligné à droite, en dessous de "Piquant")
    indigestion_button = pygame.Rect(button_x_right, item_y + item_spacing * 2, button_width, item_height)
    pygame.draw.rect(screen, (0, 0, 255), indigestion_button)  # Bleu
    pygame.draw.rect(screen, WHITE, indigestion_button, 2)
    
    indigestion_count = capacite_items.count("indigestion")
    indigestion_name = f"Indigestion x{indigestion_count}" if indigestion_count > 0 else "Indigestion"
    indigestion_text = font_item.render(indigestion_name, True, BLACK)
    indigestion_text_rect = indigestion_text.get_rect(center=(indigestion_button.centerx, indigestion_button.centery - 10))
    screen.blit(indigestion_text, indigestion_text_rect)
    
    indigestion_price = max(0, 3500 - price_reduction)  # Prix réduit si "bon marché" est équipé
    indigestion_price_text = font_price.render(f"Prix: {indigestion_price} pacoins", True, BLACK)
    indigestion_price_text_rect = indigestion_price_text.get_rect(center=(indigestion_button.centerx, indigestion_button.centery + 10))
    screen.blit(indigestion_price_text, indigestion_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    indigestion_level = capacite_items.count("indigestion")
    if indigestion_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {indigestion_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{indigestion_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(indigestion_button.centerx, indigestion_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if indigestion_level >= CAPACITE_MAX_LEVEL.get("indigestion", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(indigestion_button.centerx, indigestion_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Bonne vue" (aligné à droite, en dessous de "Indigestion")
    bon_vue_button = pygame.Rect(button_x_right, item_y + item_spacing * 3, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), bon_vue_button)  # Vert
    pygame.draw.rect(screen, WHITE, bon_vue_button, 2)
    
    bon_vue_count = capacite_items.count("bonne vue")
    bon_vue_name = f"Bonne vue x{bon_vue_count}" if bon_vue_count > 0 else "Bonne vue"
    bon_vue_text = font_item.render(bon_vue_name, True, BLACK)
    bon_vue_text_rect = bon_vue_text.get_rect(center=(bon_vue_button.centerx, bon_vue_button.centery - 10))
    screen.blit(bon_vue_text, bon_vue_text_rect)
    
    bon_vue_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bon_vue_price_text = font_price.render(f"Prix: {bon_vue_price} pacoins", True, BLACK)
    bon_vue_price_text_rect = bon_vue_price_text.get_rect(center=(bon_vue_button.centerx, bon_vue_button.centery + 10))
    screen.blit(bon_vue_price_text, bon_vue_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    bon_vue_level = capacite_items.count("bonne vue")
    if bon_vue_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {bon_vue_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{bon_vue_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(bon_vue_button.centerx, bon_vue_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if bon_vue_level >= CAPACITE_MAX_LEVEL.get("bonne vue", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(bon_vue_button.centerx, bon_vue_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Gel" (aligné à gauche, en dessous de "Bombe")
    gel_button = pygame.Rect(button_x, item_y + item_spacing * 3, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), gel_button)  # Vert
    pygame.draw.rect(screen, WHITE, gel_button, 2)
    
    gel_count = capacite_items.count("gel")
    gel_name = f"Gel x{gel_count}" if gel_count > 0 else "Gel"
    gel_text = font_item.render(gel_name, True, BLACK)
    gel_text_rect = gel_text.get_rect(center=(gel_button.centerx, gel_button.centery - 10))
    screen.blit(gel_text, gel_text_rect)
    
    gel_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    gel_price_text = font_price.render(f"Prix: {gel_price} pacoins", True, BLACK)
    gel_price_text_rect = gel_price_text.get_rect(center=(gel_button.centerx, gel_button.centery + 10))
    screen.blit(gel_price_text, gel_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    gel_level = capacite_items.count("gel")
    if gel_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {gel_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{gel_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(gel_button.centerx, gel_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if gel_level >= CAPACITE_MAX_LEVEL.get("gel", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(gel_button.centerx, gel_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Lunette" (aligné à gauche, en dessous de "Gel")
    lunette_button = pygame.Rect(button_x, item_y + item_spacing * 4, button_width, item_height)
    pygame.draw.rect(screen, (255, 255, 0), lunette_button)  # Jaune
    pygame.draw.rect(screen, WHITE, lunette_button, 2)
    
    lunette_count = capacite_items.count("lunette")
    lunette_name = f"Lunette x{lunette_count}" if lunette_count > 0 else "Lunette"
    lunette_text = font_item.render(lunette_name, True, BLACK)
    lunette_text_rect = lunette_text.get_rect(center=(lunette_button.centerx, lunette_button.centery - 10))
    screen.blit(lunette_text, lunette_text_rect)
    
    lunette_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
    lunette_price_text = font_price.render(f"{lunette_price} pacoins et 10000 couronnes", True, BLACK)



    
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if lunette_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        lunette_price_text1 = font_price.render(f"{lunette_price} pacoins", True, BLACK)
        lunette_price_text2 = font_price.render("10000 couronnes", True, BLACK)
        lunette_price_text_rect1 = lunette_price_text1.get_rect(center=(lunette_button.centerx, lunette_button.centery + 5))
        lunette_price_text_rect2 = lunette_price_text2.get_rect(center=(lunette_button.centerx, lunette_button.centery + 15))
        screen.blit(lunette_price_text1, lunette_price_text_rect1)
        screen.blit(lunette_price_text2, lunette_price_text_rect2)
    else:
        lunette_price_text_rect = lunette_price_text.get_rect(center=(lunette_button.centerx, lunette_button.centery + 10))
        screen.blit(lunette_price_text, lunette_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    lunette_level = capacite_items.count("lunette")
    if lunette_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {lunette_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{lunette_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(lunette_button.centerx, lunette_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 2 est atteinte
    if lunette_level >= CAPACITE_MAX_LEVEL.get("lunette", 2):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(lunette_button.centerx, lunette_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton "Invincibilité" (aligné à droite, en dessous de "Bonne vue")
    invincibilite_button = pygame.Rect(button_x_right, item_y + item_spacing * 4, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), invincibilite_button)  # Violet
    pygame.draw.rect(screen, WHITE, invincibilite_button, 2)
    
    invincibilite_count = capacite_items.count("invincibilité")
    invincibilite_name = f"Invincibilité x{invincibilite_count}" if invincibilite_count > 0 else "Invincibilité"
    invincibilite_text = font_item.render(invincibilite_name, True, BLACK)
    invincibilite_text_rect = invincibilite_text.get_rect(center=(invincibilite_button.centerx, invincibilite_button.centery - 10))
    screen.blit(invincibilite_text, invincibilite_text_rect)
    
    invincibilite_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    invincibilite_price_text = font_price.render(f"Prix: {invincibilite_price} pacoins", True, BLACK)
    invincibilite_price_text_rect = invincibilite_price_text.get_rect(center=(invincibilite_button.centerx, invincibilite_button.centery + 10))
    screen.blit(invincibilite_price_text, invincibilite_price_text_rect)
    
    # Afficher le niveau si déjà acheté
    invincibilite_level = capacite_items.count("invincibilité")
    if invincibilite_level > 0:
        font_owned = pygame.font.Font(None, 18)
        level_text = font_owned.render(f"Niveau {invincibilite_level}", True, BLACK)
        if level_text.get_width() > button_width - 10:
            level_text = font_owned.render(f"Nv.{invincibilite_level}", True, BLACK)
        level_text_rect = level_text.get_rect(center=(invincibilite_button.centerx, invincibilite_button.centery + 22))
        screen.blit(level_text, level_text_rect)
    
    # Afficher "(Maximum atteint)" si la limite de 10 est atteinte
    if invincibilite_level >= CAPACITE_MAX_LEVEL.get("invincibilité", 10):
        font_max = pygame.font.Font(None, 16)
        max_text = font_max.render("(Maximum atteint)", True, BLACK)
        max_text_rect = max_text.get_rect(center=(invincibilite_button.centerx, invincibilite_button.centery + 40))
        screen.blit(max_text, max_text_rect)
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    # Détecter quel item est survolé pour afficher sa rareté / description
    mouse_pos = pygame.mouse.get_pos()
    hovered_item_type = None
    if bon_marche_button.collidepoint(mouse_pos):
        hovered_item_type = 'bon marché'
    elif gadget_button.collidepoint(mouse_pos):
        hovered_item_type = 'gadget'
    elif piquant_button.collidepoint(mouse_pos):
        hovered_item_type = 'piquant'
    elif pacgum_button.collidepoint(mouse_pos):
        hovered_item_type = 'pacgum'
    elif bonbe_button.collidepoint(mouse_pos):
        hovered_item_type = 'bonbe'
    elif indigestion_button.collidepoint(mouse_pos):
        hovered_item_type = 'indigestion'
    elif bon_vue_button.collidepoint(mouse_pos):
        hovered_item_type = 'bonne vue'
    elif gel_button.collidepoint(mouse_pos):
        hovered_item_type = 'gel'
    elif lunette_button.collidepoint(mouse_pos):
        hovered_item_type = 'lunette'
    elif invincibilite_button.collidepoint(mouse_pos):
        hovered_item_type = 'invincibilité'
    if hovered_item_type:
        item_description = get_item_description(hovered_item_type, capacite_items)

    ameliorer_button = None
    # Un seul panneau description (évite que le survol écrase le bouton Améliorer)
    if item_description or hovered_item_type:
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)

        y_cursor = desc_y + 10
        if hovered_item_type:
            rarity_name, rarity_color = get_item_rarity(hovered_item_type)
            font_rarity = pygame.font.Font(None, 28)
            rarity_text = font_rarity.render(f"Rareté: {rarity_name}", True, rarity_color)
            screen.blit(rarity_text, (20, y_cursor))
            y_cursor += 28

        if item_description:
            font_desc = pygame.font.Font(None, 24)
            words = item_description.split(' ')
            lines = []
            current_line = ""
            for word in words:
                test_line = current_line + word + " " if current_line else word + " "
                if font_desc.size(test_line)[0] > WINDOW_WIDTH - 40:
                    if current_line:
                        lines.append(current_line)
                    current_line = word + " "
                else:
                    current_line = test_line
            if current_line:
                lines.append(current_line)
            max_lines = min(len(lines), 2 if hovered_item_type else 3)
            for i in range(max_lines):
                screen.blit(font_desc.render(lines[i], True, WHITE), (20, y_cursor + i * 22))
            y_cursor += max_lines * 22

        show_bon_marche = (
            ("bon marché" in (capacite_items or []))
            and (
                hovered_item_type == "bon marché"
                or (item_description and "Bon marché" in item_description)
            )
        )
        if show_bon_marche:
            font_desc = pygame.font.Font(None, 24)
            bon_marche_level = capacite_items.count("bon marché")
            niveau_text = font_desc.render(f"Niveau {bon_marche_level}", True, WHITE)
            screen.blit(niveau_text, (20, y_cursor))
            if not bon_marche_ameliore:
                ameliorer_button = pygame.Rect(
                    20 + niveau_text.get_width() + 10, y_cursor, 120, 22
                )
                pygame.draw.rect(screen, (0, 200, 0), ameliorer_button)
                pygame.draw.rect(screen, WHITE, ameliorer_button, 1)
                font_ameliorer = pygame.font.Font(None, 16)
                ameliorer_text = font_ameliorer.render("Améliorer (-1)", True, BLACK)
                if ameliorer_text.get_width() > ameliorer_button.width - 4:
                    ameliorer_text = font_ameliorer.render("Améliorer", True, BLACK)
                screen.blit(ameliorer_text, ameliorer_text.get_rect(center=ameliorer_button.center))

    draw_rarity_tooltip(screen, mouse_pos, hovered_item_type)
    return retour_button, bon_marche_button, gadget_button, piquant_button, pacgum_button, bonbe_button, indigestion_button, bon_vue_button, gel_button, lunette_button, invincibilite_button, ameliorer_button

def draw_shop_objet(screen, jeton_poche=0, objet_items=None, crown_poche=0, item_description=None, level=1, inventaire_items=None, bon_marche_ameliore=False, capacite_items=None):
    """Dessine l'écran des items d'objet"""
    if objet_items is None:
        objet_items = []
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
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("OBJET", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Afficher les pacoins et couronnes disponibles
    font_info = pygame.font.Font(None, 36)
    pacoin_text = font_info.render(f"OrbeCoins: {jeton_poche}", True, WHITE)
    screen.blit(pacoin_text, (WINDOW_WIDTH//2 - 100, 150))
    crown_text = font_info.render(f"Couronnes: {crown_poche}", True, WHITE)
    screen.blit(crown_text, (WINDOW_WIDTH//2 - 100, 180))
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    # Afficher la description de l'item si elle existe
    if item_description:
        # Zone de description en bas de l'écran
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)
        
        # Afficher le texte de description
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
        
        # Afficher les lignes (limiter à 4 lignes maximum)
        max_lines = min(len(lines), 4)
        for i in range(max_lines):
            desc_text = font_desc.render(lines[i], True, WHITE)
            screen.blit(desc_text, (20, desc_y + 10 + i * 25))
    
    # Item "Pièce mythique"
    item_y = 220
    item_height = 55
    item_spacing = 65
    button_width = 200
    button_x = 20
    button_x_right = WINDOW_WIDTH - button_width - 20
    
    # Bouton "Pièce mythique" (aligné à gauche)
    piece_mythique_button = pygame.Rect(button_x, item_y, button_width, item_height)
    pygame.draw.rect(screen, (255, 255, 0), piece_mythique_button)  # Jaune
    pygame.draw.rect(screen, WHITE, piece_mythique_button, 2)
    
    font_item = pygame.font.Font(None, 28)
    piece_mythique_count = objet_items.count("pièce mythique")
    piece_mythique_name = f"Pièce mythique x{piece_mythique_count}" if piece_mythique_count > 0 else "Pièce mythique"
    piece_mythique_text = font_item.render(piece_mythique_name, True, BLACK)
    piece_mythique_text_rect = piece_mythique_text.get_rect(center=(piece_mythique_button.centerx, piece_mythique_button.centery - 10))
    screen.blit(piece_mythique_text, piece_mythique_text_rect)
    
    font_price = pygame.font.Font(None, 20)
    piece_mythique_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    piece_mythique_price_text = font_price.render(f"Prix: {piece_mythique_price} pacoins et 50 couronnes", True, BLACK)
    # Vérifier que le texte ne dépasse pas et le diviser en deux lignes si nécessaire
    if piece_mythique_price_text.get_width() > button_width - 10:
        # Diviser en deux lignes
        piece_mythique_price_text1 = font_price.render(f"{piece_mythique_price} pacoins", True, BLACK)
        piece_mythique_price_text2 = font_price.render("50 couronnes", True, BLACK)
        piece_mythique_price_text_rect1 = piece_mythique_price_text1.get_rect(center=(piece_mythique_button.centerx, piece_mythique_button.centery + 5))
        piece_mythique_price_text_rect2 = piece_mythique_price_text2.get_rect(center=(piece_mythique_button.centerx, piece_mythique_button.centery + 15))
        screen.blit(piece_mythique_price_text1, piece_mythique_price_text_rect1)
        screen.blit(piece_mythique_price_text2, piece_mythique_price_text_rect2)
    else:
        piece_mythique_price_text_rect = piece_mythique_price_text.get_rect(center=(piece_mythique_button.centerx, piece_mythique_button.centery + 10))
        screen.blit(piece_mythique_price_text, piece_mythique_price_text_rect)
    
    # Vérifier si déjà acheté
    if "pièce mythique" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(piece_mythique_button.centerx, piece_mythique_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Bouton "Grosse armure" (aligné à droite)
    grosse_armure_button = pygame.Rect(button_x_right, item_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 0, 255), grosse_armure_button)  # Bleu
    pygame.draw.rect(screen, WHITE, grosse_armure_button, 2)
    
    grosse_armure_name = "Grosse armure"
    grosse_armure_text = font_item.render(grosse_armure_name, True, BLACK)
    grosse_armure_text_rect = grosse_armure_text.get_rect(center=(grosse_armure_button.centerx, grosse_armure_button.centery - 10))
    screen.blit(grosse_armure_text, grosse_armure_text_rect)
    
    grosse_armure_price = max(0, 500 - price_reduction)  # Prix réduit si "bon marché" est équipé
    grosse_armure_price_text = font_price.render(f"Prix: {grosse_armure_price} pacoins", True, BLACK)
    grosse_armure_price_text_rect = grosse_armure_price_text.get_rect(center=(grosse_armure_button.centerx, grosse_armure_button.centery + 10))
    screen.blit(grosse_armure_price_text, grosse_armure_price_text_rect)
    
    # Vérifier si déjà acheté
    if "grosse armure" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(grosse_armure_button.centerx, grosse_armure_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Bouton "Armure de fer" (aligné à droite, en dessous de "Grosse armure")
    armure_fer_button = pygame.Rect(button_x_right, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (0, 0, 255), armure_fer_button)  # Bleu
    pygame.draw.rect(screen, WHITE, armure_fer_button, 2)
    
    armure_fer_name = "Armure de fer"
    armure_fer_text = font_item.render(armure_fer_name, True, BLACK)
    armure_fer_text_rect = armure_fer_text.get_rect(center=(armure_fer_button.centerx, armure_fer_button.centery - 10))
    screen.blit(armure_fer_text, armure_fer_text_rect)
    
    armure_fer_price = max(0, 500 - price_reduction)  # Prix réduit si "bon marché" est équipé
    armure_fer_price_text = font_price.render(f"Prix: {armure_fer_price} pacoins", True, BLACK)
    armure_fer_price_text_rect = armure_fer_price_text.get_rect(center=(armure_fer_button.centerx, armure_fer_button.centery + 10))
    screen.blit(armure_fer_price_text, armure_fer_price_text_rect)
    
    # Vérifier si déjà acheté
    if "armure de fer" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(armure_fer_button.centerx, armure_fer_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Bouton "Flamme" (aligné à gauche, en dessous de "Pièce mythique")
    flamme_button = pygame.Rect(button_x, item_y + item_spacing, button_width, item_height)
    pygame.draw.rect(screen, (0, 0, 255), flamme_button)  # Bleu
    pygame.draw.rect(screen, WHITE, flamme_button, 2)
    
    flamme_name = "Flamme"
    flamme_text = font_item.render(flamme_name, True, BLACK)
    flamme_text_rect = flamme_text.get_rect(center=(flamme_button.centerx, flamme_button.centery - 10))
    screen.blit(flamme_text, flamme_text_rect)
    
    flamme_price = max(0, 2000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    flamme_price_text = font_price.render(f"Prix: {flamme_price} pacoins", True, BLACK)
    flamme_price_text_rect = flamme_price_text.get_rect(center=(flamme_button.centerx, flamme_button.centery + 10))
    screen.blit(flamme_price_text, flamme_price_text_rect)
    
    # Vérifier si déjà acheté
    if "flamme" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(flamme_button.centerx, flamme_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Givre" (aligné à droite, en dessous de "Armure de fer")
    givre_y = armure_fer_button.y + item_spacing
    
    # Bouton "Givre" (aligné à droite)
    givre_button = pygame.Rect(button_x_right, givre_y, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), givre_button)  # Violet
    pygame.draw.rect(screen, WHITE, givre_button, 2)
    
    givre_name = "Givre"
    givre_text = font_item.render(givre_name, True, BLACK)
    givre_text_rect = givre_text.get_rect(center=(givre_button.centerx, givre_button.centery - 10))
    screen.blit(givre_text, givre_text_rect)
    
    givre_price = max(0, 3000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    givre_price_text = font_price.render(f"Prix: {givre_price} pacoins", True, BLACK)
    givre_price_text_rect = givre_price_text.get_rect(center=(givre_button.centerx, givre_button.centery + 10))
    screen.blit(givre_price_text, givre_price_text_rect)
    
    # Vérifier si déjà acheté
    if "givre" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(givre_button.centerx, givre_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Infrarouge" (aligné à gauche, en dessous de "Flamme")
    infra_rouge_y = flamme_button.y + item_spacing
    
    # Bouton "Infrarouge" (aligné à gauche)
    infra_rouge_button = pygame.Rect(button_x, infra_rouge_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), infra_rouge_button)  # Vert
    pygame.draw.rect(screen, WHITE, infra_rouge_button, 2)
    
    infra_rouge_name = "Infrarouge"
    infra_rouge_text = font_item.render(infra_rouge_name, True, BLACK)
    infra_rouge_text_rect = infra_rouge_text.get_rect(center=(infra_rouge_button.centerx, infra_rouge_button.centery - 10))
    screen.blit(infra_rouge_text, infra_rouge_text_rect)
    
    infra_rouge_price = max(0, 4000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    infra_rouge_price_text = font_price.render(f"Prix: {infra_rouge_price} pacoins", True, BLACK)
    infra_rouge_price_text_rect = infra_rouge_price_text.get_rect(center=(infra_rouge_button.centerx, infra_rouge_button.centery + 10))
    screen.blit(infra_rouge_price_text, infra_rouge_price_text_rect)
    
    # Vérifier si déjà acheté
    if "infra rouge" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(infra_rouge_button.centerx, infra_rouge_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Coffre-fort" (aligné à gauche, en dessous de "Infrarouge")
    coffre_fort_y = infra_rouge_button.y + item_spacing
    
    # Bouton "Coffre-fort" (aligné à gauche)
    coffre_fort_button = pygame.Rect(button_x, coffre_fort_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), coffre_fort_button)  # Vert
    pygame.draw.rect(screen, WHITE, coffre_fort_button, 2)
    
    coffre_fort_name = "Coffre-fort"
    coffre_fort_text = font_item.render(coffre_fort_name, True, BLACK)
    coffre_fort_text_rect = coffre_fort_text.get_rect(center=(coffre_fort_button.centerx, coffre_fort_button.centery - 10))
    screen.blit(coffre_fort_text, coffre_fort_text_rect)
    
    coffre_fort_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    coffre_fort_price_text = font_price.render(f"Prix: {coffre_fort_price} pacoins", True, BLACK)
    coffre_fort_price_text_rect = coffre_fort_price_text.get_rect(center=(coffre_fort_button.centerx, coffre_fort_button.centery + 10))
    screen.blit(coffre_fort_price_text, coffre_fort_price_text_rect)
    
    # Vérifier si déjà acheté
    if "coffre fort" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(coffre_fort_button.centerx, coffre_fort_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Brique" (aligné à droite, même niveau que "Coffre-fort")
    bric_y = coffre_fort_button.y
    
    # Bouton "Brique" (aligné à droite)
    bric_button = pygame.Rect(button_x_right, bric_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 0, 255), bric_button)  # Bleu
    pygame.draw.rect(screen, WHITE, bric_button, 2)
    
    bric_name = "Brique"
    bric_text = font_item.render(bric_name, True, BLACK)
    bric_text_rect = bric_text.get_rect(center=(bric_button.centerx, bric_button.centery - 10))
    screen.blit(bric_text, bric_text_rect)
    
    bric_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    bric_price_text = font_price.render(f"Prix: {bric_price} pacoins", True, BLACK)
    bric_price_text_rect = bric_price_text.get_rect(center=(bric_button.centerx, bric_button.centery + 10))
    screen.blit(bric_price_text, bric_price_text_rect)
    
    # Vérifier si déjà acheté
    if "bric" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(bric_button.centerx, bric_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Coffre au trésor" (aligné à gauche, en dessous de "Brique")
    coffre_tresor_y = bric_button.y + item_spacing
    
    # Bouton "Coffre au trésor" (aligné à gauche)
    coffre_tresor_button = pygame.Rect(button_x, coffre_tresor_y, button_width, item_height)
    pygame.draw.rect(screen, (0, 255, 0), coffre_tresor_button)  # Vert
    pygame.draw.rect(screen, WHITE, coffre_tresor_button, 2)
    
    coffre_tresor_name = "Coffre au trésor"
    coffre_tresor_text = font_item.render(coffre_tresor_name, True, BLACK)
    coffre_tresor_text_rect = coffre_tresor_text.get_rect(center=(coffre_tresor_button.centerx, coffre_tresor_button.centery - 10))
    screen.blit(coffre_tresor_text, coffre_tresor_text_rect)
    
    coffre_tresor_price = max(0, 15000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    coffre_tresor_price_text = font_price.render(f"Prix: {coffre_tresor_price} pacoins", True, BLACK)
    coffre_tresor_price_text_rect = coffre_tresor_price_text.get_rect(center=(coffre_tresor_button.centerx, coffre_tresor_button.centery + 10))
    screen.blit(coffre_tresor_price_text, coffre_tresor_price_text_rect)
    
    # Vérifier si déjà acheté
    if "coffre au trésor" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(coffre_tresor_button.centerx, coffre_tresor_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Item "Double gadget" (aligné à droite, même niveau que "Coffre au trésor")
    double_gadget_y = coffre_tresor_button.y
    
    # Bouton "Double gadget" (aligné à droite)
    double_gadget_button = pygame.Rect(button_x_right, double_gadget_y, button_width, item_height)
    pygame.draw.rect(screen, (128, 0, 128), double_gadget_button)  # Violet
    pygame.draw.rect(screen, WHITE, double_gadget_button, 2)
    
    double_gadget_name = "Double gadget"
    double_gadget_text = font_item.render(double_gadget_name, True, BLACK)
    double_gadget_text_rect = double_gadget_text.get_rect(center=(double_gadget_button.centerx, double_gadget_button.centery - 10))
    screen.blit(double_gadget_text, double_gadget_text_rect)
    
    double_gadget_price = max(0, 8000 - price_reduction)  # Prix réduit si "bon marché" est équipé
    double_gadget_price_text = font_price.render(f"Prix: {double_gadget_price} pacoins", True, BLACK)
    double_gadget_price_text_rect = double_gadget_price_text.get_rect(center=(double_gadget_button.centerx, double_gadget_button.centery + 10))
    screen.blit(double_gadget_price_text, double_gadget_price_text_rect)
    
    # Vérifier si déjà acheté
    if "double gadget" in objet_items:
        font_owned = pygame.font.Font(None, 18)
        owned_text = font_owned.render("(Déjà acheté)", True, BLACK)
        if owned_text.get_width() > button_width - 10:
            owned_text = font_owned.render("(Acheté)", True, BLACK)
        owned_text_rect = owned_text.get_rect(center=(double_gadget_button.centerx, double_gadget_button.centery + 22))
        screen.blit(owned_text, owned_text_rect)
    
    # Gestion du survol pour afficher la description et la rareté
    mouse_pos = pygame.mouse.get_pos()
    hovered_item_type = None
    if piece_mythique_button.collidepoint(mouse_pos):
        item_description = "Pièce mythique: Une pièce légendaire aux pouvoirs mystiques. Double les pièces gagnées quand équipée."
        hovered_item_type = 'pièce mythique'
    elif grosse_armure_button.collidepoint(mouse_pos):
        item_description = "Grosse armure: Une armure robuste qui vous protège. +1 vie quand équipée (et +2 vies si équipée avec l'armure de fer)."
        hovered_item_type = 'grosse armure'
    elif armure_fer_button.collidepoint(mouse_pos):
        item_description = "Armure de fer: Une armure robuste qui vous protège. +1 vie quand équipée (et +2 vies si équipée avec la grosse armure)."
        hovered_item_type = 'armure de fer'
    elif flamme_button.collidepoint(mouse_pos):
        item_description = "Flamme : Augmente la durée d'activation du feu de 50% quand équipée."
        hovered_item_type = 'flamme'
    elif givre_button.collidepoint(mouse_pos):
        item_description = "Givre : Diminue encore plus la vitesse de déplacement des fantômes sur la glace si équipé avec le pouvoir 'glace'."
        hovered_item_type = 'givre'
    elif infra_rouge_button.collidepoint(mouse_pos):
        item_description = "Infrarouge : Diminue le temps de rechargement de Vision X si équipé."
        hovered_item_type = 'infra rouge'
    elif bric_button.collidepoint(mouse_pos):
        item_description = "Brique : Si équipé avec le gadget 'mur', permet de poser 2 murs (1ère et 2ème utilisation) puis de les enlever (3ème utilisation)."
        hovered_item_type = 'bric'
    elif coffre_fort_button.collidepoint(mouse_pos):
        item_description = "Coffre-fort : Si équipé, +100 pacoins et +2 couronnes à chaque niveau gagné."
        hovered_item_type = 'coffre fort'
    elif coffre_tresor_button.collidepoint(mouse_pos):
        item_description = "Coffre au trésor: Si équipé, +100 pacoins et +2 couronnes à chaque niveau gagné."
        hovered_item_type = 'coffre au trésor'
    elif double_gadget_button.collidepoint(mouse_pos):
        item_description = "Double gadget: Permet d'utiliser un gadget deux fois avant que le temps de recharge commence."
        hovered_item_type = 'double gadget'
    
    # Afficher la description de l'item si elle existe ou si on survole un objet
    if item_description or hovered_item_type:
        # Zone de description en bas de l'écran
        desc_y = WINDOW_HEIGHT - 120
        desc_height = 100
        desc_rect = pygame.Rect(10, desc_y, WINDOW_WIDTH - 20, desc_height)
        pygame.draw.rect(screen, (50, 50, 50), desc_rect)
        pygame.draw.rect(screen, WHITE, desc_rect, 2)
        
        # Afficher la rareté si on survole un objet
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
    
    draw_rarity_tooltip(screen, mouse_pos, hovered_item_type)
    return retour_button, piece_mythique_button, grosse_armure_button, armure_fer_button, flamme_button, givre_button, infra_rouge_button, bric_button, coffre_fort_button, coffre_tresor_button, double_gadget_button

def draw_difficulty(screen):
    """Dessine l'écran de sélection de difficulté"""
    _draw_page_background(screen, "play")
    
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("DIFFICULTÉ", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)

    font_table = pygame.font.Font(None, 26)
    table_title = font_table.render("Niveau pour gagner", True, WHITE)
    screen.blit(table_title, table_title.get_rect(center=(WINDOW_WIDTH // 2, 148)))
    labels = (
        ("Facile", "facile", (0, 200, 0)),
        ("Normal", "moyen", (200, 200, 0)),
        ("Difficile", "difficile", (200, 80, 80)),
        ("Hardcore", "hardcore", (180, 100, 220)),
    )
    table_y = 168
    for i, (label, key, color) in enumerate(labels):
        x = 40 + (i % 2) * 300
        y = table_y + (i // 2) * 22
        line = font_table.render(f"{label}  ->  niv. {WIN_LEVEL_BY_DIFFICULTY[key]}", True, color)
        screen.blit(line, (x, y))
    
    # Quatre boutons de difficulté
    font_button = pygame.font.Font(None, 48)
    button_width = 200
    button_height = 60
    button_spacing = 80
    start_y = 230
    
    # Bouton 1
    button1 = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
    pygame.draw.rect(screen, (0, 200, 0), button1)  # Vert pour facile
    pygame.draw.rect(screen, WHITE, button1, 2)
    button1_text = font_button.render("FACILE", True, WHITE)
    button1_text_rect = button1_text.get_rect(center=button1.center)
    screen.blit(button1_text, button1_text_rect)
    
    # Bouton 2
    button2 = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
    pygame.draw.rect(screen, (200, 200, 0), button2)  # Jaune pour moyen
    pygame.draw.rect(screen, WHITE, button2, 2)
    button2_text = font_button.render("NORMAL", True, WHITE)
    button2_text_rect = button2_text.get_rect(center=button2.center)
    screen.blit(button2_text, button2_text_rect)
    
    # Bouton 3
    button3 = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
    pygame.draw.rect(screen, (200, 0, 0), button3)  # Rouge pour difficile
    pygame.draw.rect(screen, WHITE, button3, 2)
    button3_text = font_button.render("DIFFICILE", True, WHITE)
    button3_text_rect = button3_text.get_rect(center=button3.center)
    screen.blit(button3_text, button3_text_rect)
    
    # Bouton 4 (HARDCORE)
    button4 = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
    pygame.draw.rect(screen, (128, 0, 128), button4)  # Violet foncé pour hardcore
    pygame.draw.rect(screen, WHITE, button4, 2)
    button4_text = font_button.render("HARDCORE", True, WHITE)
    button4_text_rect = button4_text.get_rect(center=button4.center)
    screen.blit(button4_text, button4_text_rect)
    
    # Bouton retour
    font_retour = pygame.font.Font(None, 36)
    retour_button = draw_retour_button(screen)
    
    return retour_button, button1, button2, button3, button4
