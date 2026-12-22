<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="artwork/wordmark-dark.svg">
    <img alt="PanelScope" src="artwork/wordmark.svg" width="327" height="90">
  </picture>
</h1>

[English](README.md) · [更新记录](CHANGELOG.zh-CN.md) · [贡献指南](CONTRIBUTING.zh-CN.md) · [安全报告](SECURITY.zh-CN.md)

适用于 Linux 上 KDE Plasma 6 横向和竖向面板的资源监控组件。CPU、内存、网络和 GPU
可以分别添加，共用一个用户级采集服务。点击组件可查看最近一段时间的变化和进程排行。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/zh-CN/panel-dark.png">
    <img src="docs/screenshots/zh-CN/panel.png" width="792" alt="GPU 核心与显存双折线、CPU 和内存单柱、网络下载与上传速度">
  </picture>
</p>

图中读数为模拟数据。[查看组件详情和 KDE 配置截图](docs/screenshots/README.zh-CN.md)，或[打开独立预览](#独立预览)体验交互。

当前为开发版，组件跟随 KDE 语言设置，支持简体中文，其他语言回退到英文。主要测试环境为 Plasma 6.6.7 和 AMDGPU。

## 许可证

版权所有 © 2026 PanelScope 贡献者。你可以按照自由软件基金会发布的
[GNU 通用公共许可证](LICENSE) 第 3 版或自行选择的任何后续版本
（`GPL-3.0-or-later`）再分发和修改 PanelScope。本软件不提供任何担保。

该许可适用于项目代码、翻译、文档和[原创标识](artwork/README.md)。
KDE、Qt、Python 绑定和显卡驱动等外部依赖
由各自的提供方单独分发，沿用各自的许可证。

## 安装与卸载

需要 Plasma 6、Kirigami、Plasma5Support、Plasma 工作区的 D-Bus QML 模块、
systemd 用户会话，以及带 dbus-python 和 PyGObject（含 GLibUnix）的系统 Python 3。
安装和预览需要 GNU gettext 的 `msgfmt` 和 KDE 的 `org.kde.ki18n` QML 模块。
进程流量依赖发行版配置好权限的 KDE 工具 `ksgrd_network_helper`。
AMD 使用 Linux 的 AMDGPU 驱动。NVIDIA 实验性支持需要驱动自带的
[NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)
和系统 Python 可导入的 [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/)
（模块名 `pynvml`）。未安装时其他显卡和组件仍可使用。
Intel i915 和 Xe 为实验性支持，使用 Linux DRM fdinfo，无需额外的 Python 包。

运行 `./install.sh --check` 可只读检查环境。安装前也会自动检查，缺少必需依赖或
无法访问 systemd 用户会话时停止。首次安装时服务未运行是正常现象。
显卡或进程流量工具不可用仅提示，不阻止安装。工具权限检查读取文件能力，
实际能否统计进程流量取决于当前会话。

在源码目录执行 `./install.sh`，然后在“添加部件”中搜索 **PanelScope**。
脚本将四个组件安装到当前用户的数据目录，并启用 `panelscope.service`。
原有桌面组件和面板布局保持不变。遇到缓存问题时，可注销后重新登录。

再次运行安装脚本即可更新。卸载时先从面板移除相应组件，再运行 `./uninstall.sh`。
已保存的累计流量会保留。更新和卸载请沿用原来的 XDG 目录。脚本会核对安装清单与文件摘要，遇到文件冲突时停止，保留用户修改。
旧版空标记不包含路径。迁移时只接管已知版本的文件。脚本还会检查原安装启用服务时创建的链接，缺失时停止迁移。

## KDE 原生配置

右键组件选择“配置”，每个实例单独保存。常规页可设刷新间隔（0.5、1、2、5 秒）、
详情曲线时长（15、30、60 秒）、进程排行（5、10、15 项）、合并同名进程、
悬停时固定顺序和中键行为。点击“恢复本页默认值”后再应用即可重置该页。
历史按秒记录。5 秒刷新时，后台仍在详情打开期间维持进程差值采样。
运行 `python3 tests/config_smoke.py` 可在临时隔离桌面测试原生配置窗口。

显卡页可按设备选择监控目标，支持双折线、核心折线和核心圆环。两条曲线
可分别选色，详情页可隐藏引擎分类。
已选设备不可用时显示缺失状态，重启服务后重新发现硬件。选色需要 KDE 的
`org.kde.kquickcontrols` 和 QtQuick.Dialogs。

网络页可选单张网卡，或汇总物理网卡并按需计入虚拟网卡（排除 lo 和 veth）。
顶栏支持单行、双行、上传在前。可设自动单位、KiB/s、MiB/s、Mbit/s 和 0 至 2 位
小数。详情每次打开时使用指定的累计周期。进程排行始终统计整机，自动单位下
排行统一使用 KiB/s。升级后保留原汇总值，单卡日、月数据从有记录时开始累计。

### 诊断

打开 **配置 → 诊断 → 生成诊断报告**，检查内容后可点“复制报告”。若服务无法启动，
可从源码目录运行 `./dev.sh diagnose`，命令会在 `build/` 下创建仅当前用户可读写的
JSON 文件并输出路径。可加 `--output 文件名` 指定新文件。报告包含软件版本、缺失
依赖、systemd 服务和硬件检查，以及最近 100 条服务日志中匹配已知错误的行数。
不包含原始日志、地址、用户名、进程名、路径、设备编号或使用历史，不会自动上传。
隔离测试桌面反映沙箱内环境，其中未运行宿主的 systemd 用户服务。

### 配置管理

在 **配置 → 配置管理** 中导出当前实例的常规设置、显示设置和设备选择。请选择以
`.panelscope.json` 结尾的本地新文件，已有文件不会被覆盖。导出内容不含流量历史
和进程信息。导入时会检查文件归属、版本、组件类型、选项范围和告警阈值。
导入与恢复全部默认值需点“应用”才生效，仅影响当前组件实例。
运行 `python3 tests/transfer_smoke.py` 可在隔离桌面验证。

### CPU、内存和 GPU 读数

竖向面板将读数放在图形下方，网速自动分上下两组。切回横向面板时沿用原布局。
面板和详情可适配深浅配色。运行 `python3 tests/panel_smoke.py` 验证独立 KDE
竖向面板，`bash tests/check.sh` 检查 100%、125% 和 150% 缩放下的绘制与点击。

CPU 和内存的单柱、折线图以及 GPU 的双折线、核心折线都支持四种布局。
各组件可独立设置，修改时可在配置页预览。新安装的 CPU 和内存默认使用单柱和
“名称＋大字”，GPU 默认使用 88×30 的双折线和“上下双行”。升级时保留旧版的
图形和读数选项。运行 `python3 tests/readout_upgrade.py` 可在隔离桌面验证升级。

| 读数布局 | 顶栏显示 |
| --- | --- |
| 仅图形 | 16 像素宽的单柱或 48 像素宽的折线图，悬停查看数值 |
| 单行大字 | 图形右侧显示主读数 |
| 名称＋大字 | 上方显示名称，下方显示主读数 |
| 上下双行 | 上方显示主读数，下方显示另一个指标 |

CPU 主读数可选使用率或温度，副读数还可选平均频率。内存可选使用率、已用容量
和可用容量（“余”）。容量使用简写，例如 14.0G 表示 14.0 GiB。传感器数据缺失时
显示“—”。圆环保留居中读数，温度可在 CPU 圆环旁单独显示。

GPU 主副读数均可选择核心使用率、显存使用率、已用显存、可用显存、核心温度、
热点温度、GPU 功耗、核心频率或风扇转速。核心使用率和显存读数跟随各自的曲线颜色，
其余指标使用主题文字色。核心和显存可分别开启告警并独立设置两档阈值。
显存告警按已用显存占总量的比例触发，选择显示容量也一样。缺少总量时不触发。

图形始终表示使用率。可选的高负载变色默认关闭，启用后使用率达到 80% 时变橙，
达到 95% 时变红，两个阈值均可调。进程排行可以整机或单个逻辑处理器为 100%，
后者允许多线程进程超过 100%。

## 使用与统计口径

- 左键展开详情，中键打开系统监视器。点击带加号的应用查看各 PID，
  鼠标停在列表内时固定顺序。
- CPU 顶栏百分比始终按整机归一化。进程内存用驻留页减共享页估算，
  系统已用内存按 MemTotal 减 MemAvailable 计算。
- 网络箭头分别按下载和上传排序。点击流量行切换本次开机、今日和本月。
  默认仅汇总物理网卡，桥接可能重复计数，网卡重置会影响开机累计值。代理、容器及采样时差
  可能导致进程流量与网卡总量不一致。进程工具不可用时仍可查看网卡统计。
- GPU 默认用蓝线表示核心使用率，棕线表示显存占比。顶栏保留 24 秒趋势，
  右侧默认显示核心百分比和已用显存容量（GiB）。详情可按 GPU 或显存排序，
  也可展开引擎明细。进程 GPU 值按最忙引擎估算，共享显存可能重复计入。
- 进程信息按需读取，通过会话 D-Bus 的 `org.panelscope.Monitor` 和 `/Panel`
  提供快照。日、月统计从首次记录起累计，默认保存到
  `~/.local/state/panelscope/traffic.json`，支持 XDG_STATE_HOME。

## 独立预览

预览需要常规运行依赖、PyQt6 的 QtQuick 和 QtQml 模块以及 dbus-run-session。
在仓库根目录运行即可，无需安装组件或重启 Plasma。窗口复用组件的 QML，
使用独立的会话总线和临时流量记录目录。

```sh
./dev.sh preview all --mock
./dev.sh preview gpu
./dev.sh preview gpu --mock-gpu nvidia --expand
./dev.sh preview all --mock-gpu amd --scenario dual --device 1
./dev.sh preview gpu --mock-gpu intel --scenario memory-full --theme dark --panel-height 36
./dev.sh preview all --mock --expand --screenshot build/preview.png
```

可选 `all`、`gpu`、`cpu`、`memory` 或 `network`。默认读取本机数据，可能显示真实
进程名。对外分享截图时建议使用 `--mock`。指定 `--mock-gpu` 或 `--scenario`
也会模拟全部组件的数据。AMD、NVIDIA 和 Intel 模拟配置仅用于界面测试。
真实采集可按 PCI 地址选择设备。已在单张 AMD 显卡上验证，双卡切换使用模拟数据测试。

模拟模式的全部组件和 GPU 窗口可切换动态负载、核心满载、显存占满、
缺失传感器、驱动不可用和双显卡六种场景。点击顶栏可切换或关闭详情。
预览中可调顶栏高度（24–56 像素）和深浅配色，弹窗同步切换配色。
为避免启动外部程序，预览窗口不响应中键启动操作。

`--screenshot` 将预览保存为新的 PNG 文件后退出。
运行 `./dev.sh preview --help` 查看选项。安装 PyQt6 的 QtTest 模块后，
可用 `bash tests/preview.sh` 测试场景切换、点击和截图。

### 录制和回放 GPU 读数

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

## 开发

运行 `./dev.sh --version` 查看当前源码的版本号。发布时只需在
[backend/__init__.py](backend/__init__.py) 更新项目版本，打包、安装检查和诊断报告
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
配置持久化和重置，不会影响正在运行的开发桌面。服务日志可通过
`journalctl --user -u panelscope.service` 查看。各项改动对应的测试见[贡献指南](CONTRIBUTING.zh-CN.md)。

### GPU 接口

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

### 测量采集开销

`./dev.sh benchmark --seconds 30` 在独立 D-Bus 会话中启动采集服务，使用临时流量记录，
每秒请求四个组件的顶栏数据。加上 `--copies 4 --details` 可模拟四组组件同时查看
CPU、内存、显卡详情。JSON 包含采集进程占单个逻辑处理器的百分比、常驻内存采样值
和峰值（MiB）、请求平均和第 95 百分位耗时（毫秒）。不计 Plasma 绘制或进程流量
捕获开销，建议在同一台机器上多次对比。
