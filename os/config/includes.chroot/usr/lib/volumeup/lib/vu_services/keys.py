"""Media / volume / brightness keys -> playerctl (MPRIS), wpctl (PipeWire), brightnessctl.
Cage has no global shortcuts, so this small evdev service provides them for any attached keyboard."""
import time

WPCTL = ["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@"]
ACTIONS = {  # KEY name -> (argv, fires_on_repeat)
    "KEY_PLAYPAUSE": (["playerctl", "play-pause"], False),
    "KEY_PLAYCD": (["playerctl", "play-pause"], False),
    "KEY_PAUSECD": (["playerctl", "play-pause"], False),
    "KEY_NEXTSONG": (["playerctl", "next"], False),
    "KEY_PREVIOUSSONG": (["playerctl", "previous"], False),
    "KEY_VOLUMEUP": (WPCTL + ["5%+"], True),
    "KEY_VOLUMEDOWN": (["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"], True),
    "KEY_MUTE": (["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"], False),
    "KEY_BRIGHTNESSUP": (["brightnessctl", "set", "5%+"], True),
    "KEY_BRIGHTNESSDOWN": (["brightnessctl", "set", "5%-"], True),
}


def action_for(key_name, value):
    """value: 1 press, 2 autorepeat, 0 release."""
    a = ACTIONS.get(key_name)
    if a is None or value == 0:
        return None
    argv, repeats = a
    return argv if (value == 1 or (value == 2 and repeats)) else None


def main():
    import selectors
    import subprocess
    import evdev
    from evdev import ecodes
    wanted = {getattr(ecodes, n) for n in ACTIONS}
    while True:
        devs = []
        for p in evdev.list_devices():
            d = evdev.InputDevice(p)
            if wanted & set(d.capabilities().get(ecodes.EV_KEY, [])):
                devs.append(d)
        if not devs:
            time.sleep(10)
            continue
        sel = selectors.DefaultSelector()
        for d in devs:
            sel.register(d, selectors.EVENT_READ)
        try:
            while True:
                for key, _ in sel.select():
                    for ev in key.fileobj.read():
                        if ev.type == ecodes.EV_KEY:
                            names = ecodes.KEY.get(ev.code)
                            names = names if isinstance(names, list) else [names]
                            for n in names:
                                argv = action_for(n, ev.value)
                                if argv:
                                    subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            time.sleep(2)


if __name__ == "__main__":
    main()
