"""Build the standalone Linux GTK distribution without user settings or caches."""
import hashlib
import os
from pathlib import Path
import sys
import zipfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from updates import VERSION, version

version(VERSION)
if os.environ.get("GITHUB_REF_TYPE") == "tag" and os.environ["GITHUB_REF_NAME"] != "v" + VERSION:
    raise SystemExit("Release tag must match src/updates.py")
out = root / "dist"
out.mkdir(exist_ok=True)
name = f"scarlett-py-{VERSION}-linux"
archive = out / (name + ".zip")
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
    for doc in ("README.md", "LICENSE", "docs/mixer.png"):
        bundle.write(root / doc, f"{name}/{doc}")
    for source in sorted((root / "src").iterdir()):
        if source.suffix in (".py", ".svg") and source.is_file() and not source.is_symlink():
            bundle.write(source, f"{name}/src/{source.name}")
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(out / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n")
print(archive)
