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


def files() -> list[tuple[str, Path]]:
    """(name in the zip, file) of everything that is packed."""
    games = json.loads((REPO / "games.json").read_text(encoding="utf-8"))
    found = [(name, REPO / name) for name in
             ("main.py", "menu.py", "games.json", "assets/icon.png")]
    found.append(("GESTURES.md", HERE / "GESTURES.md"))
    for game in games:
        if not game.get("android", True):
            continue
        folder = REPO / "games" / game["folder"]
        if not (folder / "main.py").is_file():
            raise SystemExit(f"{folder} is missing. Run update.ps1 first.")
        paths = [path for path in folder.glob("*.py")
                 if not path.name.startswith("make_")]
        paths += [path for path in (folder / "assets").rglob("*")
                  if path.is_file() and path.suffix not in SKIP]
        found += [(path.relative_to(REPO).as_posix(), path)
                  for path in sorted(paths)]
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
