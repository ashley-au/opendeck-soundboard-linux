# OpenDeck Soundboard for Linux

A reusable OpenDeck keypad plugin for local audio clips, developed with the Ulanzi D200X in mind.

**v0.1.0 — experimental prototype.** The protocol and playback logic passed nine simulated tests, but actual mpv playback and physical device behaviour still need validation.

![Generated idle, countdown and stop-all artwork](com.bluespeedmouse.soundboard.sdPlugin/assets/preview.png)

## Features

- Toggle playback of individual local audio clips.
- Live remaining seconds and a progress bar, with an amber final-five-second indication.
- Multiple independent clips, per-clip volume and a Stop All Clips action.
- Playback continues across profile switches.
- No cloud service, OBS credentials, media or private OpenDeck configuration included.

## Install

Download [OpenDeck-Soundboard-Linux-v0.1.0.zip](OpenDeck-Soundboard-Linux-v0.1.0.zip) and install it from OpenDeck's plugin manager. On native Fedora, install the dependencies first:

```sh
sudo dnf install mpv python3-pillow python3-websockets dejavu-sans-fonts
```

Add **Soundboard → Play / Stop Clip** to a keypad button and set the local audio path, label and volume in its property inspector. Read the [complete plugin instructions](com.bluespeedmouse.soundboard.sdPlugin/README.md) for installation, requirements and limitations.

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
