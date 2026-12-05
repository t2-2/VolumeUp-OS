# Drivers, firmware and hardware support (Surface Go 2 first)
Packages are resolved per build by `scripts/preflight.sh` (see `dist/package-resolution.txt` in the CI artifacts). Nothing here is claimed as working until it is recorded as **tested** in `docs/HARDWARE-COMPATIBILITY.md`.

| Need | Provided by | Status |
|---|---|---|
| Touch / multitouch | `linux-image-surface` + `iptsd` (+ `libwacom-surface`, optional) | included if resolved; **untested** |
| Wi-Fi | kernel drivers + `firmware-iwlwifi`, `firmware-atheros`, `firmware-misc-nonfree` (Marvell mwifiex), `firmware-realtek`, `firmware-brcm80211`; NetworkManager Wi-Fi power-save disabled | **untested**; exact Go 2 chip not verified by me |
| Bluetooth | BlueZ + same firmware packages | **untested** |
| Speakers, headphones, microphone | kernel + `firmware-sof-signed`, `firmware-intel-sound` (if present) + PipeWire/WirePlumber | **untested** |
| Intel graphics | i915 + `firmware-intel-graphics`, `intel-microcode`, Mesa | **untested** |
| Brightness / volume buttons | `brightnessctl`; evdev key service (`volumeup-keys`) | **untested**; possible double handling with Sidra to check |
| Battery, charging | UPower | **untested** |
| Sleep/resume | kernel (s2idle on Surface); power key = suspend | **untested** |
| Keyboard/mouse/USB | standard kernel | **untested** |
| Resolution/scaling | native mode from DRM; no fractional scaling under Cage | **untested** |
| Other computers | linux-surface kernel is mainline-based; firmware set covers common Intel/Atheros/Realtek/Broadcom | expected-compatible, untested |

**Detect and report:** at boot `volumeup-hwdetect` writes `/run/volumeup/hw-report.json` (presence, bound driver, firmware files the kernel failed to load, per category). View it in *Hardware* in the shell, or run `python3 -m vu_services.hwdetect --report`. Statuses: *tested* (listed in `tested-hardware.json` by a person) / *detected, untested* / *driver or firmware missing* / *not detected*. *Unsupported* is only ever a documentation decision.
