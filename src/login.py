"""Shared XDG login preference for the mixer and tray."""
import os
from pathlib import Path

root=Path(__file__).resolve().parent
entry=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'autostart/io.github.m411s.ScarlettPy.desktop'
def autostart(enabled):
    if enabled:
        entry.parent.mkdir(parents=True,exist_ok=True)
        tmp=entry.with_suffix('.tmp')
        tmp.write_text(f"""[Desktop Entry]
Type=Application
Name=scarlett-py
Comment=scarlett-py im Infobereich starten
Exec=/usr/bin/python3 "{root}/scarlett_py.py" --tray
Icon={root}/scarlett-py.svg
X-GNOME-Autostart-enabled=true
""")
        tmp.replace(entry)
    else:
        entry.unlink(missing_ok=True)
