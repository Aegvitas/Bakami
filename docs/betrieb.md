# Betrieb des Entwicklungsworkflows

Einrichtung und Produktbetrieb haben getrennte Startpunkte. Das Zielrepository ist `Aegvitas/Bakami`, Integrationsbranch `main`. Pro autorisiertem Paket sind Branch `work/<Issue>-<Kurzname>`, ein PR, ein Windows-Executor und ein unabhängiger Review vorgesehen. Es gibt keinen Zeitplan. [Start und Wiederaufnahme](executor.md) · [GitHub-Einrichtung](github.md)

| Entscheidung | Zuständigkeit | Ergebnis |
|---|---|---|
| Umsetzung, Reihenfolge im Ziel, Paketgröße, Tests, lokale Refactorings, Diagnose und technische Integration | KI | Issue, geprüfter PR, bei bleibendem Vertrag kurzes ADR |
| Ziel und Priorität, fachlicher Widerspruch, verringerte Abnahme, neuer Betriebsumfang, Kosten über Budget | PO | Eine Empfehlung, bis zu zwei Alternativen mit Folgen und benötigtem Termin im selben Entscheidungsissue |
| Berechtigungen, zugeordneter Windows-Executor, exaktes Board, autorisierte interaktive Sitzung und eigene Demonstrationen | Zuständige Person bzw. Infrastruktur | Konkreter Zugang oder Datennachweis, Umfang und Ablauf im Issue |

**Befugnis.** Die Einrichtung umfasst die sechs Initialentwürfe, native Abhängigkeiten, Project, Vorlagen und CI der Workflowdateien. Ein später ausdrücklich gestarteter Lauf darf die vereinbarten Quelländerungen in einem isolierten Branch, Tests, eigenen PR, commitgebundene Berichte, Integration nach Gates sowie technische Status-/Issuepflege ausführen. Keine Produktänderungen außerhalb des priorisierten Ziels, eigenmächtige Kosten, Schutzänderung, zusätzliche Runner oder implizite Betriebsfreigabe. Neue langfristige Verträge erhalten ein [ADR](adr/README.md).

| Project-Status | Eintritt und nächster Übergang |
|---|---|
| Backlog | Aufgenommen. Technik prüft Scope, Kriterien, externe Voraussetzungen, native Vorgänger und Priorität. |
| Ready | Von Ziel und Budget umfasst, Profil benannt und drei bis fünf prüfbare Kriterien mit Nachweispfad. Voraussetzungen bestätigt. |
| In Progress | Ein exklusiver Controller übernimmt dieses Issue, schreibt Checkpoint und eine aktualisierbare Laufmeldung. |
| Review | Diff und Belege liegen vor. Findings führen in denselben Arbeitszyklus zurück. |
| Blocked | Ursache, betroffene IDs, letzte Belege, tatsächlich versuchte Hypothesen, Verantwortlicher und nächste Auflösungsaktion eingetragen. Unabhängige Ready-Arbeit darf folgen. |
| Needs PO | Echte fachliche Entscheidung gebündelt. Antwort im Issue dokumentieren und betroffene Verträge aktualisieren. |
| Done | Vereinbarter Paketumfang belegt, alle nötigen Checks erfolgreich, wesentliche Findings geschlossen und Merge einschließlich SHA bestätigt. |

Ein hoher Prioritätswert allein erfüllt keine Abhängigkeit. Ein Blocker nach drei unterschiedlichen erfolglosen Reparaturhypothesen oder erreichtem Budget führt zu einem neuen Abgleich. Ein weiterer Aufruf derselben Hypothese zählt nicht als Fortschritt. Vorgeschlagene Obergrenzen pro Start sind drei Pakete, 120 Minuten und drei Diagnosezyklen pro Paket. Modell- und Verbrauchsgrenzen stehen in der freigegebenen Laufkonfiguration. Neue kostenpflichtige Dienste und Trainingsbudgets erfordern PO-Freigabe.

**Bei Unterbrechung.** Zuerst Lock und Prozesszustand, dann Checkpoint, tatsächlichen Branch, PR, aktuellen Head, Integrationsbasis, geänderte Kriterien, Merge und Issuezustand prüfen. Noch ungeklärte Schreibvorgänge gegen GitHub zurücklesen. Eine bereits integrierte Änderung verlangt nur die fehlende Statuspflege. Bei fehlendem Schreibzugriff den beabsichtigten Übergang mit Objekt-ID, erwarteter Version, Zweck und nächster Aktion lokal vormerken. Vor dem Nachtragen erneut abgleichen. Fehlendes Netz erzeugt kein zweites Backlog.

**PO-Meldung.** Nur Ergebnis, echter Blocker oder Produktentscheidung. Eine Ergebnismeldung nennt Fähigkeit, Profil und Beleg. Eine Blockermeldung nennt die eine benötigte Voraussetzung und welche unabhängige Arbeit weiterläuft. Eine Entscheidungsmeldung enthält Empfehlung, Auswirkungen und Termin. Regelmäßige Polls benötigen keine Kommentare.

**Phasen und erste Pakete.** Die [sechs Issue-Entwürfe](../workflow/packages.json) sind Importvorlagen. Nach der Einrichtung sind die Issues und das Project operativ. Die Angaben aus Kapitel 10.3 gelten als Prüfaufträge am Bestand. P1 endet mit aktueller Bildbeobachtung, begrenzter Ausgabe, sichtbarer Wirkung und zuverlässigem Stopp an einer harmlosen Prüf-App. P2 erweitert eine Klasse, ein Gebiet und ein UI-Profil um Route, Interaktion, Quest, Kampf, Loot und Versorgung. P3 beginnt mit einem gemessenen Engpass und der regelbasierten Baseline. P4 erweitert Daten/Modelle/Quellen erst nach lokalem Nutzennachweis.

| Reihenfolge nach WP06 | Echte Voraussetzungen | Abnahmepunkt |
|---|---|---|
| 07 · Pico gegen Prüf-App | 05, 06, identifiziertes Board und isolierte App | Leaseablauf, Duplikat, Not-Aus, Sequenzwechsel und empfangene HID-Reports am benannten Board |
| 08 · Minimale visuelle Zustandsleser | 01, 04, Material des einen Profils | Ressourcen, Ziel, Modalität, Framealter sowie Unsicherheitsfälle nachweisbar |
| 09 · Kurze Bewegung und NPC-Interaktion | 06–08, autorisierter interaktiver Aufbau | Sichtbare Zustands-/Dialogänderung oder kontrollierter Abbruch |
| 10 · Freigegebene Botenquest | 09, verifizierte Questdaten | Annahme, Fortschritt, Wiederaufnahme und Abgabe mit begrenzten Wiederholungen |
| 11 · Basisrotation, Loot, Versorgung | 08–10, bestätigte Klassendaten | Ein Einzelkampf, verifiziertes Loot und erlaubter Einkauf in derselben Folge |
| 12 · Baseline und P3-Experiment | 11 und feste Vergleichsszenarien | Fehler und Nutzen je Profil belegt, eine messbare Hypothese ausgewählt |

Für P3 vorab Baseline, Metrik, Abbruchzeit/-kosten und Rückfallstand festlegen. Train/Test entlang ganzer Sitzungen oder Episoden trennen. Kausale Labels und kritische Profile einzeln auswerten. Daten, Modell und Profil versionieren. Persönlichen Stil ausschließlich aus geeigneten eigenen Demonstrationen ableiten und getrennt prüfen.

**Verbleibender PO-Entscheid.** Vor dem ersten Produktlauf priorisiertes Ziel, Ausführungsbudget und erlaubten Betriebsumfang festlegen. Empfehlung ist die Prüfung der Quellen und des Recorderexports auf P1-Ebene mit gesperrter Produktausgabe. Eine Hardware-/Forever-Freigabe kann später für ein exakt benanntes Profil erfolgen. Bis dahin reichen Daten-, Replay- und Simulatorarbeiten entsprechend ihrer Abhängigkeiten.
