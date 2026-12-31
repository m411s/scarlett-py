"""Shared mixer page components. The views bind to existing ALSA controls."""
from gi.repository import Gtk as G
from prefs import tr


def box(*items, vertical=False, gap=10, equal=False):
    b=G.Box(orientation=G.Orientation.VERTICAL if vertical else G.Orientation.HORIZONTAL,
            spacing=gap, homogeneous=equal)
    for child in items:
        b.append(child)
    return b


def text(title, style='', expand=False):
    widget=G.Label(label=tr(title),xalign=0,hexpand=expand)
    if style:
        widget.add_css_class(style)
    if style=='caption':
        widget.set_wrap(True)
    return widget


def panel(title, accent, *children):
    line=G.Box(width_request=4,height_request=18,valign=G.Align.CENTER)
    line.add_css_class('stripe')
    heading=box(line,text(title,'section-title',True),gap=8)
    result=box(heading,*children,vertical=True)
    result.add_css_class('section')
    result.add_css_class(accent)
    return result


def columns(*children):
    return box(*children,equal=True,gap=12)


def table(titles, rows):
    grid=G.Grid(column_spacing=16,row_spacing=9,hexpand=True)
    for col,title in enumerate(titles):
        grid.attach(text(title,'caption'),col,0,1,1)
    for n,items in enumerate(rows,1):
        for col,widget in enumerate(items):
            grid.attach(widget,col,n,1,1)
    return grid


def bus_picker(m):
    buttons=box(text('MIX','sub'),gap=6)
    for bus in ('AB','CD','EF','GH','IJ'):
        button=G.Button(label=' + '.join(bus))
        if m.bus==bus:
            button.add_css_class('selected')
        def switch(_,value=bus):
            m.bus=value
            m.show(m.page)
        button.connect('clicked',switch)
        buttons.append(button)
    buttons.navigation=True
    buttons.add_css_class('buses')
    return buttons


def routing(m,title,accent,keys,prefix):
    rows=[]
    for i,k in enumerate(keys,1):
        source=m.control(k)
        source.set_size_request(145,-1)
        rows.append((text(f'{prefix} {i}','tag'),text(m.base[k]),source,m.meters.line(k)))
    controls=table(['Ziel','Aktuell','Neue Quelle','Pegel'],rows)
    if accent=='usb':
        return panel(title,accent,text('Signal zum Rechner   /   PipeWire bleibt unverändert','caption'),controls)
    return panel(title,accent,controls)
