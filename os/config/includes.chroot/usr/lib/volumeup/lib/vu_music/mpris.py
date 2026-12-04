"""MPRIS client (D-Bus session bus). This is the control surface the OS has over the music client.
What it can do depends on what the client implements; absent properties are reported as None."""
from dataclasses import dataclass

IFACE = "org.mpris.MediaPlayer2.Player"
PATH = "/org/mpris/MediaPlayer2"


@dataclass
class Track:
    title: str = ""
    artist: str = ""
    album: str = ""
    art_url: str = ""
    length_us: int = 0
    track_id: str = ""


def parse_metadata(md):
    md = md or {}
    artist = md.get("xesam:artist", "")
    if isinstance(artist, (list, tuple)):
        artist = ", ".join(str(a) for a in artist)
    return Track(title=str(md.get("xesam:title", "")), artist=str(artist), album=str(md.get("xesam:album", "")),
                 art_url=str(md.get("mpris:artUrl", "")), length_us=int(md.get("mpris:length", 0) or 0),
                 track_id=str(md.get("mpris:trackid", "")))


class MprisClient:
    def __init__(self, bus_name):
        self.bus_name = bus_name
        self._proxy = None

    def _p(self):
        from gi.repository import Gio
        if self._proxy is None or self._proxy.get_name_owner() is None:
            self._proxy = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None,
                                                         self.bus_name, PATH, IFACE, None)
        return self._proxy

    def available(self):
        try:
            return self._p().get_name_owner() is not None
        except Exception:
            return False

    def prop(self, name):
        v = self._p().get_cached_property(name)
        return None if v is None else v.unpack()

    def track(self):
        return parse_metadata(self.prop("Metadata"))

    def status(self):
        return self.prop("PlaybackStatus") or "Stopped"

    def position_us(self):
        from gi.repository import Gio, GLib
        r = self._p().call_sync("org.freedesktop.DBus.Properties.Get",
                                GLib.Variant("(ss)", (IFACE, "Position")), Gio.DBusCallFlags.NONE, 500, None)
        return int(r.unpack()[0])

    def _call(self, method, params=None):
        from gi.repository import Gio
        self._p().call_sync(method, params, Gio.DBusCallFlags.NONE, 2000, None)

    def play_pause(self): self._call("PlayPause")
    def next(self): self._call("Next")
    def previous(self): self._call("Previous")

    def seek_to(self, target_us):
        from gi.repository import GLib
        self._call("Seek", GLib.Variant("(x)", (int(target_us) - self.position_us(),)))

    def set_prop(self, name, signature, value):
        from gi.repository import Gio, GLib
        self._p().call_sync("org.freedesktop.DBus.Properties.Set",
                            GLib.Variant("(ssv)", (IFACE, name, GLib.Variant(signature, value))),
                            Gio.DBusCallFlags.NONE, 2000, None)
