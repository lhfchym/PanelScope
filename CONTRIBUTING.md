# Contributing to PanelScope

[简体中文](CONTRIBUTING.zh-CN.md) · [Development setup](docs/development.md#build-and-test)

## Report a problem

For security concerns, data loss or possible exposure of personal information,
[contact the maintainers privately](SECURITY.md#contact-the-maintainers-privately).
For a display or installation problem, check the [known limits](RELEASE-NOTES.md#test-coverage-and-known-limits)
and search existing issues first. Use the [issue forms](https://github.com/lhfchym/PanelScope/issues/new/choose)
for bugs, hardware results and feature requests. For a bug report, include the following details.

- **Build.** Run `./dev.sh --version` in the source directory. For a release,
  include the archive name and its SHA-256 from `SHA256SUMS`. For a Git
  checkout, include `git rev-parse --short HEAD`.
- **Environment.** Give your distribution, Plasma version and session type
  (Wayland or X11). Include panel orientation, height and display scale for
  layout problems.
- **Reproduction.** Name the widget, describe the settings and give the
  shortest steps that show the problem. Include the expected and actual
  behavior. For an upgrade, include the previous version.
- **Readings.** For network issues, specify whether you selected one interface
  or an aggregate. Note which rates or totals differ. The [process table](docs/guide.md#unattributed-traffic)
  always covers the whole machine. For GPU issues, include the driver version,
  workload and whether the readings came from hardware, a mock or a replay.

### Share a reproducible example

Try `./dev.sh preview all --mock --expand` for screenshots. Live views can
expose process names and PIDs. For installation or service issues, run
`./dev.sh diagnose` to write a local [diagnostic report](docs/guide.md#diagnostics).
Review it before attaching it. Keep raw logs and settings exports private.

We welcome [short GPU recordings](docs/development.md#record-and-replay-gpu-samples)
from NVIDIA and Intel systems. Describe what you observed on the device
and which readings the replay reproduces. A replay can exercise the display
logic but cannot verify driver permissions or counter accuracy.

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
  [English](CHANGELOG.md) and [Chinese](CHANGELOG.zh-CN.md) changelogs. Add
  **Unreleased** and **尚未发布** sections above the latest version if needed.
  Keep release notes, screenshots and translations in sync when affected.
- Save recordings, diagnostics and local screenshots under `build/` or outside
  the checkout. Custom filenames can bypass `.gitignore`, and it cannot protect
  files already tracked by Git. Review `git diff --cached --name-status`,
  the staged diff and your Git identity. Keep settings, private paths and
  credentials out of commits. Maintainers can repeat the
  [history review](docs/history-review.md) before publication.
- In the pull request, explain the problem, the change, checks run and any
  untested hardware. Only submit work you can share under the project's
  [GPL-3.0-or-later license](LICENSE). Preserve existing attribution and add
  SPDX notices to new source files.
