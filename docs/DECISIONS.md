# Technical decisions
1. **Debian 13 (trixie) minimal via live-build.** Buildroot: Electron/Widevine/linux-surface integration is impractical. NixOS: heavy builds, small payoff here. Debian: official `live-build`, glibc, apt for updates.
2. **Cage kiosk, no desktop environment** (as required). Consequence: no runtime screen rotation, no built-in on-screen keyboard - the shell ships its own OSK for password entry; rotation relies on the kernel's panel-orientation quirk.
3. **Sidra as the default client.** Wraps music.apple.com in CastLabs Electron (Widevine on Linux), Wayland+X11, MPRIS, BlueOak-1.0.0 licence. Installed from the official GitHub release at build time with SHA-256 verification; the build fails if verification fails.
4. **linux-surface kernel for 1.0.** Needed for Surface Go 2 touch. Other hardware: expected-compatible, untested; a generic-kernel variant is a roadmap item.
5. **UEFI only, Secure Boot off** for this Beta (our GRUB image is unsigned; linux-surface kernels themselves are pre-signed).
6. **Updates:** Sidra updater with verified download and rollback now; OS updates through apt on installed systems. Live USB changes are RAM-only.
7. **Memory:** zram (zstd, 50%), Chromium cache capped at 256 MB, V8 heap capped, no timers/daemons beyond the essentials.
