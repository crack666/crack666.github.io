# crack666.github.io

Startseite, Impressum und Datenschutzerklärungen meiner Apps, veröffentlicht auf GitHub Pages:
https://crack666.github.io

| Seite | URL |
|---|---|
| Startseite (alle Apps) | https://crack666.github.io/ |
| Impressum / Legal notice (gilt für alle Apps) | https://crack666.github.io/impressum/ |
| Music Sync for Hue | https://crack666.github.io/musicsync/ |
| … Privacy Policy | https://crack666.github.io/musicsync/privacy/ |
| … Datenschutzerklärung | https://crack666.github.io/musicsync/datenschutz/ |

## Aufbau

```
bauen.py                  baut alles nach dist/
vorlagen/                 Rahmen (basis.html), Startseite, Impressum
apps/<app>/app.toml       Name, Kurzbeschreibung, Stand der Erklärung, Seiten und ihre Sprache
apps/<app>/*.html         je Seite eine Vorlage; index.html wird /<app>/, privacy.html /<app>/privacy/
apps/<app>/symbol.png     App-Symbol für Kopf und Favicon
.github/workflows/seite.yml   baut bei jedem Push auf main und veröffentlicht
```

Platzhalter in den Vorlagen stehen in `{{GROSSBUCHSTABEN}}`; ein unbekannter bricht den Bau ab.

## Name und Anschrift

Stehen nie im Repo. Lokal liegen sie in `%USERPROFILE%\.config\crack666.github.io\betreiber.toml`
(Vorlage `betreiber.example.toml`), bei GitHub im Secret `BETREIBER_TOML`. Solange ein Pflichtwert
fehlt oder ein `[Platzhalter]` übrig ist, bricht der Bau ab. Fehlt das Secret, baut der Workflow nur
zur Probe mit Beispieldaten und veröffentlicht nichts.

## Ansehen und veröffentlichen

```powershell
python bauen.py --beispiel                    # Vorschau mit Beispieldaten, rotes Banner, noindex
python -m http.server 8771 --directory dist   # dann http://127.0.0.1:8771/
```

Erstes Mal und nach jeder Änderung an Name, Anschrift oder Kontakt:

```powershell
powershell -NoProfile -File veroeffentlichen.ps1
```

Das baut lokal zur Prüfung, legt die Datei als Secret ab, startet den Workflow und ruft die Seiten ab.
Für reine Textänderungen genügt ein Push auf `main`.

## Neue App

1. Ordner `apps/<kurzname>/` mit `app.toml`, `symbol.png` und den Seiten anlegen; `apps/musicsync/`
   als Vorlage nehmen.
2. In der Datenschutzerklärung beschreiben, was die App tatsächlich verarbeitet, und den Stand setzen.
3. `python bauen.py --beispiel` und ansehen, dann pushen.

Ändert eine App ihre Berechtigungen, Bibliotheken oder Datenflüsse, gehört ihre Erklärung hier im
selben Zug angepasst, samt Stand in `app.toml`.
