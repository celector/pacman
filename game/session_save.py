"""Écrit réglages et progression au moment de quitter."""
from game.rewards_save import save_accounts_data, save_game_data_for_account
from game.settings import save_settings


def flush_on_quit(
    game_settings,
    account_index,
    accounts,
    pouvoir_items,
    gadget_items,
    objet_items,
    capacite_items,
    inventaire_items,
    jeton_poche,
    crown_poche,
    bon_marche_ameliore,
    battle_pass_xp,
    battle_pass_claimed_rewards,
    gemme_poche,
    used_stars,
    battle_pass_plus_claimed_rewards,
    used_stars_plus,
    pass_plus_purchased,
    last_daily_reward_date,
    login_streak,
    last_login_date,
    streak_claimed_milestones,
    game_character,
    owned_skins,
    owned_accessories,
    equipped_accessories,
):
    """Volume, touches, mode et compte restent sur cet ordinateur."""
    save_settings(game_settings)
    if account_index is not None:
        save_game_data_for_account(
            account_index,
            pouvoir_items,
            gadget_items,
            objet_items,
            capacite_items,
            inventaire_items,
            jeton_poche,
            crown_poche,
            bon_marche_ameliore,
            battle_pass_xp,
            battle_pass_claimed_rewards,
            gemme_poche,
            used_stars,
            accounts,
            battle_pass_plus_claimed_rewards,
            used_stars_plus,
            pass_plus_purchased,
            last_daily_reward_date,
            login_streak,
            last_login_date,
            streak_claimed_milestones,
            game_character,
            owned_skins,
            owned_accessories,
            equipped_accessories,
        )
    elif accounts:
        save_accounts_data(accounts)
