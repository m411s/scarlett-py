"""Non-blocking GTK update controls, independent of mixer and display preferences."""
import os
import sys
import threading
from gi.repository import GLib, Gtk as G
import prefs
from prefs import tr
import sections as ui
import updates
import recovery


class Controller:
    def __init__(self, app):
        self.app = app
        self.path = prefs.path.with_name("auto-update")
        try:
            self.automatic = self.path.read_bytes() != b"off"
        except FileNotFoundError:
            self.automatic = True
        except OSError:
            self.automatic = False
        self.release = None
        self.message = ""
        self.error = ""
        self.busy = False
        self.ready = False
        self.timer = None

    def schedule(self, seconds=60):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        if self.automatic and not self.ready:
            self.timer = GLib.timeout_add_seconds(seconds, self.tick)

    def tick(self):
        self.timer = None
        self.check()
        return False

    def refresh(self):
        import quick
        win = getattr(self.app, "settings_win", None)
        if win:
            self.render(win.update_panel)
        available = updates.newer(self.release) and not self.ready
        if hasattr(self.app, "mixer"):
            self.app.mixer.settings.set_label(tr("Update verfügbar" if available else "Einstellungen"))
        quick.notify(self.app, "update-yes" if available else "update-no")

    def toggle(self, button):
        on = button.get_active()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text("on" if on else "off")
            tmp.replace(self.path)
            self.automatic = on
            self.schedule()
            self.error = ""
        except OSError as error:
            self.error = str(error)
        self.refresh()

    def check(self, install=False):
        if self.ready or self.busy:
            return
        self.busy = True
        self.schedule(4 * 3600)
        self.error = ""
        self.message = "Wird heruntergeladen und geprüft…" if install else "GitHub wird geprüft…"
        self.refresh()
        self.app.hold()

        def worker():
            try:
                result = updates.install(self.release) if install else updates.latest()
                GLib.idle_add(self.finish, install, result, "")
            except Exception as error:
                GLib.idle_add(self.finish, install, None, str(error) or type(error).__name__)

        threading.Thread(target=worker, daemon=not install).start()

    def finish(self, install, result, error):
        self.busy = False
        self.error = error
        if error:
            self.message = "Update fehlgeschlagen"
        elif install:
            self.ready = True
            self.schedule()
            self.message = "Installiert. Neustart ausstehend."
        else:
            self.release = result
            self.message = ("Noch kein Release veröffentlicht" if not result else
                            "Update verfügbar" if updates.newer(result) else "Auf dem neuesten Stand")
        self.refresh()
        self.app.release()
        return False

    def restore(self, _):
        if self.busy or self.ready:
            return
        try:
            recovery.restore(updates.ROOT)
            self.ready = True
            self.schedule()
            self.error = ""
            self.message = "Vorherige Version wiederhergestellt. Neustart ausstehend."
        except Exception as error:
            self.error = str(error)
        self.refresh()

    def restart(self, _):
        mixer = getattr(self.app, "mixer", None)
        if ((mixer and (getattr(mixer, "modes", None) or
                        (hasattr(mixer, "d") and mixer.changes())))
                or any(w.get_modal() for w in self.app.get_windows())):
            self.message = "Vor dem Neustart Änderungen abschliessen und Mute/Solo aufheben."
            self.refresh()
            return
        args = ["--tray"] if self.app.background else []
        try:
            os.execv(sys.executable, [sys.executable, str(updates.ROOT / "scarlett_py.py"), *args])
        except OSError as error:
            self.error = str(error)
            self.refresh()

    def render(self, box):
        while child := box.get_first_child():
            box.remove(child)
        summary = f"{tr('Installiert')}  v{updates.VERSION}"
        if self.release:
            summary += f"    {tr('Neuester Release')}  {self.release['tag_name']}"
        box.append(ui.text(summary, "caption"))
        if self.message:
            box.append(ui.text(self.message, "caption"))
        if self.error:
            box.append(ui.text(self.error, "caption"))
        auto = G.CheckButton(label=tr("Automatisch nach Updates suchen"), active=self.automatic)
        auto.connect("toggled", self.toggle)
        box.append(auto)
        check = G.Button(label=tr("Nach Updates suchen"), sensitive=not self.busy and not self.ready)
        check.connect("clicked", lambda _: self.check())
        row = ui.box(check)
        if self.ready:
            button = G.Button(label=tr("Jetzt neu starten"))
            button.connect("clicked", self.restart)
            row.append(button)
        elif updates.newer(self.release) and not self.busy:
            button = G.Button(label=tr("Jetzt aktualisieren"))
            button.connect("clicked", lambda _: self.check(True))
            row.append(button)
        box.append(row)
        if not self.ready and not self.busy and (updates.ROOT / recovery.PREVIOUS).is_file():
            restore = G.Button(label=tr("Vorherige Version wiederherstellen"))
            restore.connect("clicked", self.restore)
            box.append(restore)
        if self.release and self.release.get("body"):
            expander = G.Expander(label=tr("Versionshinweise"))
            expander.set_child(G.Label(label=self.release["body"], wrap=True, selectable=True,
                                       xalign=0, max_width_chars=62))
            box.append(expander)
