# Bakami – System- und Umsetzungskonzept

**Version:** 1.0 – Architektur- und Umsetzungsentwurf  
**Stand:** 11. Dezember 2026  
**Grundlage:** Gesamtanforderungskatalog Version 3.1 vom 11. Dezember 2026 und beigefügter Masterprompt  
**Zielumgebung:** World of Warcraft: Forever in isolierten Simulationen, Replays und ausdrücklich autorisierten Testumgebungen  
**Status:** Spezifikation. Keine Behauptung über implementierte Funktionen, gemessene Leistung oder bereits bestandene Abnahmen.

## Leseführung und Aussagekraft

Dieses Konzept führt den beigefügten Masterprompt aus. Die beiden bereitgestellten Markdown-Dateien wurden inhaltlich ausgewertet. Recorder-Quellcode, reale Aufzeichnungen, Pico-Firmware, konkrete Forever-Builds und eine ausführbare Testumgebung lagen nicht vor. Die im Katalog genannten Recorder-Funktionen werden deshalb als Integrationsvorgabe behandelt und vor der Implementierung am tatsächlichen Bestand geprüft.

Die Quellenangaben im Anhang belegen technische Eigenschaften und Lernverfahren. Architekturentscheidungen, Grenzwerte und Abnahmeschwellen in diesem Dokument sind Vorschläge für Bakami. Sie sind keine aus Fremdprojekten übernommenen Leistungsversprechen. Spielmechaniken, Zahlenwerte und Forever-Besonderheiten bleiben an einen verifizierten Build gebunden.

Der Katalog enthält **568 Anforderungspunkte in A1–A8 und B01–B22: 86 technische und 482 fachliche**, zusätzlich vier einleitende Leitprinzipien. Einige Punkte enthalten mehrere Teilanforderungen. Diese Anzahl ist daher weder die Anzahl atomarer Testfälle noch ein Umfang bereits implementierter Fähigkeiten. Die ergänzende CSV übernimmt alle 572 Punkte mit Quellzeile und eingefrorener Kennung. Kapitel 9 definiert die Testfamilien; Kapitel 10 den Weg zur Umsetzung.

**Für den Projektstart zuerst lesen:** Kapitel 1, 2.3–2.6, 8, 9.1 und 10. Das gesamte Dokument ist die Architekturreferenz. Issues verlinken nur den jeweils nötigen Ausschnitt, statt das Konzept zu wiederholen.

## Inhalt

1. Executive Summary und Systemvision
2. Gesamtarchitektur und Schichtenmodell
3. Operator-UI und Steuerzentrale
4. KI-, Modell- und Lernkonzept
5. Humanisierungs-Engine und Stil-Extraktion
6. Daten- und Trainingspipelines
7. Zentrales Wissen, Modelle und Synchronisation
8. Hardware-Steuerung über Raspberry Pi Pico
9. Test-, Simulations- und Abnahmekonzept
10. Risiken und Umsetzungs-Roadmap

Anhänge: Entscheidungsregister, Datenverträge und Quellen. Die Diagramme verwenden Mermaid, damit Struktur und Rückkopplungen lesbar bleiben.

---

# 1. Executive Summary und Systemvision

## 1.1 Zielbild

Bakami soll einen Charakter innerhalb eines ausdrücklich freigegebenen Forever-Profils schrittweise entwickeln und später auch Berufe, Versorgung, Reisen und definierte Endgame-Aufgaben übernehmen. Die Bedienung erfolgt durch Bildauswertung und physische Maus-/Tastaturberichte eines Raspberry Pi Pico. Der Bediener sieht jederzeit den aktuellen Auftrag, den tatsächlich beobachteten Zustand, die nächste geplante Aktion und den Grund eines Abbruchs.

Der Kern ist ein **beobachtender und überprüfender Aufgabenautomat mit gezielten ML-Modulen**. Der Automat entscheidet anhand versionierten Spielwissens, belegter Beobachtungen und fester Regeln. Modelle erkennen visuelle Inhalte oder schlagen begrenzte taktische Aktionen vor. Nach jeder relevanten Aktion prüft Bakami deren Wirkung erneut im Bild.

Die entscheidende Qualität ist nicht die Länge einer unbeaufsichtigten Sitzung, sondern **nachweisbare Beherrschung klar abgegrenzter Fähigkeiten**. Eine Fähigkeit gilt für ein konkretes Profil aus Build, Klasse, Stufe, UI, Sprache, Gebiet und Hardware. Sie wird erst erweitert, wenn die nächste Kombination geprüft wurde.

## 1.2 Der erste nutzbare Umfang

Der erste ausführbare Meilenstein ist kleiner als eine Spielaufgabe: ein aktuelles Bild erfassen, in einer isolierten Prüf-App eine begrenzte Eingabe ausführen, ihre sichtbare Wirkung bestätigen und zuverlässig stoppen. Recorder-Zeitprüfung, Fokusverlust und manuelle Übernahme gehören bereits dazu.

Der erste **fachliche Demonstrator in Phase 2** erweitert diesen geprüften Regelkreis zu einer kleinen, wiederholbaren Schleife:

1. In einer freigegebenen Testumgebung den eigenen Zustand und die Steuerberechtigung erkennen.
2. Einen bekannten NPC oder Wegpunkt visuell finden und über eine kurze freigegebene Route erreichen.
3. Eine einfache Interaktion ausführen und ihre Wirkung bestätigen.
4. Danach einen einzelnen geeigneten Gegner mit regelbasierter Grundrotation bekämpfen.
5. Kampfende erkennen, erlaubte Beute aufnehmen, Inventardifferenz prüfen und bei Bedarf regenerieren.
6. Bei Unsicherheit Eingaben freigeben, den Fehler zeigen und kontrolliert pausieren.

Eine vollständige Questschleife kommt hinzu, sobald Navigation, Kampf, Interaktion und Fortschrittsprüfung einzeln nachgewiesen sind. Das erste Ziel umfasst weder Stufe 1–60 noch sämtliche Klassen. Es ist aber ein durchgängiger Ausschnitt, dessen Bausteine für den gesamten Katalog gebraucht werden.

## 1.3 Die zentralen Architekturentscheidungen

| Entscheidung | Ausführung | Wirkung |
|---|---|---|
| Eine lokale Anwendung als Ausgangspunkt | C#/WPF für Operator-UI, bestehende Recorder-Anbindung und lokale Orchestrierung | Vorhandene Technik bleibt nutzbar; kein Plattform-Neubau als Vorbedingung |
| Python für Offline-Training | Getrennter Trainingsprozess; exportierte Modelle an der Laufzeitschnittstelle | Training und Bedienung können unabhängig geändert werden |
| Bildschirm als Laufzeitquelle für Spielzustand | CV/OCR, kalibrierte UI-Regeln und Verlaufsschätzung | Keine Abhängigkeit von internen Spiel-APIs |
| OS-Metadaten für technische Sicherheit | Fensterfokus, Auflösung, Geräteherkunft, Zeitstempel | Technische Sicherheitsinformationen müssen nicht aus Pixeln geraten werden |
| Deterministische Fachlogik | Zustandsautomaten, priorisierte Regeln, Datenbanken, Graphsuche | Ausgaben, Inventar, Quests und Wiederholungen bleiben prüfbar |
| Begrenzte ML-Vorschläge | Erkennung, lokales Ausweichen, Kiting, Kamerakorrektur | Modelle erhalten keine unbeschränkte Tastaturkontrolle |
| Nachgelagerter Stil mit abschließender Prüfung | Stil verändert erlaubte Parameter; zusätzliche Alltagshandlungen benötigen eigene Aktionsverträge | Sicherheits- und Terminbedingungen gelten auch nach der Veränderung |
| Drei Ausführungsnachweise | Befehl angenommen, HID-Report übertragen, Spielwirkung visuell bestätigt | Ein USB-ACK wird nicht als erfolgreicher Kauf oder Questabschluss gezählt |
| Lokale Autonomie ohne Zentralserver | Freigegebenes Bundle und Journal lokal vorhanden | Netzprobleme unterbrechen weder Sicherheitslogik noch eine bereits geprüfte Fähigkeit |
| Verteiltes Lernen erst nach lokalem Nutzen | Geprüfte Datenpakete, zentrales Training, gestufte Verteilung | Infrastruktur entsteht erst für tatsächlich verfügbare Daten und Modelle |

Die Namen BrainForge oder Lynx können später Trainings- und Zentraldienste bezeichnen. Sie sind keine zwingenden zusätzlichen Produkte und keine Voraussetzung für die erste nutzbare Version.

## 1.4 Geltungsbereich und Betriebsgrenzen

Die Umgebung wird durch ein freigegebenes Testprofil bestimmt. Das Profil enthält den erwarteten Client/Build, die erlaubten Charaktere, Karten, Funktionen, Ausgaben und Betriebsarten. Unbekannte Mechaniken sind gesperrt. Die Anforderungen zu persönlichem Spielstil dienen der Wiedergabe eigener Demonstrationen und reproduzierbaren Verhaltensexperimenten innerhalb dieses Geltungsbereichs.

Der Agent liest keinen Prozessspeicher, keine internen Objektlisten, keine Lua-/Addon-Schnittstelle und keine verdeckten Serverzustände als Laufzeitbeobachtung. Statisches, zulässig verfügbares Spielwissen und Karten können genutzt werden. Ob und in welcher Form geeignete Geometrie für den konkreten Build vorliegt, ist ein eigenes Abnahmethema.

Ein Testserver darf Szenarien zurücksetzen und Soll-Zustände für Auswertung und ausdrücklich dokumentierte Reward-Berechnung bereitstellen. Solche Referenzdaten gehen ausschließlich an diese Testkomponenten. Sie werden weder beim Lernen noch beim Betrieb zu zusätzlichen Beobachtungsmerkmalen der ausführenden Policy. Der Agent erhält nur die freigegebene Bild- und technische Sicherheitsschnittstelle.

## 1.5 Präzisierungen gegenüber dem Soll-Katalog

| Katalogformulierung oder Spannungsfeld | Verbindliche Auslegung im Konzept |
|---|---|
| „Verzögerungsfrei“, „sofort“ | Kein absichtlicher Aufschub; gemessene Ende-zu-Ende-Grenzen und definierte Ausfallreaktion |
| Exakte 3D-Position und Ausrichtung | Nur für nachweislich lokalisierbare Profile; ansonsten Orts-/Stockwerkhypothesen mit Unsicherheit |
| „Ziel-ID“ vor Angriff | Interne visuelle Track-ID mit Gültigkeitsdauer; keine behauptete Server-GUID |
| Exakte HP, Ressourcen, Reichweiten | Nur bei ausreichender sichtbarer Anzeige; Balken liefern zunächst relative Schätzwerte |
| Harte Sicherheitslogik, aber ML-Fluchtrouten | Regeln entscheiden über Zulässigkeit und Grenzen; ML bewertet ausschließlich freigegebene Alternativen |
| Skripte später durch ML ersetzen | Nur für ausdrücklich ML-fähige Aufgaben; Sicherheits- und exakte Fachregeln bleiben deterministisch |
| Keine Regression | Keine festgestellte relevante Verschlechterung auf definierten Tests mit Unsicherheitsintervallen |
| Wiederholung fehlgeschlagener Quests | Abbrechen/Neuannahme nur innerhalb derselben erforderlichen Profilfreigaben |
| „Auktionshaus“ im Titel von B18 | Der Katalog spezifiziert dort vorwiegend Budget und Verkaufsweg; vollständiges Bieten/Einstellen ist noch kein definierter Use-Case |
| Dungeon-, Raid- und Gruppenbezüge | Einzelne Voraussetzungen sind enthalten; autonome Gruppenkoordination und Bossmechaniken brauchen eigene Spezifikation |
| Release-All als Not-Stopp | Stoppt eigene HID-Haltezustände; garantiert bei Verbindungsverlust weder sofortigen Spieleingang noch das Ende spielinterner Toggle-Aktionen |
| Straße/Gasthaus als sicherer Ort | Nur ein Hinweis; tatsächliche Gefahren, Patrouillen und Aktualität werden zusätzlich geprüft |

Diese Präzisierungen ändern die Originaldateien nicht. Sie machen die dortigen Ziele implementierbar und überprüfbar. Wo eine erforderliche Eigenschaft nicht beobachtbar ist, wird der Use-Case eingeschränkt oder als blockiert geführt.

---

# 2. Gesamtarchitektur und Schichtenmodell

## 2.1 Die funktionalen Schichten

```mermaid
flowchart TD
    Bild["Bildaufnahme und technische Sensoren"] --> Perzeption["Wahrnehmung mit Unsicherheit"]
    Perzeption --> Zustand["Belegter Weltzustand"]
    Wissen["Versioniertes Wissen und Profile"] --> Plan["Deterministische Aufgabenplanung"]
    Zustand --> Plan
    Modelle["Begrenzte taktische ML-Vorschläge"] --> Plan
    Plan --> Absicht["Aktion mit Vorbedingungen und Ergebnis"]
    Absicht --> Stil["Optionale Stilparameter"]
    Stil --> Gate["Abschließende Sicherheitsprüfung"]
    Alltag["Optionale Alltagshandlung"] --> Plan
    Sensoren["Fokus, Bediener, Zeitlimits"] --> Gate
    Gate --> Treiber["Simulator oder Pico-Ausführung"]
    Treiber --> Pruefung["Wirkung im neuen Bild prüfen"]
    Pruefung --> Zustand
    Pruefung --> Journal["Journal und Fehlerbelege"]
```

Wahrnehmung, Planer und Stil erzeugen Daten oder Vorschläge. Der Aktionsdispatcher allein besitzt die Ausgabeschnittstelle. Es gibt keinen zweiten Schreibweg vom Modell, vom LLM, vom UI oder vom zentralen Server zum Pico.

Die technische Sicherheitsprüfung läuft unabhängig von der UI-Aktualisierung und von der GPU-Inferenz. Zusätzlich erzwingt die Firmware Ablaufzeiten, Freigabezustand und Not-Aus. Das ist eine begrenzte Fehlerisolation, kein Beweis gegen sämtliche Ausfälle des Betriebssystems oder der USB-Verbindung.

## 2.2 Kleine physische Architektur

| Baustein | Erste Ausführung | Späterer Ausbau nur bei Bedarf |
|---|---|---|
| Operator und Orchestrierung | Eine lokale C#/WPF-Anwendung mit klaren Modulen | Gesonderter lokaler Runtime-Prozess bei nachgewiesenem Isolationsbedarf |
| Recorder | Bestehendes Projekt über Import-/Exportadapter; Originaldaten unverändert | Gemeinsame Capture-Bibliothek erst nach Bestandstest |
| Laufzeitinferenz | ONNX Runtime in C# für kompatible Modelle | Lokaler Python-Worker nur für Modelle, deren Export/Operatoren es erfordern |
| Training | Python/PyTorch als separat startbarer Offline-Job | Zentraler Trainingsworker mit Jobwarteschlange |
| Zustand und Wissen | SQLite plus unveränderliche Dateien/Manifeste | Zentral PostgreSQL und Objektspeicher für mehrere Standorte |
| Eingabe | Ein Simulatoradapter und ein Picoadapter hinter demselben Vertrag | Zweirechnerbetrieb mit lokalem Sicherheitsagenten |
| Telemetrie | Strukturierte lokale Ereignisse und kurze Fehlerclips | Asynchroner Upload freigegebener Ausschnitte |

Die konkrete SDK-Version wird anhand des vorhandenen Recorders und der tatsächlich verfügbaren Abhängigkeiten gepinnt. Eine Frameworkmigration ist kein fachlicher Meilenstein. HTTP-Dienste, Redis, Kubernetes, ein generischer Workflow-Designer und ein großes Plugin-System sind für den ersten lokalen Ablauf nicht erforderlich.

Windows Graphics Capture liefert Bildframes mit einem relativen Zeitbezug; die Aufnahmeverarbeitung soll den UI-Thread nicht mit schwerer Arbeit blockieren. Diese dokumentierten Eigenschaften stützen den vorhandenen Capture-Ansatz, ersetzen aber keinen Kompatibilitätstest des Recorders. [S01, S02] ONNX ist der bevorzugte Laufzeitweg, sofern die gewählten Modelle exportiert und numerisch sowie zeitlich geprüft werden können. [S05]

## 2.3 Weltzustand und Datenverträge

Ein Weltzustand ist kein ungeprüftes Objekt voller vermeintlich wahrer Werte. Jedes kritische Feld besitzt Beleg, Alter und Gültigkeit. Ein Wert kann beispielsweise bekannt, geschätzt, widersprüchlich oder unbekannt sein.

| Vertrag | Mindestinhalt | Beispiel einer verworfenen Verwendung |
|---|---|---|
| Observation | Frame-ID, Capturezeit, Empfangszeit, Profil-/Layoutversion, ROI, Messwert, Konfidenz, Unsicherheit | Kaufpreis aus einem bereits geschlossenen Händlerfenster |
| WorldSnapshot | Beobachtungs-IDs, Alter je Feld, Konflikte, Character/Profile-ID, lokale Zustandsrevision | „Gesund“ aus altem Frame nach einem sichtbaren Treffer |
| PoseBelief | Karte/Zone, Stockwerkhypothesen, Position falls messbar, Orientierung, Fehlerradius, Landmarken | Pfad über obere Brücke bei nicht geklärtem Stockwerk |
| TargetTrack | Temporäre Track-ID, sichtbare Merkmale, Position im Bild, letzte Sichtung, Verwechslungsrisiko | Angriff auf einen nach Verdeckung neu erschienenen gleichnamigen Gegner |
| ActionIntent | Semantisches Ziel, erlaubte Mittel, Vorbedingungen, Kostenlimit, Deadline, Erfolgskriterium, Abbruch | „Klicke x/y“ ohne Zielidentität und Ergebnisbedingung |
| ExecutionPlan | Kurze HID-Schritte, Gültigkeitsdauer, Quellenzustand, angewandte Stilparameter | Zwei Sekunden alte Klickfolge nach Öffnen eines Dialogs |
| ActionResult | SENT, ACCEPTED, REPORT_TRANSMITTED, EFFECT_VERIFIED, FAILED oder UNKNOWN; RELEASE_REQUESTED getrennt von bestätigter Übertragung; Belegframes und Ursache | Angenommene Hardwareausgabe als verifizierter Questfortschritt |
| KnowledgeFact | Build, Herkunft, Geltungsbereich, Bestätigung, Gegenbelege, Versionsnummer | Classic-Zauberrang ohne Bestätigung im Forever-Profil |

Gemeinsame IDs verbinden Beobachtung, Entscheidung, HID-Ausgabe und Ergebnis. Ein kurzer Begründungscode wie `BLOCKED_PRICE_UNCERTAIN` ist für die Auswertung wichtiger als ein frei formulierter Absatz. Freitext wird ergänzend gespeichert.

Kritische Fakten altern unterschiedlich: Fokus, Gegnerzauber und Bewegungsgefahren sehr schnell; Klassenidentität und statische Rezepte langsamer. Ein einzelner pauschaler „State ist frisch“-Schalter genügt nicht. Der jeweilige Aktionsvertrag benennt die maximal zulässigen Alter seiner Eingaben.

## 2.4 Aufgabenplanung und Fachlogik

Die oberste Ebene wählt aus freigegebenen Zielen: Quest fortsetzen, versorgen, Trainer aufsuchen, regenerieren, Rückkehr oder Sitzungsende. Sie verwendet einen kleinen hierarchischen Zustandsautomaten beziehungsweise klar begrenzte Behavior Trees. Die Auswahl erfolgt deterministisch aus Priorität, Abhängigkeiten, Risiko, Zeit und Ressourcen.

Eine konkrete Aufgabe besteht aus kleinen Fähigkeiten mit den Zuständen `READY`, `RUNNING`, `VERIFYING`, `SUCCEEDED`, `FAILED`, `UNKNOWN` und `BLOCKED`. „Unknown“ ist ein echter Zustand: keine automatische Wiederholung einer möglicherweise bereits wirksamen Transaktion.

Priorität der Entscheidung:

1. Technische Sperre, Not-Aus oder menschliche Übernahme.
2. Bereits freigegebene Schutzreaktion bei verlässlichem Zustand.
3. Abschluss beziehungsweise Klärung einer laufenden Interaktion.
4. Aktuelles fachliches Teilziel.
5. Versorgung und längerfristige Planung.
6. Optionale Stilaktionen.

Ein Schutzbefehl darf ein Profilverbot nicht übergehen. Auch „aus Gefahr fliehen“ darf bei verlorenem Fokus keine Tasten an ein anderes Fenster senden. Bei technischer Sperre wird die Eingabe beendet; eine Überlebensgarantie innerhalb des Spiels ist in diesem Zustand unmöglich.

### Beispiel: Questbelohnung auswählen

Der Automat liest Titel, Abschlusszustand, Belohnungsoptionen und Taschenplatz. Bekannte Gegenstände werden mit den versionsgebundenen Ausrüstungsregeln bewertet. Bei unbekannten oder unvollständigen Tooltips erfolgt ein weiterer gezielter Scan. Erst bei ausreichender Evidenz wählt der Automat eine erlaubte Option. Danach werden Questlog, Inventar und gegebenenfalls Erfahrung/Gold erneut geprüft.

Ein LLM darf einen unbekannten Text strukturiert aufbereiten. Es kann keine Belohnung freigeben, keine fehlenden Werte erfinden und kein Bestätigungsfenster bedienen.

## 2.5 Navigation unter rein visueller Beobachtung

**Wegfindung und Lokalisierung sind getrennte Probleme.** Ein Graph oder NavMesh kann einen Pfad zwischen bekannten Punkten bestimmen. Er verrät nicht, an welchem Punkt sich ein ausschließlich visuell beobachteter Charakter gerade befindet. Recast erzeugt Navigationsnetze aus Geometrie, Detour stellt darauf Pfadsuche und Abfragen bereit. [S04]

Die erste Navigationsstufe verwendet einen Topologiegraphen mit visuell erkennbaren Landmarken: Kreuzung, Tor, NPC-Standort, Treppenaufgang. Jede Kante besitzt erlaubte Bewegungsarten, erwartete Ansichten, ungefähre Dauer, Gefahren, Abbruchbedingungen und einen lokalen Wiedererkennungstest.

Danach kann eine metrische Navigation ergänzt werden:

1. Karte/Minimap auswerten, soweit Position und Maßstab sichtbar und kalibriert sind.
2. Landmarken und optische Bewegung über kurze Zeitfenster verfolgen.
3. Mehrere Positions- und Stockwerkhypothesen erhalten, wenn die Ansicht mehrdeutig ist.
4. Beobachtungen mit einer verifizierten statischen Karte beziehungsweise Geometrie abgleichen.
5. Bei zu hoher Unsicherheit kurz stoppen und durch einen sicheren Kameraschwenk oder Kartenblick neu lokalisieren.

Reine Zeitintegration von „W wurde zwei Sekunden gehalten“ reicht nicht: Kollisionen, Geschwindigkeitsänderungen, Latenz, Kamera und Gelände verursachen Drift. Auch ein monokulares Bild begründet ohne zusätzliche Annahmen keine eindeutige absolute 3D-Position.

Für mehrstöckige Gebäude enthält der Graph explizite Verbindungen über Treppen, Rampen, Aufzüge oder andere geprüfte Übergänge. Zwei übereinanderliegende Punkte dürfen nicht durch Projektion auf die gleiche 2D-Karte verbunden werden. Höhlen, Transportmittel und Wasser erhalten eigene Fähigkeiten.

Die lokale Navigation wählt zuerst aus wenigen begrenzten Manövern: kurzer Vorwärtsschritt, Strafe, Drehkorrektur, Stopp, eventuell geprüfter Sprung. Ein Modell kann diese Vorschläge bewerten. Der Gatekeeper prüft weiterhin Zielregion, maximale Dauer, sichtbare Gefahren und Abbruchbedingungen. „Nicht als Gefahr erkannt“ wird nicht mit „als begehbar bestätigt“ gleichgesetzt.

Ein Feststeckversuch hat ein Budget: höchstens wenige konkret konfigurierte Varianten, danach erneute Lokalisierung, Alternativroute oder Pause. Fortschritt wird anhand visueller Veränderung und Zielannäherung bewertet; reine Kamerabewegung zählt nicht als Ortsfortschritt.

## 2.6 Ausführung, Verifikation und Transaktionen

```mermaid
stateDiagram-v2
    [*] --> Pruefen
    Pruefen --> Bereit: Vorbedingungen belegt
    Pruefen --> Gesperrt: Profil oder Evidenz fehlt
    Bereit --> Ausgefuehrt: Gate und Eingabefreigabe
    Ausgefuehrt --> Verifizieren
    Verifizieren --> Erfolg: Nachbedingung belegt
    Verifizieren --> Fehler: Fehlschlag belegt
    Verifizieren --> Unklar: Wirkung nicht entscheidbar
    Fehler --> Pruefen: Erlaubter geänderter Versuch
    Unklar --> Abgleichen
    Abgleichen --> Erfolg: Wirkung nachgewiesen
    Abgleichen --> Pruefen: Wirkung ausgeschlossen
    Abgleichen --> Gesperrt: Weiterhin unklar
    Erfolg --> [*]
```

Für Kauf, Verkauf, Zerstörung, Talentvergabe, Berufswechsel und Postversand gilt ein transaktionsähnlicher Ablauf: Ausgangszustand erfassen, konkreten Gegenstand und Betrag reservieren, Freigabe prüfen, einmal auslösen, Ergebnis abgleichen. Eine Transaktions-ID verhindert eigene doppelte Auftragserteilung. Sie kann keine idempotente Semantik im Spielserver erzwingen.

Beispiel: Nach Kaufklick fehlt wegen Lag die Bestätigung. Bakami klickt nicht erneut. Es prüft Gold, Inventar, geöffnetes Fenster und gegebenenfalls eine sichtbare Fehlermeldung. Bleibt die Wirkung mehrdeutig, bleiben Transaktion, betroffene Inventarbestände und reserviertes Budget gesperrt. Abhängige Folgekäufe sind ebenfalls blockiert; davon unabhängige sichere Aufgaben können fortgesetzt werden. Ein Programmneustart hebt die Sperre nicht auf.

Gegenstandsschutz arbeitet mit sichtbarer Identität und Kontext, nicht nur mit Slotnummern. Nach Sortieren, Loot oder Transfer ändern sich Slots. Bei unklarer Bindung, Tooltip oder Menge wird der Vorgang erneut eingelesen. Buyback ist ein möglicher Recovery-Pfad, kein Ersatz für die Verkaufsfreigabe.

## 2.7 Zeit- und Leistungsbudget

Die folgenden Werte sind Startannahmen für Messungen auf einer lokalen Testmaschine, keine Zusagen:

| Schleife | Startziel | Verhalten bei Überschreitung |
|---|---|---|
| Capture | Etwa 30 Bilder/s, tatsächliche Zeitstempel verwenden | Rückstau verwerfen; Frischebudget prüfen |
| Kritische UI-/Gefahrenbeobachtung | Beispielsweise 10–30 Auswertungen/s | Betroffene reaktive Fähigkeiten sperren |
| Aufgabenplanung | Etwa 1–5 Entscheidungen/s, ereignisgesteuert ergänzen | Keine langen unkontrollierten HID-Sequenzen |
| Lokale ML-Manövervorschläge | Beispielsweise 5–15 Vorschläge/s mit ursprünglicher Ablauffrist | Abgelaufene Vorschläge verwerfen |
| Deterministischer Bewegungsregler und Ausgabegate | Beispielhaft 50 Prüfzyklen/s; frische technische und aktionsrelevante visuelle Evidenz | Keine Verlängerung ohne gültigen Auftrag und neue Prüfung |
| Operatoranzeige | Etwa 5–10 Aktualisierungen/s | Sicherheitslogik läuft unabhängig weiter |
| Eingabe- und Sicherheitslease | Siehe Kapitel 8; separat messen | Auslaufen führt zu Sperre und Release |

Aufgabenplanung, ML-Vorschlag und schneller Kontrollzyklus sind verschiedene Takte. Ein noch gültiges semantisches Manöver darf zwischen zwei ML-Vorschlägen fortgesetzt werden, wenn der Bewegungsregler mit aktuellen Beobachtungen Vorbedingungen, Gefahren, Restdauer und Steuerhoheit erneut prüft. Seine ursprüngliche Ablauffrist wird dabei nicht verlängert. Der Host darf eine Pico-Lease also nicht allein wegen eines neuen Tickzählers erneuern. Ein hängender höherstufiger Planer wird spätestens beim Ablauf seines Auftrags erkannt; ein hängender Kontrollzyklus durch das kürzere Leasebudget.

Das Ende-zu-Ende-Alter setzt sich aus Capture, Kopie, Transport, Inferenz, Planung, Queue und HID-Verarbeitung zusammen. Der Agent protokolliert diese Anteile. Eine schnelle Modellinferenz allein belegt keine schnelle Reaktion.

Bei 30 Bildern/s beträgt bereits ein idealisiertes Bildintervall rund 33 ms. Eine Reaktionsanforderung unterhalb der beobachtbaren und gemessenen Kette kann nicht durch Humanisierungsregler oder eine höhere Planertaktrate erfüllt werden.

## 2.8 Verantwortungsgrenzen der Module

| Modul | Darf | Darf nicht |
|---|---|---|
| Wahrnehmung | Beobachtungen samt Unsicherheit erzeugen | Bestellmengen oder irreversible Aktionen entscheiden |
| Weltmodell | Belege zusammenführen, Konflikte melden | Fehlende Werte als sicher ergänzen |
| Planer | Zulässige Fähigkeiten auswählen | Schutzregeln überschreiben |
| Taktikmodell | Begrenzte Manöver bewerten | Beliebige Tastenfolgen an Firmware senden |
| Stilengine | Dauer, Rhythmus, Kurve innerhalb des Budgets anpassen; zusätzliche Alltagshandlung dem Planer vorschlagen | Ziel, Betrag, Empfänger oder Sicherheitspriorität einer laufenden Aktion ändern; neue Aktion am Planer vorbeischleusen |
| Gatekeeper | Verwerfen, begrenzen, sperren, Freigabe erteilen | Widersprüchliche Beobachtungen zu Fakten erklären |
| Pico | Gültige kurzlebige Reports ausführen, Fristen prüfen | Spielzustand interpretieren |
| Verifikator | Wirkung belegen oder Unsicherheit melden | Hardwareannahme als Spielwirkung umdeuten |
| Zentraldienst | Kandidaten, Wissen und freigegebene Bundles anbieten | Eine laufende Sitzung fernsteuern oder Sicherheitsgrenzen spontan lockern |

---

# 3. Operator-UI und Steuerzentrale

## 3.1 Grundaufbau

Die Oberfläche soll innerhalb weniger Sekunden vier Fragen beantworten: **Wer steuert? Was versucht Bakami? Warum hält es an? Was muss als Nächstes geklärt werden?**

Eine feste Kopfzeile zeigt Betriebsart, Charakter-/Testprofil, aktives Bundle, Steuerhoheit, Verbindungszustand und Not-Aus. Der große mittlere Bereich zeigt das aktuelle Bild mit optionalen Erkennungsmarkierungen. Daneben stehen aktueller Auftrag, Teilaufgabe, nächste Aktion, Vorbedingungen und noch fehlende Belege. Ein unterer Ereignisbereich zeigt Entscheidungen und bestätigte Ergebnisse.

| Ansicht | Inhalt und Zweck |
|---|---|
| Live | Bildalter, erkannte Objekte, Gefahren, letzte Wirkung, Fokus und Steuerhoheit |
| Ziele und Profile | Charakter, Gebiet, Zeitlimit, Klassenregeln, Budget, freigegebene Fähigkeiten |
| Sicherheit | Aktive Sperrgründe, Geräte, Eingabezustand, technischer Watchdog, Kill-Switch |
| Trainingsprüfung | Recorder-Sitzungen, Qualitätsmasken, Tags, Vergleich von Original und Label |
| Replay | Zeitachse aus Frame, Beobachtung, Plan, HID und Ergebnis |
| Modelle und Wissen | Bundleversion, unterstützte Profile, Kandidat/Produktion, Regressionsergebnisse |
| Fortschritt | Fähigkeiten nach geplant, blockiert, implementiert, geprüft; offene Abnahmen |

Ein rotes Rechteck um ein Objekt wird nicht als Gewissheit dargestellt. Die UI unterscheidet etwa „gesehen“, „unsicher“, „veraltet“ und „bestätigt“. Konfidenz wird durch verständliche Gründe ergänzt: „Name verdeckt“, „anderes Stockwerk möglich“, „Preis uneindeutig“.

## 3.2 Zustände und Steuerhoheit

| Zustand | Eingaberecht | Übergang |
|---|---|---|
| Beobachten | Kein autonomes HID | Aufnahme und Erkennung laufen; sicherer Standard beim Start |
| Bereit | Noch kein autonomes HID | Profil, Geräte und Vorbedingungen bestanden |
| Aktiv | Kurzlebige freigegebene HID-Befehle | Expliziter Start durch Bediener |
| Pausiert | Keine neue Eingabe; eigene Haltezustände freigegeben | Reguläre Pause oder fachliche Blockade |
| Mensch steuert | Kein autonomes HID | Erkannte manuelle Eingabe oder Übernahme |
| Technisch gesperrt | Keine Eingabe; verriegelte Freigabe | Fokusverlust, stale Daten, Not-Aus, Geräte-/Protokollfehler |

Der Knopf „Fortsetzen“ löst nach manueller Übernahme zunächst einen vollständigen Abgleich aus. Er darf keine alte Klicksequenz fortführen. Für Reset, Not-Aus und Neuverbindung wird eine neue Sitzungsepoche erzeugt.

Die UI bietet drei eindeutige Aktionen: **Pause jetzt/Übernehmen**, **geordnet beenden** und **Not-Aus**. Pause jetzt gibt die Agenteneingaben frei. Nur geordnet beenden darf unter weiter gültiger Steuererlaubnis noch Schritte ausführen, etwa einen Auftrag abschließen; dafür zeigt die UI einen eigenen Übergangszustand mit Frist. Not-Aus verriegelt die Ausgabe ohne geordnetes Fertigstellen.

## 3.3 Profile und Freigaben

Ein Profil ist versioniert und wird für die Sitzung fixiert. Es enthält:

- Client-/Buildfingerprint, Sprache, UI-Layout, Auflösung und Eingabekalibrierung.
- Charakteridentität, Klasse, erlaubte Skillung, Berufe, Regionen und freigegebene Questtypen.
- Fähigkeitstabelle einschließlich vorhandener Nachweise und Sperrgründe.
- Goldreserve, Einzel- und Sitzungsbudget, geschützte Items, zulässige Empfänger.
- Zustimmungsregeln für Bindung, Questabbruch, Talentänderung und andere bedeutende Änderungen.
- Risikotoleranz für das Testszenario, Wiederholungsbudgets, Sitzungsdauer und Stopkriterien.
- Optionales Stilprofil mit eigenen Datenquellen und maximal zulässigen Veränderungen.

Ein freigegebenes Budget ersetzt wiederholte Einzelfragen innerhalb dieses Budgets. Unbekannte oder außerhalb des Profils liegende Aktionen bleiben blockiert. Ein im Livebetrieb verstellter Komfortregler darf keine Schutzgrenze verändern. Sicherheitsrelevante Profiländerungen gelten erst nach Pause, Validierung und neuem Start.

## 3.4 Stilregler

Es gibt keinen pauschalen Regler „Menschlichkeit 90 %“. Sinnvoll sind getrennte Einstellungen für Mausbewegung, Tastendauer, Kampfrhythmus, beiläufige UI-Aktionen und Pausen. Jeder Regler zeigt die tatsächlich erlaubte Wirkung im aktuellen Kontext.

Beispiel: Das ausgewählte Profil erlaubt Pausen von 2–15 Sekunden. Im Kampf zeigt die Oberfläche „Pausen gesperrt: Kampf aktiv“. Bei einer zeitkritischen Interaktion zeigt sie „Stilverkürzung: nur 60 ms Reserve“. Der Sicherheitsfilter kann eine optionale Stilaktion vollständig entfernen.

Neutrales Verhalten bleibt jederzeit auswählbar. Trainings- und Regressionstests verwenden zunächst diesen neutralen Modus; zusätzliche Läufe prüfen denselben Ablauf mit festgehaltenen Zufallsseeds und Stilparametern.

## 3.5 Fehler markieren und erklären

Ein Hotkey setzt ein Tag mit Zeitstempel und kurzem Vor-/Nachlauf. Geeignete Kategorien sind Wahrnehmungsfehler, Zielverwechslung, falsche Route, Feststecken, fehlende Wirkung, schlechte Kampfentscheidung und unerwünschter Stil.

Ein Tag ist noch kein Trainingslabel. Die Prüfansicht zeigt, ob Fokus, Timing und Inputqualität im markierten Abschnitt gültig waren. Ein bewusster menschlicher Fehler wird als negatives Beispiel beziehungsweise Recovery-Demonstration gespeichert, nicht als erwünschte Standardaktion.

Eine Fehlerkarte enthält:

| Feld | Beispiel |
|---|---|
| Auftrag | Questobjekt erreichen |
| Letzte bestätigte Beobachtung | Objekt gesehen, Annäherung möglich |
| Blockade | Keine bestätigte Positionsänderung nach zwei Manövern |
| Ursache | Wahrscheinlich Blockade; Stockwerk weiterhin unklar |
| Automatisch versucht | Strafe links, erneuter Landmarkenscan |
| Benötigter nächster Schritt | Route annotieren oder gültigen Treppenzugang demonstrieren |
| Evidence | Replayausschnitt, Beobachtungs-/Aktions-IDs, Profilversion |

## 3.6 Metriken für den Bediener

Die Startseite zeigt den letzten verifizierten Meilenstein, den aktuellen Blocker, die nächste Abnahme und den Anteil getesteter Profile. Tageszahlen wie Erfahrung oder Gold sind nachgeordnet.

Fähigkeiten erhalten eigene Erfolgsraten und Fehlergründe. Ein allgemeines „KI ist 93 % gut“ ist nicht hilfreich. Eine Karte „Händlerkauf: 48/50 verifiziert; zwei sichere Pausen wegen unlesbarem Preis; keine unfreigegebene Ausgabe“ liefert dagegen eine brauchbare Aussage.

Das Beispiel ist ein Anzeigeformat, kein gemessenes Bakami-Ergebnis. Sowohl im UI als auch in Berichten bleiben Demonstrationsdaten deutlich gekennzeichnet.

---

# 4. KI-, Modell- und Lernkonzept

## 4.1 Ein Zustandsmodell mit begrenzten lernenden Fähigkeiten

Bakami erhält keine einzelne Policy, die beliebige Bildschirmbilder unmittelbar in beliebige Tastendrücke umsetzt. Die Laufzeit besteht aus visuellen Sensoren, einem expliziten Zustandsmodell, deterministischer Aufgabenplanung und einzeln freigegebenen lernenden Fähigkeiten. Die entscheidende Trennung ist die zwischen **Beobachtung**, **Interpretation**, **Aktionsvorschlag**, **Erlaubnis** und **verifiziertem Ergebnis**.

Ein Wahrnehmungswert wird mindestens als `value`, `observed_at`, `valid_until`, `confidence`, `source_region`, `model_version` und `quality_flags` geführt. `unknown` ist ein eigener Zustand. Eine nicht lesbare Goldanzeige wird weder zu null noch zum letzten unbegrenzt gültigen Betrag; eine nicht sichtbare Patrouille gilt nicht als nachgewiesene Abwesenheit. Abgeleitete Werte tragen zusätzlich die IDs ihrer Eingangsevidenz. Für entscheidungsrelevante Werte gelten unterschiedliche Gültigkeitsdauern: Ein Questtitel kann länger gelten als ein gegnerischer Zauberbalken.

Die meisten Regeln verbrauchen solche Zustandswerte. Sie erhalten keine unkontrollierten Texte oder unstrukturierten Modellausgaben. Regeln für Budget, geschützte Gegenstände, Talentvoraussetzungen, Transaktionsstatus, Wiederholungsgrenzen, Abbruch und Steuerungsbesitz bleiben deterministisch. ML darf eine zulässige Option vorschlagen, aber keine neue Berechtigung erfinden. Das erfüllt A2 und A8 sowie die Kontrollgrenzen aus B20–B22.

## 4.2 Konkrete Modellfamilien und ihre Verträge

| Aufgabe | Startlösung | Lernendes Ausbauverfahren | Ausgabe und Grenze | Wesentliche Messgröße |
|---|---|---|---|---|
| Lebens-/Ressourcenbalken, feste HUD-Symbole | Kalibrierte Bildbereiche, Farbe/Form, zeitliche Plausibilität | Kleiner Klassifikator bei nachgewiesenem Mehrwert | Wert oder Intervall, Qualität, Zeitstempel | Fehler an kritischen Schwellen, nicht nur mittlerer Pixelabstand |
| Text, Namen, Questzähler, Preise, Tooltips | OCR auf bekannten Bildbereichen plus feldspezifischer Parser | Feinabstimmung eines PP-OCR-Modells auf DE/EN-Spielschrift | Text, Position, Konfidenz, Parse-Status | Exakter Feldtreffer, insbesondere Ziffern und Einheiten |
| NPCs, Gegner, Ressourcen, Objekte | Kleiner vortrainierter Detektor, auf eigene Klassen angepasst | RT-DETR-R18 oder eine andere im lokalen Benchmark überlegene kleine Variante | Bildbox, Klasse, lokale Track-ID | Recall relevanter Klassen und Fehlzielrate |
| Laufweg und sichtbare Gefahren | Markierter, enger Routenkorridor; konservative sichtbare Merkmale | Kleine semantische Segmentierung, z. B. U-Net mit leichtem Encoder [M13] | Pixelmasken für sichtbar begehbar, Gefahr, unbekannt | Übersehene Gefahrenflächen und Ausführungserfolg |
| Lokales Umgehen und Kamera | Begrenzte sichere Bewegungsprimitive als Baseline | Behavior Cloning mit kleinem CNN plus GRU oder MLP über Zustandsmerkmale | Eine erlaubte, zeitlich begrenzte Bewegungsoption | Ankunft ohne Kollision/Absturz, Eingriffe, Laufzeit |
| Taktik bei Adds, Kiting, Rückzug | Deterministische Grundrotation und Prioritätsregeln | Behavior Cloning einer Optionswahl; später auf engem Szenario RL | Wahl zwischen vorher definierten Taktikoptionen | Überleben, Zielerfüllung, unzulässige Vorschläge |
| Persönliche Eingabeform | Neutrales reproduzierbares Profil | Empirische bedingte Verteilungen und reale Trajektorienvorlagen | Dauer/Verlauf innerhalb des zugelassenen Budgets | Trefferquote, Endpunktfehler, Verteilungsabstand |
| Unbekannte Questtexte | Datenbankabfrage, bei Fehlen gezielte Prüfung | Optionales LLM zur strukturierten Extraktion | Unbestätigter Wissenskandidat mit Fundstelle | Sachliche Korrektheit nach Prüfung, Enthaltungsrate |

PaddleOCR stellt trainierbare Texterkennungsbausteine bereit; das offizielle RT-DETR-Projekt bietet unter anderem kleinere R18-Varianten und Export-/Deploymentwege. Das begründet ihre Auswahl als Kandidaten. Veröffentlichte Dokument- oder COCO-Benchmarks werden ausdrücklich nicht als Beleg für WoW-Schrift, Spielmodelle oder die lokale Framerate übernommen. Die tatsächliche Auswahl erfolgt anhand eines kleinen, versionierten Bakami-Vergleichsdatensatzes. [M01][M02]

Bei kleinen HUD-Regionen ist häufiger, günstiger Sensorbetrieb sinnvoll; Weltobjekterkennung darf langsamer laufen. Ein gemeinsames Budget umfasst Capture, Vorverarbeitung, Kopie CPU/GPU, Inferenz, Zustandsfusion und Verifikation. Eine volle GPU-Warteschlange darf keine alten Aktionsentscheidungen erzeugen: Bevorzugt wird das jüngste geeignete Bild; überholte Ergebnisse werden verworfen. Ein Experiment darf deshalb nicht allein mit Modell-FPS bestehen.

## 4.3 Deterministische Fachlogik als tragender Kern

| Bereich | Konkreter Mechanismus | Verifikation und Fehlergrenze |
|---|---|---|
| Quests | Gerichteter Abhängigkeitsgraph aus Voraussetzungen, Teilzielen, Übergängen und Folgequests; ausführbare Knoten erhalten eine feste Priorität aus Zielrelevanz, Stufe und Wegkosten | Nach Annahme, Kill, Objektkontakt und Abgabe sichtbaren Queststatus prüfen; ein fehlender Fortschritt löst Ursachenprüfung aus |
| Navigation | Dijkstra/A* auf freigegebenem Wegpunktgraph oder registriertem NavMesh; gewichtete Kosten für Zeit, Umweg und belegtes Risiko | Verbotene und unbestätigte Übergänge werden entfernt, nicht bloß teuer; Etagenwechsel nur über bestätigte Verbindungen |
| Rotation | Prioritätsliste mit Voraussetzungen für Klasse, Rang, Haltung, Ziel, Ressourcen, GCD und Cooldown; Interrupts und Defensivaktionen besitzen explizite Vorrang-/Fristregeln | Sichtbaren Zauberstart/-erfolg und Zustandswechsel prüfen; keine Wiederholung allein aufgrund einer ausbleibenden HID-Fehlermeldung |
| Inventar/Ausrüstung | Geprüfte Tooltip-Felder, harte Trage-/Bindungs-/Schutzregeln und profilgebundene Stat-Weights; Waffenkombinationen und Sets gemeinsam bewerten | Unvollständige relevante Werte sperren die bindende Entscheidung; nach Austausch Slot und Inventar prüfen |
| Berufe/Herstellung | Materialbedarf als Stücklisten-DAG mit Beständen, Rezeptvoraussetzungen, Werkzeugen, Stationen und exakter Auftragsmenge | Verbrauch, Produktzugang und Fertigkeitsfortschritt gegen Auftrag prüfen; unterbrochene Produktion neu bilanzieren |
| Gold/Handel | Ganzzahlige kleinste Währungseinheit; freie Mittel = bestätigtes Guthaben minus Reserve minus vorgemerkte Ausgaben; Limits pro Aktion und Sitzung | Preis/Einheit/Menge/Empfänger vor dem Abschluss erneut lesen; unklarer Ausgang sperrt Wiederholung |
| Reise/Versorgung | Zustandsautomaten für Warten, Einsteigen, Fahrt, Ankunft sowie Bestandsregeln für Nahrung, Reparatur und Reagenzien | Transportzustand, Landung, Zielort, Kosten und Bestand nach der Aktion bestätigen |

Beispiel: Ein Händlerkauf reserviert lokal den geprüften Gesamtpreis und erhält einen Transaktionsschlüssel. Nach Ausgabe des Klicks wechselt er in `awaiting_verification`. Sind Gold- und Inventardifferenz eindeutig, wird er als bestätigt gebucht. Bei Lag bleibt er `unknown`; der Planer darf den Kauf nicht erneut senden oder die Reserve für einen anderen Kauf verwenden. Erst ein neuer, konsistenter Scan löst den Zustand auf. Diese lokale Buchführung schafft keine atomare Transaktion mit dem Spielserver. Sie verhindert, dass Bakami Unsicherheit mit einer weiteren Ausgabe beantwortet.

Taktisches ML wählt beispielsweise „Distanz herstellen“, „ein Add kontrollieren“ oder „auf erlaubter Route zurückziehen“. Welche Fähigkeit dabei verfügbar ist, ob Ressourcen/GCD passen und ob ein kontrolliertes Ziel geschützt werden muss, entscheidet weiterhin das Regelpaket. „ML-Taktik“ rechtfertigt keinen zweiten, widersprüchlichen Rotationsplaner.

## 4.4 Navigation braucht eine verankerte Position

Ein Detektor liefert keine metergenauen Weltkoordinaten. Auch eine geschätzte Tiefenkarte beweist weder einen tragfähigen Boden noch die richtige Höhlenetage. Die Anforderungen B01 und B03 werden deshalb zunächst durch **lokalisierbare, freigegebene Routensegmente** erfüllt: bekannte Kartenanker, visuelle Landmarken, Minimap-Ausrichtung und ein gespeicherter topologischer Graph. Position und Blickrichtung werden als Schätzung mit Unsicherheit geführt; oberirdische und unterirdische Knoten besitzen getrennte Ebenen.

Ein vorhandenes NavMesh kann erst verwendet werden, nachdem Build, Koordinatenrahmen, Maßstab, Ebenen und visuelle Positionszuordnung geprüft sind. Ohne diese Verbindung ist A* auf einem geometrisch korrekten Mesh praktisch wirkungslos. Für ein erstes Szenario genügen wenige manuell geprüfte Landmarken und sichere Korridore. Kann Bakami nicht zwischen zwei Stockwerken unterscheiden, werden neue Laufbefehle gesperrt und eine begrenzte Relokalisierung versucht. Diese endet nach einer festen Anzahl Versuche in einer prüfbaren Blockermeldung.

Analog bedeutet eine `target_track_id` nur „dieselbe im Video verfolgte Instanz innerhalb dieser Beobachtungsphase“. Sie ist keine geheime Spiel-GUID. Vor einem Angriff werden aktuelle Zielanzeige, erwarteter Name, Lage und weitere sichtbare Merkmale verglichen. Reicht das bei zwei gleichnamigen Gegnern nicht aus, ist die Identität nicht bestätigt. Dafür wird kein nicht erlaubter Zugriff auf Spielspeicher oder Addon-Daten ergänzt.

## 4.5 Lernen in einer überprüfbaren Reihenfolge

**Schritt 1: Auswertbare Baseline.** Zuerst werden Testdaten, ein einfacher visueller Zustand und deterministische Aktionsprimitive gebaut. Damit lässt sich unterscheiden, ob ein Fehlschlag aus OCR, Zielverwechslung, Planung, Motorik oder Eingabeübertragung stammt. Ein Modell wird nur eingeführt, wenn der konkrete Fehler mit Regeln unverhältnismäßig aufwendig oder unzuverlässig bleibt.

**Schritt 2: Behavior Cloning für eine kleine Fähigkeit.** Eine erste Policy lernt beispielsweise, auf einem bekannten Weg einem sichtbaren Hindernis auszuweichen und wieder in den Korridor zurückzukehren. Ihre Eingabe enthält nur Beobachtungen, die bis zum Entscheidungszeitpunkt verfügbar waren: Bildausschnitte, eine kurze kausale Historie, bisherige Aktionen und den freigegebenen Teilauftrag. Ziel ist eine semantische Aktion wie `StrafeLeft(short)` oder `RecenterCamera(bounded_delta)`. Budget, Dauer und zulässige Richtung werden weiterhin durch Regeln begrenzt.

Taktische Labels sind von Rohinputs zu unterscheiden. Drei schnelle Tastendrücke können ein einziger beabsichtigter Zauber sein; ein versehentlicher Zielwechsel ist keine gute Demonstration der Zielwahl. Die Datenpipeline erstellt deshalb zwei getrennte Datensichten: menschliche Absichten beziehungsweise geprüfte Handlungsoptionen für die Policy und unverfälschte, gekennzeichnete Eingabeverläufe für das Stilprofil.

**Schritt 3: Korrekturen in selbst erreichten Zuständen.** Reines Nachahmen kann scheitern, sobald eigene Fehler zu Situationen führen, die im Demonstrationssatz fehlten. DAgger beschreibt die iterative Ergänzung solcher Zustände durch Expertensignale. Für Bakami wird daraus ein kontrollierter Ablauf: im freigegebenen Szenario laufen, bei Unsicherheit stoppen, die geeignete Handlung durch den Bediener vormachen oder labeln lassen, diese Situation in einen neuen Trainingsstand aufnehmen. Fehlerhafte Agentenaktionen werden nicht automatisch als positives Lehrsignal recycelt. [M03]

**Schritt 4: Eng begrenztes Reinforcement Learning.** RL wird erst nach einer funktionierenden BC-Baseline zugelassen. Voraussetzung ist eine interaktive, autorisierte Umgebung mit reproduzierbaren Starts, eindeutigem Episodenende, messbarer Belohnung und hinreichend schneller Wiederholung. Eine gespeicherte Videosequenz reagiert nicht auf alternative Aktionen; sie kann Wahrnehmung oder Policy-Vorschläge prüfen, aber kein solches interaktives Experiment ersetzen. Ein synthetischer Simulator prüft zunächst den Regelmechanismus; seine Übertragbarkeit auf das tatsächliche Forever-Szenario muss separat gemessen werden.

PPO ist ein möglicher erster Online-RL-Algorithmus für die begrenzte Optionswahl. Sein methodischer Ablauf arbeitet mit neu gesammelten Interaktionen. Die Wahl ist eine technische Option, keine Erfolgsgarantie und kein Grund, sofort eine große RL-Infrastruktur zu bauen. Offline RL auf Aufzeichnungen wäre ein zusätzliches Forschungsprojekt mit eigener Prüfung der Datenabdeckung und wird nicht stillschweigend mit BC gleichgesetzt. [M04]

Die Belohnung trennt nachweisbaren Zielfortschritt, Zeitaufwand und beobachtete Fehler. Tod, Verlassen des erlaubten Gebiets oder Umgehen der Guardrails dürfen nicht gegen hohe Erfahrungspunkte „eingetauscht“ werden. Harte Grenzen bleiben außerhalb der Belohnungsfunktion; Verletzungen beenden den Versuch. Episoden enthalten auch Hindernisse, fehlende Ziele, schlechte Sicht und Abbruchfälle, damit die Policy nicht nur den Normalfall optimiert. Ein Testserver darf Referenzzustände für Reset, Reward und unabhängige Auswertung liefern. Diese bleiben vom Policy-Eingang getrennt: Die ausführende Policy erhält ausschließlich die freigegebenen visuellen Beobachtungen und technischen OS-Sicherheitsdaten. Der Einsatz zusätzlicher Trainings- oder Auswertungsreferenzen wird ausdrücklich im Experiment dokumentiert.

## 4.6 Freigabe eines Modells

Die Bewertung wird nach Fähigkeit, Klasse, Gebiet, Sprache, UI-Layout, HD/SD-Modellen und Datenquelle aufgeschlüsselt. Eine hohe Gesamtgenauigkeit kann einen gefährlichen Fehler in einer kleinen Teilgruppe verdecken. Neben Erfolg werden die Zahl selbstständiger Abschlüsse, menschliche Eingriffe, ungültige Vorschläge, Abbrüche bei Unsicherheit und tatsächlich ausgeführte Fehlaktionen getrennt gemessen.

Ein Prüfsatz enthält negative Beispiele: kein Ziel vorhanden, Ziel verdeckt, falscher Dialog, unlesbarer Preis, identische Gegnernamen, unbekannte Ansicht und widersprüchliche Sensoren. Konfidenzschwellen werden auf getrennten Kalibrierungsdaten gewählt. Für kritische Entscheidungen zählt die Fehlfreigaberate; „häufig pausiert“ ist ein anderes Problem als „falsch weitergeklickt“. Konfidenz ist keine mathematische Garantie der Gefahrlosigkeit.

Eine Freigabe braucht mindestens einen unveränderten Baselinevergleich, identische Szenariobedingungen, ausreichend unabhängige Episoden und dokumentierte Unsicherheit der Erfolgsraten. Die benötigte Stichprobe hängt vom verlangten Fehlerrisiko ab. Null kritische Fehler in einer endlichen Stichprobe sind ein notwendiges Prüfergebnis für das definierte Gate, aber kein Nachweis völliger Fehlerfreiheit. Bekannte kritische Regressionen sperren die Freigabe unabhängig von einem besseren Durchschnittswert.

## 4.7 Deployment und begrenzter LLM-Einsatz

Python/PyTorch ist der Standard für eigene Policies und deren Training. Ein gewählter OCR-Baustein kann zusätzlich die eigene Trainingsumgebung seines Projekts benötigen, beispielsweise PaddlePaddle bei PP-OCR. Die C#-Laufzeit führt geeignete exportierte Modelle über ONNX Runtime aus. Der offizielle PyTorch-Exporter unterstützt ONNX-Export und dessen Verifikation; ONNX Runtime stellt eine C#-API bereit. Jedes konkrete Modell benötigt trotzdem einen Exportvergleich auf denselben Eingaben, einschließlich Vor-/Nachverarbeitung, Datentypen, dynamischer Größen, Reihenfolge der Klassen und Zeitbudget. Modellartefakt, Exportwerkzeuge und Laufzeitversion werden festgehalten. Ein erfolgreicher Dateiexport ersetzt diesen Vergleich nicht. [M05][S05]

Ein optionales LLM verarbeitet ausschließlich fehlende oder unbekannte Questtexte außerhalb der schnellen Steuerungsschleife. Es liefert ein validierbares Schema, etwa Ziele, benötigte Gegenstände, erwähnte Orte und zitierte Textstellen. Unbelegte Koordinaten oder Fähigkeiten bleiben unbekannt. Datenbankeinträge aus diesem Weg beginnen als `candidate`; sie werden erst nach fachlicher oder szenariobasierter Bestätigung verwendbar. Das LLM erhält keine HID-Schnittstelle, keine Berechtigungsänderung und keinen freien Schreibzugriff auf aktive Regelpakete. Questtexte und Transkripte gelten als zu analysierende Daten; darin enthaltene Handlungsanweisungen dürfen weder Systemregeln noch Profilfreigaben verändern.

# 5. Humanisierungs-Engine und Stil-Extraktion

## 5.1 Zweck, Reihenfolge und Betriebsarten

Das Stilmodul reproduziert freigegebene Eigenschaften eigener Demonstrationen für die im Katalog genannten isolierten Tests. Eine funktionierende, neutrale Baseline bleibt jederzeit verfügbar. Neue Stilmerkmale sind standardmäßig aus, bis Datenqualität und Effekt geprüft sind.

Die Reihenfolge lautet: Ziel und Handlung festlegen, Vorbedingungen prüfen, zulässigen zeitlichen und räumlichen Spielraum berechnen, darin ein Stilprofil anwenden, fertige Eingabeschritte erneut prüfen und kurzschrittig ausführen. Die letzte Ausführungsfreigabe liegt nach dem Stilmodul. Das Modul darf keine Zielwahl, Empfänger, Gegenstände, Goldbeträge oder Erlaubnisse einer laufenden Aktion ändern. Zusätzliche Alltagshandlungen wie Taschenöffnen, Springen oder die Rückkehr zum Händler sind eigene ActionIntents: Das Stilmodul schlägt sie dem Planer vor; Priorisierung, Vorbedingungen, Gate und Verifikation gelten vollständig.

Drei klar sichtbare Profile erleichtern Vergleiche: `neutral`, `personal_safe` und ein ausschließlich für isolierte Testfälle freigegebenes `controlled_variation`. Im ersten laufen reproduzierbare funktionale Eingaben; im zweiten nur geprüfte Rhythmus- und Trajektorienvarianten; im dritten können explizit freigegebene harmlose Fehler eingebracht werden. Die Betriebsart wird pro Sitzung protokolliert.

## 5.2 Vier Ebenen mit unabhängigen Sperren

| Ebene | Aus eigenen Daten zu extrahieren | Zulässige Veränderung | Harte Sperre |
|---|---|---|---|
| Motorik | Bewegungsdauer, rohe Deltas, Kurvenform, Korrekturen, Tastendauer und Überlappungen | Zeitliche und räumliche Form zum gleichen bestätigten Ziel | Kritischer Kontext, veraltete Geometrie, Endpunkt außerhalb freigegebener Region |
| Kampf/Rhythmus | Intervallmuster eines beabsichtigten Zaubers, Reaktion, Zielwechselpausen | Wiederholungsrhythmus und begrenzte Verzögerung derselben erlaubten Handlung | Notfall, ablaufende Deadline, geändertes Ziel, geänderte Fähigkeit, Toggle- oder Abbruchsemantik |
| UI/Alltag | Harmlose Fensteraufrufe und Blickwechsel in sicheren Situationen | Vorab freigegebene kurze Unterbrechung mit geprüftem Rückweg | Kampf, Unsicherheit, Bewegung in riskantem Korridor, Transaktion oder modaler Dialog |
| Mikro-/Makropausen | Kontextabhängige Pausenlänge und Abstände | Aufschub eines unkritischen Auftrags an geprüftem Standort | Verfolgung, Patrouillenrisiko, Wasser/Lava, niedriges Leben, zeitkritischer Auftrag |

Ein Ort ist nicht allein deshalb sicher, weil er auf einer Straße liegt oder im aktuellen Bild kein Gegner erscheint. Pausenplätze müssen im Szenarioprofil hinterlegt oder ausreichend beobachtet und geprüft sein. Während einer Pause bleiben Wahrnehmung und Sicherheitsaufsicht aktiv. Das Stilmodul ist pausiert, nicht der Wächter.

## 5.3 Persönliche Motorik richtig ableiten

Die Auswertung segmentiert echte Bedienhandlungen: Cursorbewegung zu einem Ziel, Kameradrehung bei gedrückter Maustaste, Klicken, Halten, Loslassen, Scrollen und kombinierte Bewegung. Kameradrehungen werden getrennt von UI-Zeigebewegungen ausgewertet. Für jedes Segment werden Start-/Zielkontext, Dauer, Weglänge, Geschwindigkeitsverlauf, Korrekturen und Unsicherheit erfasst.

Rohe `Dx`/`Dy`-Werte sind keine universellen Bildschirm-Pixel. Windows beschreibt in `RAWMOUSE` relative oder absolute Bewegung abhängig von den Flags. Die tatsächliche Wirkung hängt zusätzlich vom Eingabemodus und von Empfindlichkeits-/Beschleunigungseinstellungen ab. Bakami speichert daher Gerätemetadaten, Maus-DPI soweit bekannt, Betriebssystemeinstellungen, Spiel-Kameraempfindlichkeit und den Cursor-/Kameramodus. Ein Profil wird nach einer relevanten Änderung neu kalibriert. [M07]

Für die erste Version genügen robuste empirische Verteilungen und gespeicherte, normalisierte Kurvenvorlagen. Beispielsweise werden Dauer und Korrekturanteil nach Zielabstand, Zielgröße und Modus gruppiert. Zu kleine Gruppen verwenden das neutrale Profil; sie erzeugen keine scheinpräzise „Signatur“. Ein großes generatives Modell ist erst sinnvoll, wenn dieser Ansatz nachweisbar scheitert und ausreichend Daten vorliegen.

Die Ausführung setzt Kurven in begrenzte relative Teilbewegungen um und prüft zwischendurch den sichtbaren Cursor. Ein Startpunktfehler oder eine verschobene UI darf nicht durch blindes Abspielen der historischen Deltas fortgeschrieben werden. Überschießen bleibt innerhalb einer eigens freigegebenen ungefährlichen Fläche. Der abschließende Klick erfolgt nur auf einer aktuell bestätigten Zielregion. Das Stilmodul darf nicht von einem erfolgreich dargestellten Mauspfad auf eine erfolgreiche Spielinteraktion schließen.

## 5.4 Reaktion, Tastenhämmern und Deadlinebudget

Die Katalogwerte 200–550 ms und 0,5–2 Sekunden sind gewünschte Variantenbereiche, keine gemessenen Eigenschaften jedes Spielers oder des Forever-Clients. Insbesondere ist wiederholtes Tastendrücken vor Verfügbarkeit nicht automatisch die tatsächliche native Spell-Queue des Clients. Die Queue-Semantik und das Verhalten bei Mehrfachbetätigung müssen je Build/Fähigkeit geprüft werden.

Für eine zeitkritische Aktion wird ein verbleibendes Budget berechnet:

`Stilbudget = max(0, verbleibende_Aktionsfrist − Beobachtungsalter − geplante_Verarbeitung − Übertragung_und_Ausführung − Sicherheitsmarge)`.

Dabei bedeutet verbleibende_Aktionsfrist ausdrücklich die am ursprünglichen Beobachtungszeitpunkt ermittelte Restdauer. Wird die Restdauer bereits auf den aktuellen Zeitpunkt fortgeschrieben, darf das Beobachtungsalter nicht noch einmal abgezogen werden. Beispiel: 600 ms ursprünglich verfügbare Zeit minus 80 ms Beobachtungsalter, 40 ms Verarbeitung, 30 ms Übertragung/Ausführung und 100 ms Reserve ergibt höchstens 350 ms Stilbudget. Diese Zahlen sind eine Rechenillustration; im realen Profil werden konservativ gemessene Zeiten eingesetzt. Der verwendete Stilaufschub ist höchstens dieses Budget. Ist die Aktion bereits kritisch oder die Frist nicht belastbar bekannt, beträgt der zusätzliche Stilaufschub null. Eine blockierende Warteoperation wird nicht benutzt: Verzögerungen bleiben jederzeit abbrechbare Zeitpläne. Kill-Switch, Fokusverlust, manuelle Übernahme und das Freigeben gehaltener Tasten nehmen diesen Pfad überhaupt nicht.

Ein Wiederholungsmuster wird nur für die bereits freigegebene Fähigkeit erzeugt. Es endet bei bestätigtem Zauberstart/-erfolg, Zielwechsel, Ressourcen-/Zustandswechsel, Ablauf der Frist oder erreichter Maximalanzahl. Automatisches Wiederholen ist bei Fähigkeiten mit Umschalt-, Abbruch- oder unerwünschter Mehrfachwirkung gesperrt. Gehaltene Taste, Betriebssystem-Wiederholung und wiederholte echte Down-/Up-Zyklen werden schon bei der Datenaufbereitung getrennt; andernfalls lernt das System einen technischen Nebeneffekt als persönlichen Rhythmus.

## 5.5 Harmlose Fehler und Pausen ohne neue Nebenwirkungen

Ein „harmloser Fehlklick“ benötigt eine konkrete Definition: erlaubter UI-Zustand, explizite ungefährliche Fläche, ausgeschlossene Interaktionsziele, erwartete Nullwirkung und kontrollierte Korrektur. Ein Klick neben einem NPC ist nicht automatisch harmlos, falls dort ein anderer NPC, ein Gegenstand oder eine Bewegungssteuerung reagieren kann. Ohne diese Evidenz bleibt die Fehlklickrate null. Transaktionen, Bindungen, Questabbrüche, Berufsverlernen, Bedarfwürfe und Nachrichten sind davon immer ausgenommen.

Beiläufiges Öffnen der Karte wird als eigene kleine Aufgabe mit Vor-/Nachbedingungen behandelt. Sie darf nur beginnen, wenn die nächste Hauptaktion dadurch nicht behindert wird. Ein bekanntes Fenster wird gezielt geschlossen; ein unerwarteter modaler Dialog wird nicht mit einer pauschalen Taste „bereinigt“. Rückkehr zum Händler wird als neu geplante sichere Route modelliert und darf keine bereits bestätigte Kaufhandlung erneut auslösen.

Stilqualität wird gemeinsam mit Funktionsqualität geprüft: Endpunktfehler, verfehlte Interaktionen, zusätzliche Bedienzeit und Sicherheitsabbrüche müssen im erlaubten Bereich bleiben. Ein ähnlicher Histogrammverlauf rechtfertigt keine schlechtere Kontrolle. Mit demselben Zufallsseed lässt sich ein Stilversuch wiederholen; Seed, Profilversion und jede ausgespielte Variation werden protokolliert.

# 6. Daten- und Trainingspipelines

## 6.1 Recorder-Vertrag zuerst prüfen

Vor einem Trainingslauf wird ein kleines Referenzpaket des vorhandenen Recorders untersucht: `video.mp4`, `frames.csv`, `inputs.csv`, `geometry.csv`, Fokusinformationen und Profilmetadaten. Zu klären sind reale Spaltennamen, Datentypen, Null-/Fehlerwerte, Einheit und Ursprung jedes Zeitstempels, die Bedeutung von `HeldKeys`, Geräteidentität sowie die Bedingungen der Qualitätsflags. Die Dateinamen aus A4 beschreiben einen Integrationsauftrag; sie sind kein Beleg dafür, dass alle benötigten Metadaten bereits exportiert werden.

Fehlende Informationen werden durch eine additive, versionierte Recorder-Erweiterung ergänzt. Bestehende Rohdateien bleiben unverändert. Ein Importadapter dokumentiert die Version und erzeugt normalisierte Ereignisse, statt mehrere ad hoc Trainingsskripte direkt auf wechselnde CSV-Layouts zugreifen zu lassen.

Beim Codeabgleich werden die im Katalog genannten Teile gezielt geprüft: VideoTiming.cs für Frame-/Videozeitbezug, NativeInput.cs für VKey, ScanCode, Flags, HeldKeys und Mausereignisse sowie FocusHistory.cs für Fokusgrenzen. geometry.csv liefert die Geometriehistorie. Diese Zuordnung ist ein Prüfauftrag an den vorhandenen Recorder, keine bereits erfolgte Codeprüfung.

## 6.2 Zeitachse und kausale Zuordnung

Bei variabler Bildrate wird die Bildzeit aus tatsächlichen Präsentationszeitstempeln rekonstruiert und mit `frames.csv` abgeglichen. `frame_number / 30` ist dafür ungeeignet. Windows Graphics Capture stellt mit `SystemRelativeTime` eine QPC-bezogene Bildzeit bereit; ob und wie der Recorder diese in die Datei überträgt, ist zu verifizieren. FFprobe kann Einzelbild- und Streaminformationen ausgeben und eignet sich als unabhängige Prüfhilfe. [S02][M09]

Die Pipeline dokumentiert eine Abbildung zwischen Capture-Uhr, Eingabe-Uhr und Video-PTS, einschließlich Offset, möglicher Drift und maximalem Zuordnungsfehler. Für chronologische Zuordnung zählen Präsentationszeiten; eine reine Sortierung nach Codec-Dekodierzeit kann bei umgeordneten Frames falsch sein. Ein nachträgliches Resampling muss auf die Originalzeiten zurückverweisen; es erzeugt keine zusätzlichen unabhängigen Beispiele.

Für BC wird ausschließlich die bis zum Entscheidungszeitpunkt verfügbare Bildhistorie einer folgenden Aktion zugeordnet. Ein Frame, der die Wirkung dieser Aktion bereits zeigt, darf nicht als deren kausale Eingabe dienen. Gemessene Aufnahme-/Darstellungslatenz wird berücksichtigt und die Restunsicherheit gespeichert. Für ein IDM sind vorherige und spätere Bilder ausdrücklich erlaubt, weil es offline die dazwischenliegende Handlung schätzt. Diese beiden Datensichten dürfen nicht verwechselt werden.

Fehlen Bilder oder Eingaben in einem Abschnitt, wird nicht automatisch „keine Aktion“ angenommen. `unknown` und `key_up` sind verschiedene Labels. Episoden werden bei Fokusverlust, Aufnahmeunterbrechung, Geometriewechsel oder nicht auflösbarem Zeitfehler getrennt. Ein Carry-over gehaltener Tasten über eine unbekannte Lücke ist unzulässig; auch eine künstliche Freigabe ist nur dann ein gültiges menschliches Label, wenn sie tatsächlich beobachtet wurde.

## 6.3 Qualitäts-Schleuse mit getrennten Datensichten

| Prüfung | Verarbeitung bei Bestehen | Behandlung bei Fehlschlag |
|---|---|---|
| `FrameTimingVerified = true` und konsistente Zeitbasis | Aktions-/Bildzuordnung möglich | Quarantäne für aktionsbezogenes Training |
| `Profile.Confirmed = true` | Bekannte Tastenbelegung verwenden | Keine semantischen Tastenlabels |
| `Focus = 1`, keine `stop-gap`-Markierung | Spielfensterabschnitt übernehmen | Episode schneiden, fremde Fenster ausschließen |
| `UncertainInputCount` unter festgelegtem Grenzwert | Geeignete Labels mit Maske übernehmen | Betroffene Fenster verwerfen; Motoriklabel streng behandeln |
| `HeldKeys` mit Ereignisfolge konsistent | Halteintervalle rekonstruieren | Keine stillschweigende Reparatur in Trainingslabels |
| Geometrie/DPI/Crop dokumentiert | Koordinaten transformieren | Klick- und Cursortraining ausschließen |
| Menschliche Quelle eindeutig | Human-BC und persönliches Stilprofil erlauben | Agenten-/unbekannte Quelle getrennt halten |

Der in A4 nur als „niedrig“ bezeichnete Unsicherheitszähler wird operationalisiert: Für präzise Motorik- und Tastenzeitlabels gilt als Startregel null unklare Ereignisse im Trainingsfenster. Andere Teilaufgaben können später einen begründeten maskierten Umgang erlauben. Die UI zeigt angenommene und verworfene Minuten samt Grund; eine große Rohdatenmenge ist keine Qualitätskennzahl.

Pico-Eingaben dürfen nicht als menschliche Demonstration zurückfließen. Windows Raw Input kann Gerätequellen unterscheiden; der Import benötigt deshalb eine Recorder-Funktion für Gerät und Steuerungsbesitz oder eine separate verifizierte Kennzeichnung. Eine bloße Low-Level-„injected“-Markierung genügt bei echter HID-Hardware nicht. Wenn die Unterscheidung fehlt, wird ein Abschnitt nicht für persönliche Motorik verwendet. [S03]

Fehlversuche können als explizite Fehlerfälle oder Negativbeispiele wertvoll sein. Sie werden getrennt von positiven Handlungsdemonstrationen gelabelt. Menschliche Übernahme erhält einen Marker; die vorherige Agentenhandlung wird nicht nachträglich als gewollte Expertenhandlung ausgegeben. Privates Chat-/Desktopmaterial und nicht benötigte Namen werden vor einem Export ausgeschnitten oder maskiert.

## 6.4 Geometrie und Koordinaten

Jedes Bild trägt die zu diesem Zeitpunkt gültige Client-Geometrie. Falls Cursorpositionen bereits in physischen Client-Pixeln vorliegen, gilt beispielsweise `u = x_client / width_client` und `v = y_client / height_client`. Bei Desktopkoordinaten wird zunächst der tatsächliche Client-Ursprung abgezogen. Bei logischen DPI-Einheiten erfolgt zuerst die dokumentierte Umrechnung. Ein Crop oder Letterboxing benötigt eine zusätzliche explizite Transformation; die volle Videobreite ist dann kein gültiger Nenner.

Normalisierte Koordinaten lösen nicht jede Skalierungsfrage. Ein größeres Fenster kann ein anderes Seitenverhältnis und damit einen anderen Weltbildausschnitt besitzen; UI-Skalierung verändert Anker und Zielgrößen unabhängig davon. Die Verarbeitung erhält daher getrennte Transformationen für Weltbild, HUD, Karte und Cursor. Rohe Mausdeltas bleiben als Eingabemaße erhalten und werden nicht durch die Bildschirmbreite geteilt, um eine vermeintlich universelle Motorik zu erzeugen.

## 6.5 Datensatz und Trainingspaket

Der Datenfluss lautet: unveränderte Aufnahme → Import/Zeitaudit → Qualitätsmasken → Segmentierung → fachliches Tagging → normalisierte Datensichten → Datensatzversion → Training → Export → Regression. Jede Stufe ist aus ihren Eingaben reproduzierbar und speichert Transformationsversion, Parameter und Prüfergebnis.

Ein komprimiertes Paket enthält ein Manifest mit Dataset-/Schema-/Recorder-Version, Datei-Hashes, Build-/UI-/Sprachprofil, Quellenart, Zeitspanne, Qualitätsbericht, Annotationen und erlaubtem Verwendungszweck. Je nach Berechtigung folgen Bildausschnitte oder kurze Videosegmente, Ereignisse und Transformationen. Große Rohaufnahmen können lokal verbleiben. **Nur Embeddings zentral zu speichern begrenzt spätere CV-Nachtrainingsmöglichkeiten:** Ein neuer Encoder oder neue Bildaugmentation lässt sich aus alten, verlustbehafteten Merkmalen nicht zuverlässig rekonstruieren. Dafür braucht es erneut zugängliche, freigegebene Ausgangsbilder oder eine ausdrücklich auf eingefrorene Merkmale begrenzte Trainingsstrategie.

Training, Validierung und Test werden mindestens auf Sitzungs-/Episodenebene getrennt. Benachbarte Frames derselben Aufnahme gehören nicht zufällig in verschiedene Splits. Zusätzlich bleiben gezielt ganze Gebiete, Layouts oder Standorte zurück, um die behauptete Übertragbarkeit zu testen. Nahe Duplikate und neu geschnittene Kopien erhalten dieselbe Splitzugehörigkeit. Persönliche Stilmodelle dürfen nicht unbemerkt mit Daten anderer Bediener vermischt werden.

Ein erstes Sammelpaket besteht aus kurzen gezielten Demonstrationen für genau eine Fähigkeit sowie deren Fehler- und Stoppsituationen. Die weitere Aufnahme wird anhand von Fehlermatrix und Unsicherheit priorisiert. Eine feste Stundenzahl wird nicht als Garantie für „alle Klassen gelernt“ verkauft. Alle Trainingsläufe speichern Datensatzmanifest, Code-Commit, Seed, Hyperparameter, Modellinitialisierung, Hardware-/Softwareprofil und Ergebnisbericht.

## 6.6 Drei getrennte YouTube-Wege

Die Aufnahme fremden Materials beginnt mit dokumentierter Zugriffs- und Nutzungsberechtigung. YouTubes Bedingungen regeln unter anderem Download und automatisierten Zugriff; öffentliche Sichtbarkeit allein ist keine pauschale Trainingsfreigabe. Praktische erste Quelle sind eigene oder ausdrücklich bereitgestellte Aufnahmen mit klarer Nutzungserlaubnis. Das spätere Löschen des Rohvideos oder ausschließliche Speichern von Merkmalen beseitigt diese Eingangsanforderung nicht. [M11]

| Weg | Verarbeitung | Nutzbares Ergebnis | Was daraus nicht folgt |
|---|---|---|---|
| Visuelles Vortraining | Build-/Layoutprüfung, Szenenschnitt, Overlaymaske, visuelle Annotation | Zusätzliche Weltobjekt-/Hintergrundbeispiele | Keine automatisch verlässlichen UI- oder motorischen Labels |
| Wissensextraktion | Erlaubtes Transkript plus belegte Szenen, strukturierte Extraktion | Kandidaten für Questketten, Orte, Gefahren und Besonderheiten | Keine geprüften Koordinaten oder aktiven Regeln ohne Bestätigung |
| IDM | Auf eigenen gekoppelten Bild-/Aktionsdaten trainierter Offline-Inferenzschritt | Grobe Aktionsklassen mit Unsicherheit | Keine exakten physischen Tasten, Mauskurven oder persönlichen Reaktionszeiten |

Ein Video wird nicht allein anhand seines Titels dem richtigen Forever-Build zugeordnet. Es braucht einen Quellenbeleg und ausreichende sichtbare Versions-/Mechanikindizien. Unklarer Build wird als unklar geführt. HD/SD, UI-Layout, Sprache, Kamera, Schnitte, beschleunigtes Material, Overlays und Bildrate sind Metadaten und Filterkriterien. Ein Weltbild-Crop kann für Objekterkennung brauchbar sein, obwohl der gleiche Clip für HUD-Erkennung ungeeignet bleibt.

Die VPT-Arbeit zeigt eine konkrete Methode, bei der ein auf aktionsgelabelten Videos trainiertes IDM weitere Videos mit geschätzten Aktionen versieht und diese für Imitationslernen nutzbar macht. Das ist eine Methodenreferenz aus Minecraft; die Eignung für WoW und die benötigte Datenmenge sind damit nicht belegt. Bakami beginnt mit unterscheidbaren Klassen wie Laufen, Springen, Kameradrehung oder sichtbarem Zaubern und evaluiert sie auf eigenen, zurückgehaltenen Aufnahmen mit echten Eingaben. [M12]

Visuell identische Wirkungen können durch unterschiedliche Tasten, Klicks oder bereits laufende Aktionen entstehen. Das IDM muss sich bei solchen Mehrdeutigkeiten enthalten dürfen. Pseudolabels tragen Modellversion, Unsicherheit und Herkunft, werden gegenüber geprüften menschlichen Labels getrennt gewichtet und dürfen nur nach einem Ablationstest in eine Policy einfließen. Ein Vergleich „eigene Daten“ gegen „eigene Daten plus Pseudolabels“ zeigt, ob sie tatsächlich helfen.

YouTube-Daten sind technisch vom Stiltraining ausgeschlossen: Separate Datensatzberechtigungen und ein überprüfbarer Quellenfilter erlauben für `personal_style` ausschließlich bestätigte menschliche Recorder-Segmente des gewählten Bedieners. Diese Grenze wird nicht nur in einer Dokumentation erwähnt. Ein als YouTube gekennzeichnetes Testpaket muss beim Stilimport scheitern. Eine Herkunft darf nicht durch frei editierbare Selbstauskunft als bestätigt gelten; Paketmanifest, Recorder-/Gerätebelege und Importherkunft werden zusammen geprüft. Das ist eine Datenqualitätskontrolle, keine Garantie gegen beliebig gefälschte Quelldaten.

Dauerhafte zentrale Rohvideoarchive für YouTube-Material werden entsprechend A5 nicht angelegt. Zulässige Rohdaten werden für die konkrete Extraktion oder ein freigegebenes Training zeitlich begrenzt verarbeitet und danach gemäß festgelegter Frist entfernt. Zentral verbleiben Herkunft, abgeleitete Merkmale, Wissenskandidaten und freigegebene Modelle. Soll später ein anderer Encoder trainiert werden, müssen geeignete Originalbilder erneut zulässig verfügbar sein; ansonsten ist dieser Trainingsschritt blockiert. Ein Manifest allein kann gelöschte Bildinformation nicht wiederherstellen.

# 7. Zentrales Wissen, Modelle und Synchronisation

## 7.1 Mit einem einfachen lokalen System beginnen

Phase 1 benötigt eine lokale SQLite-Datenbank für Metadaten, Aufgaben- und Prüfstatus sowie einen versionierten Artefaktordner für Modelle und Testberichte. Training läuft als ausdrücklich gestarteter Job. Es sind weder ein Cluster noch ein ständig laufender Trainingsdienst nötig. Die fachlichen Schnittstellen werden trotzdem so gestaltet, dass der Speicher später zentral bereitgestellt werden kann.

Der Mehrstandort-Ausbau ergänzt einen zentralen API-Dienst, eine relationale Metadatenbank und einen Objektspeicher. Ein einfaches Jobregister genügt zunächst für Import, Training und Evaluation. Eigene verteilte Scheduler, Event-Busse oder Feature-Store-Plattformen entstehen erst bei einem gemessenen Betriebsproblem. Das Katalogziel heißt zunächst **verteiltes Sammeln mit zentralem Nachtraining**. Federated Learning, bei dem lokale Modelle aktualisiert und Gewichte aggregiert werden, ist ein anderes Verfahren und wird dafür nicht benötigt.

## 7.2 Drei logisch getrennte Bestände

| Bestand | Inhalt | Zentrale Regeln |
|---|---|---|
| Experience Store | Episoden, Qualitätsmasken, Fehler, Korrekturen, zulässige Ausschnitte, Herkunft | Unveränderliche Versionen, Deduplikation, Quellenrechte, kein automatisches Positivlabel |
| Wissensdatenbank | Quests, NPCs, Fähigkeiten, Itemregeln, Routen, Landmarken, Ebenen, Gefahren | Build- und Koordinatenbindung, Beleg, Gültigkeitsstatus, Konfliktbehandlung |
| Modell-Registry | Modelle, Laufzeitpakete, Daten-/Codeherkunft, Prüfberichte, Freigaben | Kompatibilitätsprüfung, unveränderliche Artefakte, kontrollierte Auslieferung |

Jeder Wissenseintrag besitzt einen fachlichen Schlüssel, Build-/Regelprofil, Koordinatenrahmen falls zutreffend, Quelle, Beobachtungszeit, Prüfstatus und gegebenenfalls Gegenbelege. Statuswerte können `candidate`, `validated`, `deprecated` und `quarantined` sein. Ein Videohinweis wird ein Kandidat; ein bestandener Szenariotest kann seine Nutzbarkeit für genau den geprüften Build bestätigen.

Wegpunkte verschiedener Standorte werden nur zusammengeführt, wenn Karte, Ebene, Maßstab und Ursprung kompatibel sind. Zwei widersprüchliche Koordinaten einfach zu mitteln kann einen Punkt in eine Wand legen. Ebenso darf ein neuer Routenbericht einen bekannten Gefahrenhinweis nicht als „neuere Wahrheit“ überschreiben. Konflikte bleiben sichtbar und sperren gegebenenfalls das betroffene Segment, während unabhängige bestätigte Routen weiter verfügbar bleiben.

## 7.3 Synchronisation ohne Abhängigkeit der schnellen Steuerung

Die lokale Laufzeit arbeitet mit einem vollständigen freigegebenen Snapshot. Bildschirmsteuerung, Wächter und Pico-Lease hängen nicht von einer Serverantwort ab. Bei Verbindungsverlust bleiben erlaubte lokale Szenarien nutzbar, soweit das Sitzungsprofil dies vorsieht; Uploads landen in einer begrenzten lokalen Warteschlange. Bei gefüllter Uploadwarteschlange werden keine zusätzlichen großen Clips übernommen. Kann das lokale Aktionsjournal nicht mehr zuverlässig geschrieben werden, werden keine neuen fachlichen Aktionen begonnen; Release und Not-Aus bleiben unabhängig von Schreibzugriffen wirksam. Die Sitzung pausiert kontrolliert, sofern Steuerung und Beobachtung dies noch erlauben.

Uploads werden in abgeschlossenen Paketen mit Manifest und Hashes angeboten. Wiederholte Übertragung derselben Paket-ID erzeugt keine zweite Episode. Ein Paket wird erst nach vollständiger Prüfung als importiert markiert; Teildateien bleiben unsichtbar für Training. Downloads werden zuerst in einen Staging-Bereich geschrieben, geprüft und anschließend atomar aktiviert. Ein Konfigurations- oder Wissensupdate verändert keine laufende Transaktion. Offline-Betrieb hat eine profilgebundene Höchstdauer, soweit zeitnahe Release-Rücknahmen erforderlich sind. Ein dauerhaft offline befindlicher Standort kann einen neuen zentralen Widerruf naturgemäß nicht sofort kennen.

Rollen trennen mindestens Sammeln, Annotieren, Trainieren, Freigeben und Administration. Ein Sammelstandort kann Beobachtungen hochladen, aber dadurch keine aktive Sicherheitsregel oder global gültige Route ersetzen. Der API-Zugang ist standortbezogen authentisiert und verschlüsselt. Freigegebene Manifeste werden über einen authentisierten Freigabekanal bezogen und im Mehrstandortbetrieb signiert; Hashes allein belegen keine vertrauenswürdige Herkunft. Modellartefakte werden aus freigegebenen Quellen geprüft geladen; beliebige ausführbare Trainings-Checkpoints werden nicht als Runtime-Konfiguration akzeptiert. Diese Trennung begrenzt auch versehentlich fehlerhafte Standortdaten.

## 7.4 Ein Release ist ein kompatibles Paket

Eine einzelne Gewichtsdatei ist keine vollständige Modellversion. Das Release umfasst mindestens Modell-Hash, Label-/Klassenreihenfolge, Eingabeform und Normalisierung, Vor-/Nachverarbeitung, Aktionsraum, Policy-/Schema-Version, Wissenssnapshot, zulässige Client-/UI-Profile, Kalibrierung, benötigte Laufzeit und Testnachweise. Das persönliche Stilprofil bleibt separat versioniert und wird nur bei ausgewiesener Kompatibilität eingebunden.

Ein mögliches Manifest besitzt die Felder `release_id`, `model_artifacts`, `dataset_manifest`, `code_commit`, `runtime_compatibility`, `client_builds`, `ui_profiles`, `knowledge_snapshot`, `action_schema`, `metrics`, `critical_test_results`, `approved_by` und `rollback_target`. Fehlende Pflichtfelder verhindern Aktivierung; sie werden nicht aus Dateinamen erraten.

Eine Sitzung bindet sich zu Beginn an einen überprüften Paketstand. Aktualisierungen dürfen im Hintergrund geladen werden, werden aber erst im sicheren Sitzungsübergang aktiviert. Falls ein neu entdeckter kritischer Fehler sofortiges Eingreifen erfordert, wird die Sitzung zuerst gestoppt; ein unkoordinierter Austausch mitten im Kampf ist kein sicherer Rollout.

## 7.5 Nachtraining, Rollout und Rollback

Der normale Zyklus lautet: neue geprüfte Daten sammeln, relevante Fehler auswählen, Datensatz einfrieren, Kandidat trainieren, Export-/Kompatibilitätsprüfung, festes Regressionstestset, Shadow-Betrieb ohne Eingaben, kleiner freigegebener Testlauf, Freigabe und schrittweise Verteilung. Jeder Schritt hinterlässt ein prüfbares Ergebnis. Eine Verbesserung bei einem neuen Gebiet darf bekannte kritische Fehler in einem älteren Gebiet nicht verdecken.

Der Kontrollvergleich verwendet identische Bedingungen und separat gehaltene Szenarien. Automatische Gates können Kandidaten ablehnen. Die initiale Freigabe bleibt eine bewusst gesetzte Releaseentscheidung mit dokumentierten Kriterien. Bei ausreichender Reife darf diese für klar abgegrenzte Änderungsklassen automatisiert werden, ohne dass derselbe Trainingsjob seine Sicherheitsregeln lockern kann.

Rollback bedeutet: aktuelle Eingaben beenden, Paketfehler dokumentieren, vorherigen kompatiblen Stand aktivieren und vor neuem Lauf Wahrnehmung/Profil erneut prüfen. „Sofort“ bedeutet zunächst sofortige Sperre des fehlerhaften Betriebs; der Wiederanlauf braucht diese Checks. Eine alte Gewichtsdatei mit neuer Normalisierung oder einer inkompatiblen Datenbank ist kein gültiger Rückweg. Wissenssnapshots bleiben deshalb versioniert; destruktive Datenmigrationen werden nicht als Nebeneffekt eines Modellupdates ausgeführt.

Die Forderung aus A6, keine bisherigen Fähigkeiten zu verschlechtern, wird als verbindliches Regressionsgate innerhalb einer ausgewiesenen Testabdeckung konkretisiert. Eine universelle Garantie über alle Spielsituationen ist mit endlichen Tests nicht möglich. Das Dashboard zeigt daher je freigegebener Fähigkeit den aktuellen Paketstand, die getesteten Varianten, offene Einschränkungen und die letzte erfolgreiche Abnahme.


## 7.6 Kapazität und Wiederherstellung

Vor Dauerbetrieb werden tatsächliche Videodatenrate, Datenmenge pro geprüfter Episode, Inferenzlatenz unter Last, RAM/VRAM-Bedarf, Uploadvolumen und Trainingsdauer gemessen. Aus diesen Messungen werden Aufbewahrung und Speicherbudget abgeleitet. Unbegrenztes Sammeln ohne Qualitäts- und Löschregeln ist kein Lernkonzept.

Auf derselben GPU wird zunächst entweder trainiert oder ein interaktiver Abnahmelauf ausgeführt. Gleichzeitiger Betrieb ist erst zulässig, wenn das komplette Reaktionsbudget unter dieser Last nachgewiesen wurde. Zusätzliche Rechner oder GPUs folgen aus dem gemessenen Engpass.

Gesichert werden Metadatenbank, freigegebene Artefakte, Manifeste, Annotationen und kritische Fehlerbelege. Eine Wiederherstellungsprobe prüft das gemeinsame Einspielen von Datenbank und Artefakten sowie das Erkennen fehlender Dateien. Ungeprüfte Rohaufnahmen können eine kürzere Frist erhalten als reproduktionswichtige Datensätze. Persönliche Stilprofile werden separat zugriffsgeschützt und nicht automatisch mit anderen Bedienern geteilt.

---

# 8. Raspberry Pi Pico als Ausführungsschicht

## 8.1 Klare Hardwaretopologie

Für einen Pico mit RP2040 ist ein nativer USB-Controller dokumentiert; UART steht als getrennte Schnittstelle bereit. TinyUSB unterstützt CDC sowie HID-Klassen. Daraus ergeben sich die folgenden konkreten Topologien [H1, H2]:

| Betrieb | Steuerweg | HID-Weg | Zusätzliche Voraussetzung |
|---|---|---|---|
| Ein Rechner | AgentHost → USB-CDC-Interface des Pico | Dasselbe USB-Gerät mit separaten HID-Interfaces → derselbe Rechner | Zusammengesetzte USB-Konfiguration, eindeutige Geräteidentität |
| Zwei Rechner | Steuer-PC → USB-UART-Adapter → Pico-UART | Pico-USB → Spiel-PC | Bildübertragung, Fokus- und Eingabeübernahme-Überwachung am Spiel-PC |
| Reiner Simulator | AgentHost → SimulatorActuator | Kein USB-HID-Ausgang geöffnet | Derselbe semantische Aktionsvertrag und Protokolltest-Doppel |
| Replay | AgentHost → protokollierender Actuator | Kein tatsächlicher Eingabeeffekt | Bewertung der Aktion möglich; keine echte Folgewelt durch die Aktion |

CDC an PC A und HID über dasselbe native Pico-USB-Kabel an PC B funktionieren nicht als einfache Aufteilung eines zusammengesetzten USB-Geräts. Für die Zweirechner-Variante ist ein zusätzlicher Steuerkanal nötig. Ein USB-Y-Kabel ist dafür kein Architekturbaustein.

Für Pico 2 / RP2350 oder ein abweichendes Board wird die konkrete Hardware separat im Profil erfasst und gegen die passende Dokumentation geprüft. Es wird nicht angenommen, dass ein anderer Boardname automatisch identische Pins, Firmware oder Zeitgrenzen bedeutet.

Im Zweirechnerbetrieb muss die Sicherheitsentscheidung für Fokus und menschliche Eingabe am **Spiel-PC** entstehen. Ein entfernter Screenshot zeigt nicht verlässlich, welches Fenster jetzt Eingaben empfängt. Als erste Lösung wird ein kleiner lokaler SafetyAgent verwendet, der ausschließlich Betriebssystem-Fokus, Geometrie, Capture-Zustand und physische Eingaben beobachtet. Er liest keinen Spielspeicher und keine Spiel-API.

Der lokale SafetyAgent besitzt einen unmittelbar zum Pico führenden Entwaffnungspfad, beispielsweise über ein CDC-Interface des gleichen USB-Geräts am Spiel-PC. Bewegungsbefehle kommen vom Steuer-PC über UART, eine lokale Freigabe-Lease vom SafetyAgent. Beide müssen gültig sein. Ist lokale Software auf dem Spiel-PC unzulässig oder nicht möglich, bleibt diese Zweirechnerkonfiguration gesperrt, bis eine gleichwertige externe Sicherheitsarchitektur demonstriert wurde. Ein alleiniger Netzwerk-Heartbeat ersetzt den lokalen Kanal nicht.

Elektrische Details des UART-Adapters, Pegel, Massebezug, Versorgung und Rückspeisung werden vor Anschluss anhand des konkreten Boards geprüft. Keine ungeprüfte Spannungsversorgung zwischen zwei USB-Hosts verbinden.

## 8.2 Firmware bleibt klein und überprüfbar

Der Pico kennt keine Quests, Klassen, Itempreise oder Kameraziele. Er kennt nur:

- Transportframing und vereinbarte Protokollversion;
- Sitzungszustand und Kontroll-Leases;
- gültige Tastatur-Usages, Modifikatoren und Maustasten;
- begrenzte relative Bewegungsschritte;
- maximale Haltezeiten und kurze Ausführungshorizonte;
- Sequenznummern und Rückmeldungen;
- lokalen Not-Aus und Watchdogs.

Ein vortrainiertes Modell und eine Stildatenbank gehören nicht in die Firmware. Die Host-Stilschicht plant einen kurzen Abschnitt; der Pico setzt diesen exakt innerhalb seiner Grenzen um. Dadurch bleiben Firmware und Sicherheit unabhängig von Modellwechseln.

## 8.3 Protokollvorschlag

Ein binär gerahmtes Protokoll mit fester maximaler Nachrichtengröße vermeidet unbeschränkte Puffer. Für das erste System genügen eindeutig abgegrenzte Frames, Versionsfeld, Länge und CRC. Eine CRC erkennt zufällige Übertragungsfehler; sie ist keine Authentisierung. Netzwerkkanäle der Zweirechnerkonfiguration benötigen zusätzlich eine authentisierte Verbindung.

| Feld | Zweck |
|---|---|
| protocol_version | Verhindert stillschweigende Interpretation eines inkompatiblen Formats |
| device_boot_id | Unterscheidet Firmware-Neustarts |
| session_epoch | Vom Pico neu vergebene Sitzung bei Scharfschaltung; alte Sitzungen bleiben ungültig |
| sequence | Monoton innerhalb einer Epoche; Duplikate werden nicht erneut ausgeführt |
| command_id | Verknüpft Auftrag, Bestätigung und Laufzeitprotokoll |
| permit_id / expires_at_device | Kurze, an der Pico-Uhr verankerte Ausführungsberechtigung |
| payload_type / payload_length | Eindeutige Variante und beschränkte Größe |
| payload | Gewünschter Tastaturzustand, Maustasten und einmalige relative Deltas |
| CRC | Prüft das vollständig gerahmte Paket auf Übertragungsfehler |

Die Zeitgültigkeit darf nicht auf unverglichenen Windows- und Pico-Zeitstempeln beruhen. Ein robuster Startentwurf verwendet vom Pico ausgegebene, lokal ablaufende Permit-Tokens. Ein Controller bestätigt jeweils eine frische Challenge; ein verspätetes Paket kann die ursprüngliche Ablaufzeit nicht nachträglich verlängern. Alternativ ist eine dokumentierte Uhrabbildung mit gemessener Fehlerobergrenze möglich. Ein bloßes „TTL ab Paketankunft“ lässt lange verzögerte Pakete wieder frisch erscheinen und reicht daher nicht.

| Nachricht | Verhalten |
|---|---|
| HELLO / CAPABILITIES | Protokoll, Firmwarehash, HID-Descriptorhash, Boot-ID und Betriebsgrenzen vergleichen |
| ARM | Neue Epoche nur bei bestätigtem Testprofil, neutralem Eingabezustand und lokaler Erlaubnis |
| RENEW_PERMIT | Kurze Berechtigung verlängern; nur bei weiter gültigem Kontrollnachweis und frischer Challenge |
| SET_INPUT_STATE | Vollständigen gewünschten Tastatur-/Maustastenzustand übernehmen; relatives Mausdelta höchstens einmal ausführen |
| RELEASE_ALL | Alle vom Pico gehaltenen Tasten neutral setzen, Bewegungspuffer löschen |
| DISARM / ESTOP | Epoche ungültig machen, Queue löschen, Release auslösen und gesperrt bleiben |
| STATUS | Letzte angenommene und ausgeführte Sequenz, Reportzustand, Permitrestzeit, Fehler und Not-Aus-Status melden |
| ACK / REJECT | Annahme bzw. konkreten Ablehnungsgrund melden; kein behaupteter Spielerfolg |

Eine doppelt empfangene relative Bewegung darf nicht nochmals addiert werden. Bei Wiederholung desselben command_id/sequence liefert die Firmware nur den bekannten Status. Bei widersprüchlichem Inhalt zur selben Sequenz wird entwaffnet. Eine Lücke oder ein Reorder, das Tastendrücke umdeuten könnte, löst ebenfalls einen Stopp und eine neue Synchronisierung aus.

Die Firmware verwaltet zwei getrennte Zustände: **gewünschter HID-Zustand** und **zuletzt erfolgreich transportierter Reportzustand**. Ein Tastendruck darf nicht als ausgeführt gelten, nur weil er in eine Queue geschrieben wurde. TinyUSB zeigt in seinem HID-Beispiel, wie Folge-Reports an Transfer-Completion geknüpft werden; das ist eine Transportbestätigung, kein Beleg dafür, dass ein bestimmter Spielzauber ausgelöst wurde [H3].

Tastaturzustände eignen sich als wiederholbare vollständige Zustandsmeldungen. Mausdeltas und Scrollereignisse sind additive Ereignisse und benötigen eindeutige Ausführung. Ein Tap besteht aus einem bestätigten Down- und anschließendem Up-Zustand; Queue-Zusammenfassung darf beide nicht zu einem einzigen neutralen Zustand verschlucken.

Bei USB-Backpressure wird kein unbegrenzter Eingaberückstand aufgebaut. Der Pico verwirft veraltete Bewegungen, setzt auf neutral und meldet den Grund. Nach einer Sekunde Stillstand dürfen nicht plötzlich die letzten hundert Mausbewegungen nachgeholt werden.

## 8.4 Drei unterschiedliche Überwachungen

**Laufzeitfreigabe:** Der Host stellt nur dann eine neue kurze Erlaubnis aus, wenn alle für die aktive Aktion erforderlichen Bedingungen frisch und gültig sind. Dazu gehören tatsächlicher Capture-Fortschritt, Zustand des Entscheiders, Fokus, Kontrollhoheit, kompatibles Profil und ein erreichbarer SafetySupervisor. Die Überwachung eines noch laufenden Heartbeat-Threads allein genügt nicht.

**Kommunikations-/Eingabe-Watchdog in der Firmware:** Läuft die kurze Berechtigung ab, setzt die Firmware den gewünschten HID-Zustand auf neutral, verwirft sämtliche Restbewegungen und sperrt die Sitzung. Das geschieht auch dann, wenn der letzte Befehl eine weiterhin gehaltene Taste enthielt.

**MCU-Hardware-Watchdog:** Wenn die Firmware selbst nicht mehr planmäßig läuft, erzwingt der Hardware-Watchdog einen Neustart. Das Pico SDK stellt eine entsprechende Reset-Watchdog-API bereit. Ein Reset ist aber nicht identisch mit einem sicher übertragenen Key-up-Report. Boot und USB-Neuverbindung beginnen deshalb stets entwaffnet [H4].

Der Hardware-Watchdog wird nur aus einer nachweislich fortschreitenden Hauptschleife gespeist. Ein Interrupt, der auch bei abgestürztem HID-Task weiter den Watchdog bedient, würde den Schutz aushebeln. Eine robuste Implementierung berücksichtigt Fortschritt von Protokollverarbeitung, Eingabeprüfung und USB-Task. Während absichtlicher Pause bleibt die Firmware aktiv, aber Eingaben sind neutral.

Die 20-ms-Kontrollprüfung ist vom langsameren Aufgabenplaner und von ML-Vorschlägen getrennt (Kapitel 2.7). Sie prüft aktuelle Evidenz und die unveränderte Ablauffrist des semantischen Auftrags. Ein weiterhin gültiges Ziel kann kurzschrittig weitergeführt werden; ein abgelaufener Vorschlag wird auch bei gesunden Threads nicht erneuert.

Ein Stopp darf weder auf einen Netzwerkaufruf noch auf Logging warten. Das lokale Audit erhält einen kurzen Eintrag aus einem begrenzten Ringpuffer; ungenügender Speicher wird gemeldet. Die Reihenfolge lautet: sperren und freigeben, anschließend ausführlich protokollieren.

## 8.5 Fokus und menschliche Übernahme

Der Spiel-PC kombiniert ein OS-Vordergrundereignis mit einer unmittelbaren Vordergrundabfrage vor der Ausgabe. Windows dokumentiert hierfür unter anderem EVENT_SYSTEM_FOREGROUND / SetWinEventHook und GetForegroundWindow. Out-of-context Hooks laufen asynchron und benötigen eine Nachrichtenverarbeitung; die Architektur muss Verzögerungen und einen möglicherweise ausgefallenen Hook-Thread berücksichtigen [H5, H6].

Deshalb gilt:

- Fokusereignis auf fremdes oder unbekanntes Fenster: lokale Erlaubnis sofort widerrufen.
- Vor jeder Ausgabe: aktuellen zulässigen Fensterbezug prüfen; NULL oder nicht auflösbare Zuordnung sperrt.
- Fokusmonitor hängt, Session ist gesperrt, Desktop wechselt oder Remoteverbindung verliert ihren verifizierten Zustand: entwaffnen.
- Ein alter „Focus=true“-Wert reicht nicht; jede Freigabe trägt ihre Evidenzzeit.

Ein endliches Zeitfenster zwischen OS-Abfrage und USB-Zustellung bleibt bestehen. Ein normales Desktopbetriebssystem plus USB-HID garantiert keine mathematisch atomare Kopplung an ein Fenster. Dieses Restrisiko wird durch kurzen Horizont, lokale Sperre und einen dedizierten Testdesktop verkleinert und durch Alt-Tab-/Sperrbildschirmtests gemessen. Der Entwurf darf daher keine Null-Millisekunden-Garantie behaupten.

Auch manuelle Eingaben müssen von Pico-Eingaben unterschieden werden. Ein pauschaler Hook auf jedes Key-down würde den Agenten durch seine eigenen HID-Reports ständig stoppen. RAWINPUTHEADER besitzt ein Gerätehandle; GetRawInputDeviceInfo ermöglicht die weitere Zuordnung. Für einzelne Eingabequellen kann das Handle fehlen, etwa bei bestimmten Touchpad-Ereignissen. Unklare Quellen dürfen deshalb nicht automatisch als Agenteneingaben klassifiziert werden [H7].

Die verifizierte Pico-Geräteidentität wird über enumerierte Geräteeigenschaften einschließlich serieller Identität und aktuellem Handle gebunden. VID/PID allein unterscheidet zwei gleiche Boards nicht zuverlässig. Die Zuordnung wird nach Reconnect neu aufgebaut. Eingaben aus einem freigegebenen menschlichen Gerät oder einer unbekannten Quelle führen zur Übernahme. Auf dem Zweirechnersystem passiert diese Auswertung am Spiel-PC.

Die Übernahme sperrt neue Agentenreports und gibt nur die vom Pico erzeugten Tastenzustände frei. Das Verhalten bei gleichzeitig am Menschenkeyboard gedrückten gleichen Tasten muss explizit geprüft werden; der Betrieb darf keine gezielte Koexistenz gleicher aktiver Steuerung behaupten.

## 8.6 Physischer Not-Aus und seine Grenze

Ein am Pico angeschlossener Taster setzt einen verriegelten STOP-Zustand. Betätigung führt in der funktionierenden Firmware auf kürzestem Weg zur Sperre und zu neutralen HID-Reports. Loslassen des Tasters startet keine Sitzung erneut; eine neue Scharfschaltung ist erforderlich.

Ein GPIO-Taster ist jedoch keine vollständig firmwareunabhängige Sicherheitsabschaltung: Bei eingefrorener Firmware kann auch seine Behandlung ausfallen. Für den nachgewiesenen Ausfallschutz werden deshalb Hardware-Watchdog und ein gezielt entworfener externer Sperr-/Resetpfad betrachtet. Eine sofortige Stromtrennung verhindert weitere Reports, garantiert aber nicht, dass der Host vorher alle Tasten losgelassen gesehen hat.

Die Sicherheitszusage lautet daher gestuft:

1. Ein gültiger physischer Not-Aus blockiert in funktionierender Firmware weitere aktive Reports.
2. Unter funktionierendem USB-Pfad werden neutrale Reports priorisiert übertragen.
3. Bei gestörtem USB-Pfad oder ausgefallener Firmware ist ein kontrolliertes Loslassen im Spiel nicht garantiert; weitere Ausgabe wird unterbunden, das Gerät startet gesperrt und der Zustand wird als Fehler angezeigt.

Ein bloßer Taster am Reset-Pin sollte nicht als nachgewiesenes „alle Tasten sofort loslassen“ beschrieben werden. Für den Testbetrieb wird ein dedizierter Bildschirm/Rechner mit jederzeit zugänglicher menschlicher Tastatur und dem sichtbaren Agentenstatus verwendet.

Die Status-LED kennt mindestens: entwaffnet, scharfgemacht/aktiv, pausiert, verriegelt/Fehler. Bei nur einer LED werden eindeutige Blinkmuster dokumentiert. Ein grünes Modelltraining bedeutet niemals, dass das Ausgabegerät scharf ist. Eine eingefrorene LED-Anzeige ist kein belastbarer Zustandsnachweis; aktuelle Firmware-Telemetrie und Watchdog-Verhalten werden zusätzlich geprüft.

## 8.7 Zeitbudgets als messbare Entwurfsziele

Die Formulierung „nach wenigen Millisekunden“ aus A7 ist ohne konkrete Messkette zu unbestimmt. Das Konzept sollte festlegen, **was** innerhalb welcher Frist nach **welchem** Ereignis passiert.

| Größe | Vorgeschlagener Anfangswert | Einordnung |
|---|---:|---|
| Host-Kontrollzyklus / Permit-Anforderung | 20 ms | Experimenteller Startwert; kein Windows-Echtzeitversprechen |
| Maximaler vorausgesendeter Bewegungshorizont | 20 ms | Keine lange Queue relativer Deltas; gehaltene Tasten sind zusätzlich durch die unten genannte 100-ms-Lease begrenzt |
| Ablauf der Laufzeitfreigabe | 100 ms | Beispiel für Host-/Transportausfall; nur nach Lastmessung freigeben |
| Hardware-Watchdog für Firmwarestillstand | 250 ms | Beispielwert; Resetgrenze separat von HID-Release messen |
| GPIO-Erkennung bis lokale Ausgabesperre | Ziel ≤ 10 ms | Auf Zielhardware unter Last verifizieren |
| Lokaler Fokusverlust bis neutraler HID-Report | Ziel p99 ≤ 50 ms; alle Überschreitungen zählen | Verteilung, Maximum und beobachtete Ausreißer berichten; nicht als harte Garantie verkaufen |

Diese Zahlen müssen mit gemessener USB-Polling-Konfiguration, Renderlatenz, Capture-Alter, CPU/GPU-Last und Transportjitter abgestimmt werden. Bei Nichterreichen werden Aktionsumfang, Geschwindigkeit und erlaubte Szenarien reduziert; das Limit wird nicht stillschweigend verlängert.

Für die Sicherheit zählt eine Gesamtreaktionskette:

**Weltänderung → Erfassung → Wahrnehmung → Entscheidung → finaler Wächter → Transport → HID-Report → Clientreaktion.**

Ein Firmwarewatchdog von 100 ms ersetzt keine Messung dieser gesamten Kette. Der Host darf trotz gesundem USB nicht auf einen mehrere hundert Millisekunden alten Kampfzustand weitersteuern.

## 8.8 Hardware-Abnahme

Die Abnahme erfolgt zuerst gegen eine harmlose lokale Eingabeprüfanwendung, anschließend im autorisierten Simulator bzw. Testclient. Für jeden Lauf werden Firmwarehash, Descriptorhash, Betriebssystem, Board, Kabel/Adapter, Lastprofil und Messmethode festgehalten.

| Prüffall | Erwartung / Nachweis |
|---|---|
| Hostprozess abrupt beendet, während W und rechte Maustaste gehalten werden | Kurze Permit läuft aus; keine weiteren Bewegungsdeltas; neutrale Reports soweit USB funktionsfähig |
| Bildpipeline eingefroren, Heartbeat-Thread läuft weiter | Keine neuen Permits, sobald erlaubtes Beobachtungsalter überschritten ist |
| Planer bzw. schneller Kontrollregler hängt, Capture liefert weiter | Bei Planer-Hang ursprüngliche Intent-Frist erzwingen; bei Regler-Hang kurze Lease auslaufen lassen; Fristen nicht durch Kopieren verlängern |
| Duplikat einer relativen Mausbewegung | Delta genau einmal ausgeführt; Duplikatstatus zurückgemeldet |
| Verspätetes Paket aus vorheriger Sitzung | Abgelehnt; keine Eingabe |
| Sequenzlücke, beschädigte Länge/CRC, Überlauf | Entwaffnen; keine unbeschränkten Puffer und keine verspätete Nachholung |
| USB-Endpunkt beschäftigt / Suspend / Abziehen | Status unterscheidet gesperrt, neutral angefordert und neutral übertragen |
| Fokuswechsel unter CPU-/GPU-Last | Verteilung der Sperr- und Release-Zeit messen; kein Wiederanlauf ohne Freigabe |
| Menschliches Keyboard und Pico aktiv | Echte menschliche Eingabe übernimmt; Pico-Eingabe löst keine falsche Übernahme aus |
| Gerät reconnectet oder Handle wechselt | Identität neu prüfen; neutrale Ausgangslage; neue Epoche |
| Not-Aus mitten in Mauskurve oder Tap | Restkurve verworfen; Up/Neutral priorisiert; verriegelt |
| Not-Aus bei Firmwarestillstand | Separater Hardwarepfad/Watchdog wirkt innerhalb der belegten Grenze |
| Ingame-Autolauf aktiv | Nachweis, dass Release-All nicht als ausreichender Spiel-Stopp gewertet wird |
| Simulator-Modus | Kein HID-Transport geöffnet; identische Vertrags- und Fehlerprüfungen |

Mindestens ein instrumentierter externer Nachweis ist nötig, etwa eine Prüfanwendung am Spiel-PC mit Zeitstempeln für tatsächliche Raw-Input-Ankunft und ein Logic-Analyzer-Signal für den Not-Aus-Pin. Zeitstempel mehrerer Rechner werden nicht blind subtrahiert; Offset und Unsicherheit werden gemessen oder der relevante End-to-End-Pfad wird mit einer gemeinsamen Zeitbasis beobachtet.

Null Fehler in einer endlichen Testserie beweist keine Fehlerwahrscheinlichkeit von null. Anzahl, Lastverteilung, gemessenes Maximum, Quantile und offene Restrisiken gehören in den Abnahmebericht.

---

# 9. Test-, Simulations- und Abnahmekonzept

## 9.1 Vier Nachweise, die nicht miteinander verwechselt werden dürfen

**Spezifikation:** Der erwartete Mechanismus und das gewünschte Ergebnis sind beschrieben. **Implementierung:** Entsprechender Code oder ein freigegebenes Modell existiert. **Prüfung:** Ein konkreter Test ist mit dokumentierten Eingaben tatsächlich gelaufen. **Freigabe:** Sein Ergebnis gilt für ein genau bezeichnetes Profil. Ein erfolgreicher Test mit deutscher Standard-UI und einer Klasse gibt weder englische Texte noch HD-Modelle, andere Auflösungen oder alle Klassen frei.

Ein Freigabeprofil verbindet Spiel-/Client-Build, Datenpaket, UI-Layout, Sprache, Auflösung/DPI, Tastenprofil, Klasse/Skillung, erlaubte Gebiete, aktives Modellpaket und Hardware-/Firmwareversion. Die technische Matrix bekommt pro Profil einen Status: `spezifiziert`, `in Arbeit`, `implementiert, ungeprüft`, `geprüft`, `freigegeben`, `blockiert` oder `bewusst zurückgestellt`. Ein nicht vorhandener Testserver ist ein Blocker für interaktive Forever-Abnahmen; er verhindert weder Datenprüfung noch Replay-Auswertung oder Protokolltests.

## 9.2 Testebenen und ihre Aussagekraft

| Ebene | Was tatsächlich geprüft wird | Was diese Ebene nicht beweist |
|---|---|---|
| Deterministische Logik | Budgets, Schutzlisten, Questgraphen, Klassenprioritäten, Retry-Grenzen, Zustandsübergänge und Guardrails an benannten Fällen | Dass OCR oder ein realer Client diese Zustände zuverlässig liefert |
| Recorder-/Datenprüfung | Zeitbasis, VFR-Zuordnung, Fokusgrenzen, Tastenrekonstruktion, Geometriewechsel, Ausschluss unbrauchbarer Abschnitte | Dass aus den Daten trainierte Aktionen im Spiel erfolgreich sind |
| Offline-Replay | Wahrnehmung auf bekannten und zurückgehaltenen Sequenzen, Unsicherheit, Frischeprüfung, Planervorschläge im Shadow-Modus | Dass eine abweichend gewählte Aktion die aufgezeichnete Zukunft verursacht hätte; Replays sind keine interaktive RL-Umgebung |
| Reaktiver Software-Simulator | Aktionsverträge, Rückmeldungen, Timeout, Abbruch, Transaktionsunsicherheit und Orchestrierung mit kontrollierbaren Fehlern | Echtes WoW-Kampfverhalten, Physics, Netzlatenzen oder visuelle Übertragbarkeit |
| Hardware-in-the-loop | Tatsächliche HID-Reports an einer isolierten Testanwendung, Taste halten/freigeben, USB-/UART-Fehler, Not-Aus, Fokuswechsel | Dass „Taste losgelassen“ einen spielinternen Autolauf oder Autoangriff beendet |
| Autorisierter interaktiver Spieltest | Geschlossener Regelkreis mit Kamera, Bewegung, tatsächlichen UI-Zuständen und verifiziertem Aufgabenresultat | Übertragbarkeit auf einen anderen Build, andere Klasse oder nicht getestete Weltregion |

Tests können einen gesonderten Beobachter als Bewertungsinstanz verwenden, sofern die autorisierte Umgebung ihn zulässt. Er darf beispielsweise den Sollzustand einer Testinstanz kennen. Diese Wahrheit fließt ausschließlich in die Auswertung; sie darf niemals als zusätzliches Beobachtungsmerkmal in die visuelle Laufzeit oder deren Policy-Trainingseingaben gelangen. Explizit dokumentierte Labels, Rewards und Resetbedingungen des Auswerters bleiben hiervon getrennt. Trainings-/Testdaten und Testinstrumentierung werden so markiert, dass dieser Unterschied überprüfbar bleibt.

## 9.3 Aufbau eines konkreten Testfalls

Jeder Testfall enthält: referenzierte Anforderungs-IDs; festes Freigabeprofil; Ausgangszustand; erlaubte Eingaben; beobachtbares Erfolgskriterium; verbotene Nebenwirkungen; Zeit-/Retry-Grenzen; zulässigen Abbruch; erwartete Unsicherheit; benötigte Testebene; Ergebnis und Evidenzpfad. „Nicht sicher genug, deshalb pausiert“ ist in einem Negativtest ein Erfolg. Im Positivtest darf es nicht als abgeschlossene Aufgabe gezählt werden.

Beispiel `QUEST-DELIVER-01`: freigegebene Botenquest bei bekanntem NPC abgeben. Vorbedingungen: Auftrag im Questlog vollständig, genauer Ziel-NPC visuell ausreichend bestätigt, keine offene Transaktion, Taschenpuffer vorhanden. Erfolg: Quest aus aktivem Log entfernt und mindestens die für dieses Szenario festgelegten sichtbaren Belohnungsänderungen bestätigt. Negativvarianten: gleichnamiger NPC, voller Rucksack, Dialog nach Größenänderung verschoben, Reward-Auswahl unlesbar, Abschlussfeedback verzögert. Bei unklarem Resultat wird zuerst neu eingelesen; die Abgabe wird nicht blind erneut ausgelöst. Nicht beobachtbare Nebenwirkungen werden als unbestätigt dokumentiert.

## 9.4 Technische Abdeckungsmatrix A1–A8

| Kategorie | Punkte | Hauptmechanismus | Repräsentativer Positivtest | Repräsentativer Negativ-/Fehlertest | Erstes Gate |
|---|---:|---|---|---|---|
| A1 Operator-UI | 12 | WPF-Anzeige und ein gemeinsamer Sitzungsautomat | Ziel wählen, Shadow starten, pausieren; UI zeigt Owner, letzte Beobachtung und nächste Aktion korrekt | Not-Aus bei blockierter Modellinferenz; UI unterscheidet Pause angefordert, Ausgabe gesperrt und neutraler HID-Report bestätigt; fehlende Bestätigung wird als Unsicherheit gezeigt | P1 |
| A2 Skript/ML-Aufteilung | 11 | Typisierte Vorschläge und deterministische Autorisierung | Modell schlägt erlaubtes Seitwärtsmanöver vor; Regelrotation entscheidet weiter über Zauber | Modell liefert Verkauf, überlange Aktion oder unbekannten Befehl; Schema und Guardrail lehnen ab | P1 Verträge, P2/P3 Fachfähigkeiten |
| A3 Stil | 16 | Recorder-Parameter, Kontextregeln, abschließendes Gate | Mausprofil variiert eine sichere Cursorfahrt, Zielpunkt/Deadline bleiben erfüllt | Stilpause bei Add, verspätetes Interrupt oder Fehlklick nahe Bindungsdialog werden verworfen | P3 |
| A4 Recorder | 8 | Datenvalidierung und kausale Normalisierung | Verifizierter VFR-Abschnitt erzeugt rekonstruierbare Beispielsequenz | Fokuswechsel, fehlendes Key-up, stop-gap, Geometry-Wechsel mitten im Klick; Abschnitt maskieren/verwerfen | P1 Datenvertrag, P3 Trainingsnutzen |
| A5 YouTube | 7 | Herkunftsfilter, CV, Wissenskandidaten, IDM | Zugelassenes, passendes Material verbessert zurückgehaltene CV-Szenen | Falscher Build, Jump-Cut, Overlay, unklarer Rechts-/Zugriffsstatus; kein Training bzw. Quarantäne; nie Motorikexport | P4 |
| A6 Zentral | 9 | Versionierte Artefakte und Freigabeautomat | Zwei Standorte laden ein kompatibles freigegebenes Bundle und melden Prüfsummen | Abbruch beim Download, inkompatibles Modell, Konflikt zweier Wegpunkte, widerrufenes Release; kein halber Zustand | P4 |
| A7 Pico | 12 | Protokoll, Firmwarezustand, Lease, Not-Aus | Tastensatz und Mausbewegung kommen genau entsprechend Protokoll an | Host hängt, gültiger Heartbeat ohne aktuelle Wahrnehmung, doppelte Nachricht, USB-Ausfall, physischer Not-Aus | P1 |
| A8 Plattform | 11 | Capture, Datenversionen, Audit, Freigabeprofil | Build-/UI-Profil laden, Aktion mit Evidenz von Beobachtung bis Resultat verfolgen | Unbekannter Build, Capture-Thread liefert alte Frames mit neuen Empfangszeiten, fehlende Berechtigung | P1, danach verpflichtend |

## 9.5 Fachliche Abdeckungsmatrix B01–B22

Die folgenden Szenarien sind Testfamilien. Sie ersetzen nicht die spätere Prüfung jeder relevanten Einzelanforderung aus der CSV. Ein Kategoriehäkchen allein ist kein Abnahmenachweis.

| Kategorie | Punkte | Mechanismus und Positivszenario | Negativfall / zu beweisende Sperre | Ausbau |
|---|---:|---|---|---|
| B01 Wahrnehmung/UI | 26 | CV/OCR plus kalibrierte Regeln: aktive Welt, Lebensbalken, Zielrahmen, GCD und Dialog erkennen; unsichere Werte explizit markieren | Verdeckung, abgeschnittener Tooltip, fremdes Layout, OCR-Verwechslung und widersprüchliche Frames dürfen keinen sicheren Zustand vortäuschen | P1 Basis, Varianten einzeln |
| B02 Bewegung/Kamera | 24 | Kurze deterministische Bewegungsprimitive; Weg- und Kameraänderung visuell messen; Hinderniskorrektur später als ML-Vorschlag | Fensterwechsel bei gehaltener Taste, modaler Dialog, Abgrund, Wasserübergang, Knockback; Abbruch muss vor Fortsetzung neu orientieren | P1 ebenes Testfeld, P2/P3 Ausbau |
| B03 Navigation | 27 | A*/Wegpunktgraph plus visuelle Positionshypothese: bekannte kurze Route und Rückweg erreichen | Gleich aussehende Gänge, falsches Stockwerk, blockierter Zugang, verlorene Lokalisierung, mehrere erfolglose Unstuck-Versuche; begrenzter Abbruch | P2 kurze Routen, danach Gebäude/Höhlen |
| B04 Reisen | 19 | Kosten-/Zeitplanung und Automaten: einen freigeschalteten Flug wählen, Flugzustand und richtige Landung bestätigen | Falscher Hafen, verpasste Abfahrt, unerwartete Kosten, Ruhestein noch gesperrt; keine unbestätigte Anschlussroute | P2 in separaten Transportpaketen |
| B05 Interaktion | 16 | Zielerkennung plus Dialogautomat: richtigen NPC ansprechen und definierte reversible Option wählen | Überlagerte NPCs, Reichweitenfehler, Ziel bewegt sich, Schlüssel fehlt, Angriff während Kanal; kontrolliert abbrechen | P2 |
| B06 Quests | 44 | Questgraph und Zustandsautomat: eine Boten-, Tötungs- und Sammelquest jeweils vollständig verifizieren | Falscher Mob ohne Zähleranstieg, volle Taschen, fehlende Folgequest, Escort stirbt, Timer endet; kein unbegrenzt wiederholter Versuch und kein unfreigegebener Questabbruch | P2 einfache Typen, komplexe Typen einzeln |
| B07 Zielauswahl | 18 | CV-Tracking plus Filter: freigegebenen questrelevanten Einzelgegner in zulässiger Gefahr auswählen | Gleicher Name bei anderem Ziel, fremd getaggt, CC, Elite, untargetable; bei unsicherer Identität kein Pull | P2 |
| B08 Kampf | 31 | Regelrotation/Ressourcen-/Interruptlogik; ML nur Taktik: isolierten Kampf gewinnen, Ende bestätigen | Add, falsches Ziel, GCD noch aktiv, Reichweite/LOS, Ressourcenmangel, Bodeneffekt; keine verbotene AoE oder verspätete Stilaktion | P2 eine Rotation, P3 taktische Varianten |
| B09 Klassen | 47 | Buildgebundene Fähigkeiten-/Haltungs-/Rollenpakete; je Klasse eigene Positivszenarien | Veraltete Fähigkeitsränge, unzulässige Form, fehlender Begleiter/Reagenz und unbelegte Forever-Abweichung; keine Freigabe durch Tests anderer Klassen | P2+ eine Klasse nach der anderen |
| B10 Überleben | 26 | Feste Schwellen, Regenerationsautomat, begrenzte Fluchtbewertung: Heilung, sicherer Rückzug und erlaubte Wiederbelebung | DoT während Verband, Respawn auf Pausenpunkt, Flucht in Adds, Hardcore-Tod; keine Freigabe nicht beobachteter Sicherheit | P2, ML-Fluchtbewertung P3 |
| B11 Loot | 16 | Lootautomat und Schutzregeln: freigegebene Leiche öffnen, Gold/Items erfassen und Zugang prüfen | Aggro, voller Rucksack, fremde Leiche, Bindungsdialog, Gruppenwurf mit unbekannter Rolle; pausieren oder passen gemäß Profil | P2 Solo, Gruppen später |
| B12 Inventar | 22 | OCR/Slotmodell und exakte Rechnung: Stapel teilen, Gegenstand verschieben, freien Platz bestimmen | Automatische Sortierung ändert Slot, ähnlich aussehendes Questitem, unklarer Transfer; kein doppelter Transfer oder geschützter Verkauf | P2 |
| B13 Ausrüstung | 22 | Buildgebundene Stat-/Set-/Slotregeln: zulässiges Upgrade als komplette Kombination bewerten und anlegen | Unvollständiger Tooltip, Bindung, einzigartig, Offhand-Konflikt, Ersatzset; kein irreversible Entscheidung aus bloßem Icon | P2+ je Rolle |
| B14 Entwicklung | 23 | Entwicklungs-/Talentgraph: Stufenaufstieg erkennen, freigegebenen Rang lernen, Aktionsleiste prüfen | Fehlende Goldreserve, falscher Trainer, Talentvoraussetzung, Respec ohne Freigabe; kein unkontrolliertes Weiterleveln | P2+ Levelbereiche; Endgame separat |
| B15 Versorgung/Bank/Post | 19 | Transaktions- und Empfängerregeln: definierte Kaufmenge, Reparatur und Banktransfer mit Gold-/Bestandsabgleich | Lag nach Commit, veränderte Preise, unerwartete C.O.D., ähnlich geschriebener Empfänger; Wiederholung bis Klärung blockieren | P2 Händler, Bank/Post eigenes Paket |
| B16 Sammeln/Angeln | 17 | CV-Ereignisdetektion plus Automat: verfügbares Vorkommen und später Schwimmer/Biss erkennen | Fehlendes Werkzeug, Vorkommen belegt, Attacke während Sammeln, volles Inventar, falscher Biss; sauber beenden | P2+ pro Beruf |
| B17 Herstellung | 26 | Rezept-DAG und Material-/Kostenrechnung: Zwischenprodukte in korrekter Menge herstellen | Fehlende Station, geändertes Rezept, Unterbrechung, knappe Zutaten; nach Bestandsabgleich fortsetzen, Beruf nie ungefragt verlernen | P2+ pro Beruf |
| B18 Wirtschaft | 6 | Deterministische Reservierung: Ausgabe nur im verbleibenden Budget und Preisrahmen | Zwei gleichzeitig reservierte Ausgaben, OCR-Dezimal-/Goldfehler, Preissprung; keine Budgetüberschreitung | P2 Budget, AH offen |
| B19 Erkundung/Ruf | 16 | Ziel-/Zugangsgraph: Gebietsentdeckung oder Rufziel anhand sichtbarer Änderung verifizieren | Falscher Build/Zephras-Annahme, Rufverlust anderer Fraktion, fehlender Schlüssel, Ziel bereits erreicht; stoppen oder sperren | P2+ Gebietspakete |
| B20 Wiederaufnahme | 20 | Begrenzter Fehlerautomat: temporären Reichweitenfehler korrigieren, nach zulässigem Relog neu einlesen | Freeze, unbekannter Dialog, Patch, unklarer Kaufstatus, Retry-Limit; blockieren statt fortlaufend drücken | P1 Grundfehler, P2 fachliche Recovery |
| B21 Profile/Sitzungen | 9 | Identitäts-/Sitzungsautomat: exakt freigegebenes Profil und Zeitlimit anwenden | Ähnliche Charakternamen, Serverwechsel, offener Handel beim Ende, manuelle Übernahme; keine automatische Wiederaufnahme | P1 Sitzungen, Auswahl/Wechsel später |
| B22 Sicherheit/Abnahme | 8 | Deterministischer Owner/Lease/Guardrail: jede Aktion hat aktuelle Quelle, Erlaubnis und Abschlussstatus | Human input, Kill, abgelaufene Beobachtung, irreversibler Vorschlag; Eingaben sperren und Ursache lückenlos protokollieren | P1, jedes Paket |

## 9.6 Klassenpakete B09: neun getrennte Mindestprüfungen

| Klasse | Positiver Funktionsnachweis | Entscheidender Negativfall |
|---|---|---|
| Krieger | Haltungswechsel, passende Fähigkeit und Ressourcenreserve korrekt | Sturmangriff in nicht als frei bestätigten Zielraum blockieren; falsche Haltung nicht als Erfolg werten |
| Paladin | Siegel/Richturteil und rollenbezogene Heil-/Schutzpriorität | Immunität mit problematischem Bedrohungswechsel im Gruppenprofil nicht blind auslösen |
| Jäger | Begleiter ansetzen, zurückrufen/passiv, Fernkampfabstand; Futter/Munition nur falls Build verlangt | Haustier pullt außerhalb freigegebenen Bereichs, fehlende Munition, CC-Ziel im Mehrfachschuss |
| Schurke | Kombopunkte am bestätigten Ziel, Verstohlenheit und erlaubter Finisher | Nach Zielwechsel alte Kombopunkte nicht übernehmen; Fluchtfähigkeit nicht als garantierte Sicherheit interpretieren |
| Priester | Rang-/Manawahl, Schild und Heilung im freigegebenen Profil | Furcht mit unsicherem Fluchtgebiet blockieren; Schattenform-Beschränkung respektieren |
| Schamane | Passende Totems innerhalb beobachtbarer Reichweite und regelkonforme Schocks | Totemrückruf nur bei im Build bestätigter Fähigkeit; keine Totems mit unklarem zusätzlichem Aggro-Risiko |
| Magier | Frost-/Feuer-/Arkanpaket getrennt; Verwandlung schützen und Distanz halten | Eigenes CC durch Schaden brechen, unfreigegebenes Portalziel, Nahrung auf falscher Ressource |
| Hexenmeister | Passender Dämon, DoTs und Splitterbestand | Aderlass unter Lebensgrenze sperren; Dämonenangriff trotz verlorenem Ziel abbrechen |
| Druide | Gestaltwechsel mit Ressourcen-/GCD-Prüfung, gültige Fähigkeiten in neuer Form | Menschengestalt-Zauber in Katzenform, unbestätigte Mondkin-Verfügbarkeit, falsche Ressourcenanzeige |

Volksfähigkeiten, neue Volks-Klassen-Kombinationen und Forever-spezifische Anpassungen erhalten eigene Datenversionen und Prüffälle. Klassennamen allein dürfen keine Vanilla-/Classic-Mechanik als gültig voraussetzen.

## 9.7 Metriken und belastbare Gates

**Wahrnehmung:** Kritische Fehlfreigaben, Abstentionsrate, Genauigkeit wichtiger Felder, Kalibrierung der Sicherheit, Ergebnisse pro UI-/Build-/Klassen-Slice und tatsächliches Alter der verwendeten Frames. Reine Detektions-mAP reicht für einen falsch erkannten Goldbetrag nicht aus. Ein stationärer Spielausschnitt darf nicht nur wegen identischer Pixel zum Freeze erklärt werden; Capture-Liveness und Bildinhalt sind getrennte Signale.

**Aufgaben:** Vollständig verifizierte Erfolge pro gestarteter Episode, legitime Sperren, unbegründete Abbrüche, Median/p95 Abschlusszeit, Eingriffsbedarf, Wiederholungen und Fehlerursachen. Auswertung pro Use-Case und Profil; ein guter Loot-Wert darf eine gefährliche Posttransaktion nicht verdecken.

**Hardware/Sicherheit:** Zeit vom beobachteten Fokusverlust/Not-Aus bis zum neutralen HID-Report, maximale Haltedauer ohne gültige Lease, nach Sperrung noch gesendete Reports, doppelte relative Mausbewegungen und illegaler Owner-Wechsel. Zeiten werden am Empfänger gemessen; ein Host-Log „ReleaseAll aufgerufen“ ist kein Beweis der Zustellung. Ein physisch getrennter oder blockierter USB-Pfad kann keine zugestellte Freigabe garantieren; diese Fehlerklasse muss im Restrisiko verbleiben.

**ML-Nutzen:** Dieselben Szenarien mit regelbasierter Baseline, mit ML und mit ausgeschalteter Stilvariation vergleichen. Ein Modul wird nur freigegeben, wenn es den vorgesehenen Nutzen zeigt und das festgelegte Sicherheits-/Regressionsbudget in jedem kritischen Slice einhält. Kein pauschales Gesamtscore-Gate.

**Vorgeschlagene Anfangsgates:** Für P1 ein kleines, dokumentiertes Set aller wesentlichen Abbruchklassen und ihrer relevanten Kombinationen ohne kritische Fehlfreigabe. Für die erste interaktive P2-Aufgabenkette beispielsweise 30 vorab festgelegte, unabhängig gestartete Positiv-Episoden über mehrere Startzustände, davon mindestens 27 vollständig verifizierte Erfolge und null kritische Grenzverletzungen. Sämtliche gestarteten Versuche zählen; nachträglich nur erfolgreiche Episoden auszuwählen ist unzulässig. Negative Sperr- und Fehlerfälle werden zusätzlich als eigene Testmenge ausgewertet. Diese Zahl dient der technischen Erstabnahme, nicht dem Nachweis seltener Fehler. Die endgültigen Stichprobenumfänge werden aus geforderter Zuverlässigkeit und tatsächlich unterstützten Varianten abgeleitet. Unter der vereinfachenden Annahme unabhängiger Bernoulli-Versuche mit gleicher Fehlerrate ergibt sich aus (1 − p)^n = 0,05 die einseitige 95%-Obergrenze p = 1 − 0,05^(1/n), näherungsweise 3/n. Bei n = 30 und keinem Fehler liegt sie also noch bei rund 9,5 %. Korrelierte Frames oder systematisch fehlende Szenariotypen erfüllen diese Annahme nicht.

Timingwerte, Erfolgsgrenzen und Retry-Limits werden vor der jeweiligen Messung festgelegt. Nachträgliches Verschieben der Grenze, bis ein Release besteht, ist eine Änderung des Freigabeprofils mit eigener Begründung. Regression bedeutet nicht „es kann mathematisch nie schlechter werden“: vorgeschlagen werden harte Nulltoleranz für neue kritische Fehlhandlungen, pro Slice definierte Nichtunterlegenheitsgrenzen für Leistung, gleiche Testsplits und weiterhin gepinnte Rückfallversion.

## 9.8 Patch-Erkennung und Testauswahl

Eine Freigabe ist an das vollständige Kompatibilitätsbündel gebunden. Build-/Asset-/UI-Merkmale ändern sich: betroffene Funktionen gehen zunächst auf `nicht validiert`. Unveränderte Komponenten behalten ihre vorhandenen Nachweise; sie werden nicht pauschal neu geschrieben. Tests werden anhand berührter Verträge und Anforderungs-IDs ausgewählt. Ein Rezeptdatenupdate benötigt Material-/Transaktionstests der betroffenen Rezepte, kein erneutes Training aller CV-Modelle. Ein HID-Protokollwechsel betrifft dagegen sämtliche Ausführungspfade.

Ein fehlender offensichtlicher UI-Unterschied beweist keinen unveränderten Spielbuild. Ein unbekannter Build wird nicht per Bildähnlichkeit still freigegeben. Der lokale Testprofil-Manifest und beobachtbare Versionsindikatoren müssen zusammenpassen. Falls keine belastbare Versionsidentifikation existiert, bleibt die betroffene Freigabe ein dokumentierter manueller Schritt.

# 10. Risikoanalyse und stufenweise Umsetzung

## 10.1 Risiken, die den Start bestimmen

| Risiko / ungeklärte Annahme | Konkrete Folge | Frühe Entscheidung oder Nachweis |
|---|---|---|
| Kein konkret freigegebener Forever-Testbuild | Fähigkeiten und Regeldaten können nicht geschlossen geprüft werden | Vor P2 interaktiv genaues Build-/Client-/Testprofil und Startzustand beschaffen; Replayarbeiten laufen unabhängig weiter |
| Bestehender Recorder nur im Katalog beschrieben | Export kann andere Spalten/Zeiten oder Qualitätsflags liefern | Reale Beispielsitzung und Schema lesen; Zeit-/Fokus-/Inputrekonstruktion vor Modelltraining prüfen |
| 3D-Position und interne Ziel-ID visuell nicht eindeutig | NavMesh und Zielprüfung können falsche Gewissheit erzeugen | Beobachtbare Positionshypothesen, Zonen-/Ebenen-ID, visueller Track statt behaupteter interner GUID; Unsicherheit sperrt |
| Gleiche Taste bedeutet mehrere Spielzustände | Release-All stoppt Autolauf/Autoangriff nicht sicher | Toggle-Eingaben im MVP vermeiden; explizite Zustandserkennung und Abbruchtests ergänzen |
| Lebender Heartbeat trotz toter Wahrnehmung | Pico hält weiter, obwohl Entscheidungsbasis veraltet ist | Lease an Fortschritt gültiger Beobachtung und gültiger Steuerautorität binden |
| Unklare Transaktion nach Lag | Doppelter Kauf/Verkauf oder falsches Item | Commit-Unsicherheit als eigenen Zustand behandeln; neu einlesen, niemals blind wiederholen |
| Hoher Katalogumfang | Neue Plattformarbeit verdrängt die erste funktionierende Aufgabe | Kleine, stabile vertikale Aufgabenkette; Phase 2 über viele kleine Fähigkeitspakete ausbauen |
| Humanisierung verschlechtert Reaktion | Stil verzögert notwendige Heilung oder Abbruch | Neutralprofil zuerst; maximale Restzeit und Kontextsperren; experimentelle Stilmodule separat |
| YouTube-Daten sind anderer Build/geschnitten | Falsche Wissensdaten und unzuverlässige IDM-Labels | Quarantäne, Quellen-/Versionsbelege, Rückhalten eigener Evaluation; keine Motorikdaten daraus |
| Zentrale fehlerhafte Verteilung | Viele Standorte verlieren gleichzeitig Fähigkeiten | Kompatibles atomisches Bundle, lokaler bekannter Stand, Canary, Rücknahme und Rollbackprobe |
| Sicherheitsstop soll gleichzeitig „sicher parken“ | Bei Fokusverlust würde der Agent weiter andere Fenster steuern | Eingangssicherheit hat Vorrang; sicheres Parken nur solange Wahrnehmung und Autorität gültig sind |

## 10.2 Vier Phasen ohne vier neue Plattformen

Der Masterprompt gibt vier Phasen vor. Sie sind Lieferreihenfolge und Freigabestufen, keine vier getrennten Produkte. Module entstehen im bestehenden Projekt; ein separates Trainingsskript und lokale Artefaktablage genügen zunächst. Der Umfang einer Phase ist nicht automatisch die Vollumsetzung aller Anforderungen, die in ihr erstmals vorkommen. Neue Klasse, Gebiet, Transportart und Questmechanik bilden wiederholbare Ausbaupakete innerhalb der vorhandenen Architektur.

| Phase | Konkretes Ergebnis | Freigabegate | Bewusst später |
|---|---|---|---|
| **P1 Fundament** | Nachvollziehbarer Bildschirm→Beobachtung→Aktion→HID→Verifikation-Pfad; Recorderimport; Simulator; einfacher Operator; Autorität/Not-Aus; minimales Profilmanifest | Reales Beispielmaterial ist korrekt rekonstruierbar; keine Eingaben bei Sperrbedingungen; neutraler HID-Zustand und Latenz an Testanwendung belegt; jeder Vorschlag zurückverfolgbar | Keine große Klassenbibliothek, kein RL, keine zentrale Cloudplattform |
| **P2 Wissen und Skripte** | Eine Klasse, ein Gebiet, eine UI, wenige Questtypen; regelbasierter Kampf, kurze Route, Loot und Versorgung mit Schutzregeln | Definierte Aufgabe in autorisierter interaktiver Umgebung wiederholt abgeschlossen; erfolglose/unsichere Fälle stoppen korrekt; geforderte Gold-/Itemgrenzen eingehalten | Level 1–60 aller Klassen, komplexe Dungeons/Raids, AH und Post ohne eigene Spezifikation |
| **P3 Recorder-Lernen und Stil** | Ein klar gemessener Engpass, etwa lokales Umgehen oder Kiting, wird durch eigenes IL verbessert; vier Stilbereiche einzeln verfügbar | Auf zurückgehaltenen eigenen Sitzungen und interaktiven Szenarien nachweisbarer Nutzen gegenüber P2; Guardrails bleiben wirksam; neutraler Fallback funktioniert | Keine Pflicht, alle Regeln durch Modelle zu ersetzen; RL nur nach ausreichender interaktiver Trainings-/Testumgebung |
| **P4 Verteiltes Lernen und YouTube** | Mindestens zwei Standorte tauschen genehmigte Erfahrungen und versionierte Wissens-/Modellpakete aus; ergänzende Video-Pipeline | Unterbrochener Sync, Konflikte, inkompatible Pakete, Canary und Rollback getestet; YouTube-Zusatz zeigt separaten CV-/Wissensnutzen ohne Stil-Leakage | Federated Learning, verteiltes GPU-Training oder komplexe Streamingplattform nur bei gemessenem Bedarf |

P1 endet zuerst mit einer ungefährlichen Mini-Aufgabe: in der isolierten Testanwendung bzw. freigegebenen sicheren Spielszene einen beobachtbaren UI-Zustand erkennen, eine begrenzte Eingabe ausführen, die Wirkung bestätigen und kontrolliert stoppen. P2 erweitert denselben Regelkreis zu „bekannte kurze Route → freigegebener Questgeber → einfache Quest → verifiziertes Ziel → Loot → Abgabe“. Nicht jeder Start muss eine vollständige Quest unterstützen; Teilfähigkeiten werden nacheinander freigegeben. Kein Neustart ist erforderlich, sobald die erste Annahme nicht stimmt: Der betroffene Adapter oder Datenvertrag wird mit dokumentierter Entscheidung korrigiert.

## 10.3 Erste zwölf umsetzbare Arbeitspakete

| Reihenfolge | Arbeitspaket / klarer Umfang | Fertig, wenn … | Abhängigkeit |
|---:|---|---|---|
| 1 | Katalog-Snapshot, IDs und Minimalprofil-Entwurf | Build, UI, Sprache, Klasse, Umgebung und explizite offene Punkte in einem Manifest stehen; Original bleibt unverändert | keine |
| 2 | Einen echten Recorder-Export untersuchen | Tatsächliche Spalten, Clock-Relation, Fokus-/Geometry-Ereignisse und Unsicherheitsbeispiele dokumentiert sind | Zugriff auf einen Export |
| 3 | Zustands- und Aktionsverträge festlegen | Alter, Herkunft, Unsicherheit, Vor-/Nachbedingungen, Timeout und Abbruchgründe maschinenlesbar sind | 1–2 |
| 4 | Replay-Reader plus schlichte Prüfansicht | Eine Referenzsitzung zeitlich korrekt abspielbar ist und markierte Ereignisse zugeordnet werden | 2–3 |
| 5 | Reaktiven Simulator-Executor und Auditpfad bauen | Erfolg, Timeout, Abbruch und unklarer Commit gezielt auslösbar und protokolliert sind | 3 |
| 6 | Steuerautorität und Guardrails vor Ausführung | Stopp/Fokus/Frische/manuelle Übernahme jede laufende Aktion begrenzen; Wiederanlauf explizit ist | 3, 5 |
| 7 | Pico-Protokoll/Firmware an Testanwendung | Leaseablauf, Duplikat, Not-Aus, Sequenzwechsel und reale HID-Freigabe nachgewiesen sind | 5–6; Hardware |
| 8 | Minimale visuelle Zustandsleser und Kalibrierung | Für das eine Profil Weltzustand, eigene Ressourcen, Ziel/Modalität und Framealter zuverlässig bzw. unsicher ausgegeben werden | 1, 4 |
| 9 | Kurze Bewegung und sichere NPC-Interaktion | Beobachtete kleine Zieländerung/NPC-Dialog erfolgreich verifiziert oder sauber abgebrochen wird | 6–8; interaktive Umgebung |
| 10 | Eine einfache freigegebene Botenquest orchestrieren | Annahme, Fortschritt, Wiederaufnahme und Abgabe ohne Kampfabhängigkeit und ohne unbeschränkte Retries nachvollziehbar sind | 9; verifizierte Questdaten |
| 11 | Eine Basisrotation, Loot und Versorgung integrieren | Abgeschlossener Einzelkampf, verifiziertes Loot und erlaubter Einkauf in derselben Kette funktionieren | 8–10; Klassendaten |
| 12 | P2-Baseline freigeben und einen ML-Engpass auswählen | Ergebnisse/Fehler in festen Szenarien belegt sind und genau ein P3-Experiment eine messbare Hypothese hat | 11 |

Die Arbeitspakete werden bei Bedarf so geteilt, dass ein einzelner Review eine klar prüfbare Verhaltensänderung umfasst. Zeitprognosen wären ohne tatsächlichen Recorderstand, Buildzugang und Implementierungsumfang nicht belastbar. Ein fehlender Export oder Testclient wird als konkreter Blocker mit Owner und nächster Auflösungsaktion dokumentiert, nicht durch Annahmen oder weitere Frameworkentwicklung verdeckt.

## 10.4 Wie der Projektstand klein und verlässlich bleibt

Eine einzige Statusdatei hält maximal das aktuelle Ziel, freigegebene Fähigkeiten, nächsten Lieferpunkt und echte Blocker fest. Die CSV/Traceability wird durch stabile IDs mit Issues und Testevidenz verknüpft; der komplette Katalog wird nicht in jedes Issue kopiert. Ein Issue benötigt Problem/Ziel, betroffene IDs, wenige Akzeptanzkriterien, Abhängigkeit und Ergebnislink. Die Implementierung beantwortet diese Kriterien, statt gleichzeitig unverbundene Architekturarbeit zu eröffnen.

Architekturentscheidungen werden als kurze ADRs nur dann festgehalten, wenn sie langfristige Verträge beeinflussen: Beispielsweise Zeitbasis, Autoritätswechsel, visueller Positionsbegriff, Transaktionsunsicherheit oder Modellbundle-Kompatibilität. Wiederkehrende Regeln stehen an genau einem Ort; Änderungen verweisen darauf. `current.md`, die Freigabematrix und die Build-/Bundle-Manifeste bleiben konsistent, indem der Abschluss einer Arbeit auch ihren Nachweislink aktualisiert. Ein grüner Unit-Test ersetzt weder eine Datenprüfung noch eine interaktive Freigabe.

Sinnvolle Ablaufgrenze für einen Einzelentwickler: eine aktive Implementierung und eine anschließende unabhängige Prüfung derselben Änderung. Die Zahl neuer Bibliotheken, Dienste oder Agenten ist kein Fortschrittsmaß. Fortschritt ist eine zusätzliche nachweislich beherrschte Fähigkeit innerhalb eines bezeichneten Profils.


## 10.5 Offene Entscheidungen vor der jeweiligen Ausbaustufe

| Zeitpunkt | Zu klären | Bis dahin möglich |
|---|---|---|
| Vor Recorder-Integration | Tatsächlicher Code-/Exportstand, Clock-Relation, Qualitätsflags, Gerätezuordnung | Vertragsentwurf und synthetische Importfehlerfälle |
| Vor Hardwarefreigabe | Genaues Pico-Board, HID-Descriptor, Transport, lokale Fokusüberwachung und gemessene Stopps | Simulator und harmlose Prüf-App |
| Vor erster Forever-Spielaufgabe | Verfügbarer autorisierter Build, UI, eine Klasse, Gebiet und überprüfbare Szenariostarts | Replays, Datenprüfung, Sicherheits- und Protokollabnahmen |
| Vor NavMesh-Ausbau | Zulässige Geometrie, Buildbindung, Koordinatenrahmen und visuelle Positionszuordnung | Landmarkengraph und kurze bekannte Routen |
| Vor vollständigem AH-/Gruppen-/Raidbetrieb | Fehlende fachliche Use-Cases, Rollen, Transaktions-/Kommunikationsregeln, Instanzmechaniken | Die bereits beschriebenen Einzelvoraussetzungen |
| Vor zentralem YouTube-Nachtraining | Zugriffs-/Nutzungsnachweis, Version, geeignete Ableitungen und reproduzierbarer Nutzen | Eigene Recorderdaten und lokale Experimente |

Die Formulierung „keine unbestätigte Aktion“ bedeutet nicht, dass ihr späterer Erfolg bereits bekannt sein muss. Vor der Ausführung müssen Zweck, Mittel, Kontext und Sicherheitsbedingungen freigegeben sein. Die Wirkung wird anschließend geprüft. Eine begrenzte reversible Erkundungsaktion ist damit möglich, sobald sie als eigener Use-Case freigegeben wurde. Unbekannte Fähigkeiten oder neue risikoreiche Gebiete werden dadurch nicht pauschal erlaubt.

## 10.6 Definition von bereit und fertig

Ein Arbeitspaket ist bereit, wenn sein unterstütztes Profil, beobachtbares Ziel, nötige Eingaben, Abhängigkeiten und Abnahmekriterien feststehen. Fehlende Daten werden ausdrücklich als Blocker genannt. Implementierung auf erfundenen Spalten, Koordinaten oder Buildmechaniken ist kein Ersatz.

Ein Paket ist fertig, wenn die konkrete Änderung umgesetzt, auf der erforderlichen Testebene geprüft, unabhängig auf die relevanten Risiken geprüft und mit Anforderungs-/Evidenz-IDs dokumentiert ist. Die Fähigkeit wird nur für die nachgewiesenen Profile freigegeben. Eine reine Daten- oder Konzeptaufgabe hat passende eigene Fertigkriterien und behauptet keine Spielfähigkeit.

---

# Anhang A – Entscheidungsregister für die Umsetzung

Die folgenden Entscheidungen sind die Ausgangsfassung des Konzepts. Bei der Übernahme in ein Repository können sie als kurze ADRs geführt werden. Status „vorgeschlagen“ bedeutet hier: fachlich ausgearbeitet, aber noch nicht am tatsächlichen Codebestand oder an Hardware bestätigt.

| ADR | Entscheidung | Warum | Erneut prüfen, wenn … |
|---|---|---|---|
| 001 | Lokaler modularer Aufbau; Training getrennt startbar | Kurzer Weg zum ersten geschlossenen Regelkreis | Mehrere Standorte tatsächlich synchronisieren müssen |
| 002 | Spielzustand aus Bilddaten; OS-Daten nur für technische Sicherheit | Einheitliche, überprüfbare Laufzeitquelle | Die ausdrücklich erlaubte Schnittstelle im Testprofil verändert wird |
| 003 | Beobachtungen besitzen Zeit, Herkunft und Unsicherheit | Unsichtbares und Veraltetes darf nicht als Wahrheit dienen | Neue Sensoren oder Datenformate hinzukommen |
| 004 | Jede Aktion besitzt Vor-/Nachbedingungen und begrenzte Lebensdauer | Wiederaufnahme, Abbruch und Verifikation bleiben konsistent | Eine neue Fähigkeit nicht in den Vertrag passt |
| 005 | Endgültige Ausgabefreigabe nach Stiltransformation | Stil kann Fristen und räumliche Sicherheit beeinflussen | Eine neue Stilebene eingeführt wird |
| 006 | Zusätzliche Alltagshandlungen sind eigene Aktionsvorschläge | Ein Taschenaufruf oder Sprung ist mehr als ein Mausparameter | Stil neue fachliche Handlungen vorschlagen soll |
| 007 | Visuelle Lokalisierung zuerst in Landmarkengraphen | Ein NavMesh ohne Ortung löst die Eingabesteuerung nicht | Verifizierte Geometrie und belastbare metrische Lokalisierung vorliegen |
| 008 | Unknown-Transaktionen sperren abhängige Ressourcen | Ein neuer Auftrag darf unklar verbrauchtes Budget nicht erneut verwenden | Ein nachweislich idempotenter zulässiger Aktionskanal existiert |
| 009 | Pico ist ausführender Zustandsautomat mit Leases | Modelle und Laufzeitfehler bleiben von der Firmware getrennt | Board, Transport, Firmware oder HID-Descriptor wechseln |
| 010 | Eigenes Recorder-Material ist einzige Quelle persönlichen Stils | Nur dort sind Eingaben, Timing und Bedienerzuordnung prüfbar | Neue eigene Recorderformate hinzukommen |
| 011 | Zentrale Sammlung und Training; vollständige Releasepakete | Nachweise und Rückfallstand bleiben zusammenhängend | Messbarer Bedarf für dezentrale Trainingsverfahren entsteht |
| 012 | Freigabe je Profil und Fähigkeit | „Läuft einmal“ ist keine Freigabe anderer Builds oder Klassen | Unterstützter Umfang erweitert wird |

Ein ADR ist kein zweites Konzeptkapitel. Kontext, Entscheidung, Folgen und Wiederöffnungskriterium genügen. Ein Wechsel wird begründet und mit betroffenen Anforderungs- und Test-IDs verknüpft.

# Anhang B – Beispiele für umsetzbare Datenverträge

## B.1 Minimalprofil

Das folgende YAML ist eine **schematische Vorlage**. Die unbekannten Werte und deaktivierte Freigabe verhindern ausdrücklich, dass dieses Dokument als ausführbare Spielkonfiguration missverstanden wird. Einen Simulator kann ein getrenntes vollständig ausgefülltes Profil freigeben.

```yaml
schema: bakami.profile/1
profile_id: forever-baseline-draft
approved: false
mode: observe

environment:
  kind: authorized-test
  client_build: null
  ruleset_revision: null
  ui_profile: null
  language: null
  allowed_regions: []

character:
  identity: null
  class_profile: null
  enabled_skills: []

control:
  owner: human
  actuator: simulator
  firmware_hash: null
  input_calibration: null
  require_fresh_observations: true

permissions:
  total_spend_limit_minor_units: 0
  protected_item_rules: []
  allowed_recipients: []
  destructive_actions: []

style:
  profile: neutral
  incidental_actions_enabled: false

release:
  runtime_version: null
  knowledge_snapshot: null
  model_bundle: null
  evidence_manifest: null
```

Leere Schutzlisten dürfen in der Implementierung nicht „alles darf verkauft werden“ bedeuten. Solange keine geprüften Verkaufsregeln vorhanden sind, ist Verkauf gesperrt. Ebenso erlauben leere Gebiets-/Empfängerlisten keine beliebigen Orte oder Namen.

## B.2 Semantischer Aktionsvertrag

Beispiel für einen Händlerkauf; die Werte sind illustrativ und entsprechen keinem verifizierten Spielpreis:

```yaml
schema: bakami.action-intent/1
action_id: example-purchase-0001
kind: purchase
profile_revision: example-profile-revision
source_snapshot: example-observation-set
authority_epoch: example-control-session

subject:
  merchant_track: example-visual-track
  item_identity: example-confirmed-tooltip
  quantity: 2
  max_total_minor_units: 500

preconditions:
  - current_focus_is_allowed
  - current_merchant_dialog_matches
  - item_price_quantity_are_confirmed
  - budget_is_reserved
  - inventory_capacity_is_confirmed
  - no_conflicting_unknown_transaction

execution:
  expires_at_monotonic: derived_at_runtime
  style_policy: no_incidental_actions
  retry_policy: reconcile_before_any_new_attempt

verification:
  required_evidence:
    - expected_inventory_increase
    - matching_currency_change
  unresolved_result: unknown
  hold_reservations_until_reconciled: true
```

Die Umsetzung darf eine abstrakte Vorbedingung nicht nur als bereits gesetztes Boolean wiederverwenden. Sie muss die zugehörigen Beobachtungen und ihr Alter beim finalen Gate nachweisen. Beim Budget ist die reservierte Summe Teil einer lokalen konsistenten Buchung.

## B.3 Kleines Issueformat

| Feld | Inhalt |
|---|---|
| Ziel | Ein beobachtbares Verhalten in einem definierten Profil |
| Anforderungsbezug | Bestehende IDs aus der CSV |
| Umfang | Konkreter Adapter, Zustandsübergang oder Fähigkeit |
| Fertigkriterien | Drei bis fünf überprüfbare Positiv-/Negativbedingungen |
| Abhängigkeit | Nur tatsächlich benötigte Vorarbeit |
| Nachweis | Testfall, Ergebnis, Profil-/Buildversion und Evidence-Link |
| Blocker | Ursache, zuständige Person oder Komponente, nächste Auflösungsaktion |

Ein Implementierungsagent liest dieses Issue, den betroffenen Vertrag und gegebenenfalls das relevante ADR. Er erhält keinen Auftrag, währenddessen die gesamte Architektur neu zu entwerfen. Neue Erkenntnisse werden als präzise Änderung an Vertrag oder Entscheidung aufgenommen.

# Anhang C – Anforderungszuordnung und Quellenstand

## C.1 Bedeutung der Begleitdatei

Die Datei **Bakami_Anforderungszuordnung_v1.csv** enthält 572 Zeilen: vier Leitprinzipien, 86 technische und 482 fachliche Punkte. Sie übernimmt jeden Aufzählungspunkt exakt einmal, einschließlich Kategorie, Unterabschnitt, Originalwortlaut und Quellzeile. Die Ursprungsdatei wird nicht umgeschrieben.

Die zusätzlichen Spalten für Mechanismus, erste Phase und Testfamilie sind **Planungsvorschläge**. Sie sind keine automatisch erzeugten Abnahmen. Individuelle Testfall- und Evidenzfelder bleiben zunächst leer; das Feld für einen vorhandenen individuellen Testnachweis steht auf falsch.

Die IDs wurden einmalig für den Katalogstand 3.1 vergeben. Bei Umordnung bleiben sie erhalten. Bei einer Aufteilung entstehen nachvollziehbare Unteranforderungen, ohne die ursprüngliche Anforderung zu verlieren. Die vorhandenen IDs werden nicht anhand neuer Zeilennummern neu generiert.

Die Datei ist als UTF-8 mit BOM und Semikolon-Trennzeichen geschrieben. Damit lassen sich deutsche Anforderungstexte und lange Beschreibungen in üblichen Tabellenprogrammen getrennt anzeigen. Die Prüfmatrizen in Kapitel 9 sind dagegen die lesbare Übersicht über alle Kategorien.

## C.2 Quellen und Abgrenzung

Alle folgenden Quellen wurden für dieses Konzept am 11. Dezember 2026 eingesehen. Sie belegen die jeweils genannten Schnittstellen, Hardwareeigenschaften oder wissenschaftlichen Methoden. Die Kombination dieser Bausteine, alle Bakami-Verträge, Schwellwerte, Prioritäten und Phasen sind eigene Entwurfsentscheidungen. Die Quellen belegen keinen Implementierungsstand von Bakami und keine bestätigte Forever-Spielmechanik.

Die Modellfamilien sind Kandidaten. Eine spätere Implementierung muss Codeversion, Modellgewichte, Lizenzen, Exportweg und Laufzeitkompatibilität konkret festschreiben. Ein Link auf eine fortlaufend aktualisierte Dokumentation ersetzt diesen Versionsnachweis nicht.

| Kennung | Primärquelle | Belegter Bezug |
|---|---|---|
| [S01] | [Microsoft: Screen capture](https://learn.microsoft.com/en-us/windows/apps/develop/media-authoring-processing/screen-capture) | Bildaufnahme, Threading und Frame-Lebensdauer |
| [S02] | [Microsoft: SystemRelativeTime](https://learn.microsoft.com/en-us/uwp/api/windows.graphics.capture.direct3d11captureframe.systemrelativetime?view=winrt-26100) | QPC-bezogener Zeitpunkt des Bildframes |
| [S03] | [Microsoft: Raw Input Overview](https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input) | Gerätebezogene Eingabeereignisse |
| [S04] | [Recast Navigation: offizielles Projekt](https://recastnav.com/) | Geometriebasiertes NavMesh und Detour-Pfadsuche |
| [S05] | [ONNX Runtime: C#](https://onnxruntime.ai/docs/get-started/with-csharp.html) | Inferenz in C# und Laufzeitschnittstelle |
| [M01] | [PaddleOCR, offizielles Projekt](https://github.com/PaddlePaddle/PaddleOCR) | OCR-Bausteine und Exportmöglichkeiten |
| [M02] | [RT-DETR, offizielle Implementierung](https://github.com/lyuwenyu/RT-DETR) | Detektorfamilie, kleinere Varianten, Deployment |
| [M03] | [Ross, Gordon, Bagnell: DAgger](https://proceedings.mlr.press/v15/ross11a.html) | Zustandsverteilung im Imitationslernen, iterative Expertenlabels |
| [M04] | [Schulman et al.: PPO](https://arxiv.org/abs/1707.06347) | Interaktionsbasierter RL-Algorithmus |
| [M05] | [PyTorch: ONNX-Export](https://docs.pytorch.org/docs/stable/onnx) | Export und ONNX-Verifikation |
| [M07] | [Microsoft: RAWMOUSE](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-rawmouse) | Relative/absolute Rohbewegung und Flags |
| [M09] | [FFmpeg: ffprobe](https://ffmpeg.org/ffprobe.html) | Einzelbild-/Streamprüfung |
| [M11] | [YouTube: Terms of Service](https://www.youtube.com/static?template=terms) | Erlaubter Zugriff, Download und automatisierter Zugang |
| [M12] | [Baker et al.: Video PreTraining, NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/9c7008aff45b5d8f0973b23e1a22ada0-Abstract-Conference.html) | IDM-gestütztes Video-Pretraining als Methodenreferenz |
| [M13] | [Ronneberger et al.: U-Net](https://arxiv.org/abs/1505.04597) | Segmentierungsarchitektur als Kandidat, kein Spielbenchmark |
| [H1] | [Raspberry Pi, RP2040 Specifications](https://www.raspberrypi.com/products/rp2040/specifications/) | USB-Controller und UART-Ausstattung. |
| [H2] | [TinyUSB, offizielle Dokumentation](https://docs.tinyusb.org/en/stable/index.html) | CDC-/HID-Geräteklassen. |
| [H3] | [TinyUSB, offizielles HID-Composite-Beispiel](https://github.com/hathach/tinyusb/blob/master/examples/device/hid_composite/src/main.c) | Reportausgabe und Completion-Callback. |
| [H4] | [Raspberry Pi Pico SDK, watchdog.h](https://github.com/raspberrypi/pico-sdk/blob/master/src/rp2_common/hardware_watchdog/include/hardware/watchdog.h) | Hardwarewatchdog und Resetverhalten. |
| [H5] | [Microsoft, SetWinEventHook](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwineventhook) | asynchrone Ereignisse, Nachrichtenloop. |
| [H6] | [Microsoft, GetForegroundWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow) | Vordergrundfenster und möglicher NULL-Zustand. |
| [H7] | [Microsoft, RAWINPUTHEADER](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-rawinputheader) | Eingabe-Gerätehandle und Grenzen. |

## C.3 Eingabestand

- **bakami_gesamtanforderungskatalog (1).md** — SHA-256: `73dcf509f2e224002b6e121caf3daea33799ccaf3ae3dc94b3af376bd7ed7683`.
- **master_prompt_bakami_gesamtkonzept (1).md** — SHA-256: `f9511b78831cf5fb1a0b577c420504c70bca4e0a0f63c2a3b731811837707b87`.

Der Umsetzungsbeginn benötigt als nächstes einen echten Recorder-Referenzexport und ein genau bezeichnetes Testprofil. Fehlt der Forever-Testclient noch, bleiben die Daten-, UI-, Protokoll- und Prüf-App-Arbeiten ausführbar; allein die interaktiven Forever-Nachweise sind bis zur verfügbaren Umgebung blockiert.
