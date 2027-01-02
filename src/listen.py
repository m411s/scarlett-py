"""Live mix isolation. Keep the undimmed values separate from actual ALSA levels."""
from pathlib import Path
import json,re
from gi.repository import Gtk as G
from prefs import tr,path

OUTPUT='OUT'
SECOND='OUT34'
OUTPUTS=(OUTPUT,SECOND)
def line(i):return f'Line {i:02} Mute'

def filename(dev):
    serial=Path(f'/sys/class/sound/card{dev[0]}/device/../serial').read_text().strip()
    if not re.fullmatch('[A-Za-z0-9_-]+',serial):raise ValueError('USB serial')
    return path.parent/f'listen-{serial}.json'

def restore(snap):
    dev,raw,*_=snap
    try:doc=json.loads(filename(dev).read_text())
    except (OSError,ValueError):return {},{}
    modes,base={},{}
    for bus,entry in doc.items():
        if bus not in ('AB','CD','EF','GH','IJ',*OUTPUTS):continue
        if any(raw.get(k)!=v for k,v in entry['expected'].items()):continue
        modes[bus]={int(i):v for i,v in entry['modes'].items()}
        base.update(entry['base'])
    return modes,base

def masked(data,modes):
    result=data.copy()
    doc={}
    for bus,flags in modes.items():
        if not flags:continue
        solo='S' in flags.values()
        base,expected={},{}
        for i in (range(3,5) if bus==SECOND else range(1,3) if bus in OUTPUTS else range(1,19)):
            if bus not in OUTPUTS:
                source=f'Mixer Input {i:02}'
                expected[source]=data[source]
                if data[source]=='Off':continue
            if flags.get(i)!='M' and (not solo or flags.get(i)=='S'):continue
            for k in ([line(i)] if bus in OUTPUTS else [f'Mix {b} Input {i:02}' for b in bus]):
                base[k]=data[k]
                result[k]=expected[k]='on' if bus in OUTPUTS else 0
        doc[bus]=dict(modes=flags,base=base,expected=expected)
    return result,doc

def clear_output(snap):
    # The tray's global monitor mute supersedes individual output isolation.
    state=filename(snap[0])
    if not state.exists():return
    doc=json.loads(state.read_text())
    if OUTPUT in doc:
        del doc[OUTPUT]
        tmp=state.with_suffix('.tmp')
        tmp.write_text(json.dumps(doc))
        tmp.replace(state)

def clear(m):
    try:
        apply(m,m.base,{})
        import quick
        quick.publish(m.win.get_application(),m.snap)
        m.show(m.page)
    except Exception as e:
        m.notice.set_text(tr(str(e)))

def master_mute(m,bus=OUTPUT):
    modes={k:v for k,v in m.modes.items() if k!=bus}
    first=3 if bus==SECOND else 1
    keys=[line(first),line(first+1)]
    value='off' if all(m.snap[1][k]=='on' for k in keys) else 'on'
    try:
        apply(m,{**m.base,**dict.fromkeys(keys,value)},modes)
        m.d.update(dict.fromkeys(keys,value))
        import quick
        quick.publish(m.win.get_application(),m.snap)
        m.show(m.page)
    except Exception as e:
        m.notice.set_text(tr(str(e)))

def apply(m,logical,modes):
    import access
    m.require_live()
    with access.transaction(m.win.get_application()):
        _apply(m,logical,modes)

def _apply(m,logical,modes):
    if modes and any(k.startswith('Mixer Input') and logical[k]!=m.base[k] for k in logical):
        raise RuntimeError(tr('Zuerst Mute und Solo aufheben.'))
    raw,doc=masked(logical,modes)
    delta={k:v for k,v in raw.items() if m.snap[1][k]!=v}
    # Attenuate before restoring any other path.
    def priority(item):
        k,v=item
        if isinstance(v,int):return v>m.snap[1][k]
        return v!='on'
    delta=dict(sorted(delta.items(),key=priority))
    state=filename(m.snap[0]) if doc or m.modes else None
    if state:
        state.parent.mkdir(parents=True,exist_ok=True)
        temp=state.with_suffix('.tmp')
        temp.write_text(json.dumps(doc))
    m.write_live(m.snap,delta)
    if state:temp.replace(state)
    m.snap=(m.snap[0],raw,*m.snap[2:])
    m.modes=modes
    m.base=logical.copy()

def toggle(m,bus,slots,mode):
    if bus in OUTPUTS and len(slots)==2 and mode=='M':
        return master_mute(m,bus)
    modes={k:v.copy() for k,v in m.modes.items()}
    flags=modes.setdefault(bus,{})
    data=m.base.copy()
    if bus in OUTPUTS:
        solo=mode=='S' and not all(flags.get(i)=='S' for i in slots)
        for i in slots:
            if mode=='M':
                data[line(i)]='off' if data[line(i)]=='on' else 'on'
            else:
                data[line(i)]='off'
            if solo:flags[i]='S'
            else:flags.pop(i,None)
    elif all(flags.get(i)==mode for i in slots):
        for i in slots:flags.pop(i,None)
    else:
        for i in slots:flags[i]=mode
    if not flags:modes.pop(bus)
    try:
        apply(m,data,modes)
        if bus in OUTPUTS:
            for i in slots:m.d[line(i)]=data[line(i)]
            import quick
            quick.publish(m.win.get_application(),m.snap)
        m.show(m.page)
    except Exception as e:
        m.notice.set_text(tr(str(e)))

def controls(m,bus,slots):
    box=G.Box(spacing=3,homogeneous=True)
    flags=m.modes.get(bus,{})
    live=bus in OUTPUTS or all(m.d[f'Mixer Input {i:02}']==m.snap[1][f'Mixer Input {i:02}'] for i in slots)
    for mode,name in [('M','Mute'),('S','Solo')]:
        b=G.Button(label=mode,hexpand=True)
        b.add_css_class('ms')
        b.set_sensitive(live)
        b.set_tooltip_text(name+' · '+tr('Sofort am Gerät') if live else tr('Zuerst die Quellen übernehmen.'))
        active=[flags.get(i)==mode for i in slots]
        if bus in OUTPUTS and mode=='M':
            data=m.snap[1] if len(slots)>1 else m.base
            active=[data[line(i)]=='on' for i in slots]
        if any(active):
            b.add_css_class('muted' if mode=='M' else 'solo')
            if not all(active):b.set_label(mode+'·')
        elif mode=='M' and 'S' in flags.values() and not any(flags.get(i)=='S' for i in slots):
            b.add_css_class('dimmed')
        b.connect('clicked',lambda _,mode=mode:toggle(m,bus,slots,mode))
        box.append(b)
    return box
