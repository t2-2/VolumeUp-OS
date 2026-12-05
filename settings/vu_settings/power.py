"""Battery (UPower), power profiles (power-profiles-daemon), restart/shutdown (logind). All via D-Bus except profiles."""
import re
from .util import run, have

UPOWER_STATES = {0: "unknown", 1: "charging", 2: "discharging", 3: "empty", 4: "fully charged",
                 5: "pending charge", 6: "pending discharge"}


def format_battery(percentage, state, seconds):
    s = UPOWER_STATES.get(state, "unknown")
    txt = f"{percentage:.0f}% - {s}"
    if state == 2 and seconds and seconds > 0:
        h, m = divmod(int(seconds) // 60, 60)
        txt += f" ({h}h {m:02d}m left)"
    return txt


def battery():
    """Returns dict or None when the machine has no battery."""
    from gi.repository import Gio
    p = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None,
        "org.freedesktop.UPower", "/org/freedesktop/UPower/devices/DisplayDevice",
        "org.freedesktop.UPower.Device", None)
    present = p.get_cached_property("IsPresent")
    if present is None or not present.unpack():
        return None
    pct = p.get_cached_property("Percentage").unpack()
    st = p.get_cached_property("State").unpack()
    tte = p.get_cached_property("TimeToEmpty").unpack()
    return {"percentage": pct, "state": st, "state_name": UPOWER_STATES.get(st, "unknown"), "seconds": tte,
            "text": format_battery(pct, st, tte)}


def parse_profiles(text):
    return [m.group(2) for m in re.finditer(r"^(\*?)\s*([a-z-]+):\s*$", text, re.M)]


def profiles():
    if not have("powerprofilesctl"):
        return [], None
    names = parse_profiles(run(["powerprofilesctl", "list"]))
    cur = run(["powerprofilesctl", "get"]).strip()
    return names, cur


def set_profile(name):
    if name not in ("power-saver", "balanced", "performance"):
        raise ValueError(name)
    run(["powerprofilesctl", "set", name])


def _logind(method):
    from gi.repository import Gio, GLib
    p = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None,
        "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", None)
    p.call_sync(method, GLib.Variant("(b)", (False,)), Gio.DBusCallFlags.NONE, -1, None)


def reboot():
    _logind("Reboot")


def poweroff():
    _logind("PowerOff")
