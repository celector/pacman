"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_start_menu(_frame):
    current_state = _frame.current_state
    START_MENU = _frame.START_MENU
    clear_reward_animations = _frame.clear_reward_animations
    reward_animations = _frame.reward_animations
    achievement_toasts = _frame.achievement_toasts
    accounts = _frame.accounts
    can_create_account = _frame.can_create_account
    account_tuto_focus = _frame.account_tuto_focus
    _start_menu_metrics = _frame._start_menu_metrics
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    draw_start_menu = _frame.draw_start_menu
    screen = _frame.screen
    current_account_index = _frame.current_account_index
    draw_account_tuto_button = _frame.draw_account_tuto_button
    draw_mobile_mode_button = _frame.draw_mobile_mode_button
    game_settings = _frame.game_settings
    draw_enter_account_guide = _frame.draw_enter_account_guide
    draw_first_account_guide = _frame.draw_first_account_guide
    draw_tutorial_finger = _frame.draw_tutorial_finger
    draw_start_account_hint = _frame.draw_start_account_hint
    account_long_press_index = _frame.account_long_press_index
    MENU = _frame.MENU
    draw_delete_confirmation = _frame.draw_delete_confirmation
    is_playable_account = _frame.is_playable_account
    account_tuto_on = _frame.account_tuto_on
    start_menu_scroll_offset = _frame.start_menu_scroll_offset
    start_plus_button = _frame.start_plus_button
    start_profile_rects = _frame.start_profile_rects
    start_menu_total_height = _frame.start_menu_total_height
    start_tuto_button = _frame.start_tuto_button
    start_mobile_button = _frame.start_mobile_button
    account_long_press_timer = _frame.account_long_press_timer
    mouse_button_down = _frame.mouse_button_down
    delete_confirmation_step = _frame.delete_confirmation_step
    account_to_delete = _frame.account_to_delete
    if not (current_state == START_MENU):
        return False
    clear_reward_animations(reward_animations, achievement_toasts)
    ready_accounts = sum(
        1 for account in accounts
        if is_playable_account(account)
    )
    can_add_account = can_create_account(accounts)
    if account_tuto_on and account_tuto_focus is None and not can_add_account:
        account_tuto_on = False
    menu_metrics = _start_menu_metrics(ready_accounts, include_plus=can_add_account)
    if account_tuto_on and account_tuto_focus is not None:
        start_menu_scroll_offset = 0
    elif account_tuto_on:
        plus_top = menu_metrics["plus_top"]
        row_h = menu_metrics["row_h"]
        max_scroll = max(0, menu_metrics["total_height"] - WINDOW_HEIGHT + 50)
        if plus_top < start_menu_scroll_offset or plus_top + row_h > start_menu_scroll_offset + WINDOW_HEIGHT - 40:
            start_menu_scroll_offset = max(0, min(max(0, plus_top - 40), max_scroll))
    start_plus_button, start_profile_rects, start_menu_total_height = draw_start_menu(screen, accounts, current_account_index, start_menu_scroll_offset)
    start_tuto_button = draw_account_tuto_button(screen) if can_add_account else None
    start_mobile_button = draw_mobile_mode_button(
        screen,
        game_settings.get("use_joystick"),
        below_rect=start_tuto_button,
    )
    if account_tuto_on and account_tuto_focus is not None:
        draw_enter_account_guide(screen, accounts, account_tuto_focus, start_profile_rects)
    elif account_tuto_on and start_plus_button is not None:
        draw_first_account_guide(screen, start_plus_button)
        draw_tutorial_finger(screen, start_plus_button)
        draw_start_account_hint(screen)

    # Gérer l'appui long pour la suppression
    if account_tuto_on:
        account_long_press_timer = 0
    elif mouse_button_down and account_long_press_index is not None and delete_confirmation_step == 0:
        account_long_press_timer += 1
        # Si on maintient le clic pendant 60 frames (1 seconde à 60 FPS)
        if account_long_press_timer >= 60:
            delete_confirmation_step = 1
            account_to_delete = account_long_press_index
            mouse_button_down = False  # Réinitialiser pour éviter les problèmes

    # Afficher la boîte de dialogue de confirmation si nécessaire
    if delete_confirmation_step > 0 and account_to_delete is not None and account_to_delete < len(accounts) and (current_state == START_MENU or current_state == MENU):
        draw_delete_confirmation(screen, delete_confirmation_step, accounts[account_to_delete].get('player_name', ''))
    _frame.account_tuto_on = account_tuto_on
    _frame.start_menu_scroll_offset = start_menu_scroll_offset
    _frame.start_plus_button = start_plus_button
    _frame.start_profile_rects = start_profile_rects
    _frame.start_menu_total_height = start_menu_total_height
    _frame.start_tuto_button = start_tuto_button
    _frame.start_mobile_button = start_mobile_button
    _frame.account_long_press_timer = account_long_press_timer
    _frame.mouse_button_down = mouse_button_down
    _frame.delete_confirmation_step = delete_confirmation_step
    _frame.account_to_delete = account_to_delete
    return True

