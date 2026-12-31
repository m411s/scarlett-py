"""One device per session. Opening a control window never changes ALSA."""
from gi.repository import Gtk as G
import listen
from contextlib import contextmanager
import fcntl
import prefs
from prefs import tr

def release(app):
    guard=getattr(app,'control_guard',None)
    if guard:
        guard.close()
        app.control_guard=None

@contextmanager
def transaction(app,owner=None):
    guard=getattr(app,'control_guard',None)
    if guard is None:
        directory=prefs.path.parent.parent/'scarlett-shared'
        directory.mkdir(parents=True,exist_ok=True)
        guard=(directory/'control.lock').open('a+')
        try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            guard.close()
            raise BlockingIOError(tr('Eine andere App schreibt gerade oder verwendet Mute/Solo.'))
        app.control_guard=guard
    try:yield
    finally:
        if not getattr(owner or getattr(app,'mixer',None),'modes',None):
            release(app)

def entry(dev):
    name=listen.filename(dev)
    return name.with_name('control-'+name.stem[len('listen-'):]+'.txt')

def automatic(dev):
    try:return entry(dev).read_text()=='true'
    except (OSError,ValueError):return False

def save(dev,on):
    file=entry(dev)
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp=file.with_suffix('.tmp')
    tmp.write_text('true' if on else 'false')
    tmp.replace(file)

def live(app,dev):
    return dev is not None and getattr(app,'live_dev',None)==dev

def require(app,dev):
    if not live(app,dev):
        raise PermissionError(tr('Nur lesen  /  Steuerung aktivieren'))

def close_volume(app):
    if getattr(app,'volume_win',None):app.volume_win.close()

def disable_controls(widget):
    # Keep meters, scrolling, navigation and local preferences available.
    if getattr(widget,'navigation',False):return
    if isinstance(widget,(G.Scale,G.SpinButton,G.Entry,G.Switch,G.DropDown,G.MenuButton,G.Button,G.CheckButton)):
        widget.set_sensitive(False)
        return
    child=widget.get_first_child()
    while child:
        disable_controls(child)
        child=child.get_next_sibling()

def switch(m):
    app=m.win.get_application()
    if live(app,m.snap[0]):
        if m.modes:
            m.notice.set_text(tr('Zuerst Mute und Solo aufheben.'))
            return
        close_volume(app)
        app.live_dev=None
        m.show(m.page)
        return
    if any(w.get_modal() for w in app.get_windows()):return
    dialog=G.Dialog(application=app,transient_for=m.win,modal=True,title=tr('Scarlett-Steuerung aktivieren?'))
    dialog.add_button(tr('Abbrechen'),G.ResponseType.CANCEL)
    dialog.add_button(tr('Live-Steuerung aktivieren'),G.ResponseType.OK)
    dialog.set_default_response(G.ResponseType.CANCEL)
    from sections import text
    box=dialog.get_content_area()
    for side in ['start','end','top','bottom']:getattr(box,'set_margin_'+side)(18)
    box.append(text('Nur eine Steuerung gleichzeitig verwenden. Zuerst die Monitorlautstärke reduzieren.'))
    snapshot=m.snap
    def response(d,r):
        d.destroy()
        if r!=G.ResponseType.OK:return
        try:
            if snapshot!=m.read_state() or snapshot!=m.snap:
                raise RuntimeError(tr('Gerätestand geändert. Bitte neu laden.'))
            app.live_dev=snapshot[0]
            m.show(m.page)
        except Exception as e:
            m.notice.set_text(str(e))
    dialog.connect('response',response)
    dialog.present()
