"""The main screen of LED Games on Windows.

Tab goes from the list of games to Settings, to Quit, and back to the list.
Shift+Tab goes the other way. In the list the keys are those of menu.py,
which the Android app also uses. The settings here are for all the games. A
game follows them until the player changes a line in the game itself.
"""
import json
from pathlib import Path
from typing import Any, Callable

import pygame

import crashlog
import dialog
import gamepad
import menu
import together
from dialog import Dialog
from menu import BLACK, BLUE, CASE, HEIGHT, NAME, ROW, TRIM, WHITE, WIDTH, \
    YELLOW

FILE = Path(gamepad.DATA) / "pack.json"
EVERY = "Use these settings in every game"
MAIN, SETTINGS = "Main menu", "Settings"
LIST, SET, QUIT = 0, 1, 2                # the places that Tab goes to
BOARD, ROWS = pygame.Rect(40, 106, 1120, 568), 20
BUTTONS = {SET: ("Settings", pygame.Rect(40, 684, 550, 44)),
           QUIT: ("Quit", pygame.Rect(610, 684, 550, 44))}
SAID = {together.OPENING: "Opening announcements"}
CHOICES = (together.CONTROLLERS, together.VIBRATION, together.BLIND,
           together.OPENING, together.LOOK)
LINES = (*CHOICES, EVERY, together.CHECK, together.REPORT, together.FOLDER)
KEYS = ("Press Tab to go from the list of games to Settings, then to Quit, "
        "and back to the list. Shift+Tab goes the other way. In the list, "
        "press Up or Down Arrow to choose a game, or the first letter of its "
        "name, and Enter to play. When you leave a game you come back here. "
        "In a game, F1 is help and Escape comes back here. Escape closes "
        "this menu. To play with a game controller, choose Settings here "
        "and turn on Game controllers. Then the directional pad or the left "
        "stick moves, A chooses, B goes back, and the two bumpers do what "
        "Tab and Shift+Tab do.")
SETTING_KEYS = ("Press Up or Down Arrow to choose a line, and Enter to "
                "change it. Escape goes back. These settings are for all "
                "the games. If you change one of them in a game, that game "
                "keeps its own.")
HINT = ("Tab: list, Settings or Quit   Up and Down: move   Letter: jump   "
        "Enter: choose   F1: help   Esc: quit")
SETTING_HINT = "Up and Down: move   Enter: change   F1: help   Esc: back"


class PackMenu(menu.Menu):
    IS_PACK = True                       # it takes the reports of all games
    PAD_TABS = True                      # for the bumpers, in gamepad.py

    def __init__(self, games: list[dict], start: Callable[[str, dict], Any],
                 speaker: Callable, reader: Callable = lambda: True,
                 file: Path | None = None) -> None:
        self.page, self.place, self.line_at = MAIN, LIST, 0
        self.reader_running, self.file = reader, file
        self.extras = together.Extras(self, NAME, menu.VERSION, "led-games")
        self.lookout = together.Lookout()
        self.load()
        super().__init__(games, start, speaker)
        self.items = [game["title"] for game in games]
        trouble = "" if games else "No games were found. "
        self.say_later(1.0, f"{NAME}. {trouble}Press Tab for Settings and "
                       f"Quit. {self.line()}")

    # ---- settings --------------------------------------------------------
    def load(self) -> None:
        self.chosen, self.reset = together.plain_values(), 0
        try:
            saved = json.loads(self.file.read_text("utf-8"))
            self.chosen.update({
                name: saved["settings"][name] for name in CHOICES
                if saved["settings"].get(name) in together.ON_OFF})
            self.reset = max(0, int(saved["reset"]))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    def save(self) -> None:
        if self.file:
            together.save_file(self.file, {"settings": self.chosen,
                                           "reset": self.reset})

    def extras_on(self, name: str) -> bool:
        return self.chosen[name] == "on"

    @property
    def indicators(self) -> bool:
        return self.extras_on(together.BLIND)

    def set_option(self, name: str, value: str) -> None:
        self.chosen[name] = value
        self.save()
        self.drawn = None

    def for_games(self) -> dict[str, str]:
        """What a game that starts now is told."""
        return together.pack_words(
            {name: self.chosen[name] for name in CHOICES
             if name != together.LOOK}, self.reset)

    def in_every_game(self) -> None:
        sure = Dialog(self, f"{EVERY}?", "Every game will follow the "
                      "settings here, also where you changed them in the "
                      "game. Other settings of the games stay as they are.",
                      ["Yes", "No"], at=1).run()
        if sure == "Yes":
            self.reset += 1
            self.save()
        self.say("Every game uses these settings now." if sure == "Yes"
                 else "Nothing was changed.")

    # ---- speech ----------------------------------------------------------
    def say(self, text: str) -> None:
        """Without the sounds for blind players, only a screen reader that
        runs says what is here."""
        self.pending, self.message = None, text
        if self.indicators or self.reader_running():
            self.speaker(text, interrupt=True)

    def setting_text(self, line: str) -> str:
        if line in CHOICES:
            return f"{SAID.get(line, line)}: {self.chosen[line]}"
        return self.extras.words(line)

    def line(self) -> str:
        if self.page == SETTINGS:
            return self.setting_text(LINES[self.line_at])
        if self.place != LIST:
            return f"{BUTTONS[self.place][0]}, button"
        if not self.games:
            return "The list is empty."
        game = self.games[self.choice]
        return f"{game['title']}. {game['about']}"

    # ---- keys and mouse --------------------------------------------------
    def key(self, key: int, shift: bool = False) -> None:
        if self.deaf > 0 or self.playing:
            super().key(key)             # it does nothing, or says why
        elif key in dialog.AGAIN:
            self.say(self.message)
        elif key == pygame.K_F1:
            self.say(SETTING_KEYS if self.page == SETTINGS else KEYS)
        elif self.page == SETTINGS:
            self.settings_key(key, shift)
        elif key == pygame.K_TAB:
            self.go_to_place(self.place + (-1 if shift else 1))
        elif key == pygame.K_ESCAPE:
            self.running = False
        elif self.place == LIST:
            if self.items:
                super().key(key)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.press()
        elif pygame.K_a <= key <= pygame.K_z:
            pass                         # a letter is only for the list

    def settings_key(self, key: int, shift: bool) -> None:
        steps = {pygame.K_UP: self.line_at - 1, pygame.K_HOME: 0,
                 pygame.K_DOWN: self.line_at + 1,
                 pygame.K_TAB: self.line_at + (-1 if shift else 1),
                 pygame.K_END: len(LINES) - 1}
        if key in steps:
            self.line_at = steps[key] % len(LINES)
            self.say(self.line())
        elif key in (pygame.K_ESCAPE, pygame.K_LEFT):
            self.page = MAIN
            self.say(self.line())
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
                     pygame.K_RIGHT):
            self.change(LINES[self.line_at])

    def go_to_place(self, place: int) -> None:
        self.place = place % 3
        self.say(("Games list. " if self.place == LIST else "")
                 + self.line())

    def press(self) -> None:
        """The button at this place."""
        if self.place == QUIT:
            self.running = False
            return
        self.page, self.line_at = SETTINGS, 0
        self.say(f"Settings. {self.line()}")

    def change(self, line: str) -> None:
        if line in CHOICES:
            self.set_option(line, "off" if self.extras_on(line) else "on")
            self.say(self.line())
        elif line == EVERY:
            self.in_every_game()
        else:
            self.extras.actions()[line]()

    def choose(self) -> None:
        """Start the chosen game."""
        game = self.games[self.choice]
        try:
            self.playing = self.start(game["folder"], self.for_games())
        except OSError as error:
            self.say(f"{game['title']} could not start. {error}")
            return
        self.lookout = together.Lookout()
        self.say(f"Starting {game['title']}.")

    def click(self, position: tuple[int, int]) -> None:
        area = self.picture_area()
        x = (position[0] - area.x) * WIDTH // area.w
        y = (position[1] - area.y) * HEIGHT // area.h
        if self.playing or self.deaf > 0:
            return
        if self.page == MAIN:
            for place, (_, box) in BUTTONS.items():
                if box.collidepoint(x, y):
                    self.place = place
                    self.press()
                    return
        row = (y - BOARD.y - 4) // ROW
        if not BOARD.collidepoint(x, y) or not 0 <= row < ROWS:
            return
        if self.page == SETTINGS and row < len(LINES):
            self.line_at = row
            self.change(LINES[row])
        elif self.page == MAIN and row + self.first_row() < len(self.items):
            self.place, self.choice = LIST, row + self.first_row()
            self.choose()

    # ---- time ------------------------------------------------------------
    def update(self, seconds: float) -> None:
        game = self.playing
        if game and game.poll() is None and getattr(game, "pid", 0):
            self.lookout.step(self, game, game.pid, self.items[self.choice],
                              seconds)
        super().update(seconds)
        if game and not self.playing and game.returncode:
            self.after_trouble(game.returncode)

    def after_trouble(self, code: int) -> None:
        """A game ended with an error. There is a report, or we make one."""
        crashlog.collect()
        if not crashlog.new_reports():
            crashlog.without_problem(
                self.games[self.choice].get("name", "LED "
                                            + self.items[self.choice]),
                "in the pack", f"{crashlog.PROBLEM}It ended with the code "
                f"{code & 0xFFFFFFFF:#x}")
        self.extras.asked = False        # so it asks about the report now

    # ---- picture ---------------------------------------------------------
    def first_row(self) -> int:
        return max(0, min(self.choice - ROWS // 2, len(self.items) - ROWS))

    def draw(self) -> None:
        view = (self.window.get_size(), self.choice, self.message, self.page,
                self.place, self.line_at, bool(self.playing))
        if view == self.drawn:
            return
        self.drawn = view
        screen, settings = self.screen, self.page == SETTINGS
        screen.fill(BLACK)
        box = pygame.Rect(10, 10, WIDTH - 20, HEIGHT - 20)
        pygame.draw.rect(screen, CASE, box, border_radius=30)
        pygame.draw.rect(screen, TRIM, box, 4, border_radius=30)
        here = settings or self.place == LIST
        pygame.draw.rect(screen, BLACK, BOARD, border_radius=10)
        pygame.draw.rect(screen, YELLOW if here else TRIM, BOARD,
                         4 if here else 2, border_radius=10)
        self.center(f"{NAME}: Settings" if settings else NAME, 62, 46)
        first = 0 if settings else self.first_row()
        chosen = self.line_at if settings else self.choice
        shown = [self.setting_text(line) for line in LINES] if settings \
            else self.items
        for number, item in enumerate(shown[first:first + ROWS], first):
            y = BOARD.y + 4 + (number - first) * ROW
            if number == chosen:
                bar = pygame.Rect(BOARD.x + 20, y, BOARD.w - 40, ROW - 2)
                pygame.draw.rect(screen, BLUE if here else CASE, bar,
                                 border_radius=6)
                if here:
                    pygame.draw.rect(screen, YELLOW, bar, 3, border_radius=6)
            image = self.font(24, number == chosen).render(item, True, WHITE)
            screen.blit(image, (BOARD.x + 40, y))
        for place, (words, box) in BUTTONS.items():
            if settings:
                break
            now = place == self.place
            pygame.draw.rect(screen, BLUE if now else BLACK, box,
                             border_radius=8)
            pygame.draw.rect(screen, YELLOW if now else WHITE, box,
                             5 if now else 2, border_radius=8)
            image = self.font(26, now).render(words, True, WHITE)
            screen.blit(image, image.get_rect(center=box.center))
        self.caption(self.message, 752)
        self.center(SETTING_HINT if settings else HINT, 868, 19,
                    (220, 220, 214), False)
        area = self.picture_area()
        self.window.fill((0, 0, 0))
        self.window.blit(pygame.transform.smoothscale(screen, area.size),
                         area)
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
                        self.key(dialog.key_of(event),
                                 bool(event.mod & pygame.KMOD_SHIFT))
                elif event.type == pygame.MOUSEBUTTONDOWN \
                        and event.button == 1:
                    self.click(event.pos)
            self.draw()
        pygame.quit()
