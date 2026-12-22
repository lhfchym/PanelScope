# Licensing and credits

[简体中文](licensing.zh-CN.md) · [Project overview](../README.md) · [License text](../LICENSE)

Copyright © 2026 PanelScope contributors. PanelScope's code, translations,
documentation and original artwork are available under the GNU General Public
License, version 3 or any later version at your option
([`GPL-3.0-or-later`](https://spdx.org/licenses/GPL-3.0-or-later.html)).
The four Plasma widgets and the test wallpaper use the same identifier.

## Wordmark

The [PanelScope icons and wordmarks](../artwork/README.md) are SVG drawings.
The lettering uses outlines from IBM Plex Sans Bold by IBM Corp., released
under the [SIL Open Font License 1.1](https://github.com/IBM/plex/blob/master/LICENSE.txt).
The [OFL FAQ, section 1.1](https://openfontlicense.org/ofl-faq/) covers logos and
graphics made with a font. The SVGs contain paths. PanelScope distributes no
font files.

## Screenshots

The [gallery](screenshots/README.md) shows simulated readings and settings
windows from an isolated KDE Plasma desktop. The project license covers
PanelScope's contribution to the screenshots. Desktop elements and theme
icons retain their own copyrights and licenses.

The popup captures use the Bluecurve theme with KDE Breeze as a fallback.
See the [Fedora Bluecurve package](https://packages.fedoraproject.org/pkgs/bluecurve-icon-theme/bluecurve-icon-theme/)
and [KDE Breeze Icons](https://invent.kde.org/frameworks/breeze-icons) for upstream
credits and terms. PanelScope requests icons by name from the desktop.
If you need an icon on its own, obtain it from the relevant theme and check
the license for that version.

## External software

The source package contains no copies of KDE Plasma, Qt, Python bindings,
icon themes, GPU drivers or vendor libraries. These components are distributed
separately under their own terms.

- The widgets use KDE and Qt modules. The Python service uses D-Bus and
  PyGObject. Per-process network readings use the installed KDE helper.
- The preview and some tests use [PyQt6](https://www.riverbankcomputing.com/software/pyqt/intro),
  available under GPL v3 or a Riverbank commercial license.
- The optional NVIDIA backend uses [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/)
  and the driver's [NVML library](https://docs.nvidia.com/deploy/nvml-api/).
  [The test stub](../tests/nvml_stub.c) is PanelScope test code.

If you redistribute a package that includes any of these components, check
the terms for the exact files and versions you include.

## Checking the source package

Source files carry SPDX notices. [REUSE.toml](../REUSE.toml) covers documents,
screenshots and files without inline notices. The installer copies
[LICENSE](../LICENSE) to the service directory. The source packager checks that
the [REUSE license file](../LICENSES/GPL-3.0-or-later.txt) matches it.

Run `reuse lint` at the repository root or in a freshly extracted source package
to check [REUSE 3.3](https://reuse.software/spec-3.3/) metadata. Review the
provenance and terms of new third-party material separately.
