# PanelScope changelog

[简体中文](CHANGELOG.zh-CN.md) · [README](README.md)

## 0.1.0

[Release notes and known limits](RELEASE-NOTES.md)

This first stable release brings together the features and fixes from RC1
and RC2. You can [upgrade in place](#upgrading-from-a-development-build-or-release-candidate).

### Panel and monitoring

- Four independent Plasma 6 widgets for CPU, memory, network and GPU, with
  one shared user service. Click a widget to see recent history and processes.
- CPU and memory support bars, line charts and rings. Bars and line charts
  offer four reading layouts. Set separate alert thresholds for CPU, memory,
  GPU core and VRAM.
- Horizontal and vertical panels, light and dark themes, and English and
  Simplified Chinese text.
- Per-interface speeds, link speed, boot, daily and monthly traffic totals,
  and per-process traffic when the KDE helper is available.
- GPU and memory trends, per-engine activity and device selection. AMDGPU
  has been tested on a Radeon RX 7800 XT. NVIDIA NVML and Intel i915/Xe
  support remain experimental and need hardware testing.

### Settings and tools

- Import or export settings for individual widgets. Developer tools include
  local diagnostics and an isolated KDE test desktop.
- Try all four widgets with simulated data in the standalone preview or replay
  a recording of GPU activity.

### Fixes during testing

- RC2 fixed a gap in RC1's network table for some incoming connections.
  When KDE reports an unknown PID or PanelScope cannot read the process name,
  an [Unattributed row](docs/guide.md#unattributed-traffic) shows download and
  upload rates separately. It preserves all ranking slots and leaves interface
  totals unchanged.
- Correct readings when CPU or GPU devices change.
- Clear stale readings on sampling errors and correct history and Intel
  usage at half-second refresh intervals.
- Keep rankings stable when expanding a group, allow scrolling in tall
  popups and retain network units on narrow panels.
- Check for a creatable KI18n translation context before installation.
  Preserve the inventory so an interrupted uninstall can be retried.
- Clean up failed settings, diagnostic and recording writes and preserve
  existing files.
- Diagnostics and installation checks now find Qt 6 tools outside the default
  `PATH` on Arch Linux. The report includes the Qt version again.
- The standalone preview initializes KDE translation support on the GUI
  thread, preventing a Qt event filter warning during offscreen rendering.
- English and Chinese README links now open the correct guides, screenshots
  and full-size images from branch and directory pages on Forgejo.

### Upgrading from a development build or release candidate

- Run `./install.sh` from the new source directory using the same account and
  XDG directories. You can keep the existing installation. The installer preserves
  ring layouts and GPU readout choices and stops on [conflicting edits](docs/guide.md#updates-and-file-conflicts).
  Uninstalling retains traffic history.
- The collector backs up malformed traffic data before replacing it. If a
  backup cannot be written, it continues sampling in memory.
- GPU recording format 2 preserves process groups. Format 1 recordings
  still replay as individual processes.
