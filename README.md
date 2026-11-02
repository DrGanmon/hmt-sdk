# hmt-sdk: gemeinsame Bausteine für hack-my-tizen

Gemeinsamer Code der hack-my-tizen-Repositories. Server und Plugins binden dieses Repository als Git-Submodul
`sdk/` ein, damit es jeden Baustein nur einmal gibt.

| Pfad | Inhalt | genutzt von |
|---|---|---|
| `client/HmtClient.cs` | Client für die Laufzeit-API des Servers (`/hmt/v1/*`): Token, Anmeldung mit UI-Beschreibung, Webhook bzw. Long-Poll, Heartbeat, Secret-Broker, Overlay, Reports | ambilight, homeassistant, voice |
| `overlay/AssistantIcon.cs`, `overlay/GuidedOverlay.cs` | EFL-Overlay und Sprachsymbol | Overlay-Kern des Servers, voice |
| `tools/workspace.cjs` | dieselben Ordner für Node-Tests (`local/` oder Systemtemp) | Tests von Server und Plugins |
| `tools/common.py` | Pfade des Arbeitsordners, Einstellungen, Geheimnisse (nur lesend), .NET-Umgebung, Build-Logs mit Schwärzung | alle Bauwerkzeuge |
| `tools/tvapi.py` | Client für die Admin-API des Servers auf dem TV (`api`, `upload`) mit dem privaten Steuer-Token | Werkzeuge von Server und Plugins |
| `tools/signing.py` | öffentliches Zertifikat einer Tizen-Signaturidentität (für Paketprüfungen) | Server, voice |
| `tools/build_plugin.py` | Plugin-Paket (`.hmtp`) bauen, mit Ed25519 signieren und mit dem Parser des Servers prüfen | Plugins |
| `tools/git_guard.py`, `githooks/pre-commit` | Commit-Schutz: nur freigegebene Bereiche, keine Schlüssel, Signaturen, Builds oder bekannten Geheimnisse | alle Repositories |
| `tools/security_audit.py` | Prüft `git add --all` eines Repositories in einem Wegwerf-Index | alle Repositories |
| `config/NuGet.offline.config` | NuGet nur aus dem lokalen Cache | alle .NET-Projekte |

Die Schnittstellen des Servers beschreibt `docs/ARCHITECTURE.md` in **hack-my-tizen-server**.

## Arbeitsordner

Die Werkzeuge erwarten die Repositories nebeneinander in einem Arbeitsordner. Er ist mit `.hmt-workspace`
markiert und enthält drei Ordner, die in **keinem** Repository liegen:

```
hack-my-tizen-repos/
├─ .hmt-workspace
├─ private/   Einstellungen (settings.json), Geheimnisse, Signierschlüssel, Sicherungen – Modus 700
├─ local/     .NET-Toolchain, NuGet-Cache, Build-Ausgaben, Logs, Forschungsdaten – Modus 700
├─ dist/      gebaute und signierte Pakete (.wgt, .tpk) – Modus 700
├─ hmt-sdk/
├─ hack-my-tizen-server/
├─ hmt-plugin-ambilight/
├─ hmt-plugin-homeassistant/
└─ hmt-plugin-voice/
```

`tools/common.py` sucht `.hmt-workspace` oberhalb des Repositories. Daraus ergeben sich `PRIVATE`, `LOCAL` und
`DIST`; `ROOT` ist das Repository, das das SDK nutzt. Pfade in `private/settings.json`, etwa die Signierdateien,
sind relativ zum Arbeitsordner.

## Einbinden und Commit-Schutz

```sh
git submodule add ../hmt-sdk sdk          # in einem neuen Plugin-Repository
python3 sdk/tools/git_guard.py --install  # Pre-Commit-Guard aktivieren
python3 sdk/tools/security_audit.py       # git add --all prüfen, ohne den Index anzufassen
```

Der Signierschlüssel für Plugins liegt in `private/signing/plugin-signing.pem` und wird mit
`python3 sdk/tools/build_plugin.py --init-key` einmalig erzeugt. Den öffentlichen Schlüssel bringt der Server mit.
