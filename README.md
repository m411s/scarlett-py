# scarlett-py

A Linux mixer for the Focusrite Scarlett 6i6 (2nd Gen), built with Python and GTK 4.

See [scarlett-rs](https://github.com/m411s/scarlett-rs) for the primary Rust edition with GTK 4 and the alternative egui frontend.

![Python GTK mixer with synthetic levels, separate inputs 1 and 2, stereo inputs 3 and 4 and linked monitor outputs](docs/mixer.png)

## Status

**Hardware starts read-only by default.** The app remembers live control permission
for each device. Connect one Scarlett 6i6 (2nd Gen) with its mixer controls
available through ALSA. Use one active controller at a time and lower monitor
and headphone levels before enabling live control.

The screenshot uses synthetic signals. To try the mixer without an interface,
use the [Rust simulator](https://github.com/m411s/scarlett-rs#quick-start).
This project is independent of Focusrite.

## Packages

Download the [latest Linux ZIP](https://github.com/m411s/scarlett-py/releases/latest)
or browse [release builds](https://github.com/m411s/scarlett-py/actions/workflows/release.yml).
Each release includes `SHA256SUMS.txt`. Extract the ZIP into a writable folder
and run the commands below from the directory containing `src/`.

## Quick start

Use your distribution's Python with PyGObject, GTK 4, Cairo and ALSA. The
separate tray process uses GTK 3 and Ayatana AppIndicator. On Debian-based
systems with a recent GTK 4, install the following dependencies.

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 alsa-utils
```

```sh
/usr/bin/python3 src/scarlett_py.py --version
/usr/bin/python3 src/scarlett_py.py --probe
/usr/bin/python3 src/scarlett_py.py
```

The first command prints the installed version. The second reads the connected
interface without writing. The third starts the mixer with your saved startup
preference. Add `--tray` to start in the background.

For direct monitoring, select **Mix A + B** and choose **Stereo** for **IN 3 + 4**.
Check that **OUT 1 / 2** is routed to **Mix A / Mix B**. Enable **OUT 1 + 2 · Stereo**
to share one monitor fader, one **M** button and one **S** button. The fader
preserves the gain offset, and the meters show left and right separately. No recording session is required.

Select **1 + 2** or **3 + 4** next to **OUT** to switch the mixer view without
changing routing or levels. Each pair remembers its own Stereo setting.
The tray and Monitors page always control OUT 1 + 2. S/PDIF remains routing-only.

<details>
<summary>Desktop controls and appearance</summary>

Faders, pan, mute, solo, channel pairing and the Line/Inst and Pad controls
for inputs 1 and 2 take effect immediately when live control is enabled.
Review routing changes before applying them. Use **Levels** to check peaks
and **USB recording** to inspect capture assignments.

Use **Ctrl+1** through **Ctrl+8** to switch pages and **Ctrl+,** to open
**Settings**. Choose German or English, system, dark or light appearance,
and Scarlett Red (default) or Graphite independently of the tray icon.
Meter, mute and solo colours retain their meanings.

On supported desktops, scroll over the tray icon to adjust monitor volume
or middle-click to toggle mute. Enable login startup in **Settings** and
disable it before moving or removing the installation. Clear mute and solo
in the app that applied them before quitting or disconnecting. Choose
**Quit** in the tray to stop the app.

</details>

<details>
<summary>GitHub updates and recovery</summary>

Choose **Settings → Updates** or **Check for updates** in the tray. The app
checks for stable releases one minute after startup and every four hours
thereafter. Disable **Check automatically** for manual checks only. The app
stores this preference in `auto-update`.

**Update now** verifies the Linux ZIP against the release SHA-256 checksum
and the GitHub asset digest when available. The standalone updater backs up
replaced files under `before-<version>-*` and preserves settings and unrelated
files. Finish pending edits and clear mute and solo before choosing **Restart
now**. Use Git to update a source checkout.

Updates installed by v0.3.1 or later keep a journal alongside the application
files. Keep the hidden update files and backup directory together. After an
interruption, launch the app normally to recover the previous files. If the
first launch exits early or fails to reach the GTK event loop within 45 seconds,
the updater restores the verified backup and launches it once.

After a successful launch, choose **Settings → Updates → Restore previous version**,
then **Restart now**. This consumes the recovery entry and leaves preferences
unchanged. Updates installed by v0.3.0 lack the journal.

</details>

## Development

The [GTK application](src/scarlett_py.py) reads and writes ALSA controls.
The [mixer](src/desk.py) uses [channel pairing](src/pairs.py) and
[monitor controls](src/monitors.py). The [updater](src/updates.py) and
[recovery module](src/recovery.py) handle standalone installations.

```sh
git clone https://github.com/m411s/scarlett-py.git
cd scarlett-py
/usr/bin/python3 -m unittest discover -s tests -p 'test_*.py'
/usr/bin/python3 packaging/package.py
```

The default tests run without a sound card. The packaging script writes the
Linux ZIP and checksums to `dist/`. The [release workflow](https://github.com/m411s/scarlett-py/actions/workflows/release.yml)
tests the package and prepares an unpublished draft for a matching version tag.

<details>
<summary>Hardware integration tests</summary>

Run `/usr/bin/python3 tests/run_integration.py` in a graphical session with a
connected 6i6. The checks expect analogue 3/4 on mixer slots 3/4 and analogue
1/2 on slots 5/6. Use the [test runner](https://github.com/m411s/scarlett-py/blob/main/tests/run_integration.py) for all
integration checks. It isolates preferences and blocks ALSA writes.

</details>

## Project information

[MIT licence](LICENSE) · [Privacy and settings](#privacy-and-settings) · [Rust edition](https://github.com/m411s/scarlett-rs)

### Privacy and settings

The mixer records no audio. Update checks send the app version and IP address
to GitHub. Mixer settings and device IDs stay local.

<details>
<summary>Configuration, shared preferences and migration</summary>

Settings, device permissions and isolation recovery files live under
`$XDG_CONFIG_HOME/scarlett-py` (normally `~/.config/scarlett-py`). Keep this
directory private because file names can contain USB serial numbers.

Opt into display sharing in each participating app. The shared file
`scarlett-shared/appearance.json` contains only language, theme, colour scheme
and icon. Updated frontends coordinate writes via `scarlett-shared/control.lock`
under the same configuration root. Other ALSA tools can bypass this advisory lock.

When migrating from an older directory layout, quit the app and back up
the configuration. Move the complete Python settings directory to `scarlett-py`
and the shared directory to `scarlett-shared` under the same configuration
root. Preserve existing destinations. Update the login entry to launch
`src/scarlett_py.py --tray`.

</details>
