import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'workflow'))

from runtime import (CHECKS, RunStore, acceptance, check_junit, pick_ready,
                     reconcile_merge, strict_merge_rules, verify_review)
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

    def test_skipped_test_never_satisfies_evidence(self):
        xml = '<testsuite><testcase classname="Guard" name="stale"><skipped/></testcase></testsuite>'
        with self.assertRaises(ValueError):
            check_junit(xml.encode(), ['Guard::stale'])

    def test_required_test_ids_must_exist_in_nonempty_report(self):
        xml = '<testsuite><testcase classname="Guard" name="stale"/></testsuite>'
        self.assertEqual(check_junit(xml.encode(), ['Guard::stale']), ['Guard::stale'])
        with self.assertRaises(ValueError):
            check_junit(xml.encode(), ['Guard::audit'])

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
