"""Git, GitHub and sandbox boundaries for the Bakami executor."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import sys
import tempfile
from urllib.parse import quote

from runtime import SHA, check_junit


PROTECTED = ('.github', '.agents', '.codex', '.gitmodules', '.gitattributes', '.gitignore',
             'agents.md', 'agents.override.md', 'tools/workflow', 'workflow', 'docs/source',
             'docs/betrieb.md', 'docs/executor.md', 'docs/skills.md')


class BoundaryError(RuntimeError):
    pass


class CommandError(BoundaryError):
    def __init__(self, operation, status):
        super().__init__(f'{operation}: Exitcode {status}')
        self.status = status


def executable(name):
    tool = shutil.which(name)
    if not tool or Path(tool).suffix.lower() != '.exe':
        raise BoundaryError(f'Windows-Programm fehlt oder ist kein natives .exe: {name}')
    return str(Path(tool).resolve())


def regular_tree(path):
    """Reject NTFS reparse points, hardlinks and alternate metadata paths before privileged Git access."""
    pending = [path]
    while pending:
        node = pending.pop()
        info = node.lstat()
        if getattr(info, 'st_file_attributes', 0) & 0x400 or node.is_symlink():
            raise BoundaryError('Der Arbeitsstand enthält einen Verweis auf einen anderen Dateisystempfad.')
        if node.name.lower() in ('.git', 'git~1') or ':' in node.name:
            raise BoundaryError('Der Arbeitsstand enthält einen reservierten Pfad.')
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) and info.st_nlink == 1):
            raise BoundaryError('Der Arbeitsstand enthält einen nicht unterstützten Dateityp.')
        if stat.S_ISDIR(info.st_mode):
            pending.extend(node.iterdir())


def guard_changes(paths):
    for path in paths:
        lower = path.lower()
        if any(lower == protected or lower.startswith(protected + '/') for protected in PROTECTED) or any(
            part in ('agents.md', 'agents.override.md', '.codex', '.gitattributes', '.gitmodules')
            for part in lower.split('/')
        ):
            raise BoundaryError(f'Paket ändert geschützte Steuerung: {path}')


def worker_env(state_path, role, configured):
    names = ('PATH', 'SystemRoot', 'WINDIR', 'COMSPEC', 'PATHEXT', 'ProgramFiles', 'ProgramFiles(x86)',
             'ProgramData', 'SystemDrive', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS')
    env = {name: os.environ[name] for name in names if name in os.environ}
    profile = state_path / f'{role}-profile'
    for suffix in ('AppData/Local', 'AppData/Roaming', 'Temp'):
        (profile / suffix).mkdir(parents=True, exist_ok=True)
    env.update(USERPROFILE=str(profile), APPDATA=str(profile / 'AppData/Roaming'),
               LOCALAPPDATA=str(profile / 'AppData/Local'), TEMP=str(profile / 'Temp'),
               TMP=str(profile / 'Temp'), HOME=str(profile),
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_TERMINAL_PROMPT='0', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',
               DOTNET_CLI_TELEMETRY_OPTOUT='1', PYTHONNOUSERSITE='1')
    if role in ('implement', 'review'):
        env['CODEX_HOME'] = str(configured[role]['auth_home'])
    return env


def schema_for(work):
    text = {'type': 'string'}
    integer = {'type': 'integer'}

    def obj(**properties):
        return {'type': 'object', 'additionalProperties': False, 'properties': properties, 'required': list(properties)}

    def array(items):
        return {'type': 'array', 'items': items}

    def enum(*values):
        return {'type': 'string', 'enum': values}

    return obj(base=enum(work['base']), head=enum(work['head']), version=enum(work['version']),
               verdict=enum('approve', 'changes_required'), summary=text,
               findings=array(obj(file=text, line=integer, severity=enum('blocking', 'minor'), detail=text)),
               criteria=array(obj(number=integer, assessment=enum('met', 'unmet'), rationale=text)))


class Backend:
    def __init__(self, root, common, store, runner, config, remaining, scratch):
        self.root, self.common, self.store, self.runner = root, common, store, runner
        self.config, self.remaining = config, remaining
        self.scratch = scratch
        self.git_exe, self.gh_exe, self.codex = (executable(tool) for tool in ('git', 'gh', 'codex'))
        self.repository = config['repository']
        self.remote = f'https://github.com/{self.repository}.git'
        self.prefix = f'repos/{quote(self.repository, safe="/")}'
        self.base_ref = f"refs/heads/{config['integration_branch']}"
        self.command_env = os.environ.copy()
        self.command_env.pop('GH_REPO', None)
        self.command_env.update(GH_HOST='github.com', GH_PROMPT_DISABLED='1', GIT_TERMINAL_PROMPT='0',
                                NO_COLOR='1')
        self.comment_author = None

    def cmd(self, executable_path, args, *, cwd=None, timeout=90, data=None, env=None):
        return self.runner.run([executable_path, *args], cwd or self.root, min(timeout, self.remaining()),
                               data=data, env=self.command_env if env is None else env)

    def git(self, *args, tree=None, index=None, attr_source=None, data=None):
        git_args = ['-c', 'core.hooksPath=NUL', '-c', 'core.fsmonitor=false', '-c', 'core.quotePath=false', '-c', 'core.protectNTFS=true',
                    '-c', 'core.sshCommand=false', '-c', 'protocol.allow=never', '-c', 'protocol.https.allow=always',
                    '-c', 'core.attributesFile=NUL', '-c', 'commit.gpgsign=false']
        env = self.command_env.copy()
        for name in list(env):
            if name.startswith('GIT_') and name not in {'GIT_TERMINAL_PROMPT', 'GIT_SSL_CAINFO', 'GIT_SSL_CAPATH'}:
                env.pop(name)
        if tree is not None:
            git_args += [f'--git-dir={self.common}', f'--work-tree={tree}']
        if attr_source is not None:
            git_args += [f'--attr-source={attr_source}']
        if index is not None:
            env['GIT_INDEX_FILE'] = str(index)
        result = self.cmd(self.git_exe, git_args + list(args), cwd=tree, env=env, data=data)
        if result.returncode:
            raise CommandError(f'Git {args[0]}', result.returncode)
        return result.stdout.decode('utf-8', errors='strict')

    def api(self, endpoint, *, method='GET', payload=None, paginate=False):
        if endpoint.startswith('/') or '..' in endpoint.split('/'):
            raise BoundaryError('Ungültiger GitHub-Endpunkt.')
        args = ['api', '--hostname', 'github.com', '--method', method,
                '-H', 'X-GitHub-Api-Version: 2022-11-28', '-H', 'Accept: application/vnd.github+json']
        if paginate:
            args += ['--paginate', '--slurp']
        args.append(endpoint)
        if payload is not None:
            args += ['--input', '-']
        result = self.cmd(self.gh_exe, args, data=None if payload is None else json.dumps(payload).encode())
        if result.returncode:
            match = re.search(rb'HTTP (\d{3})\)', result.stderr)
            if match:
                raise CommandError(f'GitHub {method} {endpoint.split("?")[0]} (HTTP {match[1].decode()})', int(match[1]))
            raise CommandError(f'GitHub {method} {endpoint.split("?")[0]}', result.returncode)
        if not result.stdout:
            return None
        value = json.loads(result.stdout)
        return [item for page in value for item in page] if paginate else value

    def project(self, operation, *values):
        result = self.cmd(sys.executable, ['-B', str(Path(__file__).with_name('bakami.py')), '_project',
                                           operation, *values])
        if result.returncode:
            raise BoundaryError('Projectzugriff fehlgeschlagen: ' + result.stderr.decode('utf-8', 'replace')[:500].strip())
        return json.loads(result.stdout)

    def remote_branch(self, ref):
        result = self.git('ls-remote', '--refs', self.remote, ref).splitlines()
        if not result:
            return None
        pieces = result[0].split('\t')
        if len(result) != 1 or len(pieces) != 2 or pieces[1] != ref or not SHA.fullmatch(pieces[0]):
            raise BoundaryError('Git meldet keinen eindeutigen Remote-Branch.')
        return pieces[0]

    def fetch_base(self):
        self.git('fetch', '--no-tags', self.remote, self.base_ref)
        head = self.git('rev-parse', '--verify', 'FETCH_HEAD^{commit}').strip()
        if not SHA.fullmatch(head):
            raise BoundaryError('Git meldet keinen gültigen Base-Commit.')
        return head

    def approved_source(self, base):
        pretty = self.git('status', '--porcelain', '--untracked-files=all', '--', 'tools/workflow', 'workflow', 'docs/source', 'AGENTS.md')
        remote = self.git('diff', '--name-only', 'HEAD', base, '--', 'tools/workflow', 'workflow', 'docs/source', 'AGENTS.md')
        if pretty or remote:
            raise BoundaryError('Freigegebene Steuerdateien müssen unverändert von der Integrationsbasis stammen.')

    def pull(self, work):
        endpoint = f'{self.prefix}/pulls'
        if work.get('pr'):
            pull = self.api(f'{endpoint}/{work["pr"]}')
        else:
            query = f'?state=all&head={quote(self.repository.split("/")[0] + ":" + work["branch"], safe="")}&per_page=100'
            candidates = self.api(endpoint + query, paginate=True)
            if len(candidates) > 1:
                raise BoundaryError('Mehrere PRs nutzen den Paketbranch.')
            if not candidates:
                return None
            pull = self.api(f'{endpoint}/{candidates[0]["number"]}')
        head, base = pull.get('head', {}), pull.get('base', {})
        if (head.get('ref') != work['branch'] or base.get('ref') != self.config['integration_branch']
                or (head.get('repo') or {}).get('full_name', '').lower() != self.repository.lower()
                or (base.get('repo') or {}).get('full_name', '').lower() != self.repository.lower()):
            raise BoundaryError('PR-Repository oder Branch passt nicht zum Checkpoint.')
        return pull

    def actor(self):
        if self.comment_author is None:
            self.comment_author = self.api('user')['login']
        return self.comment_author

    def comment(self, number, marker, body, *, immutable=False, verify_only=False):
        author = self.actor()
        endpoint = f'{self.prefix}/issues/{number}/comments'
        tag = f'<!-- bakami:{marker} -->'
        content = f'{tag}\n{body}'
        existing = [comment for comment in self.api(endpoint + '?per_page=100', paginate=True)
                    if (comment.get('user') or {}).get('login') == author
                    and comment.get('body', '').startswith(tag + '\n')]
        if len(existing) > 1:
            raise BoundaryError('GitHub enthält mehrere Laufmeldungen für dieselbe Kennung.')
        if not existing:
            if verify_only:
                raise BoundaryError('Der veröffentlichte Prüfbericht fehlt.')
            return self.api(endpoint, method='POST', payload={'body': content})['html_url']
        previous = existing[0]
        if previous['body'] != content:
            if immutable or verify_only:
                raise BoundaryError('Der veröffentlichte Prüfbericht hat sich verändert.')
            return self.api(f'{self.prefix}/issues/comments/{previous["id"]}', method='PATCH',
                            payload={'body': content})['html_url']
        return previous['html_url']

    def publish(self, head, context, url):
        latest = self.statuses(head).get(context.casefold())
        if self.status_matches(latest, context, url, self.actor()):
            return
        self.api(f'{self.prefix}/statuses/{head}', method='POST',
                 payload=dict(context=context, state='success', target_url=url, description='Lokaler Executor, geprüfter Commit'))

    def statuses(self, head):
        rows = self.api(f'{self.prefix}/commits/{head}/statuses?per_page=100', paginate=True)
        latest = {}
        for row in rows:
            key = row['context'].casefold()
            if key not in latest or row['id'] > latest[key]['id']:
                latest[key] = row
        return latest

    @staticmethod
    def status_matches(row, context, url, actor):
        return bool(row and row['context'] == context and row['state'] == 'success' and row['target_url'] == url
                    and (row.get('creator') or {}).get('login') == actor)

    def verify_statuses(self, head, contexts, url):
        approved = self.statuses(head)
        actor = self.actor()
        if not all(self.status_matches(approved.get(context.casefold()), context, url, actor) for context in contexts):
            raise BoundaryError('Remote fehlen die unveränderten Prüfnachweise der autorisierten Identität.')

    def tree(self, commit, path, index):
        if path.exists():
            raise BoundaryError('Ausführungsordner ist bereits vorhanden.')
        path.mkdir()
        entries = self.git('ls-tree', '-r', '-z', commit).split('\0')
        if any(entry and entry.split(' ', 1)[0] not in ('100644', '100755') for entry in entries):
            raise BoundaryError('Git-Tree enthält Symlinks oder Submodule.')
        self.git('read-tree', commit, tree=path, index=index)
        self.git('checkout-index', '--all', tree=path, index=index)
        regular_tree(path)

    def commit(self, path, index, parent, issue):
        regular_tree(path)
        self.git('add', '--all', '--', '.', tree=path, index=index, attr_source=parent)
        files = self.git('diff', '--cached', '--name-only', '-z', parent, tree=path, index=index).split('\0')
        if files == ['']:
            raise BoundaryError('Die Implementierung hat keine Git-Änderung geliefert.')
        guard_changes(files[:-1])
        tree = self.git('write-tree', tree=path, index=index).strip()
        return self.git('-c', 'user.name=Bakami Executor', '-c', 'user.email=bakami-executor@users.noreply.github.com',
                        'commit-tree', tree, '-p', parent, '-m', f'Bakami #{issue}: Umsetzung', tree=path, index=index).strip()

    def permissions(self, writable):
        access = 'write' if writable else 'read'
        return ['-c', 'windows.sandbox="mxc"', '-c', 'default_permissions="bakami_executor"',
                '-c', f'permissions.bakami_executor.filesystem={{":minimal"="read",":workspace_roots"="{access}"}}',
                '-c', 'permissions.bakami_executor.network.enabled=false']

    def sandbox(self, program, args, cwd, timeout=90, *, writable=True):
        return self.cmd(self.codex, ['sandbox', '-P', 'bakami_executor', *self.permissions(writable), '--', program, *args],
                        cwd=cwd, timeout=timeout, env=worker_env(self.store.path, 'checks', self.config))

    def preflight(self):
        version = self.cmd(self.codex, ['--version'])
        git_version = self.cmd(self.git_exe, ['--version'])
        gh_version = self.cmd(self.gh_exe, ['--version'])
        if any(r.returncode for r in (version, git_version, gh_version)):
            raise BoundaryError('Versionsprüfung von Git, gh oder Codex fehlgeschlagen.')
        with tempfile.TemporaryDirectory(dir=self.scratch, prefix='probe-') as name, socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            guard = Path(name) / 'outside'
            guard.write_text('private', encoding='utf-8')
            scratch = Path(name) / 'sandbox'
            scratch.mkdir()
            probe = ('import os,pathlib,socket,sys\n'
                     'p,port,write,*credential_paths=sys.argv[1:]\n'
                     'assert not any(k in os.environ for k in ("CODEX_HOME","GH_TOKEN","GITHUB_TOKEN","OPENAI_API_KEY"))\n'
                     'for protected in (p, *credential_paths):\n'
                     '    try:\n'
                     '        with open(protected,"rb") as file: file.read(1)\n'
                     '    except PermissionError: pass\n'
                     '    else: sys.exit(72)\n'
                     'try: pathlib.Path(p).write_text("altered")\n'
                     'except PermissionError: pass\n'
                     'else: sys.exit(71)\n'
                     'try: socket.create_connection(("127.0.0.1",int(port)),0.5).close()\n'
                     'except OSError: pass\n'
                     'else: sys.exit(73)\n'
                     'try: pathlib.Path("probe-written").touch()\n'
                     'except PermissionError: sys.exit(0 if write=="0" else 74)\n'
                     'sys.exit(0 if write=="1" else 75)\n')
            credentials = {str(Path(self.config[role]['auth_home']) / 'auth.json') for role in ('implement', 'review')
                           if role in self.config and (Path(self.config[role]['auth_home']) / 'auth.json').is_file()}
            for writable in (False, True):
                check = self.sandbox(sys.executable, ['-I', '-B', '-c', probe, str(guard), str(listener.getsockname()[1]),
                                                      str(int(writable)), *sorted(credentials)], scratch, writable=writable)
                if check.returncode or (scratch / 'probe-written').is_file() != writable or guard.read_text(encoding='utf-8') != 'private':
                    raise BoundaryError(f'MXC-Datei-/Netzwerkprobe fehlgeschlagen (Exitcode {check.returncode}).')

    def agent(self, role, path, prompt, schema=None):
        settings = self.config[role]
        args = ['-a', 'never', *self.permissions(role == 'implement'), '-c', 'web_search="disabled"',
                '-c', 'shell_environment_policy.exclude=["CODEX_HOME","GH_TOKEN","GITHUB_TOKEN","OPENAI_API_KEY","GIT_ASKPASS"]']
        for feature in ('hooks', 'multi_agent', 'multi_agent_v2', 'apps', 'plugins', 'browser_use',
                        'browser_use_external', 'in_app_browser', 'remote_plugin'):
            args.extend(('-c', f'features.{feature}=false'))
        args += ['-c', 'mcp_servers={}',
                'exec', '--ignore-user-config', '--ignore-rules', '--ephemeral', '--json', '--skip-git-repo-check',
                '--model', settings['model']]
        if schema:
            args += ['--output-schema', str(schema)]
        result = self.cmd(self.codex, [*args, '-'], cwd=path, timeout=settings['timeout_seconds'],
                          env=worker_env(self.store.path, role, self.config), data=prompt.encode())
        if result.returncode:
            raise CommandError(f'Codex {role}', result.returncode)
        events = [json.loads(line) for line in result.stdout.splitlines()]
        usages = [entry['usage'] for entry in events if entry['type'] == 'turn.completed']
        threads = [entry['thread_id'] for entry in events if entry['type'] == 'thread.started']
        if len(usages) != 1 or len(threads) != 1 or any(entry['type'] == 'turn.failed' for entry in events):
            raise BoundaryError('Codex lieferte keinen eindeutig abgeschlossenen Lauf mit Nutzungsnachweis.')
        token_count = sum(usages[0][key] for key in ('input_tokens', 'output_tokens'))
        if type(token_count) is not int or token_count <= 0:
            raise BoundaryError('Codex lieferte keine auswertbare Tokenzahl.')
        output = [event['item']['text'] for event in events if event['type'] == 'item.completed'
                  and event['item']['type'] == 'agent_message']
        return token_count, threads[0], output[-1] if output else ''

    def test(self, path, plan, cases):
        evidence_file = path.joinpath(*plan['report'].split('/'))
        if evidence_file.exists():
            raise BoundaryError('Der Prüfbericht ist bereits im Kandidaten enthalten.')
        reports = []
        for args in plan['commands']:
            program = executable(args[0])
            result = self.sandbox(program, args[1:], path, timeout=plan['timeout_seconds'])
            reports.append(dict(program=Path(program).name, arguments=args[1:], exit_code=result.returncode,
                                output_sha256=hashlib.sha256(result.stdout + result.stderr).hexdigest()))
            if result.returncode:
                detail = (result.stdout + result.stderr).decode('utf-8', 'replace')[-6000:]
                return False, dict(commands=reports, diagnostic=detail)
        regular_tree(path)
        if not evidence_file.is_file() or evidence_file.stat().st_size > 1024 * 1024:
            return False, dict(commands=reports, diagnostic='Prüfbericht fehlt oder überschreitet die Größe.')
        raw = evidence_file.read_bytes()
        try:
            verified = check_junit(raw, cases)
        except ValueError as error:
            return False, dict(commands=reports, diagnostic=str(error))
        return True, dict(commands=reports, cases=verified, report_sha256=hashlib.sha256(raw).hexdigest())
