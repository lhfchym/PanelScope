# PanelScope

[简体中文](README.zh-CN.md)

Four panel widgets for KDE Plasma 6 on Linux. Add CPU, memory, network and GPU
individually. Each opens a 60-second chart with a sortable or expandable process
list. All four use one local Python service.

This development snapshot targets horizontal panels. The widget UI is currently
in Simplified Chinese. Testing has focused on Plasma 6.6.7 with AMDGPU. A project
license and a broader compatibility review are pending before public release.

## Install for the current user

Requires Plasma 6 with Kirigami, Plasma5Support and the Plasma workspace D-Bus
QML module, a systemd user session, and system Python 3 with dbus-python and
PyGObject including GLibUnix. Process traffic needs KDE's
`ksgrd_network_helper` with the permissions supplied by your distribution.
GPU metrics require AMDGPU sysfs counters. Other widgets work without a GPU.

Run `./install.sh` from a checkout, then search for **PanelScope** in Add Widgets.
The script installs four packages in the user data directory and enables
`panelscope.service`. It leaves existing panel layouts and KDE widgets alone.
Log out and back in if Plasma still shows cached packages. Run the script again
to update. To uninstall, remove the widgets from the panel and run
`./uninstall.sh`. Saved traffic totals are retained.

## Controls and data

- Click a widget to open details. Middle-click launches Plasma System Monitor.
  The network arrows choose download or upload sorting. Click the totals row
  to cycle through interface counters, today and this month.
- Expand a process group to see individual PIDs. Hovering holds the order.
  CPU percentages use all logical processors. Per-process memory estimates
  private resident pages. System memory uses MemTotal minus MemAvailable.
- The GPU graph shows core utilization and VRAM percentage over 24 seconds.
  The two readouts show core percentage and used GiB. Per-process GPU usage
  estimates the busiest engine. Shared buffers can appear in multiple clients.
- Only physical interfaces contribute to aggregate network totals. Applications,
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
data. The profiles illustrate how the UI handles different readings. NVIDIA
and Intel driver support and real multi-GPU selection remain untested and
unimplemented. The mock controls appear in the GPU and combined views.

Switch between normal load, saturated core or memory, missing sensors,
unavailable GPU and two simulated devices. Change panel height (24–56 px)
and panel colors while keeping the classic popup. Click the panel to switch
or close details. The preview does not launch applications on middle click.
`--screenshot` saves a new PNG and quits. Run `./dev.sh preview --help` for
options. To exercise the preview and its controls, run `bash tests/preview.sh`
with PyQt6 QtTest installed.

## Development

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

The last two tests use separate D-Bus sessions. They require Qt 6 Quick and Test
development packages, pkg-config, g++, KWin Wayland and plasmawindowed.
For service diagnostics use `journalctl --user -u panelscope.service`.

### GPU backends

Implement the `Backend` protocol in `backend/gpu_backends/api.py`. Return a
`Sample` once per second, collect `Details` only on demand and invalidate
process deltas in `reset()`. Probes return a backend or `None`. The first
available backend is selected. A missing device leaves the other widgets
operational. `GPUManager` owns history, gap handling and the common D-Bus
response. Optional fields use `None`. Without a memory budget the graph draws
only the utilization series.

The production probe currently selects the first readable AMDGPU card in
numeric DRM order. `amdgpu.py` reads sysfs and hwmon. `amd_clients.py` resolves
DRM clients from accessible fdinfo files only while GPU details are requested.
The first process sample establishes a baseline. Handles are rediscovered
about every four seconds and a long gap discards the baseline. On VCN 4 the
video row combines encoding and decoding. Hardware-independent tests build
a temporary sysfs tree and replay synthetic client counters.
