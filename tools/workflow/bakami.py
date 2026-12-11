"""Bakami workflow setup and explicit Windows execution commands."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import time
from uuid import uuid4

from controller import Budget, Controller, Hold, Pause, new_state, read_json, utc_now, validate_config
from executor import executable
from runtime import RunStore
from windows_job import RunInterrupted, TreeUnverified

ROOT = Path(__file__).resolve().parents[2]


def repository_state():
    if sys.platform != 'win32':
        raise ValueError('Der lokale Bakami-Executor benötigt Windows.')
    result = sp.run([executable('git'), 'rev-parse', '--path-format=absolute', '--show-toplevel', '--git-common-dir'],
                    cwd=ROOT, capture_output=True, timeout=8, check=True, encoding='utf-8')
    checkout, common = (Path(value).resolve() for value in result.stdout.splitlines())
    if checkout != ROOT or not common.is_dir():
        raise ValueError('Der Controller muss aus der Wurzel eines echten Git-Checkouts stammen.')
    return common, RunStore(common / 'bakami')


def request(store, kind):
    state = store.load()
    if state is None or state.get('state') != 'running':
        print('Kein aktiver Lauf.')
        return 0
    owner = state['owner']
    (store.path / f'{kind}-{owner}').touch()
    if kind == 'pause':
        print('Pause angefordert. Der aktuelle Schritt erreicht seinen nächsten sicheren Checkpoint.')
        return 0
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            with store.lock():
                latest = store.load()
                if latest.get('owner') != owner:
                    print('Die angefragte Laufkennung ist nicht mehr aktiv.')
                    return 1
                if latest.get('state') in ('stopped', 'paused', 'idle', 'budget', 'hold', 'error'):
                    print(f"Executor bestätigt: {latest['state']}. Die Job-Prozessbäume sind beendet.")
                    return 0
                print('Controller ist beendet. Eine überprüfte Stoppbestätigung fehlt; Status abgleichen.')
                return 1
        except RuntimeError:
            time.sleep(0.25)
    print('Stopp angefordert. Prozessende ist noch nicht bestätigt.')
    return 1


def profile(store):
    path = store.path / 'executor.json'
    if not path.is_file():
        raise ValueError(f'Kein freigegebenes Executorprofil unter {path}. Siehe docs/executor.md.')
    config = read_json(path)
    validate_config(config)
    return config, hashlib.sha256(path.read_bytes()).hexdigest()


def run(options, common, store):
    with store.lock():
        config, digest = profile(store)
        last = store.load()
        if last and last.get('state') == 'unsafe':
            raise ValueError('Prozessbaum war nicht überprüfbar. Executorzustand vor einer Fortsetzung prüfen.')
        if options.command == 'resume':
            if last is None:
                raise ValueError('Es gibt keinen gespeicherten Lauf.')
            if last.get('config_sha256') != digest:
                raise ValueError('Executorprofil wurde geändert. Für ein geändertes Budget `run` ausdrücklich starten.')
            state = last
        else:
            packages = config['max_packages'] if options.max_packages is None else options.max_packages
            minutes = config['max_minutes'] if options.max_minutes is None else options.max_minutes
            state = new_state(config, last, packages, minutes)
        if last and last.get('unmeasured_agent') and not getattr(options, 'reconcile_usage', False):
            raise ValueError('Letzte Modellnutzung ist unbestätigt. Provider-Verbrauch und Sicherheitsgrenzen abgleichen.')
        if last and last.get('work') and last.get('config_sha256') != digest:
            raise ValueError('Aktives Paket ist an sein bisheriges Executorprofil gebunden.')
        state.update(state='running', owner=uuid4().hex, last_activity=utc_now(), config_sha256=digest, reason='')
        store.save(state)
        try:
            controller = Controller(ROOT, common, store, config, state)
            message = controller.run()
            state.update(state='idle', reason=message)
        except Pause as error:
            state.update(state='paused', reason=str(error))
        except Budget as error:
            state.update(state='budget', reason=str(error))
        except RunInterrupted as error:
            halted = (store.path / f'stop-{state["owner"]}').is_file()
            state.update(state='stopped' if halted else 'budget', reason=str(error))
        except TreeUnverified as error:
            state.update(state='unsafe', reason=str(error))
        except Hold as error:
            state.update(state='hold', reason=str(error))
        except KeyboardInterrupt:
            state.update(state='stopped', reason='Lokaler Abbruch. Letzter persistierter Schritt ist erhalten.')
        except (ValueError, KeyError, OSError, RuntimeError) as error:
            state.update(state='error', reason=str(error)[:1000])
        finally:
            state['last_activity'] = utc_now()
            store.save(state)
        print(f"{state['state']}: {state['reason']}")
        return int(state['state'] in ('unsafe', 'hold', 'error'))


def project_worker(args):
    from projekt import Project
    project = Project(ROOT)
    operation = args[0]
    if operation == 'config' and len(args) == 1:
        value = project.config
    elif operation == 'items' and len(args) == 1:
        value = project.items()
    elif operation == 'status' and len(args) == 3:
        project.set_status(args[1], args[2])
        value = None
    elif operation == 'check_status' and len(args) == 3:
        project.check_status(args[1], args[2])
        value = None
    else:
        raise ValueError('Ungültige Project-Operation.')
    print(json.dumps(value, ensure_ascii=True))
    return 0


def commands():
    parser = argparse.ArgumentParser(description='Bakami-Workflow für einen einzelnen Windows-Executor')
    cli = parser.add_subparsers(dest='command', required=True)
    setup = cli.add_parser('setup', help='GitHub-Einrichtung prüfen oder ausdrücklich anwenden')
    mode = setup.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--apply', action='store_true')
    start = cli.add_parser('run', help='Neues freigegebenes Zeit- und Paketbudget starten')
    start.add_argument('--max-packages', type=int)
    start.add_argument('--max-minutes', type=int)
    start.add_argument('--reconcile-usage', action='store_true',
                       help='Neues Laufbudget nach geprüftem früherem Providerverbrauch ausdrücklich autorisieren')
    cli.add_parser('resume', help='Am Checkpoint mit demselben Laufbudget fortsetzen')
    cli.add_parser('pause', help='Am nächsten sicheren Checkpoint pausieren')
    cli.add_parser('stop', help='Aktiven Prozessbaum beenden und Beendigung prüfen')
    cli.add_parser('status', help='Lokalen Checkpoint ohne externe Abfragen zeigen')
    return parser


def main(argv):
    try:
        if argv[:1] == ['_project']:
            return project_worker(argv[1:])
        args = commands().parse_args(argv)
        if args.command == 'setup':
            from github_setup import setup
            setup(ROOT, args.apply)
            return 0
        common, store = repository_state()
        if args.command == 'status':
            state = store.load()
            result = dict(state='not_started')
            if state:
                work = state.get('work') or {}
                result = {key: state.get(key) for key in ('state', 'run_id', 'last_activity', 'reason', 'packages',
                                                          'agent_calls', 'tokens', 'last_result', 'unmeasured_agent')}
                result['work'] = {key: work[key] for key in ('issue', 'phase', 'branch', 'base', 'head', 'pr', 'report_url') if key in work}
                if state['state'] == 'running':
                    try:
                        with store.lock():
                            result['state'] = 'interrupted'
                    except RuntimeError:
                        pass
            print(json.dumps(result, indent=2, ensure_ascii=True))
            return 0
        if args.command in ('pause', 'stop'):
            return request(store, args.command)
        return run(args, common, store)
    except (ValueError, KeyError, OSError, RuntimeError, sp.SubprocessError) as error:
        print(str(error)[:1000], file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
