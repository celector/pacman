"""Boucle principale du jeu (main)."""

from datetime import datetime
import hashlib
import json
import math
import random
import sys

import pygame

from game.daily_quests import (
    claim_daily_quest,
    claim_daily_quests_bonus,
    count_claimable_daily_quests,
    draw_daily_quests_menu,
    ensure_daily_quests,
    record_daily_quest_event,
)
from game.music import JINGLE_TRACKS, MusicManager, preload_tracks_async, sync_music
from game.settings import (
    apply_control_preset,
    bind_control,
    can_bind_key,
    load_settings,
    movement_from_key,
    reset_controls,
    save_settings,
    toggle_mobile_mode,
)
from game.mobile_layout import (
    apply_mobile_layout_drag,
    grab_offset_for,
    hit_mobile_control_preview,
    layout_from_settings,
    preview_to_game,
    reset_mobile_layout,
)
from game.joystick_ui import (
    MOUSE_POINTER_ID,
    VirtualJoystick,
    finger_to_screen,
    should_use_joystick,
)
from game.modes.ghost_mode import GhostHunt, draw_ghost_hunt
from game.modes.local_concours import (
    LocalConcoursSearcher,
    MODE_CONCOURS,
    MODE_EQUIPE,
    draw_local_concours_search,
    draw_local_match,
)
from game.modes.ranked_arena import ArenaMatch, build_result_from_match, draw_arena_game
from game.modes.ranked_bot import (
    apply_match_result,
    draw_ranked_menu,
    draw_ranked_result,
    get_bot_name,
    get_ranked_from_account,
    get_tier_info,
    lp_after_level_up,
    normalize_ranked_stats,
    save_ranked_to_account,
    warmup_ranked_ui,
)

from game.constants import (
    BASE_FPS,
    BLACK,
    BLUE,
    CAPACITE_MAX_LEVEL,
    CELL_SIZE,
    DARK_BLUE,
    DEFAULT_GAME_CHARACTER,
    EQUIPMENT_TROPHY_TREE,
    EXIT_PORTAL_CELL,
    FANTOME_AMI_TOUCHES,
    GAME_TITLE,
    GHOST_ORANGE,
    GHOST_PINK,
    GRID_HEIGHT,
    GRID_WIDTH,
    MILLIONNAIRE_PACOINS,
    PLAYER_NAME_MAX,
    RED,
    SECRET_TROPHY_TREE,
    SHOP_CAPACITE_ITEMS,
    SHOP_POUVOIR_ITEMS,
    SIECL_DAYS_NEEDED,
    SILENCE_RADIO_MS,
    SIX_SEVEN_PACOINS,
    TROPHY_END_DIFFICILE,
    TROPHY_END_FACILE,
    TROPHY_END_HARDCORE,
    TROPHY_EQUIP_COMPLET,
    TROPHY_EQUIP_EQUIPE,
    TROPHY_EQUIP_PROS,
    TROPHY_EQUIP_UTILISE,
    TROPHY_FIRST_LEVEL,
    TROPHY_LEVEL_10,
    TROPHY_LEVEL_1_DONE,
    TROPHY_REWARD_NORMAL,
    TROPHY_REWARD_SECRET,
    TROPHY_SECRET_ANNEE,
    TROPHY_SECRET_CENT,
    TROPHY_SECRET_CHANCE,
    TROPHY_SECRET_COQ,
    TROPHY_SECRET_CREATEUR,
    TROPHY_SECRET_CTRLZ,
    TROPHY_SECRET_FANTOME_AMI,
    TROPHY_SECRET_FAUCHE,
    TROPHY_SECRET_GLOBE,
    TROPHY_SECRET_MIAM,
    TROPHY_SECRET_MILLION,
    TROPHY_SECRET_MIROIR,
    TROPHY_SECRET_PACIFISTE,
    TROPHY_SECRET_POIL,
    TROPHY_SECRET_REVENDRE,
    TROPHY_SECRET_SAISONNIER,
    TROPHY_SECRET_SERIE,
    TROPHY_SECRET_SIECL,
    TROPHY_SECRET_SILENCE,
    TROPHY_SECRET_SIXSEVEN,
    TROPHY_SECRET_SOMNAMBULE,
    TROPHY_SECRET_VIEUX,
    TROPHY_SURVIVAL_GHOST,
    TROPHY_SURVIVAL_PRODIGE,
    TROPHY_SURVIVAL_SERIE,
    TROPHY_SURVIVAL_TUEUR,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_lightning_bolt,
    draw_orbe_explosion,
    draw_tir_shot,
)
from game.assets import (
    _get_profile_badge_surface,
    _profile_badge_cache,
    build_font_option_rects,
    draw_lives_hearts,
    draw_retour_button,
    get_account_game_character,
    get_available_font_images,
    get_game_font,
    mouse_wheel_scroll_delta,
    render_fitted_name,
    update_maze_cell_display,
)
from game.backgrounds import _draw_page_background
from game.catalog import (
    ACCESSORY_BY_ID,
    SHAPE_SKIN_BY_ID,
    SHAPE_SKIN_IDS,
    get_shape_skin_price,
    is_shop_item_available,
    refresh_live_event_catalog,
    remember_cosmetic,
    resolve_shape_skin,
    shop_item_period_label,
)
from game.entities import (
    DEATH_ANIM_DURATION,
    Ghost,
    MAZES,
    Pacman,
    RAINBOW_CRIT_DURATION,
    THEME_NONE,
    activate_vision_x,
    apply_coffre_level_rewards,
    best_tp_destination,
    calculate_armor_lives_bonus,
    calculate_fire_duration,
    calculate_gadget_cooldown_duration,
    calculate_indigestion_chance,
    calculate_invincibilite_bonus,
    calculate_orbe_blast_radius,
    calculate_vision_x_cooldown,
    clear_maze_collectibles,
    count_points,
    despawn_ghost_at_death,
    draw_maze,
    draw_pacman_death_animation,
    draw_puenteur_perimeter,
    find_nearest_tir_target,
    get_equipped_gadget,
    get_equipped_pouvoir_type,
    get_most_common_ghost_color,
    ghost_ai_mode_for_color,
    ghost_is_out,
    maze_has_exit_portal,
    normalize_ghost_color,
    place_exit_portal,
    place_item_in_grid_or_bag,
    place_objet_in_inventaire,
    place_pouvoir_in_inventaire,
    push_orbe_fx,
    tick_orbe_blasts,
    push_tir_fx,
    resolve_character_theme,
    respawn_player_and_ghosts,
    roll_coup_critique,
    start_death_animation,
    start_game_with_difficulty,
    start_next_level,
    theme_is_unlocked,
    update_tir_fx,
    validate_ghost_custom_path,
)
from game.creative_data import (
    CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG,
    CREATIVE_COLLECTIBLE_REQUIRED_MSG,
    CREATIVE_DOWNLOAD_SEARCH_MAX,
    CREATIVE_GHOST_TOOLS,
    CREATIVE_LEVEL_NAME_MAX,
    CREATIVE_TILE_DOT,
    CREATIVE_TILE_EXIT,
    CREATIVE_TILE_PACGOMME,
    CREATIVE_TILE_PATH,
    CREATIVE_TILE_WALL,
    CREATIVE_WALL_COLOR,
    CREATIVE_FLOOR_COLOR,
    CREATIVE_TOOL_GHOST_BLUE,
    CREATIVE_TOOL_GHOST_ORANGE,
    CREATIVE_TOOL_GHOST_PINK,
    CREATIVE_TOOL_GHOST_RED,
    CREATIVE_TOOL_SPAWN,
    append_ghost_path_cell,
    apply_creative_gravity_step,
    arm_creative_exit_portal,
    build_creative_ghosts,
    clear_other_creative_exit_portals,
    creative_gravity_interval_frames,
    creative_maze_has_collectible,
    creative_screen_to_cell,
    default_creative_floor_payload,
    delete_named_creative_level,
    download_published_creative_map,
    extract_creative_floors_from_entry,
    find_creative_ghost_index,
    find_creative_spawn,
    find_creative_teleport_destination,
    get_default_creative_gravity,
    get_default_creative_maze,
    get_named_creative_levels,
    get_published_map_stats,
    has_downloaded_published_map,
    is_community_creative_level,
    list_community_creative_level_entries,
    list_personal_creative_level_names,
    list_published_creative_maps,
    load_creative_level,
    load_named_creative_floors,
    make_creative_level_payload,
    parse_creative_level_payload,
    place_creative_ghost,
    place_creative_teleport_point,
    player_immortality_display,
    player_immortality_to_frames,
    publish_creative_map_to_catalog,
    remove_creative_ghost_at,
    remove_creative_teleport_at,
    rename_named_creative_level,
    sanitize_creative_level_name,
    save_creative_level,
    save_named_creative_level,
    set_creative_ghost_custom_path,
    set_creative_ghost_mode,
    toggle_follow_creator,
    toggle_dislike_published_map,
    toggle_like_published_map,
    unpublish_creative_map_from_catalog,
    validate_creative_gravity,
    validate_player_immortality,
    world_stats_screen_to_cell,
)
from game.creative_ui import (
    draw_creative_download_page,
    draw_creative_edit_select_page,
    draw_creative_editor,
    draw_creative_map_manage_dialog,
    draw_creative_menu,
    draw_creative_partie_page,
    draw_creative_play_map_page,
    draw_creative_reset_confirm_dialog,
    draw_creative_save_name_page,
    draw_ghost_movement_page,
    draw_ghost_path_page,
    draw_player_stats_blank_page,
    draw_sprite_blank_page,
    draw_sprite_detail_blank_page,
    draw_world_stats_blank_page,
    get_creative_editor_ui_rects,
    ghost_path_screen_to_cell,
)
from game.market_data import (
    build_market_left_entries,
    build_vente_entries,
    collect_market_payments,
    enqueue_market_payment,
    get_vente_sell_prices,
    load_marketplace,
    market_selection_is_valid,
    market_skin_display_name,
    marketplace_new_id,
    save_marketplace,
    sell_one_capacite_level,
)
from game.items_ui import (
    draw_boutique,
    draw_game_gadget_button,
    draw_inventaire,
    draw_item_icon,
    draw_poche,
    draw_vente,
    get_item_description,
)
from game.market_ui import draw_skin_menu
from game.trophies import (
    HECTOR_BONUS_AMOUNT,
    campaign_win_level,
    equipment_trophy_progress,
    feed_hector_secret,
    get_hector_bonus_rects,
    grant_max_capacities,
    inventory_has_items,
    is_campaign_win,
    is_erased_creative_level,
    is_year_old_exclusive_skin,
    record_creative_test,
    record_game_in_two_days,
    record_globe_mode,
    record_level1_death_streak,
    record_market_skin_bought,
    record_market_skin_sold,
    record_seasonal_skin_purchase,
    record_secret_game_win,
    record_secret_solo_play,
    update_hard_win_streak,
)
from game.unlocks import (
    apply_cosmetic_unlock_reconciliation,
    cleanup_account_social_data_after_delete,
    is_avatar_unlocked,
    is_font_unlocked,
    sync_owned_avatars_for_account,
    sync_owned_fonts_for_account,
)
from game.rewards_save import (
    BATTLE_PASS_XP_PER_GHOST,
    REWARDS_DAILY_CLAIM,
    advance_login_streak_on_daily_claim,
    all_battle_pass_rewards_claimed,
    apply_currency_reward,
    apply_rolled_reward,
    auto_save_account_data,
    can_claim_daily_reward,
    clamp_battle_pass_xp,
    clear_reward_animations,
    default_streak_page,
    draw_achievement_toasts,
    draw_rewards_menu,
    enqueue_achievement_toast,
    ensure_reward_rolls,
    get_claimable_streak_milestones,
    get_infinite_money_rect,
    get_streak_nav_rects,
    get_today_date_str,
    grant_account_trophy,
    load_accounts_data,
    load_game_data_for_account,
    pacoins_to_battle_pass_xp,
    process_login_streak,
    push_starr_reward,
    reward_kind_text,
    reroll_daily_reward,
    try_upgrade_star_rarity,
    save_accounts_data,
    save_game_data_for_account,
    streak_reward_label,
    sync_runtime_battle_pass_month,
    update_achievement_toasts,
)
from game.account_ui import (
    _start_menu_metrics,
    can_create_account,
    draw_account_tuto_button,
    draw_mobile_mode_button,
    draw_avatar_menu,
    draw_avatar_tile_guide,
    draw_choice_button_guide,
    draw_customization_menu,
    draw_delete_confirmation,
    draw_enter_account_guide,
    draw_equipement_skill_tree_menu,
    draw_first_account_guide,
    draw_font_menu,
    draw_font_tile_guide,
    draw_music_listener_menu,
    draw_name_field_guide,
    draw_name_menu,
    draw_new_account_font_guide,
    draw_perso_menu,
    draw_reward_animation,
    draw_secret_skill_tree_menu,
    draw_settings_menu,
    draw_skill_tree_menu,
    draw_star_upgrade_menu,
    draw_start_account_hint,
    draw_start_menu,
    draw_survie_skill_tree_menu,
    draw_tutorial_finger,
    get_avatar_menu_rects,
    get_name_input_rect,
    is_playable_account,
    start_menu_profile_hit,
    touch_account_last_used,
)
from game.community_bots import ensure_community_bots, tick_community_bots
from game.shop_ui import (
    MODE_UNLOCKS,
    _overflow_layout,
    draw_difficulty,
    draw_menu,
    draw_passe_menu,
    draw_passe_plus_menu,
    draw_play_mode_menu,
    draw_shop,
    draw_shop_capacite,
    draw_shop_gadget,
    draw_shop_objet,
    draw_shop_pouvoir,
    is_ghost_mode_unlocked,
    is_play_mode_unlocked,
    purchase_play_mode,
    unlock_all_play_modes,
)
from game.tutorial import GameplayTutorial

def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption(GAME_TITLE)
    clock = pygame.time.Clock()
    
    # États du jeu
    START_MENU = "start_menu"
    CUSTOMIZATION_MENU = "customization_menu"
    FONT_MENU = "font_menu"
    AVATAR_MENU = "avatar_menu"
    NAME_MENU = "name_menu"
    MENU = "menu"
    SKILL_TREE_MENU = "skill_tree_menu"
    SURVIE_SKILL_TREE_MENU = "survie_skill_tree_menu"
    EQUIPEMENT_SKILL_TREE_MENU = "equipement_skill_tree_menu"
    SECRET_SKILL_TREE_MENU = "secret_skill_tree_menu"
    CREATIVE_MENU = "creative_menu"
    CREATIVE_EDITOR = "creative_editor"
    CREATIVE_SAVE_NAME = "creative_save_name"
    CREATIVE_PARTIE_PAGE = "creative_partie_page"
    CREATIVE_DOWNLOAD_PAGE = "creative_download_page"
    CREATIVE_PLAY_MAP_PAGE = "creative_play_map_page"
    CREATIVE_EDIT_SELECT_PAGE = "creative_edit_select_page"
    SPRITE_PAGE = "sprite_page"
    SPRITE_DETAIL_PAGE = "sprite_detail_page"
    GHOST_MOVEMENT_PAGE = "ghost_movement_page"
    GHOST_PATH_PAGE = "ghost_path_page"
    WORLD_STATS_PAGE = "world_stats_page"
    PLAYER_STATS_PAGE = "player_stats_page"
    PASSE_MENU = "passe_menu"
    BOUTIQUE = "boutique"
    PASSE_PLUS_MENU = "passe_plus_menu"
    STAR_UPGRADE_MENU = "star_upgrade_menu"
    GAME = "game"
    SHOP = "shop"
    SHOP_GADGET = "shop_gadget"
    SHOP_POUVOIR = "shop_pouvoir"
    SHOP_CAPACITE = "shop_capacite"
    SHOP_OBJET = "shop_objet"
    DIFFICULTY = "difficulty"
    POCHE = "poche"
    INVENTAIRE = "inventaire"
    VENTE = "vente"
    DAILY_REWARD_MENU = "daily_reward_menu"
    DAILY_QUESTS_MENU = "daily_quests_menu"
    SETTINGS_MENU = "settings_menu"
    MUSIC_LISTENER_MENU = "music_listener_menu"
    PERSO_MENU = "perso_menu"
    SKIN_MENU = "skin_menu"
    PLAY_MODE_MENU = "play_mode_menu"
    LOCAL_CONCOURS_SEARCH = "local_concours_search"
    LOCAL_CONCOURS_GAME = "local_concours_game"
    RANKED_MENU = "ranked_menu"
    RANKED_RESULT_MENU = "ranked_result_menu"
    RANKED_ARENA = "ranked_arena"
    GHOST_MODE = "ghost_mode"
    
    current_state = START_MENU  # Commencer par le menu de démarrage
    game_settings = load_settings()
    virtual_joystick = VirtualJoystick()
    virtual_joystick.apply_layout(game_settings)
    joystick_press = False
    settings_binding_action = None
    settings_ui_cache = None
    mobile_layout_drag = None  # {"kind", "grab"} pendant édition photo contrôles
    daily_quests_ui_cache = None
    defis_button = None
    lives_lost_this_level = 0
    music_listener_ui_cache = None
    music_listener_selected = None
    overflow_menu_open = False
    vente_return_state = "shop"
    skin_hub_tab = "skin"
    skin_menu_ui_cache = None
    market_search = ""
    market_focus = None  # search | price_p | price_c | price_g
    market_selected_slot = None
    market_price_p = "0"
    market_price_c = "0"
    market_price_g = "0"
    market_scroll_left = 0
    market_scroll_right = 0
    play_mode_ui_cache = None
    ghost_hunt = None
    creative_menu_ui_cache = None
    creative_download_ui_cache = None
    creative_play_map_ui_cache = None
    creative_edit_select_ui_cache = None
    creative_download_status = ""
    creative_download_scroll = 0
    creative_download_filter_author = None
    creative_download_search = ""
    creative_download_search_focus = False
    creative_published_maps = []
    creative_play_map_names = []
    creative_play_map_entries = []
    creative_play_map_scroll = 0
    creative_edit_map_names = []
    creative_edit_map_scroll = 0
    creative_editing_name = None
    creative_tools_panel_open = False
    creative_levels_panel_open = False
    creative_floors = [default_creative_floor_payload()]
    creative_floor_index = 0
    creative_play_floors = []
    creative_play_floor_index = 0
    creative_levels_scroll = 0
    creative_reset_confirm = False
    creative_reset_ui_cache = None
    creative_paint_last_cell = None
    creative_paint_active = False
    creative_map_manage_name = None
    creative_map_manage_mode = None  # menu | rename | delete
    creative_map_rename_text = ""
    creative_map_manage_ui_cache = None
    creative_partie_return_state = None
    creative_game_return_state = None  # où revenir après une partie créative
    creative_rewards_enabled = False  # True = maps communauté (pacoins / couronnes / XP)
    pending_play_mode = "classic"
    local_concours_searcher = LocalConcoursSearcher()
    local_concours_started_at = 0
    local_concours_ui_cache = None
    local_concours_retour_button = None
    ranked_ui_cache = None
    perso_ui_cache = None
    perso_show_themes = False
    ranked_result_ui_cache = None
    ranked_show_ranks = False
    ranked_ui_warmed = False
    
    # Créer une copie du labyrinthe pour pouvoir modifier les points (niveau 1 = MAZE_1)
    maze = [row[:] for row in MAZES[0]]
    
    # Position initiale de Pacman
    pacman = Pacman(10, 15)
    
    # Créer des fantômes (niveau 1 : 1 fantôme bleu)
    ghosts = [
        Ghost(10, 9, BLUE),
    ]
    # Définir le chemin pour tous les fantômes bleus
    for ghost in ghosts:
        if ghost.mode == "patrol":
            ghost.set_path(maze)
    
    score = 0
    level = 1
    MAX_LIVES = 5  # Nombre maximum de vies
    last_bonus_score = 0  # Dernier multiple de 2000 atteint
    game_over = False
    won = False
    vulnerable_timer = 0
    VULNERABLE_DURATION = 50  # Durée de vulnérabilité en frames (5 secondes à 10 FPS)
    portal_level_clear = False  # True si le portail de sortie vient d'être atteint
    orbe_fx = []  # explosions / éclairs d'orbe [{"kind","px","py","timer","duration",...}]
    tir_fx = []  # projectiles du gadget Tir [{"sx","sy","ex","ey","timer","duration"}]
    level_transition = False
    level_transition_timer = 0
    respawn_timer = 0  # Timer pour la réapparition après perte de vie
    death_anim = None  # Animation de mort en cours {"x","y","dir","timer","duration","game_over_after"}
    crown_timer = 0  # Timer pour la couronne après avoir mangé un fantôme (3 secondes)
    crown_count = 0  # Compteur de couronnes gagnées pendant le jeu (temporaires)
    grande_couronne_count = 0  # Compteur de grandes couronnes
    last_ghost_time = 0  # Timer depuis le dernier fantôme mangé (en frames)
    difficulty = None  # Difficulté choisie ("facile", "moyen", "difficile")
    secret_run_started_at = None  # datetime du lancement de la partie solo en cours
    run_ghosts_killed = 0
    run_no_items = True
    silence_radio_since = None
    ghost_friend_hits = 0
    ghost_friend_touching = set()
    ctrlz_erased = False
    ctrlz_saved = False
    first_level_success_unlocked = False  # Succès "Premier niveau" déjà débloqué
    achievement_toasts = []
    is_adventure_mode = False  # Mode aventure activé ou non
    is_creative_mode = False  # Mode créatif activé ou non
    is_ranked_mode = False
    is_ranked_arena = False
    ranked_stats = normalize_ranked_stats({})
    ranked_result_info = None
    ranked_extra_ghost_updates = 0
    arena_match = None
    # Variables pour le système de maps 4x4 aux niveaux multiples de 10 en mode aventure
    map_x = 0  # Coordonnée X dans la grille 4x4 (0-3)
    map_y = 0  # Coordonnée Y dans la grille 4x4 (0-3)
    is_multi_map_mode = False  # Si on est en mode multi-map (niveau multiple de 10 en aventure)
    
    # Initialiser les données de jeu (seront chargées quand un compte est sélectionné)
    pouvoir_items = []  # Liste des items de pouvoir achetés
    gadget_items = []  # Liste des items de gadget achetés
    capacite_items = []  # Liste des items de capacité achetés
    objet_items = []  # Liste des items d'objet achetés
    inventaire_items_loaded = {}  # Dictionnaire des items dans l'inventaire {slot_name: item_data}
    jeton_poche = 0
    crown_poche = 0
    gemme_poche = 0
    bon_marche_ameliore = False
    battle_pass_xp = 0  # XP du passe de combat
    battle_pass_claimed_rewards = []  # Liste des récompenses récupérées du passe de combat
    battle_pass_plus_claimed_rewards = []  # Liste des récompenses récupérées du passe de combat +
    pass_plus_purchased = False  # Indique si le pass + a été acheté
    star_rarity = "rare"  # Rareté de l'étoile (rare, super_rare, epique, legendaire)
    star_clicks_remaining = 5  # Nombre de clics restants sur l'étoile
    star_punch_timer = 0  # Frames d'animation punch après un tap
    star_return_state = None  # PASSE_MENU ou DAILY_REWARD_MENU
    rewards_star_payload = None  # ("daily",) ou ("streak", day, kind) si depuis Récompenses
    rewards_star_taps = None  # legacy overlay (désactivé)
    rewards_star_color = None
    rewards_star_punch = 0
    xp_doubler_active = False  # Doubleur d'XP actif pour la prochaine partie
    xp_doublers_count = 0  # Nombre de doubleurs d'XP disponibles
    vulnerable_ghosts_eaten_this_game = 0  # Nombre de fantômes vulnérables mangés dans cette partie
    ghosts_killed_level1_this_game = 0
    used_stars = []  # Liste des niveaux d'étoiles déjà utilisées
    used_stars_plus = []  # Liste des niveaux d'étoiles déjà utilisées dans le pass +
    current_star_level = None  # Niveau de l'étoile actuellement ouverte
    is_plus_star = False  # Indique si l'étoile actuelle est du pass +
    reward_animations = []  # Liste des animations de récompenses actives
    hector_code_buffer = ""
    hector_menu_code_ok = False
    hector_bonus_unlocked = False
    equipement_trophy_rects = {}
    secret_skill_tree_retour_button = pygame.Rect(10, 10, 100, 40)
    passe_scroll_offset = 0  # Décalage de défilement pour le menu du battle pass
    passe_gain_xp_button = None
    last_daily_reward_date = ''
    login_streak = 0
    last_login_date = ''
    streak_claimed_milestones = []
    rewards_streak_page = None
    
    inventaire_items = inventaire_items_loaded.copy() if inventaire_items_loaded else {}  # Dictionnaire des items dans l'inventaire {slot_name: item_data}
    jeton_count = 0  # Compteur de jetons gagnés pendant le jeu (temporaires)
    # Calculer le bonus d'invincibilité selon le niveau de la capacité équipée
    invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
    invincibility_timer = 30 + invincibilite_bonus  # 3 secondes d'invincibilité au spawn (30 frames à 10 FPS) + bonus
    game_initialized = False  # Variable pour suivre si le jeu a été initialisé (pour éviter de réinitialiser les vies à chaque retour)
    game_needs_reset = False  # Variable pour suivre si la partie doit être réinitialisée au retour
    # Initialiser les vies : base 2 + bonus d'armures (grosse armure et armure de fer)
    armor_lives_bonus_init = calculate_armor_lives_bonus(inventaire_items)
    lives = 2 + armor_lives_bonus_init  # Chaque armure équipée donne +1 coeur (jusqu'à +2 si les deux sont équipées)
    selected_item = None  # Item sélectionné pour le drag and drop (slot_name, item_data)
    indigestion_timer = 0  # Timer pour l'indigestion (1 minute = 600 frames à 10 FPS)
    super_vie_active = False  # État de la super vie (invincibilité permanente sans clignotement)
    has_indigestion = False  # État d'indigestion
    item_description = None  # Description de l'item à afficher (None ou texte)
    rainbow_timer = 0  # Timer pour l'effet arc-en-ciel du coup critique (2 secondes = 20 frames à 10 FPS)
    is_rainbow_critique = False  # État d'arc-en-ciel (coup critique)
    ice_tiles = {}  # Dictionnaire pour stocker les cases de glace: {(x, y): timestamp}
    ICE_DURATION = 30  # Durée de la glace en frames (3 secondes à 10 FPS)
    pacman_last_pos = (pacman.x, pacman.y)  # Position précédente de Pacman pour créer la glace
    fire_tiles = {}  # Dictionnaire pour stocker les cases de feu: {(x, y): timestamp}
    FIRE_DURATION = 100  # Durée du feu en frames (10 secondes à 10 FPS)
    fire_active = False  # État d'activation du feu (si True, créer du feu sur le chemin)
    fire_timer = 0  # Timer pour la durée d'activation du feu (10 secondes)
    pacgomme_timers = {}  # Dictionnaire pour stocker les timers de réapparition des pacgommes: {(x, y): timer}
    PACGOMME_RESPAWN_TIME = 20  # Temps de réapparition des pacgommes en frames (2 secondes à 10 FPS)
    ghost_timers = {}  # Dictionnaire pour stocker les timers de réapparition des fantômes en mode aventure: {(start_x, start_y, color): timer}
    GHOST_RESPAWN_TIME = 50  # Temps de réapparition des fantômes en frames (5 secondes à 10 FPS)
    gadget_cooldown = 0  # Cooldown entre les utilisations de gadget (25 secondes = 250 frames à 10 FPS)
    GADGET_COOLDOWN_DURATION = 250  # Durée du cooldown en frames (25 secondes à 10 FPS)
    gadget_cooldown_max = GADGET_COOLDOWN_DURATION  # Durée de la recharge en cours (pour l'UI)
    MORT_COOLDOWN_DURATION = 600  # Durée du cooldown pour "mort" en frames (1 minute = 60 secondes = 600 frames à 10 FPS)
    mort_cooldown = 0  # Cooldown spécifique pour le gadget "mort"
    mort_cooldown_max = MORT_COOLDOWN_DURATION
    gadget_use_count = 0  # Compteur d'utilisations pour "double gadget" (alternance recharge instantanée/normale)
    BOMBE_COOLDOWN_DURATION = 600  # Durée du cooldown pour "bombe téléguidée" en frames (1 minute = 60 secondes = 600 frames à 10 FPS)
    bombe_cooldown = 0  # Cooldown spécifique pour le gadget "bombe téléguidée"
    bombe_cooldown_max = BOMBE_COOLDOWN_DURATION
    bombe_active = False  # État d'activation de la bombe téléguidée
    bombe_x = 0  # Position X de la bombe
    bombe_y = 0  # Position Y de la bombe
    bombe_timer = 0  # Timer avant l'explosion (10 secondes = 100 frames à 10 FPS)
    BOMBE_EXPLOSION_DELAY = 100  # Délai avant explosion en frames (10 secondes à 10 FPS)
    pacman_frozen = False  # Indique si Pacman est gelé (pendant le contrôle de la bombe)
    pieges = {}  # Dictionnaire pour stocker les pièges posés: {(x, y): True} (True = piège actif)
    PIEGE_IMMOBILISATION_DURATION = 100  # Durée d'immobilisation en frames (10 secondes à 10 FPS)
    portal1_pos = None  # Position du premier portail (x, y) ou None
    portal2_pos = None  # Position du deuxième portail (x, y) ou None
    portal_use_count = 0  # Compteur d'utilisation du portail (0, 1, ou 2)
    mur_pos = None  # Position du mur créé (x, y) ou None
    mur_use_count = 0  # Compteur d'utilisation du mur (0 ou 1)
    
    # Variables pour les boutons de difficulté
    retour_button = None
    button1 = None
    button2 = None
    button3 = None
    button4 = None
    # Variables pour les boutons du magasin
    # Variables pour l'inventaire
    inventaire_retour_button = None
    inventaire_slots = None
    inventaire_start_button = None
    inventaire_difficulty_button = None
    inventaire_before_game = False  # Variable pour savoir si on est dans l'inventaire avant de commencer la partie
    music = MusicManager(
        volume=game_settings["music_volume"],
        sfx_volume=game_settings.get("sfx_volume", 0.6),
    )
    music._sfx.preload()
    preload_tracks_async()

    def play_game_sfx(name, min_interval_ms=0):
        music.play_sfx(name, game_settings.get("sfx_volume", 0.6), min_interval_ms=min_interval_ms)
    shop_retour_button = None
    shop_gadget_button = None
    shop_pouvoir_button = None
    shop_objet_button = None
    shop_capacite_button = None
    shop_vente_button = None
    shop_boutique_button = None
    # Variables pour les boutons de l'écran gadget
    shop_gadget_retour_button = None
    shop_explosion_button = None
    shop_vision_x_button = None
    shop_feu_button = None
    shop_tir_button = None
    shop_mort_button = None
    shop_bombe_button = None
    shop_piege_button = None
    shop_tp_button = None
    shop_portail_button = None
    shop_mur_button = None
    # Variables pour les boutons de l'écran pouvoir
    shop_pouvoir_retour_button = None
    shop_longue_vue_button = None
    shop_double_longue_vue_button = None
    shop_puenteur_button = None
    shop_bon_gout_button = None
    shop_pas_indigestion_button = None
    shop_glace_button = None
    shop_skin_bleu_button = None
    shop_skin_orange_button = None
    shop_skin_rose_button = None
    shop_skin_rouge_button = None
    # Variables pour les boutons de l'écran capacité
    shop_capacite_retour_button = None
    shop_bon_marche_button = None
    shop_piquant_button = None
    shop_pacgum_button = None
    shop_bonbe_button = None
    shop_indigestion_button = None
    shop_bon_vue_button = None
    shop_gel_button = None
    shop_lunette_button = None
    shop_invincibilite_button = None
    shop_ameliorer_button = None
    # Variables pour les boutons de l'écran objet
    shop_objet_retour_button = None
    shop_piece_mythique_button = None
    shop_grosse_armure_button = None
    shop_armure_fer_button = None
    shop_flamme_button = None
    shop_givre_button = None
    shop_infra_rouge_button = None
    shop_bric_button = None
    shop_coffre_fort_button = None
    shop_coffre_tresor_button = None
    shop_double_gadget_button = None
    # Variable pour le bouton retour dans le jeu
    game_retour_button = None
    game_gadget_button = None
    
    # Variable pour le défilement dans l'écran de vente
    vente_scroll_offset = 0
    
    # Variable pour le défilement dans le menu de démarrage
    start_menu_scroll_offset = 0
    start_plus_button = None
    start_tuto_button = None
    start_mobile_button = None
    account_tuto_on = False
    account_tuto_focus = None
    gameplay_tuto = GameplayTutorial()
    start_profile_rects = []
    start_menu_total_height = 0
    font_valider_button = None
    avatar_valider_button = None
    font_unlock_all_button = None
    avatar_unlock_all_button = None
    pending_all_fonts_unlocked = False
    pending_all_avatars_unlocked = False
    sprite_scroll_offset = 0
    sprite_content_height = 0
    sprite_content_clip_h = 300
    sprite_pacman_button = None
    sprite_ghost_buttons = []
    sprite_movement_buttons = []
    sprite_world_stats_button = None
    world_stats_teleport_button = None
    world_stats_gravity_button = None
    world_stats_force_input = None
    world_stats_interval_input = None
    world_stats_axis_h_button = None
    world_stats_axis_v_button = None
    world_stats_selected_tool = None  # "teleportation" | "gravite" | None
    gravity_input_focus = None  # "force" | "interval" | None
    gravity_force_text = "0"
    gravity_interval_text = "10"
    sprite_selected_kind = "pacman"  # "pacman" ou "ghost"
    sprite_selected_index = 0
    sprite_movement_color = BLUE
    sprite_detail_base_button = None
    sprite_detail_perso_button = None
    ghost_movement_mode_buttons = {}
    ghost_path_draft = []
    ghost_path_clear_button = None
    ghost_path_return_state = SPRITE_DETAIL_PAGE
    creative_save_name_text = ""
    creative_save_name_active = True
    creative_save_confirm_button = None
    creative_partie_available = []
    creative_partie_playlist = []
    creative_partie_queue = []
    creative_partie_index = 0
    creative_partie_scroll = 0
    creative_partie_available_buttons = []
    creative_partie_playlist_buttons = []
    creative_partie_play_button = None
    creative_partie_content_h = 0
    creative_partie_clip_h = 300
    start_menu_total_height = 0  # Hauteur totale du contenu dans le menu de démarrage
    
    # Variables pour les comptes multiples
    accounts = load_accounts_data()  # Charger les comptes sauvegardés
    ensure_community_bots(accounts)
    refresh_live_event_catalog(force=True)  # Publier auto les events réels en cours (2–15 j)
    for _acc in accounts:
        if _acc.get('player_name') and _acc.get('selected_avatar') and _acc.get('selected_font'):
            _get_profile_badge_surface(_acc.get('selected_font'), _acc.get('selected_avatar'), 50)
    current_account_index = None  # Index du compte actuellement sélectionné
    creating_new_account = False  # Si on est en train de créer un nouveau compte
    editing_profile = False  # Édition du profil depuis le menu principal
    
    # Variables pour la suppression de compte
    account_long_press_timer = 0  # Timer pour détecter l'appui long
    account_long_press_index = None  # Index du compte sur lequel on maintient le clic
    mouse_button_down = False  # Si le bouton de la souris est enfoncé
    ui_skip_next_up = False  # Ignore le prochain mouse-up (évite double-clic après changement d'écran)
    ui_press_pos = None  # Position de l'appui pour exiger appui+relâche sur le même clic
    delete_confirmation_step = 0  # 0 = pas de confirmation, 1 = première confirmation, 2 = deuxième confirmation
    account_to_delete = None  # Index du compte à supprimer
    
    # Variables pour le menu nom (pour la création/édition de compte)
    player_name = ""  # Nom du joueur
    name_input_active = False  # Si le champ de texte est actif
    
    # Variable pour l'avatar sélectionné
    selected_avatar = None  # "avatar1", "avatar2", "avatar3" ou None
    
    # Variable pour la police sélectionnée
    selected_font = None  # Nom de fichier de la font sélectionnée (ou valeur legacy)
    pending_font = None  # Nom de fichier temporaire dans le menu font
    pending_avatar = None  # Sélection temporaire dans le menu avatar
    game_character = DEFAULT_GAME_CHARACTER  # Personnage en partie
    character_theme = THEME_NONE
    owned_skins = []  # Skins géométriques achetés
    owned_accessories = []
    equipped_accessories = {"lunette": None, "casquette": None, "pistolet": None, "saisonnier": None}
    creative_maze, creative_ghosts, creative_spawn, creative_teleports, creative_gravity, creative_player_teleports, creative_player_gravity, creative_player_immortality = load_creative_level(None)
    creative_editor_tool = CREATIVE_TILE_WALL
    creative_planned_exit = None
    creative_teleport_cooldown = 0
    creative_player_teleport_cooldown = 0
    creative_gravity_timer = 0
    creative_player_gravity_timer = 0
    gravity_force_text = str(creative_gravity.get('force', 0))
    gravity_interval_text = str(creative_gravity.get('interval', 10))
    player_gravity_force_text = str(creative_player_gravity.get('force', 0))
    player_gravity_interval_text = str(creative_player_gravity.get('interval', 10))
    player_immortality_text = player_immortality_display(creative_player_immortality)
    player_immortality_focus = False
    player_stats_selected_tool = None
    player_gravity_input_focus = None
    player_stats_teleport_button = None
    player_stats_gravity_button = None
    player_stats_immortality_button = None
    player_stats_immortality_input = None
    player_stats_force_input = None
    player_stats_interval_input = None
    player_stats_axis_h_button = None
    player_stats_axis_v_button = None

    def sync_gravity_from_text():
        nonlocal creative_gravity, gravity_force_text, gravity_interval_text
        try:
            force = int(gravity_force_text) if gravity_force_text not in ("", "-", "+") else creative_gravity['force']
        except ValueError:
            force = creative_gravity['force']
        try:
            interval = int(gravity_interval_text) if gravity_interval_text != "" else creative_gravity['interval']
        except ValueError:
            interval = creative_gravity['interval']
        creative_gravity = validate_creative_gravity({
            'force': force,
            'interval': interval,
            'axis': creative_gravity.get('axis', 'horizontal'),
        })
        gravity_force_text = str(creative_gravity['force'])
        gravity_interval_text = str(creative_gravity['interval'])

    def sync_player_gravity_from_text():
        nonlocal creative_player_gravity, player_gravity_force_text, player_gravity_interval_text
        try:
            force = int(player_gravity_force_text) if player_gravity_force_text not in ("", "-", "+") else creative_player_gravity['force']
        except ValueError:
            force = creative_player_gravity['force']
        try:
            interval = int(player_gravity_interval_text) if player_gravity_interval_text != "" else creative_player_gravity['interval']
        except ValueError:
            interval = creative_player_gravity['interval']
        creative_player_gravity = validate_creative_gravity({
            'force': force,
            'interval': interval,
            'axis': creative_player_gravity.get('axis', 'horizontal'),
        })
        player_gravity_force_text = str(creative_player_gravity['force'])
        player_gravity_interval_text = str(creative_player_gravity['interval'])

    def sync_player_immortality_from_text():
        nonlocal creative_player_immortality, player_immortality_text
        if player_immortality_text.strip().upper() in ("INF", "INFINI", "INFINITE", "∞"):
            creative_player_immortality = -1
        else:
            try:
                v = int(player_immortality_text) if player_immortality_text != "" else 0
            except ValueError:
                v = creative_player_immortality if isinstance(creative_player_immortality, int) else 0
            creative_player_immortality = validate_player_immortality(v)
        player_immortality_text = player_immortality_display(creative_player_immortality)

    def prepare_creative_play_floors(floors=None, start_floor=0):
        """Prépare la liste d'étages joués (copie) et charge l'étage de départ."""
        nonlocal creative_play_floors, creative_play_floor_index
        if floors is None:
            snapshot_current_creative_floor()
            floors = creative_floors
        creative_play_floors = []
        for raw in floors or []:
            parsed = parse_creative_level_payload(raw)
            if parsed:
                creative_play_floors.append(make_creative_level_payload(*parsed))
        if not creative_play_floors:
            creative_play_floors = [default_creative_floor_payload()]
        creative_play_floor_index = max(0, min(int(start_floor or 0), len(creative_play_floors) - 1))
        parsed = parse_creative_level_payload(creative_play_floors[creative_play_floor_index])
        if parsed:
            apply_creative_payload_tuple(parsed)

    def load_creative_play_floor_into_game(floor_index):
        """Charge un étage en cours de partie (sans reset score/vies)."""
        nonlocal creative_play_floor_index, maze, pacman, ghosts, invincibility_timer
        nonlocal ice_tiles, pacgomme_timers, ghost_timers, fire_tiles, pieges
        nonlocal mur_pos, portal1_pos, portal2_pos, pacman_last_pos, level
        nonlocal creative_teleport_cooldown, creative_player_teleport_cooldown
        nonlocal creative_gravity_timer, creative_player_gravity_timer
        nonlocal creative_planned_exit
        if not (0 <= floor_index < len(creative_play_floors)):
            return False
        parsed = parse_creative_level_payload(creative_play_floors[floor_index])
        if parsed is None:
            return False
        apply_creative_payload_tuple(parsed)
        creative_play_floor_index = floor_index
        maze = [row[:] for row in creative_maze]
        creative_planned_exit = arm_creative_exit_portal(maze)
        spawn_x, spawn_y = find_creative_spawn(maze, creative_ghosts, creative_spawn)
        pacman = Pacman(spawn_x, spawn_y)
        ghosts = build_creative_ghosts(maze, creative_ghosts)
        invincibility_timer = player_immortality_to_frames(creative_player_immortality)
        ice_tiles = {}
        pacgomme_timers = {}
        ghost_timers = {}
        fire_tiles = {}
        pieges = {}
        mur_pos = None
        portal1_pos = None
        portal2_pos = None
        creative_teleport_cooldown = 0
        creative_player_teleport_cooldown = 0
        creative_gravity_timer = 0
        creative_player_gravity_timer = 0
        pacman_last_pos = (pacman.x, pacman.y)
        level = creative_play_floor_index + 1
        return True

    def leave_creative_gameplay(show_win_message=False):
        """Quitte une partie créative vers l'écran d'origine (éditeur / communauté / partie)."""
        nonlocal is_creative_mode, current_state, won, game_over, game_initialized
        nonlocal creative_play_map_names, creative_play_map_entries
        nonlocal creative_game_return_state, creative_rewards_enabled
        nonlocal jeton_poche, crown_poche, jeton_count, crown_count, battle_pass_xp
        target = creative_game_return_state or CREATIVE_EDITOR
        rewards_on = creative_rewards_enabled
        gained_pacoins = int(jeton_count or 0)
        gained_crowns = int(crown_count or 0)
        if rewards_on and show_win_message:
            jeton_poche = int(jeton_poche or 0) + gained_pacoins
            crown_poche = int(crown_poche or 0) + gained_crowns
            jeton_count = 0
            crown_count = 0
            # XP minimum de fin de partie (comme le mode classique)
            if vulnerable_ghosts_eaten_this_game == 0 and current_account_index is not None:
                xp_gained = 10
                if xp_doubler_active:
                    xp_gained *= 2
                if not isinstance(battle_pass_xp, (int, float)):
                    battle_pass_xp = 0
                battle_pass_xp = clamp_battle_pass_xp(
                    int(battle_pass_xp) + xp_gained,
                    battle_pass_claimed_rewards,
                    used_stars,
                )
            if current_account_index is not None:
                auto_save_account_data(
                    current_account_index, pouvoir_items, gadget_items, objet_items,
                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                    used_stars_plus, pass_plus_purchased,
                )
        is_creative_mode = False
        creative_rewards_enabled = False
        won = False
        game_over = False
        game_initialized = False
        restore_creative_editor()
        if target == CREATIVE_PLAY_MAP_PAGE:
            creative_play_map_entries = list_community_creative_level_entries(current_account_index)
            creative_play_map_names = [e["name"] for e in creative_play_map_entries]
            current_state = CREATIVE_PLAY_MAP_PAGE
        else:
            current_state = target
        if show_win_message:
            if target == CREATIVE_EDITOR:
                msg = "Test réussi ! Retour au craft"
            elif target in (CREATIVE_PLAY_MAP_PAGE, CREATIVE_DOWNLOAD_PAGE):
                if rewards_on and (gained_pacoins or gained_crowns):
                    msg = f"Map gagnée ! +{gained_pacoins} pacoins  +{gained_crowns} couronnes"
                else:
                    msg = "Map gagnée ! Retour aux maps commu"
            elif target == CREATIVE_PARTIE_PAGE:
                msg = "Partie terminée !"
            else:
                msg = "Map terminée !"
            reward_animations.append({
                'text': msg,
                'x': WINDOW_WIDTH // 2,
                'y': 90,
                'color': (80, 230, 140),
                'timer': 0,
            })

    def advance_creative_after_portal():
        """Après le portail créatif : étage suivant, sinon retour craft / maps commu."""
        nonlocal won, level_transition, level_transition_timer, creative_partie_index
        next_floor = creative_play_floor_index + 1
        if next_floor < len(creative_play_floors):
            if load_creative_play_floor_into_game(next_floor):
                play_game_sfx("level_up")
                level_transition = True
                level_transition_timer = 60
                return True
            leave_creative_gameplay(show_win_message=True)
            return True
        if creative_partie_queue and creative_partie_index + 1 < len(creative_partie_queue):
            creative_partie_index += 1
            next_name = creative_partie_queue[creative_partie_index]
            next_floors = load_named_creative_floors(next_name, current_account_index)
            if next_floors:
                prepare_creative_play_floors(floors=next_floors, start_floor=0)
                if load_creative_play_floor_into_game(0):
                    note_creative_test(next_name)
                    play_game_sfx("level_up")
                    level_transition = True
                    level_transition_timer = 60
                    return True
            leave_creative_gameplay(show_win_message=True)
            return True
        leave_creative_gameplay(show_win_message=True)
        return True

    def start_creative_gameplay(level_name=None, floors=None, start_floor=0, return_state=None):
        nonlocal maze, pacman, ghosts, score, last_bonus_score, game_over, won
        nonlocal ice_tiles, pacgomme_timers, ghost_timers, pacman_last_pos, vulnerable_timer
        nonlocal level_transition, level_transition_timer, respawn_timer, death_anim, lives, invincibility_timer
        nonlocal crown_timer, level, invincibilite_bonus, has_indigestion, indigestion_timer
        nonlocal gadget_cooldown, gadget_use_count, portal_use_count, portal1_pos, portal2_pos
        nonlocal vulnerable_ghosts_eaten_this_game, crown_count, jeton_count, last_ghost_time
        nonlocal fire_tiles, fire_active, fire_timer, mort_cooldown, bombe_cooldown, bombe_active
        nonlocal pieges, mur_pos, mur_use_count, rainbow_timer, is_rainbow_critique, game_initialized
        nonlocal is_adventure_mode, is_creative_mode, current_state, creative_teleport_cooldown
        nonlocal creative_gravity_timer, creative_player_teleport_cooldown, creative_player_gravity_timer
        nonlocal creative_game_return_state, creative_rewards_enabled, lives_lost_this_level
        nonlocal creative_planned_exit
        creative_game_return_state = return_state or CREATIVE_EDITOR
        # Récompenses seulement pour les maps téléchargées (pas le test éditeur)
        creative_rewards_enabled = creative_game_return_state in (
            CREATIVE_PLAY_MAP_PAGE, CREATIVE_DOWNLOAD_PAGE,
        )
        sync_gravity_from_text()
        sync_player_gravity_from_text()
        sync_player_immortality_from_text()
        prepare_creative_play_floors(floors=floors, start_floor=start_floor)
        maze = [row[:] for row in creative_maze]
        creative_planned_exit = arm_creative_exit_portal(maze)
        spawn_x, spawn_y = find_creative_spawn(maze, creative_ghosts, creative_spawn)
        pacman = Pacman(spawn_x, spawn_y)
        ghosts = build_creative_ghosts(maze, creative_ghosts)
        creative_teleport_cooldown = 0
        creative_player_teleport_cooldown = 0
        creative_gravity_timer = 0
        creative_player_gravity_timer = 0
        score = 0
        last_bonus_score = 0
        game_over = False
        won = False
        ice_tiles = {}
        pacgomme_timers = {}
        ghost_timers = {}
        pacman_last_pos = (pacman.x, pacman.y)
        vulnerable_timer = 0
        level_transition = False
        level_transition_timer = 0
        respawn_timer = 0
        death_anim = None
        lives = 3
        invincibility_timer = player_immortality_to_frames(creative_player_immortality)
        crown_timer = 0
        level = creative_play_floor_index + 1
        invincibilite_bonus = 0
        has_indigestion = False
        indigestion_timer = 0
        gadget_cooldown = 0
        gadget_use_count = 0
        portal_use_count = 0
        portal1_pos = None
        portal2_pos = None
        vulnerable_ghosts_eaten_this_game = 0
        ghosts_killed_level1_this_game = 0
        crown_count = 0
        jeton_count = 0
        last_ghost_time = 0
        fire_tiles = {}
        fire_active = False
        fire_timer = 0
        mort_cooldown = 0
        bombe_cooldown = 0
        bombe_active = False
        pieges = {}
        mur_pos = None
        mur_use_count = 0
        rainbow_timer = 0
        is_rainbow_critique = False
        game_initialized = True
        is_adventure_mode = False
        is_creative_mode = True
        current_state = GAME
        lives_lost_this_level = 0
        progress_daily_quest("play_creative", 1, save_now=True)
        progress_daily_quest("play_games", 1, save_now=True)
        note_creative_test(level_name)

    def progress_daily_quest(event_name, amount=1, save_now=False):
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        newly_done, changed = record_daily_quest_event(
            acc, event_name, amount, account_index=current_account_index
        )
        for q in newly_done:
            achievement_toasts.append({
                "id": f"daily_quest_{q['id']}",
                "kind": "goal",
                "header": "Défi du jour terminé !",
                "title": q["title"],
                "start": None,
            })
        if changed and (save_now or newly_done):
            save_accounts_data(accounts)

    def unlock_trophy(trophy_id, message="Nouveau succès débloqué !"):
        nonlocal achievement_toasts, jeton_poche, crown_poche, gemme_poche
        if is_creative_mode and trophy_id != TROPHY_SECRET_CREATEUR:
            return
        if grant_account_trophy(accounts, current_account_index, trophy_id):
            enqueue_achievement_toast(achievement_toasts, trophy_id, message)
            if trophy_id in SECRET_TROPHY_TREE:
                pacoins, crowns, gems = TROPHY_REWARD_SECRET
                anim_color = (255, 215, 0)
            else:
                pacoins, crowns, gems = TROPHY_REWARD_NORMAL
                anim_color = (0, 220, 120)
            jeton_poche = int(jeton_poche or 0) + pacoins
            crown_poche = int(crown_poche or 0) + crowns
            gemme_poche = int(gemme_poche or 0) + gems
            reward_animations.append({
                'text': f"+{pacoins} pacoins  +{crowns} couronnes  +{gems} gemmes",
                'x': WINDOW_WIDTH // 2,
                'y': WINDOW_HEIGHT // 2 + 40,
                'color': anim_color,
                'timer': 0,
                'font_size': 26,
                'no_grow': True,
            })
            if current_account_index is not None:
                auto_save_account_data(
                    current_account_index, pouvoir_items, gadget_items, objet_items,
                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                    login_streak, last_login_date, streak_claimed_milestones,
                )

    def note_solo_play(mode):
        nonlocal secret_run_started_at, run_ghosts_killed, run_no_items, lives_lost_this_level
        lives_lost_this_level = 0
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        progress_daily_quest("play_games", 1, save_now=False)
        secret_run_started_at = datetime.now()
        run_ghosts_killed = 0
        run_no_items = not inventory_has_items(inventaire_items)
        newly = record_secret_solo_play(acc, mode)
        if record_game_in_two_days(acc):
            newly.append(TROPHY_SECRET_CENT)
        if record_globe_mode(acc, mode):
            newly.append(TROPHY_SECRET_GLOBE)
        if newly:
            save_accounts_data(accounts)
            names = {
                TROPHY_SECRET_SOMNAMBULE: "Somnambule",
                TROPHY_SECRET_COQ: "Au chant du coq",
                TROPHY_SECRET_CENT: "3 chiffres !",
                TROPHY_SECRET_MIAM: "Miam Miam",
                TROPHY_SECRET_GLOBE: "Globe-trotter",
            }
            for trophy_id in newly:
                unlock_trophy(trophy_id, names.get(trophy_id, "Trophée secret"))
        else:
            save_accounts_data(accounts)

    def note_secret_game_win():
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        newly = record_secret_game_win(acc, secret_run_started_at)
        if run_ghosts_killed == 0 and not is_ranked_arena:
            acc["secret_pacifiste"] = True
            newly.append(TROPHY_SECRET_PACIFISTE)
        if (
            run_no_items
            and not inventory_has_items(inventaire_items)
            and difficulty == "difficile"
            and not is_ranked_mode
            and not is_adventure_mode
            and not is_ranked_arena
        ):
            acc["secret_poil"] = True
            newly.append(TROPHY_SECRET_POIL)
        if not newly:
            return
        save_accounts_data(accounts)
        names = {
            TROPHY_SECRET_CHANCE: "Quelle chance",
            TROPHY_SECRET_ANNEE: "L'année dernière",
            TROPHY_SECRET_PACIFISTE: "Pacifiste",
            TROPHY_SECRET_POIL: "Poil",
        }
        for trophy_id in newly:
            unlock_trophy(trophy_id, names.get(trophy_id, "Trophée secret"))

    def note_skin_acquired(skin_id):
        if not skin_id or current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if record_seasonal_skin_purchase(acc, skin_id):
            save_accounts_data(accounts)
            unlock_trophy(TROPHY_SECRET_SAISONNIER, "Saisonnier")
        note_skin_equipped(skin_id)

    def note_skin_equipped(skin_id):
        if not skin_id or current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        if not is_year_old_exclusive_skin(skin_id):
            return
        acc = accounts[current_account_index]
        acc["secret_vieux"] = True
        save_accounts_data(accounts)
        unlock_trophy(TROPHY_SECRET_VIEUX, "Vieux joueur")

    def note_creative_test(level_name=None):
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if level_name:
            key = "n:" + str(level_name)
        else:
            payload = json.dumps(
                {"m": creative_maze, "g": creative_ghosts, "s": creative_spawn},
                sort_keys=True, default=str,
            )
            key = "h:" + hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]
        if record_creative_test(acc, key):
            unlock_trophy(TROPHY_SECRET_CREATEUR, "Créateur")
        if record_globe_mode(acc, "creative"):
            unlock_trophy(TROPHY_SECRET_GLOBE, "Globe-trotter")
        save_accounts_data(accounts)

    def check_six_seven_pacoins():
        if difficulty != "hardcore" or is_creative_mode or is_adventure_mode:
            return
        if current_state != GAME:
            return
        total = int(jeton_poche or 0)
        in_run = int(jeton_count or 0)
        if total != SIX_SEVEN_PACOINS and total + in_run != SIX_SEVEN_PACOINS:
            return
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if acc.get("secret_sixseven"):
            return
        acc["secret_sixseven"] = True
        save_accounts_data(accounts)
        unlock_trophy(TROPHY_SECRET_SIXSEVEN, "six seven")

    def check_currency_secret_trophies():
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        try:
            p = int(jeton_poche or 0)
            c = int(crown_poche or 0)
            g = int(gemme_poche or 0)
        except (TypeError, ValueError):
            return
        newly = []
        if p > 0 or c > 0 or g > 0:
            acc["secret_had_currency"] = True
        if p >= MILLIONNAIRE_PACOINS and not acc.get("secret_millionnaire"):
            acc["secret_millionnaire"] = True
            newly.append(TROPHY_SECRET_MILLION)
        if (
            acc.get("secret_had_win")
            and acc.get("secret_had_currency")
            and p == 0
            and c == 0
            and g == 0
            and not acc.get("secret_fauche")
        ):
            acc["secret_fauche"] = True
            newly.append(TROPHY_SECRET_FAUCHE)
        if not newly:
            return
        save_accounts_data(accounts)
        names = {
            TROPHY_SECRET_MILLION: "Millionnaire",
            TROPHY_SECRET_FAUCHE: "Fauché",
        }
        for trophy_id in newly:
            unlock_trophy(trophy_id, names.get(trophy_id, "Trophée secret"))

    def note_ghost_friend_touch(ghost_key):
        nonlocal ghost_friend_hits, ghost_friend_touching
        if is_creative_mode:
            return
        if ghost_key in ghost_friend_touching:
            return
        ghost_friend_touching.add(ghost_key)
        ghost_friend_hits += 1
        if ghost_friend_hits < FANTOME_AMI_TOUCHES:
            return
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if acc.get("secret_fantome_ami"):
            return
        acc["secret_fantome_ami"] = True
        save_accounts_data(accounts)
        unlock_trophy(TROPHY_SECRET_FANTOME_AMI, "Fantôme ami")

    def note_creative_erased():
        nonlocal ctrlz_erased, ctrlz_saved
        ctrlz_erased = True
        ctrlz_saved = False

    def note_creative_saved_state():
        nonlocal ctrlz_saved
        if ctrlz_erased and is_erased_creative_level(creative_maze, creative_ghosts):
            ctrlz_saved = True

    def note_creative_reloaded_state():
        if not (ctrlz_erased and ctrlz_saved):
            return
        if not is_erased_creative_level(creative_maze, creative_ghosts):
            return
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if acc.get("secret_ctrl_z"):
            return
        acc["secret_ctrl_z"] = True
        save_accounts_data(accounts)
        unlock_trophy(TROPHY_SECRET_CTRLZ, "Ctrl Z")

    def note_player_death():
        nonlocal ghost_friend_hits, ghost_friend_touching, lives_lost_this_level
        lives_lost_this_level += 1
        ghost_friend_hits = 0
        ghost_friend_touching = set()
        if is_creative_mode or is_adventure_mode or is_ranked_mode or is_ranked_arena:
            return
        if current_account_index is None or not (0 <= current_account_index < len(accounts)):
            return
        acc = accounts[current_account_index]
        if record_level1_death_streak(acc, at_level_one=(level == 1)):
            save_accounts_data(accounts)
            unlock_trophy(TROPHY_SECRET_MIROIR, "Miroir")
        else:
            save_accounts_data(accounts)

    def register_ghost_kill():
        nonlocal ghosts_killed_level1_this_game, run_ghosts_killed, battle_pass_xp
        if current_account_index is None:
            return
        if is_creative_mode and not creative_rewards_enabled:
            return
        if not (0 <= current_account_index < len(accounts)):
            return
        run_ghosts_killed += 1
        acc = accounts[current_account_index]
        acc['ghosts_killed'] = int(acc.get('ghosts_killed') or 0) + 1
        progress_daily_quest("eat_ghosts", 1, save_now=False)
        if level == 1:
            ghosts_killed_level1_this_game += 1
        # 15 XP battle pass par fantôme tué
        xp_gained = BATTLE_PASS_XP_PER_GHOST
        if xp_doubler_active:
            xp_gained *= 2
        if not isinstance(battle_pass_xp, (int, float)):
            battle_pass_xp = 0
        battle_pass_xp = clamp_battle_pass_xp(
            int(battle_pass_xp) + xp_gained,
            battle_pass_claimed_rewards,
            used_stars,
        )
        acc.setdefault('game_data', {})['battle_pass_xp'] = battle_pass_xp
        save_accounts_data(accounts)
        if acc['ghosts_killed'] >= 1:
            unlock_trophy(TROPHY_SURVIVAL_GHOST, "Apprenti tueur")
        if acc['ghosts_killed'] >= 5:
            unlock_trophy(TROPHY_SURVIVAL_TUEUR, "Tueur")
        if acc['ghosts_killed'] >= 10:
            unlock_trophy(TROPHY_SURVIVAL_PRODIGE, "Tueur prodige")
        if level == 1 and ghosts_killed_level1_this_game >= 5:
            unlock_trophy(TROPHY_SURVIVAL_SERIE, "Tueur en série")

    def add_run_pacoins(amount):
        """Ajoute des pacoins de run et convertit tous les 100 en 1 XP battle pass."""
        nonlocal jeton_count, battle_pass_xp
        amount = int(amount or 0)
        if amount <= 0:
            return
        jeton_count += amount
        if is_adventure_mode or current_account_index is None:
            return
        if is_creative_mode and not creative_rewards_enabled:
            return
        if not (0 <= current_account_index < len(accounts)):
            return
        progress_daily_quest("collect_pacoins", amount, save_now=False)
        gd = accounts[current_account_index].setdefault('game_data', {})
        bank = int(gd.get('battle_pass_pacoin_bank', 0) or 0)
        xp_units, bank = pacoins_to_battle_pass_xp(bank, amount)
        gd['battle_pass_pacoin_bank'] = bank
        if xp_units <= 0:
            return
        xp_gained = xp_units
        if xp_doubler_active:
            xp_gained *= 2
        if not isinstance(battle_pass_xp, (int, float)):
            battle_pass_xp = 0
        battle_pass_xp = clamp_battle_pass_xp(
            int(battle_pass_xp) + xp_gained,
            battle_pass_claimed_rewards,
            used_stars,
        )
        gd['battle_pass_xp'] = battle_pass_xp

    def grant_level_clear_trophies(completed_level):
        nonlocal lives_lost_this_level
        progress_daily_quest("win_level", 1, save_now=True)
        if lives_lost_this_level == 0:
            progress_daily_quest("perfect_level", 1, save_now=True)
        lives_lost_this_level = 0
        if is_creative_mode or is_adventure_mode or is_ranked_mode:
            return
        if completed_level == 1:
            unlock_trophy(TROPHY_LEVEL_1_DONE, "C'est fait")
            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                record_level1_death_streak(accounts[current_account_index], at_level_one=False)
                save_accounts_data(accounts)
        if completed_level >= 10:
            unlock_trophy(TROPHY_LEVEL_10, "Paquet")
        if difficulty == "facile" and completed_level >= 19:
            unlock_trophy(TROPHY_END_FACILE, "La fin ?")
        if difficulty == "difficile" and completed_level >= 30:
            unlock_trophy(TROPHY_END_DIFFICILE, "Difficile")
        if difficulty == "hardcore" and completed_level >= campaign_win_level("hardcore"):
            unlock_trophy(TROPHY_END_HARDCORE, "La fin !")
        if is_campaign_win(difficulty, completed_level) and current_account_index is not None and 0 <= current_account_index < len(accounts):
            if update_hard_win_streak(accounts[current_account_index], won=True, difficulty=difficulty):
                unlock_trophy(TROPHY_SECRET_SERIE, "Série")
            save_accounts_data(accounts)
            note_secret_game_win()

    def sync_equipment_trophies():
        progress = equipment_trophy_progress(
            pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, bon_marche_ameliore
        )
        for trophy_id, earned in progress.items():
            if earned:
                unlock_trophy(trophy_id, EQUIPMENT_TROPHY_TREE[trophy_id]["name"])

    def apply_creative_payload_tuple(loaded):
        nonlocal creative_maze, creative_ghosts, creative_spawn, creative_teleports
        nonlocal creative_gravity, creative_player_teleports, creative_player_gravity
        nonlocal creative_player_immortality
        (
            creative_maze, creative_ghosts, creative_spawn, creative_teleports,
            creative_gravity, creative_player_teleports, creative_player_gravity,
            creative_player_immortality,
        ) = loaded

    def restore_creative_editor():
        nonlocal creative_partie_queue, creative_partie_index
        nonlocal creative_play_floors, creative_play_floor_index
        nonlocal gravity_force_text, gravity_interval_text
        nonlocal player_gravity_force_text, player_gravity_interval_text, player_immortality_text
        if creative_floors:
            idx = creative_floor_index if 0 <= creative_floor_index < len(creative_floors) else 0
            load_creative_floor_into_editor(idx)
        else:
            apply_creative_payload_tuple(load_creative_level(current_account_index))
            sync_creative_editor_fields()
        gravity_force_text = str(creative_gravity.get('force', 0))
        gravity_interval_text = str(creative_gravity.get('interval', 10))
        player_gravity_force_text = str(creative_player_gravity.get('force', 0))
        player_gravity_interval_text = str(creative_player_gravity.get('interval', 10))
        player_immortality_text = player_immortality_display(creative_player_immortality)
        creative_partie_queue = []
        creative_partie_index = 0
        creative_play_floors = []
        creative_play_floor_index = 0

    def notify_creative_collectible_required(message=None):
        reward_animations.append({
            'text': message or CREATIVE_COLLECTIBLE_REQUIRED_MSG,
            'x': WINDOW_WIDTH // 2,
            'y': 90,
            'color': (255, 120, 100),
            'timer': 0,
            'font_size': 22,
            'no_grow': True,
            'max_width': WINDOW_WIDTH - 24,
        })

    def require_creative_collectible(maze=None):
        check = maze if maze is not None else creative_maze
        if creative_maze_has_collectible(check):
            return True
        notify_creative_collectible_required()
        return False

    def all_creative_floors_have_collectible():
        snapshot_current_creative_floor()
        floors = creative_floors or []
        if not floors:
            return creative_maze_has_collectible(creative_maze)
        for floor in floors:
            parsed = parse_creative_level_payload(floor)
            if not parsed or not creative_maze_has_collectible(parsed[0]):
                return False
        return True

    def require_all_creative_floors_collectible():
        if all_creative_floors_have_collectible():
            return True
        notify_creative_collectible_required(CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG)
        return False

    def start_creative_partie(queue):
        nonlocal creative_partie_queue, creative_partie_index
        if not queue:
            return
        floors = load_named_creative_floors(queue[0], current_account_index)
        if not floors:
            return
        missing_collectible = False
        for floor in floors:
            parsed = parse_creative_level_payload(floor)
            if not parsed or not creative_maze_has_collectible(parsed[0]):
                missing_collectible = True
                break
        if missing_collectible:
            notify_creative_collectible_required(CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG)
            return
        save_creative_level(
            creative_maze, creative_ghosts, current_account_index, creative_spawn,
            creative_teleports, creative_gravity, creative_player_teleports,
            creative_player_gravity, creative_player_immortality,
        )
        creative_partie_queue = list(queue)
        creative_partie_index = 0
        start_creative_gameplay(
            queue[0],
            floors=floors,
            start_floor=0,
            return_state=CREATIVE_PARTIE_PAGE,
        )

    def sync_creative_editor_fields():
        nonlocal gravity_force_text, gravity_interval_text
        nonlocal player_gravity_force_text, player_gravity_interval_text, player_immortality_text
        nonlocal creative_editor_tool
        gravity_force_text = str(creative_gravity.get('force', 0))
        gravity_interval_text = str(creative_gravity.get('interval', 10))
        player_gravity_force_text = str(creative_player_gravity.get('force', 0))
        player_gravity_interval_text = str(creative_player_gravity.get('interval', 10))
        player_immortality_text = player_immortality_display(creative_player_immortality)
        creative_editor_tool = CREATIVE_TILE_WALL

    def snapshot_current_creative_floor():
        nonlocal creative_floors
        if not creative_floors:
            creative_floors = [default_creative_floor_payload()]
        if not (0 <= creative_floor_index < len(creative_floors)):
            return
        creative_floors[creative_floor_index] = make_creative_level_payload(
            creative_maze, creative_ghosts, creative_spawn, creative_teleports, creative_gravity,
            creative_player_teleports, creative_player_gravity, creative_player_immortality,
        )

    def load_creative_floor_into_editor(index):
        nonlocal creative_floor_index
        if not creative_floors or not (0 <= index < len(creative_floors)):
            return False
        parsed = parse_creative_level_payload(creative_floors[index])
        if parsed is None:
            return False
        apply_creative_payload_tuple(parsed)
        creative_floor_index = index
        sync_creative_editor_fields()
        return True

    def open_creative_editor(map_name=None, as_new=False):
        """Ouvre l'éditeur sur une map nommée, ou une nouvelle map vide."""
        nonlocal current_state, creative_editing_name, creative_floors, creative_floor_index
        nonlocal creative_maze, creative_ghosts, creative_spawn, creative_teleports
        nonlocal creative_gravity, creative_player_teleports, creative_player_gravity
        nonlocal creative_player_immortality
        if as_new:
            creative_floors = [default_creative_floor_payload()]
            creative_floor_index = 0
            creative_editing_name = None
            load_creative_floor_into_editor(0)
        elif map_name:
            safe_name = sanitize_creative_level_name(map_name)
            named = get_named_creative_levels(current_account_index)
            payload = named.get(safe_name)
            # Maps communauté / d'un autre compte : lecture seule (pas d'édition)
            if not isinstance(payload, dict) or is_community_creative_level(payload):
                notify_creative_collectible_required("Tu ne peux éditer que tes propres maps")
                return False
            floors = extract_creative_floors_from_entry(payload)
            if not floors:
                return False
            creative_floors = [dict(f) for f in floors]
            creative_floor_index = 0
            creative_editing_name = safe_name
            load_creative_floor_into_editor(0)
        else:
            loaded = load_creative_level(current_account_index)
            creative_floors = [make_creative_level_payload(*loaded)]
            creative_floor_index = 0
            creative_editing_name = None
            apply_creative_payload_tuple(loaded)
            sync_creative_editor_fields()
        current_state = CREATIVE_EDITOR
        note_creative_reloaded_state()
        return True

    def switch_creative_floor(index):
        """Change d'étage dans la map en cours."""
        if index == creative_floor_index or not (0 <= index < len(creative_floors)):
            return False
        snapshot_current_creative_floor()
        return load_creative_floor_into_editor(index)

    def create_creative_floor():
        """Crée un nouvel étage après le dernier."""
        nonlocal creative_floors, creative_floor_index
        if not require_creative_collectible():
            return False
        snapshot_current_creative_floor()
        creative_floors.append(default_creative_floor_payload())
        creative_floor_index = len(creative_floors) - 1
        load_creative_floor_into_editor(creative_floor_index)
        return True

    def any_creative_floor_has_collectible():
        snapshot_current_creative_floor()
        for floor in creative_floors:
            parsed = parse_creative_level_payload(floor)
            if parsed and creative_maze_has_collectible(parsed[0]):
                return True
        return creative_maze_has_collectible(creative_maze)

    def leave_creative_editor():
        """Revient au menu de sélection. Sauvegarde seulement s'il y a PG/pacoin."""
        nonlocal current_state, creative_edit_map_names, creative_edit_map_scroll
        snapshot_current_creative_floor()
        if any_creative_floor_has_collectible():
            save_creative_level(
                creative_maze, creative_ghosts, current_account_index, creative_spawn,
                creative_teleports, creative_gravity, creative_player_teleports,
                creative_player_gravity, creative_player_immortality,
            )
            if creative_editing_name:
                save_named_creative_level(
                    creative_editing_name, creative_maze, creative_ghosts, current_account_index,
                    creative_spawn, creative_teleports, creative_gravity,
                    creative_player_teleports, creative_player_gravity, creative_player_immortality,
                    floors=creative_floors,
                )
            note_creative_saved_state()
        creative_edit_map_names = list_personal_creative_level_names(current_account_index)
        creative_edit_map_scroll = 0
        current_state = CREATIVE_EDIT_SELECT_PAGE
        return True

    def confirm_creative_named_save():
        nonlocal current_state, creative_save_name_text, creative_editing_name
        name = sanitize_creative_level_name(creative_save_name_text)
        if not name:
            return False
        if not require_creative_collectible():
            current_state = CREATIVE_EDITOR
            return False
        snapshot_current_creative_floor()
        save_named_creative_level(
            name, creative_maze, creative_ghosts, current_account_index, creative_spawn,
            creative_teleports, creative_gravity, creative_player_teleports,
            creative_player_gravity, creative_player_immortality,
            floors=creative_floors,
        )
        creative_editing_name = name
        note_creative_saved_state()
        current_state = CREATIVE_EDITOR
        return True

    def finish_ranked_match(player_won):
        nonlocal ranked_stats, ranked_result_info, is_ranked_mode, current_state
        nonlocal game_over, won, level_transition
        ranked_result_info = apply_match_result(ranked_stats, player_won)
        ranked_stats = ranked_result_info["stats"]
        if player_won:
            note_secret_game_win()
        if current_account_index is not None:
            save_ranked_to_account(accounts, current_account_index, ranked_stats, save_accounts_data)
            auto_save_account_data(
                current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
            )
        is_ranked_mode = False
        game_over = False
        won = False
        level_transition = False
        current_state = RANKED_RESULT_MENU
        music.play_sfx("victory" if player_won else "defeat", game_settings.get("sfx_volume", 0.6))

    def start_ranked_arena():
        nonlocal arena_match, current_state, is_ranked_mode, is_ranked_arena
        _trophy_n = 0
        if current_account_index is not None and 0 <= current_account_index < len(accounts):
            _trophy_n = len(accounts[current_account_index].get("trophies") or [])
        arena_match = ArenaMatch(
            ranked_stats["lp"],
            wins=ranked_stats.get("wins", 0),
            win_streak=ranked_stats.get("win_streak", 0),
            character_theme=resolve_character_theme(character_theme, ranked_stats, _trophy_n),
        )
        is_ranked_mode = False
        is_ranked_arena = True
        current_state = RANKED_ARENA
        note_solo_play("ranked")

    def prepare_pregame_inventory():
        """Réinitialise une partie et ouvre l'inventaire avant de jouer."""
        nonlocal maze, pacman, ghosts, score, level, last_bonus_score, game_over, won
        nonlocal vulnerable_timer, ice_tiles, fire_tiles, fire_active, fire_timer
        nonlocal gadget_cooldown, mort_cooldown, bombe_cooldown, bombe_active, pieges
        nonlocal portal1_pos, portal2_pos, portal_use_count, mur_pos, mur_use_count
        nonlocal gadget_use_count, invincibility_timer, level_transition, level_transition_timer
        nonlocal respawn_timer, crown_count, jeton_count, last_ghost_time
        nonlocal has_indigestion, indigestion_timer, game_needs_reset, game_initialized
        nonlocal current_state, inventaire_before_game, difficulty
        if game_needs_reset or not game_initialized:
            maze = [row[:] for row in MAZES[0]]
            pacman = Pacman(10, 15)
            ghosts = [Ghost(10, 9, BLUE)]
            for ghost in ghosts:
                if ghost.mode == "patrol":
                    ghost.set_path(maze)
            score = 0
            level = 1
            last_bonus_score = 0
            game_over = False
            won = False
            vulnerable_timer = 0
            ice_tiles = {}
            fire_tiles = {}
            fire_active = False
            fire_timer = 0
            gadget_cooldown = 0
            mort_cooldown = 0
            bombe_cooldown = 0
            bombe_active = False
            pieges = {}
            portal1_pos = None
            portal2_pos = None
            portal_use_count = 0
            mur_pos = None
            mur_use_count = 0
            gadget_use_count = 0
            invincibility_timer = 30 + invincibilite_bonus
            level_transition = False
            level_transition_timer = 0
            respawn_timer = 0
            crown_count = 0
            jeton_count = 0
            last_ghost_time = 0
            has_indigestion = False
            indigestion_timer = 0
            game_needs_reset = False
            game_initialized = True
        # Difficulté par défaut : normal (moyen) — modifiable via le bouton
        difficulty = "moyen"
        current_state = INVENTAIRE
        inventaire_before_game = True

    def finish_ranked_arena():
        nonlocal ranked_stats, ranked_result_info, arena_match, is_ranked_arena, current_state
        if arena_match is None:
            current_state = RANKED_MENU
            return
        ranked_result_info = build_result_from_match(arena_match, ranked_stats)
        ranked_stats = ranked_result_info["stats"]
        if ranked_result_info.get("won"):
            note_secret_game_win()
        if current_account_index is not None:
            save_ranked_to_account(accounts, current_account_index, ranked_stats, save_accounts_data)
            auto_save_account_data(
                current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
            )
        arena_match = None
        is_ranked_arena = False
        current_state = RANKED_RESULT_MENU
        music.play_sfx(
            "victory" if ranked_result_info.get("won") else "defeat",
            game_settings.get("sfx_volume", 0.6),
        )

    def creative_cell_is_empty(maze, ghosts, spawn, x, y):
        if find_creative_ghost_index(ghosts, x, y) is not None:
            return False
        if spawn is not None and spawn[0] == x and spawn[1] == y:
            return False
        return maze[y][x] == CREATIVE_TILE_PATH

    def clear_creative_editor_cell(maze, ghosts, spawn, x, y):
        """Vide une case (sol libre, sans fantôme ni spawn)."""
        maze[y][x] = CREATIVE_TILE_PATH
        remove_creative_ghost_at(ghosts, x, y)
        if spawn is not None and spawn[0] == x and spawn[1] == y:
            spawn = None
        return spawn

    def apply_creative_editor_cell(x, y, tool, maze, ghosts, spawn):
        """Toggle éditeur : enlève s'il y a quelque chose, sinon pose l'outil."""
        if not creative_cell_is_empty(maze, ghosts, spawn, x, y):
            return clear_creative_editor_cell(maze, ghosts, spawn, x, y)

        # Case vide → poser l'outil
        if tool in CREATIVE_GHOST_TOOLS:
            if maze[y][x] == CREATIVE_TILE_WALL:
                return spawn
            place_creative_ghost(ghosts, x, y, CREATIVE_GHOST_TOOLS[tool])
            return spawn
        if tool == CREATIVE_TOOL_SPAWN:
            if maze[y][x] == CREATIVE_TILE_WALL:
                return spawn
            return (x, y)
        maze[y][x] = tool
        if tool == CREATIVE_TILE_EXIT:
            clear_other_creative_exit_portals(maze, (x, y))
        if tool == CREATIVE_TILE_WALL:
            remove_creative_ghost_at(ghosts, x, y)
            if spawn is not None and spawn[0] == x and spawn[1] == y:
                spawn = None
        return spawn

    def paint_creative_editor_cell(x, y):
        """Applique le toggle une seule fois par case jusqu'à en sortir."""
        nonlocal creative_spawn, creative_paint_last_cell, creative_paint_active
        cell = (x, y)
        if creative_paint_last_cell == cell:
            return
        creative_paint_last_cell = cell
        creative_paint_active = True
        creative_spawn = apply_creative_editor_cell(
            x, y, creative_editor_tool, creative_maze, creative_ghosts, creative_spawn
        )

    def apply_ui_scroll(wheel_delta):
        nonlocal start_menu_scroll_offset, vente_scroll_offset, passe_scroll_offset
        nonlocal sprite_scroll_offset, creative_partie_scroll
        nonlocal creative_play_map_scroll, creative_edit_map_scroll, creative_levels_scroll
        nonlocal creative_download_scroll
        nonlocal market_scroll_left, market_scroll_right, rewards_streak_page
        if not wheel_delta:
            return
        scroll_speed = 40
        if current_state == START_MENU:
            start_y = 50
            total_height = start_menu_total_height or (start_y + 210)
            max_scroll = max(0, total_height - WINDOW_HEIGHT + start_y)
            start_menu_scroll_offset = max(0, min(start_menu_scroll_offset + wheel_delta * scroll_speed, max_scroll))
        elif current_state == VENTE:
            num_items = len(build_vente_entries(inventaire_items, capacite_items))
            items_per_column = 12
            item_height = 35
            item_spacing = 3
            start_y = 220
            max_rows = max(min(items_per_column, num_items), max(0, num_items - items_per_column))
            if max_rows > 0:
                last_item_bottom = start_y + (max_rows - 1) * (item_height + item_spacing) + item_height
                max_scroll = max(0, last_item_bottom - WINDOW_HEIGHT)
            else:
                max_scroll = 0
            vente_scroll_offset = max(0, min(vente_scroll_offset + wheel_delta * scroll_speed, max_scroll))
        elif current_state == SKIN_MENU and skin_hub_tab == "vente":
            mx, _my = pygame.mouse.get_pos()
            mid_x = WINDOW_WIDTH // 2
            search_q = (market_search or "").strip().lower()
            if mx < mid_x:
                left_count = len(build_market_left_entries(inventaire_items, owned_skins, owned_accessories, search_q))
                visible_h = max(80, WINDOW_HEIGHT - 280)
                max_scroll = max(0, left_count * 32 - visible_h)
                market_scroll_left = max(0, min(market_scroll_left + wheel_delta * scroll_speed, max_scroll))
            else:
                right_count = 0
                for listing in load_marketplace():
                    if listing.get("item_category") not in ("skin", "accessory"):
                        continue
                    name = listing.get("item_name", listing.get("item_type", "?"))
                    if search_q and search_q not in str(name).lower() and search_q not in str(listing.get("item_type", "")).lower() and search_q not in str(listing.get("seller_name", "")).lower():
                        continue
                    right_count += 1
                visible_h = max(80, WINDOW_HEIGHT - 200)
                max_scroll = max(0, right_count * 54 - visible_h)
                market_scroll_right = max(0, min(market_scroll_right + wheel_delta * scroll_speed, max_scroll))
        elif current_state == PASSE_MENU:
            rewards_start_y = 104 + 36 + 46
            num_rows = (30 + 10 - 1) // 10
            total_height = rewards_start_y + num_rows * 55
            max_scroll = max(0, total_height - (WINDOW_HEIGHT - 60) + rewards_start_y)
            passe_scroll_offset = max(0, min(passe_scroll_offset + wheel_delta * scroll_speed, max_scroll))
        elif current_state == SPRITE_PAGE:
            max_scroll = max(0, sprite_content_height - sprite_content_clip_h)
            sprite_scroll_offset = max(0, min(sprite_scroll_offset + wheel_delta * scroll_speed, max_scroll))
        elif current_state == CREATIVE_PARTIE_PAGE:
            max_scroll = max(0, creative_partie_content_h - creative_partie_clip_h)
            creative_partie_scroll = max(0, min(creative_partie_scroll + wheel_delta * scroll_speed, max_scroll))
        elif current_state == CREATIVE_PLAY_MAP_PAGE:
            ui = creative_play_map_ui_cache or {}
            max_scroll = max(0, ui.get("content_h", 0) - ui.get("clip_h", 300))
            creative_play_map_scroll = max(0, min(creative_play_map_scroll + wheel_delta * scroll_speed, max_scroll))
        elif current_state == CREATIVE_DOWNLOAD_PAGE:
            ui = creative_download_ui_cache or {}
            max_scroll = max(0, ui.get("content_h", 0) - ui.get("clip_h", 300))
            creative_download_scroll = max(0, min(creative_download_scroll + wheel_delta * scroll_speed, max_scroll))
        elif current_state == CREATIVE_EDIT_SELECT_PAGE and not creative_map_manage_mode:
            ui = creative_edit_select_ui_cache or {}
            max_scroll = max(0, ui.get("content_h", 0) - ui.get("clip_h", 300))
            creative_edit_map_scroll = max(0, min(creative_edit_map_scroll + wheel_delta * scroll_speed, max_scroll))
        elif current_state == CREATIVE_EDITOR and creative_levels_panel_open:
            ui = get_creative_editor_ui_rects(
                creative_tools_panel_open,
                creative_levels_panel_open,
                len(creative_floors),
                creative_levels_scroll,
            )
            max_scroll = max(0, ui.get("levels_content_h", 0) - ui.get("levels_clip_h", 300))
            creative_levels_scroll = max(0, min(creative_levels_scroll + wheel_delta * scroll_speed, max_scroll))
        elif current_state == DAILY_REWARD_MENU:
            cur_page = (
                default_streak_page(login_streak, streak_claimed_milestones)
                if rewards_streak_page is None
                else rewards_streak_page
            )
            step = 1 if wheel_delta > 0 else -1
            rewards_streak_page = max(0, cur_page + step)

    running = True
    while running:
        _frame_prev_state = current_state
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                local_concours_searcher.stop()
                running = False
                break
            elif event.type == pygame.MOUSEWHEEL:
                apply_ui_scroll(mouse_wheel_scroll_delta(event))
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button in (4, 5):
                    apply_ui_scroll(mouse_wheel_scroll_delta(event))
                elif event.button == 1:  # Clic gauche
                    mouse_pos = event.pos
                    if (
                        current_state == START_MENU
                        and delete_confirmation_step == 0
                        and not account_tuto_on
                        and start_tuto_button
                        and can_create_account(accounts)
                        and start_tuto_button.collidepoint(mouse_pos)
                    ):
                        account_tuto_on = True
                        account_tuto_focus = None
                        continue
                    if (
                        current_state == START_MENU
                        and delete_confirmation_step == 0
                        and not account_tuto_on
                        and start_mobile_button
                        and start_mobile_button.collidepoint(mouse_pos)
                    ):
                        toggle_mobile_mode(game_settings)
                        virtual_joystick.reset()
                        save_settings(game_settings)
                        play_game_sfx("ui_click")
                        continue
                    if (
                        current_state == START_MENU
                        and account_tuto_on
                        and delete_confirmation_step == 0
                        and account_tuto_focus is not None
                    ):
                        on_new_account = False
                        for entry in start_profile_rects:
                            if (
                                entry[0] == "profile"
                                and entry[2] == account_tuto_focus
                                and start_menu_profile_hit(entry, mouse_pos)
                            ):
                                on_new_account = True
                                break
                        if not on_new_account:
                            continue
                    elif (
                        current_state == START_MENU
                        and account_tuto_on
                        and delete_confirmation_step == 0
                        and start_plus_button is not None
                        and not start_plus_button.collidepoint(mouse_pos)
                    ):
                        continue
                    mouse_button_down = True
                    ui_press_pos = mouse_pos
                    ui_press_state = current_state
                    ui_skip_next_up = False
                    if (
                        should_use_joystick(game_settings)
                        and current_state in (GAME, GHOST_MODE, RANKED_ARENA, LOCAL_CONCOURS_GAME)
                        and (game_retour_button is None or not game_retour_button.collidepoint(mouse_pos))
                        and (game_gadget_button is None or not game_gadget_button.collidepoint(mouse_pos))
                        # Sur Android, le 2e doigt synthétise aussi la souris :
                        # ne pas voler un stick déjà tenu par un doigt.
                        and not virtual_joystick.owned_by_finger()
                        and virtual_joystick.start(mouse_pos, MOUSE_POINTER_ID, from_finger=False)
                    ):
                        joystick_press = True
                        continue
                    if current_state == MENU:
                        silence_radio_since = pygame.time.get_ticks()
                    
                    if current_state == START_MENU and delete_confirmation_step == 0:
                        # Vérifier si on clique sur un compte pour commencer l'appui long
                        account_clicked = False
                        for entry in start_profile_rects:
                            if start_menu_profile_hit(entry, mouse_pos):
                                # Sélectionner le compte
                                account_long_press_index = entry[2]
                                account_long_press_timer = 0
                                account_clicked = True
                                break
                        
                        # Si on a cliqué sur le bouton "+"
                        if (
                            not account_clicked
                            and start_plus_button
                            and can_create_account(accounts)
                            and start_plus_button.collidepoint(mouse_pos)
                        ):
                            # Créer un nouveau compte (ne pas modifier le compte déjà sélectionné)
                            clear_reward_animations(reward_animations, achievement_toasts)
                            creating_new_account = True
                            editing_profile = False
                            current_account_index = None
                            player_name = ""
                            selected_avatar = None
                            selected_font = None
                            pending_font = None
                            pending_avatar = None
                            pending_all_fonts_unlocked = False
                            pending_all_avatars_unlocked = False
                            current_state = CUSTOMIZATION_MENU
                    elif (current_state == START_MENU or current_state == MENU) and delete_confirmation_step > 0:
                        # Gérer les clics sur les boutons de confirmation
                        # Calculer les positions des boutons (même logique que dans draw_delete_confirmation)
                        dialog_width = 500
                        dialog_height = 200
                        dialog_x = (WINDOW_WIDTH - dialog_width) // 2
                        dialog_y = (WINDOW_HEIGHT - dialog_height) // 2
                        button_width = 100
                        button_height = 40
                        button_spacing = 20
                        # OUI toujours à droite, NON toujours à gauche
                        non_button = pygame.Rect(dialog_x + dialog_width // 2 - button_width - button_spacing // 2, dialog_y + 130, button_width, button_height)
                        oui_button = pygame.Rect(dialog_x + dialog_width // 2 + button_spacing // 2, dialog_y + 130, button_width, button_height)
                        
                        if oui_button.collidepoint(mouse_pos):
                            if delete_confirmation_step == 1:
                                # Première confirmation : passer à la deuxième
                                delete_confirmation_step = 2
                            elif delete_confirmation_step == 2:
                                # Deuxième confirmation : supprimer le compte
                                if account_to_delete is not None and account_to_delete < len(accounts):
                                    deleted_idx = account_to_delete
                                    accounts.pop(deleted_idx)
                                    cleanup_account_social_data_after_delete(deleted_idx)
                                    if apply_cosmetic_unlock_reconciliation(accounts):
                                        pass  # déjà modifié in-place
                                    save_accounts_data(accounts)
                                    # Réinitialiser les variables
                                    delete_confirmation_step = 0
                                    account_to_delete = None
                                    account_long_press_index = None
                                    account_long_press_timer = 0
                                    # Si on était dans MENU, retourner au menu de démarrage
                                    if current_state == MENU:
                                        current_account_index = None
                                        clear_reward_animations(reward_animations, achievement_toasts)
                                        current_state = START_MENU
                        elif non_button.collidepoint(mouse_pos):
                            # Annuler la suppression
                            delete_confirmation_step = 0
                            account_to_delete = None
                            account_long_press_index = None
                            account_long_press_timer = 0
                    # Si l'écran a changé pendant l'appui, ignorer le relâchement (évite de cliquer le bouton en dessous)
                    if current_state != ui_press_state:
                        ui_skip_next_up = True
                elif event.button == 1 and current_state == GHOST_PATH_PAGE:
                    retour_hit = pygame.Rect(10, 10, 110, 44).collidepoint(event.pos)
                    clear_hit = pygame.Rect(WINDOW_WIDTH - 130, 10, 120, 44).collidepoint(event.pos)
                    if not retour_hit and not clear_hit:
                        cell = ghost_path_screen_to_cell(event.pos[0], event.pos[1])
                        if cell is not None:
                            start = None
                            if 0 <= sprite_selected_index < len(creative_ghosts):
                                g = creative_ghosts[sprite_selected_index]
                                start = (g['x'], g['y'])
                            ghost_path_draft = append_ghost_path_cell(
                                ghost_path_draft, creative_maze, cell[0], cell[1], start
                            )
                elif event.button == 3 and current_state == GHOST_PATH_PAGE:
                    if len(ghost_path_draft) > 1:
                        ghost_path_draft = ghost_path_draft[:-1]
                elif event.button == 3 and current_state == CREATIVE_EDITOR and not creative_reset_confirm:
                    mouse_pos = event.pos
                    cell = creative_screen_to_cell(
                        mouse_pos[0], mouse_pos[1], creative_tools_panel_open, creative_levels_panel_open
                    )
                    if cell is not None:
                        ghost_idx = find_creative_ghost_index(creative_ghosts, cell[0], cell[1])
                        if ghost_idx is not None:
                            ghost_color = normalize_ghost_color(
                                creative_ghosts[ghost_idx].get('color', BLUE)
                            )
                            if ghost_color == RED:
                                # Rouge : suit toujours le joueur, pas de chemin personnalisé
                                reward_animations.append({
                                    'text': "Rouge : suit le joueur",
                                    'x': WINDOW_WIDTH // 2,
                                    'y': 80,
                                    'color': RED,
                                    'timer': 0,
                                })
                            else:
                                sprite_selected_kind = "ghost"
                                sprite_selected_index = ghost_idx
                                g = creative_ghosts[ghost_idx]
                                start = (g['x'], g['y'])
                                existing = validate_ghost_custom_path(g.get('custom_path'))
                                ghost_path_draft = list(existing) if existing else [start]
                                ghost_path_return_state = CREATIVE_EDITOR
                                current_state = GHOST_PATH_PAGE
                        else:
                            creative_maze[cell[1]][cell[0]] = CREATIVE_TILE_PATH
                            if creative_spawn is not None and creative_spawn[0] == cell[0] and creative_spawn[1] == cell[1]:
                                creative_spawn = None
                elif event.button == 3 and current_state == WORLD_STATS_PAGE:
                    if world_stats_selected_tool == "teleportation":
                        cell = world_stats_screen_to_cell(event.pos[0], event.pos[1])
                        if cell is not None:
                            remove_creative_teleport_at(creative_teleports, cell[0], cell[1])
                elif event.button == 3 and current_state == PLAYER_STATS_PAGE:
                    if player_stats_selected_tool == "teleportation":
                        cell = world_stats_screen_to_cell(event.pos[0], event.pos[1])
                        if cell is not None:
                            remove_creative_teleport_at(creative_player_teleports, cell[0], cell[1])
            elif event.type == pygame.MOUSEMOTION:
                if virtual_joystick.owns(MOUSE_POINTER_ID):
                    virtual_joystick.move(event.pos, MOUSE_POINTER_ID)
                if (
                    current_state == SETTINGS_MENU
                    and mobile_layout_drag
                    and pygame.mouse.get_pressed()[0]
                ):
                    ui = settings_ui_cache or {}
                    photo = ui.get("mobile_photo") or {}
                    inner = photo.get("inner") or photo.get("preview")
                    if inner is not None:
                        game_pos = preview_to_game(inner, event.pos)
                        layout = layout_from_settings(game_settings)
                        game_settings["mobile_layout"] = apply_mobile_layout_drag(
                            layout,
                            mobile_layout_drag["kind"],
                            game_pos,
                            mobile_layout_drag["grab"],
                        )
                if current_state == CREATIVE_EDITOR and pygame.mouse.get_pressed()[0] and not creative_reset_confirm:
                    cell = creative_screen_to_cell(
                        event.pos[0], event.pos[1], creative_tools_panel_open, creative_levels_panel_open
                    )
                    if cell is None:
                        creative_paint_last_cell = None
                    else:
                        paint_creative_editor_cell(cell[0], cell[1])
                elif current_state == GHOST_PATH_PAGE and pygame.mouse.get_pressed()[0]:
                    if not pygame.Rect(10, 10, 110, 44).collidepoint(event.pos):
                        if not pygame.Rect(WINDOW_WIDTH - 130, 10, 120, 44).collidepoint(event.pos):
                            cell = ghost_path_screen_to_cell(event.pos[0], event.pos[1])
                            if cell is not None:
                                start = None
                                if 0 <= sprite_selected_index < len(creative_ghosts):
                                    g = creative_ghosts[sprite_selected_index]
                                    start = (g['x'], g['y'])
                                ghost_path_draft = append_ghost_path_cell(
                                    ghost_path_draft, creative_maze, cell[0], cell[1], start
                                )
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # Relâchement du clic gauche
                    mouse_pos = event.pos
                    mouse_button_down = False
                    painted_during_drag = creative_paint_active
                    creative_paint_last_cell = None
                    creative_paint_active = False
                    if mobile_layout_drag is not None:
                        mobile_layout_drag = None
                        virtual_joystick.apply_layout(game_settings)
                        save_settings(game_settings)
                    if virtual_joystick.owns(MOUSE_POINTER_ID):
                        virtual_joystick.end(MOUSE_POINTER_ID)
                        joystick_press = False
                        ui_press_pos = None
                        continue
                    if virtual_joystick.owned_by_finger():
                        # Relâchement souris synthétique (2e doigt) : ne coupe pas le stick.
                        ui_press_pos = None
                        continue
                    # Après une action au mouse-down (changement d'écran), ignorer ce relâchement
                    if ui_skip_next_up:
                        ui_skip_next_up = False
                        ui_press_pos = None
                        account_long_press_index = None
                        account_long_press_timer = 0
                        continue
                    # Glisser vers un autre bouton sans relâcher : pas de clic
                    if ui_press_pos is not None:
                        dx = mouse_pos[0] - ui_press_pos[0]
                        dy = mouse_pos[1] - ui_press_pos[1]
                        if dx * dx + dy * dy > 40 * 40:
                            ui_press_pos = None
                            account_long_press_index = None
                            account_long_press_timer = 0
                            continue
                    ui_press_pos = None

                    if gameplay_tuto.is_shop_tour() and current_state in (
                        SHOP, SHOP_GADGET, SHOP_POUVOIR, SHOP_OBJET, SHOP_CAPACITE, VENTE, BOUTIQUE,
                    ):
                        dest = gameplay_tuto.consume_shop_navigation(mouse_pos)
                        shop_dest = {
                            "gadget": SHOP_GADGET,
                            "pouvoir": SHOP_POUVOIR,
                            "objet": SHOP_OBJET,
                            "capacite": SHOP_CAPACITE,
                            "vente": VENTE,
                            "boutique": BOUTIQUE,
                            "shop": SHOP,
                            "menu": MENU,
                        }
                        if dest in shop_dest:
                            current_state = shop_dest[dest]
                        continue

                    if gameplay_tuto.is_page_tour() and current_state in (
                        INVENTAIRE, POCHE, DAILY_REWARD_MENU, DAILY_QUESTS_MENU,
                    ):
                        page_res = gameplay_tuto.consume_page_tour(mouse_pos)
                        if page_res == "claim_daily" and can_claim_daily_reward(last_daily_reward_date):
                            daily_kind, _rolls = ensure_reward_rolls(accounts, current_account_index)
                            jeton_poche, crown_poche, gemme_poche, prize_text, prize_color = apply_rolled_reward(
                                daily_kind, jeton_poche, crown_poche, gemme_poche,
                                owned_skins, accounts, current_account_index,
                            )
                            login_streak, streak_claimed_milestones = advance_login_streak_on_daily_claim(
                                last_daily_reward_date, login_streak, streak_claimed_milestones
                            )
                            last_daily_reward_date = get_today_date_str()
                            last_login_date = last_daily_reward_date
                            reroll_daily_reward(accounts, current_account_index)
                            play_game_sfx("reward_chest")
                            push_starr_reward(reward_animations, prize_text, prize_color)
                            if current_account_index is not None:
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items,
                                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                    login_streak, last_login_date, streak_claimed_milestones,
                                    game_character, owned_skins, owned_accessories, equipped_accessories,
                                )
                        if page_res in ("menu", "claim_daily"):
                            current_state = MENU
                        continue

                    if current_state == START_MENU and delete_confirmation_step == 0:
                        # Si on relâche avant le temps d'appui long, c'est un clic normal
                        if account_long_press_index is not None and account_long_press_timer < 60:  # Moins de 1 seconde (60 frames à 60 FPS)
                            # Clic normal : sélectionner le compte (arrêter toute animation précédente, même pour le même compte)
                            clear_reward_animations(reward_animations, achievement_toasts)
                            current_account_index = account_long_press_index
                            account = accounts[account_long_press_index]
                            player_name = account.get('player_name', '')
                            selected_avatar = account.get('selected_avatar')
                            selected_font = account.get('selected_font')
                            touch_account_last_used(accounts, current_account_index)
                            # Charger les données de jeu de ce compte
                            pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items_loaded, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased, last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones = load_game_data_for_account(current_account_index, accounts)
                            inventaire_items = inventaire_items_loaded.copy() if inventaire_items_loaded else {}
                            invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
                            game_character = get_account_game_character(accounts, current_account_index)
                            owned_skins = list(accounts[current_account_index].get('game_data', {}).get('owned_skins', []))
                            if game_character in SHAPE_SKIN_IDS and game_character not in owned_skins:
                                owned_skins.append(game_character)
                                remember_cosmetic(accounts, current_account_index, game_character)
                            owned_accessories = list(accounts[current_account_index].get('game_data', {}).get('owned_accessories', []))
                            _eq = accounts[current_account_index].get('game_data', {}).get('equipped_accessories', {}) or {}
                            equipped_accessories = {
                                "lunette": _eq.get("lunette"),
                                "casquette": _eq.get("casquette"),
                                "pistolet": _eq.get("pistolet"),
                                "saisonnier": _eq.get("saisonnier") or _eq.get("ventilo"),
                            }
                            ranked_stats = get_ranked_from_account(accounts, current_account_index)
                            character_theme = (accounts[current_account_index].get("game_data") or {}).get("character_theme") or THEME_NONE
                            login_streak, streak_claimed_milestones, last_login_date, streak_updated = process_login_streak(
                                last_login_date, login_streak, streak_claimed_milestones, last_daily_reward_date
                            )
                            hector_code_buffer = ""
                            hector_menu_code_ok = False
                            hector_bonus_unlocked = False
                            if login_streak >= SIECL_DAYS_NEEDED:
                                unlock_trophy(TROPHY_SECRET_SIECL, "Un siècle")
                            jeton_poche, crown_poche, gemme_poche, market_gain = collect_market_payments(
                                current_account_index, player_name, jeton_poche, crown_poche, gemme_poche
                            )
                            if streak_updated or any(market_gain):
                                save_game_data_for_account(
                                    current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                    inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                    battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                    battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                    last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                    game_character, owned_skins, owned_accessories, equipped_accessories,
                                )
                            if any(market_gain):
                                dp, dc, dg = market_gain
                                reward_animations.append({
                                    'text': f"Vente reçue ! +{dp}p +{dc}c +{dg}g",
                                    'x': WINDOW_WIDTH // 2,
                                    'y': WINDOW_HEIGHT // 2,
                                    'color': (255, 180, 40),
                                    'timer': 0,
                                })
                            if account_tuto_on:
                                # Fin de la création de compte : continuer le tuto au doigt sur MENU → Niveau 1
                                account_tuto_on = False
                                account_tuto_focus = None
                                current_state = MENU
                                gameplay_tuto.start_after_account(game_settings.get("controls"))
                            else:
                                current_state = MENU
                                account_tuto_on = False
                                account_tuto_focus = None
                        # Réinitialiser le timer
                        account_long_press_index = None
                        account_long_press_timer = 0
                    elif current_state == CREATIVE_MENU:
                        ui = creative_menu_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            current_state = PLAY_MODE_MENU
                        elif ui.get("editeur") and ui["editeur"].collidepoint(mouse_pos):
                            creative_edit_map_names = list_personal_creative_level_names(current_account_index)
                            creative_edit_map_scroll = 0
                            creative_map_manage_mode = None
                            creative_map_manage_name = None
                            current_state = CREATIVE_EDIT_SELECT_PAGE
                        elif ui.get("jouer") and ui["jouer"].collidepoint(mouse_pos):
                            creative_download_status = ""
                            creative_download_scroll = 0
                            creative_download_filter_author = None
                            creative_download_search = ""
                            creative_download_search_focus = False
                            creative_published_maps = list_published_creative_maps()
                            current_state = CREATIVE_DOWNLOAD_PAGE
                    elif current_state == CREATIVE_EDIT_SELECT_PAGE:
                        if creative_map_manage_mode:
                            ui = creative_map_manage_ui_cache or {}
                            if creative_map_manage_mode == "menu":
                                if ui.get("annuler") and ui["annuler"].collidepoint(mouse_pos):
                                    creative_map_manage_mode = None
                                    creative_map_manage_name = None
                                elif ui.get("renommer") and ui["renommer"].collidepoint(mouse_pos):
                                    creative_map_manage_mode = "rename"
                                    creative_map_rename_text = creative_map_manage_name or ""
                                elif ui.get("publier") and ui["publier"].collidepoint(mouse_pos):
                                    author = ""
                                    if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                        author = (accounts[current_account_index].get("player_name") or "").strip()
                                    ok, msg = publish_creative_map_to_catalog(
                                        creative_map_manage_name, current_account_index, author
                                    )
                                    creative_published_maps = list_published_creative_maps()
                                    reward_animations.append({
                                        'text': msg,
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2,
                                        'color': (80, 230, 140) if ok else (255, 120, 120),
                                        'timer': 0,
                                    })
                                    if ok:
                                        creative_map_manage_mode = None
                                        creative_map_manage_name = None
                                elif ui.get("depublier") and ui["depublier"].collidepoint(mouse_pos):
                                    ok, msg = unpublish_creative_map_from_catalog(
                                        creative_map_manage_name, current_account_index
                                    )
                                    creative_published_maps = list_published_creative_maps()
                                    creative_play_map_entries = list_community_creative_level_entries(
                                        current_account_index
                                    )
                                    creative_play_map_names = [e["name"] for e in creative_play_map_entries]
                                    reward_animations.append({
                                        'text': msg,
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2,
                                        'color': (255, 170, 90) if ok else (255, 120, 120),
                                        'timer': 0,
                                    })
                                    if ok:
                                        creative_map_manage_mode = None
                                        creative_map_manage_name = None
                                elif ui.get("supprimer") and ui["supprimer"].collidepoint(mouse_pos):
                                    creative_map_manage_mode = "delete"
                            elif creative_map_manage_mode == "rename":
                                if ui.get("annuler") and ui["annuler"].collidepoint(mouse_pos):
                                    creative_map_manage_mode = None
                                    creative_map_manage_name = None
                                elif ui.get("confirmer") and ui["confirmer"].collidepoint(mouse_pos):
                                    new_name = sanitize_creative_level_name(creative_map_rename_text)
                                    if new_name and rename_named_creative_level(
                                        creative_map_manage_name, new_name, current_account_index
                                    ):
                                        if creative_editing_name == creative_map_manage_name:
                                            creative_editing_name = new_name
                                        creative_edit_map_names = list_personal_creative_level_names(current_account_index)
                                        creative_map_manage_mode = None
                                        creative_map_manage_name = None
                            elif creative_map_manage_mode == "delete":
                                if ui.get("annuler") and ui["annuler"].collidepoint(mouse_pos):
                                    creative_map_manage_mode = None
                                    creative_map_manage_name = None
                                elif ui.get("confirmer") and ui["confirmer"].collidepoint(mouse_pos):
                                    if delete_named_creative_level(creative_map_manage_name, current_account_index):
                                        if creative_editing_name == creative_map_manage_name:
                                            creative_editing_name = None
                                        creative_edit_map_names = list_personal_creative_level_names(current_account_index)
                                    creative_map_manage_mode = None
                                    creative_map_manage_name = None
                        else:
                            ui = creative_edit_select_ui_cache or {}
                            if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                                creative_map_manage_mode = None
                                creative_map_manage_name = None
                                current_state = CREATIVE_MENU
                            elif ui.get("nouvelle") and ui["nouvelle"].collidepoint(mouse_pos):
                                creative_map_manage_mode = None
                                creative_map_manage_name = None
                                open_creative_editor(as_new=True)
                            else:
                                action_clicked = False
                                for rect, name in ui.get("actions") or []:
                                    if rect.collidepoint(mouse_pos):
                                        creative_map_manage_name = name
                                        creative_map_manage_mode = "menu"
                                        action_clicked = True
                                        break
                                if not action_clicked:
                                    for rect, name in ui.get("maps") or []:
                                        if rect.collidepoint(mouse_pos):
                                            open_creative_editor(map_name=name)
                                            break
                    elif current_state == CREATIVE_DOWNLOAD_PAGE:
                        ui = creative_download_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            creative_download_filter_author = None
                            creative_download_search = ""
                            creative_download_search_focus = False
                            current_state = CREATIVE_MENU
                        elif ui.get("search") and ui["search"].collidepoint(mouse_pos):
                            creative_download_search_focus = True
                        else:
                            creative_download_search_focus = False
                            handled = False
                            for rect, author_key in ui.get("creators") or []:
                                if rect.collidepoint(mouse_pos):
                                    creative_download_filter_author = author_key
                                    creative_download_scroll = 0
                                    handled = True
                                    break
                            if not handled:
                                for rect, author_key in ui.get("follows") or []:
                                    if rect.collidepoint(mouse_pos):
                                        ok, _following, msg = toggle_follow_creator(
                                            current_account_index, author_key
                                        )
                                        creative_download_status = msg
                                        if apply_cosmetic_unlock_reconciliation(accounts):
                                            save_accounts_data(accounts)
                                        handled = True
                                        break
                            if not handled:
                                for rect, pub_id in ui.get("dislikes") or []:
                                    if rect.collidepoint(mouse_pos):
                                        ok, _disliked, _count, msg = toggle_dislike_published_map(
                                            pub_id, current_account_index
                                        )
                                        creative_download_status = msg
                                        creative_published_maps = list_published_creative_maps()
                                        if apply_cosmetic_unlock_reconciliation(accounts):
                                            save_accounts_data(accounts)
                                        handled = True
                                        break
                            if not handled:
                                for rect, pub_id in ui.get("likes") or []:
                                    if rect.collidepoint(mouse_pos):
                                        ok, _liked, _count, msg = toggle_like_published_map(
                                            pub_id, current_account_index
                                        )
                                        creative_download_status = msg
                                        creative_published_maps = list_published_creative_maps()
                                        if apply_cosmetic_unlock_reconciliation(accounts):
                                            save_accounts_data(accounts)
                                        handled = True
                                        break
                            if not handled:
                                for rect, pub_id in ui.get("maps") or []:
                                    if rect.collidepoint(mouse_pos):
                                        local_name = None
                                        for saved in list_community_creative_level_entries(current_account_index):
                                            if str(saved.get("published_id") or "") == str(pub_id):
                                                local_name = saved.get("name")
                                                break
                                        if not local_name:
                                            ok, msg, local_name = download_published_creative_map(
                                                pub_id, current_account_index
                                            )
                                            if not ok or not local_name:
                                                creative_download_status = msg or "Impossible de lancer la map"
                                                break
                                        floors = load_named_creative_floors(local_name, current_account_index)
                                        if not floors:
                                            creative_download_status = "Impossible de lancer la map"
                                            break
                                        missing_collectible = False
                                        for floor in floors:
                                            parsed = parse_creative_level_payload(floor)
                                            if not parsed or not creative_maze_has_collectible(parsed[0]):
                                                missing_collectible = True
                                                break
                                        if missing_collectible:
                                            notify_creative_collectible_required(
                                                CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG
                                            )
                                            break
                                        save_creative_level(
                                            creative_maze, creative_ghosts, current_account_index, creative_spawn,
                                            creative_teleports, creative_gravity, creative_player_teleports,
                                            creative_player_gravity, creative_player_immortality,
                                        )
                                        creative_partie_queue = []
                                        creative_partie_index = 0
                                        start_creative_gameplay(
                                            local_name,
                                            floors=floors,
                                            start_floor=0,
                                            return_state=CREATIVE_DOWNLOAD_PAGE,
                                        )
                                        break
                    elif current_state == CREATIVE_PLAY_MAP_PAGE:
                        ui = creative_play_map_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            current_state = CREATIVE_MENU
                        else:
                            handled = False
                            for rect, pub_id in ui.get("likes") or []:
                                if rect.collidepoint(mouse_pos):
                                    ok, _liked, _count, msg = toggle_like_published_map(
                                        pub_id, current_account_index
                                    )
                                    reward_animations.append({
                                        'text': msg,
                                        'x': WINDOW_WIDTH // 2,
                                        'y': 90,
                                        'color': (255, 120, 160) if ok else (255, 80, 80),
                                        'timer': 0,
                                    })
                                    if apply_cosmetic_unlock_reconciliation(accounts):
                                        save_accounts_data(accounts)
                                    handled = True
                                    break
                            if not handled:
                                for rect, author_key in ui.get("follows") or []:
                                    if rect.collidepoint(mouse_pos):
                                        ok, _following, msg = toggle_follow_creator(
                                            current_account_index, author_key
                                        )
                                        reward_animations.append({
                                            'text': msg,
                                            'x': WINDOW_WIDTH // 2,
                                            'y': 90,
                                            'color': (255, 180, 80) if ok else (255, 80, 80),
                                            'timer': 0,
                                        })
                                        if apply_cosmetic_unlock_reconciliation(accounts):
                                            save_accounts_data(accounts)
                                        handled = True
                                        break
                            if not handled:
                                for rect, name in ui.get("delete") or []:
                                    if rect.collidepoint(mouse_pos):
                                        if delete_named_creative_level(name, current_account_index):
                                            creative_play_map_entries = list_community_creative_level_entries(
                                                current_account_index
                                            )
                                            creative_play_map_names = [
                                                e["name"] for e in creative_play_map_entries
                                            ]
                                            reward_animations.append({
                                                'text': f"Map « {name} » retirée",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': 90,
                                                'color': (255, 140, 120),
                                                'timer': 0,
                                            })
                                        handled = True
                                        break
                            if not handled:
                                for rect, name in ui.get("maps") or []:
                                    if rect.collidepoint(mouse_pos):
                                        floors = load_named_creative_floors(name, current_account_index)
                                        if floors:
                                            missing_collectible = False
                                            for floor in floors:
                                                parsed = parse_creative_level_payload(floor)
                                                if not parsed or not creative_maze_has_collectible(parsed[0]):
                                                    missing_collectible = True
                                                    break
                                            if missing_collectible:
                                                notify_creative_collectible_required(
                                                    CREATIVE_ALL_FLOORS_COLLECTIBLE_MSG
                                                )
                                                break
                                            save_creative_level(
                                                creative_maze, creative_ghosts, current_account_index, creative_spawn,
                                                creative_teleports, creative_gravity, creative_player_teleports,
                                                creative_player_gravity, creative_player_immortality,
                                            )
                                            creative_partie_queue = []
                                            creative_partie_index = 0
                                            start_creative_gameplay(
                                                name,
                                                floors=floors,
                                                start_floor=0,
                                                return_state=CREATIVE_PLAY_MAP_PAGE,
                                            )
                                        break
                    elif current_state == CREATIVE_EDITOR:
                        if creative_reset_confirm:
                            ui = creative_reset_ui_cache or {}
                            if ui.get("non") and ui["non"].collidepoint(mouse_pos):
                                creative_reset_confirm = False
                            elif ui.get("oui") and ui["oui"].collidepoint(mouse_pos):
                                creative_maze = get_default_creative_maze()
                                creative_ghosts = []
                                creative_spawn = None
                                creative_teleports = []
                                creative_gravity = get_default_creative_gravity()
                                creative_player_teleports = []
                                creative_player_gravity = get_default_creative_gravity()
                                creative_player_immortality = 0
                                gravity_force_text = "0"
                                gravity_interval_text = "10"
                                player_gravity_force_text = "0"
                                player_gravity_interval_text = "10"
                                player_immortality_text = "0"
                                snapshot_current_creative_floor()
                                note_creative_erased()
                                creative_reset_confirm = False
                        else:
                            ui = get_creative_editor_ui_rects(
                                creative_tools_panel_open,
                                creative_levels_panel_open,
                                len(creative_floors),
                                creative_levels_scroll,
                            )
                            if ui["levels_toggle"].collidepoint(mouse_pos):
                                creative_levels_panel_open = not creative_levels_panel_open
                            elif ui["toggle"].collidepoint(mouse_pos):
                                creative_tools_panel_open = not creative_tools_panel_open
                            elif ui["retour"].collidepoint(mouse_pos):
                                leave_creative_editor()
                            elif ui.get("create_floor") and ui["create_floor"].collidepoint(mouse_pos):
                                create_rect = ui["create_floor"]
                                list_top = ui.get("levels_list_top", 48)
                                clip_h = ui.get("levels_clip_h", 0)
                                if create_rect.bottom >= list_top and create_rect.top <= list_top + clip_h:
                                    create_creative_floor()
                            elif ui.get("reset") and ui["reset"].collidepoint(mouse_pos):
                                creative_reset_confirm = True
                            elif ui.get("save") and ui["save"].collidepoint(mouse_pos):
                                if require_creative_collectible():
                                    creative_save_name_text = creative_editing_name or ""
                                    creative_save_name_active = True
                                    current_state = CREATIVE_SAVE_NAME
                            elif ui.get("test") and ui["test"].collidepoint(mouse_pos):
                                if require_all_creative_floors_collectible():
                                    snapshot_current_creative_floor()
                                    save_creative_level(creative_maze, creative_ghosts, current_account_index, creative_spawn, creative_teleports, creative_gravity, creative_player_teleports, creative_player_gravity, creative_player_immortality)
                                    creative_partie_queue = []
                                    creative_partie_index = 0
                                    start_creative_gameplay(
                                        floors=[dict(f) for f in creative_floors],
                                        start_floor=0,
                                        return_state=CREATIVE_EDITOR,
                                    )
                            else:
                                floor_clicked = False
                                list_top = ui.get("levels_list_top", 48)
                                clip_h = ui.get("levels_clip_h", 0)
                                for rect, floor_index, _etage in ui.get("floors") or []:
                                    if rect.bottom < list_top or rect.top > list_top + clip_h:
                                        continue
                                    if rect.collidepoint(mouse_pos):
                                        switch_creative_floor(floor_index)
                                        floor_clicked = True
                                        break
                                if not floor_clicked:
                                    tool_clicked = False
                                    for tile_id, tool_btn in (ui.get("tools") or {}).items():
                                        if tool_btn.collidepoint(mouse_pos):
                                            creative_editor_tool = tile_id
                                            tool_clicked = True
                                            break
                                    if not tool_clicked and not painted_during_drag:
                                        cell = creative_screen_to_cell(
                                            mouse_pos[0], mouse_pos[1],
                                            creative_tools_panel_open, creative_levels_panel_open,
                                        )
                                        if cell is not None:
                                            paint_creative_editor_cell(cell[0], cell[1])
                    elif current_state == CREATIVE_SAVE_NAME:
                        if pygame.Rect(10, 10, 110, 44).collidepoint(mouse_pos):
                            current_state = CREATIVE_EDITOR
                        elif creative_save_confirm_button and creative_save_confirm_button.collidepoint(mouse_pos):
                            confirm_creative_named_save()
                        else:
                            creative_save_name_active = True
                    elif current_state == CREATIVE_PARTIE_PAGE:
                        if pygame.Rect(10, 10, 110, 44).collidepoint(mouse_pos):
                            current_state = creative_partie_return_state or CREATIVE_EDITOR
                        elif creative_partie_play_button and creative_partie_play_button.collidepoint(mouse_pos):
                            if creative_partie_playlist:
                                start_creative_partie(creative_partie_playlist)
                        else:
                            clicked_playlist = False
                            for rect, idx in creative_partie_playlist_buttons:
                                if rect.collidepoint(mouse_pos):
                                    if 0 <= idx < len(creative_partie_playlist):
                                        creative_partie_playlist.pop(idx)
                                    clicked_playlist = True
                                    break
                            if not clicked_playlist:
                                for rect, name in creative_partie_available_buttons:
                                    if rect.collidepoint(mouse_pos):
                                        creative_partie_playlist.append(name)
                                        break
                    elif current_state == SPRITE_PAGE:
                        panel_w, panel_h = WINDOW_WIDTH - 80, WINDOW_HEIGHT - 120
                        panel = pygame.Rect((WINDOW_WIDTH - panel_w) // 2, (WINDOW_HEIGHT - panel_h) // 2, panel_w, panel_h)
                        sprite_retour = pygame.Rect(panel.x + 16, panel.y + 16, 110, 44)
                        if sprite_retour.collidepoint(mouse_pos):
                            sprite_scroll_offset = 0
                            current_state = CREATIVE_EDITOR
                        elif sprite_world_stats_button and sprite_world_stats_button.collidepoint(mouse_pos):
                            current_state = WORLD_STATS_PAGE
                        elif sprite_pacman_button and sprite_pacman_button.collidepoint(mouse_pos):
                            sprite_selected_kind = "pacman"
                            sprite_selected_index = 0
                            player_stats_selected_tool = None
                            player_gravity_input_focus = None
                            player_immortality_focus = False
                            current_state = PLAYER_STATS_PAGE
                        else:
                            for ghost_btn, gi in sprite_ghost_buttons:
                                if ghost_btn.collidepoint(mouse_pos):
                                    sprite_selected_kind = "ghost"
                                    sprite_selected_index = gi
                                    current_state = SPRITE_DETAIL_PAGE
                                    break
                    elif current_state == WORLD_STATS_PAGE:
                        world_stats_retour = pygame.Rect(10, 10, 110, 44)
                        if world_stats_retour.collidepoint(mouse_pos):
                            sync_gravity_from_text()
                            save_creative_level(creative_maze, creative_ghosts, current_account_index, creative_spawn, creative_teleports, creative_gravity, creative_player_teleports, creative_player_gravity, creative_player_immortality)
                            gravity_input_focus = None
                            current_state = SPRITE_PAGE
                        elif world_stats_teleport_button and world_stats_teleport_button.collidepoint(mouse_pos):
                            sync_gravity_from_text()
                            gravity_input_focus = None
                            world_stats_selected_tool = "teleportation"
                        elif world_stats_gravity_button and world_stats_gravity_button.collidepoint(mouse_pos):
                            world_stats_selected_tool = "gravite"
                            gravity_force_text = str(creative_gravity.get('force', 0))
                            gravity_interval_text = str(creative_gravity.get('interval', 10))
                            gravity_input_focus = None
                        elif world_stats_selected_tool == "gravite":
                            if world_stats_force_input and world_stats_force_input.collidepoint(mouse_pos):
                                gravity_input_focus = "force"
                            elif world_stats_interval_input and world_stats_interval_input.collidepoint(mouse_pos):
                                gravity_input_focus = "interval"
                            elif world_stats_axis_h_button and world_stats_axis_h_button.collidepoint(mouse_pos):
                                sync_gravity_from_text()
                                creative_gravity['axis'] = 'horizontal'
                                creative_gravity = validate_creative_gravity(creative_gravity)
                                gravity_input_focus = None
                            elif world_stats_axis_v_button and world_stats_axis_v_button.collidepoint(mouse_pos):
                                sync_gravity_from_text()
                                creative_gravity['axis'] = 'vertical'
                                creative_gravity = validate_creative_gravity(creative_gravity)
                                gravity_input_focus = None
                            else:
                                sync_gravity_from_text()
                                gravity_input_focus = None
                        elif world_stats_selected_tool == "teleportation":
                            cell = world_stats_screen_to_cell(mouse_pos[0], mouse_pos[1])
                            if cell is not None:
                                place_creative_teleport_point(creative_teleports, cell[0], cell[1], creative_maze)
                    elif current_state == PLAYER_STATS_PAGE:
                        player_stats_retour = pygame.Rect(10, 10, 110, 44)
                        if player_stats_retour.collidepoint(mouse_pos):
                            sync_player_gravity_from_text()
                            sync_player_immortality_from_text()
                            save_creative_level(creative_maze, creative_ghosts, current_account_index, creative_spawn, creative_teleports, creative_gravity, creative_player_teleports, creative_player_gravity, creative_player_immortality)
                            player_gravity_input_focus = None
                            player_immortality_focus = False
                            current_state = SPRITE_PAGE
                        elif player_stats_teleport_button and player_stats_teleport_button.collidepoint(mouse_pos):
                            sync_player_gravity_from_text()
                            sync_player_immortality_from_text()
                            player_gravity_input_focus = None
                            player_immortality_focus = False
                            player_stats_selected_tool = "teleportation"
                        elif player_stats_gravity_button and player_stats_gravity_button.collidepoint(mouse_pos):
                            sync_player_immortality_from_text()
                            player_stats_selected_tool = "gravite"
                            player_gravity_force_text = str(creative_player_gravity.get('force', 0))
                            player_gravity_interval_text = str(creative_player_gravity.get('interval', 10))
                            player_gravity_input_focus = None
                            player_immortality_focus = False
                        elif player_stats_immortality_button and player_stats_immortality_button.collidepoint(mouse_pos):
                            sync_player_gravity_from_text()
                            player_stats_selected_tool = "immortalite"
                            player_immortality_text = player_immortality_display(creative_player_immortality)
                            player_gravity_input_focus = None
                            player_immortality_focus = True
                        elif player_stats_selected_tool == "immortalite":
                            if player_stats_immortality_input and player_stats_immortality_input.collidepoint(mouse_pos):
                                player_immortality_focus = True
                            else:
                                sync_player_immortality_from_text()
                                player_immortality_focus = False
                        elif player_stats_selected_tool == "gravite":
                            if player_stats_force_input and player_stats_force_input.collidepoint(mouse_pos):
                                player_gravity_input_focus = "force"
                            elif player_stats_interval_input and player_stats_interval_input.collidepoint(mouse_pos):
                                player_gravity_input_focus = "interval"
                            elif player_stats_axis_h_button and player_stats_axis_h_button.collidepoint(mouse_pos):
                                sync_player_gravity_from_text()
                                creative_player_gravity['axis'] = 'horizontal'
                                creative_player_gravity = validate_creative_gravity(creative_player_gravity)
                                player_gravity_input_focus = None
                            elif player_stats_axis_v_button and player_stats_axis_v_button.collidepoint(mouse_pos):
                                sync_player_gravity_from_text()
                                creative_player_gravity['axis'] = 'vertical'
                                creative_player_gravity = validate_creative_gravity(creative_player_gravity)
                                player_gravity_input_focus = None
                            else:
                                sync_player_gravity_from_text()
                                player_gravity_input_focus = None
                        elif player_stats_selected_tool == "teleportation":
                            cell = world_stats_screen_to_cell(mouse_pos[0], mouse_pos[1])
                            if cell is not None:
                                place_creative_teleport_point(creative_player_teleports, cell[0], cell[1], creative_maze)
                    elif current_state == SPRITE_DETAIL_PAGE:
                        detail_retour = pygame.Rect(10, 10, 110, 44)
                        if detail_retour.collidepoint(mouse_pos):
                            current_state = SPRITE_PAGE
                        elif sprite_detail_base_button and sprite_detail_base_button.collidepoint(mouse_pos):
                            if 0 <= sprite_selected_index < len(creative_ghosts):
                                sprite_movement_color = normalize_ghost_color(
                                    creative_ghosts[sprite_selected_index].get('color', BLUE)
                                )
                            current_state = GHOST_MOVEMENT_PAGE
                        elif sprite_detail_perso_button and sprite_detail_perso_button.collidepoint(mouse_pos):
                            if 0 <= sprite_selected_index < len(creative_ghosts):
                                g = creative_ghosts[sprite_selected_index]
                                if normalize_ghost_color(g.get('color', BLUE)) == RED:
                                    reward_animations.append({
                                        'text': "Rouge : suit le joueur",
                                        'x': WINDOW_WIDTH // 2,
                                        'y': 80,
                                        'color': RED,
                                        'timer': 0,
                                    })
                                else:
                                    start = (g['x'], g['y'])
                                    existing = validate_ghost_custom_path(g.get('custom_path'))
                                    ghost_path_draft = list(existing) if existing else [start]
                                    ghost_path_return_state = SPRITE_DETAIL_PAGE
                                    current_state = GHOST_PATH_PAGE
                    elif current_state == GHOST_MOVEMENT_PAGE:
                        if pygame.Rect(10, 10, 110, 44).collidepoint(mouse_pos):
                            current_state = SPRITE_DETAIL_PAGE if sprite_selected_kind == "ghost" else SPRITE_PAGE
                        else:
                            for mode_id, rect in ghost_movement_mode_buttons.items():
                                if rect.collidepoint(mouse_pos):
                                    set_creative_ghost_mode(creative_ghosts, sprite_selected_index, mode_id)
                                    snapshot_current_creative_floor()
                                    save_creative_level(
                                        creative_maze, creative_ghosts, current_account_index, creative_spawn,
                                        creative_teleports, creative_gravity, creative_player_teleports,
                                        creative_player_gravity, creative_player_immortality,
                                    )
                                    break
                    elif current_state == GHOST_PATH_PAGE:
                        if pygame.Rect(10, 10, 110, 44).collidepoint(mouse_pos):
                            set_creative_ghost_custom_path(
                                creative_ghosts, sprite_selected_index, ghost_path_draft
                            )
                            snapshot_current_creative_floor()
                            save_creative_level(
                                creative_maze, creative_ghosts, current_account_index, creative_spawn,
                                creative_teleports, creative_gravity, creative_player_teleports,
                                creative_player_gravity, creative_player_immortality,
                            )
                            current_state = ghost_path_return_state if ghost_path_return_state else SPRITE_DETAIL_PAGE
                        elif ghost_path_clear_button and ghost_path_clear_button.collidepoint(mouse_pos):
                            if 0 <= sprite_selected_index < len(creative_ghosts):
                                g = creative_ghosts[sprite_selected_index]
                                ghost_path_draft = [(g['x'], g['y'])]
                            else:
                                ghost_path_draft = []
                    elif current_state == SKILL_TREE_MENU:
                        # Utiliser les boutons retournés par draw_skill_tree_menu
                        if skill_tree_retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                        elif skill_tree_survie_button.collidepoint(mouse_pos):
                            current_state = SURVIE_SKILL_TREE_MENU
                        elif skill_tree_equipement_button.collidepoint(mouse_pos):
                            current_state = EQUIPEMENT_SKILL_TREE_MENU
                        elif skill_tree_secrets_button.collidepoint(mouse_pos):
                            current_state = SECRET_SKILL_TREE_MENU
                    elif current_state == SURVIE_SKILL_TREE_MENU:
                        if survie_skill_tree_retour_button.collidepoint(mouse_pos):
                            current_state = SKILL_TREE_MENU
                    elif current_state == SECRET_SKILL_TREE_MENU:
                        if secret_skill_tree_retour_button.collidepoint(mouse_pos):
                            current_state = SKILL_TREE_MENU
                    elif current_state == EQUIPEMENT_SKILL_TREE_MENU:
                        if equipement_skill_tree_retour_button.collidepoint(mouse_pos):
                            current_state = SKILL_TREE_MENU
                        elif current_account_index is not None and 0 <= current_account_index < len(accounts):
                            trophies = accounts[current_account_index].get("trophies") or []
                            parent_ok = TROPHY_EQUIP_COMPLET in trophies
                            already = TROPHY_EQUIP_UTILISE in trophies
                            claim_rect = (equipement_trophy_rects or {}).get(TROPHY_EQUIP_UTILISE)
                            if parent_ok and not already and claim_rect and claim_rect.collidepoint(mouse_pos):
                                capacite_items = grant_max_capacities(capacite_items)
                                bon_marche_ameliore = True
                                unlock_trophy(TROPHY_EQUIP_UTILISE, "pros des pigeons")
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                    inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                    battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                    battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                    last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                )
                                reward_animations.append({
                                    "text": "Toutes les capacités au max !",
                                    "x": WINDOW_WIDTH // 2,
                                    "y": WINDOW_HEIGHT // 2,
                                    "color": (255, 210, 40),
                                    "timer": 0,
                                })
                    elif current_state == CUSTOMIZATION_MENU:
                        # Calculer les positions des boutons (même logique que dans draw_customization_menu)
                        button_width = 200
                        button_height = 60
                        button_spacing = 80
                        start_y = WINDOW_HEIGHT//2 - button_height
                        font_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
                        avatar_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
                        nom_button_rect = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
                        retour_button = pygame.Rect(10, 10, 100, 40)
                        
                        # Bouton "Créer le compte" - apparaît seulement si tout est choisi
                        creer_compte_button = None
                        if player_name and selected_avatar and selected_font:
                            creer_compte_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
                        
                        # Calculer le rectangle du cercle avatar si l'aperçu est affiché
                        avatar_circle_rect = None
                        if player_name and (editing_profile or (selected_avatar and selected_font)):
                            profile_y = 200
                            profile_x = 50
                            circle_radius = 50
                            circle_x = profile_x + circle_radius
                            circle_y = profile_y + circle_radius
                            avatar_circle_rect = pygame.Rect(circle_x - circle_radius, circle_y - circle_radius, circle_radius * 2, circle_radius * 2)
                        
                        if account_tuto_on and creating_new_account and not selected_font:
                            if not font_button_rect.collidepoint(mouse_pos):
                                continue
                        elif account_tuto_on and creating_new_account and not selected_avatar:
                            if not avatar_button_rect.collidepoint(mouse_pos):
                                continue
                        elif account_tuto_on and creating_new_account and not player_name:
                            if not nom_button_rect.collidepoint(mouse_pos):
                                continue
                        elif (
                            account_tuto_on
                            and creating_new_account
                            and player_name
                            and selected_avatar
                            and selected_font
                        ):
                            if not (creer_compte_button and creer_compte_button.collidepoint(mouse_pos)):
                                continue
                        if retour_button.collidepoint(mouse_pos):
                            clear_reward_animations(reward_animations, achievement_toasts)
                            if editing_profile:
                                editing_profile = False
                                current_state = START_MENU
                            else:
                                current_state = START_MENU
                        elif avatar_circle_rect and avatar_circle_rect.collidepoint(mouse_pos):
                            # Ouvrir le menu avatar en cliquant sur le cercle
                            current_state = AVATAR_MENU
                        elif creer_compte_button and creer_compte_button.collidepoint(mouse_pos):
                            if editing_profile and current_account_index is not None and current_account_index < len(accounts):
                                accounts[current_account_index]['player_name'] = player_name
                                accounts[current_account_index]['selected_avatar'] = selected_avatar
                                accounts[current_account_index]['selected_font'] = selected_font
                                _profile_badge_cache.clear()
                                save_accounts_data(accounts)
                                editing_profile = False
                                clear_reward_animations(reward_animations, achievement_toasts)
                                current_state = START_MENU
                            elif not can_create_account(accounts):
                                # Limite de comptes par PC atteinte
                                creating_new_account = False
                                player_name = ""
                                selected_avatar = None
                                selected_font = None
                                pending_font = None
                                pending_avatar = None
                                pending_all_fonts_unlocked = False
                                pending_all_avatars_unlocked = False
                                clear_reward_animations(reward_animations, achievement_toasts)
                                current_state = START_MENU
                            else:
                                # Créer le compte et l'ajouter à la liste
                                new_account = {
                                    'player_name': player_name,
                                    'selected_avatar': selected_avatar,
                                    'selected_font': selected_font,
                                    'trophies': [],
                                    'owned_fonts': [],
                                    'owned_avatars': [],
                                    'all_fonts_unlocked': bool(pending_all_fonts_unlocked),
                                    'all_avatars_unlocked': bool(pending_all_avatars_unlocked),
                                    'game_data': {
                                        'pouvoir_items': [],
                                        'gadget_items': [],
                                        'objet_items': [],
                                        'capacite_items': [],
                                        'inventaire_items': {},
                                        'jeton_poche': 0,
                                        'crown_poche': 0,
                                        'bon_marche_ameliore': False,
                                        'last_daily_reward_date': '',
                                        'login_streak': 0,
                                        'last_login_date': '',
                                        'streak_claimed_milestones': [],
                                        'game_character': DEFAULT_GAME_CHARACTER,
                                        'owned_skins': [],
                                        'owned_accessories': [],
                                        'equipped_accessories': {"lunette": None, "casquette": None, "pistolet": None, "saisonnier": None},
                                    }
                                }
                                accounts.append(new_account)
                                current_account_index = len(accounts) - 1
                                sync_owned_fonts_for_account(new_account, current_account_index)
                                sync_owned_avatars_for_account(new_account, current_account_index)
                                pending_all_fonts_unlocked = False
                                pending_all_avatars_unlocked = False
                                touch_account_last_used(accounts, current_account_index)
                                # Charger les données de jeu du nouveau compte
                                pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items_loaded, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased, last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones = load_game_data_for_account(current_account_index, accounts)
                                inventaire_items = inventaire_items_loaded.copy() if inventaire_items_loaded else {}
                                invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
                                game_character = DEFAULT_GAME_CHARACTER
                                character_theme = THEME_NONE
                                owned_skins = []
                                owned_accessories = []
                                equipped_accessories = {"lunette": None, "casquette": None, "pistolet": None, "saisonnier": None}
                                hector_code_buffer = ""
                                hector_menu_code_ok = False
                                hector_bonus_unlocked = False
                                # Sauvegarder les comptes
                                save_accounts_data(accounts)
                                # Réinitialiser pour un nouveau compte si nécessaire
                                creating_new_account = False
                                if account_tuto_on:
                                    account_tuto_focus = current_account_index
                                start_menu_scroll_offset = 0
                                player_name = ""
                                selected_avatar = None
                                selected_font = None
                                pending_font = None
                                pending_avatar = None
                                clear_reward_animations(reward_animations, achievement_toasts)
                                current_state = START_MENU
                        elif font_button_rect.collidepoint(mouse_pos):
                            current_state = FONT_MENU
                        elif avatar_button_rect.collidepoint(mouse_pos):
                            current_state = AVATAR_MENU
                        elif nom_button_rect.collidepoint(mouse_pos):
                            current_state = NAME_MENU
                            name_input_active = True
                    elif current_state == NAME_MENU:
                        name_retour_button = pygame.Rect(10, 10, 100, 40)
                        name_input_rect = get_name_input_rect()
                        
                        if account_tuto_on and creating_new_account and not player_name:
                            if not name_input_rect.collidepoint(mouse_pos):
                                continue
                        if name_retour_button.collidepoint(mouse_pos):
                            if editing_profile and current_account_index is not None and current_account_index < len(accounts):
                                accounts[current_account_index]['player_name'] = player_name
                                save_accounts_data(accounts)
                            current_state = CUSTOMIZATION_MENU
                            name_input_active = False
                        elif name_input_rect.collidepoint(mouse_pos):
                            name_input_active = True
                        else:
                            name_input_active = False
                    elif current_state == FONT_MENU:
                        font_retour_button = pygame.Rect(10, 10, 100, 40)
                        font_files = get_available_font_images()
                        font_rects = build_font_option_rects(font_files)
                        owned_fonts = []
                        all_fonts_unlocked = bool(pending_all_fonts_unlocked) if creating_new_account else False
                        if not creating_new_account and current_account_index is not None and 0 <= current_account_index < len(accounts):
                            owned_fonts = accounts[current_account_index].get('owned_fonts') or []
                            all_fonts_unlocked = bool(accounts[current_account_index].get('all_fonts_unlocked'))

                        if font_unlock_all_button is not None and font_unlock_all_button.collidepoint(mouse_pos):
                            if creating_new_account:
                                pending_all_fonts_unlocked = True
                            elif current_account_index is not None and 0 <= current_account_index < len(accounts):
                                accounts[current_account_index]['all_fonts_unlocked'] = True
                                sync_owned_fonts_for_account(accounts[current_account_index], current_account_index)
                                save_accounts_data(accounts)
                            continue

                        if account_tuto_on and creating_new_account and not selected_font and not pending_font:
                            if not any(rect.collidepoint(mouse_pos) for rect, _font_file in font_rects):
                                continue

                        if font_retour_button.collidepoint(mouse_pos):
                            current_state = CUSTOMIZATION_MENU
                            pending_font = None  # Réinitialiser la sélection temporaire
                        elif font_valider_button is not None and font_valider_button.collidepoint(mouse_pos):
                            # Valider la sélection temporaire
                            if pending_font is not None and is_font_unlocked(pending_font, owned_fonts, current_account_index, all_unlocked=all_fonts_unlocked):
                                selected_font = pending_font
                                # Uniquement en édition de profil — pas pendant la création d'un nouveau compte
                                if (
                                    editing_profile
                                    and current_account_index is not None
                                    and current_account_index < len(accounts)
                                ):
                                    accounts[current_account_index]['selected_font'] = selected_font
                                    _profile_badge_cache.clear()
                                    save_accounts_data(accounts)
                            current_state = CUSTOMIZATION_MENU
                            pending_font = None
                        else:
                            for rect, font_file in font_rects:
                                if rect.collidepoint(mouse_pos):
                                    if is_font_unlocked(font_file, owned_fonts, current_account_index, all_unlocked=all_fonts_unlocked):
                                        pending_font = font_file
                                    break
                    elif current_state == AVATAR_MENU:
                        avatar_retour_button = pygame.Rect(10, 10, 100, 40)
                        avatar_rects = get_avatar_menu_rects()
                        owned_avatars = []
                        all_avatars_unlocked = bool(pending_all_avatars_unlocked) if creating_new_account else False
                        if not creating_new_account and current_account_index is not None and 0 <= current_account_index < len(accounts):
                            owned_avatars = accounts[current_account_index].get('owned_avatars') or []
                            all_avatars_unlocked = bool(accounts[current_account_index].get('all_avatars_unlocked'))

                        if avatar_unlock_all_button is not None and avatar_unlock_all_button.collidepoint(mouse_pos):
                            if creating_new_account:
                                pending_all_avatars_unlocked = True
                            elif current_account_index is not None and 0 <= current_account_index < len(accounts):
                                accounts[current_account_index]['all_avatars_unlocked'] = True
                                sync_owned_avatars_for_account(accounts[current_account_index], current_account_index)
                                save_accounts_data(accounts)
                            continue

                        if account_tuto_on and creating_new_account and not selected_avatar and not pending_avatar:
                            if not any(rect.collidepoint(mouse_pos) for rect in avatar_rects.values()):
                                continue

                        if avatar_retour_button.collidepoint(mouse_pos):
                            current_state = CUSTOMIZATION_MENU
                            pending_avatar = None  # Réinitialiser la sélection temporaire
                        elif avatar_valider_button is not None and avatar_valider_button.collidepoint(mouse_pos):
                            # Valider la sélection temporaire
                            if pending_avatar is not None and is_avatar_unlocked(pending_avatar, owned_avatars, current_account_index, all_unlocked=all_avatars_unlocked):
                                selected_avatar = pending_avatar
                                # Uniquement en édition de profil — pas pendant la création d'un nouveau compte
                                if (
                                    editing_profile
                                    and current_account_index is not None
                                    and current_account_index < len(accounts)
                                ):
                                    accounts[current_account_index]['selected_avatar'] = selected_avatar
                                    _profile_badge_cache.clear()
                                    save_accounts_data(accounts)
                            current_state = CUSTOMIZATION_MENU
                            pending_avatar = None
                        else:
                            for avatar_id, rect in avatar_rects.items():
                                if rect.collidepoint(mouse_pos):
                                    if is_avatar_unlocked(avatar_id, owned_avatars, current_account_index, all_unlocked=all_avatars_unlocked):
                                        pending_avatar = avatar_id
                                    break
                    elif current_state == MENU:
                        # Si on est en mode confirmation, ignorer tous les autres clics
                        if delete_confirmation_step == 0:
                            # Calculer les positions des boutons (même logique que dans draw_menu)
                            jour_button = pygame.Rect(10, 10, 170, 40)
                            more_button = pygame.Rect(WINDOW_WIDTH - 46, 8, 36, 40)
                            button_width = 260
                            button_height = 72
                            button_gap = 14
                            button_spacing = button_height + button_gap
                            menu_button_count = 4
                            total_height = button_height + (menu_button_count - 1) * button_spacing
                            start_y = (WINDOW_HEIGHT - total_height) // 2
                            jeu_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y, button_width, button_height)
                            magasin_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing, button_width, button_height)
                            inventaire_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 2, button_width, button_height)
                            poche_button = pygame.Rect(WINDOW_WIDTH//2 - button_width//2, start_y + button_spacing * 3, button_width, button_height)
                            passe_combat_button = pygame.Rect(10, WINDOW_HEIGHT - 10 - 40, 140, 40)
                            
                            if gameplay_tuto.active and gameplay_tuto.phase == "menu_jeu":
                                if gameplay_tuto.handle_skip_click(mouse_pos):
                                    continue
                                if jeu_button.collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    gameplay_tuto.on_menu_jeu_clicked()
                                    current_state = PLAY_MODE_MENU
                                continue
                            if gameplay_tuto.is_menu_tour():
                                tour_res = gameplay_tuto.handle_menu_tour_advance(
                                    mouse_pos=mouse_pos, jeu_button=jeu_button
                                )
                                if tour_res == "open_shop":
                                    overflow_menu_open = False
                                    current_state = SHOP
                                elif tour_res == "open_inventaire":
                                    overflow_menu_open = False
                                    inventaire_before_game = False
                                    current_state = INVENTAIRE
                                elif tour_res == "open_poche":
                                    overflow_menu_open = False
                                    current_state = POCHE
                                elif tour_res == "open_rewards":
                                    overflow_menu_open = False
                                    current_state = DAILY_REWARD_MENU
                                elif tour_res == "open_defis":
                                    overflow_menu_open = False
                                    current_state = DAILY_QUESTS_MENU
                                elif tour_res == "open_play":
                                    overflow_menu_open = False
                                    current_state = PLAY_MODE_MENU
                                continue
                            
                            # Vérifier le clic sur le bouton trois traits / menu déroulant
                            if more_button.collidepoint(mouse_pos):
                                overflow_menu_open = not overflow_menu_open
                            elif overflow_menu_open:
                                over = _overflow_layout()
                                if over["parametres"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    settings_binding_action = None
                                    current_state = SETTINGS_MENU
                                elif over["musique"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    music_listener_selected = music.current_track
                                    preload_tracks_async()
                                    current_state = MUSIC_LISTENER_MENU
                                elif over["perso"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    perso_show_themes = False
                                    current_state = PERSO_MENU
                                elif over["skin"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    current_state = SKIN_MENU
                                    skin_hub_tab = "skin"
                                elif over["trophees"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    current_state = SKILL_TREE_MENU
                                elif over["compte"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                                    if current_account_index is not None:
                                        save_game_data_for_account(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                                    clear_reward_animations(reward_animations, achievement_toasts)
                                    current_state = START_MENU
                                elif not over["panel"].collidepoint(mouse_pos):
                                    overflow_menu_open = False
                            elif jeu_button.collidepoint(mouse_pos):
                                overflow_menu_open = False
                                current_state = PLAY_MODE_MENU
                            elif magasin_button.collidepoint(mouse_pos):
                                current_state = SHOP
                            elif poche_button.collidepoint(mouse_pos):
                                current_state = POCHE
                            elif inventaire_button.collidepoint(mouse_pos):
                                current_state = INVENTAIRE
                            elif passe_combat_button.collidepoint(mouse_pos):
                                current_state = PASSE_MENU
                            elif defis_button is not None and defis_button.collidepoint(mouse_pos):
                                overflow_menu_open = False
                                if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                    _, dq_changed = ensure_daily_quests(
                                        accounts[current_account_index],
                                        account_index=current_account_index,
                                    )
                                    if dq_changed:
                                        save_accounts_data(accounts)
                                current_state = DAILY_QUESTS_MENU
                            elif jour_button.collidepoint(mouse_pos):
                                login_streak, streak_claimed_milestones, last_login_date, streak_updated = process_login_streak(
                                    last_login_date, login_streak, streak_claimed_milestones, last_daily_reward_date
                                )
                                if streak_updated and current_account_index is not None:
                                    auto_save_account_data(
                                        current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                        inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                        battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                        last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                    )
                                current_state = DAILY_REWARD_MENU
                                rewards_streak_page = None
                    elif current_state == PLAY_MODE_MENU:
                        ui = play_mode_ui_cache or {}

                        def pay_for_mode(mode_key):
                            nonlocal jeton_poche, crown_poche
                            opened, jeton_poche, crown_poche, msg, color = purchase_play_mode(
                                accounts, current_account_index, mode_key, jeton_poche, crown_poche
                            )
                            if msg and opened and current_account_index is not None:
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items,
                                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                    login_streak, last_login_date, streak_claimed_milestones, game_character,
                                    owned_skins, owned_accessories, equipped_accessories,
                                )
                            if msg:
                                reward_animations.append({
                                    "text": msg,
                                    "x": WINDOW_WIDTH // 2,
                                    "y": WINDOW_HEIGHT // 2,
                                    "color": color,
                                    "timer": 0,
                                })
                            return opened

                        if gameplay_tuto.active and gameplay_tuto.phase == "mode_classique":
                            if gameplay_tuto.handle_skip_click(mouse_pos):
                                continue
                            if ui.get("classique") and ui["classique"].collidepoint(mouse_pos):
                                gameplay_tuto.on_mode_classique_clicked()
                                pending_play_mode = "classic"
                                prepare_pregame_inventory()
                            continue

                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            current_state = MENU
                        elif ui.get("unlock_all") and ui["unlock_all"].collidepoint(mouse_pos):
                            if unlock_all_play_modes(accounts, current_account_index):
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items,
                                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                    login_streak, last_login_date, streak_claimed_milestones, game_character,
                                    owned_skins, owned_accessories, equipped_accessories,
                                )
                                reward_animations.append({
                                    "text": "Tous les modes débloqués !",
                                    "x": WINDOW_WIDTH // 2,
                                    "y": WINDOW_HEIGHT // 2,
                                    "color": (255, 215, 60),
                                    "timer": 0,
                                })
                        elif ui.get("classique") and ui["classique"].collidepoint(mouse_pos):
                            pending_play_mode = "classic"
                            prepare_pregame_inventory()
                        elif ui.get("fantome") and ui["fantome"].collidepoint(mouse_pos) and pay_for_mode("fantome"):
                            pending_play_mode = "ghost"
                            prepare_pregame_inventory()
                        elif ui.get("classe") and ui["classe"].collidepoint(mouse_pos) and pay_for_mode("classe"):
                            pending_play_mode = "ranked"
                            ranked_result_info = None
                            ranked_show_ranks = False
                            if not ranked_ui_warmed:
                                warmup_ranked_ui()
                                ranked_ui_warmed = True
                            ranked_stats = get_ranked_from_account(accounts, current_account_index)
                            current_state = RANKED_MENU
                        elif ui.get("creatif") and ui["creatif"].collidepoint(mouse_pos) and pay_for_mode("creatif"):
                            current_state = CREATIVE_MENU
                        elif ui.get("concours") and ui["concours"].collidepoint(mouse_pos) and pay_for_mode("concours"):
                            search_name = player_name
                            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                search_name = accounts[current_account_index].get("player_name") or search_name
                            local_concours_searcher.start(search_name)
                            local_concours_started_at = pygame.time.get_ticks()
                            current_state = LOCAL_CONCOURS_SEARCH
                    elif current_state == GHOST_MODE and ghost_hunt is not None:
                        if ghost_hunt.retour and ghost_hunt.retour.collidepoint(mouse_pos):
                            current_state = PLAY_MODE_MENU
                        elif ghost_hunt.over and ghost_hunt.rejouer and ghost_hunt.rejouer.collidepoint(mouse_pos):
                            _trophy_n = 0
                            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                _trophy_n = len(accounts[current_account_index].get("trophies") or [])
                            ghost_hunt = GhostHunt(
                                game_character=game_character,
                                accessories=equipped_accessories,
                                theme=resolve_character_theme(character_theme, ranked_stats, _trophy_n),
                                inventaire=inventaire_items,
                                capacite=capacite_items,
                                difficulty=difficulty or "moyen",
                            )
                        else:
                            ghost_hunt.use_gadget()
                    elif current_state == LOCAL_CONCOURS_SEARCH:
                        ui = local_concours_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            local_concours_searcher.stop()
                            current_state = PLAY_MODE_MENU
                        elif ui.get("equipe") and ui["equipe"].collidepoint(mouse_pos):
                            local_concours_searcher.choose_mode(MODE_EQUIPE)
                        elif ui.get("concours") and ui["concours"].collidepoint(mouse_pos):
                            local_concours_searcher.choose_mode(MODE_CONCOURS)
                    elif current_state == LOCAL_CONCOURS_GAME:
                        if local_concours_retour_button and local_concours_retour_button.collidepoint(mouse_pos):
                            local_concours_searcher.stop()
                            current_state = PLAY_MODE_MENU
                    elif current_state == PERSO_MENU:
                        ui = perso_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            perso_show_themes = False
                            current_state = MENU
                        elif ui.get("theme_button") and ui["theme_button"].collidepoint(mouse_pos):
                            perso_show_themes = not perso_show_themes
                        else:
                            _trophy_n = 0
                            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                _trophy_n = len(accounts[current_account_index].get("trophies") or [])
                            for tid, rect in ui.get("themes") or []:
                                if rect.collidepoint(mouse_pos) and theme_is_unlocked(tid, ranked_stats, _trophy_n):
                                    character_theme = tid
                                    if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                        accounts[current_account_index].setdefault("game_data", {})["character_theme"] = tid
                                        save_accounts_data(accounts)
                                    break
                    elif current_state == SKIN_MENU:
                        ui = skin_menu_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            current_state = MENU
                            skin_hub_tab = "skin"
                            vente_scroll_offset = 0
                            market_scroll_left = market_scroll_right = 0
                            market_focus = None
                        elif ui.get("skin") and ui["skin"].collidepoint(mouse_pos):
                            skin_hub_tab = "skin"
                            vente_scroll_offset = 0
                            market_scroll_left = market_scroll_right = 0
                            market_focus = None
                        elif ui.get("accessoire") and ui["accessoire"].collidepoint(mouse_pos):
                            skin_hub_tab = "accessoire"
                            vente_scroll_offset = 0
                            market_scroll_left = market_scroll_right = 0
                            market_focus = None
                        elif ui.get("vente") and ui["vente"].collidepoint(mouse_pos):
                            skin_hub_tab = "vente"
                            vente_scroll_offset = 0
                            market_scroll_left = market_scroll_right = 0
                            market_selected_slot = None
                            market_focus = None
                        elif skin_hub_tab == "skin":
                            for skin_id, hit in (ui.get("skin_rects") or []):
                                if hit.collidepoint(mouse_pos):
                                    price = get_shape_skin_price(skin_id)
                                    if skin_id in owned_skins:
                                        game_character = skin_id
                                        note_skin_equipped(skin_id)
                                    elif price is not None:
                                        base_id, _anim = resolve_shape_skin(skin_id)
                                        skin_def = SHAPE_SKIN_BY_ID.get(base_id) if base_id else None
                                        if skin_def and not is_shop_item_available(skin_def):
                                            reward_animations.append({
                                                'text': f"Hors événement ({shop_item_period_label(skin_def)})",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (200, 100, 20),
                                                'timer': 0,
                                            })
                                            break
                                        need_p, need_c, need_g = price
                                        if jeton_poche >= need_p and crown_poche >= need_c and gemme_poche >= need_g:
                                            jeton_poche -= need_p
                                            crown_poche -= need_c
                                            gemme_poche -= need_g
                                            owned_skins.append(skin_id)
                                            remember_cosmetic(accounts, current_account_index, skin_id)
                                            game_character = skin_id
                                            note_skin_acquired(skin_id)
                                            reward_animations.append({
                                                'text': f"Skin acheté ! -{need_p}p -{need_c}c -{need_g}g",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (200, 100, 180),
                                                'timer': 0,
                                            })
                                        else:
                                            reward_animations.append({
                                                'text': "Pas assez de ressources",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (220, 60, 60),
                                                'timer': 0,
                                            })
                                            break
                                    if current_account_index is not None:
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items,
                                            capacite_items, inventaire_items, jeton_poche, crown_poche,
                                            bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                            gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                            used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                            login_streak, last_login_date, streak_claimed_milestones, game_character,
                                            owned_skins, owned_accessories, equipped_accessories,
                                        )
                                    break
                        elif skin_hub_tab == "accessoire":
                            for acc_id, hit in (ui.get("accessory_rects") or []):
                                if hit.collidepoint(mouse_pos):
                                    acc = ACCESSORY_BY_ID.get(acc_id)
                                    if not acc:
                                        break
                                    slot = acc["type"]
                                    if acc_id in owned_accessories:
                                        if equipped_accessories.get(slot) == acc_id:
                                            equipped_accessories[slot] = None
                                        else:
                                            equipped_accessories[slot] = acc_id
                                    else:
                                        if not is_shop_item_available(acc):
                                            reward_animations.append({
                                                'text': f"Hors événement ({shop_item_period_label(acc)})",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (200, 100, 20),
                                                'timer': 0,
                                            })
                                            break
                                        need_p, need_c, need_g = acc["price"]
                                        if jeton_poche >= need_p and crown_poche >= need_c and gemme_poche >= need_g:
                                            jeton_poche -= need_p
                                            crown_poche -= need_c
                                            gemme_poche -= need_g
                                            owned_accessories.append(acc_id)
                                            remember_cosmetic(accounts, current_account_index, acc_id)
                                            equipped_accessories[slot] = acc_id
                                            reward_animations.append({
                                                'text': f"Accessoire acheté ! -{need_p}p -{need_c}c -{need_g}g",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (80, 140, 200),
                                                'timer': 0,
                                            })
                                        else:
                                            reward_animations.append({
                                                'text': "Pas assez de ressources",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (220, 60, 60),
                                                'timer': 0,
                                            })
                                            break
                                    if current_account_index is not None:
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items,
                                            capacite_items, inventaire_items, jeton_poche, crown_poche,
                                            bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                            gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                            used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                            login_streak, last_login_date, streak_claimed_milestones, game_character,
                                            owned_skins, owned_accessories, equipped_accessories,
                                        )
                                    break
                        elif skin_hub_tab == "vente":
                            ui = skin_menu_ui_cache or {}
                            if ui.get("search_rect") and ui["search_rect"].collidepoint(mouse_pos):
                                market_focus = "search"
                            elif ui.get("price_p_rect") and ui["price_p_rect"].collidepoint(mouse_pos):
                                market_focus = "price_p"
                            elif ui.get("price_c_rect") and ui["price_c_rect"].collidepoint(mouse_pos):
                                market_focus = "price_c"
                            elif ui.get("price_g_rect") and ui["price_g_rect"].collidepoint(mouse_pos):
                                market_focus = "price_g"
                            elif ui.get("list_btn") and ui["list_btn"].collidepoint(mouse_pos) and market_selected_slot:
                                if market_selection_is_valid(market_selected_slot, inventaire_items, owned_skins, owned_accessories):
                                    try:
                                        pp = max(0, int(market_price_p or "0"))
                                        pc = max(0, int(market_price_c or "0"))
                                        pg = max(0, int(market_price_g or "0"))
                                    except ValueError:
                                        pp = pc = pg = 0
                                    if pp == 0 and pc == 0 and pg == 0:
                                        reward_animations.append({
                                            'text': "Indique un prix",
                                            'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                            'color': (220, 60, 60), 'timer': 0,
                                        })
                                    else:
                                        listing = None
                                        seller_nm = player_name or (accounts[current_account_index].get("player_name") if current_account_index is not None else "?")
                                        if market_selected_slot.startswith("skin:"):
                                            skin_id = market_selected_slot[5:]
                                            if skin_id in owned_skins:
                                                listing = {
                                                    "id": marketplace_new_id(),
                                                    "seller_index": current_account_index,
                                                    "seller_name": seller_nm,
                                                    "item_type": skin_id,
                                                    "item_name": market_skin_display_name(skin_id).replace(" [Skin]", ""),
                                                    "item_data": {"type": skin_id, "name": market_skin_display_name(skin_id).replace(" [Skin]", "")},
                                                    "item_category": "skin",
                                                    "source_slot": market_selected_slot,
                                                    "price_pacoins": pp,
                                                    "price_crowns": pc,
                                                    "price_gems": pg,
                                                }
                                        elif market_selected_slot.startswith("acc:"):
                                            acc_id = market_selected_slot[4:]
                                            if acc_id in owned_accessories:
                                                acc = ACCESSORY_BY_ID.get(acc_id)
                                                listing = {
                                                    "id": marketplace_new_id(),
                                                    "seller_index": current_account_index,
                                                    "seller_name": seller_nm,
                                                    "item_type": acc_id,
                                                    "item_name": (acc["name"] if acc else acc_id),
                                                    "item_data": {"type": acc_id, "name": (acc["name"] if acc else acc_id), "accessory_type": (acc["type"] if acc else None)},
                                                    "item_category": "accessory",
                                                    "source_slot": market_selected_slot,
                                                    "price_pacoins": pp,
                                                    "price_crowns": pc,
                                                    "price_gems": pg,
                                                }
                                        if listing:
                                            listings = load_marketplace()
                                            listings.append(listing)
                                            if not save_marketplace(listings):
                                                reward_animations.append({
                                                    'text': "Erreur de mise en vente",
                                                    'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                    'color': (220, 60, 60), 'timer': 0,
                                                })
                                            else:
                                                # Retirer l'item seulement après save marketplace réussi
                                                if listing.get("item_category") == "skin":
                                                    skin_id = listing["item_type"]
                                                    if skin_id in owned_skins:
                                                        remember_cosmetic(accounts, current_account_index, skin_id)
                                                        owned_skins.remove(skin_id)
                                                    if game_character == skin_id:
                                                        game_character = DEFAULT_GAME_CHARACTER
                                                    if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                                        record_market_skin_sold(accounts[current_account_index], skin_id)
                                                elif listing.get("item_category") == "accessory":
                                                    acc_id = listing["item_type"]
                                                    if acc_id in owned_accessories:
                                                        remember_cosmetic(accounts, current_account_index, acc_id)
                                                        owned_accessories.remove(acc_id)
                                                    acc = ACCESSORY_BY_ID.get(acc_id)
                                                    if acc and equipped_accessories.get(acc["type"]) == acc_id:
                                                        equipped_accessories[acc["type"]] = None
                                                market_selected_slot = None
                                                market_focus = None
                                                if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                                    accounts[current_account_index]['sold_item'] = True
                                                unlock_trophy(TROPHY_EQUIP_EQUIPE, "vendeur")
                                                if current_account_index is not None:
                                                    auto_save_account_data(
                                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                                        login_streak, last_login_date, streak_claimed_milestones, game_character,
                                                        owned_skins, owned_accessories, equipped_accessories,
                                                    )
                                                reward_animations.append({
                                                    'text': "Mis en vente !",
                                                    'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 140, 40), 'timer': 0,
                                                })
                            else:
                                bought = False
                                # Retirer sa propre annonce
                                for listing_id, cancel_rect in (ui.get("market_cancel_rects") or {}).items():
                                    if cancel_rect.collidepoint(mouse_pos):
                                        listings = load_marketplace()
                                        listing = next((l for l in listings if l.get("id") == listing_id), None)
                                        if listing and listing.get("seller_index") == current_account_index:
                                            category = listing.get("item_category", "")
                                            item_type = listing.get("item_type", "")
                                            remaining = [l for l in listings if l.get("id") != listing_id]
                                            if save_marketplace(remaining):
                                                if category == "skin" and item_type and item_type not in owned_skins:
                                                    owned_skins.append(item_type)
                                                    remember_cosmetic(accounts, current_account_index, item_type)
                                                elif category == "accessory" and item_type and item_type not in owned_accessories:
                                                    owned_accessories.append(item_type)
                                                    remember_cosmetic(accounts, current_account_index, item_type)
                                                if current_account_index is not None:
                                                    auto_save_account_data(
                                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                                        login_streak, last_login_date, streak_claimed_milestones, game_character,
                                                        owned_skins, owned_accessories, equipped_accessories,
                                                    )
                                                reward_animations.append({
                                                    'text': "Annonce retirée",
                                                    'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 140, 40), 'timer': 0,
                                                })
                                            else:
                                                reward_animations.append({
                                                    'text': "Erreur retrait",
                                                    'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                    'color': (220, 60, 60), 'timer': 0,
                                                })
                                        bought = True
                                        break
                                for listing_id, buy_rect in (ui.get("market_buy_rects") or {}).items():
                                    if bought:
                                        break
                                    if buy_rect.collidepoint(mouse_pos):
                                        listings = load_marketplace()
                                        listing = next((l for l in listings if l.get("id") == listing_id), None)
                                        if listing:
                                            pp = int(listing.get("price_pacoins", 0) or 0)
                                            pc = int(listing.get("price_crowns", 0) or 0)
                                            pg = int(listing.get("price_gems", 0) or 0)
                                            category = listing.get("item_category", "")
                                            item_type = listing.get("item_type", "")
                                            if category not in ("skin", "accessory"):
                                                reward_animations.append({
                                                    'text': "Annonce invalide",
                                                    'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                    'color': (220, 60, 60), 'timer': 0,
                                                })
                                            else:
                                                already_owned = (
                                                    (category == "skin" and item_type in owned_skins) or
                                                    (category == "accessory" and item_type in owned_accessories)
                                                )
                                                if already_owned:
                                                    reward_animations.append({
                                                        'text': "Déjà possédé",
                                                        'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                        'color': (220, 140, 40), 'timer': 0,
                                                    })
                                                elif jeton_poche >= pp and crown_poche >= pc and gemme_poche >= pg:
                                                    # Claim atomique : retirer l'annonce avant de créditer
                                                    claimed = [l for l in listings if l.get("id") != listing_id]
                                                    if not save_marketplace(claimed):
                                                        reward_animations.append({
                                                            'text': "Erreur d'achat",
                                                            'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                            'color': (220, 60, 60), 'timer': 0,
                                                        })
                                                    else:
                                                        jeton_poche -= pp
                                                        crown_poche -= pc
                                                        gemme_poche -= pg
                                                        if category == "skin":
                                                            owned_skins.append(item_type)
                                                            remember_cosmetic(accounts, current_account_index, item_type)
                                                            game_character = item_type
                                                            note_skin_acquired(item_type)
                                                            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                                                if record_market_skin_bought(accounts[current_account_index], item_type):
                                                                    save_accounts_data(accounts)
                                                                    unlock_trophy(TROPHY_SECRET_REVENDRE, "Revendre")
                                                        else:
                                                            owned_accessories.append(item_type)
                                                            remember_cosmetic(accounts, current_account_index, item_type)
                                                            acc = ACCESSORY_BY_ID.get(item_type)
                                                            if acc:
                                                                equipped_accessories[acc["type"]] = item_type
                                                        seller_idx = listing.get("seller_index")
                                                        seller_nm = listing.get("seller_name") or ""
                                                        enqueue_market_payment(
                                                            seller_idx, seller_nm, pp, pc, pg,
                                                            listing_id=listing.get("id"),
                                                        )
                                                        if current_account_index is not None:
                                                            auto_save_account_data(
                                                                current_account_index, pouvoir_items, gadget_items, objet_items,
                                                                capacite_items, inventaire_items, jeton_poche, crown_poche,
                                                                bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                                                gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                                                used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                                                login_streak, last_login_date, streak_claimed_milestones, game_character,
                                                                owned_skins, owned_accessories, equipped_accessories,
                                                            )
                                                        play_game_sfx("ui_buy")
                                                        reward_animations.append({
                                                            'text': "Acheté !",
                                                            'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                            'color': (60, 180, 90), 'timer': 0,
                                                        })
                                                else:
                                                    play_game_sfx("ui_error")
                                                    reward_animations.append({
                                                        'text': "Pas assez de ressources",
                                                        'x': WINDOW_WIDTH // 2, 'y': WINDOW_HEIGHT // 2,
                                                        'color': (220, 60, 60), 'timer': 0,
                                                    })
                                        bought = True
                                        break
                                if not bought:
                                    clicked_item = False
                                    for slot_name, item_rect in (ui.get("vente_item_rects") or {}).items():
                                        if item_rect.collidepoint(mouse_pos) and market_selection_is_valid(
                                            slot_name, inventaire_items, owned_skins, owned_accessories
                                        ):
                                            market_selected_slot = slot_name
                                            market_focus = "price_p"
                                            market_price_p = "0"
                                            market_price_c = "0"
                                            market_price_g = "0"
                                            clicked_item = True
                                            break
                                    if not clicked_item:
                                        market_focus = None
                    elif current_state == RANKED_MENU:
                        ui = ranked_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            if ranked_show_ranks:
                                ranked_show_ranks = False
                            else:
                                current_state = MENU
                        elif ui.get("ranks_panel"):
                            ranked_show_ranks = False
                        elif ui.get("badge") and ui["badge"].collidepoint(mouse_pos):
                            ranked_show_ranks = True
                        elif ui.get("arena") and ui["arena"].collidepoint(mouse_pos):
                            ranked_result_info = None
                            ranked_show_ranks = False
                            pending_play_mode = "ranked"
                            prepare_pregame_inventory()
                        elif ui.get("level_up") and ui["level_up"].collidepoint(mouse_pos):
                            ranked_stats["lp"] = lp_after_level_up(ranked_stats["lp"])
                            save_ranked_to_account(
                                accounts, current_account_index, ranked_stats, save_accounts_data
                            )
                    elif current_state == RANKED_ARENA:
                        retour_arena = pygame.Rect(WINDOW_WIDTH - 110, 10, 100, 40)
                        if retour_arena.collidepoint(mouse_pos):
                            finish_ranked_arena()
                    elif current_state == RANKED_RESULT_MENU:
                        ui = ranked_result_ui_cache or {}
                        if ui.get("continue") and ui["continue"].collidepoint(mouse_pos):
                            ranked_result_info = None
                            ranked_show_ranks = False
                            ranked_stats = get_ranked_from_account(accounts, current_account_index)
                            current_state = RANKED_MENU
                    elif current_state == MUSIC_LISTENER_MENU:
                        ui = music_listener_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            current_state = MENU
                        else:
                            for tid, rect in (ui.get("tracks") or {}).items():
                                if rect.collidepoint(mouse_pos):
                                    music_listener_selected = tid
                                    music._current = None
                                    if tid in JINGLE_TRACKS:
                                        music.play_jingle(tid)
                                    else:
                                        music.play(tid)
                                    break
                    elif current_state == SETTINGS_MENU:
                        ui = settings_ui_cache or {}
                        if ui.get("retour") and ui["retour"].collidepoint(mouse_pos):
                            settings_binding_action = None
                            mobile_layout_drag = None
                            virtual_joystick.apply_layout(game_settings)
                            current_state = MENU
                        elif ui.get("music_minus") and ui["music_minus"].collidepoint(mouse_pos):
                            game_settings["music_volume"] = max(0.0, game_settings["music_volume"] - 0.05)
                            music.set_volume(game_settings["music_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_click")
                        elif ui.get("music_plus") and ui["music_plus"].collidepoint(mouse_pos):
                            game_settings["music_volume"] = min(1.0, game_settings["music_volume"] + 0.05)
                            music.set_volume(game_settings["music_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_click")
                        elif ui.get("music_bar") and ui["music_bar"].collidepoint(mouse_pos):
                            rel = (mouse_pos[0] - ui["music_bar"].x) / max(1, ui["music_bar"].width)
                            game_settings["music_volume"] = max(0.0, min(1.0, rel))
                            music.set_volume(game_settings["music_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_click")
                        elif ui.get("sfx_minus") and ui["sfx_minus"].collidepoint(mouse_pos):
                            game_settings["sfx_volume"] = max(0.0, game_settings["sfx_volume"] - 0.05)
                            music.set_sfx_volume(game_settings["sfx_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_buy")
                        elif ui.get("sfx_plus") and ui["sfx_plus"].collidepoint(mouse_pos):
                            game_settings["sfx_volume"] = min(1.0, game_settings["sfx_volume"] + 0.05)
                            music.set_sfx_volume(game_settings["sfx_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_buy")
                        elif ui.get("sfx_bar") and ui["sfx_bar"].collidepoint(mouse_pos):
                            rel = (mouse_pos[0] - ui["sfx_bar"].x) / max(1, ui["sfx_bar"].width)
                            game_settings["sfx_volume"] = max(0.0, min(1.0, rel))
                            music.set_sfx_volume(game_settings["sfx_volume"])
                            save_settings(game_settings)
                            play_game_sfx("ui_buy")
                        elif ui.get("mobile_mode") and ui.get("mobile_photo"):
                            photo = ui["mobile_photo"]
                            kind = hit_mobile_control_preview(photo, mouse_pos)
                            if kind:
                                inner = photo.get("inner") or photo.get("preview")
                                game_pos = preview_to_game(inner, mouse_pos)
                                layout = layout_from_settings(game_settings)
                                mobile_layout_drag = {
                                    "kind": kind,
                                    "grab": grab_offset_for(layout, kind, game_pos),
                                }
                                play_game_sfx("ui_click")
                            elif ui.get("reset") and ui["reset"].collidepoint(mouse_pos):
                                reset_mobile_layout(game_settings)
                                virtual_joystick.apply_layout(game_settings)
                                save_settings(game_settings)
                                play_game_sfx("ui_back")
                        elif ui.get("preset_arrows") and ui["preset_arrows"] and ui["preset_arrows"].collidepoint(mouse_pos):
                            apply_control_preset(game_settings, "arrows")
                            virtual_joystick.reset()
                            save_settings(game_settings)
                            play_game_sfx("ui_click")
                        elif ui.get("preset_zqsd") and ui["preset_zqsd"] and ui["preset_zqsd"].collidepoint(mouse_pos):
                            apply_control_preset(game_settings, "zqsd")
                            virtual_joystick.reset()
                            save_settings(game_settings)
                            play_game_sfx("ui_click")
                        elif ui.get("reset") and ui["reset"].collidepoint(mouse_pos):
                            reset_controls(game_settings)
                            virtual_joystick.reset()
                            virtual_joystick.apply_layout(game_settings)
                            save_settings(game_settings)
                            play_game_sfx("ui_back")
                        else:
                            for action, rect in (ui.get("control_bind_rects") or {}).items():
                                if rect.collidepoint(mouse_pos):
                                    settings_binding_action = action
                                    break
                    elif current_state == DAILY_QUESTS_MENU:
                        ui = daily_quests_ui_cache or {}
                        dq_retour = ui.get("retour") or pygame.Rect(10, 10, 100, 40)
                        if dq_retour.collidepoint(mouse_pos):
                            current_state = MENU
                        elif current_account_index is not None and 0 <= current_account_index < len(accounts):
                            acc = accounts[current_account_index]
                            claimed_now = False
                            for q_idx, q_rect in ui.get("claim_buttons") or []:
                                if q_rect.collidepoint(mouse_pos):
                                    ok, dp, dc, dg, msg = claim_daily_quest(
                                        acc, q_idx, account_index=current_account_index
                                    )
                                    if ok:
                                        jeton_poche = int(jeton_poche or 0) + dp
                                        crown_poche = int(crown_poche or 0) + dc
                                        gemme_poche = int(gemme_poche or 0) + dg
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items,
                                            capacite_items, inventaire_items, jeton_poche, crown_poche,
                                            bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                            gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                            used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                            login_streak, last_login_date, streak_claimed_milestones,
                                            game_character, owned_skins, owned_accessories, equipped_accessories,
                                        )
                                        music.play_sfx("success", game_settings.get("sfx_volume", 0.6))
                                        reward_animations.append({
                                            "text": msg,
                                            "x": WINDOW_WIDTH // 2,
                                            "y": q_rect.centery,
                                            "color": (100, 245, 145),
                                            "timer": 0,
                                            "font_size": 30,
                                        })
                                        claimed_now = True
                                    break
                            bonus_btn = ui.get("bonus_button")
                            if not claimed_now and bonus_btn is not None and bonus_btn.collidepoint(mouse_pos):
                                ok, dp, dc, dg, msg = claim_daily_quests_bonus(
                                    acc, account_index=current_account_index
                                )
                                if ok:
                                    jeton_poche = int(jeton_poche or 0) + dp
                                    crown_poche = int(crown_poche or 0) + dc
                                    gemme_poche = int(gemme_poche or 0) + dg
                                    auto_save_account_data(
                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                        login_streak, last_login_date, streak_claimed_milestones,
                                        game_character, owned_skins, owned_accessories, equipped_accessories,
                                    )
                                    music.play_sfx("success", game_settings.get("sfx_volume", 0.6))
                                    reward_animations.append({
                                        "text": msg,
                                        "x": WINDOW_WIDTH // 2,
                                        "y": bonus_btn.centery - 20,
                                        "color": (255, 220, 75),
                                        "timer": 0,
                                        "font_size": 28,
                                    })
                    elif current_state == DAILY_REWARD_MENU:
                        daily_retour_button = pygame.Rect(10, 10, 100, 40)
                        claimable = can_claim_daily_reward(last_daily_reward_date)
                        daily_claim_button = REWARDS_DAILY_CLAIM if claimable else None
                        bonus_rects = get_hector_bonus_rects() if hector_bonus_unlocked else {}
                        if daily_retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                        elif daily_claim_button is not None and daily_claim_button.collidepoint(mouse_pos):
                            # Même amélioration d'étoile que le passe
                            rewards_star_payload = ("daily",)
                            star_rarity = "rare"
                            star_clicks_remaining = 5
                            star_punch_timer = 0
                            star_return_state = DAILY_REWARD_MENU
                            is_plus_star = False
                            current_star_level = None
                            current_state = STAR_UPGRADE_MENU
                            play_game_sfx("ui_click")
                        elif get_infinite_money_rect().collidepoint(mouse_pos):
                            jeton_poche, crown_poche, gemme_poche, prize_text, prize_color = apply_rolled_reward(
                                "argent_infini", jeton_poche, crown_poche, gemme_poche,
                                owned_skins, accounts, current_account_index,
                            )
                            play_game_sfx("reward_chest")
                            push_starr_reward(reward_animations, prize_text, prize_color)
                            if current_account_index is not None:
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                    inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                    battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                    battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                    last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                    game_character, owned_skins, owned_accessories, equipped_accessories,
                                )
                        else:
                            bonus_clicked = False
                            for reward_type, rect in bonus_rects.items():
                                if rect.collidepoint(mouse_pos):
                                    jeton_poche, crown_poche, gemme_poche = apply_currency_reward(
                                        reward_type, HECTOR_BONUS_AMOUNT, jeton_poche, crown_poche, gemme_poche
                                    )
                                    reward_animations.append({
                                        'text': streak_reward_label(reward_type, HECTOR_BONUS_AMOUNT),
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2,
                                        'color': (255, 210, 40),
                                        'timer': 0
                                    })
                                    if current_account_index is not None:
                                        auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased, last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones)
                                    bonus_clicked = True
                                    break
                            if not bonus_clicked:
                                streak_nav = get_streak_nav_rects()
                                cur_page = (
                                    default_streak_page(login_streak, streak_claimed_milestones)
                                    if rewards_streak_page is None
                                    else rewards_streak_page
                                )
                                if streak_nav["prev"].collidepoint(mouse_pos):
                                    rewards_streak_page = max(0, cur_page - 1)
                                elif streak_nav["next"].collidepoint(mouse_pos):
                                    rewards_streak_page = cur_page + 1
                                else:
                                    for row_rect, day_req, kind in get_claimable_streak_milestones(
                                        login_streak, streak_claimed_milestones, accounts, current_account_index,
                                        streak_page=rewards_streak_page,
                                    ):
                                        if row_rect.collidepoint(mouse_pos):
                                            rewards_star_payload = ("streak", day_req, kind)
                                            star_rarity = "rare"
                                            star_clicks_remaining = 5
                                            star_punch_timer = 0
                                            star_return_state = DAILY_REWARD_MENU
                                            is_plus_star = False
                                            current_star_level = None
                                            current_state = STAR_UPGRADE_MENU
                                            play_game_sfx("ui_click")
                                            break
                    elif current_state == PASSE_MENU:
                        passe_retour_button = pygame.Rect(10, 10, 100, 40)
                        if passe_retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                        elif passe_arrow_button.collidepoint(mouse_pos):
                            current_state = PASSE_PLUS_MENU
                        elif passe_gain_xp_button is not None and passe_gain_xp_button.collidepoint(mouse_pos):
                            if not isinstance(battle_pass_xp, (int, float)):
                                battle_pass_xp = 0
                            battle_pass_xp = clamp_battle_pass_xp(
                                int(battle_pass_xp) + 100,
                                battle_pass_claimed_rewards,
                                used_stars,
                            )
                            if current_account_index is not None:
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items,
                                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                    gemme_poche, used_stars, accounts,
                                    battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                )
                        else:
                            # Vérifier si on clique sur une récompense
                            REWARD_LEVELS_PACOINS = {1: 300, 5: 300, 7: 300, 9: 300, 11: 300, 15: 300, 18: 300, 22: 300, 25: 300, 28: 1000, 29: 300}
                            REWARD_LEVELS_CROWNS = {2: 5, 6: 5, 13: 5, 20: 5, 27: 5}
                            REWARD_LEVELS_GEMS = {3: 10, 12: 10, 17: 10, 21: 10, 26: 10}
                            XP_PER_LEVEL = 100
                            # S'assurer que battle_pass_xp est un entier
                            if not isinstance(battle_pass_xp, (int, float)):
                                battle_pass_xp = 0
                            battle_pass_level = (int(battle_pass_xp) // XP_PER_LEVEL) + 1
                            # Niveaux avec étoiles
                            STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
                            
                            for reward_type, reward_rect, reward_level in passe_reward_rects:
                                if reward_rect.collidepoint(mouse_pos):
                                    # Si c'est une étoile (seulement si le niveau est atteint et non utilisée), ouvrir le menu d'amélioration
                                    if reward_type == "star":
                                        # Vérifier que le niveau est atteint (acheté) et que l'étoile n'a pas déjà été utilisée
                                        if reward_level <= battle_pass_level and reward_level not in used_stars:
                                            # Ouvrir le menu d'amélioration d'étoile
                                            current_state = STAR_UPGRADE_MENU
                                            # Initialiser l'étoile : légendaire pour le niveau 30, rare pour les autres
                                            if reward_level == 30:
                                                star_rarity = "legendaire"
                                            else:
                                                star_rarity = "rare"
                                            star_clicks_remaining = 5
                                            current_star_level = reward_level  # Sauvegarder le niveau de l'étoile actuelle
                                            is_plus_star = False  # Étoile du pass normal
                                            rewards_star_payload = None
                                            star_return_state = PASSE_MENU
                                        break
                                    # Si c'est une case avec étoile mais le niveau n'est pas atteint, ne rien faire
                                    elif reward_type == "reward" and reward_level in STAR_LEVELS:
                                        # Vérifier que le niveau est atteint et que l'étoile n'a pas déjà été utilisée
                                        if reward_level <= battle_pass_level and reward_level not in used_stars:
                                            current_state = STAR_UPGRADE_MENU
                                            # Initialiser l'étoile : légendaire pour le niveau 30, rare pour les autres
                                            if reward_level == 30:
                                                star_rarity = "legendaire"
                                            else:
                                                star_rarity = "rare"
                                            star_clicks_remaining = 5
                                            current_star_level = reward_level  # Sauvegarder le niveau de l'étoile actuelle
                                            is_plus_star = False  # Étoile du pass normal
                                            rewards_star_payload = None
                                            star_return_state = PASSE_MENU
                                        break
                                    # Vérifier si le niveau est atteint et si la récompense n'a pas été récupérée
                                    reward_claimed = False
                                    if reward_level <= battle_pass_level:
                                        if reward_level in REWARD_LEVELS_PACOINS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée
                                            if reward_level not in battle_pass_claimed_rewards:
                                                # Ajouter les pacoins selon le niveau
                                                reward_amount = REWARD_LEVELS_PACOINS[reward_level]
                                                jeton_poche += reward_amount
                                                # Marquer la récompense comme récupérée
                                                battle_pass_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} pacoins",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 215, 0),  # Or
                                                    'timer': 0
                                                })
                                        elif reward_level in REWARD_LEVELS_CROWNS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée
                                            if reward_level not in battle_pass_claimed_rewards:
                                                # Ajouter les couronnes selon le niveau
                                                reward_amount = REWARD_LEVELS_CROWNS[reward_level]
                                                crown_poche += reward_amount
                                                # Marquer la récompense comme récupérée
                                                battle_pass_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} couronnes",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 215, 0),  # Or
                                                    'timer': 0
                                                })
                                        elif reward_level in REWARD_LEVELS_GEMS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée
                                            if reward_level not in battle_pass_claimed_rewards:
                                                # Ajouter les gemmes selon le niveau
                                                reward_amount = REWARD_LEVELS_GEMS[reward_level]
                                                gemme_poche += reward_amount
                                                # Marquer la récompense comme récupérée
                                                battle_pass_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} gemmes",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (0, 255, 255),  # Cyan
                                                    'timer': 0
                                                })
                                    
                                    if reward_claimed:
                                        # Sauvegarder
                                        if current_account_index is not None:
                                            auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                                    break
                    elif current_state == PASSE_PLUS_MENU:
                        passe_plus_retour_button = pygame.Rect(10, 10, 100, 40)
                        passe_plus_arrow_left_button = pygame.Rect(10, WINDOW_HEIGHT // 2 - 50 + 100, 100, 100)
                        PASS_PLUS_PRICE = 100  # Prix du pass + en gemmes
                        if passe_plus_retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                        elif passe_plus_arrow_left_button.collidepoint(mouse_pos):
                            current_state = PASSE_MENU
                        elif passe_plus_buy_button is not None and passe_plus_buy_button.collidepoint(mouse_pos):
                            # Acheter le pass +
                            if gemme_poche >= PASS_PLUS_PRICE:
                                gemme_poche -= PASS_PLUS_PRICE
                                pass_plus_purchased = True
                                # Sauvegarder
                                if current_account_index is not None:
                                    auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                                # Ajouter une animation de confirmation
                                reward_animations.append({
                                    'text': "Pass + acheté !",
                                    'x': WINDOW_WIDTH // 2,
                                    'y': WINDOW_HEIGHT // 2,
                                    'color': (255, 215, 0),  # Or
                                    'timer': 0
                                })
                        elif passe_plus_gain_xp_button is not None and passe_plus_gain_xp_button.collidepoint(mouse_pos):
                            # Gagner 100 XP
                            # S'assurer que battle_pass_xp est un entier
                            if not isinstance(battle_pass_xp, (int, float)):
                                battle_pass_xp = 0
                            # Calculer le nouveau XP
                            new_xp = int(battle_pass_xp) + 100
                            # Limiter l'XP au niveau 30 si toutes les récompenses ne sont pas récupérées
                            MAX_BATTLE_PASS_LEVEL = 30
                            XP_PER_LEVEL = 100
                            MAX_BATTLE_PASS_XP = MAX_BATTLE_PASS_LEVEL * XP_PER_LEVEL
                            if new_xp >= MAX_BATTLE_PASS_XP:
                                # Vérifier si toutes les récompenses ont été récupérées (pass +)
                                if not all_battle_pass_rewards_claimed(battle_pass_plus_claimed_rewards, used_stars_plus, MAX_BATTLE_PASS_LEVEL):
                                    # Bloquer l'XP au maximum du niveau 30
                                    new_xp = MAX_BATTLE_PASS_XP
                            battle_pass_xp = new_xp
                            # Sauvegarder l'XP gagné
                            if current_account_index is not None:
                                auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus)
                        else:
                            # Vérifier si on clique sur une récompense
                            REWARD_LEVELS_PACOINS = {1: 300, 5: 300, 7: 300, 9: 300, 11: 300, 15: 300, 18: 300, 22: 300, 25: 300, 28: 1000, 29: 300}
                            REWARD_LEVELS_CROWNS = {2: 5, 6: 5, 13: 5, 20: 5, 27: 5}
                            REWARD_LEVELS_GEMS = {3: 10, 12: 10, 17: 10, 21: 10, 26: 10}
                            XP_PER_LEVEL = 100
                            # S'assurer que battle_pass_xp est un entier
                            if not isinstance(battle_pass_xp, (int, float)):
                                battle_pass_xp = 0
                            battle_pass_level = (int(battle_pass_xp) // XP_PER_LEVEL) + 1
                            # Niveaux avec étoiles
                            STAR_LEVELS = [4, 8, 10, 14, 16, 19, 23, 24, 30]
                            
                            for reward_type, reward_rect, reward_level in passe_plus_reward_rects:
                                if reward_rect.collidepoint(mouse_pos):
                                    # Si c'est une étoile (seulement si le niveau est atteint et non utilisée), ouvrir le menu d'amélioration
                                    # Ne peut ouvrir que si le pass + est acheté
                                    if not pass_plus_purchased:
                                        # Pass + non acheté, ne peut pas utiliser les étoiles
                                        break
                                    if reward_type == "star":
                                        # Vérifier que le niveau est atteint (acheté) et que l'étoile n'a pas déjà été utilisée (pass +)
                                        if reward_level <= battle_pass_level and reward_level not in used_stars_plus:
                                            # Ouvrir le menu d'amélioration d'étoile
                                            current_state = STAR_UPGRADE_MENU
                                            # Initialiser l'étoile : légendaire pour le niveau 30, rare pour les autres
                                            if reward_level == 30:
                                                star_rarity = "legendaire"
                                            else:
                                                star_rarity = "rare"
                                            star_clicks_remaining = 5
                                            current_star_level = reward_level  # Sauvegarder le niveau de l'étoile actuelle
                                            is_plus_star = True  # Marquer que c'est une étoile du pass +
                                            rewards_star_payload = None
                                            star_return_state = PASSE_PLUS_MENU
                                        break
                                    # Si c'est une case avec étoile mais le niveau n'est pas atteint, ne rien faire
                                    elif reward_type == "reward" and reward_level in STAR_LEVELS:
                                        # Vérifier que le niveau est atteint et que l'étoile n'a pas déjà été utilisée (pass +)
                                        if reward_level <= battle_pass_level and reward_level not in used_stars_plus:
                                            current_state = STAR_UPGRADE_MENU
                                            # Initialiser l'étoile : légendaire pour le niveau 30, rare pour les autres
                                            if reward_level == 30:
                                                star_rarity = "legendaire"
                                            else:
                                                star_rarity = "rare"
                                            star_clicks_remaining = 5
                                            current_star_level = reward_level  # Sauvegarder le niveau de l'étoile actuelle
                                            is_plus_star = True  # Marquer que c'est une étoile du pass +
                                            rewards_star_payload = None
                                            star_return_state = PASSE_PLUS_MENU
                                        break
                                    # Vérifier si le niveau est atteint et si la récompense n'a pas été récupérée (pass +)
                                    # Ne peut récupérer que si le pass + est acheté
                                    reward_claimed = False
                                    if not pass_plus_purchased:
                                        # Pass + non acheté, ne peut pas récupérer les récompenses
                                        break
                                    if reward_level <= battle_pass_level:
                                        if reward_level in REWARD_LEVELS_PACOINS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée (pass +)
                                            if reward_level not in battle_pass_plus_claimed_rewards:
                                                # Ajouter les pacoins selon le niveau
                                                reward_amount = REWARD_LEVELS_PACOINS[reward_level]
                                                jeton_poche += reward_amount
                                                # Marquer la récompense comme récupérée (pass +)
                                                battle_pass_plus_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} pacoins",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 215, 0),  # Or
                                                    'timer': 0
                                                })
                                        elif reward_level in REWARD_LEVELS_CROWNS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée (pass +)
                                            if reward_level not in battle_pass_plus_claimed_rewards:
                                                # Ajouter les couronnes selon le niveau
                                                reward_amount = REWARD_LEVELS_CROWNS[reward_level]
                                                crown_poche += reward_amount
                                                # Marquer la récompense comme récupérée (pass +)
                                                battle_pass_plus_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} couronnes",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (255, 215, 0),  # Or
                                                    'timer': 0
                                                })
                                        elif reward_level in REWARD_LEVELS_GEMS:
                                            # Vérifier si la récompense n'a pas déjà été récupérée (pass +)
                                            if reward_level not in battle_pass_plus_claimed_rewards:
                                                # Ajouter les gemmes selon le niveau
                                                reward_amount = REWARD_LEVELS_GEMS[reward_level]
                                                gemme_poche += reward_amount
                                                # Marquer la récompense comme récupérée (pass +)
                                                battle_pass_plus_claimed_rewards.append(reward_level)
                                                reward_claimed = True
                                                # Ajouter une animation de récompense
                                                reward_animations.append({
                                                    'text': f"+{reward_amount} gemmes",
                                                    'x': WINDOW_WIDTH // 2,
                                                    'y': WINDOW_HEIGHT // 2,
                                                    'color': (0, 255, 255),  # Cyan
                                                    'timer': 0
                                                })
                                    
                                    if reward_claimed:
                                        # Vérifier si toutes les récompenses du pass + ont été récupérées
                                        MAX_BATTLE_PASS_LEVEL = 30
                                        all_rewards_claimed_plus = all_battle_pass_rewards_claimed(battle_pass_plus_claimed_rewards, used_stars_plus, MAX_BATTLE_PASS_LEVEL)
                                        
                                        # Si toutes les récompenses sont récupérées, perdre le pass + et réinitialiser
                                        if all_rewards_claimed_plus:
                                            battle_pass_plus_claimed_rewards = []
                                            used_stars_plus = []
                                            pass_plus_purchased = False
                                            # Ajouter une animation pour informer qu'il faut racheter le pass +
                                            reward_animations.append({
                                                'text': "Toutes les récompenses récupérées ! Achetez le pass + pour continuer",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (255, 215, 0),  # Or
                                                'timer': 0
                                            })
                                        
                                        # Sauvegarder
                                        if current_account_index is not None:
                                            auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                                    break
                    elif current_state == STAR_UPGRADE_MENU:
                        if star_retour_button.collidepoint(mouse_pos):
                            current_state = star_return_state or PASSE_MENU
                            star_punch_timer = 0
                            rewards_star_payload = None
                        elif star_clicks_remaining > 0:
                            # Clic partout (sauf retour) pour taper l'étoile
                            star_punch_timer = 8
                            play_game_sfx("ui_click", min_interval_ms=40)
                            # Si c'est le 5ème clic (quand il reste 1 clic, donc après 4 clics), ouvrir l'étoile et donner une récompense
                            if star_clicks_remaining == 1 and rewards_star_payload is not None:
                                payload = rewards_star_payload
                                rewards_star_payload = None
                                if payload[0] == "daily":
                                    daily_kind, _rolls = ensure_reward_rolls(accounts, current_account_index)
                                    jeton_poche, crown_poche, gemme_poche, prize_text, prize_color = apply_rolled_reward(
                                        daily_kind, jeton_poche, crown_poche, gemme_poche,
                                        owned_skins, accounts, current_account_index, rarity=star_rarity,
                                    )
                                    login_streak, streak_claimed_milestones = advance_login_streak_on_daily_claim(
                                        last_daily_reward_date, login_streak, streak_claimed_milestones
                                    )
                                    last_daily_reward_date = get_today_date_str()
                                    last_login_date = last_daily_reward_date
                                    reroll_daily_reward(accounts, current_account_index)
                                    if login_streak >= SIECL_DAYS_NEEDED:
                                        unlock_trophy(TROPHY_SECRET_SIECL, "Un siècle")
                                    play_game_sfx("reward_chest")
                                    push_starr_reward(reward_animations, prize_text, prize_color)
                                    if current_account_index is not None:
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                            inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                            battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                            battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                            last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                            game_character, owned_skins, owned_accessories, equipped_accessories,
                                        )
                                elif payload[0] == "streak":
                                    _day, kind = payload[1], payload[2]
                                    jeton_poche, crown_poche, gemme_poche, prize_text, prize_color = apply_rolled_reward(
                                        kind, jeton_poche, crown_poche, gemme_poche,
                                        owned_skins, accounts, current_account_index, rarity=star_rarity,
                                    )
                                    streak_claimed_milestones.append(_day)
                                    play_game_sfx("reward_chest")
                                    push_starr_reward(reward_animations, prize_text, prize_color)
                                    if current_account_index is not None:
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                            inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                            battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                            battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                            last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                            game_character, owned_skins, owned_accessories, equipped_accessories,
                                        )
                                star_rarity = "rare"
                                star_clicks_remaining = 5
                                current_star_level = None
                                current_state = star_return_state or DAILY_REWARD_MENU
                                star_return_state = None
                            elif star_clicks_remaining == 1:
                                # Ouvrir l'étoile et donner une récompense aléatoire selon la rareté
                                rand = random.random() * 100  # 0-100
                                
                                # Si l'étoile est épique (violette), utiliser les nouvelles probabilités
                                if star_rarity == "epique":
                                    # 80.9% de chance d'avoir 500 pacoins
                                    if rand < 80.9:
                                        jeton_poche += 500
                                        reward_message = "Vous avez gagné 500 pacoins !"
                                        reward_animations.append({
                                            'text': "+500 pacoins",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    # 19% de chance d'avoir 50 gemmes
                                    elif rand < 99.9:  # 80.9 + 19
                                        gemme_poche += 50
                                        reward_message = "Vous avez gagné 50 gemmes !"
                                        reward_animations.append({
                                            'text': "+50 gemmes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (0, 255, 255),  # Cyan
                                            'timer': 0
                                        })
                                    # 0.015% de chance d'avoir un item épique (violet)
                                    elif rand < 99.915:  # 99.9 + 0.015
                                        # Choisir aléatoirement un item épique parmi les catégories
                                        epic_items = {
                                            'pouvoir': ['glace', 'bon goût', 'puenteur'],
                                            'gadget': ['bombe téléguidée', 'explosion', 'vision x', 'feu', 'tp', 'pacgum', 'invincibilité', 'givre', 'double gadget'],
                                            'objet': ['coffre fort'],
                                            'capacite': ['pas d\'indigestion']
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in epic_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(epic_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Épique) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Épique)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (148, 0, 211),  # Violet
                                                'timer': 0
                                            })
                                    # 0.085% de chance d'avoir un item super rare (bleu) (ajusté pour que le total fasse 100%)
                                    else:  # 99.915 à 100
                                        # Choisir aléatoirement un item super rare parmi les catégories
                                        super_rare_items = {
                                            'pouvoir': [],
                                            'gadget': ['portail', 'mur'],
                                            'objet': ['grosse armure', 'armure de fer'],
                                            'capacite': ['indigestion']
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in super_rare_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(super_rare_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Super Rare) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Super Rare)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (0, 100, 255),  # Bleu
                                                'timer': 0
                                            })
                                # Si l'étoile est légendaire (jaune), utiliser les nouvelles probabilités
                                elif star_rarity == "legendaire":
                                    # 40% de chance d'avoir 30 gemmes
                                    if rand < 40:
                                        gemme_poche += 30
                                        reward_message = "Vous avez gagné 30 gemmes !"
                                        reward_animations.append({
                                            'text': "+30 gemmes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (0, 255, 255),  # Cyan
                                            'timer': 0
                                        })
                                    # 30% de chance d'avoir 1000 pacoins
                                    elif rand < 70:  # 40 + 30
                                        jeton_poche += 1000
                                        reward_message = "Vous avez gagné 1000 pacoins !"
                                        reward_animations.append({
                                            'text': "+1000 pacoins",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    # 29.9% de chance d'avoir 100 couronnes
                                    elif rand < 99.9:  # 40 + 30 + 29.9
                                        crown_poche += 100
                                        reward_message = "Vous avez gagné 100 couronnes !"
                                        reward_animations.append({
                                            'text': "+100 couronnes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    # 0.075% de chance d'avoir un item épique (violet)
                                    elif rand < 99.975:  # 99.9 + 0.075
                                        # Choisir aléatoirement un item épique parmi les catégories
                                        epic_items = {
                                            'pouvoir': ['glace', 'bon goût', 'puenteur'],
                                            'gadget': ['bombe téléguidée', 'explosion', 'vision x', 'feu', 'tp', 'pacgum', 'invincibilité', 'givre', 'double gadget'],
                                            'objet': ['coffre fort'],
                                            'capacite': ['pas d\'indigestion']
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in epic_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(epic_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Épique) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Épique)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (148, 0, 211),  # Violet
                                                'timer': 0
                                            })
                                    # 0.015% de chance d'avoir un item légendaire (jaune)
                                    else:  # 99.975 à 100
                                        # Choisir aléatoirement un item légendaire parmi les catégories
                                        legendary_items = {
                                            'pouvoir': ['skin bleu', 'skin orange', 'skin rose', 'skin rouge'],
                                            'gadget': [],
                                            'objet': ['coffre au trésor'],
                                            'capacite': []
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in legendary_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(legendary_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Légendaire) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Légendaire)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (255, 215, 0),  # Jaune/Or
                                                'timer': 0
                                            })
                                # Si l'étoile est super rare (bleue), utiliser les nouvelles probabilités
                                elif star_rarity == "super_rare":
                                    # 80.9% de chance d'avoir 200 pacoins
                                    if rand < 80.9:
                                        jeton_poche += 200
                                        reward_message = "Vous avez gagné 200 pacoins !"
                                        reward_animations.append({
                                            'text': "+200 pacoins",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    # 19% de chance d'avoir 5 couronnes
                                    elif rand < 99.9:  # 80.9 + 19
                                        crown_poche += 5
                                        reward_message = "Vous avez gagné 5 couronnes !"
                                        reward_animations.append({
                                            'text': "+5 couronnes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    # 0.075% de chance d'avoir un item rare (vert)
                                    elif rand < 99.975:  # 99.9 + 0.075
                                        # Choisir aléatoirement un item rare parmi les catégories
                                        rare_items = {
                                            'pouvoir': ['longue vue'],
                                            'gadget': ['tir', 'piège'],
                                            'objet': [],
                                            'capacite': ['bon marché', 'gel']
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in rare_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(rare_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Rare) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Rare)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (0, 255, 0),  # Vert
                                                'timer': 0
                                            })
                                    # 0.015% de chance d'avoir un item super rare (bleu)
                                    else:  # 99.975 à 100
                                        # Choisir aléatoirement un item super rare parmi les catégories
                                        super_rare_items = {
                                            'pouvoir': [],
                                            'gadget': ['portail', 'mur'],
                                            'objet': ['grosse armure', 'armure de fer'],
                                            'capacite': ['indigestion']
                                        }
                                        # Choisir une catégorie aléatoirement parmi celles qui ont des items
                                        categories = [cat for cat, items in super_rare_items.items() if items]
                                        if categories:
                                            chosen_category = random.choice(categories)
                                            chosen_item = random.choice(super_rare_items[chosen_category])
                                            
                                            if chosen_category == 'pouvoir':
                                                pouvoir_items.append(chosen_item)
                                            elif chosen_category == 'gadget':
                                                gadget_items.append(chosen_item)
                                            elif chosen_category == 'objet':
                                                objet_items.append(chosen_item)
                                            elif chosen_category == 'capacite':
                                                capacite_items.append(chosen_item)
                                            
                                            reward_message = f"Vous avez gagné {chosen_item} (Super Rare) !"
                                            reward_animations.append({
                                                'text': f"+{chosen_item} (Super Rare)",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (0, 100, 255),  # Bleu
                                                'timer': 0
                                            })
                                else:
                                    # Ancien système pour les étoiles non super rares
                                    if rand < 50:
                                        # 50% de chance d'avoir 100 pacoins
                                        jeton_poche += 100
                                        reward_message = "Vous avez gagné 100 pacoins !"
                                        # Ajouter une animation de récompense
                                        reward_animations.append({
                                            'text': "+100 pacoins",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    elif rand < 70:  # 50% + 20%
                                        # 20% de chance d'avoir 5 couronnes
                                        crown_poche += 5
                                        reward_message = "Vous avez gagné 5 couronnes !"
                                        # Ajouter une animation de récompense
                                        reward_animations.append({
                                            'text': "+5 couronnes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (255, 215, 0),  # Or
                                            'timer': 0
                                        })
                                    else:  # 30% restant
                                        # 30% de chance d'avoir 10 gemmes
                                        gemme_poche += 10
                                        reward_message = "Vous avez gagné 10 gemmes !"
                                        # Ajouter une animation de récompense
                                        reward_animations.append({
                                            'text': "+10 gemmes",
                                            'x': WINDOW_WIDTH // 2,
                                            'y': WINDOW_HEIGHT // 2,
                                            'color': (0, 255, 255),  # Cyan
                                            'timer': 0
                                        })
                                
                                # Marquer l'étoile comme utilisée (pass normal ou pass +)
                                if current_star_level is not None:
                                    if is_plus_star:
                                        # Étoile du pass +
                                        if current_star_level not in used_stars_plus:
                                            used_stars_plus.append(current_star_level)
                                        
                                        # Vérifier si toutes les récompenses du pass + ont été récupérées
                                        MAX_BATTLE_PASS_LEVEL = 30
                                        all_rewards_claimed_plus = all_battle_pass_rewards_claimed(battle_pass_plus_claimed_rewards, used_stars_plus, MAX_BATTLE_PASS_LEVEL)
                                        
                                        # Si toutes les récompenses sont récupérées, perdre le pass + et réinitialiser
                                        if all_rewards_claimed_plus:
                                            battle_pass_plus_claimed_rewards = []
                                            used_stars_plus = []
                                            pass_plus_purchased = False
                                            # Ajouter une animation pour informer qu'il faut racheter le pass +
                                            reward_animations.append({
                                                'text': "Toutes les récompenses récupérées ! Achetez le pass + pour continuer",
                                                'x': WINDOW_WIDTH // 2,
                                                'y': WINDOW_HEIGHT // 2,
                                                'color': (255, 215, 0),  # Or
                                                'timer': 0
                                            })
                                    else:
                                        # Étoile du pass normal
                                        if current_star_level not in used_stars:
                                            used_stars.append(current_star_level)
                                
                                # Sauvegarder
                                if current_account_index is not None:
                                    auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                                
                                # Réinitialiser l'étoile et fermer le menu
                                star_rarity = "rare"
                                star_clicks_remaining = 5
                                current_star_level = None
                                current_state = star_return_state or (PASSE_PLUS_MENU if is_plus_star else PASSE_MENU)
                                star_return_state = None
                                
                                # Afficher un message (on pourrait ajouter un système de message ici)
                                print(reward_message)
                            else:
                                # Clics 1-4 : tenter d'améliorer la rareté (passe + récompenses)
                                prev = star_rarity
                                star_rarity = try_upgrade_star_rarity(star_rarity)
                                if star_rarity != prev:
                                    play_game_sfx("success", min_interval_ms=60)
                            
                            star_clicks_remaining -= 1
                    elif current_state == SHOP:
                        # Les boutons sont retournés par draw_shop (appelé dans la partie dessin)
                        # Vérifier que les boutons sont définis avant de les utiliser
                        if shop_retour_button is not None and shop_retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                        elif shop_gadget_button is not None and shop_gadget_button.collidepoint(mouse_pos):
                            # Bouton GADGET - aller à l'écran des items de gadget
                            current_state = SHOP_GADGET
                        elif shop_pouvoir_button is not None and shop_pouvoir_button.collidepoint(mouse_pos):
                            # Bouton POUVOIR - aller à l'écran des items de pouvoir
                            current_state = SHOP_POUVOIR
                        elif shop_objet_button is not None and shop_objet_button.collidepoint(mouse_pos):
                            # Bouton OBJET - aller à l'écran des items d'objet
                            current_state = SHOP_OBJET
                        elif shop_capacite_button is not None and shop_capacite_button.collidepoint(mouse_pos):
                            # Bouton CAPACITE - aller à l'écran des items de capacité
                            current_state = SHOP_CAPACITE
                        elif shop_vente_button is not None and shop_vente_button.collidepoint(mouse_pos):
                            vente_return_state = SHOP
                            current_state = VENTE
                        elif shop_boutique_button is not None and shop_boutique_button.collidepoint(mouse_pos):
                            current_state = BOUTIQUE
                    elif current_state == SHOP_GADGET:
                        # Les boutons sont retournés par draw_shop_gadget
                        shop_purchase_made = False
                        if shop_gadget_retour_button is not None and shop_gadget_retour_button.collidepoint(mouse_pos):
                            current_state = SHOP
                            item_description = None  # Effacer la description quand on retourne
                        elif shop_explosion_button is not None and shop_explosion_button.collidepoint(mouse_pos):
                            # Acheter "Explosion" pour 10000 pacoins (réduit selon le niveau de "bon marché")
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            explosion_price = max(0, 10000 - price_reduction)
                            if "explosion" not in gadget_items and jeton_poche >= explosion_price:
                                gadget_items.append("explosion")
                                jeton_poche -= explosion_price
                                place_item_in_grid_or_bag(inventaire_items, 'explosion', 'Explosion')
                                shop_purchase_made = True
                        elif shop_vision_x_button is not None and shop_vision_x_button.collidepoint(mouse_pos):
                            # Acheter "Vision X" pour 10000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            vision_x_price = max(0, 10000 - price_reduction)
                            if "vision x" not in gadget_items and jeton_poche >= vision_x_price:
                                gadget_items.append("vision x")
                                jeton_poche -= vision_x_price
                                place_item_in_grid_or_bag(inventaire_items, 'vision x', 'Vision X')
                                shop_purchase_made = True
                        elif shop_tir_button is not None and shop_tir_button.collidepoint(mouse_pos):
                            # Acheter "Tir" pour 1000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            tir_price = max(0, 1000 - price_reduction)
                            if "tir" not in gadget_items and jeton_poche >= tir_price:
                                gadget_items.append("tir")
                                jeton_poche -= tir_price
                                place_item_in_grid_or_bag(inventaire_items, 'tir', 'Tir')
                                shop_purchase_made = True
                        elif shop_feu_button is not None and shop_feu_button.collidepoint(mouse_pos):
                            # Acheter "Feu" pour 5000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            feu_price = max(0, 5000 - price_reduction)
                            if "feu" not in gadget_items and jeton_poche >= feu_price:
                                gadget_items.append("feu")
                                jeton_poche -= feu_price
                                place_item_in_grid_or_bag(inventaire_items, 'feu', 'Feu')
                                shop_purchase_made = True
                        elif shop_mort_button is not None and shop_mort_button.collidepoint(mouse_pos):
                            # Acheter "Mort" pour 15000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            mort_price = max(0, 15000 - price_reduction)
                            if "mort" not in gadget_items and jeton_poche >= mort_price:
                                gadget_items.append("mort")
                                jeton_poche -= mort_price
                                place_item_in_grid_or_bag(inventaire_items, 'mort', 'Mort')
                                shop_purchase_made = True
                        elif shop_bombe_button is not None and shop_bombe_button.collidepoint(mouse_pos):
                            # Acheter "Bombe Téléguidée" pour 20000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            bombe_price = max(0, 20000 - price_reduction)
                            if "bombe téléguidée" not in gadget_items and jeton_poche >= bombe_price:
                                gadget_items.append("bombe téléguidée")
                                jeton_poche -= bombe_price
                                place_item_in_grid_or_bag(inventaire_items, 'bombe téléguidée', 'Bombe Téléguidée')
                                shop_purchase_made = True
                        elif shop_piege_button is not None and shop_piege_button.collidepoint(mouse_pos):
                            # Acheter "Piège" pour 5000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            piege_price = max(0, 5000 - price_reduction)
                            if "piège" not in gadget_items and jeton_poche >= piege_price:
                                gadget_items.append("piège")
                                jeton_poche -= piege_price
                                place_item_in_grid_or_bag(inventaire_items, 'piège', 'Piège')
                                shop_purchase_made = True
                        elif shop_tp_button is not None and shop_tp_button.collidepoint(mouse_pos):
                            # Acheter "TP" pour 3000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            tp_price = max(0, 3000 - price_reduction)
                            if "tp" not in gadget_items and jeton_poche >= tp_price:
                                gadget_items.append("tp")
                                jeton_poche -= tp_price
                                place_item_in_grid_or_bag(inventaire_items, 'tp', 'TP')
                                shop_purchase_made = True
                        elif shop_portail_button is not None and shop_portail_button.collidepoint(mouse_pos):
                            # Acheter "Portail" pour 4000 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            portail_price = max(0, 4000 - price_reduction)
                            if "portail" not in gadget_items and jeton_poche >= portail_price:
                                gadget_items.append("portail")
                                jeton_poche -= portail_price
                                place_item_in_grid_or_bag(inventaire_items, 'portail', 'Portail')
                                shop_purchase_made = True
                        elif shop_mur_button is not None and shop_mur_button.collidepoint(mouse_pos):
                            # Acheter "Mur" pour 2500 pacoins (réduit si "bon marché" est équipé)
                            # Calculer la réduction selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            mur_price = max(0, 2500 - price_reduction)
                            if "mur" not in gadget_items and jeton_poche >= mur_price:
                                gadget_items.append("mur")
                                jeton_poche -= mur_price
                                place_item_in_grid_or_bag(inventaire_items, 'mur', 'Mur')
                                shop_purchase_made = True

                        if shop_purchase_made:
                            play_game_sfx("ui_buy")
                        if shop_purchase_made and current_account_index is not None:
                            auto_save_account_data(
                                current_account_index, pouvoir_items, gadget_items, objet_items,
                                capacite_items, inventaire_items, jeton_poche, crown_poche,
                                bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                login_streak, last_login_date, streak_claimed_milestones, game_character,
                                owned_skins, owned_accessories, equipped_accessories,
                            )
                    elif current_state == SHOP_POUVOIR:
                        shop_purchase_made = False
                        # Calculer la réduction selon le niveau de "bon marché"
                        bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                        price_reduction = bon_marche_level * 5
                        if bon_marche_ameliore and bon_marche_level > 0:
                            price_reduction *= 2
                        
                        # Les boutons sont retournés par draw_shop_pouvoir
                        if shop_pouvoir_retour_button is not None and shop_pouvoir_retour_button.collidepoint(mouse_pos):
                            current_state = SHOP
                            item_description = None  # Effacer la description quand on retourne
                        elif shop_longue_vue_button is not None and shop_longue_vue_button.collidepoint(mouse_pos):
                            # Acheter "Longue vue" pour 1000 pacoins (réduit si "bon marché" équipé au niveau 1)
                            longue_vue_price = max(0, 1000 - price_reduction)
                            if "longue vue" not in pouvoir_items and jeton_poche >= longue_vue_price:
                                pouvoir_items.append("longue vue")
                                jeton_poche -= longue_vue_price
                                place_pouvoir_in_inventaire(inventaire_items, 'longue vue', 'Longue-vue')
                                shop_purchase_made = True
                        elif shop_double_longue_vue_button is not None and shop_double_longue_vue_button.collidepoint(mouse_pos):
                            # Acheter "Double longue vue" pour 4000 pacoins (réduit si "bon marché" équipé au niveau 1)
                            double_longue_vue_price = max(0, 4000 - price_reduction)
                            if "double longue vue" not in pouvoir_items and jeton_poche >= double_longue_vue_price:
                                pouvoir_items.append("double longue vue")
                                jeton_poche -= double_longue_vue_price
                                place_pouvoir_in_inventaire(inventaire_items, 'double longue vue', 'Double longue-vue')
                                shop_purchase_made = True
                        elif shop_puenteur_button is not None and shop_puenteur_button.collidepoint(mouse_pos):
                            # Acheter "Puenteur" pour 2000 pacoins (réduit si "bon marché" équipé au niveau 1)
                            puenteur_price = max(0, 2000 - price_reduction)
                            if "puenteur" not in pouvoir_items and jeton_poche >= puenteur_price:
                                pouvoir_items.append("puenteur")
                                jeton_poche -= puenteur_price
                                place_pouvoir_in_inventaire(inventaire_items, 'puenteur', 'Puenteur')
                                shop_purchase_made = True
                        elif shop_bon_gout_button is not None and shop_bon_gout_button.collidepoint(mouse_pos):
                            # Acheter "Bon goût" pour 3000 pacoins (réduit si "bon marché" équipé au niveau 1)
                            bon_gout_price = max(0, 3000 - price_reduction)
                            if "bon goût" not in pouvoir_items and jeton_poche >= bon_gout_price:
                                pouvoir_items.append("bon goût")
                                jeton_poche -= bon_gout_price
                                place_pouvoir_in_inventaire(inventaire_items, 'bon goût', 'Bon goût')
                                shop_purchase_made = True
                        elif shop_glace_button is not None and shop_glace_button.collidepoint(mouse_pos):
                            # Acheter "Glace" pour 3000 pacoins et 100 couronnes (réduit si "bon marché" équipé au niveau 1)
                            glace_price = max(0, 3000 - price_reduction)
                            if "glace" not in pouvoir_items and jeton_poche >= glace_price and crown_poche >= 100:
                                pouvoir_items.append("glace")
                                jeton_poche -= glace_price
                                crown_poche -= 100
                                place_pouvoir_in_inventaire(inventaire_items, 'glace', 'Glace')
                                shop_purchase_made = True
                        elif shop_skin_bleu_button is not None and shop_skin_bleu_button.collidepoint(mouse_pos):
                            # Acheter "Skin bleu" pour 10000 pacoins et 1000 couronnes (réduit si "bon marché" équipé au niveau 1)
                            skin_bleu_price = max(0, 10000 - price_reduction)
                            if "skin bleu" not in pouvoir_items and jeton_poche >= skin_bleu_price and crown_poche >= 1000:
                                pouvoir_items.append("skin bleu")
                                jeton_poche -= skin_bleu_price
                                crown_poche -= 1000
                                place_pouvoir_in_inventaire(inventaire_items, 'skin bleu', 'Skin bleu')
                                shop_purchase_made = True
                        elif shop_skin_orange_button is not None and shop_skin_orange_button.collidepoint(mouse_pos):
                            # Acheter "Skin orange" pour 10000 pacoins et 1000 couronnes (réduit si "bon marché" équipé au niveau 1)
                            skin_orange_price = max(0, 10000 - price_reduction)
                            if "skin orange" not in pouvoir_items and jeton_poche >= skin_orange_price and crown_poche >= 1000:
                                pouvoir_items.append("skin orange")
                                jeton_poche -= skin_orange_price
                                crown_poche -= 1000
                                place_pouvoir_in_inventaire(inventaire_items, 'skin orange', 'Skin orange')
                                shop_purchase_made = True
                        elif shop_skin_rose_button is not None and shop_skin_rose_button.collidepoint(mouse_pos):
                            # Acheter "Skin rose" pour 10000 pacoins et 1000 couronnes (réduit si "bon marché" équipé au niveau 1)
                            skin_rose_price = max(0, 10000 - price_reduction)
                            if "skin rose" not in pouvoir_items and jeton_poche >= skin_rose_price and crown_poche >= 1000:
                                pouvoir_items.append("skin rose")
                                jeton_poche -= skin_rose_price
                                crown_poche -= 1000
                                place_pouvoir_in_inventaire(inventaire_items, 'skin rose', 'Skin rose')
                                shop_purchase_made = True
                        elif shop_skin_rouge_button is not None and shop_skin_rouge_button.collidepoint(mouse_pos):
                            # Acheter "Skin rouge" pour 10000 pacoins et 1000 couronnes (réduit si "bon marché" équipé au niveau 1)
                            skin_rouge_price = max(0, 10000 - price_reduction)
                            if "skin rouge" not in pouvoir_items and jeton_poche >= skin_rouge_price and crown_poche >= 1000:
                                pouvoir_items.append("skin rouge")
                                jeton_poche -= skin_rouge_price
                                crown_poche -= 1000
                                place_pouvoir_in_inventaire(inventaire_items, 'skin rouge', 'Skin rouge')
                                shop_purchase_made = True
                        elif shop_pas_indigestion_button is not None and shop_pas_indigestion_button.collidepoint(mouse_pos):
                            # Acheter "Pas d'indigestion" pour 5000 pacoins (réduit si "bon marché" équipé au niveau 1)
                            pas_indigestion_price = max(0, 5000 - price_reduction)
                            if "pas d'indigestion" not in pouvoir_items and jeton_poche >= pas_indigestion_price:
                                pouvoir_items.append("pas d'indigestion")
                                jeton_poche -= pas_indigestion_price
                                place_pouvoir_in_inventaire(inventaire_items, "pas d'indigestion", "Pas d'indigestion")
                                shop_purchase_made = True
                        else:
                            # Si on clique gauche ailleurs (pas sur un bouton), effacer la description
                            item_description = None

                        if shop_purchase_made:
                            play_game_sfx("ui_buy")
                        if shop_purchase_made and current_account_index is not None:
                            auto_save_account_data(
                                current_account_index, pouvoir_items, gadget_items, objet_items,
                                capacite_items, inventaire_items, jeton_poche, crown_poche,
                                bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                login_streak, last_login_date, streak_claimed_milestones, game_character,
                                owned_skins, owned_accessories, equipped_accessories,
                            )
                    elif current_state == SHOP_CAPACITE:
                        shop_purchase_made = False
                        # Les boutons sont retournés par draw_shop_capacite
                        if shop_capacite_retour_button is not None and shop_capacite_retour_button.collidepoint(mouse_pos):
                            current_state = SHOP
                            item_description = None  # Effacer la description quand on retourne
                        elif shop_bon_marche_button is not None and shop_bon_marche_button.collidepoint(mouse_pos):
                            # Acheter "Bon marché" pour 5000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            bon_marche_count = capacite_items.count("bon marché")
                            # Calculer la réduction de prix selon le niveau de "bon marché" (pour le prix d'achat lui-même)
                            bon_marche_level_for_price = bon_marche_count
                            price_reduction_for_bon_marche = bon_marche_level_for_price * 5
                            if bon_marche_ameliore and bon_marche_level_for_price > 0:
                                price_reduction_for_bon_marche *= 2
                            bon_marche_price = max(0, 5000 - price_reduction_for_bon_marche)  # Prix réduit si "bon marché" est déjà équipé
                            if bon_marche_count < CAPACITE_MAX_LEVEL.get("bon marché", 10) and jeton_poche >= bon_marche_price:
                                capacite_items.append("bon marché")
                                jeton_poche -= bon_marche_price
                                shop_purchase_made = True
                        elif shop_gadget_button is not None and shop_gadget_button.collidepoint(mouse_pos):
                            # Acheter "Gadget" pour 10000 pacoins et 1000 couronnes (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            gadget_count = capacite_items.count("gadget")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            gadget_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
                            if gadget_count < CAPACITE_MAX_LEVEL.get("gadget", 10) and jeton_poche >= gadget_price and crown_poche >= 1000:
                                capacite_items.append("gadget")
                                jeton_poche -= gadget_price
                                crown_poche -= 1000
                                shop_purchase_made = True
                        elif shop_pacgum_button is not None and shop_pacgum_button.collidepoint(mouse_pos):
                            # Acheter "Orbe+" pour 4000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            pacgum_count = capacite_items.count("pacgum")
                            if pacgum_count < CAPACITE_MAX_LEVEL.get("pacgum", 10) and jeton_poche >= 4000:
                                capacite_items.append("pacgum")
                                jeton_poche -= 4000
                                shop_purchase_made = True
                        elif shop_indigestion_button is not None and shop_indigestion_button.collidepoint(mouse_pos):
                            # Acheter "Indigestion" pour 3500 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            indigestion_count = capacite_items.count("indigestion")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            indigestion_price = max(0, 3500 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if indigestion_count < CAPACITE_MAX_LEVEL.get("indigestion", 10) and jeton_poche >= indigestion_price:
                                capacite_items.append("indigestion")
                                jeton_poche -= indigestion_price
                                shop_purchase_made = True
                        elif shop_gel_button is not None and shop_gel_button.collidepoint(mouse_pos):
                            # Acheter "Gel" pour 5000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            gel_count = capacite_items.count("gel")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            gel_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if gel_count < CAPACITE_MAX_LEVEL.get("gel", 10) and jeton_poche >= gel_price:
                                capacite_items.append("gel")
                                jeton_poche -= gel_price
                                shop_purchase_made = True
                        elif shop_lunette_button is not None and shop_lunette_button.collidepoint(mouse_pos):
                            # Acheter "Lunette" pour 10000 pacoins et 10000 couronnes (peut être acheté jusqu'à 2 fois, fusionne en un objet plus puissant)
                            lunette_count = capacite_items.count("lunette")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            lunette_price = max(0, 10000 - price_reduction)  # Prix réduit si "bon marché" est équipé (seulement pour les pacoins)
                            lunette_crown_price = 10000  # Prix en couronnes (non affecté par "bon marché")
                            if lunette_count < CAPACITE_MAX_LEVEL.get("lunette", 2) and jeton_poche >= lunette_price and crown_poche >= lunette_crown_price:
                                capacite_items.append("lunette")
                                jeton_poche -= lunette_price
                                crown_poche -= lunette_crown_price
                                shop_purchase_made = True
                        elif shop_invincibilite_button is not None and shop_invincibilite_button.collidepoint(mouse_pos):
                            # Acheter "Invincibilité" pour 5000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            invincibilite_count = capacite_items.count("invincibilité")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            invincibilite_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if invincibilite_count < CAPACITE_MAX_LEVEL.get("invincibilité", 10) and jeton_poche >= invincibilite_price:
                                capacite_items.append("invincibilité")
                                jeton_poche -= invincibilite_price
                                shop_purchase_made = True
                        elif shop_piquant_button is not None and shop_piquant_button.collidepoint(mouse_pos):
                            # Acheter "Piquant" pour 5000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            piquant_count = capacite_items.count("piquant")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            piquant_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if piquant_count < CAPACITE_MAX_LEVEL.get("piquant", 10) and jeton_poche >= piquant_price:
                                capacite_items.append("piquant")
                                jeton_poche -= piquant_price
                                shop_purchase_made = True
                        elif shop_bon_vue_button is not None and shop_bon_vue_button.collidepoint(mouse_pos):
                            # Acheter "Bonne vue" pour 5000 pacoins (peut être acheté jusqu'à 10 fois, fusionne en un objet plus puissant)
                            bon_vue_count = capacite_items.count("bonne vue")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            bon_vue_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if bon_vue_count < CAPACITE_MAX_LEVEL.get("bonne vue", 10) and jeton_poche >= bon_vue_price:
                                capacite_items.append("bonne vue")
                                jeton_poche -= bon_vue_price
                                shop_purchase_made = True
                        elif shop_bonbe_button is not None and shop_bonbe_button.collidepoint(mouse_pos):
                            # Acheter "Bombe" pour 5000 pacoins (peut être acheté jusqu'à 3 fois, fusionne en un objet plus puissant)
                            bonbe_count = capacite_items.count("bonbe")
                            # Calculer la réduction de prix selon le niveau de "bon marché"
                            bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                            price_reduction = bon_marche_level * 5
                            if bon_marche_ameliore and bon_marche_level > 0:
                                price_reduction *= 2
                            bonbe_price = max(0, 5000 - price_reduction)  # Prix réduit si "bon marché" est équipé
                            if bonbe_count < CAPACITE_MAX_LEVEL.get("bonbe", 3) and jeton_poche >= bonbe_price:
                                capacite_items.append("bonbe")
                                jeton_poche -= bonbe_price
                                shop_purchase_made = True
                        elif shop_ameliorer_button is not None and shop_ameliorer_button.collidepoint(mouse_pos):
                            # Améliorer "Bon marché" pour 1 couronne (fonctionne aussi au niveau 2)
                            if "bon marché" in capacite_items and not bon_marche_ameliore and crown_poche >= 1:
                                bon_marche_ameliore = True
                                crown_poche -= 1
                                shop_purchase_made = True
                        else:
                            # Si on clique gauche ailleurs (pas sur un bouton), effacer la description
                            item_description = None

                        if shop_purchase_made:
                            play_game_sfx("ui_buy")
                        if shop_purchase_made and current_account_index is not None:
                            auto_save_account_data(
                                current_account_index, pouvoir_items, gadget_items, objet_items,
                                capacite_items, inventaire_items, jeton_poche, crown_poche,
                                bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                login_streak, last_login_date, streak_claimed_milestones, game_character,
                                owned_skins, owned_accessories, equipped_accessories,
                            )
                    elif current_state == SHOP_OBJET:
                        shop_purchase_made = False
                        # Vérifier si "bon marché" est équipé et si on est au niveau 1 ou 2 (si amélioré)
                        # Calculer la réduction selon le niveau de "bon marché"
                        bon_marche_level = capacite_items.count("bon marché") if capacite_items else 0
                        price_reduction = bon_marche_level * 5
                        if bon_marche_ameliore and bon_marche_level > 0:
                            price_reduction *= 2
                        
                        # Les boutons sont retournés par draw_shop_objet
                        if shop_objet_retour_button is not None and shop_objet_retour_button.collidepoint(mouse_pos):
                            current_state = SHOP
                            item_description = None  # Effacer la description quand on retourne
                        elif shop_piece_mythique_button is not None and shop_piece_mythique_button.collidepoint(mouse_pos):
                            # Acheter "Pièce mythique" pour 10000 pacoins et 50 couronnes (réduit si "bon marché" est équipé)
                            piece_mythique_price = max(0, 10000 - price_reduction)
                            if "pièce mythique" not in objet_items and jeton_poche >= piece_mythique_price and crown_poche >= 50:
                                objet_items.append("pièce mythique")
                                jeton_poche -= piece_mythique_price
                                crown_poche -= 50
                                place_objet_in_inventaire(inventaire_items, 'pièce mythique', 'Pièce mythique')
                                shop_purchase_made = True
                        elif shop_grosse_armure_button is not None and shop_grosse_armure_button.collidepoint(mouse_pos):
                            # Acheter "Grosse armure" pour 500 pacoins (réduit si "bon marché" est équipé)
                            grosse_armure_price = max(0, 500 - price_reduction)
                            # Permettre d'acheter une seule grosse armure
                            if "grosse armure" not in objet_items and jeton_poche >= grosse_armure_price:
                                objet_items.append("grosse armure")
                                jeton_poche -= grosse_armure_price
                                place_objet_in_inventaire(inventaire_items, 'grosse armure', 'Grosse armure')
                                shop_purchase_made = True
                        elif shop_armure_fer_button is not None and shop_armure_fer_button.collidepoint(mouse_pos):
                            # Acheter "Armure de fer" pour 500 pacoins (réduit si "bon marché" est équipé)
                            armure_fer_price = max(0, 500 - price_reduction)
                            # Permettre d'acheter une seule armure de fer
                            if "armure de fer" not in objet_items and jeton_poche >= armure_fer_price:
                                objet_items.append("armure de fer")
                                jeton_poche -= armure_fer_price
                                place_objet_in_inventaire(inventaire_items, 'armure de fer', 'Armure de fer')
                                shop_purchase_made = True
                        elif shop_flamme_button is not None and shop_flamme_button.collidepoint(mouse_pos):
                            # Acheter "Flamme" pour 2000 pacoins (réduit si "bon marché" est équipé)
                            flamme_price = max(0, 2000 - price_reduction)
                            # Permettre d'acheter une seule flamme
                            if "flamme" not in objet_items and jeton_poche >= flamme_price:
                                objet_items.append("flamme")
                                jeton_poche -= flamme_price
                                place_objet_in_inventaire(inventaire_items, 'flamme', 'Flamme')
                                shop_purchase_made = True
                        elif shop_givre_button is not None and shop_givre_button.collidepoint(mouse_pos):
                            # Acheter "Givre" pour 3000 pacoins (réduit si "bon marché" est équipé)
                            givre_price = max(0, 3000 - price_reduction)
                            # Permettre d'acheter un seul givre
                            if "givre" not in objet_items and jeton_poche >= givre_price:
                                objet_items.append("givre")
                                jeton_poche -= givre_price
                                place_objet_in_inventaire(inventaire_items, 'givre', 'Givre')
                                shop_purchase_made = True
                        elif shop_infra_rouge_button is not None and shop_infra_rouge_button.collidepoint(mouse_pos):
                            # Acheter "Infrarouge" pour 4000 pacoins (réduit si "bon marché" est équipé)
                            infra_rouge_price = max(0, 4000 - price_reduction)
                            # Permettre d'acheter un seul infra rouge
                            if "infra rouge" not in objet_items and jeton_poche >= infra_rouge_price:
                                objet_items.append("infra rouge")
                                jeton_poche -= infra_rouge_price
                                place_objet_in_inventaire(inventaire_items, 'infra rouge', 'Infrarouge')
                                shop_purchase_made = True
                        elif shop_bric_button is not None and shop_bric_button.collidepoint(mouse_pos):
                            # Acheter "Brique" pour 5000 pacoins (réduit si "bon marché" est équipé)
                            bric_price = max(0, 5000 - price_reduction)
                            # Permettre d'acheter un seul bric
                            if "bric" not in objet_items and jeton_poche >= bric_price:
                                objet_items.append("bric")
                                jeton_poche -= bric_price
                                place_objet_in_inventaire(inventaire_items, 'bric', 'Brique')
                                shop_purchase_made = True
                        elif shop_coffre_fort_button is not None and shop_coffre_fort_button.collidepoint(mouse_pos):
                            # Acheter "Coffre-fort" pour 10000 pacoins (réduit si "bon marché" est équipé)
                            coffre_fort_price = max(0, 10000 - price_reduction)
                            # Permettre d'acheter un seul coffre fort
                            if "coffre fort" not in objet_items and jeton_poche >= coffre_fort_price:
                                objet_items.append("coffre fort")
                                jeton_poche -= coffre_fort_price
                                place_objet_in_inventaire(inventaire_items, 'coffre fort', 'Coffre-fort')
                                shop_purchase_made = True
                        elif shop_coffre_tresor_button is not None and shop_coffre_tresor_button.collidepoint(mouse_pos):
                            # Acheter "Coffre au trésor" pour 15000 pacoins (réduit si "bon marché" est équipé)
                            coffre_tresor_price = max(0, 15000 - price_reduction)
                            # Permettre d'acheter un seul coffre au trésor
                            if "coffre au trésor" not in objet_items and jeton_poche >= coffre_tresor_price:
                                objet_items.append("coffre au trésor")
                                jeton_poche -= coffre_tresor_price
                                place_objet_in_inventaire(inventaire_items, 'coffre au trésor', 'Coffre au trésor')
                                shop_purchase_made = True
                        elif shop_double_gadget_button is not None and shop_double_gadget_button.collidepoint(mouse_pos):
                            # Acheter "Double gadget" pour 8000 pacoins (réduit si "bon marché" est équipé)
                            double_gadget_price = max(0, 8000 - price_reduction)
                            # Permettre d'acheter un seul double gadget
                            if "double gadget" not in objet_items and jeton_poche >= double_gadget_price:
                                objet_items.append("double gadget")
                                jeton_poche -= double_gadget_price
                                place_objet_in_inventaire(inventaire_items, 'double gadget', 'Double gadget')
                                shop_purchase_made = True
                        else:
                            # Si on clique gauche ailleurs (pas sur un bouton), effacer la description
                            item_description = None

                        if shop_purchase_made:
                            play_game_sfx("ui_buy")
                        if shop_purchase_made and current_account_index is not None:
                            auto_save_account_data(
                                current_account_index, pouvoir_items, gadget_items, objet_items,
                                capacite_items, inventaire_items, jeton_poche, crown_poche,
                                bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                login_streak, last_login_date, streak_claimed_milestones, game_character,
                                owned_skins, owned_accessories, equipped_accessories,
                            )
                    elif current_state == DIFFICULTY:
                        # Les boutons sont retournés par draw_difficulty
                        after_difficulty = INVENTAIRE if inventaire_before_game else MENU
                        if retour_button.collidepoint(mouse_pos):
                            current_state = after_difficulty
                        elif button1.collidepoint(mouse_pos):
                            difficulty = "facile"
                            current_state = after_difficulty
                        elif button2.collidepoint(mouse_pos):
                            difficulty = "moyen"
                            current_state = after_difficulty
                        elif button3.collidepoint(mouse_pos):
                            difficulty = "difficile"
                            current_state = after_difficulty
                        elif button4.collidepoint(mouse_pos):
                            difficulty = "hardcore"
                            current_state = after_difficulty
                    elif current_state == POCHE:
                        retour_button = pygame.Rect(10, 10, 100, 40)
                        if retour_button.collidepoint(mouse_pos):
                            current_state = MENU
                    elif current_state == BOUTIQUE:
                        # Gestion des clics dans la boutique
                        if boutique_retour_button is not None and boutique_retour_button.collidepoint(mouse_pos):
                            current_state = SHOP
                        elif boutique_exchange1_button is not None and boutique_exchange1_button.collidepoint(mouse_pos):
                            # Échange 1: 500 pacoins → 1 couronne
                            if jeton_poche >= 500:
                                jeton_poche -= 500
                                crown_poche += 1
                                if current_account_index is not None:
                                    auto_save_account_data(
                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                        login_streak, last_login_date, streak_claimed_milestones, game_character,
                                        owned_skins, owned_accessories, equipped_accessories,
                                    )
                        elif boutique_exchange2_button is not None and boutique_exchange2_button.collidepoint(mouse_pos):
                            # Échange 2: 1 couronne → 500 pacoins
                            if crown_poche >= 1:
                                crown_poche -= 1
                                jeton_poche += 500
                                if current_account_index is not None:
                                    auto_save_account_data(
                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                        login_streak, last_login_date, streak_claimed_milestones, game_character,
                                        owned_skins, owned_accessories, equipped_accessories,
                                    )
                        elif boutique_exchange3_button is not None and boutique_exchange3_button.collidepoint(mouse_pos):
                            # Échange 3: 10 gemmes → 10 couronnes
                            if gemme_poche >= 10:
                                gemme_poche -= 10
                                crown_poche += 10
                                if current_account_index is not None:
                                    auto_save_account_data(
                                        current_account_index, pouvoir_items, gadget_items, objet_items,
                                        capacite_items, inventaire_items, jeton_poche, crown_poche,
                                        bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                        gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                        used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                        login_streak, last_login_date, streak_claimed_milestones, game_character,
                                        owned_skins, owned_accessories, equipped_accessories,
                                    )
                    elif current_state == VENTE:
                        vente_retour_button = pygame.Rect(10, 10, 100, 40)
                        vente_sell_prices = get_vente_sell_prices(capacite_items, bon_marche_ameliore)
                        sell_entries = build_vente_entries(inventaire_items, capacite_items)
                        start_y = 220
                        item_height = 35
                        item_spacing = 3
                        items_per_column = 12
                        column_width = WINDOW_WIDTH // 2 - 20
                        column_x1 = 20
                        column_x2 = WINDOW_WIDTH // 2 + 10
                        vente_item_rects = {}
                        entry_by_key = {}
                        for idx, entry in enumerate(sell_entries):
                            if idx < items_per_column:
                                x_pos = column_x1
                                y_pos = start_y + idx * (item_height + item_spacing) - vente_scroll_offset
                            else:
                                x_pos = column_x2
                                y_pos = start_y + (idx - items_per_column) * (item_height + item_spacing) - vente_scroll_offset
                            item_rect = pygame.Rect(x_pos, y_pos, column_width - 40, item_height)
                            vente_item_rects[entry["key"]] = item_rect
                            entry_by_key[entry["key"]] = entry

                        if vente_retour_button.collidepoint(mouse_pos):
                            current_state = vente_return_state if vente_return_state in (SHOP, SKIN_MENU) else SHOP
                            vente_scroll_offset = 0
                        else:
                            for entry_key, item_rect in vente_item_rects.items():
                                if not item_rect.collidepoint(mouse_pos):
                                    continue
                                entry = entry_by_key.get(entry_key)
                                if not entry:
                                    break
                                item_type = entry["type"]
                                if item_type not in vente_sell_prices:
                                    break
                                pacoins_price, crowns_price = vente_sell_prices[item_type]
                                sold_ok = False
                                sold_pouvoir = False

                                if entry["kind"] == "capacite":
                                    sold_ok = sell_one_capacite_level(
                                        capacite_items, inventaire_items, item_type
                                    )
                                    if sold_ok and item_type == "bon marché" and "bon marché" not in capacite_items:
                                        bon_marche_ameliore = False
                                else:
                                    slot_name = entry["slot"]
                                    if slot_name in inventaire_items:
                                        del inventaire_items[slot_name]
                                        sold_pouvoir = item_type in SHOP_POUVOIR_ITEMS or item_type in pouvoir_items
                                        if item_type in pouvoir_items:
                                            pouvoir_items.remove(item_type)
                                        elif item_type in gadget_items:
                                            gadget_items.remove(item_type)
                                        elif item_type in objet_items:
                                            objet_items.remove(item_type)
                                        sold_ok = True

                                if sold_ok:
                                    jeton_poche += pacoins_price
                                    crown_poche += crowns_price
                                    if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                        accounts[current_account_index]['sold_item'] = True
                                        if sold_pouvoir:
                                            accounts[current_account_index]['sold_pouvoirs'] = int(
                                                accounts[current_account_index].get('sold_pouvoirs') or 0
                                            ) + 1
                                            if accounts[current_account_index]['sold_pouvoirs'] >= 5:
                                                unlock_trophy(TROPHY_EQUIP_PROS, "Vendeur de pouvoir")
                                    unlock_trophy(TROPHY_EQUIP_EQUIPE, "vendeur")
                                    if current_account_index is not None:
                                        auto_save_account_data(
                                            current_account_index, pouvoir_items, gadget_items, objet_items,
                                            capacite_items, inventaire_items, jeton_poche, crown_poche,
                                            bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                            gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                            used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                            login_streak, last_login_date, streak_claimed_milestones, game_character,
                                            owned_skins, owned_accessories, equipped_accessories,
                                        )
                                    reward_animations.append({
                                        'text': (
                                            f"+{pacoins_price}p"
                                            + (f" +{crowns_price}c" if crowns_price else "")
                                            + (" (−1 niv.)" if entry["kind"] == "capacite" else "")
                                        ),
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2,
                                        'color': (255, 160, 40),
                                        'timer': 0,
                                    })
                                break
                    elif current_state == INVENTAIRE:
                        if gameplay_tuto.active and gameplay_tuto.phase == "inv_commencer":
                            if gameplay_tuto.handle_skip_click(mouse_pos):
                                continue
                            if not (inventaire_before_game and inventaire_start_button is not None and inventaire_start_button.collidepoint(mouse_pos)):
                                continue
                            difficulty = "facile"
                        # Vérifier si on clique sur le bouton difficulté (inventaire avant partie)
                        if inventaire_before_game and inventaire_difficulty_button is not None and inventaire_difficulty_button.collidepoint(mouse_pos):
                            current_state = DIFFICULTY
                        # Vérifier si on clique sur le bouton commencer
                        elif inventaire_before_game and inventaire_start_button is not None and inventaire_start_button.collidepoint(mouse_pos):
                            if pending_play_mode == "ranked":
                                inventaire_before_game = False
                                item_description = None
                                ranked_show_ranks = False
                                start_ranked_arena()
                            elif pending_play_mode == "ghost":
                                if not is_ghost_mode_unlocked(accounts, current_account_index):
                                    current_state = PLAY_MODE_MENU
                                    continue
                                _trophy_n = 0
                                if current_account_index is not None and 0 <= current_account_index < len(accounts):
                                    _trophy_n = len(accounts[current_account_index].get("trophies") or [])
                                ghost_hunt = GhostHunt(
                                    game_character=game_character,
                                    accessories=equipped_accessories,
                                    theme=resolve_character_theme(character_theme, ranked_stats, _trophy_n),
                                    inventaire=inventaire_items,
                                    capacite=capacite_items,
                                    difficulty=difficulty or "moyen",
                                )
                                inventaire_before_game = False
                                item_description = None
                                current_state = GHOST_MODE
                            else:
                                # Démarrer la partie classique avec la difficulté choisie (normal par défaut)
                                if difficulty is None:
                                    difficulty = "moyen"
                                
                                (maze, pacman, ghosts, score, lives, last_bonus_score, game_over, won,
                                 ice_tiles, pacman_last_pos, vulnerable_timer, level_transition, level_transition_timer,
                                 respawn_timer, invincibility_timer, crown_timer, crown_count, jeton_count, last_ghost_time,
                                 fire_tiles, fire_active, fire_timer, gadget_cooldown, mort_cooldown, bombe_cooldown,
                                 bombe_active, pieges, portal1_pos, portal2_pos, portal_use_count, mur_pos, mur_use_count,
                                 gadget_use_count, has_indigestion, indigestion_timer) = start_game_with_difficulty(
                                    difficulty, inventaire_items, capacite_items, invincibilite_bonus, ghosts)
                                
                                is_adventure_mode = False
                                is_creative_mode = False
                                is_ranked_mode = False
                                level = 1
                                
                                game_needs_reset = False
                                if not game_initialized:
                                    game_initialized = True
                                current_state = GAME
                                inventaire_before_game = False
                                item_description = None
                                note_solo_play("classic")
                                gameplay_tuto.on_game_started(game_settings.get("controls"))
                        # Vérifier si on clique sur le bouton retour
                        elif inventaire_retour_button is not None and inventaire_retour_button.collidepoint(mouse_pos):
                            if inventaire_before_game and pending_play_mode == "ranked":
                                current_state = RANKED_MENU
                            elif inventaire_before_game:
                                current_state = PLAY_MODE_MENU
                            else:
                                current_state = MENU
                            inventaire_before_game = False
                            item_description = None
                        # Vérifier si on clique sur un slot pour sélectionner un item
                        elif inventaire_slots is not None:
                            # Si on clique gauche ailleurs (pas sur un slot), effacer la description
                            clicked_on_slot = False
                            for slot_name, slot_rect in inventaire_slots.items():
                                if slot_name != 'retour' and slot_name != 'commencer' and slot_rect.collidepoint(mouse_pos):
                                    clicked_on_slot = True
                                    if slot_name.startswith('capview_'):
                                        item_description = get_item_description(slot_name[8:], capacite_items)
                                        selected_item = None
                                        break
                                    # Si on clique sur un slot qui contient un item, le sélectionner ou désélectionner
                                    if slot_name in inventaire_items:
                                        # Si l'item est déjà sélectionné et qu'on reclique dessus, annuler la sélection
                                        if selected_item is not None and selected_item[0] == slot_name:
                                            selected_item = None
                                        else:
                                            selected_item = (slot_name, inventaire_items[slot_name])
                                    # Si on a un item sélectionné et qu'on clique sur un slot vide, le déplacer
                                    elif selected_item is not None:
                                        old_slot, item_data = selected_item
                                        # Vérifier si c'est la longue vue, double longue vue, puenteur, bon goût, pas d'indigestion, skin bleu, skin orange, skin rose ou skin rouge et si le slot de destination est valide
                                        if item_data.get('type') == 'longue vue' or item_data.get('type') == 'double longue vue' or item_data.get('type') == 'puenteur' or item_data.get('type') == 'bon goût' or item_data.get('type') == 'pas d\'indigestion' or item_data.get('type') == 'skin bleu' or item_data.get('type') == 'skin orange' or item_data.get('type') == 'skin rose' or item_data.get('type') == 'skin rouge':
                                            # La longue vue, double longue vue, puenteur, bon goût, pas d'indigestion ne peuvent aller que dans le cadrillage (grid_*) ou le slot pouvoir
                                            if slot_name.startswith('grid_') or slot_name == 'pouvoir':
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') in SHOP_CAPACITE_ITEMS:
                                            # Les capacités ne s'équipent plus dans l'inventaire
                                            selected_item = None
                                        elif item_data.get('type') in gadget_items:
                                            # Les gadgets peuvent aller dans le slot gadget ou dans la grille d'inventaire
                                            if slot_name == 'gadget' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'lave':
                                            # "lave" peut aller dans le slot gadget ou dans la grille d'inventaire (même s'il est dans objet_items)
                                            if slot_name == 'gadget' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'pièce mythique':
                                            # La pièce mythique peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'grosse armure':
                                            # La grosse armure peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'armure de fer':
                                            # L'armure de fer peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'flamme':
                                            # La flamme peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'givre':
                                            # Le givre peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'infra rouge':
                                            # L'infra rouge peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'bric':
                                            # Le bric peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'coffre fort':
                                            # Le coffre fort peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'coffre au trésor':
                                            # Le coffre au trésor peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        elif item_data.get('type') == 'double gadget':
                                            # Le double gadget peut aller dans les slots objet (objet0, objet1, objet2) ou dans la grille d'inventaire
                                            if slot_name == 'objet0' or slot_name == 'objet1' or slot_name == 'objet2' or slot_name.startswith('grid_'):
                                                inventaire_items[slot_name] = item_data
                                                if old_slot in inventaire_items:
                                                    del inventaire_items[old_slot]
                                                selected_item = None
                                            # Sinon, ne pas déplacer (rester sélectionné)
                                        else:
                                            # Pour les autres items, permettre le déplacement normal
                                            inventaire_items[slot_name] = item_data
                                            if old_slot in inventaire_items:
                                                del inventaire_items[old_slot]
                                            selected_item = None
                                    break
                            # Si on clique gauche ailleurs (pas sur un slot), effacer la description
                            if not clicked_on_slot:
                                item_description = None
                    elif current_state == GAME:
                        tuto_action = gameplay_tuto.handle_game_click(mouse_pos, retour_button=game_retour_button)
                        if tuto_action is not None:
                            if tuto_action == "consumed_grace":
                                invincibility_timer = max(invincibility_timer, 15)
                            elif tuto_action == "to_menu_tour":
                                if current_account_index is not None:
                                    save_game_data_for_account(
                                        current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                        inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                        battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                        battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                        last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                        game_character, owned_skins, owned_accessories, equipped_accessories,
                                    )
                                game_needs_reset = True
                                is_creative_mode = False
                                current_state = MENU
                            continue
                        # Bouton retour dans le jeu
                        if game_retour_button is not None and game_retour_button.collidepoint(mouse_pos):
                            gameplay_tuto.stop()
                            if is_ranked_mode:
                                finish_ranked_match(False)
                            else:
                                # Sauvegarder les données du compte actuel avant de quitter
                                if current_account_index is not None:
                                    save_game_data_for_account(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus)
                                game_needs_reset = True  # Marquer que la partie doit être réinitialisée au retour
                                if is_creative_mode:
                                    leave_creative_gameplay(show_win_message=bool(won))
                                else:
                                    is_creative_mode = False
                                    current_state = MENU  # Retourner au menu principal
                        elif (
                            game_gadget_button is not None and game_gadget_button.collidepoint(mouse_pos)
                        ) or not should_use_joystick(game_settings):
                            # Bouton gadget (droite) ou clic libre hors mode joystick
                            equipped_gadget = get_equipped_gadget(inventaire_items)
                            if equipped_gadget:
                                gadget_type = equipped_gadget.get('type')
                                # Vérifier si "double gadget" est équipé
                                has_double_gadget = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'double gadget') or
                                                    ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'double gadget') or
                                                    ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'double gadget'))
                                # Vérifier le temps de recharge approprié selon le gadget
                                if gadget_type == 'mort':
                                    can_activate = (mort_cooldown == 0)
                                elif gadget_type == 'bombe téléguidée':
                                    can_activate = (bombe_cooldown == 0)
                                else:
                                    can_activate = (gadget_cooldown == 0)
                                
                                if can_activate:
                                    std_gadget_cd = calculate_gadget_cooldown_duration(
                                        GADGET_COOLDOWN_DURATION, capacite_items
                                    )
                                    std_mort_cd = calculate_gadget_cooldown_duration(
                                        MORT_COOLDOWN_DURATION, capacite_items
                                    )
                                    std_bombe_cd = calculate_gadget_cooldown_duration(
                                        BOMBE_COOLDOWN_DURATION, capacite_items
                                    )
                                    if gadget_type == 'lave' and not fire_active:
                                        # Activer la lave (durée calculée selon si "flamme" est équipé)
                                        play_game_sfx("fire_whoosh")
                                        fire_active = True
                                        fire_timer = calculate_fire_duration(inventaire_items, FIRE_DURATION)
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                gadget_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                        else:
                                            gadget_cooldown = std_gadget_cd
                                            gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'feu' and not fire_active:
                                        # Activer le feu (durée calculée selon si "flamme" est équipé)
                                        play_game_sfx("fire_whoosh")
                                        fire_active = True
                                        fire_timer = calculate_fire_duration(inventaire_items, FIRE_DURATION)
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                gadget_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                        else:
                                            gadget_cooldown = std_gadget_cd
                                            gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'explosion':
                                        # Activer l'explosion : tuer tous les fantômes (sans donner de couronnes)
                                        play_game_sfx("explosion")
                                        for ghost in ghosts:
                                            # Ne tuer que les fantômes normaux (pas inoffensifs, pas déjà disparus)
                                            if not ghost.harmless and not ghost_is_out(ghost):
                                                despawn_ghost_at_death(ghost)
                                                # Ajouter des points mais pas de couronnes
                                                score += 300
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                gadget_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                        else:
                                            gadget_cooldown = std_gadget_cd
                                            gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'tir':
                                        # Tir vers le fantôme le plus proche (traverse les murs) ;
                                        # le fantôme ne meurt que lorsque le projectile le touche
                                        target_ghost = find_nearest_tir_target(pacman, ghosts)
                                        if target_ghost is not None:
                                            play_game_sfx("laser_shot")
                                            push_tir_fx(tir_fx, pacman, target_ghost)
                                        
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                gadget_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                        else:
                                            gadget_cooldown = std_gadget_cd
                                            gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'vision x':
                                        # Activer Vision X : faire disparaître tous les fantômes d'indigestion
                                        play_game_sfx("vision_x")
                                        activate_vision_x(ghosts)
                                        vision_cd = calculate_vision_x_cooldown(
                                            60 * BASE_FPS, capacite_items, inventaire_items
                                        )
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                gadget_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale avec réductions
                                                gadget_cooldown = vision_cd
                                                gadget_cooldown_max = vision_cd or GADGET_COOLDOWN_DURATION
                                        else:
                                            gadget_cooldown = vision_cd
                                            gadget_cooldown_max = vision_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'mort':
                                        # Activer Mort : tuer définitivement le fantôme le plus proche de Pacman (peu importe la direction)
                                        # Trouver le fantôme le plus proche de Pacman
                                        target_ghost = None
                                        min_distance = float('inf')
                                        for ghost in ghosts:
                                            # Ne tuer que les fantômes normaux (pas inoffensifs, pas déjà disparus)
                                            if not ghost.harmless and not ghost_is_out(ghost):
                                                # Calculer la distance de Manhattan entre Pacman et le fantôme
                                                distance = abs(ghost.x - pacman.x) + abs(ghost.y - pacman.y)
                                                if distance < min_distance:
                                                    min_distance = distance
                                                    target_ghost = ghost
                                        
                                        # Tuer définitivement le fantôme ciblé (le retirer de la liste)
                                        if target_ghost is not None:
                                            play_game_sfx("ghost_death_instant")
                                            # En mode aventure, supprimer le fantôme définitivement (pas de réapparition)
                                            ghosts.remove(target_ghost)
                                            # Ajouter des points mais pas de couronnes
                                            score += 300
                                        
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                mort_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                mort_cooldown = std_mort_cd
                                                mort_cooldown_max = std_mort_cd or MORT_COOLDOWN_DURATION
                                        else:
                                            mort_cooldown = std_mort_cd
                                            mort_cooldown_max = std_mort_cd or MORT_COOLDOWN_DURATION
                                    elif gadget_type == 'bombe téléguidée' and not bombe_active:
                                        # Activer la bombe téléguidée : arrêter Pacman et créer une bombe
                                        play_game_sfx("bomb_arm")
                                        bombe_active = True
                                        bombe_x = pacman.x
                                        bombe_y = pacman.y
                                        bombe_timer = BOMBE_EXPLOSION_DELAY  # 10 secondes
                                        pacman_frozen = True  # Geler Pacman
                                        # Arrêter Pacman
                                        pacman.direction = (0, 0)
                                        pacman.next_direction = (0, 0)
                                        # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                        if has_double_gadget:
                                            gadget_use_count += 1
                                            if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                bombe_cooldown = 0
                                            else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                bombe_cooldown = std_bombe_cd
                                                bombe_cooldown_max = std_bombe_cd or BOMBE_COOLDOWN_DURATION
                                        else:
                                            bombe_cooldown = std_bombe_cd
                                            bombe_cooldown_max = std_bombe_cd or BOMBE_COOLDOWN_DURATION
                                    elif gadget_type == 'piège':
                                        # Activer le piège : poser un piège à la position de Pacman
                                        # Vérifier que la position n'est pas un mur
                                        if 0 <= pacman.y < GRID_HEIGHT and 0 <= pacman.x < GRID_WIDTH:
                                            if maze[pacman.y][pacman.x] != 1:  # Pas un mur
                                                # Poser le piège à la position de Pacman
                                                pieges[(pacman.x, pacman.y)] = True
                                                play_game_sfx("trap_place")
                                                # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                                if has_double_gadget:
                                                    gadget_use_count += 1
                                                    if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                        gadget_cooldown = 0
                                                    else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                        gadget_cooldown = std_gadget_cd
                                                        gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                                else:
                                                    gadget_cooldown = std_gadget_cd
                                                    gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'tp':
                                        # Téléporte à la case la plus sûre (loin des fantômes, pacgomme si elle l'est aussi)
                                        dest = best_tp_destination(maze, pacman, ghosts, fire_tiles)
                                        if dest is not None:
                                            pacman.x, pacman.y = dest
                                            play_game_sfx("portal_enter")
                                            if has_double_gadget:
                                                gadget_use_count += 1
                                                if gadget_use_count % 2 == 1:
                                                    gadget_cooldown = 0
                                                else:
                                                    gadget_cooldown = std_gadget_cd
                                                    gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                            else:
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'portail':
                                        # Activer Portail : cycle de 3 utilisations
                                        # Vérifier que la position de Pacman n'est pas un mur
                                        if 0 <= pacman.y < GRID_HEIGHT and 0 <= pacman.x < GRID_WIDTH:
                                            if maze[pacman.y][pacman.x] != 1:  # Pas un mur
                                                if portal_use_count == 0:
                                                    # 1ère utilisation : poser le premier portail
                                                    portal1_pos = (pacman.x, pacman.y)
                                                    portal_use_count = 1
                                                    play_game_sfx("portal_appear")
                                                elif portal_use_count == 1:
                                                    # 2ème utilisation : poser le deuxième portail
                                                    portal2_pos = (pacman.x, pacman.y)
                                                    portal_use_count = 2
                                                    play_game_sfx("portal_appear")
                                                elif portal_use_count == 2:
                                                    # 3ème utilisation : enlever les portails
                                                    portal1_pos = None
                                                    portal2_pos = None
                                                    portal_use_count = 0
                                                    play_game_sfx("ui_back")
                                                # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                                if has_double_gadget:
                                                    gadget_use_count += 1
                                                    if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                        gadget_cooldown = 0
                                                    else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                        gadget_cooldown = std_gadget_cd
                                                        gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                                else:
                                                    gadget_cooldown = std_gadget_cd
                                                    gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                    elif gadget_type == 'mur':
                                        # Vérifier si "bric" est équipé
                                        has_bric = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'bric') or
                                                   ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'bric') or
                                                   ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'bric'))
                                        
                                        # Vérifier que la position de Pacman est valide
                                        if 0 <= pacman.y < GRID_HEIGHT and 0 <= pacman.x < GRID_WIDTH:
                                            if has_bric:
                                                # Cycle de 3 utilisations avec "bric"
                                                if mur_use_count == 0:
                                                    # 1ère utilisation : créer un mur (si ce n'est pas déjà un mur)
                                                    if maze[pacman.y][pacman.x] != 1:  # Pas déjà un mur
                                                        maze[pacman.y][pacman.x] = 1  # Créer le mur
                                                        update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                                                        play_game_sfx("wall_place")
                                                        # Convertir mur_pos en liste si nécessaire
                                                        if mur_pos is None:
                                                            mur_pos = []
                                                        elif isinstance(mur_pos, tuple):
                                                            mur_pos = [mur_pos]
                                                        mur_pos.append((pacman.x, pacman.y))
                                                        mur_use_count = 1
                                                elif mur_use_count == 1:
                                                    # 2ème utilisation : créer un deuxième mur (si ce n'est pas déjà un mur)
                                                    if maze[pacman.y][pacman.x] != 1:  # Pas déjà un mur
                                                        maze[pacman.y][pacman.x] = 1  # Créer le mur
                                                        update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                                                        if isinstance(mur_pos, tuple):
                                                            mur_pos = [mur_pos]
                                                        elif mur_pos is None:
                                                            mur_pos = []
                                                        mur_pos.append((pacman.x, pacman.y))
                                                        mur_use_count = 2
                                                elif mur_use_count == 2:
                                                    # 3ème utilisation : enlever tous les murs créés
                                                    if isinstance(mur_pos, list):
                                                        for mur_x, mur_y in mur_pos:
                                                            if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                                                maze[mur_y][mur_x] = 0  # Enlever le mur (remettre en chemin)
                                                                update_maze_cell_display(maze, mur_x, mur_y, is_adventure_mode)
                                                    elif isinstance(mur_pos, tuple):
                                                        mur_x, mur_y = mur_pos
                                                        if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                                            maze[mur_y][mur_x] = 0  # Enlever le mur (remettre en chemin)
                                                            update_maze_cell_display(maze, mur_x, mur_y, is_adventure_mode)
                                                    mur_pos = None
                                                    mur_use_count = 0
                                            else:
                                                # Cycle de 2 utilisations sans "bric" (comportement original)
                                                if mur_use_count == 0:
                                                    # 1ère utilisation : créer un mur (si ce n'est pas déjà un mur)
                                                    if maze[pacman.y][pacman.x] != 1:  # Pas déjà un mur
                                                        maze[pacman.y][pacman.x] = 1  # Créer le mur
                                                        update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                                                        play_game_sfx("wall_place")
                                                        mur_pos = (pacman.x, pacman.y)
                                                        mur_use_count = 1
                                                elif mur_use_count == 1:
                                                    # 2ème utilisation : enlever le mur créé
                                                    if mur_pos is not None:
                                                        if isinstance(mur_pos, list):
                                                            # Si c'est une liste (cas avec bric précédemment), enlever tous les murs
                                                            for mur_x, mur_y in mur_pos:
                                                                if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                                                    maze[mur_y][mur_x] = 0
                                                                    update_maze_cell_display(maze, mur_x, mur_y, is_adventure_mode)
                                                        else:
                                                            # Si c'est un tuple (comportement normal)
                                                            mur_x, mur_y = mur_pos
                                                            if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                                                maze[mur_y][mur_x] = 0  # Enlever le mur (remettre en chemin)
                                                                update_maze_cell_display(maze, mur_x, mur_y, is_adventure_mode)
                                                        mur_pos = None
                                                        mur_use_count = 0
                                            # Gérer le temps de recharge avec "double gadget" (alternance recharge instantanée/normale)
                                            if has_double_gadget:
                                                gadget_use_count += 1
                                                if gadget_use_count % 2 == 1:  # Utilisation impaire (1, 3, 5...) : recharge instantanée
                                                    gadget_cooldown = 0
                                                else:  # Utilisation paire (2, 4, 6...) : recharge normale
                                                    gadget_cooldown = std_gadget_cd
                                                    gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                                            else:
                                                gadget_cooldown = std_gadget_cd
                                                gadget_cooldown_max = std_gadget_cd or GADGET_COOLDOWN_DURATION
                elif event.button == 3:  # Clic droit
                    if current_state == START_MENU and account_tuto_on and delete_confirmation_step == 0:
                        continue
                    if current_state == START_MENU and delete_confirmation_step == 0:
                        # Clic droit sur un compte : modifier fond / avatar / nom
                        mouse_pos = event.pos
                        for entry in start_profile_rects:
                            if start_menu_profile_hit(entry, mouse_pos):
                                account_idx = entry[2]
                                if 0 <= account_idx < len(accounts):
                                    clear_reward_animations(reward_animations, achievement_toasts)
                                    account = accounts[account_idx]
                                    current_account_index = account_idx
                                    player_name = account.get('player_name', '')
                                    selected_avatar = account.get('selected_avatar')
                                    selected_font = account.get('selected_font')
                                    pending_font = None
                                    pending_avatar = None
                                    creating_new_account = False
                                    editing_profile = True
                                    account_long_press_index = None
                                    account_long_press_timer = 0
                                    mouse_button_down = False
                                    current_state = CUSTOMIZATION_MENU
                                break
                    elif current_state == GAME:
                        if gameplay_tuto.is_game_paused():
                            continue
                        # Redémarrer le jeu ou continuer après perte de vie avec le clic droit
                        if (game_over or won) and is_creative_mode:
                            leave_creative_gameplay(show_win_message=bool(won))
                        elif game_over or won:
                            # Donner 10 XP minimum si aucun fantôme n'a été tué
                            if vulnerable_ghosts_eaten_this_game == 0:
                                xp_gained = 10
                                # Si le doubleur d'XP est actif, doubler l'XP
                                if xp_doubler_active:
                                    xp_gained *= 2
                                # S'assurer que battle_pass_xp est un entier
                                if not isinstance(battle_pass_xp, (int, float)):
                                    battle_pass_xp = 0
                                # Calculer le nouveau XP
                                new_xp = int(battle_pass_xp) + xp_gained
                                # Limiter l'XP au niveau 30 si toutes les récompenses ne sont pas récupérées
                                MAX_BATTLE_PASS_LEVEL = 30
                                XP_PER_LEVEL = 100
                                MAX_BATTLE_PASS_XP = MAX_BATTLE_PASS_LEVEL * XP_PER_LEVEL
                                if new_xp >= MAX_BATTLE_PASS_XP:
                                    # Vérifier si toutes les récompenses ont été récupérées
                                    if not all_battle_pass_rewards_claimed(battle_pass_claimed_rewards, used_stars, MAX_BATTLE_PASS_LEVEL):
                                        # Bloquer l'XP au maximum du niveau 30
                                        new_xp = MAX_BATTLE_PASS_XP
                                battle_pass_xp = new_xp
                                # Sauvegarder l'XP gagné
                                if current_account_index is not None:
                                    auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased)
                            
                            # Utiliser un doubleur d'XP si disponible
                            if xp_doublers_count > 0:
                                xp_doubler_active = True
                                xp_doublers_count -= 1
                            else:
                                xp_doubler_active = False
                            vulnerable_ghosts_eaten_this_game = 0
                            ghosts_killed_level1_this_game = 0
                            
                            # Redémarrer le jeu complètement
                            maze = [row[:] for row in MAZES[0]]
                            pacman = Pacman(10, 15)
                            ghosts = [
                                Ghost(10, 9, BLUE),
                            ]
                            # Définir le chemin pour tous les fantômes bleus
                            for ghost in ghosts:
                                if ghost.mode == "patrol":
                                    ghost.set_path(maze)
                            score = 0
                            level = 1
                            # Initialiser les vies : base 2 + bonus d'armures (grosse armure et armure de fer)
                            armor_lives_bonus_init = calculate_armor_lives_bonus(inventaire_items)
                            lives = 2 + armor_lives_bonus_init
                            last_bonus_score = 0
                            game_over = False
                            won = False
                            crown_count = 0  # Réinitialiser le compteur de couronnes temporaires
                            # Ne pas réinitialiser crown_poche, jeton_poche et grande_couronne_count pour garder la sauvegarde
                            jeton_count = 0  # Réinitialiser le compteur de jetons temporaires
                            game_initialized = True  # Marquer le jeu comme initialisé
                            last_ghost_time = 0  # Réinitialiser le timer depuis le dernier fantôme mangé
                            vulnerable_timer = 0
                            level_transition = False
                            level_transition_timer = 0
                            respawn_timer = 0
                            death_anim = None
                            invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
                            invincibility_timer = 30 + invincibilite_bonus  # Réinitialiser l'invincibilité au redémarrage
                            crown_timer = 0  # Réinitialiser la couronne au redémarrage
                            indigestion_timer = 0  # Réinitialiser l'indigestion au redémarrage
                            # Ne pas réinitialiser super_vie_active - elle reste active jusqu'à ce qu'on reclique sur le bouton
                            has_indigestion = False  # Réinitialiser l'état d'indigestion
                            rainbow_timer = 0  # Réinitialiser le timer arc-en-ciel au redémarrage
                            is_rainbow_critique = False  # Réinitialiser l'état arc-en-ciel
                        elif death_anim is not None:
                            # Passer l'animation de mort
                            go_after = bool(death_anim.get("game_over_after"))
                            death_anim = None
                            if go_after:
                                if is_ranked_mode:
                                    finish_ranked_match(False)
                                else:
                                    game_over = True
                            else:
                                respawn_timer = 0
                                _spawn = find_creative_spawn(maze, creative_ghosts, creative_spawn) if is_creative_mode else None
                                pacman, invincibility_timer = respawn_player_and_ghosts(pacman, ghosts, spawn=_spawn)
                                vulnerable_timer = 0
                        elif respawn_timer > 0:
                            # Continuer le jeu après perte de vie (réapparition immédiate)
                            respawn_timer = 0
                            _spawn = find_creative_spawn(maze, creative_ghosts, creative_spawn) if is_creative_mode else None
                            pacman, invincibility_timer = respawn_player_and_ghosts(pacman, ghosts, spawn=_spawn)
                            vulnerable_timer = 0
                    elif current_state == INVENTAIRE:
                        if inventaire_slots is not None:
                            mouse_pos = event.pos
                            found_desc = False
                            for slot_name, slot_rect in inventaire_slots.items():
                                if slot_name in ('retour', 'commencer') or not slot_rect.collidepoint(mouse_pos):
                                    continue
                                if slot_name.startswith('capview_'):
                                    item_description = get_item_description(slot_name[8:], capacite_items)
                                    found_desc = True
                                    break
                                if slot_name in inventaire_items:
                                    item_description = get_item_description(
                                        inventaire_items[slot_name].get('type'), capacite_items
                                    )
                                    found_desc = True
                                    break
                            if not found_desc:
                                item_description = None
                    elif current_state == SHOP_POUVOIR:
                        # Vérifier si on fait un clic droit sur un bouton d'item
                        mouse_pos = event.pos
                        if shop_longue_vue_button is not None and shop_longue_vue_button.collidepoint(mouse_pos):
                            item_description = "Longue-vue : Permet de collecter les points et pacgommes devant vous. Vous pouvez manger les fantômes vulnérables devant vous. Vous êtes protégé des fantômes devant vous."
                        elif shop_double_longue_vue_button is not None and shop_double_longue_vue_button.collidepoint(mouse_pos):
                            item_description = "Double longue-vue : Permet de collecter les points et pacgommes dans les 4 directions (haut, bas, gauche, droite). Vous pouvez manger les fantômes vulnérables dans les 4 directions. Vous êtes protégé des fantômes dans les 4 directions (mais pas sur votre case)."
                        elif shop_puenteur_button is not None and shop_puenteur_button.collidepoint(mouse_pos):
                            item_description = get_item_description("puenteur", capacite_items)
                        elif shop_bon_gout_button is not None and shop_bon_gout_button.collidepoint(mouse_pos):
                            item_description = get_item_description("bon goût", capacite_items)
                        elif shop_pas_indigestion_button is not None and shop_pas_indigestion_button.collidepoint(mouse_pos):
                            item_description = "Pas d'indigestion: Équipé, divise par 2 la chance d'avoir une indigestion."
                        elif shop_glace_button is not None and shop_glace_button.collidepoint(mouse_pos):
                            item_description = "Glace: Crée de la glace derrière vous quand vous vous déplacez. Ralentit les fantômes et disparaît après 3 secondes."
                        elif shop_skin_bleu_button is not None and shop_skin_bleu_button.collidepoint(mouse_pos):
                            item_description = "Skin lime: Permet de ne pas mourir si on touche un fantôme lime."
                        elif shop_skin_orange_button is not None and shop_skin_orange_button.collidepoint(mouse_pos):
                            item_description = "Skin ambre: Quand tu l'équipes, tu as 85 pour cent de chance de ne pas mourir quand tu touches un fantôme ambre."
                        elif shop_skin_rose_button is not None and shop_skin_rose_button.collidepoint(mouse_pos):
                            item_description = "Skin ardoise: Quand tu l'équipes, tu as 75 pour cent de chance de ne pas mourir quand tu touches un fantôme ardoise."
                        elif shop_skin_rouge_button is not None and shop_skin_rouge_button.collidepoint(mouse_pos):
                            item_description = "Skin violet: Quand tu l'équipes, tu as 50 pour cent de chance de ne pas mourir quand tu touches un fantôme violet."
                        else:
                            # Si on clique ailleurs, ne pas changer la description (la laisser telle quelle)
                            pass
                    elif current_state == SHOP_CAPACITE:
                        mouse_pos = event.pos
                        if shop_bon_marche_button is not None and shop_bon_marche_button.collidepoint(mouse_pos):
                            item_description = get_item_description("bon marché", capacite_items)
                        elif shop_gadget_button is not None and shop_gadget_button.collidepoint(mouse_pos):
                            item_description = get_item_description("gadget", capacite_items)
                        elif shop_pacgum_button is not None and shop_pacgum_button.collidepoint(mouse_pos):
                            item_description = get_item_description("pacgum", capacite_items)
                        elif shop_indigestion_button is not None and shop_indigestion_button.collidepoint(mouse_pos):
                            item_description = get_item_description("indigestion", capacite_items)
                        elif shop_gel_button is not None and shop_gel_button.collidepoint(mouse_pos):
                            item_description = get_item_description("gel", capacite_items)
                        elif shop_lunette_button is not None and shop_lunette_button.collidepoint(mouse_pos):
                            item_description = get_item_description("lunette", capacite_items)
                        elif shop_invincibilite_button is not None and shop_invincibilite_button.collidepoint(mouse_pos):
                            item_description = get_item_description("invincibilité", capacite_items)
                        elif shop_piquant_button is not None and shop_piquant_button.collidepoint(mouse_pos):
                            item_description = get_item_description("piquant", capacite_items)
                        elif shop_bon_vue_button is not None and shop_bon_vue_button.collidepoint(mouse_pos):
                            item_description = get_item_description("bonne vue", capacite_items)
                        elif shop_bonbe_button is not None and shop_bonbe_button.collidepoint(mouse_pos):
                            item_description = get_item_description("bonbe", capacite_items)
                    elif current_state == SHOP_GADGET:
                        # Vérifier si on fait un clic droit sur un bouton d'item
                        mouse_pos = event.pos
                        gadget_desc_map = [
                            (shop_explosion_button, "explosion"),
                            (shop_vision_x_button, "vision x"),
                            (shop_tir_button, "tir"),
                            (shop_feu_button, "feu"),
                            (shop_mort_button, "mort"),
                            (shop_bombe_button, "bombe téléguidée"),
                            (shop_piege_button, "piège"),
                            (shop_tp_button, "tp"),
                            (shop_portail_button, "portail"),
                            (shop_mur_button, "mur"),
                        ]
                        for btn, item_type in gadget_desc_map:
                            if btn is not None and btn.collidepoint(mouse_pos):
                                item_description = get_item_description(item_type, capacite_items)
                                break
                    elif current_state == SHOP_OBJET:
                        # Vérifier si on fait un clic droit sur un bouton d'item
                        mouse_pos = event.pos
                        objet_desc_map = [
                            (shop_piece_mythique_button, "pièce mythique"),
                            (shop_grosse_armure_button, "grosse armure"),
                            (shop_armure_fer_button, "armure de fer"),
                            (shop_flamme_button, "flamme"),
                            (shop_givre_button, "givre"),
                            (shop_infra_rouge_button, "infra rouge"),
                            (shop_bric_button, "bric"),
                            (shop_coffre_fort_button, "coffre fort"),
                            (shop_coffre_tresor_button, "coffre au trésor"),
                            (shop_double_gadget_button, "double gadget"),
                        ]
                        for btn, item_type in objet_desc_map:
                            if btn is not None and btn.collidepoint(mouse_pos):
                                item_description = get_item_description(item_type, capacite_items)
                                break
                        else:
                            # Si on clique ailleurs, ne pas changer la description (la laisser telle quelle)
                            pass
            elif event.type == getattr(pygame, "FINGERDOWN", None):
                if should_use_joystick(game_settings) and current_state in (
                    GAME, GHOST_MODE, RANKED_ARENA, LOCAL_CONCOURS_GAME,
                ):
                    pos = finger_to_screen(event)
                    fid = getattr(event, "finger_id", 0)
                    if game_retour_button is None or not game_retour_button.collidepoint(pos):
                        if game_gadget_button is None or not game_gadget_button.collidepoint(pos):
                            # 1er doigt = stick ; 2e doigt ailleurs n'interrompt pas.
                            if virtual_joystick.start(pos, fid, from_finger=True):
                                joystick_press = True
            elif event.type == getattr(pygame, "FINGERMOTION", None):
                fid = getattr(event, "finger_id", 0)
                if virtual_joystick.owns(fid):
                    virtual_joystick.move(finger_to_screen(event), fid)
            elif event.type == getattr(pygame, "FINGERUP", None):
                fid = getattr(event, "finger_id", 0)
                if virtual_joystick.end(fid):
                    joystick_press = False
            elif event.type == pygame.KEYDOWN:
                if current_state == MENU and gameplay_tuto.is_menu_tour():
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        tour_res = gameplay_tuto.handle_menu_tour_advance()
                        if tour_res == "open_shop":
                            current_state = SHOP
                        elif tour_res == "open_inventaire":
                            inventaire_before_game = False
                            current_state = INVENTAIRE
                        elif tour_res == "open_poche":
                            current_state = POCHE
                        elif tour_res == "open_rewards":
                            current_state = DAILY_REWARD_MENU
                        elif tour_res == "open_defis":
                            current_state = DAILY_QUESTS_MENU
                        elif tour_res == "open_play":
                            current_state = PLAY_MODE_MENU
                    continue
                if gameplay_tuto.is_shop_tour() and current_state in (
                    SHOP, SHOP_GADGET, SHOP_POUVOIR, SHOP_OBJET, SHOP_CAPACITE, VENTE, BOUTIQUE,
                ):
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        dest = gameplay_tuto.consume_shop_navigation()
                        shop_dest = {
                            "gadget": SHOP_GADGET,
                            "pouvoir": SHOP_POUVOIR,
                            "objet": SHOP_OBJET,
                            "capacite": SHOP_CAPACITE,
                            "vente": VENTE,
                            "boutique": BOUTIQUE,
                            "shop": SHOP,
                            "menu": MENU,
                        }
                        if dest in shop_dest:
                            current_state = shop_dest[dest]
                    continue
                if gameplay_tuto.is_page_tour() and current_state in (
                    INVENTAIRE, POCHE, DAILY_REWARD_MENU, DAILY_QUESTS_MENU,
                ):
                    if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        page_res = gameplay_tuto.consume_page_tour()
                        if page_res == "claim_daily" and can_claim_daily_reward(last_daily_reward_date):
                            daily_kind, _rolls = ensure_reward_rolls(accounts, current_account_index)
                            jeton_poche, crown_poche, gemme_poche, prize_text, prize_color = apply_rolled_reward(
                                daily_kind, jeton_poche, crown_poche, gemme_poche,
                                owned_skins, accounts, current_account_index,
                            )
                            login_streak, streak_claimed_milestones = advance_login_streak_on_daily_claim(
                                last_daily_reward_date, login_streak, streak_claimed_milestones
                            )
                            last_daily_reward_date = get_today_date_str()
                            last_login_date = last_daily_reward_date
                            reroll_daily_reward(accounts, current_account_index)
                            play_game_sfx("reward_chest")
                            push_starr_reward(reward_animations, prize_text, prize_color)
                            if current_account_index is not None:
                                auto_save_account_data(
                                    current_account_index, pouvoir_items, gadget_items, objet_items,
                                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                                    login_streak, last_login_date, streak_claimed_milestones,
                                    game_character, owned_skins, owned_accessories, equipped_accessories,
                                )
                        if page_res in ("menu", "claim_daily"):
                            current_state = MENU
                    continue
                if current_state in (MENU, CREATIVE_MENU) and event.unicode:
                    hector_code_buffer, hector_done = feed_hector_secret(hector_code_buffer, event.unicode)
                    if hector_done:
                        if current_state == MENU:
                            hector_menu_code_ok = True
                            hector_code_buffer = ""
                        elif current_state == CREATIVE_MENU and hector_menu_code_ok:
                            hector_bonus_unlocked = True
                            hector_code_buffer = ""
                elif current_state == CREATIVE_EDITOR:
                    if creative_reset_confirm:
                        if event.key in (pygame.K_ESCAPE, pygame.K_n):
                            creative_reset_confirm = False
                        elif event.key in (pygame.K_RETURN, pygame.K_y):
                            creative_maze = get_default_creative_maze()
                            creative_ghosts = []
                            creative_spawn = None
                            creative_teleports = []
                            creative_gravity = get_default_creative_gravity()
                            creative_player_teleports = []
                            creative_player_gravity = get_default_creative_gravity()
                            creative_player_immortality = 0
                            gravity_force_text = "0"
                            gravity_interval_text = "10"
                            player_gravity_force_text = "0"
                            player_gravity_interval_text = "10"
                            player_immortality_text = "0"
                            note_creative_erased()
                            creative_reset_confirm = False
                    elif event.key == pygame.K_1:
                        creative_editor_tool = CREATIVE_TILE_WALL
                    elif event.key == pygame.K_2:
                        creative_editor_tool = CREATIVE_TILE_PATH
                    elif event.key == pygame.K_3:
                        creative_editor_tool = CREATIVE_TILE_DOT
                    elif event.key == pygame.K_4:
                        creative_editor_tool = CREATIVE_TILE_PACGOMME
                    elif event.key == pygame.K_5:
                        creative_editor_tool = CREATIVE_TOOL_SPAWN
                    elif event.key == pygame.K_0:
                        creative_editor_tool = CREATIVE_TILE_EXIT
                    elif event.key == pygame.K_6:
                        creative_editor_tool = CREATIVE_TOOL_GHOST_BLUE
                    elif event.key == pygame.K_7:
                        creative_editor_tool = CREATIVE_TOOL_GHOST_RED
                    elif event.key == pygame.K_8:
                        creative_editor_tool = CREATIVE_TOOL_GHOST_ORANGE
                    elif event.key == pygame.K_9:
                        creative_editor_tool = CREATIVE_TOOL_GHOST_PINK
                    elif event.key == pygame.K_s:
                        if require_creative_collectible():
                            creative_save_name_text = creative_editing_name or ""
                            creative_save_name_active = True
                            current_state = CREATIVE_SAVE_NAME
                elif current_state == CREATIVE_SAVE_NAME:
                    if event.key == pygame.K_RETURN:
                        confirm_creative_named_save()
                    elif event.key == pygame.K_ESCAPE:
                        current_state = CREATIVE_EDITOR
                    elif event.key == pygame.K_BACKSPACE:
                        creative_save_name_text = creative_save_name_text[:-1]
                    elif event.unicode and len(creative_save_name_text) < CREATIVE_LEVEL_NAME_MAX:
                        if event.unicode.isprintable() and event.unicode not in '\\/:*?"<>|':
                            creative_save_name_text += event.unicode
                elif current_state == CREATIVE_EDIT_SELECT_PAGE and creative_map_manage_mode:
                    if event.key == pygame.K_ESCAPE:
                        creative_map_manage_mode = None
                        creative_map_manage_name = None
                    elif creative_map_manage_mode == "rename":
                        if event.key == pygame.K_RETURN:
                            new_name = sanitize_creative_level_name(creative_map_rename_text)
                            if new_name and rename_named_creative_level(
                                creative_map_manage_name, new_name, current_account_index
                            ):
                                if creative_editing_name == creative_map_manage_name:
                                    creative_editing_name = new_name
                                creative_edit_map_names = list_personal_creative_level_names(current_account_index)
                                creative_map_manage_mode = None
                                creative_map_manage_name = None
                        elif event.key == pygame.K_BACKSPACE:
                            creative_map_rename_text = creative_map_rename_text[:-1]
                        elif event.unicode and len(creative_map_rename_text) < CREATIVE_LEVEL_NAME_MAX:
                            if event.unicode.isprintable() and event.unicode not in '\\/:*?"<>|':
                                creative_map_rename_text += event.unicode
                elif current_state == CREATIVE_DOWNLOAD_PAGE and creative_download_search_focus:
                    if event.key == pygame.K_ESCAPE:
                        creative_download_search_focus = False
                    elif event.key == pygame.K_BACKSPACE:
                        creative_download_search = creative_download_search[:-1]
                        creative_download_scroll = 0
                    elif event.unicode and event.unicode.isprintable():
                        if len(creative_download_search) < CREATIVE_DOWNLOAD_SEARCH_MAX:
                            creative_download_search += event.unicode
                            creative_download_scroll = 0
                elif current_state == WORLD_STATS_PAGE and world_stats_selected_tool == "gravite" and gravity_input_focus:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_ESCAPE:
                        sync_gravity_from_text()
                        gravity_input_focus = None
                    elif event.key == pygame.K_TAB:
                        sync_gravity_from_text()
                        gravity_input_focus = "interval" if gravity_input_focus == "force" else "force"
                    elif event.key == pygame.K_BACKSPACE:
                        if gravity_input_focus == "force":
                            gravity_force_text = gravity_force_text[:-1]
                        else:
                            gravity_interval_text = gravity_interval_text[:-1]
                    elif event.unicode:
                        ch = event.unicode
                        if gravity_input_focus == "force":
                            if ch == "-" and gravity_force_text == "":
                                gravity_force_text = "-"
                            elif ch.isdigit() and len(gravity_force_text.replace("-", "")) < 2:
                                gravity_force_text += ch
                                # clamp live preview when complete enough
                                try:
                                    v = int(gravity_force_text)
                                    if v > 3:
                                        gravity_force_text = "3"
                                    elif v < -3:
                                        gravity_force_text = "-3"
                                except ValueError:
                                    pass
                        elif gravity_input_focus == "interval":
                            if ch.isdigit() and len(gravity_interval_text) < 2:
                                gravity_interval_text += ch
                                try:
                                    v = int(gravity_interval_text)
                                    if v > 60:
                                        gravity_interval_text = "60"
                                except ValueError:
                                    pass
                elif current_state == PLAYER_STATS_PAGE and player_stats_selected_tool == "gravite" and player_gravity_input_focus:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_ESCAPE:
                        sync_player_gravity_from_text()
                        player_gravity_input_focus = None
                    elif event.key == pygame.K_TAB:
                        sync_player_gravity_from_text()
                        player_gravity_input_focus = "interval" if player_gravity_input_focus == "force" else "force"
                    elif event.key == pygame.K_BACKSPACE:
                        if player_gravity_input_focus == "force":
                            player_gravity_force_text = player_gravity_force_text[:-1]
                        else:
                            player_gravity_interval_text = player_gravity_interval_text[:-1]
                    elif event.unicode:
                        ch = event.unicode
                        if player_gravity_input_focus == "force":
                            if ch == "-" and player_gravity_force_text == "":
                                player_gravity_force_text = "-"
                            elif ch.isdigit() and len(player_gravity_force_text.replace("-", "")) < 2:
                                player_gravity_force_text += ch
                                try:
                                    v = int(player_gravity_force_text)
                                    if v > 3:
                                        player_gravity_force_text = "3"
                                    elif v < -3:
                                        player_gravity_force_text = "-3"
                                except ValueError:
                                    pass
                        elif player_gravity_input_focus == "interval":
                            if ch.isdigit() and len(player_gravity_interval_text) < 2:
                                player_gravity_interval_text += ch
                                try:
                                    v = int(player_gravity_interval_text)
                                    if v > 60:
                                        player_gravity_interval_text = "60"
                                except ValueError:
                                    pass
                elif current_state == PLAYER_STATS_PAGE and player_stats_selected_tool == "immortalite" and player_immortality_focus:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_ESCAPE:
                        sync_player_immortality_from_text()
                        player_immortality_focus = False
                    elif event.key == pygame.K_BACKSPACE:
                        player_immortality_text = player_immortality_text[:-1]
                    elif event.unicode:
                        ch = event.unicode.upper()
                        if ch.isdigit() and len(player_immortality_text) < 3 and player_immortality_text != "INF":
                            if player_immortality_text in ("INF",):
                                player_immortality_text = ch
                            else:
                                player_immortality_text += ch
                            try:
                                v = int(player_immortality_text)
                                if v > 60:
                                    player_immortality_text = "INF"
                                    creative_player_immortality = -1
                            except ValueError:
                                pass
                        elif ch in "INF" and player_immortality_text in ("", "I", "IN", "INF"):
                            # saisie progressive INF
                            nxt = (player_immortality_text + ch)[:3]
                            if "INF".startswith(nxt):
                                player_immortality_text = nxt
                                if nxt == "INF":
                                    creative_player_immortality = -1
                elif current_state == RANKED_ARENA and arena_match is not None:
                    move = movement_from_key(event.key, game_settings["controls"])
                    if move is not None and arena_match.fighters:
                        arena_match.fighters[0].set_direction(move)
                elif current_state == LOCAL_CONCOURS_GAME:
                    move = movement_from_key(event.key, game_settings["controls"])
                    if move is not None:
                        local_concours_searcher.send_input(move)
                    elif event.key == pygame.K_ESCAPE:
                        local_concours_searcher.stop()
                        current_state = PLAY_MODE_MENU
                elif current_state == SETTINGS_MENU:
                    if settings_binding_action:
                        if event.key == pygame.K_ESCAPE:
                            settings_binding_action = None
                        elif can_bind_key(event.key) and bind_control(
                            game_settings, settings_binding_action, event.key
                        ):
                            settings_binding_action = None
                            save_settings(game_settings)
                    elif event.key == pygame.K_ESCAPE:
                        current_state = MENU
                elif current_state == MUSIC_LISTENER_MENU:
                    if event.key == pygame.K_ESCAPE:
                        current_state = MENU
                elif current_state == DAILY_QUESTS_MENU:
                    if event.key == pygame.K_ESCAPE:
                        current_state = MENU
                elif current_state == SKIN_MENU and skin_hub_tab == "vente" and market_focus:
                    if event.key == pygame.K_ESCAPE:
                        market_focus = None
                    elif event.key == pygame.K_RETURN:
                        market_focus = None
                    elif event.key == pygame.K_BACKSPACE:
                        if market_focus == "search":
                            market_search = market_search[:-1]
                        elif market_focus == "price_p":
                            market_price_p = market_price_p[:-1]
                        elif market_focus == "price_c":
                            market_price_c = market_price_c[:-1]
                        elif market_focus == "price_g":
                            market_price_g = market_price_g[:-1]
                    elif event.unicode:
                        ch = event.unicode
                        if market_focus == "search" and len(market_search) < 40 and ch.isprintable():
                            market_search += ch
                            market_scroll_left = market_scroll_right = 0
                        elif market_focus in ("price_p", "price_c", "price_g") and ch.isdigit():
                            if market_focus == "price_p" and len(market_price_p) < 8:
                                market_price_p += ch
                            elif market_focus == "price_c" and len(market_price_c) < 8:
                                market_price_c += ch
                            elif market_focus == "price_g" and len(market_price_g) < 8:
                                market_price_g += ch
                elif current_state == NAME_MENU and name_input_active:
                    # Gérer la saisie de texte dans le champ nom
                    if event.key == pygame.K_RETURN:
                        # Valider le nom et sortir automatiquement
                        name_input_active = False
                        if editing_profile and current_account_index is not None and current_account_index < len(accounts):
                            accounts[current_account_index]['player_name'] = player_name
                            save_accounts_data(accounts)
                        current_state = CUSTOMIZATION_MENU
                    elif event.key == pygame.K_BACKSPACE:
                        # Supprimer le dernier caractère
                        player_name = player_name[:-1]
                    elif event.unicode and len(player_name) < PLAYER_NAME_MAX:
                        # Ajouter le caractère saisi
                        player_name += event.unicode
                elif current_state == GHOST_MODE and ghost_hunt is not None:
                    move = movement_from_key(event.key, game_settings["controls"])
                    if move is not None:
                        ghost_hunt.queue(move)
                elif current_state == GAME:
                    if gameplay_tuto.is_game_paused():
                        tuto_action = gameplay_tuto.handle_game_key(event.key)
                        if tuto_action == "consumed_grace":
                            invincibility_timer = max(invincibility_timer, 15)
                        elif tuto_action == "to_menu_tour":
                            if current_account_index is not None:
                                save_game_data_for_account(
                                    current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items,
                                    inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp,
                                    battle_pass_claimed_rewards, gemme_poche, used_stars, accounts,
                                    battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased,
                                    last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones,
                                    game_character, owned_skins, owned_accessories, equipped_accessories,
                                )
                            game_needs_reset = True
                            is_creative_mode = False
                            current_state = MENU
                        continue
                    if bombe_active:
                        # Contrôler la bombe au lieu de Pacman
                        bombe_direction = (0, 0)
                        move = movement_from_key(event.key, game_settings["controls"])
                        if move is not None:
                            bombe_direction = move
                        
                        # Déplacer la bombe dans la direction
                        if bombe_direction != (0, 0):
                            new_bombe_x = bombe_x + bombe_direction[0]
                            new_bombe_y = bombe_y + bombe_direction[1]
                            
                            # Gérer la téléportation aux bords
                            if new_bombe_x < 0:
                                new_bombe_x = GRID_WIDTH - 1
                            elif new_bombe_x >= GRID_WIDTH:
                                new_bombe_x = 0
                            if new_bombe_y < 0:
                                new_bombe_y = GRID_HEIGHT - 1
                            elif new_bombe_y >= GRID_HEIGHT:
                                new_bombe_y = 0
                            
                            # Vérifier si la nouvelle position est valide (pas un mur)
                            if 0 <= new_bombe_y < GRID_HEIGHT and 0 <= new_bombe_x < GRID_WIDTH:
                                if maze[new_bombe_y][new_bombe_x] != 1:  # Pas un mur
                                    bombe_x = new_bombe_x
                                    bombe_y = new_bombe_y
                    else:
                        # Contrôler Pacman normalement
                        move = movement_from_key(event.key, game_settings["controls"])
                        if move is not None:
                            pacman.set_direction(move)
        
        if current_state != _frame_prev_state:
            if current_state in (GAME, GHOST_MODE, RANKED_ARENA, LOCAL_CONCOURS_GAME):
                play_game_sfx("game_start", min_interval_ms=250)
            elif current_state in (MENU, START_MENU) and _frame_prev_state not in (START_MENU,):
                play_game_sfx("ui_back", min_interval_ms=90)
            elif current_state == SHOP and _frame_prev_state in (SHOP_GADGET, SHOP_POUVOIR, SHOP_OBJET, SHOP_CAPACITE, VENTE, BOUTIQUE):
                play_game_sfx("ui_back", min_interval_ms=90)
            elif current_state != RANKED_RESULT_MENU:
                play_game_sfx("ui_click", min_interval_ms=70)
            if current_state not in (GAME, GHOST_MODE, RANKED_ARENA, LOCAL_CONCOURS_GAME):
                virtual_joystick.reset()
                joystick_press = False

        sync_equipment_trophies()

        # Joystick virtuel : suit les touches, puis applique la direction
        if should_use_joystick(game_settings):
            virtual_joystick.apply_layout(game_settings)
            virtual_joystick.sync_from_keys(game_settings.get("controls"))
            joy_move = virtual_joystick.get_direction()
            if joy_move is not None and virtual_joystick.active:
                if current_state == GAME and not gameplay_tuto.is_game_paused() and pacman is not None:
                    if bombe_active:
                        new_bombe_x = bombe_x + joy_move[0]
                        new_bombe_y = bombe_y + joy_move[1]
                        if new_bombe_x < 0:
                            new_bombe_x = GRID_WIDTH - 1
                        elif new_bombe_x >= GRID_WIDTH:
                            new_bombe_x = 0
                        if new_bombe_y < 0:
                            new_bombe_y = GRID_HEIGHT - 1
                        elif new_bombe_y >= GRID_HEIGHT:
                            new_bombe_y = 0
                        if 0 <= new_bombe_y < GRID_HEIGHT and 0 <= new_bombe_x < GRID_WIDTH:
                            if maze[new_bombe_y][new_bombe_x] != 1:
                                bombe_x = new_bombe_x
                                bombe_y = new_bombe_y
                    else:
                        pacman.set_direction(joy_move)
                elif current_state == GHOST_MODE and ghost_hunt is not None:
                    ghost_hunt.queue(joy_move)
                elif current_state == RANKED_ARENA and arena_match is not None and arena_match.fighters:
                    arena_match.fighters[0].set_direction(joy_move)
                elif current_state == LOCAL_CONCOURS_GAME:
                    local_concours_searcher.send_input(joy_move)

        if current_state == GHOST_MODE and ghost_hunt is not None:
            ghost_hunt.tick()

        if current_state == RANKED_ARENA and arena_match is not None:
            if arena_match.tick():
                finish_ranked_arena()

        # Gérer la logique du jeu seulement si on est dans l'état GAME (et hors guide tuto)
        if current_state == GAME and not gameplay_tuto.is_game_paused():
            # Vérifier si on est en mode multi-map (niveau multiple de 10 en mode aventure)
            is_multi_map_mode = is_adventure_mode and level % 10 == 0 and level > 0

            # Gérer la transition entre niveaux
            if level_transition:
                level_transition_timer -= 1
                if level_transition_timer <= 0:
                    level_transition = False
                    # Déclencher l'invincibilité quand la transition se termine
                    # Calculer le bonus d'invincibilité selon le niveau de la capacité équipée
                    invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
                    invincibility_timer = 30 + invincibilite_bonus  # 3 secondes d'invincibilité + bonus
                    # S'assurer que la glace est bien réinitialisée (au cas où)
                    ice_tiles = {}
                    pacman_last_pos = (pacman.x, pacman.y)
            
            # Animation de mort (avant réapparition / game over)
            if death_anim is not None:
                death_anim["timer"] = int(death_anim.get("timer") or 0) + 1
                if death_anim["timer"] >= int(death_anim.get("duration") or DEATH_ANIM_DURATION):
                    go_after = bool(death_anim.get("game_over_after"))
                    death_anim = None
                    if go_after:
                        if is_ranked_mode:
                            finish_ranked_match(False)
                        else:
                            game_over = True
                            gameplay_tuto.on_player_died(0, is_game_over=True)
                            if (
                                not is_creative_mode
                                and not is_adventure_mode
                                and current_account_index is not None
                                and 0 <= current_account_index < len(accounts)
                            ):
                                update_hard_win_streak(
                                    accounts[current_account_index], won=False, difficulty=difficulty
                                )
                                save_accounts_data(accounts)
                    else:
                        respawn_timer = 40  # Pause après l'animation avant de rejouer
                        if is_creative_mode:
                            sx, sy = find_creative_spawn(maze, creative_ghosts, creative_spawn)
                        else:
                            sx = getattr(pacman, "start_x", 10)
                            sy = getattr(pacman, "start_y", 15)
                        pacman.x = sx
                        pacman.y = sy
                        pacman.start_x = sx
                        pacman.start_y = sy
                        pacman.direction = (0, 0)
                        pacman.next_direction = (0, 0)
                        gameplay_tuto.on_player_died(lives, is_game_over=False)

            # Gérer la réapparition après perte de vie
            if respawn_timer > 0 and death_anim is None:
                respawn_timer -= 1
                if respawn_timer == 0:
                    # Réinitialiser les positions (même code que quand on appuie sur R)
                    # Calculer le bonus d'invincibilité selon le niveau de la capacité équipée
                    invincibilite_bonus = calculate_invincibilite_bonus(capacite_items, inventaire_items)
                    _spawn = find_creative_spawn(maze, creative_ghosts, creative_spawn) if is_creative_mode else None
                    pacman, invincibility_timer = respawn_player_and_ghosts(pacman, ghosts, invincibilite_bonus, spawn=_spawn)
                    vulnerable_timer = 0
                    ice_tiles = {}  # Réinitialiser les cases de glace
                    fire_tiles = {}  # Réinitialiser les cases de feu
                    fire_active = False  # Réinitialiser l'activation du feu
                    fire_timer = 0  # Réinitialiser le timer du feu
                    gadget_cooldown = 0  # Réinitialiser le temps de recharge du gadget
                    mort_cooldown = 0  # Réinitialiser le temps de recharge de "mort"
                    bombe_cooldown = 0  # Réinitialiser le temps de recharge de "bombe téléguidée"
                    bombe_active = False  # Réinitialiser l'état de la bombe
                    pacman_frozen = False  # Réinitialiser l'état de gel de Pacman
                    bombe_timer = 0  # Réinitialiser le timer de la bombe
                    # Les pièges persistent entre les niveaux et les retours
                    portal1_pos = None  # Réinitialiser les portails
                    portal2_pos = None
                    portal_use_count = 0
                    # Enlever le mur créé du maze si nécessaire
                    if mur_pos is not None:
                        if isinstance(mur_pos, list):
                            # Si c'est une liste (cas avec bric), enlever tous les murs
                            for mur_x, mur_y in mur_pos:
                                if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                    maze[mur_y][mur_x] = 0  # Remettre en chemin
                        else:
                            # Si c'est un tuple (comportement normal)
                            mur_x, mur_y = mur_pos
                            if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                maze[mur_y][mur_x] = 0  # Remettre en chemin
                    mur_pos = None  # Réinitialiser le mur
                    mur_use_count = 0
                    pacman_last_pos = (pacman.x, pacman.y)  # Réinitialiser la position précédente
                    # Réinitialiser les flee_timer et immobilized_timer des fantômes
                    for ghost in ghosts:
                        ghost.flee_timer = 0
                        ghost.immobilized_timer = 0
            
            # Gérer l'invincibilité après spawn
            # Immortalité créative (-1) ne doit jamais fuiter en classique / classé
            if not is_creative_mode and invincibility_timer < 0:
                invincibility_timer = 0
            if invincibility_timer > 0:
                invincibility_timer -= 1
            
            # Gérer la couronne après avoir mangé un fantôme
            if crown_timer > 0:
                crown_timer -= 1
            
            # Gérer l'indigestion
            if indigestion_timer > 0:
                indigestion_timer -= 1
                if indigestion_timer == 0:
                    has_indigestion = False
                    # Supprimer le fantôme d'indigestion s'il existe
                    ghosts[:] = [ghost for ghost in ghosts if not ghost.harmless]
            
            # Gérer l'effet arc-en-ciel du coup critique
            if rainbow_timer > 0:
                rainbow_timer -= 1
                if rainbow_timer == 0:
                    is_rainbow_critique = False
            
            # Décrémenter le timer depuis le dernier fantôme mangé
            if last_ghost_time > 0:
                last_ghost_time -= 1
            
            # Mettre à jour le jeu seulement si on est dans l'état GAME
            if not game_over and not won and not level_transition and respawn_timer == 0 and death_anim is None:
                # Vérifier si "glace" est équipé avant de mettre à jour Pacman
                has_glace = ('pouvoir' in inventaire_items and 
                            inventaire_items['pouvoir'].get('type') == 'glace')
                
                # Sauvegarder la position précédente de Pacman avant de le mettre à jour
                old_pacman_pos = (pacman.x, pacman.y)
                
                # Gérer la bombe téléguidée
                if bombe_active:
                    # Décrémenter le timer de la bombe
                    bombe_timer -= 1
                    
                    # Si le timer arrive à 0, faire exploser la bombe
                    if bombe_timer <= 0:
                        play_game_sfx("explosion")
                        # Bonus "bonbe" (toujours actif si acheté)
                        bonbe_level = capacite_items.count("bonbe") if capacite_items else 0
                        explosion_radius_bonus = bonbe_level  # +1 case de rayon par niveau
                        # Zone d'explosion : 3x3 cases autour de la bombe (base) + bonus de "bonbe"
                        explosion_radius = 1 + explosion_radius_bonus  # 1 case de base + bonus
                        
                        # Tuer les fantômes dans la zone d'explosion
                        for ghost in ghosts[:]:  # Utiliser une copie de la liste pour éviter les problèmes lors de la modification
                            # Vérifier si le fantôme est dans la zone d'explosion
                            dx = abs(ghost.x - bombe_x)
                            dy = abs(ghost.y - bombe_y)
                            
                            # Gérer la téléportation aux bords pour la distance
                            if dx > GRID_WIDTH // 2:
                                dx = GRID_WIDTH - dx
                            if dy > GRID_HEIGHT // 2:
                                dy = GRID_HEIGHT - dy
                            
                            if dx <= explosion_radius and dy <= explosion_radius:
                                # Le fantôme est dans la zone d'explosion
                                if not ghost.harmless and not ghost_is_out(ghost):
                                    despawn_ghost_at_death(ghost)
                                    score += 300
                        
                        # Casser les murs dans la zone d'explosion
                        for dy in range(-explosion_radius, explosion_radius + 1):
                            for dx in range(-explosion_radius, explosion_radius + 1):
                                check_x = bombe_x + dx
                                check_y = bombe_y + dy
                                
                                # Gérer la téléportation aux bords
                                if check_x < 0:
                                    check_x = GRID_WIDTH - 1
                                elif check_x >= GRID_WIDTH:
                                    check_x = 0
                                if check_y < 0:
                                    check_y = GRID_HEIGHT - 1
                                elif check_y >= GRID_HEIGHT:
                                    check_y = 0
                                
                                # Vérifier si c'est un mur et le casser
                                if 0 <= check_y < GRID_HEIGHT and 0 <= check_x < GRID_WIDTH:
                                    if maze[check_y][check_x] == 1:  # C'est un mur
                                        maze[check_y][check_x] = 0  # Casser le mur
                                        update_maze_cell_display(maze, check_x, check_y, is_adventure_mode)
                        
                        # Réinitialiser l'état de la bombe
                        bombe_active = False
                        pacman_frozen = False
                        bombe_timer = 0
                else:
                    # Mettre à jour Pacman normalement seulement si la bombe n'est pas active
                    # En mode multi-map, gérer le changement de map au lieu de la téléportation
                    if is_multi_map_mode:
                        # Sauvegarder la position avant le déplacement
                        old_x, old_y = pacman.x, pacman.y
                        # Essayer de changer de direction
                        if pacman.can_move(pacman.next_direction, maze):
                            pacman.direction = pacman.next_direction
                        
                        # Se déplacer dans la direction actuelle
                        if pacman.can_move(pacman.direction, maze):
                            pacman.x += pacman.direction[0]
                            pacman.y += pacman.direction[1]
                            
                            # Gérer le changement de map aux bords
                            map_changed = False
                            if pacman.x < 0:
                                # Sortir par la gauche, aller à la map de gauche
                                if map_x > 0:
                                    map_x -= 1
                                    pacman.x = GRID_WIDTH - 1
                                    map_changed = True
                                else:
                                    pacman.x = 0  # Bloquer au bord si on est déjà à gauche
                            elif pacman.x >= GRID_WIDTH:
                                # Sortir par la droite, aller à la map de droite
                                if map_x < 3:
                                    map_x += 1
                                    pacman.x = 0
                                    map_changed = True
                                else:
                                    pacman.x = GRID_WIDTH - 1  # Bloquer au bord si on est déjà à droite
                            
                            if pacman.y < 0:
                                # Sortir par le haut, aller à la map du haut
                                if map_y > 0:
                                    map_y -= 1
                                    pacman.y = GRID_HEIGHT - 1
                                    map_changed = True
                                else:
                                    pacman.y = 0  # Bloquer au bord si on est déjà en haut
                            elif pacman.y >= GRID_HEIGHT:
                                # Sortir par le bas, aller à la map du bas
                                if map_y < 3:
                                    map_y += 1
                                    pacman.y = 0
                                    map_changed = True
                                else:
                                    pacman.y = GRID_HEIGHT - 1  # Bloquer au bord si on est déjà en bas
                            
                            # Si on a changé de map, charger la nouvelle map
                            if map_changed:
                                # Calculer l'index de la map dans la grille 4x4 (0-15)
                                map_index = map_y * 4 + map_x
                                # Utiliser cet index pour choisir une map parmi les MAZES disponibles
                                maze_index = map_index % len(MAZES)
                                maze = [row[:] for row in MAZES[maze_index]]
                                # Réinitialiser les points et pacgommes sur la nouvelle map
                                for y in range(GRID_HEIGHT):
                                    for x in range(GRID_WIDTH):
                                        if maze[y][x] == 0:
                                            maze[y][x] = 2  # Remettre les points
                            
                            # Animation de la bouche
                            pacman.mouth_angle += 5
                            if pacman.mouth_angle >= 360:
                                pacman.mouth_angle = 0
                            pacman.mouth_open = (pacman.mouth_angle // 30) % 2 == 0
                        else:
                            # Animation de la bouche même si on ne peut pas bouger
                            pacman.mouth_angle += 5
                            if pacman.mouth_angle >= 360:
                                pacman.mouth_angle = 0
                            pacman.mouth_open = (pacman.mouth_angle // 30) % 2 == 0
                    else:
                        pacman.update(maze)
                    
                    # Vérifier si Pacman entre dans un portail et le téléporter
                    if portal1_pos is not None and portal2_pos is not None:
                        if (pacman.x, pacman.y) == portal1_pos:
                            # Téléporter vers le portail 2
                            pacman.x, pacman.y = portal2_pos
                            play_game_sfx("portal_enter", min_interval_ms=180)
                        elif (pacman.x, pacman.y) == portal2_pos:
                            # Téléporter vers le portail 1
                            pacman.x, pacman.y = portal1_pos
                            play_game_sfx("portal_enter", min_interval_ms=180)

                    # Portail de sortie (objectif de niveau)
                    portal_level_clear = False
                    if (
                        0 <= pacman.y < GRID_HEIGHT
                        and 0 <= pacman.x < GRID_WIDTH
                        and maze[pacman.y][pacman.x] == EXIT_PORTAL_CELL
                    ):
                        maze[pacman.y][pacman.x] = 0
                        update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                        clear_maze_collectibles(maze, is_adventure_mode)
                        portal_level_clear = True
                        score += 100

                    # Téléporteurs / gravité créatifs
                    # Monde = Pac-Man + fantômes ; Joueur = Pac-Man seulement
                    if is_creative_mode:
                        if creative_teleport_cooldown > 0:
                            creative_teleport_cooldown -= 1
                        else:
                            dest = find_creative_teleport_destination(creative_teleports, pacman.x, pacman.y)
                            if dest is not None:
                                pacman.x, pacman.y = dest
                                creative_teleport_cooldown = 8

                        for ghost in ghosts:
                            cd = getattr(ghost, 'creative_world_tp_cd', 0)
                            if cd > 0:
                                ghost.creative_world_tp_cd = cd - 1
                            else:
                                dest = find_creative_teleport_destination(creative_teleports, ghost.x, ghost.y)
                                if dest is not None:
                                    ghost.x, ghost.y = dest
                                    ghost.creative_world_tp_cd = 8

                        if creative_player_teleport_cooldown > 0:
                            creative_player_teleport_cooldown -= 1
                        else:
                            dest = find_creative_teleport_destination(creative_player_teleports, pacman.x, pacman.y)
                            if dest is not None:
                                pacman.x, pacman.y = dest
                                creative_player_teleport_cooldown = 8

                        if creative_gravity.get('force', 0) != 0:
                            creative_gravity_timer += 1
                            if creative_gravity_timer >= creative_gravity_interval_frames(creative_gravity):
                                creative_gravity_timer = 0
                                apply_creative_gravity_step(pacman, maze, creative_gravity)
                                for ghost in ghosts:
                                    apply_creative_gravity_step(ghost, maze, creative_gravity)

                        if creative_player_gravity.get('force', 0) != 0:
                            creative_player_gravity_timer += 1
                            if creative_player_gravity_timer >= creative_gravity_interval_frames(creative_player_gravity):
                                creative_player_gravity_timer = 0
                                apply_creative_gravity_step(pacman, maze, creative_player_gravity)
                
                # La longue vue ou double longue vue est équipée seulement si elle est dans le slot "pouvoir"
                has_longue_vue = ('pouvoir' in inventaire_items and 
                                 (inventaire_items['pouvoir'].get('type') == 'longue vue' or 
                                  inventaire_items['pouvoir'].get('type') == 'double longue vue'))
                is_double_longue_vue = ('pouvoir' in inventaire_items and 
                                       inventaire_items['pouvoir'].get('type') == 'double longue vue')
                # Type de pouvoir équipé (crits: bon goût ; puenteur = répulsion fantômes)
                pouvoir_equipe_type = get_equipped_pouvoir_type(inventaire_items)
                has_puenteur = pouvoir_equipe_type == 'puenteur'
                has_bon_gout = pouvoir_equipe_type == 'bon goût'
                # Vérifier si "pièce mythique" est équipée dans un slot objet
                has_piece_mythique = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'pièce mythique') or
                                     ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'pièce mythique') or
                                     ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'pièce mythique'))
                # Vérifier les armures équipées et le bonus de vie correspondant
                armor_lives_bonus = calculate_armor_lives_bonus(inventaire_items)
                # Valeur théorique des vies max en tenant compte des armures
                current_max_lives = MAX_LIVES + armor_lives_bonus
                # Le bonus de vie ne s'applique qu'une seule fois au début du jeu, pas à chaque retour dans le jeu
                # On ne fait rien ici, le bonus est appliqué lors de l'initialisation des vies
                # Vérifier si "skin bleu" est équipé dans le slot "pouvoir"
                has_skin_bleu = ('pouvoir' in inventaire_items and 
                                 inventaire_items['pouvoir'].get('type') == 'skin bleu')
                
                # Vérifier si "skin orange" est équipé dans le slot "pouvoir"
                has_skin_orange = ('pouvoir' in inventaire_items and 
                                   inventaire_items['pouvoir'].get('type') == 'skin orange')
                
                # Vérifier si "skin rose" est équipé dans le slot "pouvoir"
                has_skin_rose = ('pouvoir' in inventaire_items and 
                                 inventaire_items['pouvoir'].get('type') == 'skin rose')
                
                # Vérifier si "skin rouge" est équipé dans le slot "pouvoir"
                has_skin_rouge = ('pouvoir' in inventaire_items and 
                                  inventaire_items['pouvoir'].get('type') == 'skin rouge')
                
                # Créer une case de glace derrière Pacman si "glace" est équipé et que Pacman s'est déplacé
                if has_glace:
                    new_pacman_pos = (pacman.x, pacman.y)
                    # Si Pacman s'est déplacé, créer une case de glace à sa position précédente
                    if old_pacman_pos != new_pacman_pos:
                        # Vérifier que la position précédente n'est pas un mur
                        last_x, last_y = old_pacman_pos
                        if 0 <= last_y < GRID_HEIGHT and 0 <= last_x < GRID_WIDTH:
                            if maze[last_y][last_x] != 1:  # Pas un mur
                                # Durée glace : ICE_DURATION + bonus "gel" si acheté
                                gel_level = capacite_items.count("gel") if capacite_items else 0
                                ice_duration = ICE_DURATION
                                if has_glace and gel_level > 0:
                                    ice_duration += gel_level * 10  # 1 seconde = 10 frames à 10 FPS
                                ice_tiles[old_pacman_pos] = ice_duration
                
                # Mettre à jour la position précédente de Pacman
                pacman_last_pos = (pacman.x, pacman.y)
                
                # Mettre à jour les cases de glace (décrémenter le timer et supprimer celles expirées)
                expired_tiles = []
                for tile_pos, timer in ice_tiles.items():
                    ice_tiles[tile_pos] = timer - 1
                    if ice_tiles[tile_pos] <= 0:
                        expired_tiles.append(tile_pos)
                for tile_pos in expired_tiles:
                    del ice_tiles[tile_pos]
                
                # Gérer la réapparition des pacgommes (seulement en mode aventure)
                if is_adventure_mode:
                    pacgomme_positions_to_remove = []
                    for pos, timer in pacgomme_timers.items():
                        pacgomme_timers[pos] = timer - 1
                        if pacgomme_timers[pos] <= 0:
                            x, y = pos
                            # Vérifier que la case est toujours valide (pas un mur) et qu'elle n'est pas occupée
                            if 0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT:
                                if maze[y][x] != 1:  # Pas un mur
                                    maze[y][x] = 3  # Faire réapparaître la pacgomme
                                    update_maze_cell_display(maze, x, y, is_adventure_mode)
                            pacgomme_positions_to_remove.append(pos)
                    # Supprimer les timers terminés
                    for pos in pacgomme_positions_to_remove:
                        del pacgomme_timers[pos]
                    
                    # En mode aventure, les fantômes ne réapparaissent pas après avoir été mangés
                    # (La logique de réapparition a été supprimée)
                
                # Gérer le système de feu
                # Vérifier si le gadget lave ou feu est équipé dans le slot gadget
                equipped_gadget_feu = get_equipped_gadget(inventaire_items)
                has_feu_gadget = (equipped_gadget_feu is not None and 
                                 (equipped_gadget_feu.get('type') == 'lave' or 
                                  equipped_gadget_feu.get('type') == 'feu'))
                gadget_feu_type = None
                if equipped_gadget_feu:
                    gadget_type_feu = equipped_gadget_feu.get('type')
                    if gadget_type_feu == 'lave' or gadget_type_feu == 'feu':
                        gadget_feu_type = gadget_type_feu
                
                # Décrémenter les cooldowns (1 frame / tick). La capacité Gadget
                # réduit la durée initiale (-1 s/niveau), pas la vitesse de drain.
                if gadget_cooldown > 0:
                    gadget_cooldown = max(0, gadget_cooldown - 1)
                if mort_cooldown > 0:
                    mort_cooldown = max(0, mort_cooldown - 1)
                if bombe_cooldown > 0:
                    bombe_cooldown = max(0, bombe_cooldown - 1)
                
                # Décrémenter le timer d'activation du feu
                if fire_timer > 0:
                    fire_timer -= 1
                    if fire_timer <= 0:
                        fire_active = False
                
                
                # Si le feu est actif, créer des cases de feu sur le chemin de Pacman
                if fire_active and has_feu_gadget:
                    if gadget_feu_type == 'lave':
                        # Créer du feu à la position actuelle de Pacman si ce n'est pas un mur
                        if 0 <= pacman.y < GRID_HEIGHT and 0 <= pacman.x < GRID_WIDTH:
                            if maze[pacman.y][pacman.x] != 1:  # Pas un mur
                                fire_tiles[(pacman.x, pacman.y)] = calculate_fire_duration(inventaire_items, FIRE_DURATION)
                    elif gadget_feu_type == 'feu':
                        # Créer du feu DERRIÈRE Pacman (à sa position précédente) si Pacman s'est déplacé
                        if old_pacman_pos != (pacman.x, pacman.y):
                            last_x, last_y = old_pacman_pos
                            if 0 <= last_y < GRID_HEIGHT and 0 <= last_x < GRID_WIDTH:
                                if maze[last_y][last_x] != 1:  # Pas un mur
                                    fire_tiles[(last_x, last_y)] = calculate_fire_duration(inventaire_items, FIRE_DURATION)
                
                # Mettre à jour les cases de feu (décrémenter le timer et supprimer celles expirées)
                expired_fire_tiles = []
                for tile_pos, timer in fire_tiles.items():
                    fire_tiles[tile_pos] = timer - 1
                    if fire_tiles[tile_pos] <= 0:
                        expired_fire_tiles.append(tile_pos)
                for tile_pos in expired_fire_tiles:
                    del fire_tiles[tile_pos]
                
                # Calculer la position devant Pacman selon sa direction
                front_x = pacman.x
                front_y = pacman.y
                if pacman.direction != (0, 0):
                    front_x = pacman.x + pacman.direction[0]
                    front_y = pacman.y + pacman.direction[1]
                    # Gérer la téléportation aux bords
                    if front_x < 0:
                        front_x = GRID_WIDTH - 1
                    elif front_x >= GRID_WIDTH:
                        front_x = 0
                    if front_y < 0:
                        front_y = GRID_HEIGHT - 1
                    elif front_y >= GRID_HEIGHT:
                        front_y = 0
                
                # Bonus "lunette" (toujours actif si acheté) avec longue vue
                lunette_level = capacite_items.count("lunette") if capacite_items else 0
                distance = 1
                if has_longue_vue and lunette_level > 0:
                    distance = 1 + lunette_level  # Distance = 1 + niveau de lunette
                
                # Pour la double longue vue, calculer les positions dans les 4 directions
                directions = []
                if is_double_longue_vue:
                    # Toutes les directions avec la distance augmentée par lunette
                    directions = []
                    for d in range(1, distance + 1):
                        directions.append((pacman.x + d, pacman.y))  # Droite
                        directions.append((pacman.x - d, pacman.y))  # Gauche
                        directions.append((pacman.x, pacman.y + d))  # Bas
                        directions.append((pacman.x, pacman.y - d))  # Haut
                    # Gérer la téléportation aux bords pour chaque direction
                    for i, (dx, dy) in enumerate(directions):
                        directions[i] = (dx % GRID_WIDTH, dy % GRID_HEIGHT)
                elif has_longue_vue and pacman.direction != (0, 0):
                    # Devant pour la longue vue simple avec distance augmentée par lunette
                    directions = []
                    for d in range(1, distance + 1):
                        dir_x = (pacman.x + pacman.direction[0] * d) % GRID_WIDTH
                        dir_y = (pacman.y + pacman.direction[1] * d) % GRID_HEIGHT
                        directions.append((dir_x, dir_y))
                
                # Vérifier si Pacman mange un point (à sa position ou devant si longue vue)
                if maze[pacman.y][pacman.x] == 2:
                    maze[pacman.y][pacman.x] = 0
                    update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                    score += 10
                    music.play_pellet(game_settings.get("sfx_volume", 0.6))
                    progress_daily_quest("eat_dots", 1, save_now=False)
                    gameplay_tuto.on_dot_eaten()
                    # Gagner un jeton pour chaque point mangé (2 si pièce mythique équipée) - sauf en mode aventure
                    if not is_adventure_mode:
                        if has_piece_mythique:
                            add_run_pacoins(2)
                        else:
                            add_run_pacoins(1)
                    
                    # Coup critique (bon goût équipé ; 1% si possédé)
                    crit_ok, crit_pacoins = roll_coup_critique(
                        pouvoir_equipe_type, pouvoir_items, has_piece_mythique
                    )
                    if crit_ok:
                        is_rainbow_critique = True
                        rainbow_timer = RAINBOW_CRIT_DURATION
                        play_game_sfx("critique", min_interval_ms=140)
                        if not is_adventure_mode and crit_pacoins:
                            add_run_pacoins(crit_pacoins)
                        reward_animations.append({
                            'text': f"CRITIQUE! +{crit_pacoins}",
                            'x': WINDOW_WIDTH // 2,
                            'y': WINDOW_HEIGHT // 2 - 40,
                            'color': (255, 80, 200),
                            'timer': 0,
                        })
                    
                    indigestion_chance = calculate_indigestion_chance(
                        capacite_items, inventaire_items
                    )
                    if random.random() < indigestion_chance and not has_indigestion:
                        # Indigestion : perdre 10 jetons et devenir vert pendant 1 minute
                        play_game_sfx("indigestion", min_interval_ms=300)
                        jeton_count = max(0, jeton_count - 10)
                        has_indigestion = True
                        indigestion_timer = 600  # 1 minute (60 secondes = 600 frames à 10 FPS)
                        # Vérifier qu'il n'y a pas déjà un fantôme d'indigestion
                        if not any(ghost.harmless for ghost in ghosts):
                            # Créer un fantôme d'indigestion inoffensif près de Pacman
                            # Chercher une position valide (pas un mur) près de Pacman
                            indigestion_ghost_x = None
                            indigestion_ghost_y = None
                            attempts = 0
                            max_attempts = 50
                            while indigestion_ghost_x is None and attempts < max_attempts:
                                attempts += 1
                                # Position aléatoire près de Pacman (à une distance de 2-5 cases)
                                angle = random.random() * 2 * math.pi
                                distance = random.randint(2, 5)
                                test_x = int(pacman.x + distance * math.cos(angle))
                                test_y = int(pacman.y + distance * math.sin(angle))
                                # S'assurer que la position est dans les limites
                                test_x = max(0, min(GRID_WIDTH - 1, test_x))
                                test_y = max(0, min(GRID_HEIGHT - 1, test_y))
                                # Vérifier que la position n'est pas un mur
                                if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                    if maze[test_y][test_x] != 1:  # Pas un mur
                                        indigestion_ghost_x = test_x
                                        indigestion_ghost_y = test_y
                            # Si on n'a pas trouvé de position valide après plusieurs tentatives, utiliser une position proche de Pacman
                            if indigestion_ghost_x is None:
                                # Essayer les positions autour de Pacman
                                for dx in range(-3, 4):
                                    for dy in range(-3, 4):
                                        test_x = pacman.x + dx
                                        test_y = pacman.y + dy
                                        if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                            if maze[test_y][test_x] != 1:  # Pas un mur
                                                indigestion_ghost_x = test_x
                                                indigestion_ghost_y = test_y
                                                break
                                    if indigestion_ghost_x is not None:
                                        break
                            # Si on a trouvé une position valide, créer le fantôme
                            if indigestion_ghost_x is not None:
                                # Utiliser la couleur la plus courante dans le niveau
                                indigestion_ghost_color = get_most_common_ghost_color(ghosts, level)
                                indigestion_ghost = Ghost(indigestion_ghost_x, indigestion_ghost_y, indigestion_ghost_color, harmless=True)
                                ghosts.append(indigestion_ghost)
                    # Vérifier si on a atteint le seuil de jetons pour gagner une vie (100 en facile, 1000 en difficile, 2000 en hardcore, 200 sinon)
                    if difficulty == "facile":
                        jeton_threshold = 100
                    elif difficulty == "difficile":
                        jeton_threshold = 1000
                    elif difficulty == "hardcore":
                        jeton_threshold = 2000  # Pas de bonus de vie en hardcore (seuil très élevé)
                    else:
                        jeton_threshold = 200
                    if jeton_count >= jeton_threshold:
                        # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                        if lives < current_max_lives and difficulty != "difficile" and difficulty != "hardcore":
                            lives += 1
                            play_game_sfx("extra_life", min_interval_ms=250)
                        # Mettre les jetons et couronnes dans la poche (sauf en mode aventure)
                        if not is_adventure_mode:
                            jeton_poche += jeton_count
                        crown_poche += crown_count
                        jeton_count = 0  # Réinitialiser le compteur de jetons
                        crown_count = 0  # Réinitialiser le compteur de couronnes
                    if count_points(maze) == 0 and portal_level_clear:
                        if is_ranked_mode:
                            finish_ranked_match(True)
                    if count_points(maze) == 0 and portal_level_clear and current_state == GAME and not is_creative_mode:
                        # Portail atteint : passer au niveau suivant (ou victoire)
                        completed_level = level
                        level += 1
                        grant_level_clear_trophies(completed_level)
                        if completed_level == 1 and not first_level_success_unlocked:
                            first_level_success_unlocked = True
                        if completed_level == 1:
                            gameplay_tuto.on_level1_completed()
                        jeton_poche, crown_poche = apply_coffre_level_rewards(
                            inventaire_items, jeton_poche, crown_poche
                        )
                        # Récompense au niveau 17 en mode facile
                        if difficulty == "facile" and level == 17:
                            crown_poche += 1  # Gagner 1 couronne
                            jeton_poche += 50  # Gagner 50 pacoins
                        # Récompense au niveau 25 en mode moyen
                        if difficulty == "moyen" and level == 25:
                            crown_poche += 55  # Gagner 55 couronnes
                            jeton_poche += 1000  # Gagner 1000 pacoins
                        # Récompense au niveau 30 en mode difficile
                        if difficulty == "difficile" and level == 30:
                            crown_poche += 60  # Gagner 60 couronnes
                            jeton_poche += 1500  # Gagner 1500 pacoins
                        # Récompense au niveau 50 en mode hardcore
                        if difficulty == "hardcore" and level == 50:
                            crown_poche += 1000  # Gagner 1000 couronnes
                            jeton_poche += 200000  # Gagner 200000 pacoins
                        # Vérifier si on a gagné au niveau 24 (en moyenne)
                        if difficulty == "moyen" and level == 24:
                            won = True
                            crown_poche += 10  # Gagner 10 couronnes
                            jeton_poche += 500  # Gagner 500 pacoins
                        # Vérifier si on a gagné (niveau 20 en mode facile)
                        if difficulty == "facile" and level >= 20:
                            won = True
                        if difficulty == "difficile" and level >= 31:
                            won = True
                        if difficulty == "hardcore" and level >= 51:
                            won = True
                        # Vérifier si on a gagné au niveau 20 sans difficulté choisie
                        if difficulty is None and level >= 20:
                            won = True
                            crown_poche += 10  # Gagner 10 couronnes
                            jeton_poche += 500  # Gagner 500 pacoins
                        if won:
                            # Dernier niveau : pas de transition / pas de niveau suivant
                            level = completed_level
                            level_transition = False
                            level_transition_timer = 0
                        else:
                            level_transition = True
                            level_transition_timer = 60  # 2 secondes de transition
                            play_game_sfx("level_up")
                            # Sauvegarder l'état de l'indigestion avant de passer au niveau suivant
                            indigestion_active = has_indigestion and indigestion_timer > 0
                            saved_indigestion_timer = indigestion_timer
                            # Supprimer le fantôme d'indigestion s'il existe avant de passer au niveau suivant
                            ghosts[:] = [ghost for ghost in ghosts if not ghost.harmless]
                            maze, pacman, ghosts = start_next_level(level)
                            # Initialiser les coordonnées de la map pour le système 4x4 aux niveaux multiples de 10 en mode aventure
                            if is_adventure_mode and level % 10 == 0 and level > 0:
                                map_x = 0
                                map_y = 0
                                # Charger la première map de la grille 4x4
                                map_index = map_y * 4 + map_x
                                maze_index = map_index % len(MAZES)
                                maze = [row[:] for row in MAZES[maze_index]]
                            # Ajouter un fantôme bleu supplémentaire pour le mode moyen (niveau 3+)
                            if difficulty == "moyen" and level >= 3:
                                new_ghost = Ghost(12, 9, BLUE)
                                ghosts.append(new_ghost)
                                new_ghost.set_path(maze)
                            # Ajouter 2 fantômes orange supplémentaires pour le mode difficile (niveau 3+)
                            if difficulty == "difficile" and level >= 3:
                                ORANGE = (255, 165, 0)
                                # Trouver une position libre pour les nouveaux fantômes
                                existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                                new_x = 12
                                new_y = 9
                                # Chercher une position libre
                                while (new_x, new_y) in existing_positions:
                                    new_x += 1
                                    if new_x >= GRID_WIDTH:
                                        new_x = 0
                                        new_y += 1
                                new_ghost1 = Ghost(new_x, new_y, GHOST_ORANGE)
                                ghosts.append(new_ghost1)
                                # Chercher une autre position libre pour le deuxième fantôme
                                existing_positions.append((new_x, new_y))
                                new_x2 = new_x + 1
                                new_y2 = new_y
                                while (new_x2, new_y2) in existing_positions:
                                    new_x2 += 1
                                    if new_x2 >= GRID_WIDTH:
                                        new_x2 = 0
                                        new_y2 += 1
                                new_ghost2 = Ghost(new_x2, new_y2, GHOST_ORANGE)
                                ghosts.append(new_ghost2)
                                new_ghost2.set_path(maze)
                            # Ajouter 3 fantômes orange supplémentaires pour le mode hardcore (niveau 3+)
                            if difficulty == "hardcore" and level >= 3:
                                ORANGE = (255, 165, 0)
                                # Trouver une position libre pour les nouveaux fantômes
                                existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                                # Ajouter 3 fantômes orange
                                for i in range(3):
                                    new_x = 12 + i
                                    new_y = 9
                                    # Chercher une position libre
                                    while (new_x, new_y) in existing_positions:
                                        new_x += 1
                                        if new_x >= GRID_WIDTH:
                                            new_x = 0
                                            new_y += 1
                                            if new_y >= GRID_HEIGHT:
                                                new_y = 0
                                    # Ajouter le fantôme orange
                                    new_ghost = Ghost(new_x, new_y, GHOST_ORANGE)
                                    ghosts.append(new_ghost)
                                    new_ghost.set_path(maze)
                                    existing_positions.append((new_x, new_y))
                            # Si l'indigestion était active, la recréer dans le nouveau niveau (après l'ajout des fantômes supplémentaires)
                            if indigestion_active:
                                has_indigestion = True
                                indigestion_timer = saved_indigestion_timer
                                # Créer un fantôme d'indigestion inoffensif près de Pacman dans le nouveau niveau
                                # Chercher une position valide (pas un mur) près de Pacman
                                indigestion_ghost_x = None
                                indigestion_ghost_y = None
                                attempts = 0
                                max_attempts = 50
                                while indigestion_ghost_x is None and attempts < max_attempts:
                                    attempts += 1
                                    # Position aléatoire près de Pacman (à une distance de 2-5 cases)
                                    angle = random.random() * 2 * math.pi
                                    distance = random.randint(2, 5)
                                    test_x = int(pacman.x + distance * math.cos(angle))
                                    test_y = int(pacman.y + distance * math.sin(angle))
                                    # S'assurer que la position est dans les limites
                                    test_x = max(0, min(GRID_WIDTH - 1, test_x))
                                    test_y = max(0, min(GRID_HEIGHT - 1, test_y))
                                    # Vérifier que la position n'est pas un mur
                                    if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                        if maze[test_y][test_x] != 1:  # Pas un mur
                                            indigestion_ghost_x = test_x
                                            indigestion_ghost_y = test_y
                                # Si on n'a pas trouvé de position valide après plusieurs tentatives, utiliser une position proche de Pacman
                                if indigestion_ghost_x is None:
                                    # Essayer les positions autour de Pacman
                                    for dx in range(-3, 4):
                                        for dy in range(-3, 4):
                                            test_x = pacman.x + dx
                                            test_y = pacman.y + dy
                                            if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                                if maze[test_y][test_x] != 1:  # Pas un mur
                                                    indigestion_ghost_x = test_x
                                                    indigestion_ghost_y = test_y
                                                    break
                                        if indigestion_ghost_x is not None:
                                            break
                                # Si on a trouvé une position valide, créer le fantôme
                                if indigestion_ghost_x is not None:
                                    # Utiliser la couleur la plus courante dans le niveau (après l'ajout des fantômes supplémentaires)
                                    indigestion_ghost_color = get_most_common_ghost_color(ghosts, level)
                                    indigestion_ghost = Ghost(indigestion_ghost_x, indigestion_ghost_y, indigestion_ghost_color, harmless=True)
                                    ghosts.append(indigestion_ghost)
                            else:
                                has_indigestion = False
                                indigestion_timer = 0
                            vulnerable_timer = 0
                            ice_tiles = {}  # Réinitialiser les cases de glace au nouveau niveau
                            pacman_last_pos = (pacman.x, pacman.y)  # Réinitialiser la position précédente
                # Vérifier si Pacman mange une pacgomme (à sa position ou devant si longue vue)
                elif maze[pacman.y][pacman.x] == 3:
                    # Enregistrer la position de la pacgomme mangée pour la faire réapparaître (seulement en mode aventure)
                    if is_adventure_mode:
                        pacgomme_timers[(pacman.x, pacman.y)] = PACGOMME_RESPAWN_TIME
                    maze[pacman.y][pacman.x] = 0
                    update_maze_cell_display(maze, pacman.x, pacman.y, is_adventure_mode)
                    score += 50
                    progress_daily_quest("eat_orbs", 1, save_now=True)
                    # Gagner 5 jetons pour chaque pacgomme mangée (10 si pièce mythique équipée) - sauf en mode aventure
                    if not is_adventure_mode:
                        if has_piece_mythique:
                            add_run_pacoins(10)
                        else:
                            add_run_pacoins(5)
                    
                    # Coup critique (bon goût équipé ; 1% si possédé)
                    crit_ok, crit_pacoins = roll_coup_critique(
                        pouvoir_equipe_type, pouvoir_items, has_piece_mythique
                    )
                    if crit_ok:
                        is_rainbow_critique = True
                        rainbow_timer = RAINBOW_CRIT_DURATION
                        play_game_sfx("critique", min_interval_ms=140)
                        if not is_adventure_mode and crit_pacoins:
                            add_run_pacoins(crit_pacoins)
                        reward_animations.append({
                            'text': f"CRITIQUE! +{crit_pacoins}",
                            'x': WINDOW_WIDTH // 2,
                            'y': WINDOW_HEIGHT // 2 - 40,
                            'color': (255, 80, 200),
                            'timer': 0,
                        })
                    # Vérifier si on a atteint le seuil de jetons pour gagner une vie (100 en facile, 1000 en difficile, 2000 en hardcore, 200 sinon)
                    if difficulty == "facile":
                        jeton_threshold = 100
                    elif difficulty == "difficile":
                        jeton_threshold = 1000
                    elif difficulty == "hardcore":
                        jeton_threshold = 2000  # Pas de bonus de vie en hardcore (seuil très élevé)
                    else:
                        jeton_threshold = 200
                    if jeton_count >= jeton_threshold:
                        # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                        if lives < current_max_lives and difficulty != "difficile" and difficulty != "hardcore":
                            lives += 1
                            play_game_sfx("extra_life", min_interval_ms=250)
                        # Mettre les jetons et couronnes dans la poche (sauf en mode aventure)
                        if not is_adventure_mode:
                            jeton_poche += jeton_count
                        crown_poche += crown_count
                        jeton_count = 0  # Réinitialiser le compteur de jetons
                        crown_count = 0  # Réinitialiser le compteur de couronnes
                    
                    # Mode difficile : bonus spécial à 4000 pacoins
                    if difficulty == "difficile" and jeton_count >= 4000:
                        # Transférer les pacoins et couronnes à la poche (sauf en mode aventure)
                        if not is_adventure_mode:
                            jeton_poche += jeton_count
                        crown_poche += crown_count
                        # Gagner 1 cœur
                        if lives < current_max_lives:
                            lives += 1
                        # Réinitialiser les compteurs
                        jeton_count = 0
                        crown_count = 0
                    
                    # Orbe = onde de 10 cases en 1,5 s (Orbe+ agrandit la zone, ne casse pas les murs)
                    play_game_sfx("orbe_blast", min_interval_ms=80)
                    blast_r = calculate_orbe_blast_radius(capacite_items)
                    push_orbe_fx(orbe_fx, pacman.x, pacman.y, blast_r)
                    vulnerable_timer = 0
                    gameplay_tuto.on_pacgomme_eaten(kills=0)
                
                # Si longue vue est équipée, récupérer les objets dans les directions appropriées
                if has_longue_vue and len(directions) > 0:
                    for check_x, check_y in directions:
                        if 0 <= check_y < GRID_HEIGHT and 0 <= check_x < GRID_WIDTH:
                            if maze[check_y][check_x] == 2:  # Point
                                maze[check_y][check_x] = 0
                                update_maze_cell_display(maze, check_x, check_y, is_adventure_mode)
                                score += 10
                                music.play_pellet(game_settings.get("sfx_volume", 0.6))
                                progress_daily_quest("eat_dots", 1, save_now=False)
                                # Gagner un jeton pour chaque point mangé (2 si pièce mythique équipée) - sauf en mode aventure
                                if not is_adventure_mode:
                                    if has_piece_mythique:
                                        add_run_pacoins(2)
                                    else:
                                        add_run_pacoins(1)
                                
                                # Coup critique (bon goût équipé ; 1% si possédé)
                                crit_ok, crit_pacoins = roll_coup_critique(
                                    pouvoir_equipe_type, pouvoir_items, has_piece_mythique
                                )
                                if crit_ok:
                                    is_rainbow_critique = True
                                    rainbow_timer = RAINBOW_CRIT_DURATION
                                    if not is_adventure_mode and crit_pacoins:
                                        add_run_pacoins(crit_pacoins)
                                    reward_animations.append({
                                        'text': f"CRITIQUE! +{crit_pacoins}",
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2 - 40,
                                        'color': (255, 80, 200),
                                        'timer': 0,
                                    })
                                
                                indigestion_chance = calculate_indigestion_chance(
                                    capacite_items, inventaire_items
                                )
                                if random.random() < indigestion_chance and not has_indigestion:
                                    # Indigestion : perdre 10 jetons et devenir vert pendant 1 minute
                                    play_game_sfx("indigestion", min_interval_ms=300)
                                    jeton_count = max(0, jeton_count - 10)
                                    has_indigestion = True
                                    indigestion_timer = 600  # 1 minute (60 secondes = 600 frames à 10 FPS)
                                    # Vérifier qu'il n'y a pas déjà un fantôme d'indigestion
                                    if not any(ghost.harmless for ghost in ghosts):
                                        # Créer un fantôme d'indigestion inoffensif près de Pacman
                                        # Chercher une position valide (pas un mur) près de Pacman
                                        indigestion_ghost_x = None
                                        indigestion_ghost_y = None
                                        attempts = 0
                                        max_attempts = 50
                                        while indigestion_ghost_x is None and attempts < max_attempts:
                                            attempts += 1
                                            # Position aléatoire près de Pacman (à une distance de 2-5 cases)
                                            angle = random.random() * 2 * math.pi
                                            distance = random.randint(2, 5)
                                            test_x = int(pacman.x + distance * math.cos(angle))
                                            test_y = int(pacman.y + distance * math.sin(angle))
                                            # S'assurer que la position est dans les limites
                                            test_x = max(0, min(GRID_WIDTH - 1, test_x))
                                            test_y = max(0, min(GRID_HEIGHT - 1, test_y))
                                            # Vérifier que la position n'est pas un mur
                                            if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                                if maze[test_y][test_x] != 1:  # Pas un mur
                                                    indigestion_ghost_x = test_x
                                                    indigestion_ghost_y = test_y
                                        # Si on n'a pas trouvé de position valide après plusieurs tentatives, utiliser une position proche de Pacman
                                        if indigestion_ghost_x is None:
                                            # Essayer les positions autour de Pacman
                                            for dx in range(-3, 4):
                                                for dy in range(-3, 4):
                                                    test_x = pacman.x + dx
                                                    test_y = pacman.y + dy
                                                    if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                                        if maze[test_y][test_x] != 1:  # Pas un mur
                                                            indigestion_ghost_x = test_x
                                                            indigestion_ghost_y = test_y
                                                            break
                                                if indigestion_ghost_x is not None:
                                                    break
                                        # Si on a trouvé une position valide, créer le fantôme
                                        if indigestion_ghost_x is not None:
                                            # Utiliser la couleur la plus courante dans le niveau
                                            indigestion_ghost_color = get_most_common_ghost_color(ghosts, level)
                                            indigestion_ghost = Ghost(indigestion_ghost_x, indigestion_ghost_y, indigestion_ghost_color, harmless=True)
                                            ghosts.append(indigestion_ghost)
                                # Vérifier si on a atteint le seuil de jetons pour gagner une vie
                                if difficulty == "facile":
                                    jeton_threshold = 100
                                elif difficulty == "difficile":
                                    jeton_threshold = 1000
                                else:
                                    jeton_threshold = 200
                                if jeton_count >= jeton_threshold:
                                    # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                                    if lives < MAX_LIVES and difficulty != "difficile" and difficulty != "hardcore":
                                        lives += 1
                                    if not is_adventure_mode:
                                        jeton_poche += jeton_count
                                    crown_poche += crown_count
                                    jeton_count = 0
                                    crown_count = 0
                                
                                # Mode difficile : bonus spécial à 4000 pacoins
                                if difficulty == "difficile" and jeton_count >= 4000:
                                    # Transférer les pacoins et couronnes à la poche (sauf en mode aventure)
                                    if not is_adventure_mode:
                                        jeton_poche += jeton_count
                                    crown_poche += crown_count
                                    # Gagner 1 cœur
                                    if lives < MAX_LIVES:
                                        lives += 1
                                    # Réinitialiser les compteurs
                                    jeton_count = 0
                                    crown_count = 0
                                
                                if count_points(maze) == 0 and portal_level_clear:
                                    completed_level = level
                                    level += 1
                                    grant_level_clear_trophies(completed_level)
                                    jeton_poche, crown_poche = apply_coffre_level_rewards(
                                        inventaire_items, jeton_poche, crown_poche
                                    )
                                    # Récompense au niveau 17 en mode facile
                                    if difficulty == "facile" and level == 17:
                                        crown_poche += 1  # Gagner 1 couronne
                                        jeton_poche += 50  # Gagner 50 pacoins
                                    # Récompense au niveau 25 en mode moyen
                                    if difficulty == "moyen" and level == 25:
                                        crown_poche += 55  # Gagner 55 couronnes
                                        jeton_poche += 1000  # Gagner 1000 pacoins
                                    # Récompense au niveau 30 en mode difficile
                                    if difficulty == "difficile" and level == 30:
                                        crown_poche += 60  # Gagner 60 couronnes
                                        jeton_poche += 1500  # Gagner 1500 pacoins
                                    # Récompense au niveau 50 en mode hardcore
                                    if difficulty == "hardcore" and level == 50:
                                        crown_poche += 1000  # Gagner 1000 couronnes
                                        jeton_poche += 200000  # Gagner 200000 pacoins
                                    # Vérifier si on a gagné au niveau 24 (en moyenne)
                                    if difficulty == "moyen" and level == 24:
                                        won = True
                                        crown_poche += 10  # Gagner 10 couronnes
                                        jeton_poche += 500  # Gagner 500 pacoins
                                    # Vérifier si on a gagné (niveau 20 en mode facile)
                                    if difficulty == "facile" and level >= 20:
                                        won = True
                                    if difficulty == "difficile" and level >= 31:
                                        won = True
                                    if difficulty == "hardcore" and level >= 51:
                                        won = True
                                    # Vérifier si on a gagné au niveau 20 sans difficulté choisie
                                    if difficulty is None and level >= 20:
                                        won = True
                                        crown_poche += 10  # Gagner 10 couronnes
                                        jeton_poche += 500  # Gagner 500 pacoins
                                    level_transition = True
                                    level_transition_timer = 60
                                    # Sauvegarder l'état de l'indigestion avant de passer au niveau suivant
                                    indigestion_active = has_indigestion and indigestion_timer > 0
                                    saved_indigestion_timer = indigestion_timer
                                    # Supprimer le fantôme d'indigestion s'il existe avant de passer au niveau suivant
                                    ghosts[:] = [ghost for ghost in ghosts if not ghost.harmless]
                                    maze, pacman, ghosts = start_next_level(level)
                                    # Ajouter un fantôme bleu supplémentaire pour le mode moyen (niveau 3+)
                                    if difficulty == "moyen" and level >= 3:
                                        new_ghost = Ghost(12, 9, BLUE)
                                        ghosts.append(new_ghost)
                                        new_ghost.set_path(maze)
                                    # Ajouter 2 fantômes orange supplémentaires pour le mode difficile (niveau 3+)
                                    if difficulty == "difficile" and level >= 3:
                                        ORANGE = (255, 165, 0)
                                        # Trouver une position libre pour les nouveaux fantômes
                                        existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                                        new_x = 12
                                        new_y = 9
                                        # Chercher une position libre
                                        while (new_x, new_y) in existing_positions:
                                            new_x += 1
                                            if new_x >= GRID_WIDTH:
                                                new_x = 0
                                                new_y += 1
                                        new_ghost1 = Ghost(new_x, new_y, GHOST_ORANGE)
                                        ghosts.append(new_ghost1)
                                        # Chercher une autre position libre pour le deuxième fantôme
                                        existing_positions.append((new_x, new_y))
                                        new_x2 = new_x + 1
                                        new_y2 = new_y
                                        while (new_x2, new_y2) in existing_positions:
                                            new_x2 += 1
                                            if new_x2 >= GRID_WIDTH:
                                                new_x2 = 0
                                                new_y2 += 1
                                        new_ghost2 = Ghost(new_x2, new_y2, GHOST_ORANGE)
                                        ghosts.append(new_ghost2)
                                        new_ghost2.set_path(maze)
                                    # Ajouter 3 fantômes orange supplémentaires pour le mode hardcore (niveau 3+)
                                    if difficulty == "hardcore" and level >= 3:
                                        ORANGE = (255, 165, 0)
                                        # Trouver une position libre pour les nouveaux fantômes
                                        existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                                        # Ajouter 3 fantômes orange
                                        for i in range(3):
                                            new_x = 12 + i
                                            new_y = 9
                                            # Chercher une position libre
                                            while (new_x, new_y) in existing_positions:
                                                new_x += 1
                                                if new_x >= GRID_WIDTH:
                                                    new_x = 0
                                                    new_y += 1
                                                    if new_y >= GRID_HEIGHT:
                                                        new_y = 0
                                            # Ajouter le fantôme orange
                                            new_ghost = Ghost(new_x, new_y, GHOST_ORANGE)
                                            ghosts.append(new_ghost)
                                            new_ghost.set_path(maze)
                                            existing_positions.append((new_x, new_y))
                                    # Si l'indigestion était active, la recréer dans le nouveau niveau (après l'ajout des fantômes supplémentaires)
                                    if indigestion_active:
                                        has_indigestion = True
                                        indigestion_timer = saved_indigestion_timer
                                        # Créer un fantôme d'indigestion inoffensif près de Pacman dans le nouveau niveau
                                        # Chercher une position valide (pas un mur) près de Pacman
                                        indigestion_ghost_x = None
                                        indigestion_ghost_y = None
                                        attempts = 0
                                        max_attempts = 50
                                        while indigestion_ghost_x is None and attempts < max_attempts:
                                            attempts += 1
                                            # Position aléatoire près de Pacman (à une distance de 2-5 cases)
                                            angle = random.random() * 2 * math.pi
                                            distance = random.randint(2, 5)
                                            test_x = int(pacman.x + distance * math.cos(angle))
                                            test_y = int(pacman.y + distance * math.sin(angle))
                                            # S'assurer que la position est dans les limites
                                            test_x = max(0, min(GRID_WIDTH - 1, test_x))
                                            test_y = max(0, min(GRID_HEIGHT - 1, test_y))
                                            # Vérifier que la position n'est pas un mur
                                            if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                                if maze[test_y][test_x] != 1:  # Pas un mur
                                                    indigestion_ghost_x = test_x
                                                    indigestion_ghost_y = test_y
                                        # Si on n'a pas trouvé de position valide après plusieurs tentatives, utiliser une position proche de Pacman
                                        if indigestion_ghost_x is None:
                                            # Essayer les positions autour de Pacman
                                            for dx in range(-3, 4):
                                                for dy in range(-3, 4):
                                                    test_x = pacman.x + dx
                                                    test_y = pacman.y + dy
                                                    if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                                        if maze[test_y][test_x] != 1:  # Pas un mur
                                                            indigestion_ghost_x = test_x
                                                            indigestion_ghost_y = test_y
                                                            break
                                                if indigestion_ghost_x is not None:
                                                    break
                                        # Si on a trouvé une position valide, créer le fantôme
                                        if indigestion_ghost_x is not None:
                                            # Utiliser la couleur la plus courante dans le niveau (après l'ajout des fantômes supplémentaires)
                                            indigestion_ghost_color = get_most_common_ghost_color(ghosts, level)
                                            indigestion_ghost = Ghost(indigestion_ghost_x, indigestion_ghost_y, indigestion_ghost_color, harmless=True)
                                            ghosts.append(indigestion_ghost)
                                    else:
                                        has_indigestion = False
                                        indigestion_timer = 0
                                    vulnerable_timer = 0
                                    ice_tiles = {}  # Réinitialiser les cases de glace au nouveau niveau
                                    pacman_last_pos = (pacman.x, pacman.y)  # Réinitialiser la position précédente
                            elif maze[check_y][check_x] == 3:  # Pacgomme
                                # Enregistrer la position de la pacgomme mangée pour la faire réapparaître (seulement en mode aventure)
                                if is_adventure_mode:
                                    pacgomme_timers[(check_x, check_y)] = PACGOMME_RESPAWN_TIME
                                maze[check_y][check_x] = 0
                                update_maze_cell_display(maze, check_x, check_y, is_adventure_mode)
                                score += 50
                                progress_daily_quest("eat_orbs", 1, save_now=True)
                                # Gagner 5 jetons pour chaque pacgomme mangée (10 si pièce mythique équipée) - sauf en mode aventure
                                if not is_adventure_mode:
                                    if has_piece_mythique:
                                        add_run_pacoins(10)
                                    else:
                                        add_run_pacoins(5)
                                
                                # Coup critique (bon goût équipé ; 1% si possédé)
                                crit_ok, crit_pacoins = roll_coup_critique(
                                    pouvoir_equipe_type, pouvoir_items, has_piece_mythique
                                )
                                if crit_ok:
                                    is_rainbow_critique = True
                                    rainbow_timer = RAINBOW_CRIT_DURATION
                                    if not is_adventure_mode and crit_pacoins:
                                        add_run_pacoins(crit_pacoins)
                                    reward_animations.append({
                                        'text': f"CRITIQUE! +{crit_pacoins}",
                                        'x': WINDOW_WIDTH // 2,
                                        'y': WINDOW_HEIGHT // 2 - 40,
                                        'color': (255, 80, 200),
                                        'timer': 0,
                                    })
                                # Vérifier si on a atteint le seuil de jetons pour gagner une vie
                                if difficulty == "facile":
                                    jeton_threshold = 100
                                elif difficulty == "difficile":
                                    jeton_threshold = 1000
                                else:
                                    jeton_threshold = 200
                                if jeton_count >= jeton_threshold:
                                    # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                                    if lives < MAX_LIVES and difficulty != "difficile" and difficulty != "hardcore":
                                        lives += 1
                                    if not is_adventure_mode:
                                        jeton_poche += jeton_count
                                    crown_poche += crown_count
                                    jeton_count = 0
                                    crown_count = 0
                                # Orbe (longue vue) = onde de 10 cases en 1,5 s
                                play_game_sfx("orbe_blast", min_interval_ms=80)
                                blast_r = calculate_orbe_blast_radius(capacite_items)
                                push_orbe_fx(orbe_fx, check_x, check_y, blast_r)
                                vulnerable_timer = 0

                # Pastilles et pacgommes toutes mangées → le portail apparaît
                if count_points(maze) == 0 and not maze_has_exit_portal(maze) and not portal_level_clear:
                    preferred_exit = creative_planned_exit if is_creative_mode else None
                    place_exit_portal(
                        maze,
                        avoid_positions=[(pacman.x, pacman.y)],
                        preferred=preferred_exit,
                    )
                    play_game_sfx("portal_appear")
                    gameplay_tuto.on_portal_appeared()
                
                # Niveau suivant seulement via le portail
                if count_points(maze) == 0 and portal_level_clear and current_state == GAME:
                    # Test / map créative : étage suivant, sinon retour craft ou maps commu
                    if is_creative_mode:
                        advance_creative_after_portal()
                        continue
                    # Passer au niveau suivant (mode classique)
                    completed_level = level
                    level += 1
                    grant_level_clear_trophies(completed_level)
                    if completed_level == 1:
                        gameplay_tuto.on_level1_completed()
                    jeton_poche, crown_poche = apply_coffre_level_rewards(
                        inventaire_items, jeton_poche, crown_poche
                    )
                    # Récompense au niveau 17 en mode facile
                    if difficulty == "facile" and level == 17:
                        crown_poche += 1  # Gagner 1 couronne
                        jeton_poche += 50  # Gagner 50 pacoins
                    # Récompense au niveau 25 en mode moyen
                    if difficulty == "moyen" and level == 25:
                        crown_poche += 55  # Gagner 55 couronnes
                        jeton_poche += 1000  # Gagner 1000 pacoins
                    # Récompense au niveau 30 en mode difficile
                    if difficulty == "difficile" and level == 30:
                        crown_poche += 60  # Gagner 60 couronnes
                        jeton_poche += 1500  # Gagner 1500 pacoins
                    # Récompense au niveau 50 en mode hardcore
                    if difficulty == "hardcore" and level == 50:
                        crown_poche += 1000  # Gagner 1000 couronnes
                        jeton_poche += 200000  # Gagner 200000 pacoins
                    # Vérifier si on a gagné au niveau 24 (en moyenne)
                    if difficulty == "moyen" and level == 24:
                        won = True
                        crown_poche += 10  # Gagner 10 couronnes
                        jeton_poche += 500  # Gagner 500 pacoins
                    # Vérifier si on a gagné (niveau 20 en mode facile)
                    if difficulty == "facile" and level >= 20:
                        won = True
                    if difficulty == "difficile" and level >= 31:
                        won = True
                    if difficulty == "hardcore" and level >= 51:
                        won = True
                    # Vérifier si on a gagné au niveau 20 sans difficulté choisie
                    if difficulty is None and level >= 20:
                        won = True
                        crown_poche += 10  # Gagner 10 couronnes
                        jeton_poche += 500  # Gagner 500 pacoins
                    level_transition = True
                    level_transition_timer = 60  # 2 secondes de transition
                    if not won:
                        play_game_sfx("level_up")
                    # Sauvegarder l'état de l'indigestion avant de passer au niveau suivant
                    indigestion_active = has_indigestion and indigestion_timer > 0
                    saved_indigestion_timer = indigestion_timer
                    # Supprimer le fantôme d'indigestion s'il existe avant de passer au niveau suivant
                    ghosts[:] = [ghost for ghost in ghosts if not ghost.harmless]
                    maze, pacman, ghosts = start_next_level(level)
                    # Ajouter un fantôme bleu supplémentaire pour le mode moyen (niveau 3+)
                    if difficulty == "moyen" and level >= 3:
                        new_ghost = Ghost(12, 9, BLUE)
                        ghosts.append(new_ghost)
                        new_ghost.set_path(maze)
                    # Ajouter 2 fantômes orange supplémentaires pour le mode difficile (niveau 3+)
                    if difficulty == "difficile" and level >= 3:
                        ORANGE = (255, 165, 0)
                        # Trouver une position libre pour les nouveaux fantômes
                        existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                        new_x = 12
                        new_y = 9
                        # Chercher une position libre
                        while (new_x, new_y) in existing_positions:
                            new_x += 1
                            if new_x >= GRID_WIDTH:
                                new_x = 0
                                new_y += 1
                        new_ghost1 = Ghost(new_x, new_y, GHOST_ORANGE)
                        ghosts.append(new_ghost1)
                        new_ghost1.set_path(maze)
                        # Chercher une autre position libre pour le deuxième fantôme
                        existing_positions.append((new_x, new_y))
                        new_x2 = new_x + 1
                        new_y2 = new_y
                        while (new_x2, new_y2) in existing_positions:
                            new_x2 += 1
                            if new_x2 >= GRID_WIDTH:
                                new_x2 = 0
                                new_y2 += 1
                        new_ghost2 = Ghost(new_x2, new_y2, GHOST_ORANGE)
                        ghosts.append(new_ghost2)
                        new_ghost2.set_path(maze)
                    # Ajouter 3 fantômes orange supplémentaires pour le mode hardcore (niveau 3+)
                    if difficulty == "hardcore" and level >= 3:
                        ORANGE = (255, 165, 0)
                        # Trouver une position libre pour les nouveaux fantômes
                        existing_positions = [(ghost.x, ghost.y) for ghost in ghosts]
                        # Ajouter 3 fantômes orange
                        for i in range(3):
                            new_x = 12 + i
                            new_y = 9
                            # Chercher une position libre
                            while (new_x, new_y) in existing_positions:
                                new_x += 1
                                if new_x >= GRID_WIDTH:
                                    new_x = 0
                                    new_y += 1
                                    if new_y >= GRID_HEIGHT:
                                        new_y = 0
                            # Ajouter le fantôme orange
                            new_ghost = Ghost(new_x, new_y, GHOST_ORANGE)
                            ghosts.append(new_ghost)
                            new_ghost.set_path(maze)
                            existing_positions.append((new_x, new_y))
                    # Si l'indigestion était active, la recréer dans le nouveau niveau (après l'ajout des fantômes supplémentaires)
                    if indigestion_active:
                        has_indigestion = True
                        indigestion_timer = saved_indigestion_timer
                        # Créer un fantôme d'indigestion inoffensif près de Pacman dans le nouveau niveau
                        # Chercher une position valide (pas un mur) près de Pacman
                        indigestion_ghost_x = None
                        indigestion_ghost_y = None
                        attempts = 0
                        max_attempts = 50
                        while indigestion_ghost_x is None and attempts < max_attempts:
                            attempts += 1
                            # Position aléatoire près de Pacman (à une distance de 2-5 cases)
                            angle = random.random() * 2 * math.pi
                            distance = random.randint(2, 5)
                            test_x = int(pacman.x + distance * math.cos(angle))
                            test_y = int(pacman.y + distance * math.sin(angle))
                            # S'assurer que la position est dans les limites
                            test_x = max(0, min(GRID_WIDTH - 1, test_x))
                            test_y = max(0, min(GRID_HEIGHT - 1, test_y))
                            # Vérifier que la position n'est pas un mur
                            if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                if maze[test_y][test_x] != 1:  # Pas un mur
                                    indigestion_ghost_x = test_x
                                    indigestion_ghost_y = test_y
                        # Si on n'a pas trouvé de position valide après plusieurs tentatives, utiliser une position proche de Pacman
                        if indigestion_ghost_x is None:
                            # Essayer les positions autour de Pacman
                            for dx in range(-3, 4):
                                for dy in range(-3, 4):
                                    test_x = pacman.x + dx
                                    test_y = pacman.y + dy
                                    if 0 <= test_y < GRID_HEIGHT and 0 <= test_x < GRID_WIDTH:
                                        if maze[test_y][test_x] != 1:  # Pas un mur
                                            indigestion_ghost_x = test_x
                                            indigestion_ghost_y = test_y
                                            break
                                if indigestion_ghost_x is not None:
                                    break
                        # Si on a trouvé une position valide, créer le fantôme
                        if indigestion_ghost_x is not None:
                            # Utiliser la couleur la plus courante dans le niveau (après l'ajout des fantômes supplémentaires)
                            indigestion_ghost_color = get_most_common_ghost_color(ghosts, level)
                            indigestion_ghost = Ghost(indigestion_ghost_x, indigestion_ghost_y, indigestion_ghost_color, harmless=True)
                            ghosts.append(indigestion_ghost)
                    else:
                        has_indigestion = False
                        indigestion_timer = 0
                    vulnerable_timer = 0
                    ice_tiles = {}  # Réinitialiser les cases de glace au nouveau niveau
                    fire_tiles = {}  # Réinitialiser les cases de feu au nouveau niveau
                    fire_active = False  # Réinitialiser l'activation du feu
                    fire_timer = 0  # Réinitialiser le timer du feu
                    gadget_cooldown = 0  # Réinitialiser le temps de recharge du gadget
                    mort_cooldown = 0  # Réinitialiser le temps de recharge de "mort"
                    bombe_cooldown = 0  # Réinitialiser le temps de recharge de "bombe téléguidée"
                    bombe_active = False  # Réinitialiser l'état de la bombe
                    pacman_frozen = False  # Réinitialiser l'état de gel de Pacman
                    bombe_timer = 0  # Réinitialiser le timer de la bombe
                    # Les pièges persistent entre les niveaux et les retours
                    portal1_pos = None  # Réinitialiser les portails
                    portal2_pos = None
                    portal_use_count = 0
                    # Enlever le mur créé du maze si nécessaire
                    if mur_pos is not None:
                        if isinstance(mur_pos, list):
                            # Si c'est une liste (cas avec bric), enlever tous les murs
                            for mur_x, mur_y in mur_pos:
                                if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                    maze[mur_y][mur_x] = 0  # Remettre en chemin
                        else:
                            # Si c'est un tuple (comportement normal)
                            mur_x, mur_y = mur_pos
                            if 0 <= mur_y < GRID_HEIGHT and 0 <= mur_x < GRID_WIDTH:
                                maze[mur_y][mur_x] = 0  # Remettre en chemin
                    mur_pos = None  # Réinitialiser le mur
                    mur_use_count = 0
                    pacman_last_pos = (pacman.x, pacman.y)  # Réinitialiser la position précédente
                    # Réinitialiser les flee_timer et immobilized_timer des fantômes
                    for ghost in ghosts:
                        ghost.flee_timer = 0
                        ghost.immobilized_timer = 0
                
                # Mettre à jour le timer de vulnérabilité
                if vulnerable_timer > 0:
                    vulnerable_timer -= 1
                    if vulnerable_timer == 0:
                        # Les fantômes redeviennent normaux
                        for ghost in ghosts:
                            if not ghost.returning:
                                ghost.vulnerable = False
                
                # Décrémenter le flee_timer de tous les fantômes
                for ghost in ghosts:
                    if ghost.flee_timer > 0:
                        ghost.flee_timer -= 1
                
                # Mettre à jour les fantômes
                ghosts_to_remove = []  # Liste des fantômes à supprimer en mode aventure
                ghost_friend_still = set()
                for ghost in ghosts:
                    # Disparition après mort : 5 s puis réapparition à l'endroit de la mort
                    if getattr(ghost, "orbe_despawn_timer", 0) > 0:
                        ghost.orbe_despawn_timer -= 1
                        if ghost.orbe_despawn_timer <= 0:
                            ghost.orbe_despawn_timer = 0
                            ghost.hits_taken = 0
                            ghost.eyes = False
                            ghost.vulnerable = False
                            ghost.returning = False
                            ghost.direction = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
                        continue
                    # Vérifier si le fantôme marche sur un piège
                    ghost_pos = (ghost.x, ghost.y)
                    ORANGE = (255, 165, 0)
                    ROSE = (255, 192, 203)
                    if ghost_pos in pieges and not ghost_is_out(ghost) and not ghost.harmless and ghost.color != GHOST_ORANGE and ghost.color != GHOST_PINK:
                        # Le fantôme marche sur un piège, l'immobiliser
                        if ghost.immobilized_timer == 0:  # Ne pas réinitialiser si déjà immobilisé
                            # Bonus "piquant" (toujours actif si acheté)
                            piquant_level = capacite_items.count("piquant") if capacite_items else 0
                            piquant_bonus = piquant_level * 10  # 1 seconde = 10 frames par niveau
                            ghost.immobilized_timer = PIEGE_IMMOBILISATION_DURATION + piquant_bonus  # 10 secondes + bonus
                            # Retirer le piège après activation (un piège ne peut être utilisé qu'une fois)
                            del pieges[ghost_pos]
                            play_game_sfx("trap_snap", min_interval_ms=150)
                    
                    # Décrémenter le timer d'immobilisation
                    if ghost.immobilized_timer > 0:
                        ghost.immobilized_timer -= 1
                    
                    # Vérifier si le fantôme est sur une case de feu
                    is_on_fire = ghost_pos in fire_tiles
                    
                    if is_on_fire and not ghost_is_out(ghost) and not ghost.harmless:
                        # Le fantôme touche le feu, le faire fuir (durée calculée selon si "flamme" est équipé)
                        ghost.flee_timer = calculate_fire_duration(inventaire_items, FIRE_DURATION)
                    
                    # Si le fantôme est immobilisé, ne pas le mettre à jour
                    if ghost.immobilized_timer > 0:
                        # Le fantôme est immobilisé, ne pas le déplacer
                        continue
                    
                    # Vérifier si le fantôme est sur une case de glace
                    is_on_ice = ghost_pos in ice_tiles
                    
                    # Vérifier si "givre" est équipé avec "glace"
                    has_glace = ('pouvoir' in inventaire_items and 
                                inventaire_items['pouvoir'].get('type') == 'glace')
                    has_givre = (('objet0' in inventaire_items and inventaire_items['objet0'].get('type') == 'givre') or
                                ('objet1' in inventaire_items and inventaire_items['objet1'].get('type') == 'givre') or
                                ('objet2' in inventaire_items and inventaire_items['objet2'].get('type') == 'givre'))
                    # Si "givre" est équipé avec "glace", ralentissement plus fort (5 frames au lieu de 3)
                    ice_slowdown_threshold = 5 if (has_glace and has_givre) else 3
                    
                    old_ghost_pos = (ghost.x, ghost.y)
                    ghost_crossed_pacman = False
                    if is_on_ice:
                        # Ralentissement selon si "givre" est équipé avec "glace"
                        ghost.ice_slowdown += 1
                        if ghost.ice_slowdown >= ice_slowdown_threshold:
                            ghost.update(maze, (pacman.x, pacman.y), pacman.direction, has_puenteur)
                            ghost.ice_slowdown = 0
                    else:
                        # Déplacement normal
                        ghost.ice_slowdown = 0
                        ghost.update(maze, (pacman.x, pacman.y), pacman.direction, has_puenteur)
                    if (
                        old_ghost_pos == (pacman.x, pacman.y)
                        and (ghost.x, ghost.y) == old_pacman_pos
                        and old_pacman_pos != (pacman.x, pacman.y)
                    ):
                        dx_p = abs(old_pacman_pos[0] - pacman.x)
                        dy_p = abs(old_pacman_pos[1] - pacman.y)
                        if min(dx_p, GRID_WIDTH - dx_p) + min(dy_p, GRID_HEIGHT - dy_p) == 1:
                            ghost_crossed_pacman = True
                    if is_ranked_mode and ranked_extra_ghost_updates > 0:
                        for _ in range(ranked_extra_ghost_updates):
                            if ghost.immobilized_timer <= 0:
                                step_prev = (ghost.x, ghost.y)
                                ghost.update(maze, (pacman.x, pacman.y), pacman.direction, has_puenteur)
                                if (ghost.x, ghost.y) == (pacman.x, pacman.y) or (
                                    step_prev == (pacman.x, pacman.y) and (ghost.x, ghost.y) == old_pacman_pos
                                ):
                                    ghost_crossed_pacman = True
                    
                    # Bonus "lunette" (toujours actif si acheté) avec longue vue
                    lunette_level = capacite_items.count("lunette") if capacite_items else 0
                    distance = 1
                    if has_longue_vue and lunette_level > 0:
                        distance = 1 + lunette_level  # Distance = 1 + niveau de lunette
                    
                    # Calculer les directions pour manger les fantômes
                    directions = []
                    if is_double_longue_vue:
                        # Toutes les directions avec la distance augmentée par lunette
                        for d in range(1, distance + 1):
                            directions.append((pacman.x + d, pacman.y))  # Droite
                            directions.append((pacman.x - d, pacman.y))  # Gauche
                            directions.append((pacman.x, pacman.y + d))  # Bas
                            directions.append((pacman.x, pacman.y - d))  # Haut
                        # Gérer la téléportation aux bords pour chaque direction
                        for i, (dx, dy) in enumerate(directions):
                            directions[i] = (dx % GRID_WIDTH, dy % GRID_HEIGHT)
                    elif has_longue_vue and pacman.direction != (0, 0):
                        # Devant pour la longue vue simple avec distance augmentée par lunette
                        for d in range(1, distance + 1):
                            dir_x = (pacman.x + pacman.direction[0] * d) % GRID_WIDTH
                            dir_y = (pacman.y + pacman.direction[1] * d) % GRID_HEIGHT
                            directions.append((dir_x, dir_y))
                    
                    # Si longue vue est équipée et le fantôme est dans une direction valide ET vulnérable, on peut le manger
                    # Pour manger un fantôme, il faut toujours qu'il soit vulnérable (après avoir mangé une pacgomme)
                    # Les fantômes roses ne peuvent pas être mangés par la longue vue
                    ROSE = (255, 192, 203)
                    if has_longue_vue and len(directions) > 0:
                        ghost_in_range = (ghost.x, ghost.y) in directions
                        if ghost_in_range and not ghost_is_out(ghost) and ghost.vulnerable and ghost.color != GHOST_PINK:
                            # En mode aventure, supprimer le fantôme définitivement (pas de réapparition)
                            if is_adventure_mode:
                                # Supprimer le fantôme immédiatement en mode aventure
                                ghosts.remove(ghost)
                                continue  # Passer au fantôme suivant
                            # Manger le fantôme vulnérable avec longue vue (mode normal)
                            music.play_ghost_eat(game_settings.get("sfx_volume", 0.6))
                            score += 300
                            if difficulty == "facile":
                                jeton_threshold = 100
                            elif difficulty == "difficile":
                                jeton_threshold = 1000
                            elif difficulty == "hardcore":
                                jeton_threshold = 2000
                            else:
                                jeton_threshold = 200
                            if jeton_count >= jeton_threshold:
                                # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                                    if lives < MAX_LIVES and difficulty != "difficile" and difficulty != "hardcore":
                                        lives += 1
                                    if not is_adventure_mode:
                                        jeton_poche += jeton_count
                                    crown_poche += crown_count
                                    jeton_count = 0
                                    crown_count = 0
                            # En mode aventure, marquer le fantôme pour suppression définitive (pas de réapparition)
                            if is_adventure_mode:
                                # Marquer le fantôme pour suppression (on le supprimera après la boucle)
                                ghosts_to_remove.append(ghost)
                                continue  # Passer au fantôme suivant
                            crown_timer = 30
                            crown_count += 1
                            if last_ghost_time > 0:
                                grande_couronne_count += 1
                            last_ghost_time = 100
                            despawn_ghost_at_death(ghost)
                            continue  # Passer au fantôme suivant
                    
                    # Vérifier collision avec Pacman (ignorer si invincible)
                    # Si longue vue est équipée et le fantôme est dans une direction adjacente (pas sur la même case), on est protégé
                    # Pour la double longue vue, protection dans les 4 directions adjacentes même sans pacgomme
                    # Mais si le fantôme arrive directement sur la case de Pacman, on perd une vie
                    if has_longue_vue and len(directions) > 0 and not ghost_crossed_pacman:
                        ghost_in_range = (ghost.x, ghost.y) in directions
                        if ghost_in_range:
                            # Le fantôme est dans une direction adjacente couverte, on est protégé, pas de collision
                            continue
                    
                    # Collision si le fantôme est sur la même case ou s'ils se croisent face à face
                    collision = (ghost.x == pacman.x and ghost.y == pacman.y) or ghost_crossed_pacman
                    
                    player_invulnerable = (
                        super_vie_active
                        or invincibility_timer > 0
                        or (is_creative_mode and invincibility_timer < 0)
                    )
                    if collision and not ghost_is_out(ghost) and not ghost.harmless:
                        if player_invulnerable and not ghost.vulnerable:
                            ghost_friend_still.add(id(ghost))
                            note_ghost_friend_touch(id(ghost))
                    if collision and not player_invulnerable:
                        # Si le fantôme est disparu / yeux, pas de collision
                        if ghost_is_out(ghost):
                            continue
                        # Si le fantôme est vulnérable, Pacman le mange
                        if ghost.vulnerable:
                            # En mode aventure, gérer les fantômes spéciaux qui nécessitent plusieurs coups
                            if is_adventure_mode:
                                # Incrémenter le compteur de coups reçus
                                ghost.hits_taken += 1
                                # Si le fantôme a reçu assez de coups, le tuer définitivement (pas de réapparition)
                                if ghost.hits_taken >= ghost.hits_required:
                                    # Marquer le fantôme pour suppression (on le supprimera après la boucle)
                                    # Ne pas enregistrer dans ghost_timers pour qu'il ne réapparaisse pas
                                    music.play_ghost_eat(game_settings.get("sfx_volume", 0.6))
                                    ghosts_to_remove.append(ghost)
                                    register_ghost_kill()
                                else:
                                    play_game_sfx("trap_snap", min_interval_ms=120)
                                    # Le fantôme n'est pas encore mort, juste rendre non-vulnérable temporairement
                                    ghost.vulnerable = False
                                    # Réinitialiser la position du fantôme à sa position de départ
                                    ghost.x = ghost.start_x
                                    ghost.y = ghost.start_y
                                continue  # Passer au fantôme suivant
                            # Pacman mange le fantôme — disparition 5 s sur place (mode normal)
                            music.play_ghost_eat(game_settings.get("sfx_volume", 0.6))
                            score += 300  # 200 points de base + 100 points bonus
                            vulnerable_ghosts_eaten_this_game += 1  # Compter le fantôme mangé
                            register_ghost_kill()
                            # Sauvegarder l'XP gagné
                            if current_account_index is not None:
                                auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus)
                            # Vérifier si on a atteint le seuil de jetons pour gagner une vie (100 en facile, 1000 en difficile, 200 sinon)
                            if difficulty == "facile":
                                jeton_threshold = 100
                            elif difficulty == "difficile":
                                jeton_threshold = 1000
                            else:
                                jeton_threshold = 200
                            if jeton_count >= jeton_threshold:
                                # En mode difficile et hardcore, on ne peut pas gagner de vies avec les jetons
                                if lives < MAX_LIVES and difficulty != "difficile" and difficulty != "hardcore":
                                    lives += 1
                                # Mettre les jetons et couronnes dans la poche (sauf en mode aventure)
                                if not is_adventure_mode:
                                    jeton_poche += jeton_count
                                crown_poche += crown_count
                                jeton_count = 0  # Réinitialiser le compteur de jetons
                                crown_count = 0  # Réinitialiser le compteur de couronnes
                            # Activer la couronne pendant 3 secondes
                            crown_timer = 30  # 3 secondes (30 frames à 10 FPS)
                            crown_count += 1  # Incrémenter le compteur de couronnes
                            # Gagner une grande couronne si on mange deux fantômes avec moins de 10 secondes d'écart
                            if last_ghost_time > 0:  # Si on a mangé un fantôme récemment
                                grande_couronne_count += 1  # Gagner une grande couronne
                            last_ghost_time = 100  # Réinitialiser le timer à 10 secondes (100 frames à 10 FPS)
                            despawn_ghost_at_death(ghost)
                        # Sinon, Pacman est touché par un fantôme normal
                        else:
                            # Si le fantôme est inoffensif (fantôme d'indigestion), ne pas tuer Pacman
                            if ghost.harmless:
                                continue  # Passer au fantôme suivant sans perdre de vie
                            # Vérifier si "skin bleu" est équipé et si le fantôme est bleu
                            if has_skin_bleu and ghost.color == BLUE:
                                ghost_friend_still.add(id(ghost))
                                note_ghost_friend_touch(id(ghost))
                                play_game_sfx("skin_dodge", min_interval_ms=350)
                                continue  # Passer au fantôme suivant sans perdre de vie
                            # Vérifier si "skin orange" est équipé et si le fantôme est orange
                            if has_skin_orange and ghost.color == (255, 165, 0):  # ORANGE
                                # Avec "skin orange" équipé, Pacman a 85% de chance de ne pas mourir
                                if random.random() < 0.85:
                                    ghost_friend_still.add(id(ghost))
                                    note_ghost_friend_touch(id(ghost))
                                    play_game_sfx("skin_dodge", min_interval_ms=350)
                                    continue  # Passer au fantôme suivant sans perdre de vie
                                # Sinon, Pacman meurt (15% de chance)
                            # Vérifier si "skin rose" est équipé et si le fantôme est rose
                            if has_skin_rose and ghost.color == (255, 192, 203):  # ROSE
                                # Avec "skin rose" équipé, Pacman a 75% de chance de ne pas mourir
                                if random.random() < 0.75:
                                    ghost_friend_still.add(id(ghost))
                                    note_ghost_friend_touch(id(ghost))
                                    play_game_sfx("skin_dodge", min_interval_ms=350)
                                    continue  # Passer au fantôme suivant sans perdre de vie
                                # Sinon, Pacman meurt (25% de chance)
                            # Vérifier si "skin rouge" est équipé et si le fantôme est rouge
                            if has_skin_rouge and ghost.color == RED:  # ROUGE
                                # Avec "skin rouge" équipé, Pacman a 50% de chance de ne pas mourir
                                if random.random() < 0.50:
                                    ghost_friend_still.add(id(ghost))
                                    note_ghost_friend_touch(id(ghost))
                                    play_game_sfx("skin_dodge", min_interval_ms=350)
                                    continue  # Passer au fantôme suivant sans perdre de vie
                                # Sinon, Pacman meurt (50% de chance)
                            # Pacman est touché par un fantôme normal
                            lives -= 1
                            last_ghost_time = 0  # Réinitialiser le timer depuis le dernier fantôme mangé
                            music.play_sfx("death", game_settings.get("sfx_volume", 0.6))
                            note_player_death()
                            death_anim = start_death_animation(pacman, game_over_after=(lives <= 0))
                            pacman.direction = (0, 0)
                            pacman.next_direction = (0, 0)
                            # Sortir de la boucle pour éviter plusieurs collisions dans la même frame
                            break
                
                # Supprimer les fantômes marqués pour suppression en mode aventure
                ghost_friend_touching = ghost_friend_still
                for ghost_to_remove in ghosts_to_remove:
                    if ghost_to_remove in ghosts:
                        ghosts.remove(ghost_to_remove)
                
                # En mode aventure, vérifier si tous les fantômes vrais (non-harmless) ont été éliminés
                if is_adventure_mode and not game_over and not won and not level_transition:
                    # Compter uniquement les fantômes vrais (non-harmless, pas en mode yeux)
                    real_ghosts_count = sum(1 for ghost in ghosts if not ghost.harmless and not ghost_is_out(ghost))
                    # Si plus de fantômes vrais, passer au niveau suivant immédiatement
                    if real_ghosts_count == 0:
                        level += 1
                        maze, pacman, ghosts = start_next_level(level, is_adventure_mode=True)
                        ghost_timers = {}  # Réinitialiser les timers de réapparition
                        level_transition = True
                        level_transition_timer = 60  # 2 secondes de transition
                        play_game_sfx("level_up")
        
        # Récupérer les paiements du marché joueur (ventes réalisées par d'autres instances)
        if current_account_index is not None and current_state in (MENU, SKIN_MENU, POCHE, SHOP):
            jeton_poche, crown_poche, gemme_poche, market_gain = collect_market_payments(
                current_account_index, player_name, jeton_poche, crown_poche, gemme_poche
            )
            if any(market_gain):
                dp, dc, dg = market_gain
                auto_save_account_data(
                    current_account_index, pouvoir_items, gadget_items, objet_items,
                    capacite_items, inventaire_items, jeton_poche, crown_poche,
                    bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards,
                    gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards,
                    used_stars_plus, pass_plus_purchased, last_daily_reward_date,
                    login_streak, last_login_date, streak_claimed_milestones, game_character,
                    owned_skins, owned_accessories, equipped_accessories,
                )
                reward_animations.append({
                    'text': f"Vente reçue ! +{dp}p +{dc}c +{dg}g",
                    'x': WINDOW_WIDTH // 2,
                    'y': WINDOW_HEIGHT // 2,
                    'color': (255, 180, 40),
                    'timer': 0,
                })

        sync_music(music, current_state, game_over=game_over, won=won, is_adventure_mode=is_adventure_mode, is_ranked_arena=is_ranked_arena)
        if current_state == GAME and not is_creative_mode and not is_adventure_mode and not is_ranked_mode and level == 1:
            unlock_trophy(TROPHY_FIRST_LEVEL, "Débuter")
        if current_state == GAME:
            check_six_seven_pacoins()
        check_currency_secret_trophies()
        if current_state == MENU:
            now_ticks = pygame.time.get_ticks()
            if silence_radio_since is None:
                silence_radio_since = now_ticks
            elif (
                now_ticks - silence_radio_since >= SILENCE_RADIO_MS
                and current_account_index is not None
                and 0 <= current_account_index < len(accounts)
            ):
                acc = accounts[current_account_index]
                if not acc.get("secret_silence"):
                    acc["secret_silence"] = True
                    save_accounts_data(accounts)
                    unlock_trophy(TROPHY_SECRET_SILENCE, "Silence radio")
                silence_radio_since = now_ticks
        else:
            silence_radio_since = None
        if current_state == MUSIC_LISTENER_MENU and music_listener_selected:
            if (
                music_listener_selected not in JINGLE_TRACKS
                and music.current_track != music_listener_selected
            ):
                music.play(music_listener_selected)

        # Dessiner selon l'état actuel
        if current_state == START_MENU:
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
        elif current_state == SKILL_TREE_MENU:
            skill_tree_retour_button, skill_tree_survie_button, skill_tree_equipement_button, skill_tree_secrets_button = draw_skill_tree_menu(screen)
        elif current_state == SURVIE_SKILL_TREE_MENU:
            # Récupérer les trophées du compte actuel
            unlocked_trophies = []
            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                unlocked_trophies = accounts[current_account_index].get('trophies', [])
            survie_skill_tree_retour_button, survie_trophy_rects = draw_survie_skill_tree_menu(screen, unlocked_trophies)
        elif current_state == EQUIPEMENT_SKILL_TREE_MENU:
            unlocked_trophies = []
            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                unlocked_trophies = accounts[current_account_index].get('trophies', [])
            equipement_skill_tree_retour_button, equipement_trophy_rects = draw_equipement_skill_tree_menu(screen, unlocked_trophies)
            draw_reward_animation(screen, reward_animations)
        elif current_state == SECRET_SKILL_TREE_MENU:
            unlocked_trophies = []
            secret_account = None
            if current_account_index is not None and 0 <= current_account_index < len(accounts):
                unlocked_trophies = accounts[current_account_index].get('trophies', [])
                secret_account = accounts[current_account_index]
            secret_skill_tree_retour_button, _ = draw_secret_skill_tree_menu(
                screen, unlocked_trophies, secret_account, login_streak
            )
        elif current_state == CREATIVE_MENU:
            creative_menu_ui_cache = draw_creative_menu(screen)
        elif current_state == CREATIVE_EDIT_SELECT_PAGE:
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
        elif current_state == CREATIVE_DOWNLOAD_PAGE:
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
        elif current_state == CREATIVE_PLAY_MAP_PAGE:
            creative_play_map_entries = list_community_creative_level_entries(current_account_index)
            creative_play_map_ui_cache = draw_creative_play_map_page(
                screen,
                creative_play_map_entries,
                creative_play_map_scroll,
                account_index=current_account_index,
            )
            draw_reward_animation(screen, reward_animations)
        elif current_state == CREATIVE_EDITOR:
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
        elif current_state == CREATIVE_SAVE_NAME:
            _, _, creative_save_confirm_button = draw_creative_save_name_page(
                screen, creative_save_name_text, creative_save_name_active
            )
            draw_reward_animation(screen, reward_animations)
        elif current_state == CREATIVE_PARTIE_PAGE:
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
        elif current_state == SPRITE_PAGE:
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
        elif current_state == WORLD_STATS_PAGE:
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
        elif current_state == PLAYER_STATS_PAGE:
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
        elif current_state == SPRITE_DETAIL_PAGE:
            sprite_detail_retour_button, sprite_detail_base_button, sprite_detail_perso_button = draw_sprite_detail_blank_page(
                screen, creative_maze, creative_ghosts, sprite_selected_kind, sprite_selected_index, creative_spawn
            )
        elif current_state == GHOST_MOVEMENT_PAGE:
            current_ghost_mode = ghost_ai_mode_for_color(sprite_movement_color)
            if 0 <= sprite_selected_index < len(creative_ghosts):
                g = creative_ghosts[sprite_selected_index]
                current_ghost_mode = g.get('mode') or ghost_ai_mode_for_color(g.get('color', sprite_movement_color))
            _, ghost_movement_mode_buttons = draw_ghost_movement_page(
                screen, sprite_movement_color, current_ghost_mode
            )
        elif current_state == GHOST_PATH_PAGE:
            ghost_entry = None
            if 0 <= sprite_selected_index < len(creative_ghosts):
                ghost_entry = creative_ghosts[sprite_selected_index]
            _, ghost_path_clear_button = draw_ghost_path_page(
                screen, creative_maze, ghost_entry, ghost_path_draft
            )
        elif current_state == CUSTOMIZATION_MENU:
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
        elif current_state == NAME_MENU:
            name_retour_button, name_input_rect = draw_name_menu(screen, player_name, name_input_active)
            if account_tuto_on and creating_new_account:
                draw_name_field_guide(screen, player_name, name_input_active)
        elif current_state == FONT_MENU:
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
        elif current_state == AVATAR_MENU:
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
        elif current_state == PASSE_MENU:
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
        elif current_state == PASSE_PLUS_MENU:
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
        elif current_state == STAR_UPGRADE_MENU:
            if star_punch_timer > 0:
                star_punch_timer -= 1
            star_retour_button, star_clickable_rect = draw_star_upgrade_menu(
                screen, star_rarity, star_clicks_remaining, punch_timer=star_punch_timer
            )
            # Dessiner les animations de récompenses par-dessus le menu
            draw_reward_animation(screen, reward_animations)
        elif current_state == MENU:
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
        elif current_state == GHOST_MODE and ghost_hunt is not None:
            draw_ghost_hunt(screen, ghost_hunt)
            if should_use_joystick(game_settings):
                virtual_joystick.draw(screen)
        elif current_state == PLAY_MODE_MENU:
            if not ranked_ui_warmed:
                warmup_ranked_ui()
                ranked_ui_warmed = True
            play_mode_ui_cache = draw_play_mode_menu(
                screen,
                unlocked_modes={
                    key for key in MODE_UNLOCKS
                    if is_play_mode_unlocked(accounts, current_account_index, key)
                },
                affordable_modes={
                    key for key, info in MODE_UNLOCKS.items()
                    if current_account_index is not None
                    and jeton_poche >= info["pacoins"]
                    and crown_poche >= info["crowns"]
                },
            )
            draw_reward_animation(screen, reward_animations)
            gameplay_tuto.draw_play_mode_overlay(screen, play_mode_ui_cache)
        elif current_state == LOCAL_CONCOURS_SEARCH:
            local_concours_searcher.tick()
            if local_concours_searcher.both_ready() and local_concours_searcher.match is None:
                local_concours_searcher.start_match(MAZES[0])
                current_state = LOCAL_CONCOURS_GAME
            if current_state == LOCAL_CONCOURS_GAME and local_concours_searcher.match is not None:
                local_concours_retour_button = draw_local_match(screen, local_concours_searcher.match)
                if should_use_joystick(game_settings):
                    virtual_joystick.draw(screen)
            else:
                local_concours_ui_cache = draw_local_concours_search(
                    screen, WINDOW_WIDTH, WINDOW_HEIGHT,
                    pygame.time.get_ticks() - local_concours_started_at,
                    local_concours_searcher.peer,
                    local_concours_searcher.chosen_mode,
                    local_concours_searcher.peer_mode,
                )
        elif current_state == LOCAL_CONCOURS_GAME:
            local_concours_searcher.tick()
            if local_concours_searcher.match is None:
                current_state = LOCAL_CONCOURS_SEARCH
            else:
                local_concours_retour_button = draw_local_match(screen, local_concours_searcher.match)
                if should_use_joystick(game_settings):
                    virtual_joystick.draw(screen)
        elif current_state == PERSO_MENU:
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
        elif current_state == SKIN_MENU:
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
        elif current_state == SETTINGS_MENU:
            settings_ui_cache = draw_settings_menu(
                screen,
                game_settings,
                settings_binding_action,
                layout_drag_kind=(mobile_layout_drag or {}).get("kind"),
            )
            draw_reward_animation(screen, reward_animations)
        elif current_state == MUSIC_LISTENER_MENU:
            music_listener_ui_cache = draw_music_listener_menu(screen, music_listener_selected)
            draw_reward_animation(screen, reward_animations)
        elif current_state == RANKED_MENU:
            ranked_ui_cache = draw_ranked_menu(
                screen, ranked_stats, WINDOW_WIDTH, WINDOW_HEIGHT,
                {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED},
                show_ranks=ranked_show_ranks,
            )
        elif current_state == RANKED_ARENA and arena_match is not None:
            draw_arena_game(
                screen, arena_match, WINDOW_WIDTH, WINDOW_HEIGHT,
                {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED, "DARK_BLUE": DARK_BLUE},
            )
            if should_use_joystick(game_settings):
                virtual_joystick.draw(screen)
        elif current_state == RANKED_RESULT_MENU and ranked_result_info:
            ranked_result_ui_cache = draw_ranked_result(
                screen, ranked_result_info, WINDOW_WIDTH, WINDOW_HEIGHT,
                {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED},
            )
        elif current_state == DAILY_QUESTS_MENU:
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
        elif current_state == DAILY_REWARD_MENU:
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
        elif current_state == SHOP:
            shop_retour_button, shop_gadget_button, shop_pouvoir_button, shop_objet_button, shop_capacite_button, shop_vente_button, shop_boutique_button = draw_shop(screen)
            gameplay_tuto.draw_shop_hub_overlay(screen, {
                "gadget": shop_gadget_button,
                "pouvoir": shop_pouvoir_button,
                "objet": shop_objet_button,
                "capacite": shop_capacite_button,
                "vente": shop_vente_button,
                "boutique": shop_boutique_button,
            })
        elif current_state == SHOP_GADGET:
            shop_gadget_retour_button, shop_explosion_button, shop_vision_x_button, shop_feu_button, shop_tir_button, shop_mort_button, shop_bombe_button, shop_piege_button, shop_tp_button, shop_portail_button, shop_mur_button = draw_shop_gadget(screen, jeton_poche, gadget_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
            gameplay_tuto.draw_shop_page_overlay(screen, shop_gadget_retour_button)
        elif current_state == SHOP_POUVOIR:
            shop_pouvoir_retour_button, shop_longue_vue_button, shop_double_longue_vue_button, shop_puenteur_button, shop_bon_gout_button, shop_pas_indigestion_button, shop_glace_button, shop_skin_bleu_button, shop_skin_orange_button, shop_skin_rose_button, shop_skin_rouge_button = draw_shop_pouvoir(screen, jeton_poche, pouvoir_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
            gameplay_tuto.draw_shop_page_overlay(screen, shop_pouvoir_retour_button)
        elif current_state == SHOP_CAPACITE:
            shop_capacite_retour_button, shop_bon_marche_button, shop_gadget_button, shop_piquant_button, shop_pacgum_button, shop_bonbe_button, shop_indigestion_button, shop_bon_vue_button, shop_gel_button, shop_lunette_button, shop_invincibilite_button, shop_ameliorer_button = draw_shop_capacite(screen, jeton_poche, capacite_items, crown_poche, item_description, bon_marche_ameliore)
            gameplay_tuto.draw_shop_page_overlay(screen, shop_capacite_retour_button)
        elif current_state == SHOP_OBJET:
            shop_objet_retour_button, shop_piece_mythique_button, shop_grosse_armure_button, shop_armure_fer_button, shop_flamme_button, shop_givre_button, shop_infra_rouge_button, shop_bric_button, shop_coffre_fort_button, shop_coffre_tresor_button, shop_double_gadget_button = draw_shop_objet(screen, jeton_poche, objet_items, crown_poche, item_description, level, inventaire_items, bon_marche_ameliore, capacite_items)
            gameplay_tuto.draw_shop_page_overlay(screen, shop_objet_retour_button)
        elif current_state == DIFFICULTY:
            retour_button, button1, button2, button3, button4 = draw_difficulty(screen)
        elif current_state == POCHE:
            draw_poche(screen, crown_poche, jeton_poche, gemme_poche)
            gameplay_tuto.draw_page_tour_overlay(screen)
        elif current_state == BOUTIQUE:
            boutique_retour_button, boutique_exchange1_button, boutique_exchange2_button, boutique_exchange3_button = draw_boutique(screen, jeton_poche, crown_poche, gemme_poche)
            gameplay_tuto.draw_shop_page_overlay(screen, boutique_retour_button)
        elif current_state == VENTE:
            vente_retour_button, vente_item_rects, vente_sell_prices = draw_vente(screen, inventaire_items, jeton_poche, crown_poche, vente_scroll_offset, capacite_items, bon_marche_ameliore)
            gameplay_tuto.draw_shop_page_overlay(screen, vente_retour_button)
        elif current_state == INVENTAIRE:
            # Obtenir la position de la souris pour le tooltip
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
        elif current_state == GAME:
            # Dessiner le jeu
            screen.fill(BLACK)
            draw_maze(
                screen, maze, ice_tiles, fire_tiles, is_adventure_mode,
                wall_color=CREATIVE_WALL_COLOR if is_creative_mode else None,
                floor_color=CREATIVE_FLOOR_COLOR if is_creative_mode else None,
            )

            # Périmètre d'action de la puenteur (rayon 5)
            has_puenteur_draw = (
                'pouvoir' in inventaire_items
                and inventaire_items['pouvoir'].get('type') == 'puenteur'
            )
            if has_puenteur_draw and pacman is not None:
                draw_puenteur_perimeter(
                    screen, pacman.x, pacman.y,
                    pulse=pygame.time.get_ticks() / 50.0,
                )
            
            # Dessiner les pièges posés
            for piege_pos in pieges:
                piege_x, piege_y = piege_pos
                piege_screen_x = piege_x * CELL_SIZE + CELL_SIZE // 2
                piege_screen_y = piege_y * CELL_SIZE + CELL_SIZE // 2
                
                # Dessiner le piège (cercle brun avec dents)
                piege_radius = 6
                pygame.draw.circle(screen, (139, 69, 19), (piege_screen_x, piege_screen_y), piege_radius)  # Brun
                pygame.draw.circle(screen, (101, 50, 14), (piege_screen_x, piege_screen_y), piege_radius - 1)  # Brun foncé
                
                # Dents/crocs autour du piège (triangles)
                num_teeth = 6
                for i in range(num_teeth):
                    angle = (2 * math.pi * i) / num_teeth
                    outer_x = piege_screen_x + (piege_radius + 2) * math.cos(angle)
                    outer_y = piege_screen_y + (piege_radius + 2) * math.sin(angle)
                    inner_x1 = piege_screen_x + (piege_radius - 1) * math.cos(angle)
                    inner_y1 = piege_screen_y + (piege_radius - 1) * math.sin(angle)
                    inner_x2 = piege_screen_x + (piege_radius - 1) * math.cos(angle + 2 * math.pi / num_teeth)
                    inner_y2 = piege_screen_y + (piege_radius - 1) * math.sin(angle + 2 * math.pi / num_teeth)
                    # Triangle pointant vers l'extérieur
                    tooth_points = [
                        (inner_x1, inner_y1),
                        (outer_x, outer_y),
                        (inner_x2, inner_y2)
                    ]
                    pygame.draw.polygon(screen, (80, 40, 10), tooth_points)  # Brun très foncé
            
            # Dessiner les portails
            if portal1_pos is not None:
                portal1_x, portal1_y = portal1_pos
                portal1_screen_x = portal1_x * CELL_SIZE + CELL_SIZE // 2
                portal1_screen_y = portal1_y * CELL_SIZE + CELL_SIZE // 2
                
                # Dessiner le portail 1 (cercle bleu avec effet de vortex)
                portal_radius = 10
                pygame.draw.circle(screen, (0, 100, 200), (portal1_screen_x, portal1_screen_y), portal_radius)  # Bleu
                pygame.draw.circle(screen, (50, 150, 255), (portal1_screen_x, portal1_screen_y), portal_radius - 2)  # Bleu clair
                
                # Effet de vortex (cercles concentriques)
                for i in range(3):
                    inner_radius = portal_radius - 3 - i * 2
                    if inner_radius > 2:
                        pygame.draw.circle(screen, (100, 200, 255), (portal1_screen_x, portal1_screen_y), inner_radius, 1)
                
                # Lignes de connexion
                for i in range(4):
                    angle = (2 * math.pi * i) / 4 + math.pi / 4
                    start_x = portal1_screen_x + (portal_radius - 2) * math.cos(angle)
                    start_y = portal1_screen_y + (portal_radius - 2) * math.sin(angle)
                    end_x = portal1_screen_x + (portal_radius + 2) * math.cos(angle)
                    end_y = portal1_screen_y + (portal_radius + 2) * math.sin(angle)
                    pygame.draw.line(screen, (150, 220, 255), (start_x, start_y), (end_x, end_y), 1)
            
            if portal2_pos is not None:
                portal2_x, portal2_y = portal2_pos
                portal2_screen_x = portal2_x * CELL_SIZE + CELL_SIZE // 2
                portal2_screen_y = portal2_y * CELL_SIZE + CELL_SIZE // 2
                
                # Dessiner le portail 2 (cercle bleu avec effet de vortex)
                portal_radius = 10
                pygame.draw.circle(screen, (0, 100, 200), (portal2_screen_x, portal2_screen_y), portal_radius)  # Bleu
                pygame.draw.circle(screen, (50, 150, 255), (portal2_screen_x, portal2_screen_y), portal_radius - 2)  # Bleu clair
                
                # Effet de vortex (cercles concentriques)
                for i in range(3):
                    inner_radius = portal_radius - 3 - i * 2
                    if inner_radius > 2:
                        pygame.draw.circle(screen, (100, 200, 255), (portal2_screen_x, portal2_screen_y), inner_radius, 1)
                
                # Lignes de connexion
                for i in range(4):
                    angle = (2 * math.pi * i) / 4 + math.pi / 4
                    start_x = portal2_screen_x + (portal_radius - 2) * math.cos(angle)
                    start_y = portal2_screen_y + (portal_radius - 2) * math.sin(angle)
                    end_x = portal2_screen_x + (portal_radius + 2) * math.cos(angle)
                    end_y = portal2_screen_y + (portal_radius + 2) * math.sin(angle)
                    pygame.draw.line(screen, (150, 220, 255), (start_x, start_y), (end_x, end_y), 1)

            # Téléporteurs créatifs (monde = cercles, joueur = carrés)
            if is_creative_mode:
                for pair in creative_teleports:
                    color = tuple(pair.get('color', (180, 70, 255))[:3])
                    for key in ('a', 'b'):
                        pos = pair.get(key)
                        if not pos:
                            continue
                        tx, ty = int(pos[0]), int(pos[1])
                        sx = tx * CELL_SIZE + CELL_SIZE // 2
                        sy = ty * CELL_SIZE + CELL_SIZE // 2
                        pygame.draw.circle(screen, color, (sx, sy), 9)
                        pygame.draw.circle(screen, WHITE, (sx, sy), 9, 2)
                        pygame.draw.circle(screen, color, (sx, sy), 4)
                for pair in creative_player_teleports:
                    color = tuple(pair.get('color', (180, 70, 255))[:3])
                    for key in ('a', 'b'):
                        pos = pair.get(key)
                        if not pos:
                            continue
                        tx, ty = int(pos[0]), int(pos[1])
                        sx = tx * CELL_SIZE + CELL_SIZE // 2
                        sy = ty * CELL_SIZE + CELL_SIZE // 2
                        rect = pygame.Rect(sx - 8, sy - 8, 16, 16)
                        pygame.draw.rect(screen, color, rect, border_radius=3)
                        pygame.draw.rect(screen, WHITE, rect, 2, border_radius=3)

            if death_anim is not None:
                draw_pacman_death_animation(screen, death_anim)
                for ghost in ghosts:
                    ghost.draw(screen)
            elif not game_over and not won and not level_transition and respawn_timer == 0:
                # Dessiner la bombe téléguidée si elle est active
                if bombe_active:
                    # Calculer la position à l'écran de la bombe
                    bombe_screen_x = bombe_x * CELL_SIZE + CELL_SIZE // 2
                    bombe_screen_y = bombe_y * CELL_SIZE + CELL_SIZE // 2
                    
                    # Dessiner la bombe (cercle noir avec mèche)
                    bombe_radius = 8
                    pygame.draw.circle(screen, BLACK, (bombe_screen_x, bombe_screen_y), bombe_radius)
                    
                    # Reflet sur la bombe (petit cercle gris)
                    pygame.draw.circle(screen, (100, 100, 100), (bombe_screen_x - 2, bombe_screen_y - 2), 3)
                    
                    # Mèche (ligne brune)
                    mèche_start = (bombe_screen_x, bombe_screen_y - bombe_radius)
                    mèche_end = (bombe_screen_x, bombe_screen_y - bombe_radius - 4)
                    pygame.draw.line(screen, (139, 69, 19), mèche_start, mèche_end, 2)
                    
                    # Flamme sur la mèche (petit triangle orange)
                    flame_points = [
                        (bombe_screen_x, bombe_screen_y - bombe_radius - 4),
                        (bombe_screen_x - 2, bombe_screen_y - bombe_radius - 6),
                        (bombe_screen_x + 2, bombe_screen_y - bombe_radius - 6)
                    ]
                    pygame.draw.polygon(screen, (255, 140, 0), flame_points)
                    
                    # Afficher le temps restant (en secondes)
                    font_bombe = pygame.font.Font(None, 20)
                    time_left = max(0, (bombe_timer + 9) // 10)  # Arrondir vers le haut et afficher en secondes
                    time_text = font_bombe.render(str(time_left), True, WHITE)
                    time_text_rect = time_text.get_rect(center=(bombe_screen_x, bombe_screen_y + bombe_radius + 10))
                    screen.blit(time_text, time_text_rect)
                
                # Dessiner Pacman avec effet de clignotement si invincible et couronne si on en a une
                # La longue vue ou double longue vue est équipée seulement si elle est dans le slot "pouvoir"
                has_longue_vue = ('pouvoir' in inventaire_items and 
                                 (inventaire_items['pouvoir'].get('type') == 'longue vue' or 
                                  inventaire_items['pouvoir'].get('type') == 'double longue vue'))
                is_double_longue_vue = ('pouvoir' in inventaire_items and 
                                       inventaire_items['pouvoir'].get('type') == 'double longue vue')
                # Vérifier si les skins sont équipés dans le slot "pouvoir"
                has_skin_bleu_draw = ('pouvoir' in inventaire_items and 
                                      inventaire_items['pouvoir'].get('type') == 'skin bleu')
                has_skin_orange_draw = ('pouvoir' in inventaire_items and 
                                        inventaire_items['pouvoir'].get('type') == 'skin orange')
                has_skin_rose_draw = ('pouvoir' in inventaire_items and 
                                      inventaire_items['pouvoir'].get('type') == 'skin rose')
                has_skin_rouge_draw = ('pouvoir' in inventaire_items and 
                                       inventaire_items['pouvoir'].get('type') == 'skin rouge')
                # Dessiner Pacman seulement si la bombe n'est pas active (ou toujours le dessiner mais peut-être grisé)
                _trophy_n = 0
                if current_account_index is not None and 0 <= current_account_index < len(accounts):
                    _trophy_n = len(accounts[current_account_index].get("trophies") or [])
                _draw_theme = resolve_character_theme(character_theme, ranked_stats, _trophy_n)
                if not bombe_active:
                    pacman.draw(screen, invincible=(invincibility_timer != 0 or super_vie_active), has_crown=(crown_timer > 0), has_longue_vue=has_longue_vue, has_indigestion=has_indigestion, is_double_longue_vue=is_double_longue_vue, is_rainbow_critique=is_rainbow_critique, has_skin_bleu=has_skin_bleu_draw, has_skin_orange=has_skin_orange_draw, has_skin_rose=has_skin_rose_draw, has_skin_rouge=has_skin_rouge_draw, super_vie_active=super_vie_active, game_character_id=game_character, accessories=equipped_accessories, character_theme=_draw_theme)
                else:
                    # Dessiner Pacman mais grisé/frozen quand la bombe est active
                    pacman.draw(screen, invincible=(invincibility_timer != 0 or super_vie_active), has_crown=(crown_timer > 0), has_longue_vue=has_longue_vue, has_indigestion=has_indigestion, is_double_longue_vue=is_double_longue_vue, is_rainbow_critique=is_rainbow_critique, has_skin_bleu=has_skin_bleu_draw, has_skin_orange=has_skin_orange_draw, has_skin_rose=has_skin_rose_draw, has_skin_rouge=has_skin_rouge_draw, super_vie_active=super_vie_active, game_character_id=game_character, accessories=equipped_accessories, character_theme=_draw_theme)
                for ghost in ghosts:
                    ghost.draw(screen)
                # FX orbe (explosion + éclairs)
                for fx in orbe_fx[:]:
                    if fx.get("kind") == "zap":
                        draw_lightning_bolt(screen, fx)
                    else:
                        draw_orbe_explosion(screen, fx)
                blast_score, blast_crowns, blast_kills = tick_orbe_blasts(orbe_fx, ghosts)
                if blast_score:
                    score += blast_score
                if blast_crowns:
                    crown_count += blast_crowns
                    crown_timer = 30
                    last_ghost_time = 100
                    run_ghosts_killed += blast_kills
                    vulnerable_ghosts_eaten_this_game += blast_kills
                    if blast_kills:
                        progress_daily_quest("eat_ghosts", blast_kills, save_now=True)
                # FX Tir (projectile à travers les murs ; mort à l'impact seulement)
                for fx in tir_fx:
                    draw_tir_shot(screen, fx)
                score += update_tir_fx(tir_fx, ghosts)
            
            font = get_game_font(36)
            jeton_text = font.render(f"Jetons: {jeton_count}", True, (255, 192, 203))  # Rose
            screen.blit(jeton_text, (10, 10))
            
            level_text = font.render(f"Niveau: {level}", True, WHITE)
            screen.blit(level_text, (10, 50))
            
            # Afficher le compteur de couronnes
            crown_count_text = font.render(f"Couronnes: {crown_count}", True, (255, 215, 0))  # Or
            screen.blit(crown_count_text, (10, 90))
            
            # Afficher les vies sous forme de cœurs dessinés (pas le glyphe ♥ → rectangle)
            draw_lives_hearts(screen, lives, x=10, y=130, size=18, gap=6)
            
            if is_ranked_mode:
                font_ranked_hud = pygame.font.Font(None, 28)
                bot_hud = font_ranked_hud.render(f"Classé vs {get_bot_name(ranked_stats['lp'])}", True, (200, 150, 255))
                screen.blit(bot_hud, (10, 168))
                tier_hud = font_ranked_hud.render(get_tier_info(ranked_stats["lp"])["label"], True, get_tier_info(ranked_stats["lp"])["color"])
                screen.blit(tier_hud, (10, 198))
            
            # Bouton retour
            font_button = pygame.font.Font(None, 36)
            game_retour_button = draw_retour_button(screen, right=True, mouse_pos=pygame.mouse.get_pos())
            _mobile_layout = layout_from_settings(game_settings) if should_use_joystick(game_settings) else None
            game_gadget_button = draw_game_gadget_button(
                screen,
                inventaire_items,
                gadget_cooldown=gadget_cooldown,
                mort_cooldown=mort_cooldown,
                bombe_cooldown=bombe_cooldown,
                gadget_cooldown_max=gadget_cooldown_max,
                mort_cooldown_max=mort_cooldown_max,
                bombe_cooldown_max=bombe_cooldown_max,
                mouse_pos=pygame.mouse.get_pos(),
                layout=_mobile_layout,
            )
            if should_use_joystick(game_settings):
                virtual_joystick.draw(screen)
            
            # Message de transition entre niveaux
            if level_transition and not won:
                if is_creative_mode:
                    transition_text = font.render(f"ÉTAGE {level} !", True, YELLOW)
                elif is_multi_map_mode:
                    transition_text = font.render(f"NIVEAU {level} - MAP {map_x + 1},{map_y + 1}/4x4", True, YELLOW)
                else:
                    maze_index = (level - 1) % len(MAZES)
                    transition_text = font.render(f"NIVEAU {level} - CARTE {maze_index + 1}!", True, YELLOW)
                text_rect = transition_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2))
                screen.blit(transition_text, text_rect)
            
            # Afficher les coordonnées de la map en mode multi-map
            if is_multi_map_mode:
                map_info_text = font.render(f"Map: {map_x + 1},{map_y + 1}/4x4", True, YELLOW)
                screen.blit(map_info_text, (10, 170))
            
            # Message de perte de vie
            if respawn_timer > 0:
                lives_lost_text = font.render(f"Vie perdue ! Vies restantes : {lives}", True, RED)
                text_rect = lives_lost_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 20))
                screen.blit(lives_lost_text, text_rect)
                restart_text = font.render("Clic droit pour relancer", True, WHITE)



                

                restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 20))
                screen.blit(restart_text, restart_rect)
            
            if game_over:
                game_over_text = font.render("GAME OVER - Clic droit", True, RED)
                text_rect = game_over_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2))
                screen.blit(game_over_text, text_rect)
            
            if won:
                # Remplace la map par le fond "font" du menu de choix des comptes
                _draw_page_background(screen, "start")
                won_text = render_fitted_name(
                    "Vous avez gagné !", YELLOW,
                    max_width=WINDOW_WIDTH - 24, max_size=48, min_size=20,
                )
                text_rect = won_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
                screen.blit(won_text, text_rect)
                # Garder le bouton retour visible par-dessus
                if game_retour_button is not None:
                    draw_retour_button(screen, game_retour_button)

            # Messages en jeu (ÉCLAIR, etc.)
            draw_reward_animation(screen, reward_animations)
            # Tutoriel interactif au doigt en partie (Niveau 1)
            gameplay_tuto.draw_game_overlay(
                screen, maze=maze, pacman=pacman, ghosts=ghosts, lives=lives, retour_button=game_retour_button
            )
        
        update_achievement_toasts(
            achievement_toasts, music, game_settings.get("sfx_volume", 0.6)
        )
        draw_achievement_toasts(screen, achievement_toasts)
        pygame.display.flip()
        tick_community_bots(accounts, current_state)
        # Augmenter la vitesse avec les niveaux (plus lentement pour plus de facilité)
        if (current_state == GAME and not gameplay_tuto.is_game_paused()) or current_state == RANKED_ARENA or current_state == LOCAL_CONCOURS_GAME or current_state == GHOST_MODE:
            current_fps = BASE_FPS + (level - 1)  # +1 FPS par niveau au lieu de +2
            clock.tick(min(current_fps, 15))  # Max 15 FPS au lieu de 20
        else:
            clock.tick(30)  # FPS constant pour le menu
    
    # Sauvegarder toutes les données avant de quitter
    local_concours_searcher.stop()
    if current_account_index is not None:
        save_game_data_for_account(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus, pass_plus_purchased, last_daily_reward_date, login_streak, last_login_date, streak_claimed_milestones)
    
    pygame.quit()
    sys.exit()
