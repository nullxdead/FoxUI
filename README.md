# FoxUI 3.3 · FoxOS Pad

Touch-first Qt Quick and Wayland shell for Lenovo Tab M11 (TB330 series) on Ubuntu 24.04 ARM64. Developer preview.

![FoxUI desktop](docs/home.png)

## On the tablet

Swipe up from the bottom to go home. Hold the navigation bar to take a screenshot. Swipe down from the left side of the status bar for notifications or from the right for quick settings. Hold an icon to pin or move it.

FoxUI includes a shared Russian, Ukrainian and English keyboard, windowed PC mode, device settings, a gallery, file manager, calculator, clock, notes, terminal, music player and V4L2 camera interface. The browser uses [TeOS Browser](https://github.com/teemofoxters/TeOS-Browser). Telegram Desktop is installed separately. On first session startup FoxUI registers FoxBoot and Vesktop. If Vesktop is missing it tries a per-user Flatpak installation from Flathub. Install Flatpak and connect to the internet first. Opening Vesktop retries installation. Known old local shortcuts are backed up in ~/.local/state/foxui after Vesktop is detected. Rolling back UI files leaves installed applications, shortcuts and preferences in place.

FoxBoot selects the next session using /etc/foxos-safe on tablets configured as described in docs/autostart.md. Confirm in foot with sudo in FoxUI or via pkexec in GNOME. Check the displayed target and reboot manually. The FoxBoot shortcut in GNOME selects FoxOS again. No automatic reboot or partition changes.

Set an optional six-digit PIN in Устройства → Экран и блокировка. After a swipe, use the on-screen keypad. Five failed entries trigger a 30-second pause. Change or disable the PIN with the current code. Unlock sound uses pw-play, paplay or aplay. **This is a shell curtain, not an OS authentication boundary.** It does not use PAM or a Wayland session lock. Other sessions, compositor shortcuts, shell failure or access to the user account can bypass it. Rolling back to 3.1 disables PIN enforcement. The power key switches off the display while keeping the OS running. Deep suspend is disabled. Hardware support depends on the tablet kernel. The test kernel exposes no built-in V4L2 camera or usable accelerometer.

### Physical keyboards

For USB and paired Bluetooth keyboards, use Alt+Shift to cycle EN → RU → UA. Super+L locks the screen and Super+F opens Files. Press Enter or Space to raise the curtain, or start typing your PIN directly. Use Backspace to correct digits and Escape to return to the clock. The sixth digit submits automatically. With the display off, the first key wakes the screen.

The on-screen keyboard hides when a typing device is detected. To keep both keyboards, turn off «Скрывать экранную при подключении» under Устройства → Экран и блокировка. Restart the entire FoxUI session once after installing 3.3.2 to reload Sway, keyboard, status and guard.

## Build on ARM64

Use the Qt dependencies in [tests/build.Dockerfile](tests/build.Dockerfile). The Wayland helpers also need Meson, Ninja, GCC, pkg-config, wayland-scanner, wayland-protocols and the development headers for Wayland, Cairo, xkbcommon and PAM.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
mkdir -p bin
install -m755 build/foxshell bin/foxshell
./lock/build.sh
sha256sum bin/fox{shell,im,idle,keys,lock-bin} > bin/SHA256SUMS
bash tests/check.sh
python3 tests/update_test.py
```

This tree contains source and artwork for a prepared tablet. It does not include a firmware image, user data, kernel, device-specific privileged tools, prebuilt binaries or vendor packages. See [device setup](docs/direct.md) and [boot and recovery](docs/autostart.md). Review service paths and hardware assumptions before deploying. The example layout uses ~/FoxOS, user ubuntu and UID 1000. Runtime dependencies include Python GI, GTK 3, GTK Layer Shell, VTE 2.91, GStreamer, PipeWire, BlueZ and NetworkManager.

## Updates

On an existing compatible installation run `scripts/foxupdate --check` to read [version.json](version.json) from a pinned main commit. Use `--apply` to install a newer compatible UI or `--rollback` to restore the previous files. After first installing 3.3.1, save work and restart the session once from ttyGS0 with `sudo systemctl restart fox-test.service` on a prepared tablet. The supervisor then restarts foxshell on version changes after the updater releases its lock, and up to three times in 30 seconds after unexpected exits. Other apps remain open during shell restarts. Changes to Sway configuration and background helpers still need a session restart. An interrupted installation is recovered at startup. The updater checks SHA-256, stages user-level files, saves a backup and runs an offscreen QML smoke test. Hashes are supplied by this repository and are not independent signatures. Runtime upgrades require a separate ARM64 build. Maintainers can regenerate the manifest using `python3 tests/manifest.py` on the target build.

Use `scripts/foxwallpapers` to install the FoxOS collection in GNOME. Use `scripts/foxwallpapers --restore` to restore previous GNOME wallpaper settings.

## Credits

FoxLock is derived from swaylock 1.7.2. See [license](lock/LICENSE) and the notices inside the Wayland XML files. Licensing of remaining components is pending review.

[Project website](https://0xdead.lol/)
