"""The menu and every game must pass their self-tests in the built app."""
import json
import subprocess
import sys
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


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    games = json.loads((Path(PROGRAM).parents[1] / "Resources/games.json").read_text("utf-8"))
    with ThreadPoolExecutor(3) as pool:
        passed = list(pool.map(test, ["menu"] + [
            game["folder"] for game in games]))
    if not all(passed):
        sys.exit("The app failed its tests")


if __name__ == "__main__":
    main()
