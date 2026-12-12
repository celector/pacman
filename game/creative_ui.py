"""Écrans et interfaces du mode créatif."""

import math
import pygame

from game.constants import (
    BLACK,
    BLUE,
    CELL_SIZE,
    DARK_BLUE,
    GRID_HEIGHT,
    GRID_WIDTH,
    MUNCHER_TEAL,
    RED,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_hunter_body,
    draw_muncher_body,
    hunter_display_color,
)
from game.assets import draw_heart, draw_retour_button, get_game_font
from game.backgrounds import _draw_page_background
from game.entities import ghost_ai_mode_for_color, normalize_ghost_color, validate_ghost_custom_path
from game.creative_data import (
    CREATIVE_GHOST_ORANGE,
    CREATIVE_GHOST_PALETTE,
    CREATIVE_GHOST_PINK,
    CREATIVE_LEVELS_PANEL_W,
    CREATIVE_LEVEL_NAME_MAX,
    CREATIVE_RETOUR_RECT,
    CREATIVE_TILE_COLORS,
    CREATIVE_TILE_DOT,
    CREATIVE_TILE_EXIT,
    CREATIVE_TILE_PACGOMME,
    CREATIVE_TILE_PATH,
    CREATIVE_TILE_WALL,
    CREATIVE_TOOLS_PANEL_W,
    CREATIVE_TOOLS_TAB_W,
    CREATIVE_TOOL_GHOST_BLUE,
    CREATIVE_TOOL_GHOST_ORANGE,
    CREATIVE_TOOL_GHOST_PINK,
    CREATIVE_TOOL_GHOST_RED,
    CREATIVE_TOOL_SPAWN,
    GHOST_COLOR_NAMES,
    GHOST_MOVE_MODES,
    _creative_account_key,
    count_creator_subscribers,
    filter_published_maps,
    find_creative_spawn,
    get_community_follows,
    get_community_likes,
    get_default_creative_maze,
    get_published_map_stats,
    get_world_stats_map_layout,
    is_following_creator,
    list_followed_creators,
    list_published_creative_maps,
    render_creative_maze_preview,
    sanitize_creative_level_name,
    validate_creative_gravity,
)

def draw_creative_menu(screen):
    """Dessine le menu du mode créatif"""
    _draw_page_background(screen, "creative")

    font_title = pygame.font.Font(None, 72)
    title_text = font_title.render("CRÉATIF", True, (0, 220, 160))
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH // 2, 80))
    screen.blit(title_text, title_rect)

    font_sub = pygame.font.Font(None, 28)
    subtitle = font_sub.render("Crée et joue tes propres labyrinthes", True, (140, 220, 190))
    screen.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 130)))

    retour_button = draw_retour_button(screen)

    font_button = pygame.font.Font(None, 34)
    button_width = 340
    button_height = 58
    cx = WINDOW_WIDTH // 2 - button_width // 2
    editeur_button = pygame.Rect(cx, 230, button_width, button_height)
    play_button = pygame.Rect(cx, 320, button_width, button_height)

    for rect, label, color in (
        (editeur_button, "ÉDITER NIVEAU", (0, 180, 140)),
        (play_button, "MAPS DE LA COMMUNAUTÉ", (255, 150, 60)),
    ):
        pygame.draw.rect(screen, color, rect, border_radius=10)
        pygame.draw.rect(screen, WHITE, rect, 3, border_radius=10)
        text = font_button.render(label, True, WHITE)
        screen.blit(text, text.get_rect(center=rect.center))

    return {
        "retour": retour_button,
        "editeur": editeur_button,
        "jouer": play_button,
    }

def _draw_star_icon(screen, cx, cy, size=9, color=WHITE):
    """Étoile 5 branches (évite le glyphe ★ → rectangle)."""
    outer = size
    inner = size * 0.4
    points = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = outer if i % 2 == 0 else inner
        points.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    pygame.draw.polygon(screen, color, points)

def _draw_plus_icon(screen, cx, cy, size=8, color=WHITE):
    """Petit + pour s'abonner."""
    pygame.draw.line(screen, color, (cx - size, cy), (cx + size, cy), 3)
    pygame.draw.line(screen, color, (cx, cy - size), (cx, cy + size), 3)

def _draw_dislike_icon(screen, cx, cy, color=WHITE):
    """Pouce vers le bas."""
    pygame.draw.circle(screen, color, (int(cx), int(cy) - 6), 5)
    pygame.draw.line(screen, color, (cx, cy - 1), (cx, cy + 8), 3)
    pygame.draw.line(screen, color, (cx, cy + 8), (cx + 7, cy + 4), 3)

def draw_creative_download_page(
    screen, status_message="", published_maps=None, scroll_offset=0,
    account_index=None, filter_author=None, search_text="", search_focus=False,
):
    """Catalogue des maps publiées : aperçu, likes, abonnements, recherche, classement."""
    if published_maps is None:
        published_maps = list_published_creative_maps()
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title = get_game_font(36).render("MAPS DE LA COMMUNAUTÉ", True, (255, 180, 80))
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 42)))

    # Barre des créateurs suivis
    followed = list_followed_creators(account_index)
    creator_buttons = []
    chip_y = 70
    chip_h = 26
    chip_x = 16
    font_chip = get_game_font(22)
    tous_label = "Tous"
    tous_surf = font_chip.render(tous_label, True, WHITE)
    tous_w = max(56, tous_surf.get_width() + 20)
    tous_rect = pygame.Rect(chip_x, chip_y, tous_w, chip_h)
    active_all = not filter_author
    pygame.draw.rect(screen, (50, 120, 200) if active_all else (40, 50, 70), tous_rect, border_radius=14)
    pygame.draw.rect(screen, WHITE if active_all else (120, 140, 170), tous_rect, 2, border_radius=14)
    screen.blit(tous_surf, tous_surf.get_rect(center=tous_rect.center))
    creator_buttons.append((tous_rect, None))
    chip_x = tous_rect.right + 8
    for creator in followed:
        label = (creator.get("author") or "?")[:12]
        label_surf = font_chip.render(label, True, WHITE)
        w = max(60, label_surf.get_width() + 20)
        if chip_x + w > WINDOW_WIDTH - 16:
            break
        rect = pygame.Rect(chip_x, chip_y, w, chip_h)
        active = filter_author == creator.get("author_account")
        pygame.draw.rect(screen, (180, 100, 40) if active else (55, 45, 35), rect, border_radius=14)
        pygame.draw.rect(screen, (255, 180, 80) if active else (160, 130, 90), rect, 2, border_radius=14)
        screen.blit(label_surf, label_surf.get_rect(center=rect.center))
        creator_buttons.append((rect, creator.get("author_account")))
        chip_x = rect.right + 8

    # Barre de recherche (nom ou créateur)
    search_rect = pygame.Rect(WINDOW_WIDTH // 2 - 220, 102, 440, 34)
    pygame.draw.rect(screen, WHITE, search_rect, border_radius=8)
    border_col = YELLOW if search_focus else (100, 180, 255)
    pygame.draw.rect(screen, border_col, search_rect, 2, border_radius=8)
    shown = search_text or ""
    placeholder = "Rechercher nom ou créateur…"
    font_search = get_game_font(26)
    if shown:
        search_surf = font_search.render(shown, True, BLACK)
    else:
        search_surf = font_search.render(placeholder, True, (140, 140, 150))
    screen.blit(search_surf, (search_rect.x + 10, search_rect.y + 7))
    if search_focus and (pygame.time.get_ticks() // 400) % 2 == 0:
        caret_x = search_rect.x + 10 + (font_search.size(shown)[0] if shown else 0)
        pygame.draw.line(
            screen, BLACK,
            (caret_x, search_rect.y + 6),
            (caret_x, search_rect.bottom - 6),
            2,
        )

    published_maps = filter_published_maps(
        published_maps, search_text=search_text, filter_author=filter_author
    )

    list_top = 146
    clip_h = WINDOW_HEIGHT - list_top - 70
    preview_size = 56
    btn_h, gap = 64, 8
    col_w = min(560, WINDOW_WIDTH - 40)
    left_x = WINDOW_WIDTH // 2 - col_w // 2
    prev_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, list_top, WINDOW_WIDTH, clip_h))

    map_buttons = []
    like_buttons = []
    dislike_buttons = []
    follow_buttons = []
    y = list_top - scroll_offset
    my_likes = set(get_community_likes(account_index))
    my_key = _creative_account_key(account_index)
    if not published_maps:
        if (search_text or "").strip():
            empty_msg = "Aucun résultat"
        elif filter_author:
            empty_msg = "Aucune map de ce créateur"
        else:
            empty_msg = "Aucune map publiée pour l'instant"
        empty = get_game_font(26).render(empty_msg, True, (150, 150, 160))
        screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, list_top + 50)))
    font_name = get_game_font(28)
    font_meta = get_game_font(18)
    followed_ids = set(get_community_follows(account_index))
    action = 36
    for entry in published_maps:
        rect = pygame.Rect(left_x, y, col_w, btn_h)
        liked = entry["id"] in my_likes or my_key in (entry.get("likes") or [])
        disliked = my_key in (entry.get("dislikes") or [])
        author_key = str(entry.get("author_account") or "")
        following = author_key in followed_ids
        x_right = rect.right - 8
        follow_rect = None
        if author_key and author_key != my_key:
            follow_rect = pygame.Rect(x_right - action, rect.y + 14, action, action)
            x_right = follow_rect.left - 6
        dislike_rect = pygame.Rect(x_right - action, rect.y + 14, action, action)
        x_right = dislike_rect.left - 6
        like_rect = pygame.Rect(x_right - action, rect.y + 14, action, action)
        visible = rect.bottom >= list_top and rect.top <= list_top + clip_h
        if visible:
            map_buttons.append((rect, entry["id"]))
            like_buttons.append((like_rect, entry["id"]))
            dislike_buttons.append((dislike_rect, entry["id"]))
            if follow_rect:
                follow_buttons.append((follow_rect, author_key))
            pygame.draw.rect(screen, (48, 36, 24), rect, border_radius=10)
            pygame.draw.rect(screen, (255, 170, 80), rect, 2, border_radius=10)
            preview = render_creative_maze_preview(entry.get("floors"), preview_size)
            screen.blit(preview, (rect.x + 6, rect.y + (btn_h - preview_size) // 2))
            text_x = rect.x + 6 + preview_size + 10
            label = entry["name"]
            max_name_w = like_rect.left - text_x - 8
            if max_name_w > 8 and font_name.size(label)[0] > max_name_w:
                cut = label
                while cut and font_name.size(cut + "…")[0] > max_name_w:
                    cut = cut[:-1]
                label = (cut or label[:1]) + "…"
            name_surf = font_name.render(label, True, WHITE)
            screen.blit(name_surf, (text_x, rect.y + 8))
            meta_left = f"par {entry.get('author') or 'Anonyme'}"
            meta_surf = font_meta.render(meta_left, True, (230, 200, 160))
            screen.blit(meta_surf, (text_x, rect.y + 36))
            heart_x = text_x + meta_surf.get_width() + 8
            if heart_x + 36 < like_rect.left:
                draw_heart(screen, heart_x, rect.y + 44, size=9, color=(255, 120, 160))
                count_surf = font_meta.render(str(entry.get("like_count", 0)), True, (230, 200, 160))
                screen.blit(count_surf, (heart_x + 10, rect.y + 36))
            if follow_rect:
                pygame.draw.rect(
                    screen, (140, 80, 30) if following else (50, 70, 90),
                    follow_rect, border_radius=8,
                )
                pygame.draw.rect(screen, (255, 180, 80), follow_rect, 2, border_radius=8)
                if following:
                    _draw_star_icon(screen, follow_rect.centerx, follow_rect.centery, size=8, color=(255, 220, 100))
                else:
                    _draw_plus_icon(screen, follow_rect.centerx, follow_rect.centery, size=7, color=WHITE)
            pygame.draw.rect(
                screen, (160, 50, 80) if liked else (50, 70, 90),
                like_rect, border_radius=8,
            )
            pygame.draw.rect(screen, (255, 120, 160) if liked else (180, 180, 200), like_rect, 2, border_radius=8)
            draw_heart(
                screen, like_rect.centerx, like_rect.centery,
                size=12, color=WHITE if liked else (200, 200, 210),
            )
            pygame.draw.rect(
                screen, (70, 80, 110) if disliked else (50, 70, 90),
                dislike_rect, border_radius=8,
            )
            pygame.draw.rect(screen, (160, 180, 220) if disliked else (180, 180, 200), dislike_rect, 2, border_radius=8)
            _draw_dislike_icon(
                screen, dislike_rect.centerx, dislike_rect.centery,
                WHITE if disliked else (190, 200, 220),
            )
        y += btn_h + gap
    screen.set_clip(prev_clip)
    content_height = max(0, y + scroll_offset - list_top)

    if status_message:
        low = status_message.lower()
        ok = any(w in low for w in ("ajoutée", "téléchargée", "likée", "dislikée", "abonné", "communauté", "lancée"))
        color = (80, 230, 140) if ok else (255, 120, 120)
        status = get_game_font(24).render(status_message, True, color)
        screen.blit(status, status.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 28)))

    return {
        "retour": retour_button,
        "maps": map_buttons,
        "likes": like_buttons,
        "dislikes": dislike_buttons,
        "follows": follow_buttons,
        "creators": creator_buttons,
        "search": search_rect,
        "content_h": content_height,
        "clip_h": clip_h,
    }

def draw_creative_play_map_page(screen, map_entries=None, scroll_offset=0, account_index=None):
    """Liste des maps téléchargées : jouer, liker, s'abonner, supprimer."""
    if map_entries is None:
        map_entries = []
    # Compat: liste de noms -> entrées
    if map_entries and isinstance(map_entries[0], str):
        map_entries = [{"name": n, "published_id": "", "author": "", "author_account": ""} for n in map_entries]
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title = pygame.font.Font(None, 42).render("MAPS DE LA COMMUNAUTÉ", True, (255, 180, 80))
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 70)))

    list_top = 120
    clip_h = WINDOW_HEIGHT - list_top - 24
    btn_h, gap = 56, 10
    del_w, act_w = 44, 44
    row_w = min(520, WINDOW_WIDTH - 40)
    name_w = row_w - del_w - act_w * 2 - 16
    left_x = WINDOW_WIDTH // 2 - row_w // 2
    prev_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, list_top, WINDOW_WIDTH, clip_h))

    map_buttons = []
    delete_buttons = []
    like_buttons = []
    follow_buttons = []
    y = list_top - scroll_offset
    if not map_entries:
        empty = pygame.font.Font(None, 26).render(
            "Aucune map téléchargée — va dans Télécharger", True, (150, 150, 160)
        )
        screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, list_top + 40)))
    font_name = pygame.font.Font(None, 28)
    font_meta = pygame.font.Font(None, 18)
    font_btn = pygame.font.Font(None, 22)
    my_key = _creative_account_key(account_index)
    my_likes = set(get_community_likes(account_index))
    for entry in map_entries:
        name = entry.get("name") or ""
        pub_id = entry.get("published_id") or ""
        author_acc = entry.get("author_account") or ""
        name_rect = pygame.Rect(left_x, y, name_w, btn_h)
        like_rect = pygame.Rect(left_x + name_w + 4, y + 6, act_w, btn_h - 12)
        follow_rect = pygame.Rect(like_rect.right + 4, y + 6, act_w, btn_h - 12)
        del_rect = pygame.Rect(follow_rect.right + 4, y, del_w, btn_h)
        map_buttons.append((name_rect, name))
        delete_buttons.append((del_rect, name))
        if pub_id:
            like_buttons.append((like_rect, pub_id))
        if author_acc and author_acc != my_key:
            follow_buttons.append((follow_rect, author_acc))
        if name_rect.bottom >= list_top and name_rect.top <= list_top + clip_h:
            pygame.draw.rect(screen, (90, 70, 40), name_rect, border_radius=10)
            pygame.draw.rect(screen, (255, 180, 80), name_rect, 2, border_radius=10)
            label = font_name.render(name, True, WHITE)
            screen.blit(label, (name_rect.x + 12, name_rect.y + 8))
            author = entry.get("author") or ""
            if author:
                meta = font_meta.render(f"par {author}", True, (220, 190, 140))
                screen.blit(meta, (name_rect.x + 12, name_rect.y + 32))
            liked = bool(pub_id and pub_id in my_likes)
            pygame.draw.rect(screen, (160, 50, 80) if liked else (70, 55, 40), like_rect, border_radius=8)
            pygame.draw.rect(screen, WHITE, like_rect, 2, border_radius=8)
            draw_heart(
                screen, like_rect.centerx, like_rect.centery,
                size=14, color=WHITE if liked else (220, 200, 180),
            )
            following = is_following_creator(account_index, author_acc)
            if author_acc and author_acc != my_key:
                pygame.draw.rect(screen, (140, 80, 30) if following else (70, 55, 40), follow_rect, border_radius=8)
                pygame.draw.rect(screen, WHITE, follow_rect, 2, border_radius=8)
                if following:
                    _draw_star_icon(screen, follow_rect.centerx, follow_rect.centery, size=9, color=(255, 220, 100))
                else:
                    _draw_plus_icon(screen, follow_rect.centerx, follow_rect.centery, size=8, color=WHITE)
            else:
                pygame.draw.rect(screen, (50, 45, 40), follow_rect, border_radius=8)
            pygame.draw.rect(screen, (160, 45, 45), del_rect, border_radius=10)
            pygame.draw.rect(screen, WHITE, del_rect, 2, border_radius=10)
            x_surf = pygame.font.Font(None, 36).render("×", True, WHITE)
            screen.blit(x_surf, x_surf.get_rect(center=del_rect.center))
        y += btn_h + gap
    screen.set_clip(prev_clip)
    content_height = max(0, y + scroll_offset - list_top)
    return {
        "retour": retour_button,
        "maps": map_buttons,
        "delete": delete_buttons,
        "likes": like_buttons,
        "follows": follow_buttons,
        "content_h": content_height,
        "clip_h": clip_h,
    }

def draw_creative_edit_select_page(screen, map_names, scroll_offset=0, account_index=None):
    """Choix d'une map à éditer, ou création d'une nouvelle."""
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title = pygame.font.Font(None, 48).render("ÉDITER UNE MAP", True, (0, 220, 160))
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 56)))

    # Total abonnés du créateur
    subscribers = count_creator_subscribers(account_index)
    sub_label = f"{subscribers} abonné{'s' if subscribers != 1 else ''}"
    font_sub = pygame.font.Font(None, 26)
    sub_surf = font_sub.render(sub_label, True, (255, 200, 100))
    sub_x = WINDOW_WIDTH // 2 - sub_surf.get_width() // 2 + 12
    _draw_star_icon(screen, sub_x - 14, 90, size=8, color=(255, 200, 100))
    screen.blit(sub_surf, (sub_x, 80))

    new_button = pygame.Rect(WINDOW_WIDTH // 2 - 160, 112, 320, 48)
    pygame.draw.rect(screen, (0, 180, 140), new_button, border_radius=10)
    pygame.draw.rect(screen, WHITE, new_button, 3, border_radius=10)
    new_label = pygame.font.Font(None, 32).render("NOUVELLE MAP", True, WHITE)
    screen.blit(new_label, new_label.get_rect(center=new_button.center))

    list_top = 175
    clip_h = WINDOW_HEIGHT - list_top - 24
    btn_h, gap = 52, 10
    action_w = 48
    row_w = min(440, WINDOW_WIDTH - 40)
    name_w = row_w - action_w - 8
    left_x = WINDOW_WIDTH // 2 - row_w // 2
    prev_clip = screen.get_clip()
    screen.set_clip(pygame.Rect(0, list_top, WINDOW_WIDTH, clip_h))

    map_buttons = []
    action_buttons = []
    y = list_top - scroll_offset
    if not map_names:
        empty = pygame.font.Font(None, 26).render("Aucune map créée — crées-en une !", True, (150, 150, 160))
        screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, list_top + 40)))
    font_name = pygame.font.Font(None, 30)
    font_meta = pygame.font.Font(None, 20)
    for name in map_names:
        name_rect = pygame.Rect(left_x, y, name_w, btn_h)
        action_rect = pygame.Rect(left_x + name_w + 8, y, action_w, btn_h)
        map_buttons.append((name_rect, name))
        action_buttons.append((action_rect, name))
        stats = get_published_map_stats(name, account_index)
        if name_rect.bottom >= list_top and name_rect.top <= list_top + clip_h:
            pygame.draw.rect(screen, (30, 80, 70), name_rect, border_radius=10)
            pygame.draw.rect(screen, (80, 230, 170), name_rect, 2, border_radius=10)
            label = font_name.render(name, True, WHITE)
            screen.blit(label, (name_rect.x + 14, name_rect.y + 8 if stats else name_rect.centery - label.get_height() // 2))
            if stats:
                like_n = stats["like_count"]
                draw_heart(screen, name_rect.x + 22, name_rect.y + 38, size=10, color=(255, 120, 160))
                like_surf = font_meta.render(str(like_n), True, (200, 220, 210))
                screen.blit(like_surf, (name_rect.x + 34, name_rect.y + 30))
            pygame.draw.rect(screen, (70, 70, 100), action_rect, border_radius=10)
            pygame.draw.rect(screen, WHITE, action_rect, 2, border_radius=10)
            dots = pygame.font.Font(None, 36).render("···", True, WHITE)
            screen.blit(dots, dots.get_rect(center=action_rect.center))
        y += btn_h + gap
    screen.set_clip(prev_clip)
    content_height = max(0, y + scroll_offset - list_top)
    return {
        "retour": retour_button,
        "nouvelle": new_button,
        "maps": map_buttons,
        "actions": action_buttons,
        "content_h": content_height,
        "clip_h": clip_h,
    }

def draw_creative_map_manage_dialog(screen, map_name, mode="menu", rename_text="", is_published=False, like_count=0):
    """Dialogue gérer une map : menu, renommer, publier/dépublier ou confirmer suppression."""
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    overlay.set_alpha(180)
    overlay.fill(BLACK)
    screen.blit(overlay, (0, 0))

    dialog_w, dialog_h = 460, 320
    dialog = pygame.Rect(
        (WINDOW_WIDTH - dialog_w) // 2,
        (WINDOW_HEIGHT - dialog_h) // 2,
        dialog_w,
        dialog_h,
    )
    pygame.draw.rect(screen, (40, 45, 55), dialog, border_radius=12)
    pygame.draw.rect(screen, (80, 230, 170), dialog, 3, border_radius=12)

    title = pygame.font.Font(None, 36).render(map_name or "Map", True, YELLOW)
    screen.blit(title, title.get_rect(centerx=dialog.centerx, top=dialog.y + 18))
    menu_top = dialog.y + 58
    if is_published and mode == "menu":
        draw_heart(screen, dialog.centerx - 18, dialog.y + 52, size=11, color=(255, 120, 160))
        like_surf = pygame.font.Font(None, 24).render(str(int(like_count or 0)), True, (220, 200, 210))
        screen.blit(like_surf, (dialog.centerx - 4, dialog.y + 42))
        menu_top = dialog.y + 72

    if mode == "menu":
        question = pygame.font.Font(None, 28).render("Que veux-tu faire ?", True, WHITE)
        screen.blit(question, question.get_rect(centerx=dialog.centerx, top=menu_top))
        rename_btn = pygame.Rect(dialog.centerx - 150, menu_top + 36, 300, 40)
        publish_btn = pygame.Rect(dialog.centerx - 150, menu_top + 84, 300, 40)
        delete_btn = pygame.Rect(dialog.centerx - 150, menu_top + 132, 300, 40)
        cancel_btn = pygame.Rect(dialog.centerx - 70, dialog.bottom - 46, 140, 34)
        pygame.draw.rect(screen, (60, 120, 220), rename_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, rename_btn, 2, border_radius=8)
        pub_color = (180, 90, 40) if is_published else (40, 150, 100)
        pygame.draw.rect(screen, pub_color, publish_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, publish_btn, 2, border_radius=8)
        pygame.draw.rect(screen, (180, 50, 50), delete_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, delete_btn, 2, border_radius=8)
        pygame.draw.rect(screen, (80, 80, 90), cancel_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, cancel_btn, 2, border_radius=8)
        font_btn = pygame.font.Font(None, 30)
        publish_label = "DÉPUBLIER" if is_published else "PUBLIER"
        for rect, label in (
            (rename_btn, "RENOMMER"),
            (publish_btn, publish_label),
            (delete_btn, "SUPPRIMER"),
            (cancel_btn, "ANNULER"),
        ):
            text = font_btn.render(label, True, WHITE)
            screen.blit(text, text.get_rect(center=rect.center))
        return {
            "renommer": rename_btn,
            "publier": None if is_published else publish_btn,
            "depublier": publish_btn if is_published else None,
            "supprimer": delete_btn,
            "annuler": cancel_btn,
            "confirmer": None,
            "input": None,
        }

    if mode == "rename":
        hint = pygame.font.Font(None, 26).render("Nouveau nom", True, (180, 180, 190))
        screen.blit(hint, hint.get_rect(centerx=dialog.centerx, top=dialog.y + 58))
        input_rect = pygame.Rect(dialog.x + 40, dialog.y + 95, dialog_w - 80, 46)
        pygame.draw.rect(screen, WHITE, input_rect, border_radius=8)
        pygame.draw.rect(screen, YELLOW, input_rect, 2, border_radius=8)
        shown = rename_text or ""
        text_surf = pygame.font.Font(None, 30).render(shown, True, BLACK)
        screen.blit(text_surf, (input_rect.x + 10, input_rect.y + 10))
        if (pygame.time.get_ticks() // 400) % 2 == 0:
            cx = input_rect.x + 10 + text_surf.get_width()
            pygame.draw.line(screen, BLACK, (cx, input_rect.y + 8), (cx, input_rect.bottom - 8), 2)
        confirm_btn = pygame.Rect(dialog.centerx + 10, dialog.y + 170, 140, 42)
        cancel_btn = pygame.Rect(dialog.centerx - 150, dialog.y + 170, 140, 42)
        can = bool(sanitize_creative_level_name(shown))
        pygame.draw.rect(screen, (40, 140, 70) if can else (70, 70, 80), confirm_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, confirm_btn, 2, border_radius=8)
        pygame.draw.rect(screen, (80, 80, 90), cancel_btn, border_radius=8)
        pygame.draw.rect(screen, WHITE, cancel_btn, 2, border_radius=8)
        font_btn = pygame.font.Font(None, 28)
        ok_surf = font_btn.render("OK", True, WHITE)
        cancel_surf = font_btn.render("ANNULER", True, WHITE)
        screen.blit(ok_surf, ok_surf.get_rect(center=confirm_btn.center))
        screen.blit(cancel_surf, cancel_surf.get_rect(center=cancel_btn.center))
        return {
            "renommer": None,
            "publier": None,
            "depublier": None,
            "supprimer": None,
            "annuler": cancel_btn,
            "confirmer": confirm_btn,
            "input": input_rect,
        }

    # mode == "delete"
    question = pygame.font.Font(None, 28).render("Supprimer cette map ?", True, WHITE)
    screen.blit(question, question.get_rect(centerx=dialog.centerx, top=dialog.y + 70))
    warn = pygame.font.Font(None, 24).render("Cette action est définitive", True, (255, 140, 120))
    screen.blit(warn, warn.get_rect(centerx=dialog.centerx, top=dialog.y + 110))
    confirm_btn = pygame.Rect(dialog.centerx + 10, dialog.y + 170, 140, 42)
    cancel_btn = pygame.Rect(dialog.centerx - 150, dialog.y + 170, 140, 42)
    pygame.draw.rect(screen, RED, confirm_btn, border_radius=8)
    pygame.draw.rect(screen, WHITE, confirm_btn, 2, border_radius=8)
    pygame.draw.rect(screen, (0, 140, 70), cancel_btn, border_radius=8)
    pygame.draw.rect(screen, WHITE, cancel_btn, 2, border_radius=8)
    font_btn = pygame.font.Font(None, 28)
    oui = font_btn.render("OUI", True, WHITE)
    non = font_btn.render("NON", True, WHITE)
    screen.blit(oui, oui.get_rect(center=confirm_btn.center))
    screen.blit(non, non.get_rect(center=cancel_btn.center))
    return {
        "renommer": None,
        "publier": None,
        "depublier": None,
        "supprimer": None,
        "annuler": cancel_btn,
        "confirmer": confirm_btn,
        "input": None,
    }

def draw_creative_reset_confirm_dialog(screen):
    """Confirmation avant de réinitialiser la map."""
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    overlay.set_alpha(180)
    overlay.fill(BLACK)
    screen.blit(overlay, (0, 0))

    dialog_w, dialog_h = 420, 200
    dialog = pygame.Rect(
        (WINDOW_WIDTH - dialog_w) // 2,
        (WINDOW_HEIGHT - dialog_h) // 2,
        dialog_w,
        dialog_h,
    )
    pygame.draw.rect(screen, (40, 45, 55), dialog, border_radius=12)
    pygame.draw.rect(screen, (255, 160, 80), dialog, 3, border_radius=12)

    title = pygame.font.Font(None, 34).render("Réinitialiser la map ?", True, YELLOW)
    screen.blit(title, title.get_rect(centerx=dialog.centerx, top=dialog.y + 28))
    warn = pygame.font.Font(None, 24).render("Tout le contenu sera effacé", True, (220, 180, 160))
    screen.blit(warn, warn.get_rect(centerx=dialog.centerx, top=dialog.y + 75))

    non_btn = pygame.Rect(dialog.centerx - 150, dialog.y + 130, 140, 42)
    oui_btn = pygame.Rect(dialog.centerx + 10, dialog.y + 130, 140, 42)
    pygame.draw.rect(screen, (0, 140, 70), non_btn, border_radius=8)
    pygame.draw.rect(screen, WHITE, non_btn, 2, border_radius=8)
    pygame.draw.rect(screen, RED, oui_btn, border_radius=8)
    pygame.draw.rect(screen, WHITE, oui_btn, 2, border_radius=8)
    font_btn = pygame.font.Font(None, 28)
    non_surf = font_btn.render("NON", True, WHITE)
    oui_surf = font_btn.render("OUI", True, WHITE)
    screen.blit(non_surf, non_surf.get_rect(center=non_btn.center))
    screen.blit(oui_surf, oui_surf.get_rect(center=oui_btn.center))
    return {"oui": oui_btn, "non": non_btn}

def get_creative_editor_ui_rects(tools_open=True, levels_open=False, floor_count=1, levels_scroll=0):
    """UI éditeur : retour + panneau étages (gauche) + panneau outils (droite)."""
    floor_count = max(1, int(floor_count or 1))
    retour_button = pygame.Rect(*CREATIVE_RETOUR_RECT)

    # Panneau outils (droite)
    tools_panel_x = WINDOW_WIDTH - CREATIVE_TOOLS_PANEL_W if tools_open else WINDOW_WIDTH
    tools_toggle = pygame.Rect(
        tools_panel_x - CREATIVE_TOOLS_TAB_W,
        70,
        CREATIVE_TOOLS_TAB_W,
        100,
    )
    tools_panel = pygame.Rect(tools_panel_x, 0, CREATIVE_TOOLS_PANEL_W, WINDOW_HEIGHT) if tools_open else None
    tool_buttons = {}
    reset_button = save_button = tester_button = None
    if tools_open:
        pad, btn_h, gap = 8, 36, 4
        x = tools_panel_x + pad
        w = CREATIVE_TOOLS_PANEL_W - pad * 2
        y = 48
        for tool_id in (
            CREATIVE_TILE_WALL,
            CREATIVE_TILE_PATH,
            CREATIVE_TILE_DOT,
            CREATIVE_TILE_PACGOMME,
            CREATIVE_TOOL_SPAWN,
            CREATIVE_TILE_EXIT,
            CREATIVE_TOOL_GHOST_BLUE,
            CREATIVE_TOOL_GHOST_RED,
            CREATIVE_TOOL_GHOST_ORANGE,
            CREATIVE_TOOL_GHOST_PINK,
        ):
            tool_buttons[tool_id] = pygame.Rect(x, y, w, btn_h)
            y += btn_h + gap
        y += 6
        reset_button = pygame.Rect(x, y, w, btn_h)
        y += btn_h + gap
        save_button = pygame.Rect(x, y, w, btn_h)
        y += btn_h + gap
        tester_button = pygame.Rect(x, y, w, btn_h)

    # Panneau niveaux (gauche)
    if levels_open:
        levels_panel = pygame.Rect(0, 0, CREATIVE_LEVELS_PANEL_W, WINDOW_HEIGHT)
        levels_toggle = pygame.Rect(CREATIVE_LEVELS_PANEL_W, 70, CREATIVE_TOOLS_TAB_W, 100)
    else:
        levels_panel = None
        levels_toggle = pygame.Rect(0, 70, CREATIVE_TOOLS_TAB_W, 100)

    floor_buttons = []
    create_floor_button = None
    levels_content_h = 0
    levels_clip_h = 0
    levels_list_top = 48
    if levels_open:
        pad, btn_h, gap = 8, 34, 4
        x = pad
        w = CREATIVE_LEVELS_PANEL_W - pad * 2
        levels_clip_h = WINDOW_HEIGHT - levels_list_top - 12
        y = levels_list_top - levels_scroll
        for i in range(floor_count):
            floor_buttons.append((pygame.Rect(x, y, w, btn_h), i, i + 1))
            y += btn_h + gap
        y += 6
        create_floor_button = pygame.Rect(x, y, w, btn_h)
        y += btn_h + gap
        levels_content_h = max(0, y + levels_scroll - levels_list_top)

    return {
        "retour": retour_button,
        "toggle": tools_toggle,
        "panel": tools_panel,
        "tools": tool_buttons,
        "reset": reset_button,
        "save": save_button,
        "test": tester_button,
        "levels_toggle": levels_toggle,
        "levels_panel": levels_panel,
        "floors": floor_buttons,
        "create_floor": create_floor_button,
        "levels_content_h": levels_content_h,
        "levels_clip_h": levels_clip_h,
        "levels_list_top": levels_list_top,
    }

def _draw_creative_toolbar_button(screen, rect, fill_color, label, selected=False, font=None, icon_fn=None):
    """Bouton d'editeur avec bordure nette et label (taille adaptée pour tenir)."""
    border = YELLOW if selected else (220, 220, 230)
    border_w = 3 if selected else 2
    pygame.draw.rect(screen, fill_color, rect, border_radius=8)
    pygame.draw.rect(screen, border, rect, border_w, border_radius=8)
    if not label:
        return
    if icon_fn is not None:
        icon_rect = pygame.Rect(rect.x + 4, rect.y, 24, rect.height)
        icon_fn(screen, icon_rect)
        text_left = rect.x + 30
        max_w = rect.right - text_left - 4
        align = "left"
    else:
        text_left = rect.x + 4
        max_w = rect.width - 8
        align = "center"
    size = 16
    label_surf = None
    while size >= 11:
        font = get_game_font(size)
        label_surf = font.render(label, True, WHITE)
        if label_surf.get_width() <= max_w:
            break
        size -= 1
    if align == "left":
        screen.blit(label_surf, label_surf.get_rect(midleft=(text_left, rect.centery)))
    else:
        screen.blit(label_surf, label_surf.get_rect(center=rect.center))

_editor_board_cache = {"key": None, "surf": None}


def _editor_board_key(maze, ghosts, spawn):
    total = 0
    for row in maze or []:
        for cell in row:
            total = (total * 5 + int(cell)) & 0xFFFFFFFF
    ghost_key = tuple(
        (
            ghost.get("x"),
            ghost.get("y"),
            tuple(ghost.get("color") or ()),
            tuple(tuple(point) for point in (ghost.get("custom_path") or ())),
        )
        for ghost in ghosts or []
    )
    return (id(maze), total, ghost_key, tuple(spawn) if spawn else None)


def _creative_editor_board(maze, creative_ghosts, spawn):
    key = _editor_board_key(maze, creative_ghosts, spawn)
    if _editor_board_cache["key"] == key and _editor_board_cache["surf"] is not None:
        return _editor_board_cache["surf"]
    surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    surf.fill(BLACK)
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            tile = maze[y][x]
            pygame.draw.rect(surf, CREATIVE_TILE_COLORS.get(tile, BLACK), rect)
            if tile == CREATIVE_TILE_PATH:
                pygame.draw.rect(surf, (50, 50, 60), rect, 1)
            elif tile == CREATIVE_TILE_DOT:
                center = (rect.centerx, rect.centery)
                pygame.draw.circle(surf, YELLOW, center, 3)
            elif tile == CREATIVE_TILE_PACGOMME:
                center = (rect.centerx, rect.centery)
                pygame.draw.circle(surf, YELLOW, center, 7)
            elif tile == CREATIVE_TILE_EXIT:
                cx, cy = rect.center
                pygame.draw.circle(surf, (40, 220, 255), (cx, cy), 10, 2)
                pygame.draw.circle(surf, (120, 255, 255), (cx, cy), 5)
                pygame.draw.polygon(
                    surf,
                    (80, 200, 255),
                    [
                        (cx, cy - 8),
                        (cx + 7, cy - 2),
                        (cx + 4, cy + 7),
                        (cx - 4, cy + 7),
                        (cx - 7, cy - 2),
                    ],
                    1,
                )
    for ghost in creative_ghosts:
        gx, gy = ghost['x'], ghost['y']
        center = (gx * CELL_SIZE + CELL_SIZE // 2, gy * CELL_SIZE + CELL_SIZE // 2)
        gcolor = hunter_display_color(normalize_ghost_color(ghost.get('color', BLUE)))
        draw_hunter_body(surf, center[0], center[1], CELL_SIZE // 2 - 3, gcolor)
        if gcolor != RED:
            path = validate_ghost_custom_path(ghost.get('custom_path'))
            if path and len(path) >= 2:
                centers = [
                    (px * CELL_SIZE + CELL_SIZE // 2, py * CELL_SIZE + CELL_SIZE // 2)
                    for px, py in path
                ]
                pygame.draw.lines(surf, gcolor, False, centers, 2)
                pygame.draw.circle(surf, WHITE, centers[-1], 3)
    sx, sy = find_creative_spawn(maze, creative_ghosts, spawn)
    sc = (sx * CELL_SIZE + CELL_SIZE // 2, sy * CELL_SIZE + CELL_SIZE // 2)
    sr = CELL_SIZE // 2 - 4
    draw_muncher_body(surf, sc[0], sc[1], sr, MUNCHER_TEAL, (1, 0), True, BLACK)
    pygame.draw.circle(surf, (255, 140, 0), sc, sr + 2, 2)
    _editor_board_cache["key"] = key
    _editor_board_cache["surf"] = surf
    return surf


def draw_creative_editor(
    screen, maze, selected_tool, creative_ghosts, spawn=None,
    tools_open=False, levels_open=False, floor_count=1, selected_floor=0, levels_scroll=0,
):
    """Dessine l'editeur avec panneaux étages (gauche) et outils (droite)."""
    floor_count = max(1, int(floor_count or 1))
    screen.blit(_creative_editor_board(maze, creative_ghosts, spawn), (0, 0))

    ui = get_creative_editor_ui_rects(tools_open, levels_open, floor_count, levels_scroll)

    # Onglet / panneau étages (gauche)
    levels_toggle = ui["levels_toggle"]
    pygame.draw.rect(screen, (50, 70, 110), levels_toggle, border_top_right_radius=10, border_bottom_right_radius=10)
    pygame.draw.rect(screen, (120, 180, 255), levels_toggle, 2, border_top_right_radius=10, border_bottom_right_radius=10)
    levels_arrow = "<" if levels_open else ">"
    levels_arrow_surf = get_game_font(36).render(levels_arrow, True, WHITE)
    screen.blit(levels_arrow_surf, levels_arrow_surf.get_rect(center=levels_toggle.center))

    if levels_open and ui["levels_panel"]:
        panel = ui["levels_panel"]
        pygame.draw.rect(screen, (20, 26, 40), panel)
        pygame.draw.line(screen, (120, 180, 255), (panel.right - 1, 0), (panel.right - 1, WINDOW_HEIGHT), 2)
        title = get_game_font(22).render("ÉTAGES", True, (120, 180, 255))
        screen.blit(title, title.get_rect(centerx=panel.centerx, top=12))
        list_top = ui["levels_list_top"]
        clip_h = ui["levels_clip_h"]
        prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(0, list_top, CREATIVE_LEVELS_PANEL_W, clip_h))
        for rect, floor_index, etage in ui["floors"]:
            if rect.bottom < list_top or rect.top > list_top + clip_h:
                continue
            selected = floor_index == selected_floor
            color = (40, 100, 90) if selected else (35, 50, 75)
            _draw_creative_toolbar_button(screen, rect, color, f"Étage {etage}", selected=selected)
        if ui.get("create_floor"):
            create_rect = ui["create_floor"]
            if create_rect.bottom >= list_top and create_rect.top <= list_top + clip_h:
                _draw_creative_toolbar_button(screen, create_rect, (0, 140, 120), "Creer un etage", selected=False)
        screen.set_clip(prev_clip)

    # Onglet / panneau outils (droite)
    toggle = ui["toggle"]
    pygame.draw.rect(screen, (40, 90, 80), toggle, border_top_left_radius=10, border_bottom_left_radius=10)
    pygame.draw.rect(screen, (80, 230, 170), toggle, 2, border_top_left_radius=10, border_bottom_left_radius=10)
    arrow = ">" if tools_open else "<"
    arrow_surf = get_game_font(36).render(arrow, True, WHITE)
    screen.blit(arrow_surf, arrow_surf.get_rect(center=toggle.center))

    if tools_open and ui["panel"]:
        panel = ui["panel"]
        pygame.draw.rect(screen, (22, 28, 36), panel)
        pygame.draw.line(screen, (80, 230, 170), (panel.x, 0), (panel.x, WINDOW_HEIGHT), 2)
        title = get_game_font(24).render("OUTILS", True, (80, 230, 170))
        screen.blit(title, title.get_rect(centerx=panel.centerx, top=12))

        def _icon_wall(s, r):
            pygame.draw.rect(s, (100, 110, 180), (r.centerx - 8, r.centery - 6, 16, 12), border_radius=2)

        def _icon_path(s, r):
            pygame.draw.rect(s, (70, 70, 85), (r.centerx - 8, r.centery - 6, 16, 12), border_radius=2)

        def _icon_dot(s, r):
            pygame.draw.circle(s, YELLOW, (r.centerx, r.centery), 3)

        def _icon_pg(s, r):
            pygame.draw.circle(s, YELLOW, (r.centerx, r.centery), 6)

        def _icon_spawn(s, r):
            cx, cy, rad = r.centerx, r.centery, 8
            pts = [(cx, cy)]
            mouth = 0.48
            steps = 20
            for i in range(steps + 1):
                ang = mouth + (2 * math.pi - 2 * mouth) * (i / steps)
                pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
            pygame.draw.polygon(s, YELLOW, pts)

        def _icon_exit(s, r):
            cx, cy = r.centerx, r.centery
            pygame.draw.circle(s, (40, 220, 255), (cx, cy), 9, 2)
            pygame.draw.circle(s, (140, 255, 255), (cx, cy), 4)
            pygame.draw.polygon(
                s,
                (90, 210, 255),
                [(cx, cy - 7), (cx + 6, cy - 1), (cx + 3, cy + 6), (cx - 3, cy + 6), (cx - 6, cy - 1)],
                1,
            )

        def _make_ghost_icon(color):
            def _icon(s, r):
                cx, cy, rad = r.centerx, r.centery, 9
                draw_hunter_body(s, cx, cy, rad, color)
            return _icon

        tool_defs = [
            (CREATIVE_TILE_WALL, "Mur", (55, 60, 130), _icon_wall),
            (CREATIVE_TILE_PATH, "Sol", (45, 48, 58), _icon_path),
            (CREATIVE_TILE_DOT, "Pastille", (90, 90, 20), _icon_dot),
            (CREATIVE_TILE_PACGOMME, "Orbe", (130, 100, 25), _icon_pg),
            (CREATIVE_TOOL_SPAWN, "Spawn", (180, 140, 20), _icon_spawn),
            (CREATIVE_TILE_EXIT, "Portail", (20, 90, 130), _icon_exit),
            (CREATIVE_TOOL_GHOST_BLUE, "Bleu", (30, 30, 50), _make_ghost_icon(BLUE)),
            (CREATIVE_TOOL_GHOST_RED, "Rouge", (50, 25, 25), _make_ghost_icon(RED)),
            (CREATIVE_TOOL_GHOST_ORANGE, "Brun", (50, 35, 15), _make_ghost_icon(CREATIVE_GHOST_ORANGE)),
            (CREATIVE_TOOL_GHOST_PINK, "Gris", (50, 30, 40), _make_ghost_icon(CREATIVE_GHOST_PINK)),
        ]
        for tile_id, label, color, icon_fn in tool_defs:
            _draw_creative_toolbar_button(
                screen, ui["tools"][tile_id], color, label,
                selected=(selected_tool == tile_id), icon_fn=icon_fn,
            )

        _draw_creative_toolbar_button(screen, ui["reset"], (140, 55, 55), "Reset")
        _draw_creative_toolbar_button(screen, ui["save"], (40, 140, 70), "Sauver")
        _draw_creative_toolbar_button(screen, ui["test"], (0, 150, 190), "Tester")

    # Retour toujours au-dessus des panneaux
    draw_retour_button(screen, ui["retour"])
    hint = get_game_font(16).render(
        "Clic droit sur un fantôme (sauf rouge) = tracer son chemin",
        True, (170, 170, 180),
    )
    screen.blit(hint, hint.get_rect(centerx=WINDOW_WIDTH // 2, bottom=WINDOW_HEIGHT - 8))

    return ui

def draw_creative_save_name_page(screen, name_text, input_active=True):
    """Saisie du nom du niveau à enregistrer."""
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title = get_game_font(36).render("Nom du niveau", True, (80, 230, 170))
    screen.blit(title, title.get_rect(centerx=WINDOW_WIDTH // 2, top=70))

    input_rect = pygame.Rect(WINDOW_WIDTH // 2 - 200, 180, 400, 52)
    pygame.draw.rect(screen, WHITE if input_active else (80, 80, 90), input_rect, border_radius=8)
    pygame.draw.rect(screen, YELLOW if input_active else WHITE, input_rect, 3, border_radius=8)
    shown = name_text or ""
    text_surf = get_game_font(28).render(shown, True, BLACK)
    screen.blit(text_surf, (input_rect.x + 12, input_rect.y + 12))
    if input_active and (pygame.time.get_ticks() // 400) % 2 == 0:
        cursor_x = input_rect.x + 12 + text_surf.get_width()
        pygame.draw.line(screen, BLACK, (cursor_x, input_rect.y + 10), (cursor_x, input_rect.bottom - 10), 2)

    remaining = get_game_font(18).render(
        f"{len(shown)}/{CREATIVE_LEVEL_NAME_MAX}", True, (150, 150, 160)
    )
    screen.blit(remaining, remaining.get_rect(centerx=WINDOW_WIDTH // 2, top=input_rect.bottom + 8))

    save_button = pygame.Rect(WINDOW_WIDTH // 2 - 90, 280, 180, 52)
    can_save = bool(sanitize_creative_level_name(shown))
    pygame.draw.rect(screen, (40, 140, 70) if can_save else (70, 70, 80), save_button, border_radius=12)
    pygame.draw.rect(screen, WHITE, save_button, 2, border_radius=12)
    save_label = get_game_font(28).render("SAUVER", True, WHITE)
    screen.blit(save_label, save_label.get_rect(center=save_button.center))
    return retour_button, input_rect, save_button

def draw_creative_partie_page(screen, available_names, playlist, scroll_offset=0):
    """Choix des niveaux nommés pour une partie multi-cartes."""
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title = get_game_font(36).render("Partie créative", True, (255, 180, 80))
    screen.blit(title, title.get_rect(centerx=WINDOW_WIDTH // 2, top=14))

    play_button = pygame.Rect(WINDOW_WIDTH - 130, 10, 120, 44)
    can_play = bool(playlist)
    pygame.draw.rect(screen, (40, 140, 70) if can_play else (70, 70, 80), play_button, border_radius=8)
    pygame.draw.rect(screen, WHITE, play_button, 2, border_radius=8)
    play_label = get_game_font(26).render("JOUER", True, WHITE)
    screen.blit(play_label, play_label.get_rect(center=play_button.center))

    col_w = 260
    left_x = 40
    right_x = WINDOW_WIDTH - col_w - 40
    header_y = 88
    left_title = get_game_font(22).render("Niveaux", True, (80, 230, 170))
    right_title = get_game_font(22).render("Ordre de la partie", True, (255, 180, 80))
    screen.blit(left_title, (left_x, header_y))
    screen.blit(right_title, (right_x, header_y))

    btn_h = 40
    gap = 8
    list_top = header_y + 32
    clip_h = WINDOW_HEIGHT - list_top - 24
    prev_clip = screen.get_clip()

    available_buttons = []
    screen.set_clip(pygame.Rect(left_x, list_top, col_w, clip_h))
    y = list_top - scroll_offset
    if not available_names:
        empty = get_game_font(18).render("Aucun niveau sauvegardé", True, (140, 140, 150))
        screen.blit(empty, (left_x + 8, list_top + 8))
    for name in available_names:
        rect = pygame.Rect(left_x, y, col_w, btn_h)
        available_buttons.append((rect, name))
        if rect.bottom >= list_top and rect.top <= list_top + clip_h:
            pygame.draw.rect(screen, (40, 70, 90), rect, border_radius=8)
            pygame.draw.rect(screen, (100, 180, 230), rect, 2, border_radius=8)
            label = get_game_font(22).render(name, True, WHITE)
            screen.blit(label, label.get_rect(midleft=(rect.x + 12, rect.centery)))
        y += btn_h + gap
    available_height = max(0, y + scroll_offset - list_top)

    playlist_buttons = []
    screen.set_clip(pygame.Rect(right_x, list_top, col_w, clip_h))
    y = list_top - scroll_offset
    if not playlist:
        empty = get_game_font(18).render("Ajoute des niveaux", True, (140, 140, 150))
        screen.blit(empty, (right_x + 8, list_top + 8))
    for i, name in enumerate(playlist):
        rect = pygame.Rect(right_x, y, col_w, btn_h)
        playlist_buttons.append((rect, i))
        if rect.bottom >= list_top and rect.top <= list_top + clip_h:
            pygame.draw.rect(screen, (90, 70, 40), rect, border_radius=8)
            pygame.draw.rect(screen, (255, 180, 80), rect, 2, border_radius=8)
            label = get_game_font(22).render(f"{i + 1}. {name}", True, WHITE)
            screen.blit(label, label.get_rect(midleft=(rect.x + 12, rect.centery)))
        y += btn_h + gap
    playlist_height = max(0, y + scroll_offset - list_top)
    screen.set_clip(prev_clip)
    content_height = max(available_height, playlist_height)
    return retour_button, play_button, available_buttons, playlist_buttons, content_height, clip_h

def draw_sprite_blank_page(screen, creative_ghosts=None, scroll_offset=0):
    """Page sprite défilable : stats du monde en haut, puis Pac-Man + fantômes."""
    if creative_ghosts is None:
        creative_ghosts = []
    _draw_page_background(screen, "creative")
    panel_w, panel_h = WINDOW_WIDTH - 80, WINDOW_HEIGHT - 120
    panel = pygame.Rect((WINDOW_WIDTH - panel_w) // 2, (WINDOW_HEIGHT - panel_h) // 2, panel_w, panel_h)
    pygame.draw.rect(screen, WHITE, panel, border_radius=16)
    pygame.draw.rect(screen, (80, 80, 100), panel, 3, border_radius=16)

    # Zone fixe : retour + titre + stats du monde
    retour_button = draw_retour_button(screen, pygame.Rect(panel.x + 16, panel.y + 16, 110, 44))

    title = get_game_font(36).render("SPRITES", True, (40, 40, 50))
    screen.blit(title, title.get_rect(centerx=panel.centerx, top=panel.y + 20))

    stats_btn = pygame.Rect(panel.centerx - 160, panel.y + 62, 320, 44)
    pygame.draw.rect(screen, (40, 90, 140), stats_btn, border_radius=12)
    pygame.draw.rect(screen, (100, 180, 230), stats_btn, 3, border_radius=12)
    stats_label = get_game_font(22).render("STATISTIQUES DU MONDE", True, WHITE)
    screen.blit(stats_label, stats_label.get_rect(center=stats_btn.center))

    # Zone scrollable sous le header
    content_top = stats_btn.bottom + 16
    content_clip = pygame.Rect(panel.x + 8, content_top, panel.width - 16, panel.bottom - content_top - 12)
    prev_clip = screen.get_clip()
    screen.set_clip(content_clip)

    pacman_size = 120
    pacman_btn = pygame.Rect(
        panel.centerx - pacman_size // 2,
        content_top + 10 - scroll_offset,
        pacman_size,
        pacman_size,
    )
    if pacman_btn.bottom > content_clip.top and pacman_btn.top < content_clip.bottom:
        pygame.draw.rect(screen, (40, 40, 50), pacman_btn, border_radius=16)
        pygame.draw.rect(screen, MUNCHER_TEAL, pacman_btn, 3, border_radius=16)
        cx, cy = pacman_btn.center
        radius = pacman_size // 2 - 14
        draw_muncher_body(screen, cx, cy, radius, MUNCHER_TEAL, (1, 0), True, (40, 40, 50))
        pac_label = get_game_font(24).render("MUNCHER", True, (40, 40, 50))
        screen.blit(pac_label, pac_label.get_rect(centerx=panel.centerx, top=pacman_btn.bottom + 8))

    ghost_buttons = []
    movement_buttons = []
    ghost_size = 56
    gap = 10
    group_y = content_top + 10 + pacman_size + 44
    font_group = get_game_font(22)

    groups = []
    used = set()
    for color in CREATIVE_GHOST_PALETTE:
        idxs = [
            i for i, g in enumerate(creative_ghosts)
            if normalize_ghost_color(g.get('color')) == color
        ]
        if idxs:
            groups.append((color, idxs))
            used.update(idxs)
    others = [i for i in range(len(creative_ghosts)) if i not in used]
    if others:
        groups.append((None, others))

    if not groups:
        empty = get_game_font(22).render("Aucun fantôme sur la carte", True, (120, 120, 130))
        empty_pos = empty.get_rect(centerx=panel.centerx, top=group_y - scroll_offset)
        if empty_pos.bottom > content_clip.top and empty_pos.top < content_clip.bottom:
            screen.blit(empty, empty_pos)
        content_height = (group_y - content_top) + 50
    else:
        y_cursor = group_y
        for color, idxs in groups:
            name = GHOST_COLOR_NAMES.get(color, "AUTRE")
            gcolor = color if color is not None else (120, 120, 130)
            header = font_group.render(name, True, gcolor)
            header_pos = header.get_rect(centerx=panel.centerx, top=y_cursor - scroll_offset)
            if header_pos.bottom > content_clip.top and header_pos.top < content_clip.bottom:
                screen.blit(header, header_pos)
            y_cursor += 28
            max_per_row = max(1, (panel.width - 40) // (ghost_size + gap))
            rows = (len(idxs) + max_per_row - 1) // max_per_row
            for n, orig_i in enumerate(idxs):
                row = n // max_per_row
                col = n % max_per_row
                row_count = min(max_per_row, len(idxs) - row * max_per_row)
                row_w = row_count * ghost_size + max(0, row_count - 1) * gap
                row_start = panel.centerx - row_w // 2
                gx = row_start + col * (ghost_size + gap)
                gy = y_cursor + row * (ghost_size + 8) - scroll_offset
                btn = pygame.Rect(gx, gy, ghost_size, ghost_size)
                ghost_buttons.append((btn, orig_i))
                if btn.bottom < content_clip.top or btn.top > content_clip.bottom:
                    continue
                ghost = creative_ghosts[orig_i]
                gc = hunter_display_color(normalize_ghost_color(ghost.get('color', BLUE)))
                pygame.draw.rect(screen, (35, 35, 45), btn, border_radius=12)
                pygame.draw.rect(screen, gc, btn, 3, border_radius=12)
                gcx, gcy = btn.center
                draw_hunter_body(screen, gcx, gcy, ghost_size // 2 - 8, gc)
            y_cursor += rows * (ghost_size + 8) + 16
        content_height = y_cursor - content_top

    screen.set_clip(prev_clip)

    # Indicateur de défilement
    max_scroll = max(0, content_height - content_clip.height)
    if max_scroll > 0:
        bar_h = max(24, int(content_clip.height * content_clip.height / content_height))
        bar_y = content_clip.y + int((content_clip.height - bar_h) * (scroll_offset / max_scroll))
        bar_rect = pygame.Rect(panel.right - 14, bar_y, 6, bar_h)
        pygame.draw.rect(screen, (180, 180, 190), bar_rect, border_radius=3)

    return retour_button, pacman_btn, ghost_buttons, content_height, content_clip, stats_btn, movement_buttons

def draw_ghost_movement_page(screen, color, current_mode):
    """Choix du mouvement pour une couleur de fantômes."""
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    gcolor = normalize_ghost_color(color)
    name = GHOST_COLOR_NAMES.get(gcolor, "FANTÔME")
    title = get_game_font(36).render(f"Base — {name}", True, gcolor)
    screen.blit(title, title.get_rect(centerx=WINDOW_WIDTH // 2, top=18))
    hint = get_game_font(20).render("Comportement de ce fantôme", True, (160, 160, 170))
    screen.blit(hint, hint.get_rect(centerx=WINDOW_WIDTH // 2, top=58))

    draw_hunter_body(
        screen, WINDOW_WIDTH // 2, 118, 28,
        hunter_display_color(gcolor),
    )

    mode_buttons = {}
    btn_w, btn_h = 280, 48
    start_y = 160
    for i, (mode_id, label) in enumerate(GHOST_MOVE_MODES):
        rect = pygame.Rect(WINDOW_WIDTH // 2 - btn_w // 2, start_y + i * (btn_h + 12), btn_w, btn_h)
        selected = current_mode == mode_id
        pygame.draw.rect(screen, (50, 70, 110) if not selected else (70, 110, 70), rect, border_radius=12)
        pygame.draw.rect(screen, YELLOW if selected else gcolor, rect, 3 if selected else 2, border_radius=12)
        text = get_game_font(28).render(label, True, WHITE)
        screen.blit(text, text.get_rect(center=rect.center))
        mode_buttons[mode_id] = rect
    return retour_button, mode_buttons

def get_ghost_path_map_layout():
    preview_cell = 24
    map_w = GRID_WIDTH * preview_cell
    map_h = GRID_HEIGHT * preview_cell
    offset_x = (WINDOW_WIDTH - map_w) // 2
    offset_y = 70
    return preview_cell, offset_x, offset_y, map_w, map_h

def ghost_path_screen_to_cell(mouse_x, mouse_y):
    preview_cell, offset_x, offset_y, map_w, map_h = get_ghost_path_map_layout()
    if not (offset_x <= mouse_x < offset_x + map_w and offset_y <= mouse_y < offset_y + map_h):
        return None
    return (mouse_x - offset_x) // preview_cell, (mouse_y - offset_y) // preview_cell

def draw_ghost_path_page(screen, maze, ghost_entry, path):
    """Carte pour tracer le chemin personnalisé d'un fantôme."""
    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    clear_button = pygame.Rect(WINDOW_WIDTH - 130, 10, 120, 44)
    pygame.draw.rect(screen, (140, 55, 55), clear_button, border_radius=8)
    pygame.draw.rect(screen, (40, 40, 40), clear_button, 2, border_radius=8)
    clear_text = get_game_font(24).render("EFFACER", True, WHITE)
    screen.blit(clear_text, clear_text.get_rect(center=clear_button.center))

    gcolor = normalize_ghost_color((ghost_entry or {}).get('color', BLUE))
    title = get_game_font(28).render("Personnaliser le chemin", True, gcolor)
    screen.blit(title, title.get_rect(centerx=WINDOW_WIDTH // 2, top=14))
    hint = get_game_font(18).render(
        "Trace le chemin (clic / glisse)  —  clic droit = annuler  —  RETOUR = sauver",
        True, (160, 160, 170),
    )
    screen.blit(hint, hint.get_rect(centerx=WINDOW_WIDTH // 2, top=44))

    preview_cell, offset_x, offset_y, map_w, map_h = get_ghost_path_map_layout()
    map_rect = pygame.Rect(offset_x - 3, offset_y - 3, map_w + 6, map_h + 6)
    pygame.draw.rect(screen, (30, 30, 40), map_rect, border_radius=6)
    pygame.draw.rect(screen, gcolor, map_rect, 2, border_radius=6)

    if maze is None:
        maze = get_default_creative_maze()
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(offset_x + x * preview_cell, offset_y + y * preview_cell, preview_cell, preview_cell)
            tile = maze[y][x]
            if tile == CREATIVE_TILE_WALL:
                pygame.draw.rect(screen, DARK_BLUE, rect)
            elif tile == CREATIVE_TILE_DOT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 2)
            elif tile == CREATIVE_TILE_PACGOMME:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 4)
            elif tile == CREATIVE_TILE_EXIT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, (40, 220, 255), rect.center, max(3, preview_cell // 3), 1)
                pygame.draw.circle(screen, (120, 255, 255), rect.center, max(2, preview_cell // 5))
            else:
                pygame.draw.rect(screen, (25, 25, 35), rect)
                pygame.draw.rect(screen, (45, 45, 55), rect, 1)

    pts = [(int(p[0]), int(p[1])) for p in (path or [])]
    if len(pts) >= 2:
        centers = [
            (offset_x + x * preview_cell + preview_cell // 2,
             offset_y + y * preview_cell + preview_cell // 2)
            for x, y in pts
        ]
        pygame.draw.lines(screen, gcolor, False, centers, 3)
        pygame.draw.circle(screen, WHITE, centers[-1], max(4, preview_cell // 4))
    for i, (x, y) in enumerate(pts):
        cx = offset_x + x * preview_cell + preview_cell // 2
        cy = offset_y + y * preview_cell + preview_cell // 2
        pygame.draw.circle(screen, gcolor, (cx, cy), max(3, preview_cell // 5))
        if i == 0 or i == len(pts) - 1 or (i + 1) % 5 == 0:
            num = get_game_font(14).render(str(i + 1), True, WHITE)
            screen.blit(num, num.get_rect(center=(cx, cy)))

    if ghost_entry:
        gx, gy = ghost_entry['x'], ghost_entry['y']
        gc = (offset_x + gx * preview_cell + preview_cell // 2,
              offset_y + gy * preview_cell + preview_cell // 2)
        pygame.draw.circle(screen, gcolor, gc, preview_cell // 2 - 3)
        pygame.draw.circle(screen, WHITE, (gc[0] - 4, gc[1] - 3), 3)
        pygame.draw.circle(screen, WHITE, (gc[0] + 4, gc[1] - 3), 3)
        pygame.draw.circle(screen, BLACK, (gc[0] - 4, gc[1] - 3), 1)
        pygame.draw.circle(screen, BLACK, (gc[0] + 4, gc[1] - 3), 1)

    return retour_button, clear_button

def draw_player_stats_blank_page(
    screen,
    maze=None,
    creative_ghosts=None,
    spawn=None,
    selected_tool=None,
    teleports=None,
    gravity=None,
    gravity_force_text="0",
    gravity_interval_text="10",
    gravity_input_focus=None,
    immortality_text="0",
    immortality_focus=False,
):
    """Stats joueur : teleport + gravite + immortalite debut (joueur seulement)."""
    return draw_world_stats_blank_page(
        screen,
        maze=maze,
        creative_ghosts=creative_ghosts,
        spawn=spawn,
        selected_world_tool=selected_tool,
        teleports=teleports,
        gravity=gravity,
        gravity_force_text=gravity_force_text,
        gravity_interval_text=gravity_interval_text,
        gravity_input_focus=gravity_input_focus,
        title="Statistiques du joueur",
        subtitle="Téléport / gravité / immortalité : joueur seulement",
        show_immortality=True,
        immortality_text=immortality_text,
        immortality_focus=immortality_focus,
    )

def draw_world_stats_blank_page(
    screen,
    maze=None,
    creative_ghosts=None,
    spawn=None,
    selected_world_tool=None,
    teleports=None,
    gravity=None,
    gravity_force_text="0",
    gravity_interval_text="10",
    gravity_input_focus=None,
    title="Statistiques du monde",
    subtitle="Téléportation / gravité : Muncher et fantômes",
    show_immortality=False,
    immortality_text="0",
    immortality_focus=False,
):
    """Page stats : carte à droite, boutons Téléportation / Gravité à gauche-centre."""
    if maze is None:
        maze = get_default_creative_maze()
    if creative_ghosts is None:
        creative_ghosts = []
    if teleports is None:
        teleports = []
    gravity = validate_creative_gravity(gravity)

    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    title_surf = get_game_font(32).render(title, True, (220, 220, 235))
    screen.blit(title_surf, title_surf.get_rect(centerx=WINDOW_WIDTH // 2, top=18))
    if subtitle:
        sub_surf = get_game_font(18).render(subtitle, True, (180, 185, 200))
        screen.blit(sub_surf, sub_surf.get_rect(centerx=WINDOW_WIDTH // 2, top=48))

    # Carte à droite
    preview_cell, offset_x, offset_y, map_w, map_h = get_world_stats_map_layout()
    map_rect = pygame.Rect(offset_x - 4, offset_y - 4, map_w + 8, map_h + 8)
    pygame.draw.rect(screen, (30, 30, 40), map_rect, border_radius=8)
    pygame.draw.rect(screen, (100, 100, 120), map_rect, 2, border_radius=8)

    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(offset_x + x * preview_cell, offset_y + y * preview_cell, preview_cell, preview_cell)
            tile = maze[y][x]
            if tile == CREATIVE_TILE_WALL:
                pygame.draw.rect(screen, DARK_BLUE, rect)
            elif tile == CREATIVE_TILE_PATH:
                pygame.draw.rect(screen, (25, 25, 35), rect)
                pygame.draw.rect(screen, (45, 45, 55), rect, 1)
            elif tile == CREATIVE_TILE_DOT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 2)
            elif tile == CREATIVE_TILE_PACGOMME:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 4)
            elif tile == CREATIVE_TILE_EXIT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, (40, 220, 255), rect.center, max(3, preview_cell // 3), 1)
                pygame.draw.circle(screen, (120, 255, 255), rect.center, max(2, preview_cell // 5))
            else:
                pygame.draw.rect(screen, BLACK, rect)

    for ghost in creative_ghosts:
        gx, gy = ghost['x'], ghost['y']
        center = (offset_x + gx * preview_cell + preview_cell // 2, offset_y + gy * preview_cell + preview_cell // 2)
        gcolor = tuple(ghost.get('color', BLUE)[:3])
        radius = preview_cell // 2 - 1
        pygame.draw.circle(screen, gcolor, center, radius)
        pygame.draw.circle(screen, WHITE, center, radius, 1)

    spawn_x, spawn_y = find_creative_spawn(maze, creative_ghosts, spawn)
    pc = (offset_x + spawn_x * preview_cell + preview_cell // 2, offset_y + spawn_y * preview_cell + preview_cell // 2)
    pr = preview_cell // 2 - 1
    draw_muncher_body(screen, pc[0], pc[1], pr, MUNCHER_TEAL, (1, 0), True, BLACK)

    # Points de téléportation (paires de même couleur)
    blink_on = (pygame.time.get_ticks() // 280) % 2 == 0
    for pair in teleports:
        color = tuple(pair.get('color', (180, 70, 255))[:3])
        for key in ('a', 'b'):
            pos = pair.get(key)
            if not pos:
                continue
            if key == 'a' and pair.get('b') is None and not blink_on:
                continue  # point seul en attente de sa paire
            tx, ty = int(pos[0]), int(pos[1])
            center = (offset_x + tx * preview_cell + preview_cell // 2, offset_y + ty * preview_cell + preview_cell // 2)
            pygame.draw.circle(screen, color, center, max(4, preview_cell // 2 - 2))
            pygame.draw.circle(screen, WHITE, center, max(4, preview_cell // 2 - 2), 1)

    # Boutons à gauche / centre
    btn_w, btn_h = 220, 70
    btn_x = max(24, (offset_x - 24 - btn_w) // 2)
    btn_y = offset_y + 40
    gap = 24
    teleport_button = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
    gravity_button = pygame.Rect(btn_x, btn_y + btn_h + gap, btn_w, btn_h)

    def _draw_world_tool_btn(rect, label, color, selected):
        pygame.draw.rect(screen, color, rect, border_radius=14)
        border = YELLOW if selected else (50, 50, 60)
        pygame.draw.rect(screen, border, rect, 3 if selected else 2, border_radius=14)
        text = get_game_font(26).render(label, True, WHITE)
        screen.blit(text, text.get_rect(center=rect.center))

    _draw_world_tool_btn(
        teleport_button, "1  TÉLÉPORTATION", (90, 40, 160),
        selected_world_tool == "teleportation",
    )
    _draw_world_tool_btn(
        gravity_button, "2  GRAVITÉ", (40, 110, 80),
        selected_world_tool == "gravite",
    )
    immortality_button = None
    immortality_input_rect = None
    if show_immortality:
        immortality_button = pygame.Rect(btn_x, gravity_button.bottom + gap, btn_w, btn_h)
        _draw_world_tool_btn(
            immortality_button, "3  IMMORTALITÉ", (160, 100, 30),
            selected_world_tool == "immortalite",
        )

    force_input_rect = None
    interval_input_rect = None
    axis_horizontal_button = None
    axis_vertical_button = None

    tools_bottom = immortality_button.bottom if immortality_button is not None else gravity_button.bottom
    if selected_world_tool == "teleportation":
        hint = get_game_font(18).render("Clic mini-carte : paire couleur | Droit : effacer", True, (180, 185, 200))
        screen.blit(hint, hint.get_rect(centerx=btn_x + btn_w // 2, top=tools_bottom + 18))
    elif selected_world_tool == "immortalite" and show_immortality:
        panel_top = tools_bottom + 16
        label_font = get_game_font(18)
        input_font = get_game_font(24)
        imm_label = label_font.render("Début (0-60 s, + = INF)", True, (210, 210, 220))
        screen.blit(imm_label, (btn_x, panel_top))
        immortality_input_rect = pygame.Rect(btn_x, panel_top + 24, btn_w, 36)
        pygame.draw.rect(screen, (240, 240, 245), immortality_input_rect, border_radius=8)
        pygame.draw.rect(
            screen,
            YELLOW if immortality_focus else (80, 80, 90),
            immortality_input_rect,
            2,
            border_radius=8,
        )
        imm_surf = input_font.render(str(immortality_text), True, BLACK)
        screen.blit(imm_surf, imm_surf.get_rect(midleft=(immortality_input_rect.x + 10, immortality_input_rect.centery)))
        hint = label_font.render("0s = rien  |  >60 = infini", True, (180, 185, 200))
        screen.blit(hint, hint.get_rect(centerx=btn_x + btn_w // 2, top=immortality_input_rect.bottom + 10))
    elif selected_world_tool == "gravite":
        panel_top = tools_bottom + 16
        label_font = get_game_font(18)
        input_font = get_game_font(24)

        x_label = label_font.render("X force (-3 à 3)", True, (210, 210, 220))
        screen.blit(x_label, (btn_x, panel_top))
        force_input_rect = pygame.Rect(btn_x, panel_top + 24, btn_w, 36)
        pygame.draw.rect(screen, (240, 240, 245), force_input_rect, border_radius=8)
        pygame.draw.rect(
            screen,
            YELLOW if gravity_input_focus == "force" else (80, 80, 90),
            force_input_rect,
            2,
            border_radius=8,
        )
        force_surf = input_font.render(str(gravity_force_text), True, BLACK)
        screen.blit(force_surf, force_surf.get_rect(midleft=(force_input_rect.x + 10, force_input_rect.centery)))

        y_label = label_font.render("Y temps (1 à 60 s)", True, (210, 210, 220))
        screen.blit(y_label, (btn_x, force_input_rect.bottom + 10))
        interval_input_rect = pygame.Rect(btn_x, force_input_rect.bottom + 34, btn_w, 36)
        pygame.draw.rect(screen, (240, 240, 245), interval_input_rect, border_radius=8)
        pygame.draw.rect(
            screen,
            YELLOW if gravity_input_focus == "interval" else (80, 80, 90),
            interval_input_rect,
            2,
            border_radius=8,
        )
        interval_surf = input_font.render(str(gravity_interval_text), True, BLACK)
        screen.blit(interval_surf, interval_surf.get_rect(midleft=(interval_input_rect.x + 10, interval_input_rect.centery)))

        axis_y = interval_input_rect.bottom + 14
        half_w = (btn_w - 8) // 2
        axis_horizontal_button = pygame.Rect(btn_x, axis_y, half_w, 40)
        axis_vertical_button = pygame.Rect(btn_x + half_w + 8, axis_y, half_w, 40)
        _draw_world_tool_btn(
            axis_horizontal_button, "G-D", (60, 90, 140),
            gravity['axis'] == 'horizontal',
        )
        _draw_world_tool_btn(
            axis_vertical_button, "H-B", (60, 90, 140),
            gravity['axis'] == 'vertical',
        )
        axis_hint = label_font.render("Gauche-Droite  |  Haut-Bas", True, (180, 185, 200))
        screen.blit(axis_hint, axis_hint.get_rect(centerx=btn_x + btn_w // 2, top=axis_vertical_button.bottom + 8))
        summary = label_font.render(
            f"Toutes les {gravity['interval']} s : déplace de {gravity['force']}",
            True,
            (40, 110, 80),
        )
        screen.blit(summary, summary.get_rect(centerx=btn_x + btn_w // 2, top=axis_vertical_button.bottom + 30))

    return (
        retour_button,
        teleport_button,
        gravity_button,
        force_input_rect,
        interval_input_rect,
        axis_horizontal_button,
        axis_vertical_button,
        immortality_button,
        immortality_input_rect,
    )

def draw_sprite_detail_blank_page(screen, maze=None, creative_ghosts=None, selected_kind="pacman", selected_index=0, spawn=None):
    """Page blanche : carte créée à gauche, sprite choisi en clignotant."""
    if maze is None:
        maze = get_default_creative_maze()
    if creative_ghosts is None:
        creative_ghosts = []

    _draw_page_background(screen, "creative")
    retour_button = draw_retour_button(screen)

    label = "Muncher" if selected_kind == "pacman" else f"Fantôme {selected_index + 1}"
    title = get_game_font(28).render(f"Sprite: {label}", True, (220, 220, 235))
    screen.blit(title, (140, 18))

    # Carte à gauche (réduite)
    preview_cell = 12
    map_w = GRID_WIDTH * preview_cell
    map_h = GRID_HEIGHT * preview_cell
    offset_x = 16
    offset_y = 70
    map_rect = pygame.Rect(offset_x - 4, offset_y - 4, map_w + 8, map_h + 8)
    pygame.draw.rect(screen, (30, 30, 40), map_rect, border_radius=8)
    pygame.draw.rect(screen, (100, 100, 120), map_rect, 2, border_radius=8)

    blink_on = (pygame.time.get_ticks() // 280) % 2 == 0

    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            rect = pygame.Rect(offset_x + x * preview_cell, offset_y + y * preview_cell, preview_cell, preview_cell)
            tile = maze[y][x]
            if tile == CREATIVE_TILE_WALL:
                pygame.draw.rect(screen, DARK_BLUE, rect)
            elif tile == CREATIVE_TILE_PATH:
                pygame.draw.rect(screen, (25, 25, 35), rect)
                pygame.draw.rect(screen, (45, 45, 55), rect, 1)
            elif tile == CREATIVE_TILE_DOT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 2)
            elif tile == CREATIVE_TILE_PACGOMME:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, YELLOW, rect.center, 4)
            elif tile == CREATIVE_TILE_EXIT:
                pygame.draw.rect(screen, BLACK, rect)
                pygame.draw.circle(screen, (40, 220, 255), rect.center, max(3, preview_cell // 3), 1)
                pygame.draw.circle(screen, (120, 255, 255), rect.center, max(2, preview_cell // 5))
            else:
                pygame.draw.rect(screen, BLACK, rect)

    # Fantômes
    for i, ghost in enumerate(creative_ghosts):
        gx, gy = ghost['x'], ghost['y']
        center = (offset_x + gx * preview_cell + preview_cell // 2, offset_y + gy * preview_cell + preview_cell // 2)
        gcolor = hunter_display_color(normalize_ghost_color(ghost.get('color', BLUE)))
        is_selected = selected_kind == "ghost" and i == selected_index
        if is_selected and not blink_on:
            continue
        radius = preview_cell // 2 - 1
        draw_hunter_body(screen, center[0], center[1], radius, gcolor)
        if is_selected:
            pygame.draw.circle(screen, MUNCHER_TEAL, center, radius + 2, 2)
        num = get_game_font(14).render(str(i + 1), True, WHITE)
        screen.blit(num, num.get_rect(center=(center[0], center[1] + 1)))

    # Muncher (spawn)
    spawn_x, spawn_y = find_creative_spawn(maze, creative_ghosts, spawn)
    pc = (offset_x + spawn_x * preview_cell + preview_cell // 2, offset_y + spawn_y * preview_cell + preview_cell // 2)
    pac_selected = selected_kind == "pacman"
    if not (pac_selected and not blink_on):
        pr = preview_cell // 2 - 1
        draw_muncher_body(screen, pc[0], pc[1], pr, MUNCHER_TEAL, (1, 0), True, BLACK)
        if pac_selected:
            pygame.draw.circle(screen, (255, 140, 0), pc, pr + 2, 2)

    # Légende à droite
    info_x = offset_x + map_w + 24
    info_y = offset_y
    info1 = get_game_font(22).render("Carte créée", True, (220, 220, 235))
    screen.blit(info1, (info_x, info_y))
    info2 = get_game_font(20).render("Le sprite choisi clignote", True, (180, 185, 200))
    screen.blit(info2, (info_x, info_y + 32))
    if selected_kind == "ghost":
        info3 = get_game_font(20).render(f"Fantôme n°{selected_index + 1}", True, (180, 185, 200))
        screen.blit(info3, (info_x, info_y + 58))
        ghost_color = BLUE
        has_custom = False
        mode_name = "patrol"
        if 0 <= selected_index < len(creative_ghosts):
            ghost = creative_ghosts[selected_index]
            ghost_color = normalize_ghost_color(ghost.get('color', BLUE))
            has_custom = bool(ghost.get('custom_path'))
            mode_name = ghost.get('mode') or ghost_ai_mode_for_color(ghost_color)
        base_button = pygame.Rect(info_x, info_y + 100, 220, 50)
        perso_button = pygame.Rect(info_x, info_y + 162, 220, 50)
        pygame.draw.rect(screen, (50, 70, 110) if has_custom else (70, 110, 70), base_button, border_radius=12)
        pygame.draw.rect(screen, ghost_color, base_button, 3, border_radius=12)
        base_label = get_game_font(26).render("BASE", True, WHITE)
        screen.blit(base_label, base_label.get_rect(center=base_button.center))
        pygame.draw.rect(screen, (70, 110, 70) if has_custom else (50, 70, 110), perso_button, border_radius=12)
        pygame.draw.rect(screen, ghost_color, perso_button, 3, border_radius=12)
        perso_label = get_game_font(22).render("PERSONNALISER", True, WHITE)
        screen.blit(perso_label, perso_label.get_rect(center=perso_button.center))
        mode_labels = dict(GHOST_MOVE_MODES)
        hint_text = "Chemin personnalisé" if has_custom else mode_labels.get(mode_name, mode_name)
        mode_hint = get_game_font(18).render(hint_text, True, (180, 185, 200))
        screen.blit(mode_hint, mode_hint.get_rect(centerx=perso_button.centerx, top=perso_button.bottom + 8))
    else:
        info3 = get_game_font(20).render("Muncher (spawn)", True, (180, 185, 200))
        screen.blit(info3, (info_x, info_y + 58))
        base_button = None
        perso_button = None

    return retour_button, base_button, perso_button
