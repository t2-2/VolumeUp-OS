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
  "$INC/etc/NetworkManager/conf.d"
  "$INC/etc/default/grub.d"
  "$INC/etc/fonts"
  "$INC/etc/calamares/modules"
  "$INC/usr/share/volumeup"
  os/config/includes.chroot_before_packages/etc/apt/trusted.gpg.d
  os/config/packages.chroot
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

write os/auto/clean 0755 <<'EOF'
#!/bin/sh
set -e
lb clean noauto "${@}"
rm -f build.log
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
# Animated boot splash: logo fades in, nine equalizer bars ("volume up") dance under it and react to boot progress.
bgc = 0.043;
Window.SetBackgroundTopColor(bgc, bgc, 0.047);
Window.SetBackgroundBottomColor(bgc, bgc, 0.047);

sw = Window.GetWidth();
sh = Window.GetHeight();

logo.image = Image("logo.png");
k = Math.Min(1.0, (sw * 0.8) / logo.image.GetWidth());
k = Math.Min(k, (sh * 0.45) / logo.image.GetHeight());
if (k < 1.0)
  logo.image = logo.image.Scale(Math.Int(logo.image.GetWidth() * k), Math.Int(logo.image.GetHeight() * k));
lw = logo.image.GetWidth();
lh = logo.image.GetHeight();
logo.sprite = Sprite(logo.image);
logo.x = (sw - lw) / 2;
logo.y = sh * 0.5 - lh * 0.8;
logo.sprite.SetPosition(logo.x, logo.y, 10);
logo.sprite.SetOpacity(0);

bar.image = Image("bar.png");
NB = 9;
bw = Math.Int(lw * 0.035);
if (bw < 6) bw = 6;
gap = Math.Int(bw * 0.9);
total = NB * bw + (NB - 1) * gap;
bx0 = (sw - total) / 2;
maxH = Math.Int(lh * 0.55);
minH = Math.Int(bw * 1.3);
baseY = Math.Int(logo.y + lh + maxH + lh * 0.12);
for (i = 0; i < NB; i++) {
  bars[i].sprite = Sprite();
  bars[i].sprite.SetOpacity(0);
}

frame = 0;
progress = 0.0;

fun refresh() {
  frame++;
  t = frame / 50.0;
  fade = Math.Min(1.0, t / 0.9);
  logo.sprite.SetOpacity(fade);
  energy = 0.35 + 0.65 * Math.Min(1.0, progress);
  for (i = 0; i < NB; i++) {
    w1 = 0.5 + 0.5 * Math.Sin(t * 4.2 + i * 0.75);
    w2 = 0.5 + 0.5 * Math.Sin(t * 2.3 - i * 1.3);
    f = (0.6 * w1 + 0.4 * w2) * energy;
    h = Math.Int(minH + (maxH - minH) * f);
    bars[i].sprite.SetImage(bar.image.Scale(bw, h));
    bars[i].sprite.SetPosition(bx0 + i * (bw + gap), baseY - h, 5);
    bars[i].sprite.SetOpacity(fade);
  }
}
Plymouth.SetRefreshFunction(refresh);

fun on_progress(time, p) {
  progress = p;
}
Plymouth.SetBootProgressFunction(on_progress);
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

write os/auto/config 0755 <<'EOF'
#!/bin/sh
# VolumeUp OS - live-build configuration (Debian 13 "trixie", amd64, UEFI)
set -e
HE="live-config.locales=he_IL.UTF-8 live-config.keyboard-layouts=il,us live-config.keyboard-options=grp:alt_shift_toggle live-config.timezone=Asia/Jerusalem"
USER_OPTS="live-config.username=volumeup live-config.hostname=volumeup live-config.user-default-groups=audio,video,input,netdev,plugdev,bluetooth"
lb config noauto \
  --mode debian \
  --distribution trixie \
  --architectures amd64 \
  --archive-areas "main contrib non-free non-free-firmware" \
  --debootstrap-options "--include=ca-certificates,gnupg" \
  --debian-installer none \
  --binary-images iso-hybrid \
  --bootloaders grub-efi \
  --uefi-secure-boot disable \
  --apt-indices false \
  --apt-recommends false \
  --firmware-chroot false \
  --firmware-binary false \
  --memtest none \
  --iso-application "VolumeUp OS" \
  --iso-publisher "VolumeUp OS Project" \
  --iso-volume "VOLUMEUP" \
  --image-name "volumeup-os" \
  --bootappend-live "boot=live components quiet splash loglevel=0 vt.global_cursor_default=0 systemd.show_status=0 $USER_OPTS $HE" \
  --bootappend-live-failsafe "boot=live components nomodeset volumeup.safe=1 $USER_OPTS $HE" \
  "${@}"
EOF

write os/auto/build 0755 <<'EOF'
#!/bin/bash
# pipefail matters: without it `lb build | tee` would hide a failed build behind tee's exit status.
set -euo pipefail
lb build noauto "${@}" 2>&1 | tee build.log
EOF

write os/config/package-lists/volumeup.list.chroot 0644 <<'EOF'
# Base packages. EVERY name here is verified against Debian trixie by scripts/preflight.sh before the build.
# Kernel/firmware packages are resolved separately (volumeup-surface / volumeup-firmware lists, generated).
live-boot
live-config
live-config-systemd
systemd-sysv
systemd-timesyncd
sudo
ca-certificates
curl
jq
dbus-user-session
polkitd
util-linux
usbutils
pciutils
iw
rfkill
# localisation: Hebrew (default) + English
locales
tzdata
keyboard-configuration
console-setup
fonts-inter
fonts-noto-core
fonts-dejavu-core
adwaita-icon-theme
# kiosk: Cage (single-app Wayland compositor). No desktop environment.
cage
libgl1-mesa-dri
libegl1
libgbm1
libglx-mesa0
xkb-data
xdg-utils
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
# power / hardware
brightnessctl
upower
power-profiles-daemon
zram-tools
mokutil
# VolumeUp OS shell runtime
python3
python3-gi
gir1.2-gtk-4.0
python3-evdev
# installer (Calamares) and what the installed system needs to boot
calamares
calamares-settings-debian
qt6-wayland
grub-efi-amd64
grub-efi-amd64-bin
efibootmgr
dosfstools
e2fsprogs
parted
EOF

write os/config/hooks/live/0100-sidra.hook.chroot 0755 <<'EOF'
#!/bin/sh
# Sidra (current default music client) must be installed in the image. The .deb is downloaded and
# checksum-verified on the BUILD HOST by scripts/fetch-sidra.sh. This hook installs it if live-build
# has not already, then verifies it. Any failure here fails the build.
set -eu
installed() { dpkg -s sidra 2>/dev/null | grep -q '^Status: install ok installed'; }
if ! installed; then
  deb=$(ls /var/lib/volumeup/updates/Sidra-*-linux-amd64.deb 2>/dev/null | head -n1 || true)
  [ -n "$deb" ] || { echo "FATAL: no Sidra .deb available in the chroot" >&2; ls -la /var/lib/volumeup /root/packages 2>&1 || true; exit 1; }
  apt-get install -y --no-install-recommends "$deb"
fi
installed || { echo "FATAL: Sidra is not installed" >&2; exit 1; }
[ -x /opt/Sidra/sidra ] || { echo "FATAL: /opt/Sidra/sidra missing" >&2; exit 1; }
if ldd /opt/Sidra/sidra 2>&1 | grep -q 'not found'; then
  echo "FATAL: Sidra has unresolved shared libraries:" >&2; ldd /opt/Sidra/sidra | grep 'not found' >&2; exit 1
fi
rm -f /var/lib/volumeup/updates/Sidra-*.deb   # keep the image small; the updater downloads fresh packages
echo "Sidra OK: $(dpkg-query -W -f='${Version}' sidra)"
EOF

write os/config/hooks/live/0200-volumeup.hook.chroot 0755 <<'EOF'
#!/bin/sh
set -eu
# ---- Hebrew (default) and English locales
sed -i -e 's/^# *\(he_IL.UTF-8 UTF-8\)/\1/' -e 's/^# *\(en_US.UTF-8 UTF-8\)/\1/' /etc/locale.gen
grep -q '^he_IL.UTF-8 UTF-8' /etc/locale.gen || echo 'he_IL.UTF-8 UTF-8' >> /etc/locale.gen
grep -q '^en_US.UTF-8 UTF-8' /etc/locale.gen || echo 'en_US.UTF-8 UTF-8' >> /etc/locale.gen
locale-gen
update-locale LANG=he_IL.UTF-8 LANGUAGE=he:en
echo Asia/Jerusalem > /etc/timezone
ln -sf /usr/share/zoneinfo/Asia/Jerusalem /etc/localtime
fc-cache -f || true
# ---- boot splash (fatal if the theme was not copied: that would mean includes.chroot ran after hooks)
plymouth-set-default-theme volumeup
# ---- services
systemctl set-default multi-user.target
systemctl enable volumeup-hwdetect.service volumeup-session.service
systemctl enable NetworkManager.service bluetooth.service zramswap.service || true
for u in apt-daily.timer apt-daily-upgrade.timer man-db.timer e2scrub_all.timer fstrim.timer; do
  systemctl mask "$u" 2>/dev/null || true
done
chmod 0440 /etc/sudoers.d/volumeup
# ---- kernel selection. live-build's own step installed the stock Debian kernel (linux-image-amd64) so that its
# binary stage runs normally; here the linux-surface kernel REPLACES it, and gets "-amd64"-suffixed copies because
# live-build finds the kernel by that flavour suffix.
if dpkg -s linux-image-surface >/dev/null 2>&1; then
  SK=$(dpkg-query -W -f='${Depends}' linux-image-surface | tr ',' '\n' | sed -e 's/([^)]*)//g' -e 's/|.*//' -e 's/^ *//' -e 's/ *$//' | grep '^linux-image-' | head -n1)
  [ -n "$SK" ] || { echo "FATAL: cannot resolve the kernel package behind linux-image-surface" >&2; exit 1; }
  KV=$(dpkg -L "$SK" | sed -n 's|^/boot/vmlinuz-||p' | head -n1)
  [ -n "$KV" ] && [ -f "/boot/vmlinuz-$KV" ] || { echo "FATAL: kernel image of $SK not found in /boot" >&2; ls -la /boot >&2; exit 1; }
  echo "Surface kernel: $SK ($KV)"
  dpkg -l 'linux-image-*' | awk '/^ii/{print $2}' | grep -v -e "^$SK\$" -e '^linux-image-surface$' | xargs -r apt-get purge -y
  update-initramfs -c -k "$KV"
  case "$KV" in
    *-amd64) ;;
    *) cp "/boot/vmlinuz-$KV" "/boot/vmlinuz-$KV-amd64"; cp "/boot/initrd.img-$KV" "/boot/initrd.img-$KV-amd64" ;;
  esac
else
  [ -f /usr/share/volumeup/KERNEL_FALLBACK ] || { echo "FATAL: linux-image-surface is not installed and no fallback was requested" >&2; exit 1; }
  update-initramfs -c -k all
fi
ls -la /boot
EOF

write os/config/hooks/live/0300-surface-source.hook.chroot 0755 <<'EOF'
#!/bin/sh
# Keep the linux-surface apt source in the image (live + installed system) so kernel updates keep coming.
# Written last so earlier apt calls in the build do not see the source twice.
set -eu
if [ -s /etc/apt/trusted.gpg.d/linux-surface.gpg ] && dpkg -s linux-image-surface >/dev/null 2>&1; then
  echo "deb [arch=amd64] https://pkg.surfacelinux.com/debian release main" > /etc/apt/sources.list.d/linux-surface.list
fi
EOF

write "$INC/etc/sudoers.d/volumeup" 0440 <<'EOF'
# The kiosk user may run exactly these root helpers (each validates its arguments).
volumeup ALL=(root) NOPASSWD: /usr/local/sbin/volumeup-recover-root, /usr/local/sbin/volumeup-update, /usr/local/sbin/volumeup-config-root
# Installer. The UI only offers it in a Live session; SETENV lets it reach the Wayland socket and the language.
volumeup ALL=(root) NOPASSWD:SETENV: /usr/bin/calamares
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
Environment=LANG=he_IL.UTF-8
EnvironmentFile=-/etc/volumeup/session.env
ExecStartPre=-/usr/bin/plymouth deactivate
ExecStart=/usr/bin/cage -d -s -- /usr/local/bin/volumeup-session
ExecStopPost=-/usr/bin/plymouth quit
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF

write "$INC/etc/volumeup/session.env" 0644 <<'EOF'
LANG=he_IL.UTF-8
LANGUAGE=he:en
XKB_DEFAULT_LAYOUT=il,us
XKB_DEFAULT_OPTIONS=grp:alt_shift_toggle
EOF

write "$INC/etc/default/keyboard" 0644 <<'EOF'
XKBMODEL="pc105"
XKBLAYOUT="il,us"
XKBVARIANT=""
XKBOPTIONS="grp:alt_shift_toggle"
BACKSPACE="guess"
EOF

write "$INC/etc/NetworkManager/conf.d/10-volumeup.conf" 0644 <<'EOF'
# Wi-Fi power saving off: avoids dropouts on Marvell/Atheros chips common in Surface devices (unverified on hardware).
[connection]
wifi.powersave = 2
EOF

write "$INC/etc/default/grub.d/volumeup.cfg" 0644 <<'EOF'
GRUB_DISTRIBUTOR="VolumeUp OS"
GRUB_TIMEOUT=2
GRUB_BACKGROUND="/usr/share/volumeup/branding/grub-bg.png"
GRUB_GFXMODE=auto
GRUB_GFXPAYLOAD_LINUX=keep
GRUB_CMDLINE_LINUX_DEFAULT="quiet splash loglevel=0 vt.global_cursor_default=0 systemd.show_status=0"
EOF

write "$INC/etc/fonts/local.conf" 0644 <<'EOF'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <alias><family>sans-serif</family>
    <prefer><family>Inter</family><family>Noto Sans Hebrew</family><family>Noto Sans</family><family>DejaVu Sans</family></prefer>
  </alias>
</fontconfig>
EOF

write "$INC/usr/share/volumeup/tested-hardware.json" 0644 <<'EOF'
{"tested": [], "note": "Only items verified on a physical device by a person are listed here. Empty = nothing verified yet."}
EOF

write "$INC/usr/local/sbin/volumeup-config-root" 0755 <<'EOF'
#!/bin/sh
# Root helper: language and time zone. Whitelisted actions and validated arguments only.
set -eu
refuse() { echo "refused" >&2; exit 2; }
case "${1:-}" in
  language)
    case "${2:-}" in
      he) lang=he_IL.UTF-8; langs=he:en; layout=il,us ;;
      en) lang=en_US.UTF-8; langs=en;    layout=us,il ;;
      *) refuse ;;
    esac
    printf 'LANG=%s\nLANGUAGE=%s\nXKB_DEFAULT_LAYOUT=%s\nXKB_DEFAULT_OPTIONS=grp:alt_shift_toggle\n' "$lang" "$langs" "$layout" > /etc/volumeup/session.env.tmp
    mv /etc/volumeup/session.env.tmp /etc/volumeup/session.env
    update-locale LANG="$lang" LANGUAGE="$langs"
    systemctl restart volumeup-session.service ;;
  timezone)
    tz="${2:-}"
    printf '%s' "$tz" | grep -Eq '^[A-Za-z_]+(/[A-Za-z0-9_+-]+){1,2}$' || refuse
    [ -f "/usr/share/zoneinfo/$tz" ] || refuse
    timedatectl set-timezone "$tz" ;;
  *) refuse ;;
esac
EOF

write "$INC/usr/local/sbin/volumeup-install-guard" 0755 <<'EOF'
#!/bin/sh
# First step of the installer's exec sequence: abort BEFORE any disk is touched unless the user confirmed
# the erase on the VolumeUp installer screen within the last hour.
if find /run/user -maxdepth 2 -name volumeup-install-confirmed -mmin -60 2>/dev/null | grep -q .; then
  exit 0
fi
echo "Disk erase was not confirmed on the VolumeUp installer screen. Aborting before any change." >&2
exit 1
EOF

write "$INC/usr/local/sbin/volumeup-postinstall" 0755 <<'EOF'
#!/bin/sh
# Runs inside the TARGET system (Calamares shellprocess, chroot). Makes the installed system boot straight
# into VolumeUp OS: creates the unprivileged kiosk user, enables services, mirrors the chosen language.
set -eu
groups=""
for g in audio video input netdev plugdev bluetooth; do getent group "$g" >/dev/null && groups="$groups,$g"; done
groups=${groups#,}
id volumeup >/dev/null 2>&1 || useradd -m -s /bin/bash -G "$groups" -c "VolumeUp OS kiosk" volumeup
passwd -l volumeup >/dev/null 2>&1 || true
systemctl enable volumeup-hwdetect.service volumeup-session.service NetworkManager.service bluetooth.service || true
systemctl set-default multi-user.target
lang=he_IL.UTF-8
[ -f /etc/default/locale ] && . /etc/default/locale 2>/dev/null || true
lang=${LANG:-$lang}
case "$lang" in
  he*) printf 'LANG=%s\nLANGUAGE=he:en\nXKB_DEFAULT_LAYOUT=il,us\nXKB_DEFAULT_OPTIONS=grp:alt_shift_toggle\n' "$lang" > /etc/volumeup/session.env ;;
  *)   printf 'LANG=%s\nLANGUAGE=en\nXKB_DEFAULT_LAYOUT=us,il\nXKB_DEFAULT_OPTIONS=grp:alt_shift_toggle\n' "$lang" > /etc/volumeup/session.env ;;
esac
# the installed system is not a live system
DEBIAN_FRONTEND=noninteractive apt-get -y purge live-boot live-boot-initramfs-tools live-config live-config-systemd 2>/dev/null || true
exit 0
EOF

write "$INC/etc/calamares/settings.conf" 0644 <<'EOF'
---
# VolumeUp OS installer sequence. prompt-install shows Calamares' own confirmation before any disk change;
# the guard step additionally requires the VolumeUp "erase disk" confirmation.
modules-search: [ local ]
instances:
- id: guard
  module: shellprocess
  config: shellprocess_guard.conf
- id: postinstall
  module: shellprocess
  config: shellprocess_postinstall.conf
- id: efifallback
  module: shellprocess
  config: shellprocess_efifallback.conf
sequence:
- show:
  - welcome
  - locale
  - keyboard
  - partition
  - users
  - summary
- exec:
  - shellprocess@guard
  - partition
  - mount
  - unpackfs
  - machineid
  - fstab
  - locale
  - keyboard
  - localecfg
  - users
  - networkcfg
  - hwclock
  - services-systemd
  - shellprocess@postinstall
  - initramfs
  - grubcfg
  - bootloader
  - shellprocess@efifallback
  - umount
- show:
  - finished
branding: volumeup
prompt-install: true
dont-chroot: false
oem-setup: false
disable-cancel: false
disable-cancel-during-exec: true
quit-at-end: false
EOF

write "$INC/etc/calamares/modules/partition.conf" 0644 <<'EOF'
---
efiSystemPartition: "/boot/efi"
efiSystemPartitionSize: 512M
efiSystemPartitionName: EFI
userSwapChoices: [ none ]
initialSwapChoice: none
drawNestedPartitions: false
alwaysShowPartitionLabels: true
allowManualPartitioning: true
initialPartitioningChoice: none
defaultPartitionTableType: gpt
defaultFileSystemType: "ext4"
availableFileSystemTypes: [ "ext4" ]
enableLuksAutomatedPartitioning: false
requiredStorage: 8.0
EOF

write "$INC/etc/calamares/modules/unpackfs.conf" 0644 <<'EOF'
---
unpack:
    - source: "/run/live/medium/live/filesystem.squashfs"
      sourcefs: "squashfs"
      destination: ""
EOF

write "$INC/etc/calamares/modules/shellprocess_guard.conf" 0644 <<'EOF'
---
dontChroot: true
timeout: 20
script:
    - "/usr/local/sbin/volumeup-install-guard"
EOF

write "$INC/etc/calamares/modules/shellprocess_postinstall.conf" 0644 <<'EOF'
---
dontChroot: false
timeout: 120
script:
    - "/usr/local/sbin/volumeup-postinstall"
EOF

write "$INC/etc/calamares/modules/shellprocess_efifallback.conf" 0644 <<'EOF'
---
# Also install GRUB to the UEFI fallback path (EFI/BOOT/BOOTX64.EFI): Surface firmware can forget NVRAM boot entries.
dontChroot: false
timeout: 120
script:
    - "grub-install --target=x86_64-efi --efi-directory=/boot/efi --removable --no-nvram"
EOF

# ------------------------------------------------------------------ phase 3
echo "== phase 3: validating generated files"
bash "$ROOT/scripts/validate.sh" generated
echo "== setup complete"
