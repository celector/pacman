"""Écran du marché skins et accessoires (draw_skin_menu)."""

import pygame

from game.backgrounds import draw_exceptional_skin_background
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

    draw_exceptional_skin_background(screen, active_tab)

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
        ("skin", skin_button, "SKIN", (205, 85, 195), WHITE),
        ("accessoire", accessoire_button, "ACCESSOIRE", (60, 150, 230), WHITE),
        ("vente", vente_button, "VENTE", (245, 165, 45), (25, 16, 6)),
    )

    def _draw_balance_pill(cy):
        pill_w, pill_h = 416, 24
        pill = pygame.Surface((pill_w, pill_h), pygame.SRCALPHA)
        pygame.draw.rect(pill, (12, 16, 34, 190), (0, 0, pill_w, pill_h), border_radius=12)
        pygame.draw.rect(pill, (185, 165, 235, 120), (0, 0, pill_w, pill_h), 1, border_radius=12)
        screen.blit(pill, (WINDOW_WIDTH // 2 - pill_w // 2, cy - pill_h // 2))
        bal = pygame.font.Font(None, 21)
        parts = (
            (f"OrbeCoins {jeton_poche}", (255, 224, 95)),
            ("   |   ", (140, 150, 185)),
            (f"Couronnes {crown_poche}", (255, 192, 72)),
            ("   |   ", (140, 150, 185)),
            (f"Gemmes {gemme_poche}", (100, 235, 255)),
        )
        surfs = [bal.render(txt, True, col) for txt, col in parts]
        total_w = sum(s.get_width() for s in surfs)
        x = WINDOW_WIDTH // 2 - total_w // 2
        for s in surfs:
            screen.blit(s, (x, cy - s.get_height() // 2))
            x += s.get_width()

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
        radius = 26
        font_name = pygame.font.Font(None, 20)
        font_price = pygame.font.Font(None, 16)
        font_row = pygame.font.Font(None, 24)
        font_season = pygame.font.Font(None, 18)
        t = pygame.time.get_ticks() / 1000.0

        _draw_balance_pill(content_top + 16)

        def _draw_skin_row(skins, y, animated_row, seasonal_row=False, compact=False):
            count = len(skins)
            if count <= 0:
                return
            row_spacing = WINDOW_WIDTH // (count + 1)
            r_use = 20 if compact else radius
            for i, skin in enumerate(skins):
                cx = row_spacing * (i + 1)
                skin_id = skin["id"] + ("_anim" if animated_row else "")
                selected = selected_skin == skin_id
                owned = skin_id in owned_skins
                available = is_shop_item_available(skin)
                if seasonal_row:
                    card_h = 84 if compact else 106
                    top_off = 28 if compact else 38
                    card_rect = pygame.Rect(cx - 52, y - top_off, 104, card_h)
                    card_s = pygame.Surface((card_rect.w, card_rect.h), pygame.SRCALPHA)
                    pygame.draw.rect(card_s, (26, 30, 56, 225), (0, 0, card_rect.w, card_rect.h), border_radius=12)
                    card_border = (255, 224, 70) if selected else ((80, 230, 145) if owned else (225, 175, 70))
                    pygame.draw.rect(card_s, (*card_border, 240), (0, 0, card_rect.w, card_rect.h), 2, border_radius=12)
                    screen.blit(card_s, card_rect.topleft)
                else:
                    card_rect = pygame.Rect(cx - 49, y - 34, 98, 96)
                    card_s = pygame.Surface((card_rect.w, card_rect.h), pygame.SRCALPHA)
                    pygame.draw.rect(card_s, (22, 18, 44, 180), (0, 0, card_rect.w, card_rect.h), border_radius=11)
                    card_border = (255, 224, 70) if selected else ((85, 225, 145) if owned else (155, 115, 215))
                    pygame.draw.rect(card_s, (*card_border, 215 if (selected or owned) else 120), (0, 0, card_rect.w, card_rect.h), 2 if selected else 1, border_radius=11)
                    screen.blit(card_s, card_rect.topleft)
                draw_shape_skin(screen, skin["id"], cx, y, r_use, skin["color"], t=t, selected=selected, animated=(animated_row or seasonal_row))
                name_y = y + r_use + (13 if compact else (19 if seasonal_row else 15))
                stat_y = y + r_use + (27 if compact else (34 if seasonal_row else 30))
                label = font_name.render(skin["name"], True, WHITE)
                screen.blit(label, label.get_rect(center=(cx, name_y)))
                if owned:
                    status = font_price.render("Possédé", True, (95, 245, 155))
                elif seasonal_row and not available:
                    status = font_price.render("Limité expiré", True, (235, 175, 110))
                else:
                    price = get_shape_skin_price(skin_id)
                    pacoins, crowns, gems = price
                    status = font_price.render(f"{pacoins}p {crowns}c {gems}g", True, (255, 218, 115) if seasonal_row else (225, 195, 245))
                screen.blit(status, status.get_rect(center=(cx, stat_y)))
                hit = card_rect
                skin_rects.append((skin_id, hit))

        row1 = font_row.render("Sans animation", True, (240, 220, 255))
        screen.blit(row1, row1.get_rect(center=(WINDOW_WIDTH // 2, content_top + 38)))
        _draw_skin_row(SHAPE_SKINS, content_top + 82, False)

        row2 = font_row.render("Animés", True, (255, 215, 245))
        screen.blit(row2, row2.get_rect(center=(WINDOW_WIDTH // 2, content_top + 166)))
        _draw_skin_row(SHAPE_SKINS, content_top + 210, True)

        # Section limitée — panneau premium sombre/doré (rotation 1 à 2 semaines)
        panel_rect = pygame.Rect(14, content_top + 286, WINDOW_WIDTH - 28, WINDOW_HEIGHT - (content_top + 294))
        panel_s = pygame.Surface((panel_rect.w, panel_rect.h), pygame.SRCALPHA)
        pygame.draw.rect(panel_s, (12, 14, 30, 218), (0, 0, panel_rect.w, panel_rect.h), border_radius=16)
        pygame.draw.rect(panel_s, (245, 195, 68, 240), (0, 0, panel_rect.w, panel_rect.h), 2, border_radius=16)
        screen.blit(panel_s, panel_rect.topleft)
        season_y = panel_rect.y + 18
        days_left = get_active_shop_event_days_left()
        title_txt = f"LIMITÉ — {get_active_shop_event_label()}"
        row3 = font_season.render(title_txt, True, (255, 222, 100))
        screen.blit(row3, row3.get_rect(center=(WINDOW_WIDTH // 2, season_y)))
        sub_txt = font_price.render(f"Change toutes les 1 à 2 semaines · Reste {days_left} jour{'s' if days_left > 1 else ''}", True, (185, 215, 248))
        screen.blit(sub_txt, sub_txt.get_rect(center=(WINDOW_WIDTH // 2, season_y + 16)))
        seasonal_row_skins = seasonal_skins_for_display(owned_skins, seen_cosmetics)
        if seasonal_row_skins:
            first = seasonal_row_skins[:5]
            rest = seasonal_row_skins[5:10]
            if rest:
                _draw_skin_row(first, season_y + 56, False, seasonal_row=True, compact=True)
                _draw_skin_row(rest, season_y + 146, False, seasonal_row=True, compact=True)
            else:
                _draw_skin_row(first, season_y + 84, False, seasonal_row=True, compact=False)
        else:
            empty = font_season.render("Aucun skin limité pour le moment", True, (165, 175, 200))
            screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, season_y + 72)))
    elif active_tab == "accessoire":
        _draw_balance_pill(content_top + 16)
        font_row = pygame.font.Font(None, 22)
        font_name = pygame.font.Font(None, 18)
        font_price = pygame.font.Font(None, 15)
        font_season = pygame.font.Font(None, 18)
        type_labels = {
            "lunette": "Lunettes",
            "casquette": "Casquettes",
            "pistolet": "Pistolets",
        }
        row_y = content_top + 32
        for acc_type in ACCESSORY_TYPES_PERMANENT:
            items = [a for a in ACCESSORIES_PERMANENT if a["type"] == acc_type]
            title = font_row.render(type_labels.get(acc_type, acc_type), True, (195, 232, 255))
            screen.blit(title, (14, row_y + 22))
            n = max(1, len(items))
            spacing = WINDOW_WIDTH // (n + 1)
            icon_y = row_y + 38
            for i, acc in enumerate(items):
                cx = spacing * (i + 1)
                equipped = equipped_accessories.get(acc_type) == acc["id"]
                owned = acc["id"] in owned_accessories
                card_r = pygame.Rect(cx - 56, icon_y - 28, 112, 78)
                card_s = pygame.Surface((card_r.w, card_r.h), pygame.SRCALPHA)
                pygame.draw.rect(card_s, (16, 26, 52, 190), (0, 0, card_r.w, card_r.h), border_radius=10)
                c_b = (255, 215, 65) if equipped else ((85, 225, 145) if owned else (110, 175, 235))
                pygame.draw.rect(card_s, (*c_b, 235 if equipped else (195 if owned else 120)), (0, 0, card_r.w, card_r.h), 2 if equipped else 1, border_radius=10)
                screen.blit(card_s, card_r.topleft)
                draw_accessory_icon(screen, acc["id"], cx, icon_y - 2, scale=0.92, selected=equipped)
                short = acc["name"].split()[-1].capitalize()
                short_surf = font_name.render(short, True, WHITE)
                screen.blit(short_surf, short_surf.get_rect(center=(cx, icon_y + 27)))
                if owned:
                    status = font_price.render("Équipé" if equipped else "Possédé", True, (95, 245, 155))
                else:
                    p, c, g = acc["price"]
                    status = font_price.render(f"{p}p {c}c {g}g", True, (195, 222, 250))
                screen.blit(status, status.get_rect(center=(cx, icon_y + 41)))
                hit = pygame.Rect(cx - 56, icon_y - 28, 112, 78)
                accessory_rects.append((acc["id"], hit))
            row_y += 90

        # Section limitée — panneau premium sombre/doré (rotation 1 à 2 semaines)
        panel_top = max(row_y + 4, content_top + 306)
        panel_rect = pygame.Rect(14, panel_top, WINDOW_WIDTH - 28, WINDOW_HEIGHT - panel_top - 8)
        panel_s = pygame.Surface((panel_rect.w, panel_rect.h), pygame.SRCALPHA)
        pygame.draw.rect(panel_s, (12, 16, 34, 220), (0, 0, panel_rect.w, panel_rect.h), border_radius=16)
        pygame.draw.rect(panel_s, (245, 195, 68, 240), (0, 0, panel_rect.w, panel_rect.h), 2, border_radius=16)
        screen.blit(panel_s, panel_rect.topleft)
        days_left = get_active_shop_event_days_left()
        title = font_season.render(f"LIMITÉ — {get_active_shop_event_label()}", True, (255, 222, 100))
        screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, panel_rect.y + 18)))
        sub_txt = font_price.render(f"Change toutes les 1 à 2 semaines · Reste {days_left} jour{'s' if days_left > 1 else ''}", True, (185, 215, 248))
        screen.blit(sub_txt, sub_txt.get_rect(center=(WINDOW_WIDTH // 2, panel_rect.y + 34)))

        seasonal_items = seasonal_accessories_for_display(owned_accessories, seen_cosmetics)
        if seasonal_items:
            rows = [seasonal_items[i:i + 5] for i in range(0, min(10, len(seasonal_items)), 5)]
            compact_acc = len(rows) > 1
            icon_y = panel_rect.y + (76 if compact_acc else 102)
            for row_items in rows:
                n = len(row_items)
                spacing = WINDOW_WIDTH // (n + 1)
                for i, acc in enumerate(row_items):
                    cx = spacing * (i + 1)
                    equipped = equipped_accessories.get("saisonnier") == acc["id"]
                    owned = acc["id"] in owned_accessories
                    available = is_shop_item_available(acc)
                    card_h = 80 if compact_acc else 106
                    top_off = 30 if compact_acc else 42
                    card_rect = pygame.Rect(cx - 54, icon_y - top_off, 108, card_h)
                    card_s = pygame.Surface((card_rect.w, card_rect.h), pygame.SRCALPHA)
                    pygame.draw.rect(card_s, (26, 32, 58, 225), (0, 0, card_rect.w, card_rect.h), border_radius=12)
                    card_border = (255, 224, 70) if equipped else ((80, 230, 145) if owned else (225, 175, 70))
                    pygame.draw.rect(card_s, (*card_border, 240), (0, 0, card_rect.w, card_rect.h), 2, border_radius=12)
                    screen.blit(card_s, card_rect.topleft)
                    draw_accessory_icon(screen, acc["id"], cx, icon_y - (4 if not compact_acc else 5), scale=(0.76 if compact_acc else 1.0), selected=equipped)
                    short = acc["name"]
                    if len(short) > 13:
                        short = short[:12] + "…"
                    short_surf = font_name.render(short, True, WHITE)
                    screen.blit(short_surf, short_surf.get_rect(center=(cx, icon_y + (24 if compact_acc else 36))))
                    if owned:
                        status = font_price.render("Équipé" if equipped else "Possédé", True, (95, 245, 155))
                    elif not available:
                        status = font_price.render("Limité expiré", True, (235, 175, 110))
                    else:
                        p, c, g = acc["price"]
                        status = font_price.render(f"{p}p {c}c {g}g", True, (255, 218, 115))
                    screen.blit(status, status.get_rect(center=(cx, icon_y + (38 if compact_acc else 51))))
                    accessory_rects.append((acc["id"], card_rect))
                icon_y += 86 if compact_acc else 112
        else:
            empty = font_season.render("Aucun accessoire limité pour le moment", True, (165, 175, 200))
            screen.blit(empty, empty.get_rect(center=(WINDOW_WIDTH // 2, panel_rect.y + 98)))
    elif active_tab == "vente":
        search_q = (market_search or "").strip().lower()
        mid_x = WINDOW_WIDTH // 2
        search_rect = pygame.Rect(20, content_top + 10, WINDOW_WIDTH - 40, 34)
        pygame.draw.rect(screen, (28, 22, 18), search_rect, border_radius=8)
        pygame.draw.rect(screen, (255, 200, 75) if market_focus == "search" else (165, 130, 85), search_rect, 2, border_radius=8)
        font_search = pygame.font.Font(None, 26)
        search_label = market_search if market_search else "Rechercher un objet..."
        search_color = WHITE if market_search else (170, 155, 135)
        screen.blit(font_search.render(search_label, True, search_color), (search_rect.x + 10, search_rect.y + 7))

        _draw_balance_pill(content_top + 60)

        # Colonnes vitrées sombres
        left_panel = pygame.Rect(12, content_top + 78, mid_x - 20, WINDOW_HEIGHT - content_top - 90)
        right_panel = pygame.Rect(mid_x + 8, content_top + 78, mid_x - 20, WINDOW_HEIGHT - content_top - 90)
        for p_rect, fill_c, bord_c in (
            (left_panel, (22, 18, 26, 210), (195, 150, 95, 180)),
            (right_panel, (26, 18, 14, 210), (235, 175, 85, 200)),
        ):
            ps = pygame.Surface((p_rect.w, p_rect.h), pygame.SRCALPHA)
            pygame.draw.rect(ps, fill_c, (0, 0, p_rect.w, p_rect.h), border_radius=12)
            pygame.draw.rect(ps, bord_c, (0, 0, p_rect.w, p_rect.h), 2, border_radius=12)
            screen.blit(ps, p_rect.topleft)

        font_h = pygame.font.Font(None, 26)
        screen.blit(font_h.render("Mes skins / accessoires", True, (255, 232, 185)), (left_panel.x + 10, left_panel.y + 8))
        screen.blit(font_h.render("Marché / mes annonces", True, (255, 220, 130)), (right_panel.x + 10, right_panel.y + 8))

        font_item = pygame.font.Font(None, 20)
        font_small = pygame.font.Font(None, 18)
        row_h = 32
        list_top = left_panel.y + 38
        list_bottom = left_panel.bottom - 110 if market_selection_is_valid(
            market_selected_slot, inventaire_items, owned_skins, owned_accessories
        ) else left_panel.bottom - 12

        # Gauche : skins + accessoires (clippés à l'intérieur du panneau)
        left_items = build_market_left_entries(inventaire_items, owned_skins, owned_accessories, search_q)
        left_clip = pygame.Rect(left_panel.x + 2, list_top, left_panel.width - 4, max(0, list_bottom - list_top))
        prev_clip = screen.get_clip()
        screen.set_clip(left_clip)

        for idx, entry in enumerate(left_items):
            key = entry["key"]
            name = entry["label"]
            y = list_top + idx * row_h - market_scroll_left
            if y + row_h <= list_top or y >= list_bottom:
                continue
            rect = pygame.Rect(left_panel.x + 8, y, left_panel.width - 16, row_h - 2)
            selected = market_selected_slot == key
            kind = entry["kind"]
            if selected:
                bg = (68, 52, 96)
            elif kind == "skin":
                bg = (46, 30, 56)
            elif kind == "accessory":
                bg = (28, 42, 66)
            else:
                bg = (42, 38, 46)
            pygame.draw.rect(screen, bg, rect, border_radius=5)
            pygame.draw.rect(screen, (255, 210, 80) if selected else (130, 115, 145), rect, 2 if selected else 1, border_radius=5)
            screen.blit(font_item.render(str(name)[:30], True, WHITE), (rect.x + 6, rect.y + 6))
            vis_rect = rect.clip(left_clip)
            if vis_rect.height > 4:
                vente_item_rects[key] = vis_rect
        screen.set_clip(prev_clip)

        # Zone prix + bouton vendre
        price_p_rect = price_c_rect = price_g_rect = list_btn = None
        if market_selection_is_valid(market_selected_slot, inventaire_items, owned_skins, owned_accessories):
            box_y = left_panel.bottom - 100
            screen.blit(font_small.render("Prix de vente :", True, (255, 224, 150)), (left_panel.x + 10, box_y))
            price_p_rect = pygame.Rect(left_panel.x + 10, box_y + 22, 70, 28)
            price_c_rect = pygame.Rect(left_panel.x + 90, box_y + 22, 70, 28)
            price_g_rect = pygame.Rect(left_panel.x + 170, box_y + 22, 70, 28)
            for rect, val, focus_key, lbl in (
                (price_p_rect, market_price_p, "price_p", "P"),
                (price_c_rect, market_price_c, "price_c", "C"),
                (price_g_rect, market_price_g, "price_g", "G"),
            ):
                active = market_focus == focus_key
                pygame.draw.rect(screen, (36, 30, 44), rect, border_radius=4)
                pygame.draw.rect(screen, (255, 210, 75) if active else (150, 130, 110), rect, 2, border_radius=4)
                txt = val if val != "" else "0"
                screen.blit(font_small.render(f"{lbl}:{txt}", True, WHITE), (rect.x + 4, rect.y + 5))
            list_btn = pygame.Rect(left_panel.x + 10, box_y + 58, left_panel.width - 20, 32)
            pygame.draw.rect(screen, (245, 155, 40), list_btn, border_radius=6)
            pygame.draw.rect(screen, (255, 235, 175), list_btn, 2, border_radius=6)
            put_txt = font_item.render("METTRE EN VENTE", True, (28, 16, 4))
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

        right_list_top = right_panel.y + 38
        right_list_bottom = right_panel.bottom - 8
        right_clip = pygame.Rect(right_panel.x + 2, right_list_top, right_panel.width - 4, max(0, right_list_bottom - right_list_top))
        prev_clip = screen.get_clip()
        screen.set_clip(right_clip)
        for idx, listing in enumerate(others):
            y = right_list_top + idx * 54 - market_scroll_right
            if y + 50 <= right_list_top or y >= right_list_bottom:
                continue
            card = pygame.Rect(right_panel.x + 8, y, right_panel.width - 16, 50)
            is_mine = seller_index is not None and listing.get("seller_index") == seller_index
            pygame.draw.rect(screen, (58, 40, 24) if is_mine else (38, 30, 34), card, border_radius=6)
            pygame.draw.rect(screen, (245, 180, 75) if is_mine else (145, 120, 95), card, 1, border_radius=6)
            name = listing.get("item_name", listing.get("item_type", "?"))
            seller = listing.get("seller_name", "?")
            kind = listing.get("item_category", "skin")
            kind_lbl = {"skin": "Skin", "accessory": "Accessoire"}.get(kind, "Skin")
            pp = int(listing.get("price_pacoins", 0) or 0)
            pc = int(listing.get("price_crowns", 0) or 0)
            pg = int(listing.get("price_gems", 0) or 0)
            action_btn = pygame.Rect(card.right - 78, card.y + 10, 70, 30)
            max_txt_w = max(40, action_btn.x - card.x - 10)
            title_s = font_item.render(f"{kind_lbl}: {str(name)[:18]}", True, WHITE)
            screen.blit(title_s, (card.x + 6, card.y + 4), area=pygame.Rect(0, 0, min(title_s.get_width(), max_txt_w), title_s.get_height()))
            owner_lbl = "toi" if is_mine else str(seller)
            info_s = font_small.render(f"par {owner_lbl} · {pp}p {pc}c {pg}g", True, (220, 200, 165))
            screen.blit(info_s, (card.x + 6, card.y + 26), area=pygame.Rect(0, 0, min(info_s.get_width(), max_txt_w), info_s.get_height()))
            vis_btn = action_btn.clip(right_clip)
            if is_mine:
                pygame.draw.rect(screen, (200, 65, 65), action_btn, border_radius=5)
                pygame.draw.rect(screen, (255, 195, 195), action_btn, 1, border_radius=5)
                cancel_lbl = font_small.render("RETIRER", True, WHITE)
                screen.blit(cancel_lbl, cancel_lbl.get_rect(center=action_btn.center))
                if vis_btn.height > 4:
                    market_cancel_rects[listing.get("id")] = vis_btn
            else:
                can_buy = jeton_poche >= pp and crown_poche >= pc and gemme_poche >= pg
                pygame.draw.rect(screen, (55, 185, 95) if can_buy else (95, 95, 105), action_btn, border_radius=5)
                pygame.draw.rect(screen, (200, 255, 220) if can_buy else (150, 150, 160), action_btn, 1, border_radius=5)
                buy_lbl = font_small.render("ACHETER", True, WHITE)
                screen.blit(buy_lbl, buy_lbl.get_rect(center=action_btn.center))
                if vis_btn.height > 4:
                    market_buy_rects[listing.get("id")] = vis_btn
        screen.set_clip(prev_clip)

    # En-tête collé (RETOUR + onglets) translucide sombre harmonisé avec le fond
    header_bar = pygame.Surface((WINDOW_WIDTH, content_top), pygame.SRCALPHA)
    pygame.draw.rect(header_bar, (8, 10, 24, 155), (0, 0, WINDOW_WIDTH, content_top))
    screen.blit(header_bar, (0, 0))
    draw_retour_button(screen, retour_button)
    line_cols = {"skin": (235, 110, 215), "accessoire": (90, 195, 255), "vente": (255, 190, 75)}
    for key, rect, label, color, text_color in tab_defs:
        active = active_tab == key
        draw_color = color if active else tuple(max(18, int(c * 0.42)) for c in color)
        pygame.draw.rect(
            screen, draw_color, rect,
            border_top_left_radius=top_radius,
            border_top_right_radius=top_radius,
            border_bottom_left_radius=0,
            border_bottom_right_radius=0,
        )
        pygame.draw.rect(
            screen, (255, 245, 220) if active else (110, 115, 145), rect, 3 if active else 1,
            border_top_left_radius=top_radius,
            border_top_right_radius=top_radius,
            border_bottom_left_radius=0,
            border_bottom_right_radius=0,
        )
        lbl_col = text_color if active else (195, 200, 220)
        text = font_btn.render(label, True, lbl_col)
        screen.blit(text, text.get_rect(center=rect.center))
    pygame.draw.line(screen, line_cols.get(active_tab, (220, 160, 255)), (0, content_top), (WINDOW_WIDTH, content_top), 2)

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
