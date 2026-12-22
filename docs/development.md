# PanelScope development guide

[简体中文](development.zh-CN.md) · [Project overview](../README.md) · [User guide](guide.md) · [Contributing](../CONTRIBUTING.md)

[Build and test](#build-and-test) · [Nested desktop](#nested-kde-test-desktop) · [GPU recording](#record-and-replay-gpu-samples) · [GPU backends](#gpu-backends) · [Collector overhead](#measuring-collector-overhead)

## Build and test

See the [compatibility results](compatibility.md) for the tested distributions,
software versions and checks that still need physical hardware.

Run `./dev.sh --version` to identify the checkout. Change the product version
only in [backend/__init__.py](../backend/__init__.py). Staging, the installation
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

[GitHub Actions](../.github/workflows/ci.yml) checks shell syntax, builds the
source package twice, verifies checksums and runs the Python and JavaScript
tests from a fresh extraction on pushes and pull requests to `main`.
Run the installation and desktop checks locally before a release.

The Qt checks use Qt 6 Quick and Test development packages, pkg-config and g++.
The load test needs the [nested desktop](#nested-kde-test-desktop) dependencies. It creates a
temporary checkout to verify polling, reload, persistence and reset without
disturbing a running development desktop.

| UI check | Command |
| --- | --- |
| Rendering and clicks at 100%, 125% and 150% scale | `bash tests/check.sh` |
| Preview controls and screenshots, requires PyQt6 QtTest | `bash tests/preview.sh` |
| Vertical Plasma panel | `python3 tests/panel_smoke.py` |
| Native settings and persistence | `python3 tests/config_smoke.py` |
| Settings import and export | `python3 tests/transfer_smoke.py` |
| Migration of existing readings | `python3 tests/readout_upgrade.py` |

For service diagnostics use `journalctl --user -u panelscope.service`.
See the [contributing guide](../CONTRIBUTING.md) for tests by area.

## Build a release or release candidate

Set the product version, update both release notes and changelogs, and commit
the changes. Run `./dev.sh package` in the clean Git checkout. The command
prints the output directory under `build/release/<version>/<commit>/`.
It packages the files tracked at HEAD under a single versioned directory
and copies both release notes from the archive. Untracked files stay local.
If an existing output differs, inspect it before rebuilding. Packaging is
local and creates no tag.

The packager builds twice using the same commit and tools and compares the
bytes before saving anything. Git supplies the commit time and file modes.
The gzip header omits the build time and filename. To verify all three files
with GNU coreutils, run `sha256sum --strict --check SHA256SUMS` in the output
directory. Keep the archive checksum with your test results.

### Check the packaged source

Run `./dev.sh check-release` as a regular user in Plasma. This builds the
package, verifies the checksums and extracts a fresh copy for the tests. It
requires Git, GNU tar and coreutils, Node.js, and the build, preview and
headless desktop dependencies listed in this guide. The installer test uses
a temporary home and a stand-in for systemctl. Plasma tests use isolated
headless sessions. The command stops on the first failure. See the summary
and individual logs in the printed directory under `build/release-checks/`.

Use `./dev.sh check-release --require-nvml` for a full run. The simulated
driver test requires a C compiler and `pynvml` for `/usr/bin/python3`. If
the binding is installed separately, set `PYTHONPATH` to its absolute directory
for this command. Only the driver test receives it. Without the flag, a
missing binding is reported as a skip. Distribution, physical hardware and
[history checks](history-review.md) remain separate.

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

## Record and replay GPU samples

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

## GPU backends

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

## Measuring collector overhead

`./dev.sh benchmark --seconds 30` measures the four panel requests once per
second on a private D-Bus session with temporary traffic state. Use
`--copies 4 --details` for four sets of widgets with CPU, memory and GPU details.
The JSON includes collector CPU as a percentage of one logical processor, RSS
samples in MiB, and client-side mean and p95 D-Bus latency. It excludes Plasma
rendering and network process capture. Compare multiple runs on the same host.
