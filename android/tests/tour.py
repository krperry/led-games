"""Plays a little of every game on a connected phone or emulator, with adb.

Run: python tests/tour.py FOLDER [first [last]]
It needs the debug version of the app, which logs what it says. TalkBack must
be off. The pictures go to FOLDER, and what was said is printed.
"""
import json
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

APP = "com.blinksoft.ledgames"
GAMES = json.loads((Path(__file__).resolve().parents[2] / "games.json")
                   .read_text(encoding="utf-8"))


def shell(command: str) -> str:
    return subprocess.run(["adb", "shell", command], capture_output=True,
                          text=True, encoding="utf-8").stdout


class Phone:
    def __init__(self) -> None:
        subprocess.run(["adb", "logcat", "-c"])
        self.said: queue.Queue = queue.Queue()
        self.log = subprocess.Popen(
            ["adb", "logcat", "-v", "raw", "-s", "LEDGames:*", "python.stderr:*",
             "AndroidRuntime:E"], stdout=subprocess.PIPE, text=True,
            encoding="utf-8")
        threading.Thread(target=self.listen, daemon=True).start()
        w, h = sorted(map(int, re.findall(r"(\d+)x(\d+)", shell("wm size"))
                          [-1]), reverse=True)
        self.w, self.h = w, h
        dots = int(re.findall(r"\d+", shell("wm density"))[-1])
        self.flick_size = int(dots / 25.4 * 12)      # 12 millimeters

    def listen(self) -> None:
        for line in self.log.stdout:
            self.said.put(line.rstrip())

    def wait(self, words: str, seconds: float = 15) -> str:
        """Wait until the phone says something with these words."""
        end = time.monotonic() + seconds
        while True:
            try:
                line = self.said.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                raise SystemExit(f"FAILED: never heard {words!r}") from None
            print("   ", line[:150])
            if "Traceback" in line or "FATAL" in line:
                time.sleep(1)
                while not self.said.empty():
                    print("   ", self.said.get())
                raise SystemExit("FAILED")
            if re.search(words, line):
                return line

    def tap(self, x: float, y: float, times: int = 1) -> None:
        place = f"input touchscreen tap {int(x * self.w)} {int(y * self.h)}"
        shell(" & sleep 0.12; ".join([place] * times))

    def flick(self, x: float, y: float, way: str) -> None:
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1),
                  "down": (0, 1)}[way]
        a, b = int(x * self.w), int(y * self.h)
        shell(f"input touchscreen swipe {a} {b} {a + dx * self.flick_size} "
              f"{b + dy * self.flick_size} 60")

    def picture(self, path: Path) -> None:
        with open(path, "wb") as file:
            subprocess.run(["adb", "exec-out", "screencap", "-p"],
                           stdout=file)


def main() -> None:
    phone = Phone()
    try:
        play(phone)
    finally:                             # also after a failure
        phone.log.kill()


def play(phone: Phone) -> None:
    folder = Path(sys.argv[1])
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    last = int(sys.argv[3]) if len(sys.argv) > 3 else len(GAMES)
    shell(f"am force-stop {APP}; am start -n {APP}/.MenuActivity")
    # With TalkBack on, it is ready a little later. adb touches still work.
    phone.wait("Auto Race")
    time.sleep(2)                        # until it listens to touches
    for _ in range(first):
        phone.flick(0.4, 0.6, "right")
    for game in GAMES[first:last]:
        title, start = game["title"], time.monotonic()
        print(title)
        phone.tap(0.3, 0.7, 2)
        phone.wait(f"Starting {title}")
        time.sleep(3.5)                  # the voice of the announcer
        phone.tap(0.3, 0.7, 2)
        phone.wait("double tap")
        phone.tap(0.3, 0.7, 2)           # Play, or a page that it opens
        phone.wait("say:")
        time.sleep(0.3)
        phone.tap(0.8, 0.7)
        phone.flick(0.2, 0.6, "right")
        phone.picture(folder / f"{game['folder']}-1.png")
        phone.flick(0.5, 0.03, "down")
        # At the Card Table its first game has started by now.
        phone.wait("Gestures for Blackjack" if title == "Card Table"
                   else f"Gestures for {title}")
        phone.picture(folder / f"{game['folder']}-2.png")
        shell("input keyevent 4")        # closes the list
        phone.wait("Back in the game|Game menu|paused|say:")
        for _ in range(6):               # out of the game, from any page
            shell("input keyevent 4")
            time.sleep(0.5)
            if "MenuActivity" in shell(
                    "dumpsys activity activities | grep topResumed"):
                break
        phone.wait(rf"LED Games.*{title}")
        print(f"  {time.monotonic() - start:.0f} seconds")
        phone.flick(0.4, 0.6, "right")
    print("All of them work.")


if __name__ == "__main__":
    main()
