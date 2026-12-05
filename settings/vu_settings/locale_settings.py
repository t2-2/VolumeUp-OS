"""Language, time zone and regional formatting. Changes go through the whitelisted root helper."""
import datetime
import locale

from .util import run

HELPER = ["sudo", "-n", "/usr/local/sbin/volumeup-config-root"]
COMMON_TIMEZONES = ["Asia/Jerusalem", "UTC", "Europe/London", "Europe/Berlin", "America/New_York", "America/Los_Angeles"]


def set_language(code):
    if code not in ("he", "en"):
        raise ValueError(code)
    run(HELPER + ["language", code], timeout=30)


def set_timezone(tz):
    run(HELPER + ["timezone", tz], timeout=30)


def format_now(now=None):
    """Date and time in the active locale (he_IL: 24-hour clock, Hebrew day/month names)."""
    try:
        locale.setlocale(locale.LC_TIME, "")
    except locale.Error:
        pass
    now = now or datetime.datetime.now()
    return now.strftime("%A %d %B %Y, %H:%M")
