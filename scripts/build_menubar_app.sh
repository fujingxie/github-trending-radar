#!/bin/zsh
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
app_path="$repo_root/build/需求雷达.app"
contents="$app_path/Contents"
binary="$contents/MacOS/需求雷达"

mkdir -p "$contents/MacOS"
python3 - "$contents/Info.plist" "$repo_root" <<'PY'
import plistlib
import sys
from pathlib import Path

info = {
    "CFBundleDevelopmentRegion": "zh_CN",
    "CFBundleExecutable": "需求雷达",
    "CFBundleIdentifier": "local.demandradar.menubar",
    "CFBundleInfoDictionaryVersion": "6.0",
    "CFBundleName": "需求雷达",
    "CFBundlePackageType": "APPL",
    "CFBundleShortVersionString": "0.1.0",
    "CFBundleVersion": "1",
    "LSMinimumSystemVersion": "14.0",
    "LSUIElement": True,
    "NSHumanReadableCopyright": "GitHub 需求雷达",
    "RadarProjectRoot": sys.argv[2],
}
with Path(sys.argv[1]).open("wb") as file:
    plistlib.dump(info, file)
PY

swiftc -parse-as-library "$repo_root/macapp/Sources/MenuBarApp.swift" -o "$binary" \
  -framework AppKit -framework SwiftUI -framework UserNotifications
codesign --force --sign - "$app_path"
codesign --verify --verbose=1 "$app_path"
print "已构建：$app_path"
