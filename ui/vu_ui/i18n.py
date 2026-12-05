"""Hebrew (default) / English UI strings. English text is the key; Hebrew is looked up from HE.
Placeholders use str.format names, e.g. _("Connected to {ssid}").format(ssid=...)."""
import os

DEFAULT = "he"
_lang = None

HE = {
    # navigation / chrome
    "Now Playing": "מנגן עכשיו", "Wi-Fi": "Wi‑Fi", "Bluetooth": "Bluetooth", "Audio": "שמע", "Display": "תצוגה",
    "Power": "חשמל", "Language": "שפה ואזור", "Hardware": "חומרה", "System": "מערכת", "Updates": "עדכונים",
    "Install": "התקנה", "Back to Music": "חזרה למוזיקה",
    # now playing
    "Nothing playing": "אין השמעה", "Play": "נגן", "Pause": "השהה", "Previous": "הקודם", "Next": "הבא",
    "Volume": "עוצמת שמע", "Open Library, Search and Queue": "ספרייה, חיפוש ותור ההשמעה",
    "Music player not running": "נגן המוזיקה אינו פועל",
    "Player control failed: {err}": "שליטה בנגן נכשלה: {err}", "Seek not supported: {err}": "דילוג בשיר אינו נתמך: {err}",
    # wifi
    "Scan for networks": "סרוק רשתות", "Scanning...": "סורק...", "Loading...": "טוען...",
    "Wi-Fi unavailable: {err}": "Wi‑Fi אינו זמין: {err}", "secured": "מוגנת", "open": "פתוחה",
    "Connectivity: {state}": "קישוריות: {state}", "Password for {ssid}:": "סיסמה עבור {ssid}:", "Password": "סיסמה",
    "Connecting to {ssid}...": "מתחבר אל {ssid}...", "Could not connect: {err}": "החיבור נכשל: {err}",
    "Connected to {ssid}": "מחובר אל {ssid}",
    # bluetooth
    "Scan for devices (8 s)": "סרוק התקנים (8 שניות)", "Bluetooth unavailable: {err}": "Bluetooth אינו זמין: {err}",
    "connected": "מחובר",
    "Tap a device to connect (pairs first if needed); tap a connected one to disconnect.":
        "הקש על התקן כדי להתחבר (יבוצע צימוד אם צריך); הקש על התקן מחובר כדי להתנתק.",
    "Working on {name}...": "מטפל ב-{name}...", "Failed: {err}": "נכשל: {err}",
    # audio / display
    "Mute / unmute": "השתק / בטל השתקה", "Output device": "התקן פלט", "Audio unavailable: {err}": "השמע אינו זמין: {err}",
    "Brightness": "בהירות", "Displays: {list}": "מסכים: {list}",
    "Screen rotation is fixed by the firmware/kernel panel orientation; runtime rotation is not available under Cage (see docs/LIMITATIONS.md).":
        "כיוון המסך נקבע על ידי הקושחה והליבה; סיבוב בזמן ריצה אינו זמין תחת Cage (ראה docs/LIMITATIONS.md).",
    # power
    "Battery: {text}": "סוללה: {text}", "No battery detected (mains powered)": "לא זוהתה סוללה (מחובר לחשמל)",
    "Power profile": "מצב צריכת חשמל", "Restart": "הפעל מחדש", "Shut down": "כבה", "Tap again to confirm": "הקש שוב לאישור",
    "charging": "בטעינה", "discharging": "נפרקת", "fully charged": "טעונה במלואה", "empty": "ריקה",
    "pending charge": "ממתינה לטעינה", "pending discharge": "ממתינה לפריקה", "unknown": "לא ידוע",
    "{h}h {m}m left": "נותרו {h} ש' {m} ד'",
    "power-saver": "חיסכון", "balanced": "מאוזן", "performance": "ביצועים",
    # language & region
    "Hebrew": "עברית", "English": "English", "Current time: {t}": "השעה הנוכחית: {t}", "Time zone": "אזור זמן",
    "Language changed; restarting the interface...": "השפה שונתה; הממשק יופעל מחדש...",
    "Keyboard: Hebrew and English, switch with Alt+Shift": "מקלדת: עברית ואנגלית, מעבר באמצעות Alt+Shift",
    "Interface language": "שפת הממשק", "Time zone set to {tz}": "אזור הזמן הוגדר ל-{tz}",
    # hardware report
    "Hardware report": "דוח חומרה", "Touchscreen": "מסך מגע", "Audio output": "פלט שמע", "Microphone": "מיקרופון",
    "Graphics": "כרטיס מסך", "Volume buttons": "כפתורי עוצמה", "Battery": "סוללה", "Sleep and resume": "שינה והתעוררות",
    "Keyboard and mouse": "מקלדת ועכבר", "USB": "USB", "Screen": "מסך",
    "tested": "נבדק", "detected_untested": "זוהה, לא נבדק", "driver_or_firmware_missing": "חסר דרייבר או קושחה",
    "not_detected": "לא זוהה", "Missing firmware: {list}": "קושחה חסרה: {list}",
    "Status: Tested = verified on a device by a person; Detected, untested = present but not verified.":
        "סטטוס: נבדק = אומת על מכשיר על ידי אדם; זוהה, לא נבדק = קיים אך לא אומת.",
    "Hardware report unavailable: {err}": "דוח החומרה אינו זמין: {err}",
    # system / recovery
    "Recovery": "שחזור", "Restart music player": "הפעל מחדש את נגן המוזיקה", "Restart audio": "הפעל מחדש את השמע",
    "Restart network": "הפעל מחדש את הרשת", "Restart Bluetooth": "הפעל מחדש את ה-Bluetooth",
    "Restart interface": "הפעל מחדש את הממשק", "Running: {act}...": "מריץ: {act}...", "Done": "בוצע",
    "Device: {x}": "מכשיר: {x}", "Kernel: {x}": "ליבה: {x}", "Memory: {a} MB free of {t} MB": "זיכרון: {a} MB פנוי מתוך {t} MB",
    "Disk free: {x} GB": "דיסק פנוי: {x} GB", "Uptime: {x} min": "זמן פעולה: {x} דקות",
    "Music client: {n} ({v})": "נגן מוזיקה: {n} ({v})",
    "Running from Live USB (nothing is written to the internal drive)": "פועל מ-Live USB (לא נכתב דבר לכונן הפנימי)",
    "Installed system": "מערכת מותקנת",
    # updates
    "Updates cover the music client (Sidra). Checks need an internet connection.":
        "העדכונים כוללים את נגן המוזיקה (Sidra). בדיקה דורשת חיבור לאינטרנט.",
    "Check for updates": "בדוק עדכונים", "Install update": "התקן עדכון", "Roll back to previous version": "חזור לגרסה הקודמת",
    "Working...": "מבצע...",
    # error screen
    "Connection lost": "החיבור אבד",
    "Apple Music needs an internet connection. Check Wi-Fi, then Retry.": "Apple Music דורש חיבור לאינטרנט. בדוק את ה-Wi‑Fi ונסה שוב.",
    "The music player stopped": "נגן המוזיקה נעצר",
    "It crashed repeatedly. Retry, or restart the player.": "הוא קרס מספר פעמים. נסה שוב או הפעל את הנגן מחדש.",
    "Music player unavailable": "נגן המוזיקה אינו זמין",
    "The configured music client is not installed or failed to start.": "נגן המוזיקה שהוגדר אינו מותקן או שלא הצליח לעלות.",
    "Something went wrong": "משהו השתבש", "Retry": "נסה שוב", "Network settings": "הגדרות רשת",
    "System settings": "הגדרות מערכת", "Still offline.": "עדיין לא מחובר.",
    # installer
    "Erase disk and install VolumeUp OS": "מחק את הדיסק והתקן את VolumeUp OS",
    "WARNING: the selected disk will be completely erased. All data on it, including ChromeOS Flex, will be permanently lost. Nothing is erased until you confirm here AND confirm again in the installer.":
        "אזהרה: הדיסק שנבחר יימחק לחלוטין. כל הנתונים עליו, כולל ChromeOS Flex, יאבדו לצמיתות. דבר לא יימחק עד שתאשר כאן ותאשר שוב במתקין.",
    "Choose the disk to erase:": "בחר דיסק למחיקה:", "Type the disk name ({name}) to confirm:": "הקלד את שם הדיסק ({name}) לאישור:",
    "No internal disk found": "לא נמצא דיסק פנימי", "Disk name does not match.": "שם הדיסק אינו תואם.",
    "In the installer choose 'Erase disk' and select {name}.": "במתקין בחר 'מחיקת דיסק' ובחר ב-{name}.",
    "Launching installer...": "מפעיל את המתקין...", "Disks: {err}": "דיסקים: {err}",
    "(removable - this may be the USB stick you booted from)": "(נתיק - ייתכן שזה ה-USB שממנו הפעלת)",
    # keyboard
    "Shift": "Shift", "space": "רווח", "Del": "מחק", "OK": "אישור", "HE/EN": "עב/EN",
}


def detect(env=None):
    env = os.environ if env is None else env
    for k in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        v = (env.get(k) or "").strip().lower()
        if v.startswith("he"):
            return "he"
        if v.startswith("en"):
            return "en"
    return DEFAULT


def set_language(code):
    global _lang
    _lang = code if code in ("he", "en") else DEFAULT


def language():
    global _lang
    if _lang is None:
        _lang = detect()
    return _lang


def is_rtl():
    return language() == "he"


def _(s):
    return HE.get(s, s) if language() == "he" else s
