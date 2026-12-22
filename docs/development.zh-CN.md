# PanelScope 开发指南

[English](development.md) · [项目首页](../README.zh-CN.md) · [使用指南](guide.zh-CN.md) · [贡献指南](../CONTRIBUTING.zh-CN.md)

[构建与测试](#构建与测试) · [隔离桌面](#独立-kde-测试桌面) · [GPU 录制回放](#录制和回放-gpu-读数) · [GPU 接口](#gpu-接口) · [采集开销](#测量采集开销)

## 构建与测试

[兼容性测试记录](compatibility.zh-CN.md)列出了实测发行版、软件版本和仍需实机验证的项目。

向 `main` 推送或提交合并请求时，[GitHub Actions](../.github/workflows/ci.yml)
会检查 Shell 脚本语法，构建两次源码包并验证校验和，再从全新解压的目录运行 Python 和
JavaScript 测试。发布前还需在本地检查安装流程和桌面交互。

运行 `./dev.sh --version` 查看当前源码的版本号。发布时只需在
[backend/__init__.py](../backend/__init__.py) 更新项目版本，打包、安装检查和诊断报告
都会使用该值。配置文件、GPU 录制和诊断报告各自的格式版本只在格式变更时调整。

`monitor.py` 启动 `backend/service.py` 中的 D-Bus 服务。
`backend/collector.py` 调度系统、网络和 GPU 采集模块，管理历史数据。
四个组件共用 `ui/` 目录，systemd 服务文件放在 `packaging/`。

在项目根目录运行以下命令。打包时只在 `build/stage/plasma/plasmoids` 生成四个
组件包。安装测试使用临时目录和模拟的 systemctl。

```sh
python3 stage.py
python3 -m unittest discover -s tests
node tests/ranking.cjs
bash tests/install.sh
bash tests/check.sh
bash tests/load.sh
```

Qt 界面测试需要 Qt 6 Quick 和 Test 开发包、pkg-config 和 g++。加载测试需要
[独立 KDE 测试桌面](#独立-kde-测试桌面)的依赖，使用临时副本验证轮询、重载、
配置持久化和重置，不会影响正在运行的开发桌面。

| 界面检查 | 命令 |
| --- | --- |
| 100%、125% 和 150% 缩放下的绘制与点击 | `bash tests/check.sh` |
| 独立预览交互和截图，需安装 PyQt6 的 QtTest 模块 | `bash tests/preview.sh` |
| Plasma 竖向面板 | `python3 tests/panel_smoke.py` |
| 原生配置与设置持久化 | `python3 tests/config_smoke.py` |
| 配置导入与导出 | `python3 tests/transfer_smoke.py` |
| 升级时保留原有读数设置 | `python3 tests/readout_upgrade.py` |

服务日志可通过
`journalctl --user -u panelscope.service` 查看。各项改动对应的测试见[贡献指南](../CONTRIBUTING.zh-CN.md)。

## 制作正式版或候选版

设置项目版本并更新中英文发布说明和更新记录，提交改动后在干净的 Git 仓库中运行
`./dev.sh package`。命令会输出产物目录 `build/release/<版本号>/<提交号>/`。
源码包只包含当前提交中受 Git 管理的文件，解压后位于带版本号的同一目录下。
两份发布说明直接取自源码包。已有产物与新产物不一致时，脚本会停止，请先检查差异。
打包仅在本地进行，不会创建标签。

脚本使用相同的提交和工具连续打包两次，逐字节比较通过后才保存产物。归档时间来自提交，
文件权限由 Git 记录决定，gzip 头不包含打包时间和文件名。在产物目录用 GNU coreutils
运行 `sha256sum --strict --check SHA256SUMS` 可核对源码包和两份发布说明。
请在测试记录中保留源码包的校验值。

### 检查源码包

在 Plasma 桌面中以普通用户运行 `./dev.sh check-release`。命令会打包、校验并解压到新目录，
从解压后的源码运行测试。需要 Git、GNU tar、GNU coreutils、Node.js 以及本指南列出的构建、
预览和无窗口桌面依赖。安装测试使用临时主目录和模拟的 systemctl，Plasma 测试使用隔离的
无窗口桌面。遇到失败时脚本会停止。汇总与分项日志保存在命令输出的 `build/release-checks/`
子目录中。

全量检查请运行 `./dev.sh check-release --require-nvml`。模拟驱动测试需要 C 编译器和
`/usr/bin/python3` 可导入的 `pynvml`。若绑定单独安装，运行命令时可以将 `PYTHONPATH`
设为绑定所在目录的绝对路径，该路径只传给驱动测试。不加此选项且缺少绑定时，日志会明确标记
跳过。发行版、实机及 [Git 历史检查](history-review.md)需单独进行。

## 独立 KDE 测试桌面

在 Wayland 桌面中打开一个嵌套的 KDE 窗口。使用真实的 KWin、Plasma 面板和
右键菜单测试组件。顶栏预置 GPU、CPU、内存和网络。蓝色壁纸标明测试环境与
数据来源。第一次建议用模拟数据，便于查看进程列表和完整曲线。

```sh
./dev.sh desktop --mock
```

命令在前台运行。在同一仓库的另一个终端中执行以下命令。

| 命令 | 作用 |
| --- | --- |
| `./dev.sh status` | 查看测试面板、组件尺寸、数据来源、隔离空间内的进程编号及重载次数 |
| `./dev.sh reload` | 重新打包组件并重启测试桌面的 Plasma Shell 和采集服务，保留配置 |
| `./dev.sh stop` | 关闭测试桌面并保留配置 |
| `./dev.sh reset` | 先停止测试桌面，再把测试主目录归档到 `build/desktop/previous-*`，下次启动使用默认布局 |

关闭嵌套窗口也会结束测试。需要保存最近的布局修改时，建议使用 `stop`。
同一仓库同时运行一个测试桌面。修改启动参数或测试工具本身后，停止再启动。
测试文件位于 `build/desktop/profile/`，最近一次启动日志为
`build/desktop/session.log`。这些文件和重置归档不进入 Git，清理 build 会移除它们。

```sh
./dev.sh desktop --mock-gpu nvidia --scenario full
./dev.sh desktop --mock-gpu intel --width 1440 --height 900
./dev.sh desktop --headless --mock
./dev.sh desktop
```

需要 Linux、Bubblewrap（`bwrap`）、可用的非特权用户命名空间、dbus-run-session、
KWin Wayland、Plasma 6 和 kquitapp6。使用普通用户运行。无窗口模式
`--headless` 不连接宿主显示。启动器使用独立的进程、用户、挂载、IPC 和网络
命名空间、临时运行目录、专用 D-Bus 会话和测试主目录。组件源码只读挂载。
启动前检查隔离条件，失败即退出。请勿绕过检查或在宿主会话直接运行内部脚本。

默认采集可见的 CPU、内存和只读硬件计数器。进程列表只含隔离环境中的进程，
无法显示宿主网卡或宿主进程流量。验证这些界面时使用 `--mock`。
窗口模式会连接宿主的 Wayland 显示套接字。测试桌面使用软件渲染，
未接入宿主系统总线、音频服务或硬件加速。它适合调试本项目的组件，
不适合运行来源不明的代码。

## 录制和回放 GPU 读数

在测试机的源码目录运行，无需安装组件。先启动要观察的负载，再采集 1 到 60 秒
的读数。建立计数基线约需额外两秒。

```bash
mkdir -p build
./dev.sh gpu-capture --samples 15 --output build/gpu-sample.json
./dev.sh preview gpu --replay build/gpu-sample.json --device 0 --expand
```

省略 `--output` 时自动在 `build/` 生成新文件。手动指定目录时请先创建目录。
命令会列出文件路径和各卡编号。文件仅当前用户可读写，不覆盖已有文件，不会上传。
分享前请检查 JSON。第二版只记录驱动类别、换算后的传感器和引擎数值、可用状态，
以及每卡每秒最多 64 个活跃客户端的读数。进程和应用组分别使用临时编号，保留同名进程合并关系。旧版样本仍按进程回放。文件不包含进程名、
真实 PID、显卡型号、PCI 地址、时间戳、路径和原始日志。显存容量与负载变化
仍可能反映硬件特征。

回放使用独立 D-Bus 会话，循环显示样本，不探测本机 GPU。它可复现图表、缺失值、
排序和详情显示。驱动原始计数器是否准确、权限是否足够，仍需在原机验证。
反馈时可另附驱动版本、负载类型和实际观察到的差异。

## GPU 接口

后端遵循 `backend/gpu_backends/api.py` 的 `Backend` 接口。每秒读取一次
`Sample`，打开详情时再读取 `Details`，采样中断时用 `reset()` 清除进程差值。
顶栏显示热点温度、核心频率或风扇转速时，按需调用 `panel_sensors()`，
同一采样周期内的顶栏请求共用结果，无需扫描进程。
各驱动独立探测，通过 `Discovery` 返回设备列表、异常状态和清理回调。没有合适的显卡时，其他三个组件仍可使用。
`GPUManager` 统一管理历史记录与 D-Bus 输出。缺失的传感器返回 `None`，
无法计算内存占比时只绘制核心使用率。

自动模式优先选择 AMDGPU（按 DRM 编号排序），其次为 NVIDIA 和 Intel。
手动选择按 PCI 地址绑定，设备缺失时保留原选择。`amdgpu.py` 读取
sysfs 和 hwmon，`amd_clients.py` 在请求详情时解析可访问的 DRM fdinfo。
首次采样建立进程计数基线，此后约每四秒重新查找一次设备句柄。
长时间停止采样后重置基线。VCN 4 合并显示视频编解码。单元测试使用临时
sysfs 目录和模拟的进程计数器，可在没有 AMD 显卡的环境运行。

设备列表以 PCI 地址区分显卡，各卡历史独立保存。AMDGPU 在本地显存总量为零
且提供 GTT 计数器时显示已分配的 GTT 容量。此时只绘制核心曲线，显存百分比和
告警保持不可用。无法读取的进程指标显示“—”。

NVIDIA 支持核心使用率、显存用量、温度和功耗，可选时钟、风扇转速和视频编解码
使用率。进程表按 PID 合并图形与计算任务，显示 SM 或视频引擎中的最高读数，
样本最长保留两秒。风扇只有百分比时不显示 RPM。安装 Python 绑定与 C 编译器后，
可运行 `bash tests/nvml.sh`，用模拟驱动库验证真实绑定。本机尚未验证 NVIDIA 实卡。

Intel 根据[当前用户可见的 DRM 客户端](https://docs.kernel.org/gpu/drm-usage-stats.html)估算。
选择 Intel 后，后台线程约每四秒重新查找一次句柄。i915 使用引擎时间差，
[Xe](https://docs.kernel.org/gpu/xe/xe-drm-usage-stats.html) 使用忙碌周期和总周期的差值。
采到两次有效读数后，按各类引擎数量折算负载，取最高的一类作为核心读数。
“≈”表示估算值。不可见的进程可能导致低估，跨客户端共享的缓冲区可能重复计入。
只显示驻留的本地或共享内存用量，缺少总量时不计算百分比或触发显存告警。
目前两个驱动均只用模拟计数器验证过。

## 测量采集开销

`./dev.sh benchmark --seconds 30` 在独立 D-Bus 会话中启动采集服务，使用临时流量记录，
每秒请求四个组件的顶栏数据。加上 `--copies 4 --details` 可模拟四组组件同时查看
CPU、内存、显卡详情。JSON 包含采集进程占单个逻辑处理器的百分比、常驻内存采样值
和峰值（MiB）、请求平均和第 95 百分位耗时（毫秒）。不计 Plasma 绘制或进程流量
捕获开销，建议在同一台机器上多次对比。
