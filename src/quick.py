import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk as G,Gdk,Gio,GLib
import prefs,desk,login,access
import sections as ui
from prefs import tr
vol=['Line 01 (Headphones 1 L)','Line 02 (Headphones 1 R)']
mute=['Line 01 Mute','Line 02 Mute']

def theme():
    s=G.Settings.get_default()
    if not hasattr(theme,'resources'):
        theme.resources=[]
        from pathlib import Path
        base=s.get_property('gtk-theme-name').removesuffix('-dark')
        if base.startswith('Yaru') and '/' not in base:
            for style in (base,base+'-dark'):
                f=Path('/usr/share/themes')/style/'gtk-4.0/gtk.gresource'
                if f.is_file():
                    r=Gio.Resource.load(str(f))
                    Gio.resources_register(r)
                    theme.resources.append(r)
    s.reset_property('gtk-theme-name')
    s.reset_property('gtk-interface-color-scheme')
    if prefs.theme!='system':
        s.set_property('gtk-theme-name','Adwaita')
        s.set_property('gtk-interface-color-scheme',2 if prefs.theme=='dark' else 3)
    if not hasattr(theme,'css'):
        theme.css=G.CssProvider()
        G.StyleContext.add_provider_for_display(Gdk.Display.get_default(),theme.css,600)
    theme.css.load_from_data(b"""
    .mix-window {background-color:@theme_bg_color;}
    .mix-window.dark {background:#171719;color:#f3f3f4;}
    .mix-window.light {background:#f4f4f6;color:#1a1a1d;}
    .mix-window.light .strip {background:white;}
    .section {padding:15px;border-radius:12px;background:alpha(currentColor,0.045);border:1px solid alpha(currentColor,0.12);}
    .mix-window.dark .section {background:#262628;}
    .mix-window.light .section {background:#fff;}
    .section-title {font-size:17px;font-weight:700;}
    .stripe {border-radius:2px;}
    .caption {font-size:12px;opacity:0.8;}
    .section scale {padding:8px 7px;}
    .section scale trough {background:alpha(currentColor,0.18);min-height:5px;border:none;}
    .section scale slider,.section switch slider {background:#e5e5e7;border:1px solid #88888d;}
    .section button, .section dropdown {border-radius:6px;}
    .dark .section button {background:#3a3a3e;color:#f3f3f4;}
    .dark .section button:hover {background:#48484d;}
    .section button.choice {background:transparent;box-shadow:none;min-width:90px;font-weight:600;}
    .section button.choice:hover {background:alpha(#88888a,0.18);}
    .section .numeric {font-size:13px;}
    .mix-window .brand {font-size:23px;font-weight:800;}
    .mix-window .device {opacity:0.8;font-size:13px;}
    .nav button {background:none;box-shadow:none;border:none;border-radius:0;
    border-bottom:3px solid transparent;padding:5px 10px;font-weight:600;}
    .nav button:hover {background:alpha(currentColor,0.06);}
    .nav {border-bottom:1px solid alpha(currentColor,0.18);}
    .buses button {padding:3px 10px;min-width:32px;}
    button.ms {padding:4px 7px;min-width:25px;font-weight:bold;border-radius:7px;}
    button.muted {background:#be324e;color:white;}
    button.solo {background:#ffd54e;color:#202020;}
    button.dimmed {box-shadow:inset 0 0 0 1px #dd566a;}
    button.pair {padding:4px 9px;}
    .panel,.strip {background:alpha(currentColor,0.055);border-radius:12px;
    border:1px solid alpha(currentColor,0.12);}
    .strip button.flat {padding:1px 5px;min-height:22px;min-width:24px;}
    .strip {padding:8px 10px;min-width:133px;border-top:3px solid #89898d;}
    .panel {padding:16px;}
    .strip .category {font-size:11px;font-weight:bold;letter-spacing:1px;}
    .sub {opacity:0.8;font-size:12px;font-weight:600;}
    .channel {font-size:19px;font-weight:700;}
    .numeric {font-family:monospace;font-size:12px;}
    .gain {font-family:monospace;font-weight:bold;font-size:15px;padding:2px;}
    .tag {font-weight:bold;}
    scale.fader {padding:10px 7px;}
    scale.fader trough {min-width:6px;background:alpha(currentColor,0.17);}
    scale.fader highlight {background:transparent;border:none;}
    scale.fader slider {min-height:30px;min-width:26px;border-radius:5px;
    background-image:linear-gradient(to bottom,#e5e5e7 45%,#333335 46%,#333335 54%,#e5e5e7 55%);
    border:1px solid #888888;}
    scale.fader:hover slider {border:1px solid #88888d;}
    .strip scale.pan trough {background:alpha(currentColor,0.25);border:none;}
    .strip scale.pan slider, .strip switch slider {background:#e5e5e7;border:1px solid #88888d;}
    .strip switch:not(:checked) {background:alpha(currentColor,0.2);}
    .strip scale.pan slider:hover {background:#c9c9cb;}
    .stripe {background:#89898d;}
    .mix-window.dark .panel, .mix-window.dark .strip {background:#262628;border-color:#414144;}
    .mix-window.dark .strip {border-top-color:#59595c;}
    .mix-window.dark .strip.output {background:#2d2d30;border-top-color:#858589;}
    .mix-window.dark .category {color:#bdbdc2;}
    .mix-window.dark .strip button:not(.muted):not(.solo):not(.selected) {background:#3a3a3e;color:#eeeef0;}
    .mix-window.dark .strip button:hover:not(.muted):not(.solo):not(.selected) {background:#48484d;}
    .mix-window.dark entry {background:#1d1d20;border:1px solid #414146;}
    .mix-window.dark scale.fader slider {background-image:linear-gradient(to bottom,#efefef,#c4c4c7 44%,#333 45%,#333 55%,#ccc 56%,#eee);}
    .mix-window button.selected,.mix-window button.selected:disabled,.mix-window .section button.choice:checked {background:#af1730;color:white;opacity:1;}
    .mix-window.graphite button.selected,.mix-window.graphite button.selected:disabled,.mix-window.graphite .section button.choice:checked {background:@theme_fg_color;color:@theme_bg_color;}
    .mix-window.graphite.dark button.selected,.mix-window.graphite.dark .section button.choice:checked {background:#c9c9cb;color:#1a1a1d;}
    .mix-window .nav button.selected {background:transparent;border-bottom-color:#e22841;color:inherit;}
    .mix-window.graphite .nav button.selected {background:transparent;border-bottom-color:currentColor;color:inherit;}
    .mix-window scale.horizontal highlight,.mix-window switch:checked,.mix-window check:checked {background:#e22841;color:white;}
    .mix-window.graphite scale.horizontal highlight,.mix-window.graphite switch:checked,.mix-window.graphite check:checked {background:alpha(@theme_fg_color,0.78);color:@theme_bg_color;}
    """)
    for win in G.Window.list_toplevels():
        if win.has_css_class("mix-window"):
            palette(win)

def palette(win):
    if prefs.scheme=='graphite':win.add_css_class('graphite')
    else:win.remove_css_class('graphite')
    if hasattr(win,'brand_icon'):win.brand_icon.queue_draw()
    for mode in ("dark","light"):
        win.remove_css_class(mode)
    if prefs.theme in ("dark","light"):
        win.add_css_class(prefs.theme)

def panel(app,key,title):
    old=getattr(app,key,None)
    if old:
        old.present()
        return None
    w=G.Window(application=app,title=tr(title),default_width=400,resizable=False)
    w.add_css_class("mix-window")
    palette(w)
    setattr(app,key,w)
    w.connect('destroy',lambda *_:setattr(app,key,None))
    w.connect('close-request',lambda *_:setattr(app,key,None))
    b=G.Box(orientation=G.Orientation.VERTICAL,spacing=14)
    for side in ['start','end','top','bottom']:getattr(b,'set_margin_'+side)(18)
    w.set_child(b)
    return w,b

def refresh_display(app,force=False):
    if force or prefs.pull():
        theme()
        if getattr(app,'mixer',None):
            palette(app.mixer.win)
            app.mixer.translate()
        w=getattr(app,'settings_win',None)
        if w:
            palette(w)
            settings_content(app,w,w.content)
        if getattr(app,'volume_win',None):
            palette(app.volume_win)
            app.volume_win.set_title(tr('Monitorlautstärke'))
        notify(app)
    return True

def settings(app):
    p=panel(app,'settings_win','Einstellungen')
    if not p:return
    w,b=p
    w.content=b
    w.set_child(None)
    w.set_resizable(True)
    w.set_child(G.ScrolledWindow(child=b))
    w.set_default_size(620,700)
    def sync_login(*_):
        if w.is_active():
            with w.login.handler_block(w.login_handler):
                w.login.set_active(login.entry.exists())
    settings_content(app,w,b)
    w.connect('notify::is-active',sync_login)
    w.present()

def settings_content(app,w,b):
    while child:=b.get_first_child():
        b.remove(child)
    w.set_title(tr('Einstellungen'))
    w.brand_icon=desk.brand()
    b.append(ui.box(w.brand_icon,ui.text('Einstellungen','brand')))
    if not hasattr(app,'updates'):
        from update_ui import Controller
        app.updates=Controller(app)
    w.update_panel=ui.box(vertical=True)
    app.updates.render(w.update_panel)
    b.append(ui.panel('Updates','usb',w.update_panel))
    message=ui.text('','caption',True)

    def change(button,key,value,choices):
        if not button.get_active() or value==getattr(prefs,key):
            return
        current=getattr(prefs,key)
        try:
            prefs.save(value if key=='language' else prefs.language,
                       value if key=='theme' else prefs.theme,
                       value if key=='icon' else prefs.icon,
                       colour=value if key=='scheme' else prefs.scheme)
        except OSError as e:
            choices[current].set_active(True)
            message.set_text(str(e))
            return
        message.set_text('')
        if key in ('theme','scheme'):
            theme()
        elif key=='language':
            settings_content(app,w,b)
            if getattr(app,'volume_win',None):app.volume_win.close()
            if hasattr(app,'mixer'):app.mixer.translate()
        notify(app)

    def select(label,key,items):
        name=ui.text(label,'tag')
        name.set_size_request(132,-1)
        choices={}
        for value,item in items.items():
            button=G.ToggleButton(label=tr(item))
            button.add_css_class('choice')
            if choices:
                button.set_group(next(iter(choices.values())))
            choices[value]=button
        choices[getattr(prefs,key)].set_active(True)
        for value,button in choices.items():
            button.connect('toggled',change,key,value,choices)
        return ui.box(name,*choices.values(),gap=6),list(choices.values())

    language,w.languages=select('Sprache','language',{'de':'Deutsch','en':'English'})
    mode,w.themes=select('Darstellung','theme',{'system':'System','dark':'Dunkel','light':'Hell'})
    scheme,w.schemes=select('Farbschema','scheme',{'scarlett':'Scarlett Red','graphite':'Graphite'})
    style,w.icons=select('Tray-Symbol','icon',{'red':'Mixer · Rot','white':'Mixer · Weiss','speaker':'Lautsprecher'})
    share=G.CheckButton(label=tr('Sprache, Design, Farbschema und Tray-Symbol teilen'),active=prefs.sync_display)
    def sharing(check):
        try:
            prefs.save(prefs.language,prefs.theme,share=check.get_active())
            refresh_display(app,True)
        except OSError as e:
            with check.handler_block(handler):check.set_active(prefs.sync_display)
            message.set_text(str(e))
    handler=share.connect('toggled',sharing)
    b.append(ui.panel('Oberfläche','input',language,G.Separator(),mode,G.Separator(),scheme,share))
    b.append(ui.panel('Infobereich','usb',style,ui.text('Mausrad ±1 dB · Mittelklick schaltet Mute um','caption')))

    def change_login(button):
        try:
            login.autostart(button.get_active())
        except OSError as e:
            with button.handler_block(w.login_handler):
                button.set_active(login.entry.exists())
            message.set_text(str(e))
            return
        message.set_text('')
        notify(app)

    w.login=G.CheckButton(label=tr('Bei Anmeldung starten'),active=login.entry.exists())
    w.login_handler=w.login.connect('toggled',change_login)
    b.append(ui.panel('Autostart','digital',w.login))
    try:
        import scarlett_py
        dev=scarlett_py.device()
        access.entry(dev)
    except (OSError,ValueError,RuntimeError):
        auto=ui.text('Für diese Option ein eindeutig erkennbares Scarlett anschliessen.','caption')
    else:
        auto=G.CheckButton(label=tr('Steuerung für dieses Gerät beim Start automatisch aktivieren'),active=access.automatic(dev))
        def startup(widget):
            try:
                access.save(dev,widget.get_active())
                message.set_text('')
            except OSError as e:
                with widget.handler_block(startup_handler):
                    widget.set_active(access.automatic(dev))
                message.set_text(str(e))
        startup_handler=auto.connect('toggled',startup)
        w.auto=auto
    b.append(ui.panel('Gerätesteuerung','output',auto,ui.text('Gilt ab dem nächsten Start, auch im Tray. Nur eine App gleichzeitig zur Steuerung verwenden.','caption')))
    w.diagnostic=ui.text('Offline','caption',True)
    m=getattr(app,'mixer',None)
    snap=getattr(m,'snap',None) or getattr(app,'last_observed',None)
    if snap:w.diagnostic.set_text(diagnostics(snap))
    b.append(ui.panel('Diagnose','digital',w.diagnostic))
    close=G.Button(label=tr('Schliessen'))
    close.connect('clicked',lambda *_:w.close())
    b.append(ui.box(message,close))

def notify(app,state='refresh'):
    proc=getattr(app,'indicator',None)
    if proc and proc.poll() is None:
        try:
            proc.stdin.write(state+'\n')
            proc.stdin.flush()
        except BrokenPipeError:pass

def values(snap,keys):
    return [snap[1][k] for k in keys]

def levels(base,new):
    delta=max(-min(base),min(127-max(base),new-max(base)))
    return [v+delta for v in base]

def diagnostics(snap):
    d=snap[1]
    lines=[f"Scarlett 6i6 Gen 2  ·  Sync {d.get('Sync Status','?')}  ·  {30 if 'Level Meter' in snap[3] else 0} meters"]
    for i in range(1,5):
        key=next((k for k in d if k.startswith(f'Line {i:02} (')),None)
        if key:lines.append(f"OUT {i}   {d[f'Analogue Output {i:02}']}   {d[key]-127} dB   Mute {d[f'Line {i:02} Mute']}")
    return '\n'.join(lines)

def publish(app,snap):
    window=getattr(app,'settings_win',None)
    if window and hasattr(window,'diagnostic'):window.diagnostic.set_text(diagnostics(snap))
    states=values(snap,mute)
    left,right=values(snap,vol)
    mode=states[0] if states[0]==states[1] else 'mixed'
    gain=f'{left-127} {right-127}' if access.live(app,snap[0]) else 'locked'
    notify(app,f'{mode} {gain}')

def commit(app,api,snap,keys,new):
    access.require(app,snap[0])
    with access.transaction(app):
        return _commit(app,api,snap,keys,new)

def _commit(app,api,snap,keys,new):
    if keys not in (vol,mute):raise ValueError(keys)
    delta={k:v for k,v in zip(keys,new) if snap[1][k]!=v}
    if delta:api.write(snap,delta)
    result=api.read()
    if keys==mute:
        import listen
        listen.clear_output(result)
    publish(app,result)
    m=getattr(app,'mixer',None)
    if m and hasattr(m,'d') and m.snap[0]==result[0]:
        changes=m.changes()
        # Keep unrelated previews and respect a staged output edit until explicitly applied.
        if all(m.snap[1][k]==v for k,v in result[1].items() if k not in vol+mute):
            m.snap=result
            import listen
            m.modes,saved=listen.restore(result)
            m.base={**result[1],**saved}
            m.d={**m.base,**{k:v for k,v in changes.items() if k not in keys or v!=result[1][k]}}
            m.show(m.page)
    return result

def wheel(app,api,steps):
    try:
        snap=api.read()
        base=values(snap,vol)
        change=max(-min(base),min(steps,127-max(base)))
        if change:
            result=commit(app,api,snap,vol,[v+change for v in base])
            if getattr(app,'volume_win',None):
                app.volume_win.sync_volume(result)
    except Exception as e:
        error(app,e)

def action(app,api,toggle=False):
    try:
        snap=api.read()
        access.require(app,snap[0])
        if toggle:
            state='off' if values(snap,mute)==['on','on'] else 'on'
            snap=commit(app,api,snap,mute,[state,state])
            if not getattr(app,'volume_win',None):return
            app.volume_win.close()
    except Exception as e:
        notify(app,'unknown')
        error(app,e)
        return
    p=panel(app,'volume_win','Monitorlautstärke')
    if not p:return
    w,b=p
    b.add_css_class('section')
    b.add_css_class('output')
    base=values(snap,vol)
    text=G.Label()
    text.add_css_class('title-2')
    b.append(text)
    slider=G.Scale.new_with_range(G.Orientation.HORIZONTAL,0,127,1)
    slider.set_value(max(base))
    slider.set_draw_value(False)
    b.append(slider)
    import monitors
    b.append(monitors.numeric(slider))
    switch=G.ToggleButton(label=tr('Monitore stummschalten'),active=values(snap,mute)==['on','on'])
    b.append(switch)
    b.append(G.Label(label=tr('Direkt am Gerät · OUT 1 + 2 und Kopfhörer 1')))
    pending=None
    def draw():
        l,r=levels(base,round(slider.get_value()))
        text.set_text(f'L  {l-127} dB     R  {r-127} dB')
    def send(keys,new):
        nonlocal snap
        try:
            snap=commit(app,api,snap,keys,new)
            sync_volume(snap)
        except Exception as e:
            w.close()
            error(app,e)
    def flush():
        nonlocal pending
        pending=None
        send(vol,levels(base,round(slider.get_value())))
        return False
    def cancel(*_):
        nonlocal pending
        if pending:GLib.source_remove(pending)
        pending=None
    def move(*_):
        nonlocal pending
        draw()
        cancel()
        pending=GLib.timeout_add(85,flush)
    handler=slider.connect('value-changed',move)
    def sync_volume(result):
        nonlocal snap,base
        cancel()
        snap=result
        base=values(result,vol)
        with switch.handler_block(switch_handler):
            switch.set_active(values(result,mute)==['on','on'])
        with slider.handler_block(handler):
            slider.set_value(max(base))
        draw()
    w.sync_volume=sync_volume
    switch_handler=switch.connect('toggled',lambda s:send(mute,['on' if s.get_active() else 'off']*2))
    w.connect('hide',cancel)
    draw()
    app.volume_seen=snap
    publish(app,snap)
    w.present()

def error(app,e):
    p=panel(app,'fault','scarlett-py')
    if p:
        w,b=p
        b.append(G.Label(label=tr('Ausgänge prüfen. Änderung eventuell unvollständig.'),wrap=True))
        b.append(G.Label(label=tr(str(e)),wrap=True))
        w.present()
