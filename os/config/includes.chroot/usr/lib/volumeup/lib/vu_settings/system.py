"""System information."""
import os
import platform
import shutil


def parse_meminfo(text):
    d = {}
    for line in text.splitlines():
        k, _, v = line.partition(":")
        if v.strip().endswith("kB"):
            d[k] = int(v.split()[0]) * 1024
    return d


def _read(path, default=""):
    try:
        return open(path).read().strip()
    except OSError:
        return default


def os_release(path="/etc/os-release"):
    d = {}
    for line in _read(path).splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            d[k] = v.strip('"')
    return d


def info():
    mem = parse_meminfo(_read("/proc/meminfo"))
    up = float(_read("/proc/uptime", "0 0").split()[0])
    du = shutil.disk_usage("/")
    rel = os_release()
    return {
        "os": rel.get("PRETTY_NAME", "VolumeUp OS"),
        "kernel": platform.release(),
        "device": f"{_read('/sys/class/dmi/id/sys_vendor', '?')} {_read('/sys/class/dmi/id/product_name', '?')}".strip(),
        "ram_total_mb": mem.get("MemTotal", 0) // 2**20,
        "ram_available_mb": mem.get("MemAvailable", 0) // 2**20,
        "uptime_min": int(up // 60),
        "disk_free_gb": round(du.free / 2**30, 1),
        "music_client": _read("/usr/share/volumeup/sidra-release", "not installed"),
        "live": os.path.exists("/run/live"),
    }
