# OpenDeck Soundboard for Linux

A reusable OpenDeck keypad plugin for local audio clips, developed with the Ulanzi D200X in mind.

**v0.1.1 — experimental update.** v0.1.0 was tested successfully on a physical Ulanzi D200X running native OpenDeck on Fedora. v0.1.1 adds a native file chooser and improves countdown timing. Sixteen offline tests pass; the new features and optional D200X refresh adjustment still need live desktop and hardware testing.

![Generated idle, countdown and stop-all artwork](com.bluespeedmouse.soundboard.sdPlugin/assets/preview.png)

## Features

- Toggle playback of individual local audio clips.
- Browse for a local audio file or enter its path manually.
- Live remaining seconds and a progress bar, with an amber final-five-second indication.
- Multiple independent clips, per-clip volume and a Stop All Clips action.
- Playback continues across profile switches.
- No cloud service, OBS credentials, media or private OpenDeck configuration included.

## Install or update

Download [OpenDeck-Soundboard-Linux-v0.1.1.zip](OpenDeck-Soundboard-Linux-v0.1.1.zip). On native Fedora, install the dependencies first:

```sh
sudo dnf install mpv python3-pillow python3-websockets dejavu-sans-fonts zenity
```

For a new installation, install the ZIP using OpenDeck's plugin manager. For an existing v0.1.0 installation, close OpenDeck and replace the files in the existing Soundboard plugin directory with the updated archive; do not uninstall or import a different profile. Add **Soundboard → Play / Stop Clip** to a keypad button, select **Browse…**, and save settings. Read the [complete plugin instructions](com.bluespeedmouse.soundboard.sdPlugin/README.md) for installation, update, requirements and limitations.

### D200X countdown refresh

The D200X v1.1.3 device driver limits image bundles to one every 1.5 seconds. The Soundboard sends fresh numbers each second; the optional [refresh helper](com.bluespeedmouse.soundboard.sdPlugin/tools/d200x_refresh.py) adjusts the compatible driver to aim for one update per second. See the [instructions and rollback procedure](com.bluespeedmouse.soundboard.sdPlugin/README.md#optional-d200x-display-refresh-adjustment) before testing. This is not required for other devices or for audio playback.

## Source and development

The [plugin directory](com.bluespeedmouse.soundboard.sdPlugin/) contains the complete Python implementation, manifest, property inspector, generated artwork and unit/integration tests.

```sh
cd com.bluespeedmouse.soundboard.sdPlugin
chmod +x launch.sh tests/fake_mpv.py
python3 -m unittest discover -s tests -v
```

OpenDeck native Linux is the intended platform. Flatpak, macOS and Windows are not tested. The plugin uses the system's default desktop audio output via mpv.

## Status and licensing

This is a private experimental repository for review and hardware testing. A public release and open-source licence have not yet been selected. Please do not redistribute until those decisions are made.
