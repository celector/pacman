"""Suivi des trophées, trophées secrets, dons et secret Hector."""

import pygame
import re
from datetime import date, datetime, timedelta

from game.constants import (
    CAPACITE_MAX_LEVEL,
    CREATEUR_LEVELS_NEEDED,
    GAMES_PLAYED_NEEDED,
    GLOBE_TROTTER_MODES,
    HARD_WIN_DIFFICULTIES,
    MILLIONNAIRE_PACOINS,
    MIROIR_DEATHS_NEEDED,
    SAISONNIER_SEASONS_NEEDED,
    SERIE_WINS_NEEDED,
    SHOP_ALL_ITEMS,
    SHOP_CAPACITE_ITEMS,
    SHOP_GADGET_ITEMS,
    SHOP_OBJET_ITEMS,
    SHOP_POUVOIR_ITEMS,
    SIECL_DAYS_NEEDED,
    SOLO_GAME_MODES,
    TROPHY_EQUIP_CAPACITE,
    TROPHY_EQUIP_COMPLET,
    TROPHY_EQUIP_FIRST,
    TROPHY_EQUIP_GADGET,
    TROPHY_EQUIP_OBJET,
    TROPHY_EQUIP_POUVOIR,
    TROPHY_EQUIP_UTILISE,
    TROPHY_SECRET_ANNEE,
    TROPHY_SECRET_CENT,
    TROPHY_SECRET_CHANCE,
    TROPHY_SECRET_COQ,
    TROPHY_SECRET_CREATEUR,
    TROPHY_SECRET_CTRLZ,
    TROPHY_SECRET_DON_HECTOR,
    TROPHY_SECRET_FANTOME_AMI,
    TROPHY_SECRET_FAUCHE,
    TROPHY_SECRET_GLOBE,
    TROPHY_SECRET_MIAM,
    TROPHY_SECRET_MILLION,
    TROPHY_SECRET_MIROIR,
    TROPHY_SECRET_PACIFISTE,
    TROPHY_SECRET_POIL,
    TROPHY_SECRET_REVENDRE,
    TROPHY_SECRET_SAISONNIER,
    TROPHY_SECRET_SERIE,
    TROPHY_SECRET_SIECL,
    TROPHY_SECRET_SILENCE,
    TROPHY_SECRET_SIXSEVEN,
    TROPHY_SECRET_SOMNAMBULE,
    TROPHY_SECRET_VIEUX,
    VIEUX_JOUEUR_DAYS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WIN_LEVEL_BY_DIFFICULTY,
)
from game.catalog import (
    LIVE_KNOWN_WORLD_EVENTS,
    SHAPE_SKIN_BY_ID,
    is_seasonal_shop_item,
    load_live_catalog,
    load_live_events_file,
    refresh_live_event_catalog,
    resolve_shape_skin,
)
from game.creative_data import get_default_creative_maze
from game.market_data import enqueue_market_payment

def count_games_in_two_days(account, now=None):
    now = now or datetime.now()
    cutoff = now - timedelta(days=2)
    count = 0
    for item in (account or {}).get("recent_game_times") or []:
        try:
            t = datetime.fromisoformat(str(item)[:19])
        except ValueError:
            continue
        if t >= cutoff:
            count += 1
    return count

def count_games_played(account):
    try:
        total = int((account or {}).get("secret_games_played") or 0)
    except (TypeError, ValueError):
        total = 0
    if total > 0:
        return total
    return count_games_in_two_days(account)

def record_game_in_two_days(account, now=None):
    """Enregistre une partie. True si 100 parties au total."""
    if account is None:
        return False
    now = now or datetime.now()
    cutoff = now - timedelta(days=2)
    kept = []
    for item in account.get("recent_game_times") or []:
        try:
            t = datetime.fromisoformat(str(item)[:19])
        except ValueError:
            continue
        if t >= cutoff:
            kept.append(t)
    kept.append(now)
    account["recent_game_times"] = [t.isoformat(timespec="seconds") for t in kept]
    try:
        total = int(account.get("secret_games_played") or 0)
    except (TypeError, ValueError):
        total = 0
    total = max(total + 1, len(kept))
    account["secret_games_played"] = total
    return total >= GAMES_PLAYED_NEEDED

def _account_mode_set(account, key):
    raw = (account or {}).get(key) or []
    if isinstance(raw, str):
        return {raw}
    return {str(item) for item in raw if item}

def record_secret_solo_play(account, mode, now=None):
    """Enregistre un mode solo joué la nuit / à l'aube / à midi. Retourne les trophées débloqués."""
    if account is None or mode not in SOLO_GAME_MODES:
        return []
    now = now or datetime.now()
    unlocked = []
    minutes = now.hour * 60 + now.minute
    if minutes >= 22 * 60 + 30:
        night = _account_mode_set(account, "secret_night_modes")
        night.add(mode)
        account["secret_night_modes"] = sorted(night)
        if set(SOLO_GAME_MODES) <= night:
            unlocked.append(TROPHY_SECRET_SOMNAMBULE)
    if now.hour < 4:
        dawn = _account_mode_set(account, "secret_dawn_modes")
        dawn.add(mode)
        account["secret_dawn_modes"] = sorted(dawn)
        if set(SOLO_GAME_MODES) <= dawn:
            unlocked.append(TROPHY_SECRET_COQ)
    if now.hour == 12 and now.minute == 0:
        account["secret_miam"] = True
        unlocked.append(TROPHY_SECRET_MIAM)
    return unlocked

def record_secret_game_win(account, started_at, now=None):
    """Trophées secrets débloqués en gagnant une partie. started_at = datetime de lancement."""
    if account is None:
        return []
    now = now or datetime.now()
    account["secret_had_win"] = True
    unlocked = []
    if now.weekday() == 4 and now.day == 13:
        account["secret_friday13"] = True
        unlocked.append(TROPHY_SECRET_CHANCE)
    if (
        started_at is not None
        and started_at.month == 12
        and started_at.day == 30
        and now.month == 1
        and now.day == 1
        and now.year == started_at.year + 1
    ):
        account["secret_newyear_run"] = True
        unlocked.append(TROPHY_SECRET_ANNEE)
    return unlocked

def inventory_has_items(inventaire_items):
    for data in (inventaire_items or {}).values():
        if isinstance(data, dict) and data.get("type"):
            return True
        if data and not isinstance(data, dict):
            return True
    return False

def _parse_item_date(raw):
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw)[:10]).date()
    except ValueError:
        return None

def exclusive_skin_origin_date(skin_id):
    """Date d'origine d'un skin exclusif (événement / catalogue live)."""
    if not skin_id:
        return None
    refresh_live_event_catalog()
    base_id, _anim = resolve_shape_skin(skin_id)
    if not base_id:
        base_id = str(skin_id)[:-5] if str(skin_id).endswith("_anim") else skin_id
    catalog = load_live_catalog()
    for saved in (catalog.get("by_event") or {}).values():
        ids = set()
        for item in saved.get("skins") or []:
            if isinstance(item, dict) and item.get("id"):
                ids.add(item["id"])
        skin = saved.get("skin")
        if isinstance(skin, dict) and skin.get("id"):
            ids.add(skin["id"])
        if base_id in ids or skin_id in ids:
            origin = _parse_item_date(saved.get("created_from") or saved.get("known_from"))
            if origin:
                return origin
    item = SHAPE_SKIN_BY_ID.get(base_id)
    if not item or not is_seasonal_shop_item(item):
        return None
    event_id = item.get("event")
    events = list(LIVE_KNOWN_WORLD_EVENTS)
    events.extend(load_live_events_file().get("events") or [])
    for ev in events:
        if not isinstance(ev, dict):
            continue
        if ev.get("id") == event_id or ev.get("id") == f"live_{event_id}":
            origin = _parse_item_date(ev.get("known_from") or ev.get("start"))
            if origin:
                return origin
    year_match = re.search(r"(?:19|20)\d{2}$", str(event_id or ""))
    if year_match:
        try:
            return date(int(year_match.group(0)), 6, 15)
        except ValueError:
            return None
    return None

def is_year_old_exclusive_skin(skin_id, today=None):
    origin = exclusive_skin_origin_date(skin_id)
    if origin is None:
        return False
    today = today or date.today()
    return (today - origin).days >= VIEUX_JOUEUR_DAYS

def record_seasonal_skin_purchase(account, skin_id):
    """Enregistre l'achat d'un skin de saison. True si 3 saisons."""
    if account is None or not skin_id:
        return False
    refresh_live_event_catalog()
    base_id, _anim = resolve_shape_skin(skin_id)
    item = SHAPE_SKIN_BY_ID.get(base_id or skin_id)
    season = (item or {}).get("season")
    if not season:
        return False
    seasons = _account_mode_set(account, "secret_season_skins")
    seasons.add(str(season))
    account["secret_season_skins"] = sorted(seasons)
    if len(seasons) >= SAISONNIER_SEASONS_NEEDED:
        account["secret_saisonnier"] = True
        return True
    return False

def record_creative_test(account, key):
    """Enregistre un niveau créatif testé. True si 10 différents."""
    if account is None or not key:
        return False
    tested = _account_mode_set(account, "secret_creative_tested")
    tested.add(str(key)[:80])
    account["secret_creative_tested"] = sorted(tested)[:40]
    if len(tested) >= CREATEUR_LEVELS_NEEDED:
        account["secret_createur"] = True
        return True
    return False

def record_level1_death_streak(account, *, at_level_one):
    if account is None:
        return False
    if at_level_one:
        try:
            n = int(account.get("secret_miroir_streak") or 0) + 1
        except (TypeError, ValueError):
            n = 1
        account["secret_miroir_streak"] = n
        if n >= MIROIR_DEATHS_NEEDED:
            account["secret_miroir"] = True
            return True
        return False
    account["secret_miroir_streak"] = 0
    return False

def record_globe_mode(account, mode, today=None):
    """Enregistre un mode joué aujourd'hui. True si Globe-trotter."""
    if account is None or mode not in GLOBE_TROTTER_MODES:
        return False
    today = (today or date.today()).isoformat()
    data = account.get("secret_globe") or {}
    if not isinstance(data, dict) or data.get("date") != today:
        data = {"date": today, "modes": []}
    modes = set(data.get("modes") or [])
    modes.add(mode)
    data["modes"] = sorted(modes)
    account["secret_globe"] = data
    if set(GLOBE_TROTTER_MODES) <= modes:
        account["secret_globe_trotter"] = True
        return True
    return False

def record_market_skin_sold(account, skin_id, today=None):
    if account is None or not skin_id:
        return
    account["secret_market_sold"] = {
        "date": (today or date.today()).isoformat(),
        "skin_id": str(skin_id),
    }

def record_market_skin_bought(account, skin_id, today=None):
    """True si un autre skin a été racheté le jour d'une vente."""
    if account is None or not skin_id:
        return False
    sold = account.get("secret_market_sold") or {}
    today = (today or date.today()).isoformat()
    if sold.get("date") != today:
        return False
    if str(sold.get("skin_id") or "") == str(skin_id):
        return False
    account["secret_revendre"] = True
    return True

def is_erased_creative_level(maze, ghosts):
    if ghosts:
        return False
    default = get_default_creative_maze()
    return maze == default

def match_account_names(accounts, query, exclude_index=None, limit=6):
    q = (query or "").strip().lower()
    matches = []
    seen = set()
    for i, acc in enumerate(accounts or []):
        if exclude_index is not None and i == exclude_index:
            continue
        name = (acc.get("player_name") or "").strip()
        if not name:
            continue
        low = name.lower()
        if not q or low.startswith(q) or q in low:
            matches.append((i, name))
            seen.add(low)
        if len(matches) >= limit:
            break
    hector = "hector"
    if hector not in seen and (not q or hector.startswith(q) or q in hector):
        current_name = ""
        if exclude_index is not None and 0 <= exclude_index < len(accounts or []):
            current_name = ((accounts[exclude_index] or {}).get("player_name") or "").strip().lower()
        if current_name != hector:
            matches.insert(0, (None, "hector"))
            if len(matches) > limit:
                matches = matches[:limit]
    return matches

def donate_currencies(accounts, from_index, to_index, pacoins, crowns, gems, jeton_poche, crown_poche, gemme_poche, to_name=None):
    """Donne des devises à un autre compte existant. Retourne (p, c, g, ok, message)."""
    def _n(raw):
        text = str(raw or "").strip()
        if text == "":
            return 0
        try:
            return max(0, int(text))
        except (TypeError, ValueError):
            return None

    p, c, g = _n(pacoins), _n(crowns), _n(gems)
    if p is None or c is None or g is None:
        return jeton_poche, crown_poche, gemme_poche, False, "Montant invalide"
    if p == 0 and c == 0 and g == 0:
        return jeton_poche, crown_poche, gemme_poche, False, "Indique un montant"
    if from_index is None:
        return jeton_poche, crown_poche, gemme_poche, False, "Le compte n'existe pas"
    if to_index is None or not (0 <= to_index < len(accounts or [])):
        return jeton_poche, crown_poche, gemme_poche, False, "Le compte n'existe pas"
    if from_index == to_index:
        return jeton_poche, crown_poche, gemme_poche, False, "Pas à soi-même"
    target_name = (accounts[to_index].get("player_name") or to_name or "").strip()
    if not target_name:
        return jeton_poche, crown_poche, gemme_poche, False, "Le compte n'existe pas"
    try:
        have_p, have_c, have_g = int(jeton_poche or 0), int(crown_poche or 0), int(gemme_poche or 0)
    except (TypeError, ValueError):
        have_p = have_c = have_g = 0
    if have_p < p or have_c < c or have_g < g:
        return jeton_poche, crown_poche, gemme_poche, False, "Pas assez"
    enqueue_market_payment(to_index, target_name, p, c, g)
    parts = []
    if p:
        parts.append(f"{p}p")
    if c:
        parts.append(f"{c}c")
    if g:
        parts.append(f"{g}g")
    return have_p - p, have_c - c, have_g - g, True, f"{' '.join(parts)} → {target_name}"

def _donate_amount(raw):
    text = str(raw or "").strip()
    if text == "":
        return 0
    try:
        return max(0, int(text))
    except (TypeError, ValueError):
        return 0

def donate_recap_label(name, pacoins, crowns, gems):
    """Texte du bouton don, ex. « Donner — 10p à hector »."""
    target = (name or "").strip()
    parts = []
    p, c, g = _donate_amount(pacoins), _donate_amount(crowns), _donate_amount(gems)
    if p:
        parts.append(f"{p}p")
    if c:
        parts.append(f"{c}c")
    if g:
        parts.append(f"{g}g")
    if target and parts:
        return f"Donner — {' '.join(parts)} à {target}"
    if target:
        return "Donner — indique un montant"
    if parts:
        return "Donner — indique un compte"
    return "Donner"

def donate_is_ready(name, pacoins, crowns, gems):
    return bool((name or "").strip()) and (
        _donate_amount(pacoins) + _donate_amount(crowns) + _donate_amount(gems) > 0
    )

def resolve_donate_target(accounts, name, exclude_index=None, stored_index=None):
    """Retourne (index ou None, nom) pour le destinataire du don."""
    target = (name or "").strip()
    if stored_index is not None and 0 <= stored_index < len(accounts or []):
        stored_name = ((accounts[stored_index] or {}).get("player_name") or "").strip()
        if stored_name and (not target or stored_name.lower() == target.lower()):
            if exclude_index is None or stored_index != exclude_index:
                return stored_index, stored_name
    if not target:
        return None, ""
    for i, acc in enumerate(accounts or []):
        if exclude_index is not None and i == exclude_index:
            continue
        acc_name = (acc.get("player_name") or "").strip()
        if acc_name.lower() == target.lower():
            return i, acc_name
    return None, target

def apply_donate_from_fields(accounts, from_index, name, pacoins, crowns, gems, jeton_poche, crown_poche, gemme_poche, stored_index=None):
    """Envoie le don saisi. Retourne (p, c, g, ok, message, trophee_anniversaire)."""
    to_index, to_name = resolve_donate_target(accounts, name, from_index, stored_index)
    jeton_poche, crown_poche, gemme_poche, ok, msg = donate_currencies(
        accounts, from_index, to_index, pacoins, crowns, gems,
        jeton_poche, crown_poche, gemme_poche, to_name=to_name,
    )
    birthday = False
    if ok and from_index is not None and 0 <= from_index < len(accounts or []):
        birthday = record_hector_birthday_donate(accounts[from_index], to_name)
    return jeton_poche, crown_poche, gemme_poche, ok, msg, birthday

def record_hector_birthday_donate(account, to_name, now=None):
    """Trophée secret : don à hector le 17 septembre. True si nouvellement débloqué."""
    if account is None or not is_hector_account_name(to_name):
        return False
    if is_hector_account_name(account.get("player_name")):
        return False
    now = now or datetime.now()
    if now.month != 9 or now.day != 17:
        return False
    if account.get("secret_don_hector"):
        return False
    account["secret_don_hector"] = True
    return True

def secret_trophies_from_account(account, login_streak=None):
    earned = []
    if account is None:
        return earned
    if login_streak is None:
        game_data = account.get("game_data") or {}
        try:
            login_streak = int(game_data.get("login_streak") or 0)
        except (TypeError, ValueError):
            login_streak = 0
    if login_streak >= SIECL_DAYS_NEEDED:
        earned.append(TROPHY_SECRET_SIECL)
    if set(SOLO_GAME_MODES) <= _account_mode_set(account, "secret_night_modes"):
        earned.append(TROPHY_SECRET_SOMNAMBULE)
    if set(SOLO_GAME_MODES) <= _account_mode_set(account, "secret_dawn_modes"):
        earned.append(TROPHY_SECRET_COQ)
    try:
        streak = int(account.get("hard_win_streak") or 0)
    except (TypeError, ValueError):
        streak = 0
    if streak >= SERIE_WINS_NEEDED:
        earned.append(TROPHY_SECRET_SERIE)
    if count_games_played(account) >= GAMES_PLAYED_NEEDED:
        earned.append(TROPHY_SECRET_CENT)
    if account.get("secret_miam"):
        earned.append(TROPHY_SECRET_MIAM)
    if account.get("secret_friday13"):
        earned.append(TROPHY_SECRET_CHANCE)
    if account.get("secret_newyear_run"):
        earned.append(TROPHY_SECRET_ANNEE)
    if account.get("secret_silence"):
        earned.append(TROPHY_SECRET_SILENCE)
    game_character = (account.get("game_data") or {}).get("game_character")
    if account.get("secret_vieux") or is_year_old_exclusive_skin(game_character):
        earned.append(TROPHY_SECRET_VIEUX)
    if account.get("secret_poil"):
        earned.append(TROPHY_SECRET_POIL)
    if account.get("secret_pacifiste"):
        earned.append(TROPHY_SECRET_PACIFISTE)
    if account.get("secret_saisonnier") or len(_account_mode_set(account, "secret_season_skins")) >= SAISONNIER_SEASONS_NEEDED:
        earned.append(TROPHY_SECRET_SAISONNIER)
    if account.get("secret_miroir"):
        earned.append(TROPHY_SECRET_MIROIR)
    if account.get("secret_sixseven"):
        earned.append(TROPHY_SECRET_SIXSEVEN)
    if account.get("secret_createur") or len(_account_mode_set(account, "secret_creative_tested")) >= CREATEUR_LEVELS_NEEDED:
        earned.append(TROPHY_SECRET_CREATEUR)
    if account.get("secret_fantome_ami"):
        earned.append(TROPHY_SECRET_FANTOME_AMI)
    if account.get("secret_fauche"):
        earned.append(TROPHY_SECRET_FAUCHE)
    if account.get("secret_millionnaire"):
        earned.append(TROPHY_SECRET_MILLION)
    if account.get("secret_revendre"):
        earned.append(TROPHY_SECRET_REVENDRE)
    if account.get("secret_globe_trotter"):
        earned.append(TROPHY_SECRET_GLOBE)
    if account.get("secret_ctrl_z"):
        earned.append(TROPHY_SECRET_CTRLZ)
    if account.get("secret_don_hector"):
        earned.append(TROPHY_SECRET_DON_HECTOR)
    return earned

def _secret_progress_int(value, default=0):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return default

def secret_trophy_progress_hint(trophy_id, account, login_streak=0, now=None):
    """Piste affichée quand le trophée secret est proche, sinon None."""
    if account is None:
        return None
    now = now or datetime.now()
    gd = account.get("game_data") or {}
    login_streak = _secret_progress_int(login_streak, _secret_progress_int(gd.get("login_streak")))

    if trophy_id == TROPHY_SECRET_SIECL:
        if login_streak >= max(1, SIECL_DAYS_NEEDED // 5):
            return f"Série : {login_streak}/{SIECL_DAYS_NEEDED} jours"
    elif trophy_id == TROPHY_SECRET_CENT:
        n = count_games_played(account)
        if n >= max(1, GAMES_PLAYED_NEEDED // 5):
            return f"Parties : {n}/{GAMES_PLAYED_NEEDED}"
    elif trophy_id == TROPHY_SECRET_SERIE:
        n = _secret_progress_int(account.get("hard_win_streak"))
        if n >= max(1, SERIE_WINS_NEEDED // 3):
            return f"Victoires d'affilée : {n}/{SERIE_WINS_NEEDED}"
    elif trophy_id == TROPHY_SECRET_SOMNAMBULE:
        n = len(_account_mode_set(account, "secret_night_modes") & set(SOLO_GAME_MODES))
        if n:
            return f"Modes après 22h30 : {n}/{len(SOLO_GAME_MODES)}"
    elif trophy_id == TROPHY_SECRET_COQ:
        n = len(_account_mode_set(account, "secret_dawn_modes") & set(SOLO_GAME_MODES))
        if n:
            return f"Modes avant 4h : {n}/{len(SOLO_GAME_MODES)}"
    elif trophy_id == TROPHY_SECRET_SAISONNIER:
        n = len(_account_mode_set(account, "secret_season_skins"))
        if n:
            return f"Saisons : {n}/{SAISONNIER_SEASONS_NEEDED}"
    elif trophy_id == TROPHY_SECRET_CREATEUR:
        n = len(_account_mode_set(account, "secret_creative_tested"))
        if n:
            return f"Niveaux testés : {n}/{CREATEUR_LEVELS_NEEDED}"
    elif trophy_id == TROPHY_SECRET_MIROIR:
        n = _secret_progress_int(account.get("secret_miroir_streak"))
        if n >= max(1, MIROIR_DEATHS_NEEDED // 3):
            return f"Morts niveau 1 : {n}/{MIROIR_DEATHS_NEEDED}"
    elif trophy_id == TROPHY_SECRET_GLOBE:
        data = account.get("secret_globe") or {}
        if isinstance(data, dict) and data.get("date") == date.today().isoformat():
            n = len(set(data.get("modes") or []) & set(GLOBE_TROTTER_MODES))
            if n:
                return f"Modes aujourd'hui : {n}/{len(GLOBE_TROTTER_MODES)}"
    elif trophy_id == TROPHY_SECRET_MILLION:
        n = _secret_progress_int(gd.get("jeton_poche"))
        if n >= MILLIONNAIRE_PACOINS // 10:
            return f"OrbeCoins : {n}/{MILLIONNAIRE_PACOINS}"
    elif trophy_id == TROPHY_SECRET_CHANCE:
        if now.weekday() == 4:
            return "Un vendredi particulier..."
    elif trophy_id == TROPHY_SECRET_DON_HECTOR:
        if now.month == 9 and 10 <= now.day <= 24:
            return "Un cadeau autour du 17..."
    elif trophy_id == TROPHY_SECRET_ANNEE:
        if (now.month == 12 and now.day >= 29) or (now.month == 1 and now.day == 1):
            return "Une partie à cheval sur l'année..."
    elif trophy_id == TROPHY_SECRET_MIAM:
        if now.hour == 11 or (now.hour == 12 and now.minute == 0):
            return "Autour de midi pile..."
    return None

def campaign_win_level(difficulty):
    return WIN_LEVEL_BY_DIFFICULTY.get(difficulty or "facile", WIN_LEVEL_BY_DIFFICULTY["facile"])

def is_campaign_win(difficulty, completed_level):
    try:
        completed_level = int(completed_level)
    except (TypeError, ValueError):
        return False
    return completed_level >= campaign_win_level(difficulty)

def update_hard_win_streak(account, *, won, difficulty):
    """Série de victoires en difficile/hardcore. Retourne True si le trophée Série est gagné."""
    if account is None:
        return False
    try:
        current = int(account.get("hard_win_streak") or 0)
    except (TypeError, ValueError):
        current = 0
    if won and difficulty in HARD_WIN_DIFFICULTIES:
        current += 1
        account["hard_win_streak"] = current
        return current >= SERIE_WINS_NEEDED
    account["hard_win_streak"] = 0
    return False

def capacities_at_max(capacite_items, bon_marche_ameliore=False):
    items = capacite_items or []
    return bool(bon_marche_ameliore) and all(
        items.count(name) >= level for name, level in CAPACITE_MAX_LEVEL.items()
    )

def grant_max_capacities(capacite_items):
    """Passe toutes les capacités au niveau maximum."""
    items = list(capacite_items or [])
    for name, level in CAPACITE_MAX_LEVEL.items():
        missing = level - items.count(name)
        if missing > 0:
            items.extend([name] * missing)
    return items

def equipment_trophy_progress(pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items=None, bon_marche_ameliore=False):
    """Déblocage des trophées d'équipement selon les descriptions (achats magasin)."""
    gadgets = set(gadget_items or []) & SHOP_GADGET_ITEMS
    pouvoirs = set(pouvoir_items or []) & SHOP_POUVOIR_ITEMS
    objets = set(objet_items or []) & SHOP_OBJET_ITEMS
    capacites = set(capacite_items or []) & SHOP_CAPACITE_ITEMS
    n_g, n_p, n_o, n_c = len(gadgets), len(pouvoirs), len(objets), len(capacites)
    owned_shop = gadgets | pouvoirs | objets | capacites
    all_shop_items = SHOP_ALL_ITEMS <= owned_shop
    return {
        TROPHY_EQUIP_FIRST: n_g + n_p + n_o + n_c >= 1,
        TROPHY_EQUIP_GADGET: n_g >= 1 and n_o >= 1 and n_p >= 1 and n_c >= 1,
        TROPHY_EQUIP_POUVOIR: n_o >= 3,
        TROPHY_EQUIP_OBJET: n_c >= 2,
        TROPHY_EQUIP_CAPACITE: n_g >= 1 and n_p >= 1 and n_o >= 3 and n_c >= 2,
        TROPHY_EQUIP_COMPLET: all_shop_items,
        TROPHY_EQUIP_UTILISE: capacities_at_max(capacite_items, bon_marche_ameliore),
    }

HECTOR_SECRET_CODE = "753951.8462/*-+"

HECTOR_BONUS_AMOUNT = 1_000_000

def is_hector_account_name(name):
    return (name or "").strip().lower() == "hector"

def feed_hector_secret(buffer, raw_ch):
    ch = "." if raw_ch == "," else raw_ch
    nxt = (buffer or "") + ch
    if HECTOR_SECRET_CODE.startswith(nxt):
        return nxt, nxt == HECTOR_SECRET_CODE
    if HECTOR_SECRET_CODE.startswith(ch):
        return ch, ch == HECTOR_SECRET_CODE
    return "", False

def get_hector_bonus_rects():
    y = WINDOW_HEIGHT - 52
    gap = 8
    width = (WINDOW_WIDTH - 24 - 2 * gap) // 3
    pacoins = pygame.Rect(12, y, width, 40)
    couronnes = pygame.Rect(pacoins.right + gap, y, width, 40)
    gemmes = pygame.Rect(couronnes.right + gap, y, width, 40)
    return {"pacoins": pacoins, "couronnes": couronnes, "gemmes": gemmes}
