#!/usr/bin/python3
import os, re, subprocess, sys
if __name__ == "__main__" and sys.argv[1:] == ["--version"]:
    from updates import VERSION
    print("scarlett-py", VERSION)
    sys.exit(0)

from pathlib import Path
if __name__ == "__main__" and "--probe" not in sys.argv:
    import recovery
    if recovery.supervise(Path(__file__).resolve().parent, [sys.executable, *sys.argv]):
        os.execv(sys.executable, [sys.executable, *sys.argv])

import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk as G, Gdk, GLib

from meters import Meters,routes
import sections as ui
import prefs,desk,quick,pairs,listen,monitors,access,watch
from prefs import tr

def device():
    cards = [p.parent for p in Path('/proc/asound').glob('card[0-9]*/usbid')
             if p.read_text().strip() == '1235:8203']
    if len(cards)!=1:
        raise RuntimeError('Bitte genau ein Scarlett 6i6 Gen 2 anschliessen.')
    p = cards[0]
    return p.name[4:], (p/'usbbus').read_text().strip()

def alsa(card,*args):
    r=subprocess.run(['/usr/bin/amixer','-c',card,*args],capture_output=True,
                     text=True,timeout=4,env=dict(os.environ,LC_ALL='C'))
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or 'ALSA nicht verfügbar')
    return r.stdout

def read():
    dev=device()
    data,options,ids={},{},{}
    contents=alsa(dev[0],'contents')
    for block in re.split('(?m)^numid=',contents):
        m=re.match(r"(\d+),iface=MIXER,name='([^']+)'",block)
        v=re.search(r': values=([0-9]+|on|off)\s',block)
        if not m or not v: continue
        key=re.sub(' (Playback|Capture) (Volume|Switch|Enum)$','',m[2])
        items=re.findall(r"Item #\d+ '([^']*)'",block)
        raw=v[1]
        data[key]=items[int(raw)] if items else int(raw) if raw.isdigit() else raw
        options[key]=items
        ids[key]=m[1]
    meter=re.search(r"numid=(\d+),iface=PCM,name='Level Meter'\n[^\n]*values=30,min=0,max=4095",contents)
    if meter:ids['Level Meter']=meter[1]
    if len([k for k in data if k.startswith('Mix ')])!=180 or device()!=dev:
        raise RuntimeError('Mixer unvollständig. Verbindung und ALSA-Treiber prüfen.')
    return dev,data,options,ids

def db(k,v):
    return f'{(v-160)/2 if k.startswith("Mix ") else v-127:g} dB' if type(v)==int else v

def write(snapshot,changes):
    if read()!=snapshot:
        raise RuntimeError('Gerätestand geändert. Bitte neu laden.')
    dev,data,options,ids=snapshot
    for k,v in changes.items():
        if device()!=dev: raise RuntimeError('USB-Verbindung geändert')
        raw=options[k].index(v) if options[k] else v
        alsa(dev[0],'cset','numid='+ids[k],str(raw))
    if read()[1]!={**data,**changes}:
        raise RuntimeError('Rücklesen weicht ab. Einstellungen prüfen.')

def row(*children,vertical=False):
    b=G.Box(orientation=G.Orientation.VERTICAL if vertical else G.Orientation.HORIZONTAL,spacing=12)
    for c in children: b.append(c)
    return b

def label(s,width=0,style='',expand=False):
    l=G.Label(label=tr(s),xalign=0,width_chars=width,hexpand=expand)
    if style:l.add_css_class(style)
    return l

def button(s,fn):
    b=G.Button(label=tr(s))
    b.connect('clicked',lambda *_:fn())
    return b

def group(*children):
    b=row(*children,vertical=True)
    b.add_css_class('panel')
    return b

class Mixer:
    def __init__(self,app):
        self.win=G.ApplicationWindow(application=app,icon_name='io.github.m411s.ScarlettPy',title='scarlett-py',default_width=1120,default_height=810)
        self.win.add_css_class("mix-window")
        quick.palette(self.win)
        self.status=label('',0,'tag')
        self.notice=label('',expand=True)
        self.notice.set_wrap(True)
        self.apply=button('Übernehmen',self.confirm)
        self.apply.add_css_class('suggested-action')
        self.body=G.Box(orientation=G.Orientation.VERTICAL)
        self.links={}
        self.read_state=lambda:read()
        self.lock=button('',lambda:access.switch(self))
        self.clear=button('Mute und Solo aufheben',lambda:listen.clear(self))
        self.page='Mixer'
        self.bus='AB'
        self.pages=['Mixer','Monitore','Pegel','Matrix','Ausgänge','Eingänge','USB-Aufnahme','Routing']
        try:
            index=int(prefs.path.with_name('tab').read_text())
            if 0<=index<len(self.pages):self.page=self.pages[index]
        except (OSError,ValueError):pass
        self.nav=row(*(button(p,lambda p=p:self.show(p)) for p in self.pages))
        tab=self.nav.get_first_child()
        for n in range(1,9):
            tab.set_tooltip_text(f'Ctrl+{n}')
            tab=tab.get_next_sibling()
        self.nav.set_spacing(3)
        self.nav.add_css_class("nav")
        self.settings=button('Einstellungen',lambda:quick.settings(app))
        self.settings.set_tooltip_text('Ctrl+,')
        self.reload=button('Neu laden',self.reload_state)
        self.device_label=label('Scarlett 6i6 Gen 2',style='device',expand=True)
        self.win.brand_icon=desk.brand()
        head=row(self.win.brand_icon,label('scarlett-py',0,'brand'),self.device_label,self.status,self.lock,self.settings)
        sc=G.ScrolledWindow(vexpand=True,child=self.body)
        self.adaptive=[]
        self.viewport=sc.get_hadjustment()
        def resize(a):
            for adapt in self.adaptive:adapt(a.get_page_size())
        self.viewport.connect('changed',resize)
        foot=row(self.notice,self.clear,self.reload,self.apply)
        def ribbon(widget):
            return G.ScrolledWindow(child=widget,vscrollbar_policy=G.PolicyType.NEVER,propagate_natural_height=True)
        root=row(ribbon(head),ribbon(self.nav),sc,ribbon(foot),vertical=True)
        for side in ['top','bottom','start','end']:getattr(root,'set_margin_'+side)(20)
        self.win.set_child(root)
        keys=G.EventControllerKey()
        def shortcut(_,key,code,state):
            if not state&Gdk.ModifierType.CONTROL_MASK:return False
            if key==Gdk.KEY_comma:
                quick.settings(app)
                return True
            if Gdk.KEY_1<=key<=Gdk.KEY_8 and self.nav.get_sensitive():
                self.show(self.pages[key-Gdk.KEY_1])
                return True
            return False
        keys.connect('key-pressed',shortcut)
        self.win.add_controller(keys)
        self.meters=Meters(self,device)
        self.load()
        self.win.present()

    def reload_state(self):
        if self.nav.get_sensitive() and self.changes():
            self.d=self.base.copy()
            self.show(self.page)
            return
        app=self.win.get_application()
        app.live_dev=None
        access.close_volume(app)
        self.load()

    def require_live(self):
        access.require(self.win.get_application(),self.snap[0])

    def refresh_access(self):
        app=self.win.get_application()
        live=access.live(app,self.snap[0])
        self.lock.set_sensitive(self.nav.get_sensitive() and not (live and self.modes))
        self.lock.set_label(tr('Sperren' if live else 'Nur lesen  /  Steuerung aktivieren'))
        self.clear.set_label(tr('Mute und Solo aufheben'))
        self.clear.set_sensitive(live)
        self.apply.set_sensitive(live and bool(self.changes()))
        self.body.set_sensitive(True)
        if not live:access.disable_controls(self.body)
        self.clear.set_visible(bool(self.modes) and live)
        quick.publish(app,self.snap)
        self.update()

    def translate(self):
        for b,t in [(self.apply,'Übernehmen'),(self.reload,'Neu laden / verwerfen'),(self.settings,'Einstellungen')]:
            b.set_label(tr(t))
        w=self.nav.get_first_child()
        for page in self.pages:
            w.set_label(tr(page))
            w=w.get_next_sibling()
        if self.nav.get_sensitive():self.show(self.page)

    def load(self):
        self.apply.set_sensitive(False)
        self.lock.set_sensitive(False)
        self.reload.set_sensitive(True)
        self.clear.set_visible(False)
        self.meters.stop.set()
        self.nav.set_sensitive(False)
        try:
            app=self.win.get_application()
            self.snap=read()
            if not access.live(app,self.snap[0]):app.live_dev=None
            quick.publish(self.win.get_application(),self.snap)
            self.meters.start(self.snap)
            self.modes,saved=listen.restore(self.snap)
            if not self.modes:access.release(app)
            else:
                with access.transaction(app,self):pass
            self.base={**self.snap[1],**saved}
            self.d=self.base.copy()
            self.write_live=lambda snap,delta:write(snap,delta)
            self.links.clear()
            self.nav.set_sensitive(True)
            self.show(self.page)
        except Exception as e:
            app.live_dev=None
            self.status.set_text('Offline')
            self.notice.set_text(tr(str(e)))
            self.body.set_visible(False)

    def changes(self):
        return {k:v for k,v in self.d.items() if self.base[k]!=v}

    def live_controls(self,levels):
        # Never commit unrelated pending controls or overwrite the mute/solo mask.
        if not self.nav.get_sensitive():return
        if all(self.base[k]==v for k,v in levels.items()):return True
        try:
            listen.apply(self,{**self.base,**levels},self.modes)
        except BlockingIOError as e:
            def reset(message):
                self.show(self.page)
                self.notice.set_text(message)
                return False
            GLib.idle_add(reset,str(e))
            self.notice.set_text(str(e))
            return
        except Exception as e:
            # Stop the gesture after a failed write; the device may be partly updated.
            self.nav.set_sensitive(False)
            self.body.set_sensitive(False)
            self.apply.set_sensitive(False)
            self.reload.set_sensitive(True)
            self.win.get_application().live_dev=None
            self.lock.set_sensitive(False)
            self.clear.set_sensitive(False)
            quick.publish(self.win.get_application(),self.snap)
            self.notice.set_text(tr('Bitte neu laden.')+' '+tr(str(e)))
            return
        self.d.update(levels)
        if any(k in quick.vol for k in levels):
            quick.publish(self.win.get_application(),self.snap)
        volume=getattr(self.win.get_application(),'volume_win',None)
        if volume and any(k in quick.vol for k in levels):
            volume.sync_volume(self.snap)
        self.update()
        return True

    def change(self,k,v):
        self.d[k]=v
        self.update()

    def update(self):
        n=len(self.changes())
        self.apply.set_visible(bool(n))
        self.reload.set_label(tr('Verwerfen' if n else 'Neu laden'))
        self.reload.set_sensitive(not self.modes or bool(n))
        live=access.live(self.win.get_application(),self.snap[0])
        self.apply.set_sensitive(live and bool(n))
        hint='Direktmonitoring über ALSA'
        if self.page=='Mixer':
            hint='Line/Inst und Pad gelten für alle Mixe. Kanalpaare und Solo gelten für den gewählten Mix.'
        if self.modes:hint='Mute / Solo aktiv'
        self.notice.set_text(tr(f'{n} Änderungen in Vorschau' if n else hint))
        sync=self.d['Sync Status']
        self.status.set_text((tr('Vorschau')+'   •   ' if n else '')+'Sync   /   '+(tr('Synchronisiert') if sync=='Locked' else sync)+('   LIVE' if live else ''))
        if self.page=='Monitore' and self.keys:
            a,b,c,d=[self.d[k] for k in self.keys]
            stereo=pairs.stereo(self,'AB',3)
            routes=[self.base[f'Analogue Output {i:02}'] for i in (1,2)]
            ok=routes==['Mix A','Mix B']
            self.summary.set_text((tr('Stereo  •  3 links / 4 rechts') if stereo else tr('2 × Mono · mittig') if a==b and c==d else tr('Individuelle Mischung'))+
                                  ('   →   OUT 1 + 2' if ok else '   •   '+tr('OUT 1 + 2 anders geroutet')))
    def control(self,k):
        val=self.d[k]
        def commit(value):
            if k in ('Line In 1 Level','Line In 2 Level','Line In 1 Pad','Line In 2 Pad'):
                return self.live_controls({k:value})
            self.change(k,value)
            if k.startswith('Mixer Input') and self.page=='Matrix':
                for slider in self.sends.get(k,[]):slider.set_sensitive(self.base[k]==value)
            return True
        opts=self.snap[2][k]
        if opts:
            if k.startswith('Mixer Input'):
                opts=[x for x in opts if not x.startswith('Mix ') or x==val]
            w=G.DropDown.new_from_strings(opts)
            w.set_selected(opts.index(val))
            if k.startswith('Mixer Input') and self.modes:
                w.set_sensitive(False)
                w.set_tooltip_text(tr('Zuerst Mute und Solo aufheben.'))
            def selected(w,*_):
                i=w.get_selected()
                if i<len(opts) and not commit(opts[i]):
                    with w.handler_block(handler):w.set_selected(opts.index(self.d[k]))
            handler=w.connect('notify::selected',selected)
            return w
        if isinstance(val,str):
            w=G.Switch(active=val=='on',valign=G.Align.CENTER)
            def switched(w,*_):
                if not commit('on' if w.get_active() else 'off'):
                    with w.handler_block(handler):w.set_active(self.d[k]=='on')
            handler=w.connect('notify::active',switched)
            return w
        w=G.Scale.new_with_range(G.Orientation.HORIZONTAL,0,184 if k.startswith('Mix ') else 127,1)
        w.set_value(val)
        if k.startswith('Mix ') and (self.base[k]!=val or self.d['Mixer Input '+k[-2:]]!=self.base['Mixer Input '+k[-2:]]):
            w.set_sensitive(False)
            w.set_tooltip_text(tr('Zuerst die Kanaländerung übernehmen oder verwerfen.'))
        if k.startswith('Mix '):
            self.sends.setdefault('Mixer Input '+k[-2:],[]).append(w)
        w.set_hexpand(True)
        w.set_size_request(120,-1)
        value=label(db(k,val),9)
        def moved(w):
            v=round(w.get_value())
            value.set_text(db(k,v))
            if k.startswith('Mix ') and self.d['Mixer Input '+k[-2:]]!=self.base['Mixer Input '+k[-2:]]:
                return
            if self.live_controls({k:v}) and k.startswith('Mix '):
                pairs.split(self,k)
                self.update()
        if k in quick.vol:
            monitors.bind(self,quick.vol,k,w,lambda v:value.set_text(db(k,v)))
        else:
            w.connect('value-changed',moved)
        return row(w,monitors.numeric(w,k.startswith("Mix ")))

    def output(self,i):
        k=next(k for k in self.d if k.startswith(f'Line {i:02} ('))
        gain=[] if i<=2 and prefs.monitor_link else [self.control(k)]
        return row(label(k,24),self.control(f'Analogue Output {i:02}'),*gain,
                   listen.controls(self,listen.OUTPUT if i<3 else listen.SECOND,[i]))

    def show(self,page):
        self.adaptive=[]
        self.monitor_faders={}
        self.refresh_master={}
        self.sends={}
        if self.page!=page:
            try:
                prefs.path.parent.mkdir(parents=True,exist_ok=True)
                prefs.path.with_name('tab').write_text(str(self.pages.index(page)))
            except OSError as e:self.notice.set_text(str(e))
        self.page=page
        self.body.set_visible(True)
        while self.body.get_first_child():self.body.remove(self.body.get_first_child())
        w=self.nav.get_first_child()
        while w:
            if w.get_label()==tr(page):w.add_css_class('selected')
            else:w.remove_css_class('selected')
            w=w.get_next_sibling()
        self.meters.reset()
        parts=[]
        if page in ("Monitore","Pegel"):
            parts.append(self.meters.panel())
        if page=='Monitore':
            sources=[self.base[f'Mixer Input {i:02}'] for i in range(1,19)]
            if any(sources.count('Analogue '+i)!=1 for i in '34'):
                parts.append(ui.panel('Direktmonitoring','input',ui.text('In der Matrix Analogue 3 und 4 je einmal als Quelle wählen.')))
                self.keys=[]
            else:
                self.keys=[f'Mix {bus} Input {sources.index("Analogue "+i)+1:02}' for i in '34' for bus in 'AB']
                self.summary=ui.text('','tag')
                sends=ui.table(['IN','Mix A · L','Mix B · R'],[
                    (ui.text(f'IN {i+3}','tag'),self.control(self.keys[2*i]),self.control(self.keys[2*i+1])) for i in range(2)])
                parts.append(ui.panel('Direktmonitoring','input',self.summary,pairs.controls(self,'AB'),sends))
            parts.append(ui.panel('Monitorausgänge','output',row(monitors.toggle(self),monitors.master(self)),self.output(1),self.output(2)))
        elif page=='Mixer':
            parts.append(desk.desk(self,button))
        elif page=='Matrix':
            parts.append(ui.bus_picker(self))
            rows=[(ui.text(f'{i:02}','numeric'),self.control(f'Mixer Input {i:02}'),
                   *(self.control(f'Mix {b} Input {i:02}') for b in self.bus)) for i in range(1,19)]
            parts.append(ui.panel('Matrix','input',ui.text('Pegel wirken sofort. Einzelne Send-Pegel trennen Stereopaare. Quellen separat übernehmen.','caption'),
                                  ui.table(['Slot','Quelle für alle Mixe',*('Mix '+b for b in self.bus)],rows)))
        elif page=='Ausgänge':
            parts.append(ui.panel('Monitorausgänge','output',row(monitors.toggle(self),monitors.master(self)),
                                  ui.text('Pegel wirken sofort. Quellen mit Übernehmen bestätigen.','caption')))
            for first in (1,3):
                if first==3:
                    controls=row(monitors.toggle(self,first))
                    if monitors.linked(first):controls.append(monitors.master(self,first=first))
                    parts.append(ui.panel('OUT 3 + 4','output',controls))
                def output_card(i):
                    k=routes[i-1]
                    gain=next(name for name in self.d if name.startswith(f'Line {i:02} ('))
                    return ui.panel(f'OUT {i}   '+('L' if i%2 else 'R')+'    ·    '+self.base[k],'output',
                                    row(self.control(k),listen.controls(self,listen.OUTPUT if i<3 else listen.SECOND,[i])),
                                    *([] if monitors.linked(first) else [self.control(gain)]),self.meters.line(k))
                parts.append(ui.columns(output_card(first),output_card(first+1)))
            parts.append(ui.routing(self,'S/PDIF','digital',routes[4:6],'S/PDIF'))
        elif page=='Eingänge':
            parts.extend([ui.bus_picker(self),ui.panel('Stereopaare','input',pairs.controls(self,self.bus),
                          ui.text('Kanäle koppeln oder trennen wirkt sofort. Stereo übernimmt den tieferen Pegel.','caption'))])
            for first in (1,3):
                def input_card(i):
                    controls=row(self.control(f'Line In {i} Level'),label('Pad'),self.control(f'Line In {i} Pad')) if i<=2 else label('Line')
                    return ui.panel(f'IN {i}','input',controls,self.meters.line(f'Analogue {i}'))
                parts.append(ui.columns(input_card(first),input_card(first+1)))
        elif page=='Routing':
            parts.extend([ui.routing(self,'Analoge Ausgänge','output',routes[:4],'OUT'),
                          ui.routing(self,'S/PDIF','digital',routes[4:6],'S/PDIF'),
                          ui.routing(self,'Mixer-Eingänge','input',routes[6:24],'Slot')])
        if page in ('USB-Aufnahme','Routing'):
            parts.append(ui.routing(self,'USB-Aufnahme','usb',routes[24:],'USB'))
        if self.meters.bars and page!='Mixer':
            self.meters.state.set_visible(False)
            parts.append(self.meters.state)
        self.body.append(row(*parts,vertical=True))
        self.refresh_access()

    def confirm(self):
        before=self.snap
        delta=self.changes()
        msg='\n'.join(f'{k}   {db(k,self.base[k])} → {db(k,v)}' for k,v in delta.items())
        dialog=G.Dialog(application=self.win.get_application(),transient_for=self.win,modal=True,title=tr('Am Scarlett ändern?'),default_width=620)
        dialog.add_button(tr('Abbrechen'),G.ResponseType.CANCEL)
        dialog.add_button(tr('Am Gerät anwenden'),G.ResponseType.OK)
        dialog.set_default_response(G.ResponseType.CANCEL)
        dialog.get_content_area().append(group(label('Monitore leise stellen. Routing kann den Pegel sprunghaft erhöhen.'),
            G.ScrolledWindow(child=label(msg),min_content_height=220)))
        def response(d,r):
            d.destroy()
            if r!=G.ResponseType.OK:return
            try:
                if self.snap!=before or delta!=self.changes():
                    self.notice.set_text(tr('Gerätestand geändert. Bitte neu laden.'))
                    return
                listen.apply(self,{**self.base,**delta},self.modes)
                self.load()
            except Exception as e:
                self.load()
                self.notice.set_text(tr('Abbruch, evtl. teilweise übernommen.')+' '+tr(str(e)))
        dialog.connect('response',response)
        dialog.present()

def tray_start(app):
    quick.theme()
    from update_ui import Controller
    app.updates=Controller(app)
    app.updates.schedule()
    app.live_dev=None
    try:
        initial=read()
        if access.automatic(initial[0]):app.live_dev=initial[0]
    except Exception:pass
    GLib.timeout_add(500,quick.refresh_display,app)
    GLib.timeout_add(500,watch.poll,app,read)
    app.hold()
    proc=subprocess.Popen([sys.executable,str(Path(__file__).with_name("indicator.py"))],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    app.indicator=proc
    def wheel(steps):
        if getattr(app,'live_dev',None):quick.wheel(app,sys.modules[__name__],steps)
        else:dispatch('volume')
    def receive(fd,condition):
        chunk=os.read(proc.stdout.fileno(),4096)
        if not chunk:return dispatch('')
        steps=0
        for action in chunk.decode().splitlines():
            if action in ('up','down'):
                steps+=1 if action=='up' else -1
                continue
            if steps:wheel(steps)
            steps=0
            dispatch(action)
        if steps:wheel(steps)
        return True
    def dispatch(action):
        if not action:
            proc.wait()
            app.indicator=None
            app.release()
            if not app.get_windows():app.quit()
            else:start(app)
            return False
        if action in ('up','down','volume','mute') and not getattr(app,'live_dev',None):
            start(app)
            if app.mixer.nav.get_sensitive():access.switch(app.mixer)
            return True
        if action=='open':start(app)
        if action=='settings':quick.settings(app)
        if action=='updates':
            quick.settings(app)
            app.updates.check()
        if action in ('volume','mute'):
            quick.action(app,sys.modules[__name__],action=='mute')
        if action=='refresh':
            try:quick.publish(app,read())
            except Exception:quick.notify(app,'unknown')
        if hasattr(app,'mixer'):
            m=app.mixer
            if action=='hide' and not any(w.get_modal() for w in app.get_windows()):
                m.win.set_visible(False)
            if action=='quit' and hasattr(m,'d') and (m.changes() or m.modes):
                m.win.present()
                if any(w.get_modal() for w in app.get_windows()):return True
                dialog=G.Dialog(application=app,transient_for=m.win,modal=True,title=tr('Mixer beenden?'))
                dialog.add_button(tr('Abbrechen'),G.ResponseType.CANCEL)
                dialog.add_button(tr('Beenden'),G.ResponseType.OK)
                dialog.set_default_response(G.ResponseType.CANCEL)
                box=dialog.get_content_area()
                for side in ['start','end','top','bottom']:getattr(box,'set_margin_'+side)(18)
                if m.changes():box.append(label('Offene Änderungen werden verworfen.'))
                if m.modes:box.append(label('Mute und Solo sind aktiv. Die aktuellen Pegel bleiben am Gerät erhalten.'))
                def response(d,r):
                    d.destroy()
                    if r==G.ResponseType.OK:app.quit()
                dialog.connect('response',response)
                dialog.present()
                return True
        if action=='quit':app.quit()
        return True
    GLib.io_add_watch(proc.stdout,GLib.IO_IN|GLib.IO_HUP,receive)
    def shutdown(*_):
        proc.stdin.close()
        if hasattr(app,'mixer'):app.mixer.meters.stop.set()
    app.connect('shutdown',shutdown)
    app.tray_initialized=True

def activate(app):
    if app.background:
        app.background=False
    else:
        start(app)
    if os.environ.get("SCARLETT_PY_TRIAL") and getattr(app,"tray_initialized",False):
        GLib.idle_add(recovery.healthy, Path(__file__).resolve().parent)

def start(app):
    if hasattr(app,'mixer'):
        m=app.mixer
        if not m.win.get_visible():
            if not m.changes():m.load()
            else:m.meters.start(m.snap)
        m.win.present()
        return
    quick.theme()
    app.mixer=Mixer(app)
    def close(win):
        if not getattr(app,'indicator',None):return False
        win.set_visible(False)
        return True
    app.mixer.win.connect('close-request',close)
    app.mixer.win.connect('hide',lambda *_:app.mixer.meters.stop.set())

if __name__=='__main__':
    if sys.argv[1:]==['--probe']:
        print(quick.diagnostics(read()))
        sys.exit(0)
    app=G.Application(application_id='io.github.m411s.ScarlettPy')
    app.background='--tray' in sys.argv
    if app.background:sys.argv.remove('--tray')
    app.connect('startup',tray_start)
    app.connect('activate',activate)
    app.run()
