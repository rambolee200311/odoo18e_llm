#!/usr/bin/env python3
"""BeeSmart Agent target-specific offline deployment helper.

This is intentionally bound to the production profile in deployment.conf. It
does not manage Odoo or Nginx processes; Odoo start/stop remains in BaoTa.
"""

from __future__ import annotations

import ast
import argparse
import codecs
import configparser
import contextlib
import datetime as dt
import email
import hashlib
import json
import os
import platform
import pwd
import re
import selectors
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
INSTALL_LOG_ROOT = Path("/var/log/beesmart-agent")
INSTALL_HEARTBEAT_SECONDS = 30.0
_ACTIVE_INSTALL_PROGRESS: "InstallProgress | None" = None


class DeploymentError(RuntimeError):
    pass


class InstallProgress:
    """Live installer progress and a permission-restricted, redacted log."""

    _SENSITIVE_VALUE = re.compile(
        r"(?i)(\b(?:api[_-]?key|password|passwd|secret|token|credential|authorization|auth[_-]?token|db[_-]?password)\b"
        r"\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
    )
    _BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")
    _OPENAI_KEY = re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b")
    _SENSITIVE_START = re.compile(
        r"(?i)\b(?:api[_-]?key|password|passwd|secret|token|credential|authorization|auth[_-]?token|db[_-]?password)\b\s*[:=]"
    )

    def __init__(self, log_root: Path, cfg: configparser.ConfigParser):
        self.log_root = log_root
        self.cfg = cfg
        self.log_path: Path | None = None
        self._file = None
        self._lock = threading.RLock()
        self._active_stage: dict[str, Any] | None = None
        self._stages: list[dict[str, Any]] = []
        self._stage_number = 0
        self._started = time.monotonic()
        self._started_at = dt.datetime.now().astimezone()
        self.plan_only = False
        self.failure: dict[str, Any] | None = None
        self._heartbeat_stop: threading.Event | None = None
        self._heartbeat_thread: threading.Thread | None = None
        self._pending = {"stdout": "", "stderr": ""}
        self._secrets: set[str] = set()
        self._register_secrets(os.environ)
        for section in cfg.sections():
            for key, value in cfg.items(section):
                if re.search(r"(?i)(password|secret|api[_-]?key|token|credential|authorization)", key) and len(value) >= 3:
                    self._secrets.add(value)

    def open(self) -> None:
        if self.log_root.is_symlink():
            raise DeploymentError(f"Installer log directory may not be a symlink: {self.log_root}")
        self.log_root.mkdir(mode=0o750, parents=True, exist_ok=True)
        if not self.log_root.is_dir() or self.log_root.is_symlink():
            raise DeploymentError(f"Installer log path is not a safe directory: {self.log_root}")
        stamp = self._started_at.strftime("%Y%m%d-%H%M%S")
        candidate = self.log_root / f"install-{stamp}.log"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        suffix = 0
        while True:
            path = candidate if suffix == 0 else self.log_root / f"install-{stamp}-{suffix:02d}.log"
            try:
                fd = os.open(path, flags, 0o600)
                os.fchmod(fd, 0o600)
                self._file = os.fdopen(fd, "w", encoding="utf-8", buffering=1)
                self.log_path = path
                break
            except FileExistsError:
                suffix += 1
        self._write_log(f"INSTALL_LOG_START started={self._started_at.isoformat()} pid={os.getpid()}\n")

    def _register_secrets(self, env: dict[str, str] | os._Environ[str]) -> None:
        for key, value in env.items():
            if value and len(value) >= 3 and re.search(r"(?i)(password|secret|api[_-]?key|token|credential|authorization)", key):
                self._secrets.add(value)

    def _redact(self, text: str) -> str:
        for secret in sorted(self._secrets, key=len, reverse=True):
            text = text.replace(secret, "[REDACTED]")
        text = self._SENSITIVE_VALUE.sub(lambda match: match.group(1) + "[REDACTED]", text)
        text = self._BEARER.sub("Bearer [REDACTED]", text)
        return self._OPENAI_KEY.sub("[REDACTED_OPENAI_KEY]", text)

    def _write_log(self, text: str) -> None:
        if self._file is None:
            return
        self._file.write(text)
        self._file.flush()

    def write_stream(self, channel: str, text: str) -> None:
        """Redact streamed output without holding back ordinary progress output."""
        if not text:
            return
        with self._lock:
            buffer = self._pending[channel] + text
            lines = buffer.splitlines(keepends=True)
            buffer = ""
            if lines and not lines[-1].endswith(("\n", "\r")):
                buffer = lines.pop()
            for line in lines:
                self._write_log(self._redact(line))
            safe_limit = max(0, len(buffer) - 8192)
            if safe_limit:
                for match in self._SENSITIVE_START.finditer(buffer):
                    if match.start() < safe_limit:
                        tail = buffer[match.start():]
                        value_end = re.search(r"[\r\n]", tail)
                        if value_end is None or match.start() + value_end.start() >= safe_limit:
                            safe_limit = match.start()
                for secret in self._secrets:
                    pos = buffer.find(secret)
                    if 0 <= pos < safe_limit < pos + len(secret):
                        safe_limit = pos
                for pattern in (self._BEARER, self._OPENAI_KEY):
                    for match in pattern.finditer(buffer):
                        if match.start() < safe_limit < match.end():
                            safe_limit = match.start()
                if safe_limit:
                    self._write_log(self._redact(buffer[:safe_limit]))
                    buffer = buffer[safe_limit:]
            self._pending[channel] = buffer

    def finish_stream(self, channel: str) -> None:
        with self._lock:
            pending = self._pending[channel]
            if pending:
                self._write_log(self._redact(pending))
                self._pending[channel] = ""

    def register_child_environment(self, env: dict[str, str] | None) -> None:
        if env:
            self._register_secrets(env)

    @staticmethod
    def _failure_codes(exc: BaseException) -> tuple[int, int | str | None]:
        if isinstance(exc, KeyboardInterrupt):
            return 130, None
        if isinstance(exc, subprocess.TimeoutExpired):
            return 2, "timeout"
        if isinstance(exc, subprocess.CalledProcessError):
            return 2, int(exc.returncode)
        match = re.search(r"Command failed \((\d+)\)", str(exc))
        return 2, int(match.group(1)) if match else None

    def start_stage(self, name: str) -> None:
        with self._lock:
            if self._active_stage is not None:
                self.finish_stage("PASS")
            self._stage_number += 1
            started_at = dt.datetime.now().astimezone()
            stage = {
                "number": self._stage_number,
                "name": name,
                "started_at": started_at,
                "started": time.monotonic(),
                "result": "RUNNING",
                "duration": None,
            }
            self._active_stage = stage
            print(f"STAGE {stage['number']:02d} START name={name} started={started_at.isoformat()}", flush=True)
            self._heartbeat_stop = threading.Event()
            self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop, args=(stage,), daemon=True)
            self._heartbeat_thread.start()

    def _heartbeat_loop(self, stage: dict[str, Any]) -> None:
        assert self._heartbeat_stop is not None
        while not self._heartbeat_stop.wait(INSTALL_HEARTBEAT_SECONDS):
            elapsed = time.monotonic() - stage["started"]
            with self._lock:
                if self._active_stage is not stage:
                    return
                print(
                    f"STAGE {stage['number']:02d} RUNNING name={stage['name']} elapsed={elapsed:.1f}s",
                    flush=True,
                )

    def _stop_heartbeat(self) -> None:
        stop, thread = self._heartbeat_stop, self._heartbeat_thread
        self._heartbeat_stop = None
        self._heartbeat_thread = None
        if stop:
            stop.set()
        if thread and thread is not threading.current_thread():
            thread.join(timeout=1)

    def finish_stage(self, result: str = "PASS") -> None:
        with self._lock:
            stage = self._active_stage
            if stage is None:
                return
            self._stop_heartbeat()
            stage["result"] = result
            stage["duration"] = time.monotonic() - stage["started"]
            finished_at = dt.datetime.now().astimezone()
            self._stages.append(stage)
            self._active_stage = None
            print(
                f"STAGE {stage['number']:02d} END name={stage['name']} started={stage['started_at'].isoformat()} "
                f"result={result} duration={stage['duration']:.1f}s finished={finished_at.isoformat()}",
                flush=True,
            )

    def fail_active_stage(self, exc: BaseException) -> None:
        with self._lock:
            stage = self._active_stage
            if stage is None:
                return
            self._stop_heartbeat()
            stage["result"] = "FAIL"
            stage["duration"] = time.monotonic() - stage["started"]
            stage["error"] = self._redact(str(exc))
            stage["exit_code"], stage["command_exit_code"] = self._failure_codes(exc)
            self._stages.append(stage)
            self._active_stage = None
            self.failure = {
                "stage_number": stage["number"],
                "stage_name": stage["name"],
                "error": stage["error"],
                "exit_code": stage["exit_code"],
                "command_exit_code": stage["command_exit_code"],
            }
            finished_at = dt.datetime.now().astimezone()
            print(
                f"STAGE {stage['number']:02d} END name={stage['name']} started={stage['started_at'].isoformat()} "
                f"result=FAIL duration={stage['duration']:.1f}s finished={finished_at.isoformat()} "
                f"exit_code={stage['exit_code']} command_exit_code={stage['command_exit_code']} error={stage['error']}",
                flush=True,
            )
            print(
                f"INSTALL_FAILURE stage={stage['number']:02d}:{stage['name']} error={stage['error']} "
                f"exit_code={stage['exit_code']} command_exit_code={stage['command_exit_code']} log={self.log_path}",
                flush=True,
            )

    def record_failure(self, exc: BaseException) -> None:
        if self.failure is not None:
            return
        self.failure = {
            "stage_number": None,
            "stage_name": "installer",
            "error": self._redact(str(exc)),
            "exit_code": self._failure_codes(exc)[0],
            "command_exit_code": self._failure_codes(exc)[1],
        }
        print(
            f"INSTALL_FAILURE stage=installer error={self.failure['error']} "
            f"exit_code={self.failure['exit_code']} command_exit_code={self.failure['command_exit_code']} log={self.log_path}",
            flush=True,
        )

    def finish(self, result: str) -> None:
        self._stop_heartbeat()
        self.finish_stream("stdout")
        self.finish_stream("stderr")
        total = time.monotonic() - self._started
        print(f"INSTALL_STAGE_SUMMARY result={result}", flush=True)
        for stage in self._stages:
            detail = f"STAGE {stage['number']:02d} {stage['name']} result={stage['result']} duration={stage['duration']:.1f}s"
            if stage.get("exit_code") is not None:
                detail += f" exit_code={stage['exit_code']} command_exit_code={stage.get('command_exit_code')}"
            print(detail, flush=True)
        if self.failure:
            phase = (
                f"{self.failure['stage_number']:02d}:{self.failure['stage_name']}"
                if self.failure["stage_number"] is not None else self.failure["stage_name"]
            )
            print(
                f"INSTALL_FAILURE_SUMMARY stage={phase} error={self.failure['error']} "
                f"exit_code={self.failure['exit_code']} command_exit_code={self.failure['command_exit_code']} log={self.log_path}",
                flush=True,
            )
        print(f"INSTALL_TOTAL_DURATION={total:.1f}s log={self.log_path}", flush=True)
        self.finish_stream("stdout")
        self.finish_stream("stderr")
        if self._file is not None:
            self._file.close()
            self._file = None


class _TeeStream:
    def __init__(self, original, progress: InstallProgress, channel: str):
        self.original = original
        self.progress = progress
        self.channel = channel

    def write(self, text: str) -> int:
        self.original.write(text)
        self.original.flush()
        self.progress.write_stream(self.channel, text)
        return len(text)

    def flush(self) -> None:
        self.original.flush()

    def isatty(self) -> bool:
        return self.original.isatty()

    @property
    def encoding(self):
        return self.original.encoding


def _run_live(argv: list[str], *, check: bool, capture: bool, input_text: str | None,
              env: dict[str, str] | None, cwd: Path | None, timeout: int) -> subprocess.CompletedProcess[str]:
    """Run an installer child with immediate stdout/stderr forwarding and capture."""
    progress = _ACTIVE_INSTALL_PROGRESS
    assert progress is not None
    progress.register_child_environment(env)
    process = subprocess.Popen(
        argv,
        stdin=subprocess.PIPE if input_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd=str(cwd) if cwd else None,
        bufsize=0,
    )
    assert process.stdout is not None and process.stderr is not None
    selector = selectors.DefaultSelector()
    decoders = {
        "stdout": codecs.getincrementaldecoder("utf-8")("replace"),
        "stderr": codecs.getincrementaldecoder("utf-8")("replace"),
    }
    streams = {"stdout": process.stdout, "stderr": process.stderr}
    destinations = {"stdout": sys.stdout, "stderr": sys.stderr}
    collected: list[str] = []
    diagnostic_tail = ""
    for channel, stream in streams.items():
        selector.register(stream, selectors.EVENT_READ, channel)

    input_error: list[BaseException] = []
    input_thread = None
    if input_text is not None and process.stdin is not None:
        def feed_stdin() -> None:
            try:
                process.stdin.write(input_text.encode("utf-8"))
                process.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                input_error.append(exc)
            finally:
                try:
                    process.stdin.close()
                except OSError:
                    pass
        input_thread = threading.Thread(target=feed_stdin, daemon=True)
        input_thread.start()

    started = time.monotonic()
    timed_out = False
    try:
        while selector.get_map():
            if not timed_out and time.monotonic() - started >= timeout and process.poll() is None:
                timed_out = True
                process.kill()
            events = selector.select(timeout=0.25)
            for key, _ in events:
                channel = key.data
                chunk = os.read(key.fd, 8192)
                if not chunk:
                    selector.unregister(key.fileobj)
                    tail = decoders[channel].decode(b"", final=True)
                    if tail:
                        destinations[channel].write(tail)
                        destinations[channel].flush()
                        if capture:
                            collected.append(tail)
                    continue
                text = decoders[channel].decode(chunk)
                if not text:
                    continue
                destinations[channel].write(text)
                destinations[channel].flush()
                diagnostic_tail = (diagnostic_tail + text)[-8192:]
                if capture:
                    collected.append(text)
            if process.poll() is not None and not events and not selector.get_map():
                break
    finally:
        selector.close()
        process.stdout.close()
        process.stderr.close()
        if input_thread:
            input_thread.join(timeout=1)
    returncode = process.wait()
    output = "".join(collected) if capture else None
    if timed_out:
        raise subprocess.TimeoutExpired(argv, timeout, output=output or diagnostic_tail or None)
    result = subprocess.CompletedProcess(argv, returncode, stdout=output, stderr=None)
    if check and returncode:
        message = output.strip() if output else diagnostic_tail.strip()
        command = " ".join(str(arg) for arg in argv)
        message = progress._redact(message)
        command = progress._redact(command)
        raise DeploymentError(f"Command failed ({returncode}): {command}\n{message}")
    return result


def _run(argv: list[str], *, check: bool = True, capture: bool = True,
         input_text: str | None = None, env: dict[str, str] | None = None,
         cwd: Path | None = None, timeout: int = 1800) -> subprocess.CompletedProcess[str]:
    if _ACTIVE_INSTALL_PROGRESS is not None:
        return _run_live(argv, check=check, capture=capture, input_text=input_text,
                         env=env, cwd=cwd, timeout=timeout)
    result = subprocess.run(
        argv,
        input=input_text,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
        env=env,
        cwd=str(cwd) if cwd else None,
        timeout=timeout,
        check=False,
    )
    if check and result.returncode:
        message = result.stdout.strip() if capture and result.stdout else ""
        raise DeploymentError(f"Command failed ({result.returncode}): {argv[0]} {argv[1:]!r}\n{message}")
    return result


def _load_config(path: str | None = None) -> tuple[configparser.ConfigParser, Path]:
    selected = Path(path or os.environ.get("BSA_DEPLOYMENT_CONFIG", SCRIPT_DIR / "deployment.conf")).resolve()
    parser = configparser.ConfigParser(interpolation=None)
    if not parser.read(selected):
        raise DeploymentError(f"Configuration file is unreadable: {selected}")
    return parser, selected


def _value(cfg: configparser.ConfigParser, section: str, key: str,
           fallback: str | None = None) -> str:
    if section not in cfg:
        if fallback is not None:
            return fallback
        raise DeploymentError(f"Missing configuration section [{section}].")
    value = cfg[section].get(key, fallback)
    if value is None:
        raise DeploymentError(f"Missing configuration [{section}] {key}.")
    return value.strip()


def _path(cfg: configparser.ConfigParser, conf_path: Path,
          section: str, key: str) -> Path:
    value = Path(_value(cfg, section, key)).expanduser()
    return value if value.is_absolute() else (conf_path.parent / value).resolve()


def _test_mode(cfg: configparser.ConfigParser) -> bool:
    return cfg.getboolean("test", "enabled", fallback=False)


def _test_root(cfg: configparser.ConfigParser) -> Path:
    if not _test_mode(cfg):
        raise DeploymentError("Test sandbox is not enabled in this configuration.")
    root = Path(_value(cfg, "test", "sandbox_root")).absolute()
    if not (str(root).startswith("/tmp/") or str(root).startswith("/private/tmp/")):
        raise DeploymentError("Test mode is restricted to a dedicated /tmp sandbox.")
    return root


def _test_write_paths(paths: dict[str, Path]) -> list[Path]:
    return [paths[key] for key in ("odoo_conf", "data_dir", "isolated_addons", "backup_root", "nginx_conf")]


def _under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _require_admin(cfg: configparser.ConfigParser, *paths: Path) -> None:
    if _test_mode(cfg):
        root = _test_root(cfg)
        escaped = [str(path) for path in paths if not _under(path, root)]
        if escaped:
            raise DeploymentError("Test mode refused paths outside its sandbox: " + ", ".join(escaped))
        return
    if os.geteuid() != 0:
        raise DeploymentError("Run this operation as root. No sudo or privilege change is attempted automatically.")


def _machine() -> str:
    name = platform.machine().lower()
    return {"x86_64": "amd64", "aarch64": "arm64"}.get(name, name)


def _os_release() -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep:
                result[key] = value.strip().strip('"')
    except OSError:
        pass
    return result


def _python_version(executable: str) -> str:
    result = _run([executable, "-c", "import platform; print(platform.python_version())"], check=False)
    return result.stdout.strip() if result.returncode == 0 and result.stdout else "unavailable"


def _config(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        loaded = parser.read(path)
    except configparser.Error as exc:
        raise DeploymentError(f"Odoo configuration has an ambiguous or invalid option: {path}: {exc}") from exc
    if not loaded:
        raise DeploymentError(f"Odoo configuration is unreadable: {path}")
    if "options" not in parser:
        raise DeploymentError(f"Odoo configuration has no [options] section: {path}")
    return parser


def _odoo_option(path: Path, option: str, fallback: str = "") -> str:
    parser = _config(path)
    return parser["options"].get(option, fallback).strip()


def _addon_paths(config_path: Path) -> list[Path]:
    raw = _odoo_option(config_path, "addons_path")
    if not raw:
        raise DeploymentError(f"addons_path is absent in {config_path}")
    paths = []
    for item in raw.split(","):
        item = item.strip()
        if item:
            path = Path(item).expanduser()
            paths.append(path.resolve() if path.is_absolute() else (config_path.parent / path).resolve())
    return paths


def _overlap(left: Path, right: Path) -> bool:
    left, right = left.resolve(), right.resolve()
    return left == right or _under(left, right) or _under(right, left)


def _listening_ports() -> set[int]:
    if not shutil.which("ss"):
        return set()
    result = _run(["ss", "-ltnH"], check=False)
    ports = set()
    for line in (result.stdout or "").splitlines():
        local = line.split()[3] if len(line.split()) > 3 else ""
        match = re.search(r":(\d+)$", local)
        if match:
            ports.add(int(match.group(1)))
    return ports


def _is_odoo_config_argv(argv: list[str], expected: str) -> bool:
    # A privilege wrapper (for example, ``runuser ... python odoo-bin -c
    # ...``) also contains the config arguments. Only report the Python Odoo
    # process itself so environment checks and stop guards do not inspect the
    # root wrapper instead of the service process.
    executable = Path(argv[0]).name.lower() if argv else ""
    if not (executable.startswith("python") or executable == "odoo-bin"):
        return False
    for index, item in enumerate(argv):
        if item in ("-c", "--config") and index + 1 < len(argv) and argv[index + 1] == expected:
            return True
        if item.startswith("--config=") and item.split("=", 1)[1] == expected:
            return True
    return False


def _processes_for_config(config_path: Path) -> list[int]:
    proc = Path("/proc")
    if not proc.is_dir():
        return []
    expected = str(config_path.resolve())
    pids = []
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / "cmdline").read_bytes().decode(errors="replace").split("\0")
        except (OSError, PermissionError):
            continue
        argv = [item for item in argv if item]
        if _is_odoo_config_argv(argv, expected):
            pids.append(int(entry.name))
    return sorted(set(pids))


def _module_version(module_dir: Path) -> str:
    manifest = module_dir / "__manifest__.py"
    if not manifest.is_file():
        raise DeploymentError(f"Module manifest missing: {manifest}")
    text = manifest.read_text(encoding="utf-8")
    match = re.search(r"['\"]version['\"]\s*:\s*['\"]([^'\"]+)['\"]", text)
    if not match:
        raise DeploymentError("Cannot read module version from __manifest__.py")
    return match.group(1)


def _version_parts(version: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+(?:\.\d+)+", version):
        raise DeploymentError(f"Unsupported Odoo module version format: {version!r}.")
    return tuple(int(part) for part in version.split("."))


def _check_upgrade_version(current: str, target: str) -> None:
    current_parts, target_parts = _version_parts(current), _version_parts(target)
    if current_parts[:4] != target_parts[:4]:
        raise DeploymentError(
            f"Refusing incompatible module version line {current} -> {target}; "
            "the first four Odoo version components must match."
        )
    if current_parts > target_parts:
        raise DeploymentError(f"Refusing module downgrade {current} -> {target}.")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _package_root(cfg: configparser.ConfigParser, conf_path: Path) -> Path:
    return _path(cfg, conf_path, "package", "directory")


def _verify_checksums(package_root: Path) -> None:
    checksum_file = package_root / "SHA256SUMS.txt"
    if not checksum_file.is_file():
        raise DeploymentError(f"Package checksum file missing: {checksum_file}")
    checked = 0
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, sep, rel = line.partition("  ")
        if not sep or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise DeploymentError(f"Malformed checksum line: {line!r}")
        path = (package_root / rel).resolve()
        if not _under(path, package_root.resolve()) or not path.is_file():
            raise DeploymentError(f"Package file missing or outside package: {rel}")
        if _sha256(path) != digest:
            raise DeploymentError(f"Checksum mismatch: {rel}")
        checked += 1
    if not checked:
        raise DeploymentError("Package checksum list is empty.")


def _verify_checksum_coverage(package_root: Path) -> None:
    _verify_checksums(package_root)
    checksum_file = package_root / "SHA256SUMS.txt"
    listed: set[str] = set()
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        _, _, relative = line.partition("  ")
        if relative in listed:
            raise DeploymentError(f"Duplicate package checksum entry: {relative}")
        listed.add(relative)
    actual = {
        path.relative_to(package_root).as_posix()
        for path in package_root.rglob("*")
        if path.is_file() and path != checksum_file
    }
    if listed != actual:
        missing = sorted(actual - listed)
        stale = sorted(listed - actual)
        raise DeploymentError(
            f"Package checksum manifest does not cover the exact package contents; unlisted={missing}, missing_files={stale}"
        )


def _verify_package(cfg: configparser.ConfigParser, conf_path: Path) -> tuple[Path, Path]:
    root = _package_root(cfg, conf_path)
    source = _path(cfg, conf_path, "package", "source_directory")
    wheelhouse = _path(cfg, conf_path, "package", "wheel_directory")
    debs = _path(cfg, conf_path, "package", "system_deb_directory")
    image_tar = _path(cfg, conf_path, "package", "worker_image_archive")
    for path in (root, source, wheelhouse, debs, image_tar):
        if not path.exists():
            raise DeploymentError(f"Offline package component is missing: {path}")
    constraints = root / "requirements-python312-constraints.txt"
    if not constraints.is_file():
        raise DeploymentError(f"Offline Python dependency constraints are missing: {constraints}")
    version = _module_version(source)
    expected = _value(cfg, "release", "version")
    if version != expected:
        raise DeploymentError(f"Bundle module version {version} differs from configured {expected}.")
    if not any(wheelhouse.glob("*.whl")):
        raise DeploymentError("No Python wheels found in the offline wheelhouse.")
    if not any(debs.glob("*.deb")):
        raise DeploymentError("No Linux dependency packages found in the offline package.")
    _verify_checksums(root)
    return root, source


def _safe_copy_tree(source: Path, destination: Path) -> None:
    if not source.is_dir():
        raise DeploymentError(f"Source directory missing: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.parent / f".{destination.name}.staging-{uuid.uuid4().hex}"
    shutil.copytree(
        source,
        staging,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "._*"),
        symlinks=False,
    )
    if destination.exists():
        old = destination.parent / f".{destination.name}.old-{uuid.uuid4().hex}"
        os.replace(destination, old)
        try:
            os.replace(staging, destination)
        except Exception:
            os.replace(old, destination)
            raise
        shutil.rmtree(old)
    else:
        os.replace(staging, destination)


def _atomic_write(path: Path, content: str, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    old_stat = path.stat() if path.exists() else None
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if old_stat:
            os.chmod(temporary, old_stat.st_mode & 0o777)
            os.chown(temporary, old_stat.st_uid, old_stat.st_gid)
        elif mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _patch_odoo_conf(path: Path, isolated_addons: Path, desired_timeout: int) -> tuple[str, str]:
    original = path.read_text(encoding="utf-8")
    lines = original.splitlines(keepends=True)
    section_ranges = []
    current = None
    for index, line in enumerate(lines):
        match = re.match(r"\s*\[([^]]+)\]\s*(?:[#;].*)?$", line)
        if match:
            if current is not None:
                section_ranges.append((current[0], index, current[1]))
            current = (index, match.group(1).strip().lower())
    if current is not None:
        section_ranges.append((current[0], len(lines), current[1]))
    options = [item for item in section_ranges if item[2] == "options"]
    if len(options) != 1:
        raise DeploymentError(f"Expected one [options] section in {path}, found {len(options)}.")
    start, end, _ = options[0]
    body_start = start + 1
    assignments = {
        "limit_time_real": str(desired_timeout),
    }
    if _odoo_option(path, "proxy_mode", "False").lower() not in ("true", "1", "yes"):
        assignments["proxy_mode"] = "True"
    addons_raw = _odoo_option(path, "addons_path")
    if not addons_raw:
        raise DeploymentError("Odoo addons_path is empty; refusing to replace defaults.")
    old_paths = [part.strip() for part in addons_raw.split(",") if part.strip()]
    normalized = [str(Path(part).resolve()) for part in old_paths]
    isolated = str(isolated_addons.resolve())
    ordered_paths = [isolated, *[part for part, resolved in zip(old_paths, normalized) if resolved != isolated]]
    desired_addons = ",".join(ordered_paths)
    if desired_addons != addons_raw:
        assignments["addons_path"] = desired_addons
    for key, value in assignments.items():
        matches = [i for i in range(body_start, end)
                   if re.match(rf"\s*{re.escape(key)}\s*=", lines[i])]
        if len(matches) > 1:
            raise DeploymentError(f"Multiple active {key} entries in [options]; refusing ambiguous edit.")
        if matches:
            index = matches[0]
            current_value = lines[index].split("=", 1)[1].strip().split("#", 1)[0].split(";", 1)[0].strip()
            if current_value == value:
                continue
            indent = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
            lines[index] = f"{indent}{key} = {value}\n"
        else:
            lines.insert(end, f"{key} = {value}\n")
            end += 1
    updated = "".join(lines)
    return original, updated


def _user_environment(user: str, runtime_dir: str, dbus_address: str) -> dict[str, str]:
    try:
        account = pwd.getpwnam(user)
    except KeyError as exc:
        raise DeploymentError(f"Linux account does not exist: {user}") from exc
    return {
        "HOME": account.pw_dir,
        "USER": user,
        "LOGNAME": user,
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "XDG_RUNTIME_DIR": runtime_dir,
        "DBUS_SESSION_BUS_ADDRESS": dbus_address,
    }


def _run_as_user(user: str, env: dict[str, str], argv: list[str], *, check: bool = True,
                 capture: bool = True, input_text: str | None = None,
                 timeout: int = 1800, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    if os.geteuid() == pwd.getpwnam(user).pw_uid:
        wrapped = argv
    elif os.geteuid() == 0 and (runuser := shutil.which("runuser")):
        wrapped = [runuser, "-u", user, "--", "env"] + [f"{key}={value}" for key, value in env.items()] + argv
    else:
        raise DeploymentError("runuser is unavailable; refusing an implicit privilege switch.")
    safe_cwd = cwd or Path("/")
    return _run(wrapped, check=check, capture=capture, input_text=input_text,
                env=env, timeout=timeout, cwd=safe_cwd)


def _selected_process_environment(config_path: Path) -> dict[str, str] | None:
    for pid in _processes_for_config(config_path):
        try:
            items = (Path("/proc") / str(pid) / "environ").read_bytes().decode(errors="replace").split("\0")
        except OSError:
            continue
        values = {}
        for item in items:
            key, sep, value = item.partition("=")
            if sep and key in ("HOME", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "VIRTUAL_ENV"):
                values[key] = value
        return values
    return None


def _timestamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _confirm(expected: str) -> None:
    if not sys.stdin.isatty():
        raise DeploymentError("This operation requires a TTY for its typed confirmation.")
    print(f"Type exactly: {expected}")
    answer = input("> ").strip()
    if answer != expected:
        raise DeploymentError("Confirmation did not match; no action was applied.")


def _print_pairs(title: str, values: dict[str, Any]) -> None:
    print(title)
    for key, value in values.items():
        print(f"  {key}: {value}")


def _pg_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")


@contextlib.contextmanager
def _pg_environment(odoo_conf: Path):
    options = _config(odoo_conf)["options"]
    password = options.get("db_password", "").strip()
    if not password:
        yield os.environ.copy()
        return
    host = options.get("db_host", "localhost").strip() or "localhost"
    port = options.get("db_port", "5432").strip() or "5432"
    user = options.get("db_user", "").strip()
    if not user:
        raise DeploymentError("db_user is missing from Odoo configuration.")
    fd, passfile = tempfile.mkstemp(prefix=".bsa-pgpass-")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(":".join(map(_pg_escape, (host, port, "*", user, password))) + "\n")
        environment = os.environ.copy()
        environment["PGPASSFILE"] = passfile
        yield environment
    finally:
        try:
            os.unlink(passfile)
        except FileNotFoundError:
            pass


def _db_command(cfg: configparser.ConfigParser, odoo_conf: Path, database: str,
                binary: str, extra: list[str], *, check: bool = True,
                input_text: str | None = None, timeout: int = 1800) -> subprocess.CompletedProcess[str]:
    options = _config(odoo_conf)["options"]
    host = options.get("db_host", "localhost").strip() or "localhost"
    port = options.get("db_port", "5432").strip() or "5432"
    user = options.get("db_user", "").strip()
    if not user:
        raise DeploymentError("db_user is missing from Odoo configuration.")
    with _pg_environment(odoo_conf) as env:
        return _run(
            [binary, "-h", host, "-p", port, "-U", user, "-d", database, *extra],
            check=check, input_text=input_text, env=env, timeout=timeout,
        )


def _db_query(cfg: configparser.ConfigParser, odoo_conf: Path, database: str,
              sql: str, *, check: bool = True) -> str:
    result = _db_command(
        cfg, odoo_conf, database, shutil.which("psql") or "psql",
        ["-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-c", sql], check=check,
    )
    return (result.stdout or "").strip()


def _db_exists(cfg: configparser.ConfigParser, odoo_conf: Path, database: str) -> bool:
    query = f"SELECT 1 FROM pg_database WHERE datname = '{database.replace(chr(39), chr(39)*2)}'"
    control = _value(cfg, "production", "database", database)
    if control == database:
        control = _value(cfg, "protected_instance", "database", "postgres")
    try:
        return _db_query(cfg, odoo_conf, control, query, check=False) == "1"
    except Exception:
        try:
            return _db_query(cfg, odoo_conf, "postgres", query, check=False) == "1"
        except Exception:
            raise DeploymentError("Cannot query PostgreSQL catalog with the configured Odoo credentials.")


def _module_state(cfg: configparser.ConfigParser, odoo_conf: Path, database: str,
                  module: str) -> dict[str, str] | None:
    exists = _db_query(
        cfg, odoo_conf, database,
        "SELECT to_regclass('public.ir_module_module') IS NOT NULL",
        check=False,
    )
    if exists != "t":
        return None
    row = _db_query(
        cfg, odoo_conf, database,
        "SELECT state || E'\\t' || COALESCE(latest_version, '') "
        f"FROM ir_module_module WHERE name = '{module.replace(chr(39), chr(39)*2)}' LIMIT 1",
        check=False,
    )
    if not row:
        return None
    state, _, version = row.partition("\t")
    return {"state": state, "version": version}


def _protected_snapshot(cfg: configparser.ConfigParser) -> dict[str, Any]:
    if not cfg.has_section("protected_instance") or not cfg["protected_instance"].getboolean("enabled", fallback=True):
        return {"enabled": False}
    protected_conf = Path(_value(cfg, "protected_instance", "odoo_conf")).resolve()
    if not protected_conf.is_file():
        raise DeploymentError(f"Protected Odoo configuration is missing: {protected_conf}")
    expected_db = _value(cfg, "protected_instance", "database")
    expected_port = int(_value(cfg, "protected_instance", "http_port"))
    actual_config_db = _odoo_option(protected_conf, "db_name", "")
    actual_port = int(_odoo_option(protected_conf, "http_port", str(expected_port)))
    actual_addons = [str(path) for path in _addon_paths(protected_conf)]
    pids = _processes_for_config(protected_conf)
    listening = expected_port in _listening_ports()
    return {
        "enabled": True,
        "config": str(protected_conf),
        "database_config": actual_config_db or "set in process argv or dbfilter",
        "expected_database": expected_db,
        "expected_http_port": expected_port,
        "config_http_port": actual_port,
        "pids": pids,
        "port_listening": listening,
        "addons_paths": actual_addons,
    }


def _target_addon_source(cfg: configparser.ConfigParser, conf_path: Path) -> Path:
    configured = _path(cfg, conf_path, "production", "isolated_addons_directory")
    return configured / _value(cfg, "release", "module")


def _target_values(cfg: configparser.ConfigParser) -> dict[str, Any]:
    production = cfg["production"]
    return {
        "name": production.get("name", ""),
        "root": production.get("root", ""),
        "odoo_python": production.get("python", ""),
        "odoo_bin": production.get("odoo_bin", ""),
        "odoo_conf": production.get("odoo_conf", ""),
        "uid": production.get("uid", ""),
        "database": production.get("database", ""),
        "data_dir": production.get("data_dir", ""),
        "current_addons_directory": production.get("current_addons_directory", ""),
        "isolated_addons_directory": production.get("isolated_addons_directory", ""),
        "http_port": production.get("http_port", ""),
        "gevent_port": production.get("gevent_port", ""),
        "backup_root": production.get("backup_root", ""),
    }


def _query_system_package(name: str) -> dict[str, str] | None:
    result = _run(["dpkg-query", "-W", "-f=${Status}\t${Version}\t${Architecture}", name], check=False)
    if result.returncode:
        return None
    fields = (result.stdout or "").strip().split("\t")
    if len(fields) != 3:
        return {"status": "unknown", "version": "unknown", "architecture": "unknown"}
    return {"status": fields[0], "version": fields[1], "architecture": fields[2]}


def _remote_apt_uris(output: str) -> list[str]:
    return [line.strip() for line in output.splitlines()
            if re.match(r"^['\"]?(?:https?|ftp)://", line.strip(), re.IGNORECASE)]


def _system_package_preflight(package_root: Path) -> dict[str, Any]:
    inventory = _system_package_inventory(package_root)
    if not inventory:
        raise DeploymentError("Linux system package inventory is missing or empty.")
    platform_compatible = _machine() == "amd64" and _os_release().get("VERSION_ID", "") == "24.04"
    rows: list[dict[str, str]] = []
    install_files: list[str] = []
    for item in inventory:
        host = _query_system_package(item["name"])
        if not host or host["status"] != "install ok installed":
            status = "MISSING"
            artifact = package_root / "system-debs" / item["file"]
            if not artifact.is_file():
                status = "BLOCKED_DEB_MISSING"
            else:
                install_files.append(str(artifact))
            rows.append({**item, "host_version": "not installed", "host_architecture": "not installed", "result": status})
            continue
        exact = host["version"] == item["version"] and host["architecture"] == item["architecture"]
        rows.append({
            **item,
            "host_version": host["version"],
            "host_architecture": host["architecture"],
            "result": "MATCH" if exact else "INSTALLED_VERSION_RETAINED",
        })

    simulation_status = "NOT_REQUIRED"
    simulation_output = ""
    blocking_changes: list[str] = []
    remote_uris: list[str] = []
    if install_files:
        if not shutil.which("apt-get"):
            simulation_status = "BLOCKED_APT_MISSING"
        else:
            simulated = _run(
                ["apt-get", "--print-uris", "--no-install-recommends", "-s", "install", *install_files],
                check=False,
                timeout=900,
            )
            simulation_output = simulated.stdout or ""
            remote_uris = _remote_apt_uris(simulation_output)
            if simulated.returncode:
                simulation_status = "FAIL"
            elif remote_uris:
                simulation_status = "BLOCKED_EXTERNAL_PACKAGE_URI"
            else:
                simulation_status = "PASS"
                for line in simulation_output.splitlines():
                    if line.startswith(("Inst ", "Remv ")):
                        fields = line.split()
                        name = fields[1].split(":", 1)[0] if len(fields) > 1 else "unknown"
                        host = _query_system_package(name)
                        if host and host["status"] == "install ok installed":
                            blocking_changes.append(line)
                if blocking_changes:
                    simulation_status = "BLOCKED_SHARED_PACKAGE_CHANGE"

    return {
        "rows": rows,
        "inventory_count": len(rows),
        "matches": sum(row["result"] == "MATCH" for row in rows),
        "installed_version_differences": [row for row in rows if row["result"] == "INSTALLED_VERSION_RETAINED"],
        "missing": [row for row in rows if row["result"] == "MISSING"],
        "blocked_artifacts": [row for row in rows if row["result"] == "BLOCKED_DEB_MISSING"],
        "simulation_status": simulation_status,
        "simulation_output": simulation_output,
        "remote_uris": remote_uris,
        "blocking_changes": blocking_changes,
        "platform_compatible": platform_compatible,
        "ready": platform_compatible
                 and not any(row["result"] == "BLOCKED_DEB_MISSING" for row in rows)
                 and simulation_status in ("PASS", "NOT_REQUIRED"),
    }


def _subordinate_range_available(user: str, uid: int, file_name: str,
                                 expected_start: int, expected_count: int) -> bool:
    try:
        lines = Path(file_name).read_text().splitlines()
    except OSError:
        return False
    for line in lines:
        parts = line.split(":")
        if len(parts) != 3 or parts[0] not in (user, str(uid)):
            continue
        try:
            start, count = int(parts[1]), int(parts[2])
        except ValueError:
            continue
        if start <= expected_start and start + count >= expected_start + expected_count:
            return True
    return False


def _linger_marker_exists(user: str) -> bool:
    return (Path("/var/lib/systemd/linger") / user).is_file()


def _user_manager_state(user: str, uid: int) -> dict[str, Any]:
    loginctl = shutil.which("loginctl")
    systemctl = shutil.which("systemctl")
    properties: dict[str, str] = {}
    loginctl_ok = False
    loginctl_state_inferred = False
    if loginctl:
        result = _run([loginctl, "show-user", user, "-p", "Linger", "-p", "State", "-p", "RuntimePath", "-p", "Sessions"], check=False)
        loginctl_ok = result.returncode == 0
        if loginctl_ok:
            for line in (result.stdout or "").splitlines():
                key, sep, value = line.partition("=")
                if sep:
                    properties[key] = value
        elif systemctl and Path("/run/systemd/system").is_dir():
            logind = _run([systemctl, "is-active", "systemd-logind.service"], check=False)
            if logind.returncode == 0 and (logind.stdout or "").strip() == "active":
                # logind does not expose a user object until the user has a
                # session or linger is enabled. Its persistent marker is the
                # authoritative pre-session linger state.
                properties["Linger"] = "yes" if _linger_marker_exists(user) else "no"
                properties["State"] = "inactive"
                properties["RuntimePath"] = ""
                properties["Sessions"] = ""
                loginctl_ok = True
                loginctl_state_inferred = True
    unit_active: bool | None = None
    if systemctl:
        result = _run([systemctl, "is-active", f"user@{uid}.service"], check=False)
        unit_active = result.returncode == 0 and (result.stdout or "").strip() == "active"
    return {
        "loginctl_available": bool(loginctl),
        "loginctl_ok": loginctl_ok,
        "loginctl_state_inferred": loginctl_state_inferred,
        "systemctl_available": bool(systemctl),
        "linger": properties.get("Linger", "unknown").lower() in ("yes", "true"),
        "linger_known": properties.get("Linger", "unknown").lower() in ("yes", "no", "true", "false"),
        "state": properties.get("State", "unknown"),
        "runtime_path": properties.get("RuntimePath", ""),
        "sessions": properties.get("Sessions", ""),
        "user_service_active": unit_active,
    }


def _rootless_session_snapshot(cfg: configparser.ConfigParser, *, check_podman: bool = False) -> dict[str, Any]:
    user = _value(cfg, "production", "user")
    account = pwd.getpwnam(user)
    uid = account.pw_uid
    expected_uid = int(_value(cfg, "production", "uid", str(uid)))
    manager = _user_manager_state(user, uid)
    runtime_dir = Path(_value(cfg, "runtime", "runtime_directory"))
    try:
        runtime_stat = runtime_dir.stat()
        runtime_exists = True
        runtime_owner_ok = runtime_stat.st_uid == uid
        runtime_mode = stat.S_IMODE(runtime_stat.st_mode)
    except OSError:
        runtime_exists = False
        runtime_owner_ok = False
        runtime_mode = None
    dbus_address = _value(cfg, "runtime", "dbus_address", "")
    bus_path = ""
    if dbus_address.startswith("unix:path="):
        bus_path = dbus_address.partition("unix:path=")[2].split(",", 1)[0]
    bus_exists = bool(bus_path and Path(bus_path).is_socket())
    uid_start, uid_count = map(int, _value(cfg, "runtime", "subuid_range").split(":"))
    gid_start, gid_count = map(int, _value(cfg, "runtime", "subgid_range").split(":"))
    subuid_ok = _subordinate_range_available(user, uid, "/etc/subuid", uid_start, uid_count)
    subgid_ok = _subordinate_range_available(user, uid, "/etc/subgid", gid_start, gid_count)
    podman = _value(cfg, "runtime", "podman_binary")
    podman_available = Path(podman).is_file() or bool(shutil.which(podman))
    identity_ok = uid == expected_uid
    session_ready = (
        manager["linger"] and manager["user_service_active"] is True
        and runtime_exists and runtime_owner_ok and runtime_mode == 0o700
        and (not dbus_address or bus_exists)
    )
    can_configure = (
        identity_ok and subuid_ok and subgid_ok and manager["loginctl_available"]
        and manager["loginctl_ok"] and manager["systemctl_available"]
    )
    rootless_info: bool | None = None
    rootless_error = ""
    if check_podman and podman_available and session_ready and subuid_ok and subgid_ok:
        env = _user_environment(user, str(runtime_dir), dbus_address)
        result = _run_as_user(user, env, [podman, "info", "--format", "{{.Host.Security.Rootless}}"], check=False, timeout=60)
        rootless_info = result.returncode == 0 and (result.stdout or "").strip().lower() == "true"
        if not rootless_info:
            rootless_error = (result.stdout or "").strip()[-500:]
    return {
        "user": user,
        "uid": uid,
        "expected_uid": expected_uid,
        "identity_ok": identity_ok,
        "linger": manager["linger"],
        "linger_known": manager["linger_known"],
        "state": manager["state"],
        "runtime_path_reported": manager["runtime_path"],
        "user_service_active": manager["user_service_active"],
        "sessions": manager["sessions"],
        "runtime_directory": str(runtime_dir),
        "runtime_directory_exists": runtime_exists,
        "runtime_directory_owner_ok": runtime_owner_ok,
        "runtime_directory_mode": format(runtime_mode, "04o") if runtime_mode is not None else "missing",
        "bus_path": bus_path,
        "bus_socket_exists": bus_exists if dbus_address else None,
        "subuid_ok": subuid_ok,
        "subgid_ok": subgid_ok,
        "loginctl_available": manager["loginctl_available"],
        "systemctl_available": manager["systemctl_available"],
        "podman_available": podman_available,
        "rootless_info": rootless_info,
        "rootless_error": rootless_error,
        "session_ready": session_ready,
        "can_configure": can_configure,
    }


def _user_session_plan(snapshot: dict[str, Any]) -> str:
    actions = []
    if not snapshot["linger"]:
        actions.append("enable lingering for the configured Odoo user")
    if snapshot["user_service_active"] is not True:
        actions.append("start the existing systemd user@UID session only")
    if not snapshot["runtime_directory_exists"] or not snapshot["bus_socket_exists"]:
        actions.append("verify systemd-created runtime directory and user bus")
    if not actions:
        return "already ready; leave existing user session settings unchanged"
    return "; ".join(actions)


def detect(cfg: configparser.ConfigParser, conf_path: Path) -> int:
    target_conf = Path(_value(cfg, "production", "odoo_conf"))
    protected = _protected_snapshot(cfg)
    facts = _os_release()
    print("BEE SMART AGENT DEPLOYMENT PREFLIGHT (read-only; no package or session changes)")
    print(f"Host: {socket.gethostname()} / {_machine()} / {facts.get('PRETTY_NAME', 'unknown')}")
    print(f"Expected target: {_value(cfg, 'production', 'name')} / db={_value(cfg, 'production', 'database')} / ports={_value(cfg, 'production', 'http_port')},{_value(cfg, 'production', 'gevent_port')}")
    print(f"Target Odoo config readable: {target_conf.is_file()}")
    if target_conf.is_file():
        expected = _value(cfg, "production", "database")
        actual_db = _odoo_option(target_conf, "db_name", "")
        actual_http = _odoo_option(target_conf, "http_port", "8069")
        actual_gevent = _odoo_option(target_conf, "gevent_port", "")
        print(f"Config DB name: {actual_db or 'not set in file'} (deployment target {expected})")
        print(f"Config ports: HTTP={actual_http}, gevent={actual_gevent or 'not set'}")
        print(f"Config data_dir: {_odoo_option(target_conf, 'data_dir', '')}")
        target_paths = _addon_paths(target_conf)
        onlyoffice_paths = [path / "onlyoffice_odoo" / "__manifest__.py" for path in target_paths]
        if not any(path.is_file() for path in onlyoffice_paths):
            raise DeploymentError("The configured addons_path does not contain the existing onlyoffice_odoo dependency.")
        print("Target addons_path:")
        for item in target_paths:
            print(f"  {item}")
        module_paths = [p / _value(cfg, "release", "module") for p in target_paths if (p / _value(cfg, "release", "module") / "__manifest__.py").is_file()]
        print("Existing wd_agent source: " + (", ".join(map(str, module_paths)) if module_paths else "not found"))
        if protected.get("enabled"):
            protected_paths = [Path(p) for p in protected["addons_paths"]]
            shared = [str(left) for left in target_paths for right in protected_paths if left.resolve() == right.resolve()]
            print("Shared addons_path entries with protected instance: " + (", ".join(shared) if shared else "none by exact path"))
            isolated = _path(cfg, conf_path, "production", "isolated_addons_directory")
            conflict = [str(path) for path in protected_paths if _overlap(path, isolated)]
            print("Isolated addon path protected-instance overlap: " + (", ".join(conflict) if conflict else "none"))
        pids = _processes_for_config(target_conf)
        print(f"Target Odoo processes found: {len(pids)}")
    else:
        print("Target config check: NOT RUN; path is not present on this host.")
    python = _value(cfg, "production", "python")
    print(f"Configured Odoo Python: {python} ({_python_version(python)})")
    print(f"Podman available: {shutil.which(_value(cfg, 'runtime', 'podman_binary')) is not None}")
    print(f"Nginx binary: {shutil.which(_value(cfg, 'nginx', 'binary')) or 'not found'}")
    print(f"Nginx site file readable: {Path(_value(cfg, 'nginx', 'site_configuration')).is_file()}")
    print(f"Protected instance: {json.dumps(protected, sort_keys=True)}")
    package_root = _package_root(cfg, conf_path)
    _verify_package(cfg, conf_path)
    system = _system_package_preflight(package_root)
    print(f"SYSTEM_PACKAGE_COMPARISON={system['matches']}/{system['inventory_count']} exact matches; installed version differences retained={len(system['installed_version_differences'])}; missing={len(system['missing'])}")
    print(f"SYSTEM_PACKAGE_PLATFORM={'PASS' if system['platform_compatible'] else 'BLOCKED; requires Ubuntu 24.04 amd64'}")
    for row in system["rows"]:
        print(f"SYS_PKG {row['name']} expected={row['version']}/{row['architecture']} host={row['host_version']}/{row['host_architecture']} result={row['result']}")
    print(f"APT_OFFLINE_SIMULATION={system['simulation_status']}")
    for line in system["simulation_output"].splitlines():
        if line.startswith(("Inst ", "Remv ", "The following packages will be")):
            print(f"APT_PLAN {line}")
    if system["blocking_changes"]:
        for line in system["blocking_changes"]:
            print(f"APT_BLOCKED_SHARED_CHANGE {line}")
    if system["remote_uris"]:
        for line in system["remote_uris"]:
            print(f"APT_BLOCKED_EXTERNAL_URI {line}")
    try:
        session = _rootless_session_snapshot(cfg, check_podman=True)
        if session["session_ready"] and session["rootless_info"] is False:
            session_status = "BLOCKED_ROOTLESS_PODMAN"
        elif session["session_ready"] and session["rootless_info"] is True:
            session_status = "READY"
        elif session["session_ready"] and not session.get("podman_available") and any(
                row["name"] == Path(_value(cfg, "runtime", "podman_binary")).name for row in system["missing"]):
            session_status = "READY_AFTER_OFFLINE_PODMAN_INSTALL"
        elif session["can_configure"]:
            session_status = "CONFIGURABLE_AFTER_INSTALL_CONFIRMATION"
        else:
            session_status = "BLOCKED"
        print(f"ROOTLESS_USER_SESSION={session_status}")
        print("ROOTLESS_SESSION_DETAILS=" + json.dumps(session, sort_keys=True))
    except (KeyError, DeploymentError, OSError) as exc:
        session = {"can_configure": False, "session_ready": False}
        session_status = "BLOCKED"
        print(f"ROOTLESS_USER_SESSION=BLOCKED: {exc}")
    podman_package_name = Path(_value(cfg, "runtime", "podman_binary")).name
    podman_installable = any(row["name"] == podman_package_name for row in system["missing"])
    session_can_be_ready = (
        session["session_ready"] and session.get("rootless_info") is True
        or not session["session_ready"] and session["can_configure"]
        or session["session_ready"] and not session.get("podman_available") and podman_installable
    )
    if session["session_ready"] and session.get("rootless_info") is None and podman_installable:
        print("ROOTLESS_USER_SESSION=READY_AFTER_OFFLINE_PODMAN_INSTALL")
    ready = system["ready"] and session_can_be_ready
    print(f"DEPLOYMENT_PREFLIGHT={'READY' if ready else 'BLOCKED'}")
    return 0 if ready else 2


def _copy_release_source(source: Path, package_root: Path, version: str) -> Path:
    destination = package_root / "source" / "wd_agent"
    if _module_version(source) != version:
        raise DeploymentError(f"Source version {_module_version(source)} does not match release {version}.")
    _safe_copy_tree(source, destination)
    return destination


def _download_wheels(pip_python: str, requirements: Path, wheel_dir: Path) -> None:
    wheel_dir.mkdir(parents=True, exist_ok=True)
    for stale in wheel_dir.glob("*.whl"):
        stale.unlink()
    env = os.environ.copy()
    env["PIP_CACHE_DIR"] = str(wheel_dir.parent.parent / ".pip-cache")
    command = [
        pip_python, "-m", "pip", "download", "--disable-pip-version-check",
        "--only-binary=:all:", "--dest", str(wheel_dir),
        "--platform", "manylinux_2_28_x86_64",
        "--platform", "manylinux2014_x86_64",
        "--implementation", "cp", "--python-version", "3.12",
        "--abi", "cp312", "--abi", "abi3", "--abi", "none",
        "-r", str(requirements),
    ]
    _run(command, env=env, timeout=3600)
    if not any(wheel_dir.glob("*.whl")):
        raise DeploymentError("pip returned success but no compatible wheel files were created.")
    lock = []
    packages = []
    for wheel in sorted(wheel_dir.glob("*.whl")):
        lock.append(f"{_sha256(wheel)}  {wheel.name}")
        with zipfile.ZipFile(wheel) as archive:
            metadata_names = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
            if len(metadata_names) != 1:
                raise DeploymentError(f"Cannot identify wheel metadata: {wheel.name}")
            metadata = email.message_from_bytes(archive.read(metadata_names[0]))
            packages.append((metadata.get("Name", ""), metadata.get("Version", "")))
    _atomic_write(wheel_dir.parent / "WHEELHOUSE-SHA256SUMS.txt", "\n".join(lock) + "\n", 0o644)
    requirements_lock = "\n".join(
        f"{name}=={version}" for name, version in sorted(packages, key=lambda row: row[0].lower())
    ) + "\n"
    _atomic_write(wheel_dir.parent / "requirements-lock.txt", requirements_lock, 0o644)


def _download_system_debs(deb_dir: Path, packages_file: Path) -> None:
    if not shutil.which("apt-get"):
        raise DeploymentError("apt-get is not available on the Linux/amd64 builder.")
    packages = [line.strip() for line in packages_file.read_text().splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    if not packages:
        raise DeploymentError("system-packages.txt contains no package names.")
    deb_dir.mkdir(parents=True, exist_ok=True)
    for old in deb_dir.glob("*.deb"):
        old.unlink()
    temp_status = deb_dir.parent / ".apt-empty-status"
    temp_status.write_text("")
    cache = deb_dir.parent / ".apt-cache"
    cache.mkdir(parents=True, exist_ok=True)
    for stale in cache.glob("*.deb"):
        stale.unlink()
    (cache / "partial").mkdir(exist_ok=True)
    command = [
        "apt-get", "-y", "--download-only", "--no-install-recommends",
        "-o", "Debug::NoLocking=1",
        "-o", f"Dir::State::status={temp_status}",
        "-o", f"Dir::Cache::archives={cache}/",
        "install", *packages,
    ]
    _run(command, timeout=3600)
    downloaded = list(cache.glob("*.deb"))
    if not downloaded:
        raise DeploymentError("apt-get produced no .deb files for the offline dependency bundle.")
    for package in downloaded:
        shutil.move(str(package), deb_dir / package.name)
    package_lines = []
    for package in sorted(deb_dir.glob("*.deb")):
        name = _run(["dpkg-deb", "-f", str(package), "Package"], check=True).stdout.strip()
        version = _run(["dpkg-deb", "-f", str(package), "Version"], check=True).stdout.strip()
        arch = _run(["dpkg-deb", "-f", str(package), "Architecture"], check=True).stdout.strip()
        package_lines.append(f"{name}\t{version}\t{arch}\t{package.name}")
    _atomic_write(deb_dir.parent / "SYSTEM-PACKAGES.tsv", "\n".join(package_lines) + "\n", 0o644)
    shutil.rmtree(cache, ignore_errors=True)
    temp_status.unlink(missing_ok=True)


def _worker_image_inspect(podman: str, image: str, user: str, env: dict[str, str]) -> dict[str, Any]:
    result = _run_as_user(user, env, [podman, "image", "inspect", image], timeout=60)
    try:
        data = json.loads(result.stdout)[0]
    except (ValueError, IndexError, TypeError) as exc:
        raise DeploymentError("Podman image inspect did not return JSON metadata.") from exc
    architecture = data.get("Architecture") or data.get("OsArch") or "unknown"
    os_name = data.get("Os") or data.get("OS") or "unknown"
    config = data.get("Config") or {}
    return {
        "id": data.get("Id") or data.get("ID"),
        "digest": data.get("Digest") or data.get("Digest"),
        "os": os_name,
        "architecture": architecture,
        "user": config.get("User", ""),
    }


def _worker_image_update_required(cfg: configparser.ConfigParser, package_root: Path) -> bool:
    image = _value(cfg, "release", "worker_image")
    user, env = _service_user_environment(cfg)
    podman = _value(cfg, "runtime", "podman_binary")
    exists = _run_as_user(user, env, [podman, "image", "exists", image], check=False, timeout=60)
    if exists.returncode == 1:
        return True
    if exists.returncode != 0:
        raise DeploymentError("Could not safely inspect the configured Rootless Worker image.")
    actual = _worker_image_inspect(podman, image, user, env)
    try:
        manifest = json.loads((package_root / "version.json").read_text(encoding="utf-8"))
        expected = manifest["worker_image_details"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise DeploymentError(f"Offline package Worker image provenance is invalid: {exc}") from exc
    return any(actual.get(key) != expected.get(key) for key in ("id", "os", "architecture", "user"))


def _module_component_plan(cfg: configparser.ConfigParser, conf_path: Path,
                           source: Path, state: dict[str, str] | None) -> dict[str, Any]:
    target_version = _value(cfg, "release", "version")
    current_source = _target_addon_source(cfg, conf_path)
    target_hash = _tree_sha256(source)
    current_hash = _tree_sha256(current_source) if current_source.is_dir() else None
    source_update = current_hash != target_hash
    installed = bool(state and state.get("state") == "installed")
    current_version = state.get("version", "") if installed else ""
    if installed and current_version != target_version:
        _check_upgrade_version(current_version, target_version)
    if not installed:
        module_action = "install"
    elif source_update or current_version != target_version:
        module_action = "upgrade"
    else:
        module_action = "skip"
    return {
        "module_action": module_action,
        "module_current_version": current_version or "not installed",
        "module_target_version": target_version,
        "module_source_current_sha256": current_hash or "absent",
        "module_source_target_sha256": target_hash,
        "module_source_action": "update" if source_update else "skip",
        "module_source_update_required": source_update,
        "module_update_required": module_action != "skip",
    }


def _odoo_config_update_required(cfg: configparser.ConfigParser,
                                 paths: dict[str, Path]) -> bool:
    original, updated = _patch_odoo_conf(
        paths["odoo_conf"], paths["isolated_addons"],
        int(_value(cfg, "production", "limit_time_real", "1800")),
    )
    return original != updated


def _nginx_update_required(cfg: configparser.ConfigParser) -> bool:
    if cfg.getboolean("nginx", "skip_configuration_edit", fallback=False):
        return False
    site = Path(_value(cfg, "nginx", "site_configuration")).resolve()
    if not site.is_file():
        raise DeploymentError(f"Configured BaoTa Nginx site is missing: {site}")
    result = _run([
        sys.executable, str(SCRIPT_DIR / "nginx_site.py"), "check", str(site),
        _value(cfg, "nginx", "server_name"), _value(cfg, "nginx", "agent_sse_path"),
        "--application-port", _value(cfg, "nginx", "application_port"),
    ], check=False, timeout=60)
    if result.returncode == 0:
        return False
    if result.returncode == 1:
        return True
    raise DeploymentError("Could not safely determine whether the target Nginx site needs an update: " + (result.stdout or ""))


def _build_worker(podman: str, image: str, base_image: str, source: Path,
                  archive: Path, user: str, env: dict[str, str]) -> dict[str, Any]:
    if _machine() != "amd64":
        raise DeploymentError("Worker image must be built on the authorized Linux amd64 builder; refusing cross-arch build.")
    rootless = _run_as_user(user, env, [podman, "info", "--format", "{{.Host.Security.Rootless}}"], timeout=60)
    if rootless.stdout.strip() != "true":
        raise DeploymentError("Podman is not running rootless under the configured service user.")
    base = _run_as_user(user, env, [podman, "image", "exists", base_image], check=False, timeout=60)
    if base.returncode:
        raise DeploymentError(f"Worker base image is not preloaded: {base_image}; no online pull is attempted.")
    tools_dir = source / "tools"
    containerfile = tools_dir / "linux-worker" / "Containerfile"
    if not containerfile.is_file():
        raise DeploymentError(f"Worker Containerfile missing: {containerfile}")
    _run_as_user(
        user, env,
        [podman, "build", "--pull=never", "--platform", "linux/amd64",
         "--build-arg", f"PYTHON_BASE_IMAGE={base_image}",
         "-f", str(containerfile), "-t", image, str(tools_dir)],
        timeout=3600,
    )
    details = _worker_image_inspect(podman, image, user, env)
    if details["architecture"] not in ("amd64", "x86_64") or details["os"] != "linux" or details["user"] != "65532:65532":
        raise DeploymentError(f"Worker image metadata failed: {details}")
    archive.parent.mkdir(parents=True, exist_ok=True)
    _run_as_user(user, env, [podman, "save", "--format", "oci-archive", "--output", str(archive), image], timeout=3600)
    return details


def _generate_package_checksums(package_root: Path) -> None:
    rows = []
    for path in sorted(package_root.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS.txt":
            rows.append(f"{_sha256(path)}  {path.relative_to(package_root).as_posix()}")
    _atomic_write(package_root / "SHA256SUMS.txt", "\n".join(rows) + "\n", 0o644)


def _package_runtime_files(package_root: Path, conf_path: Path) -> None:
    package_root.mkdir(parents=True, exist_ok=True)
    for name in ("deployment_tool.py", "nginx_site.py", "requirements-python312.txt",
                 "requirements-python312-constraints.txt"):
        source = SCRIPT_DIR / name
        if source.is_file():
            shutil.copy2(source, package_root / name)
    # The package's own paths are relative to the extracted package directory.
    cfg, _ = _load_config(str(conf_path))
    cfg["package"]["directory"] = "."
    cfg["package"]["source_directory"] = "source/wd_agent"
    cfg["package"]["wheel_directory"] = "wheelhouse"
    cfg["package"]["system_deb_directory"] = "system-debs"
    cfg["package"]["worker_image_archive"] = "wd-agent-worker-linux-amd64.tar"
    cfg["package"]["manifest"] = "version.json"
    cfg["package"]["checksums"] = "SHA256SUMS.txt"
    with (package_root / "deployment.conf").open("w", encoding="utf-8") as handle:
        cfg.write(handle)
    wrappers = {
        "detect.sh": "detect",
        "install.sh": "install",
        "verify.sh": "verify",
        "rollback.sh": "rollback",
        "prepare.sh": "prepare",
    }
    for filename, action in wrappers.items():
        content = (
            "#!/bin/sh\nset -eu\n"
            'HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\n'
            f'exec python3 "$HERE/deployment_tool.py" {action} --config "$HERE/deployment.conf" "$@"\n'
        )
        _atomic_write(package_root / filename, content, 0o755)
    if (SCRIPT_DIR / "system-packages.txt").is_file():
        shutil.copy2(SCRIPT_DIR / "system-packages.txt", package_root / "system-packages.txt")
    _atomic_write(package_root / "README.md", _package_readme(_value(cfg, "release", "version")), 0o644)


def _package_readme(version: str) -> str:
    return f"""# BeeSmart Agent {version} — Linux amd64 离线安装包

本安装包面向 Ubuntu 24.04 amd64。安装过程中不联网、不从软件源下载依赖。Odoo 继续由宝塔管理；脚本不会创建 `odoo.service`，不会启动或停止 Odoo，也不会修改防火墙或其他 Odoo 实例。

## 文件说明

- `detect.sh`：比较系统包版本，以 URI-only 模式模拟缺少的 `.deb`；不下载，发现外部归档 URI 时阻止安装，并检查配置指定的 Rootless Podman 用户会话。
- `install.sh`：首次安装先显示计划，确认后完整部署；更新已安装模块时先执行 `./install.sh --upgrade` 审阅差异，再执行 `./install.sh --upgrade --apply`。升级默认自动备份；只有显式指定 `--upgrade --skip-backup --apply` 才跳过备份。版本相同且组件哈希未变时报告 `UPGRADE_RESULT=NO_CHANGES`，不备份、不重启。
- `verify.sh`：核验模块、依赖、宝塔启动的 Odoo 进程环境，并通过现有 Local Script Executor 调用 Worker。
- `rollback.sh`：按备份恢复源码、配置、Worker 和本次新增的用户会话状态；数据库恢复另行确认。
- `source/wd_agent`、`wheelhouse/`、`system-debs/`：模块源码和离线依赖。
- `wd-agent-worker-linux-amd64.tar`：预构建 Linux amd64 OCI 镜像。
- `requirements-python312-constraints.txt`：保留现有 Odoo Python 依赖约束，避免离线安装替换共享包。
- `version.json`、`SYSTEM-PACKAGES.tsv`、依赖锁和 SHA256 清单：版本来源、依赖和完整性记录。

## 安装前

1. 上传并解压安装包，先校验 `SHA256SUMS.txt`。部署目标参数按经批准的环境基线预置。
2. 以 root 执行 `./detect.sh`，检查目标、受保护实例、离线依赖和 Rootless 用户会话预检结果。
3. 首次安装：通过宝塔停止目标 Odoo 实例，执行 `./install.sh` 审阅计划，再执行 `./install.sh --apply` 并输入确认文本。
4. 升级：执行 `./install.sh --upgrade` 审阅版本和组件差异。仅在计划正确时，通过宝塔停止目标 Odoo 实例并执行 `./install.sh --upgrade --apply`。同版本重复执行会跳过全部组件。

安装时会实时显示编号阶段、开始时间、执行结果和耗时；子进程的 stdout/stderr 实时转发。无输出阶段每 30 秒显示运行状态和已耗时。日志写入 `/var/log/beesmart-agent/install-YYYYMMDD-HHMMSS.log`，仅 root 可读写；日志输出会遮蔽密码、API Key、Bearer Token 等敏感值。失败时显示阶段、错误、退出码和日志路径；结束时列出阶段耗时及总耗时。

默认变更操作会备份数据库、Filestore、配置及回滚所需文件。首次安装可以显式使用 `./install.sh --apply --skip-backup`；已有系统升级可以显式使用 `./install.sh --upgrade --skip-backup --apply`。两种模式分别要求输入 `INSTALL <数据库名> WITHOUT BACKUP` 或 `UPGRADE <数据库名> WITHOUT BACKUP`。跳过备份时不创建完整应用备份，计划和日志会标明脚本回滚不适用；失败或需回退时，管理员须从外部实例镜像及其数据卷恢复。默认升级仍会备份；相同版本且没有组件变化时无需备份或重启。

## Odoo 和 Worker 配置

确认后，安装器保留现有 Python 和 Odoo 配置，仅添加独立 Agent addon 路径及 Worker 所需配置。系统依赖只使用包内 `.deb`；APT 以 URI-only 模式模拟离线计划，出现外部归档 URI 时阻止安装，实际配置阶段禁用下载。已安装共享系统包版本不匹配时保留原版本，不自动升级或降级。Python 依赖只从包内 Wheelhouse 安装。安装器按原状态为配置指定的 Odoo 用户启用 linger 并启动现有 `user@UID` 会话，检查系统创建的 runtime directory、user bus 和 Rootless Podman；操作前状态及本次改动写入备份清单。用户身份、subuid/subgid、systemd 或 Podman 条件不满足时会停止，不要求管理员手工补配。

随后安装器以配置指定的 Rootless Odoo 用户导入 Worker Image、执行协议及资源限制探针，安装或升级 `wd_agent`，并只调整目标网站 SSE/超时配置后执行 `nginx -t`。不 reload Nginx。

## 验证和回滚

安装完成后，通过宝塔启动目标 Odoo，再执行 `./verify.sh`。验证读取宝塔启动的目标 Odoo 进程环境，并在该用户环境下通过现有 Odoo Local Script Executor 执行一次不读写业务数据的 Worker 通信探针。API Key、Base URL 和 Model ID 由管理员在 BeeSmart Agent 设置中配置。

回滚前执行 `./rollback.sh` 查看计划，再执行 `./rollback.sh --apply`。回滚只撤销本次新增的用户会话设置并恢复原状态；共享系统和 Python 依赖保留。数据库恢复或删除首次安装新建的数据库仍需额外确认。

`SHA256SUMS.txt` 覆盖安装包中的其他所有文件。使用前执行 `./verify.sh --checksums-only` 校验完整性。
"""

def _tree_sha256(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        if ("__pycache__" in path.parts or path.suffix == ".pyc"
                or path.name == ".DS_Store" or path.name.startswith("._")):
            continue
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(bytes.fromhex(_sha256(path)))
    return digest.hexdigest()


def _generate_version_manifest(package_root: Path, cfg: configparser.ConfigParser,
                               source_tree: Path, worker: dict[str, Any],
                               source_commit_override: str | None = None,
                               source_dirty_override: str | None = None) -> None:
    source_commit = source_commit_override or "unknown"
    source_dirty: bool | str = source_dirty_override if source_dirty_override is not None else "unknown"
    if source_commit_override is None or source_dirty_override is None:
        try:
            discovered_commit = _run(["git", "-C", str(source_tree), "rev-parse", "HEAD"], check=True).stdout.strip()
            discovered_dirty = bool(_run(["git", "-C", str(source_tree), "status", "--porcelain"], check=True).stdout.strip())
            if source_commit_override is None:
                source_commit = discovered_commit
            if source_dirty_override is None:
                source_dirty = discovered_dirty
        except Exception:
            pass
    deb_rows = []
    tsv = package_root / "SYSTEM-PACKAGES.tsv"
    if tsv.is_file():
        for row in tsv.read_text().splitlines():
            fields = row.split("\t")
            if len(fields) >= 3:
                deb_rows.append({"package": fields[0], "version": fields[1], "architecture": fields[2]})
    data = {
        "product": "BeeSmart Agent",
        "module": _value(cfg, "release", "module"),
        "module_version": _value(cfg, "release", "version"),
        "source_commit": source_commit,
        "source_tree_was_modified": source_dirty,
        "source_tree_sha256": _tree_sha256(package_root / "source" / _value(cfg, "release", "module")),
        "platform": {"os": "Ubuntu 24.04", "architecture": "amd64", "python": "3.12.3"},
        "python_requirements": _value(cfg, "release", "openai_requirement"),
        "python_constraints": [
            line.strip() for line in (package_root / "requirements-python312-constraints.txt").read_text().splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ] if (package_root / "requirements-python312-constraints.txt").is_file() else [],
        "system_packages": deb_rows,
        "worker_image": _value(cfg, "release", "worker_image"),
        "worker_base_image": _value(cfg, "release", "worker_base_image"),
        "worker_image_details": worker,
        "built_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    _atomic_write(package_root / "version.json", json.dumps(data, indent=2, sort_keys=True) + "\n", 0o644)


_REPACK_BUILD_ONLY_FUNCTIONS = {
    "_copy_release_source", "_download_wheels", "_download_system_debs", "_build_worker",
    "_generate_package_checksums", "_package_runtime_files", "_package_readme", "_tree_sha256",
    "_generate_version_manifest", "_verify_checksum_coverage", "_extract_base_package", "_normalized_package_readme",
    "_runtime_tool_fingerprint", "_package_artifact_hashes", "_repack_config_signature",
    "_check_repack_compatibility", "_write_archive_without_overwrite", "_repack_package", "prepare",
}


def _runtime_tool_fingerprint(path: Path) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    normalized: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if (isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "_REPACK_BUILD_ONLY_FUNCTIONS"
                        for target in node.targets)):
            continue
        name = getattr(node, "name", "")
        if name in _REPACK_BUILD_ONLY_FUNCTIONS or name.startswith("_repack_"):
            continue
        if name == "_build_parser" and isinstance(node, ast.FunctionDef):
            body = []
            for statement in node.body:
                if any(isinstance(item, ast.Name) and item.id == "prepare_parser" for item in ast.walk(statement)):
                    continue
                body.append(statement)
            normalized.append(ast.dump(ast.Module(body=body, type_ignores=[]), include_attributes=False))
            continue
        normalized.append(ast.dump(node, include_attributes=False))
    return hashlib.sha256("\n".join(normalized).encode("utf-8")).hexdigest()


def _extract_base_package(archive_path: Path, destination: Path) -> Path:
    if not archive_path.is_file():
        raise DeploymentError(f"Base offline package does not exist: {archive_path}")
    try:
        destination.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive_path, "r:gz") as archive:
            members = archive.getmembers()
            if not members:
                raise DeploymentError("Base offline package archive is empty.")
            roots: set[str] = set()
            for member in members:
                name = member.name
                path = PurePosixPath(name)
                if name.startswith("/") or "\\" in name or ".." in path.parts or not path.parts:
                    raise DeploymentError(f"Unsafe path in base package archive: {name!r}")
                roots.add(path.parts[0])
                if not (member.isdir() or member.isfile()):
                    raise DeploymentError(f"Unsupported non-file entry in base package archive: {name!r}")
            if len(roots) != 1 or next(iter(roots)) not in {"package", "package-final"}:
                raise DeploymentError(f"Base archive must contain only a top-level package or package-final directory; found {sorted(roots)}")
            archive_root = next(iter(roots))
            archive.extractall(destination, members=members)
    except (OSError, tarfile.TarError) as exc:
        raise DeploymentError(f"Could not safely read base offline package: {exc}") from exc
    package_root = destination / archive_root
    if not package_root.is_dir():
        raise DeploymentError("Base archive does not contain its package directory.")
    return package_root


def _package_artifact_hashes(package_root: Path, cfg: configparser.ConfigParser,
                             conf_path: Path) -> dict[str, str]:
    package_root = package_root.resolve()
    result: dict[str, str] = {}
    for section, key, suffix in (
        ("package", "wheel_directory", ".whl"),
        ("package", "system_deb_directory", ".deb"),
    ):
        directory = _path(cfg, conf_path, section, key)
        files = sorted(path for path in directory.glob(f"*{suffix}") if path.is_file())
        if not files:
            raise DeploymentError(f"Base package is missing its {suffix} artifacts in {directory}.")
        for path in files:
            result[path.resolve().relative_to(package_root).as_posix()] = _sha256(path)
    worker_archive = _path(cfg, conf_path, "package", "worker_image_archive")
    if not worker_archive.is_file():
        raise DeploymentError(f"Base package is missing its Worker image archive: {worker_archive}")
    result[worker_archive.resolve().relative_to(package_root).as_posix()] = _sha256(worker_archive)
    return result


def _repack_config_signature(cfg: configparser.ConfigParser) -> dict[str, dict[str, str]]:
    signature: dict[str, dict[str, str]] = {}
    for section in cfg.sections():
        if section == "package":
            continue
        values = dict(cfg.items(section))
        if section == "release":
            values.pop("version", None)
        signature[section] = values
    return signature


def _normalized_package_readme(content: str) -> str:
    return re.sub(
        r"^# BeeSmart Agent [^\n]+ — Linux amd64 Offline Package$",
        "# BeeSmart Agent <VERSION> — Linux amd64 Offline Package",
        content,
        count=1,
        flags=re.MULTILINE,
    )


def _check_repack_compatibility(package_root: Path, base_cfg: configparser.ConfigParser,
                               base_conf: Path, current_cfg: configparser.ConfigParser,
                               current_conf: Path, source: Path, base_manifest: dict[str, Any],
                               new_version: str, *, include_deployment_tools: bool = False) -> None:
    differences: list[str] = []
    for filename, current_file in (
        ("system-packages.txt", SCRIPT_DIR / "system-packages.txt"),
        ("requirements-python312.txt", SCRIPT_DIR / "requirements-python312.txt"),
        ("requirements-python312-constraints.txt", SCRIPT_DIR / "requirements-python312-constraints.txt"),
    ):
        packaged = package_root / filename
        if not packaged.is_file() or not current_file.is_file() or _sha256(packaged) != _sha256(current_file):
            differences.append(filename)

    base_source = _path(base_cfg, base_conf, "package", "source_directory")
    current_tools = source / "tools"
    base_tools = base_source / "tools"
    if not current_tools.is_dir() or not base_tools.is_dir() or _tree_sha256(current_tools) != _tree_sha256(base_tools):
        differences.append("wd_agent/tools Worker build context")

    if not include_deployment_tools:
        for name in ("detect.sh", "install.sh", "verify.sh", "rollback.sh", "prepare.sh", "nginx_site.py"):
            current_file = SCRIPT_DIR / name
            packaged = package_root / name
            if not current_file.is_file() or not packaged.is_file() or _sha256(current_file) != _sha256(packaged):
                differences.append(name)

        base_tool = package_root / "deployment_tool.py"
        if (not base_tool.is_file()
                or _runtime_tool_fingerprint(SCRIPT_DIR / "deployment_tool.py") != _runtime_tool_fingerprint(base_tool)):
            differences.append("deployment_tool.py runtime behavior")

    if _repack_config_signature(base_cfg) != _repack_config_signature(current_cfg):
        differences.append("deployment.conf runtime settings")

    worker_image = _value(current_cfg, "release", "worker_image")
    worker_base = _value(current_cfg, "release", "worker_base_image")
    if (worker_image != base_manifest.get("worker_image")
            or worker_base != base_manifest.get("worker_base_image")):
        differences.append("Worker image/base image configuration")

    if not include_deployment_tools:
        base_readme = package_root / "README.md"
        desired_readme = _package_readme(new_version)
        if not base_readme.is_file() or _normalized_package_readme(base_readme.read_text(encoding="utf-8")) != _normalized_package_readme(desired_readme):
            differences.append("package README installation instructions")

    if differences:
        unique = ", ".join(sorted(set(differences)))
        raise DeploymentError(
            f"Quick repack refused because dependency or Worker build inputs changed: {unique}. Use the full build mode (prepare.sh --build)."
        )


def _write_archive_without_overwrite(package_root: Path, output: Path) -> None:
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with tarfile.open(temporary, "w:gz") as archive:
            archive.add(package_root, arcname="package")
        try:
            os.link(temporary, output)
        except FileExistsError as exc:
            raise DeploymentError(f"Refusing to overwrite existing offline package: {output}") from exc
        os.chmod(output, 0o644)
    finally:
        temporary.unlink(missing_ok=True)


def _repack_package(cfg: configparser.ConfigParser, conf_path: Path,
                    args: argparse.Namespace) -> int:
    started = time.perf_counter()
    if not args.base_package:
        raise DeploymentError("--repack requires --base-package pointing to a previously verified offline archive.")
    if args.skip_system_debs:
        raise DeploymentError("--skip-system-debs cannot be combined with --repack; the base package supplies all artifacts.")

    base_archive = Path(args.base_package).expanduser().resolve()
    source = Path(args.source_dir).resolve() if args.source_dir else (SCRIPT_DIR.parent / "wd_agent").resolve()
    module = _value(cfg, "release", "module")
    new_version = _module_version(source)
    output = Path(args.output).expanduser().resolve() if args.output else (
        base_archive.parent / f"BeeSmart-Agent-{new_version}-linux-amd64-offline.tar.gz"
    )
    if output == base_archive:
        raise DeploymentError("The repack output path must differ from the base package.")
    if output.exists():
        raise DeploymentError(f"Refusing to overwrite existing offline package: {output}")
    if not output.parent.is_dir():
        raise DeploymentError(f"Output directory does not exist: {output.parent}")

    with tempfile.TemporaryDirectory(prefix="bsa-repack-") as temporary_dir:
        workspace = Path(temporary_dir)
        package_root = _extract_base_package(base_archive, workspace / "base")
        _verify_checksum_coverage(package_root)
        base_cfg, base_conf = _load_config(str(package_root / "deployment.conf"))
        _verify_package(base_cfg, base_conf)
        if _value(base_cfg, "release", "module") != module:
            raise DeploymentError("Base package module does not match the current deployment configuration.")
        base_manifest_path = package_root / "version.json"
        try:
            base_manifest = json.loads(base_manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DeploymentError(f"Base package version manifest is invalid: {exc}") from exc
        base_version = _value(base_cfg, "release", "version")
        same_source_version = new_version == base_version
        base_source_dir = _path(base_cfg, base_conf, "package", "source_directory")
        source_changed = not base_source_dir.is_dir() or _tree_sha256(base_source_dir) != _tree_sha256(source)
        if same_source_version and (not args.include_deployment_tools or source_changed):
            raise DeploymentError(f"New source version {new_version} matches the base package version; increment wd_agent version first.")

        _check_repack_compatibility(
            package_root, base_cfg, base_conf, cfg, conf_path, source, base_manifest, new_version,
            include_deployment_tools=bool(args.include_deployment_tools),
        )
        original_artifacts = _package_artifact_hashes(package_root, base_cfg, base_conf)
        destination = package_root / "source" / module
        shutil.rmtree(destination)
        _safe_copy_tree(source, destination)

        if args.include_deployment_tools:
            for name in ("detect.sh", "install.sh", "verify.sh", "rollback.sh", "prepare.sh", "deployment_tool.py", "nginx_site.py", "requirements-python312-constraints.txt"):
                source_file = SCRIPT_DIR / name
                if not source_file.is_file():
                    raise DeploymentError(f"Deployment tool file is missing: {source_file}")
                shutil.copy2(source_file, package_root / name)

        base_cfg["release"]["version"] = new_version
        with base_conf.open("w", encoding="utf-8") as handle:
            base_cfg.write(handle)
        _atomic_write(package_root / "README.md", _package_readme(new_version), 0o644)
        worker_details = base_manifest.get("worker_image_details")
        if not isinstance(worker_details, dict):
            raise DeploymentError("Base package does not contain Worker image provenance.")
        _generate_version_manifest(
            package_root, base_cfg, source, worker_details,
            args.source_commit, args.source_dirty_state,
        )
        _generate_package_checksums(package_root)
        _verify_checksum_coverage(package_root)
        _verify_package(base_cfg, base_conf)
        if _package_artifact_hashes(package_root, base_cfg, base_conf) != original_artifacts:
            raise DeploymentError("Quick repack changed a Deb, Wheel, or Worker Image artifact; refusing to publish.")

        _write_archive_without_overwrite(package_root, output)
        try:
            extracted_check = workspace / "repacked"
            repacked_root = _extract_base_package(output, extracted_check)
            _verify_checksum_coverage(repacked_root)
            verify_cfg, verify_conf = _load_config(str(repacked_root / "deployment.conf"))
            _verify_package(verify_cfg, verify_conf)
            if _package_artifact_hashes(repacked_root, verify_cfg, verify_conf) != original_artifacts:
                raise DeploymentError("Repacked archive artifact hashes differ from the verified base package.")
        except Exception:
            output.unlink(missing_ok=True)
            raise

    print(f"REPACK_RESULT=PASS; output={output}")
    print(f"ARCHIVE_SHA256={_sha256(output)}")
    print(f"REPACK_ELAPSED_SECONDS={time.perf_counter() - started:.3f}")
    return 0


def prepare(cfg: configparser.ConfigParser, conf_path: Path, args: argparse.Namespace) -> int:
    if args.repack:
        return _repack_package(cfg, conf_path, args)
    if args.base_package or args.output:
        raise DeploymentError("--base-package and --output are only valid with --repack.")
    package_root = _path(cfg, conf_path, "package", "directory")
    source = Path(args.source_dir).resolve() if args.source_dir else (SCRIPT_DIR.parent / "wd_agent").resolve()
    version = _value(cfg, "release", "version")
    print(f"Package output: {package_root}")
    print(f"Source: {source} (version {_module_version(source)})")
    print(f"Builder: {_os_release().get('PRETTY_NAME', 'unknown')} / {_machine()}")
    print("Wheel target: manylinux x86_64 / CPython 3.12 ABI")
    print("System package set: Ubuntu 24.04 amd64 dependency closure for Podman + uidmap + slirp4netns + fuse-overlayfs")
    print(f"Worker image: {_value(cfg, 'release', 'worker_image')} from {_value(cfg, 'release', 'worker_base_image')}")
    if not args.build:
        print("PLAN ONLY: no downloads, image builds, package installs, or server changes.")
        return 0
    if _machine() != "amd64":
        raise DeploymentError("The official bundle must be assembled on Linux amd64; no cross-architecture artifacts are produced.")
    _copy_release_source(source, package_root, version)
    requirements = Path(args.requirements).resolve() if args.requirements else SCRIPT_DIR / "requirements-python312.txt"
    if not args.pip_python:
        raise DeploymentError("Pass --pip-python with an existing pip interpreter; preparation never installs into it.")
    _download_wheels(args.pip_python, requirements, _path(cfg, conf_path, "package", "wheel_directory"))
    if not args.skip_system_debs:
        _download_system_debs(_path(cfg, conf_path, "package", "system_deb_directory"), SCRIPT_DIR / "system-packages.txt")
    podman = args.podman or _value(cfg, "runtime", "podman_binary")
    default_account = pwd.getpwuid(os.geteuid())
    user = args.worker_user or default_account.pw_name
    account = pwd.getpwnam(user)
    runtime_dir = args.runtime_dir or os.environ.get("XDG_RUNTIME_DIR", "")
    dbus = args.dbus_address or os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
    if not runtime_dir or not dbus:
        raise DeploymentError("Build the Worker as a logged-in rootless user with valid XDG_RUNTIME_DIR and DBUS_SESSION_BUS_ADDRESS.")
    env = {
        "HOME": account.pw_dir,
        "USER": user,
        "LOGNAME": user,
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "XDG_RUNTIME_DIR": runtime_dir,
        "DBUS_SESSION_BUS_ADDRESS": dbus,
    }
    worker = _build_worker(
        podman, _value(cfg, "release", "worker_image"),
        args.base_image or _value(cfg, "release", "worker_base_image"),
        package_root / "source" / "wd_agent",
        _path(cfg, conf_path, "package", "worker_image_archive"), user, env,
    )
    _package_runtime_files(package_root, conf_path)
    _generate_version_manifest(package_root, cfg, source, worker,
                               args.source_commit, args.source_dirty_state)
    _generate_package_checksums(package_root)
    archive = package_root.parent / f"BeeSmart-Agent-{version}-linux-amd64-offline.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(package_root, arcname=package_root.name)
    print("PACKAGE_BUILD=PASS")
    print(f"Package SHA256 manifest: {package_root / 'SHA256SUMS.txt'}")
    print(f"Upload archive: {archive}")
    return 0


def _target_paths(cfg: configparser.ConfigParser, conf_path: Path) -> dict[str, Path]:
    section = "production"
    return {
        # Keep a venv's bin/python symlink intact: resolving it bypasses the
        # venv and silently invokes the host interpreter without its packages.
        "odoo_python": Path(_value(cfg, section, "python")).expanduser().absolute(),
        "odoo_bin": Path(_value(cfg, section, "odoo_bin")).resolve(),
        "odoo_conf": Path(_value(cfg, section, "odoo_conf")).resolve(),
        "data_dir": Path(_value(cfg, section, "data_dir")).resolve(),
        "old_addons": Path(_value(cfg, section, "current_addons_directory")).resolve(),
        "isolated_addons": Path(_value(cfg, section, "isolated_addons_directory")).resolve(),
        "backup_root": Path(_value(cfg, section, "backup_root")).resolve(),
        "nginx_conf": Path(_value(cfg, "nginx", "site_configuration")).resolve(),
    }


def _validate_configuration(cfg: configparser.ConfigParser, conf_path: Path,
                            *, applying: bool = False) -> dict[str, Any]:
    test_mode = _test_mode(cfg)
    if test_mode:
        root = _test_root(cfg)
        prefix = _value(cfg, "test", "database_prefix")
        dbname = _value(cfg, "production", "database")
        if not dbname.startswith(prefix):
            raise DeploymentError(f"Test database must start with the approved sandbox prefix {prefix!r}.")
        paths = _target_paths(cfg, conf_path)
        _require_admin(cfg, conf_path.resolve(), *_test_write_paths(paths))
        if int(_value(cfg, "production", "http_port")) in (8069, 8089, 8091):
            raise DeploymentError("Test mode refuses ports used by existing Odoo instances.")
        if int(_value(cfg, "production", "gevent_port")) in (8072, 8089, 8091):
            raise DeploymentError("Test mode refuses ports used by existing Odoo instances.")
        if paths["odoo_conf"] == Path(_value(cfg, "protected_instance", "odoo_conf", "")).resolve():
            raise DeploymentError("Target and protected Odoo configuration paths must differ.")
    else:
        paths = _target_paths(cfg, conf_path)
        _require_admin(cfg, paths["backup_root"])
        if not str(paths["isolated_addons"]).startswith("/opt/beesmart-agent/"):
            raise DeploymentError("Production addon path is outside the fixed BeeSmart Agent deployment root.")
        expected = _value(cfg, "production", "database")
        actual_db = _odoo_option(paths["odoo_conf"], "db_name", "")
        if actual_db and actual_db != expected:
            raise DeploymentError(f"Odoo config db_name {actual_db!r} differs from target {expected!r}.")
        configured_data = Path(_odoo_option(paths["odoo_conf"], "data_dir", "")).resolve()
        if configured_data != paths["data_dir"]:
            raise DeploymentError("Configured data_dir differs from the protected deployment profile.")
        if paths["isolated_addons"].exists() and paths["isolated_addons"].is_symlink():
            raise DeploymentError("Isolated addon root may not be a symlink.")
        protected = _protected_snapshot(cfg)
        conflicts = [Path(item) for item in protected.get("addons_paths", [])
                     if _overlap(Path(item), paths["isolated_addons"])]
        if conflicts:
            raise DeploymentError("Isolated addon path overlaps protected Odoo 18e addons_path: " + ", ".join(map(str, conflicts)))
    if not paths["odoo_conf"].is_file():
        raise DeploymentError(f"Target Odoo configuration is missing: {paths['odoo_conf']}")
    current_addons = _addon_paths(paths["odoo_conf"])
    if not any((directory / "onlyoffice_odoo" / "__manifest__.py").is_file() for directory in current_addons):
        raise DeploymentError("The configured addons_path does not contain the pre-existing onlyoffice_odoo dependency.")
    if not paths["odoo_bin"].is_file() or not os.access(paths["odoo_bin"], os.R_OK):
        raise DeploymentError(f"Odoo executable is missing or unreadable: {paths['odoo_bin']}")
    if not paths["odoo_python"].is_file():
        raise DeploymentError(f"Odoo Python executable is missing: {paths['odoo_python']}")
    expected_python = _value(cfg, "production", "expected_python_version",
                             _value(cfg, "runtime", "python_version", ""))
    actual_python = _python_version(str(paths["odoo_python"]))
    if expected_python and actual_python != expected_python:
        raise DeploymentError(f"Target Python is {actual_python}; configured baseline requires {expected_python}.")
    if applying:
        pids = _processes_for_config(paths["odoo_conf"])
        if pids:
            raise DeploymentError(f"Target Odoo process is still running (PIDs {pids}); stop only this target through BaoTa first.")
        ports = {int(_value(cfg, "production", "http_port")), int(_value(cfg, "production", "gevent_port"))}
        occupied = ports.intersection(_listening_ports())
        if occupied:
            raise DeploymentError(f"Target ports remain occupied: {sorted(occupied)}. No process will be stopped automatically.")
    return {"paths": paths, "python_version": actual_python, "test_mode": test_mode}


def _database_exists(cfg: configparser.ConfigParser, odoo_conf: Path, database: str) -> bool:
    sql = "SELECT 1 FROM pg_database WHERE datname = " + "'" + database.replace("'", "''") + "'"
    result = _db_query(cfg, odoo_conf, "postgres", sql, check=False)
    if result == "1":
        return True
    if result in ("", "0"):
        return False
    raise DeploymentError("Could not safely determine whether the target database exists.")


def _database_metadata(cfg: configparser.ConfigParser, odoo_conf: Path,
                       database: str) -> dict[str, str]:
    escaped = database.replace("'", "''")
    sql = (
        "SELECT pg_encoding_to_char(encoding)||'|'||datcollate||'|'||datctype||'|'||"
        "pg_get_userbyid(datdba)||'|'||datlocprovider::text||'|'||COALESCE(daticulocale,'') "
        f"FROM pg_database WHERE datname = '{escaped}'"
    )
    row = _db_query(cfg, odoo_conf, "postgres", sql, check=False)
    fields = row.split("|", 5)
    if len(fields) != 6:
        raise DeploymentError(f"Could not read encoding/locale/owner metadata for database {database}.")
    encoding, collate, ctype, owner, provider, icu_locale = fields
    return {
        "encoding": encoding,
        "lc_collate": collate,
        "lc_ctype": ctype,
        "owner": owner,
        "locale_provider": provider,
        "icu_locale": icu_locale,
    }


def _create_database(cfg: configparser.ConfigParser, odoo_conf: Path, database: str,
                     metadata: dict[str, str]) -> None:
    options = _config(odoo_conf)["options"]
    host = options.get("db_host", "localhost").strip() or "localhost"
    port = options.get("db_port", "5432").strip() or "5432"
    user = options.get("db_user", "").strip()
    command = [shutil.which("createdb") or "createdb", "-h", host, "-p", port,
               "-U", user, "--maintenance-db", "postgres", "--template", "template0",
               "--owner", metadata.get("owner") or user,
               "--encoding", metadata.get("encoding") or "UTF8"]
    provider = metadata.get("locale_provider", "c")
    if provider == "i":
        locale = metadata.get("icu_locale", "")
        if not locale:
            raise DeploymentError("Database backup metadata lacks its ICU locale; refusing an inexact restore.")
        command.extend(["--locale-provider", "icu", "--icu-locale", locale])
    elif provider in ("c", ""):
        command.extend(["--locale-provider", "libc",
                        "--lc-collate", metadata.get("lc_collate", "C.UTF-8"),
                        "--lc-ctype", metadata.get("lc_ctype", "C.UTF-8")])
    else:
        raise DeploymentError(f"Unsupported PostgreSQL locale provider in backup metadata: {provider!r}")
    with _pg_environment(odoo_conf) as env:
        _run([*command, database], env=env, timeout=900)


def _drop_database(cfg: configparser.ConfigParser, odoo_conf: Path, database: str) -> None:
    options = _config(odoo_conf)["options"]
    host = options.get("db_host", "localhost").strip() or "localhost"
    port = options.get("db_port", "5432").strip() or "5432"
    user = options.get("db_user", "").strip()
    sql_identifier = '"' + database.replace('"', '""') + '"'
    sql = (
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = "
        + "'" + database.replace("'", "''") + "' AND pid <> pg_backend_pid()"
    )
    _db_query(cfg, odoo_conf, "postgres", sql, check=True)
    with _pg_environment(odoo_conf) as env:
        _run([shutil.which("dropdb") or "dropdb", "-h", host, "-p", port, "-U", user,
              "--maintenance-db", "postgres", "--if-exists", database], env=env, timeout=900)


def _restore_database_snapshot(cfg: configparser.ConfigParser, odoo_conf: Path,
                               database: str, dump: Path,
                               metadata: dict[str, str]) -> None:
    restore_db = "bsa_restore_" + uuid.uuid4().hex[:12]
    _create_database(cfg, odoo_conf, restore_db, metadata)
    try:
        _db_command(cfg, odoo_conf, restore_db,
                    shutil.which("pg_restore") or "pg_restore",
                    ["--exit-on-error", "--no-owner", "--no-privileges", str(dump)], timeout=7200)
        _drop_database(cfg, odoo_conf, database)
        try:
            options = _config(odoo_conf)["options"]
            host = options.get("db_host", "localhost").strip() or "localhost"
            port = options.get("db_port", "5432").strip() or "5432"
            user = options.get("db_user", "").strip()
            sql = "ALTER DATABASE \"" + restore_db + "\" RENAME TO \"" + database.replace('"', '""') + "\""
            with _pg_environment(odoo_conf) as env:
                _run([shutil.which("psql") or "psql", "-h", host, "-p", port, "-U", user,
                      "-d", "postgres", "-X", "-v", "ON_ERROR_STOP=1", "-c", sql], env=env, timeout=900)
        except Exception:
            if not _database_exists(cfg, odoo_conf, database) and _database_exists(cfg, odoo_conf, restore_db):
                options = _config(odoo_conf)["options"]
                with _pg_environment(odoo_conf) as env:
                    _run([shutil.which("psql") or "psql", "-h", options.get("db_host", "localhost"),
                          "-p", options.get("db_port", "5432"), "-U", options.get("db_user", ""),
                          "-d", "postgres", "-X", "-v", "ON_ERROR_STOP=1", "-c",
                          "ALTER DATABASE \"" + restore_db + "\" RENAME TO \"" + database.replace('"', '""') + "\""], env=env, timeout=900)
            raise
    except Exception:
        if _database_exists(cfg, odoo_conf, restore_db):
            if _database_exists(cfg, odoo_conf, database):
                _drop_database(cfg, odoo_conf, restore_db)
            else:
                raise DeploymentError(
                    f"Database target {database} is absent; staged restored database {restore_db} was retained for recovery."
                )
        raise


def _extract_filestore_archive(archive: Path, staging_parent: Path,
                               database: str) -> Path:
    staging_parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        members = tar.getmembers()
        for member in members:
            path = Path(member.name)
            if path.is_absolute() or ".." in path.parts or (path.parts and path.parts[0] != database):
                raise DeploymentError("Unsafe or unexpected path in Filestore backup archive.")
            if not (member.isdir() or member.isfile()):
                raise DeploymentError("Filestore archive contains a symlink or special file; refusing extraction.")
        required = sum(member.size for member in members if member.isfile())
    if _free_bytes(staging_parent) < required + 64 * 1024 * 1024:
        raise DeploymentError(f"Insufficient Filestore space for staged restore: need {required} bytes plus reserve.")
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(staging_parent)
    restored = staging_parent / database
    if not restored.is_dir():
        raise DeploymentError("Filestore archive did not contain the expected database directory.")
    return restored


def _database_size(cfg: configparser.ConfigParser, odoo_conf: Path, database: str) -> int:
    value = _db_query(cfg, odoo_conf, database,
                      f"SELECT pg_database_size('{database.replace(chr(39), chr(39)*2)}')", check=False)
    try:
        return int(value)
    except ValueError as exc:
        raise DeploymentError("Could not obtain target database size for backup space check.") from exc


def _filestore_size(data_dir: Path, database: str) -> int:
    root = data_dir / "filestore" / database
    if not root.exists():
        return 0
    total = 0
    for path in root.rglob("*"):
        if path.is_file():
            total += path.stat().st_size
    return total


def _free_bytes(path: Path) -> int:
    probe = path if path.exists() else path.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def _service_user_environment(cfg: configparser.ConfigParser) -> tuple[str, dict[str, str]]:
    user = _value(cfg, "production", "user")
    runtime = _value(cfg, "runtime", "runtime_directory")
    dbus = _value(cfg, "runtime", "dbus_address", "")
    account = pwd.getpwnam(user)
    env = {
        "HOME": account.pw_dir,
        "USER": user,
        "LOGNAME": user,
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "XDG_RUNTIME_DIR": runtime,
    }
    if dbus:
        env["DBUS_SESSION_BUS_ADDRESS"] = dbus
    extra_python_path = cfg.get("runtime", "extra_python_path", fallback="").strip()
    if extra_python_path:
        if not _test_mode(cfg):
            raise DeploymentError("extra_python_path is permitted only in the isolated test profile.")
        env["PYTHONPATH"] = extra_python_path
    return user, env


def _check_rootless_podman(cfg: configparser.ConfigParser, *, require_image: str | None = None) -> dict[str, Any]:
    podman = _value(cfg, "runtime", "podman_binary")
    if not Path(podman).is_file() and not shutil.which(podman):
        raise DeploymentError("Podman binary is unavailable; offline OS dependencies have not been installed or are incomplete.")
    user, env = _service_user_environment(cfg)
    runtime_dir = Path(env["XDG_RUNTIME_DIR"])
    if not runtime_dir.is_dir():
        raise DeploymentError(f"Configured user runtime directory is missing: {runtime_dir}. Configure the existing BaoTa launch environment; do not fabricate a session directory.")
    runtime_stat = runtime_dir.stat()
    if runtime_stat.st_uid != pwd.getpwnam(user).pw_uid or stat.S_IMODE(runtime_stat.st_mode) != 0o700:
        raise DeploymentError("Configured XDG_RUNTIME_DIR owner or mode is invalid for the Odoo service user.")
    expected_uid_start, expected_uid_count = map(int, _value(cfg, "runtime", "subuid_range").split(":"))
    expected_gid_start, expected_gid_count = map(int, _value(cfg, "runtime", "subgid_range").split(":"))
    for file_name, expected_start, expected_count in (
        ("/etc/subuid", expected_uid_start, expected_uid_count),
        ("/etc/subgid", expected_gid_start, expected_gid_count),
    ):
        found = False
        try:
            lines = Path(file_name).read_text().splitlines()
        except OSError as exc:
            raise DeploymentError(f"Cannot inspect existing subordinate ID ranges in {file_name}.") from exc
        for line in lines:
            parts = line.split(":")
            if len(parts) != 3 or parts[0] not in (user, str(pwd.getpwnam(user).pw_uid)):
                continue
            start, count = int(parts[1]), int(parts[2])
            if start <= expected_start and start + count >= expected_start + expected_count:
                found = True
                break
        if not found:
            raise DeploymentError(f"Existing {file_name} mapping for {user} does not cover {expected_start}:{expected_count}; no subuid/subgid entries will be changed.")
    rootless = _run_as_user(user, env, [podman, "info", "--format", "{{.Host.Security.Rootless}}"], check=False, timeout=60)
    if rootless.returncode or rootless.stdout.strip().lower() != "true":
        raise DeploymentError("Rootless Podman did not report true under the target Odoo Linux user and configured runtime environment.")
    result = {"rootless": True, "user": user}
    if require_image:
        inspect = _worker_image_inspect(podman, require_image, user, env)
        if inspect["architecture"] not in ("amd64", "x86_64") or inspect["os"] != "linux":
            raise DeploymentError(f"Loaded Worker image has incompatible platform metadata: {inspect}")
        result["image"] = inspect
    return result


def _system_package_inventory(package_root: Path) -> list[dict[str, str]]:
    result = []
    tsv = package_root / "SYSTEM-PACKAGES.tsv"
    if not tsv.is_file():
        return result
    for line in tsv.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        if len(fields) >= 4:
            result.append({"name": fields[0], "version": fields[1], "architecture": fields[2], "file": fields[3]})
    return result


def _write_backup_manifest(backup: Path, manifest: dict[str, Any]) -> None:
    _atomic_write(backup / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n", 0o600)


def _configure_rootless_user_session(cfg: configparser.ConfigParser,
                                     backup: Path | None) -> dict[str, Any]:
    manifest = json.loads((backup / "manifest.json").read_text()) if backup else {}
    session = manifest.get("user_session") or _rootless_session_snapshot(cfg)

    def persist_session() -> None:
        if backup is not None:
            manifest["user_session"] = session
            _write_backup_manifest(backup, manifest)
    user = _value(cfg, "production", "user")
    account = pwd.getpwnam(user)
    uid = account.pw_uid
    if uid != int(_value(cfg, "production", "uid", str(uid))):
        raise DeploymentError(f"Configured service UID does not match {user} (actual UID {uid}).")
    if not session.get("subuid_ok") or not session.get("subgid_ok"):
        raise DeploymentError(f"Existing subordinate UID/GID ranges for {user} do not cover the Worker configuration.")
    if not shutil.which("loginctl") or not shutil.which("systemctl"):
        raise DeploymentError("The existing systemd login manager is unavailable; Rootless Podman user session was not changed.")

    manager = _user_manager_state(user, uid)
    if not manager["loginctl_ok"] or not manager["linger_known"]:
        raise DeploymentError(f"Could not read the existing {user} login-manager state; refusing to change it.")
    if not manager["linger"]:
        session["linger_enable_attempted"] = True
        persist_session()
        _run([shutil.which("loginctl") or "loginctl", "enable-linger", user], timeout=60)
        session["linger_enabled_by_installer"] = True
        session["linger_changed_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        persist_session()
        after_linger = _user_manager_state(user, uid)
        if session.get("user_service_active_before", session.get("user_service_active")) is False and after_linger.get("user_service_active") is True:
            session["user_service_activation_observed_by_installer"] = True
            persist_session()

    manager = _user_manager_state(user, uid)
    if manager["user_service_active"] is not True:
        session["user_service_start_attempted"] = True
        persist_session()
        _run([shutil.which("systemctl") or "systemctl", "start", f"user@{uid}.service"], timeout=120)
        session["user_service_started_by_installer"] = True
        session["user_service_started_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        persist_session()

    deadline = time.monotonic() + 20
    current: dict[str, Any] = {}
    while time.monotonic() < deadline:
        current = _rootless_session_snapshot(cfg)
        if (current["session_ready"] and current["subuid_ok"] and current["subgid_ok"]):
            break
        time.sleep(0.5)
    if not current.get("session_ready"):
        raise DeploymentError(
            f"Systemd did not provide a valid Rootless Podman session for {user}: "
            f"runtime_dir={current.get('runtime_directory_exists')}, "
            f"owner_ok={current.get('runtime_directory_owner_ok')}, "
            f"mode={current.get('runtime_directory_mode')}, bus={current.get('bus_socket_exists')}."
        )
    env = _user_environment(user, current["runtime_directory"], _value(cfg, "runtime", "dbus_address", ""))
    podman = _value(cfg, "runtime", "podman_binary")
    rootless = _run_as_user(user, env, [podman, "info", "--format", "{{.Host.Security.Rootless}}"], check=False, timeout=60)
    if rootless.returncode or (rootless.stdout or "").strip().lower() != "true":
        raise DeploymentError("Rootless Podman is not ready in the configured Odoo user's session: " + (rootless.stdout or "").strip()[-500:])
    session["post_install_session_ready"] = True
    session["post_install_rootless_podman"] = True
    persist_session()
    return current


def _restore_rootless_user_session(cfg: configparser.ConfigParser, manifest: dict[str, Any]) -> str:
    session = manifest.get("user_session")
    if not isinstance(session, dict):
        return "USER_SESSION_ROLLBACK=NOT_RECORDED_ON_THIS_BACKUP"
    user = _value(cfg, "production", "user")
    uid = pwd.getpwnam(user).pw_uid
    linger_was_enabled_by_installer = bool(
        session.get("linger_enabled_by_installer")
        or session.get("linger_enable_attempted") and not session.get("linger_before", session.get("linger", False))
    )
    service_was_started_by_installer = bool(
        session.get("user_service_started_by_installer")
        or session.get("user_service_activation_observed_by_installer")
        or session.get("user_service_start_attempted")
        and session.get("user_service_active_before", session.get("user_service_active")) is False
    )
    if linger_was_enabled_by_installer:
        manager = _user_manager_state(user, uid)
        active_sessions = bool(manager.get("sessions", "").strip())
        originally_active = session.get("user_service_active_before", session.get("user_service_active")) is True
        if service_was_started_by_installer and not originally_active and not active_sessions and manager.get("user_service_active") is True:
            result = _run([shutil.which("systemctl") or "systemctl", "stop", f"user@{uid}.service"], check=False, timeout=120)
            if result.returncode:
                raise DeploymentError(f"Could not stop only the user session started by this deployment for {user}.")
        result = _run([shutil.which("loginctl") or "loginctl", "disable-linger", user], check=False, timeout=60)
        if result.returncode:
            raise DeploymentError(f"Could not restore {user} lingering to its pre-install state.")
    elif service_was_started_by_installer and session.get("user_service_active_before", session.get("user_service_active")) is False:
        manager = _user_manager_state(user, uid)
        if not manager.get("sessions", "").strip() and manager.get("user_service_active") is True:
            result = _run([shutil.which("systemctl") or "systemctl", "stop", f"user@{uid}.service"], check=False, timeout=120)
            if result.returncode:
                raise DeploymentError(f"Could not stop the user session started by this deployment for {user}.")

    expected_linger = bool(session.get("linger_before", session.get("linger", False)))
    manager = _user_manager_state(user, uid)
    if manager["linger_known"] and manager["linger"] != expected_linger:
        raise DeploymentError(f"{user} lingering state was not restored to its pre-install value ({expected_linger}).")
    if service_was_started_by_installer and session.get("user_service_active_before", session.get("user_service_active")) is False and manager.get("sessions", "").strip():
        return "USER_SESSION_ROLLBACK=LINGER_RESTORED; active user login preserved"
    return "USER_SESSION_ROLLBACK=PASS; pre-existing linger/session state preserved"


def _backup_target(cfg: configparser.ConfigParser, conf_path: Path, package_root: Path,
                   facts: dict[str, Any]) -> Path:
    paths = facts["paths"]
    database = _value(cfg, "production", "database")
    exists = _database_exists(cfg, paths["odoo_conf"], database)
    filestore = paths["data_dir"] / "filestore" / database
    required = 100 * 1024 * 1024
    if exists:
        required += _database_size(cfg, paths["odoo_conf"], database) + _filestore_size(paths["data_dir"], database)
    free = _free_bytes(paths["backup_root"])
    if free < required:
        raise DeploymentError(f"Insufficient backup filesystem space: need about {required} bytes, have {free} bytes.")
    backup = paths["backup_root"] / f"{_timestamp()}-{database}"
    backup.mkdir(parents=True, mode=0o700, exist_ok=False)
    records: dict[str, Any] = {
        "database": database,
        "database_existed": exists,
        "database_attributes": _database_metadata(cfg, paths["odoo_conf"], database) if exists else None,
        "database_dump": None,
        "filestore_existed": filestore.is_dir(),
        "odoo_conf_path": str(paths["odoo_conf"]),
        "nginx_conf_path": str(paths["nginx_conf"]),
        "isolated_addons_path": str(paths["isolated_addons"]),
        "isolated_addons_existed": paths["isolated_addons"].exists(),
        "worker_image": _value(cfg, "release", "worker_image"),
        "worker_image_existed": None,
        "user_session": _rootless_session_snapshot(cfg),
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    try:
        shutil.copy2(paths["odoo_conf"], backup / "odoo.conf")
        if paths["nginx_conf"].is_file():
            shutil.copy2(paths["nginx_conf"], backup / "nginx-site.conf")
        if paths["isolated_addons"].exists():
            _safe_copy_tree(paths["isolated_addons"], backup / "isolated-addons")
        if exists:
            dump = backup / "database.dump"
            _db_command(cfg, paths["odoo_conf"], database, shutil.which("pg_dump") or "pg_dump",
                        ["-Fc", "-f", str(dump)], timeout=7200)
            records["database_dump"] = dump.name
            if filestore.is_dir():
                with tarfile.open(backup / "filestore.tar.gz", "w:gz") as tar:
                    tar.add(filestore, arcname=database)
        pip = _run_as_user(_value(cfg, "production", "user"), _service_user_environment(cfg)[1],
                           [str(paths["odoo_python"]), "-m", "pip", "freeze", "--all"], check=False)
        _atomic_write(backup / "python-freeze.txt", pip.stdout or "unavailable\n", 0o600)
        _write_backup_manifest(backup, records)
        if records["user_session"].get("session_ready"):
            _backup_worker_image_state(cfg, backup)
        return backup
    except Exception:
        shutil.rmtree(backup, ignore_errors=True)
        raise


def _write_backup_skipped_marker(cfg: configparser.ConfigParser, facts: dict[str, Any]) -> Path:
    root = facts["paths"]["backup_root"]
    _require_admin(cfg, root)
    root.mkdir(parents=True, exist_ok=True)
    database = _value(cfg, "production", "database")
    marker = root / f"{_timestamp()}-{database}-NO-BACKUP-{uuid.uuid4().hex[:8]}"
    marker.mkdir(mode=0o700, exist_ok=False)
    _write_backup_manifest(marker, {
        "database": database,
        "backup_skipped": True,
        "full_backup": False,
        "external_restore_required": True,
        "module": _value(cfg, "release", "module"),
        "module_version": _value(cfg, "release", "version"),
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    return marker


def _update_backup_skipped_marker(marker: Path, result: str, error: str | None = None) -> None:
    manifest_path = marker / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["install_result"] = result
    manifest["completed_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    if error:
        manifest["error"] = error
    _write_backup_manifest(marker, manifest)


def _backup_worker_image_state(cfg: configparser.ConfigParser, backup: Path) -> None:
    manifest_path = backup / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("worker_image_existed") is not None:
        return
    podman = _value(cfg, "runtime", "podman_binary")
    image = manifest["worker_image"]
    user, env = _service_user_environment(cfg)
    if not Path(podman).is_file() and not shutil.which(podman):
        manifest["worker_image_existed"] = None
        manifest["worker_image_state"] = "unknown_podman_unavailable"
        _write_backup_manifest(backup, manifest)
        return
    result = _run_as_user(user, env, [podman, "image", "exists", image], check=False)
    if result.returncode not in (0, 1):
        manifest["worker_image_existed"] = None
        manifest["worker_image_state"] = "unknown_podman_query_failed"
        _write_backup_manifest(backup, manifest)
        return
    manifest["worker_image_existed"] = result.returncode == 0
    manifest["worker_image_state"] = "present" if result.returncode == 0 else "absent"
    if result.returncode == 0:
        account = pwd.getpwnam(user)
        stage = Path(tempfile.mkdtemp(prefix="beesmart-worker-image-backup-"))
        staged_archive = stage / "previous-worker-image.tar"
        try:
            if os.geteuid() == 0:
                os.chown(stage, account.pw_uid, account.pw_gid)
                os.chmod(stage, 0o700)
            elif os.geteuid() != account.pw_uid:
                raise DeploymentError("Cannot prepare a private Worker image backup for the configured service user.")
            _run_as_user(user, env, [podman, "save", "--format", "oci-archive", "--output",
                                     str(staged_archive), image], timeout=3600)
            if not staged_archive.is_file() or staged_archive.stat().st_size == 0:
                raise DeploymentError("Rootless Podman did not produce the previous Worker image backup.")
            shutil.move(str(staged_archive), str(backup / "previous-worker-image.tar"))
            os.chmod(backup / "previous-worker-image.tar", 0o600)
            if os.geteuid() == 0:
                os.chown(backup / "previous-worker-image.tar", 0, 0)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    _write_backup_manifest(backup, manifest)


def _restore_worker_image(cfg: configparser.ConfigParser, backup: Path,
                          manifest: dict[str, Any]) -> str:
    podman = _value(cfg, "runtime", "podman_binary")
    user, env = _service_user_environment(cfg)
    previous = backup / "previous-worker-image.tar"
    if previous.is_file():
        _run_as_user(user, env, [podman, "load", "--input", str(previous)], timeout=3600)
        return "WORKER_IMAGE_ROLLBACK=PASS; previous image restored"
    existed = manifest.get("worker_image_existed")
    if existed is False:
        _run_as_user(user, env, [podman, "image", "rm", manifest["worker_image"]], check=False, timeout=300)
        return "WORKER_IMAGE_ROLLBACK=PASS; newly added image removed"
    if existed is True:
        return "WORKER_IMAGE_ROLLBACK=REQUIRES_REVIEW; original image existed but backup archive is missing"
    return "WORKER_IMAGE_ROLLBACK=PRESERVED; original image state unknown; image was not removed"


def _restore_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def _change_owner(root: Path, user: str) -> None:
    uid_gid = pwd.getpwnam(user)
    for path in [root, *root.rglob("*")]:
        os.chown(path, uid_gid.pw_uid, uid_gid.pw_gid, follow_symlinks=False)


def _python_dependency_plan(cfg: configparser.ConfigParser, package_root: Path,
                           facts: dict[str, Any]) -> dict[str, Any]:
    if cfg.getboolean("runtime", "skip_python_dependency_install", fallback=False):
        return {"skipped": True, "requirements": [], "missing": [], "install": []}
    wheelhouse = package_root / "wheelhouse"
    lock = package_root / "requirements-lock.txt"
    if not lock.is_file():
        raise DeploymentError("Python dependency lock file is missing from the bundle.")
    constraints = package_root / "requirements-python312-constraints.txt"
    if not constraints.is_file():
        raise DeploymentError("Python dependency constraints are missing from the bundle.")
    reqs = [line.strip() for line in lock.read_text().splitlines()
            if line.strip() and not line.lstrip().startswith("#")]
    if not reqs:
        raise DeploymentError("Python dependency lock is empty.")
    locked: dict[str, tuple[str, str]] = {}
    for requirement in reqs:
        name, separator, version = requirement.partition("==")
        if not separator or not name.strip() or not version.strip():
            raise DeploymentError(f"Python dependency lock entry is not exactly pinned: {requirement!r}.")
        normalized = re.sub(r"[-_.]+", "-", name.strip()).lower()
        if normalized in locked and locked[normalized][1] != version.strip():
            raise DeploymentError(f"Python dependency lock contains conflicting versions for {name.strip()}.")
        locked[normalized] = (requirement, version.strip())
    python = str(facts["paths"]["odoo_python"])
    user, env = _service_user_environment(cfg)
    installed_script = (
        "import importlib.metadata as m,json,re\n"
        "versions={}\n"
        "for d in m.distributions():\n"
        "    name=d.metadata.get('Name')\n"
        "    if name:\n"
        "        versions.setdefault(re.sub(r'[-_.]+','-',name).lower(),d.version)\n"
        "print(json.dumps(versions))"
    )
    current_result = _run_as_user(user, env, [python, "-c", installed_script], check=True)
    current = json.loads(current_result.stdout.strip().splitlines()[-1])
    normalized_current = {
        re.sub(r"[-_.]+", "-", name).lower(): version
        for name, version in current.items()
    }
    req_file = package_root / "requirements-python312.txt"
    direct = _direct_python_requirements(req_file) if req_file.is_file() else [_value(cfg, "release", "openai_requirement")]
    for requirement in direct:
        name, separator, version = requirement.partition("==")
        normalized = re.sub(r"[-_.]+", "-", name.strip()).lower()
        if not separator or locked.get(normalized, (None, None))[1] != version.strip():
            raise DeploymentError(f"Direct dependency {requirement!r} is not pinned identically in requirements-lock.txt.")
    changed = [
        requirement for normalized, (requirement, version) in locked.items()
        if normalized_current.get(normalized) != version
    ]
    if not changed:
        return {
            "skipped": False, "requirements": direct, "locked": reqs,
            "missing": [], "requirements_to_install": [], "install": [],
        }
    dry_report = Path(tempfile.mktemp(prefix="bsa-pip-report-"))
    try:
        _run_as_user(user, env, [python, "-m", "pip", "install", "--dry-run", "--no-index",
                                "--find-links", str(wheelhouse), "--constraint", str(constraints),
                                "--report", str(dry_report), *changed], timeout=1800)
        report = json.loads(dry_report.read_text())
        planned = []
        for item in report.get("install", []):
            meta = item.get("metadata") or {}
            name, version = meta.get("name", ""), meta.get("version", "")
            normalized = re.sub(r"[-_.]+", "-", name).lower()
            expected = locked.get(normalized)
            if not expected or version != expected[1]:
                raise DeploymentError(f"Offline pip plan includes an unlocked package or version: {name}=={version}.")
            planned.append(f"{name}=={version}")
        return {
            "skipped": False,
            "requirements": direct,
            "locked": reqs,
            "missing": changed,
            "requirements_to_install": changed,
            "install": planned,
        }
    finally:
        dry_report.unlink(missing_ok=True)


def _install_python_dependencies(cfg: configparser.ConfigParser, package_root: Path,
                                facts: dict[str, Any], plan: dict[str, Any] | None = None) -> None:
    selected_plan = plan or _python_dependency_plan(cfg, package_root, facts)
    if selected_plan.get("skipped"):
        print("Python dependency install: SKIPPED BY ISOLATED TEST PROFILE")
        return
    missing = selected_plan.get("requirements_to_install", selected_plan["missing"])
    if not missing:
        print("Python dependency install: already satisfied by exact offline lock")
        return
    python = str(facts["paths"]["odoo_python"])
    user, env = _service_user_environment(cfg)
    wheelhouse = package_root / "wheelhouse"
    constraints = package_root / "requirements-python312-constraints.txt"
    _run_as_user(user, env, [python, "-m", "pip", "install", "--no-index", "--find-links",
                            str(wheelhouse), "--constraint", str(constraints), *missing], timeout=1800)


def _build_install_plan(cfg: configparser.ConfigParser, conf_path: Path,
                        package_root: Path, facts: dict[str, Any],
                        current_db: bool, state: dict[str, Any] | None,
                        source: Path, *, upgrade_mode: bool = False) -> dict[str, Any]:
    paths = facts["paths"]
    system = _system_package_preflight(package_root)
    session = _rootless_session_snapshot(cfg, check_podman=True)
    if session["session_ready"] and session["rootless_info"] is False:
        raise DeploymentError("Rootless Podman is installed but failed its read-only session check; no install changes were made.")
    if not session["session_ready"] and not session["can_configure"]:
        raise DeploymentError(
            f"Rootless Podman session cannot be prepared for {session['user']}: "
            "systemd loginctl/systemctl, matching UID, and existing subuid/subgid ranges are required."
        )
    python_plan = _python_dependency_plan(cfg, package_root, facts)
    module_plan = _module_component_plan(cfg, conf_path, source, state)
    worker_update = _worker_image_update_required(cfg, package_root)
    current_worker_parameters = (
        _worker_parameters(cfg, paths["odoo_conf"], _value(cfg, "production", "database"))
        if state and state.get("state") == "installed" else {}
    )
    expected_worker_parameters = _expected_worker_parameters(cfg)
    worker_config_update = current_worker_parameters != expected_worker_parameters
    config_update = _odoo_config_update_required(cfg, paths)
    nginx_update = _nginx_update_required(cfg)
    if python_plan.get("skipped"):
        python_update = False
    else:
        python_update = bool(python_plan.get("requirements_to_install", python_plan.get("missing")))
    system_update = bool(system["missing"])
    changes = {
        "system dependencies": system_update,
        "Python dependencies": python_update,
        "Worker image": worker_update,
        "module source": module_plan["module_source_update_required"],
        "Odoo module": module_plan["module_update_required"],
        "Odoo configuration": config_update,
        "Worker parameters": worker_config_update,
        "Nginx site": nginx_update,
    }
    return {
        "database": _value(cfg, "production", "database"),
        "target_odoo_root": _value(cfg, "production", "root"),
        "target_odoo_config": str(paths["odoo_conf"]),
        "target_python": str(paths["odoo_python"]),
        "target_python_version": facts["python_version"],
        **module_plan,
        "upgrade_mode": upgrade_mode,
        "upgrade_compatibility": "PASS" if state and state.get("state") == "installed" else "new install",
        "system_dependency_action": "install" if system_update else "skip",
        "system_package_count": system["inventory_count"],
        "system_package_platform": "Ubuntu 24.04 amd64" if system["platform_compatible"] else "BLOCKED: Ubuntu 24.04 amd64 required",
        "system_package_matches": system["matches"],
        "system_package_different_versions_kept": len(system["installed_version_differences"]),
        "system_packages_to_install": [row["name"] for row in system["missing"]],
        "system_debs_to_install": [f"{row['name']}={row['version']} ({row['file']})" for row in system["missing"]],
        "apt_offline_simulation": system["simulation_status"],
        "apt_simulated_operations": [line for line in system["simulation_output"].splitlines() if line.startswith(("Inst ", "Remv "))],
        "rootless_user": f"{session['user']} (UID {session['uid']})",
        "rootless_session_action_after_confirmation": _user_session_plan(session),
        "rootless_session_before": "READY" if session["session_ready"] else "NEEDS_SETUP",
        "python_direct_requirements": python_plan["requirements"],
        "python_dependency_action": "update" if python_update else "skip",
        "python_packages_to_install": python_plan["install"] or ("none" if not python_update else python_plan["missing"]),
        "worker_image_action": "import and probe" if worker_update else "skip; image id and platform match package",
        "worker_image_import_and_protocol_smoke": _value(cfg, "release", "worker_image"),
        "worker_resource_probe": "256 MiB memory / 1 CPU / 64 PIDs",
        "odoo_config_action": "update" if config_update else "skip",
        "odoo_config_changes": "prepend isolated Agent addon path; enforce configured limit_time_real; preserve all other options" if config_update else "unchanged",
        "module_operation": module_plan["module_action"],
        "worker_configuration": "update Worker parameters only" if worker_config_update else "skip; existing Worker parameters match",
        "nginx_action": "patch target SSE/timeouts and run nginx -t" if nginx_update else "skip; target site already compliant",
        "database_pre_install_state": "existing; backup before upgrade" if current_db else "absent; create only after confirmation",
        "backup_contents": "database, Filestore, Odoo/Nginx config, isolated addon source, Python freeze, Worker image and www session state",
        "other_odoo_instances": "no changes; protected Odoo 18e must remain running",
        "odoo_start_stop": "admin restarts target through BaoTa after changes" if any(changes.values()) else "no restart required; no component changes",
        "components_to_update": [name for name, update in changes.items() if update],
        "components_to_skip": [name for name, update in changes.items() if not update],
        "no_changes": not any(changes.values()),
    }, system, session, python_plan


def _direct_python_requirements(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text().splitlines()
            if line.strip() and not line.lstrip().startswith(("#", "-c ", "--constraint "))]


def _install_system_dependencies(cfg: configparser.ConfigParser, package_root: Path) -> None:
    if _test_mode(cfg) or cfg.getboolean("runtime", "skip_system_dependency_install", fallback=False):
        print("Linux dependency install: SKIPPED BY ISOLATED TEST PROFILE")
        return
    inventory = _system_package_inventory(package_root)
    if not inventory:
        raise DeploymentError("Linux system package inventory is missing or empty.")
    if _machine() != "amd64" or _os_release().get("VERSION_ID", "") != "24.04":
        raise DeploymentError("Offline Linux dependencies were built for Ubuntu 24.04 amd64 only.")
    missing = []
    for item in inventory:
        query = _run(["dpkg-query", "-W", "-f=${Status}\t${Version}\t${Architecture}", item["name"]], check=False)
        if query.returncode:
            missing.append(item)
        else:
            fields = query.stdout.strip().split("\t")
            if len(fields) != 3 or fields[0] != "install ok installed":
                missing.append(item)
    if not missing:
        print("Linux dependencies: all bundled package names already installed")
        return
    stage = Path(tempfile.mkdtemp(prefix="bsa-offline-debs-", dir="/var/tmp"))
    try:
        files = []
        for item in missing:
            source = package_root / "system-debs" / item["file"]
            if not source.is_file():
                raise DeploymentError(f"Offline Debian package is missing: {item['file']}")
            dest = stage / source.name
            shutil.copy2(source, dest)
            files.append(str(dest))
        simulated = _run(["apt-get", "--print-uris", "--no-install-recommends", "-s",
                          "install", *files], check=False, timeout=900)
        remote_uris = _remote_apt_uris(simulated.stdout or "")
        if simulated.returncode or remote_uris:
            details = simulated.stdout or ""
            if remote_uris:
                details += "\nAPT planned external package archives:\n" + "\n".join(remote_uris)
            raise DeploymentError("Offline apt simulation failed; no system package changes were made.\n" + details)
        for line in (simulated.stdout or "").splitlines():
            if line.startswith("Inst ") and "[" in line:
                name = line.split()[1]
                check = _run(["dpkg-query", "-W", "-f=${Status}", name], check=False)
                if check.returncode == 0 and "install ok installed" in check.stdout:
                    raise DeploymentError(f"Offline apt would change already installed shared package {name}; refusing to upgrade/downgrade it.")
        # apt-get -s accepts direct local .deb paths, but apt-get's apply path
        # can lose that absolute path under --no-download on Ubuntu 24.04.
        # Let dpkg unpack the bundled files, then ask apt to configure/fix the
        # local transaction with downloads still disabled.
        _run(["dpkg", "-i", *files], check=False, timeout=1800)
        _run(["apt-get", "--no-download", "--no-install-recommends", "-y",
              "-f", "install"], timeout=1800)
        for item in missing:
            query = _run(["dpkg-query", "-W", "-f=${Status}\t${Version}\t${Architecture}",
                          item["name"]], check=False)
            fields = query.stdout.strip().split("\t") if query.returncode == 0 else []
            if fields != ["install ok installed", item["version"], item["architecture"]]:
                raise DeploymentError(
                    f"Offline installation did not configure bundled system package "
                    f"{item['name']} at {item['version']} ({item['architecture']}): {query.stdout.strip()}"
                )
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _install_worker_image(cfg: configparser.ConfigParser, package_root: Path) -> dict[str, Any]:
    image = _value(cfg, "release", "worker_image")
    archive = package_root / "wd-agent-worker-linux-amd64.tar"
    if not archive.is_file():
        raise DeploymentError(f"Worker OCI archive is missing: {archive}")
    podman = _value(cfg, "runtime", "podman_binary")
    user, env = _service_user_environment(cfg)
    _check_rootless_podman(cfg)
    _run_as_user(user, env, [podman, "load", "--input", str(archive)], timeout=3600)
    details = _worker_image_inspect(podman, image, user, env)
    if details["architecture"] not in ("amd64", "x86_64") or details["os"] != "linux" or details["user"] != "65532:65532":
        raise DeploymentError(f"Worker image metadata failed after offline load: {details}")
    smoke_payload = '{"type":"invalid"}\n'
    smoke = _run_as_user(user, env, [podman, "run", "--rm", "-i", "--attach=stdin", "--attach=stdout",
                                    "--attach=stderr", "--pull=never", "--timeout", "10", "--network=none",
                                    "--read-only", "--cap-drop=all", "--security-opt=no-new-privileges", image],
                        check=False, input_text=smoke_payload, timeout=30)
    if smoke.returncode != 2 or '"error_type":"invalid_start_request"' not in (smoke.stdout or ""):
        raise DeploymentError("Offline Worker protocol smoke test failed: " + (smoke.stdout or ""))
    limits = _run_as_user(user, env, [podman, "run", "--rm", "--pull=never", "--network=none", "--read-only",
                                     "--cap-drop=all", "--security-opt=no-new-privileges", "--memory=256m",
                                     "--cpus=1", "--pids-limit=64", "--entrypoint=python3", image, "-I", "-c",
                                     "from pathlib import Path;print(Path('/sys/fs/cgroup/memory.max').read_text().strip());print(Path('/sys/fs/cgroup/cpu.max').read_text().strip());print(Path('/sys/fs/cgroup/pids.max').read_text().strip())"],
                         check=False, timeout=60)
    if limits.returncode:
        raise DeploymentError("Worker cgroup resource probe failed: " + (limits.stdout or ""))
    values = (limits.stdout or "").splitlines()
    if len(values) < 3 or values[-3:] != ["268435456", "100000 100000", "64"]:
        raise DeploymentError(f"Worker cgroup values differ from verified baseline: {values[-3:]}")
    return details


def _set_worker_config(cfg: configparser.ConfigParser, facts: dict[str, Any]) -> None:
    python = str(facts["paths"]["odoo_python"])
    odoo_bin = str(facts["paths"]["odoo_bin"])
    conf = str(facts["paths"]["odoo_conf"])
    database = _value(cfg, "production", "database")
    image = _value(cfg, "release", "worker_image")
    timeout = _value(cfg, "release", "worker_timeout_seconds")
    memory = _value(cfg, "release", "worker_memory_limit")
    cpus = _value(cfg, "release", "worker_cpus_limit")
    pids = _value(cfg, "release", "worker_pids_limit")
    code = "\n".join([
        "p = env['ir.config_parameter'].sudo()",
        f"p.set_param('wd_agent.worker_image', {image!r})",
        f"p.set_param('wd_agent.worker_container_timeout_seconds', {timeout!r})",
        f"p.set_param('wd_agent.worker_memory_limit', {memory!r})",
        f"p.set_param('wd_agent.worker_cpus_limit', {cpus!r})",
        f"p.set_param('wd_agent.worker_pids_limit', {pids!r})",
        "env.cr.commit()",
        "print('BSA_WORKER_PARAMETERS=SET')",
        "exit()",
        "",
    ])
    user, env = _service_user_environment(cfg)
    args = [python, odoo_bin, "shell", "-c", conf, "-d", database, "--no-http"]
    result = _run_as_user(user, env, args, input_text=code, timeout=1800)
    if "BSA_WORKER_PARAMETERS=SET" not in (result.stdout or ""):
        raise DeploymentError("Odoo shell did not confirm Worker configuration; output did not include expected marker.")


def _worker_parameters(cfg: configparser.ConfigParser, odoo_conf: Path, database: str) -> dict[str, str]:
    expected_keys = {
        "wd_agent.worker_image",
        "wd_agent.worker_container_timeout_seconds",
        "wd_agent.worker_memory_limit",
        "wd_agent.worker_cpus_limit",
        "wd_agent.worker_pids_limit",
    }
    key_sql = ",".join("'" + key + "'" for key in sorted(expected_keys))
    sql = "SELECT key || '|' || value FROM ir_config_parameter WHERE key IN (" + key_sql + ") ORDER BY key"
    result = _db_query(cfg, odoo_conf, database, sql, check=False)
    values: dict[str, str] = {}
    for line in result.splitlines():
        key, sep, value = line.partition("|")
        if sep:
            values[key] = value
    return values


def _expected_worker_parameters(cfg: configparser.ConfigParser) -> dict[str, str]:
    return {
        "wd_agent.worker_image": _value(cfg, "release", "worker_image"),
        "wd_agent.worker_container_timeout_seconds": _value(cfg, "release", "worker_timeout_seconds"),
        "wd_agent.worker_memory_limit": _value(cfg, "release", "worker_memory_limit"),
        "wd_agent.worker_cpus_limit": _value(cfg, "release", "worker_cpus_limit"),
        "wd_agent.worker_pids_limit": _value(cfg, "release", "worker_pids_limit"),
    }


def _run_module_install(cfg: configparser.ConfigParser, facts: dict[str, Any], *, update: bool) -> None:
    paths = facts["paths"]
    database = _value(cfg, "production", "database")
    module = _value(cfg, "release", "module")
    user, env = _service_user_environment(cfg)
    exists = _database_exists(cfg, paths["odoo_conf"], database)
    state = _module_state(cfg, paths["odoo_conf"], database, module) if exists else None
    if not exists:
        db_host = _odoo_option(paths["odoo_conf"], "db_host", "localhost") or "localhost"
        db_port = _odoo_option(paths["odoo_conf"], "db_port", "5432") or "5432"
        db_user = _odoo_option(paths["odoo_conf"], "db_user", "")
        with _pg_environment(paths["odoo_conf"]) as pg_env:
            _run([shutil.which("createdb") or "createdb", "-h", db_host, "-p", db_port, "-U", db_user,
                  database], env=pg_env, timeout=300)
    module_arg = module if state else "base," + module
    install_flag = "-u" if update or (state and state.get("state") == "installed") else "-i"
    command = [str(paths["odoo_python"]), str(paths["odoo_bin"]), "-c", str(paths["odoo_conf"]),
               "-d", database, install_flag, module_arg, "--stop-after-init", "--no-http"]
    _run_as_user(user, env, command, timeout=7200)


def _patch_nginx(cfg: configparser.ConfigParser, backup: Path | None) -> None:
    if cfg.getboolean("nginx", "skip_configuration_edit", fallback=False):
        print("Nginx edit: SKIPPED BY ISOLATED TEST PROFILE")
        return
    site = Path(_value(cfg, "nginx", "site_configuration")).resolve()
    if not site.is_file():
        raise DeploymentError(f"Configured BaoTa Nginx site is missing: {site}")
    _run([sys.executable, str(SCRIPT_DIR / "nginx_site.py"), "patch", str(site),
          _value(cfg, "nginx", "server_name"), _value(cfg, "nginx", "agent_sse_path"),
          "--application-port", _value(cfg, "nginx", "application_port")], timeout=60)
    nginx = _value(cfg, "nginx", "binary")
    result = _run([nginx, "-t"], check=False, timeout=60)
    if result.returncode:
        original = backup / "nginx-site.conf" if backup else None
        if original and original.is_file():
            _restore_file(original, site)
            message = "Nginx syntax test failed; previous site file restored."
        else:
            message = "Nginx syntax test failed; no deployment backup exists, so restore the external instance image."
        raise DeploymentError(message + " BaoTa Nginx was not reloaded.\n" + (result.stdout or ""))


def _last_backup(cfg: configparser.ConfigParser, conf_path: Path) -> Path:
    root = _path(cfg, conf_path, "production", "backup_root")
    candidates = sorted((item for item in root.iterdir() if item.is_dir() and (item / "manifest.json").is_file()), reverse=True) if root.is_dir() else []
    if not candidates:
        raise DeploymentError(f"No deployment backup found under {root}.")
    return candidates[0]


def _assert_script_rollback_supported(manifest: dict[str, Any]) -> None:
    if manifest.get("backup_skipped") or manifest.get("full_backup") is False:
        raise DeploymentError(
            "This install explicitly skipped the full backup; script rollback is unsupported. "
            "Restore the external instance image and its database/Filestore volumes."
        )


def _install_impl(cfg: configparser.ConfigParser, conf_path: Path, args: argparse.Namespace,
                  progress: InstallProgress) -> int:
    skip_backup = bool(getattr(args, "skip_backup", False))
    upgrade_mode = bool(getattr(args, "upgrade", False))
    progress.start_stage("校验安装包及目标主机配置")
    package_root, source = _verify_package(cfg, conf_path)
    facts = _validate_configuration(cfg, conf_path, applying=False)
    paths = facts["paths"]
    progress.finish_stage()

    progress.start_stage("读取目标数据库和模块状态")
    database = _value(cfg, "production", "database")
    module = _value(cfg, "release", "module")
    current_db = _database_exists(cfg, paths["odoo_conf"], database)
    state = _module_state(cfg, paths["odoo_conf"], database, module) if current_db else None
    installed = bool(state and state.get("state") == "installed")
    if upgrade_mode:
        if not current_db or not installed:
            raise DeploymentError("--upgrade requires an existing database with the target module installed.")
        _check_upgrade_version(state.get("version", ""), _value(cfg, "release", "version"))
    elif installed:
        raise DeploymentError("The target module is already installed; use --upgrade to update this deployment.")
    progress.finish_stage()

    progress.start_stage("生成并检查离线安装计划")
    plan, system_plan, session_plan, python_plan = _build_install_plan(
        cfg, conf_path, package_root, facts, current_db, state, source, upgrade_mode=upgrade_mode,
    )
    plan["backup_root"] = str(paths["backup_root"])
    if skip_backup:
        plan["database_pre_install_state"] = "existing; full backup explicitly skipped"
        plan["backup_contents"] = "not captured; script rollback unsupported; external image/volume restore only"
        plan["backup_policy"] = "SKIP FULL BACKUP; use existing target confirmation; external image/volume restore only"
    else:
        plan["backup_policy"] = (
            "CREATE FULL PRE-UPGRADE APPLICATION BACKUP" if upgrade_mode and not plan["no_changes"]
            else "CREATE FULL APPLICATION BACKUP BEFORE CHANGES"
        )
    plan["script_rollback"] = "UNSUPPORTED; administrator must restore external image" if skip_backup else "available from this install backup"
    plan["isolated_addons"] = str(paths["isolated_addons"])
    plan["nginx_edit"] = not cfg.getboolean("nginx", "skip_configuration_edit", fallback=False)
    _print_pairs("INSTALL PLAN (offline; no changes before typed confirmation)", plan)
    for row in system_plan["rows"]:
        print(f"SYS_PKG {row['name']} expected={row['version']}/{row['architecture']} host={row['host_version']}/{row['host_architecture']} result={row['result']}")
    for line in system_plan["simulation_output"].splitlines():
        if line.startswith(("Inst ", "Remv ", "The following packages will be")):
            print(f"APT_PLAN {line}")
    if system_plan["blocking_changes"]:
        for line in system_plan["blocking_changes"]:
            print(f"APT_BLOCKED_SHARED_CHANGE {line}")
    if not system_plan["ready"]:
        raise DeploymentError(f"Install plan is blocked by offline system dependency preflight: {system_plan['simulation_status']}.")
    if not session_plan["session_ready"] and not session_plan["can_configure"]:
        raise DeploymentError("Install plan is blocked: the configured Odoo user's Rootless Podman session cannot be prepared safely.")
    progress.finish_stage()
    if not args.apply:
        progress.plan_only = True
        print("PLAN ONLY: no database, files, packages, Python environment, image, user session, Odoo, BaoTa or Nginx changes.")
        if skip_backup:
            print("WARNING: --skip-backup disables full backup and script rollback when used with --apply; administrator must restore the external instance image.")
        return 0
    if plan["no_changes"]:
        print("UPGRADE_RESULT=NO_CHANGES; all component versions and hashes match; no backup or service restart required.")
        return 0
    facts = _validate_configuration(cfg, conf_path, applying=True)
    paths = facts["paths"]
    if _test_mode(cfg):
        _require_admin(cfg, conf_path.resolve(), *_test_write_paths(paths), package_root.resolve())
    progress.start_stage("等待管理员确认安装计划")
    operation = "UPGRADE" if upgrade_mode else "INSTALL"
    confirmation = f"{operation} {database} WITHOUT BACKUP" if skip_backup else f"{operation} {database}"
    _confirm(confirmation)
    if Path(_value(cfg, "production", "odoo_conf")).is_symlink():
        raise DeploymentError("Odoo configuration may not be a symlink for an apply operation.")
    if paths["isolated_addons"].exists() and not paths["isolated_addons"].is_dir():
        raise DeploymentError("Isolated addon path exists and is not a directory.")
    progress.finish_stage()

    progress.start_stage("创建完整安装前备份或记录跳过状态")
    if current_db and not skip_backup:
        needed = _database_size(cfg, paths["odoo_conf"], database) + _filestore_size(paths["data_dir"], database) + 100 * 1024 * 1024
        if _free_bytes(paths["backup_root"]) < needed:
            raise DeploymentError("Insufficient backup space; no changes were made.")
    backup: Path | None = None
    if skip_backup:
        install_record = _write_backup_skipped_marker(cfg, facts)
        print(f"BACKUP_SKIPPED=YES; marker={install_record}; script rollback unsupported; external restore required")
    else:
        backup = _backup_target(cfg, conf_path, package_root, facts)
        install_record = backup
        print(f"BACKUP_CREATED={backup}")
    progress.finish_stage()
    try:
        if system_plan["missing"]:
            progress.start_stage("安装离线系统 Deb 依赖")
            _install_system_dependencies(cfg, package_root)
            progress.finish_stage()
        else:
            print("Linux dependency install: SKIPPED; bundled system packages already installed")

        user_session_result = session_plan
        if plan["worker_image_action"] == "import and probe" or plan["worker_configuration"] == "update Worker parameters only":
            progress.start_stage("准备 Odoo 用户 Rootless Podman 会话")
            if _test_mode(cfg):
                if not session_plan["session_ready"]:
                    raise DeploymentError("Isolated test profile will not change host Rootless Podman session state.")
                user_session_result = session_plan
            else:
                user_session_result = _configure_rootless_user_session(cfg, backup)
            progress.finish_stage()
        else:
            print("Rootless user session: SKIPPED; Worker image and settings are unchanged")

        if python_plan.get("requirements_to_install", python_plan.get("missing")):
            progress.start_stage("安装变化的离线 Python Wheel 依赖")
            _install_python_dependencies(cfg, package_root, facts, python_plan)
            progress.finish_stage()
        else:
            print("Python dependency install: SKIPPED; all locked versions match")

        if plan["worker_image_action"] == "import and probe":
            progress.start_stage("导入并探测变化的 Worker Image")
            if backup is not None:
                _backup_worker_image_state(cfg, backup)
                backup_manifest = json.loads((backup / "manifest.json").read_text())
                if backup_manifest.get("worker_image_existed") is None:
                    raise DeploymentError("Could not determine or preserve the pre-install Worker image state; refusing to replace its tag.")
                if backup_manifest.get("worker_image_existed") and not (backup / "previous-worker-image.tar").is_file():
                    raise DeploymentError("The existing Worker image was detected but its rollback archive is missing; refusing to replace it.")
            worker_result = _install_worker_image(cfg, package_root)
            progress.finish_stage()
        else:
            worker_result = _worker_image_inspect(
                _value(cfg, "runtime", "podman_binary"), _value(cfg, "release", "worker_image"),
                _value(cfg, "production", "user"), _service_user_environment(cfg)[1],
            )
            print("Worker image import: SKIPPED; package image id and platform match")

        if plan["module_source_update_required"] or plan["odoo_config_action"] == "update":
            progress.start_stage("更新变化的模块源码及 Odoo 配置")
            user = _value(cfg, "production", "user")
            if plan["module_source_update_required"]:
                _safe_copy_tree(source, paths["isolated_addons"] / module)
                _change_owner(paths["isolated_addons"], user)
            else:
                print("Module source: SKIPPED; source tree hash matches")
            if plan["odoo_config_action"] == "update":
                original, updated = _patch_odoo_conf(paths["odoo_conf"], paths["isolated_addons"],
                                                     int(_value(cfg, "production", "limit_time_real", "1800")))
                if updated != original:
                    _atomic_write(paths["odoo_conf"], updated)
            else:
                print("Odoo configuration: SKIPPED; target values already match")
            progress.finish_stage()
        else:
            print("Module source and Odoo configuration: SKIPPED; hashes and configured values match")

        if plan["module_action"] != "skip" or plan["worker_configuration"] == "update Worker parameters only":
            progress.start_stage("安装或升级 wd_agent 模块")
            if plan["module_action"] != "skip":
                _run_module_install(cfg, facts, update=plan["module_action"] == "upgrade")
            else:
                print("Odoo module operation: SKIPPED; module version and source hash match")
            if plan["worker_configuration"] == "update Worker parameters only":
                _set_worker_config(cfg, facts)
            progress.finish_stage()
        else:
            print("Odoo module and Worker parameters: SKIPPED; version, source hash and values match")

        progress.start_stage("核对模块、OnlyOffice 和 Worker 配置")
        module_state = _module_state(cfg, paths["odoo_conf"], database, module)
        if not module_state or module_state["state"] != "installed" or module_state["version"] != _value(cfg, "release", "version"):
            raise DeploymentError(f"Installed module state does not match the package: {module_state}")
        connector_state = _module_state(cfg, paths["odoo_conf"], database, "onlyoffice_odoo")
        if not connector_state or connector_state["state"] != "installed":
            raise DeploymentError(f"Required OnlyOffice Connector is not installed: {connector_state}")
        worker_params = _worker_parameters(cfg, paths["odoo_conf"], database)
        if worker_params != _expected_worker_parameters(cfg):
            raise DeploymentError(f"Worker runtime parameters differ from deployment baseline: {worker_params}")
        progress.finish_stage()

        if plan["nginx_action"].startswith("patch"):
            progress.start_stage("更新并检查 Nginx SSE 配置")
            _patch_nginx(cfg, backup)
            progress.finish_stage()
        else:
            print("Nginx: SKIPPED; target site already compliant")

        progress.start_stage("写入安装结果记录")
        backup_manifest = json.loads((backup / "manifest.json").read_text()) if backup else {}
        report = {
            "backup": str(backup) if backup else None,
            "backup_skipped": skip_backup,
            "external_restore_required": skip_backup,
            "script_rollback_supported": not skip_backup,
            "database": database,
            "module": module,
            "module_version": _value(cfg, "release", "version"),
            "updated_components": plan["components_to_update"],
            "skipped_components": plan["components_to_skip"],
            "worker_parameters": worker_params,
            "worker_image": worker_result,
            "user_session": {
                "user": _value(cfg, "production", "user"),
                "ready_after_install": user_session_result.get("session_ready", True),
                "linger_enabled_by_installer": backup_manifest.get("user_session", {}).get("linger_enabled_by_installer", "not tracked; external restore only" if skip_backup else False),
                "user_service_started_by_installer": backup_manifest.get("user_session", {}).get("user_service_started_by_installer", "not tracked; external restore only" if skip_backup else False),
            },
            "result": "installed; Odoo not started or restarted",
            "completed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        _atomic_write(install_record / "deployment-result.json", json.dumps(report, indent=2, sort_keys=True) + "\n", 0o600)
        if skip_backup:
            _update_backup_skipped_marker(install_record, "installed")
            print("SCRIPT_ROLLBACK=UNSUPPORTED; administrator must restore the external instance image if recovery is needed")
        print("INSTALL_RESULT=PASS; restart target through BaoTa before verify.sh")
        progress.finish_stage()
        return 0
    except Exception as exc:
        progress.fail_active_stage(exc)
        if skip_backup:
            try:
                _update_backup_skipped_marker(install_record, "failed", f"{type(exc).__name__}: {exc}")
            except Exception:
                pass
            print(f"INSTALL_FAILED={type(exc).__name__}: {exc}")
            print("SCRIPT_ROLLBACK=UNSUPPORTED; no full backup exists; administrator must restore the external instance image/volumes.")
            raise
        assert backup is not None
        progress.start_stage("恢复安装前文件及 Worker 状态")
        recovery_result = "PASS"
        original_conf = backup / "odoo.conf"
        if original_conf.is_file():
            _restore_file(original_conf, paths["odoo_conf"])
        original_nginx = backup / "nginx-site.conf"
        if original_nginx.is_file() and paths["nginx_conf"].is_file():
            _restore_file(original_nginx, paths["nginx_conf"])
        if (backup / "isolated-addons").exists():
            shutil.rmtree(paths["isolated_addons"], ignore_errors=True)
            _safe_copy_tree(backup / "isolated-addons", paths["isolated_addons"])
        elif not json.loads((backup / "manifest.json").read_text()).get("isolated_addons_existed"):
            shutil.rmtree(paths["isolated_addons"], ignore_errors=True)
        try:
            backup_manifest = json.loads((backup / "manifest.json").read_text())
            print(_restore_worker_image(cfg, backup, backup_manifest))
        except Exception:
            print("WORKER_IMAGE_ROLLBACK=REQUIRES_REVIEW")
            recovery_result = "PARTIAL"
        try:
            session_manifest = json.loads((backup / "manifest.json").read_text())
            print(_restore_rootless_user_session(cfg, session_manifest))
        except Exception as session_exc:
            print(f"USER_SESSION_ROLLBACK=REQUIRES_REVIEW: {session_exc}")
            recovery_result = "PARTIAL"
        progress.finish_stage(recovery_result)
        print(f"INSTALL_FAILED={type(exc).__name__}: {exc}")
        print(f"File/source rollback applied; database state was not restored automatically. Review {backup} then run rollback.sh with explicit database confirmation if needed.")
        raise


def install(cfg: configparser.ConfigParser, conf_path: Path, args: argparse.Namespace) -> int:
    """Run install with stage reporting, real-time child output, and durable logs."""
    global _ACTIVE_INSTALL_PROGRESS
    log_root = INSTALL_LOG_ROOT
    progress = InstallProgress(log_root, cfg)
    progress.open()
    previous_progress = _ACTIVE_INSTALL_PROGRESS
    original_stdout, original_stderr = sys.stdout, sys.stderr
    sys.stdout = _TeeStream(original_stdout, progress, "stdout")
    sys.stderr = _TeeStream(original_stderr, progress, "stderr")
    _ACTIVE_INSTALL_PROGRESS = progress
    result = "FAIL"
    try:
        print(f"INSTALL_LOG={progress.log_path}", flush=True)
        code = _install_impl(cfg, conf_path, args, progress)
        result = "PLAN_ONLY" if progress.plan_only else ("PASS" if code == 0 else "FAIL")
        if result == "FAIL":
            progress.record_failure(DeploymentError(f"Installer returned exit code {code}"))
        return code
    except BaseException as exc:
        progress.fail_active_stage(exc)
        progress.record_failure(exc)
        raise
    finally:
        try:
            progress.finish(result)
        finally:
            sys.stdout, sys.stderr = original_stdout, original_stderr
            _ACTIVE_INSTALL_PROGRESS = previous_progress


def _verify_worker_via_odoo_process_environment(cfg: configparser.ConfigParser,
                                               facts: dict[str, Any],
                                               process_env: dict[str, str]) -> dict[str, Any]:
    paths = facts["paths"]
    user = _value(cfg, "production", "user")
    runtime_dir = _value(cfg, "runtime", "runtime_directory")
    environment = _user_environment(user, runtime_dir, process_env.get("DBUS_SESSION_BUS_ADDRESS", ""))
    environment["HOME"] = process_env["HOME"]
    if "VIRTUAL_ENV" in process_env:
        environment["VIRTUAL_ENV"] = process_env["VIRTUAL_ENV"]
    run_key = "bsa-deployment-verify-" + uuid.uuid4().hex
    probe_script = "raise RuntimeError('BeeSmart deployment Worker probe')"
    shell = "\n".join([
        "executor = env['wd.agent.local.script.executor']",
        "try:",
        f"    executor._run_worker({probe_script!r}, [], {{}}, {run_key!r})",
        "except Exception as exc:",
        "    if getattr(exc, 'error_type', None) != 'script_execution_failed':",
        "        raise",
        "    print('BSA_LIVE_ODOO_ENV_WORKER_CALL=PASS')",
        "else:",
        "    raise RuntimeError('Worker probe did not return its expected script failure.')",
        "finally:",
        "    env.cr.rollback()",
        "exit()",
        "",
    ])
    command = [str(paths["odoo_python"]), str(paths["odoo_bin"]), "shell", "-c",
               str(paths["odoo_conf"]), "-d", _value(cfg, "production", "database"), "--no-http"]
    started = time.monotonic()
    result = _run_as_user(user, environment, command, input_text=shell, timeout=1800)
    if "BSA_LIVE_ODOO_ENV_WORKER_CALL=PASS" not in (result.stdout or ""):
        raise DeploymentError("Odoo's Local Script Executor did not complete the Rootless Worker probe: " + (result.stdout or "")[-1000:])
    return {
        "result": "PASS",
        "invoker": "installed Odoo Local Script Executor",
        "environment_source": "HOME/XDG_RUNTIME_DIR captured from the BaoTa-started target Odoo process",
        "elapsed_seconds": round(time.monotonic() - started, 3),
    }


def verify(cfg: configparser.ConfigParser, conf_path: Path, args: argparse.Namespace) -> int:
    package_root = _package_root(cfg, conf_path)
    if args.checksums_only:
        _verify_checksums(package_root)
        print("PACKAGE_CHECKSUMS=PASS")
        return 0
    facts = _validate_configuration(cfg, conf_path, applying=False)
    paths = facts["paths"]
    report: dict[str, Any] = {"host": socket.gethostname(), "python_version": facts["python_version"]}
    _verify_checksums(package_root)
    report["package_checksums"] = "PASS"
    _verify_package(cfg, conf_path)
    report["module_state"] = _module_state(cfg, paths["odoo_conf"], _value(cfg, "production", "database"),
                                           _value(cfg, "release", "module"))
    if not report["module_state"] or report["module_state"]["state"] != "installed":
        raise DeploymentError(f"Module is not installed: {report['module_state']}")
    expected_version = _value(cfg, "release", "version")
    if report["module_state"]["version"] != expected_version:
        raise DeploymentError(f"Installed module version {report['module_state']['version']} != {expected_version}.")
    report["odoo_module"] = "PASS"
    onlyoffice_state = _module_state(cfg, paths["odoo_conf"], _value(cfg, "production", "database"), "onlyoffice_odoo")
    if not onlyoffice_state or onlyoffice_state["state"] != "installed":
        raise DeploymentError(f"Required existing OnlyOffice Connector is not installed: {onlyoffice_state}")
    report["onlyoffice_connector"] = onlyoffice_state
    worker_params = _worker_parameters(cfg, paths["odoo_conf"], _value(cfg, "production", "database"))
    if worker_params != _expected_worker_parameters(cfg):
        raise DeploymentError(f"Worker runtime parameters do not match the package baseline: {worker_params}")
    report["worker_parameters"] = worker_params
    podman = _value(cfg, "runtime", "podman_binary")
    user, env = _service_user_environment(cfg)
    process_env = _selected_process_environment(paths["odoo_conf"])
    if not process_env:
        raise DeploymentError("Could not inspect the running target Odoo process environment. Ensure BaoTa starts it with the expected configuration.")
    account = pwd.getpwnam(_value(cfg, "production", "user"))
    if process_env.get("HOME") != account.pw_dir:
        raise DeploymentError("Running Odoo process HOME differs from the service user's actual home directory.")
    if process_env.get("XDG_RUNTIME_DIR") != _value(cfg, "runtime", "runtime_directory"):
        raise DeploymentError("Running Odoo process lacks the configured Rootless Podman XDG_RUNTIME_DIR; configure it through BaoTa's existing launch settings.")
    configured_bus = _value(cfg, "runtime", "dbus_address", "")
    if configured_bus and process_env.get("DBUS_SESSION_BUS_ADDRESS") != configured_bus:
        raise DeploymentError("Running Odoo process lacks the configured user bus environment; configure it through BaoTa's existing launch settings.")
    report["process_environment"] = "PASS"
    process_runtime = _user_environment(user, process_env["XDG_RUNTIME_DIR"], process_env.get("DBUS_SESSION_BUS_ADDRESS", ""))
    process_runtime["HOME"] = process_env["HOME"]
    report["rootless"] = _check_rootless_podman(cfg, require_image=_value(cfg, "release", "worker_image"))
    podman_version = _run_as_user(user, process_runtime, [podman, "--version"], check=True)
    report["podman_version"] = podman_version.stdout.strip()
    report["odoo_worker_call"] = _verify_worker_via_odoo_process_environment(cfg, facts, process_env)
    # Read only: confirm the configured Agent provider is present without exposing values.
    config_result = _db_query(
        cfg, paths["odoo_conf"], _value(cfg, "production", "database"),
        "SELECT key, (value IS NOT NULL AND btrim(value) <> '') FROM ir_config_parameter "
        "WHERE key IN ('wd_agent.openai_api_key','wd_agent.model_id','wd_agent.openai_base_url') ORDER BY key",
        check=False,
    )
    provider_keys = ("wd_agent.openai_api_key", "wd_agent.model_id", "wd_agent.openai_base_url")
    report["provider_configuration_presence"] = {key: False for key in provider_keys}
    for line in config_result.splitlines():
        key, sep, value = line.partition("|")
        if sep and key in report["provider_configuration_presence"]:
            report["provider_configuration_presence"][key] = value == "t"
    nginx_file = Path(_value(cfg, "nginx", "site_configuration"))
    if nginx_file.is_file() and not cfg.getboolean("nginx", "skip_configuration_edit", fallback=False):
        check = _run([sys.executable, str(SCRIPT_DIR / "nginx_site.py"), "check", str(nginx_file),
                      _value(cfg, "nginx", "server_name"), _value(cfg, "nginx", "agent_sse_path"),
                      "--application-port", _value(cfg, "nginx", "application_port")], check=False)
        if check.returncode:
            raise DeploymentError("Nginx site is not compliant: " + (check.stdout or ""))
        nginx_binary = _value(cfg, "nginx", "binary")
        syntax = _run([nginx_binary, "-t"], check=False, timeout=60)
        if syntax.returncode:
            raise DeploymentError("nginx -t failed: " + (syntax.stdout or ""))
        report["nginx"] = "PASS"
    else:
        report["nginx"] = "SKIPPED: isolated profile or site file unavailable"
    port = int(_value(cfg, "production", "http_port"))
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=4):
            import urllib.request
            response = urllib.request.urlopen(f"http://127.0.0.1:{port}/web/login", timeout=8)
            report["odoo_http"] = response.status
            if response.status >= 400:
                raise DeploymentError(f"Odoo login route returned HTTP {response.status}.")
    except OSError as exc:
        raise DeploymentError(f"Odoo HTTP port {port} is not reachable; start target via BaoTa, then verify: {exc}") from exc
    report["odoo_runtime"] = "PASS"
    print(json.dumps(report, indent=2, sort_keys=True))
    print("VERIFY_RESULT=PASS")
    return 0


def rollback(cfg: configparser.ConfigParser, conf_path: Path, args: argparse.Namespace) -> int:
    facts = _validate_configuration(cfg, conf_path, applying=bool(args.apply))
    paths = facts["paths"]
    backup = Path(args.backup).resolve() if args.backup else _last_backup(cfg, conf_path)
    _require_admin(cfg, backup, *_test_write_paths(paths))
    manifest_path = backup / "manifest.json"
    if not manifest_path.is_file():
        raise DeploymentError(f"Backup manifest is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    _assert_script_rollback_supported(manifest)
    database = _value(cfg, "production", "database")
    if manifest.get("database") != database:
        raise DeploymentError("Selected backup belongs to another database; refusing rollback.")
    exists_now = _database_exists(cfg, paths["odoo_conf"], database)
    session_state = manifest.get("user_session") or {}
    session_current = _rootless_session_snapshot(cfg)
    if session_state:
        session_plan = {
            "user": session_state.get("user", _value(cfg, "production", "user")),
            "linger_before": session_state.get("linger", "unknown"),
            "linger_enabled_by_installer": session_state.get("linger_enabled_by_installer", False),
            "user_service_active_before": session_state.get("user_service_active", "unknown"),
            "user_service_started_by_installer": session_state.get("user_service_started_by_installer", False),
            "current_linger": session_current.get("linger"),
            "current_user_service_active": session_current.get("user_service_active"),
            "action": "restore only session changes recorded by this install; preserve pre-existing session state",
        }
    else:
        session_plan = {"action": "no user-session state recorded by this historical backup"}
    print(f"ROLLBACK PLAN: backup={backup}; config/source/Worker restore available; database existed before deployment={manifest.get('database_existed')}")
    _print_pairs("USER SESSION ROLLBACK PLAN", session_plan)
    if not args.apply:
        print("PLAN ONLY: no changes made. Use --apply after stopping the target through BaoTa.")
        return 0
    if _processes_for_config(paths["odoo_conf"]):
        raise DeploymentError("Target Odoo is running; stop it through BaoTa before rollback.")
    _confirm(f"ROLLBACK {database} {backup.name}")
    database_action = None
    if manifest.get("database_existed") and manifest.get("database_dump"):
        if not args.database:
            print("Database restore skipped. To restore its backup, rerun with --database and type the separate database confirmation.")
        else:
            _confirm(f"RESTORE DATABASE {database}")
            database_action = "restore"
    elif not manifest.get("database_existed") and exists_now:
        if not args.database:
            print("The database was created by the install and remains in place. To drop it, rerun with --database and type the separate database confirmation.")
        else:
            _confirm(f"DROP DATABASE {database}")
            database_action = "drop"
    original_conf = backup / "odoo.conf"
    _restore_file(original_conf, paths["odoo_conf"])
    original_nginx = backup / "nginx-site.conf"
    if original_nginx.is_file():
        _restore_file(original_nginx, paths["nginx_conf"])
    if (backup / "isolated-addons").exists():
        shutil.rmtree(paths["isolated_addons"], ignore_errors=True)
        _safe_copy_tree(backup / "isolated-addons", paths["isolated_addons"])
    elif not manifest.get("isolated_addons_existed"):
        shutil.rmtree(paths["isolated_addons"], ignore_errors=True)
    worker_image_rollback = _restore_worker_image(cfg, backup, manifest)
    print(worker_image_rollback)
    print(_restore_rootless_user_session(cfg, manifest))
    if database_action == "restore":
        dump = backup / manifest["database_dump"]
        if not dump.is_file():
            raise DeploymentError("Database dump is missing; configuration/source restored but database remains unchanged.")
        database_metadata = manifest.get("database_attributes") or _database_metadata(
            cfg, paths["odoo_conf"], database,
        )
        filestore_archive = backup / "filestore.tar.gz"
        if filestore_archive.is_file():
            filestore_root = paths["data_dir"] / "filestore"
            filestore_root.mkdir(parents=True, exist_ok=True)
            stage = filestore_root / (".bsa-restore-" + uuid.uuid4().hex[:12])
            restored_store = _extract_filestore_archive(filestore_archive, stage, database)
            target_store = filestore_root / database
            previous_store = stage / "previous-filestore"
            moved_previous = False
            try:
                if target_store.exists():
                    os.replace(target_store, previous_store)
                    moved_previous = True
                os.replace(restored_store, target_store)
                try:
                    _restore_database_snapshot(cfg, paths["odoo_conf"], database, dump, database_metadata)
                except Exception:
                    shutil.rmtree(target_store, ignore_errors=True)
                    if moved_previous and previous_store.exists():
                        os.replace(previous_store, target_store)
                    raise
                if previous_store.exists():
                    shutil.rmtree(previous_store, ignore_errors=True)
            finally:
                shutil.rmtree(stage, ignore_errors=True)
        else:
            if manifest.get("filestore_existed"):
                raise DeploymentError("The backup manifest says a Filestore existed, but its archive is missing.")
            _restore_database_snapshot(cfg, paths["odoo_conf"], database, dump, database_metadata)
            shutil.rmtree(paths["data_dir"] / "filestore" / database, ignore_errors=True)
    elif database_action == "drop":
        options = _config(paths["odoo_conf"])["options"]
        with _pg_environment(paths["odoo_conf"]) as pg_env:
            _run([shutil.which("dropdb") or "dropdb", "-h", options.get("db_host", "localhost"),
                  "-p", options.get("db_port", "5432"), "-U", options.get("db_user", ""),
                  "--maintenance-db", "postgres", "--if-exists", database],
                 env=pg_env, timeout=900)
    if "REQUIRES_REVIEW" in worker_image_rollback:
        print("ROLLBACK_RESULT=PARTIAL; Worker image restoration needs review (shared OS/Python dependencies retained; restart target via BaoTa)")
        return 2
    print("ROLLBACK_RESULT=PASS (shared OS/Python dependencies retained; restart target via BaoTa)")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BeeSmart Agent target-specific offline deployment tool")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("detect", "install", "verify", "rollback", "prepare"):
        child = sub.add_parser(name)
        child.add_argument("--config", default=None)
    install_parser = sub.choices["install"]
    install_parser.add_argument("--apply", action="store_true")
    install_parser.add_argument(
        "--upgrade", action="store_true",
        help="upgrade an installed module and update only package components whose versions or hashes changed",
    )
    install_parser.add_argument(
        "--skip-backup", action="store_true",
        help="skip the full application backup; requires --apply confirmation and external image-based recovery",
    )
    verify_parser = sub.choices["verify"]
    verify_parser.add_argument("--checksums-only", action="store_true")
    rollback_parser = sub.choices["rollback"]
    rollback_parser.add_argument("--apply", action="store_true")
    rollback_parser.add_argument("--database", action="store_true", help="also restore/drop database after separate confirmation")
    rollback_parser.add_argument("--backup", default=None)
    prepare_parser = sub.choices["prepare"]
    prepare_parser.add_argument("--build", action="store_true")
    prepare_parser.add_argument("--repack", action="store_true")
    prepare_parser.add_argument("--include-deployment-tools", action="store_true",
                                help="include the reviewed current installer/preflight tools while reusing identical Deb/Wheel/Worker artifacts")
    prepare_parser.add_argument("--base-package", default=None)
    prepare_parser.add_argument("--output", default=None)
    prepare_parser.add_argument("--source-dir", default=None)
    prepare_parser.add_argument("--requirements", default=None)
    prepare_parser.add_argument("--pip-python", default=None)
    prepare_parser.add_argument("--podman", default=None)
    prepare_parser.add_argument("--worker-user", default=None)
    prepare_parser.add_argument("--runtime-dir", default=None)
    prepare_parser.add_argument("--dbus-address", default=None)
    prepare_parser.add_argument("--base-image", default=None)
    prepare_parser.add_argument("--source-commit", default=None)
    prepare_parser.add_argument("--source-dirty-state", choices=("clean", "dirty"), default=None)
    prepare_parser.add_argument("--skip-system-debs", action="store_true")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    try:
        cfg, conf_path = _load_config(args.config)
        if args.command == "detect":
            return detect(cfg, conf_path)
        if args.command == "prepare":
            return prepare(cfg, conf_path, args)
        if args.command == "install":
            return install(cfg, conf_path, args)
        if args.command == "verify":
            return verify(cfg, conf_path, args)
        if args.command == "rollback":
            return rollback(cfg, conf_path, args)
        raise DeploymentError(f"Unknown action {args.command}.")
    except (DeploymentError, OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())



