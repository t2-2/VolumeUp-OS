"""Touch edge-swipe: swipe down from the top edge opens the VolumeUp shell (now playing, settings, recovery)."""
import selectors
import subprocess
import time

SHELL = "/usr/local/bin/volumeup-shell"


class SwipeDetector:
    def __init__(self, height, edge_frac=0.06, min_frac=0.12, max_seconds=1.0):
        self.edge, self.min_dist, self.max_s = height * edge_frac, height * min_frac, max_seconds
        self.start = None

    def down(self, x, y, t):
        self.start = (x, y, t)

    def up(self, x, y, t):
        s, self.start = self.start, None
        if s is None:
            return False
        sx, sy, st = s
        dy, dx = y - sy, x - sx
        return sy <= self.edge and dy >= self.min_dist and abs(dy) > abs(dx) and (t - st) <= self.max_s


def shell_running():
    return subprocess.run(["pgrep", "-f", "vu_ui"], capture_output=True).returncode == 0


def find_touchscreens():
    import evdev
    from evdev import ecodes
    out = []
    for path in evdev.list_devices():
        d = evdev.InputDevice(path)
        caps = d.capabilities()
        if ecodes.EV_ABS in [c for c in caps] and ecodes.ABS_MT_POSITION_Y in [a[0] for a in caps[ecodes.EV_ABS]] \
                and ecodes.INPUT_PROP_DIRECT in d.input_props():
            out.append(d)
    return out


def main():
    import evdev
    from evdev import ecodes
    while True:
        devs = find_touchscreens()
        if not devs:
            time.sleep(10)  # no touchscreen (yet); keyboard/mouse users are unaffected
            continue
        sel = selectors.DefaultSelector()
        state = {}
        for d in devs:
            h = d.absinfo(ecodes.ABS_MT_POSITION_Y).max or 1
            state[d.fd] = {"det": SwipeDetector(h), "x": 0, "y": 0, "active": False}
            sel.register(d, selectors.EVENT_READ)
        try:
            while True:
                for key, _ in sel.select():
                    dev, st = key.fileobj, state[key.fileobj.fd]
                    for ev in dev.read():
                        if ev.type != ecodes.EV_ABS:
                            continue
                        if ev.code == ecodes.ABS_MT_POSITION_X:
                            st["x"] = ev.value
                        elif ev.code == ecodes.ABS_MT_POSITION_Y:
                            st["y"] = ev.value
                        elif ev.code == ecodes.ABS_MT_TRACKING_ID:
                            if ev.value >= 0 and not st["active"]:
                                st["active"] = True
                                st["t0"] = ev.timestamp()
                                st["pending_down"] = True
                            elif ev.value < 0 and st["active"]:
                                st["active"] = False
                                if st["det"].up(st["x"], st["y"], ev.timestamp()) and not shell_running():
                                    subprocess.Popen([SHELL])
                        if st.get("pending_down") and ev.code == ecodes.ABS_MT_POSITION_Y:
                            st["det"].down(st["x"], st["y"], st["t0"])
                            st["pending_down"] = False
        except OSError:
            time.sleep(2)  # device unplugged; rescan


if __name__ == "__main__":
    main()
