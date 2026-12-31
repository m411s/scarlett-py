"""Stereo pairing for unique analogue, playback and S/PDIF sources."""
from gi.repository import Gtk as G
from prefs import tr

DIGITAL=[('PCM',i) for i in (1,3,5)]+[('S/PDIF',1)]

def keys(data,bus,first,source='Analogue'):
    sources=[data[f'Mixer Input {i:02}'] for i in range(1,19)]
    names=[f'{source} {i}' for i in (first,first+1)]
    if any(sources.count(s)!=1 for s in names):return ()
    return tuple(f'Mix {b} Input {sources.index(s)+1:02}' for s in names for b in bus)

def ready(m,bus,first,source='Analogue'):
    k=keys(m.d,bus,first,source)
    return bool(k) and k==keys(m.base,bus,first,source)

def compatible(m,bus,k):
    flags=m.modes.get(bus,{})
    return flags.get(int(k[0][-2:]))==flags.get(int(k[2][-2:]))

def stereo(m,bus,first,source='Analogue'):
    k=keys(m.base,bus,first,source)
    if not k or not compatible(m,bus,k):return False
    a,b,c,d=(m.d[x] for x in k)
    return b==c==0 and m.links.get((bus,source,first),a==d and a>0)

def group(m,on):
    for bus in ('AB','CD','EF','GH','IJ'):
        for source,n in DIGITAL:
            k=keys(m.d,bus,n,source)
            if not k:continue
            a,b,c,d=(m.d[x] for x in k)
            if not on or (b==c==0 and a==d and compatible(m,bus,k)):
                m.links[bus,source,n]=on

def set_mode(m,bus,first,linked,refresh=True,source='Analogue'):
    k=keys(m.d,bus,first,source)
    if not ready(m,bus,first,source):return False
    if linked and not compatible(m,bus,k):
        m.notice.set_text(tr('Zuerst Mute und Solo beider Kanäle angleichen.'))
        return False
    a,b,c,d=(m.d[x] for x in k)
    left,right=max(a,b),max(c,d)
    gain=min(left,right)
    gains=(gain,0,0,gain) if linked else (left,left,right,right)
    if not m.live_controls(dict(zip(k,gains))):return False
    m.links[bus,source,first]=linked
    if refresh:m.show(m.page)
    return True

def split(m,key):
    bus=next(b for b in ('AB','CD','EF','GH','IJ') if key[4] in b)
    for source,n in [('Analogue',1),('Analogue',3),*DIGITAL]:
        if key in keys(m.d,bus,n,source):
            m.links[bus,source,n]=False

def controls(m,bus):
    row=G.Box(spacing=12)
    if m.page!='Mixer':row.append(G.Label(label='Mix '+bus[0]+' + '+bus[1]))
    for first in (1,3):
        row.append(G.Label(label=f'IN {first} + {first+1}',hexpand=True,xalign=1))
        choices=G.Box()
        choices.add_css_class('linked')
        k=keys(m.d,bus,first)
        paired=stereo(m,bus,first)
        for linked,text in [(False,'2 × Mono'),(True,'Stereo')]:
            b=G.Button(label=text)
            b.set_sensitive(ready(m,bus,first))
            b.set_tooltip_text(tr(('Links / rechts mit gemeinsamem Fader. Der tiefere Pegel gilt.' if linked else
                'Zwei einzelne Fader. Beide Eingänge werden mittig platziert.') if k else
                'Beide Eingänge in der Matrix je einmal zuweisen.'))
            if k and paired==linked:b.add_css_class('selected')
            b.connect('clicked',lambda _,i=first,l=linked:l!=stereo(m,bus,i) and set_mode(m,bus,i,l))
            choices.append(b)
        row.append(choices)
    return row
