# Replacing ChromeOS Flex on a Surface Go 2 (Beta)
**This erases the internal drive, including ChromeOS Flex and everything on it.** Back up first. Nothing in VolumeUp OS erases a disk automatically: the Live USB is read-only toward the internal drive, and the installer needs two explicit confirmations.

## Before you install: test as Live USB (recommended, nothing is changed)
1. Get `volumeup-os-1.0.0-beta.1-amd64.iso` and its `.sha256` from the CI run; `sha256sum -c` it.
2. Write it to a USB stick (balenaEtcher, or `dd`; double-check the target device).
3. Surface Go 2: power off, hold **Volume-Down**, press Power, release at the logo. In UEFI (Volume-Up + Power) set **Secure Boot: Disabled** (this Beta's GRUB is unsigned) and boot from USB.
4. Walk through `docs/HARDWARE-CHECKLIST.md` (touch, Wi-Fi, Bluetooth, sound, battery, sleep, Sidra). **Only continue if the essentials work.**

## Install (erases the disk)
1. In the shell choose **התקנה / Install**. Read the warning, choose the internal disk (the USB stick is never offered), type its name (e.g. `mmcblk0`) and press **Erase disk and install VolumeUp OS**.
2. The Calamares installer opens in Hebrew. Choose **Erase disk** and the *same* disk, create the user, and confirm the final prompt. If the VolumeUp confirmation was not given, a guard step aborts before any change.
3. Reboot, remove the USB. The system boots through the VolumeUp splash straight into Sidra.

## If something goes wrong
- No boot after install: boot the USB again, open System > Recovery, or reinstall. To return to ChromeOS Flex use Google's Chromebook Recovery Utility to create a Flex USB.
- Disk layout created by the installer: GPT, 512 MB EFI partition (`/boot/efi`), ext4 root, no swap partition (zram). GRUB is installed to NVRAM and to the UEFI fallback path.
**Status:** installer configuration written and unit-tested for safety (guard, no automatic erase); **never run end-to-end yet**. Treat the first install as an experiment.
