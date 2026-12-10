#!/usr/bin/env python3
"""
Script pour télécharger l'image d'avatar depuis une URL
Usage: python3 download_avatar.py <URL>
"""
import sys
import urllib.request
import os

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR_DIR = os.path.join(_ROOT_DIR, "avatar et font", "avatar")


def download_image(url, filename="avatar.png"):
    """Télécharge une image depuis une URL dans le dossier avatar/."""
    try:
        os.makedirs(AVATAR_DIR, exist_ok=True)
        dest = os.path.join(AVATAR_DIR, os.path.basename(filename))
        print(f"Téléchargement de {url}...")
        urllib.request.urlretrieve(url, dest)
        print(f"Image téléchargée avec succès : {dest}")
        return True
    except Exception as e:
        print(f"Erreur lors du téléchargement : {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 download_avatar.py <URL>")
        print("Exemple: python3 download_avatar.py https://example.com/image.png")
        sys.exit(1)
    
    url = sys.argv[1]
    download_image(url)
