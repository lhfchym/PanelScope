# Reporting security issues

[简体中文](SECURITY.zh-CN.md) · [Non-security bugs](CONTRIBUTING.md)

Please report security and privacy issues affecting PanelScope 0.1.0 or
the development branch privately. Examples include an upgrade removing files
outside the installation, diagnostics exposing private data, or the isolated
desktop gaining access to your login session. If the problem occurred on an
older build, give its exact version. Avoid repeating a destructive operation
on your working desktop.

## Contact the maintainers privately

1. Sign in to GitHub and open [PanelScope's security advisories](https://github.com/lhfchym/PanelScope/security/advisories).
   Select **Report a vulnerability**. Confirm that you are sending a private
   report to the maintainers before including any details.
2. Otherwise, use an existing private channel with a project maintainer.
   PanelScope has no dedicated security email address at present.
3. If neither is available, open a public issue with only a request for
   contact, such as “How can I send a private report to a maintainer?”
   Wait for a private channel before sharing a description, reproduction,
   logs, screenshots or a patch.

### What to include in a private report

- The affected widget or tool, what happened and which data or files were
  at risk. Explain any permissions or settings required to trigger the issue.
- The output of `./dev.sh --version`, distribution, Plasma version and session
  type. Include the archive name or Git commit, depending on how you installed it.
- Minimal steps using synthetic data and any workaround you have confirmed.
  Remove credentials, usernames, real paths and device identifiers.

If you accidentally shared sensitive material publicly, remove it where
possible and inform the maintainer privately. Coordinate disclosure with
the maintainers while they investigate the issue.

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
