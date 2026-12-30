"""Adds the part about controllers to the help page of a staged game.

stage.py runs this once for each game, because every game has modules of the
same names, and each needs a Python of its own:

    python gamepad_help.py led-chess build/stage/led-chess
"""
import os
import sys
import tempfile
from pathlib import Path


def find_modes(folder: str, target: Path) -> dict:
    """What each kind of game in this folder does with the buttons."""
    os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    os.environ["APPDATA"] = tempfile.gettempdir()    # not the player's own
    sys.dont_write_bytecode = True
    import gamepad_keys
    if folder == "led-card-table":       # a menu, which starts no Play
        return {}
    sys.path.insert(0, str(target))
    sys.modules.pop("main", None)
    import main as game
    return gamepad_keys.modes_for(folder, game.App,
                                  target / "assets" / "help.html")


def main(folder: str, target: Path) -> None:
    modes = find_modes(folder, target)
    import gamepad_keys
    page = target / "assets" / "help.html"
    text = page.read_text(encoding="utf-8")
    page.write_text(gamepad_keys.add_to_page(
        text, gamepad_keys.help_section(folder, modes)),
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
