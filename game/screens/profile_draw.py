"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_skill_tree_menu(_frame):
    current_state = _frame.current_state
    SKILL_TREE_MENU = _frame.SKILL_TREE_MENU
    draw_skill_tree_menu = _frame.draw_skill_tree_menu
    screen = _frame.screen
    if not (current_state == SKILL_TREE_MENU):
        return False
    skill_tree_retour_button, skill_tree_survie_button, skill_tree_equipement_button, skill_tree_secrets_button = draw_skill_tree_menu(screen)
    return True


def paint_survie_skill_tree_menu(_frame):
    current_state = _frame.current_state
    SURVIE_SKILL_TREE_MENU = _frame.SURVIE_SKILL_TREE_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_survie_skill_tree_menu = _frame.draw_survie_skill_tree_menu
    screen = _frame.screen
    if not (current_state == SURVIE_SKILL_TREE_MENU):
        return False
    unlocked_trophies = []
    if current_account_index is not None and 0 <= current_account_index < len(accounts):
        unlocked_trophies = accounts[current_account_index].get('trophies', [])
    survie_skill_tree_retour_button, survie_trophy_rects = draw_survie_skill_tree_menu(screen, unlocked_trophies)
    return True


def paint_equipement_skill_tree_menu(_frame):
    current_state = _frame.current_state
    EQUIPEMENT_SKILL_TREE_MENU = _frame.EQUIPEMENT_SKILL_TREE_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_equipement_skill_tree_menu = _frame.draw_equipement_skill_tree_menu
    screen = _frame.screen
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    equipement_trophy_rects = _frame.equipement_trophy_rects
    if not (current_state == EQUIPEMENT_SKILL_TREE_MENU):
        return False
    unlocked_trophies = []
    if current_account_index is not None and 0 <= current_account_index < len(accounts):
        unlocked_trophies = accounts[current_account_index].get('trophies', [])
    equipement_skill_tree_retour_button, equipement_trophy_rects = draw_equipement_skill_tree_menu(screen, unlocked_trophies)
    draw_reward_animation(screen, reward_animations)
    _frame.equipement_trophy_rects = equipement_trophy_rects
    return True


def paint_secret_skill_tree_menu(_frame):
    current_state = _frame.current_state
    SECRET_SKILL_TREE_MENU = _frame.SECRET_SKILL_TREE_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_secret_skill_tree_menu = _frame.draw_secret_skill_tree_menu
    screen = _frame.screen
    login_streak = _frame.login_streak
    secret_skill_tree_retour_button = _frame.secret_skill_tree_retour_button
    if not (current_state == SECRET_SKILL_TREE_MENU):
        return False
    unlocked_trophies = []
    secret_account = None
    if current_account_index is not None and 0 <= current_account_index < len(accounts):
        unlocked_trophies = accounts[current_account_index].get('trophies', [])
        secret_account = accounts[current_account_index]
    secret_skill_tree_retour_button, _ = draw_secret_skill_tree_menu(
        screen, unlocked_trophies, secret_account, login_streak
    )
    _frame.secret_skill_tree_retour_button = secret_skill_tree_retour_button
    return True


def paint_customization_menu(_frame):
    current_state = _frame.current_state
    CUSTOMIZATION_MENU = _frame.CUSTOMIZATION_MENU
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    draw_customization_menu = _frame.draw_customization_menu
    screen = _frame.screen
    player_name = _frame.player_name
    selected_avatar = _frame.selected_avatar
    selected_font = _frame.selected_font
    editing_profile = _frame.editing_profile
    account_tuto_on = _frame.account_tuto_on
    creating_new_account = _frame.creating_new_account
    draw_new_account_font_guide = _frame.draw_new_account_font_guide
    draw_choice_button_guide = _frame.draw_choice_button_guide
    if not (current_state == CUSTOMIZATION_MENU):
        return False
    current_trophy_count = 0
    if current_account_index is not None and 0 <= current_account_index < len(accounts):
        current_trophy_count = len(accounts[current_account_index].get('trophies', []))
    customization_retour_button, customization_font_button, customization_avatar_button, customization_nom_button, customization_creer_compte_button, customization_avatar_circle = draw_customization_menu(screen, player_name, selected_avatar, selected_font, trophy_count=current_trophy_count, editing_profile=editing_profile)
    if account_tuto_on and creating_new_account and not selected_font:
        draw_new_account_font_guide(screen, customization_font_button)
    elif account_tuto_on and creating_new_account and not selected_avatar:
        draw_choice_button_guide(screen, customization_avatar_button, "Avatar", "Puis un avatar")
    elif account_tuto_on and creating_new_account and not player_name:
        draw_choice_button_guide(screen, customization_nom_button, "Nom", "Pour finir, choisir un nom")
    elif (
        account_tuto_on
        and creating_new_account
        and player_name
        and selected_avatar
        and selected_font
    ):
        draw_choice_button_guide(
            screen,
            customization_creer_compte_button,
            "Créer le compte",
            "Finis la création de votre compte",
            (0, 200, 0),
        )
    return True


def paint_name_menu(_frame):
    current_state = _frame.current_state
    NAME_MENU = _frame.NAME_MENU
    draw_name_menu = _frame.draw_name_menu
    screen = _frame.screen
    player_name = _frame.player_name
    name_input_active = _frame.name_input_active
    account_tuto_on = _frame.account_tuto_on
    creating_new_account = _frame.creating_new_account
    draw_name_field_guide = _frame.draw_name_field_guide
    if not (current_state == NAME_MENU):
        return False
    name_retour_button, name_input_rect = draw_name_menu(screen, player_name, name_input_active)
    if account_tuto_on and creating_new_account:
        draw_name_field_guide(screen, player_name, name_input_active)
    return True


def paint_font_menu(_frame):
    current_state = _frame.current_state
    FONT_MENU = _frame.FONT_MENU
    creating_new_account = _frame.creating_new_account
    pending_all_fonts_unlocked = _frame.pending_all_fonts_unlocked
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    apply_cosmetic_unlock_reconciliation = _frame.apply_cosmetic_unlock_reconciliation
    save_accounts_data = _frame.save_accounts_data
    is_font_unlocked = _frame.is_font_unlocked
    draw_font_menu = _frame.draw_font_menu
    screen = _frame.screen
    account_tuto_on = _frame.account_tuto_on
    draw_font_tile_guide = _frame.draw_font_tile_guide
    selected_font = _frame.selected_font
    selected_avatar = _frame.selected_avatar
    pending_font = _frame.pending_font
    font_valider_button = _frame.font_valider_button
    font_unlock_all_button = _frame.font_unlock_all_button
    if not (current_state == FONT_MENU):
        return False
    _owned_fonts = []
    _all_fonts = bool(pending_all_fonts_unlocked) if creating_new_account else False
    if not creating_new_account and current_account_index is not None and 0 <= current_account_index < len(accounts):
        if apply_cosmetic_unlock_reconciliation(accounts):
            save_accounts_data(accounts)
            # Resync session si la font équipée a été remplacée
            selected_font = accounts[current_account_index].get('selected_font', selected_font)
            selected_avatar = accounts[current_account_index].get('selected_avatar', selected_avatar)
            if pending_font is not None and not is_font_unlocked(
                pending_font,
                accounts[current_account_index].get('owned_fonts'),
                current_account_index,
                all_unlocked=bool(accounts[current_account_index].get('all_fonts_unlocked')),
            ):
                pending_font = None
        _owned_fonts = accounts[current_account_index].get('owned_fonts') or []
        _all_fonts = bool(accounts[current_account_index].get('all_fonts_unlocked'))
    font_retour_button, font_rects, font_valider_button, font_unlock_all_button = draw_font_menu(
        screen, selected_font, pending_font,
        owned_fonts=_owned_fonts,
        account_index=current_account_index,
        all_unlocked=_all_fonts,
    )
    if account_tuto_on and creating_new_account and not selected_font and font_rects:
        draw_font_tile_guide(
            screen, font_rects, pending_font, _owned_fonts, current_account_index, font_valider_button,
        )
    _frame.selected_font = selected_font
    _frame.selected_avatar = selected_avatar
    _frame.pending_font = pending_font
    _frame.font_valider_button = font_valider_button
    _frame.font_unlock_all_button = font_unlock_all_button
    return True


def paint_avatar_menu(_frame):
    current_state = _frame.current_state
    AVATAR_MENU = _frame.AVATAR_MENU
    creating_new_account = _frame.creating_new_account
    pending_all_avatars_unlocked = _frame.pending_all_avatars_unlocked
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    apply_cosmetic_unlock_reconciliation = _frame.apply_cosmetic_unlock_reconciliation
    save_accounts_data = _frame.save_accounts_data
    is_avatar_unlocked = _frame.is_avatar_unlocked
    draw_avatar_menu = _frame.draw_avatar_menu
    screen = _frame.screen
    account_tuto_on = _frame.account_tuto_on
    draw_avatar_tile_guide = _frame.draw_avatar_tile_guide
    selected_font = _frame.selected_font
    selected_avatar = _frame.selected_avatar
    pending_avatar = _frame.pending_avatar
    avatar_valider_button = _frame.avatar_valider_button
    avatar_unlock_all_button = _frame.avatar_unlock_all_button
    if not (current_state == AVATAR_MENU):
        return False
    _owned_avatars = []
    _all_avatars = bool(pending_all_avatars_unlocked) if creating_new_account else False
    if not creating_new_account and current_account_index is not None and 0 <= current_account_index < len(accounts):
        if apply_cosmetic_unlock_reconciliation(accounts):
            save_accounts_data(accounts)
            selected_font = accounts[current_account_index].get('selected_font', selected_font)
            selected_avatar = accounts[current_account_index].get('selected_avatar', selected_avatar)
            if pending_avatar is not None and not is_avatar_unlocked(
                pending_avatar,
                accounts[current_account_index].get('owned_avatars'),
                current_account_index,
                all_unlocked=bool(accounts[current_account_index].get('all_avatars_unlocked')),
            ):
                pending_avatar = None
        _owned_avatars = accounts[current_account_index].get('owned_avatars') or []
        _all_avatars = bool(accounts[current_account_index].get('all_avatars_unlocked'))
    avatar_retour_button, avatar_rects, avatar_valider_button, avatar_unlock_all_button = draw_avatar_menu(
        screen,
        pending_avatar if pending_avatar is not None else selected_avatar,
        pending_avatar,
        owned_avatars=_owned_avatars,
        account_index=current_account_index,
        all_unlocked=_all_avatars,
    )
    if account_tuto_on and creating_new_account and not selected_avatar and avatar_rects:
        draw_avatar_tile_guide(
            screen, avatar_rects, pending_avatar, _owned_avatars, current_account_index, avatar_valider_button,
        )
    _frame.selected_font = selected_font
    _frame.selected_avatar = selected_avatar
    _frame.pending_avatar = pending_avatar
    _frame.avatar_valider_button = avatar_valider_button
    _frame.avatar_unlock_all_button = avatar_unlock_all_button
    return True

