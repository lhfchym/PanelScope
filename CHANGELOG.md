# PanelScope changelog

[简体中文](CHANGELOG.zh-CN.md) · [README](README.md)

## 0.1.0

[Release notes and known limits](RELEASE-NOTES.md)

## 0.1.0-rc.2

- The network popup now shows **Unattributed** download and upload rates
  when KDE reports an unknown PID or the process name is unavailable.
  The extra row leaves all ranking slots available for named processes.

## 0.1.0-rc.1

### Added

- Four independent Plasma 6 widgets for CPU, memory, network and GPU, with
  one shared user service. Click a widget to see recent history and processes.
- Configurable readings, graphs and load thresholds, horizontal and vertical
  panels, light and dark themes, and English and Simplified Chinese text.
- Per-interface speeds, link speed, boot, daily and monthly traffic totals,
  and per-process traffic when the KDE helper is available.
- GPU and memory trends, per-engine activity and device selection. AMDGPU
  has been tested on a Radeon RX 7800 XT. NVIDIA NVML and Intel i915/Xe
  support remain experimental and need hardware testing.
- Per-widget settings import and export, local diagnostics, a standalone
  preview, an isolated KDE desktop and GPU recording and replay.
- A blue P with a copper wave identifies PanelScope in the README and
  standalone preview. The four Plasma widgets keep their individual icons.

### Fixed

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

### Upgrading development builds

- Old ring displays and GPU readout choices survive upgrades. Keep the
  original XDG directories. Installation checks file ownership and stops
  on conflicting edits. Uninstalling keeps traffic history.
- The collector backs up malformed traffic data before replacing it. If a
  backup cannot be written, it continues sampling in memory.
- GPU recording format 2 preserves process groups. Format 1 recordings
  still replay as individual processes.
