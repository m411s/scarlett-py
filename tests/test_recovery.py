"""Exercise standalone recovery with disposable files and child processes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import recovery


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / "stage"
        self.stage.mkdir()
        self.names = ["a.py", "new.py", "z.py"]
        for name in self.names:
            (self.stage / name).write_text("new")
            if name != "new.py":
                (self.root / name).write_text("old")
        (self.root / "settings.json").write_text("user")

    def install(self):
        return recovery.install(self.root, self.stage, self.names, "0.3.1")

    def assert_original(self):
        self.assertEqual((self.root / "a.py").read_text(), "old")
        self.assertEqual((self.root / "z.py").read_text(), "old")
        self.assertFalse((self.root / "new.py").exists())
        self.assertFalse((self.root / recovery.JOURNAL).exists())
        self.assertEqual((self.root / "settings.json").read_text(), "user")

    def test_killed_installer(self):
        code = """
import os, signal, sys, recovery
from pathlib import Path
root = Path(sys.argv[1])
replace = os.replace
def interrupt(src, dst):
    replace(src, dst)
    if dst.name == "new.py":
        os.kill(os.getpid(), signal.SIGKILL)
os.replace = interrupt
recovery.install(root, root / "stage", sys.argv[2:], "0.3.1")
"""
        result = subprocess.run([sys.executable, "-c", code, self.root, *self.names], cwd=SRC)
        self.assertEqual(result.returncode, -9)
        self.assertTrue(recovery.supervise(self.root, ["never-run"]))
        self.assert_original()

    def test_early_exit(self):
        self.install()
        self.assertTrue(recovery.supervise(self.root, [sys.executable, "-c", "exit(1)"]))
        self.assert_original()

    def test_timeout(self):
        self.install()
        self.assertTrue(recovery.supervise(self.root, [sys.executable, "-c", "import time;time.sleep(10)"], 0.1))
        self.assert_original()

    def test_interrupted_restore_retries(self):
        self.install()
        journal = self.root / recovery.JOURNAL
        state = json.loads(journal.read_text())
        state["phase"] = "starting"
        recovery.save(journal, state)
        with patch.object(recovery, "atomic", side_effect=OSError("write error")):
            with self.assertRaises(OSError):
                recovery.supervise(self.root, [])
        self.assertTrue(recovery.supervise(self.root, []))
        self.assert_original()

    def test_confirm_then_manual_restore(self):
        backup = self.install()
        state = json.loads((self.root / recovery.JOURNAL).read_text())
        state["phase"] = "starting"
        recovery.save(self.root / recovery.JOURNAL, state)
        with patch.dict(os.environ, {recovery.TRIAL: backup.name}):
            recovery.healthy(self.root)
        self.assertFalse(recovery.supervise(self.root, []))
        (backup / "a.py").write_text("corrupt")
        with self.assertRaises(ValueError):
            recovery.restore(self.root)
        self.assertEqual((self.root / "a.py").read_text(), "new")
        (backup / "a.py").write_text("old")
        recovery.restore(self.root)
        self.assert_original()
