# Eaterman — Jeu de labyrinthe en Python

Un jeu de labyrinthe créé avec Python et Pygame.

## Installation

1. Installer les dépendances :
```bash
pip install -r requirements.txt
```

## Lancement

Pour lancer le jeu :
```bash
python pacman.py
```

## Site web / app

Site + mini-jeu jouable + PWA installable (PC / mobile) dans `web/`.

- En ligne : `https://cdn.jsdelivr.net/gh/celector/pacman@main/web/index.html`
- Jouer : `https://cdn.jsdelivr.net/gh/celector/pacman@main/web/play.html`
- Sur l'autre appareil : ouvrir le lien → **Installer l'app** / « Sur l'écran d'accueil »

En local (dev) : `python serve_site.py` puis `http://127.0.0.1:8765/`

## Contrôles

- **Flèches directionnelles** : Déplacer le Muncher (↑ ↓ ← →)
- **R** : Redémarrer le jeu (après une partie terminée)

## Règles

- Collectez les points et les orbes
- Évitez les fantômes
- Les orbes et gadgets vous aident à survivre
- Vous avez des vies : un contact avec un fantôme en coûte une

## Fonctionnalités

- Muncher animé, fantômes avec jambes
- Modes classique, créatif, classé, concours local
- Musiques pixel générées automatiquement

Bon jeu !
