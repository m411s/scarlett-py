import scarlett_py as m
from gi.repository import GLib
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Desk')
app.register()
app.live_dev=m.device()
m.start(app)
x=app.mixer
def walk(w):
    yield w
    c=w.get_first_child()
    while c:
        yield from walk(c)
        c=c.get_next_sibling()
loop=GLib.MainLoop()
GLib.timeout_add(550,loop.quit)
loop.run()
print('size',x.win.get_width(),x.win.get_height(),[(k,b.area.get_height()) for k,b in x.meters.bars])
assert x.page=='Mixer' and not x.changes()
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import listen,quick
original=x.snap
raw=[original]
writes=[]
def fake(snap,delta):
    assert snap==raw[0]
    writes.append(delta)
    raw[0]=(snap[0],{**snap[1],**delta},*snap[2:])
def card(name):
    return next(w for w in walk(x.body) if w.has_css_class('strip') and any(isinstance(l,m.G.Label) and l.get_text()==name for l in walk(w)))
def control(name,style):
    return next(w for w in walk(card(name)) if w.has_css_class(style))
with TemporaryDirectory() as tmp,patch.object(listen,'filename',return_value=Path(tmp)/'state'),patch.object(m,'write',side_effect=fake):
    pending_pad = 'off' if original[1]['Line In 1 Pad']=='on' else 'on'
    x.change('Line In 1 Pad',pending_pad)
    control('IN 3 + 4','fader').set_value(147)
    assert writes[-1]=={'Mix A Input 03':147,'Mix B Input 04':147}
    assert x.changes()=={'Line In 1 Pad':pending_pad}
    pan=control('IN 1','pan')
    for position,expected in [(-184,[160,0]),(184,[0,160]),(0,[160,160]),(-40,[160,120])]:
        pan.set_value(position)
        assert [raw[0][1][f'Mix {b} Input 05'] for b in 'AB']==expected
    assert list(writes[1])==['Mix B Input 05']
    assert list(writes[2])==['Mix A Input 05','Mix B Input 05']
    control('IN 1','fader').set_value(133)
    assert raw[0][1]['Mix B Input 05']==93
    listen.toggle(x,'AB',[5],'M')
    control('IN 1','fader').set_value(120)
    assert raw[0][1]['Mix A Input 05']==0
    listen.toggle(x,'AB',[5],'M')
    assert raw[0][1]['Mix A Input 05']==120
    listen.toggle(x,'AB',[5],'S')
    control('IN 3 + 4','fader').set_value(130)
    assert raw[0][1]['Mix B Input 04']==0
    listen.toggle(x,'AB',[5],'S')
    assert raw[0][1]['Mix B Input 04']==130
    control('OUT 1','fader').set_value(111)
    assert writes[-1]=={quick.vol[0]:111}
    for bus in ['AB','CD','EF','GH','IJ']:
        x.bus=bus
        x.show('Mixer')
    for page in ['Monitore','Matrix','Ausgänge']:
        x.show(page)
        w=next(w for w in walk(x.body) if isinstance(w,m.G.Scale))
        w.set_value(90)
        assert 90 in writes[-1].values()
    assert x.changes()=={'Line In 1 Pad':pending_pad}
    assert raw[0][1]['Line In 1 Pad']==original[1]['Line In 1 Pad']
assert original==m.read()
print('PASS simulated writes',len(writes))
x.win.close()
