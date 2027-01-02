# scarlett-py

An independent Linux mixer for the Focusrite Scarlett 6i6 (2nd Gen), built with Python and GTK 4.
The primary Rust implementation lives in [scarlett-rs](https://github.com/m411s/scarlett-rs).
Neither project is affiliated with Focusrite.

## Features

- Monitor live inputs through the interface without starting a recording session.
- Mix mono channels or stereo pairs, adjust level and pan, and use mute and solo.
- Set Line/Inst and Pad for inputs 1 and 2. Link OUT 1 and 2 to use one monitor fader while preserving their gain offset, separate meters, mute and solo controls.
- Inspect peak meters, routing, USB capture assignments and device diagnostics.
- Adjust monitor volume with the tray wheel or toggle mute with a middle click on supported desktops.
- Choose English or German and a system, light or dark theme.
- In **Settings → Colour scheme**, choose **Scarlett Red** (default) or
  **Graphite** independently of the theme and tray icon. Level meters,
  mute and solo retain their signal colours.

## Run on Linux

Use the distribution Python with PyGObject, GTK 4, Cairo, ALSA and the GTK 3
Ayatana AppIndicator bindings for the separate tray process. On Debian-based
systems with a recent GTK 4, install the packages below.

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 alsa-utils
git clone https://github.com/m411s/scarlett-py.git
cd scarlett-py
/usr/bin/python3 src/scarlett_py.py --probe
/usr/bin/python3 src/scarlett_py.py
```

Connect exactly one supported interface. The Linux ALSA driver must expose the
Scarlett mixer controls. The probe only reads device state. A new configuration
starts read-only. A previous per-device startup permission still applies.
Lower monitor and headphone levels before enabling live controls. Faders,
solo, mute and input settings take effect immediately. Review routing changes
before applying them. Clear isolation before quitting or disconnecting.

Use Ctrl+1 through Ctrl+8 to switch pages and Ctrl+, for settings. Start with
`--tray` for background operation. Enable login startup in Settings on a
desktop with a tray host. Disable it before moving or removing the checkout.
Choose Quit in the tray to stop the application.

## Updates and Linux packages

Use **Settings → Updates** or **Check for updates** in the tray. The app
checks the latest stable release of `m411s/scarlett-py` one minute after
startup and every four hours thereafter. Turn off **Check automatically**
to check manually. This preference is stored in a separate `auto-update`
file. GitHub receives the usual HTTPS request information including the
app version and IP address. No mixer settings or device IDs are sent.

**Update now** downloads the Linux ZIP, verifies the release SHA-256 and
checks the GitHub asset digest when available. A standalone installation
backs up replaced source files under `before-<version>-*` before installing.
The app preserves configuration and unrelated files and rolls back file
changes on installation errors. Finish pending edits, clear mute and solo,
then choose **Restart now**. Use Git to update a source checkout.

Starting with updates installed by 0.3.1, the standalone updater keeps a
journal alongside the application files. Leave the hidden update files and
backup directory together. After an interruption, launch the app normally
to restore the verified files before loading the UI. If the first launch
exits early or fails to reach the GTK event loop within 45 seconds, the
updater restores the previous version and launches it once.

After a successful launch, choose **Settings → Updates → Restore previous
version**, then **Restart now**. This consumes the recovery entry and leaves
your preferences unchanged. Updates installed by 0.3.0 lack the journal.

Build a distribution with `python3 packaging/package.py`. The Release packages
workflow tests the Linux ZIP and uploads it with `SHA256SUMS.txt`. A matching
version tag prepares a draft, which must be published before clients see it.
The ZIP requires the distribution packages above. Extract it into a writable
folder and run `/usr/bin/python3 src/scarlett_py.py`. Check the installed version
with `/usr/bin/python3 src/scarlett_py.py --version`.

## Compatibility and privacy

Local settings, per-device permissions and isolation recovery files live under
`$XDG_CONFIG_HOME/scarlett-py` (normally `~/.config/scarlett-py`). File names can contain
USB serial numbers. Keep that directory private. No audio is recorded.

When upgrading from an earlier installation, quit the app and back up
the current configuration. Move the complete Python settings directory to
`scarlett-py` and the shared directory to `scarlett-shared` under the same
configuration root. Preserve existing destinations. Update the login
entry to launch `src/scarlett_py.py --tray`.

Opt into display sharing in each participating app. The shared file
`scarlett-shared/appearance.json` contains only language, theme, colour scheme and icon.
Updated frontends coordinate writes via `scarlett-shared/control.lock` under
the same configuration root. During isolation, use the initiating app to
clear mute and solo. Other ALSA tools can bypass this advisory lock.

## Tests

Run the hardware-free tests from the project root.

```sh
/usr/bin/python3 -m unittest discover -s tests -p 'test_*.py'
```

For a graphical session with a connected 6i6, run
`/usr/bin/python3 tests/run_integration.py`. These checks expect the reference
routing with analogue 3/4 on mixer slots 3/4 and analogue 1/2 on slots 5/6.
The runner isolates preferences and blocks ALSA writes. Run integration
checks through the runner only.

## License

[MIT](LICENSE)
