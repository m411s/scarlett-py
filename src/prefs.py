import json,os
from pathlib import Path
path=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'scarlett-py/settings.json'
def load():
    global language,theme,scheme,icon,monitor_link,link_34,output_pair,sync_display
    try:data=json.loads(path.read_text())
    except (OSError,ValueError):data={}
    sync_display=data.get('sync_display') is True
    link_34=data.get('link_34') is True
    output_pair=2 if data.get('output_pair')==2 else 0
    monitor_link=data.get('monitor_link') is True
    scheme="graphite" if data.get("scheme")=="graphite" else "scarlett"
    icon=data.get('icon','red')
    if icon not in ('red','white','speaker'):icon='red'
    language='en'  if data.get('language')=='en' else 'de'
    theme=data.get('theme','system')
    if theme not in ('system','dark','light'):theme='system'
shared=path.parent.parent/'scarlett-shared/appearance.json'
def pull():
    global language,theme,scheme,icon
    if not sync_display:return False
    try:
        d=json.loads(shared.read_text())
        values=d['language'],d['theme'],d['icon'],d.get('scheme','scarlett')
    except (OSError,ValueError,TypeError,KeyError):return False
    if values[0] not in ('de','en') or values[1] not in ('system','dark','light') or values[2] not in ('red','white','speaker') or values[3] not in ('scarlett','graphite'):return False
    if values==(language,theme,icon,scheme):return False
    language,theme,icon,scheme=values
    return True
load()
pull()
def save(lang,mode,style=None,linked=None,share=None,colour=None,linked_34=None,selected=None):
    colour=scheme if colour is None else colour
    sync=sync_display if share is None else share
    if sync and (not shared.exists() or (sync_display and (lang,mode,style or icon,colour)!=(language,theme,icon,scheme))):
        shared.parent.mkdir(parents=True,exist_ok=True)
        temp=shared.with_suffix(f'.{os.getpid()}.tmp')
        temp.write_text(json.dumps(dict(language=lang,theme=mode,scheme=colour,icon=style or icon)))
        temp.replace(shared)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(language=lang,theme=mode,scheme=colour,icon=style or icon,sync_display=sync,
                                   link_34=link_34 if linked_34 is None else linked_34,
                                   output_pair=output_pair if selected is None else selected,
                                   monitor_link=monitor_link if linked is None else linked)))
    tmp.replace(path)
    load()
    pull()

words=dict(line.split('|',1) for line in """Nach Updates suchen|Check for updates
Update verfügbar|Update available
Automatisch nach Updates suchen|Check automatically
Installiert|Installed
Neuester Release|Latest release
Versionshinweise|Release notes
Jetzt aktualisieren|Update now
Jetzt neu starten|Restart now
Vorherige Version wiederherstellen|Restore previous version
Vorherige Version wiederhergestellt. Neustart ausstehend.|Previous version restored. Restart when ready.
DEB in der Paketverwaltung öffnen|Open DEB in package manager
DMG laden und öffnen|Download and open DMG
GitHub wird geprüft…|Checking GitHub…
Auf dem neuesten Stand|Up to date
Wird heruntergeladen und geprüft…|Downloading and verifying…
Installiert. Neustart ausstehend.|Installed. Restart when ready.
Installation vor dem Neustart abschliessen.|Finish installation before restarting.
Vor dem Neustart Änderungen abschliessen und Mute/Solo aufheben.|Finish pending edits and clear mute/solo before restarting.
Update fehlgeschlagen|Update failed
Noch kein Release veröffentlicht|No published release yet
App jetzt neu starten?|Start a new session now?
Synchronisiert|Locked
Eine andere App schreibt gerade oder verwendet Mute/Solo.|Another mixer is writing or using mute/solo.
Farbschema|Colour scheme
Sprache, Design, Farbschema und Tray-Symbol teilen|Share language, theme, colour scheme and tray icon
Diagnose|Diagnostics
Kanäle|Channels
Mute / Solo aktiv|Mute / solo active
Mixer beenden?|Quit mixer?
Offene Änderungen werden verworfen.|Pending changes will be discarded.
Mute und Solo sind aktiv. Die aktuellen Pegel bleiben am Gerät erhalten.|Mute or solo is active. The current gains will remain on the device.
Line/Inst und Pad gelten für alle Mixe. Kanalpaare und Solo gelten für den gewählten Mix.|Line/Inst and Pad affect all mixes. Pairing and solo apply to the selected mix.
Neu laden|Reload
Verwerfen|Discard
Nur lesen|Read only
Teilweise|Mixed
Sperren|Lock
Nur lesen  /  Steuerung aktivieren|Read only  /  Enable controls
Scarlett-Steuerung aktivieren?|Enable Scarlett controls?
Live-Steuerung aktivieren|Enable live controls
Nur eine Steuerung gleichzeitig verwenden. Zuerst die Monitorlautstärke reduzieren.|Use one controller at a time. Lower your monitor volume first.
Steuerung für dieses Gerät beim Start automatisch aktivieren|Automatically enable controls for this device at startup
Gilt ab dem nächsten Start, auch im Tray. Nur eine App gleichzeitig zur Steuerung verwenden.|Takes effect at the next launch, including tray startup. Use only one controller at a time.
Für diese Option ein eindeutig erkennbares Scarlett anschliessen.|Connect an identifiable Scarlett to configure startup control.
Mute und Solo aufheben|Clear mix isolation
Zuerst Mute und Solo aufheben.|Clear mute and solo first.
Zuerst Mute und Solo beider Kanäle angleichen.|Match mute and solo before linking.
Externe Einstellungen geladen.|External settings loaded.
Externe Einstellungen geladen. Vorschau verworfen.|External settings loaded. Routing preview reset.
Externe Änderung bei Mute/Solo. Pegel prüfen und neu laden.|External change during solo/mute. Check levels and reload.
Pegel wirken sofort. Einzelne Send-Pegel trennen Stereopaare. Quellen separat übernehmen.|Levels are live. Individual sends split stereo pairs. Apply source changes separately.
Analoge Eingänge|Analogue inputs
Analoge Ausgänge|Analogue outputs
Mixer-Eingänge|Mixer inputs
Ziel|Destination
Aktuell|Current
Neue Quelle|New source
Oberfläche|Interface
Infobereich|System tray
Lautsprecher|Speaker
Gerätesteuerung|Device control
Monitorlautstärke|Monitor volume
Quelle für alle Mixe|Source for all mixes
Spitzenwerte bleiben 0,85 s sichtbar · Ausgangspegel vor der analogen Absenkung.|Peak hold 0.85 s · Output levels before analogue attenuation.
Kanäle koppeln oder trennen wirkt sofort. Stereo übernimmt den tieferen Pegel.|Linking or splitting takes effect immediately. Stereo uses the lower level.
Pegel wirken sofort. Quellen mit Übernehmen bestätigen.|Levels change immediately. Confirm sources with Apply.
scarlett-py öffnen|Open scarlett-py
Fenster ausblenden|Hide window
Bei Anmeldung starten|Start at login
Beenden|Quit
Ein Fader für beide Ausgänge. Der Pegelunterschied bleibt erhalten.|Use one fader for both outputs and preserve the level difference.
Monitore stummschalten|Mute monitors
Einstellungen|Settings
Tray-Symbol|Tray icon
Mixer · Rot|Mixer · Red
Mixer · Weiss|Mixer · White
Lautsprecher · System|Speaker · System
Mausrad ±1 dB · Mittelklick schaltet Mute um|Scroll ±1 dB · Middle-click toggles mute
Direktmonitoring|Direct monitoring
2 × Mono · mittig|2 × Mono · centred
Links / rechts mit gemeinsamem Fader. Der tiefere Pegel gilt.|Left / right with a shared fader. Uses the lower level.
Zwei einzelne Fader. Beide Eingänge werden mittig platziert.|Two separate faders. Both inputs are centred.
Beide Eingänge in der Matrix je einmal zuweisen.|Assign each input once in Matrix.
Mono setzt beide Kanäle in die Mitte. Stereo setzt den ersten nach links und den zweiten nach rechts.|Mono centres both channels. Stereo places the first on the left and the second on the right.
Stereo verwendet den tieferen der beiden Pegel. Änderungen mit Übernehmen bestätigen.|Stereo uses the lower of the two levels. Confirm changes with Apply.
Kanäle|Channels
Alle Mixe|All mixes
USB / S/PDIF gruppieren|Group USB / S/PDIF
Ohne Häkchen: zwei mittige Monokanäle. Mit Häkchen: links und rechts, gemeinsamer Fader auf dem tieferen Pegel.|Unchecked gives two centred mono channels. Checked gives left and right with one fader at the lower level.
Sofort am Gerät|Immediate device control
Zuerst die Quellen übernehmen.|Apply the sources first.
Einzelzahl für zwei Monokanäle, Zahlenpaar für Stereo.|Choose a single number for dual mono or a pair for stereo.
M / S wirken sofort · Fader und Panorama in der Vorschau · Pegel vor dem Ausgangsregler|M / S act immediately · Faders and pan are previewed · Levels before output gain
Bitte neu laden.|Please reload.
Zuerst die Kanaländerung übernehmen oder verwerfen.|Apply or discard the channel change first.
Fader, Panorama und M / S wirken sofort · Pegel vor dem Ausgangsregler|Faders, pan and M / S act immediately · Levels before output gain
Stereo verwendet den tieferen Pegel. Paarwahl, Line/Inst und Pad wirken sofort.|Stereo uses the lower level. Pairing, Line/Inst and Pad take effect immediately.
Mixer live · Line/Inst und Pad gelten für alle Mixe · Pegel vor dem Ausgangsregler|Live mixer · Line/Inst and Pad affect all mixes · Levels before output gain
Sprache|Language
Darstellung|Appearance
System|System
Dunkel|Dark
Hell|Light
Speichern|Save
Schliessen|Close
Direkt am Gerät · OUT 1 + 2 und Kopfhörer 1|Live control · OUT 1 + 2 and headphones 1
Pegel geändert. Regler erneut öffnen.|Levels changed. Reopen the volume control.
Ausgänge prüfen. Änderung eventuell unvollständig.|Check outputs. Changes may be incomplete.
Übernehmen|Apply
Neu laden / verwerfen|Reload / discard
Monitore|Monitors
Pegel|Levels
Ausgänge|Outputs
Eingänge|Inputs
USB-Aufnahme|USB recording
Scarlett   /   2. Generation|Scarlett   /   2nd generation
Änderungen in Vorschau|pending changes
Direktmonitoring über ALSA|ALSA direct monitoring
Vorschau|Preview
Stereo  •  3 links / 4 rechts|Stereo  •  3 left / 4 right
Individuelle Mischung|Custom mix
OUT 1 + 2 anders geroutet|OUT 1 + 2 routed differently
In der Matrix Analogue 3 und 4 je einmal als Quelle wählen.|Select Analogue 3 and 4 once each in Matrix.
Direktmix   /   A links                                      B rechts|Direct mix   /   A left                                      B right
3 + 4 auf Stereo setzen|Set 3 + 4 to stereo
Gleicht auf den tieferen Pegel an, maximal 0 dB.|Matches the lower level, capped at 0 dB.
Monitorausgänge|Monitor outputs
DIG = S/PDIF   ·   Live-Pegel folgen dem Gerät, auch während der Vorschau.|DIG = S/PDIF   ·   Live levels follow the device even during preview.
Analoge Ausgänge   /   Quelle, Pegel und Mute|Analogue outputs   /   source, level and mute
IN 3 + 4   /   Line-In · Pegel in der Matrix einstellen.|IN 3 + 4   /   Line in · Adjust levels in Matrix.
Signal zum Rechner   /   PipeWire bleibt unverändert|Signal to computer   /   PipeWire stays unchanged
Am Scarlett ändern?|Apply to Scarlett?
Abbrechen|Cancel
Am Gerät anwenden|Apply to device
Monitore leise stellen. Routing kann den Pegel sprunghaft erhöhen.|Turn monitors down. Routing changes can cause sudden jumps in volume.
Abbruch, evtl. teilweise übernommen.|Stopped. Some changes may have been applied.
Vor dem Beenden Änderungen übernehmen oder verwerfen.|Apply or discard changes before quitting.
Einzelkanäle|Split channels
Stereopaare|Stereo pairs
Mitte|Centre
Differenz|difference
Für diesen Mix auf −80 dB absenken|Reduce to −80 dB in this mix
Live-Pegel vor dem analogen Ausgangsregler  ·  Fader und Panorama ändern die Vorschau.|Live levels before analogue output gain  ·  Faders and pan adjust the preview.
−60 bis 0 dBFS   ·   Weiss = Spitze (0,85 s)   ·   — = kein Messpunkt   ·   OUT vor analogem Pegelregler|−60 to 0 dBFS   ·   White = peak (0.85 s)   ·   — = unavailable   ·   OUT before analogue gain
Eingänge und Ausgänge     •     Spitzen in dBFS|Inputs and outputs     •     Peaks in dBFS
Keine Live-Daten · Neu laden|No live data · Reload
Bitte genau ein Scarlett 6i6 Gen 2 anschliessen.|Connect exactly one Scarlett 6i6 Gen 2.
ALSA nicht verfügbar|ALSA unavailable
Mixer unvollständig. Verbindung und ALSA-Treiber prüfen.|Incomplete mixer. Check connection and ALSA driver.
Gerätestand geändert. Bitte neu laden.|Device changed. Reload first.
USB-Verbindung geändert|USB connection changed
Rücklesen weicht ab. Einstellungen prüfen.|Readback mismatch. Check settings.""".splitlines())
def tr(s):
    if language!='en':return s
    if s in words:return words[s]
    for k in ('Änderungen in Vorschau','Quelle für alle Mixe','Differenz','Abbruch, evtl. teilweise übernommen.'):
        if k in s:return s.replace(k,words[k])
    return s
