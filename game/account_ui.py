"""Menu de démarrage, tutoriel création compte, arbres de trophées, personnalisation et paramètres."""

import math
import os
import pygame
from datetime import datetime

from game.music import ALL_TRACKS, TRACK_LABELS
from game.settings import CONTROL_LABELS, CONTROL_ORDER, key_display_name
from game.modes.ranked_bot import get_tier_info

from game.constants import (
    BLACK,
    BLUE,
    EQUIPMENT_TROPHY_TREE,
    MAX_ACCOUNTS_PER_PC,
    PLAYER_NAME_MAX,
    RED,
    SECRET_TROPHY_TREE,
    SURVIVAL_TROPHY_CELL,
    SURVIVAL_TROPHY_GRID_ORIGIN,
    SURVIVAL_TROPHY_TREE,
    TOTAL_TROPHY_COUNT,
    TROPHY_FIRST_LEVEL,
    TROPHY_SURVIVAL_START,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
)
from game.assets import (
    UNLOCKABLE_AVATAR_ORDER,
    _avatar_file_basename,
    _get_font_grid_surface,
    _scan_avatar_image_files,
    blit_profile_badge,
    build_font_option_rects,
    draw_arcade_menu_button,
    draw_retour_button,
    get_available_font_images,
    get_character_by_id,
    get_game_font,
    is_unlockable_avatar,
    is_unlockable_font,
    normalize_font_selection,
    render_fitted_label,
    render_fitted_name,
)
from game.backgrounds import _draw_music_listener_background, _draw_page_background
from game.entities import (
    _draw_theme_star,
    _theme_lighten,
    character_theme_choices,
    draw_character_theme,
    resolve_character_theme,
    theme_is_unlocked,
)
from game.trophies import secret_trophy_progress_hint
from game.unlocks import (
    _draw_font_padlock,
    _draw_unlock_hint_tooltip,
    _get_tile_dim_surface,
    get_unlockable_avatar_hint,
    get_unlockable_font_hint,
    is_avatar_unlocked,
    is_font_unlocked,
)
from game.rewards_save import (
    STAR_RARITY_COLORS,
    STAR_RARITY_NAMES,
    draw_prize_star,
    draw_starr_tap_pips,
    normalize_star_rarity,
    save_accounts_data,
)

def draw_delete_confirmation(screen, step=1, account_name=""):
    """Dessine la boîte de dialogue de confirmation de suppression"""
    # Fond semi-transparent
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    overlay.set_alpha(180)
    overlay.fill(BLACK)
    screen.blit(overlay, (0, 0))
    
    # Boîte de dialogue
    dialog_width = 500
    dialog_height = 200
    dialog_x = (WINDOW_WIDTH - dialog_width) // 2
    dialog_y = (WINDOW_HEIGHT - dialog_height) // 2
    dialog_rect = pygame.Rect(dialog_x, dialog_y, dialog_width, dialog_height)
    
    # Fond de la boîte
    pygame.draw.rect(screen, (50, 50, 50), dialog_rect)
    pygame.draw.rect(screen, WHITE, dialog_rect, 3)
    
    # Texte de la question
    font_question = pygame.font.Font(None, 36)
    if step == 1:
        question_text = font_question.render("Voulez-vous supprimer ce compte ?", True, WHITE)
    else:
        question_text = font_question.render("Vous allez supprimer ce compte", True, WHITE)
    question_rect = question_text.get_rect(center=(dialog_x + dialog_width // 2, dialog_y + 50))
    screen.blit(question_text, question_rect)
    
    # Nom du compte
    if account_name:
        font_name = pygame.font.Font(None, 28)
        name_text = font_name.render(f"({account_name})", True, YELLOW)
        name_rect = name_text.get_rect(center=(dialog_x + dialog_width // 2, dialog_y + 90))
        screen.blit(name_text, name_rect)
    
    # Boutons Oui et Non
    button_width = 100
    button_height = 40
    button_spacing = 20
    
    # OUI toujours à droite, NON toujours à gauche
    non_button = pygame.Rect(dialog_x + dialog_width // 2 - button_width - button_spacing // 2, dialog_y + 130, button_width, button_height)
    oui_button = pygame.Rect(dialog_x + dialog_width // 2 + button_spacing // 2, dialog_y + 130, button_width, button_height)
    
    # Bouton Oui (rouge)
    pygame.draw.rect(screen, RED, oui_button)
    pygame.draw.rect(screen, WHITE, oui_button, 2)
    font_button = pygame.font.Font(None, 32)
    oui_text = font_button.render("OUI", True, WHITE)
    oui_text_rect = oui_text.get_rect(center=oui_button.center)
    screen.blit(oui_text, oui_text_rect)
    
    # Bouton Non (vert)
    pygame.draw.rect(screen, (0, 150, 0), non_button)
    pygame.draw.rect(screen, WHITE, non_button, 2)
    non_text = font_button.render("NON", True, WHITE)
    non_text_rect = non_text.get_rect(center=non_button.center)
    screen.blit(non_text, non_text_rect)
    
    return oui_button, non_button

def is_playable_account(account):
    """Compte humain prêt à être affiché. Les bots restent hors du menu."""
    return bool(
        isinstance(account, dict)
        and not account.get("is_bot")
        and account.get("player_name")
        and account.get("selected_avatar")
        and account.get("selected_font")
    )

def count_player_accounts(accounts):
    """Nombre de comptes joueurs (hors bots) sur ce PC."""
    return sum(1 for account in (accounts or []) if is_playable_account(account))

def can_create_account(accounts):
    """Vrai tant que la limite de comptes par PC n'est pas atteinte."""
    return count_player_accounts(accounts) < MAX_ACCOUNTS_PER_PC

def account_display_order(accounts):
    """Ordre d'affichage : dernier compte utilisé en premier (indices réels conservés)."""
    if not accounts:
        return []
    indexed = list(enumerate(accounts))
    indexed.sort(key=lambda pair: (-float(pair[1].get("last_used") or 0), pair[0]))
    return indexed

def touch_account_last_used(accounts, account_index):
    """Marque un compte comme récemment utilisé pour le mettre devant."""
    if account_index is None or not (0 <= account_index < len(accounts)):
        return
    accounts[account_index]["last_used"] = datetime.now().timestamp()
    save_accounts_data(accounts)

def start_menu_profile_hit(entry, pos):
    """True si le clic touche le badge (cercle) ou la zone du nom — pas l'écart entre comptes."""
    if not entry or entry[0] != "profile":
        return False
    mx, my = pos
    meta = entry[3] if len(entry) > 3 else None
    if meta:
        cx, cy, r, _slot_w = meta
        if (mx - cx) * (mx - cx) + (my - cy) * (my - cy) <= (r + 1) * (r + 1):
            return True
        # Bande du nom juste sous le cercle, largeur = diamètre
        name_top = cy + r + 4
        name_band = pygame.Rect(cx - r, name_top, r * 2, max(12, entry[1].bottom - name_top))
        return name_band.collidepoint(mx, my)
    return entry[1].collidepoint(pos)

def _start_menu_metrics(profile_count, include_plus=True):
    """Taille de la grille de comptes. profile_count ne compte pas le bouton +."""
    margin_x = 12
    usable = max(120, WINDOW_WIDTH - margin_x * 2)
    cols = max(1, usable // 110)
    slot_w = usable // cols
    circle_radius = max(26, min(50, (slot_w - 18) // 2))
    start_y = 80
    row_h = circle_radius * 2 + 72
    plus_row = profile_count // cols
    slots = profile_count + (1 if include_plus else 0)
    rows = max(1, (slots + cols - 1) // cols)
    extra_footer = 0 if include_plus else 68
    return {
        "cols": cols,
        "slot_w": slot_w,
        "circle_radius": circle_radius,
        "button_size": min(circle_radius * 2, max(52, slot_w - 16)),
        "start_y": start_y,
        "row_h": row_h,
        "rows": rows,
        "row_x": margin_x + (usable - cols * slot_w) // 2,
        "plus_top": start_y + plus_row * row_h,
        "total_height": start_y + rows * row_h + 20 + extra_footer,
    }

def draw_start_menu(screen, accounts=None, current_account_index=None, scroll_offset=0):
    """Dessine l'écran de démarrage. Les comptes dépassent sur les lignes suivantes."""
    if accounts is None:
        accounts = []
    display = [
        (i, account) for i, account in account_display_order(accounts)
        if is_playable_account(account)
    ]

    limit_reached = len(display) >= MAX_ACCOUNTS_PER_PC
    # Toujours la hauteur max (50 comptes) pour placer la piste tout en bas
    margin_max = _start_menu_metrics(MAX_ACCOUNTS_PER_PC, include_plus=False)
    margin = _start_menu_metrics(len(display), include_plus=not limit_reached)
    _draw_page_background(
        screen,
        "start",
        scroll_offset=scroll_offset,
        content_bottom=margin_max["total_height"],
    )
    cols = margin["cols"]
    slot_w = margin["slot_w"]
    circle_radius = margin["circle_radius"]
    button_size = margin["button_size"]
    start_y = margin["start_y"]
    row_h = margin["row_h"]
    row_x = margin["row_x"]

    profile_rects = []
    for slot_index, (i, account) in enumerate(display):
        col = slot_index % cols
        row = slot_index // cols
        circle_x = row_x + col * slot_w + slot_w // 2
        circle_y = start_y + circle_radius + row * row_h - scroll_offset

        selected_font = account.get('selected_font')
        selected_avatar = account.get('selected_avatar')
        border_color = YELLOW if (current_account_index is not None and i == current_account_index) else WHITE
        border_width = 4 if (current_account_index is not None and i == current_account_index) else 2
        blit_profile_badge(
            screen, circle_x, circle_y, circle_radius,
            selected_font, selected_avatar, border_color, border_width,
        )

        name_text = render_fitted_name(
            account.get('player_name', ''), WHITE,
            max_width=max(40, slot_w - 8), max_size=32, min_size=12,
        )
        name_x = circle_x - name_text.get_width() // 2
        name_y = circle_y + circle_radius + 8
        screen.blit(name_text, (name_x, name_y))

        # Hitbox serrée (badge + nom) : ne doit pas déborder sur le slot voisin
        hit_w = min(max(24, slot_w - 8), circle_radius * 2 + 4)
        name_h = name_text.get_height()
        profile_rect = pygame.Rect(
            circle_x - hit_w // 2,
            circle_y - circle_radius - 2,
            hit_w,
            circle_radius * 2 + 4 + name_h + 6,
        )
        profile_rects.append(("profile", profile_rect, i, (circle_x, circle_y, circle_radius, slot_w)))

    if not limit_reached:
        slot_index = len(display)
        col = slot_index % cols
        row = slot_index // cols
        plus_cx = row_x + col * slot_w + slot_w // 2
        plus_cy = start_y + circle_radius + row * row_h - scroll_offset
        plus_button = pygame.Rect(0, 0, button_size, button_size)
        plus_button.center = (plus_cx, plus_cy)
        pygame.draw.rect(screen, YELLOW, plus_button, border_radius=10)
        pygame.draw.rect(screen, WHITE, plus_button, 3, border_radius=10)
        plus_font_size = max(48, min(120, button_size))
        plus_text = pygame.font.Font(None, plus_font_size).render("+", True, BLACK)
        screen.blit(plus_text, plus_text.get_rect(center=plus_button.center))
    else:
        plus_button = None
        footer_y = start_y + margin["rows"] * row_h - scroll_offset + 8
        banner_w = min(WINDOW_WIDTH - 32, 500)
        banner_rect = pygame.Rect((WINDOW_WIDTH - banner_w) // 2, footer_y, banner_w, 54)
        banner_surf = pygame.Surface(banner_rect.size, pygame.SRCALPHA)
        banner_surf.fill((70, 22, 26, 210))
        screen.blit(banner_surf, banner_rect.topleft)
        pygame.draw.rect(screen, (255, 130, 100), banner_rect, 2, border_radius=10)
        line1 = get_game_font(22).render(
            f"Limite atteinte : {MAX_ACCOUNTS_PER_PC} comptes max par PC",
            True,
            (255, 220, 110),
        )
        line2 = get_game_font(17).render(
            "Maintenez un compte 1s pour le supprimer",
            True,
            (225, 225, 235),
        )
        screen.blit(line1, line1.get_rect(center=(banner_rect.centerx, banner_rect.y + 18)))
        screen.blit(line2, line2.get_rect(center=(banner_rect.centerx, banner_rect.y + 39)))

    # Compteur de comptes en haut à droite (fixe au-dessus du défilement)
    count_label = (
        f"{len(display)}/{MAX_ACCOUNTS_PER_PC} comptes (max)"
        if limit_reached
        else f"{len(display)}/{MAX_ACCOUNTS_PER_PC} comptes"
    )
    count_text = get_game_font(22).render(
        count_label,
        True,
        (255, 215, 110) if limit_reached else WHITE,
    )
    pill_w = count_text.get_width() + 22
    pill_h = 36
    pill_rect = pygame.Rect(WINDOW_WIDTH - 12 - pill_w, 12, pill_w, pill_h)
    pill_surf = pygame.Surface(pill_rect.size, pygame.SRCALPHA)
    pill_surf.fill((90, 24, 28, 225) if limit_reached else (18, 24, 42, 210))
    screen.blit(pill_surf, pill_rect.topleft)
    pygame.draw.rect(
        screen,
        (255, 125, 95) if limit_reached else (140, 180, 235),
        pill_rect,
        2,
        border_radius=8,
    )
    screen.blit(count_text, count_text.get_rect(center=pill_rect.center))

    # Hauteur de scroll = grille 50 comptes pour atteindre la piste tout en bas
    return plus_button, profile_rects, max(margin["total_height"], margin_max["total_height"])

def needs_first_account_guide(accounts):
    """Vrai tant qu'aucun compte n'est prêt : on ne peut créer que le premier."""
    for account in accounts or []:
        if is_playable_account(account):
            return False
    return True

def draw_first_account_guide(screen, plus_button):
    """Assombrit l'écran et montre le bouton + avec une main."""
    if plus_button is None:
        return
    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((80, 80, 92, 165))
    screen.blit(shade, (0, 0))
    pygame.draw.rect(screen, YELLOW, plus_button, border_radius=10)
    pygame.draw.rect(screen, WHITE, plus_button, 3, border_radius=10)
    plus_font_size = max(48, min(120, plus_button.width))
    plus_text = pygame.font.Font(None, plus_font_size).render("+", True, BLACK)
    screen.blit(plus_text, plus_text.get_rect(center=plus_button.center))
    pulse = 3 + int(2 * math.sin(pygame.time.get_ticks() / 220.0))
    ring = plus_button.inflate(16 + pulse, 16 + pulse)
    pygame.draw.rect(screen, (255, 230, 80), ring, 3, border_radius=14)

def _system_hand_cursor():
    """Image du curseur main de Windows. Le point chaud est le bout du doigt."""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    class ICONINFO(ctypes.Structure):
        _fields_ = [
            ("fIcon", wintypes.BOOL),
            ("xHotspot", wintypes.DWORD),
            ("yHotspot", wintypes.DWORD),
            ("hbmMask", wintypes.HBITMAP),
            ("hbmColor", wintypes.HBITMAP),
        ]

    class BITMAP(ctypes.Structure):
        _fields_ = [
            ("bmType", ctypes.c_long),
            ("bmWidth", ctypes.c_long),
            ("bmHeight", ctypes.c_long),
            ("bmWidthBytes", ctypes.c_long),
            ("bmPlanes", ctypes.c_ushort),
            ("bmBitsPixel", ctypes.c_ushort),
            ("bmBits", ctypes.c_void_p),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", ctypes.c_long),
            ("biHeight", ctypes.c_long),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", ctypes.c_long),
            ("biYPelsPerMeter", ctypes.c_long),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
    user32.LoadCursorW.restype = wintypes.HANDLE
    user32.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(ICONINFO)]
    user32.GetIconInfo.restype = wintypes.BOOL
    user32.DrawIconEx.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HANDLE, ctypes.c_int, ctypes.c_int, ctypes.c_uint, wintypes.HANDLE, ctypes.c_uint]
    user32.DrawIconEx.restype = wintypes.BOOL
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
    gdi32.GetObjectW.restype = ctypes.c_int
    gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    gdi32.CreateDIBSection.restype = wintypes.HANDLE
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
    gdi32.SelectObject.restype = wintypes.HANDLE
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HANDLE, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
    gdi32.GetDIBits.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]

    hcursor = user32.LoadCursorW(None, 32649)
    info = ICONINFO()
    if not hcursor or not user32.GetIconInfo(hcursor, ctypes.byref(info)):
        raise OSError("curseur main introuvable")
    bitmap = BITMAP()
    source = info.hbmColor or info.hbmMask
    if not gdi32.GetObjectW(source, ctypes.sizeof(bitmap), ctypes.byref(bitmap)):
        raise OSError("curseur main illisible")
    width, height = bitmap.bmWidth, abs(bitmap.bmHeight)
    if not info.hbmColor:
        height //= 2
    header = BITMAPINFO()
    header.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    header.bmiHeader.biWidth = width
    header.bmiHeader.biHeight = -height
    header.bmiHeader.biPlanes = 1
    header.bmiHeader.biBitCount = 32
    screen_dc = user32.GetDC(None)
    pixels = ctypes.c_void_p()
    dib = gdi32.CreateDIBSection(screen_dc, ctypes.byref(header), 0, ctypes.byref(pixels), None, 0)
    memory_dc = gdi32.CreateCompatibleDC(screen_dc)
    previous = gdi32.SelectObject(memory_dc, dib)
    user32.DrawIconEx(memory_dc, 0, 0, hcursor, width, height, 0, None, 3)
    gdi32.SelectObject(memory_dc, previous)
    raw = (ctypes.c_ubyte * (width * height * 4))()
    gdi32.GetDIBits(screen_dc, dib, 0, height, raw, ctypes.byref(header), 0)
    image = pygame.image.frombuffer(bytes(raw), (width, height), "BGRA").convert_alpha()
    gdi32.DeleteObject(dib)
    gdi32.DeleteDC(memory_dc)
    user32.ReleaseDC(None, screen_dc)
    if info.hbmColor:
        gdi32.DeleteObject(info.hbmColor)
    if info.hbmMask:
        gdi32.DeleteObject(info.hbmMask)
    return image, (int(info.xHotspot), int(info.yHotspot))

_TUTORIAL_FINGER = None

def _rotated_hotspot(hot, size, angle, rotated_size):
    """Repère le bout du doigt après pygame.transform.rotate."""
    width, height = size
    cx, cy = (width - 1) / 2, (height - 1) / 2
    rad = math.radians(angle)
    cosine, sine = math.cos(rad), math.sin(rad)
    dx, dy = hot[0] - cx, hot[1] - cy
    rx = dx * cosine + dy * sine
    ry = -dx * sine + dy * cosine
    new_w, new_h = rotated_size
    return (int(round(rx + (new_w - 1) / 2)), int(round(ry + (new_h - 1) / 2)))

def tutorial_finger_shown():
    """Curseur main tourné de 45 degrés, bout du doigt dans l'angle du bouton."""
    global _TUTORIAL_FINGER
    if _TUTORIAL_FINGER is not None:
        return _TUTORIAL_FINGER
    sprite, hot = _system_hand_cursor()
    scale = 3
    scaled = pygame.transform.scale(sprite, (sprite.get_width() * scale, sprite.get_height() * scale))
    hot = (hot[0] * scale, hot[1] * scale)
    angle = -45
    shown = pygame.transform.rotate(scaled, angle)
    _TUTORIAL_FINGER = (shown, _rotated_hotspot(hot, scaled.get_size(), angle, shown.get_size()))
    return _TUTORIAL_FINGER

def draw_tutorial_finger(screen, plus_button):
    """Pose le curseur main dans le coin en bas à gauche du bouton +."""
    if plus_button is None:
        return
    shown, tip = tutorial_finger_shown()
    bob = int(math.sin(pygame.time.get_ticks() / 240.0) * 4)
    target_x = plus_button.left + 10
    target_y = plus_button.bottom - 8
    screen.blit(shown, (target_x - tip[0] - bob, target_y - tip[1] + bob))

def draw_start_account_hint(screen, label="Pour commencer, créer un compte"):
    """Texte en bas de l'écran, par-dessus le gris."""
    font = pygame.font.Font(None, 36)
    shadow = font.render(label, True, (24, 20, 32))
    text = font.render(label, True, WHITE)
    pos = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 32))
    screen.blit(shadow, pos.move(2, 2))
    screen.blit(text, pos)

def _draw_guide_shade(screen):
    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((80, 80, 92, 165))
    screen.blit(shade, (0, 0))

def draw_enter_account_guide(screen, accounts, account_index, profile_rects):
    """Grise l'écran et montre le compte qui vient d'être créé."""
    target = None
    for entry in profile_rects or []:
        if entry[0] == "profile" and entry[2] == account_index and len(entry) > 3:
            target = entry
            break
    if target is None or not (0 <= account_index < len(accounts)):
        return False
    circle_x, circle_y, circle_radius, slot_w = target[3]
    account = accounts[account_index]
    _draw_guide_shade(screen)
    blit_profile_badge(
        screen, circle_x, circle_y, circle_radius,
        account.get("selected_font"), account.get("selected_avatar"), YELLOW, 4,
    )
    name_text = render_fitted_name(
        account.get("player_name", ""), WHITE,
        max_width=max(40, slot_w - 8), max_size=32, min_size=12,
    )
    screen.blit(name_text, (circle_x - name_text.get_width() // 2, circle_y + circle_radius + 8))
    circle_rect = pygame.Rect(
        circle_x - circle_radius, circle_y - circle_radius, circle_radius * 2, circle_radius * 2,
    )
    draw_tutorial_finger(screen, circle_rect)
    draw_start_account_hint(screen, "Puis rentrer dans votre compte")
    return True

def draw_account_tuto_button(screen):
    """Bouton qui lance le guide de création de compte."""
    label = pygame.font.Font(None, 32).render("Tuto", True, BLACK)
    rect = pygame.Rect(12, 12, label.get_width() + 28, label.get_height() + 14)
    pygame.draw.rect(screen, YELLOW, rect, border_radius=8)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=8)
    screen.blit(label, label.get_rect(center=rect.center))
    return rect


def draw_mobile_mode_button(screen, use_joystick=False, below_rect=None):
    """Bascule Mobile ↔ PC sur l'écran des comptes. Affiche le mode cible au clic."""
    # En PC → bouton « Mobile » ; en Mobile → bouton « PC »
    label_text = "PC" if use_joystick else "Mobile"
    fill = (40, 130, 90) if use_joystick else (60, 100, 180)
    label = pygame.font.Font(None, 32).render(label_text, True, WHITE)
    top = (below_rect.bottom + 8) if below_rect is not None else 12
    rect = pygame.Rect(12, top, max(110, label.get_width() + 28), label.get_height() + 14)
    pygame.draw.rect(screen, fill, rect, border_radius=8)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=8)
    screen.blit(label, label.get_rect(center=rect.center))
    return rect

def draw_choice_button_guide(screen, button, title, caption, fill=BLUE):
    """Grise l'écran et laisse un bouton de personnalisation éclairé."""
    if button is None:
        return
    _draw_guide_shade(screen)
    pygame.draw.rect(screen, fill, button)
    pygame.draw.rect(screen, WHITE, button, 3)
    label = pygame.font.Font(None, 48).render(title, True, WHITE)
    screen.blit(label, label.get_rect(center=button.center))
    draw_tutorial_finger(screen, button)
    draw_start_account_hint(screen, caption)

def draw_new_account_font_guide(screen, font_button):
    """Même guide que le bouton +, sur le bouton Font."""
    draw_choice_button_guide(screen, font_button, "Font", "Pour commencer, choisir un fond")

def draw_font_tile_guide(screen, font_rects, focus_file=None, owned_fonts=None, account_index=None, valider_button=None):
    """Dès l'ouverture : le tour est gris, tous les fonds restent visibles."""
    if not font_rects:
        return
    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((28, 28, 34, 200))
    screen.blit(shade, (0, 0))
    owned_fonts = owned_fonts or []
    focus = normalize_font_selection(focus_file) if focus_file else None
    hand_target = None
    for rect, font_file in font_rects:
        image = _get_font_grid_surface(font_file)
        if image is not None:
            screen.blit(image, rect.topleft)
        unlocked = is_font_unlocked(font_file, owned_fonts, account_index)
        if not unlocked:
            dim = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 150))
            screen.blit(dim, rect.topleft)
            _draw_font_padlock(screen, rect)
        chosen = focus is not None and normalize_font_selection(font_file) == focus
        if chosen or (hand_target is None and focus is None and not is_unlockable_font(font_file)):
            hand_target = rect
        pygame.draw.rect(
            screen,
            YELLOW if chosen else (WHITE if unlocked else (120, 120, 130)),
            rect,
            4 if chosen else 2,
        )
    if valider_button is not None:
        pygame.draw.rect(screen, (0, 200, 0), valider_button)
        pygame.draw.rect(screen, WHITE, valider_button, 2)
        valider_text = render_fitted_label(
            "VALIDER", WHITE, max_width=valider_button.w - 10, max_height=valider_button.h - 8, max_size=28, min_size=12
        )
        screen.blit(valider_text, valider_text.get_rect(center=valider_button.center))
    if hand_target is not None:
        draw_tutorial_finger(screen, hand_target)
    draw_start_account_hint(screen, "Pour commencer, choisir un fond")

def draw_avatar_tile_guide(screen, avatar_rects, focus_path=None, owned_avatars=None, account_index=None, valider_button=None):
    """Dès l'ouverture : le tour est gris, tous les avatars restent visibles."""
    if not avatar_rects:
        return
    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((28, 28, 34, 200))
    screen.blit(shade, (0, 0))
    owned_avatars = owned_avatars or []
    hand_target = None
    for path, rect in avatar_rects.items():
        image = _get_font_grid_surface(path, 80)
        if image is not None:
            screen.blit(image, rect.topleft)
        unlocked = is_avatar_unlocked(path, owned_avatars, account_index)
        if not unlocked:
            dim = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 150))
            screen.blit(dim, rect.topleft)
            _draw_font_padlock(screen, rect)
        chosen = bool(focus_path) and (
            path == focus_path
            or _avatar_id_matches(focus_path, path)
            or os.path.basename(path) == os.path.basename(focus_path)
        )
        if chosen or (hand_target is None and not focus_path and not is_unlockable_avatar(path)):
            hand_target = rect
        pygame.draw.rect(
            screen,
            YELLOW if chosen else (WHITE if unlocked else (120, 120, 130)),
            rect,
            4 if chosen else 2,
        )
    if valider_button is not None:
        pygame.draw.rect(screen, (0, 200, 0), valider_button)
        pygame.draw.rect(screen, WHITE, valider_button, 2)
        valider_text = render_fitted_label(
            "VALIDER", WHITE, max_width=valider_button.w - 10, max_height=valider_button.h - 8, max_size=28, min_size=12
        )
        screen.blit(valider_text, valider_text.get_rect(center=valider_button.center))
    if hand_target is not None:
        draw_tutorial_finger(screen, hand_target)
    draw_start_account_hint(screen, "Puis un avatar")

def get_name_input_rect():
    """Même rectangle que le champ du menu nom."""
    input_width = min(560, WINDOW_WIDTH - 40)
    input_height = 50
    return pygame.Rect((WINDOW_WIDTH - input_width) // 2, WINDOW_HEIGHT // 2 - 50, input_width, input_height)

def draw_name_field_guide(screen, player_name="", input_active=True):
    """Dès l'ouverture : le tour est gris, le champ du nom reste visible."""
    field = get_name_input_rect()
    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((28, 28, 34, 200))
    screen.blit(shade, (0, 0))
    pygame.draw.rect(screen, WHITE if input_active else (100, 100, 100), field)
    pygame.draw.rect(screen, YELLOW if input_active else WHITE, field, 3 if input_active else 2)
    if player_name:
        text = pygame.font.Font(None, 36).render(player_name, True, BLACK if input_active else WHITE)
        screen.blit(text, (field.x + 10, field.y + 10))
    draw_tutorial_finger(screen, field)
    draw_start_account_hint(screen, "Pour finir, choisir un nom")

def draw_skill_tree_menu(screen):
    """Dessine le menu de l'arbre des trophées"""
    _draw_page_background(screen, "trophy")
    
    # Titre sur 2 lignes
    font_title = pygame.font.Font(None, 72)
    title_text1 = font_title.render("ARBRE DES", True, YELLOW)
    title_text2 = font_title.render("TROPHÉES", True, YELLOW)
    title_rect1 = title_text1.get_rect(center=(WINDOW_WIDTH//2, 60))
    title_rect2 = title_text2.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text1, title_rect1)
    screen.blit(title_text2, title_rect2)
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    
    # Boutons Survie / Équipement / Trophées secrets
    font_button = pygame.font.Font(None, 42)
    button_width = 280
    button_height = 56
    button_spacing = 18
    start_x = WINDOW_WIDTH // 2 - button_width // 2
    start_y = WINDOW_HEIGHT // 2 - (3 * button_height + 2 * button_spacing) // 2

    survie_button = pygame.Rect(start_x, start_y, button_width, button_height)
    pygame.draw.rect(screen, (0, 150, 0), survie_button)
    pygame.draw.rect(screen, WHITE, survie_button, 3)
    survie_text = font_button.render("Survie", True, WHITE)
    screen.blit(survie_text, survie_text.get_rect(center=survie_button.center))

    equipement_button = pygame.Rect(start_x, start_y + button_height + button_spacing, button_width, button_height)
    pygame.draw.rect(screen, (150, 100, 0), equipement_button)
    pygame.draw.rect(screen, WHITE, equipement_button, 3)
    equipement_text = font_button.render("Équipement", True, WHITE)
    screen.blit(equipement_text, equipement_text.get_rect(center=equipement_button.center))

    secrets_button = pygame.Rect(start_x, start_y + 2 * (button_height + button_spacing), button_width, button_height)
    pygame.draw.rect(screen, (90, 40, 140), secrets_button)
    pygame.draw.rect(screen, WHITE, secrets_button, 3)
    secrets_text = font_button.render("Trophées secrets", True, WHITE)
    screen.blit(secrets_text, secrets_text.get_rect(center=secrets_button.center))

    return retour_button, survie_button, equipement_button, secrets_button

def _survival_trophy_cell_rect(col, row):
    ox, oy = SURVIVAL_TROPHY_GRID_ORIGIN
    return pygame.Rect(
        ox + col * SURVIVAL_TROPHY_CELL,
        oy + row * SURVIVAL_TROPHY_CELL,
        SURVIVAL_TROPHY_CELL,
        SURVIVAL_TROPHY_CELL,
    )

def _wrap_trophy_tooltip_text(font, text, max_width):
    """Découpe un texte en lignes qui tiennent dans max_width."""
    text = str(text or "")
    if not text:
        return [""]
    words = text.split()
    if not words:
        return [""]
    lines = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if font.size(trial)[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    # Si un mot seul dépasse, on le tronque proprement
    fitted = []
    for line in lines:
        if font.size(line)[0] <= max_width:
            fitted.append(line)
            continue
        chunk = ""
        for ch in line:
            if font.size(chunk + ch)[0] <= max_width:
                chunk += ch
            else:
                if chunk:
                    fitted.append(chunk)
                chunk = ch
        if chunk:
            fitted.append(chunk)
    return fitted or [""]

def _place_trophy_tooltip_box(box_w, box_h, mouse_pos, margin=8):
    """Place la boîte près de la souris, puis la recentre pour rester entièrement visible."""
    tx = mouse_pos[0] + 16
    ty = mouse_pos[1] + 18
    if tx + box_w > WINDOW_WIDTH - margin:
        tx = mouse_pos[0] - box_w - 12
    if ty + box_h > WINDOW_HEIGHT - margin:
        ty = mouse_pos[1] - box_h - 12

    # Clamp / recentrage final : la description doit toujours tenir à l'écran
    max_x = max(margin, WINDOW_WIDTH - margin - box_w)
    max_y = max(margin, WINDOW_HEIGHT - margin - box_h)
    tx = max(margin, min(tx, max_x))
    ty = max(margin, min(ty, max_y))

    # Si trop grande pour un côté, centrer sur cet axe
    if box_w >= WINDOW_WIDTH - margin * 2:
        tx = max(margin, (WINDOW_WIDTH - box_w) // 2)
    if box_h >= WINDOW_HEIGHT - margin * 2:
        ty = max(margin, (WINDOW_HEIGHT - box_h) // 2)
    return tx, ty

def draw_trophy_tree_menu(screen, title, trophy_tree, unlocked_trophies=None):
    """Dessine un arbre de trophées : cases carrées sur une grille."""
    if unlocked_trophies is None:
        unlocked_trophies = []
    unlocked_set = set(unlocked_trophies)

    _draw_page_background(screen, "trophy")

    font_title = pygame.font.Font(None, 48)
    title_text = font_title.render(title, True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH // 2, 36))
    screen.blit(title_text, title_rect)

    retour_button = draw_retour_button(screen)

    cell = SURVIVAL_TROPHY_CELL
    ox, oy = SURVIVAL_TROPHY_GRID_ORIGIN
    grid_right = WINDOW_WIDTH - (WINDOW_WIDTH - ox) % cell
    grid_bottom = WINDOW_HEIGHT - 40
    grid_bottom -= (grid_bottom - oy) % cell

    for x in range(ox, grid_right + 1, cell):
        pygame.draw.line(screen, (38, 38, 52), (x, oy), (x, grid_bottom), 1)
    for y in range(oy, grid_bottom + 1, cell):
        pygame.draw.line(screen, (38, 38, 52), (ox, y), (grid_right, y), 1)
    pygame.draw.rect(screen, (70, 70, 90), pygame.Rect(ox, oy, grid_right - ox, grid_bottom - oy), 2)

    def cell_center(col, row):
        rect = _survival_trophy_cell_rect(col, row)
        return rect.center

    for trophy_id, trophy_data in trophy_tree.items():
        col, row = trophy_data["position"]
        child = cell_center(col, row)
        for parent_id in trophy_data["parents"]:
            if parent_id not in trophy_tree:
                continue
            pcol, prow = trophy_tree[parent_id]["position"]
            parent = cell_center(pcol, prow)
            line_color = (100, 200, 100) if parent_id in unlocked_set else (70, 70, 80)
            mid = (child[0], parent[1])
            pygame.draw.line(screen, line_color, parent, mid, 4)
            pygame.draw.line(screen, line_color, mid, child, 4)

    trophy_rects = {}
    inset = 8
    for trophy_id, trophy_data in trophy_tree.items():
        col, row = trophy_data["position"]
        cell_rect = _survival_trophy_cell_rect(col, row)
        trophy_rect = cell_rect.inflate(-inset * 2, -inset * 2)
        is_unlocked = trophy_id in unlocked_set
        parents_unlocked = all(parent_id in unlocked_set for parent_id in trophy_data["parents"])
        is_accessible = len(trophy_data["parents"]) == 0 or parents_unlocked

        if is_unlocked:
            trophy_color = (255, 215, 0)
            border_color = (255, 255, 0)
        elif is_accessible:
            trophy_color = (150, 150, 150)
            border_color = (200, 200, 200)
        else:
            trophy_color = (60, 60, 60)
            border_color = (100, 100, 100)

        pygame.draw.rect(screen, trophy_color, trophy_rect)
        pygame.draw.rect(screen, border_color, trophy_rect, 3)

        cx, cy = trophy_rect.center
        if is_unlocked:
            star_points = []
            radius = trophy_rect.width // 2 - 6
            for i in range(5):
                angle = (i * 2 * math.pi / 5) - math.pi / 2
                star_points.append((
                    cx + int(radius * math.cos(angle)),
                    cy + int(radius * math.sin(angle)),
                ))
            pygame.draw.polygon(screen, WHITE, star_points)
        else:
            # Cadenas dessiné (pas un rectangle vide)
            lock_w = max(8, trophy_rect.width // 3)
            lock_h = max(7, trophy_rect.height // 4)
            lock_rect = pygame.Rect(cx - lock_w // 2, cy - lock_h // 4, lock_w, lock_h)
            pygame.draw.rect(screen, (90, 90, 100), lock_rect, border_radius=2)
            pygame.draw.arc(
                screen, (90, 90, 100),
                (cx - lock_w // 3, cy - lock_h - 2, lock_w * 2 // 3, lock_h + 4),
                0, math.pi, 2,
            )
            pygame.draw.circle(screen, (60, 60, 70), (cx, cy + 1), 2)

        trophy_rects[trophy_id] = cell_rect
        font_name = pygame.font.Font(None, 18)
        name_text = font_name.render(trophy_data["name"], True, WHITE if is_unlocked else (150, 150, 150))
        name_y = min(trophy_rect.bottom + 12, WINDOW_HEIGHT - 28)
        name_rect = name_text.get_rect(center=(cx, name_y))
        name_rect.x = max(4, min(name_rect.x, WINDOW_WIDTH - name_rect.width - 4))
        name_rect.y = max(4, min(name_rect.y, WINDOW_HEIGHT - name_rect.height - 4))
        screen.blit(name_text, name_rect)

    mouse_pos = pygame.mouse.get_pos()
    hovered = None
    for trophy_id, rect in trophy_rects.items():
        if rect.collidepoint(mouse_pos):
            hovered = trophy_id
            pygame.draw.rect(screen, YELLOW, rect, 3)
            break

    if hovered:
        data = trophy_tree[hovered]
        is_unlocked = hovered in unlocked_set
        font_tip_title = get_game_font(22)
        font_tip_desc = get_game_font(20)
        pad = 10
        margin = 8
        max_box_w = max(160, WINDOW_WIDTH - margin * 2)
        max_box_h = max(80, WINDOW_HEIGHT - margin * 2)
        max_text_w = max(120, max_box_w - pad * 2)

        title_lines = _wrap_trophy_tooltip_text(font_tip_title, data.get("name", ""), max_text_w)
        desc_lines = _wrap_trophy_tooltip_text(font_tip_desc, data.get("description", ""), max_text_w)

        # Limiter le nombre de lignes pour que la boîte tienne entièrement à l'écran
        line_gap = 2
        title_line_h = font_tip_title.get_height() + line_gap
        desc_line_h = font_tip_desc.get_height() + line_gap
        avail_inner_h = max_box_h - pad * 3
        max_title_lines = max(1, min(len(title_lines), avail_inner_h // max(1, title_line_h)))
        title_lines = title_lines[:max_title_lines]
        title_block_h = len(title_lines) * title_line_h
        remain_h = max(0, avail_inner_h - title_block_h)
        max_desc_lines = max(0, remain_h // max(1, desc_line_h))
        if len(desc_lines) > max_desc_lines and max_desc_lines > 0:
            desc_lines = desc_lines[:max_desc_lines]
            last = desc_lines[-1]
            ell = "..."
            while last and font_tip_desc.size(last + ell)[0] > max_text_w:
                last = last[:-1]
            desc_lines[-1] = (last + ell) if last else ell
        elif max_desc_lines == 0:
            desc_lines = []

        title_surfs = [
            font_tip_title.render(line, True, YELLOW if is_unlocked else WHITE)
            for line in title_lines
        ]
        desc_surfs = [
            font_tip_desc.render(line, True, (220, 220, 220))
            for line in desc_lines
        ]

        content_w = 0
        for surf in title_surfs + desc_surfs:
            content_w = max(content_w, surf.get_width())
        title_h = sum(s.get_height() for s in title_surfs) + max(0, len(title_surfs) - 1) * line_gap
        desc_h = sum(s.get_height() for s in desc_surfs) + max(0, len(desc_surfs) - 1) * line_gap
        box_w = min(max_box_w, content_w + pad * 2)
        box_h = min(max_box_h, title_h + desc_h + pad * 3)
        tx, ty = _place_trophy_tooltip_box(box_w, box_h, mouse_pos, margin=margin)
        box = pygame.Rect(tx, ty, box_w, box_h)
        pygame.draw.rect(screen, (25, 25, 35), box, border_radius=8)
        pygame.draw.rect(screen, YELLOW if is_unlocked else (180, 180, 190), box, 2, border_radius=8)

        prev_clip = screen.get_clip()
        screen.set_clip(box.inflate(-4, -4))
        y = box.y + pad
        text_right = box.right - pad
        text_left = box.left + pad
        for surf in title_surfs:
            if y >= box.bottom - pad:
                break
            dest = surf.get_rect(midtop=(box.centerx, y))
            dest.x = max(text_left, min(dest.x, text_right - surf.get_width()))
            screen.blit(surf, dest)
            y += surf.get_height() + line_gap
        y += 2
        for surf in desc_surfs:
            if y >= box.bottom - pad:
                break
            dest = surf.get_rect(midtop=(box.centerx, y))
            dest.x = max(text_left, min(dest.x, text_right - surf.get_width()))
            screen.blit(surf, dest)
            y += surf.get_height() + line_gap
        screen.set_clip(prev_clip)

    return retour_button, trophy_rects

def draw_survie_skill_tree_menu(screen, unlocked_trophies=None):
    """Dessine l'arbre de trophée de survie."""
    unlocked = list(unlocked_trophies or [])
    if TROPHY_SURVIVAL_START in unlocked:
        unlocked.append(TROPHY_FIRST_LEVEL)
    return draw_trophy_tree_menu(screen, "ARBRE DE TROPHÉE - SURVIE", SURVIVAL_TROPHY_TREE, unlocked)

def draw_equipement_skill_tree_menu(screen, unlocked_trophies=None):
    """Dessine l'arbre de trophée d'équipement."""
    return draw_trophy_tree_menu(
        screen, "ARBRE DE TROPHÉE - ÉQUIPEMENT", EQUIPMENT_TROPHY_TREE, unlocked_trophies
    )

def draw_secret_skill_tree_menu(screen, unlocked_trophies=None, account=None, login_streak=None):
    """Dessine l'arbre des trophées secrets (noms visibles, piste si proche)."""
    unlocked = list(unlocked_trophies or [])
    unlocked_set = set(unlocked)
    hidden_tree = {}
    for trophy_id, data in SECRET_TROPHY_TREE.items():
        entry = dict(data)
        if trophy_id not in unlocked_set:
            hint = secret_trophy_progress_hint(trophy_id, account, login_streak)
            entry["description"] = hint or "Trophée secret"
        hidden_tree[trophy_id] = entry
    return draw_trophy_tree_menu(screen, "TROPHÉES SECRETS", hidden_tree, unlocked)

def draw_reward_animation(screen, reward_animations):
    """Dessine les animations de récompenses"""
    while len(reward_animations) > 12:
        reward_animations.pop(0)
    for anim in reward_animations[:]:  # Copie de la liste pour éviter les problèmes de modification
        # Calculer la position (animation vers le haut)
        y_offset = anim['timer'] * 2  # Se déplace vers le haut
        x = anim['x']
        y = anim['y'] - y_offset
        
        # Calculer l'opacité (disparaît progressivement)
        max_timer = 180  # 3 secondes à 60 FPS
        alpha = max(0, 255 - (anim['timer'] * 255 // max_timer))
        
        # Couleur avec alpha
        color = anim['color']
        if alpha < 255:
            color = tuple(int(c * alpha / 255) for c in color[:3])
        
        # Taille du texte (légèrement agrandie, limitée pour tenir à l'écran)
        base_size = int(anim.get('font_size', 36))
        font_size = base_size if anim.get('no_grow') else base_size + (anim['timer'] // 10)
        max_w = int(anim.get('max_width', WINDOW_WIDTH - 24))
        reward_text = None
        while font_size >= 12:
            font = pygame.font.Font(None, font_size)
            reward_text = font.render(anim['text'], True, color)
            if reward_text.get_width() <= max_w:
                break
            font_size -= 1
        text_rect = reward_text.get_rect(center=(x, y))
        if text_rect.left < 4:
            text_rect.left = 4
        if text_rect.right > WINDOW_WIDTH - 4:
            text_rect.right = WINDOW_WIDTH - 4

        if anim.get("style") == "starr":
            t = anim["timer"] / 28.0
            pop = min(1.0, t)
            size = 28 + int(54 * pop)
            spin = t * 0.6
            draw_prize_star(screen, x, y - 36, size, anim["color"], spin=spin)
            for i in range(8):
                ang = spin + i * math.pi / 4
                dist = 18 + anim["timer"] * 1.4
                px = int(x + math.cos(ang) * dist)
                py = int(y - 36 + math.sin(ang) * dist)
                pygame.draw.circle(screen, anim["color"], (px, py), max(1, 4 - anim["timer"] // 25))

        # Dessiner un fond semi-transparent pour la lisibilité
        bg_rect = text_rect.inflate(16, 8)
        bg_rect.left = max(0, bg_rect.left)
        bg_rect.right = min(WINDOW_WIDTH, bg_rect.right)
        bg_surface = pygame.Surface((bg_rect.width, bg_rect.height))
        bg_surface.set_alpha(alpha // 2)
        bg_surface.fill((0, 0, 0))
        screen.blit(bg_surface, bg_rect)

        # Dessiner le texte
        screen.blit(reward_text, text_rect)
        
        # Incrémenter le timer
        anim['timer'] += 1
        
        # Supprimer l'animation si elle est terminée
        if anim['timer'] >= max_timer:
            reward_animations.remove(anim)

def draw_star_upgrade_menu(screen, star_rarity="rare", clicks_remaining=5, punch_timer=0):
    """Menu d'étoile façon Brawl Stars : animation, clic partout, 5 ronds en bas."""
    _draw_page_background(screen, "shop")

    retour_button = draw_retour_button(screen)

    star_rarity = normalize_star_rarity(star_rarity)
    star_color = STAR_RARITY_COLORS.get(star_rarity, (40, 210, 70))
    t = pygame.time.get_ticks() / 1000.0
    punch = max(0, int(punch_timer))
    punch_scale = 1.0 + (0.22 if punch > 0 else 0.0) * (punch / 8.0)
    idle_pulse = 1.0 + 0.05 * math.sin(t * 4.2)
    shake_x = int((punch % 3 - 1) * 4) if punch > 0 else 0
    shake_y = int(((punch // 2) % 3 - 1) * 3) if punch > 0 else 0

    star_center_x = WINDOW_WIDTH // 2 + shake_x
    star_center_y = WINDOW_HEIGHT // 2 - 10 + shake_y
    star_radius = int(78 * idle_pulse * punch_scale)

    # Halo lumineux sous l'étoile
    glow = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    glow_r = star_radius + 36
    pygame.draw.circle(glow, (*star_color, 55), (star_center_x, star_center_y), glow_r)
    pygame.draw.circle(glow, (255, 255, 255, 28), (star_center_x, star_center_y), max(20, star_radius // 2))
    screen.blit(glow, (0, 0))

    draw_prize_star(
        screen, star_center_x, star_center_y, star_radius, star_color,
        spin=t * (2.4 if punch > 0 else 1.1),
    )

    # Étincelles sur punch
    if punch > 0:
        for i in range(10):
            ang = t * 8 + i * (math.pi / 5)
            dist = star_radius + 18 + (8 - punch) * 4
            px = int(star_center_x + math.cos(ang) * dist)
            py = int(star_center_y + math.sin(ang) * dist)
            pygame.draw.circle(screen, star_color, (px, py), max(2, 5 - punch // 2))

    font_rarity = pygame.font.Font(None, 48)
    rarity_text = font_rarity.render(STAR_RARITY_NAMES.get(star_rarity, "RARE"), True, star_color)
    screen.blit(rarity_text, rarity_text.get_rect(center=(WINDOW_WIDTH // 2, star_center_y + star_radius + 46)))

    draw_starr_tap_pips(screen, clicks_remaining, total=5, fill=star_color)

    # Zone cliquable = tout l'écran (le retour est testé à part)
    star_clickable_rect = pygame.Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    return retour_button, star_clickable_rect

def draw_customization_menu(screen, player_name="", selected_avatar=None, selected_font=None, trophy_count=0, editing_profile=False):
    """Dessine le menu de personnalisation avec les boutons Font et Avatar"""
    _draw_page_background(screen, "perso")
    
    # Titre
    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("PERSONNALISATION", True, YELLOW)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 100))
    screen.blit(title_text, title_rect)
    
    # Rectangle de clic pour le cercle avatar (initialisé à None)
    avatar_circle_rect = None
    
    # Afficher un cercle avec le fond de police et l'avatar à l'intérieur si défini
    # (en création de compte, uniquement quand le nom, l'avatar et le fond sont tous choisis)
    if player_name and (editing_profile or (selected_avatar and selected_font)):
        # Zone de profil en haut à gauche
        profile_y = 200
        profile_x = 50
        
        # Dessiner un cercle avec le fond de police sélectionné
        circle_radius = 50
        circle_x = profile_x + circle_radius
        circle_y = profile_y + circle_radius
        
        # Créer un rectangle de clic pour le cercle (carré qui englobe le cercle)
        avatar_circle_rect = pygame.Rect(circle_x - circle_radius, circle_y - circle_radius, circle_radius * 2, circle_radius * 2)
        
        blit_profile_badge(
            screen, circle_x, circle_y, circle_radius,
            selected_font, selected_avatar, WHITE, 2,
        )
        
        name_text = render_fitted_name(player_name, WHITE, max_width=circle_radius * 2 + 40, max_size=36, min_size=14)
        name_x = circle_x - name_text.get_width() // 2  # Centrer le texte sous le cercle
        name_y = circle_y + circle_radius + 10
        screen.blit(name_text, (name_x, name_y))
    
    # Boutons
    font_button = pygame.font.Font(None, 48)
    button_width = 200
    button_height = 60
    button_spacing = 80
    start_y = WINDOW_HEIGHT//2 - button_height
    
    # Bouton "Font"
    font_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
    pygame.draw.rect(screen, BLUE, font_button_rect)
    pygame.draw.rect(screen, WHITE, font_button_rect, 3)
    font_text = font_button.render("Font", True, WHITE)
    font_text_rect = font_text.get_rect(center=font_button_rect.center)
    screen.blit(font_text, font_text_rect)
    
    # Bouton "Avatar"
    avatar_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
    pygame.draw.rect(screen, BLUE, avatar_button_rect)
    pygame.draw.rect(screen, WHITE, avatar_button_rect, 3)
    avatar_text = font_button.render("Avatar", True, WHITE)
    avatar_text_rect = avatar_text.get_rect(center=avatar_button_rect.center)
    screen.blit(avatar_text, avatar_text_rect)
    
    # Bouton "Nom"
    nom_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
    pygame.draw.rect(screen, BLUE, nom_button_rect)
    pygame.draw.rect(screen, WHITE, nom_button_rect, 3)
    nom_text = font_button.render("Nom", True, WHITE)
    nom_text_rect = nom_text.get_rect(center=nom_button_rect.center)
    screen.blit(nom_text, nom_text_rect)
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    
    # Bouton de validation — création ou édition du profil
    creer_compte_button = None
    if player_name and selected_avatar and selected_font:
        creer_compte_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
        pygame.draw.rect(screen, (0, 200, 0), creer_compte_button)  # Vert
        pygame.draw.rect(screen, WHITE, creer_compte_button, 3)
        action_label = "Valider" if editing_profile else "Créer le compte"
        creer_text = font_button.render(action_label, True, WHITE)
        creer_text_rect = creer_text.get_rect(center=creer_compte_button.center)
        screen.blit(creer_text, creer_text_rect)
    
    return retour_button, font_button_rect, avatar_button_rect, nom_button_rect, creer_compte_button, avatar_circle_rect

def _draw_unlock_all_button(screen):
    """Bouton doré bien visible en haut à droite (Font / Avatar)."""
    rect = pygame.Rect(WINDOW_WIDTH - 218, 8, 208, 46)
    mouse_pos = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse_pos)
    radius = 12
    fill = (255, 195, 45) if hovered else (230, 150, 20)
    fill_dark = (190, 100, 0) if hovered else (150, 80, 0)
    border = (255, 250, 210) if hovered else (255, 230, 140)
    pygame.draw.rect(screen, (20, 8, 0), rect.move(3, 4), border_radius=radius)
    pygame.draw.rect(screen, fill_dark, rect, border_radius=radius)
    top = pygame.Rect(rect.x + 2, rect.y + 2, rect.w - 4, rect.h // 2)
    pygame.draw.rect(screen, fill, top, border_radius=radius - 2)
    gloss = pygame.Surface((rect.w - 10, max(10, rect.h // 2 - 1)), pygame.SRCALPHA)
    gloss.fill((255, 255, 255, 70 if hovered else 50))
    screen.blit(gloss, (rect.x + 5, rect.y + 3))
    pygame.draw.rect(screen, border, rect, 3, border_radius=radius)
    # Petite étoile
    pygame.draw.circle(screen, (255, 255, 220), (rect.x + 16, rect.centery), 4)
    label = render_fitted_label(
        "TOUT DÉBLOQUER", (255, 255, 250),
        max_width=rect.w - 28, max_height=rect.h - 10, max_size=24, min_size=12,
    )
    screen.blit(label, label.get_rect(midleft=(rect.x + 26, rect.centery)))
    return rect


def _draw_perso_page_title(screen, label):
    """Titre FONT / AVATAR gros, halo rose/or bien visible."""
    font_title = get_game_font(76)
    title_text = font_title.render(label, True, (255, 236, 120))
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH // 2, 70))
    for dx, dy, a, col in (
        (-3, 0, 90, (255, 70, 180)),
        (3, 0, 90, (255, 70, 180)),
        (0, -3, 90, (255, 70, 180)),
        (0, 3, 90, (255, 70, 180)),
        (-2, -2, 60, (120, 200, 255)),
        (2, 2, 60, (120, 200, 255)),
    ):
        g = font_title.render(label, True, col)
        g.set_alpha(a)
        screen.blit(g, title_rect.move(dx, dy))
    shadow = font_title.render(label, True, (18, 4, 24))
    screen.blit(shadow, title_rect.move(3, 4))
    screen.blit(title_text, title_rect)
    uw = min(260, title_rect.w + 56)
    underline = pygame.Surface((uw, 5), pygame.SRCALPHA)
    for x in range(uw):
        k = abs(x - uw / 2) / (uw / 2)
        underline.set_at((x, 2), (255, int(120 + 80 * (1 - k)), 200, int(220 * (1 - k * 0.7))))
    screen.blit(underline, underline.get_rect(midtop=(title_rect.centerx, title_rect.bottom + 3)))
    pygame.draw.circle(screen, (255, 180, 230), (title_rect.centerx - uw // 2, title_rect.bottom + 5), 3)
    pygame.draw.circle(screen, (255, 180, 230), (title_rect.centerx + uw // 2, title_rect.bottom + 5), 3)


def _draw_valider_button(screen, rect):
    """Bouton VALIDER vert néon bien visible."""
    mouse_pos = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse_pos)
    radius = 12
    fill = (40, 200, 95) if hovered else (16, 150, 70)
    border = (200, 255, 210) if hovered else (110, 255, 160)
    pygame.draw.rect(screen, (0, 20, 8), rect.move(3, 4), border_radius=radius)
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    gloss = pygame.Surface((rect.w - 10, max(10, rect.h // 2 - 1)), pygame.SRCALPHA)
    gloss.fill((255, 255, 255, 55 if hovered else 40))
    screen.blit(gloss, (rect.x + 5, rect.y + 3))
    pygame.draw.rect(screen, border, rect, 3, border_radius=radius)
    label = render_fitted_label(
        "VALIDER", (255, 255, 250),
        max_width=rect.w - 12, max_height=rect.h - 10, max_size=30, min_size=12,
    )
    screen.blit(label, label.get_rect(center=rect.center))
    return rect

def draw_font_menu(screen, selected_font=None, pending_font=None, owned_fonts=None, account_index=None, all_unlocked=False):
    """Dessine le menu de police avec l'image de la police"""
    _draw_page_background(screen, "perso")
    _draw_perso_page_title(screen, "FONT")
    
    font_files = get_available_font_images()
    font_option_rects = build_font_option_rects(font_files)
    normalized_selected = normalize_font_selection(selected_font)
    normalized_pending = normalize_font_selection(pending_font)
    active_selection = normalized_pending if pending_font is not None else normalized_selected
    owned_fonts = owned_fonts or []
    
    hovered_locked = None
    has_locked = False
    mouse_pos = pygame.mouse.get_pos()
    for rect, font_file in font_option_rects:
        font_image = _get_font_grid_surface(font_file)
        if font_image is not None:
            screen.blit(font_image, rect.topleft)
        else:
            pygame.draw.rect(screen, WHITE, rect, 2)
        font_identifier = normalize_font_selection(font_file)
        unlocked = is_font_unlocked(font_file, owned_fonts, account_index, all_unlocked=all_unlocked)
        if not unlocked:
            has_locked = True
            screen.blit(_get_tile_dim_surface(rect.width, rect.height, 90), rect.topleft)
            _draw_font_padlock(screen, rect)
            if rect.collidepoint(mouse_pos):
                hovered_locked = (rect, font_file)
        is_selected = unlocked and active_selection is not None and font_identifier == active_selection
        if is_selected:
            glow = pygame.Surface((rect.w + 8, rect.h + 8), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 220, 80, 90), glow.get_rect(), border_radius=6)
            screen.blit(glow, (rect.x - 4, rect.y - 4))
            pygame.draw.rect(screen, (255, 230, 90), rect, 4, border_radius=4)
        elif not unlocked:
            pygame.draw.rect(screen, (110, 100, 120), rect, 2, border_radius=4)
        else:
            pygame.draw.rect(screen, (220, 210, 240), rect, 2, border_radius=4)
    # Afficher un message si aucune image n'est trouvée
    if not font_option_rects:
        font_info = get_game_font(36)
        info_text = font_info.render("Images de police non trouvées", True, WHITE)
        info_rect = info_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2))
        screen.blit(info_text, info_rect)
        
        font_info2 = get_game_font(24)
        info_text2 = font_info2.render("Placez les images dans « avatar_et_font/font »", True, WHITE)
        info_rect2 = info_text2.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 40))
        screen.blit(info_text2, info_rect2)
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    unlock_all_button = _draw_unlock_all_button(screen) if has_locked else None
    
    # Bouton Valider - apparaît seulement si une sélection temporaire existe
    valider_button = None
    if normalized_pending is not None and is_font_unlocked(pending_font, owned_fonts, account_index, all_unlocked=all_unlocked):
        valider_button = _draw_valider_button(screen, pygame.Rect(WINDOW_WIDTH - 120, WINDOW_HEIGHT - 60, 110, 50))

    if hovered_locked is not None:
        tip_rect, tip_font = hovered_locked
        _draw_unlock_hint_tooltip(screen, get_unlockable_font_hint(tip_font), tip_rect)
    
    return retour_button, font_option_rects, valider_button, unlock_all_button

def draw_name_menu(screen, player_name="", input_active=False):
    """Dessine le menu de nom avec un champ de texte"""
    _draw_page_background(screen, "perso")
    _draw_perso_page_title(screen, "NOM")
    
    # Champ de texte
    input_width = min(560, WINDOW_WIDTH - 40)
    input_height = 50
    input_x = (WINDOW_WIDTH - input_width) // 2
    input_y = WINDOW_HEIGHT // 2 - 50
    input_rect = pygame.Rect(input_x, input_y, input_width, input_height)
    
    # Couleur du champ selon si il est actif
    if input_active:
        input_color = WHITE
        border_color = YELLOW
        border_width = 3
    else:
        input_color = (100, 100, 100)
        border_color = WHITE
        border_width = 2
    
    pygame.draw.rect(screen, input_color, input_rect)
    pygame.draw.rect(screen, border_color, input_rect, border_width)
    
    # Afficher le texte saisi (affichage tronqué si trop large, sans modifier le nom)
    font_input = pygame.font.Font(None, 36)
    display_name = player_name or ""
    if display_name:
        text_surface = font_input.render(display_name, True, BLACK if input_active else WHITE)
        max_text_width = input_width - 20
        if text_surface.get_width() > max_text_width:
            shown = display_name
            while shown and font_input.size(shown + "…")[0] > max_text_width:
                shown = shown[:-1]
            text_surface = font_input.render(shown + "…", True, BLACK if input_active else WHITE)
        screen.blit(text_surface, (input_x + 10, input_y + 10))
    
    # Curseur clignotant si le champ est actif
    if input_active:
        cursor_x = input_x + 10 + (font_input.size(display_name)[0] if display_name else 0)
        cursor_x = min(cursor_x, input_x + input_width - 12)
        cursor_y = input_y + 10
        # Faire clignoter le curseur (basé sur le temps)
        import time
        if int(time.time() * 2) % 2 == 0:
            pygame.draw.line(screen, BLACK, (cursor_x, cursor_y), (cursor_x, cursor_y + 30), 2)
    
    # Instructions
    font_instruction = pygame.font.Font(None, 24)
    instruction_text = font_instruction.render(
        f"Tapez votre nom (max {PLAYER_NAME_MAX} caractères) et appuyez sur Entrée pour valider",
        True, WHITE,
    )
    instruction_rect = instruction_text.get_rect(center=(WINDOW_WIDTH//2, input_y + 80))
    screen.blit(instruction_text, instruction_rect)
    
    # Afficher le nombre de caractères restants
    font_counter = pygame.font.Font(None, 20)
    remaining = PLAYER_NAME_MAX - len(player_name or "")
    counter_text = font_counter.render(f"Caractères restants: {remaining}", True, (150, 150, 150))
    counter_rect = counter_text.get_rect(center=(WINDOW_WIDTH//2, input_y + 110))
    screen.blit(counter_text, counter_rect)
    
    # Bouton retour
    retour_button = draw_retour_button(screen)
    
    return retour_button, input_rect

def draw_avatar_menu(screen, selected_avatar=None, pending_avatar=None, owned_avatars=None, account_index=None, all_unlocked=False):
    """Dessine le menu d'avatar : images libres puis déblocables (avec cadenas) en bas."""
    _draw_page_background(screen, "perso")
    _draw_perso_page_title(screen, "AVATAR")

    small_size = 80
    owned_avatars = owned_avatars or []
    avatar_rects = get_avatar_menu_rects()
    current_selection = pending_avatar if pending_avatar is not None else selected_avatar
    sel_base = os.path.basename(current_selection) if current_selection else None
    hovered_locked = None
    has_locked = False
    mouse_pos = pygame.mouse.get_pos()

    if avatar_rects:
        for path, rect in avatar_rects.items():
            img = _get_font_grid_surface(path, small_size)
            if img is not None:
                screen.blit(img, rect.topleft)
            unlocked = is_avatar_unlocked(path, owned_avatars, account_index, all_unlocked=all_unlocked)
            if not unlocked:
                has_locked = True
                screen.blit(_get_tile_dim_surface(rect.width, rect.height, 90), rect.topleft)
                _draw_font_padlock(screen, rect)
                if rect.collidepoint(mouse_pos):
                    hovered_locked = (rect, path)
            selected = unlocked and (
                current_selection == path
                or (sel_base and os.path.basename(path) == sel_base)
                or _avatar_id_matches(current_selection, path)
            )
            border_color = YELLOW if selected else ((120, 120, 130) if not unlocked else WHITE)
            pygame.draw.rect(screen, border_color, rect, 4 if selected else 2)
    else:
        font_info = get_game_font(36)
        info_text = font_info.render("Images d'avatar non trouvées", True, WHITE)
        screen.blit(info_text, info_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)))
        font_info2 = get_game_font(24)
        info_text2 = font_info2.render("Placez les images dans « avatar_et_font/avatar »", True, WHITE)
        screen.blit(info_text2, info_text2.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 40)))

    retour_button = draw_retour_button(screen)
    unlock_all_button = _draw_unlock_all_button(screen) if has_locked else None

    valider_button = None
    if pending_avatar is not None and is_avatar_unlocked(pending_avatar, owned_avatars, account_index, all_unlocked=all_unlocked):
        valider_button = _draw_valider_button(screen, pygame.Rect(WINDOW_WIDTH - 120, WINDOW_HEIGHT - 60, 110, 50))

    if hovered_locked is not None:
        tip_rect, tip_avatar = hovered_locked
        _draw_unlock_hint_tooltip(screen, get_unlockable_avatar_hint(tip_avatar), tip_rect)

    return retour_button, avatar_rects, valider_button, unlock_all_button

def _avatar_id_matches(avatar_id, path):
    """Fait correspondre un ancien id (char_pacman, avatar1…) à un fichier du dossier."""
    if not avatar_id or not path:
        return False
    character = get_character_by_id(avatar_id)
    if not character:
        return False
    base = os.path.basename(path).lower()
    for p in character.get("paths") or []:
        if os.path.basename(p).lower() == base:
            return True
    return False

def _layout_avatar_row(rects, row_paths, current_y, small_size, spacing):
    """Ajoute une ligne centrée d'avatars à rects. Retourne le y suivant."""
    row_count = len(row_paths)
    if row_count <= 0:
        return current_y
    row_w = row_count * small_size + max(0, row_count - 1) * (spacing - small_size)
    start_x = max(10, (WINDOW_WIDTH - row_w) // 2)
    for col, path in enumerate(row_paths):
        rects[path] = pygame.Rect(start_x + col * spacing, current_y, small_size, small_size)
    return current_y + spacing

_avatar_menu_rects_cache = None

def get_avatar_menu_rects():
    """Même layout que draw_avatar_menu : libres d'abord, déblocables en dernière ligne."""
    global _avatar_menu_rects_cache
    if _avatar_menu_rects_cache is not None:
        return _avatar_menu_rects_cache
    small_size = 80
    img_y = 120
    spacing = 90
    items_per_row = 5
    avatar_files = [p for p in _scan_avatar_image_files() if _get_font_grid_surface(p) is not None]
    free_files = [p for p in avatar_files if not is_unlockable_avatar(p)]
    locked_files = [p for p in avatar_files if is_unlockable_avatar(p)]
    locked_files.sort(key=lambda p: UNLOCKABLE_AVATAR_ORDER.get(_avatar_file_basename(p), 999))

    rects = {}
    current_y = img_y
    idx = 0
    while idx < len(free_files):
        current_y = _layout_avatar_row(
            rects, free_files[idx:idx + items_per_row], current_y, small_size, spacing
        )
        idx += items_per_row
    idx = 0
    while idx < len(locked_files):
        current_y = _layout_avatar_row(
            rects, locked_files[idx:idx + items_per_row], current_y, small_size, spacing
        )
        idx += items_per_row
    _avatar_menu_rects_cache = rects
    return rects

def _draw_volume_slider(screen, label, value, y, font_label, font_val, mouse_pos=None):
    """Dessine un curseur de volume néon. Retourne (moins, plus, bar, knob)."""
    if mouse_pos is None:
        mouse_pos = pygame.mouse.get_pos()
    label_surf = font_label.render(label, True, (220, 235, 255))
    screen.blit(label_surf, (50, y))
    pct = int(round(value * 100))
    val_surf = font_val.render(f"{pct}%", True, (255, 220, 90))
    screen.blit(val_surf, (WINDOW_WIDTH - 80, y + 4))

    bar_x, bar_w = 50, WINDOW_WIDTH - 150
    bar_rect = pygame.Rect(bar_x, y + 28, bar_w, 16)
    # Rail
    pygame.draw.rect(screen, (12, 16, 28), bar_rect.move(0, 2), border_radius=8)
    track = pygame.Surface(bar_rect.size, pygame.SRCALPHA)
    pygame.draw.rect(track, (35, 48, 70, 240), track.get_rect(), border_radius=8)
    screen.blit(track, bar_rect.topleft)
    pygame.draw.rect(screen, (90, 160, 220), bar_rect, 2, border_radius=8)

    fill_w = max(0, int(bar_w * value))
    if fill_w > 0:
        fill_rect = pygame.Rect(bar_x, y + 28, fill_w, 16)
        fill_s = pygame.Surface(fill_rect.size, pygame.SRCALPHA)
        for row in range(fill_rect.h):
            k = row / max(1, fill_rect.h - 1)
            col = (
                int(20 + 20 * (1 - k)),
                int(150 + 50 * (1 - k)),
                int(230 + 20 * (1 - k)),
                235,
            )
            pygame.draw.line(fill_s, col, (0, row), (fill_rect.w, row))
        mask = pygame.Surface(fill_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=8)
        fill_s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(fill_s, fill_rect.topleft)

    # Poignée toujours visible (y compris à 0%)
    knob_x = bar_x + max(0, min(bar_w, fill_w))
    knob_r = 9
    hovered_knob = abs(mouse_pos[0] - knob_x) <= knob_r + 4 and abs(mouse_pos[1] - bar_rect.centery) <= knob_r + 6
    glow_r = knob_r + (4 if hovered_knob else 2)
    glow = pygame.Surface((glow_r * 4, glow_r * 4), pygame.SRCALPHA)
    pygame.draw.circle(glow, (120, 210, 255, 90 if hovered_knob else 55), (glow_r * 2, glow_r * 2), glow_r + 2)
    screen.blit(glow, glow.get_rect(center=(knob_x, bar_rect.centery)))
    pygame.draw.circle(screen, (180, 235, 255), (knob_x, bar_rect.centery), knob_r)
    pygame.draw.circle(screen, (255, 255, 255), (knob_x, bar_rect.centery), knob_r, 2)
    pygame.draw.circle(screen, (40, 90, 140), (knob_x, bar_rect.centery), 3)
    knob_rect = pygame.Rect(knob_x - knob_r - 6, bar_rect.centery - knob_r - 6, (knob_r + 6) * 2, (knob_r + 6) * 2)

    minus_rect = pygame.Rect(bar_x - 38, y + 22, 32, 28)
    plus_rect = pygame.Rect(bar_x + bar_w + 6, y + 22, 32, 28)
    draw_arcade_menu_button(
        screen, minus_rect, "−",
        fill=(150, 45, 55), accent=(255, 120, 130), font_size=26, radius=8, mouse_pos=mouse_pos,
    )
    draw_arcade_menu_button(
        screen, plus_rect, "+",
        fill=(35, 130, 70), accent=(100, 255, 160), font_size=26, radius=8, mouse_pos=mouse_pos,
    )
    return minus_rect, plus_rect, bar_rect, knob_rect

def draw_settings_menu(screen, settings, binding_action=None, layout_drag_kind=None):
    """Menu paramètres : son et contrôles (clavier ou photo mobile)."""
    from game.mobile_layout import draw_mobile_controls_photo, layout_from_settings

    _draw_page_background(screen, "settings")
    mouse_pos = pygame.mouse.get_pos()
    now = pygame.time.get_ticks() / 1000.0

    font_title = get_game_font(52)
    title = font_title.render("PARAMÈTRES", True, (190, 220, 255))
    title_shadow = font_title.render("PARAMÈTRES", True, (20, 40, 80))
    tr = title.get_rect(center=(WINDOW_WIDTH // 2, 52))
    screen.blit(title_shadow, tr.move(2, 2))
    screen.blit(title, tr)
    # Soulignement néon sous le titre
    underline_w = title.get_width() + 24
    uy = tr.bottom + 4
    pygame.draw.line(
        screen, (80, 190, 255),
        (WINDOW_WIDTH // 2 - underline_w // 2, uy),
        (WINDOW_WIDTH // 2 + underline_w // 2, uy),
        2,
    )
    pulse = 0.5 + 0.5 * math.sin(now * 2.2)
    pygame.draw.circle(screen, (120, 220, 255), (WINDOW_WIDTH // 2 - underline_w // 2, uy), int(3 + pulse))
    pygame.draw.circle(screen, (120, 220, 255), (WINDOW_WIDTH // 2 + underline_w // 2, uy), int(3 + pulse))

    font_section = get_game_font(30)
    font_row = get_game_font(26)
    font_val = get_game_font(24)

    sec_sound = font_section.render("Son", True, (80, 220, 255))
    screen.blit(sec_sound, sec_sound.get_rect(center=(WINDOW_WIDTH // 2, 95)))

    music_minus, music_plus, music_bar, music_knob = _draw_volume_slider(
        screen, "Volume musique", settings["music_volume"], 115, font_row, font_val, mouse_pos
    )
    sfx_minus, sfx_plus, sfx_bar, sfx_knob = _draw_volume_slider(
        screen, "Volume effets", settings["sfx_volume"], 175, font_row, font_val, mouse_pos
    )

    mobile = bool(settings.get("use_joystick"))
    sec_label = "Contrôles mobile" if mobile else "Contrôles"
    sec_ctrl = font_section.render(sec_label, True, (255, 200, 80))
    screen.blit(sec_ctrl, sec_ctrl.get_rect(center=(WINDOW_WIDTH // 2, 245)))

    control_bind_rects = {}
    preset_arrows = None
    preset_zqsd = None
    mobile_photo = None
    reset_btn = pygame.Rect(WINDOW_WIDTH - 150, WINDOW_HEIGHT - 52, 110, 36)

    if mobile:
        hint = get_game_font(20).render(
            "Glisser = déplacer · coin jaune gadget = taille",
            True,
            (200, 210, 230),
        )
        screen.blit(hint, hint.get_rect(center=(WINDOW_WIDTH // 2, 262)))
        mobile_photo = draw_mobile_controls_photo(
            screen, layout_from_settings(settings), selected=layout_drag_kind
        )
        draw_arcade_menu_button(
            screen, reset_btn, "Défaut",
            fill=(140, 55, 55), accent=(255, 150, 120), font_size=24, radius=9, mouse_pos=mouse_pos,
        )
    else:
        row_y = 280
        row_h = 38
        for action in CONTROL_ORDER:
            row_rect = pygame.Rect(40, row_y, WINDOW_WIDTH - 80, row_h)
            active = binding_action == action
            fill = (90, 70, 20) if active else (28, 36, 55)
            accent = (255, 220, 80) if active else (120, 190, 255)
            # Rangée style plaque néon
            pygame.draw.rect(screen, (0, 0, 0), row_rect.move(0, 2), border_radius=10)
            body = pygame.Surface(row_rect.size, pygame.SRCALPHA)
            top = tuple(min(255, c + 18) for c in fill)
            bot = tuple(max(0, c - 16) for c in fill)
            for yy in range(row_rect.h):
                k = yy / max(1, row_rect.h - 1)
                col = tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3))
                pygame.draw.line(body, (*col, 240), (0, yy), (row_rect.w, yy))
            mask = pygame.Surface(row_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=10)
            body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(body, row_rect.topleft)
            pygame.draw.rect(screen, accent, row_rect, 2 if active else 2, border_radius=10)
            if active:
                glow_a = int(50 + 40 * (0.5 + 0.5 * math.sin(now * 5)))
                glow = pygame.Surface((row_rect.w + 16, row_rect.h + 16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (*accent, glow_a), glow.get_rect().inflate(-4, -4), border_radius=12, width=3)
                screen.blit(glow, glow.get_rect(center=row_rect.center))

            label = CONTROL_LABELS[action]
            key_name = "Appuyez…" if active else key_display_name(settings["controls"].get(action))
            left = font_row.render(f"{label} :", True, WHITE)
            right = font_row.render(key_name, True, YELLOW if active else (180, 225, 255))
            screen.blit(left, (row_rect.x + 14, row_rect.centery - left.get_height() // 2))
            screen.blit(right, (row_rect.right - right.get_width() - 14, row_rect.centery - right.get_height() // 2))
            control_bind_rects[action] = row_rect
            row_y += row_h + 8

        preset_y = row_y + 10
        preset_arrows = pygame.Rect(40, preset_y, 124, 36)
        preset_zqsd = pygame.Rect(174, preset_y, 110, 36)
        reset_btn = pygame.Rect(WINDOW_WIDTH - 150, preset_y, 110, 36)
        draw_arcade_menu_button(
            screen, preset_arrows, "Flèches",
            fill=(45, 75, 150), accent=(120, 200, 255), font_size=24, radius=9, mouse_pos=mouse_pos,
        )
        draw_arcade_menu_button(
            screen, preset_zqsd, "ZQSD",
            fill=(45, 75, 150), accent=(120, 200, 255), font_size=24, radius=9, mouse_pos=mouse_pos,
        )
        draw_arcade_menu_button(
            screen, reset_btn, "Défaut",
            fill=(140, 55, 55), accent=(255, 150, 120), font_size=24, radius=9, mouse_pos=mouse_pos,
        )

    retour_button = draw_retour_button(screen)

    return {
        "retour": retour_button,
        "music_minus": music_minus,
        "music_plus": music_plus,
        "music_bar": music_bar,
        "music_knob": music_knob,
        "sfx_minus": sfx_minus,
        "sfx_plus": sfx_plus,
        "sfx_bar": sfx_bar,
        "sfx_knob": sfx_knob,
        "control_bind_rects": control_bind_rects,
        "preset_arrows": preset_arrows,
        "preset_zqsd": preset_zqsd,
        "reset": reset_btn,
        "mobile_photo": mobile_photo,
        "mobile_mode": mobile,
    }

def draw_music_listener_menu(screen, current_track=None):
    """Menu pour écouter les musiques du jeu."""
    _draw_music_listener_background(screen, playing=current_track is not None)
    retour_button = draw_retour_button(screen)

    title = get_game_font(40).render("MUSIQUE", True, (160, 220, 255))
    screen.blit(title, title.get_rect(centerx=WINDOW_WIDTH // 2, top=16))

    track_buttons = {}
    cols = 2
    btn_w, btn_h = 240, 42
    gap_x, gap_y = 16, 10
    grid_w = cols * btn_w + (cols - 1) * gap_x
    start_x = WINDOW_WIDTH // 2 - grid_w // 2
    start_y = 96
    rows = (len(ALL_TRACKS) + cols - 1) // cols
    grid_h = rows * btn_h + (rows - 1) * gap_y
    panel = pygame.Surface((grid_w + 28, grid_h + 24), pygame.SRCALPHA)
    panel.fill((8, 10, 24, 150))
    screen.blit(panel, (start_x - 14, start_y - 12))
    pygame.draw.rect(
        screen, (80, 140, 210),
        pygame.Rect(start_x - 14, start_y - 12, grid_w + 28, grid_h + 24),
        2, border_radius=14,
    )
    for i, track in enumerate(ALL_TRACKS):
        col, row = i % cols, i // cols
        rect = pygame.Rect(start_x + col * (btn_w + gap_x), start_y + row * (btn_h + gap_y), btn_w, btn_h)
        playing = current_track == track
        pygame.draw.rect(screen, (50, 110, 70) if playing else (40, 50, 80), rect, border_radius=10)
        pygame.draw.rect(screen, YELLOW if playing else (120, 160, 220), rect, 2, border_radius=10)
        label = TRACK_LABELS.get(track, track)
        text = get_game_font(24).render(label, True, WHITE)
        if playing:
            # Triangle play dessiné (▶ Unicode → rectangle)
            tw = text.get_width()
            tx = rect.centerx - (tw + 18) // 2
            ty = rect.centery
            pygame.draw.polygon(screen, YELLOW, (
                (tx, ty - 8),
                (tx, ty + 8),
                (tx + 12, ty),
            ))
            screen.blit(text, text.get_rect(midleft=(tx + 18, ty)))
        else:
            screen.blit(text, text.get_rect(center=rect.center))
        track_buttons[track] = rect
    return {"retour": retour_button, "tracks": track_buttons}

def _draw_theme_card(screen, rect, theme_id, label, color, unlocked, selected):
    """Carte de thème : fond teinté, gemme, nom."""
    t = pygame.time.get_ticks() / 1000.0
    bg = (24, 16, 36) if unlocked else (16, 16, 20)
    if selected:
        pulse = 0.5 + 0.5 * math.sin(t * 4)
        bg = tuple(min(255, int(color[i] * (0.28 + 0.12 * pulse) + 18)) for i in range(3))
    pygame.draw.rect(screen, bg, rect, border_radius=14)
    wash = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    tint = (*color, 90 if unlocked else 24)
    pygame.draw.rect(wash, tint, (0, 0, 16, rect.height), border_radius=8)
    if unlocked:
        pygame.draw.line(wash, (*_theme_lighten(color, 60), 50), (18, 6), (rect.width - 18, 6), 2)
    screen.blit(wash, rect.topleft)
    border = (255, 236, 170) if selected else (color if unlocked else (58, 58, 66))
    pygame.draw.rect(screen, border, rect, 3 if selected else 1, border_radius=14)

    text_col = WHITE if unlocked else (115, 115, 124)
    surf = None
    for size in (30, 26, 22):
        surf = pygame.font.Font(None, size).render(label, True, text_col)
        if surf.get_width() <= rect.width - 86:
            break
    screen.blit(surf, (rect.x + 22, rect.centery - surf.get_height() // 2))

    gem = (rect.right - 30, rect.centery)
    if unlocked:
        _draw_theme_star(screen, gem[0], gem[1], 13, color)
        _draw_theme_star(screen, gem[0], gem[1], 7, _theme_lighten(color, 80))
        if selected:
            pygame.draw.circle(screen, (255, 245, 200), gem, 16, 1)
    else:
        pygame.draw.rect(screen, (80, 80, 88), (gem[0] - 8, gem[1] - 3, 16, 12), border_radius=2)
        pygame.draw.arc(screen, (150, 150, 160), (gem[0] - 6, gem[1] - 12, 12, 12), 0, math.pi, 2)

def draw_perso_menu(screen, player_name="", selected_avatar=None, selected_font=None,
                    trophy_count=0, jeton_poche=0, crown_poche=0, gemme_poche=0,
                    ranked_stats=None, login_streak=0, ghosts_killed=0,
                    character_theme=None, show_themes=False):
    """Page Perso. show_themes : photo en haut, cartes de thèmes, sans les stats."""
    _draw_page_background(screen, "perso")
    retour_button = draw_retour_button(screen)
    ranked_stats = ranked_stats or {}
    shown_theme = resolve_character_theme(character_theme, ranked_stats, trophy_count)
    name = player_name or "Sans nom"
    circle_x = WINDOW_WIDTH // 2
    theme_hits = []

    if show_themes:
        title = pygame.font.Font(None, 48).render("THÈME", True, YELLOW)
        circle_radius = 46
        circle_y = 102
        blit_profile_badge(
            screen, circle_x, circle_y, circle_radius,
            selected_font, selected_avatar, WHITE, 3,
        )
        draw_character_theme(screen, circle_x, circle_y, circle_radius + 6, shown_theme)
        screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 36)))
        name_surf = render_fitted_name(name, WHITE, max_width=WINDOW_WIDTH - 80, max_size=32, min_size=16)
        screen.blit(name_surf, name_surf.get_rect(center=(circle_x, circle_y + circle_radius + 18)))

        choices = character_theme_choices()
        cols = 2
        margin = 16
        gap = 10
        card_w = (WINDOW_WIDTH - margin * 2 - gap) // cols
        card_h = 52
        top = 190
        for i, (tid, label, color) in enumerate(choices):
            col = i % cols
            row = i // cols
            rect = pygame.Rect(margin + col * (card_w + gap), top + row * (card_h + 8), card_w, card_h)
            unlocked = theme_is_unlocked(tid, ranked_stats, trophy_count)
            selected = shown_theme == tid
            _draw_theme_card(screen, rect, tid, label, color, unlocked, selected)
            theme_hits.append((tid, rect))
        btn_label = "INFOS"
        btn_fill = (70, 50, 110)
    else:
        title = pygame.font.Font(None, 56).render("PERSO", True, YELLOW)
        screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 42)))
        circle_radius = 58
        circle_y = 128
        blit_profile_badge(
            screen, circle_x, circle_y, circle_radius,
            selected_font, selected_avatar, WHITE, 3,
        )
        draw_character_theme(screen, circle_x, circle_y, circle_radius - 8, shown_theme)
        name_surf = render_fitted_name(name, WHITE, max_width=WINDOW_WIDTH - 80, max_size=36, min_size=16)
        screen.blit(name_surf, name_surf.get_rect(center=(circle_x, circle_y + circle_radius + 16)))

        panel = pygame.Rect(40, 248, WINDOW_WIDTH - 80, 292)
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((12, 8, 18, 160))
        screen.blit(panel_surf, panel.topleft)
        pygame.draw.rect(screen, (255, 140, 180), panel, 2, border_radius=14)

        tier = get_tier_info(ranked_stats.get("lp", 0))
        rows = (
            ("Trophées", f"{trophy_count}/{TOTAL_TROPHY_COUNT}", YELLOW),
            ("Rang classé", f"{tier['label']}  ({ranked_stats.get('lp', 0)} LP)", tier["color"]),
            ("Série", f"{login_streak} jour{'s' if login_streak != 1 else ''}", (255, 160, 60)),
            ("Fantômes tués", str(ghosts_killed), (255, 90, 90)),
            ("Pacoins", str(jeton_poche), YELLOW),
            ("Couronnes", str(crown_poche), (255, 215, 0)),
            ("Gemmes", str(gemme_poche), (0, 255, 255)),
        )
        font_label = pygame.font.Font(None, 30)
        font_value = pygame.font.Font(None, 30)
        for i, (label, value, color) in enumerate(rows):
            y = panel.y + 14 + i * 38
            screen.blit(font_label.render(label, True, (210, 200, 220)), (panel.x + 18, y))
            val = font_value.render(value, True, color)
            screen.blit(val, (panel.right - 18 - val.get_width(), y))
        btn_label = "THÈME"
        btn_fill = (120, 60, 190)

    theme_button = pygame.Rect(WINDOW_WIDTH // 2 - 110, WINDOW_HEIGHT - 58, 220, 44)
    pygame.draw.rect(screen, btn_fill, theme_button, border_radius=12)
    pygame.draw.rect(screen, (255, 220, 120), theme_button, 2, border_radius=12)
    btn_surf = pygame.font.Font(None, 32).render(btn_label, True, WHITE)
    screen.blit(btn_surf, btn_surf.get_rect(center=theme_button.center))

    return {"retour": retour_button, "themes": theme_hits, "theme_button": theme_button}
