"""Exercise the public release format with local fixtures and no hardware."""
import hashlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import updates

PREFIX = "scarlett-py-99.10.0-linux"
FILES = ("scarlett_py.py", "indicator.py", "quick.py", "updates.py", "prefs.py", "recovery.py")


def bundle(*extra):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name in FILES + extra:
            z.writestr(f"{PREFIX}/src/{name}", b"VERSION = '99.10.0'")
    return data.getvalue()


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in FILES:
            (self.root / name).write_text("old")
        self.release = dict(tag_name="v99.10.0", draft=False, prerelease=False,
                            assets=[dict(name=PREFIX + ".zip"), dict(name="SHA256SUMS.txt")])

    def test_version(self):
        self.assertLess(updates.version("0.3.9"), updates.version("0.3.10"))
        self.assertFalse(updates.newer(dict(tag_name="v" + updates.VERSION)))
        for invalid in ("0.1", "../0.1.2", "2.0.0-beta", "01.0.0"):
            with self.assertRaises(ValueError):
                updates.version(invalid)

    def test_verified_install_preserves_settings_and_previous_version(self):
        data = bundle()
        sums = (hashlib.sha256(data).hexdigest() + "  " + PREFIX + ".zip\n").encode()
        prefs = self.root / "settings.json"
        prefs.write_bytes(b"untouched")
        with patch.object(updates, "fetch", side_effect=[sums, data]):
            updates.install(self.release, self.root)
        self.assertEqual(prefs.read_bytes(), b"untouched")
        self.assertIn("99.10.0", (self.root / FILES[0]).read_text())
        self.assertEqual(next(self.root.glob("before-*/quick.py")).read_text(), "old")

    def test_corruption_and_traversal_are_rejected(self):
        with patch.object(updates, "fetch", side_effect=[b"invalid", bundle()]):
            with self.assertRaises(ValueError):
                updates.install(self.release, self.root)
        with self.assertRaises(ValueError):
            updates.replace_sources(bundle("../unsafe.py"), PREFIX, self.root)
        self.assertEqual((self.root / FILES[0]).read_text(), "old")

    def test_restore_after_partial_install(self):
        replace = os.replace

        def interrupt(src, dst):
            if dst.name == "quick.py":
                raise OSError("simulated failure")
            replace(src, dst)

        with patch.object(os, "replace", side_effect=interrupt):
            with self.assertRaises(OSError):
                updates.replace_sources(bundle(), PREFIX, self.root)
        for name in FILES:
            self.assertEqual((self.root / name).read_text(), "old")
