# PanelScope 0.1.0-rc.2

[简体中文](RELEASE-NOTES.zh-CN.md)

This second release candidate is for testing on Linux with KDE Plasma 6.
Add any combination of GPU, CPU, memory and network widgets. They share one
user service. Click a reading to see recent activity and the busiest processes.

## Changes in RC2

The network popup now shows an **Unattributed** row below the process ranking.
It includes download and upload rates when KDE cannot identify the PID or a
process has already exited. The row leaves all ranking slots available for
named processes and does not add traffic to interface totals a second time.

## Try the candidate

Keep the source archive, both release notes and `SHA256SUMS` together.
In a fresh directory, run the following commands in order. Stop if any check
fails. The preview uses simulated data and requires PyQt6 and dbus-run-session.

```sh
sha256sum --check SHA256SUMS
tar -xzf PanelScope-0.1.0-rc.2.tar.gz
cd PanelScope-0.1.0-rc.2
./dev.sh --version
./install.sh --check
./dev.sh preview all --mock --expand
```

See `README.md` inside the archive for dependencies. To install or upgrade,
run `./install.sh` as your regular user in Plasma, keeping the same account
and XDG directories. Reopen the widget settings and check saved readouts,
alert thresholds and traffic totals. If the installer reports a conflict,
back up local edits before proceeding. To uninstall, remove the widgets from
your panel and run `./uninstall.sh`. Traffic history is retained.

## What to test

- With incoming connections, check that any unattributed traffic stays below
  the ranked processes when you change the sort order. The row should disappear
  when there is no more unattributed traffic.
- Switch between bars, charts and rings, try a vertical panel and expand
  grouped processes while the pointer holds the ranking order.
- Compare GPU core and VRAM alerts. Change the network interface and switch
  between boot, daily and monthly totals. Check that daily totals survive a reboot.
- Export and import settings on a second widget of the same type. Verify that
  a failed export leaves existing files intact.

## Known limits

- Development builds were tested on a Radeon RX 7800 XT. NVIDIA NVML and
  Intel i915/Xe are experimental and have only simulated coverage. Sensors
  and per-process counters depend on drivers and permissions. The other
  widgets work without a supported GPU.
- Per-process traffic needs KDE's `ksgrd_network_helper`. Rankings cover
  the whole machine even when a single interface is selected.
  Some virtual interfaces report no link speed.
- RC1 was tested on Kubuntu, Fedora and Arch. The network fix was retested
  on Kubuntu and Arch. RC2 still needs endurance testing.

For feedback, include the version, archive checksum, distribution, Plasma
version and steps to reproduce. Review diagnostic files before sharing.
See `CONTRIBUTING.md` for bug reports and `SECURITY.md` for private reports.
