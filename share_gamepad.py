"""Gives every game the files that all of them share.

    uv run share_gamepad.py               all games beside this file
    uv run share_gamepad.py led-chess     only these

Run it after a change in one of FILES or SHELL. It copies them and their
tests, writes the part Game controller in README.md, and makes the help page
again. It commits nothing.
"""
import json
import re
import subprocess
import sys
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gamepad_keys

HERE = Path(__file__).resolve().parent
FILES = ("gamepad.py", "gamepad_keys.py", "crashlog.py", "dialog.py",
         "speech.py", "together.py", "updates.py")
TESTS = "conftest.py", "test_gamepad.py", "test_together.py"
SHELL = "shell.py", "gamemenu.py"        # Football and Baseball have none
REPORTS = "Updates and problem reports"
MORE = [
    "If you installed this game by itself, it can look for a new version. "
    "Choose Check for updates in the main menu. If there is one, you hear "
    "its number, and you decide whether to install it. Your scores and "
    "settings stay. The game looks by itself only if you turn on Look for "
    "updates at the start, in Settings. Then it asks GitHub, where the game "
    "is published, and tells it nothing about you.",
    "If the game stops with an error or does not answer any more, it writes "
    "a report. The next time you open the game, it asks what to do with it. "
    "You can also choose Send a problem report in the Help menu. You can "
    "read the report, save a copy, write an email with it, or delete it. "
    "Nothing is ever sent until you send the email yourself.",
    "The report tells what went wrong in the game, and the versions of the "
    "game, of Windows and of your screen reader. Your name, your files and "
    "other personal information are not in it. Open the log folder shows "
    "where the reports are. Only the last five are kept.",
    "If you play this game in LED Games, the lines for updates and reports "
    "are in the Settings of LED Games instead. Game controllers, Controller "
    "vibration, Sounds for blind players and the Opening announcement follow "
    "the Settings of LED Games there, until you change one of them in this "
    "game."]
PLACES = "## Settings\n", "## How to get past the line\n"


def share(folder: str) -> str:
    game = HERE / folder
    for name in FILES:
        (game / name).write_bytes((HERE / name).read_bytes())
    for name in SHELL:
        if (game / name).exists():
            (game / name).write_bytes((HERE / "shared" / name).read_bytes())
    for name in TESTS:
        (game / "tests" / name).write_bytes(
            (HERE / "shared" / name).read_bytes())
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
    for heading in (gamepad_keys.HEADING, REPORTS):
        text = re.sub(rf"^## {heading}\n.*?(?=^## )", "", text,
                      flags=re.S | re.M)
    place = next(place for place in PLACES if f"\n{place}" in text)
    more = "\n\n".join([f"## {REPORTS}", *(textwrap.fill(
        part, 78, break_on_hyphens=False) for part in MORE)]) + "\n\n"
    text = text.replace(place, gamepad_keys.readme_section(folder, modes)
                        + more + place, 1)
    readme.write_text(text, encoding="utf-8", newline="\n")
    if (game / "make_help.py").is_file():
        subprocess.run([sys.executable, "make_help.py"], cwd=game, check=True,
                       capture_output=True)
    else:                                # a help page written by hand
        page = game / "assets" / "help.html"
        text = re.sub(r'<h2 id="reports">.*?(?=<h2)', "",
                      page.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r'<li><a href="#reports">.*?</li>\n', "", text)
        text = gamepad_keys.add_to_page(
            text, gamepad_keys.help_section(folder, modes))
        for before, new in (
                ('<h2 id="hear">', f'<h2 id="reports">{REPORTS}</h2>\n'
                 + "".join(f"<p>{part}</p>\n" for part in MORE)),
                ('<li><a href="#hear">',
                 f'<li><a href="#reports">{REPORTS}</a></li>\n')):
            assert text.count(before) == 1, before
            text = text.replace(before, new + before)
        page.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    if sys.argv[1:2] == ["--words"]:
        write_words(sys.argv[2])
        return
    folders = sys.argv[1:] or [game["folder"] for game in json.loads(
        (HERE / "games.json").read_text(encoding="utf-8"))]
    (HERE / "tests" / "conftest.py").write_bytes(
        (HERE / "shared" / "conftest.py").read_bytes())
    with ThreadPoolExecutor(6) as pool:
        for line in pool.map(share, folders):
            print(line)


if __name__ == "__main__":
    main()
