"""Plays every kind of game of one folder with a controller that is not
there, and reports what it found as JSON. test_gamepad.py runs this.

    python tests/pad_tour.py led-chess
"""
import json
import os
import random
import sys
import tempfile
import types
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ["APPDATA"] = tempfile.mkdtemp()
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import pygame  # noqa: E402

import gamepad  # noqa: E402
import gamepad_keys  # noqa: E402

CENTER = (0.0, 0.0)
GAMES = Path(os.environ.get("LED_GAMES", HERE / "games"))


class FakePad:
    def __init__(self):
        self.buttons, self.left, self.right = set(), CENTER, CENTER
        self.lt = self.rt = 0.0
        self.shakes = []

    def read(self):
        return set(self.buttons), self.left, self.right, self.lt, self.rt

    def rumble(self, *how):
        self.shakes.append(how)


class Tour:
    """An app of the game, with a controller and a clock that we move."""

    def __init__(self, folder):
        self.folder, self.now, self.said, self.keys = folder, 0.0, [], []
        script = GAMES / folder / "main.py"
        sys.path.insert(0, str(script.parent))
        module = types.ModuleType("the_game")
        module.__file__ = str(script)
        sys.modules["__main__"] = sys.modules["the_game"] = module
        exec(compile(script.read_bytes(), str(script), "exec"),
             module.__dict__)
        self.module = module
        self.app = module.App(
            speak=lambda text, interrupt=True: self.said.append(text))
        self.app.deaf = 0.0
        self.pads = [FakePad(), FakePad()]
        self.control = gamepad.Controllers(
            folder, lambda: self.now,
            gamepad.Vibration(Path(tempfile.mkdtemp()) / "c.json"))
        self.control.hands = {0: gamepad.Hand(self.pads[0])}
        self.control.meet(self.app)
        self.control.focused = True      # the window is open already
        self.app.welcoming = False
        self.app.pending.clear()

    def two(self):
        self.control.hands[1] = gamepad.Hand(self.pads[1])

    def step(self, seconds=0.02):
        self.now += seconds
        for event in self.control.poll():
            self.keys.append((event.type == pygame.KEYDOWN, event.key,
                              event.mod))
            if hasattr(self.app, "handle"):
                self.app.handle(event)
            elif event.type == pygame.KEYDOWN:
                extra = ([bool(event.mod & pygame.KMOD_SHIFT)]
                         if self.folder == "led-football" else [])
                self.app.key(event.key, *extra)
            elif hasattr(self.app, "key_up"):
                self.app.key_up(event.key)
        self.app.update(seconds)

    def push(self, name, pad=0, hold=0.02):
        """Press a button or push a stick, and let go."""
        pad = self.pads[pad]
        side, _, way = name.rpartition(" ")
        ways = {"left": (-1, 0), "right": (1, 0), "up": (0, -1),
                "down": (0, 1)}
        if side in ("left", "right"):
            point = tuple(sum(ways[each][i] * 0.9 for each in way.split("+"))
                          for i in (0, 1))
            setattr(pad, side, point)
        elif name in ("lt", "rt"):
            setattr(pad, name, 1.0)
        else:
            pad.buttons.add(name)
        self.keys.clear()
        self.step(hold)
        found = list(self.keys)
        pad.buttons.discard(name)
        pad.left = pad.right = CENTER
        pad.lt = pad.rt = 0.0
        self.step()
        return [key for down, key, _ in found if down]

    # ---- starting --------------------------------------------------------
    def lines(self):
        """Every line that starts a game, by the type of game."""
        app = self.app
        if hasattr(app, "PLAYS"):
            return [("", line) for line in app.PLAYS]
        if hasattr(app, "GAMES"):
            return [(kind, line) for kind, names in app.GAMES.items()
                    for line in names]
        if self.folder == "led-baseball":
            return [("", "Classic PRO 1"), ("", "Batting practice")]
        return [("", "Play")]

    def start(self, kind, line):
        app = self.app
        app.pending.clear()
        if self.folder == "led-football":
            app.start()
        elif self.folder == "led-baseball":
            app.page = "Main menu" if line.startswith("Classic") \
                else "Practice"
            app.choice = self.module.PAGES[app.page].index(line)
            app.choose()
        elif hasattr(app, "PLAYS"):
            app.start_play(line, 1)
        else:
            if kind and "Game type" in app.options:
                app.set_option("Game type", kind)
            app.actions()[line]()
            if app.page == "Are you sure?":      # about a saved game
                app.choice = 1
                app.choose()
        app.count_in = 0.0
        self.control.notice_state()


def tour(folder):
    trip = Tour(folder)
    app, problems, shakes = trip.app, [], 0
    # The menu: down, up, and into the help and its page.
    if folder == "led-lantern":          # its own pad.py does the rest
        trip.control.folder = ""
    trip.push("down")
    trip.push("left up")
    if app.choice != 0:
        problems.append("the pad and the stick do not move in the menu")
    pages = getattr(app, "pages", None) or trip.module.PAGES
    help_lines = pages["Help"]
    if gamepad_keys.PAGE not in help_lines:
        problems.append("no page in the Help menu")
    app.page, app.choice = "Help", help_lines.index(gamepad_keys.PAGE)
    trip.push("a")
    if app.page != gamepad_keys.PAGE or len(app.page_items()) < 3:
        problems.append("the page does not open")
    trip.push("a")                       # nothing to choose there
    trip.push("down")
    if app.choice != 1:
        problems.append("the page cannot be read")
    trip.push("b")
    if app.page != "Help":
        problems.append(f"B does not go back, but to {app.page}")

    trip.control.folder = folder
    chance = random.Random(1)
    modes = set()
    if folder != "led-card-table":
        for kind, line in trip.lines():
            trip.start(kind, line)
            if not trip.control.in_game:
                problems.append(f"{line} did not start")
                continue
            mode = trip.control.mode()
            if not mode:
                problems.append(f"{line} has no buttons")
                continue
            modes.add(mode.title)
            problems += check_mode(trip, line, mode)
            # Everything at random, for errors and for keys left down.
            names = [*gamepad_keys.BUTTONS, "ls", "rs", *gamepad_keys.WAYS,
                     *(f"{side} {way}" for side in ("left", "right")
                       for way in (*gamepad_keys.WAYS, "left+up"))]
            for _ in range(120):
                if not trip.control.in_game:
                    trip.start(kind, line)
                trip.push(chance.choice(names), hold=chance.choice(
                    (0.02, 0.02, 0.3)))
            hand = trip.control.hands[0]
            if hand.keys or hand.down:
                problems.append(f"{line}: keys stay down: {hand.keys}")
            if not trip.control.in_game:
                trip.start(kind, line)
            shakes += len(trip.pads[0].shakes)
            trip.push("start")
            if folder == "led-lantern":
                continue
            if folder == "led-football":
                if not app.paused and app.game.state != "over":
                    problems.append("Start does not pause")
            elif app.page != "Game menu":
                problems.append(f"{line}: Start leads to {app.page}")
    print(json.dumps({"problems": problems, "modes": sorted(modes),
                      "shakes": shakes}))


def check_mode(trip, line, mode):
    """Can each key that asks something be pressed? Has all words?"""
    problems = []
    reach = {key for key, _ in mode.more}
    for name, (key, words) in mode.binds.items():
        if not words:
            problems.append(f"{line}: no words for {name}")
        if isinstance(key, str):
            reach.add(key)
    now = getattr(trip.app, "now", None)
    maker = now if hasattr(now, "questions") else getattr(
        trip.app, "original", None)
    if hasattr(maker, "questions"):
        reach |= {char.lower() for char in mode.chars}
        codes = {gamepad.key_code(key) for key in reach if key != "shift"}
        if trip.folder == "led-football-advanced":
            codes.add(pygame.K_d)        # Y after the snap
        asks = maker.questions()
        # Two keys may ask the same.
        found = [asks[key] for key in codes if key in asks]
        lost = {key for key in asks if key not in codes
                and asks[key] not in found}
        if trip.folder == "led-boxing":
            lost.discard(pygame.K_p)        # G tells it too
        if lost:
            problems.append(f"{line}: no way to press "
                            f"{sorted(map(pygame.key.name, lost))}")
    # Every line of the right stick, and pressing it.
    for i, (key, words) in enumerate(mode.more):
        if key in ("escape", "enter"):
            continue
        trip.control.at_more = i - 1
        trip.push("right down")
        if trip.control.in_game and (
                not trip.said or words not in trip.said[-3:]):
            problems.append(f"{line}: the stick does not say {words}")
        trip.keys.clear()
        if trip.control.in_game:
            pressed = trip.push("rs")
            if pressed != [gamepad.key_code(key)]:
                problems.append(f"{line}: {words}: {pressed}")
        if not trip.control.in_game:
            break
    return problems


def two(folder, line):
    """Two players, each with a controller: what A and left press."""
    trip = Tour(folder)
    for option in ("Players", "Boxers"):
        if option in trip.app.options:
            trip.app.set_option(option, trip.app.options[option][0][1])
    trip.two()
    kind = next(kind for kind, name in trip.lines() if name == line)
    trip.start(kind, line)
    team = getattr(trip.app.game, "team", 0)
    print(json.dumps({"team": team, "keys": [
        [pygame.key.name(key) for name in ("a", "left")
         for key in trip.push(name, pad)] for pad in (0, 1)]}))


if __name__ == "__main__":
    if sys.argv[2:3] == ["--two"]:
        two(sys.argv[1], " ".join(sys.argv[3:]))
    else:
        tour(sys.argv[1])
