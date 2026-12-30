"""Game controllers on the phone, through gamepad.py of the games."""
import re

import pygame as pg
import pytest

import gamepad
from ledphone import pads
from ledphone import reader


class Hands:
    """A pretend controller. The lines are those of Pads.kt."""
    def __init__(self, player, host, folder):
        self.player, self.host, self.clock = player, host, [1e6]
        gamepad.install(folder)
        self.connect()

    @property
    def controllers(self): return gamepad.install.controllers

    def step(self, seconds=0.05):
        """One turn of a main loop, as in shell.py."""
        app = self.player.app
        found = []
        self.clock[0] += seconds
        real, pg.event.app = getattr(pg.event, "app", None), app
        from ledphone import gestures
        gestures.engine.app = app
        # gamepad.py looks for the app that called, by its self.
        found = Loop.events(app)
        pg.event.app = real
        if self.controllers:
            self.controllers.clock = lambda: self.clock[0]
        for event in found:
            self.player.handle(event, pg)
        return [event.key for event in found if event.type == pg.KEYDOWN]

    def connect(self, number=7):
        self.host.send(f"J {number} + Xbox Wireless Controller")
        for _ in range(12):              # it settles first
            self.step()

    def press(self, name, number=7):
        self.host.send(f"J {number} B {name} 1")
        keys = self.step()
        self.host.send(f"J {number} B {name} 0")
        self.step()
        return keys

    def axes(self, *values, number=7):
        values = [*values, *[0] * (8 - len(values))]
        self.host.send(f"J {number} A " + " ".join(map(str, values)))
        return self.step()


class Loop:
    @staticmethod
    def events(app):
        self = app                       # noqa: F841  gamepad.py finds it
        return pg.event.get()


@pytest.fixture
def hold(play, host):
    def start(folder, begin=None):
        player = play(folder, None if folder != "led-hockey" else False,
                      begin or (lambda app: app.play_chosen()))
        return player, Hands(player, host, folder)
    return start


def test_the_buttons_play_hockey(hold):
    player, hands = hold("led-hockey")
    assert gamepad.READY and len(hands.controllers.hands) == 1
    keys = hands.press("a")
    assert keys == [pg.K_SPACE]
    assert hands.press("start") == [pg.K_ESCAPE]
    assert player.app.running and player.app.page == "Game menu"
    assert hands.press("b") == [pg.K_ESCAPE]
    assert player.app.page == "game"


def test_sticks_triggers_and_the_pad(hold):
    player, hands = hold("led-hockey")
    hands.press("a")
    assert hands.axes(1.0) == [pg.K_RIGHT]
    assert hands.controllers.hands[7].keys == {"right": pg.K_RIGHT}
    hands.axes(0)
    assert not hands.controllers.hands[7].keys
    assert hands.axes(0, 0, 0, 0, 0, 0, 0, -1) == [pg.K_UP]
    hands.axes(0)
    mode = hands.controllers.mode()
    trigger = mode.binds.get("rt", ("", ""))[0]
    if trigger and isinstance(trigger, str):
        assert hands.axes(0, 0, 0, 0, 0, 1.0) == [gamepad.key_code(trigger)]
        hands.axes(0)
        assert hands.press("rt") == [gamepad.key_code(trigger)]


def test_a_quick_tap_between_two_looks_counts(hold, host):
    _, hands = hold("led-hockey")
    host.send("J 7 B a 1")
    host.send("J 7 B a 0")
    assert hands.step() == [pg.K_SPACE]
    assert hands.step() == []


def test_it_vibrates(hold, host):
    player, hands = hold("led-hockey")
    host.shakes.clear()
    hands.controllers.busy_until = 0
    hands.controllers.shake(gamepad.HIT)
    assert host.shakes == [(7, 0.6, 0.7, 170)]
    hands.controllers.vibration.switch(False)
    host.shakes.clear()
    hands.controllers.shake(gamepad.HIT)
    assert not host.shakes
    assert gamepad.SWITCH in player.app.pages["Settings"]


def test_a_lost_controller_stops_the_game(hold, host):
    player, hands = hold("led-hockey")
    hands.press("a")
    for _ in range(100):
        player.app.update(0.05)
        if player.app.busy():
            break
    host.send("J 7 -")
    hands.step()
    assert player.app.page == "Game menu" and not pads.found
    assert "Controller disconnected" in " ".join(host.said)


def test_leaving_the_app_lets_go(hold, host):
    player, hands = hold("led-hockey")
    hands.press("a")
    hands.axes(1.0)
    host.send("F")
    hands.step()
    hands.step()
    assert not player.app.held and pads.found[0].axes == [0.0] * 6


@pytest.mark.parametrize("folder", ["led-hockey", "led-hearts", "led-chess",
                                    "led-boxing", "led-football-advanced",
                                    "led-bridge", "led-tennis"])
def test_the_words_name_buttons(hold, folder):
    player, hands = hold(folder)
    hands.press("up")
    for text in (player.app.what_to_do(), player.app.prompt()):
        assert not re.search(r"Space bar|\bEnter\b|\bF1\b|\bArrow\b|thumb|"
                             r"[Ff]lick", text), text
    player.tap(0.5, 0.1)                 # and gestures again after a touch
    assert not player.engine.pad


def test_buttons_in_the_words():
    from ledphone import words
    names = {**words.PAD_MENU, "space": "X", "d": "Y",
             "k": "the right stick for: Kick"}
    for text, want in (
            ("Press Space or Enter to start.", "Press X or A to start."),
            ("Press Enter.", "Press A."),
            ("Up and Down Arrow, then Enter.",
             "up and down on the directional pad, then A."),
            ("D draws a card.", "Y draws a card."),
            ("A card is there. I think so.", "A card is there. I think so."),
            ("Press the arrow keys.", "Press the directional pad.")):
        assert words.for_pad(text, names) == want
    assert words.short_for_pad("Space: start   D: draw", names) \
        == "X: start   Y: draw"


def test_a_list_of_the_app_obeys_the_controller(hold, host):
    player, hands = hold("led-hockey")
    page = reader.ListPage("Test", lambda: ["one", "two", "three"])
    clock = [hands.clock[0]]

    def tick():
        clock[0] += 0.1
        return clock[0]
    hands.controllers.clock = tick
    steps = ["J 7 B down 1", "J 7 B down 0", "J 7 B down 1", "J 7 B down 0",
             "J 7 B b 1"]

    def take():
        lines, host.lines = host.lines, []
        return "\n".join(lines + ([steps.pop(0)] if steps else ["B"]))
    host.take = take
    assert page.run()
    assert page.choice == 2 and player.app.running
    assert hands.controllers.app is player.app


def test_lantern_looks_for_itself(hold):
    player, hands = hold("led-lantern")
    hands.press("a")
    hands.press("a")
    assert player.app.running
    assert player.app.pads
