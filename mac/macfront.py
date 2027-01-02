"""Hands the keyboard from one of our programs to another.

When a Mac program ends, the Finder gets the keyboard, and not the program
that started it.
"""
import subprocess
import sys
import threading
from pathlib import Path


def front(process: int) -> None:
    """Bring this program to the front. Call it in the one that is there."""
    try:
        from AppKit import NSRunningApplication
        app = NSRunningApplication \
            .runningApplicationWithProcessIdentifier_(process)
        if app:
            app.activateWithOptions_(3)  # all windows, ignoring the others
    except Exception as error:
        print("The window did not come back:", error, file=sys.stderr)


def return_after(game: subprocess.Popen) -> None:
    """Come back when the game ends, even if it crashed."""
    bundle = Path(sys.executable).parents[2]
    if bundle.suffix != ".app":
        return

    def work() -> None:
        game.wait()
        subprocess.run(["open", str(bundle)], check=False)
    threading.Thread(target=work, daemon=True, name="front").start()
