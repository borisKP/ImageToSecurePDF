#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${IMGTOPDF_OUT:-$ROOT/outputs}"
VERSION="$(tr -d '\r\n' < "$ROOT/VERSION")"
ARCH="${MACOS_ARCH:-universal}"
DMG="$OUT/ImageToSecurePDF-${VERSION}-macOS-${ARCH}.dmg"
TMP_ROOT="$(mktemp -d /tmp/ImageToSecurePDF-dmg.XXXXXX)"
STAGE="$TMP_ROOT/stage"
SIGNED_APP="$TMP_ROOT/ImageToSecurePDF.app"
trap 'rm -rf "$TMP_ROOT"' EXIT

mkdir -p "$OUT" "$STAGE"
rm -f "$DMG"

clear_bundle_metadata() {
  local target="$1"
  if ! command -v xattr >/dev/null 2>&1; then
    return
  fi
  # Finder and File Provider can attach bundle-level metadata that causes
  # strict codesign verification to fail after the DMG is mounted.
  while IFS= read -r -d '' item; do
    xattr -d com.apple.FinderInfo "$item" 2>/dev/null || true
    xattr -d 'com.apple.fileprovider.fpfs#P' "$item" 2>/dev/null || true
  done < <(find "$target" -print0)
  # Run the bundle root explicitly as File Provider can restore its metadata
  # while the recursive walk is in progress.
  xattr -d com.apple.FinderInfo "$target" 2>/dev/null || true
  xattr -d 'com.apple.fileprovider.fpfs#P' "$target" 2>/dev/null || true
}

MACOS_ARCH="$ARCH" "$ROOT/macos/build.sh"
ditto --norsrc "$ROOT/macos/ImageToSecurePDF.app" "$SIGNED_APP"
clear_bundle_metadata "$SIGNED_APP"
codesign --force --deep -s - "$SIGNED_APP"
codesign --verify --deep --strict "$SIGNED_APP"

ditto --norsrc "$SIGNED_APP" "$STAGE/ImageToSecurePDF.app"
ln -s /Applications "$STAGE/Applications"
clear_bundle_metadata "$STAGE"
hdiutil create -volname "图片合集转加密 PDF" -srcfolder "$STAGE" \
  -ov -format UDZO "$DMG" >/dev/null

echo "Built $DMG"
