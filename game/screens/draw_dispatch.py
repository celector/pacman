"""Choisit l'écran à dessiner."""

from game.screens.account_draw import (
    paint_start_menu,
)
from game.screens.profile_draw import (
    paint_skill_tree_menu,
    paint_survie_skill_tree_menu,
    paint_equipement_skill_tree_menu,
    paint_secret_skill_tree_menu,
    paint_customization_menu,
    paint_name_menu,
    paint_font_menu,
    paint_avatar_menu,
)
from game.screens.creative_draw import (
    paint_creative_menu,
    paint_creative_edit_select_page,
    paint_creative_download_page,
    paint_creative_play_map_page,
    paint_creative_editor,
    paint_creative_save_name,
    paint_creative_partie_page,
    paint_sprite_page,
    paint_world_stats_page,
    paint_player_stats_page,
    paint_sprite_detail_page,
    paint_ghost_movement_page,
    paint_ghost_path_page,
)
from game.screens.rewards_draw import (
    paint_passe_menu,
    paint_passe_plus_menu,
    paint_star_upgrade_menu,
)
from game.screens.menu_draw import (
    paint_menu,
    paint_perso_menu,
    paint_skin_menu,
    paint_settings_menu,
    paint_music_listener_menu,
    paint_daily_quests_menu,
    paint_daily_reward_menu,
    paint_difficulty,
)
from game.screens.modes_draw import (
    paint_ghost_mode,
    paint_play_mode_menu,
    paint_local_concours_search,
    paint_local_concours_game,
    paint_ranked_menu,
    paint_ranked_arena,
    paint_ranked_result_menu,
)
from game.screens.shop_draw import (
    paint_shop,
    paint_shop_gadget,
    paint_shop_pouvoir,
    paint_shop_capacite,
    paint_shop_objet,
    paint_poche,
    paint_boutique,
    paint_vente,
    paint_inventaire,
)
from game.screens.maze_draw import (
    paint_game,
)


def draw_frame(_frame):
    if paint_start_menu(_frame):
        return
    if paint_skill_tree_menu(_frame):
        return
    if paint_survie_skill_tree_menu(_frame):
        return
    if paint_equipement_skill_tree_menu(_frame):
        return
    if paint_secret_skill_tree_menu(_frame):
        return
    if paint_creative_menu(_frame):
        return
    if paint_creative_edit_select_page(_frame):
        return
    if paint_creative_download_page(_frame):
        return
    if paint_creative_play_map_page(_frame):
        return
    if paint_creative_editor(_frame):
        return
    if paint_creative_save_name(_frame):
        return
    if paint_creative_partie_page(_frame):
        return
    if paint_sprite_page(_frame):
        return
    if paint_world_stats_page(_frame):
        return
    if paint_player_stats_page(_frame):
        return
    if paint_sprite_detail_page(_frame):
        return
    if paint_ghost_movement_page(_frame):
        return
    if paint_ghost_path_page(_frame):
        return
    if paint_customization_menu(_frame):
        return
    if paint_name_menu(_frame):
        return
    if paint_font_menu(_frame):
        return
    if paint_avatar_menu(_frame):
        return
    if paint_passe_menu(_frame):
        return
    if paint_passe_plus_menu(_frame):
        return
    if paint_star_upgrade_menu(_frame):
        return
    if paint_menu(_frame):
        return
    if paint_ghost_mode(_frame):
        return
    if paint_play_mode_menu(_frame):
        return
    if paint_local_concours_search(_frame):
        return
    if paint_local_concours_game(_frame):
        return
    if paint_perso_menu(_frame):
        return
    if paint_skin_menu(_frame):
        return
    if paint_settings_menu(_frame):
        return
    if paint_music_listener_menu(_frame):
        return
    if paint_ranked_menu(_frame):
        return
    if paint_ranked_arena(_frame):
        return
    if paint_ranked_result_menu(_frame):
        return
    if paint_daily_quests_menu(_frame):
        return
    if paint_daily_reward_menu(_frame):
        return
    if paint_shop(_frame):
        return
    if paint_shop_gadget(_frame):
        return
    if paint_shop_pouvoir(_frame):
        return
    if paint_shop_capacite(_frame):
        return
    if paint_shop_objet(_frame):
        return
    if paint_difficulty(_frame):
        return
    if paint_poche(_frame):
        return
    if paint_boutique(_frame):
        return
    if paint_vente(_frame):
        return
    if paint_inventaire(_frame):
        return
    if paint_game(_frame):
        return
