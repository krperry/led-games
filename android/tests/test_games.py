"""The gestures of GESTURES.md, made in the real games."""
import random
import re

import pygame as pg
import pytest

from ledphone import guide
from ledphone import layouts
from ledphone import reader
from conftest import FOLDERS, NEW, OLD

ONLY_NEW = {"led-fencing", "led-karate", "led-lantern",
            "led-street-fighting", "led-wrestling"}
NO_TYPES = {"led-football", "led-baseball"}
KINDS = [(folder, kind) for folder in OLD
         for kind in ([True, False] if folder not in ONLY_NEW | NO_TYPES
                      else [None])]
IDS = [f"{folder[4:]}-{ {True: 'original', False: 'extended'}.get(kind, '')}"
       for folder, kind in KINDS]
each_game = pytest.mark.parametrize("folder, kind", KINDS, ids=IDS)


def begin(app):
    if hasattr(app, "play_chosen"):
        app.play_chosen()
    elif hasattr(app, "indicators") and hasattr(app, "open_game_menu"):
        import game
        app.start(game.Rules())          # Baseball
    else:
        app.start()                      # Football


def open_game(play, folder, kind):
    player = play(folder, kind, begin)
    assert player.app.page == "game"
    return player


def close_lists(monkeypatch):
    """A list closes by itself at once. Returns what was in the lists."""
    seen = []

    def run(self):
        seen.append((self.title, self.lines()))
        return True
    monkeypatch.setattr(reader.ListPage, "run", run)
    return seen


# ---- every game ----------------------------------------------------------
@each_game
def test_flick_down_on_the_strip_shows_this_games_gestures(
        play, host, monkeypatch, folder, kind):
    seen = close_lists(monkeypatch)
    player = open_game(play, folder, kind)
    player.strip("down")
    (title, lines), = seen
    assert title == f"Gestures for {guide.TITLES[folder]}"
    text = " ".join(lines)
    assert "Right side" in text or "column" in text.lower() \
        or "keyboard" in text.lower() or "number pad" in text
    assert "hear all its gestures" in text      # the ones for every game
    assert "(" not in text and "**" not in text
    assert "Original" not in text and "Extended" not in text
    app = player.app
    busy = app.busy() if callable(getattr(app, "busy", None)) else getattr(
        app, "busy", False)
    assert app.page != "game" or not busy or folder == "led-football"
    # The same from the menus, and with F9 on a keyboard.
    player.host.send("K 139 1 0")
    player.step()
    assert len(seen) == 2 and player.since() == []


def test_the_list_is_only_about_this_type(play, monkeypatch):
    seen = close_lists(monkeypatch)
    for kind in (True, False):
        open_game(play, "led-hockey", kind).strip("down")
    original, extended = (" ".join(lines) for _, lines in seen)
    assert "one step" in original and "one step" not in extended
    assert "bank shot" in extended and "bank shot" not in original


KEY_NAMES = {"space bar": [pg.K_SPACE], "space": [pg.K_SPACE],
             "enter": [pg.K_RETURN], "backspace": [pg.K_BACKSPACE],
             "delete": [pg.K_DELETE], "tab": [pg.K_TAB],
             "up arrow": [pg.K_UP], "down arrow": [pg.K_DOWN],
             "left arrow": [pg.K_LEFT], "right arrow": [pg.K_RIGHT],
             "arrows": [pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT]}


@each_game
def test_the_questions_come_in_the_order_of_the_page(play, folder, kind):
    player = open_game(play, folder, kind)
    lines = [line for line in guide.sections()[guide.TITLES[folder]]
             if re.match(r"(- )?.*Questions", line)
             and guide.kind_of(line.partition("Questions")[1] and line)
             in ("", {True: "original", False: "extended"}.get(kind, ""))]
    text = None
    blocks, on = guide.sections()[guide.TITLES[folder]], True
    want = {True: "original", False: "extended"}.get(kind)
    for block in blocks:                 # as guide.pick, but with the keys
        own = guide.kind_of(block)
        if not block.startswith("- ") and block.endswith(":"):
            on = own in ("", want)
        if "Questions" in block and own in ("", want) and (
                on or not block.startswith("- ")) and text is None:
            text = block
    assert text, lines
    names = [name.lower() for name in re.findall(r"\(([^()]*)\)", text)]
    wanted = [KEY_NAMES.get(name) or [
        ord(name) if len(name) == 1 else getattr(pg, "K_" + name.upper())]
        for name in names]
    found = [[bind.key] for bind in player.engine.layout().questions]
    assert found == wanted
    # Flick right asks the first, and after a rest the first again.
    player.strip("right")
    player.strip("right")
    count = len(wanted)
    assert player.since() == [wanted[0][0], wanted[1 % count][0]]
    player.step(5)
    player.strip("left")
    assert player.since() == wanted[-1]


@each_game
def test_strip_hold_help_and_repeat(play, host, folder, kind):
    player = open_game(play, folder, kind)
    player.strip("up")
    assert player.since() == [pg.K_F1]
    assert host.said[-1]
    if folder == "led-codebreaker":
        player.app.message = "Hello."
        player.strip()
        assert host.said[-1] == "Hello."
    else:
        player.strip()
        assert player.since()
    if player.app.page != "game":
        return
    player.down(0.5, 0.1)
    player.step(1.1 if folder == "led-football" else 0.6)
    player.up(0.5, 0.1)
    if folder == "led-football":
        assert player.app.paused
    else:
        assert player.app.page == "Game menu"
        player.two(0.3, 0.5, "left")     # back into the game
        assert player.app.page == "game"
    assert player.app.running


@each_game
def test_what_to_do_names_no_keys(play, host, folder, kind):
    """In every state that can be reached quickly."""
    player = open_game(play, folder, kind)
    app = player.app
    for _ in range(3):
        for text in (app.what_to_do(), app.prompt()):
            assert not re.search(
                r"Space|Arrow|Press [A-Z]\b|Enter\b|F\d", text), text
        player.tap(0.75, 0.9)
        if hasattr(app, "advance"):
            app.update(0.05)


@each_game
def test_a_keyboard_still_works(play, host, folder, kind):
    """The same key press reaches the game, and the words name keys."""
    player = open_game(play, folder, kind)
    for code, key in ((62, pg.K_SPACE), (21, pg.K_LEFT), (47, pg.K_s),
                      (131, pg.K_F1)):
        host.send(f"K {code} 1 0")
        host.send(f"K {code} 0 0")
        player.step()
        assert player.since() == [key]
    host.send("K 19 1 1")                # Shift with Up Arrow
    player.step()
    assert "gesture" not in player.app.what_to_do()
    assert "flick" not in player.app.what_to_do()


@each_game
def test_back_leaves_the_game(play, host, folder, kind):
    player = open_game(play, folder, kind)
    host.send("B")
    player.step()
    assert not player.app.running


@each_game
def test_nothing_breaks_with_any_touches(play, host, monkeypatch, folder,
                                         kind):
    close_lists(monkeypatch)
    player = open_game(play, folder, kind)
    app, dice = player.app, random.Random(folder)
    for turn in range(250):
        x, y = dice.random() * 0.9, dice.random()
        what = dice.randrange(5)
        if what == 0:
            player.tap(x, y)
        elif what == 1:
            player.flick(x, y, dice.choice(list(player.WAYS)))
        elif what == 2:
            player.two(x, y, dice.choice([None, *player.WAYS]))
        elif what == 3:
            action = dice.choice((0, 1, 2, 3))
            player.touch(action, x, y, dice.randrange(3))
        else:
            player.step(dice.random())
        for _ in range(4):
            app.update(0.05)
        app.draw()
        if not app.running:              # it was closed from its main menu
            app.running = True
        if app.page != "game" and turn % 10 == 0:
            begin(app)
    assert host.shows > 10
    for finger in range(3):
        player.touch(3, 0, 0, finger)
    assert not player.engine.touches


@each_game
def test_menus(play, host, folder, kind):
    player = play(folder, kind)
    app = player.app
    items = app.page_items()
    player.flick(0.5, 0.5, "right")
    player.flick(0.5, 0.5, "down")
    assert app.choice == 2 % len(items)
    player.flick(0.5, 0.5, "left")
    assert app.choice == 1 and host.said[-1] == items[1]
    host.said.clear()
    player.tap(0.2, 0.9)
    player.step(0.5)                     # a single tap says it again
    assert host.said == [items[1]]
    page = app.page
    player.tap(0.2, 0.9)
    player.tap(0.2, 0.9)                 # a double tap opens it
    assert app.page != page
    if app.page == "game":
        return
    player.two(0.5, 0.5, "left")
    assert app.page == page and app.running


@each_game
def test_sliding_over_a_menu_says_its_lines(play, host, folder, kind):
    player = play(folder, kind)
    app = player.app
    items = app.page_items()
    top, row = {1200: (150, 44), 800: (76, 52)}[app.window.w]
    scale = player.engine.screen.scale

    def line(n):
        return (top + row * (n + 0.5)) * scale / 1080
    player.down(0.5, line(0))
    player.step(0.3)
    for n in range(1, len(items)):
        player.move(0.5, line(n))
        assert app.choice == n and host.said[-1] == items[n]
    player.up(0.5, line(len(items) - 1))
    player.step(1)
    assert app.page == "Main menu" and app.running


# ---- the games one by one ------------------------------------------------
L, R = (0.2, 0.6), (0.8, 0.6)
STEPS = {way: getattr(pg, f"K_{way.upper()}")
         for way in ("up", "down", "left", "right")}

FIGHT = {"left": pg.K_c, "up": pg.K_z, "down": pg.K_x}
TABLE = [
    # folder, original?, {gesture of the left side}, {of the right side}
    ("led-auto-race", True, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"up": pg.K_UP, "down": pg.K_DOWN, "tap": pg.K_SPACE}),
    ("led-auto-race", False, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"up": pg.K_UP, "down": pg.K_DOWN, "tap": pg.K_SPACE, "left": pg.K_g}),
    ("led-basketball", True, STEPS, {"tap": pg.K_SPACE}),
    ("led-basketball", False, STEPS, {"tap": pg.K_SPACE}),
    ("led-bowling", True, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"tap": pg.K_SPACE, "left": pg.K_a, "right": pg.K_d}),
    ("led-bowling", False, {"left": pg.K_LEFT, "right": pg.K_RIGHT,
                            "down": pg.K_DOWN}, {"tap": pg.K_SPACE}),
    ("led-boxing", True, STEPS, {"tap": pg.K_SPACE, "down": pg.K_x}),
    ("led-boxing", False, STEPS, {"tap": pg.K_SPACE, "right": pg.K_v,
                                  **FIGHT}),
    ("led-fencing", None, {"left": pg.K_LEFT, "right": pg.K_RIGHT,
                           "up": pg.K_w, "down": pg.K_q},
     {"tap": pg.K_SPACE, **FIGHT}),
    ("led-golf", True, {}, {"tap": pg.K_SPACE}),
    ("led-golf", False, STEPS, {"tap": pg.K_SPACE}),
    ("led-hockey", True, STEPS, {"tap": pg.K_SPACE}),
    ("led-hockey", False, {**STEPS, "2tap": pg.K_x, "2up": pg.K_b},
     {"tap": pg.K_SPACE}),
    ("led-karate", None, STEPS, {
        "tap": pg.K_SPACE, "right": pg.K_v, "2up": pg.K_e, "2down": pg.K_q,
        **FIGHT}),
    ("led-lantern", None, STEPS, {"tap": pg.K_SPACE}),
    ("led-ski-slalom", True, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"up": pg.K_UP, "down": pg.K_DOWN, "tap": pg.K_SPACE}),
    ("led-ski-slalom", False, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"up": pg.K_UP, "down": pg.K_DOWN, "tap": pg.K_SPACE}),
    ("led-soccer", True, STEPS, {"tap": pg.K_SPACE}),
    ("led-soccer", False, {**STEPS, "2tap": pg.K_x}, {"tap": pg.K_SPACE}),
    ("led-space-defense", True, {"left": pg.K_LEFT, "right": pg.K_RIGHT},
     {"tap": pg.K_SPACE}),
    ("led-space-defense", False, {"left": pg.K_LEFT, "right": pg.K_RIGHT,
                                  "up": pg.K_UP}, {"tap": pg.K_RETURN}),
    ("led-street-fighting", None, STEPS, {"tap": pg.K_SPACE, **FIGHT}),
    ("led-sub-chase", True, STEPS, {"tap": pg.K_SPACE}),
    ("led-sub-chase", False, {**STEPS, "tap": pg.K_f, "2tap": pg.K_t},
     {"tap": pg.K_SPACE}),
    ("led-tank-battle", True, STEPS, {"tap": pg.K_SPACE}),
    ("led-tank-battle", False, STEPS, {
        "tap": pg.K_SPACE, "left": pg.K_z, "right": pg.K_x}),
    ("led-wrestling", None, STEPS, {"tap": pg.K_SPACE, **FIGHT}),
    ("led-football", None, {**STEPS, "tap": pg.K_s, "2tap": pg.K_F2,
                            "2up": pg.K_UP}, {"tap": pg.K_RIGHT}),
    ("led-baseball", None, {"tap": pg.K_t}, {})]


@pytest.mark.parametrize("folder, kind, left, right", TABLE, ids=[
    f"{row[0][4:]}-{row[1]}" for row in TABLE])
def test_each_side(play, folder, kind, left, right):
    for place, gestures in ((L, left), (R, right)):
        for gesture, key in gestures.items():
            player = open_game(play, folder, kind)
            if gesture == "tap":
                player.tap(*place)
            elif gesture == "2tap":
                player.two(*place)
            elif gesture[0] == "2":
                player.two(*place, gesture[1:])
            else:
                player.flick(*place, gesture)
            assert player.since() == [key], (place, gesture)


def test_walk_and_change_direction_without_lifting(play):
    player = open_game(play, "led-karate", None)
    player.tap(*R)
    for _ in range(100):
        player.app.update(0.05)
        if player.game.state == "live":
            break
    x, y = player.flick(*L, "right", lift=False)
    held = player.app.held
    assert held == [pg.K_RIGHT]
    player.move(x + 0.02, y)             # farther the same way: no change
    x, y = player.end(x + 0.02, y, "up")
    player.move(x, y)
    assert player.app.held == [pg.K_UP]
    player.flick(*R, "down", lift=False, finger=1)       # and guard
    assert player.app.held == [pg.K_UP]
    assert player.since() == [pg.K_SPACE, pg.K_RIGHT, pg.K_UP, pg.K_x]
    player.up(x, y)
    assert player.app.held == []


def test_two_fingers_find_the_target_while_the_other_thumb_shoots(play):
    player = open_game(play, "led-lantern", None)
    player.tap(*R)
    for _ in range(100):
        player.app.update(0.05)
        if player.game.state == "live":
            break
    assert "with two fingers" in player.app.what_to_do()
    player.two(*L, lift=False)
    assert player.game.held == {"track"}
    player.down(*R, 2)
    assert player.game.held == {"track", "fire"}
    player.up(*R, 2)
    player.up(*L, 0)
    assert not player.game.held


def test_a_shot_is_held_and_can_be_taken_back(play, host):
    player = open_game(play, "led-basketball", False)
    player.tap(*R)
    player.flick(*L, "right", lift=False)
    player.down(*R, 1)
    assert player.game.state == "meter"
    player.move(0.8, 0.1, 1)
    player.up(0.8, 0.1, 1)
    assert player.game.state == "live" and host.said[-1] == "Taken back."
    assert player.app.held == [pg.K_RIGHT]       # the other thumb goes on
    player.down(*R, 1)
    player.app.update(0.1)
    player.up(*R, 1)
    assert player.game.state not in ("meter", "live")


def test_a_golf_swing_on_the_strip_is_no_stroke(play, host):
    for kind in (True, False):
        player = open_game(play, "led-golf", kind)
        player.down(*R)
        assert player.game.state in ("power", "charge")
        player.move(0.8, 0.1)
        player.up(0.8, 0.1)
        assert player.game.state == "ready"
        assert host.said[-1] == "Taken back."


def test_golf_aims_one_degree_with_two_fingers(play):
    player = open_game(play, "led-golf", False)
    turns = []
    player.game.turn_aim = lambda way, size: turns.append((way, size))
    player.flick(*L, "right")
    player.two(*L, "left")
    assert turns == [(1, 3), (-1, 1)]


def test_football(play, host):
    player = open_game(play, "led-football", None)
    game = player.game
    player.tap(*R)
    player.tap(*R, 1)
    player.down(*L)                      # a longer hold on the left: kick
    player.step(1.1)
    player.up(*L)
    assert player.since() == [pg.K_RIGHT, pg.K_RIGHT, pg.K_k]
    game.team = 1                        # Visitor runs the other way
    player.tap(*R)
    assert player.since() == [pg.K_LEFT]
    game.state, player.app.paused = "live", False
    host.send("B")                       # Back pauses first
    player.step()
    assert player.app.paused and player.app.running
    host.send("B")
    player.step()
    assert not player.app.running


def test_football_is_not_paused_by_accident(play, host):
    player = open_game(play, "led-football", None)
    app = player.app
    for state in ("ready", "live", "dead"):
        player.game.state = state
        player.down(0.01, 0.4)           # Android takes this for its Back
        player.move(0.015, 0.4)
        player.touch(3, 0.015, 0.4)
        host.send("B")
        player.step(0.3)
        assert player.since() == [pg.K_RIGHT]
        assert app.running and not app.paused
    player.game.state = "live"
    player.tap(0.2, 0.17)                # just below the strip
    assert player.since() == [pg.K_s]
    player.down(0.5, 0.1)                # a thumb that rests a little
    player.step(0.7)
    player.up(0.5, 0.1)
    assert not app.paused
    player.step(5)
    host.send("B")                       # the Back button still pauses
    player.step()
    assert app.paused and app.running


def test_a_flick_up_fits_on_the_strip(play):
    player = open_game(play, "led-football", None)
    player.down(0.5, 0.12)
    player.move(0.5, 0.04)               # not 6 millimeters
    player.up(0.5, 0.04)
    assert player.since() == [pg.K_F1]


def test_baseball_left_side_fits_the_moment(play):
    player = open_game(play, "led-baseball", None)
    game = player.game
    player.tap(*L)
    assert player.since() == [pg.K_t]
    game.state = "live"
    ran = []
    game.run = ran.append
    player.down(*L)
    player.up(*L)
    assert ran == [True, False]
    player.since()
    game.state = "half"
    player.tap(*R)
    assert game.state == "half"          # a swing never starts it
    player.since()
    player.tap(*L)
    assert player.since() == [pg.K_RETURN] and game.state != "half"


def test_tank_battle_fires_the_way_of_the_flick(play):
    player = open_game(play, "led-tank-battle", True)
    player.tap(*R)
    shots = []
    player.game.fire = shots.append
    player.flick(*R, "up")
    assert len(shots) == 1 and not player.app.original.trigger


def test_two_boxers_each_from_their_own_end(play):
    def start(app):
        app.set_option("Boxers", app.options["Boxers"][0][1])
        app.play_chosen()
    player = play("led-boxing", True, start)
    assert player.app.original.two
    player.tap(*L)
    assert player.since() == [pg.K_SPACE]
    for _ in range(100):
        player.app.update(0.05)
        if player.game.state == "live":
            break
    player.flick(*L, "right")            # toward the other player
    player.flick(*R, "left")
    player.flick(*L, "up")               # the left hand of that player
    player.flick(*R, "down")
    player.tap(*L)
    player.tap(*R)
    assert player.since() == [pg.K_w, pg.K_UP, pg.K_a, pg.K_LEFT, pg.K_f,
                              pg.K_PERIOD]
    player.two(0.7, 0.5, lift=False)
    assert player.since() == [pg.K_COMMA]


def test_gravity(play):
    player = open_game(play, "led-gravity", True)
    for x in (0.1, 0.5, 0.9):
        player.tap(x, 0.6)
    assert player.since() == [pg.K_LEFT, pg.K_DOWN, pg.K_RIGHT]
    player = open_game(play, "led-gravity", False)
    player.tap(0.6, 0.6)
    assert player.since() == [pg.K_RETURN] and player.game.state == "play"
    for x in (0.1, 0.3, 0.6, 0.9):
        player.tap(x, 0.6)
    assert player.since() == [pg.K_a, pg.K_s, pg.K_d, pg.K_f]
    player.flick(0.5, 0.5, "left")
    assert player.since() == [pg.K_LEFT]


def key_place(player, label):
    key = next(key for zone in player.engine.layout().zones
               for key in zone.keys if key.label == label)
    left, top, right, bottom = key.box
    return (left + right) / 2, (top + bottom) / 2


def test_codebreaker_pad(play, host):
    player = open_game(play, "led-codebreaker", False)
    if player.game.state == "ready":
        player.two(0.3, 0.5, "right")
    player.since()
    host.said.clear()
    player.down(*key_place(player, "1"))
    player.step(0.2)
    player.move(*key_place(player, "2"))
    player.move(*key_place(player, "5"))
    assert host.said == ["1", "2", "5"] and player.game.typed == ""
    player.up(*key_place(player, "5"))
    assert player.game.typed == "5"
    player.down(*key_place(player, "1"))
    player.step(0.2)
    player.move(0.3, 0.1)                # off the pad: nothing
    player.up(0.3, 0.1)
    assert player.game.typed == "5"
    player.two(0.3, 0.5, "left")
    assert player.game.typed == ""
    player.since()
    player.tap(*key_place(player, "Hint"))
    assert player.since() == [] and host.said[-1] == "Hint"
    player.step(1)
    player.tap(*key_place(player, "Hint"))
    player.tap(*key_place(player, "Hint"))
    assert player.since() == [pg.K_h]
    player.two(0.3, 0.5, "up", lift=False)
    player.step(0.6)
    assert player.since() == [pg.K_UP, pg.K_HOME]


def test_brain_baffler(play, host):
    player = open_game(play, "led-word-arcade", False)
    player.two(0.3, 0.5, "right")
    assert player.game.state in ("play", "tell")
    for _ in range(400):
        if player.game.state == "play":
            break
        player.app.update(0.05)
    player.since()
    player.tap(*key_place(player, "C"))
    player.tap(*key_place(player, "A"))
    assert player.game.typed.lower() == "ca"
    player.two(0.3, 0.5, "left")
    assert player.game.typed.lower() == "c"
    assert {"Hint", "Give up"} <= {box[4] for box in host.boxes} or \
        player.step(0.1) is None and "Hint" in {b[4] for b in host.boxes}


def test_a_lost_finger_or_a_phone_call(play, host):
    player = open_game(play, "led-hockey", True)
    player.flick(*L, "right")
    player.down(*R)
    host.send("F")
    player.step()
    assert not player.engine.touches
    assert player.app.page == "Game menu" or not player.app.busy()


def test_flick_down_from_the_very_edge(play, monkeypatch):
    """Android takes that finger away, to show its status bar."""
    seen = close_lists(monkeypatch)
    player = open_game(play, "led-hockey", True)
    player.down(0.5, 0.001)
    player.move(0.5, 0.04)
    player.touch(3, 0.5, 0.05)
    assert len(seen) == 1


def test_swapped_thumbs(play, monkeypatch):
    seen = close_lists(monkeypatch)
    player = open_game(play, "led-boxing", False)
    player.engine.settings["Left and right thumb"] = "swapped"
    player.flick(*R, "up")
    player.flick(*L, "up")
    assert player.since() == [pg.K_UP, pg.K_z]
    player.strip("down")
    lines = seen[0][1]
    assert any(line.startswith("Right side, flick any way") for line in lines)


def test_every_game_has_a_layout_and_a_part_of_the_page(host):
    assert set(layouts.GAMES) == set(OLD)
    assert set(FOLDERS) == {*OLD, *NEW, "led-card-table"}
    for folder in FOLDERS:
        assert guide.TITLES[folder] in guide.sections()
