import scarlett_py as m,meters,time
from gi.repository import GLib
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Meters')
app.register()
m.start(app)
x=app.mixer
assert x.snap[3]['Level Meter']
assert meters.dbfs(4095)==0 and -6.03<meters.dbfs(2048)<-6.01
for page in ['Mixer','Monitore','Pegel']:
    x.show(page)
    stamps=set()
    end=time.monotonic()+1.2
    while time.monotonic()<end:
        GLib.MainContext.default().iteration(False)
        stamps.add(x.meters.latest[0])
        time.sleep(.004)
    print(page,len(stamps),[(k,b.text.get_text()) for k,b in x.meters.bars])
    assert len(stamps)>10 and not x.changes()
    assert 'Analogue 3' in x.meters.latest[1]
x.win.close()
