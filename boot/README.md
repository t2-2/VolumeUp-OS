# Boot
UEFI only (GRUB via live-build `--bootloaders grub-efi`). Kernel parameters are set in `os/auto/config`:
`quiet splash loglevel=0 vt.global_cursor_default=0 systemd.show_status=0` for a silent branded boot (Plymouth theme `volumeup`).
Failsafe entry adds `nomodeset volumeup.safe=1`: the music client is not started and the System screen opens (Safe Boot).
Menu text is rebranded by `os/config/hooks/normal/0100-boot-branding.hook.binary` (best effort; verify on the first CI ISO).
Secure Boot: not supported in this milestone (kernel from linux-surface is not signed for Debian shim). Disable Secure Boot in firmware to boot the ISO.
