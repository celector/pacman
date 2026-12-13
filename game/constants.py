"""Constantes globales, initialisation Pygame et rendu des sprites de base."""

import math
import os
import sys
import pygame

_PYGAME_READY = False
_WEB_RUNTIME = sys.platform in ("emscripten", "wasi")
# Sur navigateur : rendu 2× pour éviter le flou (630→1260)
UI_SCALE = 2 if _WEB_RUNTIME else 1


def ensure_pygame():
    """Initialise Pygame quand le runtime est prêt (surtout important sur web/wasm)."""
    global _PYGAME_READY
    if _PYGAME_READY:
        return
    if not hasattr(pygame, "init"):
        return
    if hasattr(pygame, "mixer"):
        try:
            pygame.mixer.pre_init(44100, -16, 2, 1024)
        except Exception:
            pass
    try:
        pygame.init()
    except Exception:
        return
    if hasattr(pygame, "mixer"):
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            pygame.mixer.set_num_channels(24)
        except Exception:
            pass
    # Polices 2× sur le web pour rester lisibles à haute résolution
    if UI_SCALE != 1 and not getattr(pygame.font, "_eaterman_scaled", False):
        _orig_font = pygame.font.Font

        def _scaled_font(name, size):
            if size is None:
                return _orig_font(name, size)
            return _orig_font(name, max(1, int(size * UI_SCALE)))

        pygame.font.Font = _scaled_font
        pygame.font._eaterman_scaled = True
    _PYGAME_READY = True


# Desktop : init tout de suite. Web : sera rappelé depuis main() une fois Pygame prêt.
ensure_pygame()

# Constantes
GAME_TITLE = "Eaterman"

CELL_SIZE = 30 * UI_SCALE

GRID_WIDTH = 21

GRID_HEIGHT = 21

WINDOW_WIDTH = CELL_SIZE * GRID_WIDTH

WINDOW_HEIGHT = CELL_SIZE * GRID_HEIGHT

FPS = 10

BASE_FPS = 10

# Couleurs
BLACK = (0, 0, 0)

YELLOW = (255, 255, 0)

BLUE = (0, 0, 255)

RED = (255, 0, 0)

WHITE = (255, 255, 255)

DARK_BLUE = (0, 0, 150)

GHOST_ORANGE = (255, 165, 0)

GHOST_PINK = (255, 192, 203)

MUNCHER_TEAL = (255, 255, 0)       # hexagone jaune (joueur)

MUNCHER_TEAL_DARK = (200, 170, 0)

ORBE_DESPAWN_FRAMES = 50           # 5 s à 10 FPS

# Affichage en jeu : bleu / rose / orange / rouge
HUNTER_DISPLAY = {
    (0, 0, 255): BLUE,                 # bleu
    (255, 0, 0): RED,                  # rouge
    (255, 165, 0): GHOST_ORANGE,       # orange
    (255, 192, 203): GHOST_PINK,       # rose
    # anciennes teintes zombie / saves → palette classique
    (160, 120, 60): GHOST_ORANGE,
    (90, 110, 90): GHOST_PINK,
    (255, 170, 50): GHOST_ORANGE,
    (95, 115, 145): GHOST_PINK,
    (120, 70, 90): RED,
    (90, 170, 70): BLUE,
    (160, 80, 230): RED,
    (100, 210, 90): BLUE,
    (180, 80, 220): RED,
    (0, 220, 220): BLUE,
}

def _hexagon_points(cx, cy, radius):
    """Hexagone pointu en haut."""
    pts = []
    for i in range(6):
        ang = -math.pi / 2 + i * (math.pi / 3)
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
    return pts

_MUNCHER_SURF_CACHE = {}

def draw_muncher_body(screen, cx, cy, radius, color=None, direction=(1, 0), mouth_open=True, bg=None):
    """Joueur : hexagone avec bouche découpée en transparence (laisse voir le vrai fond)."""
    if color is None:
        color = YELLOW
    r = max(4, int(radius))
    col_key = tuple(color[:3]) if isinstance(color, (list, tuple)) else YELLOW
    dir_key = (int(direction[0]), int(direction[1])) if direction else (0, 0)
    mouth_key = bool(mouth_open) and dir_key != (0, 0)
    cache_key = (r, col_key, dir_key, mouth_key)
    surf = _MUNCHER_SURF_CACHE.get(cache_key)
    if surf is None:
        half = r + 4
        size = half * 2
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pts = _hexagon_points(half, half, r)
        pygame.draw.polygon(surf, col_key, pts)
        pygame.draw.polygon(surf, MUNCHER_TEAL_DARK, pts, 2)
        if mouth_key:
            dx, dy = dir_key
            tip = (half + dx * r * 1.2, half + dy * r * 1.2)
            perp = (-dy * max(3, int(r * 0.52)), dx * max(3, int(r * 0.52)))
            mouth = [(half, half), (tip[0] + perp[0], tip[1] + perp[1]), (tip[0] - perp[0], tip[1] - perp[1])]
            # Découpe transparente (alpha = 0) pour ne jamais dessiner de noir sur le fond
            pygame.draw.polygon(surf, (0, 0, 0, 0), mouth)
        eye_ox = int(r * 0.20) * (-1 if dir_key[0] < 0 else 1)
        eye_oy = -int(r * 0.30)
        if dir_key == (0, -1):
            eye_ox, eye_oy = int(r * 0.28), int(r * 0.12)
        elif dir_key == (0, 1):
            eye_ox, eye_oy = int(r * 0.28), -int(r * 0.18)
        pygame.draw.circle(surf, WHITE, (half + eye_ox, half + eye_oy), max(2, r // 5))
        pygame.draw.circle(surf, BLACK, (half + eye_ox + (-1 if dir_key[0] < 0 else 1), half + eye_oy), max(1, r // 9))
        if len(_MUNCHER_SURF_CACHE) > 256:
            _MUNCHER_SURF_CACHE.clear()
        _MUNCHER_SURF_CACHE[cache_key] = surf
    half = surf.get_width() // 2
    screen.blit(surf, (int(cx) - half, int(cy) - half))

def draw_hunter_body(screen, cx, cy, radius, color, eyes_only=False, show_eyes=True, walk_phase=None):
    """Fantôme classique (dôme + jupe ondulée) — silhouette ≠ hexagone joueur."""
    if eyes_only:
        pygame.draw.circle(screen, WHITE, (cx - 5, cy), 4)
        pygame.draw.circle(screen, WHITE, (cx + 5, cy), 4)
        pygame.draw.circle(screen, BLACK, (cx - 5, cy), 2)
        pygame.draw.circle(screen, BLACK, (cx + 5, cy), 2)
        return
    r = max(5, int(radius))
    body_top = cy - r + 2
    body_bot = cy + r - 2
    # Dôme + corps
    pygame.draw.circle(screen, color, (cx, body_top + r // 2), r)
    pygame.draw.rect(screen, color, (cx - r, body_top + r // 2, r * 2, max(2, body_bot - (body_top + r // 2))))
    # Jupe ondulée (3 festons)
    wave = 0
    if walk_phase is not None:
        wave = int(math.sin(walk_phase) * 2)
    scallop_w = (r * 2) / 3
    skirt = [(cx - r, body_bot - 2)]
    for i in range(4):
        sx = cx - r + i * scallop_w
        sy = body_bot + (3 if i % 2 == 0 else -2) + wave
        skirt.append((int(sx), int(sy)))
    skirt.append((cx + r, body_bot - 2))
    skirt.append((cx + r, body_bot - 6))
    skirt.append((cx - r, body_bot - 6))
    pygame.draw.polygon(screen, color, skirt)
    if show_eyes:
        er = max(2, r // 4)
        pygame.draw.circle(screen, WHITE, (cx - r // 3, cy - 2), er)
        pygame.draw.circle(screen, WHITE, (cx + r // 3, cy - 2), er)
        pygame.draw.circle(screen, BLACK, (cx - r // 3 + 1, cy - 2), max(1, er // 2))
        pygame.draw.circle(screen, BLACK, (cx + r // 3 + 1, cy - 2), max(1, er // 2))

def ghost_avatar_color(avatar_key):
    """Couleur d'un avatar fantôme d'après son nom de fichier."""
    base = os.path.basename(str(avatar_key or "")).lower()
    if "cyan" in base:
        return (0, 230, 240)
    if "orange" in base or "brun" in base:
        return GHOST_ORANGE
    if "rose" in base or "pink" in base:
        return GHOST_PINK
    if "vert" in base or "lime" in base or "green" in base:
        return (80, 220, 100)
    if "blanc" in base or "white" in base or "argent" in base:
        return (230, 240, 255)
    if "violet" in base or "purple" in base:
        return (170, 90, 255)
    if "gris" in base or "gray" in base or "grey" in base:
        return (160, 160, 170)
    if "bleu" in base or "blue" in base:
        return (80, 140, 255)
    # avatar_zombie / avatar1 par défaut : rouge
    return RED

def is_zombie_avatar(avatar_key):
    """True si l'avatar est l'ancien id fantôme/zombie sans image dédiée."""
    if not avatar_key:
        return False
    key = str(avatar_key).lower().replace("\\", "/")
    base = os.path.basename(key)
    if key in ("avatar1", "zombie") or key.endswith("/avatar1"):
        return True
    return base == "avatar_zombie.png"

def is_hex_player_avatar(avatar_key):
    """Avatars joueur à afficher en hexagone jaune."""
    if not avatar_key:
        return False
    key = str(avatar_key).lower().replace("\\", "/")
    base = os.path.basename(key)
    return (
        "pacman" in base
        or "muncher" in base
        or key in ("char_pacman",)
        or base in ("avatar.png",)
    )

def hunter_display_color(color, vulnerable=False, returning=False):
    if vulnerable:
        return BLUE
    if returning:
        return WHITE
    key = tuple(color) if isinstance(color, (list, tuple)) else color
    return HUNTER_DISPLAY.get(key, color)

def draw_orbe_explosion(screen, fx):
    """Onde d'explosion d'orbe (ne casse pas les murs)."""
    t = fx.get("timer", 0)
    dur = max(1, fx.get("duration", 8))
    progress = 1.0 - (t / dur)
    cx = fx["px"]
    cy = fx["py"]
    max_r = fx.get("pixel_radius", 40)
    r = max(2, int(max_r * progress))
    col = (255, 230, 80) if progress < 0.5 else (255, 160, 40)
    pygame.draw.circle(screen, col, (cx, cy), r, max(2, 4 - int(progress * 3)))
    pygame.draw.circle(screen, (255, 255, 200), (cx, cy), max(3, r // 3), 1)

def draw_lightning_bolt(screen, fx):
    """Éclair vertical sur un fantôme touché par l'orbe."""
    cx = fx["px"]
    cy = fx["py"]
    jag = [
        (cx, cy - 18),
        (cx + 4, cy - 8),
        (cx - 3, cy - 2),
        (cx + 5, cy + 6),
        (cx - 2, cy + 14),
    ]
    pygame.draw.lines(screen, (255, 255, 120), False, jag, 3)
    pygame.draw.lines(screen, (180, 220, 255), False, jag, 1)

def draw_tir_shot(screen, fx):
    """Projectile Tir : traverse les murs jusqu'à la cible."""
    t = fx.get("timer", 0)
    dur = max(1, fx.get("duration", 8))
    progress = 1.0 - (t / dur)
    sx, sy = fx["sx"], fx["sy"]
    ex, ey = fx["ex"], fx["ey"]
    hx = sx + (ex - sx) * progress
    hy = sy + (ey - sy) * progress
    # Traînée (traverse les murs visuellement)
    pygame.draw.line(screen, (40, 180, 60), (sx, sy), (hx, hy), 5)
    pygame.draw.line(screen, (120, 255, 140), (sx, sy), (hx, hy), 2)
    # Tête du projectile
    pygame.draw.circle(screen, (255, 220, 80), (int(hx), int(hy)), 8)
    pygame.draw.circle(screen, (255, 140, 0), (int(hx), int(hy)), 5)
    pygame.draw.circle(screen, (255, 255, 220), (int(hx), int(hy)), 2)
    # Flash d'impact en fin de trajectoire
    if progress > 0.75:
        flash = int(6 + 14 * ((progress - 0.75) / 0.25))
        pygame.draw.circle(screen, (180, 255, 120), (ex, ey), flash, 2)
        pygame.draw.circle(screen, (255, 255, 200), (ex, ey), max(3, flash // 2), 1)

TROPHY_FIRST_LEVEL = "premier_niveau"

TROPHY_LEVEL_1_DONE = "niveau_1_fini"

TROPHY_LEVEL_10 = "niveau_10_fini"

TROPHY_END_FACILE = "fin_facile"

TROPHY_END_DIFFICILE = "fin_difficile"

TROPHY_END_HARDCORE = "fin_hardcore"

TROPHY_SURVIVAL_START = "survie_debut"

TROPHY_SURVIVAL_GHOST = "survie_fantome"

TROPHY_SURVIVAL_TUEUR = "survie_tueur"

TROPHY_SURVIVAL_PRODIGE = "survie_tueur_prodige"

TROPHY_SURVIVAL_SERIE = "survie_tueur_serie"

TROPHY_EQUIP_FIRST = "equip_premier_achat"

TROPHY_EQUIP_GADGET = "equip_gadget"

TROPHY_EQUIP_POUVOIR = "equip_pouvoir"

TROPHY_EQUIP_OBJET = "equip_objet"

TROPHY_EQUIP_CAPACITE = "equip_capacite"

TROPHY_EQUIP_EQUIPE = "equip_equipe"

TROPHY_EQUIP_UTILISE = "equip_gadget_utilise"

TROPHY_EQUIP_COMPLET = "equip_collection"

TROPHY_EQUIP_PROS = "equip_vendeur_pouvoir"

TROPHY_SECRET_CODE = "secret_code"

TROPHY_SECRET_SIECL = "secret_siecle"

TROPHY_SECRET_SOMNAMBULE = "secret_somnambule"

TROPHY_SECRET_COQ = "secret_chant_du_coq"

TROPHY_SECRET_SERIE = "secret_serie"

TROPHY_SECRET_CENT = "secret_cent"

TROPHY_SECRET_MIAM = "secret_miam"

TROPHY_SECRET_CHANCE = "secret_chance"

TROPHY_SECRET_ANNEE = "secret_annee"

TROPHY_SECRET_SILENCE = "secret_silence"

TROPHY_SECRET_VIEUX = "secret_vieux_joueur"

TROPHY_SECRET_POIL = "secret_poil"

TROPHY_SECRET_PACIFISTE = "secret_pacifiste"

TROPHY_SECRET_SAISONNIER = "secret_saisonnier"

TROPHY_SECRET_MIROIR = "secret_miroir"

TROPHY_SECRET_SIXSEVEN = "secret_six_seven"

TROPHY_SECRET_CREATEUR = "secret_createur"

TROPHY_SECRET_FANTOME_AMI = "secret_fantome_ami"

TROPHY_SECRET_FAUCHE = "secret_fauche"

TROPHY_SECRET_MILLION = "secret_millionnaire"

TROPHY_SECRET_REVENDRE = "secret_revendre"

TROPHY_SECRET_GLOBE = "secret_globe_trotter"

TROPHY_SECRET_CTRLZ = "secret_ctrl_z"

TROPHY_SECRET_DON_HECTOR = "secret_don_hector"

TOTAL_TROPHY_COUNT = 43

# Récompenses à l'obtention d'un trophée : (pacoins, couronnes, gemmes)
TROPHY_REWARD_NORMAL = (1000, 50, 10)

TROPHY_REWARD_SECRET = (3000, 100, 20)

SOLO_GAME_MODES = ("classic", "ranked")

GLOBE_TROTTER_MODES = ("classic", "ranked", "creative")

SERIE_WINS_NEEDED = 10

GAMES_PLAYED_NEEDED = 100

SIECL_DAYS_NEEDED = 100

SILENCE_RADIO_MS = 10 * 60 * 1000

VIEUX_JOUEUR_DAYS = 365

MIROIR_DEATHS_NEEDED = 7

SIX_SEVEN_PACOINS = 67

FANTOME_AMI_TOUCHES = 10

MILLIONNAIRE_PACOINS = 1_000_000

CREATEUR_LEVELS_NEEDED = 10

SAISONNIER_SEASONS_NEEDED = 3

HARD_WIN_DIFFICULTIES = ("difficile", "hardcore")

# Niveau à terminer pour gagner la partie (classique)
WIN_LEVEL_BY_DIFFICULTY = {
    "facile": 19,
    "moyen": 23,
    "difficile": 30,
    "hardcore": 50,
}

# Structure de l'arbre des trophées de survie (grille de cases)
# Format: {trophy_id: {"name": "...", "description": "...", "position": (col, row), "parents": [...]}}
SURVIVAL_TROPHY_CELL = 70

SURVIVAL_TROPHY_GRID_ORIGIN = (35, 100)

SURVIVAL_TROPHY_TREE = {
    TROPHY_FIRST_LEVEL: {
        "name": "Débuter",
        "description": "Lancer le niveau 1",
        "position": (0, 0),
        "parents": []
    },
    TROPHY_LEVEL_1_DONE: {
        "name": "C'est fait",
        "description": "Terminer le niveau 1",
        "position": (1, 0),
        "parents": [TROPHY_FIRST_LEVEL]
    },
    TROPHY_LEVEL_10: {
        "name": "Paquet",
        "description": "Terminer le niveau 10",
        "position": (2, 0),
        "parents": [TROPHY_LEVEL_1_DONE]
    },
    TROPHY_END_FACILE: {
        "name": "La fin ?",
        "description": "Terminer le dernier niveau",
        "position": (3, 0),
        "parents": [TROPHY_LEVEL_10]
    },
    TROPHY_END_DIFFICILE: {
        "name": "Trop simple",
        "description": "Terminer le dernier niveau en difficile",
        "position": (4, 0),
        "parents": [TROPHY_END_FACILE]
    },
    TROPHY_END_HARDCORE: {
        "name": "La fin !",
        "description": "Terminer le dernier niveau en hardcore",
        "position": (3, 1),
        "parents": [TROPHY_END_FACILE]
    },
    TROPHY_SURVIVAL_GHOST: {
        "name": "Apprenti tueur",
        "description": "Tuer un fantôme",
        "position": (4, 2),
        "parents": []
    },
    TROPHY_SURVIVAL_TUEUR: {
        "name": "Tueur",
        "description": "Tuer 5 fantômes",
        "position": (6, 2),
        "parents": [TROPHY_SURVIVAL_GHOST]
    },
    TROPHY_SURVIVAL_PRODIGE: {
        "name": "Tueur prodige",
        "description": "Tuer 10 fantômes",
        "position": (6, 4),
        "parents": [TROPHY_SURVIVAL_TUEUR]
    },
    TROPHY_SURVIVAL_SERIE: {
        "name": "Tueur en série",
        "description": "Tuer 5 fantômes au niveau 1, en une partie",
        "position": (4, 4),
        "parents": [TROPHY_SURVIVAL_TUEUR]
    }
}

SHOP_GADGET_ITEMS = frozenset({
    "explosion", "vision x", "tir", "feu", "mort",
    "bombe téléguidée", "piège", "tp", "portail", "mur",
})

SHOP_POUVOIR_ITEMS = frozenset({
    "longue vue", "double longue vue", "puenteur", "bon goût", "glace",
    "skin bleu", "skin orange", "skin rose", "skin rouge", "pas d'indigestion",
})

ITEM_RENAME_LEGACY = {
    "bon repas": "puenteur",
}

ITEM_LEGACY_DISPLAY_NAMES = {
    "puenteur": "Puenteur",
}

SHOP_OBJET_ITEMS = frozenset({
    "pièce mythique", "grosse armure", "armure de fer", "flamme", "givre",
    "infra rouge", "bric", "coffre fort", "coffre au trésor", "double gadget",
})

SHOP_CAPACITE_ITEMS = frozenset({
    "bon marché", "gadget", "piquant", "pacgum", "indigestion",
    "bonne vue", "gel", "lunette", "invincibilité", "bonbe",
})

SHOP_ALL_ITEMS = SHOP_GADGET_ITEMS | SHOP_POUVOIR_ITEMS | SHOP_OBJET_ITEMS | SHOP_CAPACITE_ITEMS

CAPACITE_MAX_LEVEL = {
    "bon marché": 10,
    "gadget": 10,
    "piquant": 10,
    "pacgum": 10,
    "indigestion": 10,
    "bonne vue": 10,
    "gel": 10,
    "lunette": 2,
    "invincibilité": 10,
    "bonbe": 3,
}

EQUIPMENT_TROPHY_TREE = {
    TROPHY_EQUIP_FIRST: {
        "name": "Achat",
        "description": "Acheter un item au magasin",
        "position": (0, 2),
        "parents": []
    },
    TROPHY_EQUIP_GADGET: {
        "name": "Polyvalent",
        "description": "Acheter : 1 gadget, un objet, un pouvoir et une capacité",
        "position": (0, 0),
        "parents": [TROPHY_EQUIP_FIRST]
    },
    TROPHY_EQUIP_POUVOIR: {
        "name": "Sac plein",
        "description": "Acheter 3 objets",
        "position": (0, 4),
        "parents": [TROPHY_EQUIP_FIRST]
    },
    TROPHY_EQUIP_OBJET: {
        "name": "Capable",
        "description": "Acheter 2 capacités",
        "position": (2, 2),
        "parents": [TROPHY_EQUIP_FIRST]
    },
    TROPHY_EQUIP_CAPACITE: {
        "name": "PIGEON",
        "description": "Acheter : un gadget, un pouvoir, trois objets et deux capacités",
        "position": (2, 4),
        "parents": [TROPHY_EQUIP_POUVOIR,TROPHY_EQUIP_OBJET]
    },
    TROPHY_EQUIP_EQUIPE: {
        "name": "Vendeur",
        "description": "Vendre 1 item",
        "position": (4, 2),
        "parents": []
    },
    TROPHY_EQUIP_UTILISE: {
        "name": "Pros des pigeons",
        "description": "Toutes les capacités au niveau maximum (cliquer si Gros pigeon est débloqué)",
        "position": (2, 6),
        "parents": [TROPHY_EQUIP_COMPLET,TROPHY_EQUIP_CAPACITE]
    },
    TROPHY_EQUIP_COMPLET: {
        "name": "Gros pigeon",
        "description": "Acheter tous les items du magasin",
        "position": (6, 4),
        "parents": [TROPHY_EQUIP_CAPACITE]
    },
    TROPHY_EQUIP_PROS: {
        "name": "Vendeur de pouvoir",
        "description": "Vendre 5 pouvoirs",
        "position": (6, 2),
        "parents": [TROPHY_EQUIP_EQUIPE]
    },
}

SECRET_TROPHY_TREE = {
    # Rangés en lignes continues (7 par ligne)
    TROPHY_SECRET_SIECL: {
        "name": "Un siècle",
        "description": "Jouer 100 jours d'affilée",
        "position": (0, 0),
        "parents": [],
    },
    TROPHY_SECRET_CENT: {
        "name": "3 chiffres !",
        "description": "Faire 100 parties",
        "position": (1, 0),
        "parents": [],
    },
    TROPHY_SECRET_SERIE: {
        "name": "Série",
        "description": "Gagner 10 parties d'affilée en difficile ou +",
        "position": (2, 0),
        "parents": [],
    },
    TROPHY_SECRET_MIAM: {
        "name": "Miam Miam",
        "description": "Lancer une partie à 12:00 pile",
        "position": (3, 0),
        "parents": [],
    },
    TROPHY_SECRET_CODE: {
        "name": "Le code",
        "description": "Découvrir le code secret",
        "position": (4, 0),
        "parents": [],
    },
    TROPHY_SECRET_CHANCE: {
        "name": "Quelle chance",
        "description": "Gagner une partie un vendredi 13",
        "position": (5, 0),
        "parents": [],
    },
    TROPHY_SECRET_SILENCE: {
        "name": "Silence radio",
        "description": "Rester 10 minutes sur le menu principal sans cliquer",
        "position": (6, 0),
        "parents": [],
    },
    TROPHY_SECRET_VIEUX: {
        "name": "Vieux joueur",
        "description": "Équiper un skin exclusif qui date d'un an",
        "position": (0, 1),
        "parents": [],
    },
    TROPHY_SECRET_POIL: {
        "name": "Poil",
        "description": "Gagner une partie difficile sans aucun item",
        "position": (1, 1),
        "parents": [],
    },
    TROPHY_SECRET_PACIFISTE: {
        "name": "Pacifiste",
        "description": "Terminer une partie sans tuer un seul fantôme",
        "position": (2, 1),
        "parents": [],
    },
    TROPHY_SECRET_SAISONNIER: {
        "name": "Saisonnier",
        "description": "Acheter 3 skins de 3 saisons différentes",
        "position": (3, 1),
        "parents": [],
    },
    TROPHY_SECRET_MIROIR: {
        "name": "Miroir",
        "description": "Mourir 7 fois d'affilée au niveau 1",
        "position": (4, 1),
        "parents": [],
    },
    TROPHY_SECRET_SIXSEVEN: {
        "name": "six seven",
        "description": "Atteindre exactement 67 Pacoins en hardcore",
        "position": (5, 1),
        "parents": [],
    },
    TROPHY_SECRET_CREATEUR: {
        "name": "Créateur",
        "description": "Tester 10 niveaux créatifs différents",
        "position": (6, 1),
        "parents": [],
    },
    TROPHY_SECRET_SOMNAMBULE: {
        "name": "Somnambule",
        "description": "Jouer chaque mode solo après 22h30",
        "position": (0, 2),
        "parents": [],
    },
    TROPHY_SECRET_ANNEE: {
        "name": "L'année dernière",
        "description": "Commencer une partie le 30 décembre et la finir le 1er janvier",
        "position": (1, 2),
        "parents": [],
    },
    TROPHY_SECRET_COQ: {
        "name": "Au chant du coq",
        "description": "Jouer chaque mode solo avant 4h",
        "position": (2, 2),
        "parents": [],
    },
    TROPHY_SECRET_FANTOME_AMI: {
        "name": "Fantôme ami",
        "description": "Se faire toucher 10 fois sans mourir",
        "position": (3, 2),
        "parents": [],
    },
    TROPHY_SECRET_FAUCHE: {
        "name": "Fauché",
        "description": "Après avoir gagné une partie et gagné de la monnaie, descendre à 0 Pacoins, couronnes et gemmes",
        "position": (4, 2),
        "parents": [],
    },
    TROPHY_SECRET_MILLION: {
        "name": "Millionnaire",
        "description": "Atteindre 1 000 000 Pacoins",
        "position": (5, 2),
        "parents": [],
    },
    TROPHY_SECRET_REVENDRE: {
        "name": "Revendre",
        "description": "Vendre un skin au marché et en racheter un autre le même jour",
        "position": (6, 2),
        "parents": [],
    },
    TROPHY_SECRET_GLOBE: {
        "name": "Globe-trotter",
        "description": "Jouer classique, classé et créatif le même jour",
        "position": (0, 3),
        "parents": [],
    },
    TROPHY_SECRET_CTRLZ: {
        "name": "Ctrl Z",
        "description": "Ouvrir le créatif, tout effacer, sauvegarder, recharger",
        "position": (1, 3),
        "parents": [],
    },
    TROPHY_SECRET_DON_HECTOR: {
        "name": "Anniversaire",
        "description": "Faire un don à hector le 17 septembre",
        "position": (2, 3),
        "parents": [],
    },
}

DEFAULT_GAME_CHARACTER = "char_pacman"

PLAYER_NAME_MAX = 20

MAX_ACCOUNTS_PER_PC = 50

# Labyrinthes (1 = mur, 0 = chemin, 2 = point, 3 = orbe/PG, 4 = portail de sortie)
EXIT_PORTAL_CELL = 4

ORBE_BLAST_BASE_RADIUS = 10  # cases ; l'onde met 1,5 s pour atteindre 10 cases. Orbe+ ajoute +1 par niveau
