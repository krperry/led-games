"""What each gesture does, in every game. GESTURES.md says it in words.

A Layout divides the screen into zones. Each zone has a Bind for each of its
gestures: "press", "tap", "up", "down", "left", "right", "long", and the same
with two fingers: "2tap", "2up", "2hold" and so on. A layout is made again for
every touch, so it can follow the state of the game.
"""
from dataclasses import dataclass, field
from typing import Any, Callable

import pygame as pg

STRIP = 0.15                             # about a centimeter, at the top
SHIFT = 1                                # pygame's number for left Shift


@dataclass(frozen=True)
class Bind:
    """A gesture presses this key, or calls this."""
    key: int = 0
    hold: bool = False                   # the key stays down until you lift
    mod: int = 0
    shot: bool = False                   # can be taken back on the strip
    after: float = 0.5                   # seconds, for "long"
    call: Callable | None = None
    also: int = 0                        # a second key at the same time


@dataclass
class Key:
    """One key of a keyboard or number pad on the screen."""
    box: tuple[float, float, float, float]
    label: str
    spoken: str
    bind: Bind
    command: bool = False                # wants a double tap


@dataclass
class Zone:
    name: str
    box: tuple[float, float, float, float]
    binds: dict[str, Bind] = field(default_factory=dict)
    keys: list[Key] = field(default_factory=list)
    turn: dict[str, str] | None = None   # for a player at the short end
    label: str = ""                      # shown on the screen


@dataclass
class Layout:
    zones: list[Zone]
    questions: list[Bind] = field(default_factory=list)
    repeat: Bind = Bind(pg.K_BACKSPACE)
    stop: Bind = Bind(pg.K_ESCAPE, mod=SHIFT)
    menu: bool = False
    swapped: bool = False                # the thumbs have changed places

    def zone_at(self, x: float, y: float) -> Zone | None:
        for zone in self.zones:
            left, top, right, bottom = zone.box
            if left <= x < right and top <= y < bottom:
                return zone
        return None


def keys(*names: int, **more) -> list[Bind]:
    return [Bind(name, **more) for name in names]


def ask(letters: str) -> list[Bind]:
    return keys(*(ord(letter) for letter in letters.lower()))


def arrows(hold: bool, ways="up down left right") -> dict[str, Bind]:
    return {way: Bind(getattr(pg, f"K_{way.upper()}"), hold)
            for way in ways.split()}


SPACE, ENTER = Bind(pg.K_SPACE), Bind(pg.K_RETURN)
PRESS = {"press": Bind(pg.K_SPACE, True)}
SHOT = {"press": Bind(pg.K_SPACE, True, shot=True)}
STEP, WALK = arrows(False), arrows(True)
SIDES, SIDES_HELD = arrows(False, "left right"), arrows(True, "left right")


def halves(left: dict, right: dict, questions, **more) -> Layout:
    if not isinstance(questions, list):
        questions = ask(questions)
    return Layout([Zone("left", (0, STRIP, 0.5, 1), left),
                   Zone("right", (0.5, STRIP, 1, 1), right)],
                  questions, **more)


# ---- keyboards on the screen ---------------------------------------------
def pad(rows, box, bind=lambda char: Bind(ord(char.lower()))) -> list[Key]:
    """Keys in rows. A space in a row is an empty place."""
    left, top, right, bottom = box
    height, found = (bottom - top) / len(rows), []
    for i, row in enumerate(rows):
        width = (right - left) / len(row)
        found += [Key((left + n * width, top + i * height,
                       left + (n + 1) * width, top + (i + 1) * height),
                      char, char, bind(char))
                  for n, char in enumerate(row) if char != " "]
    return found


def commands(names, box, column: bool) -> list[Key]:
    left, top, right, bottom = box
    size, found = 1 / len(names), []
    for i, (words, key) in enumerate(names):
        a, b = i * size, (i + 1) * size
        place = ((left, top + a * (bottom - top), right,
                  top + b * (bottom - top)) if column else
                 (left + a * (right - left), top, left + b * (right - left),
                  bottom))
        found.append(Key(place, words, words, Bind(key), True))
    return found


TYPING = {"2right": ENTER, "2left": Bind(pg.K_BACKSPACE), "2tap": SPACE,
          "2up": Bind(pg.K_UP), "2down": Bind(pg.K_DOWN)}


# ---- the games -----------------------------------------------------------
def auto_race(app, g, original):
    if original:
        return halves(SIDES, {"tap": SPACE, **arrows(False, "up down")},
                      "dlsg")
    return halves(SIDES_HELD, {
        "tap": SPACE, **arrows(True, "up down"),
        "left": Bind(pg.K_g), "right": Bind(pg.K_g)}, "tslvk")


def baseball(app, g, original):
    if g.state in ("half", "over"):
        left = {"tap": ENTER}
    elif g.state == "ready":
        left = {"tap": Bind(pg.K_p)}
    else:
        left = {"press": Bind(pg.K_r, True)}
    return halves(left, PRESS, "scbikg", repeat=Bind(pg.K_t))


def basketball(app, g, original):
    if original:
        return halves(STEP, PRESS, "ldtbcsg")
    return halves(WALK, {"press": Bind(pg.K_r)} if g.state == "loose"
                  else SHOT, "dltbcskg")


def bowling(app, g, original):
    if original:
        return halves(SIDES, {"tap": SPACE, "left": Bind(pg.K_a, True),
                              "right": Bind(pg.K_d, True)}, "psflg")
    side = ({"left": Bind(pg.K_a), "right": Bind(pg.K_d)}
            if g.state == "roll" else SIDES)
    return halves({**side, "down": Bind(pg.K_DOWN)}, SHOT, "psfkg")


# Where "up" is for a player who sits at a short end of a phone that lies
# flat: toward the other player.
FROM_LEFT_END = {"right": "up", "left": "down", "up": "left", "down": "right"}
FROM_RIGHT_END = {"left": "up", "right": "down", "down": "left",
                  "up": "right"}


def boxing(app, g, original):
    if not original:
        return halves(WALK, {
            "tap": SPACE, "up": Bind(pg.K_z), "down": Bind(pg.K_x, True),
            "left": Bind(pg.K_c), "right": Bind(pg.K_v)}, "lpestk")
    if not getattr(original, "two", False):
        return halves(STEP, {"tap": SPACE, "down": Bind(pg.K_x, True)},
                      "lpstg")
    start = g.state in ("ready", "over")

    def fists(up, down, left, right, punch, block):
        return {"up": Bind(up), "down": Bind(down), "left": Bind(left),
                "right": Bind(right), "tap": SPACE if start else Bind(punch),
                "2hold": Bind(block, True)}
    return Layout([
        Zone("left end", (0, STRIP, 0.5, 1), fists(
            pg.K_w, pg.K_s, pg.K_a, pg.K_d, pg.K_f, pg.K_g),
            turn=FROM_LEFT_END),
        Zone("right end", (0.5, STRIP, 1, 1), fists(
            pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_PERIOD,
            pg.K_COMMA), turn=FROM_RIGHT_END)], ask("1234"))


def say_again(app) -> Bind:
    """Where Backspace takes a letter back, say the last message like this."""
    return Bind(call=lambda: app.say(app.message))


QWERTY = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")


def brain_baffler(app, g, original):
    questions = keys(pg.K_F2, pg.K_F6, pg.K_F5)
    more = {"questions": questions, "repeat": Bind(pg.K_F4)}
    if original:
        typing = g.state in g.typing
        digits = g.digits
        row = (("Buy a letter", pg.K_F3), ("New scramble", pg.K_F7),
               ("Give up", pg.K_F8))
    else:
        typing = g.state == "play"
        digits = typing and g.turn.kind == "Echo memory" and g.rules.digits
        row = (("Hint", pg.K_F3), ("Give up", pg.K_F8))
    if typing:
        rows = ("123", "456", "789", " 0 ") if digits else QWERTY
        return Layout([Zone("keys", (0, STRIP, 1, 1), TYPING,
                            pad(rows, (0, STRIP, 1, 0.85))
                            + commands(row, (0, 0.85, 1, 1), False))], **more)
    two = {name: TYPING[name] for name in ("2right", "2left", "2tap")}
    left, right = Bind(pg.K_a), Bind(pg.K_l)
    if g.state == "vote":
        left, right = Bind(pg.K_y), Bind(pg.K_n)
    return Layout([
        Zone("left half", (0, STRIP, 0.5, 1), {"tap": left, **two}),
        Zone("right half", (0.5, STRIP, 1, 1), {"tap": right, **two})],
        **more)


def codebreaker(app, g, original):
    if original:
        rows = ("123", "456", "789", " 0 ")
        column = (("Clear all", pg.K_DELETE), ("Use as code", pg.K_p),
                  ("Reveal the code", pg.K_r))
        two, questions = {**TYPING, "2tap": Bind(pg.K_s)}, "sa"
    else:
        rows = ("123", "456", "7  ", " 0 ")
        column = (("Hint", pg.K_h),)
        two, questions = TYPING, "safc"
    two = {**two, "2up long": Bind(pg.K_HOME), "2down long": Bind(pg.K_END)}
    return Layout([Zone("keys", (0, STRIP, 1, 1), two,
                        pad(rows, (0, STRIP, 0.75, 1))
                        + commands(column, (0.75, STRIP, 1, 1), True))],
                  ask(questions), say_again(app))


def fencing(app, g, original):
    return halves({**SIDES_HELD, "up": Bind(pg.K_w), "down": Bind(pg.K_q)},
                  {"tap": SPACE, "up": Bind(pg.K_z),
                   "down": Bind(pg.K_x, True), "left": Bind(pg.K_c)},
                  "lpestk")


def football(app, g, original):
    ahead = Bind(pg.K_RIGHT if g.team == 0 else pg.K_LEFT)
    return halves({
        **STEP, "tap": ENTER if g.state == "over" else Bind(pg.K_s),
        "long": Bind(pg.K_k, after=1.0), "2tap": Bind(pg.K_F2),
        **{"2" + way: Bind(bind.key, mod=SHIFT)
           for way, bind in STEP.items()}},
        {"press": ahead}, "c", repeat=Bind(pg.K_r),
        stop=Bind(pg.K_p, after=1.0))


def golf(app, g, original):
    if original:
        return halves({}, SHOT, "dblhsg")
    return halves({
        **STEP, "2left": Bind(pg.K_LEFT, mod=SHIFT),
        "2right": Bind(pg.K_RIGHT, mod=SHIFT)}, SHOT,
        ask("dblcwhs") + keys(pg.K_TAB, pg.K_g))


def columns(binds: list[dict], shared: dict, names, questions) -> Layout:
    size = 1 / len(binds)
    return Layout([
        Zone(f"column {i + 1}", (i * size, STRIP, (i + 1) * size, 1),
             {**shared, **bind}, label=names[i])
        for i, bind in enumerate(binds)], ask(questions))


def gravity(app, g, original):
    if original:
        names = ("Left", "Middle", "Right")
        if g.state == "over":
            return columns([{"tap": ENTER}] * 3, {}, names, "lts")
        return columns([{"press": Bind(key, True)} for key in (
            pg.K_LEFT, pg.K_DOWN, pg.K_RIGHT)], {}, names, "lts")
    names, tracks = "1234", [pg.K_a, pg.K_s, pg.K_d, pg.K_f]
    if g.state != "play":
        return columns([{"tap": ENTER}] * 4, {}, names, "pmg")
    if g.rules.mode == "Bounce relay":
        return columns([{"press": Bind(key)} for key in tracks], {}, names,
                       "pmg")
    shared = dict(SIDES)
    if g.rules.mode == "Docking rings":
        shared["down"] = SPACE
    return columns([{"tap": Bind(key)} for key in tracks], shared, names,
                   "pmg")


def hockey(app, g, original):
    if original:
        return halves(STEP, PRESS, "ldbncsg")
    questions = "dlgtnsk"
    if g.state == "face" and not g.solo:
        return Layout([
            Zone("left half", (0, STRIP, 0.5, 1), {"press": Bind(pg.K_q)},
                 label="Home"),
            Zone("right half", (0.5, STRIP, 1, 1), {"press": Bind(pg.K_p)},
                 label="Visitor")], ask(questions))
    return halves({**WALK, "2tap": Bind(pg.K_x), "2up": Bind(pg.K_b)},
                  {"press": Bind(pg.K_p)} if g.state == "loose" else SHOT,
                  questions)


def karate(app, g, original):
    return halves(WALK, {
        "tap": SPACE, "up": Bind(pg.K_z), "down": Bind(pg.K_x, True),
        "left": Bind(pg.K_c), "right": Bind(pg.K_v), "2up": Bind(pg.K_e),
        "2down": Bind(pg.K_q)}, "lpstk")


def lantern(app, g, original):
    return halves({**WALK, "2hold": Bind(pg.K_f, True)}, PRESS, "dgelsk")


def ski_slalom(app, g, original):
    if original:
        return halves(SIDES, {"tap": SPACE, **arrows(False, "up down")},
                      "dlsg")
    return halves(SIDES_HELD, {
        "tap": SPACE, **arrows(True, "up down"),
        "2tap": Bind(pg.K_r if g.state == "over" else pg.K_p)}, "glvsk")


def soccer(app, g, original):
    if original:
        return halves(STEP, PRESS, "ldbtcsg")
    return halves({**WALK, "2tap": Bind(pg.K_x)},
                  {"press": Bind(pg.K_p)} if g.state == "loose" else SHOT,
                  "dlgtsk")


def space_defense(app, g, original):
    if original:
        return halves(SIDES, PRESS, "dlsg")
    return halves({**SIDES, "up": Bind(pg.K_UP)}, {
        "press": Bind(pg.K_SPACE if g.state == "play" else pg.K_RETURN)},
        "lehs")


def street_fighting(app, g, original):
    return halves(WALK, {
        "tap": SPACE, "up": Bind(pg.K_z), "down": Bind(pg.K_x, True),
        "left": Bind(pg.K_c)}, "dgblestk")


def sub_chase(app, g, original):
    if original:
        return halves(STEP, PRESS, "tblsg")
    # While the right thumb aims, a flick moves the aim by one place.
    return halves({**(WALK if g.aim is None else STEP),
                   "tap": Bind(pg.K_p), "2tap": Bind(pg.K_t)}, SHOT, "gilahs")


def tank_battle(app, g, original):
    if original:
        def fire(way):
            return Bind(getattr(pg, f"K_{way.upper()}"), call=FIRE)
        return halves(STEP, {"tap": SPACE, **{
            way: fire(way) for way in STEP}}, "emlsg")
    return halves(WALK, {"tap": SPACE, "left": Bind(pg.K_z),
                         "right": Bind(pg.K_x)}, "dmglhsk")


FIRE = object()        # in place of a call: the arrow while Space is down
MORE = object()        # and this opens the list of the other actions


def wrestling(app, g, original):
    return halves(WALK, {
        "tap": SPACE, "up": Bind(pg.K_z), "down": Bind(pg.K_x),
        "left": Bind(pg.K_c)}, "plestk")


GAMES = {
    "led-auto-race": auto_race, "led-baseball": baseball,
    "led-basketball": basketball, "led-bowling": bowling,
    "led-boxing": boxing, "led-word-arcade": brain_baffler,
    "led-codebreaker": codebreaker, "led-fencing": fencing,
    "led-football": football, "led-golf": golf, "led-gravity": gravity,
    "led-hockey": hockey, "led-karate": karate,
    "led-lantern": lantern,
    "led-ski-slalom": ski_slalom, "led-soccer": soccer,
    "led-space-defense": space_defense,
    "led-street-fighting": street_fighting, "led-sub-chase": sub_chase,
    "led-tank-battle": tank_battle, "led-wrestling": wrestling}


# ---- menus and practice --------------------------------------------------
MENU = Layout([Zone("menu", (0, 0, 1, 1), {
    "right": Bind(pg.K_DOWN), "down": Bind(pg.K_DOWN),
    "left": Bind(pg.K_UP), "up": Bind(pg.K_UP),
    "2left": Bind(pg.K_ESCAPE, mod=SHIFT),
    "2up": Bind(pg.K_HOME), "2down": Bind(pg.K_END)})], menu=True)


def practice(tell: Callable[[str], None]) -> Layout:
    """Nothing happens here except that each gesture says its name."""
    names = {"tap": "tap", "long": "hold", "2tap": "two-finger tap",
             **{way: f"flick {way}" for way in STEP},
             **{"2" + way: f"two-finger flick {way}" for way in STEP}}

    def side(name):
        return {gesture: Bind(call=lambda text=f"{name} side: {words}.":
                              tell(text))
                for gesture, words in names.items()}
    return halves(side("Left"), side("Right"), [
        Bind(call=lambda: tell("Top strip: a question."))],
        repeat=Bind(call=lambda: tell("Top strip: tap.")),
        stop=Bind(pg.K_ESCAPE, mod=SHIFT))


def for_app(app: Any, folder: str, swapped: bool = False) -> Layout:
    """The layout for this moment."""
    if getattr(app, "practicing", False):
        layout = practice(app.say)
    elif getattr(app, "page", "") != "game" or not getattr(app, "game", None):
        return MENU
    else:
        original = getattr(app, "original", None)
        from ledphone import plays           # it needs this file first
        layout = plays.layout(app, folder) if folder in plays.SPECS \
            else GAMES[folder](app, app.game, original)
    if swapped:
        layout.swapped = True
        for zone in layout.zones:
            if zone.name in ("left", "right"):
                zone.box = ((0.5, STRIP, 1, 1) if zone.name == "left"
                            else (0, STRIP, 0.5, 1))
    return layout
