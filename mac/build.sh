#!/bin/bash
# Builds dist/LEDGames-Mac-VERSION-CHIP.zip. Run mac/get_games.sh first, in
# an environment with mac/requirements.txt.
#   bash mac/build.sh 1.3.0-beta.1
set -euo pipefail
cd "$(dirname "$0")/.."
version=$1
chip=$([ "$(uname -m)" = arm64 ] && echo AppleSilicon || echo Intel)
export PYTHONPATH="$PWD/mac"

python stage.py
sips -z 512 512 -s format icns assets/icon.png --out build/icon.icns >/dev/null
pyinstaller --noconfirm --clean --windowed --log-level WARN \
    --name "LED Games" --specpath build --icon "$PWD/build/icon.icns" \
    --osx-bundle-identifier com.blinksoft.ledgames \
    --paths "$PWD/mac" --paths "$PWD/build" --hidden-import games_imports \
    --hidden-import accessible_output2.outputs.auto \
    --add-data "$PWD/assets:assets" \
    --add-data "$PWD/build/games.json:." \
    --add-data "$PWD/build/stage:games" main.py
app="dist/LED Games.app"

# Our license, the games' and those of the libraries.
python - "$app/Contents/Resources/licenses" <<'PY'
import importlib.metadata as meta
import json
import shutil
import sys
import sysconfig
from pathlib import Path
to = Path(sys.argv[1])
to.mkdir()
shutil.copy("LICENSE", to / "LED Games.txt")
for game in json.loads(Path("build/games.json").read_text("utf-8")):
    source = Path("games", game["folder"], "LICENSE")
    if source.is_file():
        shutil.copy(source, to / f"LED {game['title']}.txt")
shutil.copy(Path(sysconfig.get_path("stdlib"), "LICENSE.txt"),
            to / "Python.txt")
import pygame
shutil.copy(Path(pygame.__file__).parent / "docs/generated/LGPL.txt",
            to / "pygame-ce.txt")
# The packages of pyobjc come without theirs.
shutil.copy("mac/pyobjc-license.txt", to / "pyobjc.txt")
for name in "numpy", "pyinstaller":
    found = [each for each in meta.files(name)
             if each.name.lower().startswith(("license", "copying"))]
    if not found:
        raise SystemExit(f"No license found for {name}")
    (to / f"{name}.txt").write_text("\n".join(
        each.locate().read_text("utf-8") for each in found), "utf-8")
PY
plutil -replace CFBundleShortVersionString -string "${version%%-*}" \
    "$app/Contents/Info.plist"
# The files changed, so sign again. This is no Apple Developer signature.
codesign --force --deep --sign - "$app"
codesign --verify --deep --strict "$app"

python mac/self_tests.py "$app/Contents/MacOS/LED Games"
ditto -c -k --keepParent "$app" "dist/LEDGames-Mac-$version-$chip.zip"
ls -l dist
