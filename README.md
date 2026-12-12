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

Vitrine du jeu dans `web/`. Le bouton **Lancer le jeu** installe les dépendances puis démarre Eaterman.

```bash
python serve_site.py
```

- Local : `http://127.0.0.1:8765/`
- Autre appareil (même Wi‑Fi) : `http://<IP-de-ce-PC>:8765/`
- Le jeu s'ouvre sur le PC qui exécute `serve_site.py`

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
