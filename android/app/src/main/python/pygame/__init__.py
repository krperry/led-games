"""The parts of pygame that the LED games use, made for an Android phone.

The games are the same files as on Windows. This package takes the place of
pygame-ce there: surface.py draws, mixer.py plays, and the events here come
from a keyboard or from the gestures in gestures.py.
"""
import time as _time
from types import SimpleNamespace

from ledphone import phone
from ledphone.pads import BUTTONS as _BUTTONS
from . import joystick, mixer
from .keys import *  # noqa: F401,F403
from .keys import NAMES
from .mixer import Sound, error
from .rect import Rect
from .surface import (BLEND_ADD, BLEND_RGB_ADD, DISPLAY, SRCALPHA, Font,
                      Surface, draw, rotozoom, smoothscale)

QUIT, KEYDOWN, KEYUP = 256, 768, 769
MOUSEBUTTONDOWN, MOUSEBUTTONUP = 1025, 1026
WINDOWFOCUSLOST = 32786
JOYDEVICEADDED, JOYDEVICEREMOVED = 1541, 1542
(CONTROLLER_AXIS_LEFTX, CONTROLLER_AXIS_LEFTY, CONTROLLER_AXIS_RIGHTX,
 CONTROLLER_AXIS_RIGHTY, CONTROLLER_AXIS_TRIGGERLEFT,
 CONTROLLER_AXIS_TRIGGERRIGHT) = range(6)
for _name, _long in {
        "a": "A", "b": "B", "x": "X", "y": "Y", "back": "BACK",
        "guide": "GUIDE", "start": "START", "ls": "LEFTSTICK",
        "rs": "RIGHTSTICK", "lb": "LEFTSHOULDER", "rb": "RIGHTSHOULDER",
        "up": "DPAD_UP", "down": "DPAD_DOWN", "left": "DPAD_LEFT",
        "right": "DPAD_RIGHT"}.items():
    globals()[f"CONTROLLER_BUTTON_{_long}"] = _BUTTONS[_name]
RESIZABLE, FULLSCREEN = 16, 0x80000000

__all__ = ["BLEND_ADD", "BLEND_RGB_ADD", "Rect", "SRCALPHA", "Surface",
           "draw", "error", "joystick", "mixer"]


class _Event:
    def __init__(self, type: int, values=None, **more) -> None:
        self.type = type
        self.__dict__.update(values or {}, **more)

    def __repr__(self) -> str:
        return f"Event({self.__dict__})"


# ---- the window ----------------------------------------------------------
# The games draw a picture of their own size, and the phone stretches it.
_window: Surface | None = None


def _set_mode(size=(0, 0), _flags=0, *_, **__) -> Surface:
    global _window
    if not size[0]:                      # full screen: it always is
        size = _window.size if _window else (1200, 900)
    if _window is None or _window.size != tuple(size):
        _window = Surface(size, number=DISPLAY)
    return _window


def _flip() -> None:
    phone.add(phone.SHOW)
    phone.send()


display = SimpleNamespace(
    init=lambda: None, quit=lambda: None, set_mode=_set_mode, flip=_flip,
    update=lambda *_: _flip(), set_caption=lambda *_: None,
    set_icon=lambda *_: None, get_surface=lambda: _window,
    # High enough that every game chooses the full size of its picture.
    get_desktop_sizes=lambda: [(4000, 2000)])
transform = SimpleNamespace(
    smoothscale=smoothscale, scale=smoothscale, rotozoom=rotozoom,
    rotate=lambda surface, angle: rotozoom(surface, angle, 1))
image = SimpleNamespace(load=lambda _: Surface((1, 1)))
font = SimpleNamespace(
    init=lambda: None, quit=lambda: None, Font=Font,
    SysFont=lambda name, size, bold=False, italic=False: Font(
        name, size, bold))
sndarray = SimpleNamespace(make_sound=Sound)


# ---- keys, gestures and events -------------------------------------------
_mods = 0


def _get(*_, **__) -> list[_Event]:
    global _mods
    from ledphone import gestures                      # it needs our key numbers first
    events, _mods = gestures.next_events()
    return events


event = SimpleNamespace(Event=_Event, get=_get)
key = SimpleNamespace(
    set_repeat=lambda *_: None, get_mods=lambda: _mods,
    # Without the focus no button comes here, and pads.py has let go of all.
    get_focused=lambda: True,
    name=lambda number: NAMES.get(number, ""),
    key_code=lambda name: {word: number for number, word
                           in NAMES.items()}[name.lower()])


# ---- time ----------------------------------------------------------------
def _wait(milliseconds: int) -> int:
    """Rest, but wake up at once for a touch or a key.

    The games wait for one millisecond at a time. Four are still far less
    than anybody can hear, and use much less of the battery.
    """
    phone.host.rest(max(4, int(milliseconds)))
    return milliseconds


class _Clock:
    def __init__(self) -> None:
        self.before = _time.perf_counter()

    def tick(self, rate: float = 0) -> int:
        if rate:
            left = self.before + 1 / rate - _time.perf_counter()
            if left > 0:
                phone.host.rest(max(1, round(left * 1000)))
        now = _time.perf_counter()
        passed, self.before = now - self.before, now
        return round(passed * 1000)


time = SimpleNamespace(wait=_wait, delay=_wait, Clock=_Clock,
                       get_ticks=lambda: int(_time.monotonic() * 1000))


def init() -> tuple[int, int]:
    if not mixer.get_init():
        mixer.init()
    return 1, 0


def quit() -> None:
    if mixer.get_init():
        mixer.quit()
