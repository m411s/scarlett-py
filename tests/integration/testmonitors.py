"""GTK integration exercise with real layout, isolated preferences and fake writes."""
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

tmp = TemporaryDirectory()
os.environ['XDG_CONFIG_HOME'] = tmp.name
import scarlett_py as api
import prefs
import quick

def walk(widget):
    yield widget
    child = widget.get_first_child()
    while child:
        yield from walk(child)
        child = child.get_next_sibling()

app = api.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Monitors')
app.register()
app.live_dev=api.device()
original = api.read()
left, right = quick.vol
snapshot = (original[0], {**original[1], left: 104, right: 100}, *original[2:])
writes = []

def simulate(before, delta):
    global snapshot
    assert before == snapshot
    assert set(delta) <= set(quick.vol)
    writes.append(delta)
    snapshot = (before[0], {**before[1], **delta}, *before[2:])

with patch.object(api, 'read', side_effect=lambda: snapshot), patch.object(api, 'write', side_effect=simulate):
    api.start(app)
    m = app.mixer
    m.change('PCM 01', 'Off' if m.d['PCM 01'] != 'Off' else 'Analogue 1')
    draft = m.changes()
    for page in ('Mixer', 'Monitore', 'Ausgänge'):
        m.show(page)
        box = next(w for w in walk(m.body) if isinstance(w, api.G.CheckButton) and w.get_label()=='OUT 1 + 2 · Stereo')
        count = len(writes)
        box.set_active(True)
        assert len(writes) == count
        prefs.save('en', 'dark')
        assert prefs.monitor_link
        scales = [w for w in walk(m.body) if isinstance(w,api.G.Scale)
                  and w.get_adjustment().get_upper()==127]
        assert len(scales)==(3 if page=='Ausgänge' else 1)
        level = scales[0]
        if page=='Mixer':
            assert level.get_orientation()==api.G.Orientation.VERTICAL
            assert [sig for sig,_ in m.meters.bars if sig.startswith('Analogue Output')]==['Analogue Output 01','Analogue Output 02']
            assert sum(w.has_css_class('output') and w.has_css_class('strip') for w in walk(m.body))==1
        for target, expected in [(94,[94,90]), (124,[124,120]), (127,[127,123]), (0,[4,0]), (104,[104,100])]:
            level.set_value(target)
            assert level.get_value()==max(expected)
            assert quick.values(snapshot, quick.vol) == expected
            assert m.changes() == draft
        assert len(writes) == count + 5
        box = next(w for w in walk(m.body) if isinstance(w, api.G.CheckButton) and w.get_label()=='OUT 1 + 2 · Stereo')
        box.set_active(False)
        assert len(writes)==count+5
        l = m.monitor_faders[left][0]
        r = m.monitor_faders[right][0]
        r.set_value(98)
        assert writes[-1] == {right:98} and l.get_value() == 104
        r.set_value(100)
    m.win.close()
assert original == api.read()
print('PASS linked and independent faders on all three pages, bounded levels, draft and settings')
