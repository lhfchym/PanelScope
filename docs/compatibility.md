# PanelScope compatibility results

[简体中文](compatibility.zh-CN.md) · [Installation commands](../README.md#packages-by-distribution) · [Development guide](development.md)

On 2026-12-22, all three desktops passed the installation, panel, upgrade
and removal checks with development build `ab8898b` after installing the
packages listed below. Each guest ran an x86-64 Plasma Wayland session with
four virtual CPUs, 8 GiB of memory, VirtIO graphics and a VirtIO network adapter.

| Desktop | Plasma | Qt | Python | Linux | Added for installation |
| --- | --- | --- | --- | --- | --- |
| Kubuntu 26.04.1 LTS | 6.6.6 | 6.10 | 3.14.4 | 7.0.0-30-generic | `gettext`, `qml6-module-org-kde-ki18n` |
| Fedora 45 | 6.8.4 | 6.12 | 3.15.0 | 7.3.9-300.fc45.x86_64 | `gettext` |
| Arch Linux | 6.8.4 | 6.12 | 3.14.10 | 7.3.9-arch1-1 | `python-dbus` |

Kubuntu used its desktop installer. Fedora used Cloud Edition with
`@kde-desktop` and SELinux enforcing. Arch used the December 15 cloud image,
updated before installing `plasma-meta`. The Fedora KDE Live image and other
package selections may have different prerequisites.

## Checks completed on all three desktops

| Check | Observed result |
| --- | --- |
| First install | English and Simplified Chinese checks identified missing packages. Installation stopped cleanly until the requirements were met. |
| Panel and service | The installer preserved the existing panel. All four widgets loaded on an added top panel and shared the running user service. |
| CPU and memory | Popups showed history and process rankings. Four logical CPUs were detected. Used and available memory added up to the total. |
| Network | A real HTTPS download appeared in the process table with both transfer rates. Daily totals persisted across a reboot and the boot counter restarted. |
| Native settings | All four configuration pages opened. A changed CPU reading layout survived reopening the dialog. The GPU alert controls and diagnostics page were accessible. |
| Reinstall and upgrade | Reinstalling preserved the panel. Upgrading from development commit `326c154` kept the four widgets and restored live readings. |
| Removal | After removing the test panel, uninstalling removed the widgets, backend, service and translation catalog while keeping traffic history. |
| Recovery and tests | The installed snapshot started successfully after restoration. All 75 Python tests in `ab8898b` passed in each guest. |

## Follow-up checks

- **Arch Linux, `4d158e8`.** The original diagnostic report omitted Qt because
  `qtpaths6` was outside the default `PATH`. With the fix, the report showed
  Qt 6.12 and the installation check found the QML directory without changing
  the environment. All 78 Python tests passed in the Arch guest.
- **All three desktops, `18b217f`.** The standalone preview now loads KDE
  translation support on the GUI thread. The earlier Qt event filter warning
  did not recur in any of the nine offscreen screenshots across the three
  simulated GPU profiles. Preview interaction and translation checks passed.

These follow-up runs covered the fixes. The full installation cycle above
was run on `ab8898b`.

## RC1 network traffic

During the `0.1.0-rc.1` regression, incoming TCP connections on Kubuntu and
Arch sometimes appeared in the interface totals without a matching process
in the ranking. On Kubuntu, KDE's `ksgrd_network_helper` reported PID `-1`.

The development build after RC1 displays these rates in the
[Unattributed row](guide.md#unattributed-traffic). In a follow-up test, Kubuntu
and Arch took turns accepting TCP connections. On both systems the client
appeared by name and the server's unmatched traffic appeared below the ranking.
The row disappeared after the transfer. The interface counters counted the
transfer once.

## Hardware coverage

The guests showed the unavailable state for unsupported graphics and kept
the other widgets running. The virtual network adapters reported no negotiated
speed, so the network popup showed **Unknown**. Physical link speed, real GPU
counters and hardware-triggered alerts require separate tests.

See [hardware support](../README.md#hardware-support) for the separate Radeon
test. Intel and NVIDIA support remains experimental. To contribute a hardware
sample, follow the [GPU recording guide](development.md#record-and-replay-gpu-samples).
