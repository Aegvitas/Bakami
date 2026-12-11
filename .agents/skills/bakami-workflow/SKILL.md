---
name: bakami-workflow
description: Ein freigegebenes Bakami-Paket aus GitHub Projects seriell auswählen, bis zur technischen Integration begleiten und nach Unterbrechung fortsetzen.
---

Lies die genehmigte AGENTS.md, bei Start und Befugnisfragen docs/betrieb.md. Nutze das konkrete Issue, den aktuellen Git- und Projectstand und den Checkpoint des Controllers. Die Befehle und die Executorbindung stehen in docs/executor.md.

1. Im Einrichtungsmodus ausschließlich das Setup ausführen. Für einen autorisierten Lauf zuerst Repo, Branches, fremde aktive Arbeit, Limits und den Ausgang laufender Schreibvorgänge abgleichen. Einen bestätigten Merge nur nachpflegen.
2. Unter den priorisierten Ready-Issues ein unabhängiges, ausführbares Paket wählen. Profil, vorhandene IDs, beobachtbare Kriterien und echte externe Voraussetzungen prüfen. Native Vorgänger müssen sachlich abgeschlossen sein. Ein eindeutiges kleines Issue genügt als Plan.
3. Eine zusammenhängende Änderung isoliert erstellen. Für verändertes Verhalten den beobachtbaren Fehler und danach die Korrektur belegen. Die passenden Nachweise mit bakami-evidence bestimmen und auswerten.
4. Eine getrennte Ausführung mit frischem Kontext beauftragen. Übergebe exakt Issue/Kriterien, Vertragsreferenzen, tatsächliche Base/Head, Diff und Ergebnisse. Keine Implementierungschronik. Findings technisch verifizieren, im gleichen Paket korrigieren und die betroffenen Nachweise und den Review erneuern.
5. Nur im genehmigten Befugnisrahmen integrieren. Serverseitige Regeln erfüllen, Merge und Commit nachlesen, Ergebnis/Restumfang und Checkpoint aktualisieren. Erst anschließend die nächste Aufgabe wählen.

Ausgabe ist ein bestätigter Ergebnislink, ein konkret auflösbarer Blocker oder eine gebündelte PO-Entscheidung. Bei Ausfall des Controllers Checkpoint und GitHub lesen, ausstehende beabsichtigte Änderungen als Journal sichern und später abgleichen. Ohne unabhängige Ausführung bleibt das Reviewgate offen. Eine Betriebsfreigabe erfordert einen eigenen Sitzungsstart.
