import json
import os
import re
import sys
import tomllib
from pathlib import Path

import pygame
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import menu  # noqa: E402
import stage  # noqa: E402

GAMES = json.loads((HERE / "games.json").read_text(encoding="utf-8"))


class Process:
    returncode = None

    def poll(self):
        return self.returncode


@pytest.fixture
def app():
    said, started = [], []

    def start(folder):
        started.append(folder)
        return Process()
    app = menu.Menu(GAMES, start, lambda text, interrupt: said.append(text))
    app.said, app.started = said, started
    app.update(2)
    return app


def test_versions_match():
    project = tomllib.loads((HERE / "pyproject.toml").read_text("utf-8"))
    assert project["project"]["version"] == menu.VERSION
    assert f"## {menu.VERSION}" in (HERE / "CHANGELOG.md").read_text("utf-8")


def test_every_game_is_complete_and_listed_once():
    for game in GAMES:
        assert set(game) - {"beta", "android"} == {"folder", "title", "about", "repo"}
        assert game.get("beta", True) is True
        assert game.get("android", False) is False
        assert re.fullmatch(r"led-[a-z-]+", game["folder"])
    assert len({game["folder"] for game in GAMES}) == len(GAMES)


def test_the_readme_names_the_games_of_the_menu():
    words = " ".join((HERE / "README.md").read_text("utf-8").split())
    part = words[words.index("The games are"):words.index("## Download")]
    part = part[len("The games are "):part.index(".")]
    named = re.split(r", | and ", part)
    assert sorted(named) == sorted(game["title"] for game in GAMES)


def test_only_a_beta_has_the_beta_games():
    games = [{"folder": "led-a"}, {"folder": "led-b", "beta": True}]
    assert stage.chosen_games(games, "1.1.0-beta.1") == games
    assert stage.chosen_games(games, "1.1.0") == games[:1]


def test_the_menu_says_whether_it_is_a_beta():
    assert ("Beta" in menu.NAME) == ("-" in menu.VERSION)


def test_games_are_never_committed():
    ignored = (HERE / ".gitignore").read_text("utf-8").split()
    assert "/games/" in ignored and "/led-*/" in ignored


def test_greeting_says_the_first_game(app):
    assert "LED Games" in app.said[-1] and GAMES[0]["title"] in app.said[-1]


def test_arrows_go_around(app):
    app.key(pygame.K_UP)
    assert app.said[-1] == "Quit"
    app.key(pygame.K_DOWN)
    assert app.said[-1].startswith(GAMES[0]["title"])


def test_letters_go_through_the_games_that_start_with_them(app):
    heard = []
    for _ in range(9):
        app.key(pygame.K_s)
        heard.append(app.items[app.choice])
    assert heard == ["Ski Slalom", "Soccer", "Soccer Advanced", "Solitaire",
                     "Space Defense", "Spades", "Street Fighting",
                     "Sub Chase", "Ski Slalom"]


def test_a_letter_with_no_game_does_nothing(app):
    app.key(pygame.K_z)
    assert app.choice == 0


def test_enter_starts_every_game(app):
    for game in GAMES:
        app.key(pygame.K_RETURN)
        assert app.started[-1] == game["folder"]
        app.playing.returncode = 0
        app.update(0.1)
        app.update(1)
        assert app.said[-1].startswith(f"{menu.NAME}. {game['title']}")
        app.key(pygame.K_DOWN)


def test_only_one_game_at_a_time(app):
    app.key(pygame.K_RETURN)
    app.key(pygame.K_RETURN)
    app.key(pygame.K_ESCAPE)
    assert len(app.started) == 1 and app.running
    assert "still open" in app.said[-1]


def test_the_escape_that_left_a_game_does_not_close_the_menu(app):
    app.key(pygame.K_RETURN)
    app.playing.returncode = 0
    app.update(0.1)
    app.key(pygame.K_ESCAPE)
    assert app.running
    app.update(1)
    app.key(pygame.K_ESCAPE)
    assert not app.running


def test_a_crash_is_announced(app):
    app.key(pygame.K_RETURN)
    app.playing.returncode = 1
    app.update(0.1)
    app.update(1)
    assert "stopped because of a problem" in app.said[-1]


def test_a_game_that_cannot_start_is_announced(app):
    def broken(folder):
        raise OSError("no such file")
    app.start = broken
    app.key(pygame.K_RETURN)
    assert "could not start" in app.said[-1] and not app.playing


def test_every_line_can_be_clicked(app):
    area = app.picture_area()
    for line in range(len(GAMES)):
        app.choice = line                # a long menu scrolls to it
        row = line - app.first_row()
        y = menu.BOARD.y + 8 + row * menu.ROW + 10
        app.click((area.x + 300 * area.w // menu.WIDTH,
                   area.y + y * area.h // menu.HEIGHT + 1))
        assert app.started[-1] == GAMES[line]["folder"]
        app.playing = None


def test_quit(app):
    app.key(pygame.K_END)
    app.key(pygame.K_RETURN)
    assert not app.running


def test_the_menu_scrolls_and_draws(app):
    app.say(menu.KEYS)
    for app.choice in range(len(app.items)):
        assert 0 <= app.choice - app.first_row() < menu.ROWS
        app.draw()


def make_game(folder, line):
    (folder / "assets").mkdir(parents=True)
    (folder / "main.py").write_text(
        "import sys\nfrom pathlib import Path\nimport colorsys\n"
        f"import sounds\n{line}\n")
    (folder / "sounds.py").write_text("from math import pi\n")
    (folder / "make_icon.py").write_text("import tkinter\n")
    return folder


def test_staging_a_game(tmp_path):
    source = make_game(tmp_path / "led-x", f"ASSETS = {stage.ALONE}")
    imports = stage.stage_game(source, tmp_path / "out")
    assert imports == {"import sys", "from pathlib import Path",
                       "import colorsys", "from math import pi"}
    text = (tmp_path / "out" / "main.py").read_text()
    assert "ASSETS = Path(__file__).parent" in text
    assert not (tmp_path / "out" / "make_icon.py").exists()


def test_staging_a_table_with_games_inside(tmp_path):
    source = make_game(tmp_path / "led-x", "")
    inside = make_game(source / "games" / "led-y", "import wave")
    (inside / "table.json").write_text("{}")
    assert "import wave" in stage.stage_game(source, tmp_path / "out")
    copy = tmp_path / "out" / "games" / "led-y"
    assert (copy / "main.py").is_file() and (copy / "table.json").is_file()


def test_only_the_card_table_keeps_its_escape(monkeypatch, tmp_path):
    import main
    monkeypatch.setattr(main, "GAMES", tmp_path)
    monkeypatch.setattr(sys, "path", sys.path[:])
    monkeypatch.setattr(sys, "argv", sys.argv[:])
    monkeypatch.setitem(sys.modules, "__main__", sys.modules["__main__"])
    changed = []
    monkeypatch.setattr(main, "leave_with_escape", changed.append)
    for folder in ("led-card-table", "led-war"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "main.py").write_text("")
        main.run_game(folder, [])
    assert len(changed) == 1


def test_staging_stops_at_an_unknown_use_of_meipass(tmp_path):
    source = make_game(tmp_path / "led-x", "print(sys._MEIPASS)")
    with pytest.raises(SystemExit):
        stage.stage_game(source, tmp_path / "out")


def test_escape_closes_a_game_and_shift_escape_does_not(monkeypatch):
    import main
    monkeypatch.setattr(pygame.event, "get", pygame.event.get)  # put it back
    main.leave_with_escape(pygame)
    pygame.event.clear()
    for key, mod in ((pygame.K_ESCAPE, 0), (pygame.K_ESCAPE,
                     pygame.KMOD_LSHIFT), (pygame.K_a, 0)):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key,
                                             mod=mod))
    seen = [event for event in pygame.event.get()
            if event.type in (pygame.KEYDOWN, pygame.QUIT)]
    assert [event.type for event in seen] == [
        pygame.QUIT, pygame.KEYDOWN, pygame.KEYDOWN]
    assert seen[1].key == pygame.K_ESCAPE
