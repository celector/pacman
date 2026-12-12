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

## Site web

Vitrine du jeu dans `web/`.

- En local : ouvrir `web/index.html`, ou `python -m http.server 8765 --bind 0.0.0.0 --directory web`
- Sur un autre appareil (même Wi‑Fi) : `http://<IP-de-ce-PC>:8765/` (ex. `http://192.168.1.27:8765/`)
- En ligne : GitHub Pages via le workflow `.github/workflows/pages.yml` (à activer une fois dans Settings → Pages)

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
