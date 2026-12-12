"""Défis du jour / missions quotidiennes pour OrbeRush.

3 objectifs renouvelés chaque jour à minuit, personnalisés par compte ET par date
(tirage déterministe par `(date, compte)`), avec suivi automatique en partie,
récompenses en pacoins / couronnes / gemmes et bonus 3/3 une fois les 3 missions
accomplies.
"""

from datetime import datetime
import hashlib
import math
import random

import pygame


DAILY_QUEST_COUNT = 3

DAILY_QUEST_BONUS_REWARD = {
    "pacoins": 1000,
    "couronnes": 25,
    "gemmes": 20,
}

# Pool de missions quotidiennes variées (8 catégories distinctes, 18 missions)
DAILY_QUEST_POOL = (
    # Pastilles
    {
        "id": "eat_dots_60",
        "category": "dots",
        "event": "eat_dots",
        "title": "Manger 60 pastilles",
        "target": 60,
        "reward_kind": "pacoins",
        "reward_amount": 500,
    },
    {
        "id": "eat_dots_110",
        "category": "dots",
        "event": "eat_dots",
        "title": "Manger 110 pastilles",
        "target": 110,
        "reward_kind": "pacoins",
        "reward_amount": 750,
    },
    {
        "id": "eat_dots_160",
        "category": "dots",
        "event": "eat_dots",
        "title": "Manger 160 pastilles",
        "target": 160,
        "reward_kind": "couronnes",
        "reward_amount": 20,
    },
    # Orbes
    {
        "id": "eat_orbs_5",
        "category": "orbs",
        "event": "eat_orbs",
        "title": "Ramasser 5 orbes",
        "target": 5,
        "reward_kind": "pacoins",
        "reward_amount": 550,
    },
    {
        "id": "eat_orbs_8",
        "category": "orbs",
        "event": "eat_orbs",
        "title": "Ramasser 8 orbes",
        "target": 8,
        "reward_kind": "couronnes",
        "reward_amount": 18,
    },
    {
        "id": "eat_orbs_12",
        "category": "orbs",
        "event": "eat_orbs",
        "title": "Ramasser 12 orbes",
        "target": 12,
        "reward_kind": "gemmes",
        "reward_amount": 12,
    },
    # Fantômes
    {
        "id": "eat_ghosts_4",
        "category": "ghosts",
        "event": "eat_ghosts",
        "title": "Manger 4 fantômes",
        "target": 4,
        "reward_kind": "pacoins",
        "reward_amount": 650,
    },
    {
        "id": "eat_ghosts_8",
        "category": "ghosts",
        "event": "eat_ghosts",
        "title": "Manger 8 fantômes",
        "target": 8,
        "reward_kind": "couronnes",
        "reward_amount": 22,
    },
    {
        "id": "eat_ghosts_12",
        "category": "ghosts",
        "event": "eat_ghosts",
        "title": "Manger 12 fantômes",
        "target": 12,
        "reward_kind": "gemmes",
        "reward_amount": 14,
    },
    # Niveaux terminés
    {
        "id": "win_level_1",
        "category": "level",
        "event": "win_level",
        "title": "Terminer 1 niveau",
        "target": 1,
        "reward_kind": "pacoins",
        "reward_amount": 750,
    },
    {
        "id": "win_level_2",
        "category": "level",
        "event": "win_level",
        "title": "Terminer 2 niveaux",
        "target": 2,
        "reward_kind": "couronnes",
        "reward_amount": 25,
    },
    {
        "id": "win_level_3",
        "category": "level",
        "event": "win_level",
        "title": "Terminer 3 niveaux",
        "target": 3,
        "reward_kind": "gemmes",
        "reward_amount": 16,
    },
    # Sans perdre de vie
    {
        "id": "perfect_level_1",
        "category": "perfect",
        "event": "perfect_level",
        "title": "Finir 1 niveau sans perdre de vie",
        "target": 1,
        "reward_kind": "gemmes",
        "reward_amount": 15,
    },
    # Map créative
    {
        "id": "play_creative_1",
        "category": "creative",
        "event": "play_creative",
        "title": "Jouer 1 map créative",
        "target": 1,
        "reward_kind": "gemmes",
        "reward_amount": 10,
    },
    {
        "id": "play_creative_2",
        "category": "creative",
        "event": "play_creative",
        "title": "Jouer 2 maps créatives",
        "target": 2,
        "reward_kind": "couronnes",
        "reward_amount": 20,
    },
    # Parties jouées
    {
        "id": "play_games_2",
        "category": "games",
        "event": "play_games",
        "title": "Jouer 2 parties",
        "target": 2,
        "reward_kind": "pacoins",
        "reward_amount": 500,
    },
    {
        "id": "play_games_3",
        "category": "games",
        "event": "play_games",
        "title": "Jouer 3 parties",
        "target": 3,
        "reward_kind": "couronnes",
        "reward_amount": 18,
    },
    # Pacoins récoltés
    {
        "id": "collect_pacoins_100",
        "category": "pacoins",
        "event": "collect_pacoins",
        "title": "Récolter 100 pacoins en partie",
        "target": 100,
        "reward_kind": "gemmes",
        "reward_amount": 10,
    },
    {
        "id": "collect_pacoins_200",
        "category": "pacoins",
        "event": "collect_pacoins",
        "title": "Récolter 200 pacoins en partie",
        "target": 200,
        "reward_kind": "couronnes",
        "reward_amount": 24,
    },
)

REWARD_STYLE = {
    "pacoins": ("pacoins", (255, 215, 70)),
    "couronnes": ("couronnes", (255, 165, 55)),
    "gemmes": ("gemmes", (215, 115, 255)),
}

_font_cache = {}


def _get_font(size):
    f = _font_cache.get(size)
    if f is None:
        f = pygame.font.Font(None, size)
        _font_cache[size] = f
    return f


def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")


def _format_fr_date(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return date_str or ""


def get_daily_quest_account_key(account, account_index=None):
    """Retourne un identifiant stable et unique par compte pour le tirage des défis."""
    if isinstance(account, dict):
        saved = account.get("daily_quests_id")
        if isinstance(saved, str) and saved.strip():
            return saved.strip()
        name = str(account.get("player_name") or "").strip().lower()
        if name and account_index is not None:
            key = f"{name}#{account_index}"
        elif name:
            key = name
        elif account_index is not None:
            key = f"slot#{account_index}"
        else:
            key = "default"
        if name or account_index is not None:
            account["daily_quests_id"] = key
        return key
    if account_index is not None:
        return f"slot#{account_index}"
    return "default"


def _quest_title(event, n):
    """Libellé avec le nombre réel, une fois la difficulté appliquée."""
    n = max(1, int(n))
    if event == "eat_dots":
        return f"Manger {n} pastilles"
    if event == "eat_orbs":
        return f"Ramasser {n} orbes"
    if event == "eat_ghosts":
        return f"Manger {n} fantômes"
    if event == "win_level":
        return "Terminer 1 niveau" if n == 1 else f"Terminer {n} niveaux"
    if event == "perfect_level":
        return "Finir 1 niveau sans perdre de vie" if n == 1 else f"Finir {n} niveaux sans perdre de vie"
    if event == "play_creative":
        return "Jouer 1 map créative" if n == 1 else f"Jouer {n} maps créatives"
    if event == "play_games":
        return "Jouer 1 partie" if n == 1 else f"Jouer {n} parties"
    if event == "collect_pacoins":
        return f"Récolter {n} pacoins en partie"
    return f"{n}"


def _pick_template(options, day_index, slot):
    """Palier le plus simple au 1er défi, plus dur ensuite. Tous les 3 jours, on démarre un palier plus haut."""
    ordered = sorted(options, key=lambda o: (int(o["target"]), o["id"]))
    tier = min(len(ordered) - 1, max(0, int(day_index)) // 3 + max(0, int(slot)))
    return ordered[tier]


def _scaled_quest(tpl, day_index, slot):
    """Le nombre demandé grandit chaque jour, et le 3e défi du jour est le plus exigeant."""
    base = max(1, int(tpl["target"]))
    day_factor = min(3.0, 1.0 + max(0, int(day_index)) * 0.15)
    slot_factor = (1.0, 1.15, 1.3)[min(2, max(0, int(slot)))]
    target = max(base, int(round(base * day_factor * slot_factor)))
    reward = max(1, int(round(int(tpl["reward_amount"]) * min(2.0, day_factor) * (1 + slot * 0.08))))
    return target, reward


def generate_daily_quests_for_date(date_str=None, account_key="default", day_index=0):
    """Tire 3 défis variés. Leur objectif monte avec le jour et dans l'ordre du jour."""
    date_str = date_str or get_today_str()
    account_key = str(account_key or "default").strip() or "default"
    try:
        day_index = max(0, int(day_index))
    except (TypeError, ValueError):
        day_index = 0
    seed_bytes = hashlib.sha256(
        f"orberush-daily-quests::{date_str}::{account_key}".encode("utf-8")
    ).digest()
    rng = random.Random(int.from_bytes(seed_bytes, "big"))

    by_category = {}
    for tpl in DAILY_QUEST_POOL:
        by_category.setdefault(tpl["category"], []).append(tpl)

    categories = sorted(by_category.keys())
    rng.shuffle(categories)

    chosen = []
    for cat in categories:
        if len(chosen) >= DAILY_QUEST_COUNT:
            break
        pick = _pick_template(by_category[cat], day_index, len(chosen))
        chosen.append(pick)

    quests = []
    for slot, tpl in enumerate(chosen):
        target, reward = _scaled_quest(tpl, day_index, slot)
        quests.append({
            "id": f"{tpl['id']}_d{day_index}_s{slot}",
            "category": tpl["category"],
            "event": tpl["event"],
            "title": _quest_title(tpl["event"], target),
            "target": target,
            "progress": 0,
            "reward_kind": tpl["reward_kind"],
            "reward_amount": reward,
            "claimed": False,
        })

    return {
        "date": date_str,
        "account_key": account_key,
        "difficulty_day": day_index,
        "quests": quests,
        "bonus_claimed": False,
    }


def ensure_daily_quests(account, today_str=None, account_index=None):
    """S'assure que le compte possède ses 3 défis du jour (propres au compte et à la date).

    Retourne (state, changed).
    """
    today_str = today_str or get_today_str()
    account_key = get_daily_quest_account_key(account, account_index=account_index)
    if not isinstance(account, dict):
        return generate_daily_quests_for_date(today_str, account_key=account_key), False

    try:
        stored_days = max(0, int(account.get("daily_quests_days") or 0))
    except (TypeError, ValueError):
        stored_days = 0

    dq = account.get("daily_quests")
    same_day = (
        isinstance(dq, dict)
        and dq.get("date") == today_str
        and dq.get("account_key") == account_key
        and isinstance(dq.get("quests"), list)
        and len(dq["quests"]) == DAILY_QUEST_COUNT
    )
    if same_day:
        changed = False
        if "bonus_claimed" not in dq:
            dq["bonus_claimed"] = False
            changed = True
        started = any(int(q.get("progress") or 0) > 0 or q.get("claimed") for q in dq["quests"])
        if "difficulty_day" in dq or started:
            return dq, changed
        day_index = int(dq.get("difficulty_day") or 0)
    else:
        day_index = stored_days
        account["daily_quests_days"] = stored_days + 1

    dq = generate_daily_quests_for_date(today_str, account_key=account_key, day_index=day_index)
    if not account.get("daily_quests_days"):
        account["daily_quests_days"] = day_index + 1
    account["daily_quests"] = dq
    return dq, True


def record_daily_quest_event(account, event_name, amount=1, today_str=None, account_index=None):
    """Incrémente les défis correspondant à `event_name`.

    Retourne (newly_completed_quests, changed).
    """
    amount = int(amount or 0)
    if amount <= 0 or not isinstance(account, dict):
        return [], False

    dq, changed = ensure_daily_quests(account, today_str, account_index=account_index)
    newly_completed = []
    for q in dq["quests"]:
        if q.get("event") != event_name:
            continue
        target = max(1, int(q.get("target", 1)))
        prev = int(q.get("progress", 0))
        if prev >= target:
            continue
        nxt = min(target, prev + amount)
        if nxt != prev:
            q["progress"] = nxt
            changed = True
            if nxt >= target:
                newly_completed.append(q)
    return newly_completed, changed


def is_quest_completed(quest):
    return int(quest.get("progress", 0)) >= max(1, int(quest.get("target", 1)))


def all_daily_quests_completed(dq):
    quests = (dq or {}).get("quests") or []
    return len(quests) >= DAILY_QUEST_COUNT and all(is_quest_completed(q) for q in quests)


def count_claimable_daily_quests(account, today_str=None, account_index=None):
    """Nombre de récompenses prêtes à réclamer (défis terminés + bonus 3/3)."""
    if not isinstance(account, dict):
        return 0
    dq, _ = ensure_daily_quests(account, today_str, account_index=account_index)
    ready = 0
    for q in dq["quests"]:
        if is_quest_completed(q) and not q.get("claimed"):
            ready += 1
    if all_daily_quests_completed(dq) and not dq.get("bonus_claimed"):
        ready += 1
    return ready


def claim_daily_quest(account, quest_index, today_str=None, account_index=None):
    """Réclame la récompense d'un défi terminé.

    Retourne (ok, pacoins, crowns, gems, message).
    """
    if not isinstance(account, dict):
        return False, 0, 0, 0, ""
    dq, _ = ensure_daily_quests(account, today_str, account_index=account_index)
    quests = dq["quests"]
    if not (0 <= quest_index < len(quests)):
        return False, 0, 0, 0, ""
    q = quests[quest_index]
    if not is_quest_completed(q) or q.get("claimed"):
        return False, 0, 0, 0, ""
    q["claimed"] = True
    kind = q.get("reward_kind", "pacoins")
    amt = int(q.get("reward_amount", 0))
    p = amt if kind == "pacoins" else 0
    c = amt if kind == "couronnes" else 0
    g = amt if kind == "gemmes" else 0
    label = REWARD_STYLE.get(kind, (kind, (255, 255, 255)))[0]
    return True, p, c, g, f"+{amt} {label} !"


def claim_daily_quests_bonus(account, today_str=None, account_index=None):
    """Réclame le bonus 3/3 une fois les 3 défis terminés.

    Retourne (ok, pacoins, crowns, gems, message).
    """
    if not isinstance(account, dict):
        return False, 0, 0, 0, ""
    dq, _ = ensure_daily_quests(account, today_str, account_index=account_index)
    if not all_daily_quests_completed(dq) or dq.get("bonus_claimed"):
        return False, 0, 0, 0, ""
    dq["bonus_claimed"] = True
    p = DAILY_QUEST_BONUS_REWARD["pacoins"]
    c = DAILY_QUEST_BONUS_REWARD["couronnes"]
    g = DAILY_QUEST_BONUS_REWARD["gemmes"]
    return True, p, c, g, f"BONUS 3/3 ! +{p}p  +{c}c  +{g}g"


def _draw_quest_icon(screen, cx, cy, category, completed=False):
    """Dessine une icône arcade nette dans un médaillon rond."""
    bg = (36, 78, 52) if completed else (32, 38, 64)
    rim = (100, 240, 145) if completed else (115, 165, 255)
    pygame.draw.circle(screen, bg, (cx, cy), 22)
    pygame.draw.circle(screen, rim, (cx, cy), 22, 2)

    if category == "dots":
        for dx, dy, r in ((-8, 4, 4), (0, -6, 5), (9, 4, 4)):
            pygame.draw.circle(screen, (255, 230, 70), (cx + dx, cy + dy), r)
            pygame.draw.circle(screen, (255, 255, 210), (cx + dx - 1, cy + dy - 1), max(1, r // 2))
    elif category == "orbs":
        pygame.draw.circle(screen, (40, 185, 255), (cx, cy), 12)
        pygame.draw.circle(screen, (140, 240, 255), (cx - 2, cy - 2), 7)
        pygame.draw.circle(screen, (255, 255, 255), (cx - 4, cy - 4), 3)
    elif category == "ghosts":
        col = (255, 90, 140)
        pygame.draw.circle(screen, col, (cx, cy - 3), 11)
        pygame.draw.rect(screen, col, (cx - 11, cy - 3, 22, 11))
        for wx in (-7, 0, 7):
            pygame.draw.circle(screen, col, (cx + wx, cy + 8), 4)
        for ex in (-4, 4):
            pygame.draw.circle(screen, (255, 255, 255), (cx + ex, cy - 3), 3)
            pygame.draw.circle(screen, (25, 45, 140), (cx + ex + 1, cy - 3), 1)
    elif category == "level":
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = 13 if i % 2 == 0 else 6
            pts.append((cx + int(math.cos(ang) * rad), cy + int(math.sin(ang) * rad)))
        pygame.draw.polygon(screen, (255, 215, 65), pts)
        pygame.draw.polygon(screen, (255, 248, 200), pts, 1)
    elif category == "perfect":
        # Bouclier + coeur
        shield = [(cx, cy - 13), (cx + 11, cy - 7), (cx + 9, cy + 5), (cx, cy + 13), (cx - 9, cy + 5), (cx - 11, cy - 7)]
        pygame.draw.polygon(screen, (75, 185, 255), shield)
        pygame.draw.polygon(screen, (220, 245, 255), shield, 2)
        pygame.draw.circle(screen, (255, 80, 110), (cx - 3, cy - 2), 3)
        pygame.draw.circle(screen, (255, 80, 110), (cx + 3, cy - 2), 3)
        pygame.draw.polygon(screen, (255, 80, 110), [(cx - 6, cy - 1), (cx + 6, cy - 1), (cx, cy + 6)])
    elif category == "creative":
        # Cube créatif
        top = [(cx, cy - 12), (cx + 11, cy - 6), (cx, cy), (cx - 11, cy - 6)]
        left = [(cx - 11, cy - 6), (cx, cy), (cx, cy + 12), (cx - 11, cy + 6)]
        right = [(cx + 11, cy - 6), (cx, cy), (cx, cy + 12), (cx + 11, cy + 6)]
        pygame.draw.polygon(screen, (150, 235, 255), top)
        pygame.draw.polygon(screen, (90, 165, 245), left)
        pygame.draw.polygon(screen, (190, 115, 255), right)
    elif category == "games":
        tri = [(cx - 6, cy - 10), (cx + 11, cy), (cx - 6, cy + 10)]
        pygame.draw.polygon(screen, (110, 245, 145), tri)
        pygame.draw.polygon(screen, (235, 255, 240), tri, 1)
    else:
        # Pacoins
        pygame.draw.circle(screen, (255, 200, 45), (cx, cy), 12)
        pygame.draw.circle(screen, (255, 240, 140), (cx, cy), 9, 2)
        p_txt = _get_font(20).render("P", True, (110, 62, 10))
        screen.blit(p_txt, p_txt.get_rect(center=(cx, cy + 1)))


def draw_daily_quests_menu_button(screen, window_width, window_height, claimable_count=0):
    """Dessine le bouton DÉFIS en bas à droite du menu principal et retourne son Rect."""
    btn = pygame.Rect(window_width - 150, window_height - 50, 140, 40)
    if claimable_count > 0:
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 220.0)
        fill = (int(22 + 24 * pulse), int(155 + 35 * pulse), int(78 + 20 * pulse))
        border = (255, 230, 90)
    else:
        fill = (95, 55, 165)
        border = (255, 255, 255)

    pygame.draw.rect(screen, fill, btn)
    pygame.draw.rect(screen, border, btn, 3)
    txt = _get_font(32).render("DÉFIS", True, (255, 255, 255))
    screen.blit(txt, txt.get_rect(center=btn.center))

    if claimable_count > 0:
        bx, by = btn.right - 8, btn.top + 6
        pygame.draw.circle(screen, (240, 50, 65), (bx, by), 11)
        pygame.draw.circle(screen, (255, 245, 190), (bx, by), 11, 2)
        b_txt = _get_font(20).render(str(min(9, claimable_count)), True, (255, 255, 255))
        screen.blit(b_txt, b_txt.get_rect(center=(bx, by + 1)))

    return btn


def draw_daily_quests_menu(screen, account, draw_bg_fn, draw_retour_fn, today_str=None, account_index=None):
    """Dessine l'écran DÉFIS DU JOUR.

    Retourne un dict : {"retour": Rect, "claim_buttons": [(index, Rect), ...], "bonus_button": Rect | None}.
    """
    w, h = screen.get_size()
    draw_bg_fn(screen, "rewards")

    dq, _ = ensure_daily_quests(account, today_str, account_index=account_index)
    quests = dq["quests"]
    done_count = sum(1 for q in quests if is_quest_completed(q))

    # Titre + sous-titre (nom du compte + date + progression)
    title = _get_font(52).render("DÉFIS DU JOUR", True, (255, 218, 70))
    screen.blit(title, title.get_rect(center=(w // 2, 42)))

    player_name = str((account or {}).get("player_name") or "").strip() if isinstance(account, dict) else ""
    date_part = _format_fr_date(dq["date"])
    day_n = int(dq.get("difficulty_day") or 0) + 1
    progress = f"{date_part}  •  difficulté {day_n}  •  {done_count}/{DAILY_QUEST_COUNT} terminés"
    sub_str = f"{player_name}  •  {progress}" if player_name else progress
    sub = _get_font(24).render(sub_str, True, (200, 215, 240))
    screen.blit(sub, sub.get_rect(center=(w // 2, 74)))

    retour_button = draw_retour_fn(screen)

    mouse_pos = pygame.mouse.get_pos()
    now_ms = pygame.time.get_ticks()
    pulse = 0.5 + 0.5 * math.sin(now_ms / 220.0)

    card_x = 24
    card_w = w - 48
    card_h = 114
    card_gap = 16
    start_y = 98

    claim_buttons = []

    for idx, q in enumerate(quests):
        cy = start_y + idx * (card_h + card_gap)
        card = pygame.Rect(card_x, cy, card_w, card_h)
        prog = int(q.get("progress", 0))
        target = max(1, int(q.get("target", 1)))
        completed = prog >= target
        claimed = bool(q.get("claimed"))

        if claimed:
            fill = (24, 30, 38)
            border = (85, 115, 95)
        elif completed:
            fill = (24, 52, 44)
            border = (int(110 + 90 * pulse), 240, int(130 + 40 * pulse))
        else:
            fill = (22, 26, 46)
            border = (85, 110, 170)

        pygame.draw.rect(screen, fill, card, border_radius=16)
        pygame.draw.rect(screen, border, card, 3 if (completed and not claimed) else 2, border_radius=16)

        # Icône à gauche
        _draw_quest_icon(screen, card.x + 36, card.centery, q.get("category", "dots"), completed=completed)

        # Titre de la mission
        title_col = (165, 180, 175) if claimed else (255, 255, 255)
        q_title = _get_font(27).render(q.get("title", "Défi"), True, title_col)
        screen.blit(q_title, (card.x + 70, card.y + 16))

        # Récompense
        kind = q.get("reward_kind", "pacoins")
        amt = int(q.get("reward_amount", 0))
        kind_label, kind_col = REWARD_STYLE.get(kind, (kind, (255, 255, 255)))
        rew_txt = _get_font(22).render(
            f"Récompense : +{amt} {kind_label}",
            True,
            kind_col if not claimed else (130, 140, 145),
        )
        screen.blit(rew_txt, (card.x + 70, card.y + 45))

        # Barre de progression
        bar_x = card.x + 70
        bar_y = card.y + 76
        bar_w = card_w - 220
        bar_h = 22
        bar_rect = pygame.Rect(bar_x, bar_y, bar_w, bar_h)
        pygame.draw.rect(screen, (14, 16, 28), bar_rect, border_radius=10)
        ratio = max(0.0, min(1.0, prog / target))
        if ratio > 0:
            fw = max(12, int(bar_w * ratio))
            bar_col = (70, 215, 125) if completed else (70, 175, 255)
            pygame.draw.rect(screen, bar_col, pygame.Rect(bar_x, bar_y, fw, bar_h), border_radius=10)
        pygame.draw.rect(screen, (120, 140, 180), bar_rect, 1, border_radius=10)

        p_txt = _get_font(20).render(f"{prog} / {target}", True, (255, 255, 255))
        screen.blit(p_txt, p_txt.get_rect(center=bar_rect.center))

        # Bouton à droite
        btn = pygame.Rect(card.right - 134, card.centery - 22, 118, 44)
        if claimed:
            pygame.draw.rect(screen, (36, 62, 48), btn, border_radius=10)
            pygame.draw.rect(screen, (95, 170, 120), btn, 2, border_radius=10)
            b_txt = _get_font(22).render("RÉCLAMÉ", True, (150, 230, 175))
            screen.blit(b_txt, b_txt.get_rect(center=btn.center))
        elif completed:
            hovered = btn.collidepoint(mouse_pos)
            b_fill = (55, 215, 115) if hovered else (35, 185, 95)
            pygame.draw.rect(screen, b_fill, btn, border_radius=10)
            pygame.draw.rect(screen, (255, 245, 150), btn, 3, border_radius=10)
            b_txt = _get_font(24).render("RÉCLAMER", True, (255, 255, 255))
            screen.blit(b_txt, b_txt.get_rect(center=btn.center))
            claim_buttons.append((idx, btn))
        else:
            pygame.draw.rect(screen, (34, 38, 60), btn, border_radius=10)
            pygame.draw.rect(screen, (75, 85, 120), btn, 1, border_radius=10)
            b_txt = _get_font(21).render("EN COURS", True, (155, 165, 195))
            screen.blit(b_txt, b_txt.get_rect(center=btn.center))

    # Carte BONUS 3/3 en bas
    bonus_y = start_y + DAILY_QUEST_COUNT * (card_h + card_gap) + 4
    bonus_h = min(116, max(92, h - bonus_y - 16))
    bonus_card = pygame.Rect(card_x, bonus_y, card_w, bonus_h)
    all_done = all_daily_quests_completed(dq)
    bonus_claimed = bool(dq.get("bonus_claimed"))

    if bonus_claimed:
        bfill, bborder = (30, 32, 42), (105, 110, 125)
    elif all_done:
        bfill = (58, 42, 16)
        bborder = (255, int(205 + 45 * pulse), 65)
    else:
        bfill, bborder = (30, 24, 52), (135, 105, 200)

    pygame.draw.rect(screen, bfill, bonus_card, border_radius=16)
    pygame.draw.rect(screen, bborder, bonus_card, 3 if (all_done and not bonus_claimed) else 2, border_radius=16)

    # 3 étoiles de progression à gauche
    for s_i in range(DAILY_QUEST_COUNT):
        sx = bonus_card.x + 26 + s_i * 26
        sy = bonus_card.centery
        lit = s_i < done_count
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rad = 11 if k % 2 == 0 else 5
            pts.append((sx + int(math.cos(ang) * rad), sy + int(math.sin(ang) * rad)))
        pygame.draw.polygon(screen, (255, 215, 55) if lit else (58, 56, 78), pts)
        pygame.draw.polygon(screen, (255, 248, 200) if lit else (95, 95, 125), pts, 1)

    b_head = _get_font(26).render(
        "BONUS 3/3 DÉFIS",
        True,
        (255, 222, 85) if not bonus_claimed else (160, 165, 175),
    )
    screen.blit(b_head, (bonus_card.x + 108, bonus_card.y + 18))

    bp = DAILY_QUEST_BONUS_REWARD["pacoins"]
    bc = DAILY_QUEST_BONUS_REWARD["couronnes"]
    bg = DAILY_QUEST_BONUS_REWARD["gemmes"]
    b_sub = _get_font(20).render(
        f"+{bp} pacoins  •  +{bc} couronnes  •  +{bg} gemmes",
        True,
        (230, 235, 250) if not bonus_claimed else (130, 135, 145),
    )
    screen.blit(b_sub, (bonus_card.x + 108, bonus_card.y + 52))

    bonus_button = None
    bbtn = pygame.Rect(bonus_card.right - 134, bonus_card.centery - 22, 118, 44)
    if bonus_claimed:
        pygame.draw.rect(screen, (40, 62, 48), bbtn, border_radius=10)
        pygame.draw.rect(screen, (95, 170, 120), bbtn, 2, border_radius=10)
        bt = _get_font(22).render("OUVERT", True, (150, 230, 175))
        screen.blit(bt, bt.get_rect(center=bbtn.center))
    elif all_done:
        hovered = bbtn.collidepoint(mouse_pos)
        pygame.draw.rect(screen, (245, 185, 35) if hovered else (220, 155, 20), bbtn, border_radius=10)
        pygame.draw.rect(screen, (255, 250, 205), bbtn, 3, border_radius=10)
        bt = _get_font(24).render("OUVRIR !", True, (30, 20, 5))
        screen.blit(bt, bt.get_rect(center=bbtn.center))
        bonus_button = bbtn
    else:
        pygame.draw.rect(screen, (38, 34, 62), bbtn, border_radius=10)
        pygame.draw.rect(screen, (95, 85, 135), bbtn, 1, border_radius=10)
        bt = _get_font(22).render(f"{done_count} / {DAILY_QUEST_COUNT}", True, (185, 180, 215))
        screen.blit(bt, bt.get_rect(center=bbtn.center))

    return {
        "retour": retour_button,
        "claim_buttons": claim_buttons,
        "bonus_button": bonus_button,
    }
