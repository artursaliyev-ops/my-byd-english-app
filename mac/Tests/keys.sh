#!/bin/zsh
# Checks the keyboard shortcuts in a real window: builds a copy of the packed app with KeyTest
# hooked in (own bundle id, so your place and marks are untouched), runs it for about 10 s, silent.
# Run after mac/build.sh. Not part of the build: it opens a window.
set -euo pipefail
cd "${0:a:h}/../.."
out=tools/out/mac
app="$out/KeyTest.app"
rm -rf "$app" "$out/keytest-src"
cp -cR "$out/Pimsleur Player.app" "$app"
plutil -replace CFBundleIdentifier -string app.bydplayer.mac.keytest "$app/Contents/Info.plist"
cp -R mac/Sources "$out/keytest-src"
main="$out/keytest-src/App/main.swift"
grep -q '        NSApp.activate()' "$main"
sed -i '' 's/^        NSApp.activate()$/&; KeyTest.run(model)/' "$main"
swiftc -target arm64-apple-macosx15.0 "$out"/keytest-src/Core/*.swift "$out"/keytest-src/App/*.swift mac/Tests/KeyTest.swift -o "$app/Contents/MacOS/PimsleurPlayer"
codesign --force --sign - "$app" 2>/dev/null
defaults delete app.bydplayer.mac.keytest 2>/dev/null || true
result=0
"$app/Contents/MacOS/PimsleurPlayer" || result=$?
rm -rf "$app" "$out/keytest-src"
defaults delete app.bydplayer.mac.keytest 2>/dev/null || true
exit $result
