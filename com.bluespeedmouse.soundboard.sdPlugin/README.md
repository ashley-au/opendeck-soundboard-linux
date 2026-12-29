# Soundboard for Linux · v0.1.0 (experimental)

A reusable OpenDeck action plugin for Linux. Play local audio files on the default desktop audio output and show the real remaining time on LCD keys, updated about once per second. Designed with the Ulanzi D200X dark navy theme in mind, but uses standard OpenDeck action events and is not tied to Ulanzi hardware.

**Status:** prototype, tested with a simulated mpv process and OpenDeck WebSocket. Physical hardware/audio output and actual mpv playback still need validation. No media, account credentials or private backup is included in this plugin.

![Idle, live countdown, final five seconds, stop all (generated key artwork)](assets/preview.png)

## Install on Fedora (native RPM OpenDeck)
1. Install dependencies: `sudo dnf install mpv python3-pillow python3-websockets dejavu-sans-fonts`. If mpv is not in your enabled repositories, enable the appropriate Fedora multimedia repository or install a native mpv package first. Check `mpv --version` and `python3 -c 'import PIL, websockets'`.
2. In OpenDeck's plugin manager, install the local ZIP containing the `com.bluespeedmouse.soundboard.sdPlugin` directory. Alternatively close OpenDeck and extract that one directory into the existing OpenDeck configuration's `plugins/` directory. Ensure `launch.sh` is executable, then restart OpenDeck.
3. Add **Soundboard → Play / Stop Clip** to a keypad button.
4. Select the action and enter an absolute local audio path (or a path starting with `~/`), an optional button label and clip volume. Click **Save settings**. Keep OpenDeck's own image override unset so it can show the dynamic countdown.
5. Add **Stop All Clips** to another keypad button, if desired.

The v1.2 D200X private configuration archive already includes this plugin and a populated Soundboard profile. Do not install the private full configuration to share the plugin; it can contain personal application paths and OBS settings. Share the standalone plugin ZIP instead. Test a clip before a live stream.

## Operation
- Press to begin playback from the start; press again to stop. This is not pause/resume.
- Multiple clips may play simultaneously, each with its own countdown and remaining-time bar. Final five seconds are amber. When a clip finishes, its key returns to the idle graphic.
- Counts use mpv's actual duration and playback position, rounded up to whole seconds. Unknown duration shows PLAYING without a made-up countdown. A missing file or missing player shows an error rather than playing anything.
- Switching pages does not stop clips. Returning to their page restores live feedback. Stop All stops every clip started by this plugin, not other mpv instances or applications.
- Changing a playing clip's settings stops that clip. Reassign the file using the property inspector.
- Audio uses the default native audio output (normally PipeWire/PulseAudio on Fedora), at a per-clip volume from 0–100%; the system master volume still applies. OBS can capture it only if configured to capture that output. No virtual audio routing, OBS WebSocket control or microphone injection is in this version.
- The D200X's wide button will show centred square artwork, not a stretched custom full-width design. This is the current hardware driver's behavior.

## Dependencies and scope
Linux, native OpenDeck (interface checked against v2.14.3), Python 3.11+, Pillow, websockets, an mpv version supporting `--input-ipc-client=fd://N`. The Python plugin inherits a private Unix socketpair into each mpv child; closing it causes mpv to exit, including if the plugin process dies. Files must be local regular files with supported audio extensions. No shell commands are constructed from paths. mpv gets no user config, no network URL, no video and no external media references. Flatpak/Windows/macOS OpenDeck are not yet supported/tested.

## Source and tests
The installable package contains the complete source. `plugin.py` handles OpenDeck messages, lifecycle, IPC and per-key state; `artwork.py` builds the LCD images; `pi/` contains the property inspector.

Run the silent tests from the plugin directory:

```sh
python3 -m unittest discover -s tests -v
```

They check simultaneous playback, independent remaining times, page switches, stop/restart behavior, errors, settings changes, rendering, and the WebSocket handshake. The simulated player uses no audio data. To release publicly, review the code, test on hardware, choose an appropriate license and publish only this standalone source package.

Protocol references:
- https://github.com/nekename/opendeck/tree/v2.14.3/src-tauri/src/events
- https://mpv.io/manual/master/#options-input-ipc-client
