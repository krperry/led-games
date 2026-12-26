"""Reads GESTURES.md, so that the app and the page always say the same."""
import json
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("LED_GAMES", "."))
TITLES: dict[str, str] = {}              # the name of each game by its folder
COMMON = "Gestures that are the same in every game"
MENUS = "Menus, in every game and in the list of games"


def load(root: Path) -> None:
    global ROOT
    ROOT = root
    TITLES.update({game["folder"]: game["title"] for game in json.loads(
        (root / "games.json").read_text(encoding="utf-8"))})


def sections() -> dict[str, list[str]]:
    """The heading of each part, and its paragraphs."""
    found: dict[str, list[str]] = {}
    text = (ROOT / "GESTURES.md").read_text(encoding="utf-8")
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        blocks = re.split(r"\n\s*\n|\n(?=- )", body.strip())
        found[title.strip()] = [" ".join(b.split()) for b in blocks if b]
    return found


def kind_of(text: str) -> str:
    """Is this only for one type of game?"""
    match = re.match(r"(?:- )?(?:Questions, )?(original|extended)\b", text,
                     re.I)
    return match[1].lower() if match else ""


def tidy(text: str) -> str:
    """One line to be spoken: without the keys and the marks of the page."""
    text = re.sub(r" ?\([^()]*\)", "", text.removeprefix("- "))
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"^(Questions, )?(original|extended)\b[,:]? ?",
                  r"\1", text, flags=re.I)
    text = re.sub(r"^Questions[,:] *", "Questions, on the top strip: ", text)
    text = text.rstrip(":").strip()
    return text and text[0].upper() + text[1:] + "." * (text[-1] not in ".?!")


def pick(blocks: list[str], kind: str) -> list[str]:
    """The lines for one type of game, "original" or "extended"."""
    lines, wanted = [], True
    for block in blocks:
        own = kind_of(block)
        if block.startswith("- "):
            keep = wanted and own in ("", kind)
        else:
            keep = own in ("", kind)
            if block.endswith(":"):      # it speaks for the lines below it
                wanted = keep
        words = tidy(block) if keep else ""
        if words and words not in lines:
            lines.append(words)
    return lines


def swap(text: str) -> str:
    return re.sub(
        r"\b(left|right)(?= (side|thumb)\b)",
        lambda m: {"left": "right", "right": "left", "Left": "Right",
                   "Right": "Left"}[m[0]], text, flags=re.I)


def lines(folder: str, app=None, swapped: bool = False) -> list[str]:
    """What to read for this game, the most useful first."""
    parts = sections()
    found = []
    if folder:
        kind = getattr(app, "game_type", "original")
        if getattr(app, "page", "") == "game" and hasattr(app, "original"):
            kind = "original" if app.original else "extended"
        found = pick(parts[TITLES[folder]], kind)
        found += pick(parts[COMMON], "")
    found += ["In the menus:"] * bool(folder) + pick(parts[MENUS], "")
    return [swap(line) for line in found] if swapped else found
