import scarlett_py as m
from unittest.mock import patch
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Smoke')
app.register()
app.live_dev=m.device()
m.start(app)
x=app.mixer
print(x.notice.get_text())
x.show("Monitore")
print(x.summary.get_text(),x.keys)
s=x.snap
for p in x.pages:
    x.show(p)
    assert not x.changes()
x.show('Monitore')
x.change(x.keys[0],155)
assert x.changes()=={x.keys[0]:155}
x.confirm()
for w in app.get_windows():
    if w!=x.win:w.response(m.G.ResponseType.CANCEL)
with patch.object(m,'read',side_effect=[s,(s[0],{**s[1],**x.changes()},*s[2])]),patch.object(m,'alsa') as mock:
    m.write(s,x.changes())
    print(mock.call_args)
assert m.read()==s
print('OK')
