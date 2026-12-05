#!/usr/bin/env bash
# Runs every check that does not need the physical device. Exit non-zero on any failure.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bash scripts/validate.sh all
for f in scripts/*.sh tests/*.sh recovery/volumeup-recover recovery/volumeup-recover-root os/auto/* \
         os/config/hooks/live/* os/config/hooks/normal/* os/config/includes.chroot/usr/local/bin/* os/config/includes.chroot/usr/local/sbin/*; do
  sh -n "$f" 2>/dev/null || bash -n "$f"
done
echo "shell syntax OK"
if command -v shellcheck >/dev/null; then
  shellcheck -S warning scripts/*.sh recovery/volumeup-recover recovery/volumeup-recover-root os/config/hooks/live/* \
    os/config/includes.chroot/usr/local/bin/* os/config/includes.chroot/usr/local/sbin/* && echo "shellcheck OK"
fi
PYTHONPATH=ui:settings:music:services python3 -m pytest -q tests
