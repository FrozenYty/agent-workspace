"""Host port: the environment every workspace tool is built on.

This module depends on the Python standard library only. It must not import
``lib``, the kernel, or any workspace tool.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterator

sys.dont_write_bytecode = True


class HostUnavailable(Exception):
    """A host port exists but the current machine cannot provide it."""

    def __init__(self, operation: str, reason: str):
        self.operation = operation
        self.reason = reason
        super().__init__(f"{operation}: {reason}")


@dataclass(frozen=True)
class FileStat:
    size: int
    mtime_ns: int


@dataclass(frozen=True)
class CheckResult:
    status: str
    kind: str
    operation: str
    detail: str = ""


def _read_text(target: Path, *, errors: str) -> str:
    """Read UTF-8 text, retrying transient Windows sharing violations."""
    deadline = time.monotonic() + 2.0
    while True:
        try:
            return target.read_text(encoding="utf-8", errors=errors)
        except PermissionError:
            if target.is_dir() or time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


class FileSystem:
    """The workspace's only text-file port."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def read_text(self, path: Path) -> str:
        return _read_text(Path(path), errors="replace")

    def read_text_strict(self, path: Path) -> str:
        return _read_text(Path(path), errors="strict")

    def write_text_atomic(self, path: Path, text: str) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        try:
            temporary.write_text(text, encoding="utf-8", newline="\n")
            deadline = time.monotonic() + 2.0
            while True:
                try:
                    os.replace(temporary, target)
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.01)
        finally:
            if temporary.exists():
                temporary.unlink()

    def exists(self, path: Path) -> bool:
        return Path(path).exists()

    def list_dir(self, path: Path) -> list[Path]:
        return list(Path(path).iterdir())

    def stat(self, path: Path) -> FileStat:
        value = Path(path).stat()
        return FileStat(size=value.st_size, mtime_ns=value.st_mtime_ns)

    def mkdir(self, path: Path) -> None:
        Path(path).mkdir(parents=True, exist_ok=True)

    def remove(self, path: Path, recursive: bool = False, missing_ok: bool = True) -> None:
        target = Path(path)
        if not target.exists():
            if missing_ok:
                return
            raise FileNotFoundError(target)
        if target.is_dir():
            if recursive:
                shutil.rmtree(target)
            else:
                target.rmdir()
        else:
            target.unlink()


class Clock:
    def now_local(self) -> str:
        return datetime.now().astimezone().isoformat(timespec="seconds")

    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

    def today(self) -> date:
        return datetime.now().astimezone().date()


class Environment:
    """A per-host environment snapshot.

    Production code passes the process environment; the test runtime passes an isolated
    copy with a session overlay. The host never mutates the mapping it receives.
    """

    def __init__(self, values=None):
        self._values = dict(os.environ if values is None else values)

    def get(self, name: str) -> str | None:
        return self._values.get(name) or None


class Session:
    def __init__(self, env_name: str | None, environment: Environment | None = None):
        self.env_name = env_name
        self.environment = environment or Environment()

    @property
    def id(self) -> str | None:
        if not self.env_name:
            return None
        return self.environment.get(self.env_name)


class Lock:
    """Advisory cross-process lock, used only where callers choose to use it."""

    @contextmanager
    def exclusive(self, path: Path, timeout: float = 0.0) -> Iterator[None]:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_RDWR | os.O_CREAT, 0o600)
        deadline = time.monotonic() + max(0.0, timeout)
        try:
            while True:
                try:
                    _lock_fd(fd)
                    break
                except OSError as exc:
                    if time.monotonic() >= deadline:
                        raise HostUnavailable("lock.exclusive", str(exc)) from exc
                    time.sleep(0.05)
            try:
                yield
            finally:
                _unlock_fd(fd)
        finally:
            os.close(fd)


def _lock_fd(fd: int) -> None:
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock_fd(fd: int) -> None:
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)


class Host:
    def __init__(self, root: Path, config: dict | None = None, env=None):
        settings = config or {}
        self.fs = FileSystem(root)
        self.clock = Clock()
        self.env = Environment(env)
        self.session = Session(settings.get("session_env"), self.env)
        self.lock = Lock()

    def check(self) -> list[CheckResult]:
        results: list[CheckResult] = []

        def probe(operation: str, kind: str, action, detail: str = "") -> None:
            try:
                actual = action()
            except Exception as exc:
                results.append(CheckResult("fail" if kind == "base" else "warn", kind, operation, str(exc)))
            else:
                if actual is False:
                    results.append(CheckResult("fail" if kind == "base" else "warn", kind, operation, "probe returned false"))
                else:
                    results.append(CheckResult("ok", kind, operation, detail if detail else ("" if actual is True else str(actual))))

        root = self.fs.root
        probe("fs.root", "base", lambda: root.is_dir(), str(root))
        temporary = None
        try:
            # A write probe is tool-owned ephemeral output: it belongs under the host cache,
            # never at the repository root. The cache directory may remain empty.
            cache = root / "tmp" / "cache" / "host"
            self.fs.mkdir(cache)
            temporary = Path(tempfile.mkdtemp(prefix="probe-", dir=cache))
            seed = temporary / "seed.txt"
            probe("fs.read_text", "base", lambda: self.fs.write_text_atomic(seed, "one") or self.fs.read_text(seed) == "one")
            probe("fs.read_text_strict", "base", lambda: self.fs.read_text_strict(seed) == "one")
            probe("fs.write_text_atomic", "base", lambda: self.fs.write_text_atomic(seed, "two") or self.fs.read_text(seed) == "two")
            probe("fs.exists", "base", lambda: self.fs.exists(seed))
            probe("fs.list_dir", "base", lambda: seed.name in [path.name for path in self.fs.list_dir(temporary)])
            probe("fs.stat", "base", lambda: self.fs.stat(seed).size == 3)
            nested = temporary / "nested" / "dir"
            probe("fs.mkdir", "base", lambda: self.fs.mkdir(nested) or nested.is_dir())
            probe("fs.remove", "base", lambda: self.fs.remove(nested, recursive=True) or not nested.exists())
            probe("clock.now_local", "base", self.clock.now_local, self.clock.now_local())
            probe("clock.now_utc", "base", lambda: self.clock.now_utc().tzinfo is not None)
            probe("clock.today", "base", lambda: isinstance(self.clock.today(), date))
            probe("env.get", "base", lambda: isinstance(self.env.get("PATH"), (str, type(None))))
            session = self.session.id
            results.append(
                CheckResult(
                    "ok" if session else "warn",
                    "base",
                    "session.id",
                    session or f"env {self.session.env_name or '(unset)'} is not set",
                )
            )
            lock_path = temporary / "lock"
            probe("lock.exclusive", "extension", lambda: _probe_lock(self.lock, lock_path))
        except Exception as exc:
            results.append(CheckResult("fail", "base", "fs.probe_dir", str(exc)))
        finally:
            if temporary is not None:
                _cleanup_probe(temporary, results)
        return results


def _cleanup_probe(temporary: Path, results: list[CheckResult]) -> None:
    """Remove the probe and report a failure instead of hiding it."""
    detail = ""
    try:
        shutil.rmtree(temporary, ignore_errors=True)
    except Exception as exc:
        detail = str(exc)
    try:
        leftover = temporary.exists()
    except Exception as exc:
        leftover = True
        detail = detail or str(exc)
    if leftover:
        message = f"probe left behind at {temporary}; run `tmp cache clean host`"
        if detail:
            message = f"{detail}; {message}"
        results.append(CheckResult("fail", "base", "fs.cleanup", message))


def _probe_lock(lock: Lock, path: Path) -> bool:
    with lock.exclusive(path, timeout=0.5):
        return True
