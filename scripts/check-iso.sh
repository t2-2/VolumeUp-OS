#!/usr/bin/env bash
# Post-build integrity checks on the produced ISO. Usage: check-iso.sh <iso>.  Exit non-zero if any check fails.
set -uo pipefail
ISO="${1:?usage: check-iso.sh <iso>}"; fail=0
ok() { echo "PASS: $1"; }; bad() { echo "FAIL: $1"; fail=1; }
[ -s "$ISO" ] && ok "ISO exists, non-empty ($(du -h "$ISO" | cut -f1))" || { bad "ISO missing or empty"; exit 1; }
xorriso -indev "$ISO" -report_el_torito plain 2>/dev/null | grep -qi 'efi' && ok "UEFI boot image present" || bad "no UEFI boot image"
xorriso -indev "$ISO" -pvd_info 2>/dev/null | grep -qi 'VOLUMEUP' && ok "volume label VOLUMEUP" || bad "volume label wrong"
LIVE="$(xorriso -indev "$ISO" -find /live -type f 2>/dev/null | tr -d "'")"
grep -q 'filesystem.squashfs' <<<"$LIVE" && ok "live/filesystem.squashfs" || bad "squashfs missing"
grep -Eq '/live/vmlinuz' <<<"$LIVE" && ok "kernel in /live" || bad "no kernel in /live"
grep -Eq '/live/initrd' <<<"$LIVE" && ok "initrd in /live" || bad "no initrd in /live"
echo "--- files under /live in the ISO ---"; echo "$LIVE"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$TMP/fs.squashfs" >/dev/null 2>&1
LIST="$(unsquashfs -l "$TMP/fs.squashfs" 2>/dev/null || true)"
has() { grep -q "squashfs-root/$1\$" <<<"$LIST"; }
for p in etc/os-release etc/volumeup/player.conf etc/volumeup/session.env usr/local/bin/volumeup-session usr/local/bin/volumeup-shell \
         usr/lib/volumeup/lib/vu_ui/app.py usr/lib/volumeup/lib/vu_ui/i18n.py usr/share/plymouth/themes/volumeup/volumeup.script \
         etc/systemd/system/volumeup-session.service usr/bin/cage opt/Sidra/sidra usr/share/volumeup/sidra-release \
         etc/calamares/settings.conf etc/calamares/modules/partition.conf etc/calamares/branding/volumeup/branding.desc \
         usr/local/sbin/volumeup-postinstall usr/local/sbin/volumeup-install-guard usr/bin/calamares \
         etc/default/keyboard usr/sbin/grub-install usr/bin/mokutil; do
  has "$p" && ok "contains /$p" || bad "missing /$p"
done
grep -Eq 'squashfs-root/usr/lib/locale/(locale-archive|he_IL\.utf8)' <<<"$LIST" && ok "Hebrew locale generated" || bad "Hebrew locale not generated"
grep -Eq 'squashfs-root/usr/share/fonts/.*NotoSansHebrew' <<<"$LIST" && ok "Hebrew font present" || bad "Hebrew font missing"
grep -Eq 'squashfs-root/usr/lib/modules/[^/]+-surface[^/]*/kernel' <<<"$LIST" && ok "linux-surface kernel modules present" \
  || { has usr/share/volumeup/KERNEL_FALLBACK && echo "WARN: generic-kernel fallback build (no Surface touch support)" || bad "linux-surface kernel missing"; }
for fw in lib/firmware/iwlwifi lib/firmware/mrvl lib/firmware/ath10k; do
  grep -q "squashfs-root/usr/$fw\|squashfs-root/$fw" <<<"$LIST" && ok "firmware: $fw" || echo "WARN: firmware $fw not present (check docs/DRIVERS.md)"
done
unsquashfs -cat "$TMP/fs.squashfs" etc/os-release 2>/dev/null | grep -q 'NAME="VolumeUp OS"' && ok "os-release branded" || bad "os-release not branded"
unsquashfs -cat "$TMP/fs.squashfs" etc/volumeup/player.conf 2>/dev/null | grep -q 'PLAYER_BIN=sidra' && ok "Sidra is the default player" || bad "player.conf wrong"
exit $fail
