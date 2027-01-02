"""Exercise the desktop controls with an isolated profile and in-memory device."""
import os,tempfile
from unittest.mock import patch
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=tmp.name
import scarlett_py as api,quick,access,listen,pairs,watch
from gi.repository import Gtk as G,GLib

app=G.Application(application_id='io.github.m411s.ScarlettPy.Tests.Parity')
app.register()
original=api.read()
device,data,*rest=original
left,right=quick.vol
baseline={**data,left:110,right:106}
for i in range(1,5):baseline[listen.line(i)]='off'
raw=(device,baseline,*rest)
writes=[]

def write(before,delta):
    global raw
    assert before==raw
    writes.append(delta)
    raw=(device,{**raw[1],**delta},*rest)

def walk(widget):
    yield widget
    c=widget.get_first_child()
    while c:
        yield from walk(c)
        c=c.get_next_sibling()

def find(root,kind,label=None,style=None):
    return next(w for w in walk(root) if isinstance(w,kind) and
                (label is None or w.get_label()==label) and (style is None or w.has_css_class(style)))

def poll(value):
    watch.poll(app,lambda:value)
    while app.reading:GLib.MainContext.default().iteration(True)

with patch.object(api,'read',side_effect=lambda:raw),patch.object(api,'write',side_effect=write):
    api.start(app)
    m=app.mixer
    assert not find(m.body,G.Scale,style='fader').get_sensitive()
    try:quick.commit(app,api,raw,quick.vol,[1,1])
    except PermissionError:pass
    else:raise AssertionError('tray bypassed lock')
    quick.settings(app)
    app.settings_win.auto.set_active(True)
    assert access.automatic(device) and not access.live(app,device)
    app.settings_win.close()
    access.switch(m)
    next(w for w in app.get_windows() if isinstance(w,G.Dialog)).response(G.ResponseType.OK)
    assert find(m.body,G.Scale,style='fader').get_sensitive() and not writes
    card=next(w for w in walk(m.body) if w.has_css_class('strip') and any(isinstance(t,G.Label) and t.get_text()=='IN 3 + 4' for t in walk(w)))
    import prefs,json
    prefs.save('en','dark','white',share=True)
    assert json.loads(prefs.shared.read_text())==dict(language='en',theme='dark',scheme='scarlett',icon='white')
    prefs.shared.write_text(json.dumps(dict(language='de',theme='light',icon='red',monitor_link=True)))
    assert prefs.pull() and not prefs.monitor_link and prefs.theme=='light'
    prefs.save('de','system',share=False)
    entry=find(card,G.Entry)
    entry.set_text('-7,5')
    entry.emit('activate')
    assert raw[1]['Mix A Input 03']==145
    entry.set_text('0')
    entry.emit('activate')
    pan=find(card,G.Scale,style='pan')
    pan.set_value(16)
    assert raw[1]['Mix A Input 03']==144 and raw[1]['Mix B Input 04']==160
    m.show('Mixer')
    assert pairs.stereo(m,'AB',3)
    assert pairs.set_mode(m,'AB',1,False,source='PCM')
    assert not pairs.stereo(m,'AB',1,'PCM')
    assert pairs.set_mode(m,'AB',1,True,source='PCM')
    for page in ['Mixer','Monitore','Ausgänge']:
        m.show(page)
        master=next(w for w in walk(m.body) if isinstance(w,G.Scale) and w.get_adjustment().get_upper()==127 and w not in [v[0] for v in m.monitor_faders.values()])
        master.set_value(92)
        assert quick.values(raw,quick.vol)==[92,88]
        master.set_value(110)
        assert quick.values(raw,quick.vol)==[110,106]
    listen.toggle(m,listen.SECOND,[3],'S')
    assert [raw[1][listen.line(i)] for i in range(1,5)]==['off','off','off','on']
    from types import SimpleNamespace
    try:
        with access.transaction(SimpleNamespace()):raise AssertionError('missed isolation lock')
    except BlockingIOError:pass
    listen.master_mute(m)
    assert [raw[1][listen.line(i)] for i in range(1,5)]==['on','on','off','on']
    listen.clear(m)
    assert app.control_guard is None
    assert [raw[1][listen.line(i)] for i in range(1,5)]==['on','on','off','off']
    listen.master_mute(m)
    m.change('PCM 01','Off')
    draft=m.changes()
    count=len(writes)
    raw=(device,{**raw[1],left:99},*rest)
    poll(raw)
    assert m.d[left]==99 and m.changes()==draft and count==len(writes)
    m.show('Matrix')
    m.sends['Mixer Input 03'][0].set_value(135)
    assert not pairs.stereo(m,'AB',3) and m.changes()==draft
    listen.toggle(m,'AB',[5],'S')
    count=len(writes)
    raw=(device,{**raw[1],'Mix A Input 03':77},*rest)
    poll(raw)
    assert not m.nav.get_sensitive() and not app.live_dev and len(writes)==count
    m.reload_state()
    assert not find(m.body,G.Scale).get_sensitive()
    poll(None)
    assert not m.nav.get_sensitive()
    poll(raw)
    assert m.nav.get_sensitive() and not app.live_dev
    m.win.close()
assert api.read()==original
print('PASS lock, stereo balance, pairs, masters, isolated solo, preview, external changes and reconnect')
