#!/bin/sh
# bloodmcp installer for Linux and macOS.
#
#   curl -fsSL https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.sh | sh
#
# Environment overrides:
#   BLOODMCP_VERSION       release version (default: latest)
#   BLOODMCP_BASE_URL      download base URL (default: GitHub releases)
#   BLOODMCP_INSTALL_DIR   install directory (default: ~/.bloodmcp/bin)
#   BLOODMCP_NO_MODIFY_PATH=1  do not touch shell rc files
set -eu

VERSION="${BLOODMCP_VERSION:-latest}"
if [ -z "${BLOODMCP_BASE_URL:-}" ]; then
  if [ "$VERSION" = "latest" ]; then
    BASE_URL="https://github.com/ahmed-dev25/bloodmcp/releases/latest/download"
  else
    BASE_URL="https://github.com/ahmed-dev25/bloodmcp/releases/download/v${VERSION}"
  fi
else
  BASE_URL="${BLOODMCP_BASE_URL%/}"
fi

case "$(uname -s)" in
  Linux) OS="linux" ;;
  Darwin) OS="macos" ;;
  *) echo "bloodmcp: unsupported OS: $(uname -s)" >&2; exit 1 ;;
esac
case "$(uname -m)" in
  x86_64|amd64) ARCH="x86_64" ;;
  arm64|aarch64) ARCH="arm64" ;;
  *) echo "bloodmcp: unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

ARTIFACT="bloodmcp-${OS}-${ARCH}.tar.gz"
INSTALL_DIR="${BLOODMCP_INSTALL_DIR:-$HOME/.bloodmcp/bin}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

fetch() {
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$1" -o "$2"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$2" "$1"
  else
    echo "bloodmcp: curl or wget is required" >&2; exit 1
  fi
}

echo "Downloading ${ARTIFACT} from ${BASE_URL} ..."
fetch "${BASE_URL}/${ARTIFACT}" "${TMP}/${ARTIFACT}"
fetch "${BASE_URL}/SHA256SUMS.txt" "${TMP}/SHA256SUMS.txt"
tr -d '\r' < "${TMP}/SHA256SUMS.txt" > "${TMP}/SHA256SUMS.clean" && mv "${TMP}/SHA256SUMS.clean" "${TMP}/SHA256SUMS.txt"

EXPECTED="$(grep "  ${ARTIFACT}\$" "${TMP}/SHA256SUMS.txt" | awk '{print $1}' | head -n 1)"
if [ -z "$EXPECTED" ]; then
  echo "bloodmcp: ${ARTIFACT} not listed in SHA256SUMS.txt" >&2; exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then
  ACTUAL="$(sha256sum "${TMP}/${ARTIFACT}" | awk '{print $1}')"
else
  ACTUAL="$(shasum -a 256 "${TMP}/${ARTIFACT}" | awk '{print $1}')"
fi
if [ "$EXPECTED" != "$ACTUAL" ]; then
  echo "bloodmcp: checksum mismatch for ${ARTIFACT}" >&2
  echo "  expected ${EXPECTED}" >&2
  echo "  actual   ${ACTUAL}" >&2
  exit 1
fi

mkdir -p "$INSTALL_DIR"
tar -xzf "${TMP}/${ARTIFACT}" -C "$INSTALL_DIR"
chmod +x "${INSTALL_DIR}/bloodmcp" "${INSTALL_DIR}/bloodmcp-fetch"
echo "Installed bloodmcp and bloodmcp-fetch to ${INSTALL_DIR}"

if [ "${BLOODMCP_NO_MODIFY_PATH:-0}" != "1" ]; then
  LINE="export PATH=\"${INSTALL_DIR}:\$PATH\""
  for rc in "$HOME/.profile" "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$rc" ] && ! grep -q ".bloodmcp/bin" "$rc" 2>/dev/null; then
      printf '\n# bloodmcp\n%s\n' "$LINE" >> "$rc"
    fi
  done
  if [ ! -f "$HOME/.profile" ]; then
    printf '# bloodmcp\n%s\n' "$LINE" > "$HOME/.profile"
  fi
  case ":$PATH:" in
    *":${INSTALL_DIR}:"*) ;;
    *) echo "Restart your shell or run: export PATH=\"${INSTALL_DIR}:\$PATH\"" ;;
  esac
fi

echo ""
echo "Next steps:"
echo "  bloodmcp doctor     # verify all six servers start"
echo "  bloodmcp migrate    # rewrite existing MCP client configs (backup kept; 'bloodmcp restore' undoes)"
