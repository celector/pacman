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

- Accueil : `https://cdn.jsdelivr.net/gh/celector/pacman@main/web/index.html`
- Jouer : `https://cdn.jsdelivr.net/gh/celector/pacman@main/web/play/index.html`
- Sur un autre appareil : ouvrir le lien jeu, attendre le chargement, cliquer pour démarrer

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
