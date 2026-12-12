"""Sert le site Eaterman et lance le jeu (install + pacman.py) via /api/launch."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
HOST = "0.0.0.0"
PORT = 8765

_lock = threading.Lock()
_state = {
    "status": "idle",  # idle | installing | launching | running | error
    "message": "Prêt.",
}


def _set(status: str, message: str) -> None:
    with _lock:
        _state["status"] = status
        _state["message"] = message


def _snapshot() -> dict:
    with _lock:
        return dict(_state)


def _python() -> str:
    return sys.executable


def _install_and_launch() -> None:
    req = ROOT / "requirements.txt"
    try:
        _set("installing", "Installation des dépendances…")
        install = subprocess.run(
            [_python(), "-m", "pip", "install", "-r", str(req)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=300,
        )
        if install.returncode != 0:
            err = (install.stderr or install.stdout or "pip a échoué").strip()
            _set("error", err[-500:])
            return

        _set("launching", "Lancement d'Eaterman…")
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NEW_CONSOLE  # type: ignore[attr-defined]

        subprocess.Popen(
            [_python(), str(ROOT / "pacman.py")],
            cwd=str(ROOT),
            creationflags=creationflags,
            close_fds=True,
        )
        _set("running", "Jeu lancé. Une fenêtre Eaterman devrait s'ouvrir.")
    except subprocess.TimeoutExpired:
        _set("error", "Installation trop longue (timeout).")
    except Exception as exc:  # noqa: BLE001 — surface to the site UI
        _set("error", str(exc))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/status":
            self._json(200, _snapshot())
            return
        if path in ("", "/"):
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/launch":
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", "0") or 0)
        if length:
            self.rfile.read(length)

        with _lock:
            busy = _state["status"] in ("installing", "launching")
        if busy:
            self._json(409, {**_snapshot(), "ok": False})
            return

        threading.Thread(target=_install_and_launch, daemon=True).start()
        self._json(202, {"ok": True, "status": "installing", "message": "Installation des dépendances…"})


def main() -> None:
    os.chdir(ROOT)
    server = ThreadingHTTPServer((HOST, PORT), partial(Handler))
    print(f"Eaterman site : http://127.0.0.1:{PORT}/")
    print(f"Autre appareil (même Wi-Fi) : http://<IP-de-ce-PC>:{PORT}/")
    print("Ctrl+C pour arrêter.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
