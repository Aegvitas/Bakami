import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class SeedMatchingTests(unittest.TestCase):
    def test_existing_seed_matches_even_after_title_change(self):
        from github_setup import seed_issues

        issues = [{"number": 12, "title": "Neuer Titel", "body": "<!-- bakami:seed=WP01 -->"}]
        result = seed_issues([{"key": "WP01", "title": "Ursprünglicher Titel"}], issues)
        self.assertEqual(result["WP01"]["number"], 12)

    def test_unmarked_title_collision_aborts_instead_of_making_duplicate(self):
        from github_setup import seed_issues
        from projekt import GitHubError

        with self.assertRaises(GitHubError):
            seed_issues([{"key": "WP01", "title": "Start"}],
                        [{"number": 12, "title": "start", "body": "Bereits in Arbeit."}])

    def test_duplicate_seed_markers_abort(self):
        from github_setup import seed_issues
        from projekt import GitHubError

        issues = [dict(number=n, title=f"Issue {n}", body="<!-- bakami:seed=WP01 -->") for n in (12, 19)]
        with self.assertRaises(GitHubError):
            seed_issues([{"key": "WP01", "title": "Start"}], issues)


class DependencyTests(unittest.TestCase):
    def test_external_number_collision_cannot_satisfy_native_dependency(self):
        from projekt import resolve_dependencies

        native = [
            {"id": "external", "number": 12, "state": "OPEN", "stateReason": None,
             "url": "https://github.com/x/y/issues/12", "repository": {"nameWithOwner": "x/y"}},
            {"id": "closed", "number": 5, "state": "CLOSED", "stateReason": "COMPLETED",
             "url": "https://github.com/x/y/issues/5", "repository": {"nameWithOwner": "x/y"}},
            {"id": "hidden-in-project", "number": 21, "state": "OPEN", "stateReason": None,
             "url": "https://github.com/example/repo/issues/21", "repository": {"nameWithOwner": "example/repo"}},
            {"id": "internal", "number": 22, "state": "OPEN", "stateReason": None,
             "url": "https://github.com/example/repo/issues/22", "repository": {"nameWithOwner": "example/repo"}},
        ]
        dependencies, unresolved = resolve_dependencies(native, 5, "example/repo", {12, 22})
        self.assertEqual(dependencies, [22])
        self.assertEqual(unresolved[:2], ["https://github.com/x/y/issues/12", "https://github.com/example/repo/issues/21"])
        self.assertEqual(len(unresolved), 3)


class ConfigTests(unittest.TestCase):
    def test_dry_run_never_executes_writes(self):
        from github_setup import Reporter

        calls = []
        path = Path(__file__).resolve()
        report = Reporter(False)
        with patch("builtins.print") as output:
            report.change("Repo abgleichen", lambda: calls.append(path))
        self.assertEqual(calls, [])
        self.assertIn("Repo abgleichen", output.call_args.args[0])

    def test_runtime_rejects_empty_project_binding_without_contacting_github(self):
        from projekt import GitHubError, Project

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "workflow").mkdir()
            config = {"repository": "owner/repo", "project": {"title": "Bakami – Entwicklung", "id": None}}
            (root / "workflow/github.json").write_text(json.dumps(config), encoding="utf-8")
            with patch("projekt.GitHub") as gateway, self.assertRaises(GitHubError):
                Project(root)
            gateway.assert_not_called()


class GitHubFailureTests(unittest.TestCase):
    def test_read_only_project_cannot_attempt_ready_or_done_writes(self):
        from projekt import GitHubError, Project

        config = {"repository": "owner/repo", "repository_id": 21, "default_branch": "main", "integration_branch": "main",
                  "project": {"title": "Bakami – Entwicklung", "id": "project-6", "number": 6, "fields": {
                      "Status": {"id": "status", "options": {"Backlog": "1", "Ready": "2", "In Progress": "3",
                          "Review": "4", "Blocked": "5", "Needs PO": "6", "Done": "7"}},
                      "Priority": {"id": "priority", "options": {"High": "A", "Normal": "B", "Low": "C"}},
                  }}, "status_sync_audit": {"project_id": "project-6", "off": True}}
        fields = [{"name": name, "id": binding["id"], "dataType": "SINGLE_SELECT", "isIssueField": False,
                   "options": [{"id": value, "name": key} for key, value in binding["options"].items()]}
                  for name, binding in config["project"]["fields"].items()]

        def read_only_api(endpoint, operation, *, method, payload=None, paginate=False):
            if endpoint == "repos/owner/repo" and method == "GET":
                return {"full_name": "owner/repo", "id": 21, "default_branch": "main", "archived": False, "disabled": False}
            if endpoint == "graphql" and payload["query"].startswith("query"):
                if operation == "Project-Bindung prüfen":
                    return {"data": {"node": {"id": "project-6", "title": "Bakami – Entwicklung", "number": 6,
                                                "closed": False, "viewerCanUpdate": False, "owner": {"login": "owner"}}}}
                if operation == "ProjectV2.fields":
                    return {"data": {"node": {"fields": {"nodes": fields, "pageInfo": {"hasNextPage": False}}}}}
                if operation == "ProjectV2.workflows":
                    return {"data": {"node": {"workflows": {"nodes": [], "pageInfo": {"hasNextPage": False}}}}}
                if operation == "ProjectV2.items":
                    item = {"id": "item-3", "isArchived": False, "type": "ISSUE", "status": {"name": "Backlog", "optionId": "1"},
                            "content": {"number": 3, "repository": {"nameWithOwner": "owner/repo"}}}
                    return {"data": {"node": {"items": {"nodes": [item], "pageInfo": {"hasNextPage": False}}}}}
            self.fail(f"Unerwartete API-Anfrage einschließlich Schreibversuch: {operation}")

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "workflow").mkdir()
            path = root / "workflow/github.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch("projekt.GitHub._api", side_effect=read_only_api):
                for status in ("Ready", "Done"):
                    with self.subTest(status=status), self.assertRaisesRegex(GitHubError, "kein Schreibrecht"):
                        Project(root).set_status("item-3", status)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), config)

    def test_disabled_actions_require_authorized_local_path_without_inventing_checks(self):
        from controller import Controller, Hold
        from github_setup import report_repository

        routes = {
            "repos/owner/repo/branches/main": {"commit": {"sha": "1" * 40}, "protected": False},
            "repos/owner/repo/rules/branches/main": [[{"type": "pull_request"}]],
            "repos/owner/repo/actions/permissions": {"enabled": False},
            "repos/owner/repo/actions/workflows": [{"workflows": []}],
            "repos/owner/repo/actions/workflows/verify.yml": {"state": "active"},
        }

        def read(path, *, method="GET", paginate=False):
            self.assertEqual(method, "GET")
            return routes[path]

        api = Mock(prefix="repos/owner/repo")
        api.rest.side_effect = read
        api.api.side_effect = read
        config = {"repository": "owner/repo", "default_branch": "main", "integration_branch": "main"}
        output = StringIO()
        with redirect_stdout(output):
            report_repository(api, config, {"html_url": "https://github.com/owner/repo", "allow_auto_merge": False})
        self.assertIn("deaktiviert; Standardbetrieb mit lokalen Nachweisen", output.getvalue())
        self.assertIn("Aktive Actions-Workflows — keine", output.getvalue())
        controller = Controller.__new__(Controller)
        controller.io = api
        controller.cfg = {"allow_local_when_actions_disabled": False}
        with self.assertRaises(Hold):
            controller.wait_for_ci()
        controller.cfg["allow_local_when_actions_disabled"] = True
        with TemporaryDirectory() as name:
            controller.scratch = Path(name)
            controller.work = {"head": "b" * 40}
            controller.boundary = Mock()
            controller.save = Mock()
            api.sandbox.return_value = subprocess.CompletedProcess([], 0, b"completed", b"")
            self.assertTrue(controller.wait_for_ci())
            proof = controller.work["ci_proof"]
            self.assertEqual(proof["kind"], "local")
            self.assertEqual(proof["head"], "b" * 40)
            checks = [" ".join(result["arguments"]) for result in proof["result"]]
            self.assertEqual(len(checks), 3)
            self.assertIn("tools/workflow/check_catalog.py", checks[0])
            self.assertIn("discover -s tools/workflow/tests", checks[1])
            self.assertIn("discover -s tests", checks[2])
        controller.work = {"checks": None, "reviewer": None}
        with self.assertRaises(Hold):
            controller.publish()
        api.cmd.assert_not_called()
        api.publish.assert_not_called()


class ViewTests(unittest.TestCase):
    def test_existing_view_with_same_visible_fields_requires_no_write(self):
        from github_setup import Reporter, ensure_views
        from projekt import GitHub

        fields = [{"name": name, "id": str(number)} for number, name in (
            (10, "Title"), (20, "Status"), (30, "Priority"), (40, "Milestone"), (50, "Labels"), (60, "Linked pull requests"),
        )]
        views = [{"name": name, "layout": layout, "filter": filter_text, "configuration": {
            "visibleFields": {"nodes": list(reversed(fields)), "pageInfo": {"hasNextPage": False}},
        }, "sortByFields": {"nodes": sort, "pageInfo": {"hasNextPage": False}},
                  "verticalGroupByFields": {"nodes": group, "pageInfo": {"hasNextPage": False}}}
                 for name, layout, filter_text, sort, group in (
            ("Überblick", "BOARD_LAYOUT", "repo:actual-owner/demo is:issue", [], [{"name": "Status"}]),
            ("Nächste Arbeit", "TABLE_LAYOUT", "repo:actual-owner/demo is:issue is:open status:Ready",
             [{"direction": "ASC", "field": {"name": "Priority"}}], []),
            ("PO", "TABLE_LAYOUT", 'repo:actual-owner/demo is:issue is:open status:"Needs PO",Blocked', [], []),
        )]
        repo = {"owner": {"type": "User", "login": "actual-owner"}}
        with patch("builtins.print") as output:
            ensure_views(GitHub(Path(__file__).parent), Reporter(False), {"repository": "actual-owner/demo"}, repo,
                         {"number": 19}, fields, views, runnable=False)
        output.assert_not_called()

    def test_create_personal_view_uses_owner_login_and_real_fields(self):
        from github_setup import Reporter, ensure_views

        fields = [{"name": name, "databaseId": number, "id": str(number)} for number, name in (
            (10, "Title"), (20, "Status"), (30, "Priority"), (40, "Milestone"), (50, "Labels"), (60, "Linked pull requests"),
        )]
        repo = {"owner": {"type": "User", "login": "actual-owner", "id": 725}}
        with patch("projekt.GitHub.rest") as request, patch("builtins.print"):
            from projekt import GitHub

            ensure_views(GitHub(Path(__file__).parent), Reporter(True), {"repository": "actual-owner/demo"}, repo,
                         {"number": 19}, fields, [], runnable=True)
        endpoints = {call.args[0] for call in request.call_args_list}
        self.assertEqual(endpoints, {"users/actual-owner/projectsV2/19/views"})
        payloads = {call.kwargs["payload"]["name"]: call.kwargs["payload"] for call in request.call_args_list}
        self.assertEqual(payloads["Überblick"]["vertical_group_by"], [20])
        self.assertEqual(payloads["Nächste Arbeit"]["sort_by"], [[30, "asc"]])
        self.assertIn('status:"Needs PO",Blocked', payloads["PO"]["filter"])


if __name__ == "__main__":
    unittest.main()
