#!/bin/bash
# Opens the app as a player does, starts the first game with Enter, and takes
# pictures. For GitHub, where nobody sees the screen.
cd "$(dirname "$0")/.."
mkdir -p build/pictures
front() { osascript -e 'tell application "System Events" to get {name, unix id} of first process whose frontmost is true'; }
press() { osascript -e "tell application \"System Events\" to key code $1"; }
open "dist/LED Games.app"
sleep 15; front; screencapture -x build/pictures/1-menu.png
press 36; sleep 12; front; pgrep -fl "LED Games"
screencapture -x build/pictures/2-game.png
press 125; sleep 2; screencapture -x build/pictures/3-down.png
press 53; sleep 5; front; pgrep -fl "LED Games"
screencapture -x build/pictures/4-back.png
press 53; sleep 4; pgrep -fl "LED Games" || echo "closed"
find "$HOME/Library/Application Support/LED Games" -type f
find "$HOME/Library/Application Support/LED Games" -name '*.txt' -exec cat {} +
