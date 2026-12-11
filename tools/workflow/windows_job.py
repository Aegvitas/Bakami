"""Bound every child process to a Windows Job Object before releasing it."""

import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time


class RunInterrupted(RuntimeError):
    pass


class TreeUnverified(RuntimeError):
    pass


class BasicLimits(C.Structure):
    _fields_ = [('process_time', C.c_int64), ('job_time', C.c_int64),
                ('flags', W.DWORD), ('min_working_set', C.c_size_t),
                ('max_working_set', C.c_size_t), ('active_process_limit', W.DWORD),
                ('affinity', C.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]


class Limits(C.Structure):
    _fields_ = [('basic', BasicLimits), ('io', C.c_uint64 * 6),
                ('memory', C.c_size_t * 4)]


class Accounting(C.Structure):
    _fields_ = [('times', C.c_int64 * 4), ('faults', W.DWORD), ('started', W.DWORD),
                ('active', W.DWORD), ('exited', W.DWORD)]


class Job:
    def __init__(self):
        if sys.platform != 'win32':
            raise RuntimeError('Der Executor benötigt Windows.')
        api = C.WinDLL('kernel32', use_last_error=True)
        definitions = {
            'CreateJobObjectW': (W.HANDLE, W.LPVOID, W.LPCWSTR),
            'SetInformationJobObject': (W.BOOL, W.HANDLE, W.INT, W.LPVOID, W.DWORD),
            'QueryInformationJobObject': (W.BOOL, W.HANDLE, W.INT, W.LPVOID, W.DWORD, W.LPVOID),
            'AssignProcessToJobObject': (W.BOOL, W.HANDLE, W.HANDLE),
            'TerminateJobObject': (W.BOOL, W.HANDLE, W.UINT),
            'CloseHandle': (W.BOOL, W.HANDLE),
        }
        for name, (result, *arguments) in definitions.items():
            fn = getattr(api, name)
            fn.restype, fn.argtypes = result, arguments
        self.api = api
        self.handle = self.checked(api.CreateJobObjectW(None, None))
        limits = Limits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, no breakaway
        try:
            self.checked(api.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)))
        except OSError:
            self.close()
            raise

    @staticmethod
    def checked(value):
        if not value:
            raise C.WinError(C.get_last_error())
        return value

    def close(self):
        self.api.CloseHandle(self.handle)

    def add(self, process):
        self.checked(self.api.AssignProcessToJobObject(self.handle, int(process._handle)))

    def active(self):
        status = Accounting()
        self.checked(self.api.QueryInformationJobObject(self.handle, 1, C.byref(status), C.sizeof(status), None))
        return status.active

    def terminate(self):
        try:
            if self.active():
                self.checked(self.api.TerminateJobObject(self.handle, 1))
            until = time.monotonic() + 8
            while self.active():
                if time.monotonic() >= until:
                    raise TreeUnverified('Windows meldet weiterhin aktive Prozesse im Job.')
                time.sleep(0.05)
        except OSError as error:
            raise TreeUnverified('Windows konnte den leeren Prozessbaum nicht bestätigen.') from error


# The trusted Python bootstrap cannot start the actual executable before Job.add.
BOOTSTRAP = (
    'import subprocess,sys\n'
    'if sys.stdin.buffer.read(1) != b"1": sys.exit(125)\n'
    'with open(sys.argv[1], "rb") as payload:\n'
    '    sys.exit(subprocess.call(sys.argv[2:], stdin=payload, shell=False))\n'
)
MAX_OUTPUT = 16 * 1024 * 1024


class JobRunner:
    def __init__(self, path: Path, stopped=lambda: False):
        self.path = path
        self.stopped = stopped

    def run(self, args, cwd, timeout, *, data=None, env=None):
        if timeout <= 0 or self.stopped():
            raise RunInterrupted('Stopp oder Zeitlimit vor dem Start.')
        if not Path(args[0]).is_absolute() or Path(args[0]).suffix.lower() != '.exe':
            raise ValueError('Nur geprüfte absolute .exe-Pfade werden ausgeführt.')
        with tempfile.TemporaryDirectory(dir=self.path, prefix='job-') as name:
            scratch = Path(name)
            input_path = scratch / 'input'
            input_path.write_bytes(data or b'')
            with (scratch / 'stdout').open('w+b') as out, (scratch / 'stderr').open('w+b') as err:
                job = Job()
                try:
                    return self._call(job, [sys.executable, '-I', '-B', '-c', BOOTSTRAP,
                                            str(input_path), *args], cwd, timeout, env, out, err)
                finally:
                    job.close()

    def _call(self, job, args, cwd, timeout, env, out, err):
        with sp.Popen(args, cwd=cwd, stdin=sp.PIPE, stdout=out, stderr=err, env=env,
                      creationflags=sp.CREATE_NO_WINDOW) as child:
            try:
                job.add(child)
            except OSError:
                child.kill()
                raise
            try:
                child.stdin.write(b'1')
                child.stdin.close()
                deadline = time.monotonic() + timeout
                while child.poll() is None or job.active():
                    if self.stopped() or time.monotonic() >= deadline:
                        raise RunInterrupted('Stopp oder Zeitlimit im laufenden Schritt.')
                    if max(os.fstat(out.fileno()).st_size, os.fstat(err.fileno()).st_size) > MAX_OUTPUT:
                        raise RuntimeError('Ausgabegrenze des Ausführers überschritten.')
                    time.sleep(0.1)
            finally:
                job.terminate()
            for handle in (out, err):
                handle.seek(0)
            stdout, stderr = out.read(MAX_OUTPUT + 1), err.read(MAX_OUTPUT + 1)
            if max(len(stdout), len(stderr)) > MAX_OUTPUT:
                raise RuntimeError('Ausgabegrenze des Ausführers überschritten.')
            return sp.CompletedProcess(args, child.returncode, stdout, stderr)
