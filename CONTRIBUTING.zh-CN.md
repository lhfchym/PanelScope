# 参与 PanelScope 开发

[English](CONTRIBUTING.md) · [开发环境](docs/development.zh-CN.md#构建与测试)

## 反馈问题

先查看是否已有相同反馈。涉及安全或隐私的问题请按[安全报告流程](SECURITY.zh-CN.md)
私下联系维护者。其他问题请尽量提供以下信息。

- `./dev.sh --version` 的输出、`git rev-parse --short HEAD` 显示的提交号、
  发行版、Plasma 版本及会话类型。
- 组件名称、相关配置、复现步骤、预期和实际读数。布局问题请附上面板方向和缩放比例。
- GPU 问题请注明驱动、负载类型和数据来源，区分实机、模拟和
  [录制回放](docs/development.zh-CN.md#录制和回放-gpu-读数)。

分享前请先检查诊断报告。实时界面可能包含进程名，截图时尽量使用
`./dev.sh preview all --mock` 复现。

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
  [中文](CHANGELOG.zh-CN.md)更新记录的未发布部分。
- 检查暂存区和 Git 提交身份，避免提交录制、个人设置、本地路径或凭据。
  维护者可在发布前复查 [Git 历史](docs/history-review.md)。
- 合并请求请说明问题、改动、已运行的测试及未经验证的硬件。只提交有权按项目
  [GPL-3.0-or-later 许可证](LICENSE) 分发的内容。保留原有署名，新源文件添加 SPDX 声明。
