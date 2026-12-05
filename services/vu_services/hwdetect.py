"""Hardware detection at boot -> /run/volumeup/hw.json. The UI uses it to hide controls the machine lacks
(battery, backlight, touch, Bluetooth, Wi-Fi), so the same image degrades sensibly on other computers."""
import glob
import json
import os


def _read(path, default=""):
    try:
        return open(path).read().strip()
    except OSError:
        return default


def parse_input_devices(text):
    """Return True if /proc/bus/input/devices lists a touchscreen (not a touchpad)."""
    for block in text.split("\n\n"):
        for line in block.splitlines():
            if line.startswith("N: Name="):
                n = line.lower()
                if "touch" in n and "touchpad" not in n and "trackpad" not in n:
                    return True
    return False


def detect(sysfs="/sys", proc="/proc"):
    vendor = _read(f"{sysfs}/class/dmi/id/sys_vendor", "unknown")
    product = _read(f"{sysfs}/class/dmi/id/product_name", "unknown")
    batt = any(_read(p) == "Battery" for p in glob.glob(f"{sysfs}/class/power_supply/*/type"))
    return {
        "vendor": vendor,
        "product": product,
        "is_surface": "surface" in product.lower() or vendor.lower().startswith("microsoft"),
        "touch": parse_input_devices(_read(f"{proc}/bus/input/devices")),
        "battery": batt,
        "backlight": bool(glob.glob(f"{sysfs}/class/backlight/*")),
        "bluetooth": bool(glob.glob(f"{sysfs}/class/bluetooth/hci*")),
        "wifi": bool(glob.glob(f"{sysfs}/class/net/*/wireless")),
        "sound_cards": len(glob.glob(f"{proc}/asound/card[0-9]*")),
        "cpu_threads": os.cpu_count() or 1,
    }


def main(out="/run/volumeup/hw.json", report_out="/run/volumeup/hw-report.json"):
    import sys
    from . import hwreport
    if "--report" in sys.argv:          # human-readable report for docs/HARDWARE-COMPATIBILITY.md
        print(hwreport.as_text(hwreport.live_report()))
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(detect(), f, indent=2)
    os.chmod(out, 0o644)
    try:
        with open(report_out, "w") as f:
            json.dump(hwreport.live_report(), f, indent=2)
        os.chmod(report_out, 0o644)
    except Exception as e:  # noqa: BLE001 - report is best effort; never block boot
        print(f"hwdetect: report failed: {e}")


if __name__ == "__main__":
    main()
