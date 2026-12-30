"""Says gestures where a game says keys.

The games tell the player what to do in the words of a keyboard: "Press the
Space bar to start." Without a keyboard that is no help, so the names of the
keys are changed into the gestures that do the same, found in layouts.py. As
soon as a real keyboard is used, the words stay as they are.
"""
import re

import pygame as pg

from ledphone.layouts import Bind, Layout

NAMED = {"space bar": pg.K_SPACE, "space": pg.K_SPACE,
         "enter": pg.K_RETURN, "escape": pg.K_ESCAPE, "tab": pg.K_TAB,
         "delete": pg.K_DELETE, "backspace": pg.K_BACKSPACE,
         "shift": pg.K_UP,                # the shield in Space Defense
         "period": pg.K_PERIOD, "comma": pg.K_COMMA,
         "up arrow": pg.K_UP, "down arrow": pg.K_DOWN,
         "left arrow": pg.K_LEFT, "right arrow": pg.K_RIGHT}
KEY = (r"(?:the )?(Space bar|Space|Enter|Escape|Tab|Shift|Delete|Backspace|Period|"
       r"Comma|(?:Up|Down|Left|Right) Arrow|F\d|[A-Z](?![\w'+])|"
       r"[1-4](?= ))")
TIMES = ("once", "twice", "3 times", "4 times", "5 times", "6 times",
         "7 times", "8 times", "9 times")
FINGERS = " with two fingers"

# Whole sentences of the menus, the same in all the games.
MENU_WORDS = (
    ("Use Up and Down Arrow, then Enter.",
     "Flick right or left, then double tap."),
    ("Press Up or Down Arrow to choose, then Enter or Right Arrow. Or click "
     "with the mouse.", "Flick right or left to move, then double tap to "
     "choose. For the gestures of this game, flick down on the top strip."),
    ("Press Up or Down Arrow to read the other parts.",
     "Flick right or left to read the other parts."),
    (" Press Down Arrow for the next part.",
     " Flick right for the next part."),
    ("Press Enter to hear each one.", "Double tap to hear each one."),
    ("Space plays it again.", "A single tap plays it again."),
    ("Left Arrow or Escape goes back.",
     "A two-finger flick left goes back."),
    ("Escape closes the game.", "A two-finger flick left closes the game."),
    ("Escape goes on with the game.",
     "A two-finger flick left goes on with the game."))
AGAIN = (("1 is man to man, 2 zone, 3 press.",
          "Flick left for man to man, up for zone, or right for press."),
         ("Press F1 again for the full help.",
          "Flick up on the top strip again for the full help."),
         ("Press Left, Down or Right Arrow to start.",
          "Press any of the three columns to start."),
         ("with A, S, D or F", "with a tap in one of the four columns"),
         ("press the key of its track: A, S, D or F",
          "press the column of its track"),
         ("A S D F: ", "Press a column: "),
         ("hold Space and press the arrow toward the enemy",
          "flick toward the enemy with the right thumb"),
         ("Left, Down or Right: start", "Press a column: start"))
GAME_HINT = ("Top strip: flick down for the gestures, flick up for help, "
             "hold for the menu")
MENU_HINT = ("Flick right or left: move   Double tap: choose   "
             "Two-finger flick left: back")


def find(layout: Layout, key: int) -> tuple[str, str, Bind] | None:
    """(zone, gesture, bind) of the gesture that presses a key."""
    for zone in layout.zones:
        for gesture, bind in zone.binds.items():
            if bind.key == key and not bind.mod:
                every = (zone.name.startswith("column")
                         and gesture not in ("tap", "press")
                         or zone.name.endswith("half") and gesture[0] == "2")
                return "anywhere" if every else zone.name, gesture, bind
        for each in zone.keys:
            if each.command and each.bind.key == key:
                return "command", each.label, each.bind
    for i, bind in enumerate(layout.questions):
        if bind.key == key:
            return "question", TIMES[i], bind
    if layout.repeat.key == key:
        return "strip", "tap", layout.repeat
    if layout.stop.key == key:
        return "strip", "long", layout.stop
    if key == pg.K_F1:
        return "strip", "up", Bind(key)
    if key in (pg.K_RETURN, pg.K_SPACE):       # most games take either one
        other = pg.K_SPACE if key == pg.K_RETURN else pg.K_RETURN
        for zone in layout.zones:
            for gesture, bind in zone.binds.items():
                if bind.key == other and not bind.mod:
                    return zone.name, gesture, bind
    return None


def place(zone: str, layout: Layout, joint: str = "with") -> str:
    if zone in ("left", "right"):
        if layout.swapped:
            zone = "left" if zone == "right" else "right"
        return f" {joint} the {zone} thumb"
    if zone in ("left half", "right half"):
        return " on the " + zone.split()[0]
    if zone.startswith("column"):
        if len({z.binds.get("tap") for z in layout.zones}) == 1 \
                and "tap" in layout.zones[0].binds:
            return ""                        # the same in every column
        return " in " + zone
    return {"strip": " on the top strip"}.get(zone, "")


def order(verb: str, found, layout: Layout) -> str:
    """What to do, as in "press on the right"."""
    zone, gesture, bind = found
    if zone == "command":
        return f"double tap {gesture}"
    if zone == "question":
        return f"flick right {gesture} on the top strip"
    two, way = gesture[0] == "2", gesture.lstrip("2")
    if way in ("press", "tap", "long", "hold"):
        words = {"press": "press", "tap": "tap"}.get(way, "hold")
        if verb == "hold" and way == "press":
            words = "press and hold"
    else:
        words = f"flick {way}"
        if bind.hold:
            words += " and hold"
    return words + place(zone, layout) + FINGERS * two


def thing(found, layout: Layout) -> str:
    """The gesture as a thing, as in "a tap on the left"."""
    zone, gesture, bind = found
    if zone == "command":
        return f"a double tap on {gesture}"
    if zone == "question":
        return (f"flicking right {gesture} on the top strip")
    two, way = gesture[0] == "2", gesture.lstrip("2")
    words = {"press": "press", "tap": "tap", "long": "hold",
             "hold": "hold"}.get(
        way, f"flick {way}")
    return f"a {'two-finger ' * two}{words}{place(zone, layout, 'of')}"


def key_named(name: str) -> int:
    name = name.lower()
    if name in NAMED:
        return NAMED[name]
    if re.fullmatch(r"f\d", name):
        return getattr(pg, "K_" + name.upper())
    return ord(name)


def like(model: str, words: str) -> str:
    """With a capital letter, if there was one."""
    return words[0].upper() + words[1:] if model[:1].isupper() else words


def for_touch(text: str, layout: Layout) -> str:
    """A sentence for a player without a keyboard."""
    for old, new in AGAIN + MENU_WORDS:
        text = text.replace(old, new)
    if layout.menu:
        return text
    side = next((place(zone.name, layout, "of") for zone in layout.zones
                 for gesture, bind in zone.binds.items()
                 if bind.key in (pg.K_LEFT, pg.K_UP) and gesture in (
                     "left", "up")), "")

    def flicks(first: str, second: str, joint="and") -> str:
        found = find(layout, key_named(first + " Arrow"))
        where = place(found[0], layout, "of") if found else side
        return f"flicks {first.lower()} {joint} {second.lower()}{where}"

    def pressing(match) -> str:
        found = find(layout, key_named(match[2]))
        return like(match[1], order(match[1].lower(), found, layout)) \
            if found else match[0]

    def naming(match) -> str:
        found = find(layout, key_named(match[2]))
        if not found or (match[2] in "AI" and not match[1].strip()):
            return match[0]
        words = (order("press", found, layout) if match[1] == "or "
                 else thing(found, layout))
        return match[1] + (words if match[1].strip(" .") else
                           like("A" * (match[1][:1] in ("", "?", ".")), words))

    text = re.sub(r"\b([Ll]et go) of (?:the )?Space(?: bar)?", r"\1", text)
    text = re.sub(r"\b([Pp]ress) an arrow(?: key)?\b", lambda m: like(
        m[1], f"flick any way{side}".replace(" of ", " with ")), text)
    text = re.sub(
        r"\b([Pp]ress) (Up|Left) or (Down|Right) Arrow", lambda m: like(
            m[1], flicks(m[2], m[3], "or").replace("flicks", "flick", 1)
            .replace(" of ", " with ")),
        text)
    text = re.sub(r"\b(Up|Left) (?:and|or) (Down|Right) Arrow", lambda m:
                  like("" if text[:m.start()].rstrip()[-1:] not in ".?!"
                       and m.start() else "A", flicks(m[1], m[2])), text)
    text = re.sub(r"\b([Tt]he) arrow keys", lambda m: like(
        m[1], f"flicks{side}"), text)
    text = re.sub(r"\b([Pp]ress|[Hh]old|[Tt]ap) " + KEY, pressing, text)
    text = re.sub(r"\b(then) " + KEY, lambda m: (
        "then " + order("press", find(layout, key_named(m[2])), layout)
        if find(layout, key_named(m[2])) else m[0]), text)
    text = re.sub(r"(\b(?:or|and|with|Then) )" + KEY, naming, text)
    # A key at the end of a line: "Bid the 7? Enter"
    text = re.sub(r"((?:^|[?.,:;] ))(?:the )?(Space bar|Enter|Delete|(?:Up|"
                  r"Down|Left|Right) Arrow)\b(?=[.,]?$| [a-z])", naming, text)
    # A key that does something: "X changes your aim."
    text = re.sub(r"((?:^|(?<=[.!?] )|(?<=[.!?])))" + KEY
                  + r"(?= (?:[a-z]+s\b|is\b))", naming, text)
    return text


def short_prompt(text: str, layout: Layout) -> str:
    """The line on the screen, as in "Space: start   P: ping"."""
    for old, new in AGAIN:
        text = text.replace(old, new)

    def change(part: str) -> str:
        keys, colon, meaning = part.partition(": ")
        if not colon:
            return for_touch(part, layout)
        hold = keys.startswith("Hold ")
        name = keys.removeprefix("Hold ")
        if name in ("Arrow", "Arrows"):
            thumb = "right" if layout.swapped else "left"
            return f"Flick with the {thumb} thumb: {meaning}"
        pair = re.fullmatch(r"(Up|Left)(?:,| and) (Down|Right)", name)
        if pair:
            return f"Flick {pair[1].lower()} or {pair[2].lower()}: {meaning}"
        if name == "A or D" and find(layout, ord("a")):
            return f"Flick left or right{place('right', layout)}: {meaning}"
        if re.fullmatch(KEY.replace(r"(?= )", ""), name):
            found = find(layout, key_named(name))
            if found:
                words = order("hold" if hold else "press", found, layout)
                return f"{like('A', words)}: {meaning}"
        return for_touch(part, layout)
    return "   ".join(map(change, re.split(r"\s{3,}", text)))


# ---- with a game controller ----------------------------------------------
PAD_MENU = {"enter": "A", "space": "A", "escape": "B", "backspace": "X",
            "f1": "Back", "home": "the left bumper",
            "end": "the right bumper"}
PAD_HINT = "Start: menu   Back: help   Press left stick: say again"
PAD_MENU_HINT = "Directional pad: move   A: choose   B: back"
CROSS = "the directional pad"


def pad_names(mode) -> dict[str, str]:
    """The button for each key in this kind of game, as a help page has it."""
    import gamepad_keys
    names: dict[str, str] = {}
    for button, (key, _) in mode.binds.items():
        if isinstance(key, str) and button in gamepad_keys.NAMES:
            name = gamepad_keys.NAMES[button]
            names.setdefault(key, name if len(name) == 1
                             else f"the {name.lower()}")
    for one, other in (("enter", "space"), ("space", "enter")):
        if one in names:
            names.setdefault(other, names[one])
    names.update({"f1": "Back", "escape": "Start",
                  mode.repeat: "the left stick"})
    for key, words in mode.more:
        names.setdefault(key, f"the right stick for: {words}")
    return names


def for_pad(text: str, names: dict[str, str]) -> str:
    """A sentence for a player with a game controller."""
    def ways(match) -> str:
        return f"{match[1]} {match[2]} {match[3]} on {CROSS}".lower()

    def naming(match) -> str:
        key = match[2].lower().replace(" bar", "")
        if key.endswith(" arrow"):
            name = f"{key.split()[0]} on {CROSS}"
        else:
            name = names.get(key, "")
        if not name or match[2] in "AI" and not match[1].strip():
            return match[0]
        return match[1] + (name if match[1].strip(" .") else like("A", name))
    # All at once, so that no button is taken for a key afterward.
    text = re.sub(r"\b(Up|Left) (and|or) (Down|Right) Arrow\b", ways, text)
    text = re.sub(r"\b([Tt])he arrow keys|\ban arrow(?: key)?\b", lambda m:
                  like(m[1] or "a", CROSS), text)
    text = re.sub(
        r"(\b(?:[Pp]ress|[Hh]old|[Tt]ap|[Tt]hen|or|and|with|let go of) "
        r"|(?:^|(?<=[.!?] ))(?=\S+(?: bar| Arrow)? [a-z]+s\b))" + KEY,
        naming, text)
    return re.sub(r"\b(?:press )?(\w+)(?: or|, or| or press) \1\b", lambda m:
                  m[0][:m[0].index(m[1]) + len(m[1])], text)


def short_for_pad(text: str, names: dict[str, str]) -> str:
    """The line on the screen, for a controller."""
    def change(part: str) -> str:
        keys, colon, meaning = part.partition(": ")
        hold = "Hold " * keys.startswith("Hold ")
        key = keys.removeprefix("Hold ").lower().replace(" bar", "")
        if not colon:
            return for_pad(part, names)
        if key in names:
            return f"{like('A', hold + names[key])}: {meaning}"
        if re.fullmatch(r"arrows?|(up|left)(,| and) (down|right)", key):
            return f"Directional pad: {meaning}"
        return for_pad(part, names)
    return "   ".join(map(change, re.split(r"\s{3,}", text)))


def with_pad(app, text: str, short: bool = False) -> str:
    from ledphone import pads
    hands = pads.controllers()
    mode = hands.mode() if hands and hands.app is app and hands.in_game \
        else None
    names = pad_names(mode) if mode else PAD_MENU
    return (short_for_pad if short else for_pad)(text, names)


# ---- into a game ---------------------------------------------------------
def follow(app, engine) -> None:
    """Change the words of a game or menu from now on."""
    if not hasattr(app, "what_to_do") or hasattr(app, "words_for_touch"):
        return
    app.words_for_touch = True

    def wrap(name: str, change) -> None:
        first = getattr(app, name, None)
        if first is None:
            return

        def changed(*details, **more):
            answer = first(*details, **more)
            if engine.keyboard or not isinstance(answer, str):
                return answer
            if engine.pad:
                return with_pad(app, answer, change is short_prompt)
            return change(answer, engine.layout())
        setattr(app, name, changed)

    def wrap_speech(name: str) -> None:
        first = getattr(app, name)

        def changed(text, *details, **more):
            if not engine.keyboard and not reading(app, text):
                text = with_pad(app, text) if engine.pad else for_touch(
                    text, engine.layout())
            return first(text, *details, **more)
        setattr(app, name, changed)

    for name in ("what_to_do", "menu_help"):
        wrap(name, for_touch)
    wrap("prompt", short_prompt)
    wrap_speech("say")
    wrap_speech("speak")

    def on_screen(text: str) -> str:
        if engine.keyboard or engine.app is not app:
            return text
        if "   " in text and ": " in text and ("F1" in text or
                                               text == getattr(app, "HINT",
                                                               None)):
            if engine.pad:
                return PAD_MENU_HINT if app.page != "game" else PAD_HINT
            return MENU_HINT if app.page != "game" else GAME_HINT
        return text
    pg.font.Font.on_screen = staticmethod(on_screen)


def reading(app, text: str) -> bool:
    """Help pages name keys on purpose. Only their first words change."""
    pages = getattr(app, "TEXTS", {})
    page = getattr(app, "page", "")
    return (page in pages or page in ("How to play", "About")) \
        and "Press Down Arrow for the next part." not in text
