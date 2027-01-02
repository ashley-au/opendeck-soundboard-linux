# OpenDeck Soundboard for Linux

A reusable [OpenDeck](https://github.com/nekename/opendeck) keypad plugin for local audio clips, developed with the Ulanzi D200X in mind.

**v0.1.1: First public beta**

I've successfully tested this release using native OpenDeck on Fedora with my Ulanzi D200X, including multiple local audio files and individual volume settings for each clip. All 16 automated tests are passing.

I'd love to hear from anyone using the plugin on other Linux distributions or controller models. Feedback, suggestions and bug reports are always welcome. Please bear in mind that display update frequency may vary depending on your hardware.

![Generated idle, countdown and stop-all artwork](com.bluespeedmouse.soundboard.sdPlugin/assets/preview.png)

## Features

- Toggle playback of individual local audio clips.
- Browse for a local audio file or enter its path manually.
- Live remaining seconds and a progress bar, with an amber final-five-second indication.
- Multiple independent clips, per-clip volume and a Stop All Clips action.
- Playback continues across profile switches.
- No cloud service, OBS credentials, media or private OpenDeck configuration included.

## Install or update

Download the installable ZIP from [Releases](https://github.com/ashley-au/opendeck-soundboard-linux/releases). On native Fedora, install the dependencies first:

```sh
sudo dnf install mpv python3-pillow python3-websockets dejavu-sans-fonts zenity
```

For a new installation, install the ZIP using OpenDeck's plugin manager. For upgrades, export a configuration backup and completely quit OpenDeck (including the system tray). Extract the ZIP into the existing configuration’s plugins folder, merging files into the existing Soundboard plugin directory. Never uninstall the plugin or launch OpenDeck while its folder is missing; OpenDeck can remove missing action assignments. Do not import a different profile. Add **Soundboard → Play / Stop Clip** to a keypad button, select **Browse…**, and save settings. Read the [complete plugin instructions](com.bluespeedmouse.soundboard.sdPlugin/README.md) for installation, update, requirements and limitations.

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

This community project is released under the [MIT licence](LICENSE). It is independent of the [OpenDeck](https://github.com/nekename/opendeck) and Ulanzi projects. The first public release is a beta; please report problems with your distribution, OpenDeck version, controller model, and relevant logs, redacting personal paths and secrets. The optional D200X refresh helper is not required for other devices. No private profiles, settings, audio clips or third-party device driver files are distributed.
