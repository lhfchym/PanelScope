# Reporting security issues

[简体中文](SECURITY.zh-CN.md) · [Non-security bugs](CONTRIBUTING.md)

PanelScope is preparing its first public release. Please report issues
affecting the current development version, including file loss during an
upgrade, exposure of private data or unexpected access to the login session
from the test desktop.

## Contact the maintainers privately

1. If the repository offers a private vulnerability report, use it. Otherwise,
   contact a maintainer through an existing private project channel.
2. If neither is available, open an issue asking only for a private contact
   method. A suitable message is “I would like to send a private report.
   How can I reach a maintainer?” Wait for a private channel before sharing
   details. Do not post a public reproduction, patch, log or screenshot.
3. In private, describe the affected widget or tool, impact, conditions and
   minimal steps using synthetic data. Include the output of
   `./dev.sh --version`, the commit ID, distribution and Plasma version.
   Remove credentials, usernames, real paths and device identifiers.

There is no dedicated security mailbox at present. Please coordinate
disclosure with the maintainers so the issue can be investigated first.

## Data to review before sharing

- Other applications with access to your session bus can request snapshots
  from `org.panelscope.Monitor`. Live process views can show names and PIDs.
- Traffic history and recovery copies live under
  `$XDG_STATE_HOME/panelscope/` (by default `~/.local/state/panelscope/`).
  Uninstalling the widgets keeps these files. Settings exports can identify
  an interface or GPU.
- [Diagnostics](docs/guide.md#diagnostics) include software versions, driver and
  dependency status and counts of known log messages. [GPU recordings](docs/development.md#record-and-replay-gpu-samples)
  can reveal memory capacity and workload patterns. Both tools write locally.
  Inspect each file before sharing and keep raw logs and desktop profiles private.
