<div align="center">

<img src="frontend/public/favicon.svg" width="64" height="64" alt="LocSim logo">

# LocSim

**A free, local GPS location simulator for iPhone and Android.**<br>
Pick a point on a map, and your phone reports that location. Built for app development, QA and testing.<br>
No jailbreak, no root, no subscription, and no cloud service.

[![License: GPL v3](https://img.shields.io/badge/license-GPL--3.0-black.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-black.svg)
![iOS](https://img.shields.io/badge/iOS-12%2B-black.svg)
![Android](https://img.shields.io/badge/Android-12%2B-black.svg)

</div>

<div align="center">

[![LocSim demo](docs/media/demo.gif)](docs/media/demo.mp4)

<sub>[Watch the full-quality video (MP4, 10 s)](docs/media/demo.mp4)</sub>

</div>

## Features

- **iPhone and iPad** through [pymobiledevice3](https://github.com/doronz88/pymobiledevice3), which talks to
  the same developer services as Xcode. No Xcode needed, and no `sudo` on iOS 17.4 and newer.
- **Android 12+** through `adb` and Android's built-in test location providers. Nothing to install on the
  phone, and no root.
- **A map for picking points.** Click the map or drag the pin, search for a place, paste coordinates or a
  Google Maps link, or use quick picks and recent locations.
- **A setup checklist for each device** (Trust, Developer Mode, USB debugging), with one-click helpers where possible.
- **Keeps the simulation running.** It re-sends the location when needed, reconnects automatically, and
  **restores your real location when you quit**.
- **Light and dark themes**, and a layout that works in narrow windows. Built with
  [shadcn/ui](https://ui.shadcn.com) and [Lucide](https://lucide.dev) icons.
- **Local only.** The server listens on `127.0.0.1` and refuses requests from other websites.
- **Demo mode** (`locsim --demo`) lets you try everything without a phone.

More screenshots are in [Using the app](docs/usage.md#screenshots).

## Quick start

You need a computer running macOS (Linux and Windows should work, but haven't been tested yet) and Python 3.9
or newer. See [Requirements](docs/installation.md#requirements) for the full list.

```bash
git clone https://github.com/iamanjali1003/locsim.git
cd locsim
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
```

Then install LocSim with the line for your computer:

```bash
pip install .                                  # Apple Silicon Mac, Linux, Windows
pip install . -c constraints-intel-mac.txt     # Intel Mac (see the note below)
```

> **Intel Macs:** `cryptography` 49 and newer no longer publish Intel macOS wheels, so pip would try to
> compile it with Rust and fail. `constraints-intel-mac.txt` pins the last release that has one.

For Android phones, also [install `adb`](docs/installation.md#3-android-only-install-adb). Then start LocSim:

```bash
locsim
```

Your browser opens at <http://127.0.0.1:8765>. Keep the terminal open while you test.
**Press Ctrl+C to quit. Quitting restores the phone's real location.**

To try it without a phone, run `locsim --demo`. It shows three fake devices.

Then set up your [iPhone](docs/iphone.md) or [Android phone](docs/android.md) once, and [pick a location](docs/usage.md).

## Documentation

| Page | What's in it |
|---|---|
| [Installing and running LocSim](docs/installation.md) | Requirements, installation (including `adb`), running LocSim and command-line options |
| [Setting up an iPhone](docs/iphone.md) | Trust, Developer Mode and the Developer Disk Image |
| [Setting up an Android phone](docs/android.md) | Developer options and USB debugging, plus wireless debugging and emulators |
| [Using the app](docs/usage.md) | Picking a device and a point, simulating, going back to real GPS, and screenshots |
| [Troubleshooting and FAQ](docs/troubleshooting.md) | Fixes for common problems, and answers to common questions |
| [Architecture](docs/architecture.md) | How LocSim talks to phones, the project structure, the JSON API, and adding a new platform |
| [Contributing](CONTRIBUTING.md) | Development setup, tests, building the UI, screenshots and CI |

## How it works

LocSim runs a small web server on your computer, and the page in your browser is the control panel. The
server talks to phones connected by USB (or Wi-Fi, once paired): iPhones and iPads through pymobiledevice3,
and Android phones through `adb` and Android's test location providers. [Architecture](docs/architecture.md)
explains each platform's location mechanism, the code layout and the JSON API.

## Responsible use

LocSim is for developing and testing location-aware apps on devices you own or are authorized to test.
Faking your location to cheat in games, get around regional restrictions, or mislead people can break the
terms of service of the apps involved, and in some places the law. Games, banking and ride-hailing apps often
detect mock locations and can suspend accounts. You're responsible for how you use it.

- Map tiles and place search come from OpenStreetMap's public servers. Their
  [tile](https://operations.osmfoundation.org/policies/tiles/) and
  [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) usage policies apply: light, interactive
  use with attribution, and no bulk geocoding.
- Apple's Developer Disk Image is downloaded from Apple when it's first needed. It is never bundled with LocSim
  and must not be committed to this repository.
- LocSim is not affiliated with or endorsed by Apple or Google. iPhone and iOS are trademarks of Apple Inc.;
  Android is a trademark of Google LLC.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to set up a development environment, run the tests, build the
UI and regenerate the screenshots. To support a new kind of device, see
[Adding a new platform](docs/architecture.md#adding-a-new-platform).

## Credits

- [pymobiledevice3](https://github.com/doronz88/pymobiledevice3) by doronz88 and contributors, for all of the
  iOS communication
- [Android platform-tools](https://developer.android.com/tools/releases/platform-tools) (`adb`) and AOSP's
  `cmd location` test providers
- [FastAPI](https://fastapi.tiangolo.com) and [Uvicorn](https://www.uvicorn.org)
- [React](https://react.dev), [Vite](https://vite.dev), [Tailwind CSS](https://tailwindcss.com),
  [shadcn/ui](https://ui.shadcn.com), [Radix UI](https://www.radix-ui.com), [Lucide](https://lucide.dev),
  [Sonner](https://sonner.emilkowal.ski)
- [Leaflet](https://leafletjs.com), with map data © [OpenStreetMap](https://www.openstreetmap.org/copyright)
  contributors and search by [Nominatim](https://nominatim.org)

## License

Copyright (C) 2026 Anjali

[GPL-3.0-or-later](LICENSE). LocSim builds on pymobiledevice3, which is GPL-3.0, so LocSim uses the same
license.
