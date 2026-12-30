"""Lists that this app shows by itself: gestures, help and phone settings.

They speak, and work with the same gestures and keys as the games' menus. A
list runs until it is closed, while the game behind it stands still.
"""
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse
from urllib.request import url2pathname

import pygame as pg

from ledphone import guide
from ledphone import pads
from ledphone import phone

BLACK, WHITE, YELLOW = (10, 9, 12), (244, 244, 240), (255, 214, 64)
BLUE, TRIM = (24, 74, 150), (120, 170, 210)
HOW = "Flick right for the next line. Go back with a two-finger flick left."
HINT = "Flick right or left: move   Two-finger flick left, or Back: close"


class ListPage:
    page = "list"
    choice = 0

    def __init__(self, title: str, lines: Callable[[], list[str]],
                 choose: Callable[[int], None] | None = None) -> None:
        self.title, self.lines, self.action = title, lines, choose
        self.running = True
        self.top = 0                     # the first line on the screen
        self.boxes: list[tuple[int, int, int]] = []    # line, top, bottom
        self.fonts: dict = {}
        self.message = ""
        self.quit = False
        self.drawn = None

    # ---- words -----------------------------------------------------------
    def say(self, text: str) -> None:
        self.message = text
        phone.host.say(text, True)

    # ---- keys ------------------------------------------------------------
    def key(self, key: int) -> None:
        count = len(self.lines())
        if key in (pg.K_ESCAPE, pg.K_LEFT):
            self.running = False
        elif key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_RIGHT, pg.K_SPACE):
            if self.action:
                self.action(self.choice)
            else:
                self.say(self.lines()[self.choice])
        elif key == pg.K_BACKSPACE:
            self.say(self.message)
        elif key == pg.K_F1:
            self.say(HOW)
        elif key in (pg.K_UP, pg.K_DOWN, pg.K_HOME, pg.K_END):
            self.choice = {pg.K_UP: (self.choice - 1) % count,
                           pg.K_DOWN: (self.choice + 1) % count,
                           pg.K_HOME: 0, pg.K_END: count - 1}[key]
            self.say(self.lines()[self.choice])

    def run(self) -> bool:
        """Until it is closed. False if the whole app is to close."""
        from ledphone import gestures                  # it needs this file first
        self.say(f"{self.title}. {HOW} {self.lines()[self.choice]}")
        clock = pg.time.Clock()
        while self.running:
            clock.tick(30)
            for event in pads.events_for(self, gestures.next_events(
                    self)[0]):
                if event.type == pg.QUIT:
                    self.running, self.quit = False, True
                elif event.type == pg.KEYDOWN:
                    self.key(event.key)
            self.draw()
        gestures.engine.events.clear()
        return not self.quit

    # ---- picture ---------------------------------------------------------
    def font(self, size: int, bold: bool = False):
        if (size, bold) not in self.fonts:
            self.fonts[size, bold] = pg.font.SysFont("arial", size, bold)
        return self.fonts[size, bold]

    def wrap(self, text: str, font, width: int) -> list[str]:
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and font.size(trial)[0] > width:
                lines.append(line)
                trial = word
            line = trial
        return lines + [line]

    def row_at(self, x: float, y: float) -> int | None:
        for line, top, bottom in self.boxes:
            if top <= y < bottom:
                return line
        return None

    def draw(self) -> None:
        window, lines = pg.display.get_surface(), self.lines()
        view = self.choice, tuple(lines), window.size
        if view == self.drawn:
            return
        self.drawn = view
        wide, high = window.size
        font = self.font(34)
        pieces = [self.wrap(line, font, wide - 140) for line in lines]
        heights = [len(piece) * 42 + 18 for piece in pieces]
        room = high - 200
        self.top = min(self.top, self.choice)
        while sum(heights[self.top:self.choice + 1]) > room \
                and self.top < self.choice:
            self.top += 1
        window.fill(BLACK)
        pg.draw.rect(window, TRIM, (10, 10, wide - 20, high - 20), 4, 30)
        title = self.font(46, True).render(self.title, True, WHITE)
        window.blit(title, title.get_rect(center=(wide // 2, 66)))
        self.boxes, y = [], 120
        for i in range(self.top, len(lines)):
            if y + heights[i] > 120 + room and i > self.top:
                break
            if i == self.choice:
                bar = (40, y, wide - 80, heights[i] - 6)
                pg.draw.rect(window, BLUE, bar, 0, 6)
                pg.draw.rect(window, YELLOW, bar, 3, 6)
            for n, piece in enumerate(pieces[i]):
                window.blit(font.render(piece, True, WHITE),
                            (66, y + 5 + n * 42))
            self.boxes.append((i, y, y + heights[i]))
            y += heights[i]
        hint = self.font(22).render(HINT, True, (220, 220, 214))
        window.blit(hint, hint.get_rect(center=(wide // 2, high - 44)))
        pg.display.flip()


class SpeechPage(ListPage):
    """Each line speaks with the voice or speed that it stands for. Choose
    one to keep it, or go back to keep the old one."""
    def __init__(self, title: str, lines: list[str], choice: int,
                 try_out: Callable[[int], None],
                 choose: Callable[[int], None]) -> None:
        super().__init__(title, lambda: lines, choose)
        self.choice, self.try_out = choice, try_out

    def say(self, text: str) -> None:
        self.try_out(self.choice)
        super().say(text)


# ---- over a game ---------------------------------------------------------
def stop_game(app, folder: str) -> None:
    """Nothing may go on while the player reads."""
    if getattr(app, "page", "") != "game" or not app.game:
        return
    if folder == "led-football":
        if app.game.state == "live" and not app.paused:
            app.pause(True)
        return
    busy = app.busy() if callable(app.busy) else app.busy
    if busy or getattr(app, "count_in", 0) > 0:
        app.open_game_menu(silent=True)


def open_over(app, page: ListPage) -> None:
    """Show a list, then the game or menu that was there before."""
    from ledphone import gestures
    if getattr(app, "welcoming", False):
        app.stop_welcome()
    if not page.run():
        gestures.engine.events.append(pg.event.Event(pg.QUIT))
        return
    app.drawn = None                     # so it draws itself again
    where = getattr(app, "page", "")
    if where != "game":
        items = (app.page_items() if hasattr(app, "page_items")
                 else app.lines())
        name = "" if where in ("", "list", "Main menu") else f"{where}. "
        app.say(f"{name}{items[app.choice]}")
    elif getattr(app, "paused", False):
        app.say("The game is paused. Hold the top strip to go on.")
    else:
        app.say("Back in the game.")


def show_gestures(app, engine) -> None:
    """The gestures of this game, and what they do. In every game."""
    stop_game(app, engine.folder)
    swapped = engine.settings["Left and right thumb"] == "swapped"
    lines = guide.lines(engine.folder, app, swapped)
    name = guide.TITLES.get(engine.folder, "the menus")
    open_over(app, ListPage(f"Gestures for {name}", lambda: lines))


def show_more(app, engine) -> None:
    """What the game can do that has no gesture of its own."""
    from ledphone import plays
    items = plays.more(app, engine.folder)
    chosen = []

    def choose(choice: int) -> None:
        chosen.append(items[choice][0])
        page.running = False
    page = ListPage("More actions", lambda: [words for _, words in items],
                    choose)
    open_over(app, page)             # nothing moves while it is open
    if chosen and getattr(app, "page", "") == "game" and page.quit is False:
        engine.down(chosen[0])
        engine.up(chosen[0])


class Paragraphs(HTMLParser):
    """The text of a help page, in parts."""
    PARTS = {"p", "li", "h1", "h2", "h3", "h4", "tr", "dt", "dd", "pre"}
    SILENT = {"style", "script", "title", "head"}

    def __init__(self) -> None:
        super().__init__()
        self.found, self.text, self.silent = [], "", 0

    def handle_starttag(self, tag, _attributes) -> None:
        self.silent += tag in self.SILENT
        if tag in self.PARTS:
            self.close_part()
        elif tag in ("td", "th", "br") and self.text.strip():
            self.text += " "

    def handle_endtag(self, tag) -> None:
        self.silent -= tag in self.SILENT
        if tag in self.PARTS:
            self.close_part()

    def handle_data(self, data) -> None:
        if not self.silent:
            self.text += data

    def close_part(self) -> None:
        text, self.text = " ".join(self.text.split()), ""
        if text:
            self.found.append(text)


def open_help(url: str, *_, **__) -> bool:
    """In place of the web browser, which cannot speak without TalkBack."""
    from ledphone import gestures
    if not url.startswith("file:"):
        return False
    parser = Paragraphs()
    parser.feed(Path(url2pathname(urlparse(url).path)).read_text("utf-8"))
    parser.close_part()
    lines = ["This help is also for the computer, so it names keys. For the "
             "gestures of this game, go back and flick down on the top "
             "strip."] + parser.found + [
                 f"For questions or problems, write to {phone.SUPPORT}."]
    open_over(gestures.engine.app, ListPage("Help", lambda: lines))
    return True
