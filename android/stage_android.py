"""Packs the menu and the games for the phone. Gradle runs this.

Nothing is changed in them. The zip has the same layout as this repository,
so main.py and menu.py find everything where they expect it. The app unpacks
it when it starts for the first time, and again when it has changed.

Run: python stage_android.py FOLDER
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
# Windows icons and the scripts that make things are of no use on a phone.
SKIP = (".ico",)


# games.json says which games the first Android version had. Now it has all of
# them. A game that must wait goes here, by its folder.
NOT_YET: tuple[str, ...] = ()


def folders() -> list[str]:
    games = json.loads((REPO / "games.json").read_text(encoding="utf-8"))
    return [game["folder"] for game in games
            if game["folder"] not in NOT_YET]


def parts(folder: Path) -> list[Path]:
    """What a game needs, without its tests and tools."""
    paths = [path for path in folder.glob("*.py")
             if not path.name.startswith("make_")]
    paths += [path for path in folder.glob("*.json")
              if path.name == "table.json"]
    paths += [path for path in (folder / "assets").rglob("*")
              if path.is_file() and path.suffix not in SKIP]
    return sorted(paths)


def files() -> list[tuple[str, Path]]:
    """(name in the zip, file) of everything that is packed."""
    found = [(name, REPO / name) for name in
             ("main.py", "menu.py", "gamepad.py", "gamepad_keys.py",
              "games.json", "assets/icon.png")]
    found.append(("GESTURES.md", HERE / "GESTURES.md"))
    for name in folders():
        folder = REPO / "games" / name
        if not (folder / "main.py").is_file():
            raise SystemExit(f"{folder} is missing. Run update.ps1 first.")
        paths = parts(folder)
        for inner in sorted((folder / "games").glob("*/")):   # Card Table
            paths += parts(inner)
        found += [(path.relative_to(REPO).as_posix(), path)
                  for path in paths]
    return found


def main() -> None:
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    check = hashlib.sha256()
    with zipfile.ZipFile(target / "games.zip", "w",
                         zipfile.ZIP_DEFLATED) as packed:
        for name, path in files():
            data = path.read_bytes()
            check.update(name.encode() + b"\0" + data)
            packed.writestr(zipfile.ZipInfo(name), data,
                            zipfile.ZIP_DEFLATED)
    (target / "games.version").write_text(check.hexdigest(), "utf-8")


if __name__ == "__main__":
    main()
