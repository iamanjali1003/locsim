<div align="center">

<img src="frontend/public/favicon.svg" width="64" height="64" alt="LocSim logo">

# LocSim

**A free, local GPS location simulator for iPhone and Android.**<br>
Pick a point on a map, and your phone reports that location. Built for app development, QA and testing.<br>
No jailbreak, no root, no subscription, and no cloud service.

[![License: GPL v3](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab.svg)
![iOS](https://img.shields.io/badge/iOS-12%2B-black.svg)
![Android](https://img.shields.io/badge/Android-12%2B-3ddc84.svg)

</div>

![LocSim simulating a location on an iPhone](docs/screenshots/desktop-light.png)

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running LocSim](#running-locsim)
- [Setting up an iPhone](#setting-up-an-iphone)
- [Setting up an Android phone](#setting-up-an-android-phone)
- [Using the app](#using-the-app)
- [Command-line options](#command-line-options)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Project structure](#project-structure)
- [Architecture](#architecture)
- [Development](#development)
- [Adding a new platform](#adding-a-new-platform)
- [Responsible use](#responsible-use)
- [Credits](#credits)
- [License](#license)

## Features

- **iPhone and iPad** through [pymobiledevice3](https://github.com/doronz88/pymobiledevice3), which talks to
  the same developer services Xcode uses. Xcode isn't needed, and neither is `sudo` on iOS 17.4 and newer.
- **Android 12+** through `adb`, using Android's built-in test location providers. There's nothing to install
  on the phone and no root.
- **A map for picking points.** Click the map, drag the pin, search for a place, paste coordinates or a Google
  Maps link, or use quick picks and recent locations.
- **A setup checklist for each device.** It covers Trust, Developer Mode and USB debugging, with one-click
  helpers where possible.
- **Keeps the simulation running.** It re-sends the location when needed, reconnects automatically, and
  **restores your real location when you quit**.
- **Light and dark themes**, and a layout that works in narrow windows. The UI is built with
  [shadcn/ui](https://ui.shadcn.com) and [Lucide](https://lucide.dev) icons.
- **Local only.** The server listens on `127.0.0.1` and refuses requests from other websites.
- **Demo mode** (`locsim --demo`) lets you try everything without a phone.

| Dark theme | Setup checklist | Narrow window |
| :---: | :---: | :---: |
| ![Dark theme](docs/screenshots/desktop-dark.png) | ![Setup checklist](docs/screenshots/setup-checklist.png) | <img src="docs/screenshots/mobile.png" alt="Narrow window" width="220"> |

## How it works

LocSim runs a small web server on your computer. The page in your browser is the control panel. The server
talks to phones connected to your computer by USB (or Wi-Fi, once paired).

| | iPhone / iPad | Android |
|---|---|---|
| **Talks to the phone with** | pymobiledevice3 (usbmux / lockdown) | `adb` (Android platform-tools) |
| **Location mechanism** | iOS 17+: the DVT `LocationSimulation` instrument through a CoreDevice tunnel.<br>iOS 16 and older: the `com.apple.dt.simulatelocation` service. | Test location providers (`gps`, `network`, `fused`) added with `cmd location providers …` |
| **One-time phone setup** | Trust this computer, turn on Developer Mode (iOS 16+) | Turn on USB debugging, tap Allow |
| **Prepared automatically** | Developer Disk Image (downloaded once) | Mock-location permission for the ADB shell |
| **Admin rights** | None on iOS 17.4+ and ≤ 16. iOS 17.0–17.3 may need `tunneld` (see Troubleshooting). | None |
| **When you quit or restore** | Simulation cleared. On iOS 17+ it also ends if the connection drops. | Test providers removed, permission reset |

## Requirements

- **A computer** running macOS. Linux and Windows should work, because pymobiledevice3 and adb support them,
  but they haven't been tested yet. On Windows, iPhones also need Apple's *Apple Devices* app (or iTunes)
  for the USB driver.
- **Python 3.9 or newer.** On macOS, the `python3` that comes with the Command Line Tools is enough.
- **For iPhones:** a data cable (charge-only cables don't work) and internet the first time, to download
  the Developer Disk Image.
- **For Android:** `adb` from Google's platform-tools (installation is below).
- **Node.js 20.19+** only if you want to change the UI. The built UI is already included.

> Tested on macOS 26.7 (Intel) with an iPhone 16 Pro on iOS 27.2.1, over USB and Wi-Fi.
> Android support is covered by automated tests and a simulated `adb`, but hasn't been tested on a
> physical phone yet. Reports are welcome.

## Installation

**1. Get the code**

```bash
git clone https://github.com/iamanjali1003/locsim.git
cd locsim
```

**2. Create a virtual environment and install LocSim**

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
```

```bash
pip install .                                  # Apple Silicon Mac, Linux, Windows
pip install . -c constraints-intel-mac.txt     # Intel Mac (see the note below)
```

> **Intel Macs:** `cryptography` 49 and newer no longer publish Intel macOS wheels, so pip would try to
> compile it with Rust and fail. `constraints-intel-mac.txt` pins the last release that has one.

**3. Android only: install `adb`**

| System | Command |
|---|---|
| macOS (Homebrew) | `brew install android-platform-tools` |
| Debian / Ubuntu | `sudo apt install adb` |
| Fedora | `sudo dnf install android-tools` |
| Any OS | Download [SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools), unzip it, and add the folder to your `PATH` (or pass `--adb /path/to/adb`) |

Check it with `adb version`. LocSim also finds `adb` inside an Android Studio SDK
(`~/Library/Android/sdk`, `~/Android/Sdk`, `%LOCALAPPDATA%\Android\Sdk`).

## Running LocSim

```bash
locsim
```

Your browser opens at <http://127.0.0.1:8765>. Keep the terminal open while you test.
**Press Ctrl+C to quit. Quitting restores the phone's real location.**

To try it without a phone, run `locsim --demo`. It shows three fake devices.

Next time, activate the virtual environment first (`source .venv/bin/activate`), or run `.venv/bin/locsim`
directly.

## Setting up an iPhone

You only do this once per iPhone or iPad. The **Setup** card in the app shows the same steps and updates
itself as you complete them.

1. **Trust this computer.** Connect the iPhone with a cable and unlock it. When it asks
   *“Trust This Computer?”*, tap **Trust** and enter the passcode.
2. **Turn on Developer Mode** (iOS 16 and newer).
   1. In LocSim, click **Show in Settings**. Developer Mode's switch stays hidden until a developer tool asks for it.
   2. On the iPhone, go to **Settings → Privacy & Security → Developer Mode**, turn it on, and tap **Restart**.
   3. After the restart, unlock the iPhone, tap **Turn On**, and enter your passcode.

   If the iPhone has *no* passcode, **Turn on automatically** does all of this for you.
3. **Developer Disk Image.** There's nothing to do here. LocSim mounts it the first time you simulate. It's
   downloaded once, and on iOS 17+ Apple's server signs it for your device, so you need internet that first time.

Once paired, an iPhone also works over Wi-Fi on the same network. Use a cable if the connection drops.

## Setting up an Android phone

You only do this once per phone. Android 12 or newer is needed.

1. **Unlock Developer options.** Go to **Settings → About phone** and tap **Build number** seven times.
2. **Turn on USB debugging** under **Settings → System → Developer options**.
3. **Connect the cable** and tap **Allow** on the *“Allow USB debugging?”* prompt. Ticking
   *Always allow from this computer* stops it from asking again.

That's it. When you simulate, LocSim gives the ADB shell permission to mock locations and adds test
location providers. When you restore or quit, it removes both.

- **Wireless debugging** (Android 11+) works too. Pair with `adb pair` / `adb connect`, and the phone shows
  up as *Wi-Fi*.
- **Android Studio emulators** with API 31+ images show up as *Emulator*.

## Using the app

1. **Pick a device** in the **Devices** card. Its badge says *Ready* or *Setup needed*.
2. **Finish the setup** if the **Setup** card lists open steps.
3. **Choose a point.** You can:
   - click the map, or drag the pin;
   - search for a place (*“Eiffel Tower”*, *“1 Infinite Loop, Cupertino”*);
   - type or paste coordinates. `37.33182, -122.03118` and Google Maps links both work in the search box
     and the latitude/longitude fields;
   - use **Quick picks** or one of your recent locations.
4. Click **Simulate**. The header shows *Simulating*, and a pulsing dot marks the simulated location.
   Choose another point and click **Simulate** again to move.
5. Click **Restore real GPS** when you're done, or just quit LocSim.

Open apps usually pick up the new location within a second or two. If one doesn't, reopen it.

## Command-line options

| Option | What it does |
|---|---|
| `--port 8765` | Port for the web UI. If it's taken, the next free one is used. |
| `--no-browser` | Don't open a browser tab. |
| `--platform all\|ios\|android` | Which kinds of devices to look for. |
| `--adb PATH` | Path to `adb`, if it isn't on `PATH` or in an Android SDK. The `LOCSIM_ADB` environment variable works too. |
| `--demo` | Use fake devices, to try the UI or develop without a phone. |
| `--debug` | Verbose logs, including pymobiledevice3. |
| `--version` | Print the version. |

`python -m locsim` works the same as `locsim`.

## Troubleshooting

**General**

- **The header says “Server stopped”.** The terminal running LocSim was closed or crashed. Start it again.
- **The map is empty.** The map and place search need internet (OpenStreetMap). Typing coordinates still works.
- **Port already in use.** LocSim picks the next free port automatically. You can also pass `--port`.

**iPhone**

- **It isn't listed.** Use a data cable, unlock the phone, and tap Trust. If you tapped *Don't Trust*,
  reconnect the cable to get the prompt again. `pymobiledevice3 usbmux list` shows what your computer sees.
- **There's no Developer Mode in Settings.** Click **Show in Settings** in LocSim first, with the iPhone
  connected and unlocked.
- **“Couldn't open a developer tunnel”.** Keep the iPhone unlocked. On iOS 17.0–17.3, run
  `sudo pymobiledevice3 remote tunneld` in a second terminal and try again (LocSim uses it automatically),
  or update iOS.
- **The Developer Disk Image fails to download.** Check your internet connection. On iOS 17+ the image is
  signed per device by Apple's server.
- **The location jumps back to the real one.** On iOS 17+, a simulation lasts only while LocSim stays
  connected. Keep it running. It reconnects and re-applies the location by itself if the cable wiggles.
- **On an Intel Mac, `pip` tries to build `cryptography` with Rust.** Install with
  `-c constraints-intel-mac.txt` (see [Installation](#installation)).

**Android**

- **“Android support is off”.** `adb` wasn't found. Install it (see [Installation](#installation)), or pass
  `--adb /path/to/adb`, then restart LocSim.
- **“Setup needed: Allow USB debugging”.** Unlock the phone and tap **Allow** on the prompt. If there's no
  prompt, toggle USB debugging off and on, or run `adb kill-server`.
- **“No permission to use the device”** on Linux. Add udev rules for Android devices (for example, the
  `android-sdk-platform-tools-common` package on Debian/Ubuntu).
- **“Android 12 or newer is needed”.** Older versions don't have the shell commands LocSim uses.
- **An app still shows the real location.** Reopen the app, or switch Location off and on. If another
  mock-location app is running, stop it first.

## FAQ

**Is it really free?** Yes. It's open source under the GPL-3.0 license. There's no account, subscription or
paid API.

**Does it need a jailbreak or root?** No. It only uses developer features Apple and Google provide.

**Can apps tell the location is simulated?** Yes, if they check. Android marks mock fixes
(`Location.isMock()`), and iOS 15+ exposes `CLLocation.sourceInformation.isSimulatedBySoftware`. That's
expected for a testing tool.

**Does it change my phone permanently?** No. Restoring, or quitting LocSim, returns the phone to its real
location. Developer Mode and USB debugging stay on until you turn them off.

**Does it send my data anywhere?** LocSim itself has no server or telemetry. Your browser loads map tiles
from OpenStreetMap and sends place searches to OpenStreetMap's Nominatim service. Search only runs when you
press Enter. On iOS 17+, pymobiledevice3 asks Apple's signing server to personalize the Developer Disk Image.

## Project structure

```text
locsim/                     Python package (the app)
├── cli.py                  `locsim` command: options, logging, starts the server
├── server.py               FastAPI app: JSON API, local-only guard, serves the web UI
├── service.py              Core: device list, selection, active simulation, background loops
├── models.py               Data types shared by every layer (Device, SetupStep, …)
├── platforms/
│   ├── base.py             The Platform / Session contract every platform implements
│   ├── ios.py              iPhone & iPad (pymobiledevice3)
│   ├── android.py          Android (adb test location providers)
│   └── demo.py             Fake devices for demo mode, tests and screenshots
└── web/                    Built UI (generated by `npm run build`, committed)
frontend/                   UI source: React + TypeScript + Tailwind CSS + shadcn/ui + Leaflet
├── src/App.tsx             Page layout
├── src/components/         One component per card (devices, setup, location, activity), map, header
├── src/components/ui/      shadcn/ui components (generated by the shadcn CLI)
├── src/hooks/use-locsim.ts Polls the server and runs actions with toasts
└── src/lib/                API client, types, coordinate parsing, places & search
tests/                      pytest suite (no hardware needed)
scripts/screenshots.mjs     Regenerates docs/screenshots from demo mode
constraints-intel-mac.txt   Pin for Intel Macs (see Installation)
```

## Architecture

```mermaid
flowchart LR
    UI["Browser UI<br/>(React + shadcn/ui)"] -- "JSON over HTTP<br/>127.0.0.1 only" --> Server["server.py<br/>FastAPI"]
    Server --> Service["service.py<br/>LocationService"]
    Service --> iOS["platforms/ios.py"]
    Service --> Android["platforms/android.py"]
    iOS -- "pymobiledevice3<br/>usbmux · tunnel · DVT" --> iPhone(["iPhone / iPad"])
    Android -- "adb shell<br/>cmd location providers" --> Phone(["Android phone"])
```

- **Platforms** (`platforms/*.py`) know how to talk to one kind of device. Each implements the small
  `Platform` interface: `scan()` lists connected devices with their setup checklist, `run_action()` runs
  setup helpers, and `open_session()` returns a `Session` with `set_location()`, `clear_location()` and
  `close()`.
- **The service** (`service.py`) doesn't know about iOS or Android. It rescans devices every 4 seconds,
  serializes device operations with one lock, re-sends the location for sessions that ask for it (Android,
  every second), and reconnects and re-applies it if a connection drops (iOS 17+ reverts as soon as its
  connection closes). On shutdown it clears the simulation.
- **The server** (`server.py`) exposes the service as a JSON API and serves the built UI. It rejects requests
  with an unexpected `Host` header (DNS rebinding), a foreign `Origin` (cross-site requests) or a non-JSON body.
- **The UI** polls `GET /api/status` every 1.5 seconds and renders everything from that snapshot. Device
  setup steps come from the server, so the UI has no platform-specific code.

| Endpoint | Body | Purpose |
|---|---|---|
| `GET /api/status` | | Devices, selection, active simulation, busy state, activity log |
| `POST /api/devices/refresh` | `{}` | Rescan now, re-reading every device |
| `POST /api/devices/select` | `{"id": "ios:<udid>"}` | Choose the device to control |
| `POST /api/devices/action` | `{"action": "reveal-developer-mode"}` | Run a setup helper on the selected device |
| `POST /api/location` | `{"latitude": 37.33, "longitude": -122.03}` | Start or move the simulation |
| `POST /api/location/restore` | `{}` | Stop simulating (real GPS) |

## Development

**Backend**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # Intel Mac: add  -c constraints-intel-mac.txt
pytest                             # unit tests, no phone needed
locsim --demo --debug              # run with fake devices
```

**Frontend** (needs Node.js 20.19+)

```bash
locsim --demo --no-browser         # terminal 1: the API on port 8765
cd frontend
npm install
npm run dev                        # terminal 2: Vite dev server with hot reload; proxies /api to 8765
npm run lint
npm run build                      # writes the production UI to ../locsim/web (commit it)
```

Add more shadcn/ui components with `npx shadcn@latest add <component>`. Icons come from `lucide-react`.

**Screenshots**

```bash
locsim --demo --no-browser         # a fresh demo server
node scripts/screenshots.mjs       # rewrites docs/screenshots/*.png (needs Google Chrome)
```

**Continuous integration.** `.github/workflows/ci.yml` runs the tests on Python 3.9, 3.12 and 3.13, and lints
and builds the UI.

## Adding a new platform

1. Create `locsim/platforms/<name>.py` with a `Platform` subclass and a `Session` subclass, following the
   contract in `platforms/base.py`. `demo.py` is the smallest complete example.
2. Describe each device's readiness as `SetupStep`s. The UI renders them, including action buttons, with no
   frontend changes.
3. Register it in `load_platforms()` in `platforms/__init__.py`, and add tests under `tests/`.

```python
class MyPlatform(Platform):
    name, label = "mine", "My devices"

    async def scan(self, force=False):
        return [Device(platform=self.name, serial="123", os="Android", name="Phone", setup=[...])]

    async def open_session(self, device):
        return MySession(device)   # implements set_location / clear_location / close
```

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
