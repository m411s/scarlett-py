"""GTK integration exercise with real layout, isolated preferences and fake writes."""
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch

tmp = TemporaryDirectory()
os.environ['XDG_CONFIG_HOME'] = tmp.name
import scarlett_py as api
import prefs
import quick
import listen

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
second = [next(k for k in original[1] if k.startswith(f'Line {i:02} (')) for i in (3,4)]
mutes = [listen.line(i) for i in (3,4)]
snapshot = (original[0], {**original[1], left: 104, right: 100, second[0]: 110, second[1]: 108, **dict.fromkeys(mutes, "off")}, *original[2:])
writes = []

def simulate(before, delta):
    global snapshot
    assert before == snapshot
    assert set(delta) <= set(quick.vol + second + mutes)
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
    m.show('Mixer')
    before = snapshot
    count = len(writes)
    def select(label):
        next(w for w in walk(m.body) if isinstance(w,api.G.Button) and w.get_label()==label).emit('clicked')
    select('3 + 4')
    assert second[0] in m.monitor_faders
    next(w for w in walk(m.body) if isinstance(w,api.G.CheckButton) and w.get_label()=='OUT 3 + 4 · Stereo').set_active(True)
    assert prefs.link_34 and not prefs.monitor_link and prefs.output_pair==2
    assert len(writes)==count
    assert [sig for sig,_ in m.meters.bars if sig.startswith('Analogue Output')]==['Analogue Output 03','Analogue Output 04']
    level = m.monitor_faders[tuple(second)][0]
    for target, expected in [(127,[127,125]), (0,[2,0]), (110,[110,108])]:
        level.set_value(target)
        assert quick.values(snapshot,second)==expected
    def press(label):
        strip, = [w for w in walk(m.body) if w.has_css_class('output') and w.has_css_class('strip')]
        button, = [w for w in walk(strip) if isinstance(w,api.G.Button) and w.get_label()==label]
        button.emit('clicked')
    press('S')
    assert m.modes[listen.SECOND]=={3:'S',4:'S'}
    press('M')
    assert listen.SECOND not in m.modes and all(snapshot[1][key]=='on' for key in mutes)
    press('M')
    select('1 + 2')
    assert left in m.monitor_faders and prefs.link_34 and prefs.output_pair==0
    assert snapshot==before and m.changes()==draft
    m.win.close()
assert original == api.read()
print('PASS linked and independent faders on all three pages, bounded levels, draft and settings')
