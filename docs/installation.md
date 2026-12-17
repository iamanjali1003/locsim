# Installing and running LocSim

What you need, how to install LocSim (and `adb` for Android phones), how to run it, and its command-line options.

## Requirements

- **A computer** running macOS. Linux and Windows should work, because pymobiledevice3 and adb support them,
  but they haven't been tested yet. On Windows, iPhones also need Apple's *Apple Devices* app (or iTunes)
  for the USB driver.
- **Python 3.9 or newer.** On macOS, the `python3` that comes with the Command Line Tools is enough.
- **For iPhones:** a data cable (charge-only cables don't work) and internet the first time, to download
  the Developer Disk Image.
- **For Android:** `adb` from Google's platform-tools ([installation is below](#3-android-only-install-adb)).
- **Node.js 20.19+** only if you want to change the UI (see [CONTRIBUTING.md](../CONTRIBUTING.md)).
  The built UI is already included.

> Tested on macOS 26.7 (Intel) with an iPhone 16 Pro on iOS 27.2.1, over USB and Wi-Fi.
> Android support is covered by automated tests and a simulated `adb`, but hasn't been tested on a
> physical phone yet. Reports are welcome.

## Installation

### 1. Get the code

```bash
git clone https://github.com/iamanjali1003/locsim.git
cd locsim
```

### 2. Create a virtual environment and install LocSim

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

### 3. Android only: install `adb`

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

With LocSim running, set up your [iPhone](iphone.md) or [Android phone](android.md). You only do that once
per device.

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

---

[← Back to the README](../README.md)
