"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_shop(_frame):
    current_state = _frame.current_state
    SHOP = _frame.SHOP
    draw_shop = _frame.draw_shop
    screen = _frame.screen
    gameplay_tuto = _frame.gameplay_tuto
    shop_retour_button = _frame.shop_retour_button
    shop_gadget_button = _frame.shop_gadget_button
    shop_pouvoir_button = _frame.shop_pouvoir_button
    shop_objet_button = _frame.shop_objet_button
    shop_capacite_button = _frame.shop_capacite_button
    shop_vente_button = _frame.shop_vente_button
    shop_boutique_button = _frame.shop_boutique_button
    if not (current_state == SHOP):
        return False
    shop_retour_button, shop_gadget_button, shop_pouvoir_button, shop_objet_button, shop_capacite_button, shop_vente_button, shop_boutique_button = draw_shop(screen)
    gameplay_tuto.draw_shop_hub_overlay(screen, {
        "gadget": shop_gadget_button,
        "pouvoir": shop_pouvoir_button,
        "objet": shop_objet_button,
        "capacite": shop_capacite_button,
        "vente": shop_vente_button,
        "boutique": shop_boutique_button,
    })
    _frame.shop_retour_button = shop_retour_button
    _frame.shop_gadget_button = shop_gadget_button
    _frame.shop_pouvoir_button = shop_pouvoir_button
    _frame.shop_objet_button = shop_objet_button
    _frame.shop_capacite_button = shop_capacite_button
    _frame.shop_vente_button = shop_vente_button
    _frame.shop_boutique_button = shop_boutique_button
    return True


def paint_shop_gadget(_frame):
    current_state = _frame.current_state
    SHOP_GADGET = _frame.SHOP_GADGET
    draw_shop_gadget = _frame.draw_shop_gadget
    screen = _frame.screen
    jeton_poche = _frame.jeton_poche
    gadget_items = _frame.gadget_items
    crown_poche = _frame.crown_poche
    item_description = _frame.item_description
    level = _frame.level
    inventaire_items = _frame.inventaire_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    capacite_items = _frame.capacite_items
    gameplay_tuto = _frame.gameplay_tuto
    shop_gadget_retour_button = _frame.shop_gadget_retour_button
    shop_explosion_button = _frame.shop_explosion_button
    shop_vision_x_button = _frame.shop_vision_x_button
    shop_feu_button = _frame.shop_feu_button
    shop_tir_button = _frame.shop_tir_button
    shop_mort_button = _frame.shop_mort_button
    shop_bombe_button = _frame.shop_bombe_button
    shop_piege_button = _frame.shop_piege_button
    shop_tp_button = _frame.shop_tp_button
    shop_portail_button = _frame.shop_portail_button
    shop_mur_button = _frame.shop_mur_button
    if not (current_state == SHOP_GADGET):
        return False
    shop_gadget_retour_button, shop_explosion_button, shop_vision_x_button, shop_feu_button, shop_tir_button, shop_mort_button, shop_bombe_button, shop_piege_button, shop_tp_button, shop_portail_button, shop_mur_button = draw_shop_gadget(screen, jeton_poche, gadget_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
    gameplay_tuto.draw_shop_page_overlay(screen, shop_gadget_retour_button)
    _frame.shop_gadget_retour_button = shop_gadget_retour_button
    _frame.shop_explosion_button = shop_explosion_button
    _frame.shop_vision_x_button = shop_vision_x_button
    _frame.shop_feu_button = shop_feu_button
    _frame.shop_tir_button = shop_tir_button
    _frame.shop_mort_button = shop_mort_button
    _frame.shop_bombe_button = shop_bombe_button
    _frame.shop_piege_button = shop_piege_button
    _frame.shop_tp_button = shop_tp_button
    _frame.shop_portail_button = shop_portail_button
    _frame.shop_mur_button = shop_mur_button
    return True


def paint_shop_pouvoir(_frame):
    current_state = _frame.current_state
    SHOP_POUVOIR = _frame.SHOP_POUVOIR
    draw_shop_pouvoir = _frame.draw_shop_pouvoir
    screen = _frame.screen
    jeton_poche = _frame.jeton_poche
    pouvoir_items = _frame.pouvoir_items
    crown_poche = _frame.crown_poche
    item_description = _frame.item_description
    level = _frame.level
    inventaire_items = _frame.inventaire_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    capacite_items = _frame.capacite_items
    gameplay_tuto = _frame.gameplay_tuto
    shop_pouvoir_retour_button = _frame.shop_pouvoir_retour_button
    shop_longue_vue_button = _frame.shop_longue_vue_button
    shop_double_longue_vue_button = _frame.shop_double_longue_vue_button
    shop_puenteur_button = _frame.shop_puenteur_button
    shop_bon_gout_button = _frame.shop_bon_gout_button
    shop_pas_indigestion_button = _frame.shop_pas_indigestion_button
    shop_glace_button = _frame.shop_glace_button
    shop_skin_bleu_button = _frame.shop_skin_bleu_button
    shop_skin_orange_button = _frame.shop_skin_orange_button
    shop_skin_rose_button = _frame.shop_skin_rose_button
    shop_skin_rouge_button = _frame.shop_skin_rouge_button
    if not (current_state == SHOP_POUVOIR):
        return False
    shop_pouvoir_retour_button, shop_longue_vue_button, shop_double_longue_vue_button, shop_puenteur_button, shop_bon_gout_button, shop_pas_indigestion_button, shop_glace_button, shop_skin_bleu_button, shop_skin_orange_button, shop_skin_rose_button, shop_skin_rouge_button = draw_shop_pouvoir(screen, jeton_poche, pouvoir_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
    gameplay_tuto.draw_shop_page_overlay(screen, shop_pouvoir_retour_button)
    _frame.shop_pouvoir_retour_button = shop_pouvoir_retour_button
    _frame.shop_longue_vue_button = shop_longue_vue_button
    _frame.shop_double_longue_vue_button = shop_double_longue_vue_button
    _frame.shop_puenteur_button = shop_puenteur_button
    _frame.shop_bon_gout_button = shop_bon_gout_button
    _frame.shop_pas_indigestion_button = shop_pas_indigestion_button
    _frame.shop_glace_button = shop_glace_button
    _frame.shop_skin_bleu_button = shop_skin_bleu_button
    _frame.shop_skin_orange_button = shop_skin_orange_button
    _frame.shop_skin_rose_button = shop_skin_rose_button
    _frame.shop_skin_rouge_button = shop_skin_rouge_button
    return True


def paint_shop_capacite(_frame):
    current_state = _frame.current_state
    SHOP_CAPACITE = _frame.SHOP_CAPACITE
    draw_shop_capacite = _frame.draw_shop_capacite
    screen = _frame.screen
    jeton_poche = _frame.jeton_poche
    capacite_items = _frame.capacite_items
    crown_poche = _frame.crown_poche
    item_description = _frame.item_description
    bon_marche_ameliore = _frame.bon_marche_ameliore
    gameplay_tuto = _frame.gameplay_tuto
    shop_capacite_retour_button = _frame.shop_capacite_retour_button
    shop_bon_marche_button = _frame.shop_bon_marche_button
    shop_gadget_button = _frame.shop_gadget_button
    shop_piquant_button = _frame.shop_piquant_button
    shop_pacgum_button = _frame.shop_pacgum_button
    shop_bonbe_button = _frame.shop_bonbe_button
    shop_indigestion_button = _frame.shop_indigestion_button
    shop_bon_vue_button = _frame.shop_bon_vue_button
    shop_gel_button = _frame.shop_gel_button
    shop_lunette_button = _frame.shop_lunette_button
    shop_invincibilite_button = _frame.shop_invincibilite_button
    shop_ameliorer_button = _frame.shop_ameliorer_button
    if not (current_state == SHOP_CAPACITE):
        return False
    shop_capacite_retour_button, shop_bon_marche_button, shop_gadget_button, shop_piquant_button, shop_pacgum_button, shop_bonbe_button, shop_indigestion_button, shop_bon_vue_button, shop_gel_button, shop_lunette_button, shop_invincibilite_button, shop_ameliorer_button = draw_shop_capacite(screen, jeton_poche, capacite_items, crown_poche, item_description, bon_marche_ameliore)
    gameplay_tuto.draw_shop_page_overlay(screen, shop_capacite_retour_button)
    _frame.shop_capacite_retour_button = shop_capacite_retour_button
    _frame.shop_bon_marche_button = shop_bon_marche_button
    _frame.shop_gadget_button = shop_gadget_button
    _frame.shop_piquant_button = shop_piquant_button
    _frame.shop_pacgum_button = shop_pacgum_button
    _frame.shop_bonbe_button = shop_bonbe_button
    _frame.shop_indigestion_button = shop_indigestion_button
    _frame.shop_bon_vue_button = shop_bon_vue_button
    _frame.shop_gel_button = shop_gel_button
    _frame.shop_lunette_button = shop_lunette_button
    _frame.shop_invincibilite_button = shop_invincibilite_button
    _frame.shop_ameliorer_button = shop_ameliorer_button
    return True


def paint_shop_objet(_frame):
    current_state = _frame.current_state
    SHOP_OBJET = _frame.SHOP_OBJET
    draw_shop_objet = _frame.draw_shop_objet
    screen = _frame.screen
    jeton_poche = _frame.jeton_poche
    objet_items = _frame.objet_items
    crown_poche = _frame.crown_poche
    item_description = _frame.item_description
    level = _frame.level
    inventaire_items = _frame.inventaire_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    capacite_items = _frame.capacite_items
    gameplay_tuto = _frame.gameplay_tuto
    shop_objet_retour_button = _frame.shop_objet_retour_button
    shop_piece_mythique_button = _frame.shop_piece_mythique_button
    shop_grosse_armure_button = _frame.shop_grosse_armure_button
    shop_armure_fer_button = _frame.shop_armure_fer_button
    shop_flamme_button = _frame.shop_flamme_button
    shop_givre_button = _frame.shop_givre_button
    shop_infra_rouge_button = _frame.shop_infra_rouge_button
    shop_bric_button = _frame.shop_bric_button
    shop_coffre_fort_button = _frame.shop_coffre_fort_button
    shop_coffre_tresor_button = _frame.shop_coffre_tresor_button
    shop_double_gadget_button = _frame.shop_double_gadget_button
    if not (current_state == SHOP_OBJET):
        return False
    shop_objet_retour_button, shop_piece_mythique_button, shop_grosse_armure_button, shop_armure_fer_button, shop_flamme_button, shop_givre_button, shop_infra_rouge_button, shop_bric_button, shop_coffre_fort_button, shop_coffre_tresor_button, shop_double_gadget_button = draw_shop_objet(screen, jeton_poche, objet_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
    gameplay_tuto.draw_shop_page_overlay(screen, shop_objet_retour_button)
    _frame.shop_objet_retour_button = shop_objet_retour_button
    _frame.shop_piece_mythique_button = shop_piece_mythique_button
    _frame.shop_grosse_armure_button = shop_grosse_armure_button
    _frame.shop_armure_fer_button = shop_armure_fer_button
    _frame.shop_flamme_button = shop_flamme_button
    _frame.shop_givre_button = shop_givre_button
    _frame.shop_infra_rouge_button = shop_infra_rouge_button
    _frame.shop_bric_button = shop_bric_button
    _frame.shop_coffre_fort_button = shop_coffre_fort_button
    _frame.shop_coffre_tresor_button = shop_coffre_tresor_button
    _frame.shop_double_gadget_button = shop_double_gadget_button
    return True


def paint_poche(_frame):
    current_state = _frame.current_state
    POCHE = _frame.POCHE
    draw_poche = _frame.draw_poche
    screen = _frame.screen
    crown_poche = _frame.crown_poche
    jeton_poche = _frame.jeton_poche
    gemme_poche = _frame.gemme_poche
    gameplay_tuto = _frame.gameplay_tuto
    if not (current_state == POCHE):
        return False
    draw_poche(screen, crown_poche, jeton_poche, gemme_poche)
    gameplay_tuto.draw_page_tour_overlay(screen)
    return True


def paint_boutique(_frame):
    current_state = _frame.current_state
    BOUTIQUE = _frame.BOUTIQUE
    draw_boutique = _frame.draw_boutique
    screen = _frame.screen
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    gemme_poche = _frame.gemme_poche
    gameplay_tuto = _frame.gameplay_tuto
    if not (current_state == BOUTIQUE):
        return False
    boutique_retour_button, boutique_exchange1_button, boutique_exchange2_button, boutique_exchange3_button = draw_boutique(screen, jeton_poche, crown_poche, gemme_poche)
    gameplay_tuto.draw_shop_page_overlay(screen, boutique_retour_button)
    return True


def paint_vente(_frame):
    current_state = _frame.current_state
    VENTE = _frame.VENTE
    draw_vente = _frame.draw_vente
    screen = _frame.screen
    inventaire_items = _frame.inventaire_items
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    vente_scroll_offset = _frame.vente_scroll_offset
    capacite_items = _frame.capacite_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    gameplay_tuto = _frame.gameplay_tuto
    if not (current_state == VENTE):
        return False
    vente_retour_button, vente_item_rects, vente_sell_prices = draw_vente(screen, inventaire_items, jeton_poche, crown_poche, vente_scroll_offset, capacite_items, bon_marche_ameliore)
    gameplay_tuto.draw_shop_page_overlay(screen, vente_retour_button)
    return True


def paint_inventaire(_frame):
    current_state = _frame.current_state
    INVENTAIRE = _frame.INVENTAIRE
    pygame = _frame.pygame
    draw_inventaire = _frame.draw_inventaire
    screen = _frame.screen
    crown_poche = _frame.crown_poche
    jeton_poche = _frame.jeton_poche
    pouvoir_items = _frame.pouvoir_items
    inventaire_items = _frame.inventaire_items
    item_description = _frame.item_description
    inventaire_before_game = _frame.inventaire_before_game
    difficulty = _frame.difficulty
    capacite_items = _frame.capacite_items
    game_character = _frame.game_character
    pending_play_mode = _frame.pending_play_mode
    resolve_character_theme = _frame.resolve_character_theme
    character_theme = _frame.character_theme
    ranked_stats = _frame.ranked_stats
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    equipped_accessories = _frame.equipped_accessories
    selected_item = _frame.selected_item
    WHITE = _frame.WHITE
    draw_item_icon = _frame.draw_item_icon
    gameplay_tuto = _frame.gameplay_tuto
    inventaire_retour_button = _frame.inventaire_retour_button
    inventaire_slots = _frame.inventaire_slots
    inventaire_start_button = _frame.inventaire_start_button
    inventaire_difficulty_button = _frame.inventaire_difficulty_button
    if not (current_state == INVENTAIRE):
        return False
    mouse_pos = pygame.mouse.get_pos()
    inventaire_retour_button, inventaire_slots, inventaire_start_button, inventaire_difficulty_button = draw_inventaire(
        screen, crown_poche, jeton_poche, pouvoir_items, inventaire_items, item_description, mouse_pos,
        show_start_button=inventaire_before_game, difficulty=difficulty, capacite_items=capacite_items,
        game_character=game_character, show_difficulty=(pending_play_mode != "ranked"),
        preview_ghost=(pending_play_mode == "ghost"),
        character_theme=resolve_character_theme(
            character_theme, ranked_stats,
            len((accounts[current_account_index].get("trophies") or []))
            if current_account_index is not None and 0 <= current_account_index < len(accounts) else 0,
        ),
        equipped_accessories=equipped_accessories,
    )
    # Afficher l'item sélectionné qui suit la souris
    if selected_item is not None:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        slot_name, item_data = selected_item
        preview_size = 36
        preview_rect = pygame.Rect(mouse_x - preview_size // 2, mouse_y - preview_size // 2, preview_size, preview_size)
        pygame.draw.rect(screen, (40, 40, 55), preview_rect)
        pygame.draw.rect(screen, WHITE, preview_rect, 2)
        draw_item_icon(screen, item_data.get('type'), preview_rect)
    gameplay_tuto.draw_inventaire_overlay(screen, inventaire_start_button)
    gameplay_tuto.draw_page_tour_overlay(screen, inventaire_slots=inventaire_slots)
    _frame.inventaire_retour_button = inventaire_retour_button
    _frame.inventaire_slots = inventaire_slots
    _frame.inventaire_start_button = inventaire_start_button
    _frame.inventaire_difficulty_button = inventaire_difficulty_button
    return True

