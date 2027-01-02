"""GTK 3 AppIndicator companion for the GTK 4 mixer."""
import os,sys,prefs
from prefs import tr
import gi
gi.require_version('Gtk','3.0')
gi.require_version('AyatanaAppIndicator3','0.1')
from gi.repository import Gtk,GLib,Gdk,AyatanaAppIndicator3 as AI

from login import root,entry,autostart

if '--enable' in sys.argv:
    autostart(True)
    sys.exit()

indicator=AI.Indicator.new('scarlett-py',str(root/'scarlett-py-tray.svg'),AI.IndicatorCategory.HARDWARE)
indicator.set_title('scarlett-py')
menu=Gtk.Menu()
labels={}
def command(label,key):
    item=Gtk.MenuItem(label=tr(label))
    labels[item]=label
    item.connect('activate',lambda *_:print(key,flush=True))
    menu.append(item)
    return item
open_item=command('scarlett-py öffnen','open')
command('Fenster ausblenden','hide')
menu.append(Gtk.SeparatorMenuItem())
volume=command('Monitorlautstärke','volume')
mute=Gtk.CheckMenuItem(label=tr('Monitore stummschalten'))
labels[mute]='Monitore stummschalten'
menu.append(mute)
mute_id=mute.connect('toggled',lambda *_:print('mute',flush=True))
def receive(*_):
    line=os.read(0,4096).decode().strip()
    if not line:return shutdown()
    for message in line.splitlines():update(message)
    return True
status='unknown'
gain=[]
def render():
    if prefs.icon=='speaker':
        name='audio-volume-muted-symbolic' if status=='on' else 'audio-volume-high-symbolic'
    else:
        name=str(root/('scarlett-py-white.svg' if prefs.icon=='white' else 'scarlett-py-tray.svg'))
    indicator.set_icon_full(name,'scarlett-py')
def update(line):
    global status,gain
    if line in ("update-yes","update-no"):
        labels[updates_item]="Update verfügbar" if line=="update-yes" else "Nach Updates suchen"
        updates_item.set_label(tr(labels[updates_item]))
        return True
    if line=="refresh":
        prefs.load()
        prefs.pull()
        with toggle.handler_block(toggle_id):toggle.set_active(entry.exists())
        for item,key in labels.items():item.set_label(tr(key))
    else:
        status,*gain=line.split()
        with mute.handler_block(mute_id):
            mute.set_inconsistent(status in ('unknown','mixed'))
            mute.set_active(status=='on')
    label=f'L {gain[0]}   R {gain[1]} dB' if len(gain)==2 else tr('Nur lesen') if gain else '—'
    volume.set_label(tr('Monitorlautstärke')+'   '+label)
    mute.set_label(tr('Monitore stummschalten')+(' · '+tr('Teilweise') if status=='mixed' else ''))
    render()
    return True

menu.append(Gtk.SeparatorMenuItem())
command('Einstellungen','settings')
updates_item=command('Nach Updates suchen','updates')
toggle=Gtk.CheckMenuItem(label=tr('Bei Anmeldung starten'))
labels[toggle]='Bei Anmeldung starten'
toggle.set_active(entry.exists())
def change(item):
    try:autostart(item.get_active())
    except OSError as e:
        item.set_active(entry.exists())
        print(e,file=sys.stderr)
toggle_id=toggle.connect('toggled',change)
menu.append(toggle)
command('Beenden','quit')
menu.show_all()
indicator.set_menu(menu)
indicator.set_secondary_activate_target(mute)
def scroll(_,count,direction):
    if count and direction in (Gdk.ScrollDirection.UP,Gdk.ScrollDirection.DOWN):
        print('up' if direction==Gdk.ScrollDirection.UP else 'down',flush=True)
indicator.connect('scroll-event',scroll)
render()
indicator.set_status(AI.IndicatorStatus.ACTIVE)
def shutdown(*_):
    Gtk.main_quit()
    return False
GLib.io_add_watch(0,GLib.IO_HUP|GLib.IO_ERR,shutdown)
GLib.io_add_watch(0,GLib.IO_IN,receive)
print('refresh',flush=True)
Gtk.main()
