#!/usr/bin/env bash
# Post-build integrity checks on the produced ISO. Usage: check-iso.sh <iso>
set -euo pipefail
ISO="$1"; fail=0
ok() { echo "PASS: $1"; }; bad() { echo "FAIL: $1"; fail=1; }
[ -s "$ISO" ] && ok "ISO exists ($(du -h "$ISO" | cut -f1))" || bad "ISO missing"
xorriso -indev "$ISO" -report_el_torito plain 2>/dev/null | grep -qi 'efi' && ok "UEFI boot image present" || bad "no UEFI boot image"
xorriso -indev "$ISO" -find /live -name 'filesystem.squashfs' 2>/dev/null | grep -q squashfs && ok "squashfs present" || bad "squashfs missing"
xorriso -indev "$ISO" -pvd_info 2>/dev/null | grep -qi 'VOLUMEUP' && ok "volume label VOLUMEUP" || bad "volume label wrong"
TMP="$(mktemp -d)"; xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$TMP/fs.squashfs" >/dev/null 2>&1
LIST="$(unsquashfs -l "$TMP/fs.squashfs" 2>/dev/null || true)"
for p in etc/os-release etc/volumeup/player.conf usr/local/bin/volumeup-session usr/local/bin/volumeup-shell \
         usr/lib/volumeup/lib/vu_ui/app.py usr/share/plymouth/themes/volumeup/volumeup.script \
         etc/systemd/system/volumeup-session.service usr/bin/cage usr/share/volumeup/sidra-release; do
  grep -q "squashfs-root/$p\$" <<<"$LIST" && ok "contains /$p" || bad "missing /$p"
done
unsquashfs -cat "$TMP/fs.squashfs" etc/os-release 2>/dev/null | grep -q 'NAME="VolumeUp OS"' && ok "os-release branded" || bad "os-release not branded"
rm -rf "$TMP"
exit $fail
