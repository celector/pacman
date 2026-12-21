"""Écran du jeu, extrait de la boucle principale.
Les valeurs vivantes arrivent dans _frame et repartent vers la boucle.
"""

def paint_game(_frame):
    current_state = _frame.current_state
    GAME = _frame.GAME
    screen = _frame.screen
    BLACK = _frame.BLACK
    draw_maze = _frame.draw_maze
    maze = _frame.maze
    ice_tiles = _frame.ice_tiles
    fire_tiles = _frame.fire_tiles
    is_adventure_mode = _frame.is_adventure_mode
    is_creative_mode = _frame.is_creative_mode
    CREATIVE_WALL_COLOR = _frame.CREATIVE_WALL_COLOR
    CREATIVE_FLOOR_COLOR = _frame.CREATIVE_FLOOR_COLOR
    inventaire_items = _frame.inventaire_items
    pacman = _frame.pacman
    draw_puenteur_perimeter = _frame.draw_puenteur_perimeter
    pygame = _frame.pygame
    pieges = _frame.pieges
    CELL_SIZE = _frame.CELL_SIZE
    math = _frame.math
    portal1_pos = _frame.portal1_pos
    portal2_pos = _frame.portal2_pos
    creative_teleports = _frame.creative_teleports
    WHITE = _frame.WHITE
    creative_player_teleports = _frame.creative_player_teleports
    death_anim = _frame.death_anim
    draw_pacman_death_animation = _frame.draw_pacman_death_animation
    ghosts = _frame.ghosts
    game_over = _frame.game_over
    won = _frame.won
    level_transition = _frame.level_transition
    respawn_timer = _frame.respawn_timer
    bombe_active = _frame.bombe_active
    bombe_x = _frame.bombe_x
    bombe_y = _frame.bombe_y
    bombe_timer = _frame.bombe_timer
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    resolve_character_theme = _frame.resolve_character_theme
    character_theme = _frame.character_theme
    ranked_stats = _frame.ranked_stats
    invincibility_timer = _frame.invincibility_timer
    super_vie_active = _frame.super_vie_active
    has_indigestion = _frame.has_indigestion
    is_rainbow_critique = _frame.is_rainbow_critique
    game_character = _frame.game_character
    equipped_accessories = _frame.equipped_accessories
    orbe_fx = _frame.orbe_fx
    draw_lightning_bolt = _frame.draw_lightning_bolt
    draw_orbe_explosion = _frame.draw_orbe_explosion
    tick_orbe_blasts = _frame.tick_orbe_blasts
    progress_daily_quest = _frame.progress_daily_quest
    tir_fx = _frame.tir_fx
    draw_tir_shot = _frame.draw_tir_shot
    update_tir_fx = _frame.update_tir_fx
    get_game_font = _frame.get_game_font
    jeton_count = _frame.jeton_count
    level = _frame.level
    draw_lives_hearts = _frame.draw_lives_hearts
    lives = _frame.lives
    is_ranked_mode = _frame.is_ranked_mode
    get_bot_name = _frame.get_bot_name
    get_tier_info = _frame.get_tier_info
    draw_retour_button = _frame.draw_retour_button
    should_use_joystick = _frame.should_use_joystick
    game_settings = _frame.game_settings
    layout_from_settings = _frame.layout_from_settings
    draw_game_gadget_button = _frame.draw_game_gadget_button
    gadget_cooldown = _frame.gadget_cooldown
    mort_cooldown = _frame.mort_cooldown
    bombe_cooldown = _frame.bombe_cooldown
    gadget_cooldown_max = _frame.gadget_cooldown_max
    mort_cooldown_max = _frame.mort_cooldown_max
    bombe_cooldown_max = _frame.bombe_cooldown_max
    virtual_joystick = _frame.virtual_joystick
    YELLOW = _frame.YELLOW
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    is_multi_map_mode = _frame.is_multi_map_mode
    map_x = _frame.map_x
    map_y = _frame.map_y
    RED = _frame.RED
    _draw_page_background = _frame._draw_page_background
    render_fitted_name = _frame.render_fitted_name
    draw_reward_animation = _frame.draw_reward_animation
    reward_animations = _frame.reward_animations
    gameplay_tuto = _frame.gameplay_tuto
    crown_timer = _frame.crown_timer
    score = _frame.score
    crown_count = _frame.crown_count
    last_ghost_time = _frame.last_ghost_time
    run_ghosts_killed = _frame.run_ghosts_killed
    vulnerable_ghosts_eaten_this_game = _frame.vulnerable_ghosts_eaten_this_game
    game_retour_button = _frame.game_retour_button
    game_gadget_button = _frame.game_gadget_button
    if not (current_state == GAME):
        return False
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
        else:
            transition_text = font.render(f"NIVEAU {level}", True, YELLOW)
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
    _frame.crown_timer = crown_timer
    _frame.score = score
    _frame.crown_count = crown_count
    _frame.last_ghost_time = last_ghost_time
    _frame.run_ghosts_killed = run_ghosts_killed
    _frame.vulnerable_ghosts_eaten_this_game = vulnerable_ghosts_eaten_this_game
    _frame.game_retour_button = game_retour_button
    _frame.game_gadget_button = game_gadget_button
    return True

