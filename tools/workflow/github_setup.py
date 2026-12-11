"""Read and reconcile the GitHub resources declared by the Bakami workflow."""

import json
import os
import re
import tempfile
from contextlib import contextmanager, nullcontext
from pathlib import Path
from urllib.parse import quote

from projekt import (
    FIELD, FIELD_OPTIONS, PROJECT, GitHub, GitHubError, automation_problems, branch_path,
    field_binding, issue_dependencies, load_config, project_fields, project_items,
    project_workflows, repository, unique_named, update_item_field,
)


LABELS = {
    "type:work": "1D76DB", "type:bug": "D73A4A", "type:decision": "6F42C1", "type:capability": "0E8A16",
    "area:recorder": "C5DEF5", "area:runtime": "C5DEF5", "area:hid": "C5DEF5", "area:ml": "C5DEF5",
}
MILESTONES = ("P1", "P2", "P3", "P4")
COLORS = {"Backlog": "GRAY", "Ready": "BLUE", "In Progress": "YELLOW", "Review": "ORANGE", "Blocked": "RED",
          "Needs PO": "PINK", "Done": "GREEN", "High": "RED", "Normal": "BLUE", "Low": "GRAY"}
BUILTIN_STATUS_NAMES = {"Todo", "In Progress", "Done"}
SEED_MARKER = re.compile(r"(?m)^<!-- bakami:seed=(WP[0-9]+) -->\s*$")
VIEW_FIELDS = ("Title", "Status", "Priority", "Milestone", "Labels", "Linked pull requests")
VIEW_SELECTION = (
    "id name number layout filter "
    "configuration { visibleFields(first:100) { nodes { " + FIELD + " } pageInfo { hasNextPage } } } "
    "sortByFields(first:20) { nodes { direction field { " + FIELD + " } } pageInfo { hasNextPage } } "
    "verticalGroupByFields(first:20) { nodes { " + FIELD + " } pageInfo { hasNextPage } }"
)
CHECKS = {"bakami/build-test", "bakami/review", "bakami/evidence"}


class Reporter:
    def __init__(self, apply):
        self.apply = apply

    def change(self, description, perform):
        print(("Anwenden — " if self.apply else "Geplant — ") + description)
        return perform() if self.apply else None


def load_packages(root):
    try:
        packages = json.loads((root / "workflow/packages.json").read_text(encoding="utf-8"))
        keys = [package["key"] for package in packages]
        titles = [package["title"].casefold() for package in packages]
        if keys != [f"WP{i:02}" for i in range(1, 7)] or len(set(titles)) != 6:
            raise ValueError("Genau sechs eindeutige Startpakete WP01–WP06 erwartet.")
        for package in packages:
            if (not package["title"].strip() or not package["body"].strip()
                    or SEED_MARKER.search(package["body"]) or not set(package["labels"]) <= LABELS.keys()
                    or package["milestone"] not in MILESTONES or package["priority"] not in FIELD_OPTIONS["Priority"]
                    or package["status"] != "Backlog" or not isinstance(package["dependencies"], list)
                    or not set(package["dependencies"]) <= set(keys[:keys.index(package["key"])])):
                raise ValueError(f"Ungültiges Startpaket {package['key']}.")
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise GitHubError(f"workflow/packages.json ist ungültig: {error}") from error
    return packages


def seed_issues(packages, issues):
    matching = {}
    for package in packages:
        key = package["key"]
        found = [issue for issue in issues if key in SEED_MARKER.findall(issue.get("body") or "")]
        if len(found) > 1 or any(len(SEED_MARKER.findall(issue.get("body") or "")) != 1 for issue in found):
            raise GitHubError(f"Mehrdeutige Issue-Kennung {key}; bestehenden Entwurf vor der Einrichtung klären.")
        if found:
            matching[key] = found[0]
        elif unique_named(issues, package["title"], "title"):
            raise GitHubError(f"Issue mit Titel von {key} existiert ohne eindeutige Paketkennung. Issue prüfen und Kennung ergänzen.")
    return matching


def rest_list(gh, path, key=None):
    return [item for page in gh.rest(path, paginate=True) for item in (page[key] if key else page)]


def find_project(gh, repo, config):
    owner = repo["owner"]["login"]
    subject = {"User": "user", "Organization": "organization"}.get(repo["owner"]["type"])
    if not subject:
        raise GitHubError("Repository-Inhaber kann keinem GitHub Project zugeordnet werden.")
    result = gh.graphql(f"query($login:String!) {{ owner:{subject}(login:$login) {{ id login }} }}",
                        {"login": owner}, "Project-Inhaber abgleichen")["owner"]
    if not result or result["login"].casefold() != owner.casefold():
        raise GitHubError("Der Project-Inhaber konnte nicht bestätigt werden.")
    projects = gh.pages("$login: String!", f"{subject}(login:$login)", "projectsV2(first:100, after:$after)",
                        PROJECT, "Projects des Repository-Inhabers auflisten", login=owner)
    project = unique_named(list(projects), config["project"]["title"], "title")
    binding = config["project"]
    if binding.get("id") and (not project or project["id"] != binding["id"] or project["number"] != binding["number"]):
        raise GitHubError("Das gebundene Project ist unter seinem Titel beim erwarteten Inhaber nicht eindeutig verfügbar.")
    if project and (project["closed"] or project["title"] != binding["title"]):
        raise GitHubError("Ein geschlossenes oder abweichend benanntes Project verwendet bereits den vorgesehenen Titel.")
    return result["id"], project


def field_change(field, name, empty):
    desired = FIELD_OPTIONS[name]
    if field and (field["name"] != name or field["dataType"] != "SINGLE_SELECT" or field["isIssueField"]):
        raise GitHubError(f"Vorhandenes Feld {name} ist nicht als eigenständiges Single Select verwendbar.")
    original = field["options"] if field else []
    names = [entry["name"] for entry in original]
    if len(set(entry.casefold() for entry in names)) != len(names):
        raise GitHubError(f"Mehrdeutige Auswahloptionen im Feld {name}.")
    extra = set(names) - set(desired)
    if extra and (not empty or name != "Status" or set(names) != BUILTIN_STATUS_NAMES):
        raise GitHubError(f"Feld {name} hat zusätzliche Optionen {', '.join(sorted(extra))}. Belegungen prüfen und bewusst migrieren.")
    if names == list(desired):
        return None
    existing = {entry["name"]: entry for entry in original}
    return [existing.get(option, {"name": option, "color": COLORS[option], "description": ""}) for option in desired]


def ensure_fields(gh, report, project, fields, empty):
    for name in FIELD_OPTIONS:
        field = unique_named(fields, name)
        options = field_change(field, name, empty)
        if options is None:
            continue
        selection = "projectV2Field { " + FIELD + " }"
        if field:
            report.change(f"Optionen von {name} in die vereinbarte Reihenfolge bringen",
                          lambda: gh.mutate("updateProjectV2Field", "UpdateProjectV2FieldInput", {
                              "fieldId": field["id"], "singleSelectOptions": options,
                          }, selection))
        else:
            report.change(f"Project-Feld {name} mit {', '.join(FIELD_OPTIONS[name])} anlegen",
                          lambda: gh.mutate("createProjectV2Field", "CreateProjectV2FieldInput", {
                              "projectId": project["id"], "name": name, "dataType": "SINGLE_SELECT", "singleSelectOptions": options,
                          }, selection))


def views_for(config):
    issues = f"repo:{config['repository']} is:issue"
    return [
        ("Überblick", "board", issues, None, "Status"),
        ("Nächste Arbeit", "table", issues + " is:open status:Ready", "Priority", None),
        ("PO", "table", issues + ' is:open status:"Needs PO",Blocked', None, None),
    ]


def ensure_views(gh, report, config, repo, project, fields, views, *, runnable):
    owner = repo["owner"]
    namespace = "orgs" if owner["type"] == "Organization" else "users"
    # GitHub.com accepts the login in the documented {user_id} path segment.
    endpoint = f"{namespace}/{owner['login']}/projectsV2/{project['number']}/views"
    selected = {name: unique_named(fields, name) for name in VIEW_FIELDS}
    for title, layout, filters, sort, group in views_for(config):
        view = unique_named(views, title)
        missing_fields = any(value is None for value in selected.values())
        if not view:
            def create_view():
                if missing_fields or any(not item["databaseId"] for item in selected.values()):
                    raise GitHubError("Für die Project-Ansichten fehlen die numerischen Feld-IDs aus GitHub.")
                payload = {"name": title, "layout": layout, "filter": filters,
                           "visible_fields": [item["databaseId"] for item in selected.values()]}
                if sort:
                    payload["sort_by"] = [[selected[sort]["databaseId"], "asc"]]
                if group:
                    payload["vertical_group_by"] = [selected[group]["databaseId"]]
                return gh.rest(endpoint, method="POST", payload=payload)
            report.change(f"Ansicht {title} ({layout}, {filters}) anlegen" +
                          (f", Spalten nach {group}" if group else "") + (f", sortiert nach {sort}" if sort else ""), create_view)
            continue
        if view["name"] != title:
            raise GitHubError(f"Vorhandene Ansicht {view['name']} verwendet einen abweichenden Namen für {title}.")
        project_layout = layout.upper() + "_LAYOUT"
        visible = view["configuration"]["visibleFields"]
        if any(page and page["pageInfo"]["hasNextPage"] for page in (visible, view["sortByFields"], view["verticalGroupByFields"])):
            raise GitHubError(f"Ansicht {title} liefert eine unvollständige Einrichtungsansicht. Felder im Project prüfen.")
        field_ids = [item["id"] for item in selected.values() if item]
        changes = {}
        if view["layout"] != project_layout:
            changes["layout"] = project_layout
        if (view["filter"] or "") != filters:
            changes["filter"] = filters
        if not missing_fields and {node["id"] for node in visible["nodes"]} != set(field_ids):
            changes["configuration"] = {"visibleFieldIds": field_ids}
        if changes:
            report.change(f"Ansicht {title} an Layout, Filter und sichtbare Felder angleichen",
                          lambda: gh.mutate("updateProjectV2View", "UpdateProjectV2ViewInput",
                                            {"viewId": view["id"], **changes}, "projectV2View { id }"))
        current_group = [item["name"] for item in (view["verticalGroupByFields"] or {}).get("nodes", [])]
        current_sort = [(item["field"]["name"], item["direction"])
                        for item in (view["sortByFields"] or {}).get("nodes", [])]
        if group and current_group != [group]:
            print(f"Einmalig im Project — {title} → Column field → {group} → Save.")
        if sort and current_sort != [(sort, "ASC")]:
            print(f"Einmalig im Project — {title} → Sort by → {sort}, aufsteigend → Save.")
        if not runnable and missing_fields:
            print(f"Geplant — sichtbare Felder der Ansicht {title} mit den neu angelegten Project-Feldern abgleichen.")


def report_repository(gh, config, repo):
    name = config["repository"]
    branch = config["integration_branch"]
    print(f"Repository — {repo['html_url']} · Default {config['default_branch']} · Integration {branch}"
          f" · Auto-Merge {'aktiviert' if repo['allow_auto_merge'] else 'deaktiviert'}")
    print("Repository-Rechte — " + ", ".join(f"{key}={value}" for key, value in repo.get("permissions", {}).items()))
    try:
        branch_info = gh.rest(branch_path(config))
        print(f"Integrationsref — {branch_info['commit']['sha']} · protected={branch_info['protected']}")
    except GitHubError as error:
        if error.status != 404:
            raise
        print("Integrationsref noch nicht sichtbar. Vor Controllerbetrieb muss der freigegebene Ausgangscommit vorliegen.")
        branch_info = None
    try:
        rules = rest_list(gh, f"repos/{name}/rules/branches/{quote(branch, safe='')}")
        kinds = {rule["type"] for rule in rules}
        required = {check["context"] for rule in rules if rule["type"] == "required_status_checks"
                    for check in rule["parameters"]["required_status_checks"]}
        print(f"Aktive Ruleset-Typen — {', '.join(sorted(kinds)) or 'keine'}")
        print(f"Verlangte Ruleset-Checks — {', '.join(sorted(required)) or 'keine'}")
        if "merge_queue" in kinds:
            print("Merge Queue aktiv. Vor Produktstart den merge_group-Prüfpfad verifizieren.")
        if "pull_request" not in kinds or not CHECKS <= required:
            print("PR- und Check-Gates in aktiven Rulesets fehlen teilweise. Klassische Regeln und docs/github.md prüfen.")
    except GitHubError as error:
        print(f"Rulesets konnten nicht geprüft werden — {error}")
    if branch_info and branch_info["protected"]:
        try:
            protection = gh.rest(branch_path(config) + "/protection")
            checks = (protection.get("required_status_checks") or {}).get("contexts", [])
            print(f"Klassischer Branchschutz — Checks {', '.join(checks) or 'keine'}")
        except GitHubError as error:
            print(f"Klassischer Branchschutz nicht separat nachweisbar — {error}")
    try:
        action_settings = gh.rest(f"repos/{name}/actions/permissions")
        state = "aktiviert" if action_settings["enabled"] else "deaktiviert"
        print(f"Actions — {state}; Standardbetrieb mit lokalen Nachweisen.")
        active = [item["name"] for item in rest_list(gh, f"repos/{name}/actions/workflows", "workflows")
                  if item["state"] == "active"]
        print(f"Aktive Actions-Workflows — {', '.join(active) or 'keine'}")
    except GitHubError as error:
        print(f"Actions-Einstellungen nicht verifiziert — {error}")


@contextmanager
def setup_lock(root):
    path = root / ".bakami/github-setup.lock"
    path.parent.mkdir(exist_ok=True)
    try:
        lock = path.open("xb")
    except FileExistsError as error:
        raise GitHubError("Setup-Lock besteht. Bei einem Abbruch erst Prozessstatus prüfen und verwaisten Lock gezielt entfernen.") from error
    try:
        with lock:
            lock.write(f"{os.getpid()}\n".encode("ascii"))
        yield
    finally:
        path.unlink()


def save_binding(root, config):
    destination = root / "workflow/github.json"
    contents = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    if destination.read_text(encoding="utf-8") == contents:
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False, newline="\n") as draft:
        draft.write(contents)
        temporary = Path(draft.name)
    try:
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def projected_changes(config, packages):
    print(f"Sollvorschau ohne Bestandsabgleich — {config['repository']} / {config['project']['title']}")
    print("Project zuordnen, Status- und Priority-Optionen sowie Ansichten abgleichen.")
    print(f"Labels: {', '.join(LABELS)}. Milestones: {', '.join(MILESTONES)}.")
    for package in packages:
        dependency = ", ".join(package["dependencies"]) or "keine"
        print(f"{package['key']} {package['title']} · {package['status']}/{package['priority']} · Abhängigkeiten: {dependency}")


def setup(root: Path, apply: bool):
    config = load_config(root)
    packages = load_packages(root)
    gh = GitHub(root)
    report = Reporter(apply)
    with setup_lock(root) if apply else nullcontext():
        try:
            repo = repository(gh, config)
        except GitHubError as error:
            if apply:
                raise
            print(error)
            projected_changes(config, packages)
            return
        config["repository_id"] = repo["id"]
        config["default_branch"] = repo["default_branch"]
        config["integration_branch"] = config.get("integration_branch") or config["default_branch"]
        report_repository(gh, config, repo)
        if not repo["has_issues"]:
            raise GitHubError("Issues sind deaktiviert. Aktivierung im Zielrepository vor dem nächsten Setup prüfen.")
        owner_id, project = find_project(gh, repo, config)
        fields = project_fields(gh, project["id"]) if project else []
        items = list(project_items(gh, project["id"], include_archived=True)) if project else []
        for name in FIELD_OPTIONS:
            field_change(unique_named(fields, name), name, not items)
        repo_path = f"repos/{config['repository']}"
        labels = rest_list(gh, repo_path + "/labels")
        milestones = rest_list(gh, repo_path + "/milestones?state=all")
        issues = [item for item in rest_list(gh, repo_path + "/issues?state=all") if "pull_request" not in item]
        seeds = seed_issues(packages, issues)
        linked, views, workflows = read_project_setup(gh, project)
        for title, *_ in views_for(config):
            unique_named(views, title)
        if apply and (project and not project["viewerCanUpdate"]):
            raise GitHubError("Das Project ist lesbar, aber diese GitHub-Identität hat kein Schreibrecht.")
        if not project:
            project = report.change("Project anlegen und dem vorhandenen Repository zuordnen", lambda: gh.mutate(
                "createProjectV2", "CreateProjectV2Input", {"ownerId": owner_id, "title": config["project"]["title"],
                                                           "repositoryId": repo["node_id"]}, f"projectV2 {{ {PROJECT} }}"))
            if project:
                fields = project_fields(gh, project["id"])
                linked, views, workflows = read_project_setup(gh, project)
        if project:
            print(f"Project — {project['url']} · Schreibrecht={project['viewerCanUpdate']}")
            config["project"].update({key: project[key] for key in ("id", "number", "url")})
            if apply:
                save_binding(root, config)
            if not any(item["id"] == repo["node_id"] for item in linked):
                report.change("Project mit Repository verbinden", lambda: gh.mutate(
                    "linkProjectV2ToRepository", "LinkProjectV2ToRepositoryInput",
                    {"projectId": project["id"], "repositoryId": repo["node_id"]}, "repository { id }"))
        ensure_fields(gh, report, project, fields, not items)
        if apply:
            fields = project_fields(gh, project["id"])
            config["project"]["fields"] = field_binding(fields)
            save_binding(root, config)
        if project:
            ensure_views(gh, report, config, repo, project, fields, views, runnable=apply)
            problems = automation_problems(config, project["id"], workflows)
            print("Aktive Project-Workflows — " + (", ".join(flow["name"] for flow in workflows if flow["enabled"]) or "keine"))
        else:
            for title, layout, filters, *_ in views_for(config):
                print(f"Geplant — Ansicht {title} ({layout}, {filters}) anlegen")
            problems = ["Workflows und Status-Synchronisierung nach dem Anlegen des Projects prüfen."]
        for problem in problems:
            print(f"Einmalig im Project — {problem}")
        milestone_numbers = ensure_repo_metadata(gh, report, repo_path, labels, milestones)
        if apply and problems:
            raise GitHubError("Setup bis zur einmaligen Prüfung der Status-Automatisierung pausiert. Anschließend setup --apply erneut starten.")
        ensure_seed_issues(gh, report, config, packages, seeds, items, milestone_numbers)


def read_project_setup(gh, project):
    if not project:
        return [], [], []
    project_id = project["id"]
    linked = list(gh.node_pages(project_id, "ProjectV2", "repositories(first:100, after:$after)", "id nameWithOwner"))
    views = list(gh.node_pages(project_id, "ProjectV2", "views(first:100, after:$after)", VIEW_SELECTION))
    workflows = project_workflows(gh, project_id)
    return linked, views, workflows


def ensure_repo_metadata(gh, report, repo_path, labels, milestones):
    for name, color in LABELS.items():
        if not unique_named(labels, name):
            report.change(f"Label {name} anlegen", lambda: gh.rest(repo_path + "/labels", method="POST",
                                                                 payload={"name": name, "color": color}))
    numbers = {}
    for phase in MILESTONES:
        milestone = unique_named(milestones, phase, "title")
        if not milestone:
            milestone = report.change(f"Milestone {phase} anlegen", lambda: gh.rest(repo_path + "/milestones", method="POST",
                                                                                   payload={"title": phase}))
        if milestone:
            numbers[phase] = milestone["number"]
    return numbers


def ensure_seed_issues(gh, report, config, packages, seeds, items, milestones):
    project = config["project"]
    repo_path = f"repos/{config['repository']}"
    cards = {}
    for item in items:
        if item and item["content"]:
            node_id = item["content"]["id"]
            if node_id in cards:
                raise GitHubError("Mehrere Karten für ein GitHub-Issue im Ziel-Project.")
            cards[node_id] = item
    for package in packages:
        key = package["key"]
        if key in seeds:
            print(f"Vorhanden — {key} #{seeds[key]['number']}")
            continue
        body = f"{package['body'].rstrip()}\n\n<!-- bakami:seed={key} -->\n"
        issue = report.change(f"Issueentwurf {key} „{package['title']}“ mit {package['milestone']} / {', '.join(package['labels'])} anlegen",
                              lambda: gh.rest(repo_path + "/issues", method="POST", payload={
                                  "title": package["title"], "body": body, "labels": package["labels"],
                                  "milestone": milestones[package["milestone"]],
                              }))
        if issue:
            seeds[key] = issue
    for package in packages:
        key = package["key"]
        issue = seeds.get(key)
        card = cards.get(issue["node_id"]) if issue else None
        if card and card["isArchived"]:
            print(f"Vorhanden — Project-Karte {key} ist archiviert.")
            continue
        if issue and issue["state"] == "closed":
            print(f"Vorhanden — {key} ist geschlossen.")
            continue
        if not card:
            card = report.change(f"{key} dem Project zuordnen", lambda: gh.mutate(
                "addProjectV2ItemById", "AddProjectV2ItemByIdInput", {"projectId": project["id"], "contentId": issue["node_id"]},
                "item { id }"))
        for name in ("Status", "Priority"):
            if not card or not card.get(name.lower()):
                option = package[name.lower()]
                report.change(f"Project-Standard {key} · {name} = {option} setzen", lambda: update_item_field(
                    gh, project["id"], card["id"], project["fields"][name], option))
        if not package["dependencies"]:
            continue
        native = issue_dependencies(gh, issue["node_id"]) if issue else []
        native_ids = {item["id"] for item in native if item}
        for predecessor in package["dependencies"]:
            prerequisite = seeds.get(predecessor)
            if prerequisite and prerequisite["node_id"] in native_ids:
                continue
            report.change(f"Native Abhängigkeit {key} wird blockiert von {predecessor}", lambda: gh.mutate(
                "addBlockedBy", "AddBlockedByInput", {"issueId": issue["node_id"], "blockingIssueId": prerequisite["node_id"]},
                "issue { id }"))
