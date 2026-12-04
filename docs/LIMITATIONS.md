# Known limitations (implemented vs. not)
- **Library/search/playlists/queue UI** is Sidra's (Apple's web UI). The VolumeUp shell controls playback via MPRIS only; there is no MPRIS queue.
- **Shuffle/Repeat/seek** depend on Sidra's MPRIS implementation; unverified. The shell reports an error rather than pretending.
- **Our local cache** covers album art and small metadata. Library/playlist caching is Chromium's HTTP cache inside Sidra, which we only size-limit.
- **Runtime rotation** is not available under Cage; **on-screen keyboard** exists only in the shell (Wi-Fi password), not inside Sidra - use a keyboard for Apple ID sign-in on first run, or a Bluetooth/USB keyboard.
- No downloads, no lossless claims, no DRM bypass. Lossless on Linux is not claimed (Sidra lists lossless for macOS/Windows).
- Live USB changes (updates, Wi-Fi/Apple sign-in) are not persistent.
- Secure Boot, BIOS boot, non-amd64: unsupported.
- First CI build may need adjustments to live-build options (`--linux-packages none`, bootloader template names); this is unverified because Debian's live-build could not be run in the authoring sandbox.
- Keyboard-only users: the shell cannot be opened by a shortcut yet (touch gesture only); VT switching (Ctrl+Alt+F2) gives a text login as user `volumeup`.
