"""Android knows the layout of every controller, so all of them have one."""
from ledphone import pads


def init() -> None: ...
def quit() -> None: ...
def get_init() -> bool: return True
def is_controller(index: int) -> bool: return index < len(pads.found)


class Controller:
    def __init__(self, joystick) -> None:
        self.joystick = joystick

    @classmethod
    def from_joystick(cls, joystick) -> "Controller":
        return cls(joystick)

    def get_button(self, number: int) -> bool:
        return self.joystick.get_button(number)

    def get_axis(self, number: int) -> int:
        far = max(-1.0, min(1.0, self.joystick.get_axis(number)))
        return round(far * pads.FULL)

    def rumble(self, low: float, high: float, milliseconds: int) -> bool:
        return self.joystick.rumble(low, high, milliseconds)
