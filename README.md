<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="artwork/wordmark-dark.svg">
    <img alt="PanelScope" src="artwork/wordmark.svg" width="327" height="90">
  </picture>
</h1>

<p align="center">
  <strong>System monitor for KDE Plasma 6 on Linux</strong><br>
  Click a panel reading to see the last minute of activity and the busiest processes.
</p>

<div align="center">

[简体中文](README.zh-CN.md) ·
[0.1.0 release notes](RELEASE-NOTES.md) ·
[Try it](#standalone-preview) ·
[Install](#install-for-the-current-user) ·
[Screenshots](docs/screenshots/README.md) ·
[Guide](docs/guide.md)

[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/en/panel-dark.png"><img src="docs/screenshots/en/panel.png" width="720" alt="GPU and VRAM trends, CPU and memory meters, and download and upload speeds"></picture>](docs/screenshots/README.md)<br>
[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/en/cpu-dark.png"><img src="docs/screenshots/en/cpu.png" width="358" alt="CPU details with the busiest processes and load across 12 logical CPUs"></picture>](docs/screenshots/README.md#cpu)
[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/en/network-dark.png"><img src="docs/screenshots/en/network.png" width="358" alt="Network details with two Firefox processes, link speed and daily traffic"></picture>](docs/screenshots/README.md#network)

CPU and network popups with simulated data · [KDE settings](docs/screenshots/README.md#kde-settings)

</div>

## What each widget shows

Add the Bluecurve-style widgets you need to a horizontal or vertical panel.
They share one local service and keep separate settings. The widgets follow
Plasma's light or dark theme and display English or Simplified Chinese.

| Widget | On the panel | Click to explore |
| --- | --- | --- |
| [GPU](docs/screenshots/README.md#gpu) | Core and VRAM trends | Sort by GPU usage or VRAM and compare rendering, compute and video engines |
| [CPU](docs/screenshots/README.md#cpu) | Usage, temperature or both | Find the busiest core and check process usage and load averages |
| [Memory](docs/screenshots/README.md#memory) | Usage, used or available capacity | Rank applications by private memory and check cache and swap |
| [Network](docs/screenshots/README.md#network) | Download and upload rates | Check link speed and traffic totals since boot, today and this month |

**Find a busy process.** In the example above, two Firefox processes are
downloading data. Click **↓** to sort by download speed or **↑** to sort by upload
speed. Hover over the list to hold its order and click **+** to see each process.
The [**Unattributed** row](docs/guide.md#unattributed-traffic) shows download and
upload rates for traffic that PanelScope could not match to a process.

**Customize the readings.** Right-click a widget and choose **Configure**.
CPU and memory offer a bar, line chart or ring. Bars and line charts support
[four reading layouts](docs/guide.md#reading-layouts). Set separate color alerts for
GPU core and VRAM, or [export settings](docs/guide.md#settings-management) for another instance.

## Standalone preview

Run the preview from the extracted source directory or the repository root.
You can try all four widgets without installing them or restarting Plasma.
The preview needs the [runtime libraries](#install-for-the-current-user)
plus PyQt6 with QtQuick and QtQml, and `dbus-run-session`.
See [packages by distribution](#packages-by-distribution) if a module or command is missing.

```sh
./dev.sh preview all --mock --expand
```

The preview opens with GPU details. Switch between simulated cards or click
the network widget to [explore process traffic](docs/screenshots/en/preview.png). Keep `--mock` for
shareable screenshots. [Live mode](docs/guide.md#standalone-preview) can show real process names.

## Install for the current user

Use a terminal in your Plasma 6 session and run the scripts as your regular
user. For **PanelScope 0.1.0**, put `PanelScope-0.1.0.tar.gz`, `SHA256SUMS`,
`RELEASE-NOTES.md` and `RELEASE-NOTES.zh-CN.md` in a new directory. From there,
verify all three files before extracting the archive.

```sh
sha256sum --strict --check SHA256SUMS &&
tar -xzf PanelScope-0.1.0.tar.gz &&
cd PanelScope-0.1.0
```

Stop if verification or extraction fails. If you already have a Git checkout,
skip this step and start in the repository root.

### Check your environment

- **Desktop** — A systemd user session, Qt 6 Quick and the Plasma QML modules,
  including Kirigami, KI18n, KCMUtils, KQuickControls, Plasma5Support and workspace D-Bus.
  KI18n must export the creatable `KLocalizedQmlContext` type with its QML type metadata
  (upstream 6.23 or later, or a distribution backport).
- **Tools** — GNU gettext (`msgfmt`) and system Python 3.9 or later
  (`/usr/bin/python3`) with dbus-python and PyGObject, including GLib and GLibUnix.

Run the read-only check first. An inactive service is normal before the first
installation. Missing requirements or an unreachable systemd user session
stop the installer.

```sh
./dev.sh --version
./install.sh --check
```

For the release archive, expect `PanelScope 0.1.0`. If all required checks
pass, go straight to [installing the widgets](#install-the-widgets).

### Packages by distribution

Use the row for your system if the check reports the listed items. Preinstalled
packages vary by desktop image. See the [compatibility results](docs/compatibility.md)
for the exact environments we tested. Skip the last column for normal panel use.

| Desktop | Missing in our test | Install missing dependencies | Optional standalone preview |
| --- | --- | --- | --- |
| Kubuntu 26.04.1 LTS | `msgfmt`, `org.kde.ki18n` | `sudo apt install gettext qml6-module-org-kde-ki18n` | `sudo apt install python3-pyqt6.qtquick dbus-daemon` |
| Fedora 45 with `@kde-desktop` | `msgfmt` | `sudo dnf install gettext` | `sudo dnf install python3-pyqt6 dbus-daemon` |
| Arch Linux with `plasma-meta` | Python `dbus` | `sudo pacman -S --needed python-dbus` | `sudo pacman -S --needed python-pyqt6 dbus` |

Run `./install.sh --check` again in a terminal in your Plasma session.
Use `sudo` only for the package manager. Run both PanelScope scripts as your own user.

### Install the widgets

Once the required checks pass, install the four widgets and start the shared
`panelscope.service` user service.

```sh
./install.sh
```

Open Plasma's **Add Widgets**, search for **PanelScope** and add the widgets
you want. The installer leaves your panel layout intact. If Plasma still
shows cached entries, save your work before signing out and back in.

### Update or remove

Keep the original user account and XDG directories for both operations.

- **Update from RC1 or RC2.** Run `./install.sh --check` and then `./install.sh`
  from the new source directory. Leave the widgets on the panel. If the installer
  reports [file conflicts](docs/guide.md#updates-and-file-conflicts), back up local edits first.
- **Remove.** Remove the widgets from the panel, then run `./uninstall.sh`.
  The uninstaller keeps saved traffic totals.
- **Repair an interrupted legacy installation.** Use `./install.sh --repair-legacy`
  only if installation stopped after copying the backend and before adding any widgets.

## Hardware support

The main test system runs **Plasma 6.6.7 with a Radeon RX 7800 XT**.
GPU and network helper checks are advisory. The CPU, memory and network
widgets work without a supported GPU.

| Feature | Requirements and test status |
| --- | --- |
| AMD | Tested on a Radeon with the Linux AMDGPU driver |
| NVIDIA | Experimental, simulated tests only. Requires the driver's [NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) and [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) importable as `pynvml` by system Python |
| Intel | Experimental, simulated tests only. Estimates usage from readable i915 or Xe DRM client counters |
| Per-process traffic | Requires KDE's `ksgrd_network_helper` with distribution-provided permissions. Interface speeds and totals still work if it is unavailable |

Sensors and engine details vary by device. To help test NVIDIA or Intel hardware,
see [how to record and replay GPU samples](docs/development.md#record-and-replay-gpu-samples).

## Help and contributions

[Diagnostics](docs/guide.md#diagnostics) · [Development guide](docs/development.md) · [Report a bug or contribute](CONTRIBUTING.md) · [Report a security issue privately](SECURITY.md) · [Changelog](CHANGELOG.md)

## License

Copyright © 2026 PanelScope contributors. You may redistribute and modify
PanelScope under the [GNU General Public License](LICENSE) as published by
the Free Software Foundation, either version 3 or, at your option, any later
version (`GPL-3.0-or-later`). PanelScope comes without warranty.

This covers the project's code, translations, documentation and
[original artwork](artwork/README.md). See [Licensing and credits](docs/licensing.md)
for the wordmark, desktop icons in screenshots and separately installed dependencies.
