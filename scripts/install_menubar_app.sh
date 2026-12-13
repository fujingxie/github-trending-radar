#!/bin/zsh
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
"$repo_root/scripts/build_menubar_app.sh"

source_app="$repo_root/build/需求雷达.app"
target_app="$HOME/Applications/需求雷达.app"
agent_path="$HOME/Library/LaunchAgents/local.demandradar.menubar.plist"
gui_domain="gui/$(id -u)"

mkdir -p "$HOME/Applications" "$HOME/Library/LaunchAgents"
if [[ -e "$target_app" ]]; then
  existing_id=$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$target_app/Contents/Info.plist" 2>/dev/null || true)
  if [[ "$existing_id" != "local.demandradar.menubar" ]]; then
    print -u2 "目标位置已有其他应用：$target_app"
    exit 1
  fi
fi

launchctl bootout "$gui_domain" "$agent_path" >/dev/null 2>&1 || true
if [[ -e "$target_app" ]]; then rm -rf "$target_app"; fi
ditto "$source_app" "$target_app"

python3 - "$agent_path" "$target_app/Contents/MacOS/需求雷达" <<'PY'
import plistlib
import sys
from pathlib import Path

info = {
    "Label": "local.demandradar.menubar",
    "ProgramArguments": [sys.argv[2]],
    "RunAtLoad": True,
    "KeepAlive": False,
    "ProcessType": "Interactive",
}
with Path(sys.argv[1]).open("wb") as file:
    plistlib.dump(info, file)
PY

launchctl bootstrap "$gui_domain" "$agent_path"
print "已安装：$target_app"
print "已设置登录后启动：$agent_path"
