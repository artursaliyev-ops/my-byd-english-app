#!/bin/zsh
# Builds "Pimsleur Player.app" for this Mac with every lesson inside, checks it, and with
# --install puts it in /Applications. Needs only the Xcode Command Line Tools.
set -euo pipefail
cd "${0:a:h}/.."

out=tools/out/mac
app="$out/Pimsleur Player.app"
res="$app/Contents/Resources"
target=arm64-apple-macosx15.0
mkdir -p "$out"
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$res/Lessons"

swiftc -O -target $target mac/Sources/Core/*.swift mac/Sources/App/*.swift -o "$app/Contents/MacOS/PimsleurPlayer" &
build=$!
swiftc -target $target mac/Sources/Core/*.swift mac/Tests/main.swift -o "$out/tests" &
tests=$!

# Lessons: audio with its transcript beside it under the same name. `cp -c` clones, so on the same
# disk the copies take no extra room.
find sources -name 'Pimsleur_I*_[0-9][0-9].mp3' -exec cp -c {} "$res/Lessons/" \;
cp -c tools/out/uzbek/Pimsleur_I*.uz.mp3 tools/out/words/Words_*.mp3 tools/out/words/Words_*.json "$res/Lessons/"
for json in transcripts/I*.json; do cp -c "$json" "$res/Lessons/Pimsleur_${json:t}"; done
xattr -cr "$res/Lessons"

wait $tests
"$out/tests" "$res/Lessons"

swift mac/icon.swift "$out/icon.png"
iconset="$out/icon.iconset"
rm -rf "$iconset" && mkdir "$iconset"
for s in 16 32 128 256 512; do
    sips -z $s $s "$out/icon.png" --out "$iconset/icon_${s}x${s}.png" >/dev/null
    sips -z $((s * 2)) $((s * 2)) "$out/icon.png" --out "$iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$iconset" -o "$res/icon.icns"

cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
    <key>CFBundleName</key><string>Pimsleur Player</string>
    <key>CFBundleIdentifier</key><string>app.bydplayer.mac</string>
    <key>CFBundleExecutable</key><string>PimsleurPlayer</string>
    <key>CFBundleIconFile</key><string>icon</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>1.0</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>LSMinimumSystemVersion</key><string>15.0</string>
    <key>LSApplicationCategoryType</key><string>public.app-category.education</string>
    <key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST

wait $build
codesign --force --sign - "$app"
codesign --verify --strict "$app"
echo "Built $app ($(du -sh "$app" | cut -f1))"

if [[ "${1:-}" == --install ]]; then
    installed="/Applications/Pimsleur Player.app"
    if pgrep -xq PimsleurPlayer; then
        osascript -e 'tell application id "app.bydplayer.mac" to quit'
        while pgrep -xq PimsleurPlayer; do sleep 0.2; done
    fi
    rm -rf "$installed"
    cp -cR "$app" "$installed"
    echo "Installed $installed"
fi
