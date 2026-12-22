# PanelScope screenshots

[简体中文](README.zh-CN.md) · [Project overview](../../README.md) · [KDE settings](#kde-settings) · [Standalone preview](#standalone-preview)

The panel and popups show the same simulated workload in light and dark colors.
The icons follow the desktop theme, shown here with Bluecurve.
See [desktop and icon credits](../licensing.md#screenshots).
Select an image to open the full-resolution PNG.

[![Light panel with all four widgets](en/panel.png)](en/panel.png)

[![Dark panel with all four widgets](en/panel-dark.png)](en/panel-dark.png)

## GPU

The blue line tracks GPU load and the brown line tracks the percentage of VRAM
in use. Expand **GPU engines and details** to compare 3D rendering, compute,
video and copy activity on the simulated Radeon.

<div align="center">

[<img src="en/gpu.png" width="358" alt="GPU in light colors with process usage, VRAM and four engines">](en/gpu.png)
[<img src="en/gpu-dark.png" width="358" alt="GPU in dark colors with process usage, VRAM and four engines">](en/gpu-dark.png)

</div>

## Network

Select a panel arrow to sort by download or upload. Here the two Firefox
processes share a row that expands to show each PID. The
[Unattributed row](../guide.md#unattributed-traffic) shows 623.5 KiB/s down
and 56.3 KiB/s up. Click today's totals below the 2.5 Gbps link speed to change the period.

<div align="center">

[<img src="en/network.png" width="358" alt="Light network popup with downloads, uploads, daily totals and a virtual interface">](en/network.png)
[<img src="en/network-dark.png" width="358" alt="Dark network popup with downloads, uploads, daily totals and a virtual interface">](en/network-dark.png)

</div>

## CPU

CPU usage is 44.2% across the machine. Expand **Per-core usage** to see which
logical processor is busiest. In this sample CPU 6 reaches 65%.

<div align="center">

[<img src="en/cpu.png" width="358" alt="Light CPU popup showing process rankings and 12 logical processors">](en/cpu.png)
[<img src="en/cpu-dark.png" width="358" alt="Dark CPU popup showing process rankings and 12 logical processors">](en/cpu-dark.png)

</div>

## Memory

The header shows used and available memory. The table ranks applications by
estimated private resident memory. Each bar is relative to the largest entry.

<div align="center">

[<img src="en/memory.png" width="358" alt="Light memory popup with private memory, swap, cache and shared memory">](en/memory.png)
[<img src="en/memory-dark.png" width="358" alt="Dark memory popup with private memory, swap, cache and shared memory">](en/memory-dark.png)

</div>

## KDE settings

Right-click a widget and choose **Configure**. The [General page](en/settings-general.png)
controls refresh rate, history and process grouping. The examples below come
from an isolated Plasma desktop and show settings you can change per widget.

| GPU and VRAM alerts | Network interface and traffic totals |
| --- | --- |
| [![Separate alert thresholds for GPU and VRAM](en/settings-gpu.png)](en/settings-gpu.png) | [![Network units, layout and daily totals](en/settings-network.png)](en/settings-network.png) |

| CPU meter and process percentages | Memory meter with two readings |
| --- | --- |
| [![CPU bar with a label and value](en/settings-cpu.png)](en/settings-cpu.png) | [![Memory bar with usage and used capacity](en/settings-memory.png)](en/settings-memory.png) |

## Standalone preview

With the [preview dependencies](../../README.md#standalone-preview) installed,
run this from the repository root. Click the download arrow, expand Firefox
and click the totals once to see today's traffic.

```sh
./dev.sh preview all --mock --expand --panel-height 36
```

<div align="center">

[<img src="en/preview.png" width="680" alt="Standalone preview with the four panel widgets and network details open">](en/preview.png)

</div>
