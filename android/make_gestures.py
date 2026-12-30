"""Writes the parts of GESTURES.md about the newer games.

    uv run python android/make_gestures.py

The gestures come from ledphone/plays.py, and the words from the tables of
keys in the games in games/. Run it after a change in either. A test checks
that the page is up to date. The older games are written by hand.
"""
import json
import os
import re
import subprocess
import sys
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PAGE = HERE / "GESTURES.md"
PYTHON = HERE / "app" / "src" / "main" / "python"
FINGERS = {"tap": "tap", "press": "press", "long": "hold",
           **{way: f"flick {way}" for way in ("up", "down", "left",
                                              "right")}}
WHEN = {                                 # the states of plays.SPECS
    "choose": "while you choose the defense", "bet": "while you type a bet",
    "bid": "while you bid", "draw,bet": "while you choose cards or type a "
    "bet", "huddle,set": "before the snap", "ready": "before it starts",
    "ready,shooting": "before the ball is in play",
    "betting,drawing": "in a hand"}
NAMES = {" ": "Space bar", "\r": "Enter", "\x7f": "Delete", "\t": "Tab"}
TABLE = """The table is a menu, so it has the gestures of all menus. Choose a card game,
and it opens with the gestures that it has when you play it alone.

- Go back from the game's main menu: you are at the table again (Escape)
- Go back from a running game: the menu of that game (Escape)
- Questions: the table has none. Each game has its own.

A game cannot be set aside on the phone. Everything else is as on a computer:
players, favorites, practice and shared settings."""


def key_name(key: int) -> str:
    import pygame as pg
    arrows = {pg.K_UP: "Up", pg.K_DOWN: "Down", pg.K_LEFT: "Left",
              pg.K_RIGHT: "Right"}
    if key in arrows:
        return arrows[key] + " Arrow"
    return {pg.K_HOME: "Home", pg.K_END: "End", pg.K_PAGEUP: "Page Up",
            pg.K_PAGEDOWN: "Page Down", pg.K_PERIOD: "Period",
            pg.K_MINUS: "Minus"}.get(key) or NAMES.get(chr(key)) \
        or chr(key).upper()


def small(text: str) -> str:
    """For the middle of a sentence."""
    text = text.strip().rstrip(".")
    keep = re.match(r"[A-Z]([A-Z]|\b)|Ada|Bruno|Clara|I ", text)
    return text if keep and not text.startswith("A ") \
        else text[:1].lower() + text[1:]


class Section:
    def __init__(self, folder: str, app_class) -> None:
        import gamepad_keys

        from ledphone import plays
        self.plays, self.pads = plays, gamepad_keys
        self.folder, self.app = folder, app_class
        self.makers = {maker.__name__: maker
                       for maker, _ in app_class.PLAYS.values()}

    def words(self, known: dict[str, str], key: int) -> str:
        for name, does in known.items():
            if self.plays.key_of(name) == key:
                return small(does)
        raise SystemExit(f"{self.folder}: no words for {key_name(key)}")

    def arrows(self, name: str, spec: str, rows, side: str) -> list[str]:
        """The plain flicks of a thumb."""
        kind = spec.split("|")[side == "Right side"].split()
        kind, _, corners = (kind or [""])[0].partition("/")
        if kind == "pick":
            return [f"- {side}, flick any way: go to the next light, "
                    "starting in the middle (its letter and number)"]
        if kind == "jump":
            return [f"- {side}, flick any of eight ways: jump that way "
                    "(arrows, Home, End, Page Up, Page Down)"]
        if kind not in ("step", "walk", "sides", "sides+"):
            return []
        hold = " and hold" * (kind == "walk" or kind.endswith("+"))
        have = {"left", "right"} if kind.startswith("sides") else {
            "left", "right", "up", "down"}
        found = []
        table = self.pads.make_mode(self.folder, "", "", rows).arrows
        for label, words in table:
            if label.startswith("Left Arrow, A") \
                    or "while you hold" in label:
                continue
            clean = re.sub("Page Up|Page Down", "", label).lower()
            ways = [way for way in ("left", "right", "up", "down")
                    if re.search(rf"\b{way}\b", clean)] or list(have)
            if self.folder == "led-tennis":
                words = words.split(", or A")[0]
            ways = [way for way in ways if way in have]
            if not ways or label.startswith("Space, Enter") \
                    and "arrow" not in clean:
                continue
            how = "any way" if len(ways) == 4 else " or ".join(ways)
            keys = "arrows" if len(ways) == 4 else \
                ", ".join(way.capitalize() for way in ways) + " Arrow"
            after = ", after a hand" * ("after a hand" in label)
            line = f"- {side}, flick {how}{hold}{after}: {small(words)} " \
                   f"({keys})"
            if line not in found:
                found.append(line)
        if corners:
            found.append(f"- {side}, flick across a corner{hold}: "
                         + ("run that way (two arrows)" if hold else
                            "one step that way (Home, End, Page Up, Page "
                            "Down)"))
        return found

    def binds(self, made, spec, known) -> list[str]:
        """The other gestures of both thumbs."""
        plain = {"up", "down", "left", "right"}
        found = []
        moments = dict(re.findall(r"(\w+)=@(\w+)", spec))
        for zone, part in zip(made.zones, spec.split("|")):
            side = f"{zone.name.capitalize()} side"
            told = {self.plays.GESTURES[word[0]] for word in part.split()
                    if re.match(r"[udlr]=", word)}
            for gesture, bind in zone.binds.items():
                if gesture.startswith(("upl", "upr", "downl", "downr")) \
                        or gesture in plain - told:
                    continue
                if bind.call:
                    continue
                two = "two-finger " * (gesture[0] == "2")
                how = FINGERS[gesture.lstrip("2")]
                hold = " and hold" * bind.hold
                found.append(f"- {side}, {two}{how}{hold}: "
                             f"{self.words(known, bind.key)} "
                             f"({key_name(bind.key)})")
            for short, name in moments.items():
                if f"{short}=@{name}" in part:
                    found.append(
                        f"- {side}, {FINGERS[self.plays.GESTURES[short]]}: "
                        f"{small(self.pads.MOMENTS[name][1])} (1 to 6)")
        return found

    def pad(self, spec, known) -> list[str]:
        found = ["- Big keys fill the screen below the strip. Slide a finger "
                 "over them: hear each one",
                 f"- Lift: {small(spec.digits)}",
                 "- Slide onto the strip and lift: type nothing",
                 "- Two-finger flick right: hand in, start or go on (Enter)"]
        if "delete" in known:
            found.append("- Two-finger flick left: "
                         f"{small(known['delete'])} (Delete)")
        if spec.row:
            place = "on the right" if len(spec.row) > 3 else "at the bottom"
            found.append(f"- Commands {place}, slide to hear and double tap "
                         "to use: " + "; ".join(
                             f"{label} "
                             f"({key_name(self.plays.key_of(key))})"
                             for label, key in spec.row))
        return found

    def questions(self, made, known) -> list[str]:
        parts = [f"{self.words(known, bind.key)} ({key_name(bind.key)})"
                 for bind in made.questions]
        found, line = [], ""
        for part in parts:               # not too long to hear
            if len(line) + len(part) > 230:
                found.append(line)
                line = ""
            line += ("; " if line else "") + part
        return [("- Questions: " if not i else "- Questions after these: ")
                + line for i, line in enumerate([*found, line])]

    def one(self, spec, rows, name: str) -> list[str]:
        known = self.plays.key_words(self.folder, rows)
        made = self.plays.build(spec)
        if isinstance(spec, self.plays.Pad):
            return self.pad(spec, known) + self.questions(made, known)
        if isinstance(spec, self.plays.Columns):
            how = "press" if spec.press else "tap"
            keys = [bind.key for zone in made.zones
                    for bind in zone.binds.values()]
            return [f"- {label} column, {how}: {self.words(known, key)} "
                    f"({key_name(key)})" if self.folder != "led-merlin" else
                    f"- Column {label}, {how}: signal {label} ({label})"
                    for label, key in zip(spec.names, keys)] \
                + self.questions(made, known)
        found = self.arrows(name, spec, rows, "Left side")
        if " jump" in spec:
            found += self.arrows(name, spec, rows, "Right side")
        found += self.binds(made, spec, known)
        if "more" in spec.split("|")[0].split():
            items = [small(words) for _, words in self.plays.more_words(
                self.folder, name, rows) if not words.isdigit()]
            if items:
                found.append("- Left side, two-finger flick down: a list of "
                             "more actions: " + "; ".join(items))
        return found + self.questions(made, known)

    def play(self, name: str) -> list[str]:
        """All lines for one Play, in all its states."""
        rows = self.plays.rows_for(self.folder, self.makers[name],
                                   self.makers)
        lines = self.plays.lines_for(self.folder, name)
        base = self.one(lines[""], rows, name)
        out = list(base)
        for states, spec in lines.items():
            if not states:
                continue
            when = WHEN[states]
            for line in self.one(spec, rows, name):
                if line not in base and "Questions" not in line:
                    out.insert(-1 if "Questions after" not in base[-1]
                               else -2,
                               f"- {when[0].upper()}{when[1:]}, "
                               + (line[2:3].lower() + line[3:]))
        if name in ("PlayModern", "PlayPuzzle") \
                and self.folder == "led-chess":
            out.insert(-2, "- When a pawn needs a new piece, left side, tap: "
                       "queen. Two-finger flick left, up or right: rook, "
                       "bishop or knight (1, 2, 3, 4)")
        if self.folder == "led-reversi" and name == "PlayQuestions":
            out.insert(-1, "- In How many turn, a number pad fills the "
                       "screen. Lift to type, and flick right with two "
                       "fingers to answer (0 to 9, Enter)")
        made = self.plays.finished(self.plays.build(lines[""]))
        if made.zones[0].name in ("left", "right"):
            side = "Right" if "tap" in made.zones[1].binds and \
                made.zones[1].binds["tap"].key == 13 else "Left"
            out.append(f"- {side} side, tap when the game is over: go to the "
                       "menu (Enter)")
        elif made.zones[0].name.startswith("column"):
            out.append("- Any column, tap when the game is over: go to the "
                       "menu (Enter)")
        return out

    def text(self) -> str:
        groups: list[tuple[list[str], list[str]]] = []
        for line, (maker, _) in self.app.PLAYS.items():
            lines = self.play(maker.__name__)
            for names, same in groups:
                if same == lines:
                    names.append(line)
                    break
            else:
                groups.append(([line], lines))
        most = max(groups, key=lambda group: len(group[0]))
        if len(groups) > 1 and len(most[0]) > 2:
            groups.remove(most)
            groups.append((["all the other games"], most[1]))
        out = []
        for names, lines in groups:
            if len(groups) > 1:
                out.append(wrap("In " + "; ".join(
                    "the" + name[3:] if name.startswith("The ") else name
                    for name in names) + ":") + "\n")
            out += [wrap(line) for line in lines]
            out.append("")
        return "\n".join(out).strip()


def wrap(line: str) -> str:
    return textwrap.fill(line, 78, break_on_hyphens=False,
                         break_long_words=False,
                         subsequent_indent="  " * line.startswith("- "))


def of_game(folder: str) -> str:
    """The part of one game. It needs a Python of its own."""
    if folder == "led-card-table":
        return TABLE
    done = subprocess.run([sys.executable, __file__, "--one", folder],
                          capture_output=True, env={
                              **os.environ, "PYGAME_HIDE_SUPPORT_PROMPT": "1",
                              "SDL_VIDEODRIVER": "dummy",
                              "SDL_AUDIODRIVER": "dummy"})
    if done.returncode:
        raise SystemExit(done.stderr.decode("utf-8", "replace"))
    return done.stdout.decode("utf-8").replace("\r\n", "\n").strip()


def page(text: str) -> str:
    """The whole page, with new parts for the newer games."""
    sys.path.append(str(PYTHON))
    from ledphone import plays
    titles = {game["folder"]: game["title"] for game in json.loads(
        (REPO / "games.json").read_text(encoding="utf-8"))}
    folders = [*plays.SPECS, "led-card-table"]
    with ThreadPoolExecutor(8) as pool:
        parts = dict(zip(folders, pool.map(of_game, folders)))
    head, *rest = re.split(r"^(?=## )", text, flags=re.M)
    found = {part.partition("\n")[0][3:].strip(): part for part in rest}
    for folder, words in parts.items():
        found[titles[folder]] = f"## {titles[folder]}\n\n{words}\n\n"
    games = [title for title in titles.values() if title in found]
    first = next(i for i, title in enumerate(found) if title in games)
    order = [title for title in found if title not in games]
    before = [title for title in order if list(found).index(title) < first]
    after = [title for title in order if title not in before]
    return head + "".join(found[title].rstrip() + "\n\n" for title in
                          [*before, *games, *after]).rstrip() + "\n"


def main() -> None:
    if sys.argv[1:2] == ["--one"]:
        folder = sys.argv[2]
        # The real pygame comes first, and the one for the phone never.
        sys.path[0:0] = [str(REPO / "games" / folder)]
        sys.path.append(str(PYTHON))
        from ledphone import runner
        runner.read_hints_late()
        import main as game
        app = next(value for value in vars(game).values()
                   if isinstance(value, type) and value.__module__ == "main"
                   and hasattr(value, "PLAYS"))
        sys.stdout.reconfigure(encoding="utf-8")
        print(Section(folder, app).text())
        return
    PAGE.write_text(page(PAGE.read_text(encoding="utf-8")),
                    encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
