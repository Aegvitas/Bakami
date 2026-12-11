# Bestand am 11. Dezember 2026

**Ziel.** Der Nutzer hat das öffentliche Repository Aegvitas/Bakami neu erstellt. Repo-ID `1492463837`, Default-Branch `main`. Beim ersten erfolgreichen Abruf gab es keine Refs, Workflows oder Issues. Der frühere 404 wurde nach der Erstellung erneut geprüft. Der README-Initialcommit ist `563f78167c0aceff64df99498ab8d93ff91842ac`. Der authentifizierte Abruf nach der Initialisierung ergab aktivierte Actions, eine ungeschützte main und keine wirksamen Branchregeln. Den später eingerichteten Stand zeigen die Live-Ansichten. [Repository](https://github.com/Aegvitas/Bakami)

**Zwei getrennte Referenzstände.** Eine lokale Git-Kopie mit alter origin-Adresse enthält am früheren Remote-Tracking-Commit `a10f7e334e68e6403559848a751340af6ab1c648` einen C#/WPF-Recorder, Python-Lerncode sowie m04 mit Prüf-App, Releasepfad und Gate-Tests. Der Recorder baut mit dem .NET-Framework-Compiler und ScreenRecorderLib 7.0.1. In einem frisch aus diesem Commit exportierten Recorder-Verzeichnis lief `recorder/Test.ps1` auf diesem Windows-Rechner mit Exit 0 und 20 bestandenen Fällen. Der alte M04-Bericht bleibt historisch. Die neue Remote-Historie enthält diesen Code beim Anlegen nicht.

Daneben liegt ein Downloadarchiv mit `BakamiPlatform.sln`, Bakami, BrainForge und Lynx, `global.json` mit SDK 10.0.404 und eigener Build-Pipeline vor. Es hat eine andere Struktur. Beide Stände getrennt inventarisieren, betroffene Verträge wiederverwenden und Übernahmen in überprüfbaren PRs vornehmen. Das SDK eines Archivs ist keine Startvoraussetzung für die Einrichtung dieses neuen Repositorys.

**Echter Recorderexport.** Die lokale Referenz `20261209-142551-4024df1c` enthält `video.mp4`, `frames.csv`, `frame-callbacks.csv`, `inputs.csv`, `geometry.csv` und `session.json`. Format 2, laut Metadaten 3502 Frames, 45 Eingabeereignisse, `FrameTimingVerified=true`, `UncertainInputCount=6`, `Profile.Confirmed=false`. `frames.csv` enthält u. a. `received_qpc` und `video_ms`, Ereignisse nutzen `qpc` und `focus`. WP02 prüft Zeitabbildung, Lücken und tatsächliche Qualität. Die Dateien dienen hier nur als lokaler Formatreferenzfall.

| Bestandteil | SHA-256 der lokalen Referenz |
|---|---|
| session.json | `e80f058b0cccb7cb892e45d3676da7e6d314b664f64428a094f1d0ad964c0c17` |
| frames.csv | `1c1596eb765760fdd743c74674700f8ea9e137ef95a330a37d8d7e8c9cabb937` |
| video.mp4 | `9b48957adf13ac5f7a974e072fc4b19e6492e06a7aa56b2a7c8676f9283fd8c8` |

**Testplatz.** Windows 11 Pro Build 26300, Git 2.56.0.windows.4, Python 3.12.14 aus der Desktop-Laufzeit, GitHub CLI 2.107.0 portabel, Codex CLI 0.174.0-alpha.17. Der Windows-PATH hatte zunächst nur den Python-Ausführungsalias und kein gh oder dotnet. Ein `Wow.exe` mit Produktversion 1.60.1.71309 ist vorhanden. Es wurde kein interaktives Szenario gestartet. Die PnP-Abfrage nach Pico/RP2040/RP2350 lieferte keinen namentlichen Treffer. Ein konkretes Board, seine Firmware, ein schaltbarer Prüfstand und die interaktive Profilfreigabe bleiben vor Hardware-/Forever-Abnahme zu belegen. Eine weitere eigene Demonstration wird erst für einen konkret benannten fehlenden Datensatz benötigt.
