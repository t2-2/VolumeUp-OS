# VolumeUp OS

A standalone, Debian-based Linux distribution that boots straight into a music experience (touch- and keyboard-friendly kiosk, no desktop environment). First development device: Microsoft Surface Go 2. Designed to run on other compatible x86_64 UEFI computers (see `docs/HARDWARE-COMPATIBILITY.md`).

Current default music client: **Sidra** (Apple Music). A separate future app, *VolumeUp Music*, is on the roadmap only (`docs/ROADMAP.md`) - it is not part of this release.

## Status (honest)
| Area | State |
|---|---|
| Source, build scripts, CI workflow | Implemented |
| Unit/config tests (parsers, policies, cache, branding, setup) | Implemented, run in CI and locally |
| ISO build | **Not yet produced** - build pipeline fixed (see `docs/BUILD-FAILURE-ANALYSIS.md`); needs a CI run |
| Boot, touch, Wi-Fi, Bluetooth, audio, Apple Music login/DRM on real hardware | **Untested** - checklist in `docs/HARDWARE-CHECKLIST.md` |

## Build
Push to GitHub and run the *Build VolumeUp OS ISO* workflow, or on a Debian 13 machine as root:
`apt install live-build debootstrap xorriso squashfs-tools python3 python3-pil && bash scripts/build.sh`
Output: `dist/volumeup-os-<version>-amd64.iso` + `.sha256` (Beta: `1.0.0-beta.1`). Language: Hebrew (RTL) by default, English selectable (`docs/HEBREW.md`). Replacing ChromeOS Flex: `docs/CHROMEOS-FLEX-REPLACEMENT.md`.

## Layout
`os/` live-build tree - `boot/` boot notes - `branding/` artwork generator - `ui/` shell - `music/` player integration (MPRIS, cache) - `settings/` system backends - `services/` supervisor, gestures, keys, hardware detection, updater - `installer/` Calamares notes - `recovery/` recovery tools - `scripts/` setup/build - `tests/` - `docs/`

`bash scripts/setup.sh` (re)creates all directories and generated configuration and validates them; it is safe to re-run. `bash tests/run.sh` runs every check that does not need the device.
