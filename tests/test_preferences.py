"""Exercise shared appearance without GTK, audio devices or user settings."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


def load_preferences():
    source = Path(__file__).resolve().parents[1] / 'src/prefs.py'
    spec = importlib.util.spec_from_file_location('prefs', source)
    prefs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prefs)
    return prefs


class Preferences(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, XDG_CONFIG_HOME=folder.name)
        env.start()
        self.addCleanup(env.stop)
        self.prefs = load_preferences()

    def test_local_by_default(self):
        p = self.prefs
        p.save('de', 'dark', linked=True)
        self.assertFalse(p.shared.exists())
        self.assertTrue(load_preferences().monitor_link)

    def test_shared_fields_and_local_monitor_link(self):
        p = self.prefs
        p.save('en', 'light', 'white', linked=True, share=True)
        self.assertEqual(json.loads(p.shared.read_text()),
                         dict(language='en', theme='light', scheme='scarlett', icon='white'))
        peer = load_preferences()
        p.save('en', 'light', colour='graphite')
        self.assertTrue(peer.pull())
        self.assertEqual(peer.scheme, 'graphite')
        self.assertTrue(load_preferences().monitor_link)
        p.shared.write_text('{"language":"de","theme":"dark","icon":"red","monitor_link":false}')
        self.assertTrue(p.pull())
        self.assertEqual(p.scheme, "scarlett")
        self.assertEqual((p.language, p.theme, p.icon), ('de', 'dark', 'red'))
        self.assertTrue(p.monitor_link)

    def test_invalid_shared_file_preserves_preferences(self):
        p = self.prefs
        p.save('en', 'dark', share=True)
        p.shared.write_text('{')
        self.assertFalse(p.pull())
        self.assertEqual(p.language, 'en')
