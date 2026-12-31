"""Shared XDG login preference for the mixer and tray."""
import os
from pathlib import Path

root=Path(__file__).resolve().parent
entry=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'autostart/local.matt.Mix66.desktop'
def autostart(enabled):
    if enabled:
        entry.parent.mkdir(parents=True,exist_ok=True)
        tmp=entry.with_suffix('.tmp')
        tmp.write_text(f"""[Desktop Entry]
Type=Application
Name=Mix 6i6
Comment=Mix 6i6 im Infobereich starten
Exec=/usr/bin/python3 "{root}/mix66.py" --tray
Icon={root}/mix66.svg
X-GNOME-Autostart-enabled=true
""")
        tmp.replace(entry)
    else:
        entry.unlink(missing_ok=True)
