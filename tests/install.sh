#!/bin/bash
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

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
unit="$XDG_CONFIG_HOME/systemd/user/panelscope.service"
link="$(dirname "$unit")/graphical-session.target.wants/panelscope.service"
if [[ "$2" == show && "$3" == panelscope.service ]]; then
    if [[ -n ${FRAGMENT:-} ]]; then echo "$FRAGMENT"
    elif [[ -e $unit ]]; then echo "${LATE_FRAGMENT:-$unit}"; fi
fi
if [[ "$2" == enable ]]; then mkdir -p "$(dirname "$link")"; ln -sfn "$unit" "$link"; fi
if [[ "$2" == disable ]]; then
    touch "$HOME/disabled"
    if [[ -L $link ]]; then unlink "$link"; fi
fi
if [[ "$2" == restart && ${FAIL_RESTART:-} ]]; then exit 1; fi
if [[ "$2" == daemon-reload && ${FAIL_RELOAD:-} ]]; then exit 1; fi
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
if FRAGMENT="$tmp/other.service" ./install.sh; then exit 1; fi
if LATE_FRAGMENT="$tmp/other.service" ./install.sh; then exit 1; fi
test ! -e "$unit"
test ! -e "$catalog"
mkdir -p "$HOME/.local"
if [[ -d "$HOME/.local/lib" ]]; then rmdir "$HOME/.local/lib"; fi
touch "$HOME/.local/lib"
if ./install.sh; then exit 1; fi
test ! -e "$unit"
test ! -e "$catalog"
mv "$HOME/.local/lib" "$tmp/obstruction"
if FAIL_RESTART=1 ./install.sh; then exit 1; fi
test -s "$unit"
./uninstall.sh
test ! -e "$unit"
mv "$HOME/disabled" "$tmp/disabled"
# Simulate interruption after journalling and writing only the unit.
mkdir -p "$HOME/.local/lib/panelscope"
/usr/bin/python3 -B - <<'PYTEST'
from hashlib import sha256
import runpy
m = runpy.run_path("packaging/manage.py")
m["save_inventory"]({}, {m["UNIT"]: sha256(m["targets"]()[m["UNIT"]].read_bytes()).hexdigest()})
PYTEST
cp packaging/panelscope.service "$unit"
./install.sh
./install.sh
for id in org.panelscope.{cpu,memory,network,gpu}; do
    test -s "$base/$id/metadata.json"
    test -s "$base/$id/contents/ui/main.qml"
done
test -s "$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
test -s "$XDG_CONFIG_HOME/systemd/user/panelscope.service"
test -s "$HOME/.local/lib/panelscope/monitor.py"
cmp LICENSE "$HOME/.local/lib/panelscope/LICENSE"
(cd "$HOME/.local/lib/panelscope" && python3 -c "import monitor; from backend.collector import Collector")
other="$tmp/other/systemd/user/panelscope.service"
mkdir -p "$(dirname "$other")"
echo mine >"$other"
if XDG_CONFIG_HOME="$tmp/other" ./install.sh; then exit 1; fi
if XDG_CONFIG_HOME="$tmp/other" ./uninstall.sh; then exit 1; fi
if FRAGMENT="$other" ./uninstall.sh; then exit 1; fi
mv "$unit" "$tmp/lost-unit"
if ./uninstall.sh; then exit 1; fi
mv "$tmp/lost-unit" "$unit"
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
# The legacy file set predates the shared export helper.
mv "$HOME/.local/lib/panelscope/backend/output.py" "$tmp/new-helper"
# Old installations did not ship a license file. Never overwrite an unrelated one.
echo mine >"$HOME/.local/lib/panelscope/LICENSE"
if ./install.sh; then exit 1; fi
grep -qx mine "$HOME/.local/lib/panelscope/LICENSE"
mv "$HOME/.local/lib/panelscope/LICENSE" "$tmp/unmanaged-license"
cp "$unit" "$other"
if XDG_CONFIG_HOME="$tmp/other" ./uninstall.sh; then exit 1; fi
test -s "$other"
mkdir -p "$HOME/.config/systemd/user"
cp "$unit" "$HOME/.config/systemd/user/"
if XDG_CONFIG_HOME="$HOME/.config" ./uninstall.sh; then exit 1; fi
if XDG_CONFIG_HOME="$tmp/empty" FRAGMENT="$unit" ./uninstall.sh; then exit 1; fi
if XDG_CONFIG_HOME="$tmp/empty" ./uninstall.sh; then exit 1; fi
if XDG_DATA_HOME="$tmp/empty-data" ./uninstall.sh; then exit 1; fi
if XDG_DATA_HOME="$tmp/empty-data" ./install.sh; then exit 1; fi
test ! -s "$HOME/.local/lib/panelscope/.panelscope"
test -s "$unit"
test -s "$catalog"
test -s "$base/org.panelscope.cpu/metadata.json"
test -f "$HOME/.local/lib/panelscope/.panelscope"
test -s "$HOME/.local/lib/panelscope/monitor.py"
test -s "$HOME/.config/systemd/user/panelscope.service"
test ! -e "$HOME/disabled"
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
cmp LICENSE "$HOME/.local/lib/panelscope/LICENSE"
./uninstall.sh
test ! -e "$HOME/.local/lib/panelscope/LICENSE"
grep -qx original "$custom"
mv "$custom" "$tmp/notes"
rmdir "$base/org.panelscope.cpu/contents" "$base/org.panelscope.cpu"
# A failed legacy install can leave a service but no applets.
mkdir -p "$HOME/.local/lib/panelscope"
touch "$HOME/.local/lib/panelscope/.panelscope"
cp packaging/panelscope.service "$unit"
ln -s "$unit" "$(dirname "$unit")/graphical-session.target.wants/panelscope.service"
cp monitor.py "$HOME/.local/lib/panelscope/"
if ./install.sh; then exit 1; fi
./install.sh --repair-legacy
extra="$HOME/.local/lib/panelscope/__pycache__/monitor.backup.pyc"
mkdir -p "$(dirname "$extra")"
echo keep >"$extra"
./uninstall.sh
grep -qx keep "$extra"
test ! -e "$XDG_DATA_HOME/locale/zh_CN/LC_MESSAGES/panelscope.mo"
test ! -e "$HOME/.local/lib/panelscope/backend"
test ! -e "$HOME/.local/lib/panelscope/monitor.py"
test ! -e "$XDG_CONFIG_HOME/systemd/user/panelscope.service"
test "$(ls -A "$base")" = org.kde.netspeedWidget
grep -qx original "$base/org.kde.netspeedWidget/sentinel"

# Both a partially removed file tree and a missing unit after the final
# daemon-reload failure must be recoverable, without touching an alien unit.
mv "$extra" "$tmp/preserved-cache"
rmdir "$HOME/.local/lib/panelscope/__pycache__" "$HOME/.local/lib/panelscope"
./install.sh
if [[ $EUID != 0 ]]; then
    chmod 555 "$base/org.panelscope.cpu"
    if ./uninstall.sh; then exit 1; fi
    chmod 755 "$base/org.panelscope.cpu"
    test -s "$unit"
    if FRAGMENT="$other" ./uninstall.sh; then exit 1; fi
fi
if FAIL_RELOAD=1 ./uninstall.sh; then exit 1; fi
test ! -e "$unit"
test -s "$HOME/.local/lib/panelscope/.panelscope"
rm "$HOME/disabled"
FRAGMENT="$other" ./uninstall.sh
test ! -e "$HOME/disabled"
test ! -e "$HOME/.local/lib/panelscope/.panelscope"
test -s "$other"

# Canonical and parent-relative spellings must share a safe inventory.
mkdir "$tmp/aux"
ln -s "$tmp/data" "$tmp/alias"
XDG_DATA_HOME="$tmp/aux/../alias" XDG_CONFIG_HOME="$tmp/aux/../config" ./install.sh
marker="$HOME/.local/lib/panelscope/.panelscope"
if grep -Fq '/../' "$marker"; then exit 1; fi
XDG_DATA_HOME="$tmp/alias" ./install.sh
# Simulate an old inventory that stored raw paths along with resolved roots.
python3 - "$marker" "$tmp" <<'PY'
from pathlib import Path
import json, sys
marker = Path(sys.argv[1])
record = json.loads(marker.read_text())
for key in list(record["files"]):
    if key.startswith((sys.argv[2]+"/data/", sys.argv[2]+"/config/")):
        record["files"][key.replace(sys.argv[2], sys.argv[2]+"/aux/..", 1)] = record["files"].pop(key)
marker.write_text(json.dumps(record))
PY
cp "$marker" "$tmp/legacy-paths"
sed -i 's|/contents/ui/main.qml|/contents/../contents/ui/main.qml|g' "$marker"
if ./uninstall.sh; then exit 1; fi
test -s "$unit"
cp "$tmp/legacy-paths" "$marker"
./install.sh
XDG_DATA_HOME="$tmp/aux/../data" ./uninstall.sh
test ! -e "$marker"
test ! -e "$unit"

# Staging must read the installed schema through the same canonical root.
mkdir -p "$base/org.panelscope.cpu"
touch "$base/org.panelscope.cpu/.panelscope"
python3 stage.py "$tmp/missing/../data/plasma/plasmoids"
grep -q '<default>-1</default>' build/stage/plasma/plasmoids/org.panelscope.cpu/contents/config/main.xml
rm "$base/org.panelscope.cpu/.panelscope"
rmdir "$base/org.panelscope.cpu"

if [[ $EUID != 0 ]]; then
    ./install.sh
    chmod 555 "$HOME/.local/lib"
    if ./uninstall.sh; then exit 1; fi
    chmod 755 "$HOME/.local/lib"
    test -s "$marker"
    ./uninstall.sh
    test ! -e "$HOME/.local/lib/panelscope"
fi
