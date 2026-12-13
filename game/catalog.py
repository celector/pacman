"""Saisons boutique, événements live, skins de formes et accessoires."""

import json
import math
import os
import pygame
import re
import socket
import threading
import urllib.request
from datetime import date, datetime, timedelta

from game.constants import BLACK, MUNCHER_TEAL, WHITE

SHAPE_SKINS = (
    {"id": "skin_cercle", "name": "Cercle", "color": (255, 210, 40), "price": (300, 2, 1)},
    {"id": "skin_etoile", "name": "Étoile", "color": (255, 180, 50), "price": (400, 3, 1)},
    {"id": "skin_carre", "name": "Carré", "color": (80, 180, 255), "price": (500, 4, 2)},
    {"id": "skin_triangle", "name": "Triangle", "color": (120, 220, 120), "price": (600, 5, 2)},
    {"id": "skin_ovale", "name": "Ovale", "color": (255, 120, 180), "price": (700, 6, 3)},
)

# Skins / accessoires limités par ÉVÉNEMENT (2026–2030).
# Ex: canicule → soleil+ventilo ; JO → médaille+torche ; échecs → cavalier+roi ; conflit fiction → bouclier+casque.
# L'offre du magasin suit la date : hiver en décembre, pas l'événement écrit en dur dans le JSON.
def _sev(skin_id, name, color, event, label, season, visual, price=(9000, 90, 45)):
    return {
        "id": skin_id,
        "name": name,
        "color": color,
        "price": price,
        "season": season,
        "event": event,
        "season_label": label,
        "visual": visual,
    }

SEASONAL_SKINS = (
    # 2026
    _sev("skin_soleil", "Soleil", (255, 160, 30), "canicule_2026", "Canicule 2026", "ete", "soleil", (8000, 80, 40)),
    _sev("skin_medaille", "Médaille", (255, 200, 40), "jo_hiver_2026", "JO hiver 2026", "hiver", "medaille", (10000, 100, 50)),
    _sev("skin_cavalier", "Cavalier", (40, 40, 45), "revolution_echecs_2026", "Révolution échecs", "automne", "cavalier", (11000, 110, 55)),
    _sev("skin_fleur", "Fleur", (255, 140, 200), "renouveau_2026", "Renouveau 2026", "printemps", "fleur", (8000, 80, 40)),
    # 2027
    _sev("skin_eclair", "Éclair", (255, 230, 80), "orage_solaire_2027", "Orage solaire 2027", "ete", "eclair", (9500, 95, 48)),
    _sev("skin_bouclier", "Bouclier", (90, 100, 120), "front_silencieux_2027", "Front silencieux", "automne", "bouclier", (12000, 120, 60)),
    _sev("skin_aurore", "Aurore", (80, 255, 180), "aurore_2027", "Aurores 2027", "hiver", "aurore", (9500, 95, 48)),
    # 2028
    _sev("skin_anneaux", "Anneaux", (40, 120, 220), "jo_ete_2028", "JO été 2028", "ete", "anneaux", (10000, 100, 50)),
    _sev("skin_vague", "Vague", (30, 90, 160), "maree_noire_2028", "Marée noire 2028", "automne", "vague", (10000, 100, 50)),
    _sev("skin_flocon", "Flocon", (180, 220, 255), "grand_froid_2028", "Grand froid 2028", "hiver", "flocon", (8000, 80, 40)),
    # 2029
    _sev("skin_eclipse", "Éclipse", (40, 40, 50), "eclipse_2029", "Éclipse 2029", "ete", "eclipse", (11000, 110, 55)),
    _sev("skin_pixel", "Pixel", (180, 80, 255), "revolution_pixel_2029", "Révolution pixel", "printemps", "pixel", (11000, 110, 55)),
    _sev("skin_feuille", "Feuille", (210, 120, 40), "tempete_sable_2029", "Tempête de sable", "automne", "feuille", (8000, 80, 40)),
    # 2030
    _sev("skin_globe", "Globe", (60, 140, 220), "exposition_2030", "Exposition 2030", "ete", "globe", (10000, 100, 50)),
    _sev("skin_colombe", "Colombe", (240, 240, 245), "paix_2030", "Paix 2030", "printemps", "colombe", (10000, 100, 50)),
    _sev("skin_flocon_noir", "Flocon noir", (60, 60, 70), "neige_noire_2030", "Neige noire 2030", "hiver", "flocon_noir", (11000, 110, 55)),
)

ALL_SHAPE_SKINS = SHAPE_SKINS + SEASONAL_SKINS

SHAPE_SKIN_IDS = {s["id"] for s in ALL_SHAPE_SKINS} | {s["id"] + "_anim" for s in ALL_SHAPE_SKINS}

SHAPE_SKIN_ANIM_PRICE_MULT = (2, 2, 2)

SHAPE_SKIN_BY_ID = {s["id"]: s for s in ALL_SHAPE_SKINS}

SHOP_SEASON_FILE = "pacman_season.json"

_shop_season_cache = {"mtime": None, "data": None}

def load_shop_season_config():
    """Charge saison / événement actifs (fichier config, indépendant de la date PC)."""
    global _shop_season_cache
    path = SHOP_SEASON_FILE
    try:
        mtime = os.path.getmtime(path) if os.path.exists(path) else None
    except OSError:
        mtime = None
    if _shop_season_cache["data"] is not None and _shop_season_cache["mtime"] == mtime:
        return _shop_season_cache["data"]
    data = {
        "active_season": "ete",
        "active_event": "canicule_2026",
        "seasons": {"ete": "Été", "automne": "Automne", "hiver": "Hiver", "printemps": "Printemps"},
        "events": {},
    }
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    data.update(loaded)
        except Exception:
            pass
    # Compat anciens ids d'événements
    legacy_map = {
        "canicule": "canicule_2026",
        "feuilles_dor": "tempete_sable_2029",
        "froid_glacial": "grand_froid_2028",
        "renouveau": "renouveau_2026",
    }
    ev = data.get("active_event")
    if ev in legacy_map:
        data["active_event"] = legacy_map[ev]
    _shop_season_cache = {"mtime": mtime, "data": data}
    return data

def get_active_shop_season(today=None):
    """Saison calendaire : décembre-février = hiver, pas la valeur figée du JSON."""
    today = today or get_shop_reference_date()
    return _season_for_month(today.month)

LIMITED_SKIN_MIN_DAYS = 7
LIMITED_SKIN_MAX_DAYS = 14

# Rotation continue des skins limités : chacun reste entre 1 et 2 semaines (7 à 14 jours).
_LIMITED_ROTATION_ANCHOR = date(2026, 10, 22)
_LIMITED_ROTATION_SCHEDULE = (
    ("jo_hiver_2026", 10),
    ("renouveau_2026", 12),
    ("canicule_2026", 14),
    ("revolution_echecs_2026", 10),
    ("aurore_2027", 14),
    ("orage_solaire_2027", 10),
    ("front_silencieux_2027", 12),
    ("grand_froid_2028", 14),
    ("jo_ete_2028", 10),
    ("maree_noire_2028", 9),
    ("revolution_pixel_2029", 12),
    ("eclipse_2029", 10),
    ("tempete_sable_2029", 11),
    ("paix_2030", 12),
    ("exposition_2030", 10),
    ("neige_noire_2030", 14),
)
_LIMITED_ROTATION_TOTAL_DAYS = sum(days for _, days in _LIMITED_ROTATION_SCHEDULE)

def get_limited_rotation_slot(today=None):
    """Créneau actif de la boutique limitée (chaque skin limité reste 1 à 2 semaines)."""
    today = today or get_shop_reference_date()
    delta = (today - _LIMITED_ROTATION_ANCHOR).days
    cycle_pos = delta % _LIMITED_ROTATION_TOTAL_DAYS
    acc = 0
    for idx, (eid, dur) in enumerate(_LIMITED_ROTATION_SCHEDULE):
        if acc <= cycle_pos < acc + dur:
            day_in_slot = cycle_pos - acc
            start_d = today - timedelta(days=day_in_slot)
            end_d = start_d + timedelta(days=dur - 1)
            prev_eid = _LIMITED_ROTATION_SCHEDULE[(idx - 1) % len(_LIMITED_ROTATION_SCHEDULE)][0]
            skin = next((s for s in SEASONAL_SKINS if s.get("event") == eid), None)
            return {
                "event": eid,
                "prev_event": prev_eid,
                "start": start_d,
                "end": end_d,
                "duration_days": dur,
                "days_left": dur - day_in_slot,
                "skin": skin,
            }
        acc += dur
    eid, dur = _LIMITED_ROTATION_SCHEDULE[0]
    return {
        "event": eid,
        "prev_event": _LIMITED_ROTATION_SCHEDULE[-1][0],
        "start": today,
        "end": today + timedelta(days=dur - 1),
        "duration_days": dur,
        "days_left": dur,
        "skin": next((s for s in SEASONAL_SKINS if s.get("event") == eid), None),
    }

def catalog_event_for_date(today=None):
    """Événement limité actuellement en boutique (rotation de 1 à 2 semaines)."""
    return get_limited_rotation_slot(today)["event"]

def get_active_shop_event_days_left(today=None):
    """Nombre de jours restants (1 à 14) pour le skin limité actuellement en boutique."""
    return int(get_limited_rotation_slot(today)["days_left"])

def get_previous_shop_event(today=None):
    """Retourne l'événement limité précédant celui actuellement en boutique."""
    return get_limited_rotation_slot(today)["prev_event"]

def get_previous_seasonal_skin(today=None):
    """Skin limité de la saison d'avant — jamais un skin encore en boutique maintenant.

    La boutique peut montrer à la fois le limité de rotation (ex. Aurore) et un
    événement live (ex. Cavalier / IA échecs / Tour). On remonte la rotation en
    ignorant tout skin déjà disponible (id ou même nom), puis on prend le
    premier d'une autre saison calendaire.
    Ex. boutique = Cavalier+Aurore → Soleil (Canicule), pas Cavalier.
    """
    today = today or get_shop_reference_date()
    slot = get_limited_rotation_slot(today)
    current = slot.get("skin")
    current_event = slot["event"]
    cur_season = (current or {}).get("season")
    cur_idx = 0
    for i, (eid, _dur) in enumerate(_LIMITED_ROTATION_SCHEDULE):
        if eid == current_event:
            cur_idx = i
            break

    refresh_live_event_catalog()
    now_ids = set()
    now_names = set()
    for skin in list(_LIVE_SKINS) + list(SEASONAL_SKINS):
        if not is_shop_item_available(skin, today=today):
            continue
        if skin.get("id"):
            now_ids.add(skin["id"])
        name = (skin.get("name") or "").strip().lower()
        if name:
            now_names.add(name)

    n = len(_LIMITED_ROTATION_SCHEDULE)

    def _is_current_shop_skin(skin):
        if not skin:
            return True
        if skin.get("id") in now_ids:
            return True
        name = (skin.get("name") or "").strip().lower()
        return bool(name and name in now_names)

    for offset in range(1, n + 1):
        prev_event = _LIMITED_ROTATION_SCHEDULE[(cur_idx - offset) % n][0]
        skin = next((s for s in SEASONAL_SKINS if s.get("event") == prev_event), None)
        if _is_current_shop_skin(skin):
            continue
        # Même saison calendaire que le limité rotation actuel → continuer
        if cur_season and skin.get("season") == cur_season:
            continue
        return skin

    # Repli : premier skin de rotation pas en boutique
    for offset in range(1, n + 1):
        prev_event = _LIMITED_ROTATION_SCHEDULE[(cur_idx - offset) % n][0]
        skin = next((s for s in SEASONAL_SKINS if s.get("event") == prev_event), None)
        if skin and not _is_current_shop_skin(skin):
            return skin

    for skin in SEASONAL_SKINS:
        if skin.get("event") != current_event and not _is_current_shop_skin(skin):
            return skin
    return SEASONAL_SKINS[0] if SEASONAL_SKINS else None

def resolve_shape_skin(skin_id):
    """Retourne (id_base, animé) pour un skin géométrique (catalogue + live)."""
    if not skin_id:
        return None, False
    refresh_live_event_catalog()
    if skin_id.endswith("_anim"):
        base = skin_id[:-5]
        if base in SHAPE_SKIN_BY_ID:
            return base, True
    if skin_id in SHAPE_SKIN_BY_ID:
        return skin_id, False
    return None, False

def get_shape_skin_price(skin_id):
    """Retourne (pacoins, couronnes, gemmes) pour un skin, ou None."""
    base_id, animated = resolve_shape_skin(skin_id)
    if not base_id:
        return None
    skin = SHAPE_SKIN_BY_ID.get(base_id)
    if not skin:
        return None
    pacoins, crowns, gems = skin["price"]
    if animated:
        m_p, m_c, m_g = SHAPE_SKIN_ANIM_PRICE_MULT
        return pacoins * m_p, crowns * m_c, gems * m_g
    return pacoins, crowns, gems

def is_seasonal_shop_item(item):
    return bool(item and (item.get("event") or item.get("season")))

def shop_item_period_label(item):
    if not item:
        return ""
    if item.get("season_label"):
        return item["season_label"]
    event = item.get("event")
    if event:
        # Live event?
        for ev in get_live_events_now():
            if ev.get("id") == event:
                return ev.get("label") or event
        cfg = load_shop_season_config()
        info = (cfg.get("events") or {}).get(event)
        if isinstance(info, dict) and info.get("label"):
            return str(info["label"])
        return str(event)
    season = item.get("season")
    if season:
        cfg = load_shop_season_config()
        return (cfg.get("seasons") or {}).get(season, str(season))
    return "Saisonnier"

# --- Événements réel / auto-publication (1 à 2 semaines : 7 à 14 jours) ---
LIVE_EVENTS_FILE = "pacman_live_events.json"

LIVE_EVENT_MIN_DAYS = 7

LIVE_EVENT_MAX_DAYS = 14

LIVE_ITEMS_PER_EVENT = 3

LIVE_CATALOG_FILE = "pacman_live_catalog.json"

LIVE_DISCOVERY_HOURS = 6

_live_events_cache = {"mtime": None, "data": None, "built_for": None}

_live_discovery_try = {"at": None}

_LIVE_SKINS = []

_LIVE_ACCESSORIES = []

_FR_MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

# Events mondiaux déjà datés : le jeu les publie tout seul à la date, sans rien demander.
LIVE_KNOWN_WORLD_EVENTS = (
    {"id": "live_jo_hiver_2026", "label": "JO d'hiver Milano-Cortina 2026", "category": "jo", "season": "hiver", "known_from": "2026-02-06", "duration_days": 15, "auto_publish": True, "source": "calendrier"},
    {"id": "live_jo_ete_2028", "label": "JO d'été Los Angeles 2028", "category": "jo_ete", "season": "ete", "known_from": "2028-07-14", "duration_days": 15, "auto_publish": True, "source": "calendrier"},
    {"id": "live_eclipse_2029", "label": "Éclipse solaire 2029", "category": "eclipse", "season": "ete", "known_from": "2029-08-01", "duration_days": 5, "auto_publish": True, "source": "calendrier"},
    {"id": "live_expo_2030", "label": "Exposition universelle 2030", "category": "expo", "season": "ete", "known_from": "2030-06-15", "duration_days": 15, "auto_publish": True, "source": "calendrier"},
)

# Mots-clés actu → type d'event (le jeu classe tout seul).
LIVE_DISCOVERY_RULES = (
    (("jeux olympiques d'hiver", "jo d'hiver", "winter olympics", "milano-cortina"), "jo", "hiver", 15, "JO d'hiver"),
    (("jeux olympiques d'été", "jo d'été", "summer olympics", "los angeles 2028"), "jo_ete", "ete", 15, "JO d'été"),
    (("jeux olympiques", "olympic games", "olympics"), "jo", None, 12, "Jeux Olympiques"),
    (("canicule", "vague de chaleur", "heatwave", "heat wave", "record de chaleur", "heat dome"), "canicule", "ete", 10, "Canicule"),
    (("éclipse solaire", "eclipse solaire", "solar eclipse"), "eclipse", "ete", 5, "Éclipse"),
    (("exposition universelle", "world expo", "world's fair"), "expo", "ete", 12, "Expo"),
    (("championnat d'échecs", "world chess", "révolution des échecs", "chess championship"), "echecs", "automne", 10, "Échecs"),
    (("cessez-le-feu", "accord de paix", "peace deal", "trêve"), "paix", "printemps", 8, "Paix"),
    (("guerre", "conflit armé", "invasion militaire", "bombardement"), "conflit", "automne", 8, "Tensions"),
    (("ouragan", "hurricane", "typhon", "tempête violente"), "orage", "ete", 7, "Orage"),
    (("vague de froid", "blizzard", "polar vortex", "grand froid"), "froid", "hiver", 8, "Grand froid"),
    (("intelligence artificielle", "casque vr", "metaverse"), "pixel", "printemps", 7, "Tech"),
)

LIVE_WEATHER_CITIES = (
    (48.85, 2.35),   # Paris
    (40.42, -3.70),  # Madrid
    (41.90, 12.50),  # Rome
    (37.98, 23.73),  # Athènes
    (43.30, 5.37),   # Marseille
)

# Plusieurs skins + accessoires par type d'événement.
# Une 2e canicule n'aura jamais les mêmes objets que la 1re.
LIVE_CATEGORY_VARIANTS = {
    "canicule": [
        {"skin_visual": "soleil", "acc_visual": "ventilo", "skin_name": "Soleil", "acc_name": "Ventilo", "color": (255, 160, 30), "color_key": "ete", "season": "ete"},
        {"skin_visual": "cactus", "acc_visual": "lunettes_soleil", "skin_name": "Cactus", "acc_name": "Lunettes de soleil", "color": (60, 160, 70), "color_key": "ete", "season": "ete"},
        {"skin_visual": "thermo", "acc_visual": "gourde", "skin_name": "Thermo", "acc_name": "Gourde", "color": (220, 50, 50), "color_key": "ete", "season": "ete"},
        {"skin_visual": "palmier", "acc_visual": "chapeau_paille", "skin_name": "Palmier", "acc_name": "Chapeau de paille", "color": (40, 150, 80), "color_key": "ete", "season": "ete"},
        {"skin_visual": "mirage", "acc_visual": "parasol", "skin_name": "Mirage", "acc_name": "Parasol", "color": (255, 210, 90), "color_key": "or", "season": "ete"},
        {"skin_visual": "etoile", "acc_visual": "filet", "skin_name": "Étoile chaude", "acc_name": "Filet d'ombre", "color": (255, 90, 40), "color_key": "ete", "season": "ete"},
    ],
    "jo": [
        {"skin_visual": "medaille", "acc_visual": "torche", "skin_name": "Médaille", "acc_name": "Torche", "color": (255, 200, 40), "color_key": "or", "season": "hiver"},
        {"skin_visual": "flocon", "acc_visual": "bonnet", "skin_name": "Piste", "acc_name": "Bonnet JO", "color": (180, 220, 255), "color_key": "hiver", "season": "hiver"},
        {"skin_visual": "anneaux", "acc_visual": "sifflet", "skin_name": "Anneaux", "acc_name": "Sifflet", "color": (40, 120, 220), "color_key": "jo", "season": "hiver"},
    ],
    "jo_ete": [
        {"skin_visual": "anneaux", "acc_visual": "sifflet", "skin_name": "Anneaux", "acc_name": "Sifflet JO", "color": (40, 120, 220), "color_key": "jo", "season": "ete"},
        {"skin_visual": "medaille", "acc_visual": "torche", "skin_name": "Or", "acc_name": "Torche été", "color": (255, 200, 40), "color_key": "or", "season": "ete"},
        {"skin_visual": "soleil", "acc_visual": "badge", "skin_name": "Stade", "acc_name": "Badge JO", "color": (255, 160, 30), "color_key": "jo", "season": "ete"},
    ],
    "echecs": [
        {"skin_visual": "cavalier", "acc_visual": "roi_echecs", "skin_name": "Cavalier", "acc_name": "Roi", "color": (40, 40, 45), "color_key": "echecs", "season": "automne"},
        {"skin_visual": "pixel", "acc_visual": "casque_vr", "skin_name": "IA échecs", "acc_name": "Casque analyse", "color": (180, 80, 255), "color_key": "pixel", "season": "automne"},
        {"skin_visual": "bouclier", "acc_visual": "badge", "skin_name": "Tour", "acc_name": "Insigne", "color": (90, 100, 120), "color_key": "fer", "season": "automne"},
    ],
    "conflit": [
        {"skin_visual": "bouclier", "acc_visual": "casque", "skin_name": "Bouclier", "acc_name": "Casque", "color": (90, 100, 120), "color_key": "fer", "season": "automne"},
        {"skin_visual": "eclair", "acc_visual": "antenne", "skin_name": "Alerte", "acc_name": "Radio", "color": (255, 230, 80), "color_key": "or", "season": "automne"},
        {"skin_visual": "colombe", "acc_visual": "olive", "skin_name": "Trêve", "acc_name": "Olive", "color": (240, 240, 245), "color_key": "paix", "season": "automne"},
    ],
    "guerre": [
        {"skin_visual": "bouclier", "acc_visual": "casque", "skin_name": "Bouclier", "acc_name": "Casque", "color": (90, 100, 120), "color_key": "fer", "season": "automne"},
        {"skin_visual": "eclair", "acc_visual": "antenne", "skin_name": "Alerte", "acc_name": "Radio", "color": (255, 230, 80), "color_key": "or", "season": "automne"},
        {"skin_visual": "colombe", "acc_visual": "olive", "skin_name": "Trêve", "acc_name": "Olive", "color": (240, 240, 245), "color_key": "paix", "season": "automne"},
    ],
    "eclipse": [
        {"skin_visual": "eclipse", "acc_visual": "lunettes_eclipse", "skin_name": "Éclipse", "acc_name": "Lunettes", "color": (40, 40, 50), "color_key": "noir", "season": "ete"},
        {"skin_visual": "soleil", "acc_visual": "lunettes_soleil", "skin_name": "Couronne solaire", "acc_name": "Filtres", "color": (255, 160, 30), "color_key": "noir", "season": "ete"},
        {"skin_visual": "flocon_noir", "acc_visual": "masque", "skin_name": "Ombre", "acc_name": "Masque", "color": (60, 60, 70), "color_key": "noir", "season": "ete"},
    ],
    "expo": [
        {"skin_visual": "globe", "acc_visual": "badge", "skin_name": "Globe", "acc_name": "Badge", "color": (60, 140, 220), "color_key": "jo", "season": "ete"},
        {"skin_visual": "pixel", "acc_visual": "casque_vr", "skin_name": "Pavillon", "acc_name": "Visio", "color": (180, 80, 255), "color_key": "pixel", "season": "ete"},
        {"skin_visual": "medaille", "acc_visual": "torche", "skin_name": "Inauguration", "acc_name": "Flambeau", "color": (255, 200, 40), "color_key": "or", "season": "ete"},
    ],
    "paix": [
        {"skin_visual": "colombe", "acc_visual": "olive", "skin_name": "Colombe", "acc_name": "Olive", "color": (240, 240, 245), "color_key": "paix", "season": "printemps"},
        {"skin_visual": "fleur", "acc_visual": "couronne_fleurs", "skin_name": "Fleur", "acc_name": "Couronne", "color": (255, 140, 200), "color_key": "printemps", "season": "printemps"},
        {"skin_visual": "globe", "acc_visual": "badge", "skin_name": "Accord", "acc_name": "Sceau", "color": (60, 140, 220), "color_key": "jo", "season": "printemps"},
    ],
    "pixel": [
        {"skin_visual": "pixel", "acc_visual": "casque_vr", "skin_name": "Pixel", "acc_name": "Casque VR", "color": (180, 80, 255), "color_key": "pixel", "season": "printemps"},
        {"skin_visual": "eclair", "acc_visual": "antenne", "skin_name": "Circuit", "acc_name": "Antenne", "color": (255, 230, 80), "color_key": "or", "season": "printemps"},
        {"skin_visual": "globe", "acc_visual": "badge", "skin_name": "Réseau", "acc_name": "Pass", "color": (60, 140, 220), "color_key": "jo", "season": "printemps"},
    ],
    "orage": [
        {"skin_visual": "eclair", "acc_visual": "antenne", "skin_name": "Éclair", "acc_name": "Antenne", "color": (255, 230, 80), "color_key": "or", "season": "ete"},
        {"skin_visual": "aurore", "acc_visual": "lunettes_polaires", "skin_name": "Aurore", "acc_name": "Lunettes", "color": (80, 255, 180), "color_key": "hiver", "season": "ete"},
        {"skin_visual": "vague", "acc_visual": "filet", "skin_name": "Orage", "acc_name": "Filet", "color": (30, 90, 160), "color_key": "bleu", "season": "ete"},
    ],
    "froid": [
        {"skin_visual": "flocon", "acc_visual": "bonnet", "skin_name": "Flocon", "acc_name": "Bonnet", "color": (180, 220, 255), "color_key": "hiver", "season": "hiver"},
        {"skin_visual": "flocon_noir", "acc_visual": "masque", "skin_name": "Givre", "acc_name": "Masque", "color": (60, 60, 70), "color_key": "noir", "season": "hiver"},
        {"skin_visual": "aurore", "acc_visual": "lunettes_polaires", "skin_name": "Aurore", "acc_name": "Lunettes", "color": (80, 255, 180), "color_key": "hiver", "season": "hiver"},
    ],
    "default": [
        {"skin_visual": "soleil", "acc_visual": "badge", "skin_name": "Live", "acc_name": "Badge live", "color": (255, 180, 60), "color_key": "or", "season": "ete"},
        {"skin_visual": "etoile", "acc_visual": "badge", "skin_name": "Actu", "acc_name": "Pin", "color": (255, 210, 40), "color_key": "or", "season": "ete"},
        {"skin_visual": "globe", "acc_visual": "antenne", "skin_name": "Monde", "acc_name": "Antenne", "color": (60, 140, 220), "color_key": "jo", "season": "ete"},
    ],
}

def clamp_live_duration_days(value):
    try:
        days = int(value)
    except (TypeError, ValueError):
        days = LIVE_EVENT_MIN_DAYS
    return max(LIVE_EVENT_MIN_DAYS, min(LIVE_EVENT_MAX_DAYS, days))

def get_shop_reference_date():
    """Date de référence pour les events live (actualité). Overridable dans le JSON."""
    data = load_live_events_file()
    ref = data.get("reference_date")
    if ref:
        try:
            return date.fromisoformat(str(ref)[:10])
        except ValueError:
            pass
    return date.today()

def load_live_events_file():
    """Charge le fil d'événements réels (fichier local + option feed_url)."""
    global _live_events_cache
    path = LIVE_EVENTS_FILE
    try:
        mtime = os.path.getmtime(path) if os.path.exists(path) else None
    except OSError:
        mtime = None
    if _live_events_cache["data"] is not None and _live_events_cache["mtime"] == mtime:
        return _live_events_cache["data"]
    data = {"feed_url": None, "reference_date": None, "events": []}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    data.update(loaded)
        except Exception:
            pass
    feed_url = data.get("feed_url")
    if feed_url:
        try:
            import urllib.request
            with urllib.request.urlopen(str(feed_url), timeout=2.5) as resp:
                remote = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if isinstance(remote, dict) and isinstance(remote.get("events"), list):
                    data["events"] = remote["events"]
                    if remote.get("reference_date") is not None:
                        data["reference_date"] = remote.get("reference_date")
        except Exception:
            pass
    if not isinstance(data.get("events"), list):
        data["events"] = []
    _live_events_cache = {"mtime": mtime, "data": data, "built_for": None}
    return data

def save_live_events_file(data):
    global _live_events_cache
    try:
        with open(LIVE_EVENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        mtime = os.path.getmtime(LIVE_EVENTS_FILE) if os.path.exists(LIVE_EVENTS_FILE) else None
        _live_events_cache = {"mtime": mtime, "data": data, "built_for": None}
    except Exception as e:
        print(f"Erreur events live: {e}")

def iter_live_event_window(ev):
    """Retourne (start, end_inclusive, duration) ou None si invalide."""
    if not isinstance(ev, dict) or not ev.get("auto_publish", True):
        return None
    start = parse_shop_date(ev.get("known_from") or ev.get("start") or ev.get("from"))
    if not start:
        return None
    duration = clamp_live_duration_days(ev.get("duration_days", LIVE_EVENT_MIN_DAYS))
    end = start + timedelta(days=duration - 1)
    return start, end, duration

def parse_shop_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None

def get_live_events_now(today=None):
    """Événements réellement connus et encore publiés (fenêtre 2–15 j)."""
    today = today or get_shop_reference_date()
    live = []
    for ev in load_live_events_file().get("events") or []:
        window = iter_live_event_window(ev)
        if not window:
            continue
        start, end, duration = window
        if start <= today <= end:
            enriched = dict(ev)
            enriched["_start"] = start.isoformat()
            enriched["_end"] = end.isoformat()
            enriched["_duration_days"] = duration
            enriched["_days_left"] = (end - today).days + 1
            live.append(enriched)
    return live

def load_live_catalog():
    if os.path.exists(LIVE_CATALOG_FILE):
        try:
            with open(LIVE_CATALOG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    data.setdefault("by_event", {})
                    return data
        except Exception:
            pass
    return {"by_event": {}}

def save_live_catalog(catalog):
    try:
        with open(LIVE_CATALOG_FILE, "w", encoding="utf-8") as f:
            json.dump(catalog, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Erreur catalogue live: {e}")

def _live_event_category(ev):
    cat = str((ev or {}).get("category") or "default").lower()
    if cat not in LIVE_CATEGORY_VARIANTS:
        cat = "default"
    return cat

def _variants_for_category(cat):
    return LIVE_CATEGORY_VARIANTS.get(cat) or LIVE_CATEGORY_VARIANTS["default"]

def _category_occurrence_index(ev, all_events):
    """Rang de cet event dans son type (0 = première canicule, 1 = suivante, ...)."""
    eid = str((ev or {}).get("id") or "")
    cat = _live_event_category(ev)
    same = []
    for other in all_events or []:
        if not isinstance(other, dict):
            continue
        if _live_event_category(other) != cat:
            continue
        start = parse_shop_date(other.get("known_from") or other.get("start") or other.get("from"))
        same.append((start or date.min, str(other.get("id") or ""), other))
    same.sort(key=lambda row: (row[0], row[1]))
    for i, (_start, oid, _other) in enumerate(same):
        if oid == eid:
            return i
    return len(same)

def _catalog_item_lists(saved):
    skins, accs = [], []
    if not isinstance(saved, dict):
        return skins, accs
    if isinstance(saved.get("skins"), list):
        skins = [dict(item) for item in saved["skins"] if isinstance(item, dict)]
    elif saved.get("skin"):
        skins = [dict(saved["skin"])]
    if isinstance(saved.get("accessories"), list):
        accs = [dict(item) for item in saved["accessories"] if isinstance(item, dict)]
    elif saved.get("accessory"):
        accs = [dict(saved["accessory"])]
    return skins, accs

def _used_visuals_for_category(cat, ev, all_events, catalog):
    known_ids = {str(other.get("id") or "") for other in (all_events or []) if isinstance(other, dict)}
    used_skins = set()
    used_accs = set()
    for saved in (catalog.get("by_event") or {}).values():
        if not isinstance(saved, dict):
            continue
        if str(saved.get("category") or "") != cat:
            continue
        if saved.get("event_id") == ev.get("id"):
            continue
        if known_ids and str(saved.get("event_id") or "") not in known_ids:
            continue
        skins, accs = _catalog_item_lists(saved)
        for item in skins:
            if item.get("visual"):
                used_skins.add(item["visual"])
        for item in accs:
            if item.get("visual"):
                used_accs.add(item["visual"])
        if saved.get("skin_visual"):
            used_skins.add(saved["skin_visual"])
        if saved.get("acc_visual"):
            used_accs.add(saved["acc_visual"])
    return used_skins, used_accs

def _unique_variants_for_event(ev, all_events, catalog, count=LIVE_ITEMS_PER_EVENT):
    """Plusieurs duos jamais utilisés pour ce type. Auto, sans demander."""
    cat = _live_event_category(ev)
    variants = _variants_for_category(cat)
    occ = _category_occurrence_index(ev, all_events)
    used_skins, used_accs = _used_visuals_for_category(cat, ev, all_events, catalog)
    picked = []
    n = max(1, len(variants))
    for step in range(n * 2):
        variant = dict(variants[(occ * count + step) % n])
        skin_vis = variant.get("skin_visual")
        acc_vis = variant.get("acc_visual")
        if skin_vis in used_skins or acc_vis in used_accs:
            continue
        picked.append(variant)
        used_skins.add(skin_vis)
        used_accs.add(acc_vis)
        if len(picked) >= count:
            break
    if not picked:
        variant = dict(variants[occ % n])
        gen = occ + 2
        variant["skin_name"] = f"{variant['skin_name']} {gen}"
        variant["acc_name"] = f"{variant['acc_name']} {gen}"
        picked.append(variant)
    return picked

def _preset_for_live_event(ev):
    cat = _live_event_category(ev)
    preset = dict(_variants_for_category(cat)[0])
    if ev.get("season"):
        preset["season"] = ev["season"]
    return preset

def _stamp_live_dates(item, ev):
    item["live_end"] = ev.get("_end")
    item["live_days_left"] = ev.get("_days_left")
    return item

def _make_live_skin(ev, variant, index, eid, label, season):
    price = tuple(ev.get("skin_price") or (10000, 100, 50))
    suffix = "" if index == 0 else f"_{index}"
    return {
        "id": f"skin_{eid}{suffix}",
        "name": variant["skin_name"],
        "color": tuple(ev.get("skin_color") or variant["color"]),
        "price": price,
        "season": season,
        "event": eid,
        "season_label": label,
        "visual": variant["skin_visual"],
        "live": True,
        "live_end": ev.get("_end"),
        "live_days_left": ev.get("_days_left"),
    }

def _make_live_accessory(ev, variant, index, eid, label, season):
    price = tuple(ev.get("acc_price") or (12000, 120, 60))
    suffix = "" if index == 0 else f"_{index}"
    return {
        "id": f"acc_{eid}{suffix}",
        "type": "saisonnier",
        "visual": variant["acc_visual"],
        "name": variant["acc_name"],
        "color_key": variant["color_key"],
        "price": price,
        "season": season,
        "event": eid,
        "season_label": label,
        "live": True,
        "live_end": ev.get("_end"),
        "live_days_left": ev.get("_days_left"),
    }

def build_live_items_for_event(ev, all_events=None, catalog=None):
    """Crée tout seul plusieurs skins + accessoires. Même type plus tard = autres objets."""
    eid = str(ev.get("id") or "live_unknown")
    label = ev.get("label") or eid
    catalog = catalog if catalog is not None else load_live_catalog()
    all_events = all_events if all_events is not None else (load_live_events_file().get("events") or [])
    saved = (catalog.get("by_event") or {}).get(eid)
    skins, accs = _catalog_item_lists(saved)
    if len(skins) >= LIVE_ITEMS_PER_EVENT and len(accs) >= LIVE_ITEMS_PER_EVENT:
        skins = [_stamp_live_dates(dict(item), ev) for item in skins[:LIVE_ITEMS_PER_EVENT]]
        accs = [_stamp_live_dates(dict(item), ev) for item in accs[:LIVE_ITEMS_PER_EVENT]]
        return skins, accs

    variants = _unique_variants_for_event(ev, all_events, catalog, LIVE_ITEMS_PER_EVENT)
    season = ev.get("season") or (variants[0].get("season") if variants else "ete") or "ete"
    # On garde les objets déjà créés (achats) et on complète.
    kept_skins = [_stamp_live_dates(dict(item), ev) for item in skins]
    kept_accs = [_stamp_live_dates(dict(item), ev) for item in accs]
    used_skin_vis = {item.get("visual") for item in kept_skins}
    used_acc_vis = {item.get("visual") for item in kept_accs}
    for variant in variants:
        if ev.get("season"):
            variant["season"] = ev["season"]
        if variant.get("skin_visual") not in used_skin_vis and len(kept_skins) < LIVE_ITEMS_PER_EVENT:
            kept_skins.append(_make_live_skin(ev, variant, len(kept_skins), eid, label, season))
            used_skin_vis.add(variant.get("skin_visual"))
        if variant.get("acc_visual") not in used_acc_vis and len(kept_accs) < LIVE_ITEMS_PER_EVENT:
            kept_accs.append(_make_live_accessory(ev, variant, len(kept_accs), eid, label, season))
            used_acc_vis.add(variant.get("acc_visual"))
    if not kept_skins and variants:
        kept_skins.append(_make_live_skin(ev, variants[0], 0, eid, label, season))
    if not kept_accs and variants:
        kept_accs.append(_make_live_accessory(ev, variants[0], 0, eid, label, season))

    catalog.setdefault("by_event", {})[eid] = {
        "event_id": eid,
        "category": _live_event_category(ev),
        "created_from": ev.get("known_from"),
        "skin_visuals": [item.get("visual") for item in kept_skins],
        "acc_visuals": [item.get("visual") for item in kept_accs],
        "skins": kept_skins,
        "accessories": kept_accs,
        "skin": kept_skins[0] if kept_skins else None,
        "accessory": kept_accs[0] if kept_accs else None,
    }
    save_live_catalog(catalog)
    return kept_skins, kept_accs

def _strip_html(text):
    text = re.sub(r"<[^>]+>", " ", str(text or ""))
    return re.sub(r"\s+", " ", text).strip()

def _season_for_month(month):
    if month in (12, 1, 2):
        return "hiver"
    if month in (3, 4, 5):
        return "printemps"
    if month in (6, 7, 8):
        return "ete"
    return "automne"

def _http_json(url, timeout=2.2):
    """Lit un JSON en ligne. None si le réseau ou le certificat bloque."""
    previous = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(timeout)
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "EatermanLocalGame/1.0 (live-events; educational)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None
    finally:
        socket.setdefaulttimeout(previous)

def _collect_featured_text(payload):
    """Uniquement le fil 'news' Wikipedia — le mostread est trop bruyant."""
    chunks = []
    if not isinstance(payload, dict):
        return ""
    for item in payload.get("news") or []:
        if not isinstance(item, dict):
            continue
        chunks.append(item.get("story") or "")
        for link in item.get("links") or []:
            if not isinstance(link, dict):
                continue
            chunks.append(link.get("normalizedtitle") or link.get("title") or "")
            chunks.append(link.get("description") or "")
            chunks.append(link.get("extract") or "")
    return _strip_html(" ".join(str(c) for c in chunks if c)).lower()

def _text_has_key(blob, key):
    key = str(key or "").lower()
    if not key:
        return False
    if " " in key or "'" in key or len(key) >= 8:
        return key in blob
    return re.search(r"\b" + re.escape(key) + r"\b", blob) is not None

def _auto_event_id(category, today, extra=""):
    stamp = today.strftime("%Y_%m")
    extra = re.sub(r"[^a-z0-9]+", "_", str(extra or "").lower()).strip("_")[:18]
    if extra:
        return f"live_auto_{category}_{stamp}_{extra}"
    return f"live_auto_{category}_{stamp}"

def _auto_event_label(prefix, today):
    month = _FR_MONTHS[today.month - 1]
    return f"{prefix} {month} {today.year}"

def _classify_news_text(text, today):
    found = []
    seen = set()
    blob = (text or "").lower()
    for keys, category, season, days, prefix in LIVE_DISCOVERY_RULES:
        if any(_text_has_key(blob, key) for key in keys):
            cat = category
            if cat == "jo" and today.month in (5, 6, 7, 8, 9) and "hiver" not in blob:
                cat = "jo_ete"
                season = "ete"
                prefix = "JO d'été"
            if cat in seen:
                continue
            seen.add(cat)
            found.append({
                "id": _auto_event_id(cat, today),
                "label": _auto_event_label(prefix, today),
                "category": cat,
                "season": season or _season_for_month(today.month),
                "known_from": today.isoformat(),
                "duration_days": clamp_live_duration_days(days),
                "auto_publish": True,
                "source": "actu",
            })
    return found

def _fetch_weather_heat_or_cold(today):
    lats = ",".join(str(c[0]) for c in LIVE_WEATHER_CITIES)
    lons = ",".join(str(c[1]) for c in LIVE_WEATHER_CITIES)
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        "&daily=temperature_2m_max,temperature_2m_min"
        "&forecast_days=3&timezone=Europe%2FParis"
    )
    payload = _http_json(url)
    if not isinstance(payload, (list, dict)):
        return []
    rows = payload if isinstance(payload, list) else [payload]
    hot = 0
    cold = 0
    hottest = None
    coldest = None
    for row in rows:
        daily = (row or {}).get("daily") or {}
        for value in daily.get("temperature_2m_max") or []:
            try:
                temp = float(value)
            except (TypeError, ValueError):
                continue
            hottest = temp if hottest is None else max(hottest, temp)
            if temp >= 35:
                hot += 1
        for value in daily.get("temperature_2m_min") or []:
            try:
                temp = float(value)
            except (TypeError, ValueError):
                continue
            coldest = temp if coldest is None else min(coldest, temp)
            if temp <= -8:
                cold += 1
    events = []
    if hot >= 2 or (hottest is not None and hottest >= 38):
        events.append({
            "id": _auto_event_id("canicule", today),
            "label": _auto_event_label("Canicule", today),
            "category": "canicule",
            "season": "ete",
            "known_from": today.isoformat(),
            "duration_days": 10,
            "auto_publish": True,
            "source": "meteo",
        })
    if cold >= 2 or (coldest is not None and coldest <= -12):
        events.append({
            "id": _auto_event_id("froid", today),
            "label": _auto_event_label("Grand froid", today),
            "category": "froid",
            "season": "hiver",
            "known_from": today.isoformat(),
            "duration_days": 8,
            "auto_publish": True,
            "source": "meteo",
        })
    return events

def _fetch_world_events(today):
    found = []
    yyyy, mm, dd = today.strftime("%Y"), today.strftime("%m"), today.strftime("%d")
    for lang in ("fr", "en"):
        try:
            payload = _http_json(
                f"https://{lang}.wikipedia.org/api/rest_v1/feed/featured/{yyyy}/{mm}/{dd}"
            )
            found.extend(_classify_news_text(_collect_featured_text(payload), today))
        except Exception:
            continue
    try:
        found.extend(_fetch_weather_heat_or_cold(today))
    except Exception:
        pass
    # Un seul event par catégorie (météo + actu)
    unique = {}
    for ev in found:
        unique.setdefault(ev["category"], ev)
    priority = {
        "canicule": 0, "froid": 0, "jo": 1, "jo_ete": 1,
        "eclipse": 2, "expo": 2, "echecs": 3, "paix": 3,
        "conflit": 4, "orage": 4, "pixel": 5,
    }
    ordered = sorted(unique.values(), key=lambda ev: priority.get(ev["category"], 9))
    return ordered[:3]

def _category_is_live(events, category, today):
    for ev in events or []:
        if not isinstance(ev, dict):
            continue
        if _live_event_category(ev) != category:
            continue
        window = iter_live_event_window(ev)
        if window and window[0] <= today <= window[1]:
            return True
    return False

def _merge_event_list(events, incoming, today, skip_live_category=False):
    changed = False
    by_id = {str(ev.get("id") or ""): ev for ev in events if isinstance(ev, dict)}
    for ev in incoming:
        if not isinstance(ev, dict) or not ev.get("id"):
            continue
        eid = str(ev["id"])
        if eid in by_id:
            continue
        if skip_live_category and _category_is_live(events, _live_event_category(ev), today):
            continue
        events.append(ev)
        by_id[eid] = ev
        changed = True
    return changed

def _discovery_is_stale(data):
    raw = (data or {}).get("last_discovery")
    if not raw:
        return True
    try:
        last = datetime.fromisoformat(str(raw)[:19])
    except ValueError:
        return True
    return (datetime.now() - last).total_seconds() >= LIVE_DISCOVERY_HOURS * 3600

def discover_and_merge_live_events(force=False):
    """Regarde l'actu / la météo et crée les events tout seul, sans demander."""
    now = datetime.now()
    if not force and _live_discovery_try["at"] is not None:
        if (now - _live_discovery_try["at"]).total_seconds() < 3600:
            return
    _live_discovery_try["at"] = now
    data = load_live_events_file()
    events = list(data.get("events") or [])
    ref = data.get("reference_date")
    if ref:
        try:
            today = date.fromisoformat(str(ref)[:10])
        except ValueError:
            today = date.today()
    else:
        today = date.today()
    changed = _merge_event_list(events, LIVE_KNOWN_WORLD_EVENTS, today, skip_live_category=False)
    if changed:
        data["events"] = events
        save_live_events_file(data)
    should_fetch = force or _discovery_is_stale(data)
    if should_fetch and not ref and not _live_discovery_try.get("fetching"):
        _live_discovery_try["fetching"] = True
        today_fetch = today
        now_fetch = now

        def fetch_online():
            try:
                found = _fetch_world_events(today_fetch)
                fresh = load_live_events_file()
                fresh_events = list(fresh.get("events") or [])
                _merge_event_list(fresh_events, found, today_fetch, skip_live_category=True)
                fresh["events"] = fresh_events
                fresh["last_discovery"] = now_fetch.isoformat(timespec="seconds")
                save_live_events_file(fresh)
            except Exception:
                pass
            finally:
                _live_discovery_try["fetching"] = False

        import sys
        if sys.platform in ("emscripten", "wasi"):
            try:
                fetch_online()
            except Exception:
                _live_discovery_try["fetching"] = False
        else:
            try:
                threading.Thread(target=fetch_online, daemon=True).start()
            except RuntimeError:
                try:
                    fetch_online()
                except Exception:
                    _live_discovery_try["fetching"] = False

def refresh_live_event_catalog(force=False):
    """Publie automatiquement les objets des events live en cours."""
    global _LIVE_SKINS, _LIVE_ACCESSORIES, SHAPE_SKIN_BY_ID, ACCESSORY_BY_ID, SHAPE_SKIN_IDS
    try:
        discover_and_merge_live_events()
    except Exception:
        pass
    today = get_shop_reference_date()
    key = today.isoformat()
    if not force and _live_events_cache.get("built_for") == key and _LIVE_SKINS:
        return _LIVE_SKINS, _LIVE_ACCESSORIES
    all_events = load_live_events_file().get("events") or []
    catalog = load_live_catalog()
    live = get_live_events_now(today)
    skins = []
    accs = []
    for ev in live:
        ev_skins, ev_accs = build_live_items_for_event(ev, all_events=all_events, catalog=catalog)
        skins.extend(ev_skins)
        accs.extend(ev_accs)
    _LIVE_SKINS[:] = skins
    _LIVE_ACCESSORIES[:] = accs
    SHAPE_SKIN_BY_ID.clear()
    SHAPE_SKIN_BY_ID.update({s["id"]: s for s in ALL_SHAPE_SKINS})
    for s in skins:
        SHAPE_SKIN_BY_ID[s["id"]] = s
    SHAPE_SKIN_IDS.clear()
    SHAPE_SKIN_IDS.update(set(SHAPE_SKIN_BY_ID) | {sid + "_anim" for sid in SHAPE_SKIN_BY_ID})
    ACCESSORY_BY_ID.clear()
    ACCESSORY_BY_ID.update({a["id"]: a for a in ACCESSORIES})
    for a in accs:
        ACCESSORY_BY_ID[a["id"]] = a
    _live_events_cache["built_for"] = key
    return skins, accs

def get_live_event_ids():
    refresh_live_event_catalog()
    return {ev.get("id") for ev in get_live_events_now() if ev.get("id")}

def get_active_shop_event(today=None):
    """Événement de saison selon la date, pas le JSON figé sur la canicule."""
    return catalog_event_for_date(today)

def get_active_shop_event_label(today=None):
    slot = get_limited_rotation_slot(today)
    eid = slot["event"]
    days_left = slot["days_left"]
    cfg = load_shop_season_config()
    info = (cfg.get("events") or {}).get(eid) if eid else None
    if isinstance(info, dict) and info.get("label"):
        label = str(info["label"])
    elif slot.get("skin") and slot["skin"].get("season_label"):
        label = str(slot["skin"]["season_label"])
    else:
        label = (cfg.get("seasons") or {}).get(get_active_shop_season(today), "Limité")
    day_txt = f"{days_left}j restant{'s' if days_left > 1 else ''}"
    label = f"{label} ({day_txt})"
    live = get_live_events_now(today)
    if live:
        left = live[0].get("_days_left")
        live_label = live[0].get("label") or live[0].get("id")
        if left is not None:
            return f"{label} · {live_label} ({left}j)"
        return f"{label} · {live_label}"
    return label

def is_shop_item_available(item, active_event=None, today=None):
    """Permanent, événement live encore ouvert, ou événement de la saison en cours."""
    if not item:
        return False
    event = item.get("event")
    season = item.get("season")
    if not event and not season:
        return True
    legacy_map = {
        "canicule": "canicule_2026",
        "feuilles_dor": "tempete_sable_2029",
        "froid_glacial": "grand_froid_2028",
        "renouveau": "renouveau_2026",
    }
    if event:
        event = legacy_map.get(event, event)
    live_ids = get_live_event_ids()
    if event and event in live_ids:
        return True
    if active_event is None:
        active_event = get_active_shop_event(today)
    if event:
        return active_event is not None and str(event) == str(active_event)
    return str(season) == str(get_active_shop_season(today))

def remember_cosmetic(accounts, account_index, item_id):
    """Garde la trace d'un skin ou accessoire déjà obtenu, même après une vente."""
    if not item_id or accounts is None or account_index is None:
        return
    if not (0 <= account_index < len(accounts)):
        return
    seen = accounts[account_index].setdefault("seen_cosmetics", [])
    if item_id not in seen:
        seen.append(item_id)

def cosmetic_had_once(item_id, owned, seen_ids, with_anim=False):
    """True si ce compte a déjà eu cet objet au moins une fois."""
    keys = {item_id}
    if with_anim:
        keys.add(item_id + "_anim")
    owned = set(owned or [])
    seen_ids = set(seen_ids or [])
    return bool(keys & owned or keys & seen_ids)

def seasonal_skins_for_display(owned_skins=None, seen_ids=None):
    """Événement en cours, ou un skin déjà obtenu au moins une fois."""
    refresh_live_event_catalog()
    out = []
    seen = set()
    for skin in list(_LIVE_SKINS) + list(SEASONAL_SKINS):
        sid = skin["id"]
        if sid in seen:
            continue
        had = cosmetic_had_once(sid, owned_skins, seen_ids, with_anim=True)
        if not is_shop_item_available(skin) and not had:
            continue
        out.append(skin)
        seen.add(sid)
    return out

def seasonal_accessories_for_display(owned_accessories=None, seen_ids=None):
    """Événement en cours, ou un accessoire déjà obtenu au moins une fois."""
    owned_accessories = owned_accessories or []
    refresh_live_event_catalog()
    out = []
    seen = set()
    for acc in list(_LIVE_ACCESSORIES) + list(SEASONAL_ACCESSORIES):
        aid = acc["id"]
        if aid in seen:
            continue
        had = cosmetic_had_once(aid, owned_accessories, seen_ids)
        if acc.get("legacy") and not had:
            continue
        if not is_shop_item_available(acc) and not had:
            continue
        out.append(acc)
        seen.add(aid)
    return out

ACCESSORY_COLORS = {
    "noir": (35, 35, 40),
    "bleu": (40, 110, 230),
    "vert": (35, 175, 70),
    "ete": (40, 190, 220),
    "automne": (200, 110, 40),
    "hiver": (160, 200, 230),
    "printemps": (255, 120, 180),
    "or": (255, 200, 40),
    "echecs": (30, 30, 35),
    "fer": (100, 110, 125),
    "jo": (0, 100, 180),
    "pixel": (180, 80, 255),
    "paix": (220, 240, 220),
}

def _sacc(acc_id, name, visual, color_key, event, label, season, price=(12000, 120, 60), legacy=False):
    item = {
        "id": acc_id,
        "type": "saisonnier",
        "visual": visual,
        "name": name,
        "color_key": color_key,
        "price": price,
        "season": season,
        "event": event,
        "season_label": label,
    }
    if legacy:
        item["legacy"] = True
    return item

# Accessoires permanents
ACCESSORIES_PERMANENT = (
    {"id": "lunette_noir", "type": "lunette", "name": "Lunettes noires", "color_key": "noir", "price": (200, 1, 1)},
    {"id": "lunette_bleu", "type": "lunette", "name": "Lunettes bleues", "color_key": "bleu", "price": (200, 1, 1)},
    {"id": "lunette_vert", "type": "lunette", "name": "Lunettes vertes", "color_key": "vert", "price": (200, 1, 1)},
    {"id": "casquette_bleu", "type": "casquette", "name": "Casquette bleue", "color_key": "bleu", "price": (250, 2, 1)},
    {"id": "casquette_noir", "type": "casquette", "name": "Casquette noire", "color_key": "noir", "price": (250, 2, 1)},
    {"id": "casquette_vert", "type": "casquette", "name": "Casquette verte", "color_key": "vert", "price": (250, 2, 1)},
    {"id": "pistolet_noir", "type": "pistolet", "name": "Pistolet noir", "color_key": "noir", "price": (400, 3, 2)},
    {"id": "pistolet_bleu", "type": "pistolet", "name": "Pistolet bleu", "color_key": "bleu", "price": (400, 3, 2)},
    {"id": "pistolet_vert", "type": "pistolet", "name": "Pistolet vert", "color_key": "vert", "price": (400, 3, 2)},
)

# Accessoires d'événement 2026–2030 (1 slot "saisonnier")
SEASONAL_ACCESSORIES = (
    _sacc("ventilo_canicule", "Ventilo canicule", "ventilo", "ete", "canicule_2026", "Canicule 2026", "ete"),
    _sacc("ventilo_ete", "Ventilo d'été", "ventilo", "ete", "canicule_2026", "Canicule 2026", "ete", legacy=True),
    _sacc("torche_jo", "Torche olympique", "torche", "or", "jo_hiver_2026", "JO hiver 2026", "hiver"),
    _sacc("roi_echecs", "Roi des échecs", "roi_echecs", "echecs", "revolution_echecs_2026", "Révolution échecs", "automne"),
    _sacc("couronne_printemps", "Couronne de fleurs", "couronne_fleurs", "printemps", "renouveau_2026", "Renouveau 2026", "printemps"),
    _sacc("antenne_orage", "Antenne orage", "antenne", "or", "orage_solaire_2027", "Orage solaire 2027", "ete"),
    _sacc("casque_front", "Casque de front", "casque", "fer", "front_silencieux_2027", "Front silencieux", "automne"),
    _sacc("lunettes_polaires", "Lunettes polaires", "lunettes_polaires", "hiver", "aurore_2027", "Aurores 2027", "hiver"),
    _sacc("sifflet_jo", "Sifflet JO", "sifflet", "jo", "jo_ete_2028", "JO été 2028", "ete"),
    _sacc("filet_maree", "Filet de marée", "filet", "bleu", "maree_noire_2028", "Marée noire 2028", "automne"),
    _sacc("bonnet_hiver", "Bonnet d'hiver", "bonnet", "hiver", "grand_froid_2028", "Grand froid 2028", "hiver"),
    _sacc("lunettes_eclipse", "Lunettes éclipse", "lunettes_eclipse", "noir", "eclipse_2029", "Éclipse 2029", "ete"),
    _sacc("casque_vr", "Casque VR", "casque_vr", "pixel", "revolution_pixel_2029", "Révolution pixel", "printemps"),
    _sacc("echarpe_automne", "Foulard de sable", "echarpe", "automne", "tempete_sable_2029", "Tempête de sable", "automne"),
    _sacc("badge_expo", "Badge expo", "badge", "jo", "exposition_2030", "Exposition 2030", "ete"),
    _sacc("branche_olive", "Branche d'olive", "olive", "paix", "paix_2030", "Paix 2030", "printemps"),
    _sacc("masque_neige", "Masque neige noire", "masque", "noir", "neige_noire_2030", "Neige noire 2030", "hiver"),
)

ACCESSORIES = ACCESSORIES_PERMANENT + SEASONAL_ACCESSORIES

ACCESSORY_BY_ID = {a["id"]: a for a in ACCESSORIES}

ACCESSORY_TYPES = ("lunette", "casquette", "pistolet", "saisonnier")

ACCESSORY_TYPES_PERMANENT = ("lunette", "casquette", "pistolet")

def draw_accessory_icon(screen, acc_id, cx, cy, scale=1.0, selected=False):
    """Miniature d'accessoire haut de gamme pour le menu."""
    acc = ACCESSORY_BY_ID.get(acc_id)
    if not acc:
        return
    s = max(14, int(22 * scale))
    is_limited = bool(acc.get("event") or acc.get("season"))
    if selected:
        pygame.draw.circle(screen, (255, 224, 70), (cx, cy), s + 8, 3)
        pygame.draw.circle(screen, (255, 248, 190), (cx, cy), s + 10, 1)
    # Avatar Muncher 3D en dégradé teal pour prévisualiser l'accessoire
    pad = max(10, int(s * 0.6))
    size = (s + pad) * 2
    bg = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = s + pad
    if is_limited:
        _draw_glow(bg, ox, oy, int(s * 1.25), (255, 200, 75), alpha=95, steps=4)
    # Ombre légère + corps ovale 3D harmonisé avec la couleur Muncher
    body_dark = _mix_rgb(MUNCHER_TEAL, (90, 60, 0), 0.42)
    body_mid = _mix_rgb(MUNCHER_TEAL, (180, 130, 0), 0.14)
    body_hi = _mix_rgb(MUNCHER_TEAL, WHITE, 0.72)
    pygame.draw.ellipse(bg, (10, 18, 32, 120), (ox - s + 1, oy - int(s * 0.80) + 3, s * 2, int(s * 1.66)))
    pygame.draw.ellipse(bg, (*body_mid, 255), (ox - s, oy - int(s * 0.84), s * 2, int(s * 1.68)))
    pygame.draw.ellipse(bg, (*MUNCHER_TEAL, 255), (ox - int(s * 0.92), oy - int(s * 0.78), int(s * 1.84), int(s * 1.52)))
    pygame.draw.ellipse(bg, (*body_hi, 255), (ox - int(s * 0.56), oy - int(s * 0.60), int(s * 0.82), int(s * 0.42)))
    pygame.draw.ellipse(bg, (*body_dark, 255), (ox - s, oy - int(s * 0.84), s * 2, int(s * 1.68)), 2)
    screen.blit(bg, (cx - ox, cy - oy))
    draw_accessory_at(screen, acc_id, cx, cy, s)

def draw_accessory_at(screen, acc_id, cx, cy, radius):
    """Dessine un accessoire détaillé autour d'un centre (Pac-Man ou preview)."""
    acc = ACCESSORY_BY_ID.get(acc_id)
    if not acc:
        return
    r = max(8, int(radius))
    color = ACCESSORY_COLORS.get(acc["color_key"], (40, 190, 220))
    visual = acc.get("visual") or acc["type"]
    t = pygame.time.get_ticks() / 1000.0
    pulse = 0.5 + 0.5 * math.sin(t * 3.4)
    dark = _mix_rgb(color, (12, 14, 24), 0.52)
    light = _mix_rgb(color, WHITE, 0.52)

    if acc["type"] == "lunette" or visual == "lunette":
        lr = max(4, int(r * 0.36))
        lx, ly = cx - lr - max(2, r // 9), cy - max(1, r // 10)
        rx, ry = cx + lr + max(2, r // 9), cy - max(1, r // 10)
        lens_col = _mix_rgb(color, (15, 22, 36), 0.55)
        frame_w = max(2, r // 8)
        # Branches latérales
        pygame.draw.line(screen, dark, (lx - lr, ly), (lx - lr - max(4, r // 4), ly + max(2, r // 9)), max(2, frame_w))
        pygame.draw.line(screen, dark, (rx + lr, ry), (rx + lr + max(4, r // 4), ry + max(2, r // 9)), max(2, frame_w))
        # Verres teintés + montures en relief + reflets diagonaux
        for gx, gy in ((lx, ly), (rx, ry)):
            pygame.draw.circle(screen, lens_col, (gx, gy), lr)
            pygame.draw.circle(screen, color, (gx, gy), lr, frame_w)
            pygame.draw.circle(screen, light, (gx, gy), max(2, lr - 1), 1)
            pygame.draw.line(screen, WHITE, (gx - lr // 2, gy - lr // 3), (gx - lr // 6, gy - lr // 2 + 1), max(1, r // 11))
            pygame.draw.line(screen, light, (gx - lr // 3, gy + lr // 4), (gx + lr // 3, gy - lr // 3), 1)
        # Pont nasal métallique
        pygame.draw.arc(screen, light, (cx - max(3, r // 5), ly - max(3, r // 6), max(6, r // 2), max(5, r // 3)), 0.1, math.pi - 0.1, max(2, frame_w - 1))

    elif acc["type"] == "casquette" or visual == "casquette":
        # Visière bicolore courbée (ombre dessous + dessus brillant)
        brim_y = cy - int(r * 0.56)
        pygame.draw.ellipse(screen, dark, (cx - int(r * 1.06), brim_y + 2, int(r * 2.12), max(5, int(r * 0.42))))
        pygame.draw.ellipse(screen, color, (cx - int(r * 1.02), brim_y, int(r * 2.04), max(5, int(r * 0.36))))
        # Calotte bombée en dégradé + coutures + bouton + écusson avant
        cap_rect = pygame.Rect(cx - int(r * 0.86), cy - int(r * 1.18), int(r * 1.72), int(r * 0.92))
        pygame.draw.ellipse(screen, dark, cap_rect)
        inner_cap = pygame.Rect(cap_rect.x + 2, cap_rect.y + 1, max(4, cap_rect.w - 4), max(4, cap_rect.h - 3))
        pygame.draw.ellipse(screen, color, inner_cap)
        hi_cap = pygame.Rect(cap_rect.x + int(cap_rect.w * 0.18), cap_rect.y + 2, max(4, int(cap_rect.w * 0.55)), max(3, int(cap_rect.h * 0.42)))
        pygame.draw.ellipse(screen, light, hi_cap)
        pygame.draw.ellipse(screen, dark, cap_rect, max(1, r // 12))
        # Bouton supérieur + écusson brillant
        pygame.draw.circle(screen, light, (cx, cap_rect.y + 1), max(2, r // 8))
        pygame.draw.circle(screen, WHITE, (cx, cy - int(r * 0.66)), max(2, r // 7))
        pygame.draw.circle(screen, (255, 215, 70), (cx, cy - int(r * 0.66)), max(1, r // 11))

    elif acc["type"] == "pistolet" or visual == "pistolet":
        gx = cx + int(r * 0.62)
        gy = cy + max(1, r // 10)
        bw = max(12, int(r * 0.98))
        bh = max(6, int(r * 0.38))
        # Crosse ergonomique + garde de gâchette
        grip_pts = [
            (gx - max(1, r // 10), gy + bh // 3),
            (gx + max(5, int(r * 0.34)), gy + bh // 3),
            (gx + max(3, int(r * 0.22)), gy + bh + max(5, int(r * 0.42))),
            (gx - max(3, int(r * 0.18)), gy + bh + max(5, int(r * 0.42))),
        ]
        pygame.draw.polygon(screen, dark, grip_pts)
        pygame.draw.polygon(screen, color, grip_pts, max(1, r // 12))
        # Canon bicolore stylé blaster + rail supérieur + bouche lumineuse
        barrel = pygame.Rect(gx - max(2, r // 8), gy - bh // 2, bw, bh)
        pygame.draw.rect(screen, dark, barrel, border_radius=3)
        pygame.draw.rect(screen, color, (barrel.x + 1, barrel.y + 1, max(4, barrel.w - 2), max(3, barrel.h - 3)), border_radius=2)
        pygame.draw.line(screen, light, (barrel.x + 2, barrel.y + 2), (barrel.right - 3, barrel.y + 2), max(1, r // 12))
        # Bande énergie néon sur le blaster
        neon = (80, 240, 255) if acc["color_key"] == "bleu" else ((110, 255, 130) if acc["color_key"] == "vert" else (255, 195, 65))
        pygame.draw.rect(screen, neon, (barrel.x + max(3, barrel.w // 4), barrel.centery - 1, max(4, barrel.w // 3), max(2, bh // 4)), border_radius=1)
        pygame.draw.circle(screen, neon, (barrel.right + 1, barrel.centery), max(2, r // 9))
        pygame.draw.circle(screen, WHITE, (barrel.right + 1, barrel.centery), max(1, r // 16))

    elif visual == "ventilo":
        fx, fy = cx, cy - r - max(5, r // 3)
        fan_r = max(8, int(r * 0.56))
        # Support métallique chromé
        pygame.draw.line(screen, (95, 110, 130), (fx, fy + fan_r), (cx, cy - int(r * 0.48)), max(2, r // 7))
        pygame.draw.line(screen, (200, 225, 240), (fx - 1, fy + fan_r), (cx - 1, cy - int(r * 0.48)), 1)
        # Flux d'air frais animé
        for k in range(3):
            wy = fy - fan_r // 2 + k * max(4, fan_r // 2)
            shift = int(((t * 36 + k * 7) % 14))
            wx = fx + fan_r + 3 + shift // 2
            pygame.draw.line(screen, (150, 240, 255), (wx, wy), (wx + max(4, r // 4), wy), max(1, r // 13))
        # Cage chromée + 4 pales turbo rapides
        pygame.draw.circle(screen, (215, 240, 255), (fx, fy), fan_r)
        rot = (t * 9.5) % (2 * math.pi)
        for i in range(4):
            a = rot + i * (math.pi / 2)
            p1 = (fx, fy)
            p2 = (fx + int(math.cos(a - 0.35) * (fan_r - 2)), fy + int(math.sin(a - 0.35) * (fan_r - 2)))
            p3 = (fx + int(math.cos(a + 0.25) * (fan_r - 2)), fy + int(math.sin(a + 0.25) * (fan_r - 2)))
            pygame.draw.polygon(screen, color if i % 2 == 0 else light, (p1, p2, p3))
        pygame.draw.circle(screen, (75, 90, 110), (fx, fy), fan_r + 1, max(2, r // 10))
        pygame.draw.circle(screen, WHITE, (fx, fy), fan_r - 1, 1)
        pygame.draw.circle(screen, (45, 55, 70), (fx, fy), max(2, fan_r // 4))
        pygame.draw.circle(screen, (180, 235, 255), (fx, fy), max(1, fan_r // 7))

    elif visual == "echarpe":
        # Foulard du désert drapé avec rayures dorées et bout flottant au vent
        sway = int(math.sin(t * 4.0) * max(2, r // 7))
        collar = pygame.Rect(cx - r, cy - max(2, r // 8), r * 2, max(8, int(r * 0.72)))
        pygame.draw.arc(screen, dark, collar, 0.15, math.pi - 0.15, max(4, r // 3))
        pygame.draw.arc(screen, color, collar, 0.18, math.pi - 0.18, max(3, r // 4))
        pygame.draw.arc(screen, (255, 215, 95), collar, 0.25, math.pi - 0.25, max(1, r // 11))
        tail = [
            (cx + int(r * 0.36), cy + int(r * 0.18)),
            (cx + int(r * 0.78), cy + int(r * 0.18)),
            (cx + int(r * 0.96) + sway, cy + int(r * 1.04)),
            (cx + int(r * 0.44) + sway, cy + int(r * 1.04)),
        ]
        pygame.draw.polygon(screen, color, tail)
        pygame.draw.polygon(screen, (255, 215, 95), tail, max(1, r // 12))
        pygame.draw.line(screen, (255, 225, 120), (cx + int(r * 0.45) + sway // 2, cy + int(r * 0.74)), (cx + int(r * 0.88) + sway // 2, cy + int(r * 0.74)), max(2, r // 10))

    elif visual == "bonnet":
        # Bonnet tricoté côtelé avec revers neige et gros pompon
        hat = pygame.Rect(cx - int(r * 0.92), cy - int(r * 1.32), int(r * 1.84), int(r * 1.02))
        pygame.draw.ellipse(screen, dark, hat)
        pygame.draw.ellipse(screen, color, (hat.x + 2, hat.y + 2, max(4, hat.w - 4), max(4, hat.h - 4)))
        # Côtes tricotées
        for k in (-0.45, 0.0, 0.45):
            kx = cx + int(k * r)
            pygame.draw.line(screen, light, (kx, hat.y + 3), (kx, hat.bottom - 4), max(1, r // 12))
        # Revers blanc duveteux
        brim = pygame.Rect(cx - int(r * 1.04), cy - int(r * 0.62), int(r * 2.08), max(5, int(r * 0.34)))
        pygame.draw.rect(screen, (235, 246, 255), brim, border_radius=4)
        pygame.draw.rect(screen, (145, 195, 235), brim, 1, border_radius=4)
        # Pompon rebondissant
        bob = int(math.sin(t * 4.5) * max(1, r // 12))
        px, py = cx, hat.y - max(2, r // 6) + bob
        pygame.draw.circle(screen, (200, 230, 250), (px, py), max(4, int(r * 0.28)))
        pygame.draw.circle(screen, WHITE, (px - 1, py - 1), max(3, int(r * 0.22)))

    elif visual == "couronne_fleurs":
        # Couronne végétale tressée + 5 vraies fleurs multicolores
        arc_rect = pygame.Rect(cx - int(r * 0.96), cy - int(r * 1.02), int(r * 1.92), int(r * 0.72))
        pygame.draw.arc(screen, (42, 168, 78), arc_rect, 0.1, math.pi - 0.1, max(3, r // 6))
        flower_cols = ((255, 115, 185), (255, 195, 90), (195, 130, 255), (255, 135, 165), (125, 225, 255))
        for i in range(5):
            u = (i / 4.0) * 2.0 - 1.0
            fx = cx + int(u * r * 0.84)
            fy = cy - int(r * 0.86) + int((u * u) * r * 0.28)
            fr = max(3, int(r * 0.20))
            fc = flower_cols[i % len(flower_cols)]
            for p in range(5):
                pa = t * 1.2 + i + p * (2 * math.pi / 5)
                pygame.draw.circle(screen, fc, (fx + int(math.cos(pa) * fr * 0.7), fy + int(math.sin(pa) * fr * 0.7)), max(2, fr // 2))
            pygame.draw.circle(screen, (255, 235, 85), (fx, fy), max(2, fr // 2))

    elif visual == "torche":
        tx = cx + int(r * 0.86)
        # Corps sculpté de torche olympique or & bronze
        pts = [
            (tx - max(4, r // 3), cy - int(r * 0.56)),
            (tx + max(4, r // 3), cy - int(r * 0.56)),
            (tx + max(2, r // 7), cy + int(r * 0.62)),
            (tx - max(2, r // 7), cy + int(r * 0.62)),
        ]
        pygame.draw.polygon(screen, (205, 145, 38), pts)
        pygame.draw.polygon(screen, (255, 222, 115), pts, 1)
        pygame.draw.rect(screen, (255, 205, 65), (tx - max(5, int(r * 0.36)), cy - int(r * 0.66), max(10, int(r * 0.72)), max(3, r // 5)), border_radius=2)
        # Flamme multicouche vivante
        flick = math.sin(t * 14.0) * max(1, r // 10)
        fy = cy - int(r * 0.76)
        flame_outer = [(tx - max(4, int(r * 0.32)), fy + 2), (tx + int(flick), fy - int(r * 0.72)), (tx + max(4, int(r * 0.32)), fy + 2)]
        flame_mid = [(tx - max(3, int(r * 0.22)), fy + 1), (tx - int(flick * 0.5), fy - int(r * 0.50)), (tx + max(3, int(r * 0.22)), fy + 1)]
        pygame.draw.polygon(screen, (255, 95, 20), flame_outer)
        pygame.draw.polygon(screen, (255, 195, 45), flame_mid)
        pygame.draw.circle(screen, (255, 248, 195), (tx, fy - max(2, r // 6)), max(2, r // 6))

    elif visual == "roi_echecs":
        # Couronne impériale du Roi des échecs (velours pourpre + or + croix)
        by = cy - int(r * 0.68)
        crown_pts = [
            (cx - int(r * 0.78), by),
            (cx - int(r * 0.88), by - int(r * 0.58)),
            (cx - int(r * 0.36), by - int(r * 0.30)),
            (cx, by - int(r * 0.72)),
            (cx + int(r * 0.36), by - int(r * 0.30)),
            (cx + int(r * 0.88), by - int(r * 0.58)),
            (cx + int(r * 0.78), by),
        ]
        pygame.draw.polygon(screen, (115, 28, 72), crown_pts)
        pygame.draw.polygon(screen, (245, 198, 65), crown_pts, max(2, r // 9))
        pygame.draw.rect(screen, (245, 198, 65), (cx - int(r * 0.80), by - max(3, r // 6), int(r * 1.60), max(4, r // 4)), border_radius=2)
        # Gemmes + croix royale au sommet
        for gx, gcol in ((-0.42, (60, 225, 255)), (0.0, (255, 80, 110)), (0.42, (60, 225, 255))):
            pygame.draw.circle(screen, gcol, (cx + int(gx * r), by - max(1, r // 14)), max(2, r // 10))
        ctop = by - int(r * 1.12)
        pygame.draw.rect(screen, (255, 224, 95), (cx - max(1, r // 10), ctop, max(3, r // 5), int(r * 0.44)), border_radius=1)
        pygame.draw.rect(screen, (255, 224, 95), (cx - max(4, r // 4), ctop + max(2, r // 8), max(8, r // 2), max(2, r // 7)), border_radius=1)

    elif visual == "antenne":
        top_y = cy - int(r * 1.46)
        pygame.draw.line(screen, (195, 210, 230), (cx, cy - int(r * 0.62)), (cx, top_y), max(2, r // 8))
        pygame.draw.line(screen, WHITE, (cx - 1, cy - int(r * 0.62)), (cx - 1, top_y), 1)
        # Ondes radio/plasma animées
        for k in range(3):
            phase = (t * 2.2 + k * 0.33) % 1.0
            wr = int(r * (0.28 + phase * 0.72))
            pygame.draw.arc(screen, (110, 235, 255), (cx - wr, top_y - wr, wr * 2, wr * 2), -0.6, 0.6, max(1, r // 13))
            pygame.draw.arc(screen, (110, 235, 255), (cx - wr, top_y - wr, wr * 2, wr * 2), math.pi - 0.6, math.pi + 0.6, max(1, r // 13))
        orb_r = max(3, int(r * (0.22 + 0.05 * pulse)))
        pygame.draw.circle(screen, (255, 95, 70), (cx, top_y), orb_r + 1)
        pygame.draw.circle(screen, (255, 230, 120), (cx, top_y), max(2, orb_r - 1))

    elif visual == "casque":
        # Casque blindé acier brossé + visière cyan lumineuse
        dome = pygame.Rect(cx - int(r * 0.98), cy - int(r * 1.18), int(r * 1.96), int(r * 1.16))
        pygame.draw.ellipse(screen, dark, dome)
        pygame.draw.ellipse(screen, color, (dome.x + 2, dome.y + 2, max(4, dome.w - 4), max(4, dome.h - 4)))
        pygame.draw.ellipse(screen, light, (dome.x + int(dome.w * 0.20), dome.y + 3, max(4, int(dome.w * 0.55)), max(3, int(dome.h * 0.34))))
        # Crête centrale + visière tactique cyan
        pygame.draw.rect(screen, light, (cx - max(2, r // 7), dome.y - max(2, r // 8), max(4, int(r * 0.28)), int(r * 0.56)), border_radius=2)
        visor = pygame.Rect(cx - int(r * 0.78), cy - int(r * 0.48), int(r * 1.56), max(5, int(r * 0.36)))
        pygame.draw.rect(screen, (20, 32, 52), visor, border_radius=4)
        pygame.draw.rect(screen, (65, 225, 255), (visor.x + 2, visor.y + 2, max(4, visor.w - 4), max(2, visor.h - 4)), border_radius=3)
        pygame.draw.line(screen, WHITE, (visor.x + 5, visor.y + 3), (visor.x + visor.w // 2, visor.y + 3), 1)

    elif visual == "lunettes_polaires":
        # Masque de ski polaire à visière miroir aurore boréale !
        band = pygame.Rect(cx - int(r * 1.02), cy - int(r * 0.42), int(r * 2.04), max(7, int(r * 0.58)))
        pygame.draw.rect(screen, (230, 245, 255), band, border_radius=6)
        pygame.draw.rect(screen, (80, 140, 210), band, max(1, r // 12), border_radius=6)
        lens = pygame.Rect(band.x + 3, band.y + 3, max(6, band.w - 6), max(4, band.h - 6))
        pygame.draw.rect(screen, (20, 36, 78), lens, border_radius=4)
        # Reflet irisé animé aurore boréale dans la visière
        shift = int(math.sin(t * 2.8) * lens.w * 0.16)
        pygame.draw.ellipse(screen, (65, 255, 195), (lens.x + 2 + shift, lens.y + 1, max(4, lens.w // 2), max(3, lens.h - 2)))
        pygame.draw.ellipse(screen, (175, 115, 255), (lens.centerx - 2 - shift // 2, lens.y + 1, max(4, lens.w // 2), max(3, lens.h - 2)))
        pygame.draw.line(screen, WHITE, (lens.x + 4, lens.y + 2), (lens.x + lens.w // 3, lens.y + 2), 1)

    elif visual == "sifflet":
        sx, sy = cx + int(r * 0.76), cy + max(1, r // 10)
        pygame.draw.rect(screen, color, (sx - int(r * 0.44), sy - max(2, r // 8), int(r * 0.50), max(4, r // 4)), border_radius=2)
        pygame.draw.circle(screen, dark, (sx + max(3, r // 6), sy), max(5, int(r * 0.34)))
        pygame.draw.circle(screen, color, (sx + max(3, r // 6), sy), max(4, int(r * 0.28)))
        pygame.draw.circle(screen, light, (sx + max(2, r // 10), sy - max(1, r // 10)), max(2, r // 10))
        # Ondes sonores dorées
        for k in range(2):
            off = int((t * 14 + k * 5) % 8)
            pygame.draw.arc(screen, (255, 220, 80), (sx + max(5, r // 4) + off, sy - 6 - k * 2, 8 + k * 4, 12 + k * 4), -0.8, 0.8, 1)

    elif visual == "filet":
        # Filet océanique en losanges + flotteurs dorés
        for i in range(-2, 3):
            x0 = cx + int(i * r * 0.38)
            pygame.draw.line(screen, (135, 225, 255), (x0 - r // 3, cy - int(r * 0.55)), (x0 + r // 3, cy + int(r * 0.55)), 1)
            pygame.draw.line(screen, (80, 185, 235), (x0 + r // 3, cy - int(r * 0.55)), (x0 - r // 3, cy + int(r * 0.55)), 1)
        for fx in (-0.75, 0.0, 0.75):
            pygame.draw.circle(screen, (255, 200, 65), (cx + int(fx * r), cy - int(r * 0.56)), max(2, r // 8))
            pygame.draw.circle(screen, WHITE, (cx + int(fx * r) - 1, cy - int(r * 0.56) - 1), max(1, r // 16))

    elif visual == "lunettes_eclipse":
        lr = max(4, int(r * 0.36))
        lx, rx = cx - lr - max(2, r // 10), cx + lr + max(2, r // 10)
        ly = cy - max(1, r // 12)
        for gx in (lx, rx):
            pygame.draw.circle(screen, (255, 165, 35), (gx, ly), lr + 2)
            pygame.draw.circle(screen, (16, 16, 26), (gx, ly), lr - 1)
            pygame.draw.circle(screen, (255, 240, 160), (gx - lr // 2, ly - lr // 2), max(2, r // 10))
        pygame.draw.line(screen, (255, 205, 75), (lx + lr, ly), (rx - lr, ly), max(2, r // 10))

    elif visual == "casque_vr":
        body = pygame.Rect(cx - int(r * 0.98), cy - int(r * 0.44), int(r * 1.96), max(9, int(r * 0.68)))
        pygame.draw.rect(screen, dark, body, border_radius=6)
        pygame.draw.rect(screen, color, (body.x + 1, body.y + 1, max(4, body.w - 2), max(4, body.h - 2)), border_radius=5)
        visor = pygame.Rect(body.x + 4, body.y + 3, max(6, body.w - 8), max(4, body.h - 6))
        pygame.draw.rect(screen, (18, 16, 34), visor, border_radius=3)
        # Scanner LED cyber-néon animé
        scan_x = visor.x + int((0.5 + 0.5 * math.sin(t * 4.2)) * max(1, visor.w - max(6, visor.w // 3)))
        pygame.draw.rect(screen, (65, 240, 255), (scan_x, visor.centery - max(1, visor.h // 5), max(6, visor.w // 3), max(2, visor.h // 3)), border_radius=2)
        pygame.draw.rect(screen, (215, 115, 255), body, 1, border_radius=6)

    elif visual == "badge":
        bx, by = cx + int(r * 0.72), cy + int(r * 0.28)
        br = max(5, int(r * 0.36))
        pygame.draw.polygon(screen, (220, 55, 70), [(bx - br // 2, by + br // 2), (bx - br // 3, by + br + 5), (bx, by + br + 2), (bx + br // 3, by + br + 5), (bx + br // 2, by + br // 2)])
        pygame.draw.circle(screen, (245, 198, 65), (bx, by), br + 1)
        pygame.draw.circle(screen, color, (bx, by), max(3, br - 1))
        pygame.draw.polygon(screen, (255, 240, 140), _star_points(bx, by, max(3, br - 2), max(1, br // 2), t * 1.4))

    elif visual == "olive":
        # Rameau d'olivier de la paix brillant
        ox0, oy0 = cx + int(r * 0.45), cy + int(r * 0.16)
        pts = [(ox0, oy0), (ox0 + int(r * 0.36), oy0 - int(r * 0.28)), (ox0 + int(r * 0.58), oy0 - int(r * 0.66))]
        pygame.draw.lines(screen, (70, 145, 58), False, pts, max(2, r // 10))
        for lx, ly, col_l in (
            (ox0 + int(r * 0.22), oy0 - int(r * 0.14), (85, 205, 95)),
            (ox0 + int(r * 0.46), oy0 - int(r * 0.34), (110, 230, 115)),
            (ox0 + int(r * 0.58), oy0 - int(r * 0.64), (135, 245, 135)),
            (ox0 + int(r * 0.26), oy0 - int(r * 0.42), (75, 190, 85)),
        ):
            pygame.draw.ellipse(screen, col_l, (lx - max(3, r // 5), ly - max(2, r // 8), max(6, int(r * 0.40)), max(4, int(r * 0.24))))
        pygame.draw.circle(screen, (255, 220, 90), (ox0 + int(r * 0.34), oy0 - int(r * 0.24)), max(2, r // 9))

    elif visual == "masque":
        # Masque Neige Noire tactique à visière néon pourpre
        mrect = pygame.Rect(cx - int(r * 0.88), cy - int(r * 0.36), int(r * 1.76), max(9, int(r * 0.72)))
        pygame.draw.ellipse(screen, (24, 22, 36), mrect)
        pygame.draw.ellipse(screen, (165, 95, 255), mrect, max(1, r // 11))
        for side in (-1, 1):
            fx = cx + int(side * r * 0.48)
            pygame.draw.circle(screen, (48, 44, 70), (fx, cy + max(1, r // 12)), max(3, r // 5))
            pygame.draw.circle(screen, (195, 125, 255), (fx, cy + max(1, r // 12)), max(2, r // 8))
        pygame.draw.line(screen, (110, 235, 255), (cx - int(r * 0.22), cy + max(1, r // 10)), (cx + int(r * 0.22), cy + max(1, r // 10)), max(2, r // 11))

    elif visual == "lunettes_soleil":
        lr = max(4, int(r * 0.38))
        lx, rx = cx - lr - max(2, r // 10), cx + lr + max(2, r // 10)
        ly = cy - max(1, r // 12)
        for gx in (lx, rx):
            pygame.draw.circle(screen, (255, 200, 55), (gx, ly), lr + 1)
            pygame.draw.circle(screen, (45, 24, 18), (gx, ly), lr - 1)
            pygame.draw.arc(screen, (255, 145, 55), (gx - lr + 2, ly - lr + 2, (lr - 2) * 2, (lr - 2) * 2), 0.2, 2.2, max(1, r // 12))
            pygame.draw.line(screen, WHITE, (gx - lr // 2, ly - lr // 3), (gx, ly - lr // 2 + 1), 1)
        pygame.draw.line(screen, (255, 210, 75), (lx + lr, ly), (rx - lr, ly), max(2, r // 10))

    elif visual == "gourde":
        gx, gy = cx + int(r * 0.68), cy - int(r * 0.38)
        gw, gh = max(7, int(r * 0.44)), max(12, int(r * 0.88))
        pygame.draw.rect(screen, color, (gx, gy, gw, gh), border_radius=4)
        pygame.draw.rect(screen, light, (gx + 1, gy + 2, max(2, gw // 3), max(6, gh - 4)), border_radius=2)
        pygame.draw.rect(screen, (80, 90, 110), (gx + gw // 4, gy - max(3, r // 6), max(4, gw // 2), max(4, r // 5)), border_radius=2)
        pygame.draw.rect(screen, WHITE, (gx + 1, gy + gh // 2, gw - 2, max(2, gh // 6)))

    elif visual == "chapeau_paille":
        pygame.draw.ellipse(screen, (220, 175, 75), (cx - int(r * 1.16), cy - int(r * 0.62), int(r * 2.32), max(6, int(r * 0.42))))
        pygame.draw.ellipse(screen, (245, 208, 105), (cx - int(r * 0.72), cy - int(r * 1.18), int(r * 1.44), int(r * 0.78)))
        pygame.draw.rect(screen, (220, 58, 68), (cx - int(r * 0.70), cy - int(r * 0.66), int(r * 1.40), max(3, r // 6)), border_radius=2)

    elif visual == "parasol":
        pygame.draw.line(screen, (145, 92, 42), (cx + int(r * 0.20), cy + int(r * 0.30)), (cx + int(r * 0.20), cy - int(r * 1.18)), max(2, r // 9))
        top = (cx + int(r * 0.20), cy - int(r * 1.26))
        p_l = (cx - int(r * 0.96), cy - int(r * 0.56))
        p_m1 = (cx - int(r * 0.34), cy - int(r * 0.50))
        p_m2 = (cx + int(r * 0.58), cy - int(r * 0.50))
        p_r = (cx + int(r * 1.18), cy - int(r * 0.56))
        pygame.draw.polygon(screen, color, (top, p_l, p_m1))
        pygame.draw.polygon(screen, WHITE, (top, p_m1, p_m2))
        pygame.draw.polygon(screen, color, (top, p_m2, p_r))
        pygame.draw.lines(screen, (255, 220, 95), False, (p_l, top, p_r), max(1, r // 12))

def _star_points(cx, cy, outer_r, inner_r=None, rotation=0.0, points=5):
    if inner_r is None:
        inner_r = outer_r * 0.4
    points = max(3, int(points))
    pts = []
    for i in range(points):
        a = rotation + (i * 2 * math.pi / points) - math.pi / 2
        pts.append((cx + int(outer_r * math.cos(a)), cy + int(outer_r * math.sin(a))))
        a += math.pi / points
        pts.append((cx + int(inner_r * math.cos(a)), cy + int(inner_r * math.sin(a))))
    return pts

def _triangle_points(cx, cy, radius, rotation=0.0):
    pts = []
    for i in range(3):
        a = rotation - math.pi / 2 + i * 2 * math.pi / 3
        pts.append((cx + int(radius * math.cos(a)), cy + int(radius * math.sin(a))))
    return pts

def _mix_rgb(c1, c2, factor):
    f = max(0.0, min(1.0, float(factor)))
    return (
        int(c1[0] + (c2[0] - c1[0]) * f),
        int(c1[1] + (c2[1] - c1[1]) * f),
        int(c1[2] + (c2[2] - c1[2]) * f),
    )

def _draw_glow(layer, ox, oy, radius, rgb, alpha=110, steps=4):
    steps = max(1, int(steps))
    for i in range(steps, 0, -1):
        frac = i / steps
        rad = max(2, int(radius * (0.55 + 0.65 * frac)))
        a = max(6, int(alpha * (1.0 - frac * 0.72) / steps * 2.1))
        pygame.draw.circle(layer, (rgb[0], rgb[1], rgb[2], min(255, a)), (ox, oy), rad)

def _draw_sparkle(layer, sx, sy, size, rgb, alpha=235):
    s = max(2, int(size))
    col = (rgb[0], rgb[1], rgb[2], max(0, min(255, int(alpha))))
    pts = [
        (sx, sy - s),
        (sx + max(1, s // 4), sy - max(1, s // 4)),
        (sx + s, sy),
        (sx + max(1, s // 4), sy + max(1, s // 4)),
        (sx, sy + s),
        (sx - max(1, s // 4), sy + max(1, s // 4)),
        (sx - s, sy),
        (sx - max(1, s // 4), sy - max(1, s // 4)),
    ]
    pygame.draw.polygon(layer, col, pts)

def _draw_radial_sphere(layer, ox, oy, r, edge_col, mid_col, core_col, gloss=True):
    steps = max(5, min(10, r // 2))
    for i in range(steps, 0, -1):
        frac = i / steps
        rad = max(1, int(r * frac))
        if frac > 0.55:
            col = _mix_rgb(mid_col, edge_col, (frac - 0.55) / 0.45)
        else:
            col = _mix_rgb(core_col, mid_col, frac / 0.55)
        shift = int((1.0 - frac) * r * 0.16)
        pygame.draw.circle(layer, (*col, 255), (ox - shift, oy - shift), rad)
    if gloss and r >= 8:
        gx = ox - int(r * 0.30)
        gy = oy - int(r * 0.32)
        gw = max(3, int(r * 0.38))
        gh = max(2, int(r * 0.22))
        gloss_col = _mix_rgb(core_col, WHITE, 0.78)
        pygame.draw.ellipse(layer, (*gloss_col, 255), (gx - gw // 2, gy - gh // 2, gw, gh))

def _draw_limited_skin(screen, visual, skin_id, cx, cy, base_radius, color, t):
    """Rendu haut de gamme, détaillé et toujours animé pour tous les skins limités."""
    r = max(8, int(base_radius))
    pad = max(12, int(r * 0.78))
    size = (r + pad) * 2
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = r + pad
    pulse = 0.5 + 0.5 * math.sin(t * 3.2)

    if visual == "soleil" or skin_id == "skin_soleil":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.10 * pulse)), (255, 145, 20), alpha=150, steps=5)
        rot = t * 1.15
        for i in range(12):
            a = rot + i * (math.pi / 6)
            long_ray = (i % 2 == 0)
            tip_len = r * (1.36 + 0.08 * math.sin(t * 5 + i) if long_ray else 1.20)
            base_w = 0.20 if long_ray else 0.14
            p1 = (ox + int(math.cos(a - base_w) * (r * 0.86)), oy + int(math.sin(a - base_w) * (r * 0.86)))
            p2 = (ox + int(math.cos(a) * tip_len), oy + int(math.sin(a) * tip_len))
            p3 = (ox + int(math.cos(a + base_w) * (r * 0.86)), oy + int(math.sin(a + base_w) * (r * 0.86)))
            ray_col = (255, 215, 70, 235) if long_ray else (255, 125, 25, 210)
            pygame.draw.polygon(layer, ray_col, (p1, p2, p3))
        _draw_radial_sphere(layer, ox, oy, r, (220, 75, 10), color, (255, 250, 195), gloss=True)
        pygame.draw.circle(layer, (255, 240, 160, 220), (ox, oy), r, max(1, r // 11))
        for i in range(4):
            a = -t * 2.1 + i * (math.pi / 2)
            ex = ox + int(math.cos(a) * (r * 1.24))
            ey = oy + int(math.sin(a) * (r * 1.24))
            _draw_sparkle(layer, ex, ey, max(3, r // 5), (255, 240, 150), 220)

    elif visual == "aurore" or skin_id == "skin_aurore":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (70, 255, 195), alpha=155, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (10, 18, 52), (18, 42, 92), (38, 95, 130), gloss=False)
        # Rubans d'aurore boréale ondulants
        ribbon_pal = (
            (60, 255, 185, 185),
            (95, 230, 255, 165),
            (175, 110, 255, 155),
            (255, 115, 220, 130),
        )
        for idx, rcol in enumerate(ribbon_pal):
            pts_top = []
            pts_bot = []
            steps = 11
            for s in range(steps):
                u = (s / (steps - 1)) * 2.0 - 1.0
                x = ox + int(u * r * 0.86)
                wave = math.sin(u * 2.9 + t * (2.0 + idx * 0.35) + idx * 1.3) * r * 0.24
                y_mid = oy + int((-0.34 + idx * 0.22) * r + wave)
                half_h = max(2, int(r * 0.13))
                # Clamp dans le disque
                dx = x - ox
                max_y = math.sqrt(max(0.0, (r * 0.92) ** 2 - dx * dx))
                yt = max(oy - int(max_y), min(oy + int(max_y), y_mid - half_h))
                yb = max(oy - int(max_y), min(oy + int(max_y), y_mid + half_h))
                pts_top.append((x, yt))
                pts_bot.append((x, yb))
            poly = pts_top + list(reversed(pts_bot))
            if len(poly) >= 3:
                pygame.draw.polygon(layer, rcol, poly)
        # Étoiles polaires internes
        for i in range(5):
            sa = i * 1.35 + 0.4
            sx = ox + int(math.cos(sa) * r * 0.56)
            sy = oy + int(math.sin(sa) * r * 0.52)
            tw = 130 + int(120 * (0.5 + 0.5 * math.sin(t * 4.5 + i * 1.7)))
            pygame.draw.circle(layer, (235, 255, 250, tw), (sx, sy), max(1, r // 13))
        pygame.draw.circle(layer, (145, 255, 225, 235), (ox, oy), r, max(2, r // 10))
        pygame.draw.circle(layer, (230, 255, 250, 190), (ox, oy), max(2, r - 2), 1)
        for i in range(3):
            a = t * 1.6 + i * (2 * math.pi / 3)
            _draw_sparkle(layer, ox + int(math.cos(a) * r * 1.22), oy + int(math.sin(a) * r * 1.22), max(3, r // 5), (150, 255, 230), 230)

    elif visual == "cavalier" or skin_id == "skin_cavalier":
        _draw_glow(layer, ox, oy, int(r * (1.24 + 0.07 * pulse)), (215, 165, 55), alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (18, 16, 28), (42, 38, 62), (76, 66, 108), gloss=False)
        # Damier subtil d'échiquier dans le médaillon
        cell = max(4, r // 3)
        for gx in range(-2, 3):
            for gy in range(-2, 3):
                if (gx + gy) % 2 == 0:
                    rx = ox + gx * cell
                    ry = oy + gy * cell
                    if (rx - ox) ** 2 + (ry - oy) ** 2 < (r * 0.78) ** 2:
                        pygame.draw.rect(layer, (255, 230, 165, 36), (rx - cell // 2, ry - cell // 2, cell, cell))
        # Anneau royal doré
        pygame.draw.circle(layer, (245, 198, 72, 245), (ox, oy), r, max(2, r // 9))
        pygame.draw.circle(layer, (255, 242, 185, 200), (ox, oy), max(2, r - max(2, r // 9)), 1)
        # Silhouette sculptée de cavalier d'échecs
        knight_pts = [
            (ox - int(r * 0.44), oy + int(r * 0.58)),
            (ox + int(r * 0.44), oy + int(r * 0.58)),
            (ox + int(r * 0.36), oy + int(r * 0.36)),
            (ox + int(r * 0.24), oy + int(r * 0.08)),
            (ox + int(r * 0.48), oy - int(r * 0.05)),
            (ox + int(r * 0.46), oy - int(r * 0.28)),
            (ox + int(r * 0.16), oy - int(r * 0.54)),
            (ox + int(r * 0.08), oy - int(r * 0.72)),
            (ox - int(r * 0.08), oy - int(r * 0.56)),
            (ox - int(r * 0.36), oy - int(r * 0.30)),
            (ox - int(r * 0.42), oy + int(r * 0.08)),
            (ox - int(r * 0.28), oy + int(r * 0.36)),
        ]
        pygame.draw.polygon(layer, (238, 242, 250, 255), knight_pts)
        pygame.draw.polygon(layer, (245, 198, 72, 255), knight_pts, max(1, r // 13))
        # Crinière dorée + socle + œil brillant
        mane = [
            (ox - int(r * 0.08), oy - int(r * 0.52)),
            (ox - int(r * 0.30), oy - int(r * 0.28)),
            (ox - int(r * 0.34), oy + int(r * 0.06)),
            (ox - int(r * 0.16), oy - int(r * 0.05)),
            (ox - int(r * 0.18), oy - int(r * 0.28)),
        ]
        pygame.draw.polygon(layer, (245, 192, 62, 235), mane)
        pygame.draw.rect(layer, (245, 198, 72, 255), (ox - int(r * 0.46), oy + int(r * 0.46), int(r * 0.92), max(3, int(r * 0.16))), border_radius=2)
        eye_x, eye_y = ox + int(r * 0.18), oy - int(r * 0.26)
        pygame.draw.circle(layer, (40, 230, 255, 255), (eye_x, eye_y), max(2, r // 9))
        pygame.draw.circle(layer, (255, 255, 255, 255), (eye_x, eye_y), max(1, r // 18))
        _draw_sparkle(layer, ox + int(r * 0.72), oy - int(r * 0.72), max(3, r // 4), (255, 232, 130), int(160 + 90 * pulse))

    elif visual == "medaille" or skin_id == "skin_medaille":
        _draw_glow(layer, ox, oy, int(r * (1.26 + 0.07 * pulse)), (255, 205, 55), alpha=150, steps=5)
        # Ruban olympique tricolore au-dessus
        rib_top = oy - int(r * 1.28)
        rib_bot = oy - int(r * 0.65)
        pygame.draw.polygon(layer, (220, 48, 58, 255), [(ox - int(r * 0.55), rib_top), (ox - int(r * 0.14), rib_top), (ox, rib_bot), (ox - int(r * 0.22), rib_bot)])
        pygame.draw.polygon(layer, (38, 118, 235, 255), [(ox + int(r * 0.55), rib_top), (ox + int(r * 0.14), rib_top), (ox, rib_bot), (ox + int(r * 0.22), rib_bot)])
        pygame.draw.polygon(layer, (248, 248, 255, 235), [(ox - int(r * 0.16), rib_top), (ox + int(r * 0.16), rib_top), (ox + int(r * 0.06), rib_bot), (ox - int(r * 0.06), rib_bot)])
        # Disque or ciselé
        _draw_radial_sphere(layer, ox, oy, r, (190, 120, 12), color, (255, 248, 175), gloss=False)
        pygame.draw.circle(layer, (255, 240, 155, 250), (ox, oy), r, max(2, r // 9))
        pygame.draw.circle(layer, (185, 118, 16, 220), (ox, oy), max(4, int(r * 0.76)), max(1, r // 13))
        # Étoile centrale gravée
        star = _star_points(ox, oy, int(r * 0.56), int(r * 0.25), -0.05 + 0.10 * math.sin(t * 2.2))
        pygame.draw.polygon(layer, (255, 245, 185, 255), star)
        pygame.draw.polygon(layer, (195, 130, 20, 235), star, 1)
        # Reflet brillant qui balaye la médaille (sans tache grise SRCALPHA)
        sweep = ((t * 0.9) % 2.2) - 1.1
        sx = ox + int(sweep * r * 0.72)
        if abs(sx - ox) < r * 0.70:
            sheen = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.line(sheen, (255, 252, 225, 135), (sx - r // 4, oy - int(r * 0.58)), (sx + r // 4, oy + int(r * 0.58)), max(2, r // 6))
            layer.blit(sheen, (0, 0))
        _draw_sparkle(layer, ox - int(r * 0.75), oy - int(r * 0.65), max(3, r // 4), (255, 250, 190), int(150 + 100 * pulse))

    elif visual == "fleur" or skin_id == "skin_fleur":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (255, 135, 205), alpha=145, steps=5)
        rot = t * 0.75
        # Feuilles émeraude derrière
        for i in range(3):
            a = -rot * 0.5 + i * (2 * math.pi / 3) + 0.4
            lx = ox + int(math.cos(a) * r * 0.96)
            ly = oy + int(math.sin(a) * r * 0.96)
            pygame.draw.circle(layer, (45, 195, 105, 235), (lx, ly), max(3, int(r * 0.34)))
            pygame.draw.circle(layer, (130, 245, 165, 200), (lx, ly), max(2, int(r * 0.20)))
        # 6 grands pétales dégradés
        for i in range(6):
            a = rot + i * (math.pi / 3)
            px = ox + int(math.cos(a) * r * 0.62)
            py = oy + int(math.sin(a) * r * 0.62)
            pr = max(4, int(r * 0.48))
            pygame.draw.circle(layer, _mix_rgb(color, (215, 55, 140), 0.35), (px, py), pr)
            pygame.draw.circle(layer, color, (px, py), max(3, int(pr * 0.80)))
            pygame.draw.circle(layer, (255, 220, 242, 230), (ox + int(math.cos(a) * r * 0.46), oy + int(math.sin(a) * r * 0.46)), max(2, int(pr * 0.45)))
        # Cœur doré radieux
        _draw_radial_sphere(layer, ox, oy, max(4, int(r * 0.42)), (230, 150, 15), (255, 215, 55), (255, 252, 205), gloss=True)
        for i in range(4):
            a = -t * 1.4 + i * (math.pi / 2)
            _draw_sparkle(layer, ox + int(math.cos(a) * r * 1.22), oy + int(math.sin(a) * r * 1.22), max(2, r // 5), (255, 235, 175), 220)

    elif visual == "eclair" or skin_id == "skin_eclair":
        _draw_glow(layer, ox, oy, int(r * (1.35 + 0.12 * pulse)), (100, 225, 255), alpha=155, steps=5)
        _draw_radial_sphere(layer, ox, oy, int(r * 0.92), (16, 28, 72), (32, 72, 145), (90, 185, 255), gloss=False)
        pygame.draw.circle(layer, (140, 240, 255, 220), (ox, oy), int(r * 0.94), max(1, r // 11))
        # Arcs électriques crépitants autour
        for i in range(4):
            a0 = t * 3.8 + i * (math.pi / 2)
            pts = []
            for k in range(5):
                ak = a0 + k * 0.24
                jitter = (1.06 + 0.18 * math.sin(t * 18 + i * 3 + k * 2)) * r
                pts.append((ox + int(math.cos(ak) * jitter), oy + int(math.sin(ak) * jitter)))
            pygame.draw.lines(layer, (130, 245, 255, 220), False, pts, max(1, r // 12))
        # Double éclair tranchant
        bolt = [
            (ox + int(r * 0.12), oy - int(r * 1.06)),
            (ox - int(r * 0.48), oy + int(r * 0.05)),
            (ox - int(r * 0.04), oy + int(r * 0.05)),
            (ox - int(r * 0.20), oy + int(r * 1.06)),
            (ox + int(r * 0.52), oy - int(r * 0.12)),
            (ox + int(r * 0.06), oy - int(r * 0.12)),
        ]
        pygame.draw.polygon(layer, (255, 175, 20, 245), [(x + 1, y + 1) for x, y in bolt])
        pygame.draw.polygon(layer, (255, 238, 95, 255), bolt)
        pygame.draw.polygon(layer, (255, 255, 245, 255), bolt, max(1, r // 13))
        _draw_sparkle(layer, ox + int(r * 0.65), oy - int(r * 0.78), max(3, r // 4), (255, 255, 190), 240)

    elif visual == "bouclier" or skin_id == "skin_bouclier":
        _draw_glow(layer, ox, oy, int(r * (1.25 + 0.08 * pulse)), (110, 195, 255), alpha=145, steps=5)
        shield = [
            (ox, oy - int(r * 1.06)),
            (ox + int(r * 0.90), oy - int(r * 0.64)),
            (ox + int(r * 0.76), oy + int(r * 0.34)),
            (ox, oy + int(r * 1.08)),
            (ox - int(r * 0.76), oy + int(r * 0.34)),
            (ox - int(r * 0.90), oy - int(r * 0.64)),
        ]
        left_half = [shield[0], shield[3], shield[4], shield[5]]
        right_half = [shield[0], shield[1], shield[2], shield[3]]
        pygame.draw.polygon(layer, _mix_rgb(color, (215, 230, 250), 0.35), left_half)
        pygame.draw.polygon(layer, _mix_rgb(color, (24, 30, 48), 0.42), right_half)
        pygame.draw.polygon(layer, (245, 200, 75, 255), shield, max(2, r // 8))
        # Emblème gemme énergétique au centre
        gem = [
            (ox, oy - int(r * 0.44)),
            (ox + int(r * 0.30), oy),
            (ox, oy + int(r * 0.44)),
            (ox - int(r * 0.30), oy),
        ]
        pygame.draw.polygon(layer, (55, 210, 255, 255), gem)
        pygame.draw.polygon(layer, (220, 252, 255, 255), [(ox, oy - int(r * 0.24)), (ox + int(r * 0.14), oy), (ox, oy + int(r * 0.24)), (ox - int(r * 0.14), oy)])
        pygame.draw.polygon(layer, (255, 245, 200, 230), gem, 1)
        _draw_sparkle(layer, ox - int(r * 0.58), oy - int(r * 0.52), max(3, r // 4), (210, 245, 255), int(160 + 90 * pulse))

    elif visual == "anneaux" or skin_id == "skin_anneaux":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (70, 175, 255), alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (18, 52, 118), (38, 108, 195), (210, 240, 255), gloss=False)
        pygame.draw.circle(layer, (255, 215, 70, 250), (ox, oy), r, max(2, r // 9))
        # Les 5 anneaux olympiques
        ring_r = max(3, int(r * 0.30))
        thick = max(2, r // 11)
        dx = int(r * 0.46)
        dy_top = -int(r * 0.14)
        dy_bot = int(r * 0.18)
        rings = (
            (ox - dx, oy + dy_top, (30, 145, 255)),
            (ox, oy + dy_top, (25, 28, 38)),
            (ox + dx, oy + dy_top, (235, 55, 65)),
            (ox - dx // 2, oy + dy_bot, (255, 210, 40)),
            (ox + dx // 2, oy + dy_bot, (45, 205, 95)),
        )
        for rx, ry, rcol in rings:
            pygame.draw.circle(layer, (255, 255, 255, 190), (rx, ry), ring_r + 1, thick + 1)
            pygame.draw.circle(layer, (*rcol, 255), (rx, ry), ring_r, thick)
        for i in range(4):
            a = t * 1.7 + i * (math.pi / 2)
            _draw_sparkle(layer, ox + int(math.cos(a) * r * 1.18), oy + int(math.sin(a) * r * 1.18), max(2, r // 5), (255, 228, 95), 235)

    elif visual == "vague" or skin_id == "skin_vague":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (45, 210, 255), alpha=150, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (10, 42, 96), (22, 118, 198), (110, 235, 255), gloss=True)
        # 3 strates de vagues animées + écume brillante
        for i, (y_off, wcol, amp) in enumerate((
            (-0.18, (130, 240, 255, 225), 0.14),
            (0.10, (215, 250, 255, 240), 0.16),
            (0.38, (255, 255, 255, 245), 0.13),
        )):
            pts = []
            for s in range(11):
                u = (s / 10.0) * 2.0 - 1.0
                x = ox + int(u * r * 0.86)
                y = oy + int(y_off * r + math.sin(u * 4.2 - t * (3.6 + i * 0.7) + i) * r * amp)
                dx = x - ox
                max_y = math.sqrt(max(0.0, (r * 0.90) ** 2 - dx * dx))
                y = max(oy - int(max_y), min(oy + int(max_y), y))
                pts.append((x, y))
            if len(pts) > 1:
                pygame.draw.lines(layer, wcol, False, pts, max(2, r // 10))
        pygame.draw.circle(layer, (180, 248, 255, 235), (ox, oy), r, max(2, r // 11))
        for i in range(3):
            a = t * 2.2 + i * 2.1
            gx = ox + int(math.cos(a) * r * 1.18)
            gy = oy + int(math.sin(a) * r * 1.18)
            pygame.draw.circle(layer, (195, 250, 255, 220), (gx, gy), max(2, r // 9))

    elif visual in ("flocon", "flocon_noir") or skin_id in ("skin_flocon", "skin_flocon_noir"):
        is_dark = (visual == "flocon_noir" or skin_id == "skin_flocon_noir")
        glow_col = (165, 85, 255) if is_dark else (130, 225, 255)
        arm_col = (48, 42, 72) if is_dark else (170, 232, 255)
        edge_col = (210, 150, 255) if is_dark else (255, 255, 255)
        core_col = (225, 130, 255) if is_dark else (235, 252, 255)
        _draw_glow(layer, ox, oy, int(r * (1.30 + 0.08 * pulse)), glow_col, alpha=165, steps=5)
        rot = t * (0.9 if is_dark else 0.75)
        thick = max(2, r // 7)
        sub_thick = max(1, r // 10)
        for i in range(6):
            a = rot + i * (math.pi / 3)
            x2 = ox + int(math.cos(a) * r * 1.12)
            y2 = oy + int(math.sin(a) * r * 1.12)
            pygame.draw.line(layer, (*arm_col, 255), (ox, oy), (x2, y2), thick + 2)
            pygame.draw.line(layer, (*edge_col, 245), (ox, oy), (x2, y2), max(1, thick - 1))
            for frac, br_len in ((0.46, 0.34), (0.76, 0.28)):
                bx = ox + int(math.cos(a) * r * frac)
                by = oy + int(math.sin(a) * r * frac)
                for side in (-0.75, 0.75):
                    tx = bx + int(math.cos(a + side) * r * br_len)
                    ty = by + int(math.sin(a + side) * r * br_len)
                    pygame.draw.line(layer, (*arm_col, 255), (bx, by), (tx, ty), sub_thick + 1)
                    pygame.draw.line(layer, (*edge_col, 240), (bx, by), (tx, ty), sub_thick)
            pygame.draw.circle(layer, (*edge_col, 255), (x2, y2), max(2, r // 10))
        # Cristal hexagonal central
        hex_pts = [(ox + int(math.cos(rot + i * math.pi / 3) * r * 0.36), oy + int(math.sin(rot + i * math.pi / 3) * r * 0.36)) for i in range(6)]
        pygame.draw.polygon(layer, (*core_col, 255), hex_pts)
        pygame.draw.polygon(layer, (*edge_col, 255), hex_pts, max(1, r // 12))
        for i in range(3):
            a = -t * 1.5 + i * (2 * math.pi / 3)
            _draw_sparkle(layer, ox + int(math.cos(a) * r * 1.24), oy + int(math.sin(a) * r * 1.24), max(2, r // 5), edge_col, 230)

    elif visual == "eclipse" or skin_id == "skin_eclipse":
        _draw_glow(layer, ox, oy, int(r * (1.42 + 0.10 * pulse)), (255, 145, 35), alpha=170, steps=6)
        # Rayons coronaux solaires qui ondulent
        rot = t * 0.65
        for i in range(16):
            a = rot + i * (math.pi / 8)
            length = r * (1.18 + 0.26 * (0.5 + 0.5 * math.sin(t * 4.0 + i * 1.3)))
            x1 = ox + int(math.cos(a) * r * 0.85)
            y1 = oy + int(math.sin(a) * r * 0.85)
            x2 = ox + int(math.cos(a) * length)
            y2 = oy + int(math.sin(a) * length)
            pygame.draw.line(layer, (255, 195, 70, 210), (x1, y1), (x2, y2), max(1, r // 10))
        # Anneau de feu solaire
        pygame.draw.circle(layer, (255, 225, 120, 255), (ox, oy), r + max(1, r // 11))
        pygame.draw.circle(layer, (255, 150, 30, 255), (ox, oy), r)
        # Disque lunaire noir profond
        _draw_radial_sphere(layer, ox + max(1, r // 14), oy, max(4, int(r * 0.88)), (10, 10, 18), (22, 20, 34), (44, 40, 62), gloss=False)
        # Effet bague de diamant éblouissant sur le bord gauche
        da = -0.65 + 0.15 * math.sin(t * 2.0)
        dx = ox + int(math.cos(da) * r * 0.96)
        dy = oy + int(math.sin(da) * r * 0.96)
        _draw_sparkle(layer, dx, dy, max(5, int(r * 0.44)), (255, 252, 220), 255)

    elif visual == "pixel" or skin_id == "skin_pixel":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (185, 75, 255), alpha=160, steps=5)
        # Matrice 5x5 cyber-gemme pixel art avec scintillement néon
        grid = (
            (0, 1, 2, 1, 0),
            (1, 2, 3, 2, 1),
            (2, 3, 4, 3, 2),
            (1, 2, 3, 2, 1),
            (0, 1, 2, 1, 0),
        )
        pal = {
            1: (110, 40, 210),
            2: (185, 75, 255),
            3: (65, 235, 255),
            4: (255, 255, 255),
        }
        cell = max(3, int(r * 0.39))
        start = -2.5 * cell
        phase = int(t * 6.0)
        for gy in range(5):
            for gx in range(5):
                val = grid[gy][gx]
                if not val:
                    continue
                px = int(ox + start + gx * cell)
                py = int(oy + start + gy * cell)
                c = pal[val]
                if val == 2 and ((gx + gy + phase) % 5 == 0):
                    c = (255, 110, 235)
                pygame.draw.rect(layer, (*c, 255), (px, py, cell - 1, cell - 1))
                pygame.draw.rect(layer, (255, 255, 255, 95), (px, py, cell - 1, max(1, cell // 4)))
        # Coins néon cyber
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            bx = ox + int(sx * r * 0.98)
            by = oy + int(sy * r * 0.98)
            pygame.draw.rect(layer, (80, 245, 255, 235), (bx - 2, by - 2, 4, 4))

    elif visual == "feuille" or skin_id == "skin_feuille":
        _draw_glow(layer, ox, oy, int(r * (1.24 + 0.08 * pulse)), (245, 145, 40), alpha=145, steps=5)
        rot = 0.22 * math.sin(t * 2.4)
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        def _rotp(px, py):
            return (ox + int(px * cos_r - py * sin_r), oy + int(px * sin_r + py * cos_r))
        # Feuille d'automne sculptée (érable/flamme)
        leaf_raw = [
            (0, -r * 1.05),
            (r * 0.30, -r * 0.56),
            (r * 0.78, -r * 0.50),
            (r * 0.50, -r * 0.08),
            (r * 0.88, r * 0.22),
            (r * 0.34, r * 0.48),
            (0, r * 0.72),
            (-r * 0.34, r * 0.48),
            (-r * 0.88, r * 0.22),
            (-r * 0.50, -r * 0.08),
            (-r * 0.78, -r * 0.50),
            (-r * 0.30, -r * 0.56),
        ]
        pts = [_rotp(px, py) for px, py in leaf_raw]
        pygame.draw.polygon(layer, (215, 78, 22, 255), pts)
        inner_pts = [_rotp(px * 0.72, py * 0.72) for px, py in leaf_raw]
        pygame.draw.polygon(layer, (255, 165, 45, 235), inner_pts)
        pygame.draw.polygon(layer, (255, 232, 140, 235), pts, max(1, r // 11))
        # Tige + nervures
        pygame.draw.line(layer, (115, 58, 18, 255), _rotp(0, r * 0.65), _rotp(0, r * 1.10), max(2, r // 10))
        pygame.draw.line(layer, (255, 238, 170, 220), _rotp(0, -r * 0.80), _rotp(0, r * 0.62), max(1, r // 12))
        for side in (-1, 1):
            pygame.draw.line(layer, (255, 230, 150, 180), _rotp(0, -r * 0.10), _rotp(side * r * 0.52, -r * 0.34), 1)
            pygame.draw.line(layer, (255, 230, 150, 180), _rotp(0, r * 0.24), _rotp(side * r * 0.55, r * 0.14), 1)
        # Grains de sable doré tourbillonnants
        for i in range(4):
            a = t * 2.3 + i * (math.pi / 2)
            pygame.draw.circle(layer, (255, 225, 120, 220), (ox + int(math.cos(a) * r * 1.18), oy + int(math.sin(a) * r * 1.18)), max(2, r // 11))

    elif visual == "globe" or skin_id == "skin_globe":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.07 * pulse)), (70, 185, 255), alpha=150, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (18, 65, 158), (45, 140, 235), (145, 225, 255), gloss=True)
        # Continents émeraude/dorés animés
        drift = math.sin(t * 1.1) * r * 0.22
        continents = (
            (ox - int(r * 0.28 - drift), oy - int(r * 0.22), int(r * 0.34), int(r * 0.24)),
            (ox + int(r * 0.26 + drift * 0.8), oy - int(r * 0.10), int(r * 0.30), int(r * 0.34)),
            (ox - int(r * 0.06 + drift * 0.6), oy + int(r * 0.32), int(r * 0.28), int(r * 0.22)),
        )
        for cx0, cy0, cw, ch in continents:
            pygame.draw.ellipse(layer, (58, 205, 118, 235), (cx0 - cw, cy0 - ch, cw * 2, ch * 2))
            pygame.draw.ellipse(layer, (145, 240, 160, 165), (cx0 - cw // 2, cy0 - ch // 2, cw, ch))
        # Méridiens + équateur
        pygame.draw.ellipse(layer, (235, 250, 255, 130), (ox - int(r * 0.45), oy - r, int(r * 0.90), r * 2), 1)
        pygame.draw.ellipse(layer, (235, 250, 255, 130), (ox - r, oy - int(r * 0.32), r * 2, int(r * 0.64)), 1)
        pygame.draw.circle(layer, (215, 245, 255, 240), (ox, oy), r, max(2, r // 11))
        # Satellite doré en orbite
        sat_a = t * 2.1
        sx = ox + int(math.cos(sat_a) * r * 1.24)
        sy = oy + int(math.sin(sat_a) * r * 0.72)
        _draw_sparkle(layer, sx, sy, max(3, r // 4), (255, 238, 120), 255)

    elif visual == "colombe" or skin_id == "skin_colombe":
        _draw_glow(layer, ox, oy, int(r * (1.30 + 0.08 * pulse)), (175, 235, 255), alpha=155, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (55, 135, 215), (125, 200, 250), (235, 250, 255), gloss=False)
        pygame.draw.circle(layer, (255, 245, 195, 235), (ox, oy), r, max(2, r // 11))
        flap = math.sin(t * 5.2) * r * 0.16
        # Aile arrière + aile avant qui battent
        wing_back = [
            (ox - int(r * 0.10), oy),
            (ox - int(r * 0.55), oy - int(r * 0.72 - flap)),
            (ox + int(r * 0.16), oy - int(r * 0.32)),
        ]
        wing_front = [
            (ox - int(r * 0.18), oy + int(r * 0.08)),
            (ox - int(r * 0.72), oy - int(r * 0.44 + flap)),
            (ox + int(r * 0.08), oy - int(r * 0.14)),
        ]
        pygame.draw.polygon(layer, (220, 238, 255, 255), wing_back)
        # Corps + queue
        pygame.draw.polygon(layer, (240, 248, 255, 255), [(ox - int(r * 0.25), oy + int(r * 0.10)), (ox - int(r * 0.78), oy + int(r * 0.42)), (ox - int(r * 0.46), oy + int(r * 0.52))])
        pygame.draw.ellipse(layer, (255, 255, 255, 255), (ox - int(r * 0.46), oy - int(r * 0.12), int(r * 0.96), int(r * 0.56)))
        pygame.draw.circle(layer, (255, 255, 255, 255), (ox + int(r * 0.42), oy - int(r * 0.12)), max(3, int(r * 0.26)))
        pygame.draw.polygon(layer, (255, 255, 255, 255), wing_front)
        pygame.draw.polygon(layer, (185, 215, 245, 220), wing_front, 1)
        # Bec doré + rameau d'olivier + œil
        pygame.draw.polygon(layer, (255, 196, 55, 255), [(ox + int(r * 0.64), oy - int(r * 0.16)), (ox + int(r * 0.88), oy - int(r * 0.08)), (ox + int(r * 0.64), oy - int(r * 0.02))])
        pygame.draw.line(layer, (55, 185, 85, 255), (ox + int(r * 0.78), oy - int(r * 0.08)), (ox + int(r * 1.04), oy + int(r * 0.18)), max(1, r // 13))
        pygame.draw.circle(layer, (75, 225, 105, 255), (ox + int(r * 0.96), oy + int(r * 0.06)), max(2, r // 10))
        pygame.draw.circle(layer, (30, 45, 70, 255), (ox + int(r * 0.50), oy - int(r * 0.16)), max(1, r // 13))

    elif visual == "cactus":
        _draw_glow(layer, ox, oy, int(r * (1.24 + 0.07 * pulse)), (90, 230, 120), alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (195, 120, 35), (245, 185, 80), (255, 238, 175), gloss=False)
        pygame.draw.circle(layer, (255, 225, 130, 230), (ox, oy), r, max(2, r // 11))
        w = max(5, int(r * 0.44))
        pygame.draw.rect(layer, (38, 165, 72, 255), (ox - w // 2, oy - int(r * 0.66), w, int(r * 1.38)), border_radius=max(3, w // 2))
        pygame.draw.rect(layer, (45, 190, 82, 255), (ox - int(r * 0.74), oy - int(r * 0.18), int(r * 0.55), max(4, int(r * 0.30))), border_radius=4)
        pygame.draw.rect(layer, (45, 190, 82, 255), (ox - int(r * 0.74), oy - int(r * 0.46), max(4, int(r * 0.28)), int(r * 0.44)), border_radius=4)
        pygame.draw.rect(layer, (45, 190, 82, 255), (ox + int(r * 0.18), oy + int(r * 0.04), int(r * 0.55), max(4, int(r * 0.30))), border_radius=4)
        pygame.draw.rect(layer, (45, 190, 82, 255), (ox + int(r * 0.46), oy - int(r * 0.26), max(4, int(r * 0.28)), int(r * 0.46)), border_radius=4)
        # Fleur rose au sommet
        pygame.draw.circle(layer, (255, 95, 175, 255), (ox, oy - int(r * 0.70)), max(3, r // 5))
        pygame.draw.circle(layer, (255, 235, 95, 255), (ox, oy - int(r * 0.70)), max(1, r // 10))

    elif visual == "thermo":
        _draw_glow(layer, ox, oy, int(r * (1.26 + 0.10 * pulse)), (255, 85, 45), alpha=155, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (85, 18, 22), (165, 42, 32), (245, 125, 55), gloss=False)
        pygame.draw.circle(layer, (255, 210, 140, 235), (ox, oy), r, max(2, r // 11))
        tw = max(5, int(r * 0.36))
        pygame.draw.rect(layer, (240, 248, 255, 245), (ox - tw // 2, oy - int(r * 0.74), tw, int(r * 1.15)), border_radius=max(3, tw // 2))
        fill_h = int(r * (0.45 + 0.40 * pulse))
        pygame.draw.rect(layer, (255, 55, 40, 255), (ox - max(2, tw // 4), oy + int(r * 0.32) - fill_h, max(3, tw // 2), fill_h), border_radius=2)
        pygame.draw.circle(layer, (240, 248, 255, 250), (ox, oy + int(r * 0.48)), max(5, int(r * 0.34)))
        pygame.draw.circle(layer, (255, 65, 40, 255), (ox, oy + int(r * 0.48)), max(4, int(r * 0.25)))
        pygame.draw.circle(layer, (255, 225, 195, 220), (ox - max(1, r // 10), oy + int(r * 0.42)), max(1, r // 11))

    elif visual == "palmier":
        _draw_glow(layer, ox, oy, int(r * (1.26 + 0.08 * pulse)), (255, 180, 65), alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (215, 92, 48), (255, 165, 68), (255, 240, 155), gloss=False)
        pygame.draw.circle(layer, (255, 235, 160, 235), (ox, oy), r, max(2, r // 11))
        sway = math.sin(t * 2.2) * r * 0.08
        top_x = ox + int(sway)
        top_y = oy - int(r * 0.32)
        pygame.draw.line(layer, (130, 75, 32, 255), (ox - int(r * 0.10), oy + int(r * 0.78)), (top_x, top_y), max(3, r // 6))
        for i in range(6):
            a = -math.pi * 0.95 + i * (math.pi * 0.90 / 5.0) + sway * 0.03
            ex = top_x + int(math.cos(a) * r * 0.76)
            ey = top_y + int(math.sin(a) * r * 0.50) + int(r * 0.14)
            pygame.draw.line(layer, (34, 175, 78, 255), (top_x, top_y), (ex, ey), max(2, r // 7))
            pygame.draw.line(layer, (110, 235, 125, 220), (top_x, top_y), (ex, ey), max(1, r // 13))

    elif visual == "mirage":
        _draw_glow(layer, ox, oy, int(r * (1.28 + 0.08 * pulse)), (255, 200, 95), alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, (195, 115, 35), (250, 185, 85), (255, 245, 195), gloss=False)
        pygame.draw.circle(layer, (255, 240, 170, 235), (ox, oy), r, max(2, r // 11))
        # Double soleil réfracté + oasis turquoise ondulante
        pygame.draw.circle(layer, (255, 250, 200, 235), (ox, oy - int(r * 0.32)), max(4, int(r * 0.34)))
        pygame.draw.ellipse(layer, (55, 225, 235, 235), (ox - int(r * 0.74), oy + int(r * 0.06), int(r * 1.48), max(5, int(r * 0.42))))
        for i in range(2):
            yy = oy + int((0.18 + i * 0.16) * r)
            pts = [(ox - int(r * 0.62) + j * int(r * 0.25), yy + int(math.sin(t * 4.5 + j + i) * max(1, r // 12))) for j in range(6)]
            pygame.draw.lines(layer, (220, 255, 255, 220), False, pts, max(1, r // 13))

    elif visual == "etoile":
        _draw_glow(layer, ox, oy, int(r * (1.36 + 0.10 * pulse)), (255, 195, 65), alpha=165, steps=5)
        rot = t * 1.15
        outer = _star_points(ox, oy, int(r * 1.16), int(r * 0.48), rot, points=4)
        inner = _star_points(ox, oy, int(r * 0.88), int(r * 0.36), rot + math.pi / 4, points=4)
        pygame.draw.polygon(layer, (255, 155, 45, 245), inner)
        pygame.draw.polygon(layer, color, outer)
        pygame.draw.polygon(layer, (255, 252, 215, 250), outer, max(1, r // 11))
        pygame.draw.circle(layer, (255, 255, 240, 255), (ox, oy), max(3, int(r * 0.30)))
        for i in range(4):
            a = -t * 1.9 + i * (math.pi / 2)
            _draw_sparkle(layer, ox + int(math.cos(a) * r * 1.18), oy + int(math.sin(a) * r * 1.18), max(3, r // 5), (255, 235, 145), 240)

    else:
        _draw_glow(layer, ox, oy, int(r * (1.24 + 0.08 * pulse)), color, alpha=145, steps=5)
        _draw_radial_sphere(layer, ox, oy, r, _mix_rgb(color, (15, 15, 30), 0.45), color, _mix_rgb(color, WHITE, 0.65), gloss=True)
        pygame.draw.circle(layer, (255, 255, 255, 235), (ox, oy), r, max(2, r // 11))

    screen.blit(layer, (cx - ox, cy - oy))


def draw_shape_skin(screen, skin_id, cx, cy, base_radius, color, t=None, selected=False, animated=True):
    """Dessine un skin géométrique (animé ou fixe) ou un skin limité haut de gamme."""
    is_limited = skin_id.startswith("skin_") and skin_id not in (
        "skin_cercle", "skin_etoile", "skin_carre", "skin_triangle", "skin_ovale"
    )
    if is_limited:
        t_lim = t if t is not None else (pygame.time.get_ticks() / 1000.0)
        if selected:
            ring_r = int(base_radius + 8 + 1.5 * math.sin(t_lim * 5.0))
            pygame.draw.circle(screen, (255, 224, 70), (cx, cy), ring_r, 3)
            pygame.draw.circle(screen, (255, 248, 190), (cx, cy), ring_r + 2, 1)
        visual = (SHAPE_SKIN_BY_ID.get(skin_id) or {}).get("visual") or skin_id
        _draw_limited_skin(screen, visual, skin_id, cx, cy, base_radius, color, t_lim)
        return

    if animated:
        if t is None:
            t = pygame.time.get_ticks() / 1000.0
    else:
        t = 0.0
    if selected:
        pygame.draw.circle(screen, (255, 224, 70), (cx, cy), base_radius + 9, 3)

    r_base = max(8, int(base_radius))
    pad = max(10, int(r_base * 0.65))
    size = (r_base + pad) * 2
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    ox = oy = r_base + pad
    edge_col = _mix_rgb(color, (18, 20, 38), 0.36)
    hi_col = _mix_rgb(color, WHITE, 0.58)
    core_col = _mix_rgb(color, WHITE, 0.78)

    if skin_id == "skin_cercle":
        r = int(r_base * (1.0 + (0.09 * math.sin(t * 4.5) if animated else 0.0)))
        if animated:
            _draw_glow(layer, ox, oy, int(r * 1.24), color, alpha=120, steps=4)
        _draw_radial_sphere(layer, ox, oy, r, edge_col, color, core_col, gloss=True)
        pygame.draw.circle(layer, (*edge_col, 255), (ox, oy), r, max(2, r // 11))
        pygame.draw.circle(layer, (255, 255, 255, 215), (ox, oy), max(3, int(r * 0.68)), max(1, r // 13))
        if animated:
            for idx in range(2):
                ang = t * 3.6 + idx * math.pi
                px = ox + int(r * 0.96 * math.cos(ang))
                py = oy + int(r * 0.96 * math.sin(ang))
                _draw_sparkle(layer, px, py, max(3, r // 5), (255, 252, 220), 245)
        else:
            pygame.draw.circle(layer, (255, 255, 255, 255), (ox + int(r * 0.66), oy), max(2, r // 7))
        screen.blit(layer, (cx - ox, cy - oy))
    elif skin_id == "skin_etoile":
        rot = t * 1.9 if animated else 0.0
        if animated:
            _draw_glow(layer, ox, oy, int(r_base * 1.26), color, alpha=125, steps=4)
        pts = _star_points(ox, oy, r_base + 3, r_base * 0.44, rot)
        inner_pts = _star_points(ox, oy, int((r_base + 3) * 0.68), int(r_base * 0.30), rot)
        pygame.draw.polygon(layer, (*edge_col, 255), [(x + 1, y + 2) for x, y in pts])
        pygame.draw.polygon(layer, (*color, 255), pts)
        pygame.draw.polygon(layer, (*hi_col, 255), inner_pts)
        # Facettes 3D du centre vers chaque pointe
        for i in range(0, len(pts), 2):
            pygame.draw.line(layer, (*core_col, 255), (ox, oy), pts[i], max(1, r_base // 14))
        pygame.draw.polygon(layer, (255, 255, 255, 240), pts, max(1, r_base // 12))
        if animated:
            for k in range(3):
                a = -t * 2.2 + k * (2 * math.pi / 3)
                _draw_sparkle(layer, ox + int(math.cos(a) * r_base * 1.18), oy + int(math.sin(a) * r_base * 1.18), max(2, r_base // 5), (255, 245, 175), 235)
        screen.blit(layer, (cx - ox, cy - oy))
    elif skin_id == "skin_carre":
        bounce = int(4 * abs(math.sin(t * 4.0))) if animated else 0
        angle = 0.24 * math.sin(t * 3.0) if animated else 0.0
        half = r_base * 0.86
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        def _sq(scale_f):
            h = half * scale_f
            out = []
            for x, y in ((-h, -h), (h, -h), (h, h), (-h, h)):
                out.append((ox + int(x * cos_a - y * sin_a), oy - bounce + int(x * sin_a + y * cos_a)))
            return out
        if animated:
            _draw_glow(layer, ox, oy - bounce, int(r_base * 1.22), color, alpha=120, steps=4)
        outer = _sq(1.0)
        mid = _sq(0.76)
        inner = _sq(0.46)
        pygame.draw.polygon(layer, (*edge_col, 255), [(x + 1, y + 2) for x, y in outer])
        pygame.draw.polygon(layer, (*color, 255), outer)
        # Biseaux 3D
        pygame.draw.polygon(layer, (*hi_col, 255), (outer[0], outer[1], mid[1], mid[0]))
        pygame.draw.polygon(layer, (*edge_col, 255), (outer[2], outer[3], mid[3], mid[2]))
        pygame.draw.polygon(layer, (*color, 255), mid)
        pygame.draw.polygon(layer, (*core_col, 255), inner)
        pygame.draw.polygon(layer, (255, 255, 255, 235), outer, max(1, r_base // 12))
        if animated:
            _draw_sparkle(layer, outer[0][0], outer[0][1], max(3, r_base // 5), (225, 250, 255), 240)
        screen.blit(layer, (cx - ox, cy - oy))
    elif skin_id == "skin_triangle":
        rot = 0.30 * math.sin(t * 3.2) if animated else 0.0
        if animated:
            _draw_glow(layer, ox, oy, int(r_base * 1.24), color, alpha=120, steps=4)
        pts = _triangle_points(ox, oy, r_base + 2, rot)
        pygame.draw.polygon(layer, (*edge_col, 255), [(x + 1, y + 2) for x, y in pts])
        # 3 facettes prismatiques 3D
        pygame.draw.polygon(layer, (*hi_col, 255), ((ox, oy), pts[0], pts[2]))
        pygame.draw.polygon(layer, (*color, 255), ((ox, oy), pts[0], pts[1]))
        pygame.draw.polygon(layer, (*edge_col, 255), ((ox, oy), pts[1], pts[2]))
        inner = _triangle_points(ox, oy, int(r_base * 0.45), rot)
        pygame.draw.polygon(layer, (*core_col, 255), inner)
        pygame.draw.polygon(layer, (255, 255, 255, 235), pts, max(1, r_base // 12))
        if animated:
            _draw_sparkle(layer, pts[0][0], pts[0][1], max(3, r_base // 5), (220, 255, 225), 240)
        screen.blit(layer, (cx - ox, cy - oy))
    elif skin_id == "skin_ovale":
        pulse = 0.16 * math.sin(t * 4.2) if animated else 0.0
        rx = int(r_base * (1.14 + pulse))
        ry = int(r_base * (0.78 - pulse * 0.45))
        if animated:
            _draw_glow(layer, ox, oy, int(r_base * 1.22), color, alpha=120, steps=4)
        pygame.draw.ellipse(layer, (*edge_col, 255), (ox - rx + 1, oy - ry + 2, rx * 2, ry * 2))
        pygame.draw.ellipse(layer, (*color, 255), (ox - rx, oy - ry, rx * 2, ry * 2))
        pygame.draw.ellipse(layer, (*hi_col, 255), (ox - int(rx * 0.78), oy - int(ry * 0.76), int(rx * 1.48), int(ry * 1.38)))
        pygame.draw.ellipse(layer, (*core_col, 255), (ox - int(rx * 0.56), oy - int(ry * 0.54), int(rx * 0.76), int(ry * 0.54)))
        pygame.draw.ellipse(layer, (255, 255, 255, 235), (ox - rx, oy - ry, rx * 2, ry * 2), max(1, r_base // 12))
        if animated:
            a = t * 3.0
            _draw_sparkle(layer, ox + int(math.cos(a) * rx), oy + int(math.sin(a) * ry), max(3, r_base // 5), (255, 230, 245), 240)
        screen.blit(layer, (cx - ox, cy - oy))
    else:
        pygame.draw.circle(screen, color, (cx, cy), base_radius)
