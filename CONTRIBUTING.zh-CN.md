# 参与 PanelScope 开发

[English](CONTRIBUTING.md) · [开发环境](docs/development.zh-CN.md#构建与测试)

## 反馈问题

涉及安全、数据丢失或隐私泄露的问题，请[私下联系维护者](SECURITY.zh-CN.md#私下联系维护者)。
遇到显示或安装问题时，请先阅读[已知限制](RELEASE-NOTES.zh-CN.md#验证范围与已知限制)，
再搜索已有议题。[新建议题](https://github.com/lhfchym/PanelScope/issues/new/choose)时可选择问题反馈、
硬件兼容性或功能建议。报告问题时，请尽量提供以下信息。

- **版本来源。** 在源码目录运行 `./dev.sh --version`。使用发布包时，附上包名和
  `SHA256SUMS` 中对应的 SHA-256。使用 Git 仓库时，附上 `git rev-parse --short HEAD` 的输出。
- **运行环境。** 注明发行版、Plasma 版本和会话类型（Wayland 或 X11）。
  布局问题请补充面板方向、高度和屏幕缩放比例。
- **复现步骤。** 写明组件、相关设置、最少复现步骤、预期和实际表现。升级问题请注明原版本。
- **读数差异。** 网络问题请说明选择了单张网卡还是汇总模式，指出哪些速率或累计值有差异。
  [进程表格](docs/guide.zh-CN.md#未归属流量)始终统计整机。GPU 问题请注明驱动版本、
  负载类型，以及读数来自实机、模拟还是回放。

### 分享可复现的示例

截图时尽量使用 `./dev.sh preview all --mock --expand`。实时界面可能包含进程名称和 PID。
如果安装或服务启动失败，可运行 `./dev.sh diagnose` 在本地生成[诊断报告](docs/guide.zh-CN.md#诊断)。
附上报告前请先检查内容，避免公开原始日志和导出的设置。

欢迎有 NVIDIA 或 Intel 显卡的用户提供[简短的 GPU 录制](docs/development.zh-CN.md#录制和回放-gpu-读数)。
请说明实机上观察到的现象，以及回放时能复现哪些读数。回放可以验证显示逻辑，
驱动权限和计数器准确性仍需在实机上验证。

## 本地开发和验证

从最新开发代码创建分支，每次集中处理一个问题。安装[运行依赖](README.zh-CN.md#安装与卸载)
后，在仓库根目录运行以下命令。开发时无需将组件安装到日常桌面。

```sh
./install.sh --check
python3 -m unittest discover -s tests
node tests/ranking.cjs
git diff --check
```

根据修改范围补充相应测试。

| 修改范围 | 测试方法 |
| --- | --- |
| 安装和迁移 | `bash tests/install.sh` 使用临时主目录和模拟的 systemctl |
| QML、图表及读数 | `bash tests/check.sh` 和 `bash tests/preview.sh` |
| 面板与原生设置 | `bash tests/load.sh`、`python3 tests/panel_smoke.py` 和 `python3 tests/config_smoke.py` |
| 配置兼容性 | `python3 tests/readout_upgrade.py` 和 `python3 tests/transfer_smoke.py` |
| NVIDIA 绑定 | `bash tests/nvml.sh` 使用模拟驱动，需要 C 编译器及 `pynvml` |

Plasma 测试请使用[独立 KDE 测试桌面](docs/development.zh-CN.md#独立-kde-测试桌面)，保留全部隔离检查。
不要重启日常桌面，也不要在宿主会话直接执行沙箱内部脚本。

## 提交改动

- 修改 `backend/`、`ui/` 或相关工具的源文件。生成物留在 `build/`。修改界面文字时同步
  更新 [zh_CN.po](ui/i18n/zh_CN.po)，保留 `%1` 等占位符。
- 修复问题时添加回归测试。用户可见的变化请同步写入[英文](CHANGELOG.md)和
  [中文](CHANGELOG.zh-CN.md)更新记录。若尚无对应章节，请在最新版本上方分别添加
  **Unreleased** 和 **尚未发布**。涉及使用方式或界面变化时，同步更新发布说明、截图和翻译。
- 录制、诊断报告和本地截图请保存在 `build/` 或仓库外。自定义文件名可能绕过
  `.gitignore`，已跟踪的文件也不受忽略规则保护。提交前用 `git diff --cached --name-status`
  核对文件清单，检查暂存内容和 Git 提交身份，避免提交个人设置、本地路径或凭据。
  维护者可在发布前复查 [Git 历史](docs/history-review.md)。
- 合并请求请说明问题、改动、已运行的测试及未经验证的硬件。只提交有权按项目
  [GPL-3.0-or-later 许可证](LICENSE) 分发的内容。保留原有署名，新源文件添加 SPDX 声明。
