#!/usr/bin/env bash
# Usage: validate.sh generated|all   - fails (exit 1) if any expected file/dir is missing or empty.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INC=os/config/includes.chroot
GEN_DIRS=(os/auto os/config/package-lists os/config/archives os/config/hooks/live os/config/hooks/normal
  "$INC/etc/systemd/system" "$INC/etc/volumeup" "$INC/usr/local/bin" "$INC/usr/local/sbin"
  "$INC/usr/share/plymouth/themes/volumeup" "$INC/etc/calamares/branding/volumeup"
  boot branding docs installer recovery scripts tests ui/vu_ui settings/vu_settings music/vu_music services/vu_services .github/workflows)
GEN_FILES=(os/auto/config os/auto/build os/auto/clean
  os/config/package-lists/volumeup.list.chroot 
  os/config/hooks/live/0100-sidra.hook.chroot os/config/hooks/live/0200-volumeup.hook.chroot os/config/hooks/live/0300-surface-source.hook.chroot
  os/config/hooks/normal/0100-boot-branding.hook.binary
  "$INC/etc/os-release" "$INC/etc/issue" "$INC/etc/sudoers.d/volumeup" "$INC/etc/volumeup/player.conf"
  "$INC/etc/default/zramswap" "$INC/etc/sysctl.d/90-volumeup.conf" "$INC/etc/systemd/logind.conf.d/volumeup.conf"
  "$INC/etc/systemd/system/volumeup-session.service" "$INC/etc/systemd/system/volumeup-hwdetect.service"
  "$INC/usr/local/bin/volumeup-session" "$INC/usr/local/bin/volumeup-shell" "$INC/usr/local/sbin/volumeup-update"
  recovery/volumeup-recover recovery/volumeup-recover-root
  "$INC/usr/share/plymouth/themes/volumeup/volumeup.plymouth" "$INC/usr/share/plymouth/themes/volumeup/volumeup.script"
  "$INC/etc/calamares/branding/volumeup/branding.desc" "$INC/etc/calamares/settings.conf" "$INC/etc/calamares/modules/partition.conf" "$INC/etc/calamares/modules/unpackfs.conf" "$INC/etc/calamares/modules/shellprocess_guard.conf" "$INC/etc/calamares/modules/shellprocess_postinstall.conf" "$INC/etc/calamares/modules/shellprocess_efifallback.conf" "$INC/usr/local/sbin/volumeup-config-root" "$INC/usr/local/sbin/volumeup-install-guard" "$INC/usr/local/sbin/volumeup-postinstall" "$INC/etc/volumeup/session.env" "$INC/etc/default/keyboard" "$INC/etc/default/grub.d/volumeup.cfg" "$INC/etc/NetworkManager/conf.d/10-volumeup.conf" "$INC/etc/fonts/local.conf" "$INC/usr/share/volumeup/tested-hardware.json" "$INC/etc/calamares/branding/volumeup/show.qml")
SRC_FILES=(VERSION
  ui/vu_ui/__init__.py ui/vu_ui/__main__.py ui/vu_ui/app.py
  settings/vu_settings/__init__.py settings/vu_settings/util.py settings/vu_settings/network.py settings/vu_settings/bluetooth.py
  settings/vu_settings/audio.py settings/vu_settings/locale_settings.py settings/vu_settings/disks.py settings/vu_settings/display.py settings/vu_settings/power.py settings/vu_settings/system.py
  music/vu_music/__init__.py music/vu_music/mpris.py music/vu_music/cache.py music/vu_music/player.py
  services/vu_services/__init__.py services/vu_services/supervisor.py services/vu_services/gestures.py
  services/vu_services/keys.py services/vu_services/hwdetect.py services/vu_services/hwreport.py ui/vu_ui/i18n.py services/vu_services/updater.py
  branding/generate.py branding/preview_splash.py scripts/stage.sh scripts/prepare.sh scripts/build.sh scripts/fetch-sidra.sh scripts/preflight.sh scripts/ci-build.sh scripts/check-iso.sh tests/run.sh
  .github/workflows/build-iso.yml README.md)
fail=0; n=0
chk() { n=$((n+1)); if [ "$1" = d ]; then [ -d "$2" ] || { echo "MISSING dir : $2"; fail=1; }
        else [ -s "$2" ] || { echo "MISSING/empty file: $2"; fail=1; }; fi; }
for d in "${GEN_DIRS[@]}"; do chk d "$d"; done
for f in "${GEN_FILES[@]}"; do chk f "$f"; done
if [ "${1:-all}" = all ]; then for f in "${SRC_FILES[@]}"; do chk f "$f"; done; fi
if [ $fail -ne 0 ]; then echo "VALIDATION FAILED"; exit 1; fi
echo "validation OK ($n checks, mode=${1:-all})"
