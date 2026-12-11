# Quellenstand vom 11. Dezember 2026

Der Chat enthielt den Masterprompt. Seine beiden Referenzdateien lagen im lokalen Downloadordner unter den folgenden Namen ohne Browser-Suffix `(1)`. Geprüft wurden der Inhalt dieser Dateien und die Übereinstimmung der hier hinterlegten Bytes. Für anders benannte Kopien liegt kein separater Hashvergleich vor.

| Datei | SHA-256 der hier hinterlegten Bytes |
|---|---|
| [Gesamtkonzept v1](Bakami_Gesamtkonzept_v1.md) | `2538e72acdc46858f12fe0291d278337808f3b10f309457bbaeea6d62140ebb9` |
| [Anforderungszuordnung v1](Bakami_Anforderungszuordnung_v1.csv) | `604b0c72392afb4cc8dc8e89f4fc8b5c0c2cf70d56b4e6de0bf70be46be8598b` |

Die Semikolon-CSV enthält vier Leitprinzipien, 86 technische A- und 482 fachliche B-Anforderungen. Jede der 572 IDs kommt einmal vor. Sämtliche Zeilen tragen den Status „Spezifiziert; Implementierung und Prüfung nicht nachgewiesen“. Die Spalten für individuellen Testfall und Evidenz sind leer. Originalwortlaut, Herkunft, Zeilen und Version stehen im Snapshot.

`quelle_sha256` verweist auf den Ursprungskatalog 3.1. Die Prüfung dieses Pakets bezieht sich auf die beiden oben aufgeführten Snapshots. Ein erneuter Vollständigkeitsvergleich mit dem Ursprungskatalog gehört nicht zu diesem Nachweis. Nach Erhalt einer neuen Version eine eigene Provenienzzeile hinzufügen und Änderungen anhand stabiler IDs abgleichen.

Aus der Repositorywurzel beide Prüfsummen, Paketbezüge und Traceability prüfen mit `python tools/workflow/check_catalog.py`.
