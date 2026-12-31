"""The gestures of the newer games.

These games have a Play for each kind of game, with a table of its keys. So a
gesture needs only its key here. The words for it come from the table of the
game, and make_gestures.py writes them into GESTURES.md.

A line of SPECS is for a Play, or for "*", all the others. After an @ come
the states in which it counts. It has three parts: the left thumb, the right
thumb, and the questions on the top strip, the most urgent first.

The first word for the left thumb tells what its flicks do:
  step   one arrow for each flick       walk   the arrow is held
  sides  only left and right            sides+ the same, and held
  none   nothing
"/8" after it adds the diagonals. After that, and for the right thumb, come
gestures and their keys: t is a tap, p a press, h a long hold, and u, d, l, r
are flicks. With a 2 before them they are for two fingers. A + after the key
holds it down, and @ names a key that depends on the moment. "more" opens a
list of everything that has no gesture.
"""
from dataclasses import dataclass, field

import pygame as pg

from ledphone import layouts
from ledphone.layouts import ENTER, STRIP, Bind, Layout, Zone

GESTURES = {"t": "tap", "p": "press", "h": "long", "u": "up", "d": "down",
            "l": "left", "r": "right"}
KEYS = {"space": pg.K_SPACE, "enter": pg.K_RETURN, "delete": pg.K_DELETE,
        "tab": pg.K_TAB, "home": pg.K_HOME, "end": pg.K_END,
        "page up": pg.K_PAGEUP, "page down": pg.K_PAGEDOWN,
        "minus": pg.K_MINUS, "slash": pg.K_SLASH, "period": pg.K_PERIOD,
        "up": pg.K_UP, "down": pg.K_DOWN, "left": pg.K_LEFT,
        "right": pg.K_RIGHT, "backspace": pg.K_BACKSPACE,
        "escape": pg.K_ESCAPE, "f1": pg.K_F1, "grave": pg.K_BACKQUOTE}
CORNERS = {"upleft": (pg.K_UP, pg.K_LEFT, "home"),
           "upright": (pg.K_UP, pg.K_RIGHT, "page up"),
           "downleft": (pg.K_DOWN, pg.K_LEFT, "end"),
           "downright": (pg.K_DOWN, pg.K_RIGHT, "page down")}


@dataclass
class Pad:
    """Big keys on the whole screen, as in Codebreaker."""
    rows: tuple[str, ...]
    row: tuple[tuple[str, str], ...] = ()    # commands: a label and a key
    ask: str = ""
    more: dict[str, str] = field(default_factory=dict)   # with two fingers
    digits: str = "Type it"              # what lifting a finger does


@dataclass
class Columns:
    """The whole width in parts, one for each key."""
    keys: str
    names: tuple[str, ...]
    ask: str = ""
    shared: str = ""
    press: bool = True


NUMBERS = ("123", "456", "789", " 0 ")
YES_NO = "none t=y | t=n | "
SPECS: dict[str, dict] = {
    "led-backgammon": {
        "PlayCan": "step t=enter | t=n | wgobr",
        "PlayOriginal": "step more | t=space u=@die1 d=@die2 l=c r=x 2t=p | "
                        "wbgour",
        "*": "step more | t=space u=@die1 d=@die2 l=c r=x 2t=p | wbgoulvr"},
    "led-basketball-advanced": {
        "PlayOriginal@choose": "none 2l=1 2u=2 2r=3 | l=1 u=2 r=3 | dwbcs",
        "PlayOriginal": "step/8 t=t 2l=1 2u=2 2r=3 | p=space | dwbcs",
        "*": "walk/8 t=t 2t=tab 2u=c | p=space+ | dlbgv"},
    "led-blackjack": {
        "PlayJackpot@bet": Pad(NUMBERS, (("Clear", "delete"),), "cutar",
                               digits="Type the bet"),
        "PlayJackpot": "none t=d | t=enter u=h d=s r=x l=p 2t=b | cuatr",
        "PlayCounting": Pad(NUMBERS, (), "c", digits="Type the total"),
        "*": "step | t=enter u=h d=s r=d l=p 2d=u | cvatklr"},
    "led-brick-bounce": {
        "PlayButton": "none p=space | p=space | wsb",
        "PlayGuess": "sides | t=space | w",
        "*": "sides+ d=down | p=space | wsb"},
    "led-bridge": {
        "PlayChallenger@bid": Pad(
            ("1234567", "CDHSN"), (("Pass", "p"), ("Double", "x"),
                                   ("Clear", "delete")), "wbigvtylr",
            digits="Type the bid, first the number and then the suit"),
        "PlayChallenger": "step | t=enter | imwbgvtylr",
        "*": "step more | t=enter u=x d=p | thdlacesyr"},
    "led-checkers": {
        "PlayNumbers": "step | t=enter | w",
        "PlayGrid": "step 2l=delete more | t=space r=enter l=u u=v 2t=h | "
                    "wlpomnr",
        "PlayOriginal": "step 2l=delete | t=space r=enter | wlpocr",
        "*": "step 2l=delete more | t=space r=enter l=u u=v 2t=h | wlpocnr"},
    "led-chess": {
        "PlayColors": "none t=l | t=d | w",
        "PlayOriginal": "step 2l=delete | t=space r=enter 2t=m | wlpotkr",
        "*": "step 2l=delete more | t=space r=enter l=u u=v 2t=h | wlpotkinr"},
    "led-crazy-eights": {
        "PlayFits": YES_NO + "c",
        "*": "step | t=enter u=d d=p | thlsr"},
    "led-cribbage": {
        "PlayQuiz": Pad(NUMBERS, (("Clear", "delete"),), "c",
                        digits="Type the points"),
        "PlayPegs": "sides | t=enter | ch",
        "PlayChallenger": "step 2l=delete | t=enter u=g | owitlr",
        "*": "step t=space | t=enter u=g | chtslr"},
    "led-darts": {
        "PlayLights": "none | p=space+ | wplcr",
        "*": "step t=b 2l=s 2r=d 2u=t 2d=delete | p=space | wplmhr"},
    "led-football-advanced": {
        "PlayOriginal": "step t=t 2t=k | p=space | scd",
        "*@huddle,set": "walk/8 t=2 2l=1 2r=3 h=k | p=space | yfds",
        "*": "walk/8 t=t 2t=tab 2u=g 2d=b h=k | p=space | dfys"},
    "led-gin-rummy": {
        "PlayJackpot": Pad(
            NUMBERS, (("Draw or deal", "d"), ("Show", "s"), ("Change", "c"),
                      ("Knock", "k"), ("Meld", "m"), ("Clear", "delete")),
            "huvtr", digits="Choose the card in that place"),
        "PlayMelds": Pad(NUMBERS, (("Clear", "delete"),), "c",
                         digits="Type the deadwood"),
        "PlayRummy": "step t=space | t=enter u=d d=u l=o r=m | thslr",
        "*": "step | t=enter u=d d=u l=p r=k | thvslr"},
    "led-go-fish": {
        "PlayGoDraw": "sides | t=d u=n d=x | htsckr",
        "PlayMemory": Columns("123", ("Ada", "Bruno", "Clara"), "q",
                              press=False),
        "*": "step | t=enter | thlnsr"},
    "led-hearts": {"*": "step t=space | t=enter | thlpysar"},
    "led-maze": {
        "PlayHidden": "step | t=space | wtr",
        "*": "step more | t=space u=m d=h | wvtr"},
    "led-memory-match": {
        "PlayPairMatch": "step 2l=home 2r=end | t=enter u=g | wobtsr",
        "*": "step 2l=home 2r=end | t=enter | wobtsr"},
    "led-merlin": {
        "PlayLine": "step 2l=home | t=space | lgs",
        "PlayLights": "step 2l=home | t=space d=x | lgs",
        "PlayPaths": "step 2l=home | t=space | plgs",
        "PlaySums": "step 2l=home | t=space | tlgs",
        "PlayRecall@ready": "none | t=enter | s",
        "PlayRecall": Columns("12345", tuple("12345"), "s"),
        "PlayTarget": "none t=enter 2t=e | t=x | s",
        "PlayTones": Pad(NUMBERS, (("Play back", "p"), ("Clear all", "x")), "s",
                         digits="Play that note"),
        "PlayMindbender": Pad(
            (" 0 ", "123", "456", "789", " = "),
            (("Computer Turn", "c"), ("Hit Me", "h"), ("Same Game", "m"),
             ("New Game", "n")), "lgsr", digits="Press that button"),
        "*": Pad(
            (" 0 ", "123", "456", "789", " = "),
            (("Computer Turn", "c"), ("Hit Me", "h"), ("Same Game", "m"),
             ("New Game", "n")), "lsr", digits="Press that button")},
    "led-peg-jump": {
        "PlayPegs": "pick/8 | jump/8 | mlotr",
        "*": "pick/8 2t=u 2u=k more | jump/8 | mlotsr"},
    "led-pinball": {
        "PlayWildfire@ready,shooting": "none 2l=1 2u=2 2r=3 | p=space+ | wtsf",
        "*@ready,shooting": "none | p=space+ | wtsf",
        "*": "none p=left+ | p=right+ | wtsf"},
    "led-poker": {
        "PlayDealer@draw,bet": Pad(NUMBERS, (("Clear", "delete"),), "cvusr",
                                   digits="Choose that card, or type the "
                                   "bet"),
        "PlayDealer": "none more | t=enter u=b d=a l=d | cvustr",
        "PlayQuiz": Pad(("123", "456", "789"), (), "c",
                        digits="That is your answer"),
        "PlayDraw@betting,drawing":
            "sides t=space | t=c u=b d=f r=d | thvslr",
        "*@betting,drawing": "sides | t=c u=b d=f | thvslr",
        "*": "sides | t=enter | thvslr"},
    "led-reversi": {
        "PlayOriginal": "step 2l=delete more | t=space r=m l=u | wlpotr",
        "PlayQuestions": "step 2l=delete more | t=space u=v | wtpor",
        "*": "step 2l=delete more | t=space r=page_down l=u u=v 2t=period | "
             "wlpotqnr"},
    "led-soccer-advanced": {
        "PlayOriginal": "step/8 t=t 2t=tab 2u=v | p=space | dwbcs",
        "*": "walk/8 t=t 2t=tab | p=space+ | dlbgv"},
    "led-solitaire": {
        "*": "step 2l=delete more | t=enter u=f d=d l=u r=w 2t=e | hglsir"},
    "led-spades": {"*": "step | t=enter u=n | thlbysar"},
    "led-tennis": {
        "PlayOriginal": Columns("left down right",
                                ("Left", "Middle", "Right"), "wsg"),
        "*": "sides | t=space u=space l=z r=c d=down 2t=v 2u=x | wsg"},
    "led-war": {
        "PlayEar": Columns("12", ("First", "Second"), "q", press=False),
        "PlayWits": "sides | t=enter | phosr",
        "*": "none | t=enter u=a r=j | tsr"},
}
# In "How many turn" of Reversi the answer is a number.
COUNT = Pad(NUMBERS, (("Clear", "delete"),), "wtr", digits="Type the number")
PROMOTE = "none t=1 2l=2 2u=3 2r=4 | none | w"


# ---- from a line to a layout ---------------------------------------------
def key_of(name: str) -> int:
    name = name.replace("_", " ")
    return KEYS.get(name) or ord(name)


def moment_key(name: str, app) -> str:
    """One that depends on the moment, as for the buttons of a controller."""
    import gamepad_keys
    return gamepad_keys.MOMENTS[name][0](gamepad_keys.Moment(app, set()))


def spec_for(folder: str, name: str, state: str):
    """The line for this Play, and which one it is."""
    specs = SPECS[folder]
    for play in (name, "*"):
        for key, spec in specs.items():
            who, _, states = key.partition("@")
            if who == play and states and state in states.split(","):
                return key, spec
        if play in specs:
            return play, specs[play]
    return "", "none | t=enter | "


def lines_for(folder: str, name: str) -> dict[str, object]:
    """All lines that count for a Play: "" is the usual one, and the others
    are by their states."""
    specs = SPECS[folder]
    usual = name if name in specs else "*"
    own = {key.partition("@")[2]: spec for key, spec in specs.items()
           if key.startswith(name + "@")}
    if not own and usual == "*":
        own = {key.partition("@")[2]: spec for key, spec in specs.items()
               if key.startswith("*@")}
    return {**own, "": specs[usual]}


def binds_of(words: list[str], app) -> dict[str, Bind]:
    found = {}
    for word in words:
        if word == "more":
            found["2down"] = Bind(call=layouts.MORE)
            continue
        gesture, _, key = word.partition("=")
        name = "2" * (gesture[0] == "2") + GESTURES[gesture[-1]]
        if key.startswith("@"):
            key = moment_key(key[1:], app) if app else ""
            if not key:
                continue
        hold = key.endswith("+")
        found[name] = Bind(key_of(key.rstrip("+")), hold)
    return found


def flicks(kind: str, app) -> dict[str, Bind]:
    """What the plain flicks of a thumb do."""
    kind, _, corners = kind.partition("/")
    if kind in ("none", ""):
        return {}
    if kind == "pick":
        return {way: Bind(call=lambda way=way: pick(app, way))
                for way in ("up", "down", "left", "right")}
    hold = kind == "walk" or kind.endswith("+")
    found = layouts.arrows(hold, "left right" if kind.startswith("sides")
                           else "up down left right")
    if corners:
        for name, (one, other, step) in CORNERS.items():
            found[name] = Bind(one, True, also=other) if hold \
                else Bind(KEYS[step])
    return found


def questions(letters: str) -> list[Bind]:
    # What happened last comes at the end in every game.
    return [Bind(ord(letter)) for letter in letters.rstrip("r") + "r"]


def build(spec, app=None) -> Layout:
    if isinstance(spec, Pad):
        # Merlin has a button 10, whose key is Minus.
        rows = layouts.pad(spec.rows, (0, STRIP, 0.75 if len(spec.row) > 3
                                       else 1, 1 if len(spec.row) > 3
                                       or not spec.row else 0.85),
                           lambda char: Bind(pg.K_MINUS if char == "="
                                             else ord(char.lower())))
        for key in rows:
            if key.label == "=":
                key.label = key.spoken = "10"
        names = [(label, key_of(key)) for label, key in spec.row]
        side = (0.75, STRIP, 1, 1) if len(names) > 3 else (0, 0.85, 1, 1)
        two = {"2right": ENTER, "2left": Bind(pg.K_DELETE)}
        return Layout([Zone("keys", (0, STRIP, 1, 1), two, rows + (
            layouts.commands(names, side, len(names) > 3) if names
            else []))], questions(spec.ask))
    if isinstance(spec, Columns):
        names = spec.keys.split() if " " in spec.keys else spec.keys
        gesture = "press" if spec.press else "tap"
        return layouts.columns([{gesture: Bind(key_of(key))}
                                for key in names], {}, spec.names,
                               spec.ask.rstrip("r") + "r")
    left, right, ask = (part.strip() for part in spec.split("|"))
    kind, *left = left.split()
    right = right.split()
    first = {}
    if right and right[0].startswith(("jump", "none")):
        first = flicks(right.pop(0).replace("jump", "step"), app)
    return layouts.halves({**flicks(kind, app), **binds_of(left, app)},
                          {**first, **binds_of(right, app)},
                          questions(ask))


def finished(made: Layout) -> Layout:
    """After a game something must always lead to the menu. A thumb that
    shoots must not, as it may still be at it."""
    if made.zones[0].name == "keys":
        return made                      # two fingers do it there
    if made.zones[0].name.startswith("column"):
        for zone in made.zones:
            zone.binds = {"tap": ENTER}
        return made
    left, right = made.zones
    if "press" in right.binds:
        left.binds.pop("press", None)
        left.binds["tap"], right.binds = ENTER, {}
    else:
        right.binds["tap"] = ENTER
    return made


def layout(app, folder: str) -> Layout:
    now, game = app.now, app.game
    state = getattr(game, "state", "")
    _, spec = spec_for(folder, type(now).__name__, state)
    if folder == "led-reversi" and getattr(game, "kind", "") == "count" \
            and state != "over":
        spec = COUNT
    elif folder == "led-chess" and getattr(now, "choice", None):
        spec = PROMOTE
    made = build(spec, app)
    return finished(made) if state == "over" else made


# ---- Peg Jump ------------------------------------------------------------
def pick(app, way: str) -> None:
    """Go to the next light. The game wants its letter and its number, and
    forgets the light if it is a hole, so its place is kept here."""
    from ledphone import gestures
    game, engine = app.game, gestures.engine
    board = game.board
    kept, at = getattr(app, "light_for_touch", (None, None))
    if getattr(game, "chosen", None):
        at = game.chosen
    elif kept is not game:
        at = None
    if at is None:                       # start in the middle
        at = board.wide // 2, board.high // 2
    else:
        across, down = {"left": (-1, 0), "right": (1, 0), "up": (0, -1),
                        "down": (0, 1)}[way]
        at = (max(0, min(board.wide - 1, at[0] + across)),
              max(0, min(board.high - 1, at[1] + down)))
    app.light_for_touch = game, at
    names = [ord("a") + at[0], ord("1") + at[1]]
    if getattr(game, "column", None) is None \
            and getattr(game, "row", None) is not None:
        names.reverse()
    for key in names:
        engine.down(key)
        engine.up(key)


# ---- words ---------------------------------------------------------------
LOG = "What happened last"
# Where the table of the game does not have words for a finger.
OWN = {
    "led-backgammon": {"enter": "Yes, or go on"},
    "led-basketball-advanced": {
        "1": "Your defense: man to man", "2": "Your defense: zone",
        "3": "Your defense: press"},
    "led-blackjack": {"enter": "Deal, or go on"},
    "led-bridge": {"enter": "Make this call, play this card, or go on"},
    "led-spades": {"enter": "Bid, play this card, or go on"},
    "led-brick-bounce": {"space": "Serve, hit, or choose this column"},
    "led-checkers": {"enter": "Go through the men, or back to the game after "
                              "you looked at old moves"},
    "led-chess": {"enter": "Go through the men, or back to the game after "
                           "you looked at old moves",
                  "1": "New piece for a pawn: queen", "2": "Rook",
                  "3": "Bishop", "4": "Knight"},
    "led-darts": {"s": "Single", "d": "Double", "t": "Triple"},
    "led-football-advanced": {
        "1": "Choose a run", "2": "Choose a short pass",
        "3": "Choose a long pass", "g": "Throw to the top receiver",
        "b": "Throw to the bottom receiver"},
    "led-go-fish": {"1": "Ada", "2": "Bruno", "3": "Clara"},
    "led-merlin": {"enter": "Start, keep the number, or go on",
                   "space": "Press this square"},
    "led-pinball": {"1": "Slow", "2": "Regular speed", "3": "Fast"},
    "led-poker": {"d": "Deal, or change the marked cards"},
    "led-tennis": {"z": "Hit to the left", "c": "Hit to the right"},
    "led-war": {"1": "The first card is higher",
                "2": "The second card is higher"}}


def rows_for(folder: str, play: type, plays: dict[str, type]
             ) -> list[tuple[str, str]]:
    import gamepad_keys
    return gamepad_keys.rows_of(folder, play, plays)


def key_words(folder: str, rows: list[tuple[str, str]], own: bool = True
              ) -> dict[str, str]:
    """What each key does, in the words of the game, or our own."""
    import gamepad_keys
    known: dict[str, str] = {}
    for label, words in rows:
        if "two players" in words or "far side" in words.lower() \
                or ", in the menus" in label:
            continue                     # keys for a second player
        for part in gamepad_keys.ONLY_KEYBOARD:
            words = words.replace(part, "")
        keys, _ = gamepad_keys.read_label(label)
        for key, does in gamepad_keys.key_words(folder, label, keys,
                                                words).items():
            known.setdefault(key, gamepad_keys.first_big(does))
    known.setdefault("r", LOG)
    if own:
        known.update(OWN.get(folder, {}))
    return known


def reach(made: Layout) -> set[int]:
    """All keys that have a gesture."""
    found = {bind.key for bind in made.questions}
    for zone in made.zones:
        found |= {key.bind.key for key in zone.keys}
        for bind in zone.binds.values():
            found |= {bind.key, bind.also}
    return found - {0}


def more_words(folder: str, name: str, rows) -> list[tuple[int, str]]:
    """What has a key but no gesture, whatever the state."""
    known = key_words(folder, rows)
    have = {pg.K_RETURN, pg.K_SPACE, pg.K_F1, pg.K_BACKSPACE, pg.K_ESCAPE,
            pg.K_BACKQUOTE,
            pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, *SAME.get(folder, ())}
    line = ""
    for spec in lines_for(folder, name).values():
        have |= reach(build(spec))
        line += spec if isinstance(spec, str) else ""
    if "@die1" in line:                  # only to set the dice
        have.discard(pg.K_d)
    found = []
    for key in key_words(folder, rows, False):
        code, words = key_of(key), known[key]
        if code not in have and words not in [each for _, each in found]:
            found.append((code, words))
    if folder == "led-backgammon" and "d" in known:
        found += [(ord(str(n)), str(n)) for n in range(1, 7)]
    return found


# Keys that only do again what others do.
# With two players W and S move somebody, so the questions use the others.
SAME = {"led-basketball-advanced": [*map(ord, "ws")],
        "led-soccer-advanced": [*map(ord, "ws")],
        "led-football-advanced": [*map(ord, "wc")],
        "led-backgammon": [ord("y")], "led-brick-bounce": [
            pg.K_UP],
        "led-merlin": [ord("t"), ord("k")], "led-tennis": [pg.K_UP],
        "led-pinball": [*map(ord, "adz"), pg.K_SLASH, pg.K_DOWN],
        "led-checkers": [ord("t"), pg.K_MINUS], "led-chess": [pg.K_MINUS, *map(ord, "1234")],
        "led-reversi": [ord("i"), pg.K_PAGEUP], "led-peg-jump": [
            ord("h"), pg.K_HOME, pg.K_END, pg.K_PAGEUP, pg.K_PAGEDOWN]}


def more(app, folder: str) -> list[tuple[int, str]]:
    plays = {maker.__name__: maker for maker, _ in app.PLAYS.values()}
    name = type(app.now).__name__
    return more_words(folder, name, rows_for(folder, type(app.now), plays))
