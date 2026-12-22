<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="artwork/wordmark-dark.svg">
    <img alt="PanelScope" src="artwork/wordmark.svg" width="327" height="90">
  </picture>
</h1>

<p align="center">
  <strong>在 KDE Plasma 6 面板上监控系统资源</strong><br>
  点击读数，查看近一分钟的趋势和进程排行。
</p>

<div align="center">

[English](README.md) ·
[0.1.0 发布说明](RELEASE-NOTES.zh-CN.md) ·
[试用](#独立预览) ·
[安装](#安装与卸载) ·
[项目截图](docs/screenshots/README.zh-CN.md) ·
[使用指南](docs/guide.zh-CN.md)

[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/zh-CN/panel-dark.png"><img src="docs/screenshots/zh-CN/panel.png" width="720" alt="GPU 核心与显存双折线、CPU 和内存单柱、网络下载与上传速度"></picture>](docs/screenshots/README.zh-CN.md)<br>
[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/zh-CN/cpu-dark.png"><img src="docs/screenshots/zh-CN/cpu.png" width="358" alt="CPU 详情显示进程排行和 12 个逻辑处理器的使用率"></picture>](docs/screenshots/README.zh-CN.md#cpu)
[<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/zh-CN/network-dark.png"><img src="docs/screenshots/zh-CN/network.png" width="358" alt="网络详情显示两个 Firefox 进程的流量、协商速率和今日累计"></picture>](docs/screenshots/README.zh-CN.md#网络)

CPU 与网络详情，使用模拟数据 · [KDE 配置界面](docs/screenshots/README.zh-CN.md#kde-原生配置)

</div>

## 四个组件能看什么

四个组件沿用 Bluecurve 风格，可按需添加到横向或竖向面板。它们共用一个本地采集服务，各自保存设置。
界面跟随 Plasma 的深浅配色和语言设置，支持简体中文和英文。

| 组件 | 面板读数 | 点击查看详情 |
| --- | --- | --- |
| [GPU](docs/screenshots/README.zh-CN.md#gpu) | 核心与显存双折线 | 按 GPU 或显存占用排序，对比渲染、计算和视频引擎的负载 |
| [CPU](docs/screenshots/README.zh-CN.md#cpu) | 整机使用率和温度 | 找到最忙的核心，比较进程占用，查看平均负载 |
| [内存](docs/screenshots/README.zh-CN.md#内存) | 使用率、已用或可用容量 | 按私有驻留内存查看进程排行，检查缓存和交换空间 |
| [网络](docs/screenshots/README.zh-CN.md#网络) | 下载和上传速度 | 查看网卡协商速率，以及本次开机、今日和本月的累计流量 |

**查找占用带宽的进程。** 上图中，Firefox 有两个进程正在下载。点击 **↓** 按下载速度排序，
点击 **↑** 按上传速度排序。将鼠标停在列表上固定顺序，再点击应用旁的 **+** 查看每个进程的流量。
如果有流量无法对应到具体进程，表格底部的[「未归属流量」](docs/guide.zh-CN.md#未归属流量)会单独显示它的下载和上传速率。

**自定义面板读数。** 右键点击组件，打开「配置」。CPU 和内存可选单柱、折线或圆环，
单柱和折线支持[四种读数布局](docs/guide.zh-CN.md#读数布局)。GPU 核心与显存可以分别设置变色告警。
如果添加了多个同类组件，还可以[导出配置](docs/guide.zh-CN.md#配置管理)供其他实例使用。

## 独立预览

在解压后的源码目录或仓库根目录运行以下命令，即可试用四个组件，无需安装组件或重启 Plasma。
除[运行依赖](#安装与卸载)外，预览还需要 PyQt6 的 QtQuick、QtQml 模块和 `dbus-run-session`。
如果缺少模块或命令，可查阅[各发行版的依赖安装命令](#各发行版的依赖安装命令)。

```sh
./dev.sh preview all --mock --expand
```

预览窗口启动时展开 GPU 详情。可以切换模拟显卡，也可以点击网络组件[查看进程流量](docs/screenshots/zh-CN/preview.png)。
分享截图时建议保留 `--mock`，[实时模式](docs/guide.zh-CN.md#独立预览)会显示真实进程名。

## 安装与卸载

请在 Plasma 6 会话中打开终端，以普通用户身份运行脚本。安装 **PanelScope 0.1.0** 时，
请将 `PanelScope-0.1.0.tar.gz`、`SHA256SUMS`、`RELEASE-NOTES.md` 和
`RELEASE-NOTES.zh-CN.md` 放入同一个新目录。在该目录中校验源码包和两份发布说明，校验通过后解压。

```sh
sha256sum --strict --check SHA256SUMS &&
tar -xzf PanelScope-0.1.0.tar.gz &&
cd PanelScope-0.1.0
```

如果校验或解压失败，请先停止安装。已通过 Git 获取源码的用户可以跳过这一步，从仓库根目录继续。

### 检查运行环境

- **桌面环境**需要 systemd 用户会话、Qt 6 Quick 和 Plasma QML 模块，包括 Kirigami、
  KI18n、KCMUtils、KQuickControls、Plasma5Support 和工作区 D-Bus 模块。
  KI18n 需提供可创建的 `KLocalizedQmlContext` 类型及其 QML 类型信息（上游 6.23 起提供，也支持发行版回移）。
- **系统 Python**（`/usr/bin/python3`）需为 3.9 或更高版本，并安装 dbus-python 和 PyGObject
  （含 GLib 和 GLibUnix）。编译翻译文件还需要 GNU gettext 的 `msgfmt`。

先运行只读环境检查。首次安装前，服务显示未运行是正常情况。
如果缺少必需依赖或无法连接 systemd 用户会话，安装脚本会停止并列出问题。

```sh
./dev.sh --version
./install.sh --check
```

正式版源码包应显示 `PanelScope 0.1.0`。必需项全部通过后，可直接[安装组件](#安装组件)。

### 各发行版的依赖安装命令

请按检查结果选择对应命令。各安装镜像的预装包可能不同，实测环境见[兼容性测试记录](docs/compatibility.zh-CN.md)。
只使用面板组件时可以跳过最后一列。

| 桌面环境 | 实测缺项 | 补装运行依赖 | 独立预览可选依赖 |
| --- | --- | --- | --- |
| Kubuntu 26.04.1 LTS | `msgfmt`、`org.kde.ki18n` | `sudo apt install gettext qml6-module-org-kde-ki18n` | `sudo apt install python3-pyqt6.qtquick dbus-daemon` |
| Fedora 45 搭配 `@kde-desktop` | `msgfmt` | `sudo dnf install gettext` | `sudo dnf install python3-pyqt6 dbus-daemon` |
| Arch Linux 搭配 `plasma-meta` | Python 的 `dbus` 模块 | `sudo pacman -S --needed python-dbus` | `sudo pacman -S --needed python-pyqt6 dbus` |

补装后，在 Plasma 桌面的终端里再次运行 `./install.sh --check`。
只有系统包管理器需要 `sudo`，PanelScope 的安装和卸载脚本都请使用普通用户账号运行。

### 安装组件

必需项检查通过后，运行安装脚本。它会为当前用户安装四个组件，启用并启动采集服务 `panelscope.service`。

```sh
./install.sh
```

打开 Plasma 的「添加部件」，搜索 **PanelScope**，再把需要的组件添加到面板。
安装脚本会保留现有面板布局。如果部件列表仍显示缓存的旧内容，请先保存工作，再注销并重新登录。

### 更新或卸载

请沿用原来的用户账号和 XDG 目录。

- **从 RC1 或 RC2 升级**时，保留面板上的组件。在新版本源码目录运行 `./install.sh --check`，
  检查通过后执行 `./install.sh`。如遇[文件冲突](docs/guide.zh-CN.md#更新与文件冲突)，请先备份本地修改。
- **卸载**时，先从面板移除组件，再运行 `./uninstall.sh`。已保存的累计流量会保留。
- **修复旧版安装**时，仅当旧版安装在复制后端后、添加部件前中断，才使用 `./install.sh --repair-legacy`。

## 硬件支持

主要测试环境为 **Plasma 6.6.7 和 Radeon RX 7800 XT**。显卡和进程流量工具的检查结果仅作提示。
即使没有受支持的显卡，CPU、内存和网络组件仍可使用。

| 功能 | 依赖与验证情况 |
| --- | --- |
| AMD | 已在使用 Linux AMDGPU 驱动的 Radeon 显卡上实测 |
| NVIDIA | 实验性支持，仅做过模拟测试。需要驱动提供的 [NVML](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html) 和 [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/)，系统 Python 须能导入 `pynvml` |
| Intel | 实验性支持，仅做过模拟测试。根据可读取的 i915 或 Xe DRM 客户端计数器估算负载 |
| 进程流量 | 需要发行版配置好权限的 KDE 工具 `ksgrd_network_helper`。工具不可用时仍能查看网卡速率和累计流量 |

传感器和引擎明细取决于具体设备。如果你有 NVIDIA 或 Intel 显卡，欢迎通过[录制和回放 GPU 读数](docs/development.zh-CN.md#录制和回放-gpu-读数)帮助验证实机表现。

## 帮助与贡献

[诊断报告](docs/guide.zh-CN.md#诊断) · [开发指南](docs/development.zh-CN.md) · [反馈问题或参与开发](CONTRIBUTING.zh-CN.md) · [私下报告安全问题](SECURITY.zh-CN.md) · [更新记录](CHANGELOG.zh-CN.md)

## 许可证

版权所有 © 2026 PanelScope 贡献者。你可以按照自由软件基金会发布的
[GNU 通用公共许可证](LICENSE) 第 3 版或自行选择的任何后续版本
（`GPL-3.0-or-later`）再分发和修改 PanelScope。本软件不提供任何担保。

该许可适用于项目代码、翻译、文档和[原创标识](artwork/README.md)。
字标使用的字体、截图中的桌面图标及单独安装的依赖见[许可证与致谢](docs/licensing.zh-CN.md)。
