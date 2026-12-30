"""Gives every game the files for game controllers, and the words about them.

    uv run share_gamepad.py               all games beside this file
    uv run share_gamepad.py led-chess     only these

Run it after a change in gamepad.py or gamepad_keys.py. It copies both and their test, writes
the part Game controller in README.md, and makes the help page again. It
commits nothing.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gamepad_keys

HERE = Path(__file__).resolve().parent
FILES = "gamepad.py", "gamepad_keys.py"
PLACES = "## Settings\n", "## How to get past the line\n"


def share(folder: str) -> str:
    game = HERE / folder
    for name in FILES:
        (game / name).write_bytes((HERE / name).read_bytes())
    test = "test_gamepad.py"
    (game / "tests" / test).write_bytes((HERE / "shared" / test).read_bytes())
    # Every game has modules of the same names, so each needs its own Python.
    done = subprocess.run([sys.executable, __file__, "--words", folder],
                          capture_output=True, text=True)
    return f"{folder}: {done.stderr if done.returncode else 'done'}"


def write_words(folder: str) -> None:
    import gamepad_help
    game = HERE / folder
    modes = gamepad_help.find_modes(folder, game)
    readme = game / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(rf"^## {gamepad_keys.HEADING}\n.*?(?=^## )", "", text,
                  flags=re.S | re.M)
    place = next(place for place in PLACES if f"\n{place}" in text)
    text = text.replace(place, gamepad_keys.readme_section(folder, modes)
                        + place, 1)
    readme.write_text(text, encoding="utf-8", newline="\n")
    if (game / "make_help.py").is_file():
        subprocess.run([sys.executable, "make_help.py"], cwd=game, check=True,
                       capture_output=True)
    else:                                # a help page written by hand
        page = game / "assets" / "help.html"
        page.write_text(gamepad_keys.add_to_page(
            page.read_text(encoding="utf-8"),
            gamepad_keys.help_section(folder, modes)),
            encoding="utf-8", newline="\n")


def main() -> None:
    if sys.argv[1:2] == ["--words"]:
        write_words(sys.argv[2])
        return
    folders = sys.argv[1:] or [game["folder"] for game in json.loads(
        (HERE / "games.json").read_text(encoding="utf-8"))]
    with ThreadPoolExecutor(6) as pool:
        for line in pool.map(share, folders):
            print(line)


if __name__ == "__main__":
    main()
