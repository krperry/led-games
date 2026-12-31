"""Game controllers: the keys of every game, the help, and the real program.

The long tests run in programs of their own, some at the same time.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import pygame  # noqa: E402
import pytest  # noqa: E402

import gamepad  # noqa: E402
import gamepad_keys  # noqa: E402
import menu  # noqa: E402

with_games = pytest.mark.skipif(
    sys.platform != "win32" or not (HERE / "games").is_dir(),
    reason="needs Windows, and the games that update.ps1 gets")

FOLDERS = [game["folder"] for game in json.loads(
    (HERE / "games.json").read_text(encoding="utf-8"))]
REAL = ["menu", "led-bowling", "led-football", "led-baseball", "led-merlin",
        "led-peg-jump", "led-lantern", "led-hockey",
        "led-card-table --card led-blackjack"]


def run(script: str, words: str) -> dict:
    done = subprocess.run(
        [sys.executable, str(HERE / "tests" / script), *words.split()],
        capture_output=True, text=True, timeout=120)
    lines = done.stdout.strip().splitlines()
    if done.returncode or not lines or lines[-1][0] != "{":
        return {"problems": [done.stderr[-1500:]], "error": done.stderr}
    return json.loads(lines[-1])


@pytest.fixture(scope="module")
def tours():
    with ThreadPoolExecutor(6) as pool:
        return dict(zip(FOLDERS, pool.map(
            lambda folder: run("pad_tour.py", folder), FOLDERS)))


@pytest.fixture(scope="module")
def real():
    with ThreadPoolExecutor(5) as pool:
        return dict(zip(REAL, pool.map(
            lambda words: run("pad_real.py", words), REAL)))


@with_games
@pytest.mark.parametrize("folder", FOLDERS)
def test_every_game_plays_with_a_controller(tours, folder):
    assert tours[folder]["problems"] == []
    if folder not in ("led-card-table", "led-lantern"):
        assert tours[folder]["shakes"] > 0


@with_games
def test_the_real_menu(real):
    found = real["menu"]
    assert "error" not in found
    assert (found["second"], found["first"]) == (1, 0)
    assert found["button"] == "Settings, button"
    assert found["list"].startswith("Games list. ")
    assert found["vibration line"].endswith("on")
    assert found["switched off"].endswith("off")
    assert found["felt"] and found["closed"]


@with_games
@pytest.mark.parametrize("words", REAL[1:])
def test_real_games(real, words):
    found = real[words]
    assert "error" not in found, found
    assert found["page"] == found["still"] == "game"
    if words != "led-football":          # Start pauses there
        assert found["start"] == "Game menu"
    assert any("disconnected" in text for text in found["said"][-2:])


@with_games
@pytest.mark.parametrize("folder, line, other", [
    ("led-basketball-advanced", "Full game", ["f", "a"]),
    ("led-soccer-advanced", "Match", ["f", "a"]),
    ("led-football-advanced", "Full game", ["a"]),
    ("led-boxing", "The original game", ["f", "a"]),
    ("led-tennis", "Short game", ["f", "a"])])
def test_two_controllers(folder, line, other):
    found = run("pad_tour.py", f"{folder} --two {line}")
    keys = found["keys"]
    if found["team"] == 1:               # the other player has the ball
        keys = keys[::-1]
    assert keys == [["space", "left"], other]


# ---- small parts ---------------------------------------------------------
class FakePad:
    def __init__(self):
        self.down, self.shakes = set(), []

    def read(self):
        return set(self.down), (0, 0), (0, 0), 0, 0

    def rumble(self, *how):
        self.shakes.append(how)


@pytest.fixture
def control(tmp_path):
    def clock():
        clock.now += 0.01
        return clock.now
    clock.now = 0.0
    it = gamepad.Controllers("", clock, gamepad.Vibration(tmp_path / "c"))
    it.hands[0] = gamepad.Hand(FakePad())
    it.focused = True
    it.app = menu.Menu([], lambda folder: None, lambda text, interrupt: None,
                       it.vibration)
    return it


def test_a_button_held_since_another_window_does_not_count(control):
    hand = control.hands[0]
    hand.settle, hand.pad.down = control.clock() + 0.05, {"b"}
    for _ in range(20):
        assert control.poll() == []
    hand.pad.down = set()
    assert control.poll() == []
    hand.pad.down = {"b"}
    assert [event.key for event in control.poll()] == [pygame.K_ESCAPE] * 2


def test_the_vibration_switch_is_kept(control, tmp_path):
    control.shake(gamepad.HIT)
    assert len(control.hands[0].pad.shakes) == 1
    control.vibration.switch()
    control.busy_until = 0
    control.shake(gamepad.HIT)
    assert len(control.hands[0].pad.shakes) == 1
    assert not gamepad.Vibration(tmp_path / "c").on


def test_a_weak_shake_does_not_cut_a_strong_one(control):
    control.shake(gamepad.STRONG)
    control.shake(gamepad.TICK)
    assert control.hands[0].pad.shakes == [gamepad.STRONG]


def test_sticks():
    assert gamepad.direction((0.5, 0), set(), "four") == set()
    assert gamepad.direction((0.5, 0), {"right"}, "four") == {"right"}
    assert gamepad.direction((0.7, 0.6), set(), "four") == {"right"}
    assert gamepad.direction((0.7, 0.6), set(), "eight") == {"right", "down"}


@with_games
def test_help_is_added_once(tmp_path):
    page = (HERE / "games" / "led-bowling" / "assets" / "help.html"
            ).read_text(encoding="utf-8")
    part = gamepad_keys.help_section("led-bowling", {})
    once = gamepad_keys.add_to_page(page, part)
    assert once != page and gamepad_keys.add_to_page(once, part) == once
