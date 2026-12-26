#!/bin/sh
# Packages built Linux/macOS binaries into a release archive and appends its SHA-256 to SHA256SUMS.txt.
# Usage: scripts/package-release.sh <os> <arch> <bin-dir> <out-dir>
#   os: linux | macos   arch: x86_64 | arm64
set -eu
OS="$1"
ARCH="$2"
BIN_DIR="$3"
OUT_DIR="$4"
ARTIFACT="bloodmcp-${OS}-${ARCH}.tar.gz"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cp "${BIN_DIR}/bloodmcp" "${BIN_DIR}/bloodmcp-fetch" "$STAGE/"
cp "$ROOT/LICENSE" "$ROOT/NOTICE" "$ROOT/README.md" "$STAGE/"
chmod +x "$STAGE/bloodmcp" "$STAGE/bloodmcp-fetch"
mkdir -p "$OUT_DIR"
tar -czf "${OUT_DIR}/${ARTIFACT}" -C "$STAGE" bloodmcp bloodmcp-fetch LICENSE NOTICE README.md

if command -v sha256sum >/dev/null 2>&1; then
  HASH="$(sha256sum "${OUT_DIR}/${ARTIFACT}" | awk '{print $1}')"
else
  HASH="$(shasum -a 256 "${OUT_DIR}/${ARTIFACT}" | awk '{print $1}')"
fi
SUMS="${OUT_DIR}/SHA256SUMS.txt"
if [ -f "$SUMS" ]; then
  grep -v "  ${ARTIFACT}\$" "$SUMS" > "${SUMS}.tmp" || true
  mv "${SUMS}.tmp" "$SUMS"
fi
printf '%s  %s\n' "$HASH" "$ARTIFACT" >> "$SUMS"
echo "packaged ${OUT_DIR}/${ARTIFACT} (${HASH})"
