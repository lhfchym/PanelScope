<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="artwork/wordmark-dark.svg">
    <img alt="PanelScope" src="artwork/wordmark.svg" width="327" height="90">
  </picture>
</h1>

[简体中文](README.zh-CN.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Four panel widgets for KDE Plasma 6 on Linux. Add CPU, memory, network and GPU
individually. Each opens a history chart with a sortable or expandable process
list. All four use one local Python service.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/en/panel-dark.png">
    <img src="docs/screenshots/en/panel.png" width="792" alt="GPU and VRAM chart, CPU and RAM meters, and download and upload speeds">
  </picture>
</p>

This screenshot uses simulated data. [Browse the widgets and KDE settings](docs/screenshots/README.md)
or [try the standalone preview](#standalone-preview).

This development snapshot supports horizontal and vertical panels. The widgets
follow KDE language preferences with Simplified Chinese translations and an
English fallback. Testing has focused on Plasma 6.6.7 with AMDGPU.

## License

Copyright © 2026 PanelScope contributors. You may redistribute and modify
PanelScope under the [GNU General Public License](LICENSE) as published by
the Free Software Foundation, either version 3 or, at your option, any later
version (`GPL-3.0-or-later`). PanelScope comes without warranty.

This covers the project's code, translations, documentation and
[original artwork](artwork/README.md). External
dependencies, including KDE, Qt, Python bindings and GPU drivers, are
provided separately under their own licenses.

## Install for the current user

Requires Plasma 6 with Kirigami, Plasma5Support and the Plasma workspace D-Bus
QML module, a systemd user session, and system Python 3 with dbus-python and
PyGObject including GLibUnix. Install the KDE KI18n QML module and GNU
gettext (`msgfmt`) to build and use the shared translation catalog. Process traffic needs KDE's
`ksgrd_network_helper` with the permissions supplied by your distribution.
AMD uses the Linux AMDGPU driver. NVIDIA support is experimental and uses
[NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)
and [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) (imported as
`pynvml` by `/usr/bin/python3`). The binding is optional. Intel i915 and Xe support is
experimental and uses Linux DRM fdinfo. Other widgets work without a GPU.

Run `./install.sh --check` for a read-only preflight. Installation also runs
these checks before writing files. Missing required Python or Qt modules
and an unreachable user service manager stop installation. The GPU and
network helper checks are advisory. A file capability is a hint, and actual
traffic visibility depends on the session. An inactive collector is expected
on a new installation.

Run `./install.sh` from a checkout, then search for **PanelScope** in Add Widgets.
The script installs four packages in the user data directory and enables
`panelscope.service`. It leaves existing panel layouts and KDE widgets alone.
Log out and back in if Plasma still shows cached packages. Run the script again
to update. To uninstall, remove the widgets from the panel and run
`./uninstall.sh`. Saved traffic totals are retained. Use the original XDG directories for updates and removal. The installer checks its file inventory and stops on conflicts to preserve local edits.
For legacy empty markers only known package files are adopted. Migration also
requires the original service
enablement link to verify the location.

## Native widget settings

Right-click a widget and open Configure. Each instance has its own settings.
The General page offers 0.5, 1, 2 or 5 second refresh, 15, 30 or 60 seconds
of popup history, 5, 10 or 15 entries, process grouping, hover ordering and a
middle-click action. Resetting a page takes effect on Apply. History uses
one-second samples. The five-second view keeps sampling process deltas
between repaints. Test the actual Plasma dialog with `python3 tests/config_smoke.py`
in a disposable test desktop.

The GPU page selects a device by PCI address, dual or core-only chart, core
ring, graph colors and visibility of engine details. A missing
selected card stays unavailable until rediscovered on service restart.
Color selection needs org.kde.kquickcontrols and QtQuick.Dialogs.

The Network page selects an interface or combines physical interfaces with
optional virtual devices (excluding lo and veth). Choose automatic units,
KiB/s, MiB/s or Mbit/s, 0–2 decimals, upload order, one or two rows and
the initial totals period. Process rankings always cover the whole machine
and use KiB/s in automatic mode. Existing aggregate counters are preserved.
Per-interface daily and monthly counters start when first recorded.

### Diagnostics

Choose **Configure → Diagnostics → Generate report**. Review the local report
and use Copy report to share it manually. When the service is unavailable,
run `./dev.sh diagnose` from the checkout. It prints the path to a new private
JSON file under `build/`. Select a new path with `--output FILE`.
The report lists versions, missing dependencies, systemd unit and hardware
checks, plus counts of recognized error lines among the latest 100 service
log entries. It excludes raw log lines, addresses, user and process names,
paths, device IDs and usage history. Nothing is uploaded. The isolated test
desktop reports its own environment and does not run the systemd user unit.

### Settings management

Use **Configure → Settings management** to export the current widget to a new
local `.panelscope.json` file. It includes device selection, general and display
settings. It excludes usage history and process data. Existing files are
preserved. The collector checks ownership, format, version, widget type,
field types, ranges and alert thresholds before importing. Import and Restore
all defaults take effect on **Apply** and only affect the current instance.
Use `python3 tests/transfer_smoke.py` to exercise the native page in isolation.

### CPU, memory and GPU readouts

Vertical panels place the readings below their graphs. The two network directions
stack automatically. Returning to a horizontal panel restores the configured layout.
The panel and popup follow the light or dark theme. Run `python3 tests/panel_smoke.py`
for a disposable vertical Plasma panel and `bash tests/check.sh` for Qt render tests
at 100%, 125% and 150% scale.

Choose a layout for each CPU or memory meter, CPU or memory chart and either
GPU chart. Check the preview before applying. Fresh installs use a 16 px meter
with a name and value for CPU and memory, and an 88×30 dual chart with two
readings for GPU. Upgrades preserve existing graph and readout choices.
Test migration with `python3 tests/readout_upgrade.py`.

| Layout | Display beside the graph |
| --- | --- |
| Graph only | Hover for readings |
| Large number | One primary value |
| Name and value | A short label above the primary value |
| Two readings | Primary value above a different metric |

CPU offers utilization and temperature, plus average frequency as a secondary
reading. Memory offers utilization, used memory and available memory (余).
A compact value of 14.0G means 14.0 GiB. Unavailable readings show a dash.
Rings keep a centered reading and optional CPU temperature alongside.

Both GPU readings can show core utilization, VRAM percentage, used or available
VRAM, core or hotspot temperature, power, core clock or fan speed. Core usage
and memory values follow their series colors. Other readings use the theme
text color. Core and VRAM alerts have independent switches and thresholds.
VRAM alerts use the percentage of memory in use even when showing capacity.
They stay inactive if the total is unknown.

Graphs always represent utilization. Optional color alerts turn the graph
orange at 80% and red at 95% by default. Both thresholds are adjustable.
CPU process percentages can use the whole machine or one logical CPU as 100%.

## Controls and data

- Click a widget to open details. Middle-click launches Plasma System Monitor.
  The network arrows choose download or upload sorting. Click the totals row
  to cycle through interface counters, today and this month.
- Expand a process group to see individual PIDs. Hovering holds the order.
  The CPU panel always uses all logical processors. Per-process memory estimates
  private resident pages. System memory uses MemTotal minus MemAvailable.
- The default GPU graph shows core utilization and VRAM percentage over 24 seconds.
  The default readings are core percentage and used GiB. Per-process GPU usage
  estimates the busiest engine. Shared buffers can appear in multiple clients.
- Physical interfaces contribute by default. Bridges may double-count. Applications,
  proxies and virtual devices can give different process totals. If the KDE
  helper is unavailable, interface statistics still work.
- The collector provides snapshots on the session bus at
  `org.panelscope.Monitor`, object `/Panel`. Process details are collected on
  demand. Interface counters are persisted in
  `$XDG_STATE_HOME/panelscope/traffic.json` (default `~/.local/state/panelscope`).

## Standalone preview

Run from the checkout with the normal runtime dependencies, PyQt6 (QtQuick
and QtQml) and dbus-run-session. No installation or Plasma restart is needed.
The preview uses the widget QML on a private session bus and stores live
traffic counters in a temporary directory.

```sh
./dev.sh preview all --mock
./dev.sh preview gpu
./dev.sh preview gpu --mock-gpu nvidia --expand
./dev.sh preview all --mock-gpu amd --scenario dual --device 1
./dev.sh preview gpu --mock-gpu intel --scenario memory-full --theme dark --panel-height 36
./dev.sh preview all --mock --expand --screenshot build/preview.png
```

Choose `all`, `gpu`, `cpu`, `memory` or `network`. Without mock flags the
preview uses live data, including real process names. Use `--mock` for
shareable screenshots. `--mock-gpu` and `--scenario` also simulate **all**
data. The profiles illustrate how the UI handles different readings. NVIDIA and Intel profiles are synthetic. Device selection has been tested
with a single physical Radeon card and a simulated two-device setup. The mock controls appear in the GPU and combined views.

Switch between normal load, saturated core or memory, missing sensors,
unavailable GPU and two simulated devices. Change panel height (24–56 px)
and panel colors. The classic popup follows the selected palette. Click the panel to switch
or close details. The preview does not launch applications on middle click.
`--screenshot` saves a new PNG and quits. Run `./dev.sh preview --help` for
options. To exercise the preview and its controls, run `bash tests/preview.sh`
with PyQt6 QtTest installed.

### Record and replay GPU samples

From a checkout on the test machine, run a workload and capture 1–60 seconds
of readings. This works without installing the widgets. Allow two extra
seconds for the first counter deltas.

```bash
mkdir -p build
./dev.sh gpu-capture --samples 15 --output build/gpu-sample.json
./dev.sh preview gpu --replay build/gpu-sample.json --device 0 --expand
```

Omit `--output` to create a unique file under `build/`. A specified directory
must already exist. The command prints the local path and device indices.
It creates a private file, never overwrites a file and sends nothing.
Review the JSON before sharing it. Version 2 stores the driver family,
normalized sensor and engine values, availability flags and up to 64 busy
clients per card per second. Temporary client and application IDs preserve
process grouping without exporting names or PIDs. Version 1 recordings
still replay with a separate label for each client.
The capture excludes names, PCI addresses, timestamps, paths and raw logs.
Memory capacity and workload patterns may still reveal hardware characteristics.

Preview loops the samples on a private D-Bus session with no GPU probe.
It exercises the charts, missing values, sorting and details. It cannot
verify a driver's raw counters or reproduce access failures on the original
machine. For hardware feedback, include the driver version, workload type
and any differences you observed in a separate note.

## Nested KDE test desktop

On Wayland, open a separate KWin window with a Plasma desktop, a top panel
and the four widgets. Use Plasma's normal edit mode and context menus. The
blue wallpaper identifies the test environment and data source. Start with
simulated readings to explore the process lists and charts.

```sh
./dev.sh desktop --mock
```

The launcher runs in the foreground. Use another terminal in the same
checkout for the commands below.

| Command | Effect |
| --- | --- |
| `./dev.sh status` | Show the test layout, widget sizes, source, guest PID and generation |
| `./dev.sh reload` | Restage widgets and restart only the guest shell and collector, retaining configuration |
| `./dev.sh stop` | Close the desktop and keep the profile |
| `./dev.sh reset` | Stop and archive the profile in `build/desktop/previous-*`. The next launch starts fresh |

Closing the nested window also ends the session. Use `stop` for an orderly
exit after changing settings. One desktop runs per checkout. Restart for
changes to the launcher or its options. The profile and latest log are in
`build/desktop/profile/` and `build/desktop/session.log`. Cleaning build
removes these files and any archived profiles.

```sh
./dev.sh desktop --mock-gpu nvidia --scenario full
./dev.sh desktop --mock-gpu intel --width 1440 --height 900
./dev.sh desktop --headless --mock
./dev.sh desktop
```

Requires Linux with unprivileged user namespaces, Bubblewrap (`bwrap`),
dbus-run-session, KWin Wayland, Plasma 6 and kquitapp6. Run as a regular user.
The launcher checks private PID, user, mount, IPC and network namespaces
before starting KWin or Plasma. It provides a separate home, runtime directory
and D-Bus session. Source directories are mounted read-only. Failed checks
abort startup. Do not run the internal guest scripts in your login session.

Live mode can read CPU, memory and selected hardware counters. Only guest
processes and network devices are visible. Use simulated data for network
and process views. Windowed mode connects to the parent Wayland socket.
Headless mode creates a virtual output without a host display. Rendering uses
software. Host system bus, audio services and accelerated graphics are
unavailable. Use this environment for trusted widget development only.

## Development

Run `./dev.sh --version` to identify the checkout. Change the product version
only in [backend/__init__.py](backend/__init__.py). Staging, the installation
check and diagnostics use that value. Settings, GPU recordings and diagnostics
have separate format versions that change only when their formats change.

The launcher `monitor.py` starts `backend/service.py` (D-Bus) with
`backend/collector.py` (sampling and history). System, network and GPU data
come from separate backend modules. All widgets share `ui/`. The systemd
unit lives under `packaging/`.

Run these commands from the repository root. Staging generates packages under
`build/stage/plasma/plasmoids` without installing them. The installation test
uses temporary directories and a stub for systemctl.

```sh
python3 stage.py
python3 -m unittest discover -s tests
node tests/ranking.cjs
bash tests/install.sh
bash tests/check.sh
bash tests/load.sh
```

The Qt checks use Qt 6 Quick and Test development packages, pkg-config and g++.
The load test uses the nested desktop dependencies above. It creates a
temporary checkout to verify polling, reload, persistence and reset without
disturbing a running development desktop.
For service diagnostics use `journalctl --user -u panelscope.service`.
See the [contributing guide](CONTRIBUTING.md) for tests by area.

### GPU backends

Implement the `Backend` protocol in `backend/gpu_backends/api.py`. Return a
`Sample` once per second, collect `Details` only on demand and invalidate
process deltas in `reset()`. When the panel displays hotspot temperature, core
clock or fan speed, `panel_sensors()` supplies those readings without scanning
processes. Panel requests share the result until the next sample.
Each driver returns a `Discovery` with its cards, an optional issue and a
cleanup callback. Drivers are probed independently. A missing device leaves the other widgets
operational. `GPUManager` owns history, gap handling and the common D-Bus
response. Optional fields use `None`. Without a memory budget the graph draws
only the utilization series.

Automatic selection prefers AMDGPU (numeric DRM order), then NVIDIA, then
Intel. Explicit selections stay bound to their PCI address. `amdgpu.py` reads sysfs and hwmon. `amd_clients.py` resolves
DRM clients from accessible fdinfo files only while GPU details are requested.
The first process sample establishes a baseline. Handles are rediscovered
about every four seconds and a long gap discards the baseline. On VCN 4 the
video row combines encoding and decoding. Hardware-independent tests build
a temporary sysfs tree and replay synthetic client counters.

The inventory uses PCI addresses and independent sample windows for each card.
With a zero-sized local heap and a readable GTT counter, AMDGPU shows GTT
allocation as shared memory. No memory percentage or alert is calculated
without a budget. Missing per-process values show a dash.

NVIDIA reports core use, VRAM allocation, temperature and power when exposed.
Optional metrics include clocks, RPM and video encode/decode activity. The
process table merges graphics and compute lists by PID, reuses recent hardware
samples for up to two seconds and shows the busiest SM or video engine.
Run `bash tests/nvml.sh` with a C compiler and the Python binding for an
optional integration check using a local stub library. No NVIDIA card has
been tested on this development host.

Intel estimates utilization from [readable DRM clients](https://docs.kernel.org/gpu/drm-usage-stats.html).
Only an active Intel widget starts a worker to discover handles about every
four seconds. i915 reports engine time and [Xe](https://docs.kernel.org/gpu/xe/xe-drm-usage-stats.html)
reports active and total cycles. Two samples are needed. Each engine class
is normalized by its capacity and the busiest class is shown. The ≈ sign
marks an estimate. Invisible clients can reduce the result, and buffers
shared across clients can be counted more than once. Resident local or
shared bytes have no device budget here. Missing counters stay blank.
Both Intel paths have synthetic tests only.

### Measuring collector overhead

`./dev.sh benchmark --seconds 30` measures the four panel requests once per
second on a private D-Bus session with temporary traffic state. Use
`--copies 4 --details` for four sets of widgets with CPU, memory and GPU details.
The JSON includes collector CPU as a percentage of one logical processor, RSS
samples in MiB, and client-side mean and p95 D-Bus latency. It excludes Plasma
rendering and network process capture. Compare multiple runs on the same host.
