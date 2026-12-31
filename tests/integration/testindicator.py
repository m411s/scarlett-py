"""Exercise the tray protocol without registering an active tray icon."""
import gi,runpy
from unittest.mock import patch
gi.require_version('Gtk','3.0')
gi.require_version('AyatanaAppIndicator3','0.1')
from gi.repository import Gtk,AyatanaAppIndicator3 as AI
with patch.object(Gtk,'main'),patch.object(AI.Indicator,'set_status'):
    state=runpy.run_path('indicator.py')
    update=state['update']
    update('on -25 -27')
    assert state['mute'].get_active()
    assert 'L -25' in state['volume'].get_label()
    update('mixed locked')
    assert state['mute'].get_inconsistent()
    update('off -12 -14')
    assert not state['mute'].get_active() and not state['mute'].get_inconsistent()
print('PASS tray level, mixed and muted states')
