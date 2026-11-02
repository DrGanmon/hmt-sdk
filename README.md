# hmt-sdk

Gemeinsame Bausteine für den hack-my-tizen-Server und seine Plugins: ein C#-Client für die Laufzeit-API des Servers,
das Overlay-Symbol und Python-Werkzeuge zum Bauen, Signieren, Prüfen und Absichern. Es wird als Git-Submodul `sdk/`
eingebunden und nicht selbst gebaut.

## Inhalt

| Pfad | Inhalt |
|---|---|
| `client/HmtClient.cs` | Laufzeit-API (`/hmt/v1/*`): Prozess-Token, Anmeldung mit UI-Beschreibung, Webhook bzw. Long-Poll für Einstellungen und Ereignisse, Heartbeat, Geheimnisse, Overlay, Reports |
| `overlay/AssistantIcon.cs`, `overlay/GuidedOverlay.cs` | Sprachsymbol und EFL-Overlay-Fenster (Tizen 6) |
| `tools/common.py` | Pfade (Repository, privater Bereich, lokale Builds, Pakete), Einstellungen, Geheimnisse, .NET-Umgebung, Build-Logs mit Schwärzung |
| `tools/build_plugin.py` | Plugin-Paket (`.hmtp`) bauen, mit Ed25519 signieren, mit dem Paket-Parser des Servers prüfen; Signierschlüssel anlegen |
| `tools/signing.py` | öffentliches Zertifikat einer Tizen-Signaturidentität (für Paketprüfungen) |
| `tools/tvapi.py` | Client für die Admin-API des Servers auf dem TV (`api`, `upload`) |
| `tools/workspace.cjs` | Ordner für temporäre Daten von Node-Tests |
| `tools/git_guard.py`, `githooks/pre-commit` | Commit-Schutz: nur freigegebene Bereiche, keine Schlüssel, Signaturen, Builds oder bekannten Geheimnisse |
| `tools/security_audit.py` | prüft `git add --all` eines Repositories in einem Wegwerf-Index |
| `config/NuGet.offline.config` | NuGet nur aus dem lokalen Cache |

## Voraussetzungen

- **Python 3** mit `cryptography` (Ed25519), **Node.js** (Paketprüfung), **OpenSSL** (`signing.py`).
- **Arbeitsordner:** Das nutzende Repository liegt in einem Ordner mit der Markierungsdatei `.hmt-workspace`. Dort
  erwartet `tools/common.py` drei Ordner außerhalb jedes Repositories (Modus 700):
  - `private/`: `settings.json` (Vorlage: `config/settings.example.json` im Server), `secrets/`, `signing/`;
  - `local/`: .NET-Toolchain (`toolchain/dotnet/`, sonst `dotnet` aus dem PATH), NuGet-Cache, Builds, Logs,
    Plugin-Pakete (`plugins/`);
  - `dist/`: signierte WGT/TPK.

  Pfade in `settings.json` sind relativ zum Arbeitsordner.
- **Pakete prüfen:** `build_plugin.py` prüft jedes Paket mit dem Parser von `hack-my-tizen-server`, wenn das
  Repository im Arbeitsordner daneben liegt. Sonst meldet es `SKIP verify`.

## Signierschlüssel für Plugins

Einmalig anlegen:

```sh
python3 sdk/tools/build_plugin.py --init-key
```

- Das legt `private/signing/plugin-signing.pem` (privat, Modus 600) und `plugin-signing.pub` an.
- Der Server übernimmt den öffentlichen Schlüssel beim Bau in sein WGT und akzeptiert nur so signierte Pakete. Nach
  einem neuen Schlüssel muss der Server deshalb neu gebaut und auf dem TV aktualisiert werden.
- Den privaten Schlüssel sicher aufbewahren: Ohne ihn lassen sich keine Updates für installierte Plugins mehr
  signieren.

## Einbinden

```sh
git submodule add <URL von hmt-sdk> sdk
python3 sdk/tools/git_guard.py --install   # Pre-Commit-Guard (core.hooksPath → sdk/githooks)
python3 sdk/tools/security_audit.py        # git add --all prüfen, ohne den Index anzufassen
```

C#-Projekte binden die Quellen direkt ein, z. B.
`<Compile Include="../../sdk/client/HmtClient.cs" Link="HmtClient.cs"/>`. Python-Werkzeuge setzen `sdk/tools` auf
`sys.path` und importieren `common`.

Abhängigkeiten: keine weiteren Repositories. Zur Laufzeit spricht `HmtClient.cs` mit einem hack-my-tizen-Server
(API-Version 1).

## Herkunft und Lizenzen Dritter

- **samsung-tv-root** (<https://github.com/chris-ritsen/samsung-tv-root>, Unlicense, `licenses/ROOT-UNLICENSE`):
  EFL-Signaturen in `overlay/GuidedOverlay.cs`.

## Lizenz

**MIT** (`LICENSE`). Die EFL-Signaturen aus samsung-tv-root stehen unter Unlicense (`licenses/ROOT-UNLICENSE`).
Server und Plugins kompilieren Teile dieses SDK ein. Deren Pakete enthalten diesen Lizenztext deshalb als
`LICENSE-hmt-sdk`.
