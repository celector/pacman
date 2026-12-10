"""Point d'entrée principal d'OrbeRush.

Le code du jeu est découpé en modules thématiques dans le dossier `game/`.
Ce fichier ré-exporte les symboles pour la compatibilité avec les modules
annexes (`ghost_mode`, `ranked_arena`, `ranked_bot`, `local_concours`) et
lance la boucle principale.
"""

from game.constants import *  # noqa: F401,F403
from game.constants import _hexagon_points  # noqa: F401
from game.assets import *  # noqa: F401,F403
from game.assets import (  # noqa: F401
    _CACHE_LIMIT,
    _avatar_file_basename,
    _avatar_paths,
    _character_lookup_cache,
    _character_roster_cache,
    _character_surface_cache,
    _circle_mask_cache,
    _font_cache,
    _font_file_basename,
    _font_files_cache,
    _font_grid_surface_cache,
    _font_normalize_cache,
    _font_paths,
    _get_circle_mask,
    _get_font_grid_surface,
    _get_profile_badge_surface,
    _image_cache,
    _is_avatar_asset,
    _is_image_filename,
    _layout_font_row,
    _load_image_cached,
    _make_edge_black_transparent,
    _maze_layer_cache,
    _paint_maze_cell,
    _profile_badge_cache,
    _rebuild_maze_layer,
    _scan_avatar_image_files,
    _scan_font_image_files,
    _scan_image_dir,
    _trim_cache,
)
from game.backgrounds import *  # noqa: F401,F403
from game.backgrounds import (  # noqa: F401
    _BG_THEMES,
    _PAGE_BG_GRADIENTS,
    _REWARDS_BG_BASE_CACHE,
    _draw_bg_ghost,
    _draw_bg_pacman,
    _draw_bg_star,
    _draw_music_listener_background,
    _draw_music_note,
    _draw_page_background,
    _draw_procedural_pacman_logo,
    _draw_rewards_chest,
    _draw_rewards_crown,
    _draw_rewards_gem,
    _draw_rewards_sparkle,
    _get_page_bg_gradient,
    _get_rewards_bg_base,
)
from game.catalog import *  # noqa: F401,F403
from game.catalog import (  # noqa: F401
    _FR_MONTHS,
    _LIVE_ACCESSORIES,
    _LIVE_SKINS,
    _auto_event_id,
    _auto_event_label,
    _catalog_item_lists,
    _category_is_live,
    _category_occurrence_index,
    _classify_news_text,
    _collect_featured_text,
    _discovery_is_stale,
    _fetch_weather_heat_or_cold,
    _fetch_world_events,
    _http_json,
    _live_discovery_try,
    _live_event_category,
    _live_events_cache,
    _make_live_accessory,
    _make_live_skin,
    _merge_event_list,
    _preset_for_live_event,
    _sacc,
    _season_for_month,
    _sev,
    _shop_season_cache,
    _stamp_live_dates,
    _star_points,
    _strip_html,
    _text_has_key,
    _triangle_points,
    _unique_variants_for_event,
    _used_visuals_for_category,
    _variants_for_category,
)
from game.entities import *  # noqa: F401,F403
from game.entities import (  # noqa: F401
    _draw_theme_star,
    _ghost_bfs_next_direction,
    _ghost_choose_junction,
    _ghost_dir_between,
    _ghost_dir_wraps,
    _ghost_eject_from_wall,
    _ghost_follow_custom_path,
    _ghost_is_red,
    _ghost_maze_walkable,
    _ghost_pick_dir_chase_shortest,
    _ghost_pick_dir_puenteur_avoid,
    _ghost_pick_dir_toward,
    _ghost_pick_dir_wander,
    _ghost_recent_penalty,
    _ghost_rel_sides,
    _ghost_step_pos,
    _open_neighbors,
    _reachable_cells,
    _theme_dark,
    _theme_lighten,
    _theme_orbit,
    _theme_rainbow,
    _theme_rays,
)
from game.creative_data import *  # noqa: F401,F403
from game.creative_data import (  # noqa: F401
    _creative_account_key,
    _creative_social_lists,
    _read_creative_file,
    _read_creative_published_file,
    _validate_teleport_point,
    _write_creative_published_file,
)
from game.creative_ui import *  # noqa: F401,F403
from game.creative_ui import (  # noqa: F401
    _draw_creative_toolbar_button,
    _draw_download_icon,
    _draw_plus_icon,
    _draw_star_icon,
)
from game.market_data import *  # noqa: F401,F403
from game.items_ui import *  # noqa: F401,F403
from game.market_ui import *  # noqa: F401,F403
from game.trophies import *  # noqa: F401,F403
from game.trophies import _account_mode_set, _donate_amount, _parse_item_date, _secret_progress_int  # noqa: F401
from game.unlocks import *  # noqa: F401,F403
from game.unlocks import (  # noqa: F401
    _creator_unlock_stats_cache,
    _draw_font_padlock,
    _draw_unlock_hint_tooltip,
    _file_stat_sig,
    _get_creator_unlock_stats,
    _get_tile_dim_surface,
    _padlock_surface_cache,
    _shift_account_ref,
    _tile_dim_cache,
)
from game.rewards_save import *  # noqa: F401,F403
from game.rewards_save import (  # noqa: F401
    _MONTH_NAMES_FR,
    _reward_card_rects,
    _reward_kind_ok,
    _roll_reward_kind,
    _toast_slide_offset,
)
from game.account_ui import *  # noqa: F401,F403
from game.account_ui import (  # noqa: F401
    _TUTORIAL_FINGER,
    _avatar_id_matches,
    _avatar_menu_rects_cache,
    _draw_guide_shade,
    _draw_theme_card,
    _draw_volume_slider,
    _layout_avatar_row,
    _place_trophy_tooltip_box,
    _rotated_hotspot,
    _start_menu_metrics,
    _survival_trophy_cell_rect,
    _system_hand_cursor,
    _wrap_trophy_tooltip_text,
)
from game.community_bots import *  # noqa: F401,F403
from game.community_bots import (  # noqa: F401
    _COMMUNITY_BOT_BUSY,
    _bot_build_maze,
    _bot_buy_listing,
    _bot_follow,
    _bot_fresh_map_name,
    _bot_game_data,
    _bot_like_map,
    _bot_list_item,
    _bot_publish_map,
    _bot_restock,
    _collect_bot_payments,
    _community_bot_indexes,
    _community_bot_next_ms,
    _seed_community_bot_world,
)
from game.shop_ui import *  # noqa: F401,F403
from game.shop_ui import _overflow_layout  # noqa: F401
from game.tutorial import *  # noqa: F401,F403
from game.app import *  # noqa: F401,F403

if __name__ == "__main__":
    main()
