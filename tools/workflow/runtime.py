"""Persisted execution boundaries and machine-readable gates."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree as ET

CHECKS = ('bakami/build-test', 'bakami/review', 'bakami/evidence')
PRIORITIES = {'High': 0, 'Normal': 1, 'Low': 2}
LEVELS = {'daten', 'deterministisch', 'replay', 'simulation', 'hardware', 'forever'}
SHA = re.compile(r'[0-9a-f]{40}\Z')
REQUIREMENT = re.compile(r'(?:BK-[A-Z]\d+-\d{3}|G-\d{3})\Z')


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class RunStore:
    def __init__(self, path):
        self.path = path
        self.path.mkdir(exist_ok=True, parents=True)

    def read(self, name):
        try:
            return json.loads((self.path / name).read_text(encoding='utf-8'))
        except FileNotFoundError:
            return None

    def write(self, name, value):
        atomic_json(self.path / name, value)

    def load(self):
        return self.read('checkpoint.json')

    def save(self, value):
        self.write('checkpoint.json', value)

    @contextmanager
    def lock(self):
        import msvcrt
        with (self.path / 'executor.lock').open('a+b') as handle:
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise RuntimeError('Der Windows-Executor wird bereits verwendet.') from error
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def acceptance(body, catalog=None):
    fields = {}
    for match in re.finditer(r'^### ([^\r\n]+)\s*\r?\n(.*?)(?=^### |\Z)', body, re.M | re.S):
        name, value = (part.strip() for part in match.groups())
        if name in fields:
            raise ValueError(f'Formularabschnitt mehrfach vorhanden: {name}')
        fields[name] = value
    names = ('Ziel', 'Anforderungs-IDs', 'Geltungsbereich und Profil', 'Akzeptanzkriterien',
             'Voraussetzungen', 'Testebene')
    if any(fields.get(name) in (None, '', '_No response_') for name in names):
        raise ValueError('Das Work-Package-Formular ist unvollständig.')
    ids = list(dict.fromkeys(re.split(r'[,;\s]+', fields['Anforderungs-IDs'])))
    if not all(REQUIREMENT.fullmatch(identifier) for identifier in ids) or (catalog is not None and not set(ids) <= catalog):
        raise ValueError('Anforderungs-IDs fehlen oder stehen außerhalb des Katalogs.')
    criteria = fields['Akzeptanzkriterien'].splitlines()
    if not 3 <= len(criteria) <= 5 or any(not re.fullmatch(r'- \S.*', line) for line in criteria):
        raise ValueError('Drei bis fünf ausgefüllte Akzeptanzkriterien sind erforderlich.')
    if fields['Voraussetzungen'].splitlines()[0].strip() != 'Erfüllt':
        raise ValueError('Die Voraussetzungen sind noch offen.')
    level = fields['Testebene'].splitlines()[0].strip().lower()
    if level not in LEVELS:
        raise ValueError('Dem Work Package fehlt eine gültige primäre Testebene.')
    inputs = {name: fields[name] for name in names}
    version = hashlib.sha256(json.dumps(inputs, ensure_ascii=False).encode()).hexdigest()
    return dict(version=version, ids=ids, level=level, criteria=[line[2:] for line in criteria], scope=fields['Geltungsbereich und Profil'])


def dependencies_done(row, rows):
    completed = {item['number'] for item in rows if item['status'] == 'Done' and item['closed']}
    return not row.get('unresolved_dependencies') and set(row['dependencies']) <= completed


def pick_ready(rows, levels, catalog=None):
    candidates = sorted((row for row in rows if row['status'] == 'Ready' and not row['closed']
                         and row['priority'] in PRIORITIES),
                        key=lambda row: (PRIORITIES[row['priority']], row['number']))
    for row in candidates:
        try:
            task = acceptance(row['body'], catalog)
        except ValueError:
            continue
        if task['level'] in levels and dependencies_done(row, rows):
            return row
    return None


def check_junit(raw, expected):
    if not expected or len(raw) > 1024 * 1024 or b'<!' in raw or b'\x00' in raw:
        raise ValueError('Unsicherer oder unvollständiger JUnit-Bericht.')
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError('Ungültiger JUnit-Bericht.') from error
    if root.tag not in ('testsuite', 'testsuites'):
        raise ValueError('Ungültige JUnit-Berichtsstruktur.')
    suites = (node for node in root.iter() if node.tag in ('testsuites', 'testsuite'))
    for suite in suites:
        if any(suite.attrib.get(key, '0') != '0' for key in ('failures', 'errors', 'skipped', 'disabled')):
            raise ValueError('JUnit-Summen enthalten fehlgeschlagene oder ausgelassene Tests.')
    names = []
    for case in root.iter('testcase'):
        if any(case.find(tag) is not None for tag in ('failure', 'error', 'skipped')):
            raise ValueError('JUnit-Bericht enthält fehlgeschlagene oder ausgelassene Tests.')
        if not case.get('name') or not case.get('classname'):
            raise ValueError('JUnit-Testfall ohne Namen oder Klasse.')
        names.append(f"{case.get('classname')}::{case.get('name')}")
    if len(set(names)) != len(names) or not set(expected) <= set(names):
        raise ValueError('Vereinbarte Testfälle fehlen oder sind mehrdeutig.')
    return names


def verify_review(report, expected, criteria_count):
    if not isinstance(report, dict) or set(expected) - set(report):
        raise ValueError('Unvollständiger Reviewbericht.')
    if any(report[k] != expected[k] for k in expected):
        return False
    if report.get('verdict') not in ('approve', 'changes_required') or not report.get('summary', '').strip():
        raise ValueError('Reviewbericht ohne eindeutiges Urteil und Begründung.')
    criteria = report.get('criteria', [])
    findings = report.get('findings')
    if [c.get('number') for c in criteria] != list(range(1, criteria_count + 1)):
        raise ValueError('Review deckt die Akzeptanzkriterien nicht einzeln ab.')
    if any(c.get('assessment') not in ('met', 'unmet') or not c.get('rationale', '').strip() for c in criteria):
        raise ValueError('Review enthält unbeurteilte Akzeptanzkriterien.')
    if not isinstance(findings, list) or any(set(f) != {'file', 'line', 'severity', 'detail'}
        or f['severity'] not in ('blocking', 'minor') or not f['detail'].strip() for f in findings):
        raise ValueError('Review enthält unvollständige Findings.')
    return report['verdict'] == 'approve' and all(c['assessment'] == 'met' for c in criteria) and not any(
        f['severity'] == 'blocking' for f in findings)


def strict_merge_rules(rules):
    if not isinstance(rules, list):
        return False
    kinds = {rule.get('type') for rule in rules}
    if 'pull_request' not in kinds or 'merge_queue' in kinds:
        return False
    return any(rule.get('type') == 'required_status_checks'
               and rule['parameters'].get('strict_required_status_checks_policy') is True
               and set(CHECKS) <= {check['context'] for check in rule['parameters']['required_status_checks']}
               for rule in rules)


def reconcile_merge(work, pull):
    if pull.get('number') != work['pr']:
        raise ValueError('PR-Nummer weicht vom Checkpoint ab.')
    if pull.get('merged') is True and SHA.fullmatch(pull.get('merge_commit_sha') or ''):
        return 'verify'
    if work.get('merge_attempt') == 'sent':
        return 'wait'
    return 'ready' if pull.get('state') == 'open' and pull.get('merged') is False else 'hold'
