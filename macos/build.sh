#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/macos/ImageToSecurePDF.app"
MACOS="$APP/Contents/MacOS"
RESOURCES="$APP/Contents/Resources"
GO="${GO:-go}"
SWIFT_MODULE_CACHE="${SWIFT_MODULE_CACHE:-$ROOT/.build/swift-module-cache}"
MACOS_ARCH="${MACOS_ARCH:-universal}"
BUILD_TMP="$ROOT/.build/macos-architectures"

mkdir -p "$MACOS"
mkdir -p "$SWIFT_MODULE_CACHE"
mkdir -p "$RESOURCES"
mkdir -p "$BUILD_TMP"

# 版本号唯一来源：根目录 VERSION
VER="$(cat "$ROOT/VERSION" | tr -d '\r\n')"
plutil -replace CFBundleShortVersionString -string "$VER" "$APP/Contents/Info.plist"
plutil -replace CFBundleVersion -string "$VER" "$APP/Contents/Info.plist"

# Localized Finder name and the product icon.  Keep these in the bundle so
# Finder follows the user's language while the executable name stays stable.
cp "$ROOT/assets/AppIcon.icns" "$RESOURCES/AppIcon.icns"
rm -rf "$RESOURCES/zh-Hans.lproj" "$RESOURCES/en.lproj"
cp -R "$ROOT/macos/resources/zh-Hans.lproj" "$RESOURCES/zh-Hans.lproj"
cp -R "$ROOT/macos/resources/en.lproj" "$RESOURCES/en.lproj"

build_go() {
  local arch="$1" out="$2"
  rm -f "$out"
  (cd "$ROOT/engine" && GOOS=darwin GOARCH="$arch" CGO_ENABLED=0 \
    "$GO" build -trimpath -ldflags="-s -w -X main.AppVersion=$VER" -o "$out" .)
}

build_swift() {
  local arch="$1" out="$2"
  rm -f "$out"
  swiftc -module-cache-path "$SWIFT_MODULE_CACHE" \
    -target "${arch}-apple-macosx13.0" -parse-as-library -Osize \
    "$ROOT/macos/App.swift" -o "$out"
}

case "$MACOS_ARCH" in
  arm64)
    build_go arm64 "$MACOS/imgtopdf-helper"
    build_swift arm64 "$MACOS/ImageToSecurePDF"
    ;;
  x86_64|amd64)
    build_go amd64 "$MACOS/imgtopdf-helper"
    build_swift x86_64 "$MACOS/ImageToSecurePDF"
    ;;
  universal|universal2)
    build_go arm64 "$BUILD_TMP/imgtopdf-helper-arm64"
    build_go amd64 "$BUILD_TMP/imgtopdf-helper-x86_64"
    build_swift arm64 "$BUILD_TMP/ImageToSecurePDF-arm64"
    build_swift x86_64 "$BUILD_TMP/ImageToSecurePDF-x86_64"
    lipo -create "$BUILD_TMP/imgtopdf-helper-arm64" "$BUILD_TMP/imgtopdf-helper-x86_64" \
      -output "$MACOS/imgtopdf-helper"
    lipo -create "$BUILD_TMP/ImageToSecurePDF-arm64" "$BUILD_TMP/ImageToSecurePDF-x86_64" \
      -output "$MACOS/ImageToSecurePDF"
    ;;
  *)
    echo "Unsupported MACOS_ARCH=$MACOS_ARCH. Use arm64, x86_64 or universal." >&2
    exit 2
    ;;
esac

# Finder and download metadata can make ad-hoc signing reject the bundle.
if command -v xattr >/dev/null 2>&1; then
  xattr -cr "$APP" || true
  xattr -d com.apple.FinderInfo "$APP" 2>/dev/null || true
  xattr -d 'com.apple.fileprovider.fpfs#P' "$APP" 2>/dev/null || true
fi

echo "Built $APP ($VER)"
