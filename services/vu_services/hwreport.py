"""Hardware report: which essential hardware is present, whether a driver is bound, which firmware files the
kernel failed to load. Statuses: tested (listed in tested-hardware.json) | detected_untested |
driver_or_firmware_missing | not_detected. 'unsupported' is a documentation judgement, never auto-assigned."""
import glob
import json
import os
import re

IDS = ["touch", "wifi", "bluetooth", "audio_out", "microphone", "graphics", "backlight", "volume_buttons",
       "battery", "sleep", "input", "usb", "display"]
FW_RE = re.compile(r"Direct firmware load for (\S+) failed")
FW_GROUPS = {
    "wifi": re.compile(r"iwlwifi|ath\d+k|ath1\d|brcm/brcmfmac|mrvl|mwifiex|rtlwifi|rtw8\d|rtl_nic|cypress"),
    "bluetooth": re.compile(r"intel/ibt|qca/|brcm/BCM|rtl_bt|mediatek/BT|mrvl/.*sd8"),
    "graphics": re.compile(r"i915|amdgpu|radeon|nvidia|xe/"),
    "audio_out": re.compile(r"intel/sof|intel/avs|sof-|cirrus|snd"),
}


def _read(path, default=""):
    try:
        return open(path).read().strip()
    except OSError:
        return default


def _driver(dev_dir):
    link = os.path.join(dev_dir, "driver")
    return os.path.basename(os.path.realpath(link)) if os.path.islink(link) else None


def missing_firmware(kernel_log):
    groups = {k: set() for k in FW_GROUPS}
    other = set()
    for name in FW_RE.findall(kernel_log or ""):
        for g, rx in FW_GROUPS.items():
            if rx.search(name):
                groups[g].add(name)
                break
        else:
            other.add(name)
    return {k: sorted(v) for k, v in groups.items() if v}, sorted(other)


def pci_devices(sysfs):
    out = []
    for d in glob.glob(f"{sysfs}/bus/pci/devices/*"):
        cls = _read(f"{d}/class", "0x000000")
        out.append({"class": cls, "driver": _driver(d), "id": f"{_read(d + '/vendor')}:{_read(d + '/device')}"})
    return out


def build(sysfs="/sys", proc="/proc", kernel_log="", input_devices=(), tested=()):
    """input_devices: [{'name':str,'touch':bool,'keys':set[str],'rel':bool}]"""
    fw, fw_other = missing_firmware(kernel_log)
    pci = pci_devices(sysfs)
    rows = {}

    def row(id_, found, detail="", driver_missing=False):
        status = "not_detected"
        if found:
            status = "detected_untested"
        if driver_missing or (found and fw.get(id_)):
            status = "driver_or_firmware_missing"
        if status == "detected_untested" and id_ in tested:
            status = "tested"
        rows[id_] = {"id": id_, "status": status, "detail": detail, "firmware_missing": fw.get(id_, [])}

    row("touch", any(d["touch"] for d in input_devices), ", ".join(d["name"] for d in input_devices if d["touch"]))
    wl = glob.glob(f"{sysfs}/class/net/*/wireless")
    net_nodrv = [d for d in pci if d["class"].startswith("0x02") and not d["driver"]]
    row("wifi", bool(wl), ", ".join(sorted({_driver(os.path.dirname(w) + "/device") or "?" for w in wl})), bool(net_nodrv) and not wl)
    bt = glob.glob(f"{sysfs}/class/bluetooth/hci*")
    row("bluetooth", bool(bt), f"{len(bt)} controller(s)")
    cards = _read(f"{proc}/asound/cards")
    row("audio_out", bool(cards.strip()) and bool(glob.glob(f"{proc}/asound/card*/pcm*p")), cards.splitlines()[0].strip() if cards else "")
    row("microphone", bool(glob.glob(f"{proc}/asound/card*/pcm*c")))
    gfx = [d for d in glob.glob(f"{sysfs}/class/drm/card[0-9]")]
    drv = sorted({_driver(g + "/device") or "?" for g in gfx})
    gfx_pci = [d for d in pci if d["class"].startswith("0x03")]
    row("graphics", bool(gfx), ", ".join(drv), any(not d["driver"] for d in gfx_pci))
    bl = glob.glob(f"{sysfs}/class/backlight/*")
    row("backlight", bool(bl), ", ".join(os.path.basename(b) for b in bl))
    row("volume_buttons", any("KEY_VOLUMEUP" in d["keys"] for d in input_devices))
    batt = [p for p in glob.glob(f"{sysfs}/class/power_supply/*") if _read(p + "/type") == "Battery"]
    row("battery", bool(batt), ", ".join(f"{os.path.basename(b)} {_read(b + '/capacity', '?')}%" for b in batt))
    ms = _read(f"{sysfs}/power/mem_sleep")
    row("sleep", bool(ms), ms)
    row("input", any("KEY_A" in d["keys"] for d in input_devices) or any(d["rel"] for d in input_devices),
        "keyboard" if any("KEY_A" in d["keys"] for d in input_devices) else "no keyboard")
    hubs = glob.glob(f"{sysfs}/bus/usb/devices/usb*")
    row("usb", bool(hubs), f"{len(hubs)} root hub(s)")
    modes = []
    for st in glob.glob(f"{sysfs}/class/drm/card*-*/status"):
        if _read(st) == "connected":
            m = _read(os.path.join(os.path.dirname(st), "modes")).split()
            modes.append(f"{os.path.basename(os.path.dirname(st)).split('-', 1)[1]} {m[0] if m else '?'}")
    row("display", bool(modes), ", ".join(modes))
    return {"items": [rows[i] for i in IDS], "firmware_missing_other": fw_other}


def scan_input():
    """Real input-device scan via python-evdev (needs read access to /dev/input)."""
    try:
        import evdev
        from evdev import ecodes
    except ImportError:
        return []
    out = []
    for p in evdev.list_devices():
        try:
            d = evdev.InputDevice(p)
        except OSError:
            continue
        caps = d.capabilities()
        keys = set()
        for code in caps.get(ecodes.EV_KEY, []):
            n = ecodes.KEY.get(code) or ecodes.BTN.get(code)
            keys.update(n if isinstance(n, list) else [n])
        abs_codes = [a[0] for a in caps.get(ecodes.EV_ABS, [])]
        touch = ecodes.ABS_MT_POSITION_X in abs_codes and ecodes.INPUT_PROP_DIRECT in d.input_props()
        out.append({"name": d.name, "touch": touch, "keys": keys, "rel": ecodes.EV_REL in caps})
    return out


def kernel_log():
    import subprocess
    for cmd in (["journalctl", "-k", "-b", "--no-pager"], ["dmesg"]):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout
        except (OSError, subprocess.TimeoutExpired):
            continue
    return ""


def tested_ids(path="/usr/share/volumeup/tested-hardware.json"):
    try:
        return set(json.load(open(path)).get("tested", []))
    except (OSError, ValueError):
        return set()


def live_report():
    return build(input_devices=scan_input(), kernel_log=kernel_log(), tested=tested_ids())


def as_text(rep):
    lines = []
    for it in rep["items"]:
        fw = f"  firmware missing: {', '.join(it['firmware_missing'])}" if it["firmware_missing"] else ""
        lines.append(f"{it['id']:<15} {it['status']:<28} {it['detail']}{fw}")
    if rep["firmware_missing_other"]:
        lines.append("other missing firmware: " + ", ".join(rep["firmware_missing_other"]))
    return "\n".join(lines)
