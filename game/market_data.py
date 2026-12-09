"""Persistance du marché joueur, paiements et logique de vente."""

import json
import os
import pygame
import random

from game.constants import SHOP_CAPACITE_ITEMS
from game.catalog import ACCESSORY_BY_ID, SHAPE_SKIN_BY_ID, resolve_shape_skin
from game.entities import strip_capacites_from_inventaire

CAPACITE_DISPLAY_NAMES = {
    "bon marché": "Bon marché",
    "gadget": "Gadget",
    "piquant": "Piquant",
    "pacgum": "Orbe+",
    "indigestion": "Indigestion",
    "bonne vue": "Bonne vue",
    "gel": "Gel",
    "lunette": "Lunettes",
    "invincibilité": "Invincibilité",
    "bonbe": "Bombe",
}

def capacite_display_name(item_type):
    return CAPACITE_DISPLAY_NAMES.get(item_type, str(item_type).capitalize())

def build_vente_entries(inventaire_items=None, capacite_items=None):
    """Liste des lignes vendables : objets d'inventaire + capacités (1 niveau à la fois)."""
    if inventaire_items is None:
        inventaire_items = {}
    if capacite_items is None:
        capacite_items = []
    strip_capacites_from_inventaire(inventaire_items)
    entries = []

    for slot_name, item_data in inventaire_items.items():
        item_type = item_data.get("type", "")
        if not item_type or item_type in SHOP_CAPACITE_ITEMS:
            continue
        entries.append({
            "key": f"inv:{slot_name}",
            "kind": "inventaire",
            "slot": slot_name,
            "type": item_type,
            "name": item_data.get("name", item_type),
            "level": None,
        })

    for item_type in sorted(SHOP_CAPACITE_ITEMS):
        level = capacite_items.count(item_type)
        if level <= 0:
            continue
        base_name = capacite_display_name(item_type)
        entries.append({
            "key": f"cap:{item_type}",
            "kind": "capacite",
            "slot": None,
            "type": item_type,
            "name": f"{base_name} (niv. {level})",
            "level": level,
        })
    return entries

def sell_one_capacite_level(capacite_items, inventaire_items, item_type):
    """Retire 1 niveau d'une capacité. Retourne True si vendu."""
    if item_type not in (capacite_items or []):
        return False
    capacite_items.remove(item_type)
    strip_capacites_from_inventaire(inventaire_items)
    return True

def get_vente_sell_prices(capacite_items=None, bon_marche_ameliore=False):
    """Prix de vente fixes (50% du prix d'achat). Bon marché n'affecte que les achats."""
    base_sell_prices = {
        'longue vue': (500, 0), 'double longue vue': (2000, 0), 'puenteur': (1000, 0),
        'bon goût': (1500, 0), "pas d'indigestion": (2500, 0), 'glace': (1500, 50),
        'skin bleu': (5000, 500), 'skin orange': (5000, 500), 'skin rose': (5000, 500),
        'skin rouge': (5000, 500), 'bon marché': (2500, 0), 'lave': (2500, 0),
        'feu': (2500, 0), 'explosion': (5000, 0), 'tir': (500, 0), 'vision x': (5000, 0),
        'mort': (7500, 0), 'bombe téléguidée': (10000, 0), 'piège': (2500, 0),
        'tp': (1500, 0), 'portail': (2000, 0), 'mur': (1250, 0), 'pièce mythique': (5000, 25),
        'grosse armure': (250, 0), 'armure de fer': (250, 0), 'flamme': (1000, 0),
        'givre': (1500, 0), 'infra rouge': (2000, 0), 'bric': (2500, 0),
        'coffre fort': (5000, 0), 'coffre au trésor': (7500, 0), 'gadget': (5000, 500),
        'double gadget': (4000, 0), 'pacgum': (2000, 0), 'indigestion': (1750, 0),
        'gel': (2500, 0), 'lunette': (5000, 5000), 'invincibilité': (2500, 0),
        'piquant': (2500, 0), 'bonne vue': (2500, 0), 'bonbe': (2500, 0),
    }
    return dict(base_sell_prices)

MARKETPLACE_FILE = "pacman_marketplace.json"

MARKET_PAYMENTS_FILE = "pacman_market_payments.json"

def load_marketplace():
    if os.path.exists(MARKETPLACE_FILE):
        try:
            with open(MARKETPLACE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []
    return []

def save_marketplace(listings):
    try:
        with open(MARKETPLACE_FILE, "w", encoding="utf-8") as f:
            json.dump(listings, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Erreur marketplace: {e}")
        return False

def load_market_payments():
    if os.path.exists(MARKET_PAYMENTS_FILE):
        try:
            with open(MARKET_PAYMENTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []
    return []

def save_market_payments(payments):
    try:
        with open(MARKET_PAYMENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(payments, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Erreur paiements marché: {e}")

def marketplace_new_id():
    return f"{pygame.time.get_ticks()}_{random.randint(1000, 9999)}"

def enqueue_market_payment(seller_index, seller_name, pacoins, crowns, gems, listing_id=None):
    """Enregistre un paiement vendeur (évite la perte si une autre instance écrase le solde)."""
    payments = load_market_payments()
    payments.append({
        "id": marketplace_new_id(),
        "listing_id": listing_id,
        "seller_index": seller_index,
        "seller_name": seller_name or "",
        "pacoins": int(pacoins or 0),
        "crowns": int(crowns or 0),
        "gems": int(gems or 0),
    })
    save_market_payments(payments)
    return True

def collect_market_payments(account_index, player_name, jeton_poche, crown_poche, gemme_poche):
    """
    Récupère les paiements en attente pour ce compte.
    Retourne (jeton, crown, gemme, (delta_p, delta_c, delta_g)).
    """
    payments = load_market_payments()
    if not payments:
        return jeton_poche, crown_poche, gemme_poche, (0, 0, 0)
    name = (player_name or "").strip().lower()
    remaining = []
    add_p = add_c = add_g = 0
    for pay in payments:
        idx = pay.get("seller_index")
        match_idx = account_index is not None and idx == account_index
        pay_name = str(pay.get("seller_name") or "").strip().lower()
        match_name = bool(name) and bool(pay_name) and pay_name == name
        # Index prioritaire ; le nom récupère aussi les paiements orphelins / index obsolète
        if match_idx or match_name:
            add_p += int(pay.get("pacoins", 0) or 0)
            add_c += int(pay.get("crowns", 0) or 0)
            add_g += int(pay.get("gems", 0) or 0)
        else:
            remaining.append(pay)
    if add_p or add_c or add_g:
        save_market_payments(remaining)
        return (
            int(jeton_poche or 0) + add_p,
            int(crown_poche or 0) + add_c,
            int(gemme_poche or 0) + add_g,
            (add_p, add_c, add_g),
        )
    return jeton_poche, crown_poche, gemme_poche, (0, 0, 0)

def market_skin_display_name(skin_id):
    base_id, animated = resolve_shape_skin(skin_id)
    if not base_id:
        return str(skin_id)
    skin = SHAPE_SKIN_BY_ID.get(base_id)
    if skin:
        return f"{skin['name']}{' (anim)' if animated else ''} [Skin]"
    return str(skin_id)

def market_accessory_display_name(acc_id):
    acc = ACCESSORY_BY_ID.get(acc_id)
    if not acc:
        return str(acc_id)
    return f"{acc['name']} [Accessoire]"

def build_market_left_entries(inventaire_items, owned_skins, owned_accessories, search_q=""):
    """Liste skins + accessoires pour le panneau gauche Vente."""
    entries = []
    q = (search_q or "").strip().lower()

    for skin_id in list(owned_skins or []):
        label = market_skin_display_name(skin_id)
        if q and q not in label.lower() and q not in str(skin_id).lower():
            continue
        entries.append({
            "key": f"skin:{skin_id}",
            "kind": "skin",
            "label": label,
            "skin_id": skin_id,
        })

    for acc_id in list(owned_accessories or []):
        label = market_accessory_display_name(acc_id)
        if q and q not in label.lower() and q not in str(acc_id).lower():
            continue
        entries.append({
            "key": f"acc:{acc_id}",
            "kind": "accessory",
            "label": label,
            "acc_id": acc_id,
        })

    return entries

def market_selection_is_valid(selected_key, inventaire_items, owned_skins, owned_accessories):
    if not selected_key:
        return False
    if selected_key.startswith("skin:"):
        return selected_key[5:] in (owned_skins or [])
    if selected_key.startswith("acc:"):
        return selected_key[4:] in (owned_accessories or [])
    return False
