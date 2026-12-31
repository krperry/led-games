"""The menu: its window, keys and speech. It works like the games' menus."""
import json
import sys
from pathlib import Path
from typing import Any, Callable

import pygame

import dialog

VERSION = "1.3.0-beta.2"                 # keep the same as pyproject.toml
NAME = "LED Games Beta" if "-" in VERSION else "LED Games"
WIDTH, HEIGHT = 1200, 900
BLACK, WHITE, YELLOW = (10, 9, 12), (244, 244, 240), (255, 214, 64)
CASE, TRIM, BLUE = (38, 44, 58), (120, 170, 210), (24, 74, 150)
BOARD = pygame.Rect(40, 106, 1120, 624)
ROW, ROWS = 28, 22                # menu line height, lines shown
QUIT = "Quit"
VIBRATION = "Controller vibration"        # as in gamepad.py
KEYS = ("Press Up or Down Arrow to choose a game, or the first letter of its "
        "name. Press Enter to play. When you leave a game you come back here."
        " In a game, F1 is help and Escape comes back here. "
        "Escape closes this menu. "
        "With a game controller, use the directional pad or the left stick, "
        "A to play and B to go back. The help of each game tells what the "
        "other buttons do.")
HINT = ("Up and Down: move   Letter: jump   Enter: play   F1: help   "
        "Esc: quit")


def installed_games(here: Path) -> list[dict]:
    """The games in games.json that are really here, in that order."""
    games = json.loads((here / "games.json").read_text(encoding="utf-8"))
    return [game for game in games
            if (here / "games" / game["folder"] / "main.py").is_file()]


def make_speaker() -> tuple[Callable]:
    """Speak through JAWS, NVDA or another reader, or Windows speech."""
    try:
        from accessible_output2.outputs.auto import Auto
        return (Auto().speak,)
    except Exception as error:
        print("No speech available:", error, file=sys.stderr)
        return (lambda text, interrupt=True: print(text),)


class Menu:
    def __init__(self, games: list[dict], start: Callable[[str], Any],
                 speaker: Callable, vibration: Any = None):
        """vibration: the switch of gamepad.py, if controllers are used."""
        self.games, self.start, self.speaker = games, start, speaker
        self.vibration = vibration
        self.items = [game["title"] for game in games]
        self.items += [VIBRATION] * bool(vibration) + [QUIT]
        self.choice = 0
        self.playing: Any = None         # the process of the game
        self.message = ""
        self.pending: tuple[float, str] | None = None   # seconds left, text
        self.running = True
        self.drawn: tuple | None = None  # what the window shows now
        self.fonts: dict = {}
        pygame.display.init()
        pygame.font.init()
        try:
            desktop = pygame.display.get_desktop_sizes()[0]
        except (IndexError, pygame.error):
            desktop = 1280, 800          # Windows may list no screen
        height = min(HEIGHT, int(desktop[1] * 0.86))
        icon = Path(__file__).resolve().parent / "assets" / "icon.png"
        if icon.is_file():
            pygame.display.set_icon(pygame.image.load(str(icon)))
        self.window = pygame.display.set_mode(
            (height * WIDTH // HEIGHT, height), pygame.RESIZABLE)
        pygame.display.set_caption(NAME)
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.deaf = 0.6                  # see key()
        # Wait, so the screen reader can say the window title first.
        trouble = "" if games else "No games were found. "
        self.say_later(1.0, f"{NAME}. {trouble}Use Up and Down Arrow, then "
                       f"Enter. {self.line()}")

    # ---- speech ----------------------------------------------------------
    def line(self) -> str:
        """The chosen line, with what the game is about."""
        if self.choice == len(self.items) - 1:
            return QUIT
        if self.choice == len(self.games):
            return self.vibration_text()
        game = self.games[self.choice]
        return f"{game['title']}. {game['about']}"

    def vibration_text(self) -> str:
        return f"{VIBRATION}: {'on' if self.vibration.on else 'off'}"

    def say(self, text: str) -> None:
        self.pending = None
        self.message = text
        self.speaker(text, interrupt=True)

    def say_later(self, seconds: float, text: str) -> None:
        self.pending = seconds, text

    # ---- keys and mouse --------------------------------------------------
    def key(self, key: int) -> None:
        """Handle one key press.

        A key held down while the window opens or a game closes must not
        count: the Escape that left a game would close the menu too.
        """
        if self.deaf > 0:
            return
        if self.playing:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE,
                       pygame.K_UP, pygame.K_DOWN, pygame.K_F1):
                self.say(f"{self.items[self.choice]} is still open. Close it "
                         "to use this menu.")
            return
        if key == pygame.K_ESCAPE:
            self.running = False
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
                     pygame.K_RIGHT):
            self.choose()
        elif key == pygame.K_F1:
            self.say(KEYS)
        elif key in dialog.AGAIN:
            self.say(self.message)
        elif key == pygame.K_HOME:
            self.go_to(0)
        elif key == pygame.K_END:
            self.go_to(len(self.items) - 1)
        elif key == pygame.K_UP or (key == pygame.K_TAB and pygame.key
                                    .get_mods() & pygame.KMOD_SHIFT):
            self.go_to(self.choice - 1)
        elif key in (pygame.K_DOWN, pygame.K_TAB):
            self.go_to(self.choice + 1)
        elif pygame.K_a <= key <= pygame.K_z:
            self.jump(chr(key))

    def go_to(self, choice: int) -> None:
        self.choice = choice % len(self.items)
        self.say(self.line())

    def jump(self, letter: str) -> None:
        """To the next line that starts with this letter."""
        for step in range(1, len(self.items) + 1):
            line = (self.choice + step) % len(self.items)
            if self.items[line].lower().startswith(letter):
                self.go_to(line)
                return

    def choose(self) -> None:
        if self.choice == len(self.items) - 1:
            self.running = False
            return
        if self.choice == len(self.games):
            self.vibration.switch()
            self.say(self.vibration_text())
            return
        game = self.games[self.choice]
        try:
            self.playing = self.start(game["folder"])
        except OSError as error:
            self.say(f"{game['title']} could not start. {error}")
            return
        self.say(f"Starting {game['title']}.")

    def click(self, position: tuple[int, int]) -> None:
        """The mouse can choose lines. It is never needed."""
        area = self.picture_area()
        x = (position[0] - area.x) * WIDTH // area.w
        y = (position[1] - area.y) * HEIGHT // area.h
        row = (y - BOARD.y - 8) // ROW
        if self.playing or not BOARD.collidepoint(x, y) or not (
                0 <= row < ROWS):
            return
        row += self.first_row()
        if row < len(self.items):
            self.choice = row
            self.choose()

    # ---- time ------------------------------------------------------------
    def update(self, seconds: float) -> None:
        self.deaf = max(0.0, self.deaf - seconds)
        if self.playing and self.playing.poll() is not None:
            failed, self.playing = self.playing.returncode, None
            title = self.items[self.choice]
            self.deaf = 0.6
            self.say_later(0.7, f"{title} stopped because of a problem. "
                           f"{NAME}. {self.line()}" if failed else
                           f"{NAME}. {self.line()}")
        if self.pending:
            left, text = self.pending
            self.pending = left - seconds, text
            if left <= seconds:
                self.say(text)

    # ---- picture ---------------------------------------------------------
    def picture_area(self) -> pygame.Rect:
        """Where the picture sits in the window, whatever its size."""
        w, h = self.window.get_size()
        scale = min(w / WIDTH, h / HEIGHT)
        area = pygame.Rect(0, 0, max(1, int(WIDTH * scale)),
                           max(1, int(HEIGHT * scale)))
        area.center = w // 2, h // 2
        return area

    def first_row(self) -> int:
        """Long menus scroll. This is the first line that shows."""
        return max(0, min(self.choice - ROWS // 2, len(self.items) - ROWS))

    def font(self, size: int, bold: bool) -> pygame.font.Font:
        if (size, bold) not in self.fonts:
            self.fonts[size, bold] = pygame.font.SysFont(
                "arial,helvetica,freesans", size, bold=bold)
        return self.fonts[size, bold]

    def center(self, text, y, size, color=WHITE, bold=True) -> None:
        image = self.font(size, bold).render(text, True, color)
        self.screen.blit(image, image.get_rect(center=(WIDTH // 2, y)))

    def caption(self, text: str, y: int) -> None:
        """Text in as many lines as it needs."""
        line = ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if self.font(23, False).size(trial)[0] > 1100:
                self.center(line, y, 23, WHITE, False)
                line, y = word, y + 28
            else:
                line = trial
        self.center(line, y, 23, WHITE, False)

    def draw(self) -> None:
        view = (self.window.get_size(), self.choice, self.message,
                self.vibration and self.vibration.on,
                bool(self.playing))
        if view == self.drawn:
            return
        self.drawn = view
        self.screen.fill(BLACK)
        box = (10, 10, WIDTH - 20, HEIGHT - 20)
        pygame.draw.rect(self.screen, CASE, box, border_radius=30)
        pygame.draw.rect(self.screen, TRIM, box, 4, border_radius=30)
        pygame.draw.rect(self.screen, BLACK, BOARD, border_radius=10)
        pygame.draw.rect(self.screen, TRIM, BOARD, 2, border_radius=10)
        self.center(NAME, 62, 46)
        first = self.first_row()
        for i, item in enumerate(self.items[first:first + ROWS]):
            y = BOARD.y + 8 + i * ROW
            chosen = first + i == self.choice
            if chosen:
                bar = pygame.Rect(BOARD.x + 20, y, BOARD.w - 40, ROW - 2)
                pygame.draw.rect(self.screen, BLUE, bar, border_radius=6)
                pygame.draw.rect(self.screen, YELLOW, bar, 3,
                                 border_radius=6)
            if item == VIBRATION:
                item = self.vibration_text()
            image = self.font(24, chosen).render(item, True, WHITE)
            self.screen.blit(image, (BOARD.x + 40, y))
        self.caption(self.message, 750)
        self.center(HINT, 862, 19, (220, 220, 214), False)
        area = self.picture_area()
        self.window.fill((0, 0, 0))
        self.window.blit(
            pygame.transform.smoothscale(self.screen, area.size), area)
        pygame.display.flip()

    # ---- the main loop ---------------------------------------------------
    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            self.update(min(clock.tick(30) / 1000, 0.1))
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if not event.mod & pygame.KMOD_ALT:   # Alt+F4, Alt+Tab
                        self.key(dialog.key_of(event))
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.click(event.pos)
            self.draw()
        pygame.quit()


def self_test(here: Path, path: str, make: Any = Menu) -> bool:
    """Write a report proving that a packaged menu has all it needs.

    Speaks nothing. Each game has a self-test of its own.
    """
    lines, failed = [f"version {VERSION}"], False
    try:
        wanted = json.loads((here / "games.json").read_text("utf-8"))
        games = installed_games(here)
        if len(games) != len(wanted):
            raise FileNotFoundError("some games are missing")
        menu = make(games, lambda *_: None, lambda text, interrupt: None)
        menu.draw()
        lines.append(f"ok menu: {len(games)} games")
        import gamepad
        if not gamepad.READY:
            raise ImportError("no game controllers")
        lines.append("ok game controllers")
        import accessible_output2
        accessible_output2.load_library("nvdaControllerClient64.dll")
        from accessible_output2.outputs.auto import Auto
        output = Auto().get_first_available_output()
        lines.append(f"ok speaking through: {type(output).__name__}")
    except Exception as error:
        lines.append(f"FAILED {error!r}")
        failed = True
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    pygame.quit()
    return failed
