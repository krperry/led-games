"""The menu and every game must pass their self-tests in the built app, and
the voice must speak."""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROGRAM = sys.argv[1]
REPORTS = Path("build/self-tests").resolve()


def test(name: str) -> bool:
    report = REPORTS / f"{name}.txt"
    game = [] if name == "menu" else ["--game", name]
    try:
        code = subprocess.run([PROGRAM, *game, "--self-test", str(report)],
                              timeout=180).returncode
    except subprocess.TimeoutExpired:
        code = "no answer"
    passed = code == 0 and report.is_file()
    print(f"{name}: {'passed' if passed else f'FAILED ({code})'}")
    if not passed or name in ("menu", "led-chess"):
        print(report.read_text("utf-8") if report.is_file() else "no report")
    return passed


def voice() -> bool:
    from accessible_output2.outputs.auto import Auto
    it = Auto()
    if not it.voice:
        print("voice: FAILED, AVFoundation is missing")
        return False

    def wait(speaking: bool, seconds: float) -> float | None:
        begun = time.monotonic()
        while time.monotonic() - begun < seconds:
            if bool(it.voice.isSpeaking()) == speaking:
                return round(time.monotonic() - begun, 2)
            time.sleep(0.01)
        return None
    it.speak("One two three four five six seven eight nine ten.")
    first = wait(True, 10)
    time.sleep(1)
    it.speak("Ready.")                   # cuts the numbers off
    second = wait(True, 10)
    ended = wait(False, 20)
    print(f"voice: began {first}, again {second}, ended {ended}, "
          f"name {it.name}")
    return None not in (first, second, ended)


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    games = json.loads(Path("build/games.json").read_text("utf-8"))
    with ThreadPoolExecutor(3) as pool:
        passed = list(pool.map(test, ["menu"] + [
            game["folder"] for game in games]))
    if not (voice() and all(passed)):
        sys.exit("The app failed its tests")


if __name__ == "__main__":
    main()
