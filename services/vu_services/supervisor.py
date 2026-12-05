"""Session supervisor: starts the music client, restarts it on crashes (with back-off), watches connectivity,
and opens the VolumeUp error/recovery screen when needed. Runs as the single client of Cage."""
import os
import socket
import subprocess
import sys
import time

from vu_music.player import load_config, build_command

SHELL = "/usr/local/bin/volumeup-shell"


class RestartPolicy:
    def __init__(self, max_crashes=3, window=60.0, base_delay=1.0, max_delay=8.0):
        self.max_crashes, self.window, self.base, self.max_delay = max_crashes, window, base_delay, max_delay
        self.crashes = []

    def on_exit(self, now):
        self.crashes = [t for t in self.crashes if now - t <= self.window] + [now]
        if len(self.crashes) >= self.max_crashes:
            self.crashes = []
            return "give_up", 0.0
        return "restart", min(self.base * 2 ** (len(self.crashes) - 1), self.max_delay)


def online(host, port=443, timeout=2.0):
    try:
        socket.create_connection((host, port), timeout=timeout).close()
        return True
    except OSError:
        return False


def lang_flag(env=None):
    """Chromium/Electron UI language flag from the session locale (Hebrew by default)."""
    env = os.environ if env is None else env
    v = (env.get("LANG") or "he").lower()
    return "--lang=en-US" if v.startswith("en") else "--lang=he"


def log(msg):
    print(f"volumeup-supervisor: {msg}", file=sys.stderr, flush=True)


def safe_mode(cmdline_path="/proc/cmdline"):
    try:
        return "volumeup.safe=1" in open(cmdline_path).read().split()
    except OSError:
        return False


def open_shell(*args):
    return subprocess.Popen([SHELL, *args])


def main():
    conf = load_config()
    policy = RestartPolicy()
    if safe_mode():
        log("safe mode: music client not started; opening system settings")
        open_shell("--screen", "system").wait()
    err = None
    while True:
        cmd = build_command(conf)
        if cmd is None:
            log(f"{conf['PLAYER_NAME']} is not installed")
            open_shell("--screen", "error", "--reason", "unavailable").wait()
            time.sleep(2)
            continue
        if not any(a.startswith("--lang=") for a in cmd):
            cmd.append(lang_flag())
        log(f"starting {' '.join(cmd)}")
        started = time.monotonic()
        proc = subprocess.Popen(cmd, env={**os.environ, "ELECTRON_OZONE_PLATFORM_HINT": "wayland"})
        offline_since = None
        while proc.poll() is None:
            time.sleep(5)
            if online(conf["CHECK_HOST"]):
                if offline_since is not None:
                    log(f"network recovered after {time.monotonic() - offline_since:.1f}s")
                    offline_since = None
                    if err and err.poll() is None:
                        err.terminate()
                    err = None
            else:
                offline_since = offline_since or time.monotonic()
                if time.monotonic() - offline_since >= 20 and (err is None or err.poll() is not None):
                    log("network unreachable for 20s; showing error screen")
                    err = open_shell("--screen", "error", "--reason", "network")
        log(f"{conf['PLAYER_NAME']} exited with {proc.returncode} after {time.monotonic() - started:.0f}s")
        action, delay = policy.on_exit(time.monotonic())
        if action == "give_up":
            log("repeated crashes; showing error screen")
            open_shell("--screen", "error", "--reason", "player-crash").wait()
        else:
            time.sleep(delay)


if __name__ == "__main__":
    main()
