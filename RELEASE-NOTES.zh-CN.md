# PanelScope 0.1.0

[English](RELEASE-NOTES.md)

PanelScope 为 Linux 上的 KDE Plasma 6 提供四个 Bluecurve 风格的资源监控组件。
可以按需添加，所有组件共用一个本地用户服务。点击面板读数即可查看最长一分钟的
活动趋势和进程排行。

## 主要功能

- **CPU 和内存**可选单柱、折线或圆环。展开同名进程组可查看各个 PID，
  鼠标停在排行上时顺序保持不变。
- **GPU** 用两条折线显示核心与显存占用，支持分别设置变色告警。
  驱动提供相应数据时，还可以对比各引擎的负载。
- **网络**可按下载或上传速率排序，查看协商速率，以及本次开机、今日和本月累计流量。
  无法对应到具体进程的速率单列为「未归属流量」，不占用进程名额。
- **Plasma 原生配置**支持单独设置每个组件，也可将配置导出后导入同类组件。
  支持横向和竖向面板、深浅配色、简体中文和英文。

## 校验和安装

将以下四个文件放在同一个新目录中，在该目录打开终端。

- `PanelScope-0.1.0.tar.gz`
- `SHA256SUMS`
- `RELEASE-NOTES.md`
- `RELEASE-NOTES.zh-CN.md`

```sh
sha256sum --strict --check SHA256SUMS &&
tar -xzf PanelScope-0.1.0.tar.gz
```

三项校验全部通过后才会解压。解压成功后，在 Plasma 会话中以普通用户身份运行以下命令。

```sh
cd PanelScope-0.1.0 &&
./dev.sh --version &&
./install.sh --check
```

版本应显示 `PanelScope 0.1.0`。首次安装前，服务未运行是正常情况。
必需依赖包括 systemd 用户会话、Plasma QML 模块、系统 Python 3.9 或更高版本、
dbus-python、PyGObject 和 GNU gettext。各发行版的补装命令见解压目录中的 `README.zh-CN.md`。

必需项检查通过后，运行 `./install.sh`。打开 Plasma 的「添加部件」，搜索 **PanelScope**，
把需要的组件拖到面板上。

如需先试用，可在安装前运行 `./dev.sh preview all --mock --expand`。
预览使用模拟数据，另需 PyQt6 和 `dbus-run-session`。

## 升级或卸载

- **从 RC1 或 RC2 升级**时，保留面板上的组件。沿用原账号和原 XDG 目录，
  在新版本源码目录中运行检查和安装脚本。遇到文件冲突时请先备份本地修改。
  相比 RC2，正式版更新了版本信息、文档、打包工具和仓库检查，组件行为和设置格式保持不变。
- **卸载**时，先从面板移除组件，再在源码目录执行 `./uninstall.sh`。已保存的累计流量会保留。

## 验证范围与已知限制

RC1 已在 Kubuntu 26.04.1 LTS、搭载 KDE 的 Fedora 45 和 Arch Linux 上测试。
网络修复已在 Kubuntu 和 Arch 上复测。RC2 使用 Radeon RX 7800 XT 实机完成 12 小时离屏测试，
43,200 次轮询全部成功，采集服务未重启。详见压缩包内的 `docs/compatibility.zh-CN.md`。

- **NVIDIA NVML 和 Intel i915/Xe 为实验性支持**，仅做过模拟测试。
  传感器和进程计数器受驱动及权限限制。没有受支持的显卡时，CPU、内存和网络组件仍可使用。
- **进程流量**需要 KDE 的 `ksgrd_network_helper`。即使只选一张网卡，排行和未归属流量
  仍按整机统计。工具不可用时仍可查看网卡速率和累计流量。部分虚拟网卡不提供协商速率。

## 反馈与许可证

普通问题和硬件实测结果可通过[议题表单](https://github.com/lhfchym/PanelScope/issues/new/choose)
反馈，安全问题请按[安全报告指引](https://github.com/lhfchym/PanelScope/security/policy)
私下报告。分享诊断文件前请先检查内容。

PanelScope 采用 GPL-3.0-or-later 许可证，全文见压缩包内的 `LICENSE`。
