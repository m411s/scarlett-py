"""Refresh ALSA controls away from the GTK thread. Ignore stale reads."""
from threading import Thread
from gi.repository import GLib
import access,quick
from prefs import tr

def poll(app,read):
    if getattr(app,'reading',False):return True
    m=getattr(app,'mixer',None)
    before=getattr(m,'snap',None)
    app.reading=True
    def worker():
        try:result=read()
        except Exception:result=None
        GLib.idle_add(finish,result)
    def finish(result):
        app.reading=False
        if m is not getattr(app,'mixer',None) or before is not getattr(m,'snap',None):return
        if result is None or (before and result[0]!=before[0]) or (getattr(app,'live_dev',None) and app.live_dev!=result[0]):
            app.live_dev=None
            access.release(app)
            access.close_volume(app)
            quick.notify(app,'unknown')
            if result and m and not m.changes():
                m.load()
                return
            if m and m.nav.get_sensitive():
                m.nav.set_sensitive(False)
                m.body.set_sensitive(False)
                m.apply.set_sensitive(False)
                m.lock.set_sensitive(False)
                m.reload.set_sensitive(True)
                m.clear.set_sensitive(False)
                m.status.set_text('Offline')
                m.notice.set_text(tr('USB-Verbindung geändert'))
            return
        if m and (not before or not m.nav.get_sensitive()):
            if m.status.get_text()=='Offline' and (not before or not m.changes()):
                m.load()
            return
        if getattr(app,'last_observed',None)!=result:
            quick.publish(app,result)
            app.last_observed=result
        if not m:
            if getattr(app,'volume_win',None) and getattr(app,'volume_seen',None)!=result:
                app.volume_win.sync_volume(result)
                app.volume_seen=result
            return
        if result==before:return
        adopt(m,result)
    Thread(target=worker,daemon=True).start()
    return True

def adopt(m,result):
    app=m.win.get_application()
    draft=m.changes()
    changed={k for k,v in result[1].items() if m.snap[1].get(k)!=v}
    simple=all(k.startswith('Line ') or k=='Sync Status' for k in changed)
    if m.modes and (not simple or (any(k.endswith(' Mute') for k in changed) and any('S' in m.modes.get(bus,{}).values() for bus in ('OUT','OUT34')))):
        app.live_dev=None
        access.close_volume(app)
        m.nav.set_sensitive(False)
        m.body.set_sensitive(False)
        m.apply.set_sensitive(False)
        m.lock.set_sensitive(False)
        quick.publish(app,result)
        m.reload.set_sensitive(True)
        m.clear.set_sensitive(False)
        m.status.set_text(tr('Nur lesen'))
        m.notice.set_text(tr('Externe Änderung bei Mute/Solo. Pegel prüfen und neu laden.'))
        return
    if simple:
        m.base.update({k:result[1][k] for k in changed})
        m.d={**m.base,**draft}
    else:
        m.links.clear()
        m.base=result[1].copy()
        m.d=m.base.copy()
    m.snap=result
    volume=getattr(app,'volume_win',None)
    if volume:volume.sync_volume(result)
    m.show(m.page)
    m.notice.set_text(tr('Externe Einstellungen geladen. Vorschau verworfen.' if draft and not simple else 'Externe Einstellungen geladen.'))
