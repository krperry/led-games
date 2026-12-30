"""The menu of all games on the phone, and the lists of this app."""
import pygame as pg
import pytest
from conftest import FOLDERS, MM, REPO, H, Player, W

from ledphone import guide
from ledphone import phone


@pytest.fixture
def menu(host, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO))
    from ledphone import gestures
    from ledphone import phone_menu
    app = phone_menu.PhoneMenu([       # those that the phone gets
        game for game in phone_menu.menu.installed_games(REPO)
        if game["folder"] in FOLDERS])
    gestures.engine.__init__("")
    host.send(f"S {W} {H} {MM} 480 0 1.2")
    player = Player(app, gestures.engine, host)
    app.deaf = 0
    player.step()
    return player


def double_tap(player):
    player.tap(0.4, 0.8)
    player.tap(0.4, 0.8)


def go_to(player, title):
    player.app.choice = player.app.items.index(title)


def test_start_a_game_and_come_back(menu, host):
    app = menu.app
    assert app.items[-1] == "Quit" and len(app.items) == len(FOLDERS) + 5
    menu.flick(0.5, 0.5, "right")
    assert host.said[-1].startswith("Backgammon")
    double_tap(menu)
    assert host.started == ["led-backgammon"]
    app.update(0.1)
    menu.flick(0.5, 0.5, "right")        # nothing moves behind a game
    assert app.choice == 1
    host.result = 0
    app.update(0.1)
    app.update(0.1)
    for _ in range(10):
        app.update(0.1)
    assert host.said[-1].endswith(app.line()) and not app.playing
    host.send("B")
    host.send("B")
    menu.step()
    assert not app.running


def test_a_broken_game_is_told(menu, host):
    double_tap(menu)
    host.result = 1
    for _ in range(12):
        menu.app.update(0.1)
    assert "stopped because of a problem" in host.said[-1]


def test_slide_over_the_games(menu, host):
    menu.down(0.5, (106 + 8 + 47 * 2.5) * 1.2 / H)
    menu.step(0.3)
    assert menu.app.choice == 2
    menu.move(0.5, (106 + 8 + 47 * 5.5) * 1.2 / H)
    assert menu.app.choice == 5 and "Blackjack" in host.said[-1]


def script(host, *steps):
    """What a player does while a list is open: one step for each look."""
    rest = list(steps)
    clock = [5000.0]

    def take():
        lines, host.lines = host.lines, []
        return "\n".join(lines + ([rest.pop(0)] if rest else ["B"]))
    host.take = take
    return clock


def key(code): return f"K {code} 1 0"


def test_settings(menu, host):
    go_to(menu, "Phone settings")
    script(host, key(20), key(20), key(66), key(20), key(66))
    menu.app.choose()
    assert phone.load_settings() == {
        "Voice": "",
        "Speech speed": "as in Android",
        "Flick length": "long", "Left and right thumb": "swapped",
        "Vibration": "off"}
    assert menu.engine.settings["Flick length"] == "long"
    assert menu.app.running and menu.app.drawn is None


def test_voice_and_speed(menu, host):
    go_to(menu, "Phone settings")
    script(host, key(66), key(20), key(20),
           key(66),                              # the second voice
           key(20), key(66), key(123), key(66))          # the highest speed
    menu.app.choose()
    chosen = phone.load_settings()
    assert chosen["Voice"] == "en-b"
    assert chosen["Speech speed"] == "400 percent"
    assert host.voice == ("en-b", 4.0)


def test_going_back_keeps_the_old_speed(menu, host):
    go_to(menu, "Phone settings")
    script(host, key(20), key(66), key(20), key(111))
    menu.app.choose()
    assert host.voice == ("", 0.0)
    assert phone.load_settings()["Speech speed"] == "as in Android"


def test_gestures_of_any_game(menu, host):
    go_to(menu, "Gestures")
    script(host, key(20), key(66), key(20), key(20), key(111), key(111))
    menu.app.choose()
    text = " ".join(host.said)
    assert "Auto Race" in text and "The original game" in text
    assert "change lanes" in text and host.shows >= 2


def test_support(menu, host):
    go_to(menu, "Support")
    assert "kperry@blinksoft.com" in menu.app.line()
    menu.app.choose()
    assert host.mail == "kperry@blinksoft.com" and menu.app.running
    host.has_mail = False
    menu.app.choose()
    assert "no email app" in host.said[-1]


def test_practice(menu, host):
    go_to(menu, "Practice the gestures")
    menu.app.choose()
    menu.flick(0.2, 0.6, "up")
    assert host.said[-1] == "Left side: flick up."
    menu.two(0.7, 0.6, "down")
    assert host.said[-1] == "Right side: two-finger flick down."
    menu.tap(0.7, 0.6)
    assert host.said[-1] == "Right side: tap."
    menu.down(0.5, 0.1)
    menu.step(0.6)
    menu.up(0.5, 0.1)
    assert not menu.app.practicing and menu.app.running


def test_talkback_is_to_be_off(menu, host):
    host.talkback = True
    menu.app.update(0.1)
    menu.step(2)
    assert not any("TalkBack" in text for text in host.said)
    host.send("W")                       # only when the player comes back
    menu.step(0.1)
    menu.step(1.5)
    assert "turn TalkBack off" in host.said[-1]
    count = len(host.said)
    menu.step(5)
    assert len(host.said) == count
    host.talkback = False
    menu.app.update(0.1)
    assert "is ready" in host.said[-1]


def test_three_fingers_change_the_speech(menu, host):
    before = menu.app.choice
    menu.three(0.4, 0.6, "up")           # faster than Android's own speed
    assert host.voice == ("", 1.25)
    assert host.said[-1] == "Speed 125 percent."
    for y in (0.05, 0.4):
        menu.three(0.4, y, "down")
    assert host.voice == ("", 0.75)
    menu.three(0.4, 0.5, "right")
    assert host.voice == ("en-a", 0.75) and "United States" in host.said[-1]
    menu.three(0.4, 0.5, "left")
    assert host.voice == ("", 0.75)
    for up, down in (("left", "right"), ("right", "left")):
        host.up = up                     # the phone is held upright
        menu.three(0.4, 0.5, up)
        assert host.voice == ("", 1.0)
        menu.three(0.4, 0.5, down)
        assert host.voice == ("", 0.75)
    host.up = "up"
    assert phone.load_settings()["Speech speed"] == "75 percent"
    assert menu.app.choice == before and menu.app.running
    assert not menu.engine.touches


def test_one_slip_does_not_close_the_app(menu, host):
    menu.two(0.4, 0.5, "left")
    assert menu.app.running and "once more" in host.said[-1]
    menu.two(0.4, 0.5, "left")
    assert not menu.app.running


def test_the_speech_changes_in_a_game_too(play, host):
    player = play("led-golf", True, lambda app: app.play_chosen())
    player.three(0.4, 0.12, "up")        # on the strip, so nothing shoots
    assert host.voice == ("", 1.25)
    assert player.since() == [] and player.app.page == "game"


def test_draw(menu, host):
    menu.app.draw()
    assert host.shows == 1


def test_help_page(play, host):
    from ledphone import reader
    player = play("led-golf", True)
    script(host, key(20), key(123), key(111))
    page = REPO / "games" / "led-golf" / "assets" / "help.html"
    assert reader.open_help(page.as_uri())
    assert any("names keys" in text for text in host.said)
    assert "kperry@blinksoft.com" in " ".join(host.said)
    assert player.app.running
    assert not reader.open_help("https://example.com")


def test_lines_are_short_enough_to_hear():
    for folder in FOLDERS:
        for line in guide.lines(folder):
            assert len(line) < 330, line


def test_a_controller_in_the_menu(menu, host):
    menu.engine.pad = True
    menu.app.key(pg.K_F1)
    assert "bumpers" in host.said[-1] and "Arrow" not in host.said[-1]
    menu.app.voice("Controller connected.")
    assert host.said[-1] == "Controller connected."
    menu.app.playing = object()          # the game says it already
    menu.app.voice("Controller disconnected.")
    assert host.said[-1] == "Controller connected."
