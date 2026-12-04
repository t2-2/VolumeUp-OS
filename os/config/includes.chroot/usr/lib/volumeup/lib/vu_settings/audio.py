"""Audio output and volume through PipeWire/WirePlumber (wpctl, pw-dump)."""
import json
import re
from dataclasses import dataclass
from .util import run

SINK = "@DEFAULT_AUDIO_SINK@"


def parse_volume(text):
    m = re.search(r"Volume:\s*([0-9.]+)", text)
    if not m:
        raise ValueError(f"unexpected wpctl output: {text!r}")
    return float(m.group(1)), "[MUTED]" in text


def get_volume():
    return parse_volume(run(["wpctl", "get-volume", SINK]))


def set_volume(fraction):
    fraction = max(0.0, min(1.0, float(fraction)))
    run(["wpctl", "set-volume", SINK, f"{fraction:.2f}"])


def set_mute(muted):
    run(["wpctl", "set-mute", SINK, "1" if muted else "0"])


@dataclass
class Sink:
    id: int
    name: str
    description: str
    default: bool


def parse_sinks(pw_dump_json):
    objs = json.loads(pw_dump_json)
    default_name = None
    for o in objs:
        if o.get("type") == "PipeWire:Interface:Metadata":
            for e in o.get("metadata", []):
                if e.get("key") == "default.audio.sink" and isinstance(e.get("value"), dict):
                    default_name = e["value"].get("name")
    sinks = []
    for o in objs:
        if o.get("type") != "PipeWire:Interface:Node":
            continue
        p = (o.get("info") or {}).get("props", {})
        if p.get("media.class") == "Audio/Sink":
            name = p.get("node.name", "")
            sinks.append(Sink(o["id"], name, p.get("node.description", name), name == default_name))
    return sinks


def list_sinks():
    return parse_sinks(run(["pw-dump"], timeout=10))


def set_default_sink(sink_id):
    run(["wpctl", "set-default", str(int(sink_id))])
