"""Exercise the actual controller loop against in-memory GitHub/Git/agent boundaries."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/workflow"))
from controller import Controller, new_state
from runtime import CHECKS, RunStore, acceptance

BASE, HEAD, MERGE = "a" * 40, "b" * 40, "c" * 40


class ServiceFixture:
    prefix = "repos/example/test"
    repository = "example/test"
    remote = "origin"
    gh_exe = "gh.exe"

    def __init__(self, body, lose_reply):
        self.row = dict(number=17, item_id="card", status="Ready", priority="High", closed=False,
                        title="Quellen prüfen", body=body, url="https://example.test/17",
                        dependencies=[], unresolved_dependencies=[])
        self.task = acceptance(body)
        self.base = BASE
        self.branch = self.pr = None
        self.statuses = {}
        self.comments = {}
        self.transitions = []
        self.roles = []
        self.merge_requests = 0
        self.lose_reply = lose_reply

    def project(self, op, *args):
        if op == "config":
            return {"repository": self.repository, "integration_branch": "main"}
        if op == "items":
            return [self.row.copy()]
        if op == "check_status":
            self.assert_card_id(args[0])
            assert args[1] == "Done"
            return
        if op == "status":
            self.assert_card_id(args[0])
            self.row["status"] = args[1]
            self.transitions.append(args[1])
            return
        raise AssertionError(op)

    def assert_card_id(self, item):
        if item != self.row["item_id"]:
            raise AssertionError("Falsche Project-Karte.")

    def fetch_base(self):
        return self.base

    def approved_source(self, base):
        assert base == self.base

    def preflight(self):
        pass

    def pull(self, work):
        return self.pr

    def remote_branch(self, ref):
        return self.branch

    def comment(self, number, marker, body, immutable=False, verify_only=False):
        if verify_only or immutable and marker in self.comments:
            assert self.comments[marker] == body
        else:
            self.comments[marker] = body
        return f"https://example.test/{number}/comment/{marker}"

    def tree(self, commit, path, index):
        path.mkdir()

    def agent(self, role, path, prompt, schema=None):
        self.roles.append(role)
        if role == "implement":
            return 5, "isolated-implementation", "Fertig"
        assert schema.is_file()
        result = dict(base=BASE, head=HEAD, version=self.task["version"], verdict="approve", findings=[],
                      summary="Alle Kriterien des Prüfdoppels ausgewertet.",
                      criteria=[dict(number=i, assessment="met", rationale=f"Fall {i}")
                                for i in range(1, len(self.task["criteria"]) + 1)])
        return 6, "isolated-review", json.dumps(result)

    def commit(self, path, index, parent, issue):
        assert parent == BASE and issue == self.row["number"]
        return HEAD

    def test(self, path, plan, cases):
        return True, dict(cases=cases, commands=[dict(exit_code=0)], report_sha256="d" * 64)

    def git(self, *args):
        if args[0] == "push":
            self.branch = args[-1].split(":")[0]
        elif args[0] == "diff":
            return "Begrenzter Testdiff"
        elif args[0] == "rev-list":
            return f"{MERGE} {BASE} {HEAD}"
        elif args[0] not in ("update-ref", "merge-base"):
            raise AssertionError(args)
        return ""

    def actor(self):
        return "executor"

    def publish(self, head, context, link):
        self.statuses[context] = (head, link)

    def verify_statuses(self, head, contexts, link):
        assert all(self.statuses[name] == (head, link) for name in contexts)

    def cmd(self, executable, args, **kwargs):
        if args[:2] == ["pr", "ready"]:
            self.pr["draft"] = False
            return subprocess.CompletedProcess(args, 0, b"", b"")
        assert args[:2] == ["pr", "checks"]
        checks = [dict(name="Windows", workflow="Checks", bucket="pass", link="https://example.test/result")]
        return subprocess.CompletedProcess(args, 0, json.dumps(checks).encode(), b"")

    def api(self, endpoint, method="GET", payload=None):
        path = endpoint.removeprefix(self.prefix + "/")
        if path == "rules/branches/main":
            return [dict(type="pull_request", ruleset_id=1), dict(type="required_status_checks", ruleset_id=1,
                    parameters=dict(strict_required_status_checks_policy=True,
                                    required_status_checks=[dict(context=k) for k in CHECKS]))]
        if path == "rulesets/1":
            return dict(enforcement="active", bypass_actors=[])
        if path == "actions/permissions":
            return dict(enabled=True)
        if path == "actions/workflows/verify.yml":
            return dict(name="Checks", state="active")
        if path == "pulls" and method == "POST":
            self.pr = dict(number=18, state="open", merged=False, draft=True,
                           head=dict(sha=self.branch), base=dict(sha=self.base))
            return self.pr
        if path == "pulls/18/merge" and method == "PUT":
            self.merge_requests += 1
            assert payload["sha"] == HEAD and self.base == BASE
            self.pr.update(merged=True, state="closed", merge_commit_sha=MERGE, merged_by={"login": self.actor()})
            self.base = MERGE
            if self.lose_reply:
                self.lose_reply = False
                raise ConnectionError("Server hat integriert, Antwort ging verloren.")
            return dict(merged=True)
        if path == "issues/17":
            if method == "PATCH":
                assert self.pr["merged"]
                self.row["closed"] = True
            return dict(state="closed" if self.row["closed"] else "open", state_reason="completed")
        raise AssertionError((method, endpoint))


class CycleTest(unittest.TestCase):
    def exercise(self, lose_reply):
        body = json.loads((ROOT / "workflow/packages.json").read_text(encoding="utf-8"))[0]["body"]
        remote = ServiceFixture(body, lose_reply)
        with tempfile.TemporaryDirectory() as name:
            temp = Path(name)
            checkout = temp / "checkout"
            source = Path("docs/source/Bakami_Anforderungszuordnung_v1.csv")
            (checkout / source.parent).mkdir(parents=True)
            shutil.copyfile(ROOT / source, checkout / source)
            store = RunStore(temp / "state")
            config = json.loads((ROOT / "workflow/runtime.json").read_text(encoding="utf-8"))
            config.update(repository=remote.repository, integration_branch="main", ruleset_id=1, ci_check_name="Windows",
                          scratch_root=str(temp / "scratch"))
            config["implement"]["auth_home"] = config["review"]["auth_home"] = str(temp / "auth")
            state = new_state(config, None, 2, 1)
            state.update(owner="local-test", last_activity="", state="running")
            store.save(state)
            with patch("controller.Backend", return_value=remote):
                controller = Controller(checkout, temp / "git", store, config, state)
                if lose_reply:
                    with self.assertRaises(ConnectionError):
                        controller.run()
                    saved = store.load()
                    self.assertEqual(saved["work"]["merge_attempt"], "sent")
                    self.assertFalse(remote.row["closed"])
                    controller = Controller(checkout, temp / "git", store, config, saved)
                controller.run()
            self.assertEqual(store.load()["last_result"]["merge"], MERGE)
            self.assertIsNone(store.load()["work"])
        self.assertEqual(remote.merge_requests, 1)
        self.assertEqual(remote.transitions, ["In Progress", "Review", "Done"])
        self.assertTrue(remote.row["closed"])
        self.assertEqual(set(remote.statuses), set(CHECKS))
        self.assertEqual(remote.roles, ["implement", "review"])

    def test_complete_cycle_ends_without_another_ready_issue(self):
        self.exercise(False)

    def test_restart_after_lost_success_response_never_repeats_merge(self):
        self.exercise(True)
