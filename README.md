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

Site vitrine + **vrai Eaterman** (Pygame via pygbag) dans `web/play/`.

- Accueil : `https://cdn.jsdelivr.net/gh/celector/pacman@d971d0f/web/index.html`
- Jouer (autre appareil) : `https://cdn.jsdelivr.net/gh/celector/pacman@d971d0f/web/play/index.html`
- Ne pas utiliser `127.0.0.1` sur un autre appareil (connexion refusée). Même Wi‑Fi optionnel : `http://192.168.x.x:8765/play/` avec `python serve_site.py`

Rebuild web du jeu : `python -m pygbag --build --ume_block 0 --title Eaterman --package eaterman .` puis copier `build/web/*` vers `web/play/`.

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
