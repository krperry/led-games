"""Controllers as pygame shows them. See ledphone/pads.py."""
from ledphone import pads
from .mixer import error


def init() -> None: ...
def quit() -> None: ...
def get_init() -> bool: return True
def get_count() -> int: return len(pads.found)


class Joystick:
    def __init__(self, index: int) -> None:
        if not 0 <= index < len(pads.found):
            raise error("Invalid joystick device number")
        self.pad = pads.found[index]

    def init(self) -> None: ...
    def get_instance_id(self) -> int: return self.pad.number
    def get_name(self) -> str: return self.pad.name
    def get_numbuttons(self) -> int: return 15
    def get_button(self, number: int) -> bool: return self.pad.button(number)
    def get_numhats(self) -> int: return 0
    def get_numaxes(self) -> int: return 6
    def get_axis(self, number: int) -> float: return self.pad.axis(number)

    def rumble(self, low: float, high: float, milliseconds: int) -> bool:
        return pads.rumble(self.pad.number, low, high, milliseconds)

    def stop_rumble(self) -> None:
        pads.rumble(self.pad.number, 0, 0, 0)
