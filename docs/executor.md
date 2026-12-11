# Serieller Windows-Executor

`bakami.py` startet genau einen lokalen Controller für den Git-Checkout und dessen Worktrees. Die Einrichtungsdatei `workflow/runtime.json` ist deaktiviert. `setup --dry-run`, `status` und die Einrichtungsprüfungen starten keine Agenten. Produktentwicklung beginnt mit einem ausdrücklich freigegebenen `run` oder `resume`.

## Einrichtung am Executor

Python 3.12+, Git mit `--attr-source`, GitHub CLI mit `gh api --paginate --slurp`, Codex CLI mit benannten Berechtigungsprofilen und Windows MXC werden benötigt. Geprüfte Versionen sind Git 2.56.0.windows.4, GitHub CLI 2.107.0 und Codex CLI 0.174.0-alpha.17. Der Controller erwartet einen echten Checkout der freigegebenen Integrationsbasis und unveränderte Steuerungsdateien. Verwende einen einzelnen, vertrauenswürdigen Windows-Executor unter einem Standardkonto. MXC muss verfügbar sein und die Installation muss ohne außerhalb der Sandbox laufende zusätzliche MCP-Server oder Plugins für beide Rollen verwaltet werden.

1. Richte auf dem Executor `gh` für die zum Project berechtigte GitHub-Identität und Git für Push über HTTPS ein. Der Controller trennt diesen Zugriff von Codex. Project und Einrichtung verwenden die Bindung in `workflow/github.json`. Die Laufzeit braucht Repo-/Ruleset-/Actions-Lesezugriff, Schreibzugriff auf Arbeitsbranches, PRs, Issues, Commit-Status und den Project-Status. `gh auth setup-git` kann die zuvor genehmigte GitHub-Anmeldung für Git bereitstellen. Die Autorisierung stammt aus dem vorhandenen Konto. Die REST-Aufrufe zur Erkennung von Ruleset- und Bypass-Einstellungen müssen lesbar sein.
2. Kopiere das Vorschlagsprofil mit `Copy-Item workflow/runtime.json (Join-Path $bakamiState 'executor.json')`, nachdem du `$bakamiState = Join-Path (git rev-parse --path-format=absolute --git-common-dir) 'bakami'` und `New-Item -ItemType Directory -Force $bakamiState` ausgeführt hast. Der Pfad liegt im gemeinsamen Git-Verzeichnis. Die laufende Integration übernimmt keine Änderungen an Steuerungs- oder Freigabedateien aus einem Produkt-PR.
3. Setze im lokalen Profil die freigegebenen Werte für `implement.model`, `review.model` und den absoluten `auth_home` je Rolle. Ein gemeinsames vorhandenes Codex-Auth-Verzeichnis ist möglich. Der Controller hält für Implementierung und Review getrennte Prozesse, Scratch-Verzeichnisse und ephemere, jeweils frische Kontexte. Die Authentifizierung bleibt beim CLI-Broker. Beide Rollen verwenden ein enges MXC-Profil mit gesperrtem Netzwerk für Shell-Befehle. Die Reviewer-Shell erhält Lesezugriff auf ihren Checkout. Der GitHub-Zugang bleibt außerhalb der Shell-Kontexte.
4. Bestätige Executor und Providerbudget mit `executor_confirmed: true`, einer konkreten `provider_budget_reference` und `enabled: true`. `provider_budget_reference` verweist auf die verifizierte, bereits freigegebene Begrenzung beim Anbieter, etwa die vorhandene Workspace-Nutzungsgrenze. Das CLI-Nutzungssignal kommt am Turnende. Der Controller stoppt weitere Turns am lokalen Tokenlimit, kann einen einzelnen bereits laufenden Turn jedoch nur per Zeit- oder Prozesslimit stoppen. Verbindliche Ausgabenlimits müssen am Provider gelten. Es werden keine Preise oder API-Schlüssel im Profil abgelegt.

`repository`, `integration_branch` und `ruleset_id` binden die Ausführung an die freigegebene GitHub-Zielkonfiguration. Das Ruleset erzwingt die drei Bakami-Prüfkontexte, einen aktuellen Base-Stand und PR-Integration ohne Bypass. Vorhandene native Anforderungen bleiben wirksam. Falls künftig eine Merge Queue vorgeschrieben wird, hält der Controller vor Integration an. Ein eigener Queue-Prüfpfad muss dafür freigegeben und implementiert werden.

`scratch_root` kann auf ein absolutes Verzeichnis außerhalb von Checkout, Git-State und Auth-Verzeichnissen gesetzt werden. Standard ist `%LOCALAPPDATA%\BakamiExecutor`. Der Start prüft mit Kanarien die MXC-Dateigrenze. Scratch-Ordner sind für den jeweiligen Git-Stand frisch und enthalten keine freigegebenen Repository-Zugangsdaten. Testprogramme werden aus expliziten Argumentlisten gestartet. Aktiviere zusätzliche Binär-, Fixture- oder Netzwerkzugriffe nur im Rahmen eines gesondert eingerichteten, passend abgesicherten Prüfpfads.

## Start, Pause, Stopp und Wiederaufnahme

```powershell
python tools/workflow/bakami.py run --max-packages 3 --max-minutes 120
python tools/workflow/bakami.py status
python tools/workflow/bakami.py pause
python tools/workflow/bakami.py resume
python tools/workflow/bakami.py stop
```

`max_packages`, `max_minutes`, `max_agent_calls`, `max_tokens` und `repair_cycles` begrenzen den Lauf. Die Vorlage enthält Vorschläge. `pause` erlaubt dem bereits laufenden Schritt das Erreichen seines nächsten sicheren Checkpoints. `stop` fordert den Abbruch des aktiven Windows-Jobs samt Nachkommen an und wartet auf die Bestätigung. Bei fehlender Bestätigung zeigt `status` die Abweichung. Ein unsicherer Prozesszustand sperrt weitere Läufe.

`resume` behält das frühere Endzeitfenster, die Nutzung und den Stand. Ein ausdrücklicher neuer `run` gibt ein neues Laufbudget und arbeitet gegebenenfalls das aktive Paket zuerst ab. Wurde ein Codex-Aufruf ohne Schlussmessung abgebrochen, prüfe zuerst den Providerverbrauch. Mit `run --reconcile-usage` wird danach ein neues Budget ausdrücklich freigegeben. Unterbrochene Änderungen vor dem Commit bleiben ohne Außenwirkung und können erneut benötigt werden. Ab dem Kandidatencommit sichert ein lokaler Git-Ref den verwendeten Stand unabhängig vom Arbeitspfad.

Der Checkpoint, die Proof-Dateien und Paketabschlüsse liegen unter `bakami` im gemeinsamen Git-Verzeichnis. Pflege sie gemäß der vereinbarten Nachweisaufbewahrung. Der Controller schreibt einen aktualisierbaren Fortschrittskommentar pro Paket. Lokale Belege und der unveränderliche Bericht am PR sind an Kriterienversion, Base und Head gebunden. Ein neuer Head, eine geänderte Basis oder neue Kriterien erfordern eine neue technische Prüfung und einen neuen unabhängigen Review. Fremde Branchänderungen halten den Lauf an. Bei unklarem Mergeausgang prüft die nächste Fortsetzung den PR, die gespeicherten Gates und den bestätigten Merge-Commit. Ein offener PR nach einer unbeantworteten Mergeanfrage bleibt zur technischen Klärung stehen. Ein anderer Controller darf den Paketbranch währenddessen nicht bearbeiten.

Das abgeleitete Snapshot-Tool `python tools/workflow/current.py --goal "<freigegebenes Ziel>" --project-url "https://github.com/users/Aegvitas/projects/6"` liefert den gemeinsamen Überblick. `status` liefert den lokalen Zustand der aktuellen Ausführung.

## Technische Nachweise im laufenden Paket

Für `daten`, `deterministisch`, `replay` und `simulation` enthält das Profil einen tatsächlichen Windows-Prüfbefehl. In einem `Ready`-Issue stehen eine bestätigte erste Zeile `Erfüllt` unter `Voraussetzungen`, vorhandene Katalog-IDs, ein Profil, drei bis fünf beobachtbare Kriterien und die primäre Testebene. Technische Abhängigkeiten kommen aus GitHub. Eine ausführbare Aufgabe benötigt außerdem eine gesetzte Priorität und abgeschlossene Vorgänger.

Der Standardprüfer lädt die konkreten Verhaltenstests aus `tests/packages/test_issue_<Nummer>.py`. Er führt je Kriterium in Reihenfolge `Package<Nummer>.test_ac_1` bis `test_ac_N` aus. Die Tests müssen das tatsächliche Verhalten auf der benannten Ebene prüfen. `checks` kann zusätzliche echte Build-/Testbefehle und einen sicheren relativen JUnit-Ausgabepfad vorgeben. `{python}` steht für den Interpreter des Controllers. `{issue}` und `{count}` werden nur als vollständige Argumente ersetzt. Für eine vorhandene abweichende Testsuite können in `criterion_cases` explizite JUnit-Bezeichner pro Issue festgehalten werden. JUnit-Ausgabe, reale Exitcodes und der unabhängige strukturierte Review sind Integrationsvoraussetzungen. Das Evidence-Gate bindet die nachgewiesenen Kriterien und Testfälle an den Commit und das geprüfte Profil.

Wenn der bekannte Workflow aktiv ist, muss der konfigurierte native Job `ci_check_name` erfolgreich sein. Für bestätigte deaktivierte Actions kann `allow_local_when_actions_disabled` nach Autorisierung die Quellenprüfung und beide Regressionstestsuiten lokal in MXC ausführen. Unbekannter Actions-Status verlangt weiterhin einen tatsächlichen erfolgreichen Commit-/PR-Prüfnachweis. Hardware- und interaktive Forever-Abnahmen bleiben eigenständige Gates. Ein Entwicklungsstart schaltet keinen Betrieb frei.

Die Sandbox-Datei- und Netzwerkgrenzen und das Git-Staging wurden lokal auf Windows geprüft. Eine einmalige harmlose frische `codex exec`-Probe mit `gpt-6.2-sol` und bestehender ChatGPT-Authentifizierung bestätigte die strukturierte Antwort, getrennte Thread-Kennung und messbare JSONL-Nutzung. Die Probe startete keine Produktarbeit, berührte keine Repo-Dateien und schrieb keine GitHub-Objekte.

[Codex-Berechtigungsprofile](https://learn.chatgpt.com/docs/permissions) · [Codex ohne Interaktion](https://developers.openai.com/codex/noninteractive) · [GitHub REST Pull Requests](https://docs.github.com/en/rest/pulls/pulls) · [GitHub CLI PR-Prüfungen](https://cli.github.com/manual/gh_pr_checks)
