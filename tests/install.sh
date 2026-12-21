#!/bin/bash
# Exercise the file layout and upgrade path without contacting the desktop session.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/home" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data"
mkdir "$tmp/bin"
export PATH="$tmp/bin:$PATH"
cat >"$tmp/bin/systemctl" <<'STUB'
#!/bin/bash
[[ "$1" == --user ]]
STUB
chmod +x "$tmp/bin/systemctl"
./install.sh --check
test ! -e "$XDG_DATA_HOME"
test ! -e "$XDG_CONFIG_HOME"
test ! -e "$HOME"
base="$XDG_DATA_HOME/plasma/plasmoids"
mkdir -p "$base/org.panelscope.network"
if ./install.sh; then exit 1; fi
rmdir "$base/org.panelscope.network"
mkdir -p "$base/org.kde.netspeedWidget"
echo original >"$base/org.kde.netspeedWidget/sentinel"
./install.sh
./install.sh
for id in org.panelscope.{cpu,memory,network,gpu}; do
    test -s "$base/$id/metadata.json"
    test -s "$base/$id/contents/ui/main.qml"
done
test -s "$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
test -s "$XDG_CONFIG_HOME/systemd/user/panelscope.service"
test -s "$HOME/.local/lib/panelscope/monitor.py"
(cd "$HOME/.local/lib/panelscope" && python3 -c "import monitor; from backend.collector import Collector")
./uninstall.sh
test ! -e "$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
test ! -e "$HOME/.local/lib/panelscope/backend"
test ! -e "$HOME/.local/lib/panelscope/monitor.py"
test ! -e "$XDG_CONFIG_HOME/systemd/user/panelscope.service"
test "$(ls -A "$base")" = org.kde.netspeedWidget
grep -qx original "$base/org.kde.netspeedWidget/sentinel"
