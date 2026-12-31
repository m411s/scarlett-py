import scarlett_py as m,pairs
from itertools import product
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Pairs')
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
s=x.snap
for bus in ['AB','CD','EF','GH','IJ']:
    x.bus=bus
    for a,b in product((True,False),repeat=2):
        x.load()
        x.show('Mixer')
        for first,want in [(1,a),(3,b)]:
            before=x.d.copy()
            buttons=pairs.controls(x,bus)
            groups=[child for child in buttons if child.has_css_class('linked')]
            assert len(groups)==2
            box=groups[(first-1)//2]
            (box.get_last_child() if want else box.get_first_child()).emit('clicked')
            assert not x.changes() and not x.apply.get_visible()
            k=pairs.keys(x.d,bus,first)
            assert all(x.d[t]==v for t,v in before.items() if t not in k)
            assert [x.d[t] for t in k]==([160,0,0,160] if want else [160]*4)
        assert [pairs.stereo(x,bus,i) for i in (1,3)]==[a,b]
        assert len(x.meters.bars)==8
x.bus='AB'
x.load()
assert not x.changes() and m.read()==s
print('PASS 20 combinations')
x.win.close()
