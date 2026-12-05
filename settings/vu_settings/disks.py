"""Disk discovery for the installer screen (read-only: lsblk). Never writes to any disk."""
import json
from .util import run


def parse_disks(lsblk_json, live_disks=()):
    """Return whole disks only, excluding the disk the Live system booted from."""
    data = json.loads(lsblk_json)
    out = []
    for d in data.get("blockdevices", []):
        if d.get("type") != "disk" or d["name"] in live_disks or d["name"].startswith(("loop", "zram", "ram", "sr")):
            continue
        rm = d.get("rm") in (True, 1, "1")
        out.append({"name": d["name"], "path": "/dev/" + d["name"], "size_gb": round(int(d.get("size") or 0) / 1e9, 1),
                    "model": (d.get("model") or "").strip(), "removable": rm or d.get("tran") == "usb"})
    return out


def live_medium_disks():
    """Names of the disks backing /run/live/medium (the Live USB), so they are never offered for erasing."""
    try:
        src = run(["findmnt", "-n", "-o", "SOURCE", "/run/live/medium"]).strip()
        pk = run(["lsblk", "-n", "-o", "PKNAME", src]).strip().splitlines()
        return {x.strip() for x in pk if x.strip()}
    except Exception:
        return set()


def list_disks():
    out = run(["lsblk", "-J", "-b", "-d", "-o", "NAME,SIZE,MODEL,TYPE,RM,TRAN"])
    return parse_disks(out, live_medium_disks())
