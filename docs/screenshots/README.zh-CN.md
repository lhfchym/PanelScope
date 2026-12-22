# PanelScope 项目截图

[English](README.md) · [项目首页](../../README.zh-CN.md) · [KDE 原生配置](#kde-原生配置) · [独立预览](#独立预览)

浅色和深色面板及弹窗使用同一组模拟数据，方便对照读数。图标跟随桌面主题，这里使用
Bluecurve。详见[桌面与图标来源](../licensing.zh-CN.md#截图)。点击图片可查看原尺寸 PNG。

[![浅色面板上的四个组件](zh-CN/panel.png)](zh-CN/panel.png)

[![深色面板上的四个组件](zh-CN/panel-dark.png)](zh-CN/panel-dark.png)

## GPU

蓝线表示 GPU 核心使用率，棕线表示显存占用率。展开「GPU 引擎与显卡明细」，
可以对比这张模拟 Radeon 显卡的 3D 渲染、计算、视频编解码和数据拷贝负载。

<div align="center">

[<img src="zh-CN/gpu.png" width="358" alt="浅色 GPU 弹窗，展示进程占用、显存和四类引擎负载">](zh-CN/gpu.png)
[<img src="zh-CN/gpu-dark.png" width="358" alt="深色 GPU 弹窗，展示进程占用、显存和四类引擎负载">](zh-CN/gpu-dark.png)

</div>

## 网络

点击面板上的下载或上传箭头，可以按对应方向排序。图中展开了 Firefox 进程组，
分别显示两个 PID 的上下行速率。表格底部的[「未归属流量」](../guide.zh-CN.md#未归属流量)
显示下载 623.5 KiB/s、上传 56.3 KiB/s。点击 2.5 Gbps 协商速率下方的今日累计流量可切换统计周期。

<div align="center">

[<img src="zh-CN/network.png" width="358" alt="浅色网络弹窗，展示进程上传下载、今日累计和虚拟网卡流量">](zh-CN/network.png)
[<img src="zh-CN/network-dark.png" width="358" alt="深色网络弹窗，展示进程上传下载、今日累计和虚拟网卡流量">](zh-CN/network-dark.png)

</div>

## CPU

整机 CPU 使用率为 44.2%。展开「各核心使用率」，可以看到 12 个逻辑处理器中
最忙的是 CPU 6，使用率达到 65%。

<div align="center">

[<img src="zh-CN/cpu.png" width="358" alt="浅色 CPU 弹窗，展示进程排行和 12 个逻辑处理器的使用率">](zh-CN/cpu.png)
[<img src="zh-CN/cpu-dark.png" width="358" alt="深色 CPU 弹窗，展示进程排行和 12 个逻辑处理器的使用率">](zh-CN/cpu-dark.png)

</div>

## 内存

顶部显示已用和可用内存。进程按估算的私有驻留内存排序，右侧横条表示各项占用量与第一名的比例。

<div align="center">

[<img src="zh-CN/memory.png" width="358" alt="浅色内存弹窗，展示私有驻留内存、交换空间、缓存和共享内存">](zh-CN/memory.png)
[<img src="zh-CN/memory-dark.png" width="358" alt="深色内存弹窗，展示私有驻留内存、交换空间、缓存和共享内存">](zh-CN/memory-dark.png)

</div>

## KDE 原生配置

右键点击组件，打开配置窗口。在[常规页](zh-CN/settings-general.png)可以调整刷新间隔、
历史曲线时长和进程分组。下图截自隔离的 Plasma 桌面，展示了每个组件可独立调整的选项。

| GPU 核心与显存告警 | 网卡选择与流量统计 |
| --- | --- |
| [![分别设置 GPU 核心与显存的告警阈值](zh-CN/settings-gpu.png)](zh-CN/settings-gpu.png) | [![设置网速单位、显示布局和默认累计周期](zh-CN/settings-network.png)](zh-CN/settings-network.png) |

| CPU 单柱与进程占比 | 内存单柱与双行读数 |
| --- | --- |
| [![CPU 单柱配合名称和大字读数](zh-CN/settings-cpu.png)](zh-CN/settings-cpu.png) | [![内存单柱同时显示使用率和已用容量](zh-CN/settings-memory.png)](zh-CN/settings-memory.png) |

## 独立预览

安装[预览依赖](../../README.zh-CN.md#独立预览)后，在仓库根目录运行下面的命令。
点击下载箭头，展开 Firefox 进程组，再点击一次累计流量，即可查看今日统计。

```sh
./dev.sh preview all --mock --expand --panel-height 36
```

<div align="center">

[<img src="zh-CN/preview.png" width="680" alt="独立预览窗口中的四个面板组件与网络详情">](zh-CN/preview.png)

</div>
