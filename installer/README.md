# Installer
Calamares with VolumeUp OS branding (`os/config/includes.chroot/etc/calamares/branding/volumeup`). It is started from System > "Install VolumeUp OS to this computer..." (only shown in a Live session). Calamares presents the partitioning step and requires explicit confirmation before any disk is modified; VolumeUp OS code never partitions or wipes a disk itself.
Status: configuration written; **not yet tested** (needs the built ISO). Partition/user/bootloader modules come from `calamares-settings-debian` - review them against our requirements after the first ISO boots.
