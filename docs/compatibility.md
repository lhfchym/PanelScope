# PanelScope compatibility results

[简体中文](compatibility.zh-CN.md) · [Installation commands](../README.md#packages-by-distribution) · [Development guide](development.md)

The 0.1.0 release series was tested in two stages. RC1 covered installation
and desktop integration on three distributions. RC2 covered 12 hours of
continuous sampling on AMD hardware. The results below identify the exact
builds used for each test.

## RC1 distribution tests

On 2026-12-22 we tested the same `0.1.0-rc.1` source archive (commit
`99498df`) on three x86-64 Plasma Wayland guests. Each had four virtual
CPUs, 8 GiB of memory, VirtIO graphics and a VirtIO network adapter.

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
| Network | TCP clients appeared with both rates. Daily and monthly totals survived reboot. The boot counter restarted. See the server case below. |
| Native settings | All four settings dialogs and diagnostics opened. The large CPU reading and both GPU alert switches survived reboot. |
| Reinstall and upgrade | Reinstallation and upgrades from `326c154` and `ab8898b` preserved panel IDs and settings. All four widgets updated and resumed sampling. |
| Removal | After removing the test panel, uninstalling removed the widgets, backend, service and translation catalog while keeping traffic history. |
| Recovery and tests | After an intentional interruption the service restarted once and recovered. All 99 Python tests passed in each guest. |

## RC1 network traffic

During the `0.1.0-rc.1` regression, incoming TCP connections on Kubuntu and
Arch sometimes appeared in the interface totals without a matching process
in the ranking. On Kubuntu, KDE's `ksgrd_network_helper` reported PID `-1`.

The fix included in RC2 displays these rates in the
[Unattributed row](guide.md#unattributed-traffic). In a follow-up test, Kubuntu
and Arch took turns accepting TCP connections. On both systems the client
appeared by name and the server's unmatched traffic appeared below the ranking.
The row disappeared after the transfer. The interface counters counted the
transfer once. When each guest acted as both client and server, each showed
named and unattributed traffic together for 15 samples.

## AMD hardware and RC2 endurance test

The test machine ran Plasma 6.6.7 with a Radeon RX 7800 XT and the AMDGPU
driver. With RC1 we matched a physical adapter's 1 Gbps full-duplex link to
the system counters and recorded 60 valid GPU samples. We replayed them
with lower alert thresholds to check core and VRAM colors independently.

On 2026-12-22 and 23, the `0.1.0-rc.2` archive (commit `01e4fcc`) ran for
12 hours under normal desktop load. A private session bus and an offscreen
QML view exercised all four details panes, network sorting and the collapsed
panel. The test used its own traffic history. All 19 package checks passed,
including 102 Python tests and an NVML test with a simulated driver.

| Measurement | Result on this machine |
| --- | --- |
| Sampling | 43,200 successful polls, no errors or collector restarts |
| D-Bus | 113,401 calls, 95th percentile 18.17 ms |
| Collector | 0.823% of one CPU core on average, resident memory from 34.76 to 35.51 MiB |
| Network | 10,800 detail checks, including 5,488 with unattributed traffic |
| Midnight rollover | Daily totals restarted and monthly totals continued increasing |

## Hardware coverage

The guests showed the unavailable state for unsupported graphics and kept
the other widgets running. The virtual network adapters reported no negotiated
speed, so the network popup showed **Unknown**.

The 12-hour test ran on the AMD machine only, without a synthetic GPU stress
load. Results can vary with workload and hardware. [NVIDIA and Intel support](../README.md#hardware-support)
is experimental and has only been tested with simulations. To contribute a
hardware sample, follow the [GPU recording guide](development.md#record-and-replay-gpu-samples).

## Earlier development builds

- **Arch Linux, `4d158e8`.** The original diagnostic report omitted Qt because
  `qtpaths6` was outside the default `PATH`. With the fix, the report showed
  Qt 6.12 and the installation check found the QML directory without changing
  the environment. All 78 Python tests passed in the Arch guest.
- **All three desktops, `18b217f`.** The standalone preview now loads KDE
  translation support on the GUI thread. The earlier Qt event filter warning
  did not recur in any of the nine offscreen screenshots across the three
  simulated GPU profiles. Preview interaction and translation checks passed.

The earlier full installation cycle on `ab8898b` passed 75 Python tests per guest.
