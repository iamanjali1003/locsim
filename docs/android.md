# Setting up an Android phone

How to get an Android phone ready for LocSim, plus wireless debugging and emulators.

You only do this once per phone. Android 12 or newer is needed.
Your computer also needs `adb` (see [Installation](installation.md#3-android-only-install-adb)).

1. **Unlock Developer options.** Go to **Settings → About phone** and tap **Build number** seven times.
2. **Turn on USB debugging** under **Settings → System → Developer options**.
3. **Connect the cable** and tap **Allow** on the *“Allow USB debugging?”* prompt. Ticking
   *Always allow from this computer* stops it from asking again.

That's it. When you simulate, LocSim gives the ADB shell permission to mock locations and adds test
location providers. When you restore or quit, it removes both.

- **Wireless debugging** (Android 11+) works too. Pair with `adb pair` / `adb connect`, and the phone shows
  up as *Wi-Fi*.
- **Android Studio emulators** with API 31+ images show up as *Emulator*.

Next, [pick a location](usage.md). If something doesn't work, see [Android troubleshooting](troubleshooting.md#android).

---

[← Back to the README](../README.md)
