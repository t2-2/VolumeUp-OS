# Live USB and installation
Get the ISO and `.sha256` from the CI run artifacts, then verify: `sha256sum -c volumeup-os-*.iso.sha256`.
## Live USB (default; does not touch the internal drive)
1. Write the ISO to a USB stick (>= 4 GB): `sudo dd if=volumeup-os-*.iso of=/dev/sdX bs=4M status=progress conv=fsync` (**double-check `/dev/sdX` is the USB stick**), or use balenaEtcher.
2. Surface Go 2: power off, hold Volume-Down, press Power, release at the logo. In UEFI settings turn Secure Boot off if the stick does not start.
3. Boot the stick. VolumeUp OS starts the music client full screen. Swipe down from the top edge to open the shell: Wi-Fi, Bluetooth, Audio, System.
4. Sign in to Apple Music in Sidra.
## Install to disk (optional, after you have tested the Live USB)
System > "Install VolumeUp OS to this computer...". The installer shows a partitioning step and asks for confirmation before changing the disk. Nothing is erased without that confirmation.

For replacing ChromeOS Flex see `docs/CHROMEOS-FLEX-REPLACEMENT.md`.
