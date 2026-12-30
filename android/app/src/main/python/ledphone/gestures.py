"""Turns touches into the key presses that the games already know.

layouts.py says what each gesture means. Here is only how a gesture is
recognized. The times come from the phone with each touch, so a slow moment
in a game cannot turn a flick into something else.
"""
import json
import math
import sys
import time
from collections import deque
from dataclasses import dataclass

import pygame as pg

from ledphone import layouts
from ledphone import pads
from ledphone import phone
from ledphone import reader
from ledphone import words
from ledphone.layouts import SHIFT, STRIP, Bind, Key, Layout, Zone

TAP = 0.7                    # a longer touch is no tap
DOUBLE = 0.35                # between the two taps of a double tap
SLIDE = 0.2                  # a finger that rests this long feels its way
LISTEN = 0.08                # before a key on the screen says its name
THREE = 0.5                  # and the third finger this much later
PAIR = 0.25                  # the second finger may come this much later
LOW = 0.6                    # the strip is low, so a flick there is shorter
EDGE = 1.5                   # Back so soon after a lost finger was a flick
QUIET = 4.0                  # then the questions start from the first again
CANCELS = "Taken back."


@dataclass(eq=False)
class Touch:
    zone: Zone
    layout: Layout
    began: float
    first: tuple[float, float]           # in pixels
    now: tuple[float, float]
    anchor: tuple[float, float]          # where the next flick starts
    state: str = "new"  # new, press, held, slide, pair or done
    bind: Bind | None = None             # what is held now
    way: str = ""
    strip: bool = False                  # it began on the top strip
    pair: "Pair | None" = None
    key: Key | None = None               # the key under a sliding finger
    row: int | None = None               # in a menu, where a slide began


@dataclass(eq=False)
class Pair:
    """Two fingers that make one gesture."""
    touches: list[Touch]
    began: float
    state: str = "new"                   # new, held or done
    bind: Bind | None = None
    way: str = ""


@dataclass
class Screen:
    """The size of the screen, and where the game's picture is on it."""
    w: float = 2400
    h: float = 1080
    mm: float = 16.0                     # pixels in a millimeter
    left: float = 480
    top: float = 0
    scale: float = 1.2                   # pixels of the screen for one of it


def direction(dx: float, dy: float, corners: bool = False) -> str:
    """With corners, a third of the circle is for the four diagonals."""
    if corners and min(abs(dx), abs(dy)) > 0.577 * max(abs(dx), abs(dy)):
        return ("down" if dy > 0 else "up") + (
            "right" if dx > 0 else "left")
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


class Engine:
    def __init__(self, folder: str = "") -> None:
        self.folder = folder
        self.events: deque = deque()
        self.touches: dict[int, Touch] = {}
        self.screen = Screen()
        self.settings = phone.load_settings()
        self.asked, self.asked_at = None, 0.0
        self.quiet_from = 0.0
        self.tap_at: float | None = None        # the first of two taps
        self.command: Key | None = None         # the last one that was heard
        self.command_tap: tuple[float, Key | None] = (-9.0, None)
        self.show_list = False
        self.show_more = False
        self.keyboard = False                   # was a key used last?
        self.pad = False                        # or a controller?
        self.shown = None                       # the keys on the screen
        self.looked = 0.0
        self.app = None
        self.back_at: float | None = None
        self.edge: tuple[float, Touch] | None = None  # lost to a Back swipe

    # ---- what comes out --------------------------------------------------
    def down(self, key: int, mod: int = 0) -> None:
        self.events.append(pg.event.Event(pg.KEYDOWN, key=key, mod=mod,
                                          unicode=""))

    def up(self, key: int, mod: int = 0) -> None:
        self.events.append(pg.event.Event(pg.KEYUP, key=key, mod=mod))

    def start(self, bind: Bind) -> None:
        """The gesture was made."""
        if self.settings["Vibration"] == "on":
            phone.host.vibrate()
        if bind.call is layouts.FIRE:
            self.down(pg.K_SPACE)
            self.down(bind.key)
            self.up(bind.key)
            self.up(pg.K_SPACE)
        elif bind.call is layouts.MORE:
            self.show_more = True
        elif bind.call:
            bind.call()
        else:
            self.down(bind.key, bind.mod)
            if bind.also:                # a diagonal is two arrows
                self.down(bind.also, bind.mod)
            if not bind.hold:
                self.lift(bind)

    def lift(self, bind: Bind) -> None:
        self.up(bind.key, bind.mod)
        if bind.also:
            self.up(bind.also, bind.mod)

    def finish(self, bind: Bind | None) -> None:
        if bind and bind.hold:
            self.lift(bind)

    def take_back(self, touch: Touch) -> None:
        """No shot. The other thumb goes on with what it was doing."""
        app = self.app
        app.let_go()
        for other in self.touches.values():
            if other is not touch and other.state == "held" and other.bind \
                    and other.bind.hold:
                self.down(other.bind.key, other.bind.mod)
        app.say(CANCELS)

    # ---- what comes in ---------------------------------------------------
    def raw(self, line: str) -> None:
        kind, *rest = line.split()
        if kind == "T":
            number, action = int(rest[0]), int(rest[1])
            x, y, when = float(rest[2]), float(rest[3]), int(rest[4]) / 1000
            self.keyboard = self.pad = False
            (self.touch_down, self.touch_move, self.touch_up,
             self.touch_lost)[action](number, x, y, when)
        elif kind == "K":
            self.hardware_key(int(rest[0]), rest[1] == "1", int(rest[2]))
        elif kind == "J":
            self.controller(int(rest[0]), rest[1], rest[2:])
        elif kind == "M":
            x, y = self.to_picture(float(rest[0]), float(rest[1]))
            what = pg.MOUSEBUTTONDOWN if rest[2] == "1" else pg.MOUSEBUTTONUP
            self.events.append(pg.event.Event(what, pos=(int(x), int(y)),
                                              button=1))
        elif kind == "W":                # the player came back to the app
            self.back_at = time.monotonic()
        elif kind == "N":                # a game ended, maybe with a new voice
            self.settings = phone.load_settings()
            phone.use_voice(self.settings)
        elif kind == "B":
            self.back()
        elif kind == "F":
            self.forget()
            pads.let_go()
            self.events.append(pg.event.Event(pg.WINDOWFOCUSLOST))
        elif kind == "S":
            numbers = [float(number) for number in rest]
            self.screen = Screen(*numbers)
            self.shown = None
        elif kind == "Q":
            self.events.append(pg.event.Event(pg.QUIT))

    def controller(self, number: int, what: str, rest: list[str]) -> None:
        """gamepad.py looks at the buttons by itself, through pygame. Here
        are only the events of one that comes or goes."""
        event, which, used = pads.raw(number, what, rest)
        if event == "added":
            self.events.append(pg.event.Event(pg.JOYDEVICEADDED,
                                              device_index=which))
        elif event == "removed":
            self.pad = self.pad and bool(pads.found)
            self.events.append(pg.event.Event(pg.JOYDEVICEREMOVED,
                                              instance_id=which))
        if used:
            self.pad, self.keyboard = True, False

    def hardware_key(self, code: int, pressed: bool, mods: int) -> None:
        """A keyboard works just as it does on a computer."""
        key = pg.keys.FROM_ANDROID.get(code)
        if key is None:
            return
        self.keyboard, self.pad = True, False
        if key == pg.K_F9:
            self.show_list = self.show_list or pressed
        elif pressed:
            self.down(key, mods)
        else:
            self.up(key, mods)

    def back(self) -> None:
        """Android's Back: Escape. In a menu, only back to the last page."""
        layout = self.layout()
        app = self.app
        edge, self.edge = self.edge, None
        if edge and time.monotonic() - edge[0] < EDGE and not layout.menu \
                and self.folder == "led-football" and not app.paused \
                and app.game.state != "over":
            self.edge_flick(edge[1])     # a thumb at the edge, not Back
        elif layout.menu or getattr(app, "practicing", False):
            self.down(pg.K_ESCAPE, SHIFT)
        elif self.folder == "led-football" and app.game.state == "live" \
                and not app.paused:
            self.down(pg.K_p)            # Escape would lose the game
        else:
            self.down(pg.K_ESCAPE)

    def edge_flick(self, touch: Touch) -> None:
        """Android took this flick for its Back swipe. Do it after all."""
        dx, dy = (touch.now[i] - touch.first[i] for i in (0, 1))
        if touch.state == "new" and (dx or dy):
            bind = touch.zone.binds.get(direction(dx, dy))
            if bind:
                self.start(bind)

    def forget(self) -> None:
        """Every finger is off the screen, and nothing is done."""
        self.touches.clear()
        self.tap_at = None

    # ---- places ----------------------------------------------------------
    @property
    def flick(self) -> float:
        """How far a finger must go, in pixels."""
        return phone.FLICKS[self.settings["Flick length"]] * self.screen.mm

    def reach(self, touch: Touch) -> float:
        """The same for this finger."""
        low = touch.strip and not touch.layout.menu
        return self.flick * (LOW if low else 1)

    def part(self, x: float, y: float) -> tuple[float, float]:
        """A place as parts of the screen, from 0 to 1."""
        return (min(max(x / self.screen.w, 0), 0.9999),
                min(max(y / self.screen.h, 0), 0.9999))

    def to_picture(self, x: float, y: float) -> tuple[float, float]:
        s = self.screen
        return (x - s.left) / s.scale, (y - s.top) / s.scale

    def layout(self) -> Layout:
        return layouts.for_app(self.app, self.folder, self.settings[
            "Left and right thumb"] == "swapped")

    # ---- fingers ---------------------------------------------------------
    def touch_down(self, number, x, y, when) -> None:
        layout = self.layout()
        across, height = self.part(x, y)
        strip = height < STRIP
        zone = layout.zone_at(across, height) or Zone("strip", (0, 0, 1, 1))
        touch = Touch(zone, layout, when, (x, y), (x, y), (x, y),
                      strip=strip)
        self.touches[number] = touch
        if strip or layout.menu:
            fingers = [other for other in self.touches.values()
                       if (layout.menu or other.strip)
                       and when - other.began < THREE and (
                           other.state in ("new", "slide")
                           or other.pair and other.pair.state == "new")]
            if len(fingers) == 3:        # they change the speech
                self.join_three(fingers, when)
                return
            if not layout.menu:
                return
        partner = self.partner(touch)
        if partner:
            self.join(partner, touch, when)
        elif "press" in zone.binds:
            touch.bind, touch.state = zone.binds["press"], "press"
            if any(other is not touch and other.state == "press"
                   and other.bind == touch.bind and other.bind.hold
                   for other in self.touches.values()):
                touch.state = "done"     # one finger holds it already
            else:
                self.start(touch.bind)

    def join_three(self, fingers: list[Touch], when: float) -> None:
        pair, zone = Pair(fingers, when), self.speech_zone()
        for touch in fingers:
            touch.state, touch.pair, touch.zone = "pair", pair, zone
            touch.anchor = touch.now

    def speech_zone(self) -> Zone:
        def change(what, step):
            def do():
                what(step)
                self.settings = phone.load_settings()
            return Bind(call=do)
        return Zone("speech", (0, 0, 1, 1), {
            "2up": change(phone.change_speed, 1),
            "2down": change(phone.change_speed, -1),
            "2right": change(phone.change_voice, 1),
            "2left": change(phone.change_voice, -1)},
            turn={"left": layouts.FROM_RIGHT_END,
                  "right": layouts.FROM_LEFT_END}.get(phone.host.upIs()))

    def partner(self, touch: Touch) -> Touch | None:
        """Another finger that has just come down in the same place."""
        if not (touch.zone.keys or touch.layout.menu
                or any(name[0] == "2" for name in touch.zone.binds)):
            return None
        for other in self.touches.values():
            if (other is not touch and other.zone.name == touch.zone.name
                    and (touch.layout.menu or not other.strip)
                    and (other.state == "new" or (
                        other.state == "slide"
                        and touch.began - other.began < PAIR))):
                return other
        return None

    def join(self, first: Touch, second: Touch, when: float) -> None:
        pair = Pair([first, second], when)
        for touch in pair.touches:
            touch.state, touch.pair = "pair", pair
            touch.anchor = touch.now
        hold = second.zone.binds.get("2hold")
        if hold:
            pair.state, pair.bind = "held", hold
            self.start(hold)

    def touch_move(self, number, x, y, when) -> None:
        touch = self.touches.get(number)
        if touch is None:
            return
        touch.now = x, y
        if touch.state == "pair":
            self.move_pair(touch.pair, when)
        elif touch.state in ("new", "held"):
            if touch.zone.keys and not touch.strip:
                self.feel_keys(touch, when)
            elif touch.layout.menu and when - touch.began >= SLIDE:
                self.feel_menu(touch)
            else:
                self.move_flick(touch, when)
        elif touch.state == "slide":
            if touch.layout.menu:
                self.feel_menu(touch)
            else:
                self.feel_keys(touch, when)

    def move_flick(self, touch: Touch, when: float) -> None:
        dx = touch.now[0] - touch.anchor[0]
        dy = touch.now[1] - touch.anchor[1]
        if math.hypot(dx, dy) < self.reach(touch):
            return
        way = direction(dx, dy, "upleft" in touch.zone.binds)
        if touch.zone.turn:
            way = touch.zone.turn[way]
        if touch.state == "held" and way == touch.way:
            touch.anchor = touch.now     # still the same way, only farther
            return
        if touch.strip and not (touch.layout.menu
                                and way in ("left", "right")):
            touch.state = "done"
            self.flick_strip(touch, way, when)
            return
        bind = touch.zone.binds.get(way)
        if touch.state == "held":
            if bind is None or not bind.hold:
                return
            self.finish(touch.bind)
        elif bind is None:
            touch.state = "done"
            return
        touch.state = "held" if bind.hold else "done"
        touch.bind, touch.way, touch.anchor = bind, way, touch.now
        self.start(bind)

    def move_pair(self, pair: Pair, when: float) -> None:
        if pair.state != "new":
            return
        dx, dy = (sum(touch.now[i] - touch.anchor[i]
                      for touch in pair.touches) / len(pair.touches) for i in (0, 1))
        if math.hypot(dx, dy) < self.reach(pair.touches[0]):
            return
        pair.way = direction(dx, dy)
        if pair.touches[0].zone.name == "speech" \
                and pair.touches[0].zone.turn:
            pair.way = pair.touches[0].zone.turn[pair.way]
        pair.state, pair.began = "done", when
        bind = pair.touches[0].zone.binds.get("2" + pair.way)
        if bind:
            self.start(bind)
            if "2" + pair.way + " long" in pair.touches[0].zone.binds:
                pair.state = "flicked"

    def touch_up(self, number, x, y, when) -> None:
        touch = self.touches.get(number)
        if touch is None:
            return
        self.touch_move(number, x, y, when)
        del self.touches[number]
        height = self.part(x, y)[1]
        quick = when - touch.began < TAP
        if touch.state == "press":
            if touch.bind.shot and height < STRIP:
                self.take_back(touch)
            else:
                self.finish(touch.bind)
        elif touch.state == "held":
            self.finish(touch.bind)
        elif touch.state == "pair":
            self.leave_pair(touch.pair, when)
        elif touch.zone.keys and not touch.strip:
            if touch.state != "done":
                self.type_key(touch, height, when)
        elif touch.state == "new" and quick:
            if touch.layout.menu:
                self.tap_menu(when)
            elif touch.strip:
                self.start(touch.layout.repeat)
            elif "tap" in touch.zone.binds:
                self.start(touch.zone.binds["tap"])

    def leave_pair(self, pair: Pair, when: float) -> None:
        if pair.state == "held":
            self.finish(pair.bind)
        elif pair.state == "new" and when - pair.began < TAP:
            bind = pair.touches[0].zone.binds.get("2tap")
            if bind:
                self.start(bind)
        pair.state = "done"

    def touch_lost(self, number, x, y, when) -> None:
        """Android took this finger for itself, for its own gesture."""
        touch = self.touches.pop(number, None)
        if touch is None:
            return
        if not touch.strip:
            touch.now = x, y
            self.edge = time.monotonic(), touch
        if touch.strip and touch.state == "new":
            # A flick down from the very edge also shows the status bar.
            if y - touch.first[1] > self.flick / 4:
                self.show_list = True
        elif touch.state == "press" and touch.bind.shot:
            self.take_back(touch)
        elif touch.state in ("press", "held"):
            self.finish(touch.bind)
        elif touch.pair and touch.pair.state == "held":
            touch.pair.state = "done"
            self.finish(touch.pair.bind)
        elif touch.pair:
            touch.pair.state = "done"

    # ---- the top strip ---------------------------------------------------
    def flick_strip(self, touch: Touch, way: str, when: float) -> None:
        if way == "up":
            self.start(Bind(pg.K_F1))
        elif way == "down":
            self.show_list = True
        elif touch.layout.questions:
            count = len(touch.layout.questions)
            step = 1 if way == "right" else -1
            if self.asked is None or when - max(
                    self.asked_at, self.quiet_from) > QUIET:
                self.asked = 0 if step > 0 else count - 1
            else:
                self.asked = (self.asked + step) % count
            self.asked_at = when
            self.start(touch.layout.questions[self.asked])

    # ---- keys on the screen ----------------------------------------------
    def key_at(self, touch: Touch) -> Key | None:
        x, y = self.part(*touch.now)
        for key in touch.zone.keys:
            left, top, right, bottom = key.box
            if left <= x < right and top <= y < bottom:
                return key
        return None

    def feel_keys(self, touch: Touch, when: float) -> None:
        if when - touch.began < LISTEN:
            return
        touch.state = "slide"
        key = self.key_at(touch)
        if key is not touch.key and (key is None or touch.key is None
                                     or key.label != touch.key.label):
            touch.key = key
            if key:
                phone.host.say(key.spoken, True)

    def type_key(self, touch: Touch, height: float, when: float) -> None:
        key = self.key_at(touch)
        if key is None or height < STRIP:
            return
        if not key.command:
            self.start(key.bind)
            return
        before, first = self.command_tap
        quick = when - touch.began < DOUBLE
        if quick and when - before < DOUBLE * 2:
            chosen = key if first and key.label == first.label \
                else self.command or key
            self.command_tap = (-9.0, None)
            self.start(chosen.bind)
            return
        if touch.state != "slide":
            phone.host.say(key.spoken, True)
        if quick:
            self.command_tap = when, key
        if not quick or self.command is None:
            self.command = key

    # ---- menus -----------------------------------------------------------
    def tap_menu(self, when: float) -> None:
        if self.tap_at is not None and when - self.tap_at <= DOUBLE:
            self.tap_at = None
            self.start(Bind(pg.K_RETURN))
        else:
            self.tap_at = when

    def single_tap(self) -> None:
        """Say the line again. In the sound quiz, play the sound again."""
        app = self.app
        if getattr(app, "page", "") == "Sound quiz":
            self.start(Bind(pg.K_SPACE))
        else:
            app.say(self.lines()[app.choice])

    def lines(self) -> list[str]:
        app = self.app
        return (app.page_items() if hasattr(app, "page_items")
                else app.lines())

    def row_at(self, x: float, y: float) -> tuple[int | None, float]:
        """The menu line at a place on the screen, and how high a line is."""
        app, count = self.app, len(self.lines())
        x, y = map(int, self.to_picture(x, y))
        if self.folder == "":
            return app.item_at(x, y), app.row_height
        if hasattr(getattr(app, "panel", None), "item_at"):
            return app.panel.item_at(x, y, count, app.choice), 44
        place = (x, y, count) if self.folder == "led-football" else (
            x, y, count, app.choice)
        return app.picture.item_at(*place), 52

    def reading(self) -> bool:
        """Is this a page of help, with one part at a time?"""
        app = self.app
        page = getattr(app, "page", "")
        return (page in getattr(app, "TEXTS", ())
                or page in ("How to play", "About"))

    def feel_menu(self, touch: Touch) -> None:
        """Say each line as the finger comes to it."""
        if not self.layout().menu:       # a game began under this finger
            touch.state = "done"
            return
        touch.state = "slide"
        if self.reading():
            return
        if hasattr(self.app, "row_at"):
            self.say_row(touch, self.app.row_at(
                *self.to_picture(*touch.now)))
            return
        row, height = self.row_at(*touch.first)
        if touch.row is None:
            if row is None:              # above or below the lines
                touch.first = touch.now
                return
            touch.row = row
        else:                            # a long menu moves under the finger
            row = touch.row + round((touch.now[1] - touch.first[1])
                                    / height / self.screen.scale)
        self.say_row(touch, row)

    def say_row(self, touch: Touch, row: int | None) -> None:
        if row is None:
            return
        app, lines = self.app, self.lines()
        row = max(0, min(row, len(lines) - 1))
        if row != app.choice or touch.key is None:
            touch.key = touch.key or Key((0, 0, 0, 0), "", "", Bind())
            if getattr(app, "welcoming", False):
                app.stop_welcome()
            app.choice = row
            app.say(lines[row])

    # ---- time ------------------------------------------------------------
    def tick(self, now: float) -> None:
        # Wait a little, as TalkBack also speaks when the phone opens.
        if self.back_at is not None and now - self.back_at > 1.0:
            self.back_at = None
            if phone.host.talkBackInTheWay():
                phone.host.say(phone.TALKBACK, True)
        if self.tap_at is not None and now - self.tap_at > DOUBLE \
                and not self.touches:
            self.tap_at = None
            if self.layout().menu:
                self.single_tap()
        if self.asked is not None and phone.host.speaking() \
                and now - self.asked_at < 2 * QUIET:
            self.quiet_from = now
        for touch in list(self.touches.values()):
            self.tick_touch(touch, now)
        if now - self.looked > 0.05:
            self.looked = now
            self.show_keys()

    def tick_touch(self, touch: Touch, now: float) -> None:
        age = now - touch.began
        pair = touch.pair
        if pair and pair.state == "flicked" and now - pair.began >= 0.5:
            pair.state = "done"
            self.start(touch.zone.binds["2" + pair.way + " long"])
        elif touch.state != "new":
            return
        elif touch.layout.menu:
            if age >= SLIDE:
                self.feel_menu(touch)
        elif touch.strip:
            if age >= touch.layout.stop.after:
                touch.state = "done"
                self.start(touch.layout.stop)
        elif touch.zone.keys:
            self.feel_keys(touch, now)
        elif "long" in touch.zone.binds:
            bind = touch.zone.binds["long"]
            if age >= bind.after:
                touch.state = "done"
                self.start(bind)

    def show_keys(self) -> None:
        """Draw the keys or the parts of the screen, for those who see."""
        layout = self.layout()
        boxes = [] if layout.menu else [[0, 0, 1, STRIP, ""]]
        for zone in layout.zones:
            if layout.menu:
                continue
            if zone.keys:
                boxes += [[*key.box, key.label] for key in zone.keys]
            else:
                boxes.append([*zone.box, zone.label])
        if boxes != self.shown:
            self.shown = boxes
            phone.host.showKeys(json.dumps(boxes))


# ---- the way in ----------------------------------------------------------
engine = Engine()


def find_app():
    """The game or menu that asks for events: it is the one in charge."""
    frame = sys._getframe(2)
    while frame:
        owner = frame.f_locals.get("self")
        if hasattr(owner, "running") and hasattr(owner, "say"):
            return owner
        frame = frame.f_back
    return None


def next_events(app=None) -> tuple[list, int]:
    """New events, and the Shift and Control keys that go with them."""
    if app is None:
        app = find_app()
    if app is None:
        return [], 0
    if app is not engine.app:
        engine.app = app
        engine.forget()
        words.follow(app, engine)
    for line in phone.host.take().splitlines():
        engine.raw(line)
    engine.tick(time.monotonic())
    if engine.show_list:
        engine.show_list = False
        if not isinstance(app, reader.ListPage):
            reader.show_gestures(app, engine)
    if engine.show_more:
        engine.show_more = False
        reader.show_more(app, engine)
    if not engine.events:
        return [], 0
    # A game asks for Shift only once for all of these, so stop at a change.
    mods, found = getattr(engine.events[0], "mod", 0), []
    while engine.events and getattr(engine.events[0], "mod", mods) == mods:
        found.append(engine.events.popleft())
    return found, mods
