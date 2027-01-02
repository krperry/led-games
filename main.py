"""LED Games: one menu for all the LED games. Run with: uv run main.py

The same program is also every game. The menu starts itself again with
--game FOLDER, so each game runs in its own process, just as it does alone.
"""
import os
import subprocess
import sys
import types
from pathlib import Path

if sys.platform == "darwin":             # where every game saves its files
    os.environ.setdefault("APPDATA", str(
        Path.home() / "Library" / "Application Support"))
# A menu of games itself. There Escape goes back one step at a time.
KEEP_ESCAPE = ("led-card-table",)
HERE = Path(__file__).resolve().parent
GAMES = HERE / "games"


def leave_with_escape(pygame) -> None:
    """Make Escape close a game, which brings back the menu of all games.

    Every game closes itself properly on QUIT. Shift+Escape still does what
    Escape does in that game when it runs alone, such as open its own menu.
    """
    get = pygame.event.get

    def get_events(*args, **more):
        return [pygame.event.Event(pygame.QUIT)
                if event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and not event.mod & pygame.KMOD_SHIFT else event
                for event in get(*args, **more)]
    pygame.event.get = get_events


def use_controllers(folder: str = "", vibration=None) -> None:
    """Let game controllers play. Without gamepad.py, as in the Android app,
    everything else works as before."""
    try:
        import gamepad
    except ImportError:
        return
    gamepad.install(folder, vibration)


def run_game(folder: str, arguments: list[str]) -> None:
    """Become a game: run its main.py as if it had been started itself."""
    import pygame
    # Card Table runs its games like this: --game led-card-table --card GAME
    inside = arguments[1] if arguments[:1] == ["--card"] else folder
    use_controllers(inside)
    if sys.platform == "darwin" and "--self-test" not in arguments:
        import atexit
        import macfront
        atexit.register(macfront.front, os.getppid())
    if folder not in KEEP_ESCAPE:
        leave_with_escape(pygame)
    script = GAMES / folder / "main.py"
    sys.argv = [str(script), *arguments]
    sys.path.insert(0, str(script.parent))      # its modules before ours
    module = types.ModuleType("__main__")
    module.__file__ = str(script)
    sys.modules["__main__"] = module
    exec(compile(script.read_bytes(), str(script), "exec"), module.__dict__)


def run_game_safely(folder: str, arguments: list[str]) -> None:
    """The game writes its own errors down. This is for a game that cannot
    even begin, such as when a file is missing."""
    import crashlog
    try:
        run_game(folder, arguments)
    except Exception as error:
        if not crashlog.log:
            crashlog.begin(folder, "in the pack").error(error)
            crashlog.log.end()
        sys.exit(1)


def start_game(folder: str, settings: dict[str, str]) -> subprocess.Popen:
    """Start a game in a process of its own, with the settings of the
    pack."""
    program = [sys.executable]
    if not getattr(sys, "frozen", False):
        program.append(str(HERE / "main.py"))
    # Tells PyInstaller that this is a new program, not a part of this one.
    game = subprocess.Popen(
        [*program, "--game", folder],
        env={**os.environ, **settings,
             "PYINSTALLER_RESET_ENVIRONMENT": "1"})
    if sys.platform == "darwin":
        import macfront
        macfront.return_after(game)
    return game


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--game":
        run_game_safely(sys.argv[2], sys.argv[3:])
        return
    # Imported only here, so that nothing of ours is loaded in a game.
    import menu
    from packmenu import FILE, PackMenu
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        sys.exit(menu.self_test(HERE, sys.argv[2], PackMenu))
    import speech
    import together
    together.run(lambda: PackMenu(
        menu.installed_games(HERE), start_game, *speech.make_speaker()[:2],
        file=FILE), menu.NAME, menu.VERSION, "")


if __name__ == "__main__":
    main()
