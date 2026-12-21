"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_creative_menu(_frame):
    current_state = _frame.current_state
    CREATIVE_MENU = _frame.CREATIVE_MENU
    draw_creative_menu = _frame.draw_creative_menu
    screen = _frame.screen
    creative_menu_ui_cache = _frame.creative_menu_ui_cache
    if not (current_state == CREATIVE_MENU):
        return False
    creative_menu_ui_cache = draw_creative_menu(screen)
    _frame.creative_menu_ui_cache = creative_menu_ui_cache
    return True


def paint_creative_edit_select_page(_frame):
    current_state = _frame.current_state
    CREATIVE_EDIT_SELECT_PAGE = _frame.CREATIVE_EDIT_SELECT_PAGE
    draw_creative_edit_select_page = _frame.draw_creative_edit_select_page
    screen = _frame.screen
    creative_edit_map_names = _frame.creative_edit_map_names
    creative_edit_map_scroll = _frame.creative_edit_map_scroll
    current_account_index = _frame.current_account_index
    creative_map_manage_mode = _frame.creative_map_manage_mode
    creative_map_manage_name = _frame.creative_map_manage_name
    get_published_map_stats = _frame.get_published_map_stats
    draw_creative_map_manage_dialog = _frame.draw_creative_map_manage_dialog
    creative_map_rename_text = _frame.creative_map_rename_text
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    creative_edit_select_ui_cache = _frame.creative_edit_select_ui_cache
    creative_map_manage_ui_cache = _frame.creative_map_manage_ui_cache
    if not (current_state == CREATIVE_EDIT_SELECT_PAGE):
        return False
    creative_edit_select_ui_cache = draw_creative_edit_select_page(
        screen,
        creative_edit_map_names,
        creative_edit_map_scroll,
        account_index=current_account_index,
    )
    if creative_map_manage_mode and creative_map_manage_name:
        _pub_stats = get_published_map_stats(
            creative_map_manage_name, current_account_index
        )
        creative_map_manage_ui_cache = draw_creative_map_manage_dialog(
            screen,
            creative_map_manage_name,
            creative_map_manage_mode,
            creative_map_rename_text,
            is_published=bool(_pub_stats),
            like_count=(_pub_stats or {}).get("like_count", 0),
        )
    else:
        creative_map_manage_ui_cache = None
    draw_reward_animation(screen, reward_animations)
    _frame.creative_edit_select_ui_cache = creative_edit_select_ui_cache
    _frame.creative_map_manage_ui_cache = creative_map_manage_ui_cache
    return True


def paint_creative_download_page(_frame):
    current_state = _frame.current_state
    CREATIVE_DOWNLOAD_PAGE = _frame.CREATIVE_DOWNLOAD_PAGE
    list_published_creative_maps = _frame.list_published_creative_maps
    draw_creative_download_page = _frame.draw_creative_download_page
    screen = _frame.screen
    creative_download_status = _frame.creative_download_status
    creative_download_scroll = _frame.creative_download_scroll
    current_account_index = _frame.current_account_index
    creative_download_filter_author = _frame.creative_download_filter_author
    creative_download_search = _frame.creative_download_search
    creative_download_search_focus = _frame.creative_download_search_focus
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    creative_published_maps = _frame.creative_published_maps
    creative_download_ui_cache = _frame.creative_download_ui_cache
    if not (current_state == CREATIVE_DOWNLOAD_PAGE):
        return False
    creative_published_maps = list_published_creative_maps()
    creative_download_ui_cache = draw_creative_download_page(
        screen,
        creative_download_status,
        creative_published_maps,
        creative_download_scroll,
        account_index=current_account_index,
        filter_author=creative_download_filter_author,
        search_text=creative_download_search,
        search_focus=creative_download_search_focus,
    )
    draw_reward_animation(screen, reward_animations)
    _frame.creative_published_maps = creative_published_maps
    _frame.creative_download_ui_cache = creative_download_ui_cache
    return True


def paint_creative_play_map_page(_frame):
    current_state = _frame.current_state
    CREATIVE_PLAY_MAP_PAGE = _frame.CREATIVE_PLAY_MAP_PAGE
    list_community_creative_level_entries = _frame.list_community_creative_level_entries
    current_account_index = _frame.current_account_index
    draw_creative_play_map_page = _frame.draw_creative_play_map_page
    screen = _frame.screen
    creative_play_map_scroll = _frame.creative_play_map_scroll
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    creative_play_map_entries = _frame.creative_play_map_entries
    creative_play_map_ui_cache = _frame.creative_play_map_ui_cache
    if not (current_state == CREATIVE_PLAY_MAP_PAGE):
        return False
    creative_play_map_entries = list_community_creative_level_entries(current_account_index)
    creative_play_map_ui_cache = draw_creative_play_map_page(
        screen,
        creative_play_map_entries,
        creative_play_map_scroll,
        account_index=current_account_index,
    )
    draw_reward_animation(screen, reward_animations)
    _frame.creative_play_map_entries = creative_play_map_entries
    _frame.creative_play_map_ui_cache = creative_play_map_ui_cache
    return True


def paint_creative_editor(_frame):
    current_state = _frame.current_state
    CREATIVE_EDITOR = _frame.CREATIVE_EDITOR
    draw_creative_editor = _frame.draw_creative_editor
    screen = _frame.screen
    creative_maze = _frame.creative_maze
    creative_editor_tool = _frame.creative_editor_tool
    creative_ghosts = _frame.creative_ghosts
    creative_spawn = _frame.creative_spawn
    creative_tools_panel_open = _frame.creative_tools_panel_open
    creative_levels_panel_open = _frame.creative_levels_panel_open
    creative_floors = _frame.creative_floors
    creative_floor_index = _frame.creative_floor_index
    creative_levels_scroll = _frame.creative_levels_scroll
    creative_reset_confirm = _frame.creative_reset_confirm
    draw_creative_reset_confirm_dialog = _frame.draw_creative_reset_confirm_dialog
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    creative_reset_ui_cache = _frame.creative_reset_ui_cache
    if not (current_state == CREATIVE_EDITOR):
        return False
    draw_creative_editor(
        screen, creative_maze, creative_editor_tool, creative_ghosts, creative_spawn,
        tools_open=creative_tools_panel_open,
        levels_open=creative_levels_panel_open,
        floor_count=len(creative_floors),
        selected_floor=creative_floor_index,
        levels_scroll=creative_levels_scroll,
    )
    if creative_reset_confirm:
        creative_reset_ui_cache = draw_creative_reset_confirm_dialog(screen)
    else:
        creative_reset_ui_cache = None
    draw_reward_animation(screen, reward_animations)
    _frame.creative_reset_ui_cache = creative_reset_ui_cache
    return True


def paint_creative_save_name(_frame):
    current_state = _frame.current_state
    CREATIVE_SAVE_NAME = _frame.CREATIVE_SAVE_NAME
    draw_creative_save_name_page = _frame.draw_creative_save_name_page
    screen = _frame.screen
    creative_save_name_text = _frame.creative_save_name_text
    creative_save_name_active = _frame.creative_save_name_active
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    creative_save_confirm_button = _frame.creative_save_confirm_button
    if not (current_state == CREATIVE_SAVE_NAME):
        return False
    _, _, creative_save_confirm_button = draw_creative_save_name_page(
        screen, creative_save_name_text, creative_save_name_active
    )
    draw_reward_animation(screen, reward_animations)
    _frame.creative_save_confirm_button = creative_save_confirm_button
    return True


def paint_creative_partie_page(_frame):
    current_state = _frame.current_state
    CREATIVE_PARTIE_PAGE = _frame.CREATIVE_PARTIE_PAGE
    draw_creative_partie_page = _frame.draw_creative_partie_page
    screen = _frame.screen
    creative_partie_available = _frame.creative_partie_available
    creative_partie_playlist = _frame.creative_partie_playlist
    creative_partie_scroll = _frame.creative_partie_scroll
    creative_partie_play_button = _frame.creative_partie_play_button
    creative_partie_available_buttons = _frame.creative_partie_available_buttons
    creative_partie_playlist_buttons = _frame.creative_partie_playlist_buttons
    creative_partie_content_h = _frame.creative_partie_content_h
    creative_partie_clip_h = _frame.creative_partie_clip_h
    if not (current_state == CREATIVE_PARTIE_PAGE):
        return False
    (
        _,
        creative_partie_play_button,
        creative_partie_available_buttons,
        creative_partie_playlist_buttons,
        creative_partie_content_h,
        creative_partie_clip_h,
    ) = draw_creative_partie_page(
        screen, creative_partie_available, creative_partie_playlist, creative_partie_scroll
    )
    _frame.creative_partie_play_button = creative_partie_play_button
    _frame.creative_partie_available_buttons = creative_partie_available_buttons
    _frame.creative_partie_playlist_buttons = creative_partie_playlist_buttons
    _frame.creative_partie_content_h = creative_partie_content_h
    _frame.creative_partie_clip_h = creative_partie_clip_h
    return True


def paint_sprite_page(_frame):
    current_state = _frame.current_state
    SPRITE_PAGE = _frame.SPRITE_PAGE
    draw_sprite_blank_page = _frame.draw_sprite_blank_page
    screen = _frame.screen
    creative_ghosts = _frame.creative_ghosts
    sprite_scroll_offset = _frame.sprite_scroll_offset
    sprite_pacman_button = _frame.sprite_pacman_button
    sprite_ghost_buttons = _frame.sprite_ghost_buttons
    sprite_content_height = _frame.sprite_content_height
    sprite_world_stats_button = _frame.sprite_world_stats_button
    sprite_movement_buttons = _frame.sprite_movement_buttons
    sprite_content_clip_h = _frame.sprite_content_clip_h
    if not (current_state == SPRITE_PAGE):
        return False
    (
        sprite_retour_button,
        sprite_pacman_button,
        sprite_ghost_buttons,
        sprite_content_height,
        sprite_clip,
        sprite_world_stats_button,
        sprite_movement_buttons,
    ) = draw_sprite_blank_page(
        screen, creative_ghosts, sprite_scroll_offset
    )
    sprite_content_clip_h = sprite_clip.height
    _frame.sprite_pacman_button = sprite_pacman_button
    _frame.sprite_ghost_buttons = sprite_ghost_buttons
    _frame.sprite_content_height = sprite_content_height
    _frame.sprite_world_stats_button = sprite_world_stats_button
    _frame.sprite_movement_buttons = sprite_movement_buttons
    _frame.sprite_content_clip_h = sprite_content_clip_h
    return True


def paint_world_stats_page(_frame):
    current_state = _frame.current_state
    WORLD_STATS_PAGE = _frame.WORLD_STATS_PAGE
    draw_world_stats_blank_page = _frame.draw_world_stats_blank_page
    screen = _frame.screen
    creative_maze = _frame.creative_maze
    creative_ghosts = _frame.creative_ghosts
    creative_spawn = _frame.creative_spawn
    world_stats_selected_tool = _frame.world_stats_selected_tool
    creative_teleports = _frame.creative_teleports
    creative_gravity = _frame.creative_gravity
    gravity_force_text = _frame.gravity_force_text
    gravity_interval_text = _frame.gravity_interval_text
    gravity_input_focus = _frame.gravity_input_focus
    world_stats_teleport_button = _frame.world_stats_teleport_button
    world_stats_gravity_button = _frame.world_stats_gravity_button
    world_stats_force_input = _frame.world_stats_force_input
    world_stats_interval_input = _frame.world_stats_interval_input
    world_stats_axis_h_button = _frame.world_stats_axis_h_button
    world_stats_axis_v_button = _frame.world_stats_axis_v_button
    if not (current_state == WORLD_STATS_PAGE):
        return False
    (
        world_stats_retour_button,
        world_stats_teleport_button,
        world_stats_gravity_button,
        world_stats_force_input,
        world_stats_interval_input,
        world_stats_axis_h_button,
        world_stats_axis_v_button,
        _,
        _,
    ) = draw_world_stats_blank_page(
        screen,
        creative_maze,
        creative_ghosts,
        creative_spawn,
        world_stats_selected_tool,
        creative_teleports,
        creative_gravity,
        gravity_force_text,
        gravity_interval_text,
        gravity_input_focus,
    )
    _frame.world_stats_teleport_button = world_stats_teleport_button
    _frame.world_stats_gravity_button = world_stats_gravity_button
    _frame.world_stats_force_input = world_stats_force_input
    _frame.world_stats_interval_input = world_stats_interval_input
    _frame.world_stats_axis_h_button = world_stats_axis_h_button
    _frame.world_stats_axis_v_button = world_stats_axis_v_button
    return True


def paint_player_stats_page(_frame):
    current_state = _frame.current_state
    PLAYER_STATS_PAGE = _frame.PLAYER_STATS_PAGE
    draw_player_stats_blank_page = _frame.draw_player_stats_blank_page
    screen = _frame.screen
    creative_maze = _frame.creative_maze
    creative_ghosts = _frame.creative_ghosts
    creative_spawn = _frame.creative_spawn
    player_stats_selected_tool = _frame.player_stats_selected_tool
    creative_player_teleports = _frame.creative_player_teleports
    creative_player_gravity = _frame.creative_player_gravity
    player_gravity_force_text = _frame.player_gravity_force_text
    player_gravity_interval_text = _frame.player_gravity_interval_text
    player_gravity_input_focus = _frame.player_gravity_input_focus
    player_immortality_text = _frame.player_immortality_text
    player_immortality_focus = _frame.player_immortality_focus
    player_stats_teleport_button = _frame.player_stats_teleport_button
    player_stats_gravity_button = _frame.player_stats_gravity_button
    player_stats_force_input = _frame.player_stats_force_input
    player_stats_interval_input = _frame.player_stats_interval_input
    player_stats_axis_h_button = _frame.player_stats_axis_h_button
    player_stats_axis_v_button = _frame.player_stats_axis_v_button
    player_stats_immortality_button = _frame.player_stats_immortality_button
    player_stats_immortality_input = _frame.player_stats_immortality_input
    if not (current_state == PLAYER_STATS_PAGE):
        return False
    (
        player_stats_retour_button,
        player_stats_teleport_button,
        player_stats_gravity_button,
        player_stats_force_input,
        player_stats_interval_input,
        player_stats_axis_h_button,
        player_stats_axis_v_button,
        player_stats_immortality_button,
        player_stats_immortality_input,
    ) = draw_player_stats_blank_page(
        screen,
        creative_maze,
        creative_ghosts,
        creative_spawn,
        player_stats_selected_tool,
        creative_player_teleports,
        creative_player_gravity,
        player_gravity_force_text,
        player_gravity_interval_text,
        player_gravity_input_focus,
        player_immortality_text,
        player_immortality_focus,
    )
    _frame.player_stats_teleport_button = player_stats_teleport_button
    _frame.player_stats_gravity_button = player_stats_gravity_button
    _frame.player_stats_force_input = player_stats_force_input
    _frame.player_stats_interval_input = player_stats_interval_input
    _frame.player_stats_axis_h_button = player_stats_axis_h_button
    _frame.player_stats_axis_v_button = player_stats_axis_v_button
    _frame.player_stats_immortality_button = player_stats_immortality_button
    _frame.player_stats_immortality_input = player_stats_immortality_input
    return True


def paint_sprite_detail_page(_frame):
    current_state = _frame.current_state
    SPRITE_DETAIL_PAGE = _frame.SPRITE_DETAIL_PAGE
    draw_sprite_detail_blank_page = _frame.draw_sprite_detail_blank_page
    screen = _frame.screen
    creative_maze = _frame.creative_maze
    creative_ghosts = _frame.creative_ghosts
    sprite_selected_kind = _frame.sprite_selected_kind
    sprite_selected_index = _frame.sprite_selected_index
    creative_spawn = _frame.creative_spawn
    sprite_detail_base_button = _frame.sprite_detail_base_button
    sprite_detail_perso_button = _frame.sprite_detail_perso_button
    if not (current_state == SPRITE_DETAIL_PAGE):
        return False
    sprite_detail_retour_button, sprite_detail_base_button, sprite_detail_perso_button = draw_sprite_detail_blank_page(
        screen, creative_maze, creative_ghosts, sprite_selected_kind, sprite_selected_index, creative_spawn
    )
    _frame.sprite_detail_base_button = sprite_detail_base_button
    _frame.sprite_detail_perso_button = sprite_detail_perso_button
    return True


def paint_ghost_movement_page(_frame):
    current_state = _frame.current_state
    GHOST_MOVEMENT_PAGE = _frame.GHOST_MOVEMENT_PAGE
    ghost_ai_mode_for_color = _frame.ghost_ai_mode_for_color
    sprite_movement_color = _frame.sprite_movement_color
    sprite_selected_index = _frame.sprite_selected_index
    creative_ghosts = _frame.creative_ghosts
    draw_ghost_movement_page = _frame.draw_ghost_movement_page
    screen = _frame.screen
    ghost_movement_mode_buttons = _frame.ghost_movement_mode_buttons
    if not (current_state == GHOST_MOVEMENT_PAGE):
        return False
    current_ghost_mode = ghost_ai_mode_for_color(sprite_movement_color)
    if 0 <= sprite_selected_index < len(creative_ghosts):
        g = creative_ghosts[sprite_selected_index]
        current_ghost_mode = g.get('mode') or ghost_ai_mode_for_color(g.get('color', sprite_movement_color))
    _, ghost_movement_mode_buttons = draw_ghost_movement_page(
        screen, sprite_movement_color, current_ghost_mode
    )
    _frame.ghost_movement_mode_buttons = ghost_movement_mode_buttons
    return True


def paint_ghost_path_page(_frame):
    current_state = _frame.current_state
    GHOST_PATH_PAGE = _frame.GHOST_PATH_PAGE
    sprite_selected_index = _frame.sprite_selected_index
    creative_ghosts = _frame.creative_ghosts
    draw_ghost_path_page = _frame.draw_ghost_path_page
    screen = _frame.screen
    creative_maze = _frame.creative_maze
    ghost_path_draft = _frame.ghost_path_draft
    ghost_path_clear_button = _frame.ghost_path_clear_button
    if not (current_state == GHOST_PATH_PAGE):
        return False
    ghost_entry = None
    if 0 <= sprite_selected_index < len(creative_ghosts):
        ghost_entry = creative_ghosts[sprite_selected_index]
    _, ghost_path_clear_button = draw_ghost_path_page(
        screen, creative_maze, ghost_entry, ghost_path_draft
    )
    _frame.ghost_path_clear_button = ghost_path_clear_button
    return True

