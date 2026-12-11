"""GitHub Projects and native issue dependencies for the Bakami controller."""

import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote


STATUS = ("Backlog", "Ready", "In Progress", "Review", "Blocked", "Needs PO", "Done")
PRIORITY = ("High", "Normal", "Low")
FIELD_OPTIONS = {"Status": STATUS, "Priority": PRIORITY}
FIELD = "... on ProjectV2FieldCommon { id name databaseId dataType isIssueField }"
PROJECT = "id number title url closed public viewerCanUpdate"
ISSUE = "id number title body state stateReason url repository { nameWithOwner }"
ITEM = """
id isArchived type
content { ... on Issue { %s issueDependenciesSummary { totalBlockedBy } } }
status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name optionId } }
priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name optionId } }
""" % ISSUE


class GitHubError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class GitHub:
    def __init__(self, root):
        self.root = root

    def _api(self, endpoint, operation, *, method, payload=None, paginate=False):
        args = ["gh", "api", "--hostname", "github.com", "--method", method, endpoint]
        if endpoint != "graphql":
            args += ["-H", "Accept: application/vnd.github+json", "-H", "X-GitHub-Api-Version: 2026-03-10"]
        if payload is not None:
            args += ["--input", "-"]
        if paginate:
            args += ["--paginate", "--slurp"]
        env = {**os.environ, "GH_PROMPT_DISABLED": "1", "NO_COLOR": "1"}
        try:
            process = subprocess.run(
                args, input=json.dumps(payload, ensure_ascii=True) if payload is not None else "",
                encoding="utf-8", errors="replace", capture_output=True, check=False,
                cwd=self.root, env=env, timeout=90,
            )
        except FileNotFoundError as error:
            raise GitHubError("GitHub CLI (gh) ist nicht im PATH verfügbar.") from error
        except (OSError, subprocess.TimeoutExpired) as error:
            raise GitHubError(f"GitHub-Anfrage fehlgeschlagen: {operation}") from error
        if process.returncode:
            status_match = re.search(r"\(HTTP ([1-5][0-9]{2})\)", process.stderr)
            status = int(status_match[1]) if status_match else None
            diagnosis = f" (HTTP {status})" if status else " (Authentifizierung, Rechte und Netzwerk prüfen)"
            raise GitHubError(f"GitHub-Anfrage fehlgeschlagen: {operation}{diagnosis}", status)
        try:
            return json.loads(process.stdout) if process.stdout.strip() else None
        except ValueError as error:
            raise GitHubError(f"Unlesbare GitHub-Antwort: {operation}") from error

    def rest(self, endpoint, *, method="GET", payload=None, paginate=False):
        if paginate:
            endpoint += ("&" if "?" in endpoint else "?") + "per_page=100"
        return self._api(endpoint, f"{method} {endpoint}", method=method, payload=payload, paginate=paginate)

    def graphql(self, query, variables, operation):
        response = self._api("graphql", operation, method="POST", payload={"query": query, "variables": variables})
        if not isinstance(response, dict) or response.get("errors") or not isinstance(response.get("data"), dict):
            raise GitHubError(f"GraphQL konnte den Vorgang nicht vollständig lesen oder schreiben: {operation}")
        return response["data"]

    def pages(self, declaration, parent, connection, selection, operation, **variables):
        query = f"query($after: String, {declaration}) {{ target: {parent} {{ {connection} {{"
        query += f" pageInfo {{ hasNextPage endCursor }} nodes {{ {selection} }} }} }} }}"
        after = None
        while True:
            result = self.graphql(query, {**variables, "after": after}, operation)["target"]
            if result is None:
                raise GitHubError(f"GitHub-Objekt fehlt oder ist nicht lesbar: {operation}")
            # Project and Issue connections are queried through Node, a GraphQL interface.
            page = result[connection.split("(", 1)[0].split()[-1]]
            yield from page["nodes"]
            if not page["pageInfo"]["hasNextPage"]:
                return
            cursor = page["pageInfo"]["endCursor"]
            if not cursor or cursor == after:
                raise GitHubError(f"GitHub-Paginierung konnte nicht fortgesetzt werden: {operation}")
            after = cursor

    def node_pages(self, node_id, type_name, connection, selection):
        query = f"query($id: ID!, $after: String) {{ node(id:$id) {{ ... on {type_name} {{"
        query += f" {connection} {{ pageInfo {{ hasNextPage endCursor }} nodes {{ {selection} }} }} }} }} }}"
        name = connection.split("(", 1)[0]
        after = None
        while True:
            node = self.graphql(query, {"id": node_id, "after": after}, f"{type_name}.{name}")["node"]
            if not node or name not in node:
                raise GitHubError(f"GitHub-Objekt fehlt oder ist nicht lesbar: {type_name}.{name}")
            page = node[name]
            yield from page["nodes"]
            if not page["pageInfo"]["hasNextPage"]:
                return
            cursor = page["pageInfo"]["endCursor"]
            if not cursor or cursor == after:
                raise GitHubError(f"GitHub-Paginierung konnte nicht fortgesetzt werden: {type_name}.{name}")
            after = cursor

    def mutate(self, name, input_type, payload, selection):
        # Return a non-null selected object before proceeding with the next dependent write.
        query = f"mutation($value:{input_type}!) {{ {name}(input:$value) {{ value: {selection} }} }}"
        result = self.graphql(query, {"value": payload}, name).get(name)
        if not result or not result.get("value"):
            raise GitHubError(f"GitHub hat die Änderung {name} nicht bestätigt. Einrichtung erneut abgleichen.")
        return result["value"]


def load_config(root: Path):
    try:
        config = json.loads((root / "workflow/github.json").read_text(encoding="utf-8"))
        valid = (isinstance(config, dict) and isinstance(config.get("repository"), str)
                 and re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", config["repository"])
                 and isinstance(config.get("project"), dict) and config["project"].get("title"))
    except (OSError, ValueError) as error:
        raise GitHubError("workflow/github.json konnte nicht gelesen werden.") from error
    if not valid:
        raise GitHubError("workflow/github.json benötigt ein eindeutiges GitHub-Ziel (owner/repo und Project-Titel).")
    return config


def repository(gh, config):
    name = config["repository"]
    repo = gh.rest(f"repos/{name}")
    if repo["full_name"].casefold() != name.casefold():
        raise GitHubError("GitHub hat das konfigurierte Repository auf ein anderes Ziel umgeleitet.")
    if config.get("repository_id") is not None and repo["id"] != config["repository_id"]:
        raise GitHubError("Die Repository-ID hat sich geändert. Ziel vor der nächsten Einrichtung prüfen.")
    expected = config.get("default_branch")
    if expected and expected != repo["default_branch"]:
        raise GitHubError("Die tatsächliche Default-Branch weicht von workflow/github.json ab.")
    if repo["archived"] or repo["disabled"]:
        raise GitHubError("Das konfigurierte Repository ist archiviert oder deaktiviert.")
    return repo


def branch_path(config):
    return f"repos/{config['repository']}/branches/{quote(config['integration_branch'], safe='')}"


def project_fields(gh, project_id):
    return list(gh.node_pages(project_id, "ProjectV2", "fields(first:100, after:$after)",
                              FIELD + " ... on ProjectV2SingleSelectField { options { id name color description } }"))


def unique_named(nodes, name, key="name"):
    matches = [node for node in nodes if node and node[key].casefold() == name.casefold()]
    if len(matches) > 1:
        raise GitHubError(f"Mehrdeutige Zuordnung für {name}; GitHub-Bestand vor dem weiteren Lauf klären.")
    return next(iter(matches), None)


def field_binding(fields):
    result = {}
    for name, desired in FIELD_OPTIONS.items():
        field = unique_named(fields, name)
        if field is None or field["name"] != name or field["dataType"] != "SINGLE_SELECT" or field["isIssueField"]:
            raise GitHubError(f"Project-Feld {name} muss als eigenständiges Single Select vorliegen.")
        options = dict((item["name"], item["id"]) for item in field["options"])
        if list(options) != list(desired) or len(field["options"]) != len(desired) or len(set(options.values())) != len(desired):
            raise GitHubError(f"Project-Feld {name} entspricht nicht der vereinbarten Optionsliste. setup erneut abgleichen.")
        result[name] = {"id": field["id"], "options": options}
    return result


def project_workflows(gh, project_id):
    return list(gh.node_pages(project_id, "ProjectV2", "workflows(first:100, after:$after)", "id name enabled updatedAt"))


def automation_problems(config, project_id, workflows):
    problems = []
    audit = config.get("status_sync_audit") or {}
    if audit.get("project_id") != project_id or audit.get("off") is not True:
        problems.append("Sync with issue status im Project prüfen und als aus bestätigen (docs/github.md).")
    for flow in workflows:
        if flow["enabled"] and flow["name"] != "Auto-add sub-issues to project":
            problems.append(f"Aktiver Project-Workflow: {flow['name']} — vor Arbeit mit den betroffenen Karten prüfen und abschalten.")
    return problems


def project_items(gh, project_id, *, include_archived=False):
    archived = ", archivedStates:[ARCHIVED, NOT_ARCHIVED]" if include_archived else ""
    return gh.node_pages(project_id, "ProjectV2", f"items(first:50, after:$after{archived})", ITEM)


def issue_dependencies(gh, node_id):
    return list(gh.node_pages(node_id, "Issue", "blockedBy(first:100, after:$after)", ISSUE))


def resolve_dependencies(native, expected_total, repository_name, project_numbers):
    internal = []
    unresolved = []
    seen = 0
    for dependency in native:
        if not dependency:
            continue
        seen += 1
        same_repo = dependency["repository"]["nameWithOwner"].casefold() == repository_name.casefold()
        project_member = same_repo and dependency["number"] in project_numbers
        completed = dependency["state"] == "CLOSED" and dependency["stateReason"] == "COMPLETED"
        if project_member and (dependency["state"] == "OPEN" or completed):
            internal.append(dependency["number"])
        elif not completed:
            unresolved.append(dependency["url"])
    if seen != len(native) or seen != expected_total:
        unresolved.append("Abhängigkeitsliste ist unvollständig oder hat sich während des Abrufs geändert.")
    return internal, unresolved


def update_item_field(gh, project_id, item_id, field, option):
    option_id = field["options"].get(option)
    if not option_id:
        raise GitHubError("Nicht freigegebene Project-Option.")
    result = gh.mutate("updateProjectV2ItemFieldValue", "UpdateProjectV2ItemFieldValueInput", {
        "projectId": project_id, "itemId": item_id, "fieldId": field["id"], "value": {"singleSelectOptionId": option_id},
    }, "projectV2Item { id }")
    if result["id"] != item_id:
        raise GitHubError("GitHub konnte die Feldänderung am erwarteten Project-Item nicht bestätigen.")


class Project:
    def __init__(self, root: Path):
        self.config = load_config(root)
        binding = self.config["project"]
        if not binding.get("id") or not binding.get("fields"):
            raise GitHubError("Project-Zuordnung fehlt. Zuerst setup --dry-run und autorisiertes setup --apply ausführen.")
        self.gh = GitHub(root)
        self.id = binding["id"]
        self.fields = binding["fields"]
        repository(self.gh, self.config)
        parent = self.gh.graphql(
            "query($id:ID!) { node(id:$id) { ... on ProjectV2 { " + PROJECT +
            " owner { ... on User { login } ... on Organization { login } } } } }",
            {"id": self.id}, "Project-Bindung prüfen",
        )["node"]
        owner = self.config["repository"].split("/", 1)[0].casefold()
        if (not parent or parent["closed"] or parent["number"] != binding["number"] or
                parent["title"] != binding["title"] or parent["owner"]["login"].casefold() != owner):
            raise GitHubError("Das konfigurierte Project stimmt nicht mit dem GitHub-Bestand überein.")
        if field_binding(project_fields(self.gh, self.id)) != self.fields:
            raise GitHubError("Project-Feld- oder Options-IDs haben sich geändert. setup erneut abgleichen.")
        self.can_update = parent["viewerCanUpdate"]

    def _our_items(self):
        repo = self.config["repository"].casefold()
        seen = set()
        for item in project_items(self.gh, self.id):
            if not item or item["isArchived"] or item["type"] != "ISSUE":
                continue
            issue = item["content"]
            if not issue or issue["repository"]["nameWithOwner"].casefold() != repo:
                continue
            if issue["number"] in seen:
                raise GitHubError("Mehrere aktive Project-Karten für dieselbe Issue-Nummer.")
            seen.add(issue["number"])
            yield item

    def items(self):
        items = list(self._our_items())
        numbers = {item["content"]["number"] for item in items}
        result = []
        for item in items:
            issue = item["content"]
            total = issue["issueDependenciesSummary"]["totalBlockedBy"]
            native = issue_dependencies(self.gh, issue["id"]) if total else []
            dependencies, unresolved = resolve_dependencies(native, total, self.config["repository"], numbers)
            result.append({
                "number": issue["number"], "item_id": item["id"], "status": (item["status"] or {}).get("name", ""),
                "priority": (item["priority"] or {}).get("name", ""), "title": issue["title"], "body": issue["body"],
                "url": issue["url"], "closed": issue["state"] != "OPEN", "dependencies": dependencies,
                "unresolved_dependencies": unresolved,
            })
        return result

    def check_status(self, item_id: str, status: str):
        if status not in STATUS:
            raise GitHubError("Unbekannter Project-Status.")
        if not self.can_update:
            raise GitHubError("Das Project ist lesbar, aber diese GitHub-Identität hat kein Schreibrecht.")
        problems = automation_problems(self.config, self.id, project_workflows(self.gh, self.id))
        if problems:
            raise GitHubError(" ".join(problems))
        item = next((item for item in self._our_items() if item["id"] == item_id), None)
        if item is None:
            raise GitHubError("Project-Karte ist kein aktives Issue des konfigurierten Repositories.")
        return item

    def set_status(self, item_id: str, status: str):
        item = self.check_status(item_id, status)
        if (item["status"] or {}).get("optionId") != self.fields["Status"]["options"][status]:
            update_item_field(self.gh, self.id, item_id, self.fields["Status"], status)
