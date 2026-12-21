"""Un coup de labyrinthe : déplacement, collisions, mort, niveau suivant."""
from game.screens.bag import MazeStepDone

def step_maze(_frame):
    is_adventure_mode = _frame.is_adventure_mode
    calculate_invincibilite_bonus = _frame.calculate_invincibilite_bonus
    capacite_items = _frame.capacite_items
    inventaire_items = _frame.inventaire_items
    DEATH_ANIM_DURATION = _frame.DEATH_ANIM_DURATION
    is_ranked_mode = _frame.is_ranked_mode
    finish_ranked_match = _frame.finish_ranked_match
    gameplay_tuto = _frame.gameplay_tuto
    is_creative_mode = _frame.is_creative_mode
    current_account_index = _frame.current_account_index
    accounts = _frame.accounts
    update_hard_win_streak = _frame.update_hard_win_streak
    difficulty = _frame.difficulty
    save_accounts_data = _frame.save_accounts_data
    find_creative_spawn = _frame.find_creative_spawn
    creative_ghosts = _frame.creative_ghosts
    creative_spawn = _frame.creative_spawn
    respawn_player_and_ghosts = _frame.respawn_player_and_ghosts
    GRID_HEIGHT = _frame.GRID_HEIGHT
    GRID_WIDTH = _frame.GRID_WIDTH
    play_game_sfx = _frame.play_game_sfx
    bombe_x = _frame.bombe_x
    bombe_y = _frame.bombe_y
    ghost_is_out = _frame.ghost_is_out
    despawn_ghost_at_death = _frame.despawn_ghost_at_death
    update_maze_cell_display = _frame.update_maze_cell_display
    MAZES = _frame.MAZES
    EXIT_PORTAL_CELL = _frame.EXIT_PORTAL_CELL
    clear_maze_collectibles = _frame.clear_maze_collectibles
    find_creative_teleport_destination = _frame.find_creative_teleport_destination
    creative_teleports = _frame.creative_teleports
    creative_player_teleports = _frame.creative_player_teleports
    creative_gravity = _frame.creative_gravity
    creative_gravity_interval_frames = _frame.creative_gravity_interval_frames
    apply_creative_gravity_step = _frame.apply_creative_gravity_step
    creative_player_gravity = _frame.creative_player_gravity
    get_equipped_pouvoir_type = _frame.get_equipped_pouvoir_type
    calculate_armor_lives_bonus = _frame.calculate_armor_lives_bonus
    MAX_LIVES = _frame.MAX_LIVES
    ICE_DURATION = _frame.ICE_DURATION
    pacgomme_timers = _frame.pacgomme_timers
    get_equipped_gadget = _frame.get_equipped_gadget
    calculate_fire_duration = _frame.calculate_fire_duration
    FIRE_DURATION = _frame.FIRE_DURATION
    music = _frame.music
    game_settings = _frame.game_settings
    progress_daily_quest = _frame.progress_daily_quest
    add_run_pacoins = _frame.add_run_pacoins
    roll_coup_critique = _frame.roll_coup_critique
    pouvoir_items = _frame.pouvoir_items
    RAINBOW_CRIT_DURATION = _frame.RAINBOW_CRIT_DURATION
    reward_animations = _frame.reward_animations
    WINDOW_WIDTH = _frame.WINDOW_WIDTH
    WINDOW_HEIGHT = _frame.WINDOW_HEIGHT
    calculate_indigestion_chance = _frame.calculate_indigestion_chance
    random = _frame.random
    math = _frame.math
    get_most_common_ghost_color = _frame.get_most_common_ghost_color
    Ghost = _frame.Ghost
    jeton_bank_threshold = _frame.jeton_bank_threshold
    extra_life_jeton_threshold = _frame.extra_life_jeton_threshold
    count_points = _frame.count_points
    current_state = _frame.current_state
    GAME = _frame.GAME
    grant_level_clear_trophies = _frame.grant_level_clear_trophies
    apply_coffre_level_rewards = _frame.apply_coffre_level_rewards
    start_next_level = _frame.start_next_level
    BLUE = _frame.BLUE
    GHOST_ORANGE = _frame.GHOST_ORANGE
    PACGOMME_RESPAWN_TIME = _frame.PACGOMME_RESPAWN_TIME
    calculate_orbe_blast_radius = _frame.calculate_orbe_blast_radius
    push_orbe_fx = _frame.push_orbe_fx
    orbe_fx = _frame.orbe_fx
    maze_has_exit_portal = _frame.maze_has_exit_portal
    creative_planned_exit = _frame.creative_planned_exit
    place_exit_portal = _frame.place_exit_portal
    advance_creative_after_portal = _frame.advance_creative_after_portal
    place_ghost_far_from_player = _frame.place_ghost_far_from_player
    pieges = _frame.pieges
    GHOST_PINK = _frame.GHOST_PINK
    PIEGE_IMMOBILISATION_DURATION = _frame.PIEGE_IMMOBILISATION_DURATION
    ranked_extra_ghost_updates = _frame.ranked_extra_ghost_updates
    super_vie_active = _frame.super_vie_active
    note_ghost_friend_touch = _frame.note_ghost_friend_touch
    register_ghost_kill = _frame.register_ghost_kill
    auto_save_account_data = _frame.auto_save_account_data
    gadget_items = _frame.gadget_items
    objet_items = _frame.objet_items
    bon_marche_ameliore = _frame.bon_marche_ameliore
    battle_pass_xp = _frame.battle_pass_xp
    battle_pass_claimed_rewards = _frame.battle_pass_claimed_rewards
    gemme_poche = _frame.gemme_poche
    used_stars = _frame.used_stars
    battle_pass_plus_claimed_rewards = _frame.battle_pass_plus_claimed_rewards
    used_stars_plus = _frame.used_stars_plus
    RED = _frame.RED
    note_player_death = _frame.note_player_death
    start_death_animation = _frame.start_death_animation
    is_multi_map_mode = _frame.is_multi_map_mode
    level = _frame.level
    level_transition = _frame.level_transition
    level_transition_timer = _frame.level_transition_timer
    invincibilite_bonus = _frame.invincibilite_bonus
    invincibility_timer = _frame.invincibility_timer
    ice_tiles = _frame.ice_tiles
    pacman_last_pos = _frame.pacman_last_pos
    pacman = _frame.pacman
    death_anim = _frame.death_anim
    game_over = _frame.game_over
    respawn_timer = _frame.respawn_timer
    maze = _frame.maze
    lives = _frame.lives
    ghosts = _frame.ghosts
    vulnerable_timer = _frame.vulnerable_timer
    fire_tiles = _frame.fire_tiles
    fire_active = _frame.fire_active
    fire_timer = _frame.fire_timer
    gadget_cooldown = _frame.gadget_cooldown
    mort_cooldown = _frame.mort_cooldown
    bombe_cooldown = _frame.bombe_cooldown
    bombe_active = _frame.bombe_active
    pacman_frozen = _frame.pacman_frozen
    bombe_timer = _frame.bombe_timer
    portal1_pos = _frame.portal1_pos
    portal2_pos = _frame.portal2_pos
    portal_use_count = _frame.portal_use_count
    mur_pos = _frame.mur_pos
    mur_use_count = _frame.mur_use_count
    crown_timer = _frame.crown_timer
    indigestion_timer = _frame.indigestion_timer
    has_indigestion = _frame.has_indigestion
    rainbow_timer = _frame.rainbow_timer
    is_rainbow_critique = _frame.is_rainbow_critique
    last_ghost_time = _frame.last_ghost_time
    won = _frame.won
    score = _frame.score
    map_x = _frame.map_x
    map_y = _frame.map_y
    portal_level_clear = _frame.portal_level_clear
    creative_teleport_cooldown = _frame.creative_teleport_cooldown
    creative_player_teleport_cooldown = _frame.creative_player_teleport_cooldown
    creative_gravity_timer = _frame.creative_gravity_timer
    creative_player_gravity_timer = _frame.creative_player_gravity_timer
    jeton_count = _frame.jeton_count
    jeton_poche = _frame.jeton_poche
    crown_poche = _frame.crown_poche
    crown_count = _frame.crown_count
    first_level_success_unlocked = _frame.first_level_success_unlocked
    grande_couronne_count = _frame.grande_couronne_count
    vulnerable_ghosts_eaten_this_game = _frame.vulnerable_ghosts_eaten_this_game
    ghost_friend_touching = _frame.ghost_friend_touching
    ghost_timers = _frame.ghost_timers
    row = _frame.row
    try:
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
                    respawn_timer = 12  # Courte pause après l'animation avant de rejouer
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
                        prev_map_x, prev_map_y = map_x, map_y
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
                            next_maze = [row[:] for row in MAZES[maze_index]]
                            # Réinitialiser les points et pacgommes sur la nouvelle map
                            for y in range(GRID_HEIGHT):
                                for x in range(GRID_WIDTH):
                                    if next_maze[y][x] == 0:
                                        next_maze[y][x] = 2  # Remettre les points
                            landed = next_maze[pacman.y][pacman.x] if 0 <= pacman.y < GRID_HEIGHT and 0 <= pacman.x < GRID_WIDTH else 1
                            if landed == 1:
                                map_x, map_y = prev_map_x, prev_map_y
                                pacman.x, pacman.y = old_x, old_y
                                map_changed = False
                            else:
                                maze = next_maze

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
                # Seuil pacoins → +1 vie (facile 100, normal 200, difficile 500, hardcore jamais)
                jeton_threshold = jeton_bank_threshold(difficulty)
                life_threshold = extra_life_jeton_threshold(difficulty)
                if jeton_count >= jeton_threshold:
                    if life_threshold is not None and lives < current_max_lives:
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
                        level_transition_timer = 20  # 2 secondes de transition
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
                # Seuil pacoins → +1 vie (facile 100, normal 200, difficile 500, hardcore jamais)
                jeton_threshold = jeton_bank_threshold(difficulty)
                life_threshold = extra_life_jeton_threshold(difficulty)
                if jeton_count >= jeton_threshold:
                    if life_threshold is not None and lives < current_max_lives:
                        lives += 1
                        play_game_sfx("extra_life", min_interval_ms=250)
                    # Mettre les jetons et couronnes dans la poche (sauf en mode aventure)
                    if not is_adventure_mode:
                        jeton_poche += jeton_count
                    crown_poche += crown_count
                    jeton_count = 0  # Réinitialiser le compteur de jetons
                    crown_count = 0  # Réinitialiser le compteur de couronnes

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
                            # Seuil pacoins → +1 vie (facile 100, normal 200, difficile 500, hardcore jamais)
                            jeton_threshold = jeton_bank_threshold(difficulty)
                            life_threshold = extra_life_jeton_threshold(difficulty)
                            if jeton_count >= jeton_threshold:
                                if life_threshold is not None and lives < MAX_LIVES:
                                    lives += 1
                                    play_game_sfx("extra_life", min_interval_ms=250)
                                if not is_adventure_mode:
                                    jeton_poche += jeton_count
                                crown_poche += crown_count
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
                                level_transition_timer = 20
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
                            # Seuil pacoins → +1 vie (facile 100, normal 200, difficile 500, hardcore jamais)
                            jeton_threshold = jeton_bank_threshold(difficulty)
                            life_threshold = extra_life_jeton_threshold(difficulty)
                            if jeton_count >= jeton_threshold:
                                if life_threshold is not None and lives < MAX_LIVES:
                                    lives += 1
                                    play_game_sfx("extra_life", min_interval_ms=250)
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
                    raise MazeStepDone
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
                level_transition_timer = 20  # 2 secondes de transition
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
                # Disparition après mort : 5 s puis réapparition loin du joueur
                if getattr(ghost, "orbe_despawn_timer", 0) > 0:
                    ghost.orbe_despawn_timer -= 1
                    if ghost.orbe_despawn_timer <= 0:
                        ghost.orbe_despawn_timer = 0
                        ghost.hits_taken = 0
                        ghost.eyes = False
                        ghost.vulnerable = False
                        ghost.returning = False
                        place_ghost_far_from_player(ghost, maze, pacman, ghosts)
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
                        jeton_threshold = jeton_bank_threshold(difficulty)
                        life_threshold = extra_life_jeton_threshold(difficulty)
                        if jeton_count >= jeton_threshold:
                            if life_threshold is not None and lives < MAX_LIVES:
                                lives += 1
                                play_game_sfx("extra_life", min_interval_ms=250)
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
                                place_ghost_far_from_player(ghost, maze, pacman, ghosts)
                            continue  # Passer au fantôme suivant
                        # Pacman mange le fantôme — disparition 5 s sur place (mode normal)
                        music.play_ghost_eat(game_settings.get("sfx_volume", 0.6))
                        score += 300  # 200 points de base + 100 points bonus
                        vulnerable_ghosts_eaten_this_game += 1  # Compter le fantôme mangé
                        register_ghost_kill()
                        # Sauvegarder l'XP gagné
                        if current_account_index is not None:
                            auto_save_account_data(current_account_index, pouvoir_items, gadget_items, objet_items, capacite_items, inventaire_items, jeton_poche, crown_poche, bon_marche_ameliore, battle_pass_xp, battle_pass_claimed_rewards, gemme_poche, used_stars, accounts, battle_pass_plus_claimed_rewards, used_stars_plus)
                        # Seuil pacoins → +1 vie (facile 100, normal 200, difficile 500, hardcore jamais)
                        jeton_threshold = jeton_bank_threshold(difficulty)
                        life_threshold = extra_life_jeton_threshold(difficulty)
                        if jeton_count >= jeton_threshold:
                            if life_threshold is not None and lives < MAX_LIVES:
                                lives += 1
                                play_game_sfx("extra_life", min_interval_ms=250)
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
                    level_transition_timer = 20  # 2 secondes de transition
                    play_game_sfx("level_up")
    except MazeStepDone:
        pass
    _frame.is_multi_map_mode = is_multi_map_mode
    _frame.level = level
    _frame.level_transition = level_transition
    _frame.level_transition_timer = level_transition_timer
    _frame.invincibilite_bonus = invincibilite_bonus
    _frame.invincibility_timer = invincibility_timer
    _frame.ice_tiles = ice_tiles
    _frame.pacman_last_pos = pacman_last_pos
    _frame.pacman = pacman
    _frame.death_anim = death_anim
    _frame.game_over = game_over
    _frame.respawn_timer = respawn_timer
    _frame.maze = maze
    _frame.lives = lives
    _frame.ghosts = ghosts
    _frame.vulnerable_timer = vulnerable_timer
    _frame.fire_tiles = fire_tiles
    _frame.fire_active = fire_active
    _frame.fire_timer = fire_timer
    _frame.gadget_cooldown = gadget_cooldown
    _frame.mort_cooldown = mort_cooldown
    _frame.bombe_cooldown = bombe_cooldown
    _frame.bombe_active = bombe_active
    _frame.pacman_frozen = pacman_frozen
    _frame.bombe_timer = bombe_timer
    _frame.portal1_pos = portal1_pos
    _frame.portal2_pos = portal2_pos
    _frame.portal_use_count = portal_use_count
    _frame.mur_pos = mur_pos
    _frame.mur_use_count = mur_use_count
    _frame.crown_timer = crown_timer
    _frame.indigestion_timer = indigestion_timer
    _frame.has_indigestion = has_indigestion
    _frame.rainbow_timer = rainbow_timer
    _frame.is_rainbow_critique = is_rainbow_critique
    _frame.last_ghost_time = last_ghost_time
    _frame.won = won
    _frame.score = score
    _frame.map_x = map_x
    _frame.map_y = map_y
    _frame.portal_level_clear = portal_level_clear
    _frame.creative_teleport_cooldown = creative_teleport_cooldown
    _frame.creative_player_teleport_cooldown = creative_player_teleport_cooldown
    _frame.creative_gravity_timer = creative_gravity_timer
    _frame.creative_player_gravity_timer = creative_player_gravity_timer
    _frame.jeton_count = jeton_count
    _frame.jeton_poche = jeton_poche
    _frame.crown_poche = crown_poche
    _frame.crown_count = crown_count
    _frame.first_level_success_unlocked = first_level_success_unlocked
    _frame.grande_couronne_count = grande_couronne_count
    _frame.vulnerable_ghosts_eaten_this_game = vulnerable_ghosts_eaten_this_game
    _frame.ghost_friend_touching = ghost_friend_touching
    _frame.ghost_timers = ghost_timers
    _frame.row = row
    return True

