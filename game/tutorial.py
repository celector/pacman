"""Tutoriel interactif dans le style du début : écran grisé, zone éclairée, doigt animé et légende."""

import math
import pygame

from game.settings import key_display_name

from game.account_ui import draw_tutorial_finger
from game.constants import (
    CELL_SIZE,
    EXIT_PORTAL_CELL,
    TOTAL_TROPHY_COUNT,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


def _format_controls_label(controls):
    """Formate les touches de déplacement actuelles en texte court."""
    if not isinstance(controls, dict):
        return "les flèches"
    names = []
    for action in ("up", "left", "down", "right"):
        code = controls.get(action)
        if code is not None:
            names.append(key_display_name(code))
    if not names:
        return "les flèches"
    arrow_set = {
        "Haut", "Bas", "Gauche", "Droite",
        "Flèche haut", "Flèche bas", "Flèche gauche", "Flèche droite",
        "↑", "↓", "←", "→",
    }
    if set(names) <= arrow_set:
        return "les flèches"
    return "/".join(names)


def _wrap_caption(font, text, max_width):
    """Découpe une légende en lignes qui tiennent dans max_width pixels."""
    words = text.split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for word in words[1:]:
        cand = f"{cur} {word}"
        if font.size(cand)[0] <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def _draw_guide_caption(screen, lines, *, at_top=False, subhint=None):
    """Texte blanc avec ombre (même style que draw_start_account_hint), en bas ou en haut."""
    font = pygame.font.Font(None, 32)
    wrapped = []
    max_w = WINDOW_WIDTH - 36
    for raw in lines:
        wrapped.extend(_wrap_caption(font, raw, max_w))

    line_h = 30
    sub_h = 22 if subhint else 0
    total_h = len(wrapped) * line_h + sub_h

    if at_top:
        start_y = 54
    else:
        start_y = WINDOW_HEIGHT - total_h - 14

    # Léger bandeau sombre très doux derrière le texte pour une lisibilité parfaite
    band = pygame.Surface((WINDOW_WIDTH, total_h + 18), pygame.SRCALPHA)
    band.fill((14, 16, 26, 155))
    screen.blit(band, (0, max(0, start_y - 9)))

    y = start_y
    for line in wrapped:
        shadow = font.render(line, True, (18, 16, 26))
        surf = font.render(line, True, WHITE)
        rect = surf.get_rect(centerx=WINDOW_WIDTH // 2, top=y)
        screen.blit(shadow, rect.move(2, 2))
        screen.blit(surf, rect)
        y += line_h

    if subhint:
        sfont = pygame.font.Font(None, 23)
        sshadow = sfont.render(subhint, True, (18, 16, 26))
        ssurf = sfont.render(subhint, True, (255, 235, 130))
        srect = ssurf.get_rect(centerx=WINDOW_WIDTH // 2, top=y + 2)
        screen.blit(sshadow, srect.move(1, 1))
        screen.blit(ssurf, srect)


def _draw_finger_spotlight(screen, target_rect, lines, *, pad=6, shade_alpha=170, subhint=None):
    """Grise tout l'écran sauf target_rect, pose le doigt animé et affiche la légende."""
    orig = screen.copy()

    shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    shade.fill((48, 50, 62, shade_alpha))
    screen.blit(shade, (0, 0))

    at_top = False
    if target_rect is not None:
        clip = target_rect.inflate(pad * 2, pad * 2).clip(screen.get_rect())
        if clip.width > 0 and clip.height > 0:
            screen.blit(orig, clip.topleft, area=clip)
            pulse = 3 + int(2 * math.sin(pygame.time.get_ticks() / 220.0))
            ring = clip.inflate(pulse * 2, pulse * 2).clip(screen.get_rect())
            pygame.draw.rect(screen, (255, 230, 80), ring, 3, border_radius=10)

        # Placer le doigt sans qu'il sorte de la fenêtre
        finger_rect = target_rect.copy()
        if finger_rect.left < 44:
            finger_rect.left = 44
        if finger_rect.bottom > WINDOW_HEIGHT - 64:
            finger_rect.bottom = WINDOW_HEIGHT - 64
        draw_tutorial_finger(screen, finger_rect)

        # Si la cible (et le doigt dessous) est dans le bas de l'écran, placer la légende en haut
        if target_rect.bottom > WINDOW_HEIGHT - 195:
            at_top = True

    _draw_guide_caption(screen, lines, at_top=at_top, subhint=subhint)


def _find_nearest_cell(maze, target_value, ref_x, ref_y):
    """Trouve la case la plus proche de (ref_x, ref_y) contenant target_value."""
    best = None
    best_d = 10**9
    for y, row in enumerate(maze or []):
        for x, val in enumerate(row):
            if val == target_value:
                d = abs(x - ref_x) + abs(y - ref_y)
                if d < best_d:
                    best_d = d
                    best = (x, y)
    return best


def _cell_rect(cx, cy):
    return pygame.Rect(cx * CELL_SIZE, cy * CELL_SIZE, CELL_SIZE, CELL_SIZE)


MENU_TOUR_STEPS = (
    "tour_magasin",
    "tour_inventaire",
    "tour_poche",
    "tour_recompenses",
    "tour_defis",
    "tour_passe",
    "tour_more",
    "tour_done",
)

# Rayons du magasin, dans l'ordre du doigt : on entre, puis on ressort.
SHOP_HUB_ORDER = (
    "shop_gadget",
    "shop_pouvoir",
    "shop_objet",
    "shop_capacite",
    "shop_vente",
    "shop_boutique",
)
SHOP_PAGE_OF = {hub: hub + "_in" for hub in SHOP_HUB_ORDER}
SHOP_HUB_OF_PAGE = {page: hub for hub, page in SHOP_PAGE_OF.items()}

# Écrans inventaire / poche / récompenses / défis : même logique (entrer puis ressortir).
PAGE_TOUR_OPEN = {
    "tour_inventaire": ("tour_inventaire_in", "open_inventaire"),
    "tour_poche": ("tour_poche_in", "open_poche"),
    "tour_recompenses": ("tour_recompenses_in", "open_rewards"),
    "tour_defis": ("tour_defis_in", "open_defis"),
}
PAGE_TOUR_IN = (
    "tour_inventaire_in",
    "tour_poche_in",
    "tour_recompenses_in",
    "tour_defis_in",
)
PAGE_TOUR_NEXT = {
    "tour_inventaire_in": "tour_poche",
    "tour_poche_in": "tour_recompenses",
    "tour_recompenses_in": "tour_defis",
    "tour_defis_in": "tour_passe",
}


class GameplayTutorial:
    """Suite complète du tutoriel avec le doigt : menus -> Niveau 1 -> tour du menu."""

    def __init__(self):
        self.active = False
        # Phases :
        #   "menu_jeu"       -> sur MENU, doigt sur JEU
        #   "mode_classique" -> sur PLAY_MODE_MENU, doigt sur JOUER
        #   "inv_commencer"  -> sur INVENTAIRE, doigt sur COMMENCER
        #   "game"           -> pendant le Niveau 1 (avec current_tip éventuel)
        #   "tour_*"         -> sur MENU après le Niveau 1, tour des boutons au doigt
        self.phase = None
        self.current_tip = None
        self.seen = set()
        self.dots_eaten = 0
        self.pacgommes_eaten = 0
        self.portal_opened = False
        self.controls = None
        self.skip_rect = None

    def start_after_account(self, controls=None):
        """Lance la suite du tuto dès qu'on rentre dans le compte créé."""
        self.active = True
        self.phase = "menu_jeu"
        self.current_tip = None
        self.seen = set()
        self.dots_eaten = 0
        self.pacgommes_eaten = 0
        self.portal_opened = False
        self.controls = controls
        self.skip_rect = None

    def start_level1(self, controls=None):
        """Démarre la partie guidée dans le Niveau 1 (4 pointages au doigt au début)."""
        if controls is not None:
            self.controls = controls
        self.active = True
        self.phase = "game"
        self.dots_eaten = 0
        self.pacgommes_eaten = 0
        self.portal_opened = False
        self._open_tip("intro_player")

    def stop(self):
        """Termine proprement le tutoriel."""
        self.active = False
        self.phase = None
        self.current_tip = None
        self.skip_rect = None

    def is_game_paused(self):
        """Vrai quand le doigt explique quelque chose en partie (le jeu attend)."""
        return self.active and self.phase == "game" and self.current_tip is not None

    def is_menu_tour(self):
        return self.active and self.phase in MENU_TOUR_STEPS

    def is_shop_tour(self):
        return self.active and self.phase in (*SHOP_PAGE_OF, *SHOP_HUB_OF_PAGE)

    def is_shop_hub(self):
        return self.active and self.phase in SHOP_PAGE_OF

    def is_shop_page(self):
        return self.active and self.phase in SHOP_HUB_OF_PAGE

    def is_page_tour(self):
        """Vrai pendant le tour à l'intérieur d'Inventaire / Poche / Récompenses / Défis."""
        return self.active and self.phase in PAGE_TOUR_IN

    def _open_tip(self, tip_id, **extra):
        self.seen.add(tip_id)
        self.current_tip = {"id": tip_id, **extra}

    # --- Transitions pendant les menus avant le Niveau 1 ---

    def on_menu_jeu_clicked(self):
        if self.active and self.phase == "menu_jeu":
            self.phase = "mode_classique"

    def on_mode_classique_clicked(self):
        if self.active and self.phase == "mode_classique":
            self.phase = "inv_commencer"

    def on_game_started(self, controls=None):
        if self.active and self.phase == "inv_commencer":
            self.start_level1(controls)

    # --- Événements en jeu (Niveau 1) ---
    # Les bases (Pacman, HUD/Jetons/Cœurs, Fantôme, Pac-gomme) sont expliquées
    # une seule fois au début de la partie : on ne ré-interrompt plus pour les répéter.

    def on_dot_eaten(self):
        if not (self.active and self.phase == "game"):
            return
        self.dots_eaten += 1

    def on_pacgomme_eaten(self, kills=0):
        if not (self.active and self.phase == "game"):
            return
        self.pacgommes_eaten += 1

    def on_player_died(self, lives_left, is_game_over=False):
        if not (self.active and self.phase == "game"):
            return
        if is_game_over and "gameover" not in self.seen:
            self._open_tip("gameover")

    def on_portal_appeared(self):
        if not (self.active and self.phase == "game"):
            return
        self.portal_opened = True
        if "portal" not in self.seen:
            self._open_tip("portal")

    def on_level1_completed(self):
        if not (self.active and self.phase == "game"):
            return
        if "level1_win" not in self.seen:
            self._open_tip("level1_win")

    def on_returned_to_menu_after_level1(self):
        if self.active and self.phase == "game" and self.current_tip and self.current_tip["id"] == "level1_win":
            self.current_tip = None
            self.phase = MENU_TOUR_STEPS[0]

    # --- Clics & Clavier ---

    def handle_skip_click(self, mouse_pos):
        """Retourne True si l'utilisateur a cliqué sur Passer tuto."""
        if self.active and self.skip_rect is not None and self.skip_rect.collidepoint(mouse_pos):
            self.stop()
            return True
        return False

    def handle_game_click(self, mouse_pos, retour_button=None):
        """Gère un clic gauche en jeu pendant le tuto.

        Retourne :
          None             -> laisser le jeu traiter le clic normalement
          "consumed"       -> étape avancée / fermée
          "consumed_grace" -> étape fermée avec courte invincibilité
          "skipped"        -> tuto arrêté
          "to_menu_tour"   -> Niveau 1 réussi -> passer au tour du menu
        """
        if not (self.active and self.phase == "game"):
            return None

        if self.handle_skip_click(mouse_pos):
            return "skipped"

        if self.current_tip is None:
            return None

        tid = self.current_tip["id"]
        if tid == "level1_win":
            # Laisser cliquer sur RETOUR ou n'importe où pour aller au tour du menu
            self.current_tip = None
            self.phase = MENU_TOUR_STEPS[0]
            return "to_menu_tour"

        return self._advance_game_tip()

    def handle_game_key(self, key):
        """Gère une touche pendant qu'un pointage au doigt pause le Niveau 1."""
        if not self.is_game_paused():
            return None
        tid = self.current_tip["id"]
        if tid == "level1_win":
            if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.current_tip = None
                self.phase = MENU_TOUR_STEPS[0]
                return "to_menu_tour"
            return "consumed"
        if key in (
            pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE,
            pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
            pygame.K_z, pygame.K_q, pygame.K_s, pygame.K_d, pygame.K_w, pygame.K_a,
        ):
            return self._advance_game_tip()
        return "consumed"

    def _advance_game_tip(self):
        if not self.current_tip:
            return None
        tid = self.current_tip["id"]
        if tid == "intro_player":
            self._open_tip("intro_hud")
            return "consumed"
        if tid == "intro_hud":
            self._open_tip("intro_ghost")
            return "consumed"
        if tid == "intro_ghost":
            self._open_tip("intro_pacgomme")
            return "consumed"
        if tid == "intro_pacgomme":
            self.current_tip = None
            return "consumed"

        grant_grace = tid == "portal"
        self.current_tip = None
        return "consumed_grace" if grant_grace else "consumed"

    def handle_menu_tour_advance(self, mouse_pos=None, jeu_button=None):
        """Fait avancer le tour du menu au doigt (clic ou touche).

        Retourne :
          "skipped"         -> tuto passé
          "open_shop"       -> ouvrir le magasin
          "open_inventaire" -> ouvrir l'inventaire
          "open_poche"      -> ouvrir la poche
          "open_rewards"    -> ouvrir les récompenses
          "open_defis"      -> ouvrir les défis
          "open_play"       -> dernier écran cliqué sur JEU : ouvrir les modes de jeu
          "consumed"        -> passé au bouton suivant
        """
        if not self.is_menu_tour():
            return None
        if mouse_pos is not None and self.handle_skip_click(mouse_pos):
            return "skipped"

        if self.phase == "tour_magasin":
            self.phase = SHOP_HUB_ORDER[0]
            return "open_shop"

        if self.phase in PAGE_TOUR_OPEN:
            next_phase, action = PAGE_TOUR_OPEN[self.phase]
            self.phase = next_phase
            return action

        idx = MENU_TOUR_STEPS.index(self.phase)
        if self.phase == "tour_done":
            clicked_jeu = mouse_pos is not None and jeu_button is not None and jeu_button.collidepoint(mouse_pos)
            self.stop()
            return "open_play" if clicked_jeu else "consumed"

        self.phase = MENU_TOUR_STEPS[idx + 1]
        return "consumed"

    def consume_shop_navigation(self, mouse_pos=None):
        """Avance le tour du magasin.

        Retourne le rayon à ouvrir (gadget, pouvoir…), "shop", "menu" ou "skip".
        None si on n'est pas dans ce tour.
        """
        if not self.is_shop_tour():
            return None
        if mouse_pos is not None and self.handle_skip_click(mouse_pos):
            return "skip"
        if self.phase in SHOP_PAGE_OF:
            section = self.phase[len("shop_"):]
            self.phase = SHOP_PAGE_OF[self.phase]
            return section
        current_hub = SHOP_HUB_OF_PAGE[self.phase]
        idx = SHOP_HUB_ORDER.index(current_hub)
        if idx + 1 >= len(SHOP_HUB_ORDER):
            self.phase = "tour_inventaire"
            return "menu"
        self.phase = SHOP_HUB_ORDER[idx + 1]
        return "shop"

    def consume_page_tour(self, mouse_pos=None):
        """Avance le tour à l'intérieur d'Inventaire / Poche / Récompenses / Défis.

        Retourne :
          "skip"              -> tuto passé
          "menu"              -> revenir au menu (étape suivante)
          "claim_daily"       -> récupérer le coffre du jour puis revenir au menu
          None                -> pas dans ce tour
        """
        if not self.is_page_tour():
            return None
        if mouse_pos is not None and self.handle_skip_click(mouse_pos):
            return "skip"
        action = "claim_daily" if self.phase == "tour_recompenses_in" else "menu"
        self.phase = PAGE_TOUR_NEXT[self.phase]
        return action

    # --- Rendu sur chaque écran ---

    def draw_menu_overlay(
        self, screen, *, jeu_button, magasin_button, inventaire_button,
        poche_button, passe_button, rewards_button, more_button, defis_button,
    ):
        """Dessine le guide au doigt sur le MENU (avant le Niveau 1 ou pour le tour final)."""
        self.skip_rect = None
        if not self.active:
            return

        if self.phase == "menu_jeu":
            _draw_finger_spotlight(
                screen, jeu_button,
                ["Clique sur JEU pour lancer le Niveau 1"],
            )
            return

        if not self.is_menu_tour():
            return

        step_map = {
            "tour_magasin": (
                magasin_button,
                ["On entre dans le MAGASIN", "pour voir chacun de ses boutons"],
            ),
            "tour_inventaire": (
                inventaire_button,
                ["On entre dans l'INVENTAIRE", "Pouvoir, Gadget et les 3 cases OBJET"],
            ),
            "tour_poche": (
                poche_button,
                ["On entre dans la POCHE", "Jetons, Couronnes et Gemmes y sont rangés"],
            ),
            "tour_recompenses": (
                rewards_button,
                ["On entre dans RÉCOMPENSES", "pour récupérer ton coffre du jour"],
            ),
            "tour_defis": (
                defis_button,
                ["On entre dans DÉFIS", "3 missions : récupère leurs cadeaux ici"],
            ),
            "tour_passe": (
                passe_button,
                ["PASSE : gagne de l'XP en jouant", "pour débloquer plein de récompenses"],
            ),
            "tour_more": (
                more_button,
                [f"Ici : Trophées ({TOTAL_TROPHY_COUNT} dont des secrets), Skins,", "Perso, Musique et Paramètres"],
            ),
            "tour_done": (
                jeu_button,
                ["Tutoriel terminé ! Tu connais tout de Pacman", "Clique sur JEU pour repartir à l'aventure !"],
            ),
        }
        target, lines = step_map[self.phase]
        idx = MENU_TOUR_STEPS.index(self.phase) + 1
        enter_steps = ("tour_magasin", "tour_inventaire", "tour_poche", "tour_recompenses", "tour_defis")
        subhint = (
            "Clique sur JEU (ou Espace) pour finir"
            if self.phase == "tour_done"
            else (
                "Clic ou Espace pour entrer"
                if self.phase in enter_steps
                else f"Clic ou Espace pour la suite ({idx}/{len(MENU_TOUR_STEPS)})"
            )
        )
        _draw_finger_spotlight(screen, target, lines, subhint=subhint)

    def draw_shop_hub_overlay(self, screen, buttons):
        """Doigt sur le rayon du magasin à ouvrir."""
        self.skip_rect = None
        if not self.is_shop_hub():
            return
        copy = {
            "shop_gadget": (
                "gadget",
                ["GADGET : à activer en jeu avec le clic gauche", "Explosion, tir, portail, piège…"],
            ),
            "shop_pouvoir": (
                "pouvoir",
                ["POUVOIR : des bonus permanents", "Longue vue, glace, bonne vue…"],
            ),
            "shop_objet": (
                "objet",
                ["OBJET : à équiper dans l'inventaire", "Armures, flamme, givre, coffres…"],
            ),
            "shop_capacite": (
                "capacite",
                ["CAPACITÉ : des améliorations à monter", "Bon marché, invincibilité, et les autres"],
            ),
            "shop_vente": (
                "vente",
                ["VENTE : revends ce que tu n'utilises plus", "contre des Pacoins et des couronnes"],
            ),
            "shop_boutique": (
                "boutique",
                ["BOUTIQUE : échange tes monnaies", "Pacoins, couronnes et gemmes"],
            ),
        }
        key, lines = copy[self.phase]
        idx = SHOP_HUB_ORDER.index(self.phase) + 1
        _draw_finger_spotlight(
            screen, buttons.get(key), lines,
            subhint=f"Clic ou Espace pour entrer ({idx}/{len(SHOP_HUB_ORDER)})",
        )

    def draw_shop_page_overlay(self, screen, retour_button):
        """Doigt dans le rayon ouvert, puis on revient au magasin."""
        self.skip_rect = None
        if not self.is_shop_page():
            return
        copy = {
            "shop_gadget_in": ["Voici les gadgets", "Chaque bouton s'achète, puis s'active en partie"],
            "shop_pouvoir_in": ["Voici les pouvoirs", "Une fois achetés, ils restent sur ton compte"],
            "shop_objet_in": ["Voici les objets", "Équipe-les dans l'inventaire avant de jouer"],
            "shop_capacite_in": ["Voici les capacités", "Tu peux en acheter plusieurs niveaux"],
            "shop_vente_in": ["Voici la vente", "Clique un objet possédé pour le revendre"],
            "shop_boutique_in": ["Voici les échanges", "Convertis une monnaie en une autre"],
        }
        target = retour_button if retour_button is not None else pygame.Rect(10, 10, 110, 40)
        idx = SHOP_HUB_ORDER.index(SHOP_HUB_OF_PAGE[self.phase]) + 1
        _draw_finger_spotlight(
            screen, target, copy[self.phase],
            subhint=f"Clic ou Espace pour le bouton suivant ({idx}/{len(SHOP_HUB_ORDER)})",
        )

    def draw_play_mode_overlay(self, screen, play_mode_ui):
        """Dessine le doigt sur JOUER dans l'écran de choix de mode."""
        self.skip_rect = None
        if not (self.active and self.phase == "mode_classique"):
            return
        btn = (play_mode_ui or {}).get("classique")
        if btn is not None:
            _draw_finger_spotlight(
                screen, btn,
                ["Choisis JOUER pour le mode Classique (Niveau 1)"],
            )

    def draw_inventaire_overlay(self, screen, start_button):
        """Dessine le doigt sur COMMENCER dans l'inventaire pré-partie."""
        self.skip_rect = None
        if not (self.active and self.phase == "inv_commencer"):
            return
        if start_button is not None:
            _draw_finger_spotlight(
                screen, start_button,
                ["Voici ton inventaire • Clique sur COMMENCER pour le Niveau 1"],
            )

    def draw_page_tour_overlay(self, screen, *, inventaire_slots=None, claim_button=None, defis_claim_rects=None):
        """Doigt à l'intérieur d'Inventaire / Poche / Récompenses / Défis pendant le tour."""
        self.skip_rect = None
        if not self.is_page_tour():
            return

        if self.phase == "tour_inventaire_in":
            slots = inventaire_slots or {}
            objet_rects = [slots.get(f"objet{i}") for i in range(3) if slots.get(f"objet{i}") is not None]
            if objet_rects:
                left = min(r.left for r in objet_rects)
                top = min(r.top for r in objet_rects)
                right = max(r.right for r in objet_rects)
                bottom = max(r.bottom for r in objet_rects)
                target = pygame.Rect(left, top, right - left, bottom - top)
            else:
                # Même géométrie que draw_inventaire (3 cases OBJET)
                target = pygame.Rect(100, 80, 50, 150)
            _draw_finger_spotlight(
                screen, target,
                [
                    "Les 3 cases OBJET : glisse ici armures, flamme, coffres…",
                    "À gauche : POUVOIR et GADGET • la grille stocke le reste",
                ],
                subhint="Clic ou Espace pour la suite",
            )
            return

        if self.phase == "tour_poche_in":
            # Les 3 monnaies affichées au centre de l'écran POCHE
            target = pygame.Rect(WINDOW_WIDTH // 2 - 180, 170, 360, 200)
            _draw_finger_spotlight(
                screen, target,
                [
                    "Voici ta POCHE : Jetons, Couronnes et Gemmes",
                    "Tout ce que tu récupères (défis, coffres…) arrive ici",
                ],
                subhint="Clic ou Espace pour la suite",
            )
            return

        if self.phase == "tour_recompenses_in":
            target = claim_button if claim_button is not None else pygame.Rect(
                WINDOW_WIDTH // 2 - 150, 58, 300, 148
            )
            _draw_finger_spotlight(
                screen, target,
                [
                    "Coffre du jour : clique OUVRIR pour le récupérer",
                    "La récompense part dans ta POCHE • en bas : série J1, J2…",
                ],
                subhint="Clic ou Espace pour récupérer et continuer",
            )
            return

        if self.phase == "tour_defis_in":
            rects = [r for r in (defis_claim_rects or []) if r is not None]
            if rects:
                left = min(r.left for r in rects)
                top = min(r.top for r in rects)
                right = max(r.right for r in rects)
                bottom = max(r.bottom for r in rects)
                target = pygame.Rect(left, top, right - left, bottom - top)
            else:
                target = pygame.Rect(36, 78, WINDOW_WIDTH - 72, 320)
            _draw_finger_spotlight(
                screen, target,
                [
                    "3 défis par jour : quand c'est terminé, clique RÉCUPÉRER",
                    "Les gains vont dans ta POCHE • bonus spécial si tu finis les 3",
                ],
                subhint="Clic ou Espace pour la suite",
            )

    def draw_game_overlay(self, screen, *, maze, pacman, ghosts, lives, retour_button):
        """Dessine le doigt sur l'élément du Niveau 1."""
        self.skip_rect = None
        if not (self.active and self.phase == "game"):
            return

        if self.current_tip is None:
            return

        tid = self.current_tip["id"]
        keys_label = _format_controls_label(self.controls)

        if tid == "intro_player":
            target = _cell_rect(pacman.x, pacman.y) if pacman is not None else pygame.Rect(WINDOW_WIDTH // 2 - 20, WINDOW_HEIGHT // 2 - 20, 40, 40)
            _draw_finger_spotlight(
                screen, target,
                [f"C'est toi ! Déplace-toi avec {keys_label} pour manger les pastilles", "Les bords de la carte te téléportent de l'autre côté"],
                pad=12, subhint="Clic ou Espace pour continuer (1/4)",
            )
            return

        if tid == "intro_hud":
            target = pygame.Rect(6, 6, 175, 148)
            _draw_finger_spotlight(
                screen, target,
                ["Pastilles = Jetons (Facile 100 / Normal 200 / Difficile 500 = +1 cœur)", "Cœurs rouges = tes vies (6 en Facile • Hardcore : jamais de +vie)"],
                pad=6, subhint="Clic ou Espace pour continuer (2/4)",
            )
            return

        if tid == "intro_ghost":
            g = ghosts[0] if ghosts else None
            target = _cell_rect(g.x, g.y) if g is not None else pygame.Rect(WINDOW_WIDTH // 2 - 20, WINDOW_HEIGHT // 2 - 20, 40, 40)
            _draw_finger_spotlight(
                screen, target,
                ["Attention au fantôme bleu : s'il te touche, tu perds 1 cœur", "Tu clignotes 3 s invincible au retour"],
                pad=12, subhint="Clic ou Espace pour continuer (3/4)",
            )
            return

        if tid == "intro_pacgomme":
            px, py = (pacman.x, pacman.y) if pacman is not None else (10, 15)
            cell = _find_nearest_cell(maze, 3, px, py)
            target = _cell_rect(cell[0], cell[1]) if cell else pygame.Rect(30, 30, 30, 30)
            _draw_finger_spotlight(
                screen, target,
                ["Pac-gomme = +5 Jetons et onde qui élimine les fantômes proches", "+1 Couronne par fantôme éliminé (Orbe+ agrandit le rayon)"],
                pad=14, subhint="Clic ou Espace pour jouer ! (4/4)",
            )
            return

        if tid == "gameover":
            target = pygame.Rect(WINDOW_WIDTH // 2 - 140, WINDOW_HEIGHT // 2 - 26, 280, 52)
            _draw_finger_spotlight(
                screen, target,
                ["Game Over ! Tes Jetons en Poche sont gardés", "Fais Clic droit pour recommencer le Niveau 1"],
                pad=8, subhint="Clic ou Espace pour continuer",
            )
            return

        if tid == "portal":
            px, py = (pacman.x, pacman.y) if pacman is not None else (10, 15)
            cell = _find_nearest_cell(maze, EXIT_PORTAL_CELL, px, py)
            target = _cell_rect(cell[0], cell[1]) if cell else pygame.Rect(WINDOW_WIDTH // 2 - 20, WINDOW_HEIGHT // 2 - 20, 40, 40)
            _draw_finger_spotlight(
                screen, target,
                ["Pastilles et pacgommes mangées ! Le portail de sortie est ouvert", "Passe dedans pour terminer le Niveau 1 !"],
                pad=14, subhint="Clic ou Espace pour continuer",
            )
            return

        if tid == "level1_win":
            target = retour_button if retour_button is not None else pygame.Rect(WINDOW_WIDTH - 122, 10, 112, 44)
            _draw_finger_spotlight(
                screen, target,
                ["Bravo, Niveau 1 réussi !", "Clique sur RETOUR pour découvrir tout le menu !"],
                pad=8, subhint="Clic ou Espace pour voir le menu",
            )
