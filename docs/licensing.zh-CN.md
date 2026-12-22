# 许可证与致谢

[English](licensing.md) · [项目首页](../README.zh-CN.md) · [许可证全文](../LICENSE)

版权所有 © 2026 PanelScope 贡献者。项目代码、翻译、文档和原创标识采用 GNU 通用公共许可证
第 3 版或自行选择的任何后续版本
（[`GPL-3.0-or-later`](https://spdx.org/licenses/GPL-3.0-or-later.html)）。
四个 Plasma 组件和测试桌面壁纸使用同一许可标识。

## 字标

[PanelScope 图标与字标](../artwork/README.md)均为 SVG 矢量图。字标使用 IBM 公司
发布的 IBM Plex Sans Bold 字形，已转为矢量路径。字体采用
[SIL 开放字体许可证 1.1](https://github.com/IBM/plex/blob/master/LICENSE.txt)。
[OFL 常见问题第 1.1 节](https://openfontlicense.org/ofl-faq/)说明了字体用于标识和图形时
的授权范围。PanelScope 不随包分发字体文件。

## 截图

[项目截图](screenshots/README.zh-CN.md)展示模拟读数和隔离 KDE Plasma 桌面中的设置窗口。
项目许可涵盖贡献者制作的截图中属于 PanelScope 的部分。画面中的桌面元素和主题图标
保留各自的版权和许可。

弹窗截图使用 Bluecurve 图标主题，缺失的图标由 KDE Breeze 补充。上游署名及许可见
[Fedora 的 Bluecurve 软件包](https://packages.fedoraproject.org/pkgs/bluecurve-icon-theme/bluecurve-icon-theme/)
和 [KDE Breeze Icons](https://invent.kde.org/frameworks/breeze-icons)。
PanelScope 运行时按名称向桌面请求图标。如需单独使用某个图标，请从相应主题获取原文件，
并核对该版本的许可证。

## 外部软件

源码包不附带 KDE Plasma、Qt、Python 绑定、图标主题、显卡驱动或厂商库。
这些组件由各自的提供方单独分发，沿用各自的许可。

- 面板组件调用 KDE 与 Qt 模块。Python 服务使用 D-Bus 和 PyGObject，
  进程流量统计调用系统安装的 KDE 辅助工具。
- 预览和部分测试使用 [PyQt6](https://www.riverbankcomputing.com/software/pyqt/intro)，
  可按 GPL 第 3 版或 Riverbank 商业许可证使用。
- 可选的 NVIDIA 后端调用 [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/)
  和驱动提供的 [NVML 库](https://docs.nvidia.com/deploy/nvml-api/)。
  [模拟 NVML 的测试代码](../tests/nvml_stub.c)由本项目提供。

如果重新打包时加入上述组件，请按实际包含的文件和版本另行核对分发条款。

## 检查源码包

源文件包含 SPDX 声明。[REUSE.toml](../REUSE.toml) 标注了文档、截图及未写入行内声明的文件。
安装程序将 [LICENSE](../LICENSE) 复制到服务目录。源码打包工具会检查
[REUSE 许可证副本](../LICENSES/GPL-3.0-or-later.txt)与它是否一致。

在仓库根目录或刚解压的源码包内运行 `reuse lint`，可按
[REUSE 3.3](https://reuse.software/spec-3.3/) 检查许可元数据。
新增第三方材料时，还需单独核对来源与授权范围。
