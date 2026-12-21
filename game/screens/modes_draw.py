"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_ghost_mode(_frame):
    current_state = _frame.current_state
    GHOST_MODE = _frame.GHOST_MODE
    ghost_hunt = _frame.ghost_hunt
    draw_ghost_hunt = _frame.draw_ghost_hunt
    screen = _frame.screen
    should_use_joystick = _frame.should_use_joystick
    game_settings = _frame.game_settings
    virtual_joystick = _frame.virtual_joystick
    if not (current_state == GHOST_MODE and ghost_hunt is not None):
        return False
    draw_ghost_hunt(screen, ghost_hunt)
    if should_use_joystick(game_settings):
        virtual_joystick.draw(screen)
    return True


def paint_play_mode_menu(_frame):
    current_state = _frame.current_state
    PLAY_MODE_MENU = _frame.PLAY_MODE_MENU
    warmup_ranked_ui = _frame.warmup_ranked_ui
    draw_play_mode_menu = _frame.draw_play_mode_menu
    screen = _frame.screen
    MODE_UNLOCKS = _frame.MODE_UNLOCKS
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    gameplay_tuto = _frame.gameplay_tuto
    is_play_mode_unlocked = _frame.is_play_mode_unlocked
    accounts = _frame.accounts
    current_account_index = _frame.current_account_index
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    ranked_ui_warmed = _frame.ranked_ui_warmed
    play_mode_ui_cache = _frame.play_mode_ui_cache
    if not (current_state == PLAY_MODE_MENU):
        return False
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
    _frame.ranked_ui_warmed = ranked_ui_warmed
    _frame.play_mode_ui_cache = play_mode_ui_cache
    return True


def paint_local_concours_search(_frame):
    current_state = _frame.current_state
    LOCAL_CONCOURS_SEARCH = _frame.LOCAL_CONCOURS_SEARCH
    local_concours_searcher = _frame.local_concours_searcher
    MAZES = _frame.MAZES
    LOCAL_CONCOURS_GAME = _frame.LOCAL_CONCOURS_GAME
    draw_local_match = _frame.draw_local_match
    screen = _frame.screen
    should_use_joystick = _frame.should_use_joystick
    game_settings = _frame.game_settings
    virtual_joystick = _frame.virtual_joystick
    draw_local_concours_search = _frame.draw_local_concours_search
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    pygame = _frame.pygame
    local_concours_started_at = _frame.local_concours_started_at
    local_concours_retour_button = _frame.local_concours_retour_button
    local_concours_ui_cache = _frame.local_concours_ui_cache
    if not (current_state == LOCAL_CONCOURS_SEARCH):
        return False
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
    _frame.current_state = current_state
    _frame.local_concours_retour_button = local_concours_retour_button
    _frame.local_concours_ui_cache = local_concours_ui_cache
    return True


def paint_local_concours_game(_frame):
    current_state = _frame.current_state
    LOCAL_CONCOURS_GAME = _frame.LOCAL_CONCOURS_GAME
    local_concours_searcher = _frame.local_concours_searcher
    LOCAL_CONCOURS_SEARCH = _frame.LOCAL_CONCOURS_SEARCH
    draw_local_match = _frame.draw_local_match
    screen = _frame.screen
    should_use_joystick = _frame.should_use_joystick
    game_settings = _frame.game_settings
    virtual_joystick = _frame.virtual_joystick
    local_concours_retour_button = _frame.local_concours_retour_button
    if not (current_state == LOCAL_CONCOURS_GAME):
        return False
    local_concours_searcher.tick()
    if local_concours_searcher.match is None:
        current_state = LOCAL_CONCOURS_SEARCH
    else:
        local_concours_retour_button = draw_local_match(screen, local_concours_searcher.match)
        if should_use_joystick(game_settings):
            virtual_joystick.draw(screen)
    _frame.current_state = current_state
    _frame.local_concours_retour_button = local_concours_retour_button
    return True


def paint_ranked_menu(_frame):
    current_state = _frame.current_state
    RANKED_MENU = _frame.RANKED_MENU
    draw_ranked_menu = _frame.draw_ranked_menu
    screen = _frame.screen
    ranked_stats = _frame.ranked_stats
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    BLACK = _frame.BLACK
    WHITE = _frame.WHITE
    YELLOW = _frame.YELLOW
    RED = _frame.RED
    ranked_show_ranks = _frame.ranked_show_ranks
    ranked_ui_cache = _frame.ranked_ui_cache
    if not (current_state == RANKED_MENU):
        return False
    ranked_ui_cache = draw_ranked_menu(
        screen, ranked_stats, WINDOW_WIDTH, WINDOW_HEIGHT,
        {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED},
        show_ranks=ranked_show_ranks,
    )
    _frame.ranked_ui_cache = ranked_ui_cache
    return True


def paint_ranked_arena(_frame):
    current_state = _frame.current_state
    RANKED_ARENA = _frame.RANKED_ARENA
    arena_match = _frame.arena_match
    draw_arena_game = _frame.draw_arena_game
    screen = _frame.screen
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    BLACK = _frame.BLACK
    WHITE = _frame.WHITE
    YELLOW = _frame.YELLOW
    RED = _frame.RED
    DARK_BLUE = _frame.DARK_BLUE
    should_use_joystick = _frame.should_use_joystick
    game_settings = _frame.game_settings
    virtual_joystick = _frame.virtual_joystick
    if not (current_state == RANKED_ARENA and arena_match is not None):
        return False
    draw_arena_game(
        screen, arena_match, WINDOW_WIDTH, WINDOW_HEIGHT,
        {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED, "DARK_BLUE": DARK_BLUE},
    )
    if should_use_joystick(game_settings):
        virtual_joystick.draw(screen)
    return True


def paint_ranked_result_menu(_frame):
    current_state = _frame.current_state
    RANKED_RESULT_MENU = _frame.RANKED_RESULT_MENU
    ranked_result_info = _frame.ranked_result_info
    draw_ranked_result = _frame.draw_ranked_result
    screen = _frame.screen
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    BLACK = _frame.BLACK
    WHITE = _frame.WHITE
    YELLOW = _frame.YELLOW
    RED = _frame.RED
    ranked_result_ui_cache = _frame.ranked_result_ui_cache
    if not (current_state == RANKED_RESULT_MENU and ranked_result_info):
        return False
    ranked_result_ui_cache = draw_ranked_result(
        screen, ranked_result_info, WINDOW_WIDTH, WINDOW_HEIGHT,
        {"BLACK": BLACK, "WHITE": WHITE, "YELLOW": YELLOW, "RED": RED},
    )
    _frame.ranked_result_ui_cache = ranked_result_ui_cache
    return True

