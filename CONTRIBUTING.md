# Contributing to PanelScope

[简体中文](CONTRIBUTING.zh-CN.md) · [Development setup](docs/development.md#build-and-test)

## Report a problem

Search existing issues first. For a possible security or privacy issue, follow
the [private reporting process](SECURITY.md). For other bugs, the following
details help us reproduce the problem.

- The output of `./dev.sh --version`, the commit from `git rev-parse --short HEAD`,
  distribution, Plasma version and session type.
- The widget, relevant settings, steps to reproduce and the expected and
  observed readings. Mention panel orientation and scale for layout problems.
- For GPUs, the driver and workload, and whether you used hardware, a mock
  or a [recording](docs/development.md#record-and-replay-gpu-samples).

Review any diagnostics before sharing. Reproduce screenshots with
`./dev.sh preview all --mock` when possible. A live view can show process names.

## Work on a change

Use a focused branch based on the latest development code. Run commands
from the repository root with the [runtime dependencies](README.md#install-for-the-current-user)
installed. You can develop without installing the widgets.

```sh
./install.sh --check
python3 -m unittest discover -s tests
node tests/ranking.cjs
git diff --check
```

Choose additional checks that cover your change.

| Area | Checks |
| --- | --- |
| Installation and migration | `bash tests/install.sh` uses a temporary home and a stand-in for systemctl |
| QML, charts and readings | `bash tests/check.sh` and `bash tests/preview.sh` |
| Panel and native settings | `bash tests/load.sh`, `python3 tests/panel_smoke.py` and `python3 tests/config_smoke.py` |
| Settings compatibility | `python3 tests/readout_upgrade.py` and `python3 tests/transfer_smoke.py` |
| NVIDIA binding | `bash tests/nvml.sh` uses a mock driver and requires a C compiler and `pynvml` |

Use the [isolated desktop](docs/development.md#nested-kde-test-desktop) for Plasma
tests. Keep its isolation checks enabled. Do not restart the login desktop
or run guest scripts directly.

## Submit a change

- Edit sources in `backend/`, `ui/` or the relevant tool. Generated files
  belong in `build/`. For UI strings, update [zh_CN.po](ui/i18n/zh_CN.po)
  and preserve placeholders such as `%1`.
- Add a regression test for a fix. For user-visible changes, update the
  [English](CHANGELOG.md) and [Chinese](CHANGELOG.zh-CN.md) unreleased notes.
- Review the staged diff and your Git identity. Keep captures, settings,
  private paths and credentials out of commits. Maintainers can repeat the
  [history review](docs/history-review.md) before publication.
- In the pull request, explain the problem, the change, checks run and any
  untested hardware. Only submit work you can share under the project's
  [GPL-3.0-or-later license](LICENSE). Preserve existing attribution and add
  SPDX notices to new source files.
