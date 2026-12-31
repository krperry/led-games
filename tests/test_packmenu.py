"""The main screen on Windows: the list, Settings, Quit, and the rest."""
import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pygame
import pytest

import crashlog
import dialog
import gamepad
import menu
import packmenu
import together
from packmenu import EVERY, LINES, LIST, PackMenu

HERE = Path(__file__).resolve().parent.parent
GAMES = json.loads((HERE / "games.json").read_text(encoding="utf-8"))
FIRST = f"{GAMES[0]['title']}. {GAMES[0]['about']}"
K = pygame


class Process:
    returncode, pid = None, 0

    def poll(self):
        return self.returncode

    def kill(self):
        self.returncode = 1


@pytest.fixture
def make(tmp_path, monkeypatch):
    monkeypatch.setattr(crashlog, "PLACE", tmp_path / "Reports")

    def made(reader=True):
        said, started = [], []

        def start(folder, settings):
            started.append((folder, settings))
            return Process()
        app = PackMenu(GAMES, start, lambda text, interrupt: said.append(
            text), lambda: reader, file=tmp_path / "pack.json")
        app.said, app.started = said, started
        app.update(2)
        return app
    return made


@pytest.fixture
def app(make):
    return make()


def press(app, *keys, shift=False):
    for key in keys:
        app.key(key, shift)
    return app.said[-1]


def test_grave_and_backspace_say_the_last_message_again(app):
    for page in (packmenu.MAIN, packmenu.SETTINGS):
        app.page, app.message = page, f"Only in {page}."
        for key in (K.K_BACKQUOTE, K.K_BACKSPACE):
            app.said.clear()
            assert press(app, key) == f"Only in {page}."
            assert app.page == page and len(app.said) == 1


def open_settings(app, line=None):
    app.page, app.place = packmenu.MAIN, LIST
    press(app, K.K_TAB, K.K_RETURN)
    for _ in range(LINES.index(line) if line else 0):
        press(app, K.K_DOWN)


# ---- Tab -----------------------------------------------------------------
def test_tab_goes_around_and_the_list_remembers_its_game(app):
    assert app.said[-1].endswith(FIRST)
    press(app, K.K_DOWN, K.K_DOWN)
    assert press(app, K.K_TAB) == "Settings, button"
    assert press(app, K.K_TAB) == "Quit, button"
    assert press(app, K.K_TAB).startswith(
        f"Games list. {GAMES[2]['title']}.")
    assert press(app, K.K_TAB, shift=True) == "Quit, button"
    assert press(app, K.K_TAB, shift=True) == "Settings, button"
    assert press(app, K.K_TAB, shift=True).startswith("Games list. ")


def test_the_list_has_only_games(app):
    assert press(app, K.K_UP).startswith(GAMES[-1]["title"])
    assert press(app, K.K_DOWN) == FIRST
    assert press(app, K.K_END).startswith(GAMES[-1]["title"])
    assert press(app, K.K_HOME) == FIRST
    assert press(app, K.K_s).startswith("Ski Slalom")


def test_letters_and_arrows_do_nothing_on_a_button(app):
    press(app, K.K_TAB)
    press(app, K.K_s, K.K_DOWN, K.K_UP)
    assert app.choice == 0 and app.said[-1] == "Settings, button"


@pytest.mark.parametrize("key", [K.K_RETURN, K.K_SPACE, K.K_KP_ENTER])
def test_a_button_can_be_pressed(app, key):
    press(app, K.K_TAB)
    assert press(app, key) == "Settings. Game controllers: off"
    assert press(app, K.K_ESCAPE) == "Settings, button" and app.running
    press(app, K.K_TAB, key)
    assert not app.running


def test_escape_closes_from_every_place(make):
    for tabs in range(3):
        app = make()
        press(app, *[K.K_TAB] * tabs, K.K_ESCAPE)
        assert not app.running


def test_the_mouse(app):
    def click(box):
        area = app.picture_area()
        app.click((area.x + box.centerx * area.w // menu.WIDTH,
                   area.y + box.centery * area.h // menu.HEIGHT))
    click(packmenu.BUTTONS[packmenu.SET][1])
    assert app.page == packmenu.SETTINGS
    row = pygame.Rect(60, packmenu.BOARD.y + 4, 300, menu.ROW)
    click(row)
    assert app.said[-1] == "Game controllers: on"
    press(app, K.K_ESCAPE)
    click(row)
    assert app.started[-1][0] == GAMES[0]["folder"]
    app.playing = None
    click(packmenu.BUTTONS[packmenu.QUIT][1])
    assert not app.running


def test_everything_can_be_drawn(app):
    app.say(packmenu.KEYS)
    for app.choice in range(len(GAMES)):
        assert 0 <= app.choice - app.first_row() < packmenu.ROWS
        app.draw()
    for app.place in range(3):
        app.draw()
    open_settings(app)
    app.draw()


def test_the_bumpers_are_tab(app):
    control = gamepad.Controllers("", lambda: 0.0, gamepad.Vibration())
    control.meet(app)
    downs = [[event for event in control.press_in_menu(name, None)
              if event.type == K.KEYDOWN][0] for name in ("rb", "lb")]
    assert [event.key for event in downs] == [K.K_TAB, K.K_TAB]
    assert [bool(event.mod & K.KMOD_SHIFT) for event in downs] == [
        False, True]


# ---- settings ------------------------------------------------------------
def test_every_line_of_settings(app, make):
    open_settings(app)
    heard = [app.said[-1].removeprefix("Settings. ")]
    heard += [press(app, K.K_DOWN) for _ in LINES[1:]]
    assert heard == [
        "Game controllers: off", "Controller vibration: on",
        "Sounds for blind players: on", "Opening announcements: on",
        "Look for updates at the start: off", EVERY, "Check for updates",
        "Send a problem report", "Open the log folder"]
    for line in packmenu.CHOICES:
        before = app.extras_on(line)
        open_settings(app, line)
        press(app, K.K_RETURN)
        assert app.extras_on(line) != before
        assert make().extras_on(line) != before     # and it is kept


@pytest.mark.parametrize("text", ["", "[]", '{"settings": []}',
                                  '{"settings": {"x": 1}, "reset": "a"}'])
def test_a_damaged_file_is_no_problem(make, tmp_path, text):
    (tmp_path / "pack.json").write_text(text)
    assert not make().extras_on(together.CONTROLLERS)


def test_a_game_is_told_the_settings(app, monkeypatch):
    app.set_option(together.BLIND, "off")
    press(app, K.K_RETURN)
    folder, words = app.started[-1]
    assert folder == GAMES[0]["folder"]
    monkeypatch.setenv(*next(iter(words.items())))
    values = together.start_values()
    assert values[together.BLIND] == "off"
    assert values[together.CONTROLLERS] == "off"
    assert not together.alone()


@pytest.mark.parametrize("answer, number", [("Yes", 1), ("No", 0)])
def test_every_game_can_be_made_to_follow(app, monkeypatch, answer, number):
    monkeypatch.setattr(dialog.Dialog, "run", lambda self: answer)
    open_settings(app, EVERY)
    press(app, K.K_RETURN)
    assert app.reset == number
    assert json.loads(app.for_games()[together.PACK_NAME])["reset"] == number


def test_without_sounds_for_blind_players_only_a_reader_speaks(make):
    app = make(reader=False)
    app.set_option(together.BLIND, "off")
    count = len(app.said)
    press(app, K.K_DOWN)
    assert len(app.said) == count and app.message
    app = make(reader=True)
    assert press(app, K.K_DOWN).startswith(GAMES[1]["title"])


# ---- games that stop or freeze -------------------------------------------
def offers(monkeypatch):
    seen = []
    monkeypatch.setattr(dialog.Dialog, "run", lambda self: seen.append(
        (self.title, self.text)) or self.buttons[-1])
    return seen


@pytest.mark.parametrize("code", [1, 0xC0000005])
def test_after_a_crash_there_is_a_report_and_it_is_offered(
        app, monkeypatch, code):
    seen = offers(monkeypatch)
    extras = app.extras
    together.attach(app, extras)
    press(app, K.K_RETURN)
    app.playing.returncode = code
    for _ in range(30):
        app.update(0.1)
    title, text = seen[0]
    assert title == "Problem report" and len(seen) == 1
    assert text.startswith(f"LED {GAMES[0]['title']}")
    assert f"{code:#x}" in crashlog.all_reports()[0].read_text("utf-8")


def test_a_frozen_game_can_be_closed(app, monkeypatch):
    monkeypatch.setattr(dialog.Dialog, "run", lambda self: self.buttons[0])
    monkeypatch.setattr(together, "stuck", lambda number: True)
    press(app, K.K_RETURN)
    game = app.playing
    game.pid = 99999
    app.update(2.1)
    assert game.returncode is None       # it gets a second chance
    app.update(2.1)
    assert game.returncode == 1


def run_game(tmp_path, monkeypatch, body, *arguments):
    """A little game in a real process of its own, as the pack runs it."""
    folder = tmp_path / "games" / "led-x"
    folder.mkdir(parents=True)
    (folder / "main.py").write_text(textwrap.dedent(body), "utf-8")
    script = tmp_path / "go.py"
    script.write_text(textwrap.dedent(f"""
        import sys
        from pathlib import Path
        sys.path.insert(0, {str(HERE)!r})
        import main
        main.GAMES = Path({str(tmp_path / "games")!r})
        main.run_game_safely("led-x", [])
        """), "utf-8")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(crashlog, "PLACE", tmp_path / "LED Games" / "Reports")
    return subprocess.Popen(
        [sys.executable, "-E", str(script)], stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, env={**os.environ, **together.pack_words(
            {})})


GAME = """
    import ctypes, time
    import pygame
    import together
    class App:
        page, pending, deaf, running = "Main menu", [], 0, True
        def extras_on(self, name): return False
        def update(self, seconds): {}
        def run(self):
            pygame.display.init()
            pygame.display.set_mode((50, 50))
            while True:
                pygame.event.get()
                self.update(0.01)
    if __name__ == "__main__":
        together.run(App, "LED X", "1.0.0", "led-x")
    """


@pytest.mark.parametrize("body, words", [
    ("import nothing_like_this", "ModuleNotFoundError"),
    (GAME.format("return 1 / 0"), "ZeroDivisionError"),
    (GAME.format("ctypes.string_at(0)"), "access violation")])
def test_a_real_game_that_crashes_leaves_a_report(
        tmp_path, monkeypatch, body, words):
    game = run_game(tmp_path, monkeypatch, body)
    assert game.wait(60)
    crashlog.collect()
    text = crashlog.new_reports()[0].read_text("utf-8")
    assert words in text
    assert str(tmp_path) not in text and "Users" not in text


def test_a_real_game_that_freezes_leaves_a_report(tmp_path, monkeypatch):
    game = run_game(tmp_path, monkeypatch, GAME.format("time.sleep(99)"))
    end = time.monotonic() + 40
    place = crashlog.PLACE
    while not list(place.glob("frozen *")) and time.monotonic() < end:
        time.sleep(0.2)
    assert list(place.glob("frozen *"))
    number = int(next(place.glob("frozen *")).stem.split()[1])
    assert crashlog.is_frozen(number)
    subprocess.run(["taskkill", "/F", "/PID", str(number)],
                   capture_output=True)
    game.wait(20)
    crashlog.collect()
    text = crashlog.new_reports()[0].read_text("utf-8")
    assert "No answer for" in text and "update" in text
    assert not list(place.glob("frozen *"))
