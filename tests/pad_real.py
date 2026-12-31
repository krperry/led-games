"""The real program with a virtual controller of SDL, as a player has it.

    python tests/pad_real.py menu
    python tests/pad_real.py led-bowling
    python tests/pad_real.py led-card-table --card led-blackjack
    python tests/pad_real.py led-bowling --alone       (without the pack)

test_gamepad.py runs this. It needs no controller, opens no window, and says
nothing aloud. It prints what it found as JSON.
"""
import ctypes
import json
import os
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
# Leave a controller that is really connected alone: no input, no shaking.
for driver in ("HIDAPI", "RAWINPUT", "WGI", "DIRECTINPUT"):
    os.environ[f"SDL_JOYSTICK_{driver}"] = "0"
os.environ["SDL_DIRECTINPUT_ENABLED"] = "0"
os.environ["SDL_XINPUT_ENABLED"] = "0"
os.environ["APPDATA"] = tempfile.mkdtemp()
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import pygame  # noqa: E402

said: list[str] = []
shakes: list[tuple[int, int]] = []


class Auto:
    """A screen reader that only takes notes."""
    name = "NVDA"

    def output(self, text, interrupt=False):
        said.append(text)

    speak = output

    def silence(self):
        pass

    def get_first_available_output(self):
        return self


for name in ("accessible_output2", "accessible_output2.outputs",
             "accessible_output2.outputs.auto"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["accessible_output2.outputs.auto"].Auto = Auto
sys.modules["accessible_output2"].outputs = sys.modules[
    "accessible_output2.outputs"]
sys.modules["accessible_output2.outputs"].auto = sys.modules[
    "accessible_output2.outputs.auto"]

RUMBLE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_uint16,
                          ctypes.c_uint16)


class Description(ctypes.Structure):
    """SDL_VirtualJoystickDesc of SDL 2."""
    _fields_ = [(name, ctypes.c_uint16) for name in (
        "version", "type", "axes", "buttons", "hats", "vendor", "product",
        "padding")] + [
        ("button_mask", ctypes.c_uint32), ("axis_mask", ctypes.c_uint32),
        ("name", ctypes.c_char_p), ("userdata", ctypes.c_void_p),
        ("update", ctypes.c_void_p), ("player", ctypes.c_void_p),
        ("rumble", RUMBLE), ("triggers", ctypes.c_void_p),
        ("led", ctypes.c_void_p), ("effect", ctypes.c_void_p)]


@RUMBLE
def rumble(_, low, high):
    shakes.append((low, high))
    return 0


class Virtual:
    # The order of the buttons of an SDL game controller.
    ORDER = ("a", "b", "x", "y", "back", "guide", "start", "ls", "rs", "lb",
             "rb", "up", "down", "left", "right")

    def __init__(self):
        self.sdl = ctypes.CDLL(str(Path(pygame.__file__).parent / "SDL2.dll"))
        self.sdl.SDL_JoystickOpen.restype = ctypes.c_void_p
        self.sdl.SDL_JoystickSetVirtualButton.argtypes = (
            ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8)
        self.sdl.SDL_JoystickSetVirtualAxis.argtypes = (
            ctypes.c_void_p, ctypes.c_int, ctypes.c_int16)
        self.text = Description(
            version=1, type=1, axes=6, buttons=15, vendor=0x045E,
            product=0x028E, button_mask=0x7FFF, axis_mask=0x3F,
            name=b"Virtual controller", rumble=rumble)
        self.index = self.sdl.SDL_JoystickAttachVirtualEx(
            ctypes.byref(self.text))
        assert self.index >= 0
        self.stick = self.sdl.SDL_JoystickOpen(self.index)

    def push(self, name, hold=0.12):
        number = self.ORDER.index(name)
        self.sdl.SDL_JoystickSetVirtualButton(self.stick, number, 1)
        time.sleep(hold)
        self.sdl.SDL_JoystickSetVirtualButton(self.stick, number, 0)
        time.sleep(0.12)

    def lean(self, axis, far, hold=0.12):
        self.sdl.SDL_JoystickSetVirtualAxis(self.stick, axis,
                                            int(far * 32767))
        time.sleep(hold)
        self.sdl.SDL_JoystickSetVirtualAxis(self.stick, axis, 0)
        time.sleep(0.12)


ALONE = {"led-bowling": "LED Bowling", "led-football": "LED Football",
         "led-baseball": "LED Baseball"}     # their folders


def wait_for(what, seconds=15):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = what()
        if found:
            return found
        time.sleep(0.02)
    raise TimeoutError(f"{what.__name__}: {said[-3:]}")


def main() -> None:
    folder = sys.argv[1]
    import gamepad
    import main as program
    import packmenu
    import together
    settings = {**together.plain_values(), together.CONTROLLERS: "on"}
    packmenu.FILE.parent.mkdir(parents=True, exist_ok=True)
    packmenu.FILE.write_text(json.dumps({"settings": settings, "reset": 0}))
    if folder != "menu" and sys.argv[2:] != ["--alone"]:
        os.environ.update(together.pack_words(settings))
    elif folder != "menu":               # alone, with its own setting
        place = Path(os.environ["APPDATA"]) / ALONE.get(folder, folder)
        place.mkdir(parents=True, exist_ok=True)
        (place / "settings.json").write_text(json.dumps(
            {together.CONTROLLERS: "on", "own": [together.CONTROLLERS]}))
    pygame.init()
    pygame.joystick.init()
    pad, found = Virtual(), {}

    def app():
        used = sys.modules.get("gamepad")
        control = used and hasattr(used, "install") \
            and used.install.controllers
        found["from"] = used and str(Path(used.__file__).parent.name)
        return control and control.hands and control.app

    def script():
        try:
            the_app = wait_for(app)
            time.sleep(2.2)
            if getattr(the_app, "welcoming", False):
                pad.push("a")            # it only skips the opening
                found["skipped"] = not the_app.welcoming
            wait_for(lambda: said)
            time.sleep(0.8)
            steps_in_menu(the_app) if folder == "menu" \
                else steps_in_game(the_app)
        except BaseException as error:
            found["error"] = repr(error)
        finally:
            found["said"], found["shakes"] = said[-12:], len(shakes)
            print(json.dumps(found), flush=True)
            os._exit(0)

    def steps_in_menu(it):
        pad.push("down")
        found["second"] = it.choice
        pad.lean(1, -1.0)
        found["first"] = it.choice
        pad.push("rb")                   # Tab
        found["button"] = it.line()
        pad.push("a")
        pad.push("down")
        found["vibration line"] = it.line()
        pad.push("a")
        found["switched off"] = it.line()
        pad.push("a")
        found["felt"] = bool(shakes)
        pad.push("b")
        pad.push("lb")                   # Shift+Tab
        found["list"] = said[-1]
        pad.push("b")
        time.sleep(0.2)
        found["closed"] = not it.running

    def steps_in_game(it):
        pad.push("a")                    # Play
        time.sleep(0.2)
        for _ in range(4):
            if it.page == "game":
                break
            pad.push("a")
        found["page"] = it.page
        for name in ("a", "x", "y", "lb", "left", "right", "a") * 3:
            pad.push(name, 0.06)
        pad.lean(5, 1.0)
        pad.lean(3, 1.0)                 # the right stick, down
        time.sleep(0.5)
        found["still"] = it.page
        pad.push("start")
        found["start"] = it.page
        pad.push("start")
        found["resumed"] = it.page
        pad.sdl.SDL_JoystickDetachVirtual(pad.index)
        time.sleep(0.4)
        found["unplugged"] = it.page

    threading.Thread(target=script, daemon=True).start()
    if folder == "menu":
        sys.argv = ["main.py"]
        program.main()
        time.sleep(3)                    # the script writes its report
    else:
        # The game has modules of the same names.
        for name in ("main", "gamepad", "gamepad_keys", "together",
                     "crashlog", "dialog", "updates", "speech", "packmenu",
                     "menu"):
            sys.modules.pop(name, None)
        if sys.argv[2:] == ["--alone"]:
            program.GAMES = HERE         # the game's own folder, without us
            program.use_controllers = lambda *_: None
            sys.path.remove(str(HERE))
            program.run_game(folder, [])
        else:
            program.run_game(folder, sys.argv[2:])


if __name__ == "__main__":
    main()
