"""Recover standalone installations before importing application modules."""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

JOURNAL = ".scarlett-update.json"
PREVIOUS = ".scarlett-previous.json"
TRIAL = "SCARLETT_PY_TRIAL"


@contextlib.contextmanager
def exclusive(root):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def atomic(path, content, mode=0o600):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / "file"
        with staged.open("wb") as out:
            out.write(content)
            os.fchmod(out.fileno(), mode)
            os.fsync(out.fileno())
        os.replace(staged, path)


def save(path, state):
    atomic(path, json.dumps(state).encode())


def validate(root, state):
    name = state["backup"]
    if not re.fullmatch(r"before-[0-9.]+-[a-zA-Z0-9_-]+", name):
        raise ValueError("Invalid backup name")
    backup = root / name
    if backup.is_symlink() or not backup.is_dir():
        raise ValueError("Missing backup")
    for file, digest in state["files"].items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+[.](py|svg)", file):
            raise ValueError("Invalid backup entry")
        if digest is not None:
            source = backup / file
            if source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
                raise ValueError("Invalid backup checksum")
    return backup


def rollback(root, state):
    backup = validate(root, state)
    for name, digest in state["files"].items():
        target = root / name
        if digest is None:
            target.unlink(missing_ok=True)
        else:
            src = backup / name
            if target.is_symlink() or not target.exists() or target.read_bytes() != src.read_bytes():
                atomic(target, src.read_bytes(), src.stat().st_mode & 0o777)
        if name.endswith(".py"):
            for cache in (root / "__pycache__").glob(name[:-3] + ".*.pyc"):
                cache.unlink(missing_ok=True)
    # The entry point may be from a version predating recovery.
    (root / PREVIOUS).unlink(missing_ok=True)
    (root / JOURNAL).unlink()


def install(root, stage, names, version):
    with exclusive(root):
        journal = root / JOURNAL
        if journal.exists():
            raise RuntimeError("An update is awaiting a restart")
        backup = Path(tempfile.mkdtemp(prefix="before-" + version + "-", dir=root))
        files = {}
        for name in sorted(names):
            source = root / name
            files[name] = None
            if source.exists():
                shutil.copy2(source, backup / name)
                files[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        state = dict(backup=backup.name, files=files, phase="installing")
        validate(root, state)
        save(journal, state)
        try:
            for name in sorted(names):
                os.replace(stage / name, root / name)
                if name.endswith(".py"):
                    for cache in (root / "__pycache__").glob(name[:-3] + ".*.pyc"):
                        cache.unlink(missing_ok=True)
            state["phase"] = "pending"
            save(journal, state)
        except Exception:
            rollback(root, state)
            raise
        return backup


def restore(root):
    with exclusive(root):
        journal = root / JOURNAL
        if journal.exists():
            raise RuntimeError("An update is awaiting a restart")
        state = json.loads((root / PREVIOUS).read_text())
        validate(root, state)
        state["phase"] = "restoring"
        save(journal, state)
        rollback(root, state)


def healthy(root):
    token = os.environ.pop(TRIAL, None)
    if token:
        journal = root / JOURNAL
        state = json.loads(journal.read_text())
        if state["backup"] != token or state["phase"] != "starting":
            raise RuntimeError("Unexpected update state")
        os.replace(journal, root / PREVIOUS)
    return False


def supervise(root, args, timeout=45):
    """Return True if the caller should exec the restored program."""
    journal = root / JOURNAL
    if not journal.exists():
        return False
    state = json.loads(journal.read_text())
    if state["phase"] == "starting" and os.getenv(TRIAL) == state["backup"]:
        return False
    child = None
    with exclusive(root):
        if not journal.exists():
            return False
        state = json.loads(journal.read_text())
        validate(root, state)
        if state["phase"] == "pending":
            state["phase"] = "starting"
            save(journal, state)
            try:
                child = subprocess.Popen(args, env=dict(os.environ, **{TRIAL: state["backup"]}))
            except OSError:
                pass
            deadline = time.monotonic() + timeout
            while child and child.poll() is None and journal.exists():
                if time.monotonic() >= deadline:
                    child.kill()
                    child.wait()
                    break
                time.sleep(0.05)
        if journal.exists():
            rollback(root, state)
            return True
    raise SystemExit(child.wait())
