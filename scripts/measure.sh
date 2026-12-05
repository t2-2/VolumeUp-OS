#!/usr/bin/env bash
# Run ON the device after boot and playback has started. Prints raw numbers; paste them into docs/PERFORMANCE.md.
set -u
echo "== boot";            systemd-analyze 2>&1 | head -n 3
echo "== critical chain";  systemd-analyze critical-chain volumeup-session.service 2>&1 | head -n 15
echo "== memory (MiB)";    free -m
echo "== top RSS";         ps -eo rss,comm --sort=-rss | head -n 8
echo "== CPU 10s (idle%)"; top -b -n 2 -d 5 | grep -m2 'Cpu(s)' | tail -n 1
echo "== network recovery"; journalctl -t volumeup-supervisor -o cat 2>/dev/null | grep -i recovered || echo "(none logged)"
