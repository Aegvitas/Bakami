# Nachweise je Teilziel und Profil

Eine Zeile in [traceability.csv](../requirements/traceability.csv) verbindet eine vorhandene ID, Teilziel und Beleg. Für mehrere Profile, Ebenen oder Testfälle eigene Zeilen führen. Eine spätere Prüfung darf den historischen Beleg ergänzen. Für Teilziele den verbleibenden Umfang ausdrücklich festhalten. Der Quellsnapshot bleibt die Referenz für alle noch unbearbeiteten Anforderungen.

Ein kleines JSON-Manifest enthält Issue, PR, vollständige Base-/Head-SHA, Hash der Akzeptanzkriterien, Liste der IDs und Teilziele, Prüfebene, exakte Befehle, Exitcodes, Fallnamen, Erwartung und Beobachtung je Kriterium, Profil-ID und -Version, bekannte Grenzen, Ergebnis und Bericht-URI. Je nach Prüfung kommen Build, Daten-/Modellhash, Board, Firmware-/HID-Descriptorhash, Szenariostart und Messzeit hinzu. Ein fachlich freigegebenes Profil braucht zusätzlich PO-Entscheidung, Zeitpunkt und freigegebenen Umfang. Ein Blocker hält ausstehende Voraussetzungen und nächste Aktion fest.

Die CSV enthält bei geprüften Zeilen den SHA-256 der Manifestbytes. Das Manifest entsteht nach dem geprüften Commit zunächst als PR-Bericht oder in einer vorhandenen dauerhaften Ablage. Verlinkung per eigenem geprüften Folge-PR oder Snapshot aufnehmen, um zirkuläre Selbstreferenzen zu vermeiden. Große Aufnahmen bleiben lokal oder in der zulässigen Ablage mit Zugriff, Prüfsummen und vereinbarter Aufbewahrung. Im öffentlichen Repository nur zur Veröffentlichung bestimmte kleine Ergebnisse hinterlegen. Vor der Bereinigung eines Artefakts dauerhaften Nachweis und Lesbarkeit prüfen.

| Testebene | Belastbare Aussage | Typische Grenze |
|---|---|---|
| deterministisch | Regel, Zustand, Frist oder Budget im benannten Fall | Eingabesensoren gesondert prüfen |
| daten | Reales Format, Uhrbezug, Zuordnung und Qualitätsflags | Zulässigkeit für Training separat ausweisen |
| replay | Vorhersage auf festgehaltener Sequenz | Die Folgeframes reagieren auf die aufgezeichnete Historie |
| simulation | Eigene Aktion verändert die simulierte Folgewelt | Hardware und Client bleiben offen |
| hardware | Prüf-App empfängt die gemessenen Reports, Stopps funktionieren am benannten Board | Sichtbare Spielwirkung bleibt offen |
| forever | Geschlossene Aufgabe im benannten autorisierten Profil | Andere Builds, Klassen und UI-Profile bleiben offen |

`ACCEPTED`, `REPORT_TRANSMITTED` und `EFFECT_VERIFIED` als einzelne Ereignisse erfassen. Eine ausgesetzte Prüfung bleibt offen. Negative Fälle wie ein erwarteter Stopp brauchen eigene Erfolgskriterien. Laufzeit nach Risiko neu messen, vorgeschlagene Fristen bleiben bis dahin Entwurfswerte.
