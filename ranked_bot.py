"""Mode classé contre des bots : rangs, LP et IA adaptative."""
import random

import pygame

_FONT_CACHE = {}
_PACMAN_UI = None


def _font(size):
    f = _FONT_CACHE.get(size)
    if f is None:
        f = pygame.font.Font(None, size)
        _FONT_CACHE[size] = f
    return f


def _pacman_ui():
    """Helpers pacman chargés une seule fois (évite l'import à chaque frame)."""
    global _PACMAN_UI
    if _PACMAN_UI is None:
        from pacman import _draw_page_background, draw_retour_button, _get_page_bg_gradient
        _PACMAN_UI = {
            "bg": _draw_page_background,
            "retour": draw_retour_button,
            "gradient": _get_page_bg_gradient,
        }
    return _PACMAN_UI


def warmup_ranked_ui():
    """Précharge polices + fond classé pour éviter le freeze à l'ouverture."""
    _font(58)
    _font(30)
    _font(24)
    _font(64)
    _font(32)
    _font(26)
    try:
        _pacman_ui()["gradient"]("ranked")
    except Exception:
        pass


# (nom affiché, lp min, lp max, couleur badge, fantômes, passes IA extra, agressivité 0-1)
# Coût LP par niveau (Bronze 1 → Pro 3) : courbe exponentielle.
# Pro 1 = exactement 1 000 000 LP.
_DIVISION_LABELS = ("1", "2", "3")
_DIVISION_COUNT = 3
LP_LEVEL_GROWTH = 1.25    # +25 % à chaque niveau suivant
PRO_LP_TARGET = 1_000_000

_TIER_DEFS = [
    ("Bronze", (205, 127, 50), 2, 0, 0.55),
    ("Argent", (192, 192, 192), 2, 0, 0.65),
    ("Or", (255, 215, 0), 3, 1, 0.72),
    ("Diamant", (120, 200, 255), 3, 1, 0.78),
    ("Platine", (0, 220, 220), 3, 1, 0.82),
    ("Mythique", (180, 80, 255), 4, 2, 0.88),
    ("Legendaire", (255, 140, 40), 4, 2, 0.92),
    ("Champion", (255, 60, 80), 4, 2, 0.95),
    ("Maître", (255, 80, 200), 4, 2, 0.97),
    ("Pro", (255, 220, 90), 4, 3, 0.99),
]

_LEVEL_COUNT = len(_TIER_DEFS) * _DIVISION_COUNT
_PRO_LEVEL = (len(_TIER_DEFS) - 1) * _DIVISION_COUNT  # index de Pro 1
_RAW_LEVEL_WEIGHTS = [LP_LEVEL_GROWTH ** i for i in range(_LEVEL_COUNT)]
_LP_SCALE = PRO_LP_TARGET / sum(_RAW_LEVEL_WEIGHTS[:_PRO_LEVEL])
LEVEL_LP_COSTS = [max(1, int(round(w * _LP_SCALE))) for w in _RAW_LEVEL_WEIGHTS]
# Corrige l'arrondi pour que Pro 1 tombe pile sur 1 000 000 LP
LEVEL_LP_COSTS[_PRO_LEVEL - 1] += PRO_LP_TARGET - sum(LEVEL_LP_COSTS[:_PRO_LEVEL])

LEVEL_LP_STARTS = [0]
for _cost in LEVEL_LP_COSTS[:-1]:
    LEVEL_LP_STARTS.append(LEVEL_LP_STARTS[-1] + _cost)

RANK_TIERS = []
for _i, (_name, _color, _ghosts, _extra, _agg) in enumerate(_TIER_DEFS):
    _lvl0 = _i * _DIVISION_COUNT
    _lp_min = LEVEL_LP_STARTS[_lvl0]
    _tier_span = sum(LEVEL_LP_COSTS[_lvl0:_lvl0 + _DIVISION_COUNT])
    if _name == "Pro":
        # Au-delà de Pro 3 on reste Pro 3
        _lp_max = _lp_min + _tier_span * 20 - 1
    else:
        _lp_max = _lp_min + _tier_span - 1
    RANK_TIERS.append((_name, _lp_min, _lp_max, _color, _ghosts, _extra, _agg))

_LIGHT_TIER_NAMES = frozenset(("Or", "Argent", "Diamant", "Legendaire", "Pro"))
PRO_LP_START = RANK_TIERS[-1][1]  # 1_000_000

LP_WIN = 42
LP_LOSS = 10
LP_WIN_BONUS_STREAK = 6
MATCH_PACOINS_WIN = 120
MATCH_CROWNS_WIN = 1

# Courbe de difficulté : rang (niveaux) + victoires, pas le brut / 1 000 000 LP
LP_DIFFICULTY_CAP = max(1, PRO_LP_START)
WINS_DIFFICULTY_CAP = 50       # ~50 victoires → plafond contribution wins
STREAK_DIFFICULTY_CAP = 10     # série de 10 → bonus max


def difficulty_from_lp(lp, wins=0, win_streak=0):
    """Bots/fantômes plus durs avec le rang (LP) et les victoires. Retourne un dict."""
    try:
        lp = max(0, int(lp))
    except (TypeError, ValueError):
        lp = 0
    try:
        wins = max(0, int(wins))
    except (TypeError, ValueError):
        wins = 0
    try:
        win_streak = max(0, int(win_streak))
    except (TypeError, ValueError):
        win_streak = 0

    # Progression par niveau de rang (Bronze 1 → Pro), bien plus lisible que lp/1e6
    level = _level_index_for_lp(lp)
    t_rank = level / float(max(1, _LEVEL_COUNT - 1))
    t_wins = min(1.0, wins / float(WINS_DIFFICULTY_CAP))
    t_streak = min(1.0, win_streak / float(STREAK_DIFFICULTY_CAP))
    # Rang = base ; victoires accélèrent surtout les fantômes ; série = petit boost
    t = min(1.0, 0.62 * t_rank + 0.28 * t_wins + 0.10 * t_streak)
    t_ghost = min(1.0, 0.50 * t_rank + 0.40 * t_wins + 0.10 * t_streak)
    t_bot = min(1.0, 0.75 * t_rank + 0.20 * t_wins + 0.05 * t_streak)

    mythique_lvl = 5 * _DIVISION_COUNT
    champion_lvl = 7 * _DIVISION_COUNT
    extra = 0
    if level >= champion_lvl or wins >= 35:
        extra = 2
    elif level >= mythique_lvl or wins >= 15:
        extra = 1

    return {
        "scale": t,
        "ghost_speed": 0.28 + 0.82 * t_ghost,     # ~0.28 → ~1.10 (plus vite avec les wins)
        "ambush_steps": 2 + int(round(6 * t_ghost)),
        "chase_accuracy": 0.45 + 0.55 * t_ghost,
        "bot_skill": 0.25 + 0.75 * t_bot,         # bots bien meilleurs avec le rang
        "zone_speed": 1.0 + 1.1 * t,
        "player_extra_ghosts": extra,
    }

BOT_NAMES = [
    "Bot Alpha", "Bot Sigma", "Bot Omega", "Bot Nexus",
    "Bot Vortex", "Bot Shadow", "Bot Prime", "Bot Apex",
]


def default_ranked_stats():
    return {"lp": 0, "wins": 0, "losses": 0, "win_streak": 0, "best_streak": 0}


def normalize_ranked_stats(data):
    if not isinstance(data, dict):
        data = {}
    stats = default_ranked_stats()
    try:
        stats["lp"] = max(0, int(data.get("lp", 0)))
    except (TypeError, ValueError):
        pass
    for key in ("wins", "losses", "win_streak", "best_streak"):
        try:
            stats[key] = max(0, int(data.get(key, 0)))
        except (TypeError, ValueError):
            pass
    return stats


def get_ranked_from_account(accounts, account_index):
    if account_index is None or not (0 <= account_index < len(accounts)):
        return default_ranked_stats()
    game_data = accounts[account_index].get("game_data", {})
    return normalize_ranked_stats(game_data.get("ranked", {}))


def save_ranked_to_account(accounts, account_index, stats, save_fn):
    if account_index is None or not (0 <= account_index < len(accounts)):
        return
    accounts[account_index].setdefault("game_data", {})["ranked"] = normalize_ranked_stats(stats)
    save_fn(accounts)


def _level_index_for_lp(lp):
    """Index 0..N-1 du niveau (Bronze 1 = 0). Au-delà du dernier → dernier niveau."""
    lp = max(0, int(lp))
    for i in range(_LEVEL_COUNT):
        start = LEVEL_LP_STARTS[i]
        end = start + LEVEL_LP_COSTS[i]
        if lp < end or i == _LEVEL_COUNT - 1:
            return i
    return _LEVEL_COUNT - 1


def level_floor_lp(lp):
    """Plancher LP du niveau actuel : on ne peut pas perdre un niveau (ex. Or 2 pile)."""
    return LEVEL_LP_STARTS[_level_index_for_lp(lp)]


def clamp_lp_loss(old_lp, new_lp):
    """Applique une perte de LP sans descendre sous le niveau actuel."""
    floor = level_floor_lp(old_lp)
    return max(floor, max(0, int(new_lp)))


def wall_break_divisor(lp):
    """Diviseur des % de casse des murs : ×1, puis /2 dès Or, /5 dès Légendaire."""
    name = get_tier_info(lp)["name"]
    order = [tier[0] for tier in _TIER_DEFS]
    try:
        idx = order.index(name)
    except ValueError:
        return 1
    if idx >= order.index("Legendaire"):
        return 5
    if idx >= order.index("Or"):
        return 2
    return 1


def lp_after_level_up(lp):
    """LP du début du niveau suivant (Légendaire 1 → Légendaire 2)."""
    lp = max(0, int(lp))
    level = _level_index_for_lp(lp)
    if level >= _LEVEL_COUNT - 1:
        return lp
    return LEVEL_LP_STARTS[level + 1]


def get_tier_info(lp):
    lp = max(0, int(lp))
    level = _level_index_for_lp(lp)
    tier_index = level // _DIVISION_COUNT
    name, lp_min, lp_max, color, ghosts, extra, agg = RANK_TIERS[tier_index]
    sub = (level % _DIVISION_COUNT) + 1
    start = LEVEL_LP_STARTS[level]
    span = LEVEL_LP_COSTS[level]
    if level == _LEVEL_COUNT - 1 and lp >= start + span:
        div_progress = span  # Pro 3 maxé
    else:
        div_progress = max(0, min(span, lp - start))
    tier_end = (
        LEVEL_LP_STARTS[tier_index * _DIVISION_COUNT]
        + sum(LEVEL_LP_COSTS[tier_index * _DIVISION_COUNT:(tier_index + 1) * _DIVISION_COUNT])
        - 1
    )
    return {
        "name": name,
        "division": sub,
        "label": f"{name} {sub}",
        "color": color,
        "ghost_count": ghosts,
        "extra_updates": extra,
        "aggression": agg,
        "lp_min": lp_min,
        "lp_max": tier_end if name != "Pro" else lp_max,
        "lp_progress": div_progress,
        "lp_span": span,
    }


def get_bot_name(lp):
    tier = get_tier_info(lp)
    idx = (lp // 40) % len(BOT_NAMES)
    return f"{BOT_NAMES[idx]} ({tier['label']})"


def apply_match_result(stats, won):
    stats = normalize_ranked_stats(stats)
    old_lp = stats["lp"]
    old_label = get_tier_info(old_lp)["label"]
    if won:
        gain = LP_WIN + min(3, stats["win_streak"]) * LP_WIN_BONUS_STREAK
        stats["lp"] += gain
        stats["wins"] += 1
        stats["win_streak"] += 1
        stats["best_streak"] = max(stats["best_streak"], stats["win_streak"])
        pacoins = 0
        crowns = 0
    else:
        new_lp = clamp_lp_loss(old_lp, stats["lp"] - LP_LOSS)
        gain = new_lp - old_lp
        stats["lp"] = new_lp
        stats["losses"] += 1
        stats["win_streak"] = 0
        pacoins = 0
        crowns = 0
    new_tier = get_tier_info(stats["lp"])
    new_label = new_tier["label"]
    return {
        "stats": stats,
        "won": won,
        "lp_change": gain,
        "old_tier": old_label,
        "new_tier": new_label,
        "tier_color": new_tier["color"],
        "promoted": won and new_label != old_label,
        "demoted": False,  # impossible de perdre un niveau
        "pacoins_reward": pacoins,
        "crowns_reward": crowns,
        "bot_name": get_bot_name(old_lp),
    }


def create_ranked_ghosts(maze, lp, ghost_class, colors, wins=0, win_streak=0):
    """Crée les fantômes bots pour un match classé (plus durs avec LP + victoires)."""
    tier = get_tier_info(lp)
    diff = difficulty_from_lp(lp, wins=wins, win_streak=win_streak)
    count = tier["ghost_count"] + diff["player_extra_ghosts"]
    count = min(6, count)
    spawns = [(10, 9), (11, 9), (9, 9), (10, 8), (12, 9), (8, 9)]
    ghost_colors = [
        colors.get("RED", (255, 0, 0)),
        (255, 165, 0),
        colors.get("BLUE", (0, 0, 255)),
        (255, 105, 180),
        (220, 40, 40),
        (255, 80, 120),
    ]
    ghosts = []
    for i in range(count):
        x, y = spawns[i % len(spawns)]
        color = ghost_colors[i % len(ghost_colors)]
        g = ghost_class(x, y, color)
        g.ranked_chase = True
        g.ranked_aggression = diff["chase_accuracy"]
        if color == colors.get("BLUE"):
            g.set_path(maze)
        ghosts.append(g)
    extra = tier["extra_updates"] + int(diff["scale"] * 2)
    return ghosts, extra


def ghost_chase_direction(ghost, maze, pacman_pos, aggression=0.8):
    """IA de poursuite pour les bots classés."""
    pacman_x, pacman_y = pacman_pos
    dx = pacman_x - ghost.x
    dy = pacman_y - ghost.y
    possible_dirs = []
    if random.random() < aggression:
        if abs(dx) > abs(dy):
            if dx > 0:
                possible_dirs.append((1, 0))
            elif dx < 0:
                possible_dirs.append((-1, 0))
            if dy > 0:
                possible_dirs.append((0, 1))
            elif dy < 0:
                possible_dirs.append((0, -1))
        else:
            if dy > 0:
                possible_dirs.append((0, 1))
            elif dy < 0:
                possible_dirs.append((0, -1))
            if dx > 0:
                possible_dirs.append((1, 0))
            elif dx < 0:
                possible_dirs.append((-1, 0))
    all_dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    for d in possible_dirs + all_dirs:
        if d not in possible_dirs:
            possible_dirs.append(d)
    opposite = (-ghost.direction[0], -ghost.direction[1]) if ghost.direction != (0, 0) else None
    valid = [d for d in possible_dirs if ghost.can_move(d, maze)]
    no_rev = [d for d in valid if d != opposite] if opposite is not None else valid
    pool = no_rev if no_rev else valid
    if pool:
        ghost.direction = pool[0]
    elif not ghost.can_move(ghost.direction, maze):
        ghost.direction = (0, 0)


def draw_ranked_menu(screen, stats, window_width, window_height, colors, show_ranks=False):
    """Menu du mode classé. Retourne dict de rectangles cliquables."""
    ui = _pacman_ui()
    ui["bg"](screen, "ranked")
    font_title = _font(58)
    font = _font(30)
    font_small = _font(24)

    retour = ui["retour"](screen)

    if show_ranks:
        title = font_title.render("Tous les rangs", True, colors["YELLOW"])
        screen.blit(title, title.get_rect(center=(window_width // 2, 36)))
        current = get_tier_info(stats["lp"])
        n_tiers = len(RANK_TIERS)
        row_h = max(36, min(52, (window_height - 90) // n_tiers))
        y = 68
        for name, lp_min, lp_max, color, *_rest in RANK_TIERS:
            is_current = name == current["name"]
            row = pygame.Rect(40, y, window_width - 80, row_h - 4)
            bg = (color[0] // 3, color[1] // 3, color[2] // 3) if not is_current else (
                min(255, color[0] // 2 + 40),
                min(255, color[1] // 2 + 40),
                min(255, color[2] // 2 + 40),
            )
            pygame.draw.rect(screen, bg, row, border_radius=8)
            border_w = 3 if is_current else 2
            pygame.draw.rect(screen, color if is_current else colors["WHITE"], row, border_w, border_radius=8)
            label = f"{name}" + ("  < toi" if is_current else "")
            name_surf = font.render(label, True, colors["WHITE"])
            screen.blit(name_surf, (row.x + 14, row.y + 4))
            if name == "Pro":
                lp_label = f"{lp_min}+ LP (Pro 1)"
            else:
                lp_label = f"{lp_min} - {lp_max} LP"
            if is_current:
                lp_label += f"  -  {current['label']}"
            lp_surf = font_small.render(lp_label, True, (220, 220, 230))
            screen.blit(lp_surf, (row.x + 14, row.y + row_h - 26))
            # Mini badges divisions 1-3
            bx = row.right - 14
            txt_col = colors["BLACK"] if name in _LIGHT_TIER_NAMES else colors["WHITE"]
            for r in reversed(_DIVISION_LABELS):
                mini = pygame.Rect(bx - 24, row.centery - 10, 22, 20)
                pygame.draw.rect(screen, color, mini, border_radius=4)
                rs = font_small.render(r, True, txt_col)
                screen.blit(rs, rs.get_rect(center=mini.center))
                bx -= 26
            y += row_h
        return {"retour": retour, "badge": None, "arena": None, "ranks_panel": True}

    title = font_title.render("Classé", True, colors["YELLOW"])
    screen.blit(title, title.get_rect(center=(window_width // 2, 48)))

    tier = get_tier_info(stats["lp"])
    badge = pygame.Rect(window_width // 2 - 100, 78, 200, 44)
    pygame.draw.rect(screen, tier["color"], badge)
    pygame.draw.rect(screen, colors["WHITE"], badge, 2)
    rank_txt = font.render(
        tier["label"],
        True,
        colors["BLACK"] if tier["name"] in _LIGHT_TIER_NAMES else colors["WHITE"],
    )
    screen.blit(rank_txt, rank_txt.get_rect(center=badge.center))

    bar_w = window_width - 100
    bar_x = 50
    bar_y = 140
    pygame.draw.rect(screen, (40, 40, 40), (bar_x, bar_y, bar_w, 16))
    fill = int(bar_w * tier["lp_progress"] / max(1, tier["lp_span"]))
    pygame.draw.rect(screen, tier["color"], (bar_x, bar_y, fill, 16))
    lp_txt = font_small.render(f"{stats['lp']} LP", True, colors["WHITE"])
    screen.blit(lp_txt, (bar_x, bar_y + 20))

    arena_btn = pygame.Rect(window_width // 2 - 140, 220, 280, 50)
    pygame.draw.rect(screen, (0, 160, 80), arena_btn)
    pygame.draw.rect(screen, colors["WHITE"], arena_btn, 2)
    arena_txt = font.render("JOUER", True, colors["WHITE"])
    screen.blit(arena_txt, arena_txt.get_rect(center=arena_btn.center))

    level_btn = pygame.Rect(window_width // 2 - 140, 286, 280, 44)
    pygame.draw.rect(screen, (90, 70, 160), level_btn)
    pygame.draw.rect(screen, colors["WHITE"], level_btn, 2)
    level_txt = font.render("+1 NIVEAU", True, colors["WHITE"])
    screen.blit(level_txt, level_txt.get_rect(center=level_btn.center))

    return {
        "retour": retour,
        "arena": arena_btn,
        "badge": badge,
        "level_up": level_btn,
        "ranks_panel": False,
    }


def draw_ranked_result(screen, result, window_width, window_height, colors):
    """Écran de fin de match classé (solo ou arène via is_arena)."""
    if result.get("is_arena"):
        from ranked_arena import draw_arena_result
        return draw_arena_result(screen, result, window_width, window_height, colors)
    _pacman_ui()["bg"](screen, "ranked")
    font_title = _font(64)
    font = _font(32)
    font_small = _font(26)

    won = result.get("won", False)
    title_color = (0, 220, 100) if won else (220, 80, 80)
    title_txt = "VICTOIRE !" if won else "DÉFAITE"
    title = font_title.render(title_txt, True, title_color)
    screen.blit(title, title.get_rect(center=(window_width // 2, 70)))

    change = result.get("lp_change", 0)
    sign = "+" if change >= 0 else ""
    lp_line = font.render(f"{sign}{change} LP  ->  {result.get('new_tier', '')}", True, result.get("tier_color", colors["WHITE"]))
    screen.blit(lp_line, lp_line.get_rect(center=(window_width // 2, 140)))

    if result.get("promoted"):
        promo = font.render("Promotion de rang !", True, colors["YELLOW"])
        screen.blit(promo, promo.get_rect(center=(window_width // 2, 175)))
    elif result.get("demoted"):
        dem = font.render("Rétrogradation...", True, (255, 140, 0))
        screen.blit(dem, dem.get_rect(center=(window_width // 2, 175)))

    continue_btn = pygame.Rect(window_width // 2 - 100, 280, 200, 48)
    pygame.draw.rect(screen, (70, 70, 140), continue_btn)
    pygame.draw.rect(screen, colors["WHITE"], continue_btn, 2)
    ct = font.render("CONTINUER", True, colors["WHITE"])
    screen.blit(ct, ct.get_rect(center=continue_btn.center))

    return {"continue": continue_btn}
