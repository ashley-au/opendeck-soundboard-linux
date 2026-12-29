## First public beta — v0.1.1

A reusable local-audio soundboard action plugin for native OpenDeck on Linux. Developed and hardware-tested on Fedora with the Ulanzi D200X.

### Features
- Browse for local audio files using a native file chooser, or type the path.
- Press once to play and again to stop; multiple clips can play independently.
- Individual clip volume, remaining seconds, a live progress bar and Stop All Clips.
- Playback continues across profile changes.
- Optional, reversible refresh adjustment for the specific supported D200X v1.1.3 device driver.

### Installation
Download **OpenDeck-Soundboard-Linux-v0.1.1.zip** and follow the installation instructions in the README. On Fedora, install mpv, Python Pillow, websockets, DejaVu Sans fonts and Zenity. Add Soundboard → Play / Stop Clip, select a file and save settings.

**Updating:** back up OpenDeck configuration, fully quit the application (including the tray), and replace the plugin files in place. Never uninstall the previous version or open OpenDeck while the plugin directory is absent: it may remove saved action assignments.

### Validation and limitations
- Sixteen automated tests passed.
- Owner hardware testing on Fedora/D200X included several local files and per-clip volume.
- Actual countdown refresh is hardware-dependent. The optional D200X helper is experimental; read its compatibility check and rollback instructions before using it.
- Native Linux only; other hardware and distributions, Flatpak, Windows and macOS are not yet validated.
- Uses the default desktop audio output, not virtual routing or OBS-specific injection.

MIT licensed. Package includes original plugin source, artwork, tests and documentation, not personal profiles, credentials or audio files.
