# Hardware compatibility report
Nothing has been booted on hardware yet. Status vocabulary: **Tested** (verified on the device by a person, with date) - **Expected-compatible** (standard hardware/drivers, unverified) - **Unsupported** (known not to work).

| Device / class | Status | Notes |
|---|---|---|
| Microsoft Surface Go 2 | Expected-compatible (primary target, **not yet tested**) | linux-surface kernel, iptsd for touch. Wi-Fi chip firmware inclusion unverified. |
| Other Surface models | Expected-compatible | same kernel; untested |
| Generic x86_64 UEFI laptops/mini-PCs (Intel/AMD, Wi-Fi supported by firmware-iwlwifi/atheros/misc-nonfree) | Expected-compatible | Realtek/Broadcom Wi-Fi firmware is not included |
| BIOS-only (legacy) machines | Unsupported | ISO is UEFI only |
| Machines requiring Secure Boot enabled | Unsupported (this milestone) | |
| ARM devices | Unsupported | amd64 only |
Per-component driver/firmware expectations: `docs/DRIVERS.md`. On a running system: `python3 -m vu_services.hwdetect --report`.
Update this table only from real test results (`docs/HARDWARE-CHECKLIST.md`).
