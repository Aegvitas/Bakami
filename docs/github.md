# GitHub-Einrichtung

Das Zielrepository ist [Aegvitas/Bakami](https://github.com/Aegvitas/Bakami). [Bakami – Entwicklung](https://github.com/users/Aegvitas/projects/6) gehört dem persönlichen Konto `Aegvitas`. `main` ist Default- und Integrationsbranch. Die Repository- und Project-IDs in [`workflow/github.json`](../workflow/github.json) verankern den Abgleich am konkreten Ziel.

## Abgleich und Übernahme

Verwende den freigegebenen Windows-Checkout mit Python 3.12 und GitHub CLI im `PATH`. Die verwendeten CLI-Flags wurden mit `gh` 2.107.0 geprüft. Für das persönliche Project benötigt die vorgesehene Benutzerautorisierung Project-Zugriff. Prüfe das aktive Konto mit `gh auth status --hostname github.com`. Für ein vorhandenes OAuth-Login mit fehlendem Project-Recht kann die dafür befugte Person `gh auth refresh --hostname github.com --scopes project` ausführen. [GitHub CLI API](https://cli.github.com/manual/gh_api), [Project-Autorisierung](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects).

```powershell
python tools/workflow/bakami.py setup --dry-run
python tools/workflow/bakami.py setup --apply
python tools/workflow/bakami.py setup --dry-run
```

Der erste Dry-Run zeigt Repository, Branch, Schutzregeln, Actions, Project-Rechte und die geplanten Änderungen. Kann das Repository nicht gelesen werden, erscheint eine Sollvorschau ohne Bestandsabgleich. `--apply` ist der autorisierte Schreibschritt. Er verknüpft das Project, ergänzt fehlende Felder und Ansichten, verwendet vorhandene Labels und Milestones und trägt die sechs Startpakete mit nativen Abhängigkeiten ein. Die Paketkennung steht im Issue-Quelltext als `<!-- bakami:seed=WP01 -->`. Sie bleibt auch bei einer Titeländerung erhalten. Bei einer mehrdeutigen Kennung oder einem Namenskonflikt prüft die Einrichtungsperson das vorhandene Issue vor einer bewussten Zuordnung. Der erneute Abgleich zeigt bereits vorhandene Objekte und die verbliebenen Abweichungen. Bei einem abgebrochenen Apply kann der Lauf aus demselben Checkout erneut gestartet werden. Ein als verwaist bestätigter Setup-Lock liegt unter `.bakami/github-setup.lock`.

`Status` enthält `Backlog`, `Ready`, `In Progress`, `Review`, `Blocked`, `Needs PO` und `Done`. `Priority` enthält `High`, `Normal` und `Low`. Das Setup fragt Feld- und Options-IDs von GitHub ab und schreibt sie atomisch in `workflow/github.json`. Die voreingestellte Statusoption `Todo` wird ausschließlich im leeren Project mit unveränderter Standardoptionsliste ausgetauscht. Existierende passende Options-IDs bleiben bei der Ergänzung erhalten. Bei abweichenden zusätzlichen Optionen sind deren Belegungen vor einer bewussten Migration zu prüfen. Bereits gesetzte Werte aktiver Karten bleiben bei wiederholter Einrichtung erhalten. [Project-Schema](https://docs.github.com/en/graphql/reference/projects), [Issue-Abhängigkeiten](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies).

## Project-Ansichten und Automationen

| Ansicht | Konfiguration |
|---|---|
| Überblick | Board mit `Status` als Spaltenfeld und den Issues des Repositorys |
| Nächste Arbeit | Offene `Ready`-Issues, aufsteigend nach `Priority` in der Reihenfolge High, Normal, Low |
| PO | Offene `Needs PO`- und `Blocked`-Issues mit Zugriff auf die zugehörigen Issue- und PR-Links |

Eine externe Voraussetzung steht mit Grund, zuständiger Stelle und nächster Aktion im `Blocked`-Issue. Eine fachliche Auswahl steht im `Needs PO`-Issue. Entscheidungsantworten sowie dauerhaft zugängliche Ergebnisverweise bleiben im jeweiligen Issue und am zugehörigen PR. Beim Anlegen einer Ansicht unterstützt die REST-API Spaltenfeld und Sortierung. Der Live-Aufruf für das persönliche Project verwendet den Kontologin `Aegvitas` im Pfad `users/{user_id}`. Falls der Dry-Run an einer bestehenden Ansicht eine Abweichung meldet, öffne die Registerkarte im Project, wähle für **Überblick** `Column field → Status` und für **Nächste Arbeit** `Sort by → Priority → aufsteigend` und speichere die Ansicht. [REST Project Views](https://docs.github.com/en/rest/projects/views), [Project-Ansichten anpassen](https://docs.github.com/en/issues/planning-and-tracking-with-projects/customizing-views-in-your-project/managing-your-views).

Öffne im Project-Menü `… → Workflows`. Unter `Statuses → Sync with issue status` muss der Schalter aus sein. Prüfe `Auto-close issue`, `Item closed`, `Item added to project`, `Pull request linked to issue` und `Pull request merged` und deaktiviere diese Workflows für das Bakami-Project. Die Project-API liefert den aktiven Zustand eingebauter Workflows. Der Schalter für die Status-Synchronisierung wird in der Oberfläche geprüft und einmalig unter `status_sync_audit` mit Project-ID, `off: true` und Prüftag dokumentiert. Für Project 6 wurde der Schalter am 11. Dezember 2026 geprüft. Nach Änderungen an Workflow-Einstellungen ist der Abgleich erneut auszuführen. Die Automatik für die Aufnahme von Sub-Issues darf aktiv bleiben. Sie vergibt keinen technischen Status. [Eingebaute Project-Automationen](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-built-in-automations).

## Rechte und Integrationspfad

| Vorgang | Nötiger Zugriff |
|---|---|
| Dry-Run | Repository-Metadaten, Issues, Labels, Milestones, Regeln und Projects lesen. Die Abfrage der Actions-Einstellungen kann Administrationsleserechte benötigen. |
| Einrichten | Project schreiben und mit dem Repository verknüpfen, Issues samt Abhängigkeiten schreiben und Repo-Metadaten wie Labels und Milestones pflegen. Rulesets benötigen nötigenfalls separate Repository-Administration. |
| Controller | GitHub Project schreiben, Repository-Inhalte lesen, autorisierte Arbeitsbranches schreiben, Issues und Pull Requests pflegen. |
| Autorisierter Integrationsschritt | Commit-Status schreiben, den passenden PR unter geltenden Branchregeln mergen und das vollständig verifizierte Issue schließen. Benötigte native Genehmigungen kommen von einer getrennten zugelassenen GitHub-Identität. |

Der Dry-Run meldet die aktiven Rulesets für die Integrationsbranch sowie die Pflichtchecks `bakami/build-test`, `bakami/review` und `bakami/evidence`, soweit diese serverseitig auffindbar sind. Bestehende Regeln gelten zusätzlich. Details zur einmaligen Anlage des vorgesehenen Rulesets und zum Mergepfad stehen in [Integrationsschutz](schutz.md). Laufzeitrechte und Einrichtungsrechte sind getrennt zu vergeben. Das Actions-`GITHUB_TOKEN` hat Repositorybezug. Projectzugriff und die tatsächliche Identitäts- und Event-Kette werden separat geprüft, bevor ein Actions-Start eingerichtet wird. Im Standardbetrieb läuft der Executor lokal auf Windows, auch bei deaktivierten Actions. Eine echte GitHub-Statusmeldung stammt aus einem abgeschlossenen, commitgebundenen Prüfschritt. [GitHub Actions Token](https://docs.github.com/en/actions/concepts/security/github_token), [Commit-Status](https://docs.github.com/en/rest/commits/statuses), [Rulesets](https://docs.github.com/en/rest/repos/rules).
