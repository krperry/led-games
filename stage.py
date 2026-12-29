"""Gets the games ready to be packed. build.ps1 runs this.

Copies what each game needs to run from games/ to build/stage/, and writes
build/games_imports.py, which tells PyInstaller the modules they import. It
also writes build/games.json, the list of the games in this build.
"""
import ast
import json
import py_compile
import re
import shutil
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
# A game that is packed alone finds its files through sys._MEIPASS. Here that
# is the folder of the whole collection, so use the game's own folder.
ALONE = 'getattr(sys, "_MEIPASS", Path(__file__).parent)'
TOGETHER = "Path(__file__).parent"


def requirements(folder: Path) -> set[str]:
    project = tomllib.loads((folder / "pyproject.toml").read_text("utf-8"))
    return {re.split(r"[^\w.-]", line)[0].lower().replace("_", "-")
            for line in project["project"]["dependencies"]}


def chosen_games(games: list[dict], version: str) -> list[dict]:
    """A normal version leaves out the games that are marked as beta."""
    return [game for game in games if "-" in version or not game.get("beta")]


def stage_game(source: Path, target: Path) -> set[str]:
    """Copy one game. Returns its import lines, but not of its own files."""
    scripts = [path for path in source.glob("*.py")
               if not path.name.startswith("make_")]
    own = {path.stem for path in scripts}
    if "main" not in own:
        raise SystemExit(f"{source.name} has no main.py")
    shutil.copytree(source / "assets", target / "assets")
    imports = set()
    for script in scripts:
        text = script.read_text(encoding="utf-8").replace(ALONE, TOGETHER)
        if re.search(r"\bsys\._MEIPASS|[\"']_MEIPASS", re.sub(
                r"#.*", "", text)):
            raise SystemExit(f"{source.name}/{script.name} uses _MEIPASS in "
                             "a new way. Teach stage.py about it.")
        copy = target / script.name
        copy.write_text(text, encoding="utf-8", newline="\n")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                imports |= {f"import {name.name}" for name in node.names
                            if name.name.split(".")[0] not in own}
            elif isinstance(node, ast.ImportFrom) and not node.level:
                if node.module.split(".")[0] not in own:
                    imports.add(ast.unparse(node))
        # Compiled now, so games start fast and write nothing when installed.
        py_compile.compile(
            str(copy), dfile=f"{source.name}/{script.name}", doraise=True,
            invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    # Card Table has games of its own inside.
    for game in sorted(source.glob("games/*/main.py")):
        inside = target / "games" / game.parent.name
        imports |= stage_game(game.parent, inside)
        shutil.copyfile(game.parent / "table.json", inside / "table.json")
    return imports


def main() -> None:
    stage = HERE / "build" / "stage"
    if stage.exists():
        shutil.rmtree(stage)
    project = tomllib.loads((HERE / "pyproject.toml").read_text("utf-8"))
    games = chosen_games(
        json.loads((HERE / "games.json").read_text(encoding="utf-8")),
        project["project"]["version"])
    have, imports = requirements(HERE), set()
    for game in games:
        source = HERE / "games" / game["folder"]
        if not source.is_dir():
            raise SystemExit(f"{source} is missing. Run update.ps1 first.")
        missing = requirements(source) - have
        if missing:
            raise SystemExit(f"{game['folder']} needs {', '.join(missing)}. "
                             "Run: uv add " + " ".join(missing))
        imports |= stage_game(source, stage / game["folder"])
    (HERE / "build" / "games.json").write_text(
        json.dumps(games, indent=1) + "\n", encoding="utf-8")
    (HERE / "build" / "games_imports.py").write_text(
        "\n".join(sorted(imports)) + "\n", encoding="utf-8")
    print(f"Staged {len(games)} games")


if __name__ == "__main__":
    sys.exit(main())
