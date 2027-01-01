#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${IMGTOPDF_OUT:-$ROOT/outputs}"
VERSION="$(tr -d '\r\n' < "$ROOT/VERSION")"
GO="${GO:-go}"
TMP_ROOT="$(mktemp -d /tmp/ImageToSecurePDF-linux.XXXXXX)"
trap 'rm -rf "$TMP_ROOT"' EXIT

mkdir -p "$OUT"

package_one() {
  local arch="$1"
  local bundle="ImageToSecurePDF-${VERSION}-linux-${arch}"
  local stage="$TMP_ROOT/$bundle"
  local helper="$stage/imgtopdf-helper"

  mkdir -p "$stage/windows" "$stage/shared"
  (cd "$ROOT/engine" && GOOS=linux GOARCH="$arch" CGO_ENABLED=0 \
    "$GO" build -trimpath -ldflags="-s -w -X main.AppVersion=$VERSION" -o "$helper" .)
  cp "$ROOT/run_desktop.py" "$stage/"
  cp "$ROOT/windows/app.py" "$ROOT/windows/engine_client.py" "$ROOT/windows/theme.py" \
     "$ROOT/windows/requirements.txt" "$stage/windows/"
  cp "$ROOT/LICENSE" "$ROOT/VERSION" "$ROOT/README.md" "$stage/"
  cp "$ROOT/shared/messages.json" "$stage/shared/"
  cat > "$stage/ImageToSecurePDF" <<'LAUNCHER'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
export IMGTOPDF_HELPER="$ROOT/imgtopdf-helper"
exec python3 "$ROOT/run_desktop.py" "$@"
LAUNCHER
  chmod +x "$stage/ImageToSecurePDF" "$helper"

  tar -C "$TMP_ROOT" -czf "$OUT/$bundle.tar.gz" "$bundle"
  echo "Built $OUT/$bundle.tar.gz"
}

if (($# == 0)); then
  package_one amd64
  package_one arm64
else
  for arch in "$@"; do
    case "$arch" in
      amd64|arm64) package_one "$arch" ;;
      *) echo "Unsupported Linux architecture: $arch" >&2; exit 2 ;;
    esac
  done
fi
