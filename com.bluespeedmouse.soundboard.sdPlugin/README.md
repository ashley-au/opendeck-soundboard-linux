# Soundboard for Linux · v0.1.1 (public beta)

A reusable OpenDeck action plugin for Linux. Play local audio files on the default desktop audio output and show the real remaining time on LCD keys, updated about once per second. Designed with the Ulanzi D200X dark navy theme in mind, but uses standard OpenDeck action events and is not tied to Ulanzi hardware.

**Status:** the project owner successfully tested v0.1.0 and v0.1.1 on Fedora/OpenDeck with a physical Ulanzi D200X. The v0.1.1 test included several local audio files and per-clip volume adjustments. Sixteen automated tests pass. Other hardware and distributions remain unverified; the optional refresh helper remains experimental. No media, account credentials or private backup is included in this plugin.

![Idle, live countdown, final five seconds, stop all (generated key artwork)](assets/preview.png)

## Install on Fedora (native RPM OpenDeck)
1. Install dependencies: `sudo dnf install mpv python3-pillow python3-websockets dejavu-sans-fonts`. If mpv is not in your enabled repositories, enable the appropriate Fedora multimedia repository or install a native mpv package first. Check `mpv --version` and `python3 -c 'import PIL, websockets'`.
2. In OpenDeck's plugin manager, install the local ZIP containing the `com.bluespeedmouse.soundboard.sdPlugin` directory. Alternatively close OpenDeck and extract that one directory into the existing OpenDeck configuration's `plugins/` directory. Ensure `launch.sh` is executable, then restart OpenDeck.
3. For native file selection, also install Zenity: `sudo dnf install zenity` (KDialog is also supported if already installed). Add **Soundboard → Play / Stop Clip** to a keypad button.
4. Select the action and click **Browse…** to choose an audio file or enter an absolute local audio path (including paths starting with `~/`), an optional button label and clip volume. Click **Save settings**. Keep OpenDeck's own image override unset so it can show the dynamic countdown.
5. Add **Stop All Clips** to another keypad button, if desired.

The standalone ZIP includes the plugin only, not a device profile. Create your own layout and assign local audio files. Test a clip before a live stream.

## Operation
- Press to begin playback from the start; press again to stop. This is not pause/resume.
- Multiple clips may play simultaneously, each with its own countdown and remaining-time bar. Final five seconds are amber. When a clip finishes, its key returns to the idle graphic.
- Counts use mpv's actual duration and playback position, rounded up to whole seconds. v0.1.1 polls at 5 Hz and emits a new LCD image only when the whole-second value changes. Unknown duration shows PLAYING without a made-up countdown. A missing file or missing player shows an error rather than playing anything.
- Switching pages does not stop clips. Returning to their page restores live feedback. Stop All stops every clip started by this plugin, not other mpv instances or applications.
- Changing a playing clip's settings stops that clip. Reassign the file using the property inspector.
- Audio uses the default native audio output (normally PipeWire/PulseAudio on Fedora), at a per-clip volume from 0–100%; the system master volume still applies. OBS can capture it only if configured to capture that output. No virtual audio routing, OBS WebSocket control or microphone injection is in this version.
- The D200X's wide button will show centred square artwork, not a stretched custom full-width design. This is the current hardware driver's behavior.

## Updating from v0.1.0

Export a configuration backup before updating. Close OpenDeck completely (including the system tray), then extract the v0.1.1 ZIP into the same OpenDeck configuration's `plugins/` folder, replacing files in the existing `com.bluespeedmouse.soundboard.sdPlugin` directory. Do not uninstall the plugin, move its directory away while OpenDeck is active, or import another profile. OpenDeck can remove saved actions if their plugin is absent. Action UUIDs are unchanged; a backup protects your assigned files and other settings if OpenDeck removes them. Ensure `launch.sh` is executable and restart OpenDeck. The Browse button opens the native Linux file picker and fills the path; **Save settings** commits the selection. Cancel leaves the path unchanged.

## Optional D200X display refresh adjustment

The D200X device driver v1.1.3 intentionally sends screen-image bundles no more frequently than every 1.5 seconds, plus its 350 ms batching delay. That can cause countdown seconds to be skipped even if the Soundboard plugin sends a fresh value every second. Other devices do not need this adjustment.

The optional `tools/d200x_refresh.py` helper adjusts the minimum interval to 900 ms and batches the first event for 120 ms instead of restarting the batching timer on each event. It changes only the installed driver Python source, not the deck firmware, USB permissions, profiles or Soundboard settings. It checks the exact compatible v1.1.3 source fingerprint and saves the original next to it before changing anything. It refuses unfamiliar or conflicting driver files.

With OpenDeck **fully closed**, run these commands from the installed Soundboard plugin directory:

```sh
python3 tools/d200x_refresh.py --check
python3 tools/d200x_refresh.py --apply
```

Restart OpenDeck and test one clip, overlapping clips and profile changes. The aim is roughly one visible countdown update per second, but hardware transfer speed and the firmware still determine the actual result. This is an experimental driver adjustment, not an upstream driver release. If you see flicker, wide-clock corruption, delayed button responses or USB disconnects, close OpenDeck and restore the original driver:

```sh
python3 tools/d200x_refresh.py --restore
```

Restart OpenDeck after restoring. If auto-detection fails, use `--path /absolute/path/to/d200x_plugin.py` along with the desired operation. Do not use sudo. A future driver update may overwrite the change; the tool will not patch an unrecognised source. The standalone plugin works without this adjustment.

## Dependencies and scope
Linux, native OpenDeck (interface checked against v2.14.3), Python 3.11+, Pillow, websockets, an mpv version supporting `--input-ipc-client=fd://N`. The Python plugin inherits a private Unix socketpair into each mpv child; closing it causes mpv to exit, including if the plugin process dies. Files must be local regular files with supported audio extensions. No shell commands are constructed from paths. mpv gets no user config, no network URL, no video and no external media references. Flatpak/Windows/macOS OpenDeck are not yet supported/tested.

## Source and tests
The installable package contains the complete source. `plugin.py` handles OpenDeck messages, lifecycle, IPC and per-key state; `artwork.py` builds the LCD images; `pi/` contains the property inspector.

Run the silent tests from the plugin directory:

```sh
python3 -m unittest discover -s tests -v
```

They check simultaneous playback, independent remaining times, consecutive whole-second updates without duplicate frames, page switches, stop/restart behavior, errors, settings changes, rendering, the WebSocket handshake, file chooser arguments and responses, and the optional adjustment’s check/apply/restore safety. The simulated player uses no audio data. The plugin is distributed under the MIT licence (see LICENSE). The included refresh helper modifies a separately installed driver only when explicitly requested; the third-party driver itself is not included. This project is not affiliated with OpenDeck or Ulanzi.

Protocol references:
- https://github.com/nekename/opendeck/tree/v2.14.3/src-tauri/src/events
- https://mpv.io/manual/master/#options-input-ipc-client
