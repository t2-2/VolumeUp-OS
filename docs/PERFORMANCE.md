# Performance report
**No measurements exist yet.** Values are filled only from real runs of `scripts/measure.sh` on hardware.
| Metric | Target | Measured |
|---|---|---|
| Boot time (kernel+userspace) | as low as possible | not measured |
| Time to music interface | | not measured |
| Playlist open (already loaded) | < 1 s goal | not measured |
| RAM idle / during playback | | not measured |
| CPU during playback | | not measured |
| Touch response | | not measured |
| Network recovery time | supervisor logs "network recovered after Ns" | not measured |
Design measures (implemented, effect unmeasured): zram, capped Chromium cache and V8 heap, timers masked, single Wayland client.
