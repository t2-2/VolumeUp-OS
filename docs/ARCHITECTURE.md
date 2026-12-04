# Architecture
```
UEFI -> GRUB -> linux-surface kernel -> systemd -> Plymouth (volumeup theme)
  volumeup-hwdetect.service  -> /run/volumeup/hw.json
  volumeup-session.service   -> cage -d -s -- volumeup-session
       volumeup-session: gestures (touch edge swipe), keys (media/volume/brightness keys), supervisor
       supervisor: starts the music client (Sidra), restarts on crash with back-off, watches connectivity,
                   opens the VolumeUp shell in error/recovery mode
  volumeup-shell (GTK4): Now Playing | Wi-Fi | Bluetooth | Audio | Display | Power | System/Recovery | Updates
```
- **Compositor:** Cage, a single-application Wayland kiosk. The newest window is shown fullscreen; closing it returns to the previous one. That is how the shell overlays Sidra.
- **Music client contract:** only `/etc/volumeup/player.conf` (binary, flags, MPRIS name). Control surface = MPRIS over D-Bus (play/pause/next/previous/seek/metadata/art). Library, search, playlists and queue live in the client's own UI ("Open Library, Search and Queue" returns to it).
- **System control:** NetworkManager (`nmcli`), BlueZ (`bluetoothctl`), PipeWire (`wpctl`, `pw-dump`), `brightnessctl`, UPower and logind over D-Bus, power-profiles-daemon. Commands are executed as argument lists, never through a shell; Wi-Fi passwords go via stdin; Bluetooth MACs are validated.
- **Privilege:** the kiosk user runs unprivileged. sudo whitelist: `volumeup-recover-root` (fixed actions), `volumeup-update`, `calamares` (live only).
- **Hardware adaptation:** `hwdetect` records battery/backlight/touch/Bluetooth/Wi-Fi; the shell hides controls the machine does not have.
