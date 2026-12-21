"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_passe_menu(_frame):
    current_state = _frame.current_state
    PASSE_MENU = _frame.PASSE_MENU
    sync_runtime_battle_pass_month = _frame.sync_runtime_battle_pass_month
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    auto_save_account_data = _frame.auto_save_account_data
    pouvoir_items = _frame.pouvoir_items
    gadget_items = _frame.gadget_items
    objet_items = _frame.objet_items
    capacite_items = _frame.capacite_items
    inventaire_items = _frame.inventaire_items
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    bon_marche_ameliore = _frame.bon_marche_ameliore
    gemme_poche = _frame.gemme_poche
    last_daily_reward_date = _frame.last_daily_reward_date
    login_streak = _frame.login_streak
    last_login_date = _frame.last_login_date
    streak_claimed_milestones = _frame.streak_claimed_milestones
    all_battle_pass_rewards_claimed = _frame.all_battle_pass_rewards_claimed
    draw_passe_menu = _frame.draw_passe_menu
    screen = _frame.screen
    passe_scroll_offset = _frame.passe_scroll_offset
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    battle_pass_xp = _frame.battle_pass_xp
    battle_pass_claimed_rewards = _frame.battle_pass_claimed_rewards
    used_stars = _frame.used_stars
    battle_pass_plus_claimed_rewards = _frame.battle_pass_plus_claimed_rewards
    used_stars_plus = _frame.used_stars_plus
    pass_plus_purchased = _frame.pass_plus_purchased
    passe_gain_xp_button = _frame.passe_gain_xp_button
    if not (current_state == PASSE_MENU):
        return False
    (
        battle_pass_xp, battle_pass_claimed_rewards, used_stars,
        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
        _bp_month, _bp_reset, _bp_full_reset,
    ) = sync_runtime_battle_pass_month(
        battle_pass_xp, battle_pass_claimed_rewards, used_stars,
        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
        (accounts[current_account_index].get("game_data") or {}).get("battle_pass_month")
        if current_account_index is not None and 0 <= current_account_index < len(accounts) else None,
    )
    if _bp_reset and current_account_index is not None and 0 <= current_account_index < len(accounts):
        gd = accounts[current_account_index].setdefault("game_data", {})
        gd["battle_pass_month"] = _bp_month
        if _bp_full_reset:
            gd["battle_pass_pacoin_bank"] = 0
        auto_save_account_data(
            current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
            inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
            battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
            battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
            last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
        )
    # Calculer le niveau et l'XP nécessaire pour le passe de combat
    # 100 XP par niveau, maximum 30 niveaux
    XP_PER_LEVEL = 100
    MAX_BATTLE_PASS_LEVEL = 30
    MAX_BATTLE_PASS_XP = MAX_BATTLE_PASS_LEVEL * XP_PER_LEVEL  # 3000 XP pour compléter le passe

    # S'assurer que battle_pass_xp est un entier (au cas où les données seraient corrompues)
    if not isinstance(battle_pass_xp, (int, float)):
        battle_pass_xp = 0
    battle_pass_xp = int(battle_pass_xp)

    # Si on dépasse le niveau 30, vérifier si toutes les récompenses ont été récupérées avant de réinitialiser
    if battle_pass_xp >= MAX_BATTLE_PASS_XP:
        # Vérifier que toutes les récompenses ont été récupérées
        all_rewards_claimed = all_battle_pass_rewards_claimed(battle_pass_claimed_rewards, used_stars, MAX_BATTLE_PASS_LEVEL)

        # Réinitialiser seulement si toutes les récompenses ont été récupérées
        if all_rewards_claimed:
            # Réinitialiser l'XP et recommencer au niveau 1
            battle_pass_xp = battle_pass_xp % MAX_BATTLE_PASS_XP
            # Réinitialiser les listes de récompenses récupérées et étoiles utilisées
            battle_pass_claimed_rewards = []
            used_stars = []
            # Sauvegarder la réinitialisation
            if current_account_index is not None:
                auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts)

    battle_pass_level = (battle_pass_xp // XP_PER_LEVEL) + 1
    battle_pass_xp_current_level = battle_pass_xp % XP_PER_LEVEL
    battle_pass_xp_needed = XP_PER_LEVEL
    passe_retour_button, passe_gain_xp_button, passe_reward_rects, passe_arrow_button = draw_passe_menu(screen, battle_pass_level, battle_pass_xp_current_level, battle_pass_xp_needed, battle_pass_claimed_rewards, jeton_poche, crown_poche, gemme_poche, used_stars, passe_scroll_offset)
    # Dessiner les animations de récompenses par-dessus le menu
    draw_reward_animation(screen, reward_animations)
    _frame.battle_pass_xp = battle_pass_xp
    _frame.battle_pass_claimed_rewards = battle_pass_claimed_rewards
    _frame.used_stars = used_stars
    _frame.battle_pass_plus_claimed_rewards = battle_pass_plus_claimed_rewards
    _frame.used_stars_plus = used_stars_plus
    _frame.pass_plus_purchased = pass_plus_purchased
    _frame.passe_gain_xp_button = passe_gain_xp_button
    return True


def paint_passe_plus_menu(_frame):
    current_state = _frame.current_state
    PASSE_PLUS_MENU = _frame.PASSE_PLUS_MENU
    sync_runtime_battle_pass_month = _frame.sync_runtime_battle_pass_month
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    auto_save_account_data = _frame.auto_save_account_data
    pouvoir_items = _frame.pouvoir_items
    gadget_items = _frame.gadget_items
    objet_items = _frame.objet_items
    capacite_items = _frame.capacite_items
    inventaire_items = _frame.inventaire_items
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    bon_marche_ameliore = _frame.bon_marche_ameliore
    gemme_poche = _frame.gemme_poche
    last_daily_reward_date = _frame.last_daily_reward_date
    login_streak = _frame.login_streak
    last_login_date = _frame.last_login_date
    streak_claimed_milestones = _frame.streak_claimed_milestones
    draw_passe_plus_menu = _frame.draw_passe_plus_menu
    screen = _frame.screen
    passe_scroll_offset = _frame.passe_scroll_offset
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    battle_pass_xp = _frame.battle_pass_xp
    battle_pass_claimed_rewards = _frame.battle_pass_claimed_rewards
    used_stars = _frame.used_stars
    battle_pass_plus_claimed_rewards = _frame.battle_pass_plus_claimed_rewards
    used_stars_plus = _frame.used_stars_plus
    pass_plus_purchased = _frame.pass_plus_purchased
    if not (current_state == PASSE_PLUS_MENU):
        return False
    (
        battle_pass_xp, battle_pass_claimed_rewards, used_stars,
        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
        _bp_month, _bp_reset, _bp_full_reset,
    ) = sync_runtime_battle_pass_month(
        battle_pass_xp, battle_pass_claimed_rewards, used_stars,
        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
        (accounts[current_account_index].get("game_data") or {}).get("battle_pass_month")
        if current_account_index is not None and 0 <= current_account_index < len(accounts) else None,
    )
    if _bp_reset and current_account_index is not None and 0 <= current_account_index < len(accounts):
        gd = accounts[current_account_index].setdefault("game_data", {})
        gd["battle_pass_month"] = _bp_month
        if _bp_full_reset:
            gd["battle_pass_pacoin_bank"] = 0
        auto_save_account_data(
            current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
            inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
            battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
            battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
            last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
        )
    # Calculer le niveau et l'XP nécessaire pour le passe de combat
    XP_PER_LEVEL = 100
    MAX_BATTLE_PASS_LEVEL = 30
    MAX_BATTLE_PASS_XP = MAX_BATTLE_PASS_LEVEL * XP_PER_LEVEL

    # S'assurer que battle_pass_xp est un entier
    if not isinstance(battle_pass_xp, (int, float)):
        battle_pass_xp = 0
    battle_pass_xp = int(battle_pass_xp)

    # La vérification et la réinitialisation du pass + se font maintenant après chaque récupération de récompense
    # Plus besoin de vérifier ici car c'est fait en temps réel

    # Calculer le niveau actuel et l'XP dans le niveau actuel
    battle_pass_level = min((battle_pass_xp // XP_PER_LEVEL) + 1, MAX_BATTLE_PASS_LEVEL)
    battle_pass_xp_current_level = battle_pass_xp % XP_PER_LEVEL
    battle_pass_xp_needed = XP_PER_LEVEL

    passe_plus_retour_button, passe_plus_gain_xp_button, passe_plus_reward_rects, passe_plus_arrow_left_button, passe_plus_buy_button = draw_passe_plus_menu(screen, battle_pass_level, battle_pass_xp_current_level, battle_pass_xp_needed, battle_pass_plus_claimed_rewards, jeton_poche, crown_poche, gemme_poche, used_stars_plus, passe_scroll_offset, pass_plus_purchased)
    # Dessiner les animations de récompenses par-dessus le menu
    draw_reward_animation(screen, reward_animations)
    _frame.battle_pass_xp = battle_pass_xp
    _frame.battle_pass_claimed_rewards = battle_pass_claimed_rewards
    _frame.used_stars = used_stars
    _frame.battle_pass_plus_claimed_rewards = battle_pass_plus_claimed_rewards
    _frame.used_stars_plus = used_stars_plus
    _frame.pass_plus_purchased = pass_plus_purchased
    return True


def paint_star_upgrade_menu(_frame):
    current_state = _frame.current_state
    STAR_UPGRADE_MENU = _frame.STAR_UPGRADE_MENU
    draw_star_upgrade_menu = _frame.draw_star_upgrade_menu
    screen = _frame.screen
    star_rarity = _frame.star_rarity
    star_clicks_remaining = _frame.star_clicks_remaining
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    star_punch_timer = _frame.star_punch_timer
    if not (current_state == STAR_UPGRADE_MENU):
        return False
    if star_punch_timer > 0:
        star_punch_timer -= 1
    star_retour_button, star_clickable_rect = draw_star_upgrade_menu(
        screen, star_rarity, star_clicks_remaining, punch_timer=star_punch_timer
    )
    # Dessiner les animations de récompenses par-dessus le menu
    draw_reward_animation(screen, reward_animations)
    _frame.star_punch_timer = star_punch_timer
    return True

