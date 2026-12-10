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

def catalog_event_for_date(today=None):
    """Événement du catalogue pour la saison en cours.

    L'hiver de décembre ouvre déjà la collection de l'année suivante
    (décembre 2026 → hiver 2027), pas la canicule de l'été passé.
    """
    today = today or get_shop_reference_date()
    season = _season_for_month(today.month)
    year = today.year + (1 if season == "hiver" and today.month == 12 else 0)
    cfg = load_shop_season_config()
    events = cfg.get("events") or {}
    best = None
    best_dist = None
    for eid, info in events.items():
        if not isinstance(info, dict) or str(info.get("season") or "") != season:
            continue
        try:
            ev_year = int(info.get("year") or 0)
        except (TypeError, ValueError):
            continue
        if ev_year == year:
            return eid
        dist = abs(ev_year - year)
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best = eid
    return best

_SEASON_ORDER = {"hiver": 0, "printemps": 1, "ete": 2, "automne": 3}
_PREV_SEASON = {
    "hiver": ("automne", -1),
    "printemps": ("hiver", 0),
    "ete": ("printemps", 0),
    "automne": ("ete", 0),
}

def _catalog_event_for_season_year(season, year, events, exclude=None):
    """Trouve l'événement du catalogue le plus proche pour (season, year)."""
    best = None
    best_dist = None
    for eid, info in (events or {}).items():
        if eid == exclude:
            continue
        if not isinstance(info, dict) or str(info.get("season") or "") != season:
            continue
        try:
            ev_year = int(info.get("year") or 0)
        except (TypeError, ValueError):
            continue
        if ev_year == year:
            return eid
        dist = abs(ev_year - year)
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best = eid
    return best

def get_previous_shop_event(today=None):
    """Retourne l'événement saisonnier limité précédant l'événement actuel."""
    today = today or get_shop_reference_date()
    current_event = catalog_event_for_date(today)
    season = _season_for_month(today.month)
    year = today.year + (1 if season == "hiver" and today.month == 12 else 0)
    cfg = load_shop_season_config()
    events = cfg.get("events") or {}

    prev_season, year_delta = _PREV_SEASON.get(season, ("automne", -1))
    prev_year = year + year_delta
    prev_event = _catalog_event_for_season_year(prev_season, prev_year, events, exclude=current_event)
    if prev_event:
        return prev_event

    # Repli chronologique sur tous les événements de SEASONAL_SKINS
    ordered = []
    for skin in SEASONAL_SKINS:
        eid = skin.get("event")
        info = events.get(eid) if isinstance(events, dict) else None
        ev_year = int(info.get("year") or 0) if isinstance(info, dict) else 0
        ev_season = str((info or {}).get("season") or skin.get("season") or "")
        ordered.append(((ev_year, _SEASON_ORDER.get(ev_season, 0)), eid))
    ordered.sort(key=lambda item: item[0])
    eids = [eid for _, eid in ordered if eid]
    if not eids:
        return None
    if current_event in eids:
        idx = eids.index(current_event)
        return eids[(idx - 1) % len(eids)]
    return eids[-1]

def get_previous_seasonal_skin(today=None):
    """Retourne le skin limité (saisonnier) de l'événement précédent, jamais l'actuel."""
    current_event = catalog_event_for_date(today)
    prev_event = get_previous_shop_event(today)
    if prev_event:
        for skin in SEASONAL_SKINS:
            if skin.get("event") == prev_event:
                return skin
    for skin in SEASONAL_SKINS:
        if skin.get("event") != current_event:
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

# --- Événements réel / auto-publication (2 à 15 jours dès qu'ils sont connus) ---
LIVE_EVENTS_FILE = "pacman_live_events.json"

LIVE_EVENT_MIN_DAYS = 2

LIVE_EVENT_MAX_DAYS = 15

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
            headers={"User-Agent": "OrbeRushLocalGame/1.0 (live-events; educational)"},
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

        threading.Thread(target=fetch_online, daemon=True).start()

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
    eid = get_active_shop_event(today)
    cfg = load_shop_season_config()
    info = (cfg.get("events") or {}).get(eid) if eid else None
    if isinstance(info, dict) and info.get("label"):
        label = str(info["label"])
    else:
        label = (cfg.get("seasons") or {}).get(get_active_shop_season(today), "Saison")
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
    """Miniature d'accessoire pour le menu."""
    acc = ACCESSORY_BY_ID.get(acc_id)
    if not acc:
        return
    s = max(14, int(22 * scale))
    if selected:
        pygame.draw.circle(screen, (255, 230, 80), (cx, cy), s + 10, 3)
    # Fond teal type Muncher pour prévisualiser
    pygame.draw.ellipse(screen, MUNCHER_TEAL, (cx - s, cy - int(s * 0.85), s * 2, int(s * 1.7)))
    draw_accessory_at(screen, acc_id, cx, cy, s)

def draw_accessory_at(screen, acc_id, cx, cy, radius):
    """Dessine un accessoire autour d'un centre (Pac-Man ou preview)."""
    acc = ACCESSORY_BY_ID.get(acc_id)
    if not acc:
        return
    color = ACCESSORY_COLORS.get(acc["color_key"], (40, 190, 220))
    visual = acc.get("visual") or acc["type"]
    if acc["type"] == "lunette" or visual == "lunette":
        r = max(3, radius // 3)
        left = (cx - r - 2, cy - 1)
        right = (cx + r + 2, cy - 1)
        pygame.draw.circle(screen, color, left, r, 2)
        pygame.draw.circle(screen, color, right, r, 2)
        pygame.draw.line(screen, color, (left[0] + r - 1, left[1]), (right[0] - r + 1, right[1]), 2)
        pygame.draw.line(screen, color, (left[0] - r, left[1]), (left[0] - r - 4, left[1] + 2), 2)
        pygame.draw.line(screen, color, (right[0] + r, right[1]), (right[0] + r + 4, right[1] + 2), 2)
    elif acc["type"] == "casquette" or visual == "casquette":
        brim = pygame.Rect(cx - radius, cy - radius // 2 - 2, radius * 2, max(4, radius // 3))
        pygame.draw.ellipse(screen, color, brim)
        cap = pygame.Rect(cx - radius + 4, cy - radius - 2, radius * 2 - 8, radius)
        pygame.draw.ellipse(screen, color, cap)
        pygame.draw.ellipse(screen, BLACK, cap, 1)
    elif acc["type"] == "pistolet" or visual == "pistolet":
        gun_x = cx + radius - 2
        gun_y = cy + 2
        pygame.draw.rect(screen, color, (gun_x, gun_y - 3, radius + 6, 6), border_radius=2)
        pygame.draw.rect(screen, color, (gun_x - 2, gun_y + 2, 8, 10), border_radius=2)
        pygame.draw.rect(screen, BLACK, (gun_x, gun_y - 3, radius + 6, 6), 1, border_radius=2)
    elif visual == "ventilo":
        fx, fy = cx, cy - radius - max(6, radius // 3)
        fan_r = max(8, radius // 2 + 4)
        pygame.draw.circle(screen, (70, 70, 80), (fx, fy), fan_r + 2, 2)
        pygame.draw.circle(screen, (200, 220, 230), (fx, fy), fan_r)
        rot = (pygame.time.get_ticks() / 180.0) % (2 * math.pi)
        for i in range(3):
            a = rot + i * (2 * math.pi / 3)
            bx = fx + int(math.cos(a) * (fan_r - 2))
            by = fy + int(math.sin(a) * (fan_r - 2))
            pygame.draw.line(screen, color, (fx, fy), (bx, by), max(2, fan_r // 4))
            pygame.draw.circle(screen, color, (bx, by), max(2, fan_r // 5))
        pygame.draw.circle(screen, (50, 50, 55), (fx, fy), max(2, fan_r // 5))
        pygame.draw.line(screen, (90, 90, 100), (fx, fy + fan_r), (cx, cy - radius // 2), 2)
    elif visual == "echarpe":
        # Écharpe autour du cou
        pygame.draw.arc(screen, color, (cx - radius, cy - 4, radius * 2, radius), 0.2, math.pi - 0.2, max(3, radius // 4))
        pygame.draw.rect(screen, color, (cx + radius // 3, cy + 2, max(4, radius // 3), radius), border_radius=2)
        pygame.draw.rect(screen, color, (cx + radius // 3 + 6, cy + 4, max(3, radius // 4), radius - 2), border_radius=2)
    elif visual == "bonnet":
        hat = pygame.Rect(cx - radius + 2, cy - radius - 6, radius * 2 - 4, radius)
        pygame.draw.ellipse(screen, color, hat)
        pygame.draw.ellipse(screen, BLACK, hat, 1)
        pygame.draw.circle(screen, WHITE, (cx, cy - radius - 8), max(3, radius // 5))
        brim = pygame.Rect(cx - radius - 2, cy - radius // 2 - 4, radius * 2 + 4, max(4, radius // 4))
        pygame.draw.ellipse(screen, color, brim)
    elif visual == "couronne_fleurs":
        for i in range(6):
            a = -math.pi / 2 + i * (math.pi / 3)
            fx = cx + int(math.cos(a) * (radius + 2))
            fy = cy - radius // 2 + int(math.sin(a) * 6) - 8
            pygame.draw.circle(screen, color, (fx, fy), max(3, radius // 6))
            pygame.draw.circle(screen, (255, 230, 80), (fx, fy), max(1, radius // 12))
    elif visual == "torche":
        pygame.draw.rect(screen, (120, 80, 40), (cx - 3, cy - radius, 6, radius + 8), border_radius=2)
        flame_y = cy - radius - 6
        pygame.draw.circle(screen, (255, 140, 20), (cx, flame_y), 7)
        pygame.draw.circle(screen, (255, 220, 80), (cx, flame_y - 2), 4)
    elif visual == "roi_echecs":
        pygame.draw.rect(screen, color, (cx - 6, cy - radius // 2, 12, radius), border_radius=2)
        pygame.draw.rect(screen, color, (cx - 10, cy - radius // 2 - 6, 20, 8), border_radius=2)
        pygame.draw.rect(screen, (255, 215, 0), (cx - 2, cy - radius - 4, 4, 10))
        pygame.draw.rect(screen, (255, 215, 0), (cx - 5, cy - radius, 10, 3))
    elif visual == "antenne":
        pygame.draw.line(screen, color, (cx, cy - radius // 2), (cx, cy - radius - 10), 3)
        pygame.draw.circle(screen, (255, 80, 80), (cx, cy - radius - 12), 4)
        pygame.draw.arc(screen, color, (cx - 10, cy - radius - 8, 20, 16), 0.3, math.pi - 0.3, 2)
    elif visual == "casque":
        pygame.draw.ellipse(screen, color, (cx - radius + 2, cy - radius - 2, radius * 2 - 4, radius + 4))
        pygame.draw.rect(screen, color, (cx - radius + 4, cy - radius // 3, radius * 2 - 8, 8))
        pygame.draw.rect(screen, (60, 60, 70), (cx - 4, cy - radius - 6, 8, 6))
    elif visual == "lunettes_polaires":
        pygame.draw.rect(screen, color, (cx - radius + 2, cy - 6, radius - 4, 10), border_radius=2)
        pygame.draw.rect(screen, color, (cx + 2, cy - 6, radius - 4, 10), border_radius=2)
        pygame.draw.line(screen, color, (cx - 2, cy), (cx + 2, cy), 2)
    elif visual == "sifflet":
        pygame.draw.ellipse(screen, color, (cx + radius // 2, cy - 4, 14, 10))
        pygame.draw.rect(screen, color, (cx + radius // 2 - 8, cy - 1, 10, 4))
    elif visual == "filet":
        for i in range(3):
            pygame.draw.line(screen, color, (cx - radius, cy - 4 + i * 5), (cx + radius, cy - 4 + i * 5), 1)
            pygame.draw.line(screen, color, (cx - radius + 4 + i * 8, cy - 8), (cx - radius + 4 + i * 8, cy + 10), 1)
    elif visual == "lunettes_eclipse":
        pygame.draw.circle(screen, color, (cx - 8, cy), 7, 2)
        pygame.draw.circle(screen, color, (cx + 8, cy), 7, 2)
        pygame.draw.line(screen, color, (cx - 1, cy), (cx + 1, cy), 2)
        pygame.draw.circle(screen, (20, 20, 25), (cx - 8, cy), 4)
        pygame.draw.circle(screen, (20, 20, 25), (cx + 8, cy), 4)
    elif visual == "casque_vr":
        pygame.draw.rect(screen, color, (cx - radius + 2, cy - 10, radius * 2 - 4, 16), border_radius=4)
        pygame.draw.rect(screen, (30, 30, 40), (cx - radius + 6, cy - 6, radius * 2 - 12, 8), border_radius=2)
    elif visual == "badge":
        pygame.draw.circle(screen, color, (cx + radius - 4, cy + 4), 8)
        pygame.draw.circle(screen, WHITE, (cx + radius - 4, cy + 4), 8, 1)
        pygame.draw.circle(screen, (255, 215, 0), (cx + radius - 4, cy + 4), 3)
    elif visual == "olive":
        pygame.draw.ellipse(screen, color, (cx + radius // 2, cy, 12, 7))
        pygame.draw.line(screen, (80, 140, 60), (cx + radius // 2 + 6, cy), (cx + radius // 2 + 6, cy - 10), 2)
        pygame.draw.ellipse(screen, (100, 180, 70), (cx + radius // 2 + 2, cy - 14, 10, 6))
    elif visual == "masque":
        pygame.draw.ellipse(screen, color, (cx - radius + 4, cy - 8, radius * 2 - 8, 16))
        pygame.draw.circle(screen, (200, 200, 210), (cx - 6, cy), 3)
        pygame.draw.circle(screen, (200, 200, 210), (cx + 6, cy), 3)
    elif visual == "lunettes_soleil":
        pygame.draw.circle(screen, color, (cx - 8, cy), 7)
        pygame.draw.circle(screen, color, (cx + 8, cy), 7)
        pygame.draw.line(screen, color, (cx - 1, cy), (cx + 1, cy), 2)
        pygame.draw.circle(screen, (30, 20, 10), (cx - 8, cy), 4)
        pygame.draw.circle(screen, (30, 20, 10), (cx + 8, cy), 4)
    elif visual == "gourde":
        pygame.draw.rect(screen, color, (cx + radius // 2, cy - 8, 10, 16), border_radius=3)
        pygame.draw.rect(screen, (80, 80, 90), (cx + radius // 2 + 3, cy - 12, 4, 5))
    elif visual == "chapeau_paille":
        pygame.draw.ellipse(screen, color, (cx - radius, cy - radius // 2, radius * 2, 8))
        pygame.draw.ellipse(screen, color, (cx - radius // 2, cy - radius, radius, 14))
    elif visual == "parasol":
        pygame.draw.line(screen, (120, 80, 40), (cx, cy + 4), (cx, cy - radius), 2)
        pygame.draw.polygon(screen, color, [
            (cx - radius, cy - radius // 3),
            (cx, cy - radius - 2),
            (cx + radius, cy - radius // 3),
        ])

def _star_points(cx, cy, outer_r, inner_r=None, rotation=0.0):
    if inner_r is None:
        inner_r = outer_r * 0.4
    pts = []
    for i in range(5):
        a = rotation + (i * 2 * math.pi / 5) - math.pi / 2
        pts.append((cx + int(outer_r * math.cos(a)), cy + int(outer_r * math.sin(a))))
        a += math.pi / 5
        pts.append((cx + int(inner_r * math.cos(a)), cy + int(inner_r * math.sin(a))))
    return pts

def _triangle_points(cx, cy, radius, rotation=0.0):
    pts = []
    for i in range(3):
        a = rotation - math.pi / 2 + i * 2 * math.pi / 3
        pts.append((cx + int(radius * math.cos(a)), cy + int(radius * math.sin(a))))
    return pts

def draw_shape_skin(screen, skin_id, cx, cy, base_radius, color, t=None, selected=False, animated=True):
    """Dessine un skin géométrique (animé ou fixe)."""
    if animated:
        if t is None:
            t = pygame.time.get_ticks() / 1000.0
    else:
        t = 0.0
    if selected:
        pygame.draw.circle(screen, (255, 230, 80), (cx, cy), base_radius + 14, 3)

    if skin_id == "skin_cercle":
        r = int(base_radius * (1.0 + (0.12 * math.sin(t * 5) if animated else 0)))
        pygame.draw.circle(screen, color, (cx, cy), r)
        pygame.draw.circle(screen, WHITE, (cx, cy), max(2, r - 8), 2)
        if animated:
            ang = t * 4
            px = cx + int((r - 4) * math.cos(ang))
            py = cy + int((r - 4) * math.sin(ang))
            pygame.draw.circle(screen, WHITE, (px, py), 4)
        else:
            pygame.draw.circle(screen, WHITE, (cx + r - 6, cy), 4)
    elif skin_id == "skin_etoile":
        rot = t * 2.2 if animated else 0.0
        pts = _star_points(cx, cy, base_radius + 4, base_radius * 0.42, rot)
        pygame.draw.polygon(screen, color, pts)
        pygame.draw.polygon(screen, WHITE, pts, 2)
    elif skin_id == "skin_carre":
        bounce = int(6 * abs(math.sin(t * 4))) if animated else 0
        angle = 0.25 * math.sin(t * 3) if animated else 0.0
        half = base_radius * 0.85
        corners = [(-half, -half), (half, -half), (half, half), (-half, half)]
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        pts = []
        for x, y in corners:
            rx = x * cos_a - y * sin_a
            ry = x * sin_a + y * cos_a
            pts.append((cx + int(rx), cy + int(ry) - bounce))
        pygame.draw.polygon(screen, color, pts)
        pygame.draw.polygon(screen, WHITE, pts, 2)
    elif skin_id == "skin_triangle":
        rot = 0.35 * math.sin(t * 3.5) if animated else 0.0
        pts = _triangle_points(cx, cy, base_radius + 2, rot)
        pygame.draw.polygon(screen, color, pts)
        pygame.draw.polygon(screen, WHITE, pts, 2)
    elif skin_id == "skin_ovale":
        pulse = 0.22 * math.sin(t * 4.5) if animated else 0.0
        rx = int(base_radius * (1.15 + pulse))
        ry = int(base_radius * (0.75 - pulse * 0.6))
        rect = pygame.Rect(cx - rx, cy - ry, rx * 2, ry * 2)
        pygame.draw.ellipse(screen, color, rect)
        pygame.draw.ellipse(screen, WHITE, rect, 2)
    elif skin_id.startswith("skin_") and skin_id not in (
        "skin_cercle", "skin_etoile", "skin_carre", "skin_triangle", "skin_ovale"
    ):
        visual = (SHAPE_SKIN_BY_ID.get(skin_id) or {}).get("visual") or skin_id
        if visual == "soleil" or skin_id == "skin_soleil":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            pygame.draw.circle(screen, (255, 230, 120), (cx, cy), max(4, base_radius - 8))
            rot = t * 1.8 if animated else 0.0
            for i in range(8):
                a = rot + i * (math.pi / 4)
                x1 = cx + int(math.cos(a) * (base_radius + 2))
                y1 = cy + int(math.sin(a) * (base_radius + 2))
                x2 = cx + int(math.cos(a) * (base_radius + 12))
                y2 = cy + int(math.sin(a) * (base_radius + 12))
                pygame.draw.line(screen, color, (x1, y1), (x2, y2), 3)
            pygame.draw.circle(screen, WHITE, (cx, cy), base_radius, 2)
        elif visual == "feuille" or skin_id == "skin_feuille":
            rot = 0.25 * math.sin(t * 2.5) if animated else 0.0
            pts = []
            for ang, rad in (
                (-math.pi / 2, 1.0),
                (-math.pi / 2 + 0.7, 0.55),
                (math.pi / 2, 0.35),
                (-math.pi / 2 - 0.7, 0.55),
            ):
                a = ang + rot
                pts.append((cx + int(math.cos(a) * base_radius * rad), cy + int(math.sin(a) * base_radius * rad)))
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, WHITE, pts, 2)
            pygame.draw.line(screen, (120, 70, 30), (cx, cy - base_radius + 4), (cx, cy + base_radius // 3), 2)
        elif visual in ("flocon", "flocon_noir") or skin_id in ("skin_flocon", "skin_flocon_noir"):
            pygame.draw.circle(screen, color, (cx, cy), max(4, base_radius // 3))
            rot = t * 1.2 if animated else 0.0
            for i in range(6):
                a = rot + i * (math.pi / 3)
                x2 = cx + int(math.cos(a) * base_radius)
                y2 = cy + int(math.sin(a) * base_radius)
                pygame.draw.line(screen, color, (cx, cy), (x2, y2), 3)
                bx = cx + int(math.cos(a) * base_radius * 0.55)
                by = cy + int(math.sin(a) * base_radius * 0.55)
                pygame.draw.line(screen, color, (bx, by), (bx + int(math.cos(a + 0.8) * 6), by + int(math.sin(a + 0.8) * 6)), 2)
                pygame.draw.line(screen, color, (bx, by), (bx + int(math.cos(a - 0.8) * 6), by + int(math.sin(a - 0.8) * 6)), 2)
        elif visual == "fleur" or skin_id == "skin_fleur":
            rot = t * 1.5 if animated else 0.0
            for i in range(5):
                a = rot + i * (2 * math.pi / 5)
                px = cx + int(math.cos(a) * (base_radius - 4))
                py = cy + int(math.sin(a) * (base_radius - 4))
                pygame.draw.circle(screen, color, (px, py), max(6, base_radius // 3))
            pygame.draw.circle(screen, (255, 220, 60), (cx, cy), max(5, base_radius // 4))
        elif visual == "medaille":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            pygame.draw.circle(screen, (255, 230, 120), (cx, cy), max(6, base_radius - 8))
            pygame.draw.circle(screen, WHITE, (cx, cy), base_radius, 2)
            pygame.draw.polygon(screen, (220, 40, 40), [(cx - 6, cy - base_radius - 2), (cx, cy - base_radius + 10), (cx + 6, cy - base_radius - 2)])
        elif visual == "cavalier":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            pygame.draw.rect(screen, (220, 220, 230), (cx - 6, cy - 10, 12, 18), border_radius=3)
            pygame.draw.polygon(screen, (220, 220, 230), [(cx - 2, cy - 10), (cx + 10, cy - 16), (cx + 4, cy - 4)])
            pygame.draw.circle(screen, BLACK, (cx + 6, cy - 12), 2)
        elif visual == "eclair":
            pts = [
                (cx - 4, cy - base_radius), (cx + 6, cy - 4), (cx - 2, cy - 4),
                (cx + 4, cy + base_radius), (cx - 6, cy + 2), (cx + 2, cy + 2),
            ]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, WHITE, pts, 2)
        elif visual == "bouclier":
            pts = [(cx, cy - base_radius), (cx + base_radius - 2, cy - 4), (cx, cy + base_radius), (cx - base_radius + 2, cy - 4)]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, WHITE, pts, 2)
            pygame.draw.circle(screen, (200, 200, 210), (cx, cy), max(4, base_radius // 4))
        elif visual == "aurore":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            for i in range(5):
                a = (t if animated else 0) + i * 0.8
                pygame.draw.arc(screen, (120, 255, 200), (cx - base_radius + i * 2, cy - base_radius + i, (base_radius - i) * 2, (base_radius - i) * 2), a, a + 1.2, 2)
        elif visual == "anneaux":
            pygame.draw.circle(screen, color, (cx, cy), base_radius, 3)
            pygame.draw.circle(screen, (220, 60, 60), (cx - 8, cy), max(8, base_radius // 2), 2)
            pygame.draw.circle(screen, (40, 40, 40), (cx, cy), max(8, base_radius // 2), 2)
            pygame.draw.circle(screen, (40, 140, 220), (cx + 8, cy), max(8, base_radius // 2), 2)
        elif visual == "vague":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            for i in range(3):
                y = cy - 6 + i * 8
                pts = [(cx - base_radius + 4 + j * 8, y + int(4 * math.sin(j + (t if animated else 0)))) for j in range(7)]
                if len(pts) > 1:
                    pygame.draw.lines(screen, WHITE, False, pts, 2)
        elif visual == "eclipse":
            pygame.draw.circle(screen, (255, 200, 80), (cx, cy), base_radius)
            pygame.draw.circle(screen, color, (cx + 4, cy), max(8, base_radius - 4))
        elif visual == "pixel":
            s = max(6, base_radius // 2)
            for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)):
                pygame.draw.rect(screen, color if (dx + dy) % 2 == 0 else (255, 255, 255), (cx + dx * s - s // 2, cy + dy * s - s // 2, s - 1, s - 1))
        elif visual == "globe":
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            pygame.draw.ellipse(screen, WHITE, (cx - 4, cy - base_radius, 8, base_radius * 2), 1)
            pygame.draw.ellipse(screen, WHITE, (cx - base_radius, cy - 4, base_radius * 2, 8), 1)
            pygame.draw.circle(screen, WHITE, (cx, cy), base_radius, 2)
        elif visual == "colombe":
            pygame.draw.ellipse(screen, color, (cx - base_radius + 2, cy - 6, base_radius * 2 - 4, 14))
            pygame.draw.polygon(screen, color, [(cx + base_radius - 4, cy), (cx + base_radius + 8, cy - 4), (cx + base_radius - 2, cy + 4)])
            pygame.draw.circle(screen, BLACK, (cx + base_radius - 8, cy - 2), 2)
        elif visual == "cactus":
            pygame.draw.rect(screen, color, (cx - 6, cy - base_radius + 4, 12, base_radius * 2 - 6), border_radius=6)
            pygame.draw.rect(screen, color, (cx - 16, cy - 4, 10, 8), border_radius=4)
            pygame.draw.rect(screen, color, (cx + 6, cy + 2, 10, 8), border_radius=4)
        elif visual == "thermo":
            pygame.draw.rect(screen, color, (cx - 4, cy - base_radius, 8, base_radius + 8), border_radius=3)
            pygame.draw.circle(screen, color, (cx, cy + base_radius // 2), 10)
            pygame.draw.rect(screen, WHITE, (cx - 2, cy - base_radius + 4, 4, base_radius - 2))
        elif visual == "palmier":
            pygame.draw.rect(screen, (140, 90, 40), (cx - 3, cy - 4, 6, base_radius + 4), border_radius=2)
            for i in range(5):
                a = -math.pi / 2 + (i - 2) * 0.45
                pygame.draw.line(screen, color, (cx, cy - 6), (cx + int(math.cos(a) * base_radius), cy - 6 + int(math.sin(a) * 10)), 3)
        elif visual == "mirage":
            pygame.draw.ellipse(screen, color, (cx - base_radius, cy, base_radius * 2, 10))
            pygame.draw.circle(screen, (255, 230, 140), (cx, cy - 8), max(6, base_radius // 2), 2)
        elif visual == "etoile":
            pts = _star_points(cx, cy, base_radius + 4, base_radius * 0.42, t * 1.5 if animated else 0.0)
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, WHITE, pts, 2)
        else:
            pygame.draw.circle(screen, color, (cx, cy), base_radius)
            pygame.draw.circle(screen, WHITE, (cx, cy), base_radius, 2)
    else:
        pygame.draw.circle(screen, color, (cx, cy), base_radius)
