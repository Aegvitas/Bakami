"""Verify the frozen sources, issue references and trace rows (stdlib only)."""
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/source"
HASHES = {
    "Bakami_Anforderungszuordnung_v1.csv": "604b0c72392afb4cc8dc8e89f4fc8b5c0c2cf70d56b4e6de0bf70be46be8598b",
    "Bakami_Gesamtkonzept_v1.md": "2538e72acdc46858f12fe0291d278337808f3b10f309457bbaeea6d62140ebb9",
}
ID = re.compile(r"\b(?:G-\d{3}|BK-[AB]\d+-\d{3})\b")
LEVELS = {"daten", "deterministisch", "replay", "simulation", "hardware", "forever"}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=";"))


def validate_trace(rows, ids):
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in ("anforderungs_id", "teilziel", "profil", "testfall", "commit"))
        if key in seen or key[0] not in ids or not row["teilziel"]:
            raise ValueError(f"Unbekannter, leerer oder doppelter Teilnachweis: {key}")
        seen.add(key)
        state = row["status"]
        if state not in {"spezifiziert", "implementiert", "geprüft", "freigegeben", "blockiert"}:
            raise ValueError(f"Unbekannter Status: {state}")
        if state in {"implementiert", "geprüft", "freigegeben"}:
            if not re.fullmatch(r"[a-f0-9]{40}", row["commit"]) or not row["issue"] or not row["pr"]:
                raise ValueError(f"Commit, Issue und PR erforderlich: {key}")
        if state in {"geprüft", "freigegeben"}:
            if (not row["testfall"] or row["testebene"] not in LEVELS or not row["profil"]
                    or not row["evidenz"] or not re.fullmatch(r"[a-f0-9]{64}", row["manifest_sha256"])):
                raise ValueError(f"Unvollständiger Prüfnachweis: {key}")


def main():
    for name, digest in HASHES.items():
        if hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Abweichender Quellsnapshot: {name}")
    rows = read_rows(SOURCE / "Bakami_Anforderungszuordnung_v1.csv")
    ids = {row["anforderungs_id"] for row in rows}
    if (len(rows) != 572 or len(ids) != 572 or sum(i.startswith("G-") for i in ids) != 4
            or any(row["individueller_testnachweis_vorhanden"] != "false" for row in rows)):
        raise ValueError("Unerwarteter Katalogstand")
    packages = json.loads((ROOT / "workflow/packages.json").read_text(encoding="utf-8"))
    seen = set()
    for item in packages:
        refs = set(ID.findall(item["body"]))
        if (not refs or refs - ids or not set(item["dependencies"]) <= seen
                or item["key"] in seen):
            raise ValueError(f"Anforderungs- oder Abhängigkeitsbezug ungültig: {item['key']}")
        seen.add(item["key"])
    if seen != {f"WP{n:02}" for n in range(1, 7)}:
        raise ValueError("Unerwarteter Umfang des Einrichtungspakets")
    validate_trace(read_rows(ROOT / "docs/requirements/traceability.csv"), ids)
    print(f"{len(ids)} eindeutige IDs, 4 Leitprinzipien, 568 Anforderungen. "
          f"{len(packages)} Paketentwürfe und beide SHA-256 geprüft.")


if __name__ == "__main__":
    main()
