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
[[ "$1" == --user ]] || exit 1
if [[ "$2" == show && "$3" == panelscope.service ]]; then
    echo "${FRAGMENT:-$XDG_CONFIG_HOME/systemd/user/panelscope.service}"
fi
if [[ "$2" == disable ]]; then touch "$HOME/disabled"; fi
if [[ "$2" == restart && ${FAIL_RESTART:-} ]]; then exit 1; fi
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
unit="$XDG_CONFIG_HOME/systemd/user/panelscope.service"
catalog="$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
mkdir -p "$(dirname "$catalog")"
echo mine >"$catalog"
if ./install.sh; then exit 1; fi
grep -qx mine "$catalog"
test ! -e "$HOME/.local/lib/panelscope/.panelscope"
mv "$catalog" "$tmp/original"
if FAIL_RESTART=1 ./install.sh; then exit 1; fi
test -s "$unit"
./uninstall.sh
test ! -e "$unit"
mv "$HOME/disabled" "$tmp/disabled"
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
other="$tmp/other/systemd/user/panelscope.service"
mkdir -p "$(dirname "$other")"
echo mine >"$other"
if XDG_CONFIG_HOME="$tmp/other" ./install.sh; then exit 1; fi
if XDG_CONFIG_HOME="$tmp/other" ./uninstall.sh; then exit 1; fi
if FRAGMENT="$other" ./uninstall.sh; then exit 1; fi
grep -qx mine "$other"
cp "$catalog" "$tmp/saved"
echo modified >"$catalog"
if ./install.sh; then exit 1; fi
if ./uninstall.sh; then exit 1; fi
grep -qx modified "$catalog"
test ! -e "$HOME/disabled"
cp "$tmp/saved" "$catalog"
# Empty markers from previous releases migrate to a file inventory.
: >"$HOME/.local/lib/panelscope/.panelscope"
custom="$base/org.panelscope.cpu/contents/notes.txt"
echo original >"$custom"
main="$base/org.panelscope.cpu/contents/ui/main.qml"
cp "$main" "$tmp/main"
echo modified >"$main"
if ./install.sh; then exit 1; fi
if ./uninstall.sh; then exit 1; fi
grep -qx modified "$main"
cp "$tmp/main" "$main"
./install.sh
test -s "$HOME/.local/lib/panelscope/.panelscope"
./uninstall.sh
grep -qx original "$custom"
mv "$custom" "$tmp/notes"
rmdir "$base/org.panelscope.cpu/contents" "$base/org.panelscope.cpu"
# A failed legacy install can leave a service but no applets.
mkdir -p "$HOME/.local/lib/panelscope"
touch "$HOME/.local/lib/panelscope/.panelscope"
cp packaging/panelscope.service "$unit"
./install.sh
./uninstall.sh
test ! -e "$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
test ! -e "$HOME/.local/lib/panelscope/backend"
test ! -e "$HOME/.local/lib/panelscope/monitor.py"
test ! -e "$XDG_CONFIG_HOME/systemd/user/panelscope.service"
test "$(ls -A "$base")" = org.kde.netspeedWidget
grep -qx original "$base/org.kde.netspeedWidget/sentinel"
