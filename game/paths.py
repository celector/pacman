"""Dossier des données de cet ordinateur (réglages, comptes)."""
import os


def user_data_dir():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(
            os.path.expanduser("~"), ".local", "share"
        )
    folder = os.path.join(base, "Pacman")
    os.makedirs(folder, exist_ok=True)
    return folder
