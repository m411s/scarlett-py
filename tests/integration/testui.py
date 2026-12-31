import scarlett_py as m,pairs
from gi.repository import GLib
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Ui')
app.register()
app.live_dev=m.device()
from tempfile import TemporaryDirectory
from pathlib import Path
import listen
tmp=TemporaryDirectory()
listen.filename=lambda dev:Path(tmp.name)/'state'
writes=[]
def simulate(snap,delta):
    assert not any(k.startswith('Mixer Input') for k in delta)
    writes.append(delta)
m.write=simulate
m.start(app)
x=app.mixer
def walk(w):
    yield w
    c=w.get_first_child()
    while c:
        yield from walk(c)
        c=c.get_next_sibling()
def spin():
    loop=GLib.MainLoop()
    GLib.timeout_add(190,loop.quit)
    loop.run()
def widgets(kind):
    return [w for w in walk(x.body) if isinstance(w,kind)]
spin()
menu=next(w for w in widgets(m.G.MenuButton) if w.get_label() in ('Kanäle','Channels'))
menu.popup()
spin()
checks={w.get_label():w for w in walk(menu.get_popover()) if w.has_css_class('pair')}
for a,b in [(True,True),(True,False),(False,False),(False,True)]:
    checks['1–2' if a else '1'].emit('clicked')
    checks['3–4' if b else '3'].emit('clicked')
    spin()
    assert [pairs.stereo(x,'AB',k) for k in (1,3)]==[a,b]
    assert len(x.meters.bars)==8
    assert len(widgets(m.G.DropDown))==2 and len(widgets(m.G.Switch))==2
    print(a,b,[(w.get_width(),w.get_height()) for w in walk(x.body) if w.has_css_class('strip')],[(w.get_width(),w.get_height()) for w in widgets(m.G.ScrolledWindow)])
    for i in (0,1):
        for w,key,get,setval in [(widgets(m.G.DropDown)[i],'Level','get_selected','set_selected'),(widgets(m.G.Switch)[i],'Pad','get_active','set_active')]:
            before=x.d.copy()
            v=getattr(w,get)()
            getattr(w,setval)(1-int(v))
            assert [k for k in before if before[k]!=x.d[k]]==[f'Line In {i+1} {key}']
            assert not x.changes() and not x.apply.get_visible()
            assert writes[-1]=={f'Line In {i+1} {key}':x.d[f'Line In {i+1} {key}']}
            getattr(w,setval)(v)
menu.popdown()
x.change('PCM 01','Off')
pairs.set_mode(x,'AB',1,True)
assert x.changes()=={'PCM 01':'Off'} and 'PCM 01' not in writes[-1]
x.change('Mixer Input 05','Off')
count=len(writes)
assert not pairs.set_mode(x,'AB',1,False) and count==len(writes)
pad=widgets(m.G.Switch)[0]
pad.set_active(not pad.get_active())
assert list(writes[-1])==['Line In 1 Pad']
assert x.changes()=={'PCM 01':'Off','Mixer Input 05':'Off'}
x.load()
assert m.read()==x.snap
print('PASS')
x.win.close()
