"""Wi-Fi / network control through NetworkManager (nmcli, terse mode)."""
from dataclasses import dataclass
from .util import run


def split_terse(line):
    """Split an nmcli -t line on unescaped ':' and unescape '\\:' and '\\\\'."""
    fields, cur, esc = [], [], False
    for ch in line:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            fields.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    fields.append("".join(cur))
    return fields


@dataclass
class WifiNetwork:
    ssid: str
    signal: int
    security: str
    in_use: bool

    @property
    def secured(self):
        return self.security not in ("", "--")


def parse_wifi_list(text):
    best = {}
    for line in text.splitlines():
        f = split_terse(line)
        if len(f) < 4 or not f[1]:
            continue
        try:
            sig = int(f[2])
        except ValueError:
            sig = 0
        n = WifiNetwork(ssid=f[1], signal=sig, security=f[3], in_use=f[0].strip() == "*")
        old = best.get(n.ssid)
        if old is None or n.in_use or (not old.in_use and n.signal > old.signal):
            best[n.ssid] = n
    return sorted(best.values(), key=lambda n: (not n.in_use, -n.signal, n.ssid.lower()))


def list_wifi(rescan=False):
    args = ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"]
    if rescan:
        args += ["--rescan", "yes"]
    return parse_wifi_list(run(args, timeout=25))


def connect_wifi(ssid, password=None):
    # The password goes via stdin (--ask), never on the command line.
    return run(["nmcli", "--ask", "dev", "wifi", "connect", ssid],
               input=(password + "\n") if password else None, timeout=45)


def wifi_enabled():
    return run(["nmcli", "radio", "wifi"]).strip() == "enabled"


def set_wifi_enabled(on):
    run(["nmcli", "radio", "wifi", "on" if on else "off"])


def connectivity():
    """full | limited | portal | none | unknown"""
    return run(["nmcli", "-t", "-f", "CONNECTIVITY", "general"]).strip()


def active_connections():
    out = run(["nmcli", "-t", "-f", "NAME,TYPE,DEVICE", "connection", "show", "--active"])
    return [split_terse(l) for l in out.splitlines() if l]
