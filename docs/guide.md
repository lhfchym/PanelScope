# PanelScope user guide

[简体中文](guide.zh-CN.md) · [Project overview](../README.md) · [Screenshots](screenshots/README.md) · [Development guide](development.md)

[Controls and data](#controls-and-data) · [Widget settings](#native-widget-settings) · [Readouts](#reading-layouts) · [Settings management](#settings-management) · [Diagnostics](#diagnostics) · [Standalone preview](#standalone-preview)

## Controls and data

- Click a widget to open details. By default, middle-click opens Plasma System Monitor.
  The network arrows choose download or upload sorting. Click the totals row
  to cycle through totals since boot, today and this month.
- Expand a process group to see individual PIDs. Hovering holds the order.
  The CPU panel always uses all logical processors. Per-process memory estimates
  private resident pages. System memory use is `MemTotal` minus `MemAvailable`.
- The default GPU graph shows core utilization in blue and VRAM percentage
  in brown over 24 seconds. The readings show core percentage and used VRAM in GiB.
  Click the GPU or VRAM column to sort the table. Per-process GPU usage
  estimates the busiest engine. Shared buffers can appear in multiple clients.
- Network totals include physical interfaces by default. Bridges may double-count
  traffic, and resetting an interface can change its counters. Proxies, containers
  and sampling time can make the process totals differ from interface traffic.
  Interface statistics still work without the KDE helper. The installer checks
  the helper's file capabilities. Actual access depends on the session.
- The collector provides snapshots on the session bus at
  `org.panelscope.Monitor`, object `/Panel`. Process details are collected on
  demand. Daily and monthly totals start with the first sample and are saved in
  `$XDG_STATE_HOME/panelscope/traffic.json`, normally `~/.local/state/panelscope/traffic.json`.

### Unattributed traffic

When you open the network popup, KDE's `ksgrd_network_helper` reports traffic
by process. It may return an unknown PID for an incoming connection. A process
can also exit before PanelScope reads its name. The **Unattributed** row below
the ranking shows separate download and upload rates for this traffic. It appears
only when either rate is positive and uses the same units as the table.
Sorting, grouping and the process limit apply only to the named rows.

Both the ranking and this row cover the whole machine, even when you select
one interface. PanelScope uses the helper's measurements directly. It never
subtracts the visible rows from the interface speed or adds these rates to
the boot, daily or monthly counters.

## Native widget settings

Right-click a widget and open **Configure**. Each instance has its own settings.
On the [General page](screenshots/en/settings-general.png), choose a refresh
interval (0.5, 1, 2 or 5 seconds), history length (15, 30 or 60 seconds) and
ranking size (5, 10 or 15 entries). You can also group processes by name,
freeze the ranking on hover and change the middle-click action. Click **Apply**
after resetting a page. The history uses one-second samples. When the popup
refreshes every five seconds, the service still samples process activity
between updates.

On the [GPU page](screenshots/en/settings-gpu.png), select a device by PCI
address. Choose a dual chart, a core-only chart or a ring. You can hide the
engine details or customize the chart colors. The color picker requires
`org.kde.kquickcontrols` and `QtQuick.Dialogs`. If the selected card disappears,
it stays unavailable until the service restarts and detects it again.

The [Network page](screenshots/en/settings-network.png) selects an interface or combines physical interfaces with
optional virtual devices (excluding lo and veth). Choose automatic units,
KiB/s, MiB/s or Mbit/s, 0–2 decimals, upload order, one or two rows and
the initial totals period. Process rankings always cover the whole machine
and use KiB/s in automatic mode. Existing aggregate counters are preserved.
Per-interface daily and monthly counters start when first recorded.

### Reading layouts

Vertical panels place the readings below their graphs. The two network directions
stack automatically. Returning to a horizontal panel restores the configured layout.
The panel and popup follow the light or dark theme.

Choose a layout for the [CPU](screenshots/en/settings-cpu.png) or
[memory](screenshots/en/settings-memory.png) bar, or for any line chart.
Check the preview before applying. Fresh installs use a 16 px bar with a
label and value for CPU and memory, and an 88×30 dual chart with two readings
for GPU. Upgrades preserve existing graph and readout choices.

| Layout | Display beside the graph |
| --- | --- |
| Graph only | A 16 px bar or a 48 px chart. Hover for readings |
| Large value | One primary value |
| Label and value | A short label above the primary value |
| Two readings | Primary value above a different metric |

CPU offers utilization and temperature, plus average frequency as a secondary
reading. Memory offers utilization, used memory and available memory (marked **F**).
A compact value of 14.0G means 14.0 GiB. Unavailable readings show a dash.
Rings keep a centered reading and optional CPU temperature alongside.

Both GPU readings can show core utilization, VRAM percentage, used or available
VRAM, core or hotspot temperature, power, core clock or fan speed. Core usage
and memory values follow their series colors. Other readings use the theme
text color. Core and VRAM alerts have independent switches and thresholds.
VRAM alerts use the percentage of memory in use even when showing capacity.
They stay inactive if the total is unknown.

Graphs always represent utilization. Color alerts are off by default.
When enabled, they turn the graph orange at 80% and red at 95% unless you
change the thresholds. CPU process percentages can use the whole machine
or one logical CPU as 100%. In the latter case a multithreaded process can
exceed 100%.

## Settings management

Use **Configure → Settings management** to export the current widget to a new
local `.panelscope.json` file. It includes device selection, general and display
settings. It excludes usage history and process data. Existing files are
preserved. The collector checks ownership, format, version, widget type,
field types, ranges and alert thresholds before importing. Import and Restore
all defaults take effect on **Apply** and only affect the current instance.

## Updates and file conflicts

Run the [installer](../README.md#install-for-the-current-user) from the same
user account with the original XDG directories. Updates and removal check
the inventory and file contents before changing managed files. If a conflict
is reported, review the listed files and keep a copy of local edits.
For an older installation with an empty marker, migration only adopts known
files and checks the original service enablement link to confirm the location.

## Diagnostics

Choose **Configure → Diagnostics → Generate report**. Review the local report
and use Copy report to share it manually. When the service is unavailable,
run `./dev.sh diagnose` from the checkout. It prints the path to a new private
JSON file under `build/`. Select a new path with `--output FILE`.
The report lists versions, missing dependencies, systemd unit and hardware
checks, plus counts of recognized error lines among the latest 100 service
log entries. It excludes raw log lines, addresses, user and process names,
paths, device IDs and usage history. Nothing is uploaded. The isolated test
desktop reports its own environment and does not run the systemd user unit.

## Standalone preview

Run from the checkout with the [runtime libraries](../README.md#install-for-the-current-user),
PyQt6 (QtQuick and QtQml) and `dbus-run-session`. No installation or Plasma restart is needed.
The preview uses the widget QML on a private session bus and stores live
traffic counters in a temporary directory. Run one example at a time.
The second example uses live data and can show real process names.

```sh
./dev.sh preview all --mock
./dev.sh preview gpu
./dev.sh preview gpu --mock-gpu nvidia --expand
./dev.sh preview all --mock-gpu amd --scenario dual --device 1
./dev.sh preview gpu --mock-gpu intel --scenario memory-full --theme dark --panel-height 36
./dev.sh preview all --mock --expand --screenshot build/preview.png
```

Choose `all`, `gpu`, `cpu`, `memory` or `network`. The preview uses live data by
default. Use `--mock` for
shareable screenshots. `--mock-gpu` and `--scenario` also simulate **all**
data. The profiles illustrate how the UI handles different readings. Device
selection has been tested with a single physical Radeon card and a simulated
two-device setup. The mock controls appear in the GPU and combined views.

Switch between normal load, saturated core or memory, missing sensors,
unavailable GPU and two simulated devices. Change panel height (24–56 px)
and panel colors. The classic popup follows the selected palette. Click the panel to switch
or close details. The preview does not launch applications on middle click.
`--screenshot` saves a new PNG and quits. Run `./dev.sh preview --help` for
options.

See the development guide to [record and replay GPU samples](development.md#record-and-replay-gpu-samples).
