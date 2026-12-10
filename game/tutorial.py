"""Tutoriel interactif en partie (Niveau 1 + découverte complète d'OrbeRush)."""

import math
import pygame

from game_settings import key_display_name

from game.assets import draw_heart, get_game_font
from game.constants import (
    BLACK,
    BLUE,
    GHOST_ORANGE,
    GHOST_PINK,
    MUNCHER_TEAL,
    RED,
    TOTAL_TROPHY_COUNT,
    WHITE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    YELLOW,
    draw_hunter_body,
    draw_muncher_body,
)


def _format_controls_label(controls):
    """Formate les touches de déplacement actuelles en un texte court et lisible."""
    if not isinstance(controls, dict):
        return "les flèches (ou ZQSD)"
    names = []
    for action in ("up", "left", "down", "right"):
        code = controls.get(action)
        if code is not None:
            names.append(key_display_name(code))
    if not names:
        return "les flèches (ou ZQSD)"
    arrow_set = {
        "Haut", "Bas", "Gauche", "Droite",
        "Flèche haut", "Flèche bas", "Flèche gauche", "Flèche droite",
        "↑", "↓", "←", "→",
    }
    if set(names) <= arrow_set:
        return "les flèches directionnelles"
    return " / ".join(names)


def _wrap_text(font, text, max_width):
    """Découpe un texte en lignes qui tiennent dans max_width pixels."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for word in words[1:]:
        test = f"{cur} {word}"
        if font.size(test)[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def _draw_card_icon(screen, icon_kind, cx, cy, t):
    """Dessine une icône animée adaptée à chaque carte du tutoriel."""
    if icon_kind == "intro":
        mouth = int(t * 5) % 2 == 0
        draw_muncher_body(screen, cx - 26, cy, 17, MUNCHER_TEAL, (1, 0), mouth, (14, 18, 36))
        for i, dx in enumerate((0, 12, 26)):
            r = 3 if i < 2 else 6
            col = YELLOW if i < 2 else (255, 235, 110)
            pygame.draw.circle(screen, col, (cx + dx, cy), r)
    elif icon_kind == "pellets_hud":
        pygame.draw.circle(screen, (255, 205, 45), (cx - 22, cy), 14)
        pygame.draw.circle(screen, (255, 245, 175), (cx - 22, cy), 14, 2)
        c_txt = get_game_font(22).render("O", True, (90, 52, 0))
        screen.blit(c_txt, c_txt.get_rect(center=(cx - 22, cy + 1)))
        draw_heart(screen, cx + 10, cy - 11, 22, (235, 50, 75))
    elif icon_kind == "pacgomme":
        pulse = int(4 * math.sin(t * 6.0))
        pygame.draw.circle(screen, (90, 225, 255), (cx, cy), 24 + pulse, 2)
        pygame.draw.circle(screen, (255, 230, 80), (cx, cy), 15)
        pygame.draw.circle(screen, WHITE, (cx - 4, cy - 4), 4)
        bolt = [(cx + 10, cy - 18), (cx + 2, cy - 2), (cx + 11, cy - 2), (cx + 2, cy + 18)]
        pygame.draw.lines(screen, (140, 245, 255), False, bolt, 3)
    elif icon_kind == "death":
        draw_hunter_body(screen, cx - 18, cy + 2, 16, BLUE, walk_phase=t * 7.0)
        draw_heart(screen, cx + 10, cy - 10, 20, (235, 55, 75))
        pygame.draw.line(screen, (255, 225, 90), (cx + 16, cy - 10), (cx + 24, cy + 10), 2)
    elif icon_kind == "gameover":
        draw_heart(screen, cx - 18, cy - 11, 22, (110, 45, 58))
        pygame.draw.arc(screen, (110, 220, 255), (cx + 4, cy - 14, 28, 28), 0.5, 5.4, 3)
        pygame.draw.polygon(screen, (110, 220, 255), [(cx + 27, cy - 14), (cx + 34, cy - 5), (cx + 22, cy - 4)])
    elif icon_kind == "portal":
        for i, col in enumerate(((120, 60, 230), (60, 195, 255), (210, 250, 255))):
            r = max(4, 22 - i * 6 + int(2 * math.sin(t * 6.0 + i)))
            pygame.draw.circle(screen, col, (cx, cy), r, 3 if i < 2 else 0)
    elif icon_kind == "guide_equip":
        # OrbeCoin, Couronne, Gemme
        pygame.draw.circle(screen, (255, 205, 45), (cx - 26, cy), 11)
        pygame.draw.circle(screen, WHITE, (cx - 26, cy), 11, 1)
        pts_crown = [
            (cx - 10, cy + 10), (cx - 12, cy - 6), (cx - 4, cy + 1),
            (cx, cy - 11), (cx + 4, cy + 1), (cx + 12, cy - 6), (cx + 10, cy + 10),
        ]
        pygame.draw.polygon(screen, (255, 210, 50), pts_crown)
        pygame.draw.polygon(screen, WHITE, pts_crown, 1)
        gem = [(cx + 26, cy - 12), (cx + 36, cy), (cx + 26, cy + 12), (cx + 16, cy)]
        pygame.draw.polygon(screen, (40, 230, 250), gem)
        pygame.draw.polygon(screen, WHITE, gem, 1)
    else:
        # Trophée doré + étoiles
        cup = pygame.Rect(cx - 12, cy - 14, 24, 18)
        pygame.draw.rect(screen, (255, 205, 45), cup, border_radius=5)
        pygame.draw.rect(screen, WHITE, cup, 2, border_radius=5)
        pygame.draw.rect(screen, (220, 160, 25), (cx - 3, cy + 4, 6, 8))
        pygame.draw.rect(screen, (255, 215, 70), (cx - 10, cy + 11, 20, 5), border_radius=2)
        pygame.draw.circle(screen, (255, 240, 130), (cx - 22, cy - 8), 3)
        pygame.draw.circle(screen, (110, 235, 255), (cx + 22, cy - 6), 3)


class GameplayTutorial:
    """Gère toutes les étapes explicatives du tutoriel pendant le Niveau 1."""

    def __init__(self):
        self.active = False
        self.current_card = None
        self.seen = set()
        self.dots_eaten = 0
        self.pacgommes_eaten = 0
        self.portal_opened = False
        self.controls = None
        self.ui_rects = {}

    def start(self, controls=None):
        """Démarre la session tutoriel au début du Niveau 1."""
        self.active = True
        self.seen = set()
        self.dots_eaten = 0
        self.pacgommes_eaten = 0
        self.portal_opened = False
        self.controls = controls
        self.ui_rects = {}
        self._open_card("intro")

    def stop(self):
        """Termine proprement le tutoriel."""
        self.active = False
        self.current_card = None
        self.ui_rects = {}

    def is_paused(self):
        """Vrai quand une carte explicative est ouverte (la partie attend le joueur)."""
        return self.active and self.current_card is not None

    def _open_card(self, card_id, **extra):
        self.seen.add(card_id)
        self.current_card = {"id": card_id, **extra}

    def on_dot_eaten(self):
        """Appelé quand le joueur mange une pastille jaune pendant le tuto."""
        if not self.active:
            return
        self.dots_eaten += 1
        if self.dots_eaten >= 6 and "pellets_hud" not in self.seen and self.current_card is None:
            self._open_card("pellets_hud")

    def on_pacgomme_eaten(self, kills=0):
        """Appelé quand le joueur récupère une pac-gomme (orbe) pendant le tuto."""
        if not self.active:
            return
        self.pacgommes_eaten += 1
        if "pacgomme" not in self.seen:
            self._open_card("pacgomme", kills=kills)

    def on_player_died(self, lives_left, is_game_over=False):
        """Appelé quand le joueur perd une vie ou atteint le Game Over pendant le tuto."""
        if not self.active:
            return
        if is_game_over:
            if "gameover" not in self.seen:
                self._open_card("gameover")
        else:
            if "death" not in self.seen:
                self._open_card("death", lives_left=max(0, int(lives_left)))

    def on_portal_appeared(self):
        """Appelé dès que toutes les pastilles sont mangées et que le portail apparaît."""
        if not self.active:
            return
        self.portal_opened = True
        if "portal" not in self.seen:
            self._open_card("portal")

    def on_level1_completed(self):
        """Appelé quand le joueur termine le Niveau 1 pendant le tuto."""
        if not self.active:
            return
        if "guide_equip" not in self.seen:
            self._open_card("guide_equip")

    def _card_content(self):
        """Retourne les métadonnées visuelles et textes de la carte active."""
        if not self.current_card:
            return None
        cid = self.current_card["id"]
        keys_label = _format_controls_label(self.controls)

        if cid == "intro":
            return {
                "badge": "TUTORIEL • NIVEAU 1",
                "accent": (255, 210, 60),
                "icon": "intro",
                "title": "Bienvenue dans le Niveau 1 !",
                "bullets": [
                    ("Déplacement :", f"utilise {keys_label} pour te déplacer. Les bords de la carte te téléportent de l'autre côté !"),
                    ("Objectif :", "mange toutes les pastilles jaunes du labyrinthe pour ouvrir le portail de sortie."),
                    ("Attention :", "évite le fantôme bleu ! S'il te touche, tu perds un cœur."),
                ],
                "primary": ("C'EST PARTI !", (35, 175, 95)),
                "secondary": None,
                "grant_grace": False,
            }

        if cid == "pellets_hud":
            return {
                "badge": "ASTUCE • JETONS & VIES",
                "accent": (255, 175, 200),
                "icon": "pellets_hud",
                "title": "Pastilles, Jetons & Cœurs",
                "bullets": [
                    ("Jetons (OrbeCoins) :", "chaque pastille te rapporte +1 Jeton (visible en haut à gauche)."),
                    ("Poche & cœur bonus :", "à 100 Jetons en Facile, ils sont mis en sécurité dans ta Poche et tu gagnes +1 cœur !"),
                    ("Vies :", "en Facile tu as 5 cœurs. Essaie maintenant de ramasser un gros cercle jaune (pac-gomme) !"),
                ],
                "primary": ("COMPRIS !", (45, 155, 235)),
                "secondary": None,
                "grant_grace": True,
            }

        if cid == "pacgomme":
            kills = int(self.current_card.get("kills") or 0)
            kill_bonus = (
                f"Bravo, tu viens d'éliminer {kills} fantôme(s) (+{kills} Couronne) !"
                if kills > 0
                else "Attire un fantôme proche avant de la prendre pour l'éliminer (+1 Couronne) !"
            )
            return {
                "badge": "ASTUCE • PAC-GOMME (ORBE)",
                "accent": (80, 230, 255),
                "icon": "pacgomme",
                "title": "Super pouvoir : la Pac-gomme !",
                "bullets": [
                    ("Gros bonus :", "chaque pac-gomme te donne +5 Jetons et +50 points immédiatement."),
                    ("Onde électrique :", "elle déclenche une explosion autour de toi qui élimine les fantômes dans la zone !"),
                    ("Couronnes :", kill_bonus),
                    ("Évolution :", "dans le Magasin, la capacité Orbe+ agrandit la zone de l'explosion."),
                ],
                "primary": ("GÉNIAL !", (35, 175, 195)),
                "secondary": None,
                "grant_grace": True,
            }

        if cid == "death":
            lives_left = int(self.current_card.get("lives_left") or 0)
            return {
                "badge": "ASTUCE • PERTE DE VIE",
                "accent": (255, 95, 105),
                "icon": "death",
                "title": "Touché par un fantôme !",
                "bullets": [
                    ("Cœurs :", f"un fantôme t'a attrapé et tu perds 1 cœur (il te reste {lives_left} vie{'s' if lives_left != 1 else ''})."),
                    ("Invincibilité :", "quand tu réapparais, tu clignotes et tu es invincible 3 secondes : profites-en pour t'échapper !"),
                    ("Relance rapide :", "fais Clic droit pour reprendre tout de suite sans attendre la pause."),
                    ("Stratégie :", "utilise les pac-gommes pour éliminer les fantômes ou passe par les tunnels sur les bords !"),
                ],
                "primary": ("CONTINUER", (220, 75, 85)),
                "secondary": None,
                "grant_grace": False,
            }

        if cid == "gameover":
            return {
                "badge": "ASTUCE • GAME OVER",
                "accent": (255, 120, 80),
                "icon": "gameover",
                "title": "Plus de vies... on retente !",
                "bullets": [
                    ("Rien n'est perdu :", "tous les Jetons et Couronnes déjà rangés dans ta Poche sont gardés."),
                    ("Rejouer :", "fais Clic droit pour relancer immédiatement le Niveau 1 avec tous tes cœurs."),
                    ("Menu :", "tu peux aussi cliquer sur RETOUR en haut à droite pour aller au menu principal."),
                ],
                "primary": ("OK, J'Y RETOURNE !", (230, 120, 45)),
                "secondary": None,
                "grant_grace": False,
            }

        if cid == "portal":
            return {
                "badge": "ASTUCE • SORTIE OUVERTE",
                "accent": (165, 120, 255),
                "icon": "portal",
                "title": "Le portail de sortie est apparu !",
                "bullets": [
                    ("Bien joué !", "Tu as mangé toutes les pastilles du Niveau 1."),
                    ("Portail lumineux :", "un portail de sortie vient d'apparaître dans le labyrinthe."),
                    ("Fin de niveau :", "va dessus pour valider le Niveau 1 et découvrir tout le reste du jeu !"),
                ],
                "primary": ("FONCER AU PORTAIL !", (130, 80, 235)),
                "secondary": None,
                "grant_grace": True,
            }

        if cid == "guide_equip":
            return {
                "badge": "NIVEAU 1 RÉUSSI ! • GUIDE 1/2",
                "accent": (255, 210, 60),
                "icon": "guide_equip",
                "title": "Monnaies, Magasin & Inventaire",
                "bullets": [
                    ("3 Monnaies (Poche) :", "Jetons (pastilles), Couronnes (fantômes & niveaux) et Gemmes (défis & récompenses)."),
                    ("Magasin & Boutique :", "achète des Pouvoirs (passifs), Gadgets (Clic gauche en jeu !), Objets et Capacités."),
                    ("Inventaire :", "avant de lancer une partie, équipe tes objets dans tes emplacements pour devenir plus fort !"),
                ],
                "primary": ("SUIVANT >", (45, 155, 235)),
                "secondary": None,
                "grant_grace": False,
            }

        # guide_world (page 2/2 finale)
        return {
            "badge": "TUTORIEL TERMINÉ • GUIDE 2/2",
            "accent": (85, 235, 150),
            "icon": "guide_world",
            "title": "Tout ce qui t'attend dans OrbeRush",
            "bullets": [
                ("Modes de jeu (JEU) :", "Classique (Facile à Hardcore), Fantôme, Classé, Créatif (crée tes maps !) et Concours."),
                ("Défis & Récompenses :", "récupère ton coffre chaque jour et finis les 3 Défis du jour pour de gros bonus !"),
                ("Passe, Skins & Trophées :", f"progresse dans le Passe de combat, équipe des skins et débloque les {TOTAL_TROPHY_COUNT} Trophées !"),
            ],
            "primary": ("CONTINUER (NIV. 2)", (35, 175, 95)),
            "secondary": ("MENU PRINCIPAL", (70, 115, 215)),
            "grant_grace": False,
        }

    def handle_click(self, mouse_pos):
        """Gère un clic gauche pendant le tuto.

        Retourne un code d'action :
          None             -> clic non consommé par le tuto
          "consumed"       -> carte fermée / avancée
          "consumed_grace" -> carte fermée avec courte invincibilité
          "to_menu"        -> fin du tuto + retour au menu principal
          "skipped"        -> tuto passé
        """
        if not self.active:
            return None

        if self.current_card is not None:
            skip_rect = self.ui_rects.get("skip")
            primary_rect = self.ui_rects.get("primary")
            secondary_rect = self.ui_rects.get("secondary")
            if skip_rect and skip_rect.collidepoint(mouse_pos):
                self.stop()
                return "skipped"
            if secondary_rect and secondary_rect.collidepoint(mouse_pos):
                self.stop()
                return "to_menu"
            if primary_rect and primary_rect.collidepoint(mouse_pos):
                return self._advance_current_card()
            # Bloquer les clics derrière la carte modale
            return "consumed"

        hud_skip = self.ui_rects.get("hud_skip")
        if hud_skip and hud_skip.collidepoint(mouse_pos):
            self.stop()
            return "skipped"
        return None

    def handle_key(self, key):
        """Gère une touche clavier quand une carte est ouverte."""
        if not self.is_paused():
            return None
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._advance_current_card()
        if key == pygame.K_ESCAPE:
            return self._advance_current_card()
        return "consumed"

    def _advance_current_card(self):
        if not self.current_card:
            return None
        cid = self.current_card["id"]
        data = self._card_content() or {}
        grant_grace = bool(data.get("grant_grace"))

        if cid == "guide_equip":
            self._open_card("guide_world")
            return "consumed"
        if cid == "guide_world":
            self.stop()
            return "consumed"

        self.current_card = None
        return "consumed_grace" if grant_grace else "consumed"

    def _objective_text(self):
        if self.portal_opened:
            return "Tuto : Fonce dans le portail lumineux pour finir le Niveau 1 !"
        if self.pacgommes_eaten == 0:
            return "Tuto : Mange les pastilles jaunes • Teste une grosse pac-gomme !"
        return "Tuto : Mange toutes les pastilles pour ouvrir le portail de sortie !"

    def draw(self, screen):
        """Dessine soit le bandeau d'objectif discret, soit la carte modale explicative."""
        self.ui_rects = {}
        if not self.active:
            return

        t = pygame.time.get_ticks() / 1000.0
        mouse_pos = pygame.mouse.get_pos()

        if self.current_card is None:
            # Petit bouton "Passer tuto" discret sous le bouton RETOUR en haut à droite
            skip_font = get_game_font(22)
            skip_surf = skip_font.render("Passer tuto", True, (220, 225, 240))
            skip_w = skip_surf.get_width() + 18
            skip_rect = pygame.Rect(WINDOW_WIDTH - skip_w - 10, 58, skip_w, 28)
            hovered = skip_rect.collidepoint(mouse_pos)
            pill = pygame.Surface(skip_rect.size, pygame.SRCALPHA)
            pill.fill((26, 32, 56, 225 if hovered else 185))
            screen.blit(pill, skip_rect.topleft)
            pygame.draw.rect(screen, (140, 175, 235) if hovered else (90, 110, 155), skip_rect, 2, border_radius=8)
            screen.blit(skip_surf, skip_surf.get_rect(center=skip_rect.center))
            self.ui_rects["hud_skip"] = skip_rect

            # Bandeau d'objectif discret en bas de l'écran
            msg = self._objective_text()
            bar_font = get_game_font(23)
            msg_surf = bar_font.render(msg, True, WHITE)
            bar_w = min(WINDOW_WIDTH - 24, msg_surf.get_width() + 30)
            bar_rect = pygame.Rect((WINDOW_WIDTH - bar_w) // 2, WINDOW_HEIGHT - 36, bar_w, 30)
            bar_bg = pygame.Surface(bar_rect.size, pygame.SRCALPHA)
            bar_bg.fill((12, 18, 38, 215))
            screen.blit(bar_bg, bar_rect.topleft)
            pygame.draw.rect(screen, (255, 215, 75), bar_rect, 2, border_radius=10)
            screen.blit(msg_surf, msg_surf.get_rect(center=bar_rect.center))
            return

        # --- Carte modale explicative ---
        data = self._card_content()
        if not data:
            return
        accent = data["accent"]

        # Voile sombre semi-transparent sur le jeu en pause
        shade = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        shade.fill((6, 10, 22, 188))
        screen.blit(shade, (0, 0))

        card_w = 556
        card_h = 446
        card_x = (WINDOW_WIDTH - card_w) // 2
        card_y = (WINDOW_HEIGHT - card_h) // 2
        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)

        # Ombre + fond de la carte
        shadow_surf = pygame.Surface((card_w + 16, card_h + 16), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (0, 0, 0, 125), shadow_surf.get_rect(), border_radius=22)
        screen.blit(shadow_surf, (card_x - 8, card_y - 4))

        pygame.draw.rect(screen, (15, 20, 40), card_rect, border_radius=18)
        # Bandeau d'en-tête subtil
        header_rect = pygame.Rect(card_x + 3, card_y + 3, card_w - 6, 98)
        pygame.draw.rect(screen, (24, 32, 62), header_rect, border_top_left_radius=15, border_top_right_radius=15)
        pygame.draw.line(screen, accent, (card_x + 16, header_rect.bottom), (card_rect.right - 16, header_rect.bottom), 2)
        pygame.draw.rect(screen, accent, card_rect, 3, border_radius=18)

        # Badge d'étape en haut à gauche
        badge_font = get_game_font(20)
        badge_txt = badge_font.render(data["badge"], True, BLACK)
        badge_rect = pygame.Rect(card_x + 18, card_y + 14, badge_txt.get_width() + 18, 24)
        pygame.draw.rect(screen, accent, badge_rect, border_radius=8)
        screen.blit(badge_txt, badge_txt.get_rect(center=badge_rect.center))

        # Bouton "Passer le tuto" en haut à droite de la carte
        skip_font = get_game_font(20)
        skip_txt = skip_font.render("Passer le tuto", True, (185, 195, 220))
        skip_rect = pygame.Rect(card_rect.right - skip_txt.get_width() - 30, card_y + 13, skip_txt.get_width() + 16, 26)
        if skip_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, (45, 55, 88), skip_rect, border_radius=7)
        pygame.draw.rect(screen, (90, 105, 145), skip_rect, 1, border_radius=7)
        screen.blit(skip_txt, skip_txt.get_rect(center=skip_rect.center))
        self.ui_rects["skip"] = skip_rect

        # Icône animée + Titre
        _draw_card_icon(screen, data["icon"], card_x + 56, card_y + 68, t)
        title_font = get_game_font(34)
        title_surf = title_font.render(data["title"], True, WHITE)
        if title_surf.get_width() > card_w - 130:
            title_font = get_game_font(28)
            title_surf = title_font.render(data["title"], True, WHITE)
        screen.blit(title_surf, (card_x + 106, card_y + 52))

        # Corps : puces claires avec retour à la ligne automatique
        body_y = header_rect.bottom + 16
        bullet_font = get_game_font(23)
        lead_font = get_game_font(24)
        text_left = card_x + 36
        max_text_w = card_w - 58

        for lead, body in data["bullets"]:
            # Puce ronde colorée
            pygame.draw.circle(screen, accent, (card_x + 22, body_y + 10), 4)
            lead_surf = lead_font.render(lead, True, accent)
            lead_w = lead_surf.get_width()
            # Mettre le mot-clé coloré + début du texte sur la première ligne si ça tient
            first_line_max = max_text_w - lead_w - 8
            words = body.split()
            first_part = []
            rest_words = words
            if first_line_max > 110:
                acc = ""
                idx = 0
                while idx < len(words):
                    cand = f"{acc} {words[idx]}".strip()
                    if bullet_font.size(cand)[0] <= first_line_max:
                        acc = cand
                        idx += 1
                    else:
                        break
                if acc:
                    first_part = [acc]
                    rest_words = words[idx:]

            screen.blit(lead_surf, (text_left, body_y))
            if first_part:
                p_surf = bullet_font.render(first_part[0], True, (232, 236, 248))
                screen.blit(p_surf, (text_left + lead_w + 8, body_y + 1))
                body_y += 23
            else:
                body_y += 23

            if rest_words:
                for line in _wrap_text(bullet_font, " ".join(rest_words), max_text_w):
                    l_surf = bullet_font.render(line, True, (232, 236, 248))
                    screen.blit(l_surf, (text_left, body_y))
                    body_y += 22
            body_y += 9

        # Boutons en bas de la carte
        btn_y = card_rect.bottom - 74
        btn_h = 44
        prim_label, prim_col = data["primary"]
        sec = data.get("secondary")

        if sec is not None:
            sec_label, sec_col = sec
            btn_w = 236
            gap = 20
            total_w = btn_w * 2 + gap
            bx = card_rect.centerx - total_w // 2
            sec_rect = pygame.Rect(bx, btn_y, btn_w, btn_h)
            prim_rect = pygame.Rect(bx + btn_w + gap, btn_y, btn_w, btn_h)
            for rect, lbl, col, key in (
                (sec_rect, sec_label, sec_col, "secondary"),
                (prim_rect, prim_label, prim_col, "primary"),
            ):
                hov = rect.collidepoint(mouse_pos)
                fill = tuple(min(255, c + 24) for c in col) if hov else col
                pygame.draw.rect(screen, fill, rect, border_radius=12)
                pygame.draw.rect(screen, WHITE, rect, 2, border_radius=12)
                t_surf = get_game_font(25).render(lbl, True, WHITE)
                screen.blit(t_surf, t_surf.get_rect(center=rect.center))
                self.ui_rects[key] = rect
        else:
            btn_w = 290
            prim_rect = pygame.Rect(card_rect.centerx - btn_w // 2, btn_y, btn_w, btn_h)
            hov = prim_rect.collidepoint(mouse_pos)
            fill = tuple(min(255, c + 24) for c in prim_col) if hov else prim_col
            pygame.draw.rect(screen, fill, prim_rect, border_radius=12)
            pygame.draw.rect(screen, WHITE, prim_rect, 2, border_radius=12)
            t_surf = get_game_font(26).render(prim_label, True, WHITE)
            screen.blit(t_surf, t_surf.get_rect(center=prim_rect.center))
            self.ui_rects["primary"] = prim_rect

        # Rappel discret de raccourci clavier sous le bouton
        hint_font = get_game_font(18)
        hint = hint_font.render("Clic, Espace ou Entrée pour continuer", True, (150, 165, 198))
        screen.blit(hint, hint.get_rect(center=(card_rect.centerx, card_rect.bottom - 16)))
