#!/usr/bin/env bash
# Runs INSIDE the debian:trixie container started by the workflow (also usable on any Debian 13 amd64 root shell).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
. /etc/os-release
ARCH="$(dpkg --print-architecture)"
echo "== build host: $PRETTY_NAME (codename=$VERSION_CODENAME) arch=$ARCH kernel=$(uname -r)"
[ "$VERSION_CODENAME" = trixie ] && [ "$ARCH" = amd64 ] || { echo "ERROR: the build must run on Debian trixie amd64" >&2; exit 1; }
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl gnupg openssl git live-build debootstrap xorriso squashfs-tools \
  python3 python3-pil fonts-inter fonts-dejavu-core dosfstools mtools grub-efi-amd64-bin grub-pc-bin isolinux syslinux-common
lb --version; debootstrap --version | head -n1; df -h . | tail -n1
bash scripts/build.sh
bash scripts/check-iso.sh dist/volumeup-os-*-amd64.iso
