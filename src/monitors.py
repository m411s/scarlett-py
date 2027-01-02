"""Link the two monitor gain controls without changing routing or mute."""
from gi.repository import Gtk as G
import prefs
from prefs import tr


def gains(keys, data, key, target, linked):
    if not linked:
        return {key: target}
    # Apply one bounded delta, even when dragging the quieter channel.
    delta = target - data[key]
    delta = max(-min(data[k] for k in keys), min(delta, 127 - max(data[k] for k in keys)))
    return {k: data[k] + delta for k in keys}


def toggle(m):
    check = G.CheckButton(label=tr('OUT 1 + 2 · Stereo'), active=prefs.monitor_link)
    check.navigation=True
    check.set_tooltip_text(tr('Ein Fader für beide Ausgänge. Der Pegelunterschied bleibt erhalten.'))

    def changed(widget):
        try:
            prefs.save(prefs.language, prefs.theme, linked=widget.get_active())
        except OSError as error:
            with widget.handler_block(handler):
                widget.set_active(prefs.monitor_link)
            m.notice.set_text(str(error))
        else:
            m.show(m.page)

    handler = check.connect('toggled', changed)
    return check


def bind(m, keys, key, scale, display):
    def moved(widget):
        reference = max(keys, key=m.d.get) if key is None else key
        values = gains(keys, m.d, reference, round(widget.get_value()), prefs.monitor_link)
        m.live_controls(values)
        # Reflect the actual levels after clamping or a rejected edit.
        sync(m)

    handler = scale.connect('value-changed', moved)
    m.monitor_faders[key] = (scale, handler, display)


def numeric(scale,mix=False):
    entry=G.Entry(width_chars=7,max_width_chars=8,xalign=.5)
    entry.add_css_class('numeric')
    entry.set_tooltip_text('dB · Enter')
    zero,factor=(160,2) if mix else (127,1)
    def refresh(*_):
        entry.set_text(f'{(round(scale.get_value())-zero)/factor:g} dB')
    def submit(*_):
        try:
            raw=round(float(entry.get_text().removesuffix('dB').strip().replace(',','.'))*factor)+zero
            if scale.is_sensitive() and 0<=raw<=scale.get_adjustment().get_upper():scale.set_value(raw)
        except (OverflowError,ValueError):pass
        refresh()
        entry.select_region(0,-1)
    entry.connect('activate',submit)
    focus=G.EventControllerFocus()
    focus.connect('enter',lambda *_:entry.select_region(0,-1))
    focus.connect('leave',refresh)
    entry.add_controller(focus)
    scale.connect('value-changed',refresh)
    scale.bind_property('sensitive',entry,'sensitive',1<<1)
    refresh()
    return entry

def master(m, compact=False):
    import quick,listen,sections
    text=G.Label()
    muted=all(m.snap[1][k]=='on' for k in quick.mute)
    mute=G.ToggleButton(label=tr('Monitore stummschalten'),active=muted)
    mute.add_css_class('choice')
    mute.connect('clicked',lambda *_:listen.master_mute(m))

    def show_levels():
        l,r=(m.d[k] for k in quick.vol)
        text.set_text(f'L {l-127}   R {r-127} dB')
        return max(l,r)
    if compact:
        m.refresh_master=show_levels
        show_levels()
        return sections.box(mute,text,gap=6)
    slider=G.Scale.new_with_range(G.Orientation.HORIZONTAL,0,127,1)
    slider.set_size_request(108,-1)
    slider.set_hexpand(True)

    def move(w):
        data=gains(quick.vol,m.d,max(quick.vol,key=m.d.get),round(w.get_value()),True)
        m.live_controls(data)
        sync(m)

    handler=slider.connect('value-changed',move)
    def refresh():
        with slider.handler_block(handler):
            slider.set_value(show_levels())
    m.refresh_master=refresh
    refresh()
    return sections.box(G.Label(label='OUT 1 + 2'),slider,numeric(slider),mute,text,gap=6)


def sync(m):
    import quick
    for k,(scale,handler,draw) in m.monitor_faders.items():
        value=max(m.d[key] for key in quick.vol) if k is None else m.d[k]
        with scale.handler_block(handler):
            scale.set_value(value)
        draw(value)
    if m.refresh_master:m.refresh_master()
