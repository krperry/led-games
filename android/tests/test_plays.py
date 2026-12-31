"""The newer games: every line of plays.py, made in the real games."""
import os
import random
import re
import subprocess
import sys
from collections import defaultdict

import pygame as pg
import pytest

from conftest import ANDROID, FOLDERS, NEW, REPO, forget_game
from ledphone import guide
from ledphone import layouts
from ledphone import plays
from ledphone import reader

L, R = (0.25, 0.6), (0.75, 0.6)
OVER = "over"


def lines_of(folder):
    """The games in the menu of a game, read without starting it."""
    code = ("import sys; sys.path.append(sys.argv[2]); "
            "from ledphone import runner; runner.read_hints_late(); "
            "sys.path.insert(0, sys.argv[1]); import main; print("
            "'\\n'.join(next(v.PLAYS for v in vars(main).values() if "
            "isinstance(v, type) and v.__module__ == 'main' and "
            "hasattr(v, 'PLAYS'))))")
    return subprocess.Popen(
        [sys.executable, "-c", code, str(REPO / "games" / folder),
         str(ANDROID / "app" / "src" / "main" / "python")],
        stdout=subprocess.PIPE, text=True, encoding="utf-8",
        env={**os.environ, "PYGAME_HIDE_SUPPORT_PROMPT": "1",
             "PYTHONPATH": "", "PYTHONIOENCODING": "utf-8"})


def all_lines():
    running = [(folder, lines_of(folder)) for folder in NEW]
    return [(folder, line) for folder, program in running
            for line in program.communicate()[0].strip().split("\n")]


KINDS = all_lines()
IDS = [f"{folder[4:]}-{line}" for folder, line in KINDS]
each_line = pytest.mark.parametrize("folder, line", KINDS, ids=IDS)
each_new = pytest.mark.parametrize("folder", NEW)


def open_line(play, folder, line):
    player = play(folder, None, lambda app: app.start_play(line, 7))
    assert player.app.page == "game"
    player.app.count_in = 0
    return player


def make(player, place, gesture):
    if gesture in ("tap", "press"):
        player.tap(*place)
    elif gesture == "long":
        player.down(*place)
        player.step(1.2)
        player.up(*place)
    elif gesture == "2tap":
        player.two(*place)
    elif gesture[0] == "2":
        player.two(*place, gesture[1:])
    else:
        player.flick(*place, gesture)


def close_lists(monkeypatch):
    seen = []

    def run(self):
        seen.append((self.title, self.lines()))
        return True
    monkeypatch.setattr(reader.ListPage, "run", run)
    return seen


@each_line
def test_every_gesture_reaches_the_game(play, monkeypatch, folder, line):
    """In the state at the start, and the game itself stays still."""
    player = open_line(play, folder, line)
    monkeypatch.setattr(type(player.app.now), "game_key",
                        lambda self, key: None)
    count = 0
    for zone in player.engine.layout().zones:
        left, top, right, bottom = zone.box
        place = (left + right) / 2 - 0.04, (top + bottom) / 2
        for key in zone.keys:
            if not key.command:
                a, b, c, d = key.box
                player.tap((a + c) / 2, (b + d) / 2)
                assert player.since() == [key.bind.key], key
                count += 1
        for gesture, bind in zone.binds.items():
            if bind.call:
                continue
            player.since()
            make(player, place, gesture)
            want = [bind.key] + [bind.also] * bool(bind.also)
            assert player.since() == want, (zone.name, gesture)
            count += 1
    assert count


@each_line
def test_the_list_of_gestures_is_about_this_game(play, monkeypatch, folder,
                                                 line):
    seen = close_lists(monkeypatch)
    player = open_line(play, folder, line)
    first = player.engine.layout().questions[0]
    player.strip("down")     # that may stop the game
    (title, lines), = seen
    assert title == f"Gestures for {guide.TITLES[folder]}"
    text = " ".join(lines)
    assert "(" not in text and "**" not in text
    assert not any(each.startswith("In ") and each.endswith(":")
                   and each != "In the menus:" for each in lines)
    assert not any(each.startswith("In ") and ":" not in each
                   for each in lines[:3])
    asked = [each for each in lines if each.startswith("Questions, on")]
    assert len(asked) == 1
    known = plays.key_words(folder, plays.rows_for(
        folder, type(player.app.now),
        {maker.__name__: maker for maker, _ in player.app.PLAYS.values()}))
    words = next(does for key, does in known.items()
                 if plays.key_of(key) == first.key)
    assert words.lower().rstrip(".") in asked[0].lower()


@each_line
def test_words_name_no_keys(play, host, folder, line):
    player = open_line(play, folder, line)
    app = player.app
    for _ in range(3):
        for text in (app.what_to_do(), app.prompt()):
            assert not re.search(
                r"Space bar|\bArrows?\b|[Pp]ress [A-Z]\b|\bEnter\b|\bF\d",
                text), text
        make(player, R, "tap")
        app.update(0.05)


@each_line
def test_nothing_breaks_with_any_touches(play, host, monkeypatch, folder,
                                         line):
    close_lists(monkeypatch)
    player = open_line(play, folder, line)
    app, dice = player.app, random.Random(folder + line)
    for turn in range(90):
        x, y = dice.random() * 0.9, dice.random()
        what = dice.randrange(5)
        if what == 0:
            player.tap(x, y)
        elif what == 1:
            player.flick(x, y, dice.choice(list(player.WAYS)))
        elif what == 2:
            player.two(x, y, dice.choice([None, "left", "right", "up",
                                          "down"]))
        elif what == 3:
            player.touch(dice.choice((0, 1, 2, 3)), x, y, dice.randrange(3))
        else:
            player.step(dice.random())
        for _ in range(3):
            app.update(0.05)
        app.draw()
        app.running = True
        if app.page != "game" and turn % 10 == 0:
            app.start_play(line, turn)
    for finger in range(3):
        player.touch(3, 0, 0, finger)
    assert not player.engine.touches


@each_new
def test_back_and_the_menu(play, host, folder):
    line = next(line for name, line in KINDS if name == folder)
    player = open_line(play, folder, line)
    player.down(0.5, 0.1)
    player.step(0.6)
    player.up(0.5, 0.1)
    assert player.app.page == "Game menu"
    player.two(0.3, 0.5, "left")
    assert player.app.page == "game"
    host.send("B")
    player.step()
    assert not player.app.running


@each_line
def test_after_a_game_one_tap_leads_to_the_menu(play, folder, line):
    player = open_line(play, folder, line)
    player.game.state = OVER
    made = player.engine.layout()
    if made.zones[0].name == "keys":
        player.two(0.3, 0.6, "right")
    elif "tap" in made.zones[-1].binds:
        player.tap(*R)
    else:
        player.tap(*L)
    assert player.since() == [pg.K_RETURN]
    assert player.app.page != "game"


@each_line
def test_every_key_can_be_reached(play, folder, line):
    """By a gesture, a key on the screen, or the list of other actions."""
    player = open_line(play, folder, line)
    app, name = player.app, type(player.app.now).__name__
    makers = {maker.__name__: maker for maker, _ in app.PLAYS.values()}
    rows = plays.rows_for(folder, type(app.now), makers)
    have = {pg.K_F1, pg.K_BACKSPACE, pg.K_BACKQUOTE, pg.K_ESCAPE}
    listed = False
    for spec in plays.lines_for(folder, name).values():
        have |= plays.reach(plays.build(spec, app))
        listed |= isinstance(spec, str) and "more" in spec.split()
    if listed:
        have |= {key for key, _ in plays.more(app, folder)}
    if name == "PlayButton":             # every key is the one button
        return
    if name == "PlayNumbers":            # it has the table of a whole game,
        return                           # but listens to few of the keys
    have |= {plays.key_of(key) for key in ("space", "enter")}
    if folder == "led-chess":
        have |= set(map(ord, "1234"))
    if folder == "led-reversi":
        have |= set(map(ord, "0123456789"))
    if folder == "led-backgammon":       # a flick moves by a die
        have |= set(map(ord, "123456"))
    have |= set(plays.SAME.get(folder, ()))
    missing = {key for key in plays.key_words(folder, rows, False)
               if plays.key_of(key) not in have}
    assert not missing, (folder, name, sorted(missing))


# ---- one by one ----------------------------------------------------------
def test_the_list_of_more_actions_presses_the_key(play, monkeypatch):
    player = open_line(play, "led-solitaire", next(
        line for name, line in KINDS if name == "led-solitaire"))

    def run(self):
        assert self.title == "More actions" and self.lines()
        self.action(0)
        return True
    monkeypatch.setattr(reader.ListPage, "run", run)
    player.two(*L, "down")
    player.step()
    assert player.since() == [plays.more(player.app, "led-solitaire")[0][0]]


def test_a_diagonal_holds_two_arrows(play, monkeypatch):
    line = next(line for name, line in KINDS
                if name == "led-basketball-advanced" and "original" not in
                line)
    player = open_line(play, "led-basketball-advanced", line)
    end = player.flick(*L, "upleft", lift=False)
    assert player.since() == [pg.K_UP, pg.K_LEFT]
    let_go = []
    monkeypatch.setattr(type(player.app.now), "release",
                        lambda self, key: let_go.append(key))
    player.up(*end)
    assert let_go == [pg.K_UP, pg.K_LEFT]


def test_peg_jump_finds_its_lights(play):
    for name, line in KINDS:
        if name != "led-peg-jump":
            continue
        player = open_line(play, "led-peg-jump", line)
        for way in ("up", "up", "left", "down", "right", "right"):
            player.flick(*L, way)
        board = player.game.board
        keys = player.since()
        assert len(keys) == 12
        for a, b in zip(keys[::2], keys[1::2]):
            assert 0 <= a - ord("a") < board.wide
            assert 0 <= b - ord("1") < board.high


def test_hints_are_good_english(play):
    player = open_line(play, "led-basketball-advanced", "The original game")
    player.game.state = "choose"
    text = player.app.what_to_do()
    assert "Flick left for man to man, up for zone" in text
    player = open_line(play, "led-peg-jump", next(
        line for name, line in KINDS if name == "led-peg-jump"))
    for way in ("up", "up", "left", "down", "right"):
        player.flick(*L, way)
        assert "thumb key" not in player.app.what_to_do()


def test_a_new_piece_for_a_pawn(play):
    line = next(line for name, line in KINDS if name == "led-chess"
                and "original" in line.lower())
    player = open_line(play, "led-chess", line)
    monkey = player.app.now
    monkey.choice = [1]
    made = layouts.for_app(player.app, "led-chess")
    assert made.zones[0].binds["tap"].key == ord("1")
    assert made.zones[0].binds["2right"].key == ord("4")


def test_the_page_is_up_to_date():
    import make_gestures
    text = make_gestures.PAGE.read_text(encoding="utf-8")
    assert make_gestures.page(text) == text, "Run make_gestures.py"
    assert all(len(line) <= 78 for line in text.split("\n"))


def test_every_heading_is_a_line_of_the_menu(host):
    lines = defaultdict(set)
    for folder, line in KINDS:
        lines[folder].add("the" + line[3:] if line.startswith("The ")
                          else line)
    for folder in NEW:
        for block in guide.sections()[guide.TITLES[folder]]:
            if block.startswith("In ") and block.endswith(":") \
                    and "all the other" not in block:
                assert set(block[3:-1].split("; ")) <= lines[folder], block


# ---- Card Table ----------------------------------------------------------
@pytest.fixture
def clean_modules():
    before = dict(sys.modules)
    finders = list(sys.meta_path)
    yield
    sys.meta_path[:] = finders
    for name in ("host", "multiprocessing.connection"):
        sys.modules.pop(name, None)
        if name in before:
            sys.modules[name] = before[name]
    forget_game(REPO / "games" / "led-card-table")


def test_the_card_table_starts_a_game_and_hears_of_it(
        play, host, monkeypatch, clean_modules):
    from ledphone import table
    table.prepare("")
    player = play("led-card-table")
    app = player.app
    game = next(each for each in app.games if "hearts" in each.folder)
    app.start(game)
    assert host.started == ["led-card-table"]
    assert host.cards == ["led-hearts"]
    line = table.Line()
    assert line.recv()["folder"] and not line.poll()
    line.send(("here",))
    line.send(("playing", "Hearts"))
    for _ in range(3):
        app.update(0.1)
    assert "led-hearts" in app.last
    host.result = 0
    for _ in range(20):
        app.update(0.1)
    assert not app.playing and app.running


def test_a_game_at_the_table_has_its_gestures(play, host, monkeypatch,
                                              clean_modules):
    """As runner.py starts it, up to its main loop."""
    from ledphone import gestures
    from ledphone import table
    monkeypatch.syspath_prepend(str(REPO / "games" / "led-card-table"))
    table.prepare("")
    table.Seat("led-hearts", {"folder": os.environ["APPDATA"],
                              "settings": {}})
    table.prepare("led-hearts")
    import seat
    app_class = seat.load_game("led-hearts")
    line = table.Line()
    app = seat.seated(app_class, line, line.recv())()
    gestures.engine.__init__("led-hearts")
    app.start_play(next(iter(app.PLAYS)), 3)
    made = layouts.for_app(app, "led-hearts")
    assert made.zones[1].binds["tap"].key == pg.K_RETURN
    assert '"playing"' in table.place("words.txt").read_text("utf-8")
    assert seat.ASIDE not in app.pages["Game menu"]


def test_all_games_are_packed():
    import stage_android
    names = [name for name, _ in stage_android.files()]
    for folder in FOLDERS:
        assert f"games/{folder}/main.py" in names
    for need in ("gamepad.py", "gamepad_keys.py",
                 "games/led-card-table/games/led-war/main.py",
                 "games/led-card-table/games/led-war/table.json"):
        assert need in names
    assert not any("/tests/" in name or "make_" in name for name in names)
    assert len(names) == len(set(names)) and ANDROID.is_dir()
