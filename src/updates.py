"""Stable GitHub releases for a standalone scarlett-py installation."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

VERSION = "0.3.0"
ROOT = Path(__file__).resolve().parent
API = "https://api.github.com/repos/m411s/scarlett-py/releases/latest"
DOWNLOAD = "https://github.com/m411s/scarlett-py/releases/download"
MAX = 16 * 1024 * 1024


def version(value):
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", value, re.ASCII):
        raise ValueError("Invalid release version")
    return tuple(map(int, value.split(".")))


def fetch(url, limit):
    request = Request(url, headers={"User-Agent": "scarlett-py/" + VERSION})
    with urlopen(request, timeout=25) as response:
        if not response.url.startswith("https://"):
            raise ValueError("HTTPS required")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Release file too large")
    return data


def latest():
    try:
        release = json.loads(fetch(API, 2 * 1024 * 1024))
    except HTTPError as error:
        if error.code == 404:
            return None
        raise
    if release["draft"] or release["prerelease"] or not release["tag_name"].startswith("v"):
        raise ValueError("Stable releases only")
    version(release["tag_name"][1:])
    return release


def newer(release):
    return bool(release and version(release["tag_name"][1:]) > version(VERSION))


def asset(release, name, limit):
    item = next((a for a in release["assets"] if a["name"] == name), None)
    if not item:
        raise ValueError("Missing " + name)
    data = fetch(f"{DOWNLOAD}/{release['tag_name']}/{name}", limit)
    if item.get("digest") and item["digest"] != "sha256:" + hashlib.sha256(data).hexdigest():
        raise ValueError("GitHub digest mismatch")
    return data


def install(release, root=ROOT):
    if not newer(release) or release["draft"] or release["prerelease"]:
        raise ValueError("Expected a newer stable release")
    if (root / ".git").exists() or (root.parent / ".git").exists():
        raise ValueError("Git checkout: use git pull")
    prefix = "scarlett-py-" + release["tag_name"][1:] + "-linux"
    name = prefix + ".zip"
    sums = asset(release, "SHA256SUMS.txt", 128 * 1024).decode().splitlines()
    data = asset(release, name, MAX)
    expected = [line.split("  ")[0] for line in sums if line.endswith("  " + name)]
    if expected != [hashlib.sha256(data).hexdigest()]:
        raise ValueError("SHA-256 mismatch")
    replace_sources(data, prefix, root)


def replace_sources(data, prefix, root):
    """Stage only application modules, preserve unrelated files and roll back on failure."""
    with tempfile.TemporaryDirectory(dir=root) as tmp, zipfile.ZipFile(io.BytesIO(data)) as archive:
        stage = Path(tmp)
        total = 0
        names = set()
        for entry in archive.infolist():
            if not entry.filename.startswith(prefix + "/src/"):
                continue
            name = entry.filename[len(prefix + "/src/"):]
            total += entry.file_size
            if (total > MAX or not re.fullmatch(r"[a-zA-Z0-9_-]+\.(py|svg)", name)
                    or name in names or (root / name).is_symlink()):
                raise ValueError("Invalid application file")
            content = archive.read(entry)
            if name.endswith(".py"):
                compile(content, name, "exec")
            (stage / name).write_bytes(content)
            names.add(name)
        if not {"scarlett_py.py", "indicator.py", "updates.py", "prefs.py", "quick.py"} <= names:
            raise ValueError("Incomplete release")
        (stage / "scarlett_py.py").chmod(0o755)
        backup = Path(tempfile.mkdtemp(prefix="before-" + VERSION + "-", dir=root))
        for name in names:
            if (root / name).exists():
                shutil.copy2(root / name, backup / name)
        changed = []
        try:
            for name in sorted(names):
                os.replace(stage / name, root / name)
                changed.append(name)
        except Exception:
            for name in reversed(changed):
                if (backup / name).exists():
                    shutil.copy2(backup / name, root / name)
                else:
                    (root / name).unlink()
            raise
        return backup
