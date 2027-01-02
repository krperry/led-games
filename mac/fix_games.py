"""The one change that only a Mac needs in a game: how Card Table and its
games hand the keyboard to each other."""
from pathlib import Path

seat = Path("games/led-card-table/seat.py")
text = seat.read_text("utf-8")
old = '    if sys.platform == "win32" and process:\n'
assert text.count(old) == 1, "seat.py has changed"
seat.write_text(text.replace(old, '''    if sys.platform == "darwin" and process:
        import macfront
        macfront.front(process)
''' + old), "utf-8", newline="\n")
