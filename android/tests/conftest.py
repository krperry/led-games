"""A pretend phone, so the real games can be played here without one.

Run from the main folder: uv run pytest android/tests
"""
import array
import atexit
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path

import pytest

ANDROID = Path(__file__).resolve().parent.parent
REPO = ANDROID.parent
PYTHON = ANDROID / "app" / "src" / "main" / "python"
sys.path.insert(0, str(PYTHON))          # our pygame before the real one

sys.path.insert(0, str(ANDROID))
sys.path.append(str(REPO))               # gamepad.py, as on the phone

# gamepad.py looks for its settings as soon as it is loaded. The tests must
# never write into those of the person at this computer.
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="led-games-tests-")
atexit.register(shutil.rmtree, os.environ["APPDATA"], ignore_errors=True)

from ledphone import runner  # noqa: E402

runner.read_hints_late()                 # as on the phone

import gamepad  # noqa: E402
import stage_android  # noqa: E402
from ledphone import phone  # noqa: E402
from ledphone import plays  # noqa: E402

FOLDERS = stage_android.folders()
TABLE = "led-card-table"
NEW = [*plays.SPECS]                     # these have a table in plays.py
OLD = [folder for folder in FOLDERS if folder not in [*NEW, TABLE]]


class FakeHost:
    """Writes down what the app does, and checks the drawing commands."""
    # How many numbers follow each command. A polygon has its own count.
    SIZES = {1: 4, 2: 1, 3: 9, 4: 14, 5: 9, 6: 10, 8: 10, 9: 12, 10: 10,
             11: 6, 12: 8, 13: 5, 14: 0,
             15: 4}

    def __init__(self):
        self.lines, self.said, self.boxes = [], [], []
        self.playing, self.sheets, self.shows = {}, {0}, 0
        self.talkback = self.reader = self.talking = False
        self.up, self.mail, self.has_mail = "up", "", True
        self.started, self.result, self.sounds = [], -1, 0
        self.shakes, self.cards = [], []
        self.buzzes, self.helper, self.voice = 0, False, None

    def send(self, line): self.lines.append(line)

    def take(self):
        lines, self.lines = self.lines, []
        return "\n".join(lines)

    def rest(self, milliseconds): ...
    def measure(self, size, bold, text): return len(text) * size // 2
    def lineHeight(self, size, bold): return size + 4

    def draw(self, data, words):
        ops, i = array.array("f"), 0
        ops.frombytes(data)
        texts = words.split(phone.SEPARATOR)
        while i < len(ops):
            command = int(ops[i])
            size = (8 + 2 * int(ops[i + 8]) if command == 7
                    else self.SIZES[command])
            more = ops[i + 1:i + 1 + size]
            assert len(more) == size
            if command == 1:
                self.sheets.add(int(more[0]))
            elif command == 14:
                self.shows += 1
            elif command == 2:           # maybe from the test before
                self.sheets.discard(int(more[0]))
            else:
                assert int(more[0]) in self.sheets, command
            if command in (10, 11, 15):
                assert int(more[1]) in self.sheets
            elif command == 12:
                assert int(more[1]) < len(texts)
            i += 1 + size

    def showKeys(self, text): self.boxes = json.loads(text)
    def openSound(self): return True

    def newSound(self, data):
        self.sounds += 1
        return self.sounds

    def freeSound(self, number): ...

    def play(self, channel, number, loops, left, right):
        self.playing[channel] = number

    def stop(self, channel): self.playing.pop(channel, None)
    def setVolume(self, channel, left, right): ...
    def busy(self, channel): return channel in self.playing
    def say(self, text, interrupt): self.said.append(text)
    def hush(self): ...
    def speaking(self): return self.talking
    def talkBackOn(self): return self.talkback
    def talkBackInTheWay(self): return self.talkback and not self.helper
    def voices(self): return "en-a\tUnited States, voice 1\nen-b\tIndia, voice 1"
    def setSelfVoicing(self, on): self.self_voicing = on
    def setVoice(self, name, speed): self.voice = name, speed
    def usesReader(self): return self.reader
    def upIs(self): return self.up
    def openMail(self, address):
        self.mail = address
        return self.has_mail
    def usualSpeed(self): return 1.0
    def vibrate(self): self.buzzes += 1

    def rumble(self, *how):
        self.shakes.append(how)
        return True

    def startGame(self, folder, card):
        self.started.append(folder)
        self.cards.append(card)
        self.result = -1

    def gameResult(self): return self.result


W, H, MM = 2400, 1080, 16.0


class Player:
    """Thumbs for a game. Places are parts of the screen, from 0 to 1."""
    def __init__(self, app, engine, host):
        self.app, self.engine, self.host = app, engine, host
        self.now, self.keys = 1000.0, []
        first = getattr(app, "key", None)

        def key(number, *more):
            self.keys.append(number)
            return first(number, *more)
        app.key = key

    @property
    def game(self): return self.app.game

    def step(self, seconds=0.0):
        """What the main loop of the app does."""
        import pygame
        from ledphone import gestures
        self.now += seconds
        gestures.time = types.SimpleNamespace(monotonic=lambda: self.now)
        for _ in range(30):
            events, pygame._mods = gestures.next_events(self.app)
            for event in events:
                self.handle(event, pygame)
            if not events:
                break

    def handle(self, event, pygame):
        app = self.app
        if hasattr(app, "items"):        # the menu of all games
            if event.type == pygame.KEYDOWN:
                app.key(event.key)
        elif (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                and not event.mod & pygame.KMOD_SHIFT):
            app.running = False          # as leave_with_escape in main.py
        elif hasattr(app, "handle"):
            app.handle(event)
        elif event.type == pygame.KEYDOWN:       # Football
            app.key(event.key, bool(event.mod & pygame.KMOD_SHIFT))
        elif event.type == pygame.WINDOWFOCUSLOST and app.game \
                and app.game.state == "live":
            app.pause(True)

    def touch(self, action, x, y, finger=0, wait=0.01):
        self.now += wait
        self.host.send(f"T {finger} {action} {x * W} {y * H} "
                       f"{round(self.now * 1000)}")
        self.step()

    def down(self, x, y, finger=0): self.touch(0, x, y, finger)
    def move(self, x, y, finger=0): self.touch(1, x, y, finger, 0.02)
    def up(self, x, y, finger=0): self.touch(2, x, y, finger)

    def tap(self, x, y, finger=0):
        self.down(x, y, finger)
        self.up(x, y, finger)

    WAYS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1),
            "upleft": (-0.7, -0.7), "upright": (0.7, -0.7),
            "downleft": (-0.7, 0.7), "downright": (0.7, 0.7)}

    def end(self, x, y, way, mm=10):
        dx, dy = self.WAYS[way]
        return x + dx * mm * MM / W, y + dy * mm * MM / H

    def flick(self, x, y, way, lift=True, finger=0):
        end = self.end(x, y, way)
        self.down(x, y, finger)
        self.move(*end, finger)
        if lift:
            self.up(*end, finger)
        return end

    def two(self, x, y, way=None, lift=True):
        places = [(x, y), (x + 0.08, y)]
        for finger, place in enumerate(places):
            self.down(*place, finger)
        if way:
            places = [self.end(*place, way) for place in places]
            for finger, place in enumerate(places):
                self.move(*place, finger)
        if lift:
            for finger, place in enumerate(places):
                self.up(*place, finger)

    def three(self, x, y, way):
        places = [(x + n * 0.07, y) for n in range(3)]
        for finger, place in enumerate(places):
            self.down(*place, finger)
        places = [self.end(*place, way) for place in places]
        for finger, place in enumerate(places):
            self.move(*place, finger)
        for finger, place in enumerate(places):
            self.up(*place, finger)

    def strip(self, way=None):
        if way:
            self.flick(0.5, 0.12 if way == "up" else 0.03, way)
        else:
            self.tap(0.5, 0.1)

    def since(self):
        """The keys that were pressed since the last time."""
        keys, self.keys = self.keys, []
        return keys


@pytest.fixture
def host(monkeypatch, tmp_path):
    phone.host = fake = FakeHost()       # it stays, for late clean-ups
    monkeypatch.setenv("APPDATA", str(tmp_path))
    del phone.ops[:]
    phone.texts.clear()
    root = tmp_path / "root"
    root.mkdir()
    for path in (REPO / "games.json", ANDROID / "GESTURES.md"):
        (root / path.name).write_bytes(path.read_bytes())
    from ledphone import guide
    guide.load(root)
    yield fake


@pytest.fixture(autouse=True)
def no_controllers(monkeypatch, tmp_path):
    """Every test starts without one, and changes pygame only for itself."""
    import pygame
    from ledphone import pads
    for place, name in ((pygame.event, "get"), (pygame.key, "get_mods")):
        monkeypatch.setattr(place, name, getattr(place, name))
    monkeypatch.setattr(gamepad, "SETTINGS", tmp_path / "controller.json")
    pads.found.clear()
    gamepad.install.done = False
    gamepad.install.controllers = None
    yield
    pads.found.clear()
    gamepad.install.done = True
    gamepad.install.controllers = None


def forget_game(folder):
    """Every game has a main.py, a game.py and so on: unload them."""
    for name, module in list(sys.modules.items()):
        file = getattr(module, "__file__", None) or ""
        if str(folder) in file:
            del sys.modules[name]


@pytest.fixture
def play(host, monkeypatch):
    """play(folder) opens a real game and gives a Player for it."""
    loaded = []

    def open_game(name, original=None, start=None):
        from ledphone import gestures
        import pygame
        for channel in range(64):
            host.playing.pop(channel, None)
        folder = REPO / "games" / name
        for each in loaded:
            forget_game(each)
        loaded.append(folder)
        monkeypatch.syspath_prepend(str(folder))
        forget_game(folder)
        spec = importlib.util.spec_from_file_location(
            "game_main", folder / "main.py")
        module = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, "game_main", module)
        spec.loader.exec_module(module)
        shell = sys.modules.get("shell")
        kinds = [value for value in vars(module).values()
                 if isinstance(value, type) and hasattr(value, "game_key")
                 and value.__module__ == "game_main"]
        app = (kinds or [module.App])[-1]()
        assert shell is None or isinstance(app, shell.Shell)
        assert pygame.display.get_surface() is not None
        gestures.engine.__init__(name)
        host.send(f"S {W} {H} {MM} "
                  + ("480 0 1.2" if app.window.w == 1200 else
                     "862 0 0.84375"))
        player = Player(app, gestures.engine, host)
        player.step()
        app.deaf, app.welcoming, app.pending = 0, False, (
            app.pending.__class__() if app.pending is not None else None)
        if original is not None and "Game type" in app.options:
            app.set_option("Game type",
                           "original" if original else "extended")
        if start:
            start(app)
        player.step()
        player.since()
        host.said.clear()
        return player
    yield open_game
    for folder in loaded:
        forget_game(folder)
