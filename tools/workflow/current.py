"""Render the live technical board to stdout or an explicitly named snapshot."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def render(rows, when, project_url, goal, capability):
    def links(group, none):
        return "\n".join(f"- [#{r['number']} {r['title']}]({r['url']})" for r in group) or none

    priority = {"High": 0, "Normal": 1, "Low": 2}
    opened = sorted((r for r in rows if not r["closed"]),
                    key=lambda r: (priority.get(r["priority"], 3), r["number"]))
    def by_status(*states):
        return [r for r in opened if r["status"] in states]

    ready = by_status("Ready")[:3]
    backlog = by_status("Backlog")[:3 - len(ready)]
    upcoming = "\n\n".join(label + "\n\n" + links(group, "")
                           for label, group in (("Ready", ready), ("Backlog, vor Ready noch zu prüfen", backlog))
                           if group)
    sections = [
        ("Projektstand", f"Momentaufnahme vom {when}. Änderungen nach diesem Abruf stehen im [Live-Project]({project_url})."),
        ("Aktuelles Ziel", goal),
        ("Letzte verifizierte Fähigkeit und Umfang", capability or "Für den Produktstand ist hier keine Profilfreigabe dokumentiert."),
        ("Aktive Aufgabe", links(by_status("In Progress", "Review"), "Keine aktive Produktaufgabe.")),
        ("Nächste drei Aufgaben", upcoming or "Keine offenen Kandidaten."),
        ("Blocker", links(by_status("Blocked"), "Kein offenes Issue im Project-Status Blocked.")),
        ("Offene PO-Entscheidungen", links(by_status("Needs PO"), "Kein offenes Issue im Project-Status Needs PO.")),
    ]
    return "\n\n".join(("#" if i == 0 else "##") + f" {title}\n\n{body}"
                        for i, (title, body) in enumerate(sections)) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal", required=True, help="Freigegebenes Ziel aus dem PO-Beschluss")
    parser.add_argument("--project-url", required=True)
    parser.add_argument("--capability", help="Belegte Fähigkeit, Profil und dauerhafter Berichtlink")
    parser.add_argument("--output", type=Path, help="Explizite Zieldatei, sonst stdout")
    args = parser.parse_args()
    from projekt import Project
    rows = Project(ROOT).items()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = render(rows, now, args.project_url, args.goal, args.capability)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(result, end="")


if __name__ == "__main__":
    main()
