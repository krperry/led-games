"""The bridge between Python and the phone.

host is an object made by Host.kt, or a pretend one in the tests. Everything
that is drawn is written down in ops and texts first, and goes to the phone in
one piece when a picture is finished. That is much faster than one call for
each line and circle.
"""
import json
import os
from array import array
from pathlib import Path

SEPARATOR = "\x1f"
# What each entry in ops means. Host.kt has the same list.
(NEW, FREE, FILL, RECT, CIRCLE, LINE, POLYGON, ELLIPSE, ARC, BLIT, SCALED,
 TEXT, CLIP, SHOW, TURNED) = range(1, 16)
FLICKS = {"short": 5.0, "regular": 8.0, "long": 12.0}    # millimeters
PERCENT = (50, 75, 100, 125, 150, 175, 200, 250, 300, 350, 400)
SPEEDS = {"as in Android": 0.0,
          **{f"{number} percent": number / 100 for number in PERCENT}}
CHOICES = {"Speech speed": (tuple(SPEEDS), "as in Android"),
           "Flick length": (tuple(FLICKS), "regular"),
           "Left and right thumb": (("normal", "swapped"), "normal"),
           "Vibration": (("off", "on"), "off")}
TALKBACK = ("Please turn TalkBack off to play. It keeps the gestures for "
            "itself, and LED Games speaks without it. Hold both volume keys "
            "for three seconds.")
SUPPORT = "kperry@blinksoft.com"

host = None
ops = array("f")
texts: list[str] = []


def add(*numbers: float) -> None:
    ops.extend(numbers)


def send() -> None:
    """Draw all that was written down."""
    if ops:
        host.draw(ops.tobytes(), SEPARATOR.join(texts))
        del ops[:]
        texts.clear()


# ---- the choices for gestures --------------------------------------------
def settings_file() -> Path:
    return Path(os.environ.get("APPDATA", Path.home())) / "LED Games" \
        / "phone.json"


def load_settings() -> dict[str, str]:
    try:
        saved = json.loads(settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    chosen = {name: saved[name] if saved.get(name) in values else default
              for name, (values, default) in CHOICES.items()}
    voice = saved.get("Voice")           # "" is the one Android uses
    return {"Voice": voice if isinstance(voice, str) else "", **chosen}


def use_voice(chosen: dict[str, str]) -> None:
    """As chosen here, or else as in Android's settings."""
    host.setVoice(chosen["Voice"], SPEEDS[chosen["Speech speed"]])


def save_settings(chosen: dict[str, str]) -> None:
    path = settings_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = path.with_suffix(".new")
        new.write_text(json.dumps(chosen, indent=1), encoding="utf-8")
        os.replace(new, path)
    except OSError:
        pass                             # it still works for this session


# ---- the quick way to change the speech ----------------------------------
def voices() -> dict[str, str]:
    """The voices of this phone, and what to call them."""
    found = {"": "as in Android"}
    for line in host.voices().splitlines():
        name, words = line.split("\t")
        found[name] = words
    return found


def change_speed(step: int) -> None:
    """One step faster or slower, from the speed that is heard now."""
    chosen = load_settings()
    now = round(100 * (SPEEDS[chosen["Speech speed"]] or host.usualSpeed()))
    more = [n for n in PERCENT if (n > now if step > 0 else n < now)]
    if not more:
        host.say("Fastest." if step > 0 else "Slowest.", True)
        return
    new = more[0] if step > 0 else more[-1]
    chosen["Speech speed"] = f"{new} percent"
    save_settings(chosen)
    use_voice(chosen)
    host.say(f"Speed {new} percent.", True)


def change_voice(step: int) -> None:
    chosen, found = load_settings(), voices()
    names = list(found)
    place = names.index(chosen["Voice"]) if chosen["Voice"] in names else 0
    chosen["Voice"] = names[(place + step) % len(names)]
    save_settings(chosen)
    use_voice(chosen)
    host.say(f"Voice: {found[chosen['Voice']]}.", True)
