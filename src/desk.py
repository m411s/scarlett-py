import prefs
import listen
import monitors
import pairs
from prefs import tr
from gi.repository import Gtk as G
from meters import Bar

def brand():
    def draw(widget,ctx,width,height):
        red=prefs.scheme=='scarlett'
        ctx.set_source_rgb(*((.84,.09,.19) if red else (.77,.79,.81)))
        from math import pi
        for x,y,angle in ((25,9,-pi/2),(25,25,0),(9,25,pi/2),(9,9,pi)):
            ctx.arc(x,y,9,angle,angle+pi/2)
        ctx.fill()
        ctx.set_source_rgb(*((1,1,1) if red else (.12,.13,.14)))
        for x,y in [(9,12),(17,21),(25,15)]:
            ctx.rectangle(x-1,7,2,20)
            ctx.rectangle(x-3,y-3,6,7)
        ctx.fill()
    icon=G.DrawingArea(content_width=34,content_height=34,valign=G.Align.CENTER)
    icon.set_draw_func(draw)
    return icon

def ruler(output):
    def draw(widget,ctx,width,height):
        color=widget.get_color()
        low,high=(-127,0) if output else (-80,12)
        ctx.set_font_size(10)
        for db in (-120,-100,-80,-60,-48,-36,-24,-18,-12,-6,0,6,12):
            if not low<=db<=high:continue
            y=height-16-(height-32)*(db-low)/(high-low)
            major=db%12==0 or db<=-80
            ctx.set_source_rgba(color.red,color.green,color.blue,.76)
            ctx.rectangle(0,y,7 if major else 4,1)
            ctx.fill()
            if major:
                ctx.move_to(10,y+3)
                ctx.show_text(f"+{db}" if db>0 else str(db))
    area=G.DrawingArea(content_width=34,vexpand=True)
    area.set_draw_func(draw)
    return area

class Vertical(Bar):
    def __init__(self):
        super().__init__("")
        self.box.remove(self.area)
        self.box.remove(self.text)
        self.text.set_xalign(.5)
        self.text.set_width_chars(5)
        self.text.add_css_class('numeric')
        self.area.set_content_width(13)
        self.area.set_content_height(164)
        self.area.set_hexpand(False)
        self.area.set_vexpand(True)
    def draw(self,area,c,w,h):
        for i in range(60):
            db=i-60
            rgb=(1,.22,.32) if db>=-3 else (1,.74,.2) if db>=-12 else (.45,.76,.57)
            c.set_source_rgb(*(rgb if self.level>db else (.235,.24,.25)))
            c.rectangle(0,h-(i+1)*h/60,w,h/60-.7)
            c.fill()
        if self.peak>-60:
            c.set_source_rgb(1,1,1)
            c.rectangle(0,-self.peak*(h-2)/60,w,2)
            c.fill()

def stack(*items,style='',vertical=True,gap=6):
    box=G.Box(orientation=G.Orientation.VERTICAL if vertical else G.Orientation.HORIZONTAL,spacing=gap)
    for item in items:box.append(item)
    if style:box.add_css_class(style)
    return box

def title(text,style=''):
    l=G.Label(label=tr(text))
    if style:l.add_css_class(style)
    return l

def desk(m,button):
    m.meters.bars=[]
    m.meters.state=title('','tag')
    first_out=prefs.output_pair+1
    output_ids=(first_out,first_out+1)
    output_bus=listen.OUTPUT if first_out==1 else listen.SECOND
    signals=[f'Analogue Output {i:02}' for i in output_ids]
    dest=[m.base[key] for key in signals]
    def choose_outputs(first):
        try:
            prefs.save(prefs.language,prefs.theme,selected=first-1)
            m.show('Mixer')
        except OSError as error:
            m.notice.set_text(str(error))
    def select(bus):
        m.bus=bus
        m.show('Mixer')
    tabs=stack(vertical=False,style="buses",gap=5)
    for bus in ['AB','CD','EF','GH','IJ']:
        b=button(bus[0]+' + '+bus[1],lambda bus=bus:select(bus))
        b.navigation=True
        if m.bus==bus:b.add_css_class('selected')
        tabs.append(b)
    tabs.prepend(title('MIX   ','sub'))
    buses=tabs
    tabs=stack(title('OUT','sub'),vertical=False,gap=5)
    for first in (1,3):
        choice=button(f'{first} + {first+1}',lambda first=first:choose_outputs(first))
        choice.navigation=True
        if first==first_out:choice.add_css_class('selected')
        tabs.append(choice)
    tabs.append(monitors.toggle(m,first_out))
    channels=G.MenuButton(label=tr('Kanäle'))
    tabs.append(channels)
    pop=G.Popover()
    channels.set_popover(pop)
    choices=stack(title(tr('Stereopaare')+'   ·   '+m.bus,'channel'),gap=12)
    for edge in ('top','bottom','start','end'):
        getattr(choices,'set_margin_'+edge)(10)
    pop.set_child(choices)
    def link(check,first):
        pairs.group(m,check.get_active())
        refresh_digital()
        rebuild()
        m.update()
    analogue=G.Grid(row_spacing=5,column_spacing=4,column_homogeneous=True)
    choices.append(analogue)
    def choose(first,linked):
        if linked!=pairs.stereo(m,m.bus,first):
            if not pairs.set_mode(m,m.bus,first,linked,refresh=False):return
            refresh_pairs()
            pair_row()
            rebuild()
            m.update()
    def refresh_pairs():
        for r,n in enumerate((1,3)):
            for col in range(3):
                b=analogue.get_child_at(col,r)
                if pairs.stereo(m,m.bus,n)==(col==2):b.add_css_class('selected')
                else:b.remove_css_class('selected')
    for r,n in enumerate((1,3)):
        for col,text in enumerate((str(n),str(n+1),f'{n}–{n+1}')):
            b=G.Button(label=text)
            b.add_css_class('pair')
            b.set_sensitive(pairs.ready(m,m.bus,n))
            b.set_tooltip_text(('Stereo' if col==2 else '2 × Mono') if b.get_sensitive() else tr('Zuerst die Quellen übernehmen.'))
            b.connect('clicked',lambda _,n=n,linked=col==2:choose(n,linked))
            analogue.attach(b,col,r,1,1)
    refresh_pairs()
    choices.append(G.Separator())
    digital=G.CheckButton(label=tr('USB / S/PDIF gruppieren'),active=any(pairs.stereo(m,m.bus,n,src) for src,n in pairs.DIGITAL))
    group_handler=digital.connect('toggled',link,None)
    choices.append(digital)
    selectors=[]
    def refresh_digital():
        for src,n,choice,handler in selectors:
            with choice.handler_block(handler):
                choice.set_active(pairs.stereo(m,m.bus,n,src))
    def digital_pair(choice,src,n):
        if pairs.set_mode(m,m.bus,n,choice.get_active(),False,src):
            rebuild()
        with digital.handler_block(group_handler):
            digital.set_active(any(pairs.stereo(m,m.bus,i,s) for s,i in pairs.DIGITAL))
        refresh_digital()
    for src,n in pairs.DIGITAL:
        name='USB' if src=='PCM' else src
        choice=G.CheckButton(label=f'{name} {n} + {n+1}')
        choice.set_sensitive(pairs.ready(m,m.bus,n,src))
        handler=choice.connect('toggled',digital_pair,src,n)
        selectors.append((src,n,choice,handler))
        choices.append(choice)
    refresh_digital()
    pair_box=stack(vertical=False)
    def pair_row():
        while item:=pair_box.get_first_child():pair_box.remove(item)
        pair_box.append(pairs.controls(m,m.bus))
    pair_row()
    hint=title(tr('Einzelzahl für zwei Monokanäle, Zahlenpaar für Stereo.'),'sub')
    hint.set_wrap(True)
    hint.set_max_width_chars(32)
    choices.append(hint)
    strips=stack(vertical=False,gap=9)
    outputs=stack(vertical=False,gap=9,style="monitors")
    def strip(name,subtitle,keys,signals,side,output=False):
        peak=stack(vertical=False,gap=2)
        meters=stack(vertical=False,gap=3)
        meters.set_halign(G.Align.CENTER)
        for sig in signals:
            bar=Vertical()
            m.meters.bars.append((sig,bar))
            peak.append(bar.text)
            meters.append(bar.area)
        peak.set_halign(G.Align.CENTER)
        limit=127 if output else 184
        zero=127 if output else 160
        level=G.Scale.new_with_range(G.Orientation.VERTICAL,0,limit,1)
        level.set_inverted(True)
        level.set_has_origin(False)
        level.set_value(max(m.d[k] for k in keys))
        level.set_vexpand(True)
        level.set_size_request(34,172)
        level.add_css_class('fader')

        # For mono strips, preserve the exact L/R offset until the pan changes.
        offset=[max(m.d[k] for k in keys)-m.d[k] for k in keys]
        if not output:
            if side!='mono':
                src,number=signals[0].split()
                m.links[m.bus,src,int(number)]=True
            pan=G.Scale.new_with_range(G.Orientation.HORIZONTAL,-184,184,1)
            pan.set_has_origin(False)
            pan.set_value((offset[0]-offset[1]) if min(m.d[k] for k in keys)>0 else 184*((offset[0]>0)-(offset[1]>0)))
            pan.set_size_request(80,32)
            pan.add_css_class('pan')
            centre=G.Button()
            centre.add_css_class('flat')
            centre.connect('clicked',lambda *_:pan.set_value(0))
            gesture=G.GestureClick()
            gesture.set_button(1)
            gesture.set_propagation_phase(G.PropagationPhase.CAPTURE)
            def reset(g,count,*_):
                if count==2:
                    g.set_state(G.EventSequenceState.CLAIMED)
                    pan.set_value(0)
            gesture.connect('pressed',reset)
            pan.add_controller(gesture)
            def pan_text():
                v=int(pan.get_value())
                centre.set_label('C' if not v else ('L' if v<0 else 'R')+(f' {abs(v)/2:g}' if abs(v)!=184 else ''))
                centre.set_tooltip_text(tr('Mitte'))
                pan.set_tooltip_text(tr('Mitte' if not v else ('L' if v<0 else 'R')+f'  {abs(v)/2:g} dB Differenz'))
            pan_text()
            def moved(w):
                v=round(w.get_value())
                offset[:]=[max(0,v),max(0,-v)]
                pan_text()
                changed(level)
            pan.connect('value-changed',moved)
            pan_row=stack(stack(title('Pan' if side=='mono' else 'Balance','sub'),centre,vertical=False,gap=3),pan,gap=0)
        else:
            pan=title(side,'sub')
            pan.set_size_request(-1,66)
            pan_row=pan
        def changed(w):
            v=round(w.get_value())
            if not output and abs(pan.get_value())==184:
                gains=[v,0] if pan.get_value()<0 else [0,v]
            else:
                gains=[max(0,v-d) for d in offset]
            m.live_controls(dict(zip(keys,gains)))
        if output:
            monitors.bind(m,output_keys,None if len(keys)==2 else keys[0],level,lambda _:None)
        else:
            level.connect('value-changed',changed)
        center=stack(level,ruler(output),meters,vertical=False,gap=5)
        center.set_halign(G.Align.CENTER)
        slots=[int(signal[-2:]) for signal in signals] if output else sorted({int(k[-2:]) for k in keys})
        if not output:
            affected=[f'Mix {bus} Input {i:02}' for i in slots for bus in m.bus]
            affected.extend(f'Mixer Input {i:02}' for i in slots)
            pending=any(m.d[k]!=m.base[k] for k in affected)
            if pending:
                for control in (level,pan,centre):
                    control.set_sensitive(False)
                    control.set_tooltip_text(tr('Zuerst die Kanaländerung übernehmen oder verwerfen.'))
        mute=listen.controls(m,output_bus if output else m.bus,slots)
        hardware=[]
        for signal in signals:
            if signal not in ('Analogue 1','Analogue 2'):continue
            n=signal[-1]
            mode=m.control(f'Line In {n} Level')
            pad=m.control(f'Line In {n} Pad')
            mode.set_tooltip_text('IN '+n+' · Line / Inst · '+tr('Alle Mixe'))
            pad.set_tooltip_text('IN '+n+' · Pad · '+tr('Alle Mixe'))
            controls=stack(mode,title('Pad','sub'),pad,vertical=False,gap=5)
            if len(signals)>1:controls.prepend(title('IN '+n,'sub'))
            controls.set_halign(G.Align.CENTER)
            hardware.append(controls)
        # A shared header height keeps faders and meters aligned.
        if not output:subtitle+='  ·  '+('MONO' if side=='mono' else 'STEREO')
        header=stack(title(subtitle,'category'),title(name,'channel'),*hardware,gap=4)
        headers.add_widget(header)
        value=monitors.numeric(level,not output)
        if not output:
            reset_gain=G.Button(label='0 dB')
            reset_gain.add_css_class('flat')
            reset_gain.connect('clicked',lambda *_:level.set_value(zero))
            reset_gain.set_sensitive(level.get_sensitive())
            readout=stack(value,reset_gain,vertical=False,gap=3)
        else:
            readout=value
            value.set_size_request(-1,34)
        card=stack(header,pan_row,center,peak,readout,mute,style='strip',gap=4)
        if not output and pending:card.set_sensitive(False)
        pans.add_widget(pan_row)
        values.add_widget(readout)
        card.set_hexpand(True)
        if output:card.add_css_class('output')
        elif subtitle.startswith('PLAYBACK'):card.add_css_class('playback')
        elif subtitle.startswith('DIGITAL'):card.add_css_class('digital')
        (outputs if output else strips).append(card)
    output_keys=monitors.keys(m,first_out)
    headers=None
    pans=G.SizeGroup(mode=G.SizeGroupMode.VERTICAL)
    values=G.SizeGroup(mode=G.SizeGroupMode.VERTICAL)
    def rebuild():
        nonlocal headers
        m.monitor_faders={}
        headers=G.SizeGroup(mode=G.SizeGroupMode.VERTICAL)
        m.meters.bars=[]
        for bank in (strips,outputs):
            while bank.get_first_child():bank.remove(bank.get_first_child())
        slots={i:m.base[f'Mixer Input {i:02}'] for i in range(1,19) if m.base[f'Mixer Input {i:02}']!='Off'}
        def keys(i):return [f'Mix {bus} Input {i:02}' for bus in m.bus]
        for src,tag,prefix in [('Analogue','ANALOG','IN'),('S/PDIF','DIGITAL','DIG'),('PCM','PLAYBACK','USB')]:
            for i,s in sorted(list(slots.items()),key=lambda pair:pair[1]):
                if i not in slots or not s.startswith(src+' '):continue
                n=int(s.split()[-1])
                a,b=keys(i)
                j=next((j for j,t in slots.items() if t==f'{src} {n+1}'),None)
                if n%2 and j and pairs.stereo(m,m.bus,n,src):
                    c,d=keys(j)
                    if m.d[b]==m.d[c]==0:
                        strip(f'{prefix} {n} + {n+1}',tag,[a,d],[s,slots.pop(j)],'L     •     R')
                        continue
                strip(f'{prefix} {n}',tag,[a,b],[s],'mono')
        if monitors.linked(first_out):
            strip(f'OUT {first_out} + {first_out+1}','MONITOR  ·  STEREO',output_keys,
                  signals,f'L · {dest[0]}    R · {dest[1]}',True)
        else:
            for side,i in enumerate(output_ids):
                strip(f'OUT {i}','MONITOR',[output_keys[side]],[signals[side]],('L' if side==0 else 'R')+'   ·   '+dest[side],True)
    rebuild()
    strips.set_homogeneous(True)
    scroll=G.ScrolledWindow(child=strips,hexpand=True,propagate_natural_width=False,min_content_width=184)
    scroll.set_policy(G.PolicyType.AUTOMATIC,G.PolicyType.NEVER)
    outputs.set_hexpand(False)
    console=stack(scroll,outputs,vertical=False,gap=16)
    def shift(direction):
        adj=scroll.get_hadjustment()
        adj.set_value(adj.get_value()+direction*stride())
    def stride():
        count=strips.observe_children().get_n_items()
        return max(1,(adj.get_upper()+strips.get_spacing())/max(1,count))
    position=title('','sub')
    arrows=stack(button('◀',lambda:shift(-1)),position,button('▶',lambda:shift(1)),vertical=False)
    arrows.navigation=True
    adj=scroll.get_hadjustment()
    def limits(*_):
        step=stride()
        total=max(1,round(adj.get_upper()/step))
        first=min(total,1+round(adj.get_value()/step))
        last=min(total,first+max(1,round(adj.get_page_size()/step))-1)
        position.set_text(f"{tr('Kanäle')} {first}–{last} / {total}")
        arrows.set_visible(adj.get_upper()>adj.get_page_size()+1)
        arrows.get_first_child().set_sensitive(adj.get_value()>0)
        arrows.get_last_child().set_sensitive(adj.get_value()+adj.get_page_size()<adj.get_upper()-1)
    adj.connect('changed',limits)
    adj.connect('value-changed',limits)
    limits()
    nav=stack(arrows,m.meters.state,vertical=False)
    def adaptive(left,right):
        group=stack(left,right,vertical=False,gap=8)
        def adapt(width):
            minimum=8+sum(w.measure(G.Orientation.HORIZONTAL,-1).minimum for w in (left,right))
            group.set_orientation(G.Orientation.VERTICAL if width<minimum else G.Orientation.HORIZONTAL)
        m.adaptive.append(adapt)
        adapt(m.viewport.get_page_size())
        return group
    return stack(adaptive(buses,tabs),adaptive(pair_box,monitors.master(m,compact=monitors.linked(first_out),first=first_out)),nav,console,gap=6)
