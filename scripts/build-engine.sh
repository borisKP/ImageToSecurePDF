#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/build}"
VERSION="$(tr -d '\r\n' < "$ROOT/VERSION")"
mkdir -p "$OUT"
build_one() {
  local goos="$1" goarch="$2" name="$3"
  echo "Building $name ($goos/$goarch)"
  (cd "$ROOT/engine" && GOOS="$goos" GOARCH="$goarch" CGO_ENABLED=0 \
    go build -trimpath -ldflags="-s -w -X main.AppVersion=$VERSION" -o "$OUT/$name" .)
}

case "${GOOS:-}" in
  windows) build_one windows amd64 imgtopdf-helper.exe ;;
  linux)   build_one linux amd64 imgtopdf-helper ;;
  darwin)  build_one darwin arm64 imgtopdf-helper-arm64 ;;
  *)
    build_one windows amd64 imgtopdf-helper.exe
    build_one linux amd64 imgtopdf-helper
    build_one darwin arm64 imgtopdf-helper-arm64
    ;;
esac
