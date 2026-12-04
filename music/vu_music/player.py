"""Music-client abstraction. The OS only knows 'a player with a binary and an MPRIS name' (see /etc/volumeup/player.conf).
Current default: Sidra. Replacing the client later is a config change, not an OS change."""
import os
import shlex
import shutil

CONF = "/etc/volumeup/player.conf"
FALLBACK_PATHS = ("/opt/Sidra/sidra", "/usr/lib/sidra/sidra")


def parse_conf(text):
    d = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    return d


def load_config(path=CONF):
    try:
        conf = parse_conf(open(path).read())
    except OSError:
        conf = {}
    conf.setdefault("PLAYER_NAME", "Sidra")
    conf.setdefault("PLAYER_BIN", "sidra")
    conf.setdefault("PLAYER_MPRIS", "org.mpris.MediaPlayer2.sidra")
    conf.setdefault("PLAYER_FLAGS", "")
    conf.setdefault("CHECK_HOST", "music.apple.com")
    return conf


def resolve_binary(name, fallbacks=FALLBACK_PATHS):
    found = shutil.which(name)
    if found:
        return found
    for p in fallbacks:
        if os.access(p, os.X_OK):
            return p
    return None


def build_command(conf, resolver=resolve_binary):
    binary = resolver(conf["PLAYER_BIN"])
    if binary is None:
        return None
    return [binary] + shlex.split(conf.get("PLAYER_FLAGS", ""))
