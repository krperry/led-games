"""Starts the menu or a game. The app calls this from GameScreen.kt."""
import __future__
import importlib.machinery
import importlib.util
import os
import sys
import traceback
import webbrowser
from pathlib import Path

TABLE = "led-card-table"


def read_hints_late() -> None:
    """The games are made for Python 3.14, which looks at the types in a
    program only when somebody asks. The phone has 3.13, which looks at once,
    and stumbles over names that come later or mean something else there."""
    if sys.version_info >= (3, 14):
        return
    def compiled(self, data, path, *, _optimize=-1):
        return compile(data, path, "exec", dont_inherit=True,
                       flags=__future__.annotations.compiler_flag,
                       optimize=_optimize)
    importlib.machinery.SourceFileLoader.source_to_code = compiled


def prepare(host, root: str, data: str, folder: str) -> Path:
    read_hints_late()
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
    # At the end: a game has files of the same names, and its own come first.
    sys.path.append(str(here))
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
        from ledphone import phone_menu
        phone_menu.run(here)
    return attempt(work)


def run_game(host, root: str, data: str, folder: str, card: str = "") -> int:
    """Run a game just as main.py of LED Games does on a computer.

    card is a game that was started at the Card Table.
    """
    def work():
        here = prepare(host, root, data, card or folder)
        if folder == TABLE:
            from ledphone import table
            table.prepare(card)
        spec = importlib.util.spec_from_file_location(
            "led_games_main", here / "main.py")
        led_games = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(led_games)
        led_games.run_game(folder, ["--card", card] if card else [])
    return attempt(work)
