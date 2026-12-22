# PanelScope 0.1.0

[简体中文](RELEASE-NOTES.zh-CN.md)

PanelScope brings four Bluecurve-style resource monitors to KDE Plasma 6 on
Linux. Add just the widgets you need. They share one local user service.
Click a reading to see up to a minute of activity and the busiest processes.

## Highlights

- **CPU and memory.** Choose bars, line charts or rings. Expand a process
  group to see individual PIDs. Hover over the ranking to keep its order.
- **GPU.** Follow core and memory usage on two lines, set independent color
  alerts and compare engine activity when the driver provides it.
- **Network.** Sort by download or upload, check the link speed and switch
  between traffic totals since boot, today and this month. The **Unattributed**
  row shows traffic that could not be matched to a process without taking
  a slot in the ranking.
- **Plasma settings.** Configure each widget independently. Export its
  settings to another instance of the same widget. Horizontal and vertical
  panels, light and dark themes, English and Simplified Chinese are supported.

## Verify and install

Place these four files in a new directory and open a terminal there.

- `PanelScope-0.1.0.tar.gz`
- `SHA256SUMS`
- `RELEASE-NOTES.md`
- `RELEASE-NOTES.zh-CN.md`

```sh
sha256sum --strict --check SHA256SUMS &&
tar -xzf PanelScope-0.1.0.tar.gz
```

The archive is extracted only if all three checks pass. After successful
extraction, run these commands as your regular user in a Plasma session.

```sh
cd PanelScope-0.1.0 &&
./dev.sh --version &&
./install.sh --check
```

Expect `PanelScope 0.1.0`. An inactive service is normal before the first
install. The installer requires a systemd user session, Plasma QML modules,
system Python 3.9 or later with dbus-python and PyGObject, and GNU gettext.
See `README.md` in the extracted directory for distribution-specific packages.

After the required checks pass, run `./install.sh`. Open **Add Widgets** in
Plasma, search for **PanelScope** and drag the widgets onto your panel.

For an optional preview before installing, run `./dev.sh preview all --mock --expand`.
This uses simulated data and also needs PyQt6 and `dbus-run-session`.

## Upgrade or remove

- **From RC1 or RC2**, keep your widgets on the panel. Run the check and
  installer from the new source directory using the same account and XDG
  directories. Back up any local edits if the installer reports a conflict.
  Changes since RC2 cover version metadata, documentation, packaging and
  repository checks. Widget behavior and settings formats are unchanged.
- **To uninstall**, remove the widgets from the panel and run `./uninstall.sh`
  from the source directory. Saved traffic totals are retained.

## Test coverage and known limits

RC1 was tested on Kubuntu 26.04.1 LTS, Fedora 45 with KDE and Arch Linux.
The network fix was retested on Kubuntu and Arch. RC2 completed 12 hours of
offscreen testing on a Radeon RX 7800 XT with 43,200 successful polls and no
collector restarts. See `docs/compatibility.md` in the archive for details.

- **NVIDIA NVML and Intel i915/Xe are experimental.** Tests used simulations.
  Sensors and process counters depend on drivers and permissions. CPU, memory
  and network monitoring work without a supported GPU.
- **Process traffic** requires KDE's `ksgrd_network_helper`. The ranking and
  unattributed rates cover the whole machine, even when one interface is
  selected. Interface speeds and totals still work without the helper.
  Some virtual interfaces have no reported link speed.

## Feedback and license

Use the [issue forms](https://github.com/lhfchym/PanelScope/issues/new/choose)
for bugs and hardware reports. Follow the [security policy](https://github.com/lhfchym/PanelScope/security/policy)
for private reports. Review diagnostic files before sharing them.

PanelScope is distributed under GPL-3.0-or-later. See `LICENSE` in the archive.
