import tempfile,os
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=tmp.name
import scarlett_py as m,quick as q,prefs
from unittest.mock import patch
from gi.repository import GLib
app=m.G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Quick')
app.register()
app.live_dev=m.device()
m.start(app)
x=app.mixer
s=m.read()
def spin():
    loop=GLib.MainLoop()
    GLib.timeout_add(200,loop.quit)
    loop.run()
spin()
for lang,t in [(1,2),(0,1),(1,0)]:
    q.settings(app)
    w=app.settings_win
    w.languages[lang].set_active(True)
    w.schemes[t%2].set_active(True)
    assert prefs.scheme==['scarlett','graphite'][t%2]
    assert w.has_css_class('graphite')==bool(t%2)
    w.themes[t].set_active(True)
    w.login.set_active(t==2)
    w.icons[t].set_active(True)
    prefs.load()
    assert app.settings_win is w and w.get_visible()
    assert w.get_title()==('Settings' if lang else 'Einstellungen')
    assert prefs.language==['de','en'][lang]
    assert prefs.theme==['system','dark','light'][t]
    assert prefs.icon==['red','white','speaker'][t]
    assert w.themes[t].get_active() and w.icons[t].get_active()
    assert q.login.entry.exists()==(t==2)
    spin()
    assert (x.status.get_color().red<.45)==(t==2) if t else True
    print(x.apply.get_color().to_string(),x.status.get_color().to_string(),x.apply.get_label(),prefs.theme,m.G.Settings.get_default().get_property('gtk-theme-name'))
    assert x.apply.get_label()==('Apply' if lang else 'Übernehmen')
    for page in x.pages:x.show(page)
    assert not x.changes()
import updates
with patch.object(updates,'latest',return_value=dict(tag_name='v99.0.0',body='Notes')):
    app.updates.check()
    spin()
    assert app.updates.message=='Update verfügbar'
    assert x.settings.get_label()=='Update available'
    auto=w.update_panel.get_first_child().get_next_sibling().get_next_sibling()
    auto.set_active(False)
    assert not app.updates.automatic and app.updates.timer is None
    assert app.updates.path.read_bytes()==b'off'
w.close()
spin()
with patch.object(prefs,'save',side_effect=OSError('read only')) as save:
    q.settings(app)
    w=app.settings_win
    save.assert_not_called()
    assert w.languages[1].get_active() and w.themes[0].get_active() and w.icons[0].get_active()
    w.themes[1].set_active(True)
    save.assert_called_once()
    assert w.themes[0].get_active()
with patch.object(q.login,'autostart',side_effect=OSError('read only')) as login:
    w.login.set_active(True)
    login.assert_called_once()
    assert not w.login.get_active()
w.close()
assert q.levels([124,120],100)==[100,96]
fake=[s]
def write(snap,delta):
    assert set(delta)<=set(q.mute+q.vol)
    fake[0]=(s[0],{**snap[1],**delta},*s[2:])
with patch.object(m,'read',side_effect=lambda:fake[0]),patch.object(m,'write',side_effect=write):
    q.action(app,m)
    b=app.volume_win.get_child()
    b.get_first_child().get_next_sibling().set_value(88)
    spin()
    assert q.values(fake[0],q.vol)==[88,88]
    q.action(app,m,True)
    assert q.values(fake[0],q.mute)==['on','on']
    q.action(app,m,True)
    assert q.values(fake[0],q.mute)==['off','off']
    app.volume_win.close()
assert m.read()==s
print('PASS')
x.win.close()
