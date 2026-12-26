"""Starts the menu or a game. The app calls this from Runner.kt."""
import importlib.util
import os
import sys
import traceback
import webbrowser
from pathlib import Path


def prepare(host, root: str, data: str, folder: str) -> Path:
    here = Path(root)
    os.environ["APPDATA"] = data         # where the games keep scores
    from ledphone import phone
    phone.host = host
    from ledphone import gestures
    from ledphone import guide
    from ledphone import reader
    guide.load(here)
    gestures.engine.__init__(folder)
    phone.use_voice(gestures.engine.settings)
    webbrowser.open = reader.open_help
    return here


def attempt(work) -> int:
    """0 if all went well. A problem is written to Android's log."""
    try:
        work()
    except SystemExit as leaving:
        return int(bool(leaving.code))
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


def run_menu(host, root: str, data: str) -> int:
    def work():
        here = prepare(host, root, data, "")
        sys.path.insert(0, str(here))
        from ledphone import phone_menu
        phone_menu.run(here)
    return attempt(work)


def run_game(host, root: str, data: str, folder: str) -> int:
    """Run a game just as main.py of LED Games does on a computer."""
    def work():
        here = prepare(host, root, data, folder)
        spec = importlib.util.spec_from_file_location(
            "led_games_main", here / "main.py")
        led_games = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(led_games)
        led_games.run_game(folder, [])
    return attempt(work)
