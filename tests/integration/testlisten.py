from pathlib import Path
from tempfile import TemporaryDirectory
import scarlett_py as m,listen
from unittest.mock import patch
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Listen')
app.register()
app.live_dev=m.device()
def walk(w):
    yield w
    c=w.get_first_child()
    while c:
        yield from walk(c)
        c=c.get_next_sibling()
s=m.read()
raw=[s]
def simulate(snap,delta):
    assert snap==raw[0]
    raw[0]=(s[0],{**snap[1],**delta},*s[2:])
with TemporaryDirectory() as folder,patch.object(listen,'filename',return_value=Path(folder)/'state.json'),patch.object(m,'write',side_effect=simulate),patch.object(m,'read',side_effect=lambda:raw[0]):
    m.start(app)
    x=app.mixer
    def click(channel,mode):
        card=next(c for c in walk(x.body) if c.has_css_class('strip') and any(isinstance(l,m.G.Label) and l.get_text()==channel for l in walk(c)))
        b=next(w for w in walk(card) if w.has_css_class('ms') and w.get_label()==mode)
        b.emit('clicked')
        assert raw[0]==x.snap
    key='Mix A Input 05'
    x.change(key,122)
    click('IN 1','M')
    assert raw[0][1][key]==0 and x.changes()=={key:122}
    click('IN 3 + 4','S')
    assert raw[0][1]['Mix A Input 01']==0
    click('USB 1 + 2','S')
    assert raw[0][1]['Mix A Input 01']==160
    click('IN 3 + 4','S')
    click('USB 1 + 2','S')
    assert raw[0][1][key]==0
    x.load()
    assert x.d[key]==160
    click('IN 1','S')
    assert raw[0][1][key]==160
    click('IN 1','S')
    assert raw[0]==s
    click('OUT 1','S')
    assert raw[0][1]['Line 02 Mute']=='on'
    click('OUT 1','S')
    click('OUT 2','M')
    click('OUT 2','M')
    assert raw[0]==s
    import prefs
    prefs.monitor_link=True
    x.show('Mixer')
    output=next(c for c in walk(x.body) if c.has_css_class('output') and c.has_css_class('strip'))
    assert [b.get_label() for b in walk(output) if b.has_css_class('ms')]==['M','S']
    click('OUT 1 + 2','M')
    assert all(raw[0][1][listen.line(i)]=='on' for i in (1,2))
    click('OUT 1 + 2','M')
    assert raw[0]==s
    click('OUT 1 + 2','S')
    assert x.modes[listen.OUTPUT]=={1:'S',2:'S'}
    click('OUT 1 + 2','S')
    assert listen.OUTPUT not in x.modes and raw[0]==s
    click('IN 3 + 4','M')
    assert raw[0][1]['Mix B Input 04']==raw[0][1]['Mix A Input 03']==0
    x.load()
    click('IN 3 + 4','M')
    assert raw[0]==s
    x.win.close()
assert m.read()==s
print('PASS')
