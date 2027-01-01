#!/bin/zsh
set -euo pipefail
ROOT="${0:A:h:h}"
DEST="${1:-/Applications/ABVx Companion.app}"
if [[ -e "$DEST" ]]; then
  print -u2 "Already exists: $DEST. Choose a different destination or move the old app first."
  exit 1
fi
PYTHON="${ABVX_COMPANION_PYTHON:-$(command -v python3)}"
PYTHON="$($PYTHON -c 'import sys;print(sys.executable)')"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
APP="$STAGE/ABVx Companion.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/companion_ui"
while IFS= read -r name; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  mkdir -p "$APP/Contents/Resources/$(dirname "$name")"
  cp "$ROOT/tools/$name" "$APP/Contents/Resources/$name"
done < "$ROOT/tools/companion_runtime_files.txt"
cp "$ROOT/tools/companion_ui/index.html" "$APP/Contents/Resources/companion_ui/"
cp "$ROOT/tools/mac/ABVx.icns" "$APP/Contents/Resources/ABVx.icns"
xcrun swiftc -O "$ROOT/tools/mac/Companion.swift" -o "$APP/Contents/MacOS/ABVx Companion" -framework Cocoa -framework WebKit
xcrun swiftc -O "$ROOT/tools/mac/PlaudMic.swift" -o "$APP/Contents/MacOS/PlaudMic" -framework AVFoundation
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>ABVx Companion</string>
<key>CFBundleIdentifier</key><string>org.abvx.cardputer.companion</string>
<key>CFBundleName</key><string>ABVx Companion</string>
<key>CFBundleDisplayName</key><string>Cardputer Companion</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>ABVx.icns</string>
<key>CFBundleShortVersionString</key><string>0.3.0</string>
<key>CFBundleVersion</key><string>9</string>
<key>ABVxReleaseVersion</key><string>0.3.0-rc9</string>
<key>NSLocalNetworkUsageDescription</key><string>Find your Cardputer while Transfer HOME is open and verify the paired device before syncing.</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSMicrophoneUsageDescription</key><string>PLAUD Link records the Mac microphone locally only after you choose Start and confirm.</string>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
PLIST
/usr/libexec/PlistBuddy -c "Add :ABVxPython string $PYTHON" "$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :ABVxProjectRoot string $ROOT" "$APP/Contents/Info.plist"
if [[ "${ABVX_LOCAL_EMULATOR:-0}" == 1 || "${ABVX_LOCAL_EMULATOR:-0}" == media ]]; then
  "$PYTHON" "$ROOT/tools/emulator/bundle_local.py" "$APP"
fi
codesign --force --deep --sign - "$APP"
ditto "$APP" "$DEST"
print "Installed: $DEST"
