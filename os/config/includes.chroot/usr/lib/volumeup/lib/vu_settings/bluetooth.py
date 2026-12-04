"""Bluetooth control through BlueZ (bluetoothctl, validated MAC addresses only)."""
import re
from .util import run

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


def _mac(mac):
    if not MAC_RE.match(mac or ""):
        raise ValueError(f"invalid Bluetooth address: {mac!r}")
    return mac.upper()


def parse_devices(text):
    out = []
    for line in text.splitlines():
        parts = line.strip().split(" ", 2)
        if len(parts) >= 2 and parts[0] == "Device" and MAC_RE.match(parts[1]):
            out.append({"mac": parts[1].upper(), "name": parts[2] if len(parts) > 2 else parts[1]})
    return out


def parse_info(text):
    info = {}
    for line in text.splitlines():
        if ":" in line and not line.startswith("Device"):
            k, v = line.strip().split(":", 1)
            info[k.strip()] = v.strip()
    return info


def powered():
    return parse_info(run(["bluetoothctl", "show"])).get("Powered") == "yes"


def set_powered(on):
    run(["bluetoothctl", "power", "on" if on else "off"])


def devices():
    return parse_devices(run(["bluetoothctl", "devices"]))


def device_info(mac):
    i = parse_info(run(["bluetoothctl", "info", _mac(mac)]))
    return {"paired": i.get("Paired") == "yes", "connected": i.get("Connected") == "yes",
            "icon": i.get("Icon", "")}


def scan(seconds=8):
    run(["bluetoothctl", "--timeout", str(int(seconds)), "scan", "on"], timeout=seconds + 8)


def pair_and_connect(mac):
    mac = _mac(mac)
    if not device_info(mac)["paired"]:
        run(["bluetoothctl", "pair", mac], timeout=40)
    run(["bluetoothctl", "trust", mac])
    run(["bluetoothctl", "connect", mac], timeout=30)


def disconnect(mac):
    run(["bluetoothctl", "disconnect", _mac(mac)])


def remove(mac):
    run(["bluetoothctl", "remove", _mac(mac)])
