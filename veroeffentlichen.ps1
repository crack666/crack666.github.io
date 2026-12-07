# Legt die Betreiberdaten als Secret bei GitHub ab, startet den Workflow und prueft die Seite.
#
# Braucht ~/.config/crack666.github.io/betreiber.toml (Vorlage betreiber.example.toml) und ein
# angemeldetes gh. Name und Anschrift gehen nur als Secret BETREIBER_TOML an GitHub, nie ins Repo.
# Nach dem ersten Mal genuegt fuer Textaenderungen ein Push auf main; dieses Skript braucht es
# wieder, wenn sich die Betreiberdaten aendern.
#
#   powershell -NoProfile -File veroeffentlichen.ps1
#
# Nur ASCII in dieser Datei: PowerShell 5.1 liest Skripte ohne BOM als ANSI.

$ErrorActionPreference = 'Stop'
$repo = 'crack666/crack666.github.io'
$seite = 'https://crack666.github.io'
$daten = Join-Path $env:USERPROFILE '.config\crack666.github.io\betreiber.toml'

# 1. Lokal bauen: bricht ab, solange ein Pflichtwert fehlt oder ein Platzhalter uebrig ist
python (Join-Path $PSScriptRoot 'bauen.py') --daten $daten
if ($LASTEXITCODE -ne 0) { throw 'Bau fehlgeschlagen, nichts veroeffentlicht' }

# 2. Secret setzen. gh liest den Wert von stdin. Die Datei geht Byte fuer Byte hinein: Ueber die
#    PowerShell-Pipe setzte 5.1 am 07.12.2026 eine BOM davor, und der Bau bei GitHub scheiterte.
$gh = Start-Process gh -ArgumentList 'secret', 'set', 'BETREIBER_TOML', '--repo', $repo `
    -RedirectStandardInput $daten -NoNewWindow -Wait -PassThru
if ($gh.ExitCode -ne 0) { throw 'gh secret set fehlgeschlagen' }

# 3. Workflow starten und abwarten
$vorher = gh run list --repo $repo --workflow seite.yml --limit 1 --json databaseId --jq '.[0].databaseId'
gh workflow run seite.yml --repo $repo --ref main
if ($LASTEXITCODE -ne 0) { throw 'gh workflow run fehlgeschlagen' }
$lauf = $null
foreach ($i in 1..30) {
    Start-Sleep -Seconds 2
    $lauf = gh run list --repo $repo --workflow seite.yml --limit 1 --json databaseId --jq '.[0].databaseId'
    if ($lauf -and $lauf -ne $vorher) { break }
}
if (-not $lauf -or $lauf -eq $vorher) { throw 'Workflow-Lauf nicht gefunden' }
gh run watch $lauf --repo $repo --exit-status
if ($LASTEXITCODE -ne 0) { throw "Workflow-Lauf $lauf fehlgeschlagen: gh run view $lauf --repo $repo --log-failed" }

# 4. Probe. Die Auslieferung braucht nach dem Lauf manchmal noch eine Minute.
$pfade = @('/', '/impressum/') + @(Get-ChildItem -Directory (Join-Path $PSScriptRoot 'apps') | ForEach-Object {
    "/$($_.Name)/privacy/", "/$($_.Name)/datenschutz/"
})
foreach ($pfad in $pfade) {
    $ok = $false
    foreach ($i in 1..12) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing -Uri "$seite$pfad"
            if ($r.Content -match 'Beispieldaten') { throw 'Seite zeigt Beispieldaten' }
            $ok = $true
            break
        } catch {
            if ("$_" -match 'Beispieldaten') { throw "$seite$pfad zeigt Beispieldaten" }
            Start-Sleep -Seconds 10
        }
    }
    if ($ok) { "200 $seite$pfad" } else { "noch nicht erreichbar: $seite$pfad" }
}
