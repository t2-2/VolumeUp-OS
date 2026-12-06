#!/usr/bin/env bash
# Assemble sources into the live-build tree: Python packages, recovery tools, branding, version stamping.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
INC=os/config/includes.chroot
VERSION="$(tr -d '[:space:]' < VERSION)"
LIB="$INC/usr/lib/volumeup/lib"
rm -rf "$LIB"; install -d "$LIB"
for pkg in ui/vu_ui settings/vu_settings music/vu_music services/vu_services; do
  cp -r "$pkg" "$LIB/"; find "$LIB" -name __pycache__ -type d -prune -exec rm -rf {} +
done
install -D -m 0755 recovery/volumeup-recover "$INC/usr/local/bin/volumeup-recover"
install -D -m 0755 recovery/volumeup-recover-root "$INC/usr/local/sbin/volumeup-recover-root"
python3 branding/generate.py build/branding
THEME="$INC/usr/share/plymouth/themes/volumeup"
install -D -m 0644 build/branding/logo.png "$THEME/logo.png"
install -D -m 0644 build/branding/bar.png "$THEME/bar.png"
install -D -m 0644 build/branding/grub-bg.png "$INC/usr/share/volumeup/branding/grub-bg.png"
install -D -m 0644 build/branding/logo.png "$INC/etc/calamares/branding/volumeup/logo.png"
install -D -m 0644 build/branding/wallpaper-1920x1080.png "$INC/usr/share/volumeup/branding/wallpaper.png"
install -D -m 0644 build/branding/icon-512.png "$INC/usr/share/volumeup/branding/icon-512.png"
sed -i "s/@VERSION@/$VERSION/g" "$INC/etc/os-release" "$INC/etc/issue" "$INC/etc/calamares/branding/volumeup/branding.desc"
echo "staged VolumeUp OS $VERSION"
