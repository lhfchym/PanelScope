# PanelScope 0.1.0

[English](RELEASE-NOTES.md)

PanelScope 0.1.0 适用于 Linux 和 KDE Plasma 6。GPU、CPU、内存和网络
四个组件可按需添加，共用一个用户服务。点击面板读数可查看近期趋势和进程排行。

## 网络流量归属

网络弹窗在排行下方单列「未归属流量」。当 KDE 无法确定进程号或进程已退出时，
这里会显示这部分流量的下载和上传速率。该行不占用进程名额，流量也不会重复计入网卡总量。

## 试用 PanelScope

请把源码压缩包、两份发布说明和 `SHA256SUMS` 放在同一个新目录中，依次运行以下命令。
任何一步检查失败时请先停止。最后一条命令使用模拟数据预览，需要 PyQt6 和 dbus-run-session。

```sh
sha256sum --check SHA256SUMS
tar -xzf PanelScope-0.1.0.tar.gz
cd PanelScope-0.1.0
./dev.sh --version
./install.sh --check
./dev.sh preview all --mock --expand
```

依赖清单见压缩包内的 `README.zh-CN.md`。如需安装或升级，在 Plasma 桌面中以普通用户
运行 `./install.sh`。升级时请沿用原账号和 XDG 目录，检查原有的读数布局、告警阈值及流量
统计是否保留。若安装器报告文件冲突，请先备份本地修改。卸载时先从面板移除组件，再运行
`./uninstall.sh`，流量历史会保留。

## 建议测试的功能

- 观察入站连接的上下行速率。存在未归属流量时，切换排序并检查该行是否仍在表格底部。
  所有未归属流量停止后，该行应自动消失。
- 切换单柱、折线和圆环，试用竖向面板。将鼠标停在排行上展开进程组，检查列表是否保持顺序。
- 分别测试 GPU 核心与显存告警。切换网卡和本次开机、今日、本月累计流量，重启后检查当日统计。
- 导出配置并将其导入另一个同类组件，检查导出失败时原有文件是否完好。

## 已知限制

- 开发版曾在 Radeon RX 7800 XT 实机上测试。NVIDIA NVML 和 Intel i915/Xe 仍为实验性支持，
  仅通过模拟测试。传感器和进程计数器受驱动及权限限制。没有受支持的 GPU 时，其余组件仍可使用。
- 进程流量需要 KDE 的 `ksgrd_network_helper`。即使只选一张网卡，进程排行仍按整机统计。
  部分虚拟网卡不提供协商速率。
- RC1 已在 Kubuntu、Fedora 和 Arch 上完成回归测试，网络修复已在 Kubuntu 和 Arch 上复测。
  RC2 已在 AMD 实机上完成 12 小时稳定性测试。

反馈时请附上版本号、压缩包校验值、发行版、Plasma 版本和复现步骤。分享诊断文件前请检查内容。
普通问题反馈见 `CONTRIBUTING.zh-CN.md`，私下报告安全问题见 `SECURITY.zh-CN.md`。
