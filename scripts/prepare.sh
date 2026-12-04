#!/usr/bin/env bash
# Fetch external build inputs: the linux-surface apt signing key. Needs internet. Run before `lb build`.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KEY_URL="https://raw.githubusercontent.com/linux-surface/linux-surface/master/pkg/keys/surface.asc"
install -d os/config/includes.chroot/etc/apt/trusted.gpg.d
curl -fsSL "$KEY_URL" -o os/config/includes.chroot/etc/apt/trusted.gpg.d/surface.asc
[ -s os/config/includes.chroot/etc/apt/trusted.gpg.d/surface.asc ] || { echo "surface key download failed" >&2; exit 1; }
echo "linux-surface key installed into image config"
