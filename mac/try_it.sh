#!/bin/bash
# Plays as a player does, with the keyboard, and takes pictures. Fails if the
# keyboard does not come back to the menu after a game.
cd "$(dirname "$0")/.."
mkdir -p build/pictures
bad=0
front() { osascript -e 'tell application "System Events" to unix id of (first process whose frontmost is true)'; }
press() { osascript -e "tell application \"System Events\" to key code $1" >/dev/null; sleep "${2:-1}"; }
picture() { screencapture -x "build/pictures/$1.png"; echo "$1: front $(front), ours: $(pgrep -f 'MacOS/LED Games' | tr '\n' ' ')"; }
wants() { if [ "$(front)" = "$2" ]; then echo "ok $1"; else echo "FAILED $1: front $(front), wanted $2"; bad=1; fi; }
newest() { pgrep -nf 'MacOS/LED Games'; }
enter=36 down=125 escape=53 c=8

open "dist/LED Games.app"; sleep 12
menu=$(newest); picture 01-menu; wants "the menu has the keyboard" "$menu"
press $enter 10; picture 02-game; wants "the game has the keyboard" "$(newest)"
press $escape 4; picture 03-back; wants "back from a game" "$menu"

press $enter 9; kill -9 "$(newest)"; sleep 4
picture 04-killed; wants "back from a game that crashed" "$menu"

press $c 1; press $enter 10; table=$(newest); picture 05-table
wants "Card Table has the keyboard" "$table"
press $enter 3; picture 06-table-enter
press $enter 8; picture 07-table-enter
press $enter 8; picture 08-table-enter
inside=$(newest)
if [ "$inside" != "$table" ]; then
    wants "a game inside Card Table has the keyboard" "$inside"
    kill "$inside" 2>/dev/null; sleep 4; picture 09-table-back
fi
press $escape 2; press $escape 3; press $escape 3; picture 10-end
for file in "$HOME/Library/Application Support/LED Games" "$HOME/LED Games"; do
    [ -d "$file" ] && find "$file" -type f
done
pkill -f 'MacOS/LED Games'
exit $bad
