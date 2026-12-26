#!/usr/bin/env bash
# DRAFT — run inside the InstaBox Ubuntu sandbox (4 vCPU / 8 GiB, no GPU).
# Verify against the current Blood README before relying on it.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

sudo apt-get update
sudo apt-get install -y curl git ca-certificates build-essential pkg-config python3 nodejs npm clang-19 lld-19

# If clang-19 is unavailable from the default Debian/Ubuntu repos:
# wget https://apt.llvm.org/llvm.sh -O /tmp/llvm.sh && chmod +x /tmp/llvm.sh && sudo /tmp/llvm.sh 19

curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh
export PATH="$HOME/.blood/bin:$PATH"

blood --version
cd "$HOME"
blood new hello && (cd hello && blood test)
echo "Sandbox toolchain OK. Pin the Blood version before adding dependencies."
