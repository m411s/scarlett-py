from prefs import tr
import sections as ui
"""Read-only ALSA meters for the 2nd generation Scarlett 6i6."""
import ctypes as C
import math
import threading
import time
from gi.repository import Gtk as G, GLib

lib=C.CDLL('libasound.so.2')
P=C.c_void_p
U=C.c_uint
def bind(name,restype,*args):
    f=getattr(lib,'snd_ctl_'+name)
    f.argtypes=args
    f.restype=restype
    return f

op=bind('open',C.c_int,C.POINTER(P),C.c_char_p,C.c_int)
close=bind('close',C.c_int,P)
alloc=bind('elem_value_malloc',C.c_int,C.POINTER(P))
free=bind('elem_value_free',None,P)
setid=bind('elem_value_set_numid',None,P,U)
read=bind('elem_read',C.c_int,P,P)
integer=bind('elem_value_get_integer',C.c_long,P,U)
enum=bind('elem_value_get_enumerated',U,P,U)

def check(result):
    if result<0: raise OSError(result)

# ALSA destination order: analogue, S/PDIF, mixer, USB capture
routes=([f'Analogue Output {i:02}' for i in range(1,5)]+
        [f'S/PDIF Output {i}' for i in range(1,3)]+
        [f'Mixer Input {i:02}' for i in range(1,19)]+
        [f'PCM {i:02}' for i in range(1,7)])

def stream(snapshot,stop,device):
    dev,_,opts,ids=snapshot
    h,v=P(),P()
    check(op(C.byref(h),('hw:'+dev[0]).encode(),0))
    try:
        check(alloc(C.byref(v)))
        def fetch(k):
            setid(v,int(ids[k]))
            check(read(h,v))
        refresh=0
        while not stop.is_set():
            if time.monotonic()>=refresh:
                if device()!=dev: raise OSError('USB')
                mapping={}
                for i,k in enumerate(routes):
                    fetch(k)
                    mapping[opts[k][enum(v,0)]]=i
                refresh=time.monotonic()+0.5
            fetch('Level Meter')
            levels=[integer(v,i) for i in range(30)]
            if not all(0<=n<=4095 for n in levels):raise ValueError('Meter')
            yield {**{k:levels[i] for k,i in mapping.items()},
                   **{k:levels[i] for i,k in enumerate(routes)}}
            stop.wait(.04)
    finally:
        if v:free(v)
        close(h)

def dbfs(raw):
    return 20*math.log10(raw/4095) if raw else -80

class Bar:
    def __init__(self,name):
        self.level=self.peak=-80
        self.hold=0
        self.box=G.Box(spacing=8,hexpand=True)
        self.box.append(G.Label(label=name,width_chars=8,xalign=0))
        self.area=G.DrawingArea(hexpand=True,content_width=105,content_height=20)
        self.area.set_draw_func(self.draw)
        self.box.append(self.area)
        self.text=G.Label(label='—',width_chars=7,xalign=1)
        self.box.append(self.text)
    def draw(self,area,c,w,h):
        for i in range(40):
            db=-60+1.5*i
            color=(1,.3,.33) if db>=-3 else (1,.75,.22) if db>=-12 else (.45,.76,.57)
            c.set_source_rgb(*(color if self.level>db else (.235,.24,.25)))
            c.rectangle(i*w/40,3,max(1,w/40-2),h-6)
            c.fill()
        if self.peak>-60:
            c.set_source_rgb(1,1,1)
            c.rectangle((60+self.peak)*((w-2)/60),1,2,h-2)
            c.fill()
    def update(self,value,now):
        if value is None:
            self.level=self.peak=-80
            text='—'
        else:
            db=dbfs(value)
            self.level=max(db,self.level-1.6)
            if db>=self.peak or now>=self.hold:
                self.peak=db
                self.hold=now+.85
            text=f'{self.peak:.1f}' if self.peak>-80 else '−∞'
        self.text.set_text(text)
        self.area.queue_draw()

class Meters:
    def __init__(self,mixer,device):
        self.m=mixer
        self.device=device
        self.stop=threading.Event()
        self.bars=[]
        self.state=G.Label(xalign=0)
        self.state.add_css_class('tag')
        mixer.win.connect('close-request',lambda *_:self.stop.set())
        self.timer=None
    def start(self,snap):
        self.stop.set()
        self.stop=threading.Event()
        if self.timer is None:self.timer=GLib.timeout_add(40,self.tick)
        self.latest=(0,{})
        def worker(stop):
            try:
                for values in stream(snap,stop,self.device):
                    if stop.is_set():return
                    self.latest=(time.monotonic(),values)
            except Exception as e:
                if not stop.is_set():
                    print('ALSA meter:',e,flush=True)
                    if self.timer is None:self.timer=GLib.timeout_add(40,self.tick)
        self.latest=(0,{})
        threading.Thread(target=worker,args=(self.stop,),daemon=True).start()
    def reset(self):
        self.bars=[]
        self.state=ui.text('','caption')

    def line(self,key,label=None,info=''):
        bar=Bar('')
        self.bars.append((key,bar))
        bar.box.remove(bar.area)
        bar.box.remove(bar.text)
        bar.text.add_css_class('numeric')
        bar.text.set_width_chars(6)
        bar.area.set_content_height(18)
        readout=ui.box(bar.text,ui.text('dBFS','caption'),gap=4)
        if label is None:
            return ui.box(bar.area,readout)
        header=ui.box(ui.text(label,'tag'),ui.text(info,'caption',True),readout)
        return ui.box(header,bar.area,vertical=True,gap=3)

    def panel(self):
        direct=self.m.page=='Monitore'
        raw=self.m.snap[1]
        inputs=[]
        outputs=[]
        for i in ([3,4] if direct else range(1,5)):
            info=raw.get(f'Line In {i} Level','Line')
            if i<=2:
                info+=' · Pad '+raw[f'Line In {i} Pad']
            inputs.append(self.line(f'Analogue {i}',f'IN {i}',info))
        for i in range(1,3 if direct else 5):
            k=routes[i-1]
            gain=next(v for key,v in raw.items() if key.startswith(f'Line {i:02} ('))
            info=raw[k] if direct else raw[k]+f' · {gain-127} dB'
            if raw[f'Line {i:02} Mute']=='on':
                info+=' · Mute'
            outputs.append(self.line(k,f'OUT {i}  '+('L' if i%2 else 'R'),info))
        top=ui.columns(ui.panel('Analoge Eingänge','input',*inputs),
                       ui.panel('Monitorausgänge' if direct else 'Analoge Ausgänge','output',*outputs))
        if direct:
            return top
        digital=ui.columns(
            ui.panel('S/PDIF IN','digital',*(self.line(f'S/PDIF {i}',f'DIG IN {i}') for i in (1,2))),
            ui.panel('S/PDIF OUT','digital',*(self.line(k,f'DIG OUT {i}',raw[k]) for i,k in enumerate(routes[4:6],1))))
        return ui.box(top,digital,ui.text('Spitzenwerte bleiben 0,85 s sichtbar · Ausgangspegel vor der analogen Absenkung.','caption'),vertical=True)

    def tick(self):
        if not self.m.win.get_visible():
            self.timer=None
            return False
        if not self.m.body.get_visible() or not self.bars:return True
        now=time.monotonic()
        stamp,values=self.latest
        live=now-stamp<1
        status='Eingänge und Ausgänge     •     Spitzen in dBFS' if self.m.page=='Mixer' else ''
        self.state.set_visible(not live or bool(status))
        self.state.set_text(tr(status if live else 'Keine Live-Daten · Neu laden'))
        for k,b in self.bars:b.update(values.get(k) if live else None,now)
        return True
