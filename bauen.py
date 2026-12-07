"""Baut die Seite nach dist/: Startseite, Impressum und je App eine Startseite und ihre Datenschutzerklaerungen.

Veroeffentlicht wird sie von .github/workflows/seite.yml auf GitHub Pages (https://crack666.github.io).
Name und Anschrift stehen nie im Repo: lokal in ~/.config/crack666.github.io/betreiber.toml
(Vorlage betreiber.example.toml), fuer GitHub im Secret BETREIBER_TOML (veroeffentlichen.ps1).
Fehlt ein Pflichtwert oder steht noch ein Platzhalter in [eckigen Klammern], bricht der Bau ab.
Mit --beispiel baut er aus der Vorlage, mit rotem Banner und noindex, nur zum Ansehen.

    python bauen.py              # mit den echten Daten
    python bauen.py --beispiel   # Vorschau ohne echte Daten

Eine App ist ein Ordner unter apps/ mit app.toml (Name, Kurzbeschreibung, Stand, Seiten und deren
Sprache), symbol.png und je Seite einer HTML-Vorlage. Aus apps/<app>/<seite>.html wird
/<app>/<seite>/, aus index.html die Startseite der App.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
import tomllib
from pathlib import Path

HIER = Path(__file__).resolve().parent
VORLAGEN = HIER / "vorlagen"
APPS = HIER / "apps"
ECHT = Path.home() / ".config" / "crack666.github.io" / "betreiber.toml"
BEISPIEL = HIER / "betreiber.example.toml"

PFLICHT = ("NAME", "STRASSE", "PLZ_ORT", "LAND", "EMAIL")
APP_PFLICHT = ("NAME", "KURZ", "STAND_DE", "STAND_EN", "seiten")

# Beschriftung der Rechtstexte im Fuss einer App-Seite, in dieser Reihenfolge
FUSS = {"privacy": "Privacy Policy", "datenschutz": "Datenschutzerklärung"}


def platzhalter(wert: str) -> bool:
    return bool(re.fullmatch(r"\s*\[.*\]\s*", wert))


def betreiber_laden(datei: Path, beispiel: bool) -> dict[str, str]:
    if not datei.is_file():
        sys.exit(f"Fehlt: {datei}\nVorlage kopieren: {BEISPIEL}")
    # utf-8-sig: Notepad und PowerShell 5.1 setzen gern eine BOM davor, tomllib scheitert sonst an Zeile 1
    roh = tomllib.loads(datei.read_text(encoding="utf-8-sig"))
    fehler = []
    for k in PFLICHT:
        w = str(roh.get(k, "")).strip()
        if not w:
            fehler.append(f"{k} ist leer")
        elif platzhalter(w) and not beispiel:
            fehler.append(f"{k} ist noch Platzhalter")
    email = str(roh.get("EMAIL", "")).strip()
    if email and not platzhalter(email) and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
        fehler.append("EMAIL sieht nicht wie eine Adresse aus")
    if fehler:
        # Nur Feldnamen ausgeben: im Workflow-Log soll keine Anschrift stehen
        sys.exit("Bau abgebrochen:\n- " + "\n- ".join(fehler))

    e = {k: html.escape(str(roh.get(k, "")).strip()) for k in (*PFLICHT, "TELEFON")}
    tel = e["TELEFON"]
    return {
        "NAME": e["NAME"],
        "ANSCHRIFT": "<br>\n".join([e["STRASSE"], e["PLZ_ORT"], e["LAND"]]),
        "EMAIL": e["EMAIL"],
        "TELEFON_DE": f"<br>\nTelefon: {tel}" if tel else "",
        "TELEFON_EN": f"<br>\nPhone: {tel}" if tel else "",
    }


def apps_laden() -> list[dict]:
    apps = []
    for ordner in sorted(p for p in APPS.iterdir() if p.is_dir()):
        app = tomllib.loads((ordner / "app.toml").read_text(encoding="utf-8"))
        fehlt = [k for k in APP_PFLICHT if k not in app]
        if fehlt:
            sys.exit(f"{ordner / 'app.toml'}: fehlt {', '.join(fehlt)}")
        for seite in app["seiten"]:
            if not (ordner / f"{seite}.html").is_file():
                sys.exit(f"{ordner}: Seite {seite} steht in app.toml, aber {seite}.html fehlt")
        if not (ordner / "symbol.png").is_file():
            sys.exit(f"{ordner}: symbol.png fehlt")
        app["ordner"] = ordner
        app["pfad"] = "/" + ordner.name
        apps.append(app)
    return apps


def fuellen(text: str, werte: dict[str, str], quelle: str) -> str:
    def ersetzen(m: re.Match) -> str:
        k = m.group(1)
        if k not in werte:
            sys.exit(f"{quelle}: unbekannter Platzhalter {{{{{k}}}}}")
        return werte[k]

    return re.sub(r"\{\{([A-Z_]+)\}\}", ersetzen, text)


def titel_aus(inhalt: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", inhalt, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""


def links(paare: list[tuple[str, str]]) -> str:
    return "\n".join(f'  <a href="{href}">{html.escape(text)}</a>' for href, text in paare)


def bauen(ziel: Path, daten: Path, beispiel: bool) -> None:
    werte = betreiber_laden(BEISPIEL if beispiel else daten, beispiel)
    apps = apps_laden()
    basis = (VORLAGEN / "basis.html").read_text(encoding="utf-8")
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    gemeinsam = {
        "ROBOTS": '<meta name="robots" content="noindex">\n' if beispiel else "",
        "BANNER": '<div class="banner">Vorschau mit Beispieldaten – nicht veröffentlichen</div>\n'
                  if beispiel else "",
    }
    anzahl = 0

    def schreiben(datei: str, inhalt: str, sprache: str, titel: str, kopf: str, icon: str, fuss: str) -> None:
        nonlocal anzahl
        seite = fuellen(basis, {
            **gemeinsam,
            "SPRACHE": sprache,
            "TITEL": html.escape(titel),
            "ICON": f'<link rel="icon" href="{icon}">\n' if icon else "",
            "KOPF": kopf,
            "INHALT": inhalt,
            "FUSS": fuss,
        }, "basis.html")
        pfad = ziel / datei
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(seite, encoding="utf-8", newline="\n")
        anzahl += 1

    # Startseite und Impressum gelten fuer alle Apps
    seiten_kopf = '<a class="kopf" href="/"><span>Apps</span></a>'
    seiten_fuss = links([("/", "Apps"), ("/impressum/", "Impressum / Legal notice")])
    liste = "\n".join(
        f'<li><a href="{a["pfad"]}/">{html.escape(a["NAME"])}</a> – {html.escape(a["KURZ"])}</li>'
        for a in apps
    )
    start = fuellen((VORLAGEN / "start.html").read_text(encoding="utf-8"), {**werte, "APPS": liste}, "start.html")
    schreiben("index.html", start, "en", "Apps", "", "", seiten_fuss)
    impressum = fuellen((VORLAGEN / "impressum.html").read_text(encoding="utf-8"), werte, "impressum.html")
    schreiben("impressum/index.html", impressum, "de", "Impressum / Legal notice", seiten_kopf, "", seiten_fuss)

    for app in apps:
        ordner, pfad, name = app["ordner"], app["pfad"], app["NAME"]
        app_werte = {**werte, "APP": pfad, "APP_NAME": html.escape(name),
                     "STAND_DE": app["STAND_DE"], "STAND_EN": app["STAND_EN"]}
        kopf = (f'<a class="kopf" href="{pfad}/"><img src="{pfad}/symbol.png" alt="">'
                f'<span>{html.escape(name)}</span></a>')
        fuss = links([(f"{pfad}/{s}/", t) for s, t in FUSS.items() if s in app["seiten"]]
                     + [("/impressum/", "Impressum / Legal notice"), ("/", "Apps")])
        for seite, sprache in app["seiten"].items():
            quelle = f"{ordner.name}/{seite}.html"
            inhalt = fuellen((ordner / f"{seite}.html").read_text(encoding="utf-8"), app_werte, quelle)
            datei = f"{ordner.name}/index.html" if seite == "index" else f"{ordner.name}/{seite}/index.html"
            titel = name if seite == "index" else f"{titel_aus(inhalt)} – {name}"
            schreiben(datei, inhalt, sprache, titel, kopf, f"{pfad}/symbol.png", fuss)
        shutil.copyfile(ordner / "symbol.png", ziel / ordner.name / "symbol.png")

    print(f"gebaut: {ziel} ({anzahl} Seiten, {len(apps)} Apps{', Beispieldaten' if beispiel else ''})")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--beispiel", action="store_true", help="aus betreiber.example.toml, mit Banner und noindex")
    p.add_argument("--daten", type=Path, default=ECHT, help=f"Betreiberdaten (Standard {ECHT})")
    p.add_argument("--ziel", type=Path, default=HIER / "dist")
    a = p.parse_args()
    bauen(a.ziel, a.daten, a.beispiel)


if __name__ == "__main__":
    main()
