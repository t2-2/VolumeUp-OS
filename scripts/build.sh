#!/usr/bin/env bash
# Reproducible ISO build. Must run on Debian (trixie) as root with live-build installed (see CI workflow).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
bash scripts/setup.sh
bash scripts/prepare.sh
bash scripts/stage.sh
cd os
sh auto/config
sh auto/build
cd "$ROOT"
mkdir -p dist
ISO="$(ls os/*.iso | head -n1)"
VERSION="$(tr -d '[:space:]' < VERSION)"
OUT="dist/volumeup-os-${VERSION}-amd64.iso"
mv "$ISO" "$OUT"
( cd dist && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" )
cat "$OUT.sha256"
