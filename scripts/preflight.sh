#!/usr/bin/env bash
# Verifies, BEFORE the long build, that every package we ask for exists for the target release and that the
# whole set is installable. Writes the resolved kernel/firmware package lists. Uses an isolated apt state, so
# it never touches the host's apt configuration.
#   MIRROR/SUITE/COMPONENTS  override the target (defaults: Debian trixie)
#   SKIP_SURFACE=1           do not add the linux-surface repo (used only to test this script off-CI)
#   VOLUMEUP_ALLOW_GENERIC_KERNEL=1   documented fallback: use Debian's linux-image-amd64 if linux-image-surface is unavailable
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MIRROR="${MIRROR:-http://deb.debian.org/debian}"; SUITE="${SUITE:-trixie}"
COMPONENTS="${COMPONENTS:-main contrib non-free non-free-firmware}"
mkdir -p dist; LOG=dist/preflight.log
exec > >(tee "$LOG") 2>&1

echo "== environment"; . /etc/os-release; echo "host: $PRETTY_NAME | arch: $(dpkg --print-architecture) | target: $SUITE amd64"
W="$(mktemp -d)"; mkdir -p "$W/lists/partial" "$W/cache/archives/partial" "$W/trusted" "$W/etc"
cp /usr/share/keyrings/*archive-keyring*.gpg "$W/trusted/" 2>/dev/null || true
echo "deb [arch=amd64] $MIRROR $SUITE $COMPONENTS" > "$W/etc/sources.list"
if [ "${SKIP_SURFACE:-0}" != 1 ]; then
  [ -s os/config/archives/surface.key.chroot ] || { echo "run scripts/prepare.sh first" >&2; exit 1; }
  cp os/config/archives/surface.key.chroot "$W/trusted/linux-surface.gpg"
  echo "deb [arch=amd64] https://pkg.surfacelinux.com/debian release main" >> "$W/etc/sources.list"
fi
APT=(-o Dir::Etc::sourcelist="$W/etc/sources.list" -o Dir::Etc::sourceparts=/dev/null -o Dir::State::lists="$W/lists"
     -o Dir::Cache="$W/cache" -o Dir::Etc::trustedparts="$W/trusted" -o Dir::Etc::trusted=/dev/null
     -o Debug::NoLocking=1 -o APT::Architecture=amd64 -o Acquire::Retries=3)
echo "== sources used"; cat "$W/etc/sources.list"
echo "== apt-get update"
apt-get "${APT[@]}" update 2>&1 | tail -n 15
cand() { apt-cache "${APT[@]}" policy "$1" 2>/dev/null | awk '/Candidate:/ {print $2}'; }
origin() { apt-cache "${APT[@]}" policy "$1" 2>/dev/null | awk '/\*\*\*|Candidate/ {c=1} c && /https?:/ {print $2; exit}'; }
have_pkg() { local c; c="$(cand "$1")"; [ -n "$c" ] && [ "$c" != "(none)" ]; }

fail=0
echo; echo "== base package list (must all exist)"
mapfile -t BASE < <(grep -vE '^\s*(#|$)' os/config/package-lists/volumeup.list.chroot)
missing=()
for p in "${BASE[@]}"; do
  if have_pkg "$p"; then :; else missing+=("$p"); fi
done
if [ ${#missing[@]} -gt 0 ]; then echo "MISSING in $SUITE: ${missing[*]}"; fail=1; else echo "all ${#BASE[@]} base packages found"; fi

echo; echo "== linux-surface packages"
KERNEL_LIST=os/config/package-lists/volumeup-surface.list.chroot
: > "$KERNEL_LIST"; : > dist/package-resolution.txt
note() { printf '%s\n' "$*" | tee -a dist/package-resolution.txt; }
if have_pkg linux-image-surface; then
  note "linux-image-surface  $(cand linux-image-surface)  from $(origin linux-image-surface)"
  echo linux-image-surface >> "$KERNEL_LIST"
elif [ "${VOLUMEUP_ALLOW_GENERIC_KERNEL:-0}" = 1 ]; then
  note "FALLBACK: linux-image-surface unavailable -> linux-image-amd64 (Surface touchscreen will NOT work; see docs/BUILD-FAILURE-ANALYSIS.md)"
  echo linux-image-amd64 >> "$KERNEL_LIST"
  mkdir -p os/config/includes.chroot/usr/share/volumeup; echo "generic-kernel-fallback" > os/config/includes.chroot/usr/share/volumeup/KERNEL_FALLBACK
else
  note "FATAL: linux-image-surface not found in the linux-surface repository."
  note "  Check: repository reachable? key valid? suite 'release' offers amd64? (see the apt-get update output above)"
  note "  Documented fallback (touchscreen lost): rerun with VOLUMEUP_ALLOW_GENERIC_KERNEL=1"
  fail=1
fi
if have_pkg iptsd; then note "iptsd  $(cand iptsd)  from $(origin iptsd)"; echo iptsd >> "$KERNEL_LIST"
else note "iptsd NOT available (touchscreen daemon): required for Surface touch"; [ "${VOLUMEUP_ALLOW_GENERIC_KERNEL:-0}" = 1 ] || fail=1; fi
for opt in libwacom-surface linux-surface-secureboot-mok; do
  if have_pkg "$opt"; then note "$opt  $(cand "$opt")  (optional, included)"; echo "$opt" >> "$KERNEL_LIST"
  else note "$opt not available (optional, skipped)"; fi
done
note "linux-headers-surface: intentionally not installed (only needed for DKMS modules; keeps the image small)"

echo; echo "== firmware packages (each included only if it exists for $SUITE)"
FW_LIST=os/config/package-lists/volumeup-firmware.list.chroot; : > "$FW_LIST"
for fw in firmware-iwlwifi firmware-atheros firmware-realtek firmware-brcm80211 firmware-misc-nonfree firmware-intel-graphics \
          firmware-intel-misc firmware-intel-sound firmware-sof-signed intel-microcode amd64-microcode; do
  if have_pkg "$fw"; then note "$fw  $(cand "$fw")"; echo "$fw" >> "$FW_LIST"; else note "$fw not available in $SUITE (skipped)"; fi
done

echo; echo "== dependency simulation of the full package set"
ARGS=("${BASE[@]}"); while read -r l; do [ -n "$l" ] && ARGS+=("$l"); done < <(cat "$KERNEL_LIST" "$FW_LIST")
if [ $fail -eq 0 ]; then
  if apt-get "${APT[@]}" -s install --no-install-recommends "${ARGS[@]}" > "$W/sim.txt" 2>&1; then
    echo "OK: $(grep -c '^Inst ' "$W/sim.txt") packages would be installed, no conflicts"
  else tail -n 25 "$W/sim.txt"; echo "FATAL: the package set is not installable"; fail=1; fi
  deb="$(ls os/config/packages.chroot/Sidra-*-linux-amd64.deb 2>/dev/null | head -n1 || true)"
  if [ -n "$deb" ]; then
    if apt-get "${APT[@]}" -s install --no-install-recommends "${ARGS[@]}" "./$deb" > "$W/sim2.txt" 2>&1; then
      echo "OK: Sidra's dependencies resolve on $SUITE"
    else tail -n 25 "$W/sim2.txt"; echo "FATAL: Sidra dependencies cannot be satisfied"; fail=1; fi
  fi
fi
rm -rf "$W"
[ $fail -eq 0 ] && echo "PREFLIGHT PASSED" || { echo "PREFLIGHT FAILED"; exit 1; }
