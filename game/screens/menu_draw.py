"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_menu(_frame):
    current_state = _frame.current_state
    MENU = _frame.MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    count_claimable_daily_quests = _frame.count_claimable_daily_quests
    draw_menu = _frame.draw_menu
    screen = _frame.screen
    difficulty = _frame.difficulty
    last_daily_reward_date = _frame.last_daily_reward_date
    login_streak = _frame.login_streak
    streak_claimed_milestones = _frame.streak_claimed_milestones
    overflow_menu_open = _frame.overflow_menu_open
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    gameplay_tuto = _frame.gameplay_tuto
    defis_button = _frame.defis_button
    if not (current_state == MENU):
        return False
    _dq_ready = (
        count_claimable_daily_quests(
            accounts[current_account_index],
            account_index=current_account_index,
        )
        if current_account_index is not None and 0 <= current_account_index < len(accounts)
        else 0
    )
    jeu_button, magasin_button, poche_button, inventaire_button, passe_combat_button, jour_button, more_button, overflow_rects, defis_button = draw_menu(screen, difficulty=difficulty, last_daily_reward_date=last_daily_reward_date, login_streak=login_streak, streak_claimed_milestones=streak_claimed_milestones, overflow_open=overflow_menu_open, daily_quests_claimable=_dq_ready)
    draw_reward_animation(screen, reward_animations)
    gameplay_tuto.draw_menu_overlay(
        screen,
        jeu_button=jeu_button, magasin_button=magasin_button,
        inventaire_button=inventaire_button, poche_button=poche_button,
        passe_button=passe_combat_button, rewards_button=jour_button,
        more_button=more_button, defis_button=defis_button,
    )
    _frame.defis_button = defis_button
    return True


def paint_perso_menu(_frame):
    current_state = _frame.current_state
    PERSO_MENU = _frame.PERSO_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_perso_menu = _frame.draw_perso_menu
    screen = _frame.screen
    player_name = _frame.player_name
    selected_avatar = _frame.selected_avatar
    selected_font = _frame.selected_font
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    gemme_poche = _frame.gemme_poche
    ranked_stats = _frame.ranked_stats
    login_streak = _frame.login_streak
    character_theme = _frame.character_theme
    perso_show_themes = _frame.perso_show_themes
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    perso_ui_cache = _frame.perso_ui_cache
    if not (current_state == PERSO_MENU):
        return False
    _perso_account = accounts[current_account_index] if current_account_index is not None and 0 <= current_account_index < len(accounts) else {}
    perso_ui_cache = draw_perso_menu(
        screen,
        player_name=player_name or _perso_account.get("player_name", ""),
        selected_avatar=selected_avatar or _perso_account.get("selected_avatar"),
        selected_font=selected_font or _perso_account.get("selected_font"),
        trophy_count=len(_perso_account.get("trophies", [])),
        jeton_poche=jeton_poche,
        crown_poche=crown_poche,
        gemme_poche=gemme_poche,
        ranked_stats=ranked_stats,
        login_streak=login_streak,
        ghosts_killed=_perso_account.get("ghosts_killed", 0),
        character_theme=character_theme,
        show_themes=perso_show_themes,
    )
    draw_reward_animation(screen, reward_animations)
    _frame.perso_ui_cache = perso_ui_cache
    return True


def paint_skin_menu(_frame):
    current_state = _frame.current_state
    SKIN_MENU = _frame.SKIN_MENU
    draw_skin_menu = _frame.draw_skin_menu
    screen = _frame.screen
    skin_hub_tab = _frame.skin_hub_tab
    game_character = _frame.game_character
    inventaire_items = _frame.inventaire_items
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    gemme_poche = _frame.gemme_poche
    vente_scroll_offset = _frame.vente_scroll_offset
    capacite_items = _frame.capacite_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    owned_skins = _frame.owned_skins
    owned_accessories = _frame.owned_accessories
    equipped_accessories = _frame.equipped_accessories
    market_search = _frame.market_search
    market_selected_slot = _frame.market_selected_slot
    market_price_p = _frame.market_price_p
    market_price_c = _frame.market_price_c
    market_price_g = _frame.market_price_g
    market_focus = _frame.market_focus
    load_marketplace = _frame.load_marketplace
    current_account_index = _frame.current_account_index
    player_name = _frame.player_name
    market_scroll_left = _frame.market_scroll_left
    market_scroll_right = _frame.market_scroll_right
    accounts = _frame.accounts
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    skin_menu_ui_cache = _frame.skin_menu_ui_cache
    if not (current_state == SKIN_MENU):
        return False
    skin_menu_ui_cache = draw_skin_menu(
        screen,
        active_tab=skin_hub_tab,
        selected_skin=game_character,
        inventaire_items=inventaire_items,
        jeton_poche=jeton_poche,
        crown_poche=crown_poche,
        gemme_poche=gemme_poche,
        scroll_offset=vente_scroll_offset,
        capacite_items=capacite_items,
        bon_marche_ameliore=bon_marche_ameliore,
        owned_skins=owned_skins,
        owned_accessories=owned_accessories,
        equipped_accessories=equipped_accessories,
        market_search=market_search,
        market_selected_slot=market_selected_slot,
        market_price_p=market_price_p,
        market_price_c=market_price_c,
        market_price_g=market_price_g,
        market_focus=market_focus,
        market_listings=load_marketplace(),
        seller_index=current_account_index,
        seller_name=player_name or "",
        market_scroll_left=market_scroll_left,
        market_scroll_right=market_scroll_right,
        seen_cosmetics=(
            accounts[current_account_index].get("seen_cosmetics")
            if current_account_index is not None and 0 <= current_account_index < len(accounts)
            else None
        ),
    )
    draw_reward_animation(screen, reward_animations)
    _frame.skin_menu_ui_cache = skin_menu_ui_cache
    return True


def paint_settings_menu(_frame):
    current_state = _frame.current_state
    SETTINGS_MENU = _frame.SETTINGS_MENU
    draw_settings_menu = _frame.draw_settings_menu
    screen = _frame.screen
    game_settings = _frame.game_settings
    settings_binding_action = _frame.settings_binding_action
    mobile_layout_drag = _frame.mobile_layout_drag
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    settings_ui_cache = _frame.settings_ui_cache
    if not (current_state == SETTINGS_MENU):
        return False
    settings_ui_cache = draw_settings_menu(
        screen,
        game_settings,
        settings_binding_action,
        layout_drag_kind=(mobile_layout_drag or {}).get("kind"),
    )
    draw_reward_animation(screen, reward_animations)
    _frame.settings_ui_cache = settings_ui_cache
    return True


def paint_music_listener_menu(_frame):
    current_state = _frame.current_state
    MUSIC_LISTENER_MENU = _frame.MUSIC_LISTENER_MENU
    draw_music_listener_menu = _frame.draw_music_listener_menu
    screen = _frame.screen
    music_listener_selected = _frame.music_listener_selected
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    music_listener_ui_cache = _frame.music_listener_ui_cache
    if not (current_state == MUSIC_LISTENER_MENU):
        return False
    music_listener_ui_cache = draw_music_listener_menu(screen, music_listener_selected)
    draw_reward_animation(screen, reward_animations)
    _frame.music_listener_ui_cache = music_listener_ui_cache
    return True


def paint_daily_quests_menu(_frame):
    current_state = _frame.current_state
    DAILY_QUESTS_MENU = _frame.DAILY_QUESTS_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_daily_quests_menu = _frame.draw_daily_quests_menu
    screen = _frame.screen
    _draw_page_background = _frame._draw_page_background
    draw_retour_button = _frame.draw_retour_button
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    gameplay_tuto = _frame.gameplay_tuto
    daily_quests_ui_cache = _frame.daily_quests_ui_cache
    if not (current_state == DAILY_QUESTS_MENU):
        return False
    _dq_acc = (
        accounts[current_account_index]
        if current_account_index is not None and 0 <= current_account_index < len(accounts)
        else {}
    )
    daily_quests_ui_cache = draw_daily_quests_menu(
        screen,
        _dq_acc,
        _draw_page_background,
        draw_retour_button,
        account_index=current_account_index,
    )
    draw_reward_animation(screen, reward_animations)
    _dq_claim_rects = [rect for _, rect in (daily_quests_ui_cache or {}).get("claim_buttons") or []]
    _dq_bonus = (daily_quests_ui_cache or {}).get("bonus_button")
    if _dq_bonus is not None:
        _dq_claim_rects.append(_dq_bonus)
    gameplay_tuto.draw_page_tour_overlay(screen, defis_claim_rects=_dq_claim_rects)
    _frame.daily_quests_ui_cache = daily_quests_ui_cache
    return True


def paint_daily_reward_menu(_frame):
    current_state = _frame.current_state
    DAILY_REWARD_MENU = _frame.DAILY_REWARD_MENU
    draw_rewards_menu = _frame.draw_rewards_menu
    screen = _frame.screen
    last_daily_reward_date = _frame.last_daily_reward_date
    login_streak = _frame.login_streak
    streak_claimed_milestones = _frame.streak_claimed_milestones
    hector_bonus_unlocked = _frame.hector_bonus_unlocked
    accounts = _frame.accounts
    current_account_index = _frame.current_account_index
    rewards_streak_page = _frame.rewards_streak_page
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    gameplay_tuto = _frame.gameplay_tuto
    REWARDS_DAILY_CLAIM = _frame.REWARDS_DAILY_CLAIM
    delete_confirmation_step = _frame.delete_confirmation_step
    account_to_delete = _frame.account_to_delete
    draw_delete_confirmation = _frame.draw_delete_confirmation
    if not (current_state == DAILY_REWARD_MENU):
        return False
    daily_retour_button, daily_claim_button, _, _ = draw_rewards_menu(
        screen, last_daily_reward_date, login_streak, streak_claimed_milestones, hector_bonus_unlocked,
        accounts, current_account_index,
        streak_page=rewards_streak_page,
    )
    draw_reward_animation(screen, reward_animations)
    gameplay_tuto.draw_page_tour_overlay(
        screen,
        claim_button=daily_claim_button or REWARDS_DAILY_CLAIM,
    )

    # Afficher la boîte de dialogue de confirmation si nécessaire
    if delete_confirmation_step > 0 and account_to_delete is not None and account_to_delete < len(accounts):
        draw_delete_confirmation(screen, delete_confirmation_step, accounts[account_to_delete].get('player_name', ''))
    return True


def paint_difficulty(_frame):
    current_state = _frame.current_state
    DIFFICULTY = _frame.DIFFICULTY
    draw_difficulty = _frame.draw_difficulty
    screen = _frame.screen
    retour_button = _frame.retour_button
    button1 = _frame.button1
    button2 = _frame.button2
    button3 = _frame.button3
    button4 = _frame.button4
    if not (current_state == DIFFICULTY):
        return False
    retour_button, button1, button2, button3, button4 = draw_difficulty(screen)
    _frame.retour_button = retour_button
    _frame.button1 = button1
    _frame.button2 = button2
    _frame.button3 = button3
    _frame.button4 = button4
    return True

