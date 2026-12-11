# Workflowprobe am isolierten Simulationsprofil

[Issue #1](https://github.com/Aegvitas/Bakami/issues/1) erprobt die Einrichtungs- und Reviewkette mit BK-B20-013 und BK-B22-003. Der simulierte Ausgabeschritt ist auf eine Einheit begrenzt, Beobachtungen laufen im Test nach 10 ms ab. Es gab keine Verbindung zu Produktcode oder Geräten.

| Schritt | Beobachtetes Ergebnis |
|---|---|
| Isolierter Branch/PR | [PR #2](https://github.com/Aegvitas/Bakami/pull/2) zielte auf `probe/basis` am Commit `563f78167c0aceff64df99498ab8d93ff91842ac`. |
| Erster Stand | Die zwei vorhandenen Starttests bestanden. Für eine bereits laufende Aktion ergab `decide(11,10,True)` fälschlich `allowed, fresh-observation`. [Review am ersten Head](https://github.com/Aegvitas/Bakami/pull/2#pullrequestreview-6296388672) |
| Korrektur | Der geänderte Head `0f6fd6bcd821616b345e76cbcd6e1fb513e9be68` begrenzt die Ausgabe auf 0 oder 1, neutralisiert bei Ablauf und protokolliert Profil, Entscheidung und Grund. |
| Nachprüfung | Frischer Checkout unter Windows, Python 3.12.14. Vier Tests bestanden, sämtliche Kriterien in #1 für `sim-probe/1` abgedeckt. Getrennter Reviewer prüfte Diff, Base, Head und die lokalen Blob-IDs. [Fallbericht](https://github.com/Aegvitas/Bakami/pull/2#issuecomment-7616401803) · [Nachreview](https://github.com/Aegvitas/Bakami/pull/2#pullrequestreview-6296405260) |
| Integration | Drei lokale Statusmeldungen am geprüften Head mit Berichtlink. Merge mit erwartetem Head. Bestätigter Commit `26a97ebe4f2757d4afae12031bcec39ac5d32719` auf der isolierten Zielbranch. Danach Issue explizit geschlossen und Zustand `COMPLETED` zurückgelesen. |

Der Versuch wurde während der Einrichtung mit GitHub-Werkzeugen und getrennten Agentenausführungen gesteuert. Die Regressionsprüfungen des gelieferten Controllers sind ein eigener Nachweis. Die Probe belegt weder Produktfreigabe noch einen unbeaufsichtigten Produktlauf.

## Einrichtung auf GitHub

Nach bestätigtem CLI-Zugang wurde das neue persönliche Project #6 mit dem Repository verknüpft. Die Erstinstallation wurde nach einer abgewiesenen View-Anfrage fortgesetzt. Die Felder bestanden bereits und konnten wiederverwendet werden. Ein erneuter Bestandsabgleich fand die sechs bereits angelegten Issues #3–#8 und ihre sieben nativen Abhängigkeiten. Die drei Ansichten lassen sich direkt öffnen. [Überblick](https://github.com/users/Aegvitas/projects/6/views/3) · [Nächste Arbeit](https://github.com/users/Aegvitas/projects/6/views/2) · [PO](https://github.com/users/Aegvitas/projects/6/views/4)

In der Project-Oberfläche wurde die ausgeschaltete Synchronisierung mit nativen Issue-Status geprüft. Die GraphQL-Rücklesung bestätigte fünf ausgeschaltete automatische Status- oder Schließregeln. Nur das Hinzufügen von Sub-Issues blieb aktiv. Das Ruleset auf main wurde einschließlich seiner drei Kontexte und der leeren Bypass-Liste zurückgelesen. [Integrationsschutz](../schutz.md)

Ein per authentifiziertem Git-Push und GitHub-Connector angelegter Einrichtungs-PR startete die Windows-Prüfung tatsächlich. Der erste Lauf war erfolgreich. Prüfergebnisse zu späteren Änderungen sind am jeweiligen PR-Head veröffentlicht. [Erster Actions-Lauf](https://github.com/Aegvitas/Bakami/actions/runs/48759806351) · [Einrichtungs-PR](https://github.com/Aegvitas/Bakami/pull/9)
