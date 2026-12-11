# Bakami

GitHub führt die Entwicklungsarbeit an Bakami. Dieses Repository startet mit der Einrichtung des Workflows. Einen Produktlauf startet der PO ausdrücklich für ein Ziel und ein Budget.

| Einstieg | Inhalt |
|---|---|
| [Entwicklungsboard](https://github.com/users/Aegvitas/projects/6) · [Issues](https://github.com/Aegvitas/Bakami/issues) | Live-Status, Prioritäten und Entscheidungen |
| [Aktueller Snapshot](docs/current.md) | Aktive Aufgabe, nächste drei, letzte belegte Fähigkeit und Blocker zum Erfassungszeitpunkt |
| [Betriebsvertrag](docs/betrieb.md) · [Arbeitsregeln](AGENTS.md) | Zuständigkeiten, Abnahmekriterien, technische Befugnisse und Eskalation |
| [Windows-Executor](docs/executor.md) · [GitHub-Einrichtung](docs/github.md) | Konfiguration, Start, Wiederaufnahme, Pause und Stopp |
| [Bestand](docs/bestand.md) · [Quellsnapshots](docs/source/README.md) | Geprüfte Ausgangslage, reale Recorderreferenz und Herkunft der 572 IDs |
| [Nachweise](docs/evidence/README.md) · [Einrichtungsprobe](docs/evidence/workflowprobe.md) | Testebenen, Profilbindung und tatsächlich ausgeführte Probe |

## Einrichtung prüfen

In der Repositorywurzel unter Windows mit Python 3.12 und `gh` im PATH:

```powershell
python tools/workflow/check_catalog.py
python -B -m unittest discover -s tools/workflow/tests -v
python -B -m unittest discover -s tests -v
python tools/workflow/bakami.py setup --dry-run
python tools/workflow/bakami.py status
```

Der Dry-Run zeigt den Abgleich. Ein autorisiertes `setup --apply` trägt die fehlenden Objekte nach. Die laufende Produktentwicklung folgt den Bedingungen im [Executor-Handbuch](docs/executor.md). Die ersten sechs [Importentwürfe](workflow/packages.json) bleiben als Einrichtungsvorlage versioniert. Den aktuellen Bearbeitungsstand der Pakete zeigt das Project.
