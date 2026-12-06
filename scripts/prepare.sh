#!/usr/bin/env bash
# Install the linux-surface apt signing key where live-build can use it, in BINARY (dearmored) form -
# exactly what the linux-surface wiki does (`gpg --dearmor > /etc/apt/trusted.gpg.d/linux-surface.gpg`).
#  1) os/config/archives/surface.key.chroot                      -> imported by live-build with the .list.chroot source
#  2) os/config/includes.chroot_before_packages/etc/apt/trusted.gpg.d/linux-surface.gpg  -> present before any package install
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KEY_URL="https://raw.githubusercontent.com/linux-surface/linux-surface/master/pkg/keys/surface.asc"
tmp="$(mktemp)"; trap 'rm -f "$tmp"' EXIT
curl -fsSL --retry 3 "$KEY_URL" -o "$tmp"
gpg --show-keys --with-fingerprint "$tmp"            # printed in the build log so the key can be audited
install -d os/config/archives os/config/includes.chroot_before_packages/etc/apt/trusted.gpg.d
gpg --dearmor < "$tmp" > os/config/archives/surface.key.chroot
install -m 0644 os/config/archives/surface.key.chroot os/config/includes.chroot_before_packages/etc/apt/trusted.gpg.d/linux-surface.gpg
echo "deb [arch=amd64] https://pkg.surfacelinux.com/debian release main" > os/config/archives/surface.list.chroot
[ -s os/config/archives/surface.key.chroot ] || { echo "surface key is empty" >&2; exit 1; }
echo "linux-surface repository configured (suite: release, component: main, arch: amd64)"
