from pathlib import Path

p = Path("web/play/index.html")
t = p.read_text(encoding="utf-8")
repls = [
    ('lang="en-us"', 'lang="fr"'),
    ("Loading Eaterman from pacman.apk", "Chargement d'Eaterman…"),
    ("Ready to start ! Please click/touch page", "Prêt ! Clique ou touche l'écran pour jouer"),
    ('platform.document.body.style.background = "#7f7f7f"', 'platform.document.body.style.background = "#071018"'),
    ("installing {pkg}", "Installation de {pkg}…"),
    (">Downloading...</div>", ">Téléchargement d'Eaterman…</div>"),
    (">Loading, please wait ...</div>", ">Chargement, patientez…</div>"),
    ("background-color:powderblue;", "background-color:#071018; color:#f3f0e6;"),
    ("background: green;\n            color: blue;", "background: #ffe600;\n            color: #071018;"),
]
for a, b in repls:
    if a not in t:
        print("MISSING", a[:60])
    else:
        t = t.replace(a, b)
        print("OK", a[:40])
p.write_text(t, encoding="utf-8")
