"""VolumeUp OS shell: Now Playing, Settings, System, Recovery, Error screen. GTK4, touch-first, dark.
Every control calls a real backend in vu_settings / vu_music; controls whose hardware is missing are hidden."""
import argparse
import json
import os
import subprocess
import sys
import threading

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from vu_music.cache import ArtCache  # noqa: E402
from vu_music.mpris import MprisClient  # noqa: E402
from vu_music.player import load_config  # noqa: E402
from vu_settings import audio, bluetooth, display, network, power, system  # noqa: E402

PRODUCT = "VolumeUp OS"
CSS = b"""
window, .page { background: #0b0b0c; color: #f2f2f3; font-family: Inter, sans-serif; font-size: 18px; }
.title { font-size: 28px; font-weight: 700; } .sub { color: #8e8e93; } .big { font-size: 34px; font-weight: 700; }
button { min-height: 64px; min-width: 64px; padding: 6px 18px; border-radius: 16px; border: none;
         background: #232326; color: #f2f2f3; box-shadow: none; }
button:hover, button:focus { background: #323237; } button.primary { background: #f2f2f3; color: #0b0b0c; }
button.nav-on { background: #f2f2f3; color: #0b0b0c; } .card { background: #161618; border-radius: 20px; padding: 16px; }
scale trough { min-height: 10px; background: #323237; border-radius: 6px; } scale highlight { background: #f2f2f3; border-radius: 6px; }
scale slider { min-width: 34px; min-height: 34px; background: #f2f2f3; border-radius: 17px; }
entry { min-height: 56px; background: #161618; color: #f2f2f3; border-radius: 14px; padding: 0 14px; }
list, row { background: transparent; } row { padding: 4px; border-radius: 14px; } row:selected { background: #232326; }
.err { color: #ff9f0a; }
"""


def bg(fn, done):
    """Run fn in a thread; call done(result, error) on the GTK main loop."""
    def work():
        try:
            res, err = fn(), None
        except Exception as e:  # noqa: BLE001 - surfaced to the user
            res, err = None, e
        GLib.idle_add(done, res, err)
    threading.Thread(target=work, daemon=True).start()


def label(text, css=None, wrap=True, xalign=0.0):
    l = Gtk.Label(label=text, xalign=xalign, wrap=wrap)
    if css:
        l.add_css_class(css)
    return l


def button(text, cb, css=None):
    b = Gtk.Button(label=text)
    if css:
        b.add_css_class(css)
    b.connect("clicked", lambda *_: cb())
    return b


def vbox(spacing=12, margin=20):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    b.set_margin_top(margin); b.set_margin_bottom(margin); b.set_margin_start(margin); b.set_margin_end(margin)
    return b


def scrolled(child):
    s = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    s.set_child(child)
    s.add_css_class("page")
    return s


class OSK(Gtk.Box):
    """Minimal on-screen keyboard (Cage provides none). Appends to / deletes from the bound Gtk.Entry."""
    ROWS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]

    def __init__(self, entry, on_enter):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.entry, self.shift, self.keys = entry, False, []
        for row in self.ROWS:
            self._row(list(row))
        self._row(["SHIFT", ".", "-", "_", "@", "SPACE", "BKSP", "ENTER"], on_enter)

    def _row(self, names, on_enter=None):
        r = Gtk.Box(spacing=6, homogeneous=True)
        for n in names:
            lbl = {"SHIFT": "Shift", "SPACE": "space", "BKSP": "Del", "ENTER": "OK"}.get(n, n)
            b = Gtk.Button(label=lbl)
            b.connect("clicked", self._press, n, on_enter)
            if n.isalpha() and len(n) == 1:
                self.keys.append(b)
            r.append(b)
        self.append(r)

    def _press(self, _b, n, on_enter):
        t = self.entry.get_text()
        if n == "SHIFT":
            self.shift = not self.shift
            for k in self.keys:
                k.set_label(k.get_label().upper() if self.shift else k.get_label().lower())
        elif n == "BKSP":
            self.entry.set_text(t[:-1])
        elif n == "SPACE":
            self.entry.set_text(t + " ")
        elif n == "ENTER":
            on_enter()
        else:
            self.entry.set_text(t + (n.upper() if self.shift else n))
            if self.shift:
                self._press(None, "SHIFT", None)
        self.entry.set_position(-1)


class Shell(Gtk.ApplicationWindow):
    def __init__(self, app, screen, reason):
        super().__init__(application=app, title=PRODUCT)
        self.app_, self.reason = app, reason
        self.hw = self._hw()
        self.player = MprisClient(load_config()["PLAYER_MPRIS"])
        self.art = ArtCache(os.path.expanduser("~/.cache/volumeup/art"))
        self.pages, self.nav = {}, {}
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.add_css_class("page")
        head = Gtk.Box(spacing=12); head.set_margin_top(12); head.set_margin_start(20); head.set_margin_end(20)
        head.append(label(PRODUCT, "title")); head.get_first_child().set_hexpand(True)
        head.append(button("Back to Music", lambda: app.finish(0), "primary"))
        root.append(head)
        navrow = Gtk.Box(spacing=8); navrow.set_margin_start(20); navrow.set_margin_end(20); navrow.set_margin_top(8)
        navscroll = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True)
        navscroll.set_child(navrow)
        root.append(navscroll)
        self.stack = Gtk.Stack(vexpand=True)
        root.append(self.stack)
        self.set_child(root)
        builders = [("now", "Now Playing", self.p_now), ("wifi", "Wi-Fi", self.p_wifi)]
        if self.hw.get("bluetooth", True):
            builders.append(("bt", "Bluetooth", self.p_bt))
        builders.append(("audio", "Audio", self.p_audio))
        if display.available():
            builders.append(("display", "Display", self.p_display))
        builders += [("power", "Power", self.p_power), ("system", "System", self.p_system), ("updates", "Updates", self.p_updates)]
        for key, title, fn in builders:
            self.stack.add_named(scrolled(fn()), key)
            b = button(title, lambda k=key: self.show(k)); self.nav[key] = b; navrow.append(b)
        self.stack.add_named(scrolled(self.p_error()), "error")
        self.set_default_size(1280, 800)  # fallback size when no compositor honours fullscreen
        self.fullscreen()
        self.show("error" if screen == "error" else screen if screen in self.nav else "now")
        GLib.timeout_add_seconds(1, self._tick)

    # ---- helpers
    def _hw(self):
        try:
            return json.load(open("/run/volumeup/hw.json"))
        except (OSError, ValueError):
            return {}

    def show(self, key):
        self.stack.set_visible_child_name(key)
        for k, b in self.nav.items():
            (b.add_css_class if k == key else b.remove_css_class)("nav-on")
        getattr(self, f"r_{key}", lambda: None)()

    def status(self, widget, text, error=False):
        widget.set_label(text)
        (widget.add_css_class if error else widget.remove_css_class)("err")

    # ---- Now Playing
    def p_now(self):
        b = vbox()
        self.art_pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, height_request=300, can_shrink=True)
        self.l_title, self.l_artist = label("Nothing playing", "big"), label("", "sub")
        self.prog = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.prog.set_draw_value(False); self._seeking = False
        self.prog.connect("change-value", self._on_seek)
        row = Gtk.Box(spacing=12, homogeneous=True)
        self.b_play = button("Play", lambda: self._ctl("play_pause"), "primary")
        for w in (button("Previous", lambda: self._ctl("previous")), self.b_play, button("Next", lambda: self._ctl("next"))):
            row.append(w)
        self.l_np_status = label("", "sub")
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol.set_draw_value(False); self._vol_lock = False
        self.vol.connect("value-changed", lambda s: None if self._vol_lock else bg(lambda: audio.set_volume(s.get_value() / 100), lambda *_: None))
        for w in (self.art_pic, self.l_title, self.l_artist, self.prog, row, label("Volume", "sub"), self.vol,
                  button("Open Library, Search and Queue", lambda: self.app_.finish(0)), self.l_np_status):
            b.append(w)
        return b

    def _ctl(self, name):
        def go():
            getattr(self.player, name)()
        bg(go, lambda _r, e: e and self.status(self.l_np_status, f"Player control failed: {e}", True))

    def _on_seek(self, _s, _t, value):
        try:
            self.player.seek_to(value)
        except Exception as e:  # noqa: BLE001
            self.status(self.l_np_status, f"Seek not supported: {e}", True)
        return False

    def _tick(self):
        if self.stack.get_visible_child_name() != "now":
            return True
        try:
            if not self.player.available():
                self.l_title.set_label("Music player not running"); self.l_artist.set_label("")
                return True
            t = self.player.track()
            self.l_title.set_label(t.title or "Nothing playing"); self.l_artist.set_label(" - ".join(x for x in (t.artist, t.album) if x))
            self.b_play.set_label("Pause" if self.player.status() == "Playing" else "Play")
            if t.length_us:
                self.prog.set_range(0, t.length_us); self.prog.set_value(self.player.position_us())
            if t.art_url and t.art_url != getattr(self, "_art_url", None):
                self._art_url = t.art_url
                bg(lambda: self.art.get(t.art_url), lambda p, _e: p and self.art_pic.set_filename(str(p)))
            v, _m = audio.get_volume(); self._vol_lock = True; self.vol.set_value(v * 100); self._vol_lock = False
            self.l_np_status.set_label("")
        except Exception as e:  # noqa: BLE001
            self.status(self.l_np_status, str(e), True)
        return True

    # ---- Wi-Fi
    def p_wifi(self):
        b = vbox()
        self.wifi_status = label("", "sub")
        self.wifi_list = Gtk.ListBox(); self.wifi_list.connect("row-activated", self._wifi_pick)
        self.wifi_pw = Gtk.Entry(visibility=False, placeholder_text="Password"); self.wifi_ssid = None
        self.wifi_kb = OSK(self.wifi_pw, self._wifi_connect)
        self.wifi_box = vbox(8, 0); self.wifi_box.append(self.wifi_pw); self.wifi_box.append(self.wifi_kb); self.wifi_box.set_visible(False)
        for w in (self.wifi_status, button("Scan for networks", lambda: self.r_wifi(True)), self.wifi_list, self.wifi_box):
            b.append(w)
        return b

    def r_wifi(self, rescan=False):
        self.status(self.wifi_status, "Scanning..." if rescan else "Loading...")
        def done(nets, err):
            if err:
                return self.status(self.wifi_status, f"Wi-Fi unavailable: {err}", True)
            while (c := self.wifi_list.get_first_child()):
                self.wifi_list.remove(c)
            for n in nets:
                self.wifi_list.append(Gtk.Label(label=f"{'* ' if n.in_use else ''}{n.ssid}   {n.signal}%   {'secured' if n.secured else 'open'}", xalign=0))
                self.wifi_list.get_last_child().ssid, self.wifi_list.get_last_child().secured = n.ssid, n.secured
            try:
                self.status(self.wifi_status, f"Connectivity: {network.connectivity()}")
            except Exception as e:  # noqa: BLE001
                self.status(self.wifi_status, str(e), True)
        bg(lambda: network.list_wifi(rescan), done)

    def _wifi_pick(self, _lb, row):
        w = row.get_child(); self.wifi_ssid = w.ssid; self.wifi_pw.set_text("")
        if w.secured:
            self.wifi_box.set_visible(True); self.status(self.wifi_status, f"Password for {w.ssid}:")
        else:
            self._wifi_connect()

    def _wifi_connect(self):
        ssid, pw = self.wifi_ssid, self.wifi_pw.get_text() or None
        self.status(self.wifi_status, f"Connecting to {ssid}...")
        def done(_r, err):
            self.wifi_box.set_visible(False)
            self.status(self.wifi_status, f"Could not connect: {err}" if err else f"Connected to {ssid}", bool(err))
        bg(lambda: network.connect_wifi(ssid, pw), done)

    # ---- Bluetooth
    def p_bt(self):
        b = vbox(); self.bt_status = label("", "sub"); self.bt_list = Gtk.ListBox()
        self.bt_list.connect("row-activated", self._bt_pick)
        self.bt_power = Gtk.Switch(halign=Gtk.Align.START)
        self.bt_power.connect("notify::active", lambda s, _p: bg(lambda: bluetooth.set_powered(s.get_active()), lambda *_: None))
        for w in (self.bt_power, self.bt_status, button("Scan for devices (8 s)", self._bt_scan), self.bt_list):
            b.append(w)
        return b

    def r_bt(self):
        def done(res, err):
            if err:
                return self.status(self.bt_status, f"Bluetooth unavailable: {err}", True)
            powered, devs = res
            self.bt_power.set_active(powered)
            while (c := self.bt_list.get_first_child()):
                self.bt_list.remove(c)
            for d in devs:
                l = Gtk.Label(label=f"{d['name']}   {'connected' if d['connected'] else ''}", xalign=0); l.dev = d
                self.bt_list.append(l)
            self.status(self.bt_status, "Tap a device to connect (pairs first if needed); tap a connected one to disconnect.")
        def load():
            devs = bluetooth.devices()
            for d in devs:
                d["connected"] = bluetooth.device_info(d["mac"])["connected"]
            return bluetooth.powered(), devs
        bg(load, done)

    def _bt_scan(self):
        self.status(self.bt_status, "Scanning...")
        bg(lambda: bluetooth.scan(8), lambda _r, e: self.r_bt() if not e else self.status(self.bt_status, str(e), True))

    def _bt_pick(self, _lb, row):
        d = row.get_child().dev
        self.status(self.bt_status, f"Working on {d['name']}...")
        fn = (lambda: bluetooth.disconnect(d["mac"])) if d["connected"] else (lambda: bluetooth.pair_and_connect(d["mac"]))
        bg(fn, lambda _r, e: (self.status(self.bt_status, f"Failed: {e}", True) if e else self.r_bt()))

    # ---- Audio
    def p_audio(self):
        b = vbox(); self.au_status = label("", "sub"); self.au_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.au_vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); self.au_vol.set_draw_value(False); self._au_lock = False
        self.au_vol.connect("value-changed", lambda s: None if self._au_lock else bg(lambda: audio.set_volume(s.get_value() / 100), lambda *_: None))
        for w in (label("Volume", "sub"), self.au_vol, button("Mute / unmute", self._au_mute), label("Output device", "sub"), self.au_box, self.au_status):
            b.append(w)
        return b

    def r_audio(self):
        def done(res, err):
            if err:
                return self.status(self.au_status, f"Audio unavailable: {err}", True)
            (vol, _m), sinks = res
            self._au_lock = True; self.au_vol.set_value(vol * 100); self._au_lock = False
            while (c := self.au_box.get_first_child()):
                self.au_box.remove(c)
            for s in sinks:
                btn = button(("* " if s.default else "") + s.description, lambda sid=s.id: bg(lambda: audio.set_default_sink(sid), lambda *_: self.r_audio()))
                self.au_box.append(btn)
        bg(lambda: (audio.get_volume(), audio.list_sinks()), done)

    def _au_mute(self):
        def go():
            _v, m = audio.get_volume(); audio.set_mute(not m)
        bg(go, lambda _r, e: e and self.status(self.au_status, str(e), True))

    # ---- Display
    def p_display(self):
        b = vbox(); self.di_status = label("", "sub")
        self.di_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1); self.di_scale.set_draw_value(False); self._di_lock = False
        self.di_scale.connect("value-changed", lambda s: None if self._di_lock else bg(lambda: display.set_brightness(s.get_value()), lambda *_: None))
        for w in (label("Brightness", "sub"), self.di_scale, self.di_status,
                  label("Screen rotation is fixed by the firmware/kernel panel orientation; runtime rotation is not available under Cage (see docs/LIMITATIONS.md).", "sub")):
            b.append(w)
        return b

    def r_display(self):
        def done(res, err):
            if err:
                return self.status(self.di_status, str(err), True)
            self._di_lock = True; self.di_scale.set_value(res[0]); self._di_lock = False
            self.status(self.di_status, "Displays: " + ", ".join(f"{d['name']} {d['mode']}" for d in res[1]))
        bg(lambda: (display.get_brightness(), display.connected_displays()), done)

    # ---- Power
    def p_power(self):
        b = vbox(); self.pw_status = label("", "sub"); self.pw_prof = Gtk.Box(spacing=8, homogeneous=True)
        self._confirm = None
        self.b_restart = button("Restart", lambda: self._confirm_do("reboot"))
        self.b_off = button("Shut down", lambda: self._confirm_do("poweroff"))
        row = Gtk.Box(spacing=12, homogeneous=True); row.append(self.b_restart); row.append(self.b_off)
        for w in (self.pw_status, label("Power profile", "sub"), self.pw_prof, row):
            b.append(w)
        return b

    def r_power(self):
        self._confirm = None; self.b_restart.set_label("Restart"); self.b_off.set_label("Shut down")
        def done(res, err):
            batt, (names, cur) = res if res else (None, ([], None))
            if err:
                return self.status(self.pw_status, str(err), True)
            self.status(self.pw_status, ("Battery: " + batt["text"]) if batt else "No battery detected (mains powered)")
            while (c := self.pw_prof.get_first_child()):
                self.pw_prof.remove(c)
            for n in names:
                self.pw_prof.append(button(("* " if n == cur else "") + n, lambda n=n: bg(lambda: power.set_profile(n), lambda *_: self.r_power())))
        bg(lambda: (power.battery(), power.profiles()), done)

    def _confirm_do(self, what):
        if self._confirm != what:
            self._confirm = what
            (self.b_restart if what == "reboot" else self.b_off).set_label("Tap again to confirm")
            return
        bg(getattr(power, what), lambda _r, e: e and self.status(self.pw_status, str(e), True))

    # ---- System + recovery
    def p_system(self):
        b = vbox(); self.sy_info = label("", "sub"); self.sy_status = label("", "sub")
        b.append(self.sy_info)
        b.append(label("Recovery", "title"))
        for text, act in (("Restart music player", "player"), ("Restart audio", "audio"), ("Restart network", "network"),
                          ("Restart Bluetooth", "bluetooth"), ("Restart interface", "session")):
            b.append(button(text, lambda a=act: self._recover(a)))
        self.b_install = button("Install VolumeUp OS to this computer...", self._install)
        b.append(self.b_install); b.append(self.sy_status)
        return b

    def r_system(self):
        i = system.info()
        self.sy_info.set_label("\n".join([f"{i['os']}", f"Device: {i['device']}", f"Kernel: {i['kernel']}",
            f"Memory: {i['ram_available_mb']} MB free of {i['ram_total_mb']} MB", f"Disk free: {i['disk_free_gb']} GB",
            f"Uptime: {i['uptime_min']} min", f"Music client: {load_config()['PLAYER_NAME']} ({i['music_client']})",
            "Running from Live USB (nothing is written to the internal drive)" if i["live"] else "Installed system"]))
        self.b_install.set_visible(i["live"])

    def _recover(self, act):
        self.status(self.sy_status, f"Running: {act}...")
        bg(lambda: subprocess.run(["/usr/local/bin/volumeup-recover", act], check=True, capture_output=True),
           lambda _r, e: self.status(self.sy_status, f"Failed: {e}" if e else "Done", bool(e)))

    def _install(self):
        # Calamares asks for explicit confirmation before touching any disk; VolumeUp never partitions on its own.
        env = {**os.environ, "QT_QPA_PLATFORM": "wayland"}
        subprocess.Popen(["sudo", "-n", "-E", "/usr/bin/calamares"], env=env)

    # ---- Updates
    def p_updates(self):
        b = vbox(); self.up_status = label("Updates cover the music client (Sidra). Checks need an internet connection.", "sub")
        for w in (self.up_status, button("Check for updates", lambda: self._upd("check")), button("Install update", lambda: self._upd("apply")),
                  button("Roll back to previous version", lambda: self._upd("rollback"))):
            b.append(w)
        return b

    def _upd(self, cmd):
        self.status(self.up_status, f"{cmd}...")
        def go():
            r = subprocess.run(["sudo", "-n", "/usr/local/sbin/volumeup-update", cmd], capture_output=True, text=True, timeout=600)
            return json.loads(r.stdout or "{}") or {"ok": False, "error": r.stderr.strip()}
        bg(go, lambda res, e: self.status(self.up_status, str(e) if e else json.dumps(res), bool(e) or res.get("ok") is False))

    # ---- Error screen
    def p_error(self):
        b = vbox(16); self.er_title = label("", "big"); self.er_text = label("", "sub")
        for w in (self.er_title, self.er_text, button("Retry", self._retry, "primary"),
                  button("Network settings", lambda: self.show("wifi")), button("Restart music player", lambda: self._recover_exit("player")),
                  button("System settings", lambda: self.show("system"))):
            b.append(w)
        return b

    def r_error(self):
        t = {"network": ("Connection lost", "Apple Music needs an internet connection. Check Wi-Fi, then Retry."),
             "player-crash": ("The music player stopped", "It crashed repeatedly. Retry, or restart the player."),
             "unavailable": ("Music player unavailable", "The configured music client is not installed or failed to start.")}
        self.er_title.set_label(t.get(self.reason, ("Something went wrong", ""))[0])
        self.er_text.set_label(t.get(self.reason, ("", ""))[1])

    def _retry(self):
        if self.reason == "network":
            bg(lambda: network.connectivity(), lambda r, e: self.app_.finish(0) if (not e and r == "full") else self.status(self.er_text, "Still offline.", True))
        else:
            self.app_.finish(0)

    def _recover_exit(self, act):
        bg(lambda: subprocess.run(["/usr/local/bin/volumeup-recover", act]), lambda *_: self.app_.finish(0))


class App(Gtk.Application):
    def __init__(self, screen, reason):
        super().__init__(application_id="org.volumeup.Shell")
        self.screen, self.reason, self.code = screen, reason, 0

    def do_activate(self):
        css = Gtk.CssProvider(); css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = Shell(self, self.screen, self.reason)
        if self.screen == "error":
            win.r_error()
        win.present()

    def finish(self, code):
        self.code = code
        self.quit()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="volumeup-shell")
    ap.add_argument("--screen", default="now")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    app = App(a.screen, a.reason)
    app.run([sys.argv[0]])
    return app.code
