# Troubleshooting and FAQ

Fixes for common problems with LocSim, iPhones and Android phones, and answers to frequently asked questions.

## Troubleshooting

### General

- **The header says “Server stopped”.** The terminal running LocSim was closed or crashed. Start it again.
- **The map is empty.** The map and place search need internet (OpenStreetMap). Typing coordinates still works.
- **Port already in use.** LocSim picks the next free port automatically. You can also pass `--port`.

### iPhone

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
  `-c constraints-intel-mac.txt` (see [Installation](installation.md#2-create-a-virtual-environment-and-install-locsim)).

### Android

- **“Android support is off”.** `adb` wasn't found. Install it (see [Installation](installation.md#3-android-only-install-adb)),
  or pass `--adb /path/to/adb`, then restart LocSim.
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

---

[← Back to the README](../README.md)
