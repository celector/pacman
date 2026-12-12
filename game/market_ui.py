"""Écran du marché skins et accessoires (draw_skin_menu)."""

import pygame

from game.backgrounds import draw_light_gallery_background
from game.constants import BLACK, WHITE, WINDOW_HEIGHT, WINDOW_WIDTH
from game.assets import draw_retour_button, make_retour_button_rect
from game.catalog import (
    ACCESSORIES_PERMANENT,
    ACCESSORY_TYPES_PERMANENT,
    SHAPE_SKINS,
    draw_accessory_icon,
    draw_shape_skin,
    get_active_shop_event_days_left,
    get_active_shop_event_label,
    get_shape_skin_price,
    is_shop_item_available,
    seasonal_accessories_for_display,
    seasonal_skins_for_display,
)
from game.market_data import build_market_left_entries, get_vente_sell_prices, market_selection_is_valid

def draw_skin_menu(screen, active_tab="skin", selected_skin=None, inventaire_items=None,
                   jeton_poche=0, crown_poche=0, gemme_poche=0, scroll_offset=0, capacite_items=None,
                   bon_marche_ameliore=False, owned_skins=None, owned_accessories=None, equipped_accessories=None,
                   market_search="", market_selected_slot=None, market_price_p="", market_price_c="", market_price_g="",
                   market_focus=None, market_listings=None, seller_index=None, seller_name="",
                   market_scroll_left=0, market_scroll_right=0, seen_cosmetics=None):
    """Hub Skin à onglets : RETOUR + onglets collés en haut, contenu en dessous."""
    if inventaire_items is None:
        inventaire_items = {}
    if capacite_items is None:
        capacite_items = []
    if owned_skins is None:
        owned_skins = []
    if owned_accessories is None:
        owned_accessories = []
    if equipped_accessories is None:
        equipped_accessories = {}
    if market_listings is None:
        market_listings = []

    draw_light_gallery_background(screen, active_tab)

    retour_button = make_retour_button_rect(10, 8)
    font_retour = pygame.font.Font(None, 32)
    font_btn = pygame.font.Font(None, 34)
    button_height = 48
    button_gap = 8
    margin_x = 16
    tab_y = 50
    usable = WINDOW_WIDTH - margin_x * 2 - button_gap * 2
    button_width = usable // 3
    start_x = margin_x
    top_radius = 16

    skin_button = pygame.Rect(start_x, tab_y, button_width, button_height)
    accessoire_button = pygame.Rect(start_x + button_width + button_gap, tab_y, button_width, button_height)
    vente_button = pygame.Rect(start_x + (button_width + button_gap) * 2, tab_y, button_width, button_height)
    content_top = tab_y + button_height

    tab_defs = (
        ("skin", skin_button, "SKIN", (200, 100, 180), WHITE),
        ("accessoire", accessoire_button, "ACCESSOIRE", (80, 140, 200), WHITE),
        ("vente", vente_button, "VENTE", (255, 160, 40), BLACK),
    )

    skin_rects = []
    accessory_rects = []
    vente_item_rects = {}
    sell_prices = get_vente_sell_prices(capacite_items, bon_marche_ameliore)
    search_rect = None
    price_p_rect = price_c_rect = price_g_rect = list_btn = None
    market_buy_rects = {}
    market_cancel_rects = {}

    if active_tab == "skin":
        n = len(SHAPE_SKINS)
        spacing = WINDOW_WIDTH // (n + 1)
        radius = 28
        font_name = pygame.font.Font(None, 20)
        font_price = pygame.font.Font(None, 16)
        font_row = pygame.font.Font(None, 26)
        font_season = pygame.font.Font(None, 18)
        t = pygame.time.get_ticks() / 1000.0

        # Solde en haut à droite de la zone contenu
        bal = pygame.font.Font(None, 22)
        bal_text = bal.render(f"OrbeCoins {jeton_poche}  |  Couronnes {crown_poche}  |  Gemmes {gemme_poche}", True, BLACK)
        screen.blit(bal_text, bal_text.get_rect(center=(WINDOW_WIDTH // 2, content_top + 14)))

        def _draw_skin_row(skins, y, animated_row, seasonal_row=False):
            count = len(skins)
            if count <= 0:
                return
            row_spacing = WINDOW_WIDTH // (count + 1)
            for i, skin in enumerate(skins):
                cx = row_spacing * (i + 1)
                skin_id = skin["id"] + ("_anim" if animated_row else "")
                selected = selected_skin == skin_id
                owned = skin_id in owned_skins
                available = is_shop_item_available(skin)
                if seasonal_row:
                    card_rect = pygame.Rect(cx - 52, y - 40, 104, 108)
                    pygame.draw.rect(screen, (28, 34, 58), card_rect, border_radius=12)
                    card_border = (255, 224, 70) if selected else ((80, 220, 140) if owned else (215, 165, 65))
                    pygame.draw.rect(screen, card_border, card_rect, 2, border_radius=12)
                draw_shape_skin(screen, skin["id"], cx, y, radius, skin["color"], t=t, selected=selected, animated=(animated_row or seasonal_row))
                name_col = WHITE if seasonal_row else BLACK
                label = font_name.render(skin["name"], True, name_col)
                screen.blit(label, label.get_rect(center=(cx, y + radius + (19 if seasonal_row else 15))))
                if owned:
                    status = font_price.render("Possédé", True, (90, 240, 145) if seasonal_row else (0, 140, 40))
                elif seasonal_row and not available:
                    status = font_price.render("Limité expiré", True, (220, 165, 105))
                else:
                    price = get_shape_skin_price(skin_id)
                    pacoins, crowns, gems = price
                    status = font_price.render(f"{pacoins}p {crowns}c {gems}g", True, (255, 215, 110) if seasonal_row else (120, 60, 60))
                screen.blit(status, status.get_rect(center=(cx, y + radius + (34 if seasonal_row else 30))))
                hit = pygame.Rect(cx - radius - 14, y - radius - 10, (radius + 14) * 2, (radius + 10) * 2 + 38)
                skin_rects.append((skin_id, hit))

        row1 = font_row.render("Sans animation", True, (60, 60, 60))
        screen.blit(row1, row1.get_rect(center=(WINDOW_WIDTH // 2, content_top + 34)))
        _draw_skin_row(SHAPE_SKINS, content_top + 74, False)

        row2 = font_row.render("Animés", True, (60, 60, 60))
        screen.blit(row2, row2.get_rect(center=(WINDOW_WIDTH // 2, content_top + 166)))
        _draw_skin_row(SHAPE_SKINS, content_top + 206, True)

        # Section limitée — panneau premium sombre/doré (rotation 1 à 2 semaines)
        panel_rect = pygame.Rect(14, content_top + 282, WINDOW_WIDTH - 28, WINDOW_HEIGHT - (content_top + 290))
        pygame.draw.rect(screen, (16, 20, 38), panel_rect, border_radius=16)
        pygame.draw.rect(screen, (245, 192, 65), panel_rect, 2, border_radius=16)
        season_y = panel_rect.y + 18
        days_left = get_active_shop_event_days_left()
        title_txt = f"LIMITÉ — {get_active_shop_event_label()}"
        row3 = font_season.render(title_txt, True, (255, 218, 95))
        screen.blit(row3, row3.get_rect(center=(WINDOW_WIDTH // 2, season_y)))
        sub_txt = font_price.render(f"Change toutes les 1 à 2 semaines · Reste {days_left} jour{'s' if days_left > 1 else ''}", True, (175, 205, 240))
        screen.blit(sub_txt, sub_txt.get_rect(center=(WINDOW_WIDTH // 2, season_y + 16)))
        seasonal_row_skins = seasonal_skins_for_display(owned_skins, seen_cosmetics)
        if seasonal_row_skins:
            first = seasonal_row_skins[:5]
            rest = seasonal_row_skins[5:10]
            _draw_skin_row(first, season_y + 68, False, seasonal_row=True)
            if rest:
                _draw_skin_row(rest, season_y + 174, False, seasonal_row=True)
        else:
            empty = font_season.render("Aucun skin limité pour le moment", True, (160, 170, 190))
            screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, season_y + 72)))
    elif active_tab == "accessoire":
        bal = pygame.font.Font(None, 22)
        bal_text = bal.render(f"OrbeCoins {jeton_poche}  |  Couronnes {crown_poche}  |  Gemmes {gemme_poche}", True, BLACK)
        screen.blit(bal_text, bal_text.get_rect(center=(WINDOW_WIDTH // 2, content_top + 14)))
        font_row = pygame.font.Font(None, 22)
        font_name = pygame.font.Font(None, 18)
        font_price = pygame.font.Font(None, 15)
        font_season = pygame.font.Font(None, 18)
        type_labels = {
            "lunette": "Lunettes",
            "casquette": "Casquettes",
            "pistolet": "Pistolets",
        }
        row_y = content_top + 28
        for acc_type in ACCESSORY_TYPES_PERMANENT:
            items = [a for a in ACCESSORIES_PERMANENT if a["type"] == acc_type]
            title = font_row.render(type_labels.get(acc_type, acc_type), True, (45, 52, 68))
            screen.blit(title, (14, row_y + 22))
            n = max(1, len(items))
            spacing = WINDOW_WIDTH // (n + 1)
            icon_y = row_y + 38
            for i, acc in enumerate(items):
                cx = spacing * (i + 1)
                equipped = equipped_accessories.get(acc_type) == acc["id"]
                owned = acc["id"] in owned_accessories
                card_r = pygame.Rect(cx - 56, icon_y - 28, 112, 78)
                pygame.draw.rect(screen, (244, 247, 253), card_r, border_radius=10)
                pygame.draw.rect(screen, (245, 195, 45) if equipped else ((70, 190, 120) if owned else (210, 218, 232)), card_r, 2 if equipped else 1, border_radius=10)
                draw_accessory_icon(screen, acc["id"], cx, icon_y - 2, scale=0.92, selected=equipped)
                short = acc["name"].split()[-1].capitalize()
                short_surf = font_name.render(short, True, BLACK)
                screen.blit(short_surf, short_surf.get_rect(center=(cx, icon_y + 27)))
                if owned:
                    status = font_price.render("Équipé" if equipped else "Possédé", True, (0, 140, 40) if equipped else (0, 120, 80))
                else:
                    p, c, g = acc["price"]
                    status = font_price.render(f"{p}p {c}c {g}g", True, (120, 60, 60))
                screen.blit(status, status.get_rect(center=(cx, icon_y + 41)))
                hit = pygame.Rect(cx - 56, icon_y - 28, 112, 78)
                accessory_rects.append((acc["id"], hit))
            row_y += 92

        # Section limitée — panneau premium sombre/doré (rotation 1 à 2 semaines)
        panel_top = max(row_y + 4, content_top + 306)
        panel_rect = pygame.Rect(14, panel_top, WINDOW_WIDTH - 28, WINDOW_HEIGHT - panel_top - 8)
        pygame.draw.rect(screen, (16, 20, 38), panel_rect, border_radius=16)
        pygame.draw.rect(screen, (245, 192, 65), panel_rect, 2, border_radius=16)
        days_left = get_active_shop_event_days_left()
        title = font_season.render(f"LIMITÉ — {get_active_shop_event_label()}", True, (255, 218, 95))
        screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, panel_rect.y + 18)))
        sub_txt = font_price.render(f"Change toutes les 1 à 2 semaines · Reste {days_left} jour{'s' if days_left > 1 else ''}", True, (175, 205, 240))
        screen.blit(sub_txt, sub_txt.get_rect(center=(WINDOW_WIDTH // 2, panel_rect.y + 34)))

        seasonal_items = seasonal_accessories_for_display(owned_accessories, seen_cosmetics)
        icon_y = panel_rect.y + 94
        if seasonal_items:
            rows = [seasonal_items[i:i + 5] for i in range(0, min(10, len(seasonal_items)), 5)]
            for row_items in rows:
                n = len(row_items)
                spacing = WINDOW_WIDTH // (n + 1)
                for i, acc in enumerate(row_items):
                    cx = spacing * (i + 1)
                    equipped = equipped_accessories.get("saisonnier") == acc["id"]
                    owned = acc["id"] in owned_accessories
                    available = is_shop_item_available(acc)
                    card_rect = pygame.Rect(cx - 54, icon_y - 42, 108, 108)
                    pygame.draw.rect(screen, (28, 34, 58), card_rect, border_radius=12)
                    card_border = (255, 224, 70) if equipped else ((80, 220, 140) if owned else (215, 165, 65))
                    pygame.draw.rect(screen, card_border, card_rect, 2, border_radius=12)
                    draw_accessory_icon(screen, acc["id"], cx, icon_y - 4, scale=1.0, selected=equipped)
                    short = acc["name"]
                    if len(short) > 13:
                        short = short[:12] + "…"
                    short_surf = font_name.render(short, True, WHITE)
                    screen.blit(short_surf, short_surf.get_rect(center=(cx, icon_y + 36)))
                    if owned:
                        status = font_price.render("Équipé" if equipped else "Possédé", True, (90, 240, 145))
                    elif not available:
                        status = font_price.render("Limité expiré", True, (220, 165, 105))
                    else:
                        p, c, g = acc["price"]
                        status = font_price.render(f"{p}p {c}c {g}g", True, (255, 215, 110))
                    screen.blit(status, status.get_rect(center=(cx, icon_y + 51)))
                    hit = pygame.Rect(cx - 54, icon_y - 42, 108, 108)
                    accessory_rects.append((acc["id"], hit))
                icon_y += 112
        else:
            empty = font_season.render("Aucun accessoire limité pour le moment", True, (160, 170, 190))
            screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, icon_y)))
    elif active_tab == "vente":
        search_q = (market_search or "").strip().lower()
        mid_x = WINDOW_WIDTH // 2
        search_rect = pygame.Rect(20, content_top + 8, WINDOW_WIDTH - 40, 34)
        pygame.draw.rect(screen, (245, 245, 245), search_rect, border_radius=8)
        pygame.draw.rect(screen, (40, 120, 220) if market_focus == "search" else BLACK, search_rect, 2, border_radius=8)
        font_search = pygame.font.Font(None, 26)
        search_label = market_search if market_search else "Rechercher un objet..."
        search_color = BLACK if market_search else (140, 140, 140)
        screen.blit(font_search.render(search_label, True, search_color), (search_rect.x + 10, search_rect.y + 7))

        bal = pygame.font.Font(None, 22)
        bal_text = bal.render(f"OrbeCoins {jeton_poche}  |  Couronnes {crown_poche}  |  Gemmes {gemme_poche}", True, BLACK)
        screen.blit(bal_text, (20, content_top + 48))

        # Colonnes
        left_panel = pygame.Rect(12, content_top + 72, mid_x - 20, WINDOW_HEIGHT - content_top - 84)
        right_panel = pygame.Rect(mid_x + 8, content_top + 72, mid_x - 20, WINDOW_HEIGHT - content_top - 84)
        pygame.draw.rect(screen, (250, 250, 252), left_panel, border_radius=10)
        pygame.draw.rect(screen, (252, 248, 240), right_panel, border_radius=10)
        pygame.draw.rect(screen, (180, 180, 190), left_panel, 2, border_radius=10)
        pygame.draw.rect(screen, (180, 160, 120), right_panel, 2, border_radius=10)

        font_h = pygame.font.Font(None, 28)
        screen.blit(font_h.render("Mes skins / accessoires", True, BLACK), (left_panel.x + 10, left_panel.y + 8))
        screen.blit(font_h.render("Marché / mes annonces", True, BLACK), (right_panel.x + 10, right_panel.y + 8))
        pygame.draw.line(screen, (200, 200, 200), (mid_x, left_panel.y + 4), (mid_x, left_panel.bottom - 4), 2)

        font_item = pygame.font.Font(None, 20)
        font_small = pygame.font.Font(None, 18)
        row_h = 32
        list_top = left_panel.y + 40
        list_bottom = left_panel.bottom - 110 if market_selection_is_valid(
            market_selected_slot, inventaire_items, owned_skins, owned_accessories
        ) else left_panel.bottom - 12

        # Gauche : skins + accessoires
        left_items = build_market_left_entries(inventaire_items, owned_skins, owned_accessories, search_q)

        for idx, entry in enumerate(left_items):
            key = entry["key"]
            name = entry["label"]
            y = list_top + idx * row_h - market_scroll_left
            if y + row_h < list_top or y > list_bottom:
                rect = pygame.Rect(left_panel.x + 8, y, left_panel.width - 16, row_h - 2)
                vente_item_rects[key] = rect
                continue
            rect = pygame.Rect(left_panel.x + 8, y, left_panel.width - 16, row_h - 2)
            selected = market_selected_slot == key
            kind = entry["kind"]
            if selected:
                bg = (200, 230, 255)
            elif kind == "skin":
                bg = (245, 230, 250)
            elif kind == "accessory":
                bg = (225, 240, 255)
            else:
                bg = (230, 230, 235)
            pygame.draw.rect(screen, bg, rect, border_radius=4)
            pygame.draw.rect(screen, (40, 100, 200) if selected else (120, 120, 120), rect, 2 if selected else 1, border_radius=4)
            screen.blit(font_item.render(str(name)[:30], True, BLACK), (rect.x + 6, rect.y + 6))
            vente_item_rects[key] = rect

        # Zone prix + bouton vendre
        price_p_rect = price_c_rect = price_g_rect = list_btn = None
        if market_selection_is_valid(market_selected_slot, inventaire_items, owned_skins, owned_accessories):
            box_y = left_panel.bottom - 100
            screen.blit(font_small.render("Prix de vente :", True, BLACK), (left_panel.x + 10, box_y))
            price_p_rect = pygame.Rect(left_panel.x + 10, box_y + 22, 70, 28)
            price_c_rect = pygame.Rect(left_panel.x + 90, box_y + 22, 70, 28)
            price_g_rect = pygame.Rect(left_panel.x + 170, box_y + 22, 70, 28)
            for rect, val, focus_key, lbl in (
                (price_p_rect, market_price_p, "price_p", "P"),
                (price_c_rect, market_price_c, "price_c", "C"),
                (price_g_rect, market_price_g, "price_g", "G"),
            ):
                active = market_focus == focus_key
                pygame.draw.rect(screen, WHITE, rect, border_radius=4)
                pygame.draw.rect(screen, (40, 120, 220) if active else BLACK, rect, 2, border_radius=4)
                txt = val if val != "" else "0"
                screen.blit(font_small.render(f"{lbl}:{txt}", True, BLACK), (rect.x + 4, rect.y + 5))
            list_btn = pygame.Rect(left_panel.x + 10, box_y + 58, left_panel.width - 20, 32)
            pygame.draw.rect(screen, (255, 140, 40), list_btn, border_radius=6)
            pygame.draw.rect(screen, BLACK, list_btn, 2, border_radius=6)
            put_txt = font_item.render("METTRE EN VENTE", True, BLACK)
            screen.blit(put_txt, put_txt.get_rect(center=list_btn.center))

        # Droite : marché (annonces des autres + les miennes à retirer)
        market_buy_rects = {}
        market_cancel_rects = {}
        others = []
        for listing in market_listings:
            kind = listing.get("item_category", "")
            if kind not in ("skin", "accessory"):
                continue
            name = listing.get("item_name", listing.get("item_type", "?"))
            if search_q and search_q not in str(name).lower() and search_q not in str(listing.get("item_type", "")).lower() and search_q not in str(listing.get("seller_name", "")).lower() and search_q not in str(kind).lower():
                continue
            others.append(listing)

        right_list_top = right_panel.y + 40
        for idx, listing in enumerate(others):
            y = right_list_top + idx * 54 - market_scroll_right
            if y + 50 < right_list_top or y > right_panel.bottom - 8:
                continue
            card = pygame.Rect(right_panel.x + 8, y, right_panel.width - 16, 50)
            is_mine = seller_index is not None and listing.get("seller_index") == seller_index
            pygame.draw.rect(screen, (255, 245, 230) if is_mine else (255, 255, 255), card, border_radius=6)
            pygame.draw.rect(screen, (200, 120, 40) if is_mine else (160, 140, 100), card, 1, border_radius=6)
            name = listing.get("item_name", listing.get("item_type", "?"))
            seller = listing.get("seller_name", "?")
            kind = listing.get("item_category", "skin")
            kind_lbl = {"skin": "Skin", "accessory": "Accessoire"}.get(kind, "Skin")
            pp = int(listing.get("price_pacoins", 0) or 0)
            pc = int(listing.get("price_crowns", 0) or 0)
            pg = int(listing.get("price_gems", 0) or 0)
            screen.blit(font_item.render(f"{kind_lbl}: {str(name)[:18]}", True, BLACK), (card.x + 6, card.y + 4))
            owner_lbl = "toi" if is_mine else str(seller)
            screen.blit(font_small.render(f"par {owner_lbl}  ·  {pp}p {pc}c {pg}g", True, (80, 80, 80)), (card.x + 6, card.y + 24))
            action_btn = pygame.Rect(card.right - 78, card.y + 10, 70, 30)
            if is_mine:
                pygame.draw.rect(screen, (200, 70, 70), action_btn, border_radius=5)
                pygame.draw.rect(screen, BLACK, action_btn, 1, border_radius=5)
                cancel_lbl = font_small.render("RETIRER", True, WHITE)
                screen.blit(cancel_lbl, cancel_lbl.get_rect(center=action_btn.center))
                market_cancel_rects[listing.get("id")] = action_btn
            else:
                can_buy = jeton_poche >= pp and crown_poche >= pc and gemme_poche >= pg
                pygame.draw.rect(screen, (60, 180, 90) if can_buy else (140, 140, 140), action_btn, border_radius=5)
                pygame.draw.rect(screen, BLACK, action_btn, 1, border_radius=5)
                buy_lbl = font_small.render("ACHETER", True, WHITE)
                screen.blit(buy_lbl, buy_lbl.get_rect(center=action_btn.center))
                market_buy_rects[listing.get("id")] = action_btn

    # En-tête collé (RETOUR + onglets) redessiné par-dessus le contenu
    pygame.draw.rect(screen, WHITE, (0, 0, WINDOW_WIDTH, content_top))
    draw_retour_button(screen, retour_button)
    for key, rect, label, color, text_color in tab_defs:
        active = active_tab == key
        draw_color = color if active else tuple(max(0, c - 55) for c in color)
        pygame.draw.rect(
            screen, draw_color, rect,
            border_top_left_radius=top_radius,
            border_top_right_radius=top_radius,
            border_bottom_left_radius=0,
            border_bottom_right_radius=0,
        )
        pygame.draw.rect(
            screen, BLACK if active else (80, 80, 80), rect, 4 if active else 2,
            border_top_left_radius=top_radius,
            border_top_right_radius=top_radius,
            border_bottom_left_radius=0,
            border_bottom_right_radius=0,
        )
        text = font_btn.render(label, True, text_color)
        screen.blit(text, text.get_rect(center=rect.center))
    pygame.draw.line(screen, (180, 180, 180), (0, content_top), (WINDOW_WIDTH, content_top), 2)

    return {
        "retour": retour_button,
        "skin": skin_button,
        "accessoire": accessoire_button,
        "vente": vente_button,
        "skin_rects": skin_rects,
        "accessory_rects": accessory_rects,
        "vente_item_rects": vente_item_rects,
        "vente_sell_prices": sell_prices,
        "content_top": content_top,
        "search_rect": search_rect,
        "price_p_rect": price_p_rect,
        "price_c_rect": price_c_rect,
        "price_g_rect": price_g_rect,
        "list_btn": list_btn,
        "market_buy_rects": market_buy_rects,
        "market_cancel_rects": market_cancel_rects,
    }
