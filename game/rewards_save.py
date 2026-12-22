"""Passe mensuel, récompenses journalières, série, toasts et sauvegarde des comptes."""

import json
import math
import os
import pygame
import random
from datetime import date, timedelta

from game.constants import (
    DEFAULT_GAME_CHARACTER,
    EQUIPMENT_TROPHY_TREE,
    SECRET_TROPHY_TREE,
    SURVIVAL_TROPHY_TREE,
    TROPHY_EQUIP_EQUIPE,
    TROPHY_EQUIP_PROS,
    TROPHY_SURVIVAL_GHOST,
    TROPHY_SURVIVAL_PRODIGE,
    TROPHY_SURVIVAL_TUEUR,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
)
from game.assets import draw_arcade_menu_button, draw_retour_button, get_game_font
from game.backgrounds import _draw_page_background
from game.catalog import (
    SEASONAL_SKINS,
    SHAPE_SKINS,
    SHAPE_SKIN_BY_ID,
    get_previous_seasonal_skin,
    remember_cosmetic,
)
from game.entities import (
    migrate_legacy_inventaire_items,
    migrate_legacy_item_list,
    strip_capacites_from_inventaire,
)
from game.trophies import (
    equipment_trophy_progress,
    get_hector_bonus_rects,
    secret_trophies_from_account,
)
from game.unlocks import apply_cosmetic_unlock_reconciliation

def ensure_account_structure(account):
    """S'assure que la structure du compte contient toutes les clés nécessaires."""
    if 'trophies' not in account or not isinstance(account['trophies'], list):
        account['trophies'] = []
    if 'owned_fonts' not in account or not isinstance(account['owned_fonts'], list):
        account['owned_fonts'] = []
    if 'owned_avatars' not in account or not isinstance(account['owned_avatars'], list):
        account['owned_avatars'] = []
    if not isinstance(account.get('ghosts_killed'), int):
        account['ghosts_killed'] = 0
    if TROPHY_SURVIVAL_GHOST in account['trophies']:
        account['ghosts_killed'] = max(account['ghosts_killed'], 1)
    if TROPHY_SURVIVAL_TUEUR in account['trophies']:
        account['ghosts_killed'] = max(account['ghosts_killed'], 5)
    if TROPHY_SURVIVAL_PRODIGE in account['trophies']:
        account['ghosts_killed'] = max(account['ghosts_killed'], 10)
    # Ancien trophée « Jouer un niveau » n'équivaut pas à terminer le niveau 1
    game_data = account.get('game_data') or {}
    equipment_ids = set(EQUIPMENT_TROPHY_TREE)
    account['trophies'] = [tid for tid in account['trophies'] if tid not in equipment_ids]
    for trophy_id, earned in equipment_trophy_progress(
        game_data.get('pouvoir_items', []),
        game_data.get('gadget_items', []),
        game_data.get('objet_items', []),
        game_data.get('capacite_items', []),
        game_data.get('inventaire_items', {}),
        game_data.get('bon_marche_ameliore', False),
    ).items():
        if earned:
            account['trophies'].append(trophy_id)
    if account.get('sold_item') and TROPHY_EQUIP_EQUIPE not in account['trophies']:
        account['trophies'].append(TROPHY_EQUIP_EQUIPE)
    sold_pouvoirs = account.get('sold_pouvoirs', 0)
    try:
        sold_pouvoirs = int(sold_pouvoirs)
    except (TypeError, ValueError):
        sold_pouvoirs = 0
    account['sold_pouvoirs'] = sold_pouvoirs
    if sold_pouvoirs >= 5 and TROPHY_EQUIP_PROS not in account['trophies']:
        account['trophies'].append(TROPHY_EQUIP_PROS)
    for trophy_id in secret_trophies_from_account(account, game_data.get('login_streak')):
        if trophy_id not in account['trophies']:
            account['trophies'].append(trophy_id)
    # Normaliser les anciens avatars qui utilisaient l'image 2 (désormais supprimée)
    if account.get('selected_avatar') == 'avatar2':
        account['selected_avatar'] = 'avatar1'
    # Avatars renommés (place / couleur) — garder les anciens ids joueurs
    _avatar_renames = {
        "avatar_31_hex_ambre.png": "avatar_36_hex_ambre.png",
        "avatar_36_hex_emeraude.png": "avatar_31_hex_emeraude.png",
        "avatar_51_fantome_cyan.png": "avatar_54_fantome_cyan.png",
        "avatar_49_fantome_cyan.png": "avatar_54_fantome_cyan.png",
        "avatar_49_anneau_arc.png": "avatar_48_carre_rouge.png",
        "avatar_51_anneau_arc.png": "avatar_48_carre_rouge.png",
        "avatar_48_anneau_arc.png": "avatar_48_carre_rouge.png",
        "avatar_48_croix_energie.png": "avatar_47_etoile_or.png",
        "avatar_47_croix_energie.png": "avatar_47_etoile_or.png",
        "avatar_47_diamant_rouge.png": "avatar_47_etoile_or.png",
        "avatar_56_etoile_bleue.png": "avatar_56_coeur_rouge.png",
        "avatar_56_hex_rouge.png": "avatar_56_coeur_rouge.png",
        "avatar_56_etoile_rouge.png": "avatar_56_coeur_rouge.png",
        "avatar_56_diamant_rouge.png": "avatar_56_coeur_rouge.png",
        "avatar_58_eclat_jaune.png": "avatar_58_triangle_rouge.png",
        "avatar_58_anneau_rouge.png": "avatar_58_triangle_rouge.png",
        "avatar_58_eclat_rouge.png": "avatar_58_triangle_rouge.png",
        "avatar_58_croix_rouge.png": "avatar_58_triangle_rouge.png",
        "avatar_50_coeur_pixel.png": "avatar_52_fantome_orange.png",
        "avatar_52_coeur_pixel.png": "avatar_52_fantome_orange.png",
        "avatar_53_fantome_orange.png": "avatar_53_fantome_rouge.png",
        "avatar_53_fantome_rose.png": "avatar_51_fantome_vert.png",
        "avatar_54_fantome_rose.png": "avatar_51_fantome_vert.png",
        "avatar_50_fantome_rose.png": "avatar_51_fantome_vert.png",
        "avatar_51_forme_violet.png": "avatar_51_fantome_vert.png",
        "avatar_46_carre_neon.png": "avatar_46_anneau_vert.png",
        "avatar_47_triangle_plasma.png": "avatar_50_croix_violet.png",
        "avatar_50_triangle_plasma.png": "avatar_50_croix_violet.png",
        "avatar_50_cristal_violet.png": "avatar_50_croix_violet.png",
        "avatar_54_fantome_vert.png": "avatar_55_fantome_nuit.png",
        "avatar_55_fantome_vert.png": "avatar_55_fantome_nuit.png",
        "avatar_55a_fantome_nuit.png": "avatar_55_fantome_nuit.png",
        "avatar_59_cristal_rouge.png": "avatar_49_cristal_ciel.png",
        "avatar_50_cristal_ciel.png": "avatar_49_cristal_ciel.png",
    }
    sel = str(account.get("selected_avatar") or "")
    for old, new in _avatar_renames.items():
        if sel.endswith(old):
            account["selected_avatar"] = sel[: -len(old)] + new if sel != old else new
            break
    owned = account.get("owned_avatars")
    if isinstance(owned, list):
        fixed = []
        for item in owned:
            s = str(item or "")
            replaced = False
            for old, new in _avatar_renames.items():
                if s.endswith(old):
                    fixed.append(s[: -len(old)] + new if s != old else new)
                    replaced = True
                    break
            if not replaced:
                fixed.append(item)
        account["owned_avatars"] = fixed
    return account

def get_today_date_str():
    return date.today().isoformat()

def get_battle_pass_month_str(today=None):
    """Identifiant de saison du pass : YYYY-MM (reset le 1er du mois)."""
    today = today or date.today()
    return f"{today.year:04d}-{today.month:02d}"

_MONTH_NAMES_FR = (
    "", "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

def battle_pass_season_label(today=None):
    today = today or date.today()
    return f"{_MONTH_NAMES_FR[today.month]} {today.year}"

def apply_battle_pass_monthly_reset_if_needed(game_data):
    """Réinitialise le pass si le mois a changé. Retourne True si modifié."""
    if not isinstance(game_data, dict):
        return False
    current = get_battle_pass_month_str()
    stored = game_data.get("battle_pass_month") or ""
    if stored == current:
        return False
    if not stored:
        # Première migration : mémoriser le mois sans effacer la progression en cours
        game_data["battle_pass_month"] = current
        return True
    game_data["battle_pass_xp"] = 0
    game_data["battle_pass_claimed_rewards"] = []
    game_data["battle_pass_plus_claimed_rewards"] = []
    game_data["used_stars"] = []
    game_data["used_stars_plus"] = []
    game_data["pass_plus_purchased"] = False
    game_data["battle_pass_pacoin_bank"] = 0
    game_data["battle_pass_month"] = current
    return True

def sync_runtime_battle_pass_month(
    battle_pass_xp,
    battle_pass_claimed_rewards,
    used_stars,
    battle_pass_plus_claimed_rewards,
    used_stars_plus,
    pass_plus_purchased,
    battle_pass_month,
):
    """Applique le reset mensuel aux variables runtime. Retourne (valeurs…, did_reset, full_reset)."""
    current = get_battle_pass_month_str()
    stored = battle_pass_month or ""
    if stored == current:
        return (
            battle_pass_xp, battle_pass_claimed_rewards, used_stars,
            battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
            current, False, False,
        )
    if not stored:
        return (
            battle_pass_xp, battle_pass_claimed_rewards or [], used_stars or [],
            battle_pass_plus_claimed_rewards or [], used_stars_plus or [], pass_plus_purchased,
            current, True, False,
        )
    return (0, [], [], [], [], False, current, True, True)

BATTLE_PASS_XP_PER_LEVEL = 100

BATTLE_PASS_MAX_LEVEL = 30

BATTLE_PASS_MAX_XP = BATTLE_PASS_MAX_LEVEL * BATTLE_PASS_XP_PER_LEVEL

BATTLE_PASS_XP_PER_GHOST = 15

BATTLE_PASS_PACOINS_PER_XP = 100

def clamp_battle_pass_xp(new_xp, claimed_rewards=None, used_stars=None):
    """Plafonne l'XP au max du pass si des récompenses restent à récupérer."""
    new_xp = int(new_xp or 0)
    if new_xp >= BATTLE_PASS_MAX_XP:
        if not all_battle_pass_rewards_claimed(claimed_rewards or [], used_stars or [], BATTLE_PASS_MAX_LEVEL):
            return BATTLE_PASS_MAX_XP
    return max(0, new_xp)

def pacoins_to_battle_pass_xp(pacoin_bank, pacoins_earned):
    """Convertit des pacoins gagnés en XP (1 XP / 100 pacoins). Retourne (xp, nouveau_bank)."""
    bank = int(pacoin_bank or 0) + max(0, int(pacoins_earned or 0))
    xp = bank // BATTLE_PASS_PACOINS_PER_XP
    return xp, bank % BATTLE_PASS_PACOINS_PER_XP

DAILY_REWARD_PACOINS = 500
INFINITE_MONEY_AMOUNT = 999_999_999

STREAK_PAGE_SIZE = 8
STREAK_DAY_100 = 100
STREAK_DAY_360 = 360
STREAK_DAY_500 = 500
STREAK_DAY_1000 = 1000
STREAK_MILESTONES = [(day, 'pacoins', 500) for day in range(1, 31)]

# Jalons spéciaux : J100 skin limité ; J360/500/1000 encore plus gros ("INCROYABLE").
STREAK_SPECIAL_DAYS = {
    STREAK_DAY_100: "streak_special:100",
    STREAK_DAY_360: "streak_special:360",
    STREAK_DAY_500: "streak_special:500",
    STREAK_DAY_1000: "streak_special:1000",
}

STREAK_SPECIAL_BUNDLES = {
    100: {"pacoins": 0, "couronnes": 0, "gemmes": 0, "skin": True, "label": "Skin limité saison d'avant", "tag": None},
    360: {
        "pacoins": 75_000, "couronnes": 750, "gemmes": 300, "skin": True,
        "label": "INCROYABLE", "tag": "INCROYABLE",
    },
    500: {
        "pacoins": 300_000, "couronnes": 3_000, "gemmes": 1_200, "skin": True,
        "label": "INCROYABLE+", "tag": "INCROYABLE",
    },
    1000: {
        "pacoins": 1_000_000, "couronnes": 10_000, "gemmes": 5_000, "skin": True,
        "label": "MYTHIQUE", "tag": "INCROYABLE",
    },
}

REWARD_KIND_ORDER = ("pacoins", "couronnes", "gemmes", "skin")
_SEASONAL_SKIN_IDS = {s["id"] for s in SEASONAL_SKINS}


def get_infinite_money_rect():
    """Bouton Argent infini (haut droite du menu Récompenses)."""
    return pygame.Rect(WINDOW_WIDTH - 168, 12, 156, 36)


def is_streak_special_day(day):
    try:
        return int(day) in STREAK_SPECIAL_DAYS
    except (TypeError, ValueError):
        return False


def streak_special_kind(day):
    try:
        day_int = int(day)
    except (TypeError, ValueError):
        return None
    return STREAK_SPECIAL_DAYS.get(day_int)


def streak_day_100_reward_kind(today=None):
    """Récompense spéciale du jour 100 : skin limité de la saison d'avant."""
    return streak_special_kind(STREAK_DAY_100) or "pacoins"


def _limited_skin_id(today=None):
    """Skin limité de la saison calendaire précédente."""
    skin = get_previous_seasonal_skin(today=today)
    if skin and skin.get("id"):
        return skin["id"]
    if SEASONAL_SKINS:
        sid = SEASONAL_SKINS[0].get("id")
        if sid:
            return sid
    return None


def streak_unlocked_through(login_streak, last_daily_reward_date=''):
    """Jours de série débloqués, y compris le jour en cours avant le coffre du jour."""
    today = get_today_date_str()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    try:
        streak = max(0, int(login_streak or 0))
    except (TypeError, ValueError):
        streak = 0
    anchor = last_daily_reward_date or ''
    if anchor == today:
        return streak
    if anchor == yesterday:
        return streak + 1
    # Première fois / série cassée : J1 dispo dès aujourd'hui (avant ou après le coffre)
    if can_claim_daily_reward(anchor):
        return max(1, streak)
    return streak


def next_claimable_streak_day(login_streak, streak_claimed_milestones, last_daily_reward_date=''):
    """Un seul jour à la fois : le premier débloqué non récupéré (J1 puis J2, etc.)."""
    unlocked = streak_unlocked_through(login_streak, last_daily_reward_date)
    if unlocked <= 0:
        return None
    claimed = set()
    for d in streak_claimed_milestones or []:
        try:
            claimed.add(int(d))
        except (TypeError, ValueError):
            continue
    for day in range(1, unlocked + 1):
        if day not in claimed:
            return day
    return None


def has_claimable_streak_reward(login_streak, streak_claimed_milestones, last_daily_reward_date=''):
    """True si le prochain jour de série est récupérable."""
    return next_claimable_streak_day(login_streak, streak_claimed_milestones, last_daily_reward_date) is not None


def default_streak_page(login_streak, streak_claimed_milestones, last_daily_reward_date=''):
    """Page (0-indexée) contenant le premier jour récupérable ou le prochain jour de la série."""
    nxt = next_claimable_streak_day(login_streak, streak_claimed_milestones, last_daily_reward_date)
    if nxt is not None:
        return (nxt - 1) // STREAK_PAGE_SIZE
    unlocked = streak_unlocked_through(login_streak, last_daily_reward_date)
    next_day = max(1, unlocked + 1)
    return (next_day - 1) // STREAK_PAGE_SIZE


def streak_days_for_page(page=0):
    """Retourne les 8 jours consécutifs de la page (J1..J8, J9..J16, ...)."""
    page = max(0, int(page or 0))
    start = page * STREAK_PAGE_SIZE + 1
    return list(range(start, start + STREAK_PAGE_SIZE))


def get_streak_nav_rects():
    """Boutons < et > pour feuilleter les jours de la série."""
    cx = WINDOW_WIDTH // 2
    return {
        "prev": pygame.Rect(cx - 178, 214, 34, 28),
        "next": pygame.Rect(cx + 144, 214, 34, 28),
    }

def draw_prize_star(screen, cx, cy, outer, fill=(255, 196, 40), edge=(255, 244, 180), spin=0.0):
    """Étoile pleine, brillante, façon prix de Brawl Stars."""
    outer = max(8, int(outer))
    inner = outer * 0.45
    pts = []
    for i in range(10):
        ang = spin - math.pi / 2 + i * math.pi / 5
        radius = outer if i % 2 == 0 else inner
        pts.append((cx + math.cos(ang) * radius, cy + math.sin(ang) * radius))
    shadow = [(x + 2, y + 3) for x, y in pts]
    pygame.draw.polygon(screen, (50, 28, 0), shadow)
    pygame.draw.polygon(screen, fill, pts)
    pygame.draw.polygon(screen, edge, pts, max(2, outer // 14))
    gloss = max(2, outer // 6)
    pygame.draw.circle(screen, (255, 252, 220), (int(cx - outer * 0.16), int(cy - outer * 0.2)), gloss)


def draw_starr_tap_pips(
    screen,
    clicks_remaining,
    *,
    total=5,
    y=None,
    fill=(255, 210, 55),
    empty=(55, 58, 72),
    radius=14,
):
    """Ancien indicateur à ronds — ne dessine plus rien."""
    return


def draw_star_reveal_fx(screen, cx, cy, rad, color, t, punch=0, label=None):
    """Atmosphère d'ouverture d'étoile : rayons, anneaux, particules, titre."""
    from game.backgrounds import _blit_glow, _draw_god_rays, _draw_rewards_sparkle

    col = tuple(color[:3])
    punch = max(0, int(punch))
    pulse = 0.55 + 0.45 * math.sin(t * 3.2)

    dim = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    dim.fill((0, 0, 8, 90))
    screen.blit(dim, (0, 0))

    _draw_god_rays(
        screen, cx, cy, t, 16,
        (*col, 18), (255, 240, 180, 10),
        length=520, spread=0.11, speed=0.22 + punch * 0.04,
    )
    _blit_glow(screen, cx, cy, col, int(rad * 2.2 + 40 * pulse), alpha=int(70 + 30 * pulse))
    _blit_glow(screen, cx, cy, (255, 255, 220), int(rad * 0.7), alpha=40)

    for i in range(14):
        ang = t * (0.85 if i % 2 == 0 else -0.65) + i * (math.pi * 2 / 14)
        dist = rad + 55 + (i % 3) * 22 + 8 * math.sin(t * 2.5 + i)
        ox = int(cx + math.cos(ang) * dist)
        oy = int(cy + math.sin(ang) * dist * 0.88)
        _blit_glow(screen, ox, oy, col, 16, alpha=70)
        pygame.draw.circle(screen, col, (ox, oy), 2 + (i % 2))
        pygame.draw.circle(screen, WHITE, (ox, oy), 1)

    for i in range(36):
        life = (t * (0.4 + (i % 5) * 0.05) + i * 0.31) % 1.0
        ang = i * 0.7 + t * 0.3
        dist = rad * 0.4 + life * (280 + (i % 4) * 40)
        sx = int(cx + math.cos(ang) * dist)
        sy = int(cy + math.sin(ang) * dist - life * 40)
        a = int(200 * (1.0 - life) ** 1.2)
        if a < 20:
            continue
        if i % 5 == 0:
            _draw_rewards_sparkle(screen, sx, sy, 3 + int((1 - life) * 3), col)
        else:
            spark = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(spark, (*col, a), (3, 3), 1 + (i % 3 == 0))
            screen.blit(spark, (sx - 3, sy - 3))

    if punch > 0:
        for i in range(12):
            ang = t * 10 + i * (math.pi / 6)
            dist = rad + 24 + (8 - punch) * 6
            px = int(cx + math.cos(ang) * dist)
            py = int(cy + math.sin(ang) * dist)
            pygame.draw.circle(screen, col, (px, py), max(2, 6 - punch // 2))
            pygame.draw.circle(screen, WHITE, (px, py), 1)

    if label:
        font = get_game_font(50)
        text = font.render(label, True, col)
        shadow = font.render(label, True, (10, 8, 0))
        ty = cy + rad + 48
        screen.blit(shadow, text.get_rect(center=(cx + 2, ty + 2)))
        _blit_glow(screen, cx, ty, col, 90, alpha=55)
        screen.blit(text, text.get_rect(center=(cx, ty)))


def _roll_reward_kind(rng):
    kind = rng.choice(("pacoins", "couronnes", "gemmes", "skin"))
    if kind != "skin":
        return kind
    skins = list(SHAPE_SKINS)
    if not skins:
        return "pacoins"
    return "skin:" + rng.choice(skins)["id"]

def _reward_kind_ok(kind):
    if kind == "argent_infini":
        return False  # plus proposé en récompense
    return kind in ("pacoins", "couronnes", "gemmes") or (
        isinstance(kind, str) and (kind.startswith("skin:") or kind.startswith("streak_special:"))
    )

def ensure_reward_rolls(accounts, account_index, days=None):
    """Tire une récompense stable par compte et par jour (1 par jour : J1, J2, J3, ...)."""
    target_days = list(days) if days is not None else streak_days_for_page(0)
    fallback_days = {
        str(day): (streak_special_kind(day) or "pacoins")
        for day in target_days
    }
    if not accounts or account_index is None or not (0 <= account_index < len(accounts)):
        return "pacoins", fallback_days
    account = accounts[account_index]
    if not account.get("reward_seed"):
        account["reward_seed"] = random.randrange(1, 2 ** 31 - 1)
    seed = int(account["reward_seed"])
    gd = account.get("game_data")
    if not isinstance(gd, dict):
        gd = {}
        account["game_data"] = gd
    rolls = gd.get("streak_reward_rolls")
    if not isinstance(rolls, dict):
        rolls = {}
        gd["streak_reward_rolls"] = rolls
    # Purge les anciens tirages "argent_infini"
    for key, val in list(rolls.items()):
        if val != "argent_infini":
            continue
        try:
            day_int = int(key)
        except (TypeError, ValueError):
            rolls[key] = "pacoins"
            continue
        if streak_special_kind(day_int):
            rolls[key] = streak_special_kind(day_int)
        else:
            rolls[key] = _roll_reward_kind(random.Random(seed + day_int * 97 + 91))
    for day in target_days:
        day_int = int(day)
        key = str(day_int)
        special = streak_special_kind(day_int)
        if special:
            # Toujours forcer les jalons spéciaux (J100 / J360 / J500 / J1000).
            rolls[key] = special
            continue
        if rolls.get(key) == "argent_infini" or key not in rolls or not _reward_kind_ok(rolls.get(key)):
            rng = random.Random(seed + day_int * 97 + 91)
            rolls[key] = _roll_reward_kind(rng)
    kind = gd.get("daily_reward_kind")
    if kind == "argent_infini" or not _reward_kind_ok(kind):
        gd["daily_reward_kind"] = _roll_reward_kind(random.Random(seed + 13))
    return gd["daily_reward_kind"], rolls

def reroll_daily_reward(accounts, account_index):
    """Prépare le lot du lendemain, propre à ce compte."""
    if not accounts or account_index is None or not (0 <= account_index < len(accounts)):
        return
    account = accounts[account_index]
    ensure_reward_rolls(accounts, account_index)
    seed = int(account.get("reward_seed") or 1)
    rng = random.Random(seed + date.today().toordinal() * 31 + 7)
    account["game_data"]["daily_reward_kind"] = _roll_reward_kind(rng)

def reward_kind_text(kind):
    if kind == "argent_infini":
        return "Argent infini", (255, 90, 70)
    if kind == "couronnes":
        return "10 couronnes", (255, 196, 60)
    if kind == "gemmes":
        return "10 gemmes", (80, 220, 255)
    if isinstance(kind, str) and kind.startswith("streak_special:"):
        try:
            day = int(kind.split(":", 1)[1])
        except (TypeError, ValueError):
            day = 0
        bundle = STREAK_SPECIAL_BUNDLES.get(day, {})
        tag = bundle.get("tag") or bundle.get("label") or "Spécial"
        if day == STREAK_DAY_100:
            sid = _limited_skin_id()
            skin = SHAPE_SKIN_BY_ID.get(sid) if sid else None
            name = (skin or {}).get("name")
            # Libellé court pour tenir dans la carte 142px
            if name:
                return f"Skin {name}", (255, 170, 60)
            return "Skin limité", (255, 170, 60)
        return f"{tag} · lot", (255, 95, 160)
    if isinstance(kind, str) and kind.startswith("skin:"):
        sid = kind.split(":", 1)[1]
        name = (SHAPE_SKIN_BY_ID.get(sid) or {}).get("name", "Skin")
        return f"Skin {name}", (255, 120, 210)
    return "500 pacoins", (255, 210, 50)

STAR_RARITY_ORDER = (
    "rare",
    "super_rare",
    "mythique",
    "legendaire",
    "ultra_legendaire",
)

# Probabilités d'obtenir chaque rareté (tirage à l'ouverture et à chaque tap).
# Total 87.1 % — le reste (~12.9 %) = pas de changement / rare par défaut.
STAR_RARITY_WEIGHTS = (
    ("ultra_legendaire", 0.1),
    ("legendaire", 2.0),
    ("mythique", 10.0),
    ("super_rare", 25.0),
    ("rare", 50.0),
)

STAR_RARITY_MULT = {
    "rare": 1,
    "super_rare": 2,
    "epique": 3,  # ancien nom → traité comme mythique
    "mythique": 3,
    "legendaire": 5,
    "ultra_legendaire": 8,
}

STAR_RARITY_COLORS = {
    "rare": (40, 210, 70),
    "super_rare": (40, 130, 255),  # bleu
    "epique": (175, 55, 235),
    "mythique": (210, 70, 255),
    "legendaire": (255, 210, 45),
    "ultra_legendaire": (255, 80, 120),
}

STAR_RARITY_NAMES = {
    "rare": "RARE",
    "super_rare": "SUPER RARE",
    "epique": "MYTHIQUE",
    "mythique": "MYTHIQUE",
    "legendaire": "LÉGENDAIRE",
    "ultra_legendaire": "ULTRA LÉGENDAIRE",
}


def normalize_star_rarity(star_rarity):
    """Compat : épique devient mythique."""
    if star_rarity == "epique":
        return "mythique"
    if star_rarity in STAR_RARITY_ORDER:
        return star_rarity
    return "rare"


def _roll_star_rarity_target():
    """Tire une rareté selon les % (ou None si hors table)."""
    rand = random.random() * 100.0
    cumulative = 0.0
    for rarity, pct in STAR_RARITY_WEIGHTS:
        cumulative += pct
        if rand < cumulative:
            return rarity
    return None


def roll_initial_star_rarity(floor_rarity="rare"):
    """Rareté de départ d'une étoile (certaines commencent déjà bleues / +)."""
    floor = normalize_star_rarity(floor_rarity)
    rolled = _roll_star_rarity_target() or "rare"
    floor_i = STAR_RARITY_ORDER.index(floor)
    rolled_i = STAR_RARITY_ORDER.index(normalize_star_rarity(rolled))
    return STAR_RARITY_ORDER[max(floor_i, rolled_i)]


def try_upgrade_star_rarity(star_rarity):
    """Tentative d'amélioration à chaque tap. Ne descend jamais."""
    current = normalize_star_rarity(star_rarity)
    if current == STAR_RARITY_ORDER[-1]:
        return current
    rolled = _roll_star_rarity_target()
    if rolled is None:
        return current
    rolled = normalize_star_rarity(rolled)
    cur_i = STAR_RARITY_ORDER.index(current)
    new_i = STAR_RARITY_ORDER.index(rolled)
    if new_i > cur_i:
        return rolled
    return current


def apply_rolled_reward(kind, jeton_poche, crown_poche, gemme_poche, owned_skins, accounts, account_index, rarity="rare"):
    rarity = normalize_star_rarity(rarity)
    mult = STAR_RARITY_MULT.get(rarity, 1)
    if kind == "argent_infini":
        amt = INFINITE_MONEY_AMOUNT
        return amt, amt, amt, "Argent infini", (255, 90, 70)
    if isinstance(kind, str) and kind.startswith("streak_special:"):
        try:
            day = int(kind.split(":", 1)[1])
        except (TypeError, ValueError):
            day = 0
        bundle = STREAK_SPECIAL_BUNDLES.get(day) or STREAK_SPECIAL_BUNDLES[STREAK_DAY_100]
        pac = int(bundle.get("pacoins", 0)) * mult
        cro = int(bundle.get("couronnes", 0)) * mult
        gem = int(bundle.get("gemmes", 0)) * mult
        jeton_poche += pac
        crown_poche += cro
        gemme_poche += gem
        skin_name = None
        if bundle.get("skin"):
            sid = _limited_skin_id()
            if sid:
                skin_name = (SHAPE_SKIN_BY_ID.get(sid) or {}).get("name", "Skin")
                if sid not in owned_skins:
                    owned_skins.append(sid)
                    remember_cosmetic(accounts, account_index, sid)
        tag = bundle.get("tag") or bundle.get("label") or "Spécial"
        bits = []
        if skin_name:
            bits.append(f"Skin {skin_name}")
        elif bundle.get("skin"):
            bits.append("Skin limité")
        if pac:
            bits.append(f"+{pac} pacoins")
        if cro:
            bits.append(f"+{cro} couronnes")
        if gem:
            bits.append(f"+{gem} gemmes")
        text = f"{tag} · " + " · ".join(bits) if bits else tag
        color = (255, 95, 160) if day >= STREAK_DAY_360 else (255, 170, 60)
        return jeton_poche, crown_poche, gemme_poche, text, color
    if kind == "couronnes":
        amt = 10 * mult
        return jeton_poche, crown_poche + amt, gemme_poche, f"{amt} couronnes", (255, 196, 60)
    if kind == "gemmes":
        amt = 10 * mult
        return jeton_poche, crown_poche, gemme_poche + amt, f"{amt} gemmes", (80, 220, 255)
    if isinstance(kind, str) and kind.startswith("skin:"):
        sid = kind.split(":", 1)[1]
        name = (SHAPE_SKIN_BY_ID.get(sid) or {}).get("name", "Skin")
        if sid and sid not in owned_skins:
            owned_skins.append(sid)
            remember_cosmetic(accounts, account_index, sid)
        bonus = ""
        if mult > 1:
            pac = 250 * (mult - 1)
            jeton_poche += pac
            bonus = f" +{pac} pacoins"
        return jeton_poche, crown_poche, gemme_poche, f"Skin {name}{bonus}", (255, 120, 210)
    amt = 500 * mult
    return jeton_poche + amt, crown_poche, gemme_poche, f"{amt} pacoins", (255, 210, 50)

def push_starr_reward(reward_animations, text, color):
    """Toast texte seul (pas d'étoile qui vole)."""
    reward_animations.append({
        "text": text,
        "x": WINDOW_WIDTH // 2,
        "y": WINDOW_HEIGHT // 2 - 10,
        "color": color,
        "timer": 0,
        "font_size": 34,
        "no_grow": True,
    })

def clear_reward_animations(reward_animations, achievement_toasts=None):
    """Arrête immédiatement les animations texte (box, coffres, récompenses) et les toasts."""
    if reward_animations is not None:
        reward_animations.clear()
    if achievement_toasts is not None:
        achievement_toasts.clear()

def process_login_streak(last_login_date, login_streak, streak_claimed_milestones, last_daily_reward_date=''):
    """Met à jour la série selon les récompenses du jour consécutives.

    Si on oublie de récupérer un jour (trou > hier), la série repasse à 0.
    L'incrément se fait au moment de la récupération du jour.
    """
    today_str = get_today_date_str()
    yesterday_str = (date.today() - timedelta(days=1)).isoformat()
    login_changed = last_login_date != today_str
    new_login_date = today_str
    claimed = list(streak_claimed_milestones or [])
    try:
        streak = int(login_streak or 0)
    except (TypeError, ValueError):
        streak = 0
    anchor = last_daily_reward_date or ''

    # Déjà récupéré aujourd'hui : on conserve la série
    if anchor == today_str:
        return streak, claimed, new_login_date, login_changed
    # Dernière récupération hier : série intacte jusqu'à la récupération d'aujourd'hui
    if anchor == yesterday_str:
        return streak, claimed, new_login_date, login_changed
    # Jour oublié (ou jamais récupéré) : série à 0
    if streak != 0 or claimed:
        return 0, [], new_login_date, True
    return 0, claimed, new_login_date, login_changed

def advance_login_streak_on_daily_claim(last_daily_reward_date, login_streak, streak_claimed_milestones):
    """Incrémente la série lors de la récupération du jour (reset si jour manqué)."""
    yesterday_str = (date.today() - timedelta(days=1)).isoformat()
    try:
        streak = int(login_streak or 0)
    except (TypeError, ValueError):
        streak = 0
    claimed = list(streak_claimed_milestones or [])
    if last_daily_reward_date == yesterday_str:
        new_streak = streak + 1
    else:
        # Premier jour ou série cassée — conserve les paliers déjà pris aujourd'hui
        new_streak = 1
    kept = []
    for d in claimed:
        try:
            di = int(d)
        except (TypeError, ValueError):
            continue
        if 1 <= di <= new_streak:
            kept.append(di)
    return new_streak, kept

def can_claim_daily_reward(last_daily_reward_date):
    return last_daily_reward_date != get_today_date_str()

def apply_currency_reward(reward_type, amount, jeton_poche, crown_poche, gemme_poche):
    if reward_type == 'pacoins':
        jeton_poche += amount
    elif reward_type == 'couronnes':
        crown_poche += amount
    elif reward_type == 'gemmes':
        gemme_poche += amount
    return jeton_poche, crown_poche, gemme_poche

def streak_reward_label(reward_type, amount):
    if reward_type == 'pacoins':
        return f"+{amount} pacoins"
    if reward_type == 'couronnes':
        return f"+{amount} couronne{'s' if amount > 1 else ''}"
    return f"+{amount} gemme{'s' if amount > 1 else ''}"

REWARDS_DAILY_CLAIM = pygame.Rect(WINDOW_WIDTH // 2 - 150, 58, 300, 148)

STREAK_ROW_H = 40

STREAK_START_Y = 210

def _reward_card_rects(page=0):
    """Grille des 8 jours consécutifs de la page (J1..J8, J9..J16, ...)."""
    days = streak_days_for_page(page)
    card_w, card_h, gap = 142, 62, 8
    top = 268
    rects = []
    for i, day in enumerate(days):
        row, col = divmod(i, 4)
        row_w = 4 * card_w + 3 * gap
        x0 = (WINDOW_WIDTH - row_w) // 2
        rects.append((day, pygame.Rect(x0 + col * (card_w + gap), top + row * (card_h + gap), card_w, card_h)))
    return rects

def draw_rewards_menu(screen, last_daily_reward_date, login_streak, streak_claimed_milestones, hector_bonus_unlocked=False,
                     accounts=None, current_account_index=None, streak_page=None,
                     star_open_taps=None, star_open_color=None, star_punch_timer=0):
    """Coffre du jour et route de série (1 récompense par jour : J1, J2, J3, ...)."""
    _draw_page_background(screen, "rewards")
    if streak_claimed_milestones is None:
        streak_claimed_milestones = []
    page = (
        default_streak_page(login_streak, streak_claimed_milestones, last_daily_reward_date)
        if streak_page is None else max(0, int(streak_page))
    )
    page_days = streak_days_for_page(page)
    daily_kind, streak_rolls = ensure_reward_rolls(accounts, current_account_index, days=page_days)
    prize_text, prize_color = reward_kind_text(daily_kind)
    unlocked_through = streak_unlocked_through(login_streak, last_daily_reward_date)

    mouse_pos = pygame.mouse.get_pos()
    font_title = get_game_font(46)
    title_text = font_title.render("RÉCOMPENSES", True, (255, 214, 60))
    screen.blit(title_text, title_text.get_rect(center=(WINDOW_WIDTH // 2, 36)))

    claimable = can_claim_daily_reward(last_daily_reward_date)
    claim_button = pygame.Rect(WINDOW_WIDTH // 2 - 150, 58, 300, 148)
    opening = star_open_taps is not None
    if claimable or opening:
        claim_fill, claim_accent = (0, 130, 90), (80, 255, 170)
    else:
        claim_fill, claim_accent = (40, 48, 42), (100, 140, 110)
    draw_arcade_menu_button(
        screen, claim_button, "",
        fill=claim_fill, accent=claim_accent, radius=18,
        mouse_pos=mouse_pos, pulse=claimable or opening,
    )
    pulse = 1.0 + (0.06 * math.sin(pygame.time.get_ticks() / 220.0) if (claimable or opening) else 0.0)
    star_fill = (star_open_color or prize_color) if (claimable or opening) else (120, 110, 80)
    punch = max(0, int(star_punch_timer or 0))
    punch_scale = 1.0 + (0.18 * punch / 8.0 if punch else 0.0)
    draw_prize_star(
        screen, claim_button.centerx, claim_button.y + 58,
        int(36 * pulse * punch_scale), star_fill, spin=pygame.time.get_ticks() / 900.0,
    )
    font_button = get_game_font(26)
    font_small = get_game_font(22)
    if opening:
        head = font_button.render("…", True, WHITE)
        sub = font_small.render(prize_text, True, star_fill)
    elif claimable:
        head = font_button.render("OUVRIR", True, WHITE)
        sub = font_small.render(prize_text, True, prize_color)
    else:
        head = font_button.render("DÉJÀ OUVERT", True, (150, 150, 160))
        sub = font_small.render(prize_text, True, (130, 130, 140))
    screen.blit(head, head.get_rect(center=(claim_button.centerx, claim_button.bottom - 36)))
    screen.blit(sub, sub.get_rect(center=(claim_button.centerx, claim_button.bottom - 16)))

    font_streak = get_game_font(26)
    streak_text = font_streak.render(
        f"Série  {login_streak} jour{'s' if login_streak != 1 else ''}",
        True, (255, 160, 50),
    )
    screen.blit(streak_text, streak_text.get_rect(center=(WINDOW_WIDTH // 2, 228)))

    nav = get_streak_nav_rects()
    prev_enabled = page > 0
    draw_arcade_menu_button(
        screen, nav["prev"], "<",
        fill=(0, 110, 80) if prev_enabled else (36, 40, 38),
        accent=(90, 255, 180) if prev_enabled else (80, 90, 85),
        font_size=28, radius=10, mouse_pos=mouse_pos,
    )
    draw_arcade_menu_button(
        screen, nav["next"], ">",
        fill=(0, 110, 80), accent=(90, 255, 180),
        font_size=28, radius=10, mouse_pos=mouse_pos,
    )

    font_row = get_game_font(20)
    font_row_sm = get_game_font(18)
    font_row_xs = get_game_font(16)
    claim_day = next_claimable_streak_day(login_streak, streak_claimed_milestones, last_daily_reward_date)
    milestone_rects = []
    for day_req, row_rect in _reward_card_rects(page):
        kind = streak_rolls.get(str(day_req), "pacoins")
        label, color = reward_kind_text(kind)
        claimed = day_req in streak_claimed_milestones
        # Un seul jour cliquable à la fois (le prochain de la série)
        claimable_now = claim_day is not None and day_req == claim_day
        unlocked = day_req <= unlocked_through
        is_special = is_streak_special_day(day_req)
        is_incredible = day_req in (STREAK_DAY_360, STREAK_DAY_500, STREAK_DAY_1000)
        if claimed:
            fill, accent = (36, 40, 44), (90, 95, 105)
            pulse = False
        elif claimable_now:
            if is_incredible:
                fill, accent = (90, 30, 70), (255, 110, 190)
            elif is_special:
                fill, accent = (20, 100, 65), (255, 220, 90)
            else:
                fill, accent = (0, 120, 85), (80, 255, 170)
            pulse = True
        elif unlocked:
            # Débloqué mais pas encore le tour : aspect « en attente », non cliquable
            fill, accent = (32, 48, 42), (70, 110, 90)
            pulse = False
        else:
            if is_incredible:
                fill, accent = (48, 22, 40), (180, 70, 130)
            elif is_special:
                fill, accent = (40, 32, 50), (180, 140, 55)
            else:
                fill, accent = (28, 34, 40), (70, 90, 80)
            pulse = False
        draw_arcade_menu_button(
            screen, row_rect, "",
            fill=fill, accent=accent, radius=12,
            mouse_pos=mouse_pos, pulse=pulse,
        )
        draw_prize_star(screen, row_rect.x + 22, row_rect.centery, 12, color if not claimed else (90, 90, 100))
        day_col = (
            (255, 120, 200) if (is_incredible and not claimed)
            else ((255, 220, 90) if (is_special and not claimed) else WHITE)
        )
        day_label = f"J{day_req}"
        if is_incredible and not claimed:
            day_label = f"J{day_req} ★"
        day_surf = font_row.render(day_label, True, day_col)
        screen.blit(day_surf, (row_rect.x + 40, row_rect.y + 8))
        prize_col = color if not claimed else (120, 120, 130)
        max_w = max(24, row_rect.width - 48)
        prize_surf = None
        for font_try in (font_row, font_row_sm, font_row_xs):
            candidate = font_try.render(label, True, prize_col)
            if candidate.get_width() <= max_w:
                prize_surf = candidate
                break
            prize_surf = candidate
        if prize_surf is not None and prize_surf.get_width() > max_w:
            text = label
            while text and font_row_xs.size(text + "…")[0] > max_w:
                text = text[:-1]
            prize_surf = font_row_xs.render((text + "…") if text else "…", True, prize_col)
        screen.blit(prize_surf, (row_rect.x + 40, row_rect.y + 30))
        if claimable_now:
            milestone_rects.append((row_rect, day_req, kind))

    retour_button = draw_retour_button(screen)
    bonus_rects = {}
    if hector_bonus_unlocked:
        bonus_rects = get_hector_bonus_rects()
        styles = (
            ("pacoins", "+1 000 000 pacoins", (20, 100, 150), (80, 200, 255)),
            ("couronnes", "+1 000 000 couronnes", (160, 120, 20), (255, 210, 80)),
            ("gemmes", "+1 000 000 gemmes", (120, 40, 160), (220, 140, 255)),
        )
        for key, label, fill, accent in styles:
            rect = bonus_rects[key]
            draw_arcade_menu_button(
                screen, rect, label,
                fill=fill, accent=accent, font_size=16, radius=8,
                mouse_pos=mouse_pos,
            )

    # Ouverture d'étoile : overlay animé, sans ronds de progression
    if opening:
        dim = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 170))
        screen.blit(dim, (0, 0))
        t = pygame.time.get_ticks() / 1000.0
        punch = max(0, int(star_punch_timer or 0))
        punch_scale = 1.0 + (0.22 * punch / 8.0 if punch else 0.0)
        idle = 1.0 + 0.05 * math.sin(t * 4.2)
        shake_x = int((punch % 3 - 1) * 4) if punch else 0
        shake_y = int(((punch // 2) % 3 - 1) * 3) if punch else 0
        cx = WINDOW_WIDTH // 2 + shake_x
        cy = WINDOW_HEIGHT // 2 - 20 + shake_y
        open_color = star_open_color or prize_color
        rad = int(90 * idle * punch_scale)
        draw_star_reveal_fx(screen, cx, cy, rad, open_color, t, punch=punch, label=prize_text)
        draw_prize_star(screen, cx, cy, rad, open_color, spin=t * (2.6 if punch else 1.2))
        retour_button = draw_retour_button(screen)

    return (
        retour_button,
        claim_button if claimable and not opening else None,
        milestone_rects if not opening else [],
        bonus_rects if not opening else {},
    )

def get_claimable_streak_milestones(
    login_streak, streak_claimed_milestones, accounts=None, account_index=None,
    streak_page=None, last_daily_reward_date='',
):
    """Rectangles des paliers de série récupérables sur la page affichée (sans dessiner)."""
    if streak_claimed_milestones is None:
        streak_claimed_milestones = []
    page = (
        default_streak_page(login_streak, streak_claimed_milestones, last_daily_reward_date)
        if streak_page is None else max(0, int(streak_page))
    )
    page_days = streak_days_for_page(page)
    _, streak_rolls = ensure_reward_rolls(accounts, account_index, days=page_days)
    claim_day = next_claimable_streak_day(login_streak, streak_claimed_milestones, last_daily_reward_date)
    milestone_rects = []
    if claim_day is None:
        return milestone_rects
    for day_req, row_rect in _reward_card_rects(page):
        if day_req != claim_day:
            continue
        milestone_rects.append((row_rect, day_req, streak_rolls.get(str(day_req), "pacoins")))
    return milestone_rects

def accounts_save_path():
    """Fichier des comptes, propre à cet ordinateur (hors du dossier du jeu)."""
    from game.paths import user_data_dir
    return os.path.join(user_data_dir(), 'pacman_accounts.json')

def save_accounts_data(accounts):
    """Sauvegarde tous les comptes dans un fichier JSON local à cet ordinateur."""
    try:
        with open(accounts_save_path(), 'w', encoding='utf-8') as f:
            json.dump(accounts, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Erreur lors de la sauvegarde des comptes: {e}")

def grant_account_trophy(accounts, account_index, trophy_id):
    """Ajoute un trophée au compte. True si nouvellement débloqué."""
    if account_index is None or not (0 <= account_index < len(accounts)):
        return False
    trophies = accounts[account_index].setdefault('trophies', [])
    if trophy_id in trophies:
        return False
    trophies.append(trophy_id)
    save_accounts_data(accounts)
    return True

ACHIEVEMENT_TOAST_SLIDE_MS = 600

ACHIEVEMENT_TOAST_HOLD_MS = 4200

ACHIEVEMENT_TOAST_TOTAL_MS = ACHIEVEMENT_TOAST_SLIDE_MS * 2 + ACHIEVEMENT_TOAST_HOLD_MS

def trophy_toast_kind(trophy_id):
    if trophy_id in SECRET_TROPHY_TREE:
        return "challenge"
    if trophy_id in EQUIPMENT_TROPHY_TREE:
        return "goal"
    return "task"

def trophy_toast_header(kind):
    if kind == "challenge":
        return "Défi relevé !"
    if kind == "goal":
        return "Objectif atteint !"
    return "Progrès réalisé !"

def trophy_toast_title(trophy_id, fallback=""):
    for tree in (SURVIVAL_TROPHY_TREE, EQUIPMENT_TROPHY_TREE, SECRET_TROPHY_TREE):
        if trophy_id in tree:
            return tree[trophy_id]["name"]
    return fallback or "Succès"

def enqueue_achievement_toast(queue, trophy_id, title=None):
    kind = trophy_toast_kind(trophy_id)
    queue.append({
        "id": trophy_id,
        "kind": kind,
        "header": trophy_toast_header(kind),
        "title": trophy_toast_title(trophy_id, title),
        "start": None,
    })

def update_achievement_toasts(queue, music=None, sfx_volume=0.6):
    if not queue:
        return
    now = pygame.time.get_ticks()
    toast = queue[0]
    if toast["start"] is None:
        toast["start"] = now
        if music is not None:
            music.play_sfx("success", sfx_volume)
    if now - toast["start"] >= ACHIEVEMENT_TOAST_TOTAL_MS:
        queue.pop(0)

def _toast_slide_offset(elapsed, toast_w):
    slide = ACHIEVEMENT_TOAST_SLIDE_MS
    hold = ACHIEVEMENT_TOAST_HOLD_MS
    travel = toast_w + 16

    def ease(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    if elapsed < slide:
        return travel * (1.0 - ease(elapsed / slide))
    if elapsed < slide + hold:
        return 0.0
    return travel * ease((elapsed - slide - hold) / slide)

def draw_achievement_toasts(screen, queue):
    if not queue:
        return
    toast = queue[0]
    if toast["start"] is None:
        return
    elapsed = pygame.time.get_ticks() - toast["start"]
    kind = toast["kind"]
    toast_w = min(320, WINDOW_WIDTH - 16)
    toast_h = 64
    # À gauche, sous le score et les cœurs, pour ne pas couvrir le HUD.
    x = 8 - int(_toast_slide_offset(elapsed, toast_w))
    y = 158
    rect = pygame.Rect(x, y, toast_w, toast_h)
    if kind == "challenge":
        fill, border, slot = (28, 10, 28), (210, 70, 210), (48, 18, 48)
    elif kind == "goal":
        fill, border, slot = (22, 24, 18), (90, 170, 80), (40, 48, 32)
    else:
        fill, border, slot = (24, 24, 24), (150, 80, 200), (42, 42, 48)
    pygame.draw.rect(screen, fill, rect)
    pygame.draw.rect(screen, border, rect, 3)
    slot_rect = pygame.Rect(rect.x + 6, rect.y + 6, 52, 52)
    pygame.draw.rect(screen, slot, slot_rect)
    pygame.draw.rect(screen, (80, 80, 80), slot_rect, 2)
    cx, cy = slot_rect.center
    radius = 16
    star = []
    for i in range(5):
        angle = (i * 2 * math.pi / 5) - math.pi / 2
        star.append((cx + int(radius * math.cos(angle)), cy + int(radius * math.sin(angle))))
        angle2 = angle + math.pi / 5
        star.append((cx + int(radius * 0.42 * math.cos(angle2)), cy + int(radius * 0.42 * math.sin(angle2))))
    pygame.draw.polygon(screen, (255, 215, 40) if kind != "challenge" else (255, 90, 255), star)
    font_h = pygame.font.Font(None, 22)
    font_n = pygame.font.Font(None, 24)
    header_color = (255, 255, 85) if kind != "challenge" else (255, 170, 255)
    header = font_h.render(toast["header"], True, header_color)
    name = font_n.render(str(toast["title"])[:28], True, WHITE)
    text_x = slot_rect.right + 10
    screen.blit(header, (text_x, rect.y + 12))
    screen.blit(name, (text_x, rect.y + 34))

def load_accounts_data():
    """Charge les comptes de cet ordinateur. Le dossier du jeu n'en contient pas."""
    save_file = accounts_save_path()
    if os.path.exists(save_file):
        try:
            with open(save_file, 'r', encoding='utf-8') as f:
                accounts = json.load(f)
                if not isinstance(accounts, list):
                    accounts = []
                for account in accounts:
                    ensure_account_structure(account)
                if apply_cosmetic_unlock_reconciliation(accounts):
                    try:
                        with open(save_file, 'w', encoding='utf-8') as out:
                            json.dump(accounts, out, ensure_ascii=False, indent=2)
                    except OSError:
                        pass
                return accounts
        except Exception as e:
            print(f"Erreur lors du chargement des comptes: {e}")
            return []
    return []

def save_game_data_for_account(account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp=0, battle_pass_claimed_rewards=None, gemme_poche=0, used_stars=None, accounts_list=None, battle_pass_plus_claimed_rewards=None, used_stars_plus=None, pass_plus_purchased=False, last_daily_reward_date=None, login_streak=None, last_login_date=None, streak_claimed_milestones=None, game_character=None, owned_skins=None, owned_accessories=None, equipped_accessories=None):
    """Sauvegarde les données de jeu d'un compte spécifique"""
    # Recharger depuis le disque pour ne pas écraser les autres comptes (ex: paiements marché)
    disk_accounts = load_accounts_data()
    if used_stars is None:
        used_stars = []
    if used_stars_plus is None:
        used_stars_plus = []
    if not (0 <= account_index < len(disk_accounts)):
        return
    existing = disk_accounts[account_index].get('game_data', {})
    if last_daily_reward_date is None:
        last_daily_reward_date = existing.get('last_daily_reward_date', '')
    if login_streak is None:
        login_streak = int(existing.get('login_streak', 0)) if isinstance(existing.get('login_streak', 0), (int, float)) else 0
    if last_login_date is None:
        last_login_date = existing.get('last_login_date', '')
    if streak_claimed_milestones is None:
        streak_claimed_milestones = existing.get('streak_claimed_milestones', [])
    if game_character is None:
        game_character = existing.get('game_character', DEFAULT_GAME_CHARACTER)
    if owned_skins is None:
        owned_skins = existing.get('owned_skins', [])
    if owned_accessories is None:
        owned_accessories = existing.get('owned_accessories', [])
    if equipped_accessories is None:
        equipped_accessories = existing.get('equipped_accessories', {})
    strip_capacites_from_inventaire(inventaire_items)
    if not isinstance(existing, dict):
        existing = {}
    # Conserver ranked (et autres clés) depuis le disque / la mémoire
    mem_gd = {}
    if accounts_list is not None and 0 <= account_index < len(accounts_list):
        mem_gd = accounts_list[account_index].get('game_data') or {}
        if not isinstance(mem_gd, dict):
            mem_gd = {}
    preserved = dict(existing)
    if 'ranked' in mem_gd:
        preserved['ranked'] = mem_gd['ranked']
    if 'character_theme' in mem_gd:
        preserved['character_theme'] = mem_gd['character_theme']
    disk_accounts[account_index]['game_data'] = {
        **preserved,
        'pouvoir_items': pouvoir_items,
        'gadget_items': gadget_items,
        'objet_items': objet_items,
        'capacite_items': capacite_items,
        'inventaire_items': inventaire_items,
        'jeton_poche': jeton_poche,
        'crown_poche': crown_poche,
        'bon_marche_ameliore': bon_marche_ameliore,
        'battle_pass_xp': battle_pass_xp,
        'battle_pass_claimed_rewards': battle_pass_claimed_rewards if battle_pass_claimed_rewards is not None else [],
        'battle_pass_plus_claimed_rewards': battle_pass_plus_claimed_rewards if battle_pass_plus_claimed_rewards is not None else [],
        'gemme_poche': gemme_poche,
        'used_stars': used_stars,
        'used_stars_plus': used_stars_plus,
        'pass_plus_purchased': pass_plus_purchased,
        'battle_pass_month': get_battle_pass_month_str(),
        'battle_pass_pacoin_bank': (
            int((accounts_list[account_index].get('game_data') or {}).get('battle_pass_pacoin_bank', existing.get('battle_pass_pacoin_bank', 0)) or 0)
            if accounts_list is not None and 0 <= account_index < len(accounts_list)
            else int(existing.get('battle_pass_pacoin_bank', 0) or 0)
        ),
        'last_daily_reward_date': last_daily_reward_date,
        'login_streak': login_streak,
        'last_login_date': last_login_date,
        'streak_claimed_milestones': streak_claimed_milestones if streak_claimed_milestones is not None else [],
        'streak_reward_rolls': (mem_gd.get('streak_reward_rolls') or existing.get('streak_reward_rolls') or {}),
        'daily_reward_kind': mem_gd.get('daily_reward_kind') or existing.get('daily_reward_kind') or 'pacoins',
        'game_character': game_character,
        'owned_skins': list(owned_skins) if owned_skins is not None else [],
        'owned_accessories': list(owned_accessories) if owned_accessories is not None else [],
        'equipped_accessories': dict(equipped_accessories) if equipped_accessories is not None else {},
    }
    # Conserver d'éventuels autres champs du compte (trophées, nom, etc.)
    if accounts_list is not None and 0 <= account_index < len(accounts_list):
        for key, value in accounts_list[account_index].items():
            if key != 'game_data':
                disk_accounts[account_index][key] = value
        accounts_list[account_index] = disk_accounts[account_index]
    save_accounts_data(disk_accounts)

def load_game_data_for_account(account_index, accounts=None):
    """Charge les données de jeu d'un compte spécifique (mémoire ou fichier)."""
    if accounts is None:
        accounts = load_accounts_data()
    if 0 <= account_index < len(accounts) and 'game_data' in accounts[account_index]:
        game_data = accounts[account_index]['game_data']
        if not isinstance(game_data, dict):
            game_data = {}
            accounts[account_index]['game_data'] = game_data
        if apply_battle_pass_monthly_reset_if_needed(game_data):
            save_accounts_data(accounts)
        inventaire_loaded = dict(game_data.get('inventaire_items', {}) or {})
        strip_capacites_from_inventaire(inventaire_loaded)
        migrate_legacy_inventaire_items(inventaire_loaded)
        pouvoir_loaded = migrate_legacy_item_list(list(game_data.get('pouvoir_items', []) or []))
        return (
            pouvoir_loaded,
            game_data.get('gadget_items', []),
            game_data.get('objet_items', []),
            game_data.get('capacite_items', []),
            inventaire_loaded,
            game_data.get('jeton_poche', 0),
            game_data.get('crown_poche', 0),
            game_data.get('bon_marche_ameliore', False),
            int(game_data.get('battle_pass_xp', 0)) if isinstance(game_data.get('battle_pass_xp', 0), (int, float)) else 0,
            list(game_data.get('battle_pass_claimed_rewards', []) or []),
            int(game_data.get('gemme_poche', 0)) if isinstance(game_data.get('gemme_poche', 0), (int, float)) else 0,
            list(game_data.get('used_stars', []) or []),
            list(game_data.get('battle_pass_plus_claimed_rewards', []) or []),
            list(game_data.get('used_stars_plus', []) or []),
            bool(game_data.get('pass_plus_purchased', False)),
            game_data.get('last_daily_reward_date', ''),
            int(game_data.get('login_streak', 0)) if isinstance(game_data.get('login_streak', 0), (int, float)) else 0,
            game_data.get('last_login_date', ''),
            game_data.get('streak_claimed_milestones', []),
        )
    return [], [], [], [], {}, 0, 0, False, 0, [], 0, [], [], [], False, '', 0, '', []

def all_battle_pass_rewards_claimed(battle_pass_claimed_rewards, used_stars, max_level=30):
    """Vérifie si toutes les récompenses du battle pass ont été récupérées"""
    for level in range(1, max_level + 1):
        if level not in battle_pass_claimed_rewards and level not in used_stars:
            return False
    return True

def auto_save_account_data(account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards=None, gemme_poche=0, used_stars=None, accounts_list=None, battle_pass_plus_claimed_rewards=None, used_stars_plus=None, pass_plus_purchased=False, last_daily_reward_date=None, login_streak=None, last_login_date=None, streak_claimed_milestones=None, game_character=None, owned_skins=None, owned_accessories=None, equipped_accessories=None):
    """Sauvegarde automatiquement les données du compte actuel"""
    if account_index is not None:
        if battle_pass_claimed_rewards is None:
            battle_pass_claimed_rewards = []
        if used_stars is None:
            used_stars = []
        if battle_pass_plus_claimed_rewards is None:
            battle_pass_plus_claimed_rewards = []
        if used_stars_plus is None:
            used_stars_plus = []
        save_game_data_for_account(account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts_list, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased, last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones, game_character, owned_skins, owned_accessories, equipped_accessories)
