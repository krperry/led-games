"""The Card Table on a phone.

On a computer the table starts each game as a program of its own, and talks
to it through a socket. Here Android starts another screen, and the two write
to each other through files: the wishes of the table go one way, and what
seat.py calls words come back. A game cannot be set aside here, as the table
waits behind it.
"""
import json
import os
import sys
import types
from pathlib import Path

from ledphone import phone

FOLDER = "led-card-table"


def place(name: str) -> Path:
    folder = Path(os.environ["APPDATA"]) / "LED Games"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name


class Seat:
    """In place of the one in host.py: a game that runs."""
    def __init__(self, folder: str, wishes: dict) -> None:
        self.read = 0                    # how many words were heard
        place("words.txt").write_text("", encoding="utf-8")
        place("wishes.json").write_text(json.dumps(
            {**wishes, "aside": False, "process": 0}, default=str),
            encoding="utf-8")
        phone.host.startGame(FOLDER, folder)

    def take_words(self) -> list[tuple]:
        lines = place("words.txt").read_text("utf-8").split("\n")[:-1]
        new, self.read = lines[self.read:], len(lines)
        words = [tuple(json.loads(line)) for line in new]
        return [word for word in words if word[0] != "here"]

    def poll(self) -> int | None:
        result = phone.host.gameResult()
        return None if result < 0 else result

    def go_on(self, _settings: dict) -> None: ...
    def close(self) -> None: ...


class Line:
    """The other end, in the game. seat.py thinks that it is a socket."""
    def __init__(self, *_, **__) -> None: ...

    def recv(self) -> dict:
        return json.loads(place("wishes.json").read_text("utf-8"))

    def send(self, word: tuple) -> None:
        with open(place("words.txt"), "a", encoding="utf-8") as file:
            file.write(json.dumps(word) + "\n")

    def poll(self, _seconds: float = 0) -> bool:
        return False


def prepare(card: str) -> None:
    """Before the table, or one of its games, is loaded."""
    line = types.ModuleType("multiprocessing.connection")
    line.Client = line.Listener = Line
    sys.modules["multiprocessing.connection"] = line
    if card:
        os.environ["LED_TABLE_ADDRESS"], os.environ["LED_TABLE_KEY"] = (
            "phone", "00")
        return
    host = types.ModuleType("host")
    host.Seat, host.command = Seat, lambda folder: []
    sys.modules["host"] = host
