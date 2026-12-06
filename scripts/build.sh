#!/usr/bin/env bash
# Reproducible ISO build. Must run on Debian 13 (trixie) amd64 as root with live-build installed (see scripts/ci-build.sh).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
bash scripts/setup.sh
bash scripts/prepare.sh
bash scripts/fetch-sidra.sh
bash scripts/preflight.sh
bash scripts/stage.sh
( cd os && sh auto/config && bash auto/build )
mkdir -p dist
# The kernel and initrd must be in the image tree before the ISO is trusted: fail with diagnostics otherwise.
if ! ls os/binary/live/vmlinuz* >/dev/null 2>&1 || ! ls os/binary/live/initrd* >/dev/null 2>&1; then
  echo "ERROR: no kernel/initrd in os/binary/live" >&2
  echo "--- os/binary/live ---" >&2; ls -la os/binary/live >&2 || true
  echo "--- os/chroot/boot ---" >&2; ls -la os/chroot/boot >&2 || true
  grep -n -i -E 'kernel|vmlinuz|initrd|linux-image' os/build.log | tail -n 40 >&2 || true
  exit 1
fi
ls -la os/binary/live
# Find the ISO wherever live-build put it; it must exist and be non-empty.
mapfile -t ISOS < <(find os -maxdepth 2 -name '*.iso' -size +1M | sort)
if [ ${#ISOS[@]} -eq 0 ]; then
  echo "ERROR: live-build finished but produced no ISO (>1 MB). Files in os/:" >&2
  ls -la os >&2; echo "--- tail of build.log ---" >&2; tail -n 60 os/build.log >&2; exit 1
fi
VERSION="$(tr -d '[:space:]' < VERSION)"
OUT="dist/volumeup-os-${VERSION}-amd64.iso"
mv "${ISOS[0]}" "$OUT"
[ -s "$OUT" ] || { echo "ERROR: $OUT is empty" >&2; exit 1; }
( cd dist && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" && sha256sum -c "$(basename "$OUT").sha256" )
ls -la dist
