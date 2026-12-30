"""Game controllers: what Pads.kt tells about them.

pygame/joystick.py and pygame/_sdl2/controller.py show this to the games in
the way of pygame, so the gamepad.py of the games works as on a computer.
"""
from ledphone import phone

# The numbers of SDL, which pygame uses.
BUTTONS = {"a": 0, "b": 1, "x": 2, "y": 3, "back": 4, "guide": 5, "start": 6,
           "ls": 7, "rs": 8, "lb": 9, "rb": 10, "up": 11, "down": 12,
           "left": 13, "right": 14}
TRIGGERS = {"lt": 4, "rt": 5}           # the numbers of their axes
FULL = 32767
PUSHED = 0.5                             # a stick that somebody really moves


class Pad:
    def __init__(self, number: int, name: str) -> None:
        self.number, self.name = number, name
        self.down: set[int] = set()
        self.unread: set[int] = set()    # pressed, and nobody has looked yet
        self.hat: set[int] = set()       # the directional pad, as a hat
        self.axes = [0.0] * 6            # two sticks, then the triggers
        self.pulled: set[int] = set()    # triggers that are only buttons

    def button(self, number: int) -> bool:
        """A press counts once, even if it was over before the game looked."""
        fresh = number in self.unread
        self.unread.discard(number)
        return fresh or number in self.down or number in self.hat

    def axis(self, number: int) -> float:
        return 1.0 if number in self.pulled else self.axes[number]

    def let_go(self) -> None:
        self.pulled.clear()
        self.down.clear()
        self.unread.clear()
        self.hat.clear()
        self.axes = [0.0] * 6


found: list[Pad] = []


def by_number(number: int) -> Pad | None:
    return next((pad for pad in found if pad.number == number), None)


def let_go() -> None:
    """The app has lost the keys, so nothing is held any more."""
    for pad in found:
        pad.let_go()


def raw(number: int, what: str, rest: list[str]
        ) -> tuple[str, int, bool]:
    """A line from the phone. Returns "added", "removed" or "" with the
    index or number of the controller, and whether somebody uses it."""
    pad = by_number(number)
    if what == "+":
        if pad:
            return "", 0, False
        found.append(Pad(number, " ".join(rest)))
        return "added", len(found) - 1, False
    if pad is None:
        return "", 0, False
    if what == "-":
        found.remove(pad)
        return "removed", number, False
    if what == "B":
        if rest[0] in TRIGGERS:
            (pad.pulled.add if rest[1] == "1" else pad.pulled.discard)(
                TRIGGERS[rest[0]])
            return "", 0, rest[1] == "1"
        button = BUTTONS.get(rest[0])
        if button is None:
            return "", 0, False
        if rest[1] == "1":
            pad.down.add(button)
            pad.unread.add(button)
            return "", 0, True
        pad.down.discard(button)
        return "", 0, False
    numbers = [float(each) for each in rest]
    pad.axes = numbers[:6]
    across, down = numbers[6:8]
    hat = {BUTTONS[name] for name, on in (
        ("left", across < -PUSHED), ("right", across > PUSHED),
        ("up", down < -PUSHED), ("down", down > PUSHED)) if on}
    pad.unread |= hat - pad.hat
    pad.hat = hat
    return "", 0, bool(hat) or any(abs(far) > PUSHED for far in pad.axes)


def say(text: str, interrupt: bool) -> None:
    """Speech, but only one screen tells of a controller that comes or goes:
    not the menu or the Card Table behind a game."""
    from ledphone import gestures
    if text.startswith(("Controller connected", "Controller disconnected")) \
            and getattr(gestures.engine.app, "playing", None):
        return
    phone.host.say(text, interrupt)


def rumble(number: int, low: float, high: float, milliseconds: int) -> bool:
    return bool(phone.host.rumble(number, float(low), float(high),
                                  int(milliseconds)))


# ---- what the controllers of gamepad.py know -----------------------------
def controllers():
    """The Controllers of gamepad.py, once a game or menu uses them."""
    import sys
    module = sys.modules.get("gamepad")
    install = getattr(module, "install", None)
    return getattr(install, "controllers", None)


def events_for(page, events: list) -> list:
    """A list of this app is open over a game, or over the menu.

    gamepad.py works for the program behind it. Until the list closes, the
    buttons are for the list.
    """
    hands = controllers()
    if hands is None:
        return events
    app, folder = hands.app, hands.folder
    hands.app, hands.folder = page, ""
    try:
        out = []
        for event in events:
            out += [event, *hands.event(event)]
        return out + hands.poll()
    finally:
        hands.app, hands.folder = app, folder
