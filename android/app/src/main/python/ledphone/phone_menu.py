"""The menu of all games, with a few more lines for the phone."""
import time
from pathlib import Path

import menu
import pygame as pg

from ledphone import gestures
from ledphone import guide
from ledphone import pads
from ledphone import phone
from ledphone.reader import ListPage, SpeechPage, open_over

# Taller lines than on a computer, so a finger can find them.
menu.ROW, menu.ROWS = 47, 13
MORE = [
    {"folder": "@gestures", "title": "Gestures",
     "about": "How to play each game without a keyboard."},
    {"folder": "@practice", "title": "Practice the gestures",
     "about": "Try them, and hear their names."},
    {"folder": "@settings", "title": "Phone settings",
     "about": "Voice, speech speed, flick length, thumbs and "
              "vibration."},
    {"folder": "@support", "title": "Support",
     "about": "Questions or problems? Write to "
              f"{phone.SUPPORT}. Double tap to start an email."}]
KEYS = ("Flick right or down for the next line, and left or up for the line "
        "before. Double tap anywhere to choose. In a game, the top of the "
        "screen is a strip for questions. Flick down on it to hear the "
        "gestures of that game. Hold it for half a second for the game's "
        "menu. Android's Back comes back here. Flick up or down with "
        "three fingers for faster or slower speech, and left or right for "
        "another voice. "
        "A game controller works too, as soon as you connect it to the "
        "phone. "
        "To hear all the gestures, choose Gestures, near the end of this "
        "list.")
HINT = ("Flick: move   Double tap: play   "
        "Flick down at the top: gestures")
PAD_KEYS = ("Up and down on the directional pad or the left stick choose a game. "
            "The bumpers go to the first and the last line. A starts the game. "
            "B leaves the app, after a second press. When you leave a game you "
            "come back here. In a game, Back is help, and Start is the game's "
            "menu. For all the buttons of a game, open Help in its menu, then "
            "Controller buttons.")
PAD_HINT = "Up and down: move   A: play   B: quit   Back: help"
REMINDER = ("LED Games is closed. To turn TalkBack on again, hold both "
            "volume keys for three seconds.")


class Starting:
    """Stands in for the process of a game: another screen of the app."""
    @property
    def returncode(self) -> int:
        return phone.host.gameResult()

    def poll(self) -> int | None:
        result = phone.host.gameResult()
        return None if result < 0 else result


def start(folder: str) -> Starting:
    phone.host.startGame(folder, "")
    return Starting()


class PhoneMenu(menu.Menu):
    row_height = menu.ROW
    practicing = False
    leaving = -9.0                       # when Back was made last

    def __init__(self, games: list[dict], vibration=None) -> None:
        super().__init__(games + MORE, start, self.voice, vibration)
        self.reader = phone.host.talkBackInTheWay()
        self.say_later(1.0, f"{menu.NAME}. " + (
            phone.TALKBACK if self.reader else
            f"Flick right or left, then double tap. {self.line()}"))

    @staticmethod
    def voice(text: str, interrupt: bool = True) -> None:
        pads.say(text.replace("Close it to use this menu.", ""), interrupt)

    # ---- for gestures.py -------------------------------------------------
    def lines(self) -> list[str]:
        before, found = self.choice, []
        for self.choice in range(len(self.items)):
            found.append(self.line())
        self.choice = before
        return found

    def item_at(self, x: int, y: int) -> int | None:
        row = (y - menu.BOARD.y - 8) // menu.ROW
        if not menu.BOARD.collidepoint(x, y) or not 0 <= row < menu.ROWS:
            return None
        row += self.first_row()
        return row if row < len(self.items) else None

    # ---- keys ------------------------------------------------------------
    def key(self, key: int) -> None:
        if self.practicing:
            if key == pg.K_ESCAPE:
                self.practicing = False
                self.say(f"The practice is over. {self.line()}")
            return
        if key == pg.K_ESCAPE and not self.playing and self.deaf <= 0 \
                and not gestures.engine.keyboard:
            now = time.monotonic()       # one slip must not close it
            if now - self.leaving > 5:
                self.leaving = now
                self.say("To close LED Games, go back once more.")
                return
        if key == pg.K_F1 and not self.playing and self.deaf <= 0:
            engine = gestures.engine
            self.say(PAD_KEYS if engine.pad else
                     menu.KEYS if engine.keyboard else KEYS)
            return
        if key == pg.K_BACKSPACE:
            self.say(self.message)
            return
        super().key(key)

    def choose(self) -> None:
        more = self.choice - (len(self.games) - len(MORE))
        if not 0 <= more < len(MORE):
            super().choose()
            return
        {"@gestures": self.show_games, "@practice": self.start_practice,
         "@settings": self.show_settings,
         "@support": self.write_email}[MORE[more]["folder"]]()

    def write_email(self) -> None:
        if not phone.host.openMail(phone.SUPPORT):
            self.say("There is no email app on this phone. Write to "
                     f"{phone.SUPPORT}.")

    def start_practice(self) -> None:
        self.practicing = True
        self.say("Practice. Hold the phone sideways, with a thumb on each "
                 "side. Make a gesture, and hear its name. The top centimeter "
                 "of the screen is the top strip. Hold it for half a second to "
                 "stop.")

    def show_games(self) -> None:
        """Choose a game, then read its gestures."""
        games = [game for game in self.games if game not in MORE]
        names = ["In the menus", *(game["title"] for game in games)]

        def read(choice: int) -> None:
            folder = games[choice - 1]["folder"] if choice else ""
            blocks = [guide.lines(folder, Kind(kind))
                      for kind in ("original", "extended")]
            shown = blocks[0]
            if blocks[0] != blocks[1]:
                first, second = (block[:block.index("In the menus:")]
                                 for block in blocks)
                common = [line for line in first if line in second]
                shown = (["The original game:"]
                         + [line for line in first if line not in common]
                         + ["The extended games:"]
                         + [line for line in second if line not in common]
                         + ["All of them:"] + common)
            open_over(page, ListPage(names[choice], lambda: shown))
        page = ListPage("Gestures", lambda: names, read)
        open_over(self, page)

    def show_settings(self) -> None:
        chosen = phone.load_settings()
        names = ["Voice", *phone.CHOICES]
        voices = phone.voices()

        def line(name: str) -> str:
            value = chosen[name]
            if name == "Voice":
                value = voices.get(value, voices[""])
            return f"{name}: {value}"

        def keep() -> None:
            phone.save_settings(chosen)
            gestures.engine.settings = dict(chosen)

        def change(choice: int) -> None:
            name = names[choice]
            if name in ("Voice", "Speech speed"):
                self.choose_speech(page, name, chosen, voices)
                keep()
                return
            values = phone.CHOICES[name][0]
            chosen[name] = values[(values.index(chosen[name]) + 1)
                                  % len(values)]
            keep()
            page.say(line(name))
        page = ListPage("Phone settings. Double tap changes a line",
                        lambda: [line(name) for name in names], change)
        open_over(self, page)

    @staticmethod
    def choose_speech(page: ListPage, name: str, chosen: dict[str, str],
                      voices: dict[str, str]) -> None:
        values = list(voices if name == "Voice" else phone.SPEEDS)
        lines = [voices[value] if name == "Voice" else value
                 for value in values]

        def choose(choice: int) -> None:
            chosen[name] = values[choice]
            speech.running = False
        title = f"{name}. Double tap to choose"
        speech = SpeechPage(
            title, lines,
            values.index(chosen[name]) if chosen[name] in values else 0,
            lambda choice: phone.use_voice({**chosen, name: values[choice]}),
            choose)
        in_order = speech.run()
        phone.use_voice(chosen)
        if in_order:
            page.drawn = None
            page.say(page.lines()[page.choice])
        else:
            page.running, page.quit = False, True

    # ---- time and picture ------------------------------------------------
    def update(self, seconds: float) -> None:
        super().update(seconds)
        on = phone.host.talkBackInTheWay()
        if on != self.reader:
            self.reader = on
            if not on and not self.playing:
                self.say(f"{menu.NAME} is ready. Flick right or left, then "
                         f"double tap. {self.line()}")

    def font(self, size: int, bold: bool):
        return super().font(34 if size == 24 else size, bold)

    def center(self, text, y, size, *more) -> None:
        if text == menu.HINT and gestures.engine.pad:
            text, size = PAD_HINT, 26
        elif text == menu.HINT and not gestures.engine.keyboard:
            text, size = HINT, 26
        super().center(text, y, size, *more)


class Kind:
    """Tells guide.lines() which type of game to read about."""
    def __init__(self, kind: str) -> None:
        self.game_type = kind


def run(here: Path) -> None:
    # As main.py does on a computer.
    import gamepad
    vibration = gamepad.Vibration()
    gamepad.install("", vibration)
    app = PhoneMenu(menu.installed_games(here), vibration)
    app.run()
    if phone.host.usesReader() and not phone.host.talkBackOn():
        phone.host.say(REMINDER, True)
        end = time.monotonic() + 8
        time.sleep(0.5)
        while phone.host.speaking() and time.monotonic() < end:
            time.sleep(0.1)
