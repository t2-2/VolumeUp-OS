# Build and validation report - 1.0.0-beta.1 (2026-12-05)

## Run in the authoring sandbox (actual results)
```
$ bash scripts/setup.sh   -> validation OK (64 checks, mode=generated)
$ bash tests/run.sh
shell syntax OK
shellcheck OK
................................................                         [100%]
48 passed in 0.80s
$ MIRROR=archive.ubuntu.com SUITE=noble SKIP_SURFACE=1 bash scripts/preflight.sh   (negative test of the failure mode)
  -> "FATAL: linux-image-surface not found in the linux-surface repository" ... "PREFLIGHT FAILED" (exit 1)
```
Also verified here: Sidra 1.3.3 .deb downloaded, SHA-512 matches latest-linux.yml, binary `/opt/Sidra/sidra`, `/usr/bin/sidra` via update-alternatives, dependencies listed (libgtk-3-0, libnss3, libxss1, ...); shell rendered in Hebrew/RTL and English under a virtual display (docs/screenshots/).
A bug found by these tests and fixed: generated scripts began with a blank line (shebang not on line 1).

## NOT done - cannot be claimed
| Item | Why | Next step |
|---|---|---|
| **ISO build** | live-build for Debian trixie cannot run in the sandbox (no Debian mirrors, no pkg.surfacelinux.com) | push; run workflow *Build VolumeUp OS ISO*; send `dist/preflight.log` + `os/build.log` if it fails |
| ISO checks (kernel, squashfs, Sidra, Hebrew locale/fonts, Surface kernel, firmware, Calamares, branding) | need the ISO; implemented in scripts/check-iso.sh | run automatically in CI |
| Sidra launching inside the image | needs the image + display | Live USB test |
| Installer, bootloader, boot into VolumeUp after install | need ISO + device | HARDWARE-CHECKLIST |
| All hardware items (touch, Wi-Fi, BT, audio, mic, graphics, buttons, battery, sleep) | need the Surface Go 2 | HARDWARE-CHECKLIST; Hardware screen in the shell reports detection |
| Performance numbers | need device | scripts/measure.sh |

## Recommendation
**Do not install over ChromeOS Flex yet.** First: CI build succeeds -> boot the Live USB -> pass the essential checklist items (touch, Wi-Fi, sound, Sidra sign-in) -> then follow docs/CHROMEOS-FLEX-REPLACEMENT.md.
