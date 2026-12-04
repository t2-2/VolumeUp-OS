#!/usr/bin/env bash
# VolumeUp OS - project setup (idempotent).
#   Phase 1: create EVERY directory (explicit list, no brace expansion, no sh-isms)
#   Phase 2: write generated configuration files (each write also creates its parent as a safety net)
#   Phase 3: validate that everything expected exists; exit non-zero otherwise
# Safe to run repeatedly: files are overwritten with identical content, nothing is deleted.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
INC="os/config/includes.chroot"

# ------------------------------------------------------------------ phase 1
DIRS=(
  os/auto
  os/config/package-lists
  os/config/archives
  os/config/hooks/live
  os/config/hooks/normal
  "$INC/etc/sudoers.d"
  "$INC/etc/systemd/system"
  "$INC/etc/systemd/logind.conf.d"
  "$INC/etc/volumeup"
  "$INC/etc/default"
  "$INC/etc/sysctl.d"
  "$INC/etc/calamares/branding/volumeup"
  "$INC/usr/local/bin"
  "$INC/usr/local/sbin"
  "$INC/usr/share/plymouth/themes/volumeup"
  boot branding docs installer recovery scripts tests
  ui/vu_ui settings/vu_settings music/vu_music services/vu_services
  .github/workflows
)
echo "== phase 1: creating ${#DIRS[@]} directories"
for d in "${DIRS[@]}"; do
  mkdir -p "$d"
  [ -d "$d" ] || { echo "FAILED to create directory: $d" >&2; exit 1; }
done

# ------------------------------------------------------------------ phase 2
# write <path> <mode> : content from stdin. install -D also creates missing parents.
write() {
  install -D -m "$2" /dev/stdin "$1"
  [ -f "$1" ] || { echo "FAILED to write: $1" >&2; exit 1; }
  echo "   wrote $1"
}
echo "== phase 2: writing files"

write os/auto/config 0755 <<'EOF'
#!/bin/sh
# VolumeUp OS - live-build configuration (Debian 13 "trixie", amd64, UEFI)
set -e
lb config noauto \
  --mode debian \
  --distribution trixie \
  --architectures amd64 \
  --archive-areas "main contrib non-free non-free-firmware" \
  --debian-installer none \
  --binary-images iso-hybrid \
  --bootloaders grub-efi \
  --uefi-secure-boot disable \
  --linux-packages none \
  --linux-flavours none \
  --apt-indices false \
  --apt-recommends false \
  --firmware-chroot true \
  --firmware-binary true \
  --memtest none \
  --iso-application "VolumeUp OS" \
  --iso-publisher "VolumeUp OS Project" \
  --iso-volume "VOLUMEUP" \
  --image-name "volumeup-os" \
  --bootappend-live "boot=live components quiet splash loglevel=0 vt.global_cursor_default=0 systemd.show_status=0 live-config.username=volumeup live-config.hostname=volumeup live-config.user-default-groups=audio,video,input,netdev,plugdev,bluetooth live-config.locales=en_US.UTF-8" \
  --bootappend-live-failsafe "boot=live components live-config.username=volumeup live-config.hostname=volumeup live-config.user-default-groups=audio,video,input,netdev,plugdev,bluetooth nomodeset volumeup.safe=1" \
  "${@}"
EOF
write os/auto/build 0755 <<'EOF'
#!/bin/sh
set -e
lb build noauto "${@}" 2>&1 | tee build.log
EOF
write os/auto/clean 0755 <<'EOF'
#!/bin/sh
set -e
lb clean noauto "${@}"
rm -f build.log
EOF

write os/config/package-lists/volumeup.list.chroot 0644 <<'EOF'
# live system
live-boot
live-config
live-config-systemd
systemd-sysv
sudo
ca-certificates
curl
jq
dbus-user-session
polkitd
# kernel (linux-surface; see docs/DECISIONS.md) and firmware
linux-image-surface
iptsd
libwacom-surface
intel-microcode
firmware-iwlwifi
firmware-atheros
firmware-misc-nonfree
# kiosk: Cage (single-app Wayland compositor). No desktop environment.
cage
libgl1-mesa-dri
libegl1
libgbm1
libglx-mesa0
xkb-data
fonts-inter
fonts-noto-core
adwaita-icon-theme
plymouth
# network / bluetooth / audio
network-manager
bluez
pipewire
pipewire-pulse
pipewire-bin
wireplumber
libspa-0.2-bluetooth
playerctl
# hardware / power
brightnessctl
upower
power-profiles-daemon
zram-tools
# VolumeUp OS shell runtime
python3
python3-gi
gir1.2-gtk-4.0
python3-evdev
# branded installer
calamares
calamares-settings-debian
qt6-wayland
EOF

write os/config/archives/surface.list.chroot 0644 <<'EOF'
deb [signed-by=/etc/apt/trusted.gpg.d/surface.asc] https://pkg.surfacelinux.com/debian release main
EOF

write os/config/hooks/live/0100-sidra.hook.chroot 0755 <<'EOF'
#!/bin/sh
# Install Sidra (current default Apple Music client) from the official GitHub release.
# SHA-256 is verified against the digest GitHub publishes. The build FAILS if Sidra cannot be installed.
set -eu
API="https://api.github.com/repos/wimpysworld/sidra/releases/latest"
json=$(curl -fsSL "$API")
asset=$(printf '%s' "$json" | jq -r '[.assets[] | select(.name | test("linux-amd64\\.deb$"))][0]')
[ "$asset" != "null" ] || { echo "No linux-amd64 .deb in latest Sidra release" >&2; exit 1; }
url=$(printf '%s' "$asset" | jq -r '.browser_download_url')
name=$(printf '%s' "$asset" | jq -r '.name')
digest=$(printf '%s' "$asset" | jq -r '.digest // empty')
tag=$(printf '%s' "$json" | jq -r '.tag_name')
mkdir -p /var/lib/volumeup/updates
curl -fsSL -o "/var/lib/volumeup/updates/$name" "$url"
case "$digest" in
  sha256:*)
    want=${digest#sha256:}
    have=$(sha256sum "/var/lib/volumeup/updates/$name" | cut -d' ' -f1)
    [ "$want" = "$have" ] || { echo "Sidra digest mismatch" >&2; exit 1; } ;;
  *) echo "WARNING: no digest published for $name; integrity not verified" >&2 ;;
esac
apt-get install -y --no-install-recommends "/var/lib/volumeup/updates/$name"
mkdir -p /usr/share/volumeup
printf '%s\n' "$tag" > /usr/share/volumeup/sidra-release
echo "Installed Sidra $tag"
EOF

write os/config/hooks/live/0200-volumeup.hook.chroot 0755 <<'EOF'
#!/bin/sh
set -eu
plymouth-set-default-theme volumeup || true
systemctl set-default multi-user.target
systemctl enable volumeup-hwdetect.service volumeup-session.service
systemctl enable NetworkManager.service bluetooth.service zramswap.service || true
for u in apt-daily.timer apt-daily-upgrade.timer man-db.timer e2scrub_all.timer fstrim.timer; do
  systemctl mask "$u" 2>/dev/null || true
done
chmod 0440 /etc/sudoers.d/volumeup
# Installer branding: point Calamares at the VolumeUp OS branding component
if [ -f /etc/calamares/settings.conf ]; then
  sed -i 's/^branding:.*/branding: volumeup/' /etc/calamares/settings.conf
fi
# Drop the stock Debian kernel if it was pulled in as a dependency
dpkg -l 'linux-image-*-amd64' 2>/dev/null | awk '/^ii/{print $2}' | xargs -r apt-get purge -y || true
update-initramfs -u -k all || true
EOF

write os/config/hooks/normal/0100-boot-branding.hook.binary 0755 <<'EOF'
#!/bin/sh
# Rebrand boot-menu text before the ISO is assembled (best effort; every edit is logged).
for f in boot/grub/*.cfg isolinux/*.cfg; do
  [ -f "$f" ] || continue
  sed -i -e 's/Debian GNU\/Linux/VolumeUp OS/g' -e 's/Debian/VolumeUp OS/g' -e 's/Live system/VolumeUp OS/g' "$f" \
    && echo "branded $f"
done
exit 0
EOF

# ---- system files baked into the image
write "$INC/etc/os-release" 0644 <<'EOF'
PRETTY_NAME="VolumeUp OS @VERSION@"
NAME="VolumeUp OS"
VERSION="@VERSION@"
VERSION_ID="@VERSION@"
ID=volumeup
ID_LIKE=debian
EOF
write "$INC/etc/issue" 0644 <<'EOF'
VolumeUp OS @VERSION@ \n \l

EOF
write "$INC/etc/sudoers.d/volumeup" 0440 <<'EOF'
# The kiosk user may run exactly these root helpers (the helpers validate their arguments).
volumeup ALL=(root) NOPASSWD: /usr/local/sbin/volumeup-recover-root, /usr/local/sbin/volumeup-update
# Installer (live session only is enforced by the UI); SETENV lets it reach the Wayland socket.
volumeup ALL=(root) NOPASSWD:SETENV: /usr/bin/calamares
EOF
write "$INC/etc/volumeup/player.conf" 0644 <<'EOF'
# Default music client: Sidra (Apple Music). Read by volumeup-supervisor. key=value, no quoting.
# Replace the client later by changing these three lines; nothing else in the OS references Sidra.
PLAYER_NAME=Sidra
PLAYER_BIN=sidra
PLAYER_MPRIS=org.mpris.MediaPlayer2.sidra
PLAYER_FLAGS=--ozone-platform=wayland --disk-cache-size=268435456 --js-flags=--max-old-space-size=768
CHECK_HOST=music.apple.com
EOF
write "$INC/etc/default/zramswap" 0644 <<'EOF'
ALGO=zstd
PERCENT=50
PRIORITY=100
EOF
write "$INC/etc/sysctl.d/90-volumeup.conf" 0644 <<'EOF'
vm.swappiness=100
vm.vfs_cache_pressure=80
EOF
write "$INC/etc/systemd/logind.conf.d/volumeup.conf" 0644 <<'EOF'
[Login]
HandlePowerKey=suspend
HandlePowerKeyLongPress=poweroff
EOF
write "$INC/etc/systemd/system/volumeup-hwdetect.service" 0644 <<'EOF'
[Unit]
Description=VolumeUp OS hardware detection
After=systemd-udevd.service
Before=volumeup-session.service

[Service]
Type=oneshot
RemainAfterExit=yes
Environment=PYTHONPATH=/usr/lib/volumeup/lib
ExecStart=/usr/bin/python3 -m vu_services.hwdetect

[Install]
WantedBy=multi-user.target
EOF
write "$INC/etc/systemd/system/volumeup-session.service" 0644 <<'EOF'
[Unit]
Description=VolumeUp OS kiosk session (Cage)
After=systemd-user-sessions.service plymouth-quit-wait.service systemd-logind.service volumeup-hwdetect.service
Conflicts=getty@tty1.service
Before=getty@tty1.service
ConditionPathExists=/dev/tty1

[Service]
User=volumeup
PAMName=login
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
TTYVTDisallocate=yes
StandardInput=tty-fail
StandardOutput=journal
StandardError=journal
UtmpIdentifier=tty1
UtmpMode=user
Environment=XDG_SESSION_TYPE=wayland
Environment=XDG_CURRENT_DESKTOP=VolumeUp
Environment=WLR_NO_HARDWARE_CURSORS=1
ExecStartPre=-/usr/bin/plymouth deactivate
ExecStart=/usr/bin/cage -d -s -- /usr/local/bin/volumeup-session
ExecStopPost=-/usr/bin/plymouth quit
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
write "$INC/usr/local/bin/volumeup-session" 0755 <<'EOF'
#!/bin/sh
# Runs inside Cage. Background helpers first, then the supervisor (which owns the music client).
export PYTHONPATH=/usr/lib/volumeup/lib${PYTHONPATH:+:$PYTHONPATH}
python3 -m vu_services.gestures &
python3 -m vu_services.keys &
exec python3 -m vu_services.supervisor
EOF
write "$INC/usr/local/bin/volumeup-shell" 0755 <<'EOF'
#!/bin/sh
export PYTHONPATH=/usr/lib/volumeup/lib${PYTHONPATH:+:$PYTHONPATH}
exec python3 -m vu_ui "$@"
EOF
write "$INC/usr/local/sbin/volumeup-update" 0755 <<'EOF'
#!/bin/sh
export PYTHONPATH=/usr/lib/volumeup/lib
exec python3 -m vu_services.updater "$@"
EOF

# ---- recovery helpers (installed by scripts/stage.sh)
write recovery/volumeup-recover 0755 <<'EOF'
#!/bin/sh
# User-level recovery actions. Root-only actions go through the whitelisted helper.
set -eu
case "${1:-}" in
  player)  pkill -x sidra || true ;;                # supervisor restarts it
  ui)      pkill -f 'vu_ui' || true ;;
  audio)   systemctl --user restart pipewire pipewire-pulse wireplumber ;;
  network|bluetooth|session|reboot|poweroff)
           exec sudo -n /usr/local/sbin/volumeup-recover-root "$1" ;;
  *) echo "usage: volumeup-recover {player|ui|audio|network|bluetooth|session|reboot|poweroff}" >&2; exit 2 ;;
esac
EOF
write recovery/volumeup-recover-root 0755 <<'EOF'
#!/bin/sh
# Root helper. Only whitelisted actions; no arbitrary arguments are ever passed to a shell.
set -eu
case "${1:-}" in
  network)   systemctl restart NetworkManager.service ;;
  bluetooth) systemctl restart bluetooth.service ;;
  session)   systemctl restart volumeup-session.service ;;
  reboot)    systemctl reboot ;;
  poweroff)  systemctl poweroff ;;
  *) echo "refused: unknown action" >&2; exit 2 ;;
esac
EOF

# ---- boot splash (Plymouth)
write "$INC/usr/share/plymouth/themes/volumeup/volumeup.plymouth" 0644 <<'EOF'
[Plymouth Theme]
Name=VolumeUp OS
Description=VolumeUp OS boot splash
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/volumeup
ScriptFile=/usr/share/plymouth/themes/volumeup/volumeup.script
EOF
write "$INC/usr/share/plymouth/themes/volumeup/volumeup.script" 0644 <<'EOF'
Window.SetBackgroundTopColor(0.043, 0.043, 0.047);
Window.SetBackgroundBottomColor(0.043, 0.043, 0.047);
logo.image = Image("logo.png");
logo.sprite = Sprite(logo.image);
logo.sprite.SetX(Window.GetWidth() / 2 - logo.image.GetWidth() / 2);
logo.sprite.SetY(Window.GetHeight() / 2 - logo.image.GetHeight() / 2);
frame = 0;
fun refresh() {
  frame++;
  logo.sprite.SetOpacity(0.78 + 0.22 * Math.Sin(frame / 18.0));
}
Plymouth.SetRefreshFunction(refresh);
EOF

# ---- installer branding (Calamares)
write "$INC/etc/calamares/branding/volumeup/branding.desc" 0644 <<'EOF'
---
componentName: volumeup
welcomeStyleCalamares: true
strings:
    productName:         VolumeUp OS
    shortProductName:    VolumeUp
    version:             "@VERSION@"
    shortVersion:        "@VERSION@"
    versionedName:       VolumeUp OS @VERSION@
    shortVersionedName:  VolumeUp @VERSION@
    bootloaderEntryName: VolumeUp OS
    productUrl:          ""
    supportUrl:          ""
    releaseNotesUrl:     ""
images:
    productLogo:         "logo.png"
    productIcon:         "logo.png"
    productWelcome:      "logo.png"
slideshow:               "show.qml"
style:
   sidebarBackground:    "#161618"
   sidebarText:          "#F2F2F3"
   sidebarTextSelect:    "#0B0B0C"
   sidebarTextHighlight: "#F2F2F3"
EOF
write "$INC/etc/calamares/branding/volumeup/show.qml" 0644 <<'EOF'
import QtQuick 2.0;
import calamares.slideshow 1.0;
Presentation {
    id: presentation
    Slide {
        Text {
            anchors.centerIn: parent
            text: "Installing VolumeUp OS"
            color: "#F2F2F3"
            font.pixelSize: 28
        }
    }
}
EOF

# ------------------------------------------------------------------ phase 3
echo "== phase 3: validating generated files"
bash "$ROOT/scripts/validate.sh" generated
echo "== setup complete"
