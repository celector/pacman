"""Déblocage et réconciliation des fonds et avatars créateur."""

import json
import math
import os
import pygame
import random

from game.constants import WHITE, WINDOW_HEIGHT, WINDOW_WIDTH
from game.assets import (
    AVATAR_DIR,
    FONT_DIR,
    UNLOCKABLE_AVATAR_BASENAMES,
    UNLOCKABLE_AVATAR_HINTS,
    UNLOCKABLE_AVATAR_ORDER,
    UNLOCKABLE_FONT_BASENAMES,
    UNLOCKABLE_FONT_HINTS,
    UNLOCKABLE_FONT_ORDER,
    _avatar_file_basename,
    _font_file_basename,
    _profile_badge_cache,
    _scan_avatar_image_files,
    get_available_font_images,
    get_game_font,
    is_unlockable_avatar,
    is_unlockable_font,
)
from game.creative_data import (
    CREATIVE_LEVEL_FILE,
    CREATIVE_PUBLISHED_FILE,
    _creative_account_key,
    _read_creative_file,
    _read_creative_published_file,
    _write_creative_published_file,
    count_creator_subscribers,
    list_published_creative_maps,
)
from game.market_data import load_market_payments, load_marketplace, save_market_payments, save_marketplace

_creator_unlock_stats_cache = {}

def _file_stat_sig(path):
    try:
        st = os.stat(path)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None

def _get_creator_unlock_stats(account_index=None):
    """Retourne (subs, max_likes, total_likes) avec cache basé sur la date des JSON."""
    sig = (
        account_index,
        _file_stat_sig(CREATIVE_LEVEL_FILE),
        _file_stat_sig(CREATIVE_PUBLISHED_FILE),
    )
    cached = _creator_unlock_stats_cache.get(account_index)
    if cached is not None and cached[0] == sig:
        return cached[1]
    subs = count_creator_subscribers(account_index)
    max_likes, total_likes = get_creator_published_like_stats(account_index)
    result = (subs, max_likes, total_likes)
    _creator_unlock_stats_cache[account_index] = (sig, result)
    return result

def get_creator_published_like_stats(account_index=None):
    """Retourne (max likes sur 1 map, total likes sur toutes les maps publiées)."""
    author_key = _creative_account_key(account_index)
    if not author_key:
        return 0, 0
    max_likes = 0
    total_likes = 0
    for entry in list_published_creative_maps():
        if entry.get("author_account") != author_key:
            continue
        n = int(entry.get("like_count") or 0)
        total_likes += n
        if n > max_likes:
            max_likes = n
    return max_likes, total_likes

def font_unlock_requirement_met(font_path, account_index=None):
    """Vérifie la condition communautaire pour une font déblocable."""
    base = _font_file_basename(font_path)
    if base not in UNLOCKABLE_FONT_ORDER:
        return True
    subs, max_likes, total_likes = _get_creator_unlock_stats(account_index)
    if base == "font_08_espace_etoiles.png":
        return subs >= 20
    if base == "font_09_energie_power.png":
        return max_likes >= 50
    if base == "font_12_cosmos_violet.png":
        return subs >= 30 and total_likes >= 60
    if base == "font_18_lave.png":
        return total_likes >= 200
    if base == "font_22_eclair.png":
        return subs >= 100 and total_likes >= 1000
    return False

def get_unlockable_font_hint(font_path):
    """Texte affiché au survol d'une font verrouillée."""
    return UNLOCKABLE_FONT_HINTS.get(_font_file_basename(font_path), "Font verrouillée")

def is_font_unlocked(font_path, owned_fonts=None, account_index=None, all_unlocked=False):
    """Fonts libres = toujours OK ; déblocables = condition remplie ou déblocage manuel."""
    if not is_unlockable_font(font_path):
        return True
    if all_unlocked:
        return True
    base = _font_file_basename(font_path)
    if owned_fonts and any(_font_file_basename(x) == base for x in owned_fonts):
        return True
    return font_unlock_requirement_met(font_path, account_index)

def sync_owned_fonts_for_account(account, account_index):
    """Aligne owned_fonts sur les conditions actuelles ou all_fonts_unlocked. True si changement."""
    if not isinstance(account, dict):
        return False
    owned = account.get("owned_fonts")
    if not isinstance(owned, list):
        owned = []
    all_unlocked = bool(account.get("all_fonts_unlocked"))
    new_owned = []
    for basename in UNLOCKABLE_FONT_BASENAMES:
        if not all_unlocked and not font_unlock_requirement_met(basename, account_index):
            continue
        existing = next((x for x in owned if _font_file_basename(x) == basename), None)
        new_owned.append(existing if existing is not None else os.path.join(FONT_DIR, basename))
    old_bases = {_font_file_basename(x) for x in owned}
    new_bases = {_font_file_basename(x) for x in new_owned}
    if old_bases != new_bases:
        account["owned_fonts"] = new_owned
        return True
    account["owned_fonts"] = new_owned
    return False

def list_free_font_files():
    """Fonts non déblocables (toujours disponibles)."""
    return [f for f in get_available_font_images() if not is_unlockable_font(f)]

def _draw_unlock_hint_tooltip(screen, text, anchor_rect):
    """Tooltip simple près d'une case (font/avatar verrouillée)."""
    if not text:
        return
    font_tip = get_game_font(22)
    # Couper en 2 lignes si trop long
    words = str(text).split()
    lines = []
    current = ""
    for word in words:
        trial = (current + " " + word).strip()
        if font_tip.size(trial)[0] <= max(220, WINDOW_WIDTH - 40) or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    surfs = [font_tip.render(line, True, WHITE) for line in lines]
    pad = 10
    box_w = max(s.get_width() for s in surfs) + pad * 2
    box_h = sum(s.get_height() for s in surfs) + (len(surfs) - 1) * 3 + pad * 2
    tx = anchor_rect.centerx - box_w // 2
    ty = anchor_rect.bottom + 8
    if ty + box_h > WINDOW_HEIGHT - 8:
        ty = anchor_rect.top - box_h - 8
    tx = max(8, min(tx, WINDOW_WIDTH - box_w - 8))
    ty = max(8, min(ty, WINDOW_HEIGHT - box_h - 8))
    box = pygame.Rect(tx, ty, box_w, box_h)
    pygame.draw.rect(screen, (25, 25, 35), box, border_radius=8)
    pygame.draw.rect(screen, (255, 215, 60), box, 2, border_radius=8)
    y = box.y + pad
    for surf in surfs:
        screen.blit(surf, surf.get_rect(midtop=(box.centerx, y)))
        y += surf.get_height() + 3

def avatar_unlock_requirement_met(avatar_path, account_index=None):
    """Vérifie la condition communautaire pour un avatar déblocable."""
    base = _avatar_file_basename(avatar_path)
    if base not in UNLOCKABLE_AVATAR_ORDER:
        return True
    subs, max_likes, total_likes = _get_creator_unlock_stats(account_index)
    if base == "avatar_15_etoile.png":
        return subs >= 20
    if base == "avatar_26_etoile_or.png":
        return max_likes >= 50
    if base == "avatar_28_bouclier_vert.png":
        return subs >= 30 and total_likes >= 60
    if base == "avatar_56_coeur_rouge.png":
        return subs >= 40
    if base == "avatar_57_lune_argent.png":
        return max_likes >= 80
    if base == "avatar_58_triangle_rouge.png":
        return subs >= 50 and total_likes >= 100
    if base == "avatar_60_spirale_turbo.png":
        return subs >= 100 and total_likes >= 500
    return False

def get_unlockable_avatar_hint(avatar_path):
    """Texte affiché au survol d'un avatar verrouillé."""
    return UNLOCKABLE_AVATAR_HINTS.get(_avatar_file_basename(avatar_path), "Avatar verrouillé")

def is_avatar_unlocked(avatar_path, owned_avatars=None, account_index=None, all_unlocked=False):
    """Avatars libres = toujours OK ; déblocables = condition remplie ou déblocage manuel."""
    if not is_unlockable_avatar(avatar_path):
        return True
    if all_unlocked:
        return True
    base = _avatar_file_basename(avatar_path)
    if owned_avatars and any(_avatar_file_basename(x) == base for x in owned_avatars):
        return True
    return avatar_unlock_requirement_met(avatar_path, account_index)

def sync_owned_avatars_for_account(account, account_index):
    """Aligne owned_avatars sur les conditions actuelles ou all_avatars_unlocked. True si changement."""
    if not isinstance(account, dict):
        return False
    owned = account.get("owned_avatars")
    if not isinstance(owned, list):
        owned = []
    all_unlocked = bool(account.get("all_avatars_unlocked"))
    new_owned = []
    for basename in UNLOCKABLE_AVATAR_BASENAMES:
        if not all_unlocked and not avatar_unlock_requirement_met(basename, account_index):
            continue
        existing = next((x for x in owned if _avatar_file_basename(x) == basename), None)
        new_owned.append(existing if existing is not None else os.path.join(AVATAR_DIR, basename))
    old_bases = {_avatar_file_basename(x) for x in owned}
    new_bases = {_avatar_file_basename(x) for x in new_owned}
    if old_bases != new_bases:
        account["owned_avatars"] = new_owned
        return True
    account["owned_avatars"] = new_owned
    return False

def list_free_avatar_files():
    """Avatars non déblocables (toujours disponibles)."""
    return [p for p in _scan_avatar_image_files() if not is_unlockable_avatar(p)]

def reconcile_locked_equipped_cosmetics(accounts):
    """Si une font/avatar équipée n'est plus débloquée, remplace par une libre au hasard."""
    if not isinstance(accounts, list):
        return False
    changed = False
    free_fonts = list_free_font_files()
    free_avatars = list_free_avatar_files()
    for idx, account in enumerate(accounts):
        if not isinstance(account, dict):
            continue
        if sync_owned_fonts_for_account(account, idx):
            changed = True
        if sync_owned_avatars_for_account(account, idx):
            changed = True
        sel_font = account.get("selected_font")
        if sel_font and is_unlockable_font(sel_font) and not is_font_unlocked(
            sel_font, account.get("owned_fonts"), idx, all_unlocked=bool(account.get("all_fonts_unlocked"))
        ):
            if free_fonts:
                account["selected_font"] = random.choice(free_fonts)
                changed = True
        sel_avatar = account.get("selected_avatar")
        avatar_base = os.path.basename(str(sel_avatar or "")).lower()
        removed_avatar = avatar_base in ("avatar_muncher.png", "preview.webp", "char_pr.png")
        if sel_avatar and (
            removed_avatar
            or (
                is_unlockable_avatar(sel_avatar)
                and not is_avatar_unlocked(
                    sel_avatar, account.get("owned_avatars"), idx, all_unlocked=bool(account.get("all_avatars_unlocked"))
                )
            )
        ):
            if free_avatars:
                account["selected_avatar"] = random.choice(free_avatars)
                changed = True
            elif removed_avatar:
                account["selected_avatar"] = None
                changed = True
    if changed:
        _profile_badge_cache.clear()
    return changed

def _shift_account_ref(value, deleted_index):
    """Recale une clé de compte numérique après suppression d'un index."""
    if value is None or value == "":
        return None
    try:
        idx = int(value)
    except (TypeError, ValueError):
        text = str(value).strip()
        return text or None
    if idx == deleted_index:
        return None
    if idx > deleted_index:
        idx -= 1
    return str(idx)

def cleanup_account_social_data_after_delete(deleted_index):
    """Retire le compte supprimé des abonnements/likes et décale les index créatifs."""
    if deleted_index is None or deleted_index < 0:
        return
    deleted_key = str(deleted_index)

    # Fichier créatif (maps perso + follows/likes du compte)
    data = _read_creative_file()
    new_data = {}
    for key, entry in list(data.items()):
        if key == deleted_key:
            continue
        new_key = key
        if key != "default":
            shifted = _shift_account_ref(key, deleted_index)
            if shifted is None:
                continue
            new_key = shifted
        if isinstance(entry, dict):
            entry = dict(entry)
            follows = entry.get("community_follows")
            if isinstance(follows, list):
                entry["community_follows"] = [
                    s for s in (_shift_account_ref(x, deleted_index) for x in follows) if s
                ]
            likes = entry.get("community_likes")
            if isinstance(likes, list):
                entry["community_likes"] = [
                    s for s in (_shift_account_ref(x, deleted_index) for x in likes) if s
                ]
        new_data[new_key] = entry
    try:
        with open(CREATIVE_LEVEL_FILE, "w", encoding="utf-8") as f:
            json.dump(new_data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

    # Catalogue publié : retirer likes du compte + maps du compte + décaler author_account
    pub = _read_creative_published_file()
    maps = pub.get("maps") if isinstance(pub, dict) else None
    if isinstance(maps, list):
        kept = []
        for raw in maps:
            if not isinstance(raw, dict):
                continue
            author = _shift_account_ref(raw.get("author_account"), deleted_index)
            if author is None:
                continue  # map du compte supprimé
            raw = dict(raw)
            raw["author_account"] = author
            likes = raw.get("likes")
            if isinstance(likes, list):
                raw["likes"] = [
                    s for s in (_shift_account_ref(x, deleted_index) for x in likes) if s
                ]
            kept.append(raw)
        pub["maps"] = kept
        try:
            _write_creative_published_file(pub)
        except OSError:
            pass

    # Annonces et paiements : le vendeur suit le nouvel index du compte
    listings = load_marketplace()
    kept_listings = []
    listings_changed = False
    for listing in listings:
        if not isinstance(listing, dict):
            continue
        seller = _shift_account_ref(listing.get("seller_index"), deleted_index)
        if seller is None:
            listings_changed = True
            continue
        if seller != str(listing.get("seller_index")):
            listing = dict(listing)
            try:
                listing["seller_index"] = int(seller)
            except ValueError:
                listings_changed = True
                continue
            listings_changed = True
        kept_listings.append(listing)
    if listings_changed:
        save_marketplace(kept_listings)
    payments = load_market_payments()
    kept_payments = []
    payments_changed = False
    for pay in payments:
        if not isinstance(pay, dict):
            continue
        seller = _shift_account_ref(pay.get("seller_index"), deleted_index)
        if seller is None:
            payments_changed = True
            continue
        if seller != str(pay.get("seller_index")):
            pay = dict(pay)
            try:
                pay["seller_index"] = int(seller)
            except ValueError:
                payments_changed = True
                continue
            payments_changed = True
        kept_payments.append(pay)
    if payments_changed:
        save_market_payments(kept_payments)

def apply_cosmetic_unlock_reconciliation(accounts):
    """Recalcule déblocages et rééquipe si besoin. True si comptes modifiés."""
    return reconcile_locked_equipped_cosmetics(accounts)

_padlock_surface_cache = {}

_tile_dim_cache = {}

def _get_tile_dim_surface(width, height, alpha):
    key = (width, height, alpha)
    surf = _tile_dim_cache.get(key)
    if surf is None:
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill((0, 0, 0, alpha))
        _tile_dim_cache[key] = surf
    return surf

def _draw_font_padlock(screen, rect):
    """Cadenas doré brillant, lisible au centre d'un avatar verrouillé (mis en cache)."""
    size = max(36, min(rect.width, rect.height) * 3 // 4)
    surf = _padlock_surface_cache.get(size)
    if surf is None:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = size // 2
        cy = size // 2 + 1
        badge_r = size // 2 - 1
        pygame.draw.circle(surf, (12, 8, 20, 150), (cx + 1, cy + 2), badge_r)
        pygame.draw.circle(surf, (8, 6, 16, 210), (cx, cy), badge_r)
        pygame.draw.circle(surf, (255, 214, 90, 235), (cx, cy), badge_r, max(2, size // 16))

        body_w = int(size * 0.46)
        body_h = int(size * 0.34)
        body = pygame.Rect(cx - body_w // 2, cy - body_h // 10, body_w, body_h)

        sh_r = max(5, int(body_w * 0.28))
        sh_thick = max(3, size // 14)
        sh_top_y = body.top - int(body_h * 0.28)
        sh_pts = [(cx - sh_r, body.top + 3)]
        sh_steps = 16
        for i in range(sh_steps + 1):
            ang = math.pi - (math.pi * i / sh_steps)
            sh_pts.append((cx + sh_r * math.cos(ang), sh_top_y - sh_r * math.sin(ang)))
        sh_pts.append((cx + sh_r, body.top + 3))
        pygame.draw.lines(surf, (110, 62, 10), False, [(x + 1, y + 1) for x, y in sh_pts], sh_thick + 2)
        pygame.draw.lines(surf, (255, 224, 110), False, sh_pts, sh_thick)
        pygame.draw.lines(surf, (255, 248, 210), False, sh_pts[3:-3], max(1, sh_thick // 2))

        gold_top = (255, 242, 170)
        gold_bot = (176, 104, 16)
        body_surf = pygame.Surface((body_w, body_h), pygame.SRCALPHA)
        for y in range(body_h):
            t = y / max(1, body_h - 1)
            col = tuple(int(gold_top[i] + (gold_bot[i] - gold_top[i]) * t) for i in range(3))
            pygame.draw.line(body_surf, col, (0, y), (body_w, y))
        radius = max(5, body_w // 5)
        mask = pygame.Surface((body_w, body_h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
        body_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        gloss_h = max(4, body_h // 2)
        gloss = pygame.Surface((body_w - 6, gloss_h), pygame.SRCALPHA)
        pygame.draw.ellipse(gloss, (255, 255, 255, 110), gloss.get_rect())
        body_surf.blit(gloss, (3, 1))
        surf.blit(body_surf, body.topleft)
        pygame.draw.rect(surf, (110, 62, 8), body, max(1, size // 28), border_radius=radius)

        hole_r = max(2, body_w // 8)
        hole = (cx, body.centery)
        pygame.draw.circle(surf, (42, 22, 6), hole, hole_r)
        slot_w = max(2, hole_r // 2)
        pygame.draw.polygon(
            surf,
            (42, 22, 6),
            [
                (cx - slot_w, hole[1] + 1),
                (cx + slot_w, hole[1] + 1),
                (cx + hole_r, hole[1] + hole_r * 2),
                (cx - hole_r, hole[1] + hole_r * 2),
            ],
        )
        _padlock_surface_cache[size] = surf
    screen.blit(surf, surf.get_rect(center=rect.center))
