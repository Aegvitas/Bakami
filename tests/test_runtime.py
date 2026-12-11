import json
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'workflow'))

from runtime import (CHECKS, RunStore, acceptance, check_junit, pick_ready,
                     reconcile_merge, strict_merge_rules, verify_review)
from controller import Controller, Hold, planned_cases, validate_config
from executor import Backend, BoundaryError
from windows_job import JobRunner, RunInterrupted


BODY = '''### Ziel
Eingabe bei veralteter Beobachtung sperren
### Anforderungs-IDs
BK-B20-013, BK-B22-003
### Geltungsbereich und Profil
Simulator, Prüfprofil
### Akzeptanzkriterien
- Aktuelle Beobachtungen erlauben die Eingabe.
- Veraltete Beobachtungen verhindern die Eingabe auch bei einer laufenden Aktion.
- Der Sperrgrund ist im Audit nachvollziehbar.
### Voraussetzungen
Erfüllt
### Testebene
simulation
### Ergebnis
_No response_'''


def issue(number=14, **details):
    row = dict(number=number, item_id=f'item-{number}', status='Ready', priority='High',
               title='Eingabe bei veralteter Beobachtung sperren', body=BODY,
               url=f'https://github.com/Aegvitas/Bakami/issues/{number}',
               dependencies=[], unresolved_dependencies=[], closed=False)
    row.update(details)
    return row


class RuntimeTest(unittest.TestCase):
    def test_selects_ready_issue_with_confirmed_dependencies_only(self):
        rows = [issue(1, status='Done', closed=True), issue(2, status='Done'),
                issue(3, dependencies=[2]), issue(4, unresolved_dependencies=['other#1']),
                issue(5, dependencies=[1], priority='Normal'), issue(6, priority='')]
        self.assertEqual(pick_ready(rows, {'simulation'})['number'], 5)
        self.assertIsNone(pick_ready(rows, {'hardware'}))

    def test_acceptance_change_invalidates_hash_and_missing_prerequisite_is_rejected(self):
        self.assertNotEqual(acceptance(BODY)['version'],
                            acceptance(BODY.replace('Audit', 'Entscheidungsprotokoll'))['version'])
        with self.assertRaises(ValueError):
            acceptance(BODY.replace('Erfüllt', 'Pico noch offen'))

    def test_acceptance_only_cites_catalogued_requirements(self):
        with self.assertRaises(ValueError):
            acceptance(BODY.replace('BK-B20-013', 'BK-B20-999'), {'BK-B22-003'})
        with self.assertRaises(ValueError):
            acceptance(BODY.replace('BK-B20-013', 'BK-unknown'), {'BK-B22-003'})

    def test_seed_wp01_is_ready_through_normal_selection_after_priority_and_status_set(self):
        root = Path(__file__).resolve().parents[1]
        draft = json.loads((root / 'workflow/packages.json').read_text(encoding='utf-8'))[0]
        with (root / 'docs/source/Bakami_Anforderungszuordnung_v1.csv').open(encoding='utf-8-sig', newline='') as raw:
            known = {value['anforderungs_id'] for value in csv.DictReader(raw, delimiter=';')}
        self.assertEqual(pick_ready([issue(body=draft['body'])], {'daten'}, known)['number'], 14)
        self.assertEqual(acceptance(draft['body'], known)['ids'], ['G-001', 'G-002', 'G-003'])
        self.assertEqual(planned_cases({'criterion_cases': {}}, 14, 4),
                         ['Package14::test_ac_1', 'Package14::test_ac_2', 'Package14::test_ac_3', 'Package14::test_ac_4'])

    def test_skipped_test_never_satisfies_evidence(self):
        xml = '<testsuite><testcase classname="Guard" name="stale"><skipped/></testcase></testsuite>'
        with self.assertRaises(ValueError):
            check_junit(xml.encode(), ['Guard::stale'])

    def test_required_test_ids_must_exist_in_nonempty_report(self):
        xml = '<testsuite><testcase classname="Guard" name="stale"/></testsuite>'
        self.assertEqual(check_junit(xml.encode(), ['Guard::stale']), ['Guard::stale'])
        with self.assertRaises(ValueError):
            check_junit(xml.encode(), ['Guard::audit'])

    def test_failing_suite_summary_cannot_pass_even_if_individual_elements_are_incomplete(self):
        xml = '<testsuite errors="1"><testcase classname="Guard" name="stale"/></testsuite>'
        with self.assertRaises(ValueError):
            check_junit(xml.encode(), ['Guard::stale'])

    def test_committed_default_profile_has_checks_but_requires_explicit_activation(self):
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / 'workflow/runtime.json').read_text(encoding='utf-8'))
        with self.assertRaises(ValueError):
            validate_config(config)
        self.assertEqual(set(config['checks']), {'daten', 'deterministisch', 'replay', 'simulation'})

    def test_review_approval_is_bound_to_commit_and_criteria(self):
        expected = dict(base='a'*40, head='b'*40, version='v')
        result = dict(expected, verdict='approve', summary='Audit korrekt.',
                      findings=[], criteria=[dict(number=1, assessment='met', rationale='Guard::stale')])
        self.assertTrue(verify_review(result, expected, 1))
        self.assertFalse(verify_review(dict(result, head='c'*40), expected, 1))
        with self.assertRaises(ValueError):
            verify_review(dict(result, verdict='approve', criteria=[]), expected, 1)

    def test_request_without_response_is_not_sent_again_on_resume(self):
        expected = dict(base='a'*40, head='b'*40, pr=5, merge_attempt='sent')
        self.assertEqual(reconcile_merge(expected, {'state': 'open', 'merged': False, 'number': 5}), 'wait')
        self.assertEqual(reconcile_merge(expected, {'state': 'closed', 'merged': True, 'number': 5,
                                                    'merge_commit_sha': 'c'*40}), 'verify')

    def test_finish_holds_if_issue_criteria_changed_since_merge(self):
        controller = Controller.__new__(Controller)
        existing = issue(status='Review', body=BODY.replace('Audit', 'Entscheidungsprotokoll'))
        controller.io = type('ProjectReader', (), {'project': lambda self, op: [existing]})()
        controller.catalog = {'BK-B20-013', 'BK-B22-003'}
        controller.work = dict(issue=14, item_id='item-14', phase='finish', merge='a'*40, **acceptance(BODY))
        with self.assertRaises(Hold):
            controller.candidate_precheck()

    def test_remote_merge_without_controller_merge_attempt_is_held(self):
        controller = Controller.__new__(Controller)
        pull = {'state': 'closed', 'number': 5, 'merged': True, 'head': {'sha': 'b'*40}}
        controller.io = type('PullReader', (), {'pull': lambda self, work: pull})()
        controller.work = dict(issue=14, phase='merge', pr=5, head='b'*40, report_url='proof-link')
        controller.verify_merge = lambda pull: self.fail('External merge is not a locally approved integration')
        with self.assertRaises(Hold):
            controller.sync_remote()

    def test_immutable_proof_comment_cannot_be_edited_by_controller(self):
        backend = Backend.__new__(Backend)
        backend.comment_author, backend.prefix = 'executor', 'repos/Owner/Repo'
        calls = []

        def fake_api(endpoint, *, method='GET', **kwargs):
            calls.append(method)
            return [{'id': 42, 'user': {'login': 'executor'}, 'body': '<!-- bakami:proof-1 -->\nOriginal',
                     'html_url': 'https://github.com/Owner/Repo/pull/5#issuecomment-42'}]

        backend.api = fake_api
        with self.assertRaises(BoundaryError):
            backend.comment(5, 'proof-1', 'Altered', immutable=True)
        self.assertEqual(calls, ['GET'])

    def test_only_latest_status_per_context_and_its_creator_can_confirm_the_gate(self):
        backend = Backend.__new__(Backend)
        backend.comment_author, backend.prefix = 'executor', 'repos/Owner/Repo'
        status = {'id': 42, 'context': CHECKS[0], 'state': 'success', 'target_url': 'report',
                  'creator': {'login': 'executor'}}
        responses = [status, {**status, 'id': 43, 'state': 'failure', 'creator': {'login': 'someone-else'}}]

        def fake_api(endpoint, *, paginate=False):
            self.assertTrue(paginate)
            self.assertTrue(endpoint.endswith('/statuses?per_page=100'))
            return responses

        backend.api = fake_api
        with self.assertRaises(BoundaryError):
            backend.verify_statuses('b'*40, [CHECKS[0]], 'report')
        responses.pop()
        backend.verify_statuses('b'*40, [CHECKS[0]], 'report')

    def test_strict_server_base_gate_must_require_all_bakami_checks(self):
        rule = {'type': 'required_status_checks', 'parameters': {'strict_required_status_checks_policy': True,
                    'required_status_checks': [{'context': check} for check in CHECKS]}}
        rules = [{'type': 'pull_request'}, rule]
        self.assertTrue(strict_merge_rules(rules))
        self.assertFalse(strict_merge_rules(rules + [{'type': 'merge_queue'}]))
        rule['parameters']['strict_required_status_checks_policy'] = False
        self.assertFalse(strict_merge_rules(rules))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows Job Object und Byte-Lock')
    def test_second_controller_cannot_hold_executor_lock(self):
        with tempfile.TemporaryDirectory() as temp:
            store = RunStore(Path(temp))
            with store.lock():
                store.save({'run_id': 'example', 'state': 'running'})
                self.assertEqual(store.load()['run_id'], 'example')
                with self.assertRaises(RuntimeError):
                    with RunStore(Path(temp)).lock():
                        self.fail('second lock granted')
            with RunStore(Path(temp)).lock():
                self.assertEqual(store.load()['run_id'], 'example')

    @unittest.skipUnless(sys.platform == 'win32', 'Windows Job Object')
    def test_timeout_removes_descendants_before_returning(self):
        marker = 'import pathlib,sys,time; time.sleep(2); pathlib.Path(sys.argv[1]).touch()'
        parent = 'import subprocess,sys,time; subprocess.Popen([sys.executable,"-c",sys.argv[1],sys.argv[2]]); time.sleep(30)'
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = root / 'escaped'
            with self.assertRaises(RunInterrupted):
                JobRunner(root).run([sys.executable, '-c', parent, marker, str(result)], root, 1)
            subprocess.run([sys.executable, '-c', 'import time; time.sleep(2.2)'], check=True)
            self.assertFalse(result.exists())


if __name__ == '__main__':
    unittest.main()
