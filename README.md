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
- Jouer : `https://cdn.jsdelivr.net/gh/celector/pacman@d971d0f/web/play/index.html`
- Installer l'app (sur le tel/PC où tu l'ouvres) : `https://cdn.jsdelivr.net/gh/celector/pacman@d971d0f/web/installer.html`
- L'app s'installe **sur l'appareil qui ouvre le lien** (PWA). Impossible de pousser l'install à distance sur un autre téléphone.
- Ne pas utiliser `127.0.0.1` sur un autre appareil.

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
